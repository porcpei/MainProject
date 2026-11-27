# Strategy catalogue: Jesse example-strategies, Hummingbot, OctoBot-Tentacles

These notes come from reading the code only. Nothing was run. Parameter values are quoted from the source.
"UNCLEAR" marks anything that could not be checked from these repos, for example library defaults that
live in packages that are not vendored here (Jesse's `ta` module, `octobot_evaluators`, pandas_ta).

## How the user's bot takes a strategy (for the "port" lines)

`/home/user/crypto-bot/intraday.py`:
- Hourly bars, 10 coins, a decision every 4 h (`DECIDE_EVERY = 4`), long and short perps.
- A rule is `name: (lambda X, b: signal_df, cfg)`. `signal_df` is time x coin, and **positive means long**.
- Selection (`intraday.py` ~l.325-345): long the top `k` coins with `sig > thr`, short the bottom `k` with `sig < -thr`
  (only if `short` is True). A held position stays open while `sig > thr*keep` for a long (or `< -thr*keep` for a short).
  Sizing is vol-targeted: `min(MAX_COIN, POS_VOL/daily_vol)`.
- The stop is fixed at entry: `price*(1 -/+ stop*daily_vol)`, with a default of `STOP_VOLS = 2.0`. There is **no take-profit,
  no trailing stop and no time limit**.
- Units of the existing features: `r{h} = log(c/c[-h]) / (vol24*sqrt(h))` is a vol-normalised return, so thresholds around 1.5-3.5 are z-like.
  `channel_pos(bars, h)` is in [-1, +1]. `xd_r168` is `r168` minus the cross-coin mean. `fund_z` is a 720 h z-score of funding.
  `ma24` and `ma168` (log distance from the SMA, vol-normalised) also exist in `build_features`.
- Existing rules: trend_3d/7d (`r72`/`r168`), breakout_3d/7d (`ch72`/`ch168`, live = breakout_7d, thr 0.9, keep 0.0, stop 3.0),
  snapback_1d (`-r24`, thr 2.5, keep 0.3), rotation_7d (`xd_r168`), funding_fade (`-fund_z`).

Timeframe conversion used below: N bars at timeframe T map to N*T hours on hourly data (for example 20 x 6h = 120 h).

---

# 1. Jesse example-strategies (`/home/user/oss-bots/example-strategies/`)

**LICENSE: MIT** ("Copyright (c) 2020 jesse-ai"). `example-strategies-master/` has its own LICENSE file too (also MIT).

The README says these are "examples ... NOT to provide ready-to-go profitable strategies".

**Duplicates:** `example-strategies-master/{Donchian,IFR2,KDJ,RSI2,SMACrossover,SimpleBollinger,TradingView_RSI,TurtleRules}`
contain the same logic as the top-level folders. The only differences are an older Jesse API (`should_cancel` instead of
`should_cancel_entry`, `self.capital` instead of `self.balance`) and class names (`KDJ` is `AwesomeStrategy`, `TradingView_RSI` is `TV_RSI`).
`DUAL_THRUST`, `MACD_EMA` and `MAGen` exist only at the top level. The `*-results.txt` backtest outputs are only in `-master`.

Jesse candle columns are `[time, open, close, high, low, volume]`, which matters for DUAL_THRUST.
Jesse indicator defaults (donchian period, bollinger 20/2, ichimoku 9/26/52/26, kdj 9/3/3, atr 14) come from the
Jesse library, which is not in this repo, so they are **UNCLEAR / from memory**. They are marked "(Jesse default)" below.

### 1.1 DUAL_THRUST: `DUAL_THRUST/__init__.py`
- Timeframe: not stated. It uses `utils.anchor_timeframe(self.timeframe)` for the reference open (Jesse maps the trading
  timeframe to a larger "anchor" one, e.g. 1h->4h; the exact mapping is UNCLEAR). Long and short.
- Hyperparameters (defaults): `stop_loss_atr_rate=2`, `up_length=21`, `down_length=21`, `up_coeff=0.71`, `down_coeff=0.67`.
- Range over the last `up_length` trading bars: `max(HH(close)-LL(low), HH(high)-LL(close))`.
  `up_thrust = anchor_open + 0.71*range`, `down_thrust = anchor_open - 0.67*range`.
- Entry: long if `price > up_thrust`. Short if `price < down_thrust`. Unfilled entries are cancelled each bar.
- Exit: liquidate a long if the short condition fires (and the reverse). Stop at `entry -/+ 2*ATR` (ATR period = Jesse default).
- Sizing: `risk_to_qty(balance, 2, entry, stop)`, i.e. 2% equity risk per trade.
- **Bug:** `down_max_high` uses column 4 (low) instead of 3 (high), so the short-side range is understated.
- Duplicates the user's bot? Partly. It is a breakout, but measured from the session open, not from a rolling channel.
- Port: `sig = (close - open_of_UTC_day) / range_21d`, where range uses daily H/L/C. thr 0.7, keep 0.0, short True, stop 2.0.
  Asymmetric coefficients are not supported, so use one thr.
- Fit: **medium**. It is a daily-anchored breakout that checks every 4 h. Probably correlated with breakout_3d.

### 1.2 Donchian: `Donchian/__init__.py`
- Timeframe: results files are 6h (BTC/ETH/ADA/BAT/NEO 2019-2021). Long only.
- Indicators: `donchian(candles[:-1])` (previous bar's channel, period = Jesse default, believed 20). Filter: `close > SMA(200)`.
- Entry: `close > upperband` and `close > SMA200`. Size: full balance.
- Exit: `close < lowerband` (the opposite band). No stop.
- Reported: BTC 6h +452%, max DD -46.9%, Sharpe 2.03, 18 trades, average hold about 3 weeks (2019-2021 bull sample).
- Duplicates: **yes**, this is breakout_7d_long (120 h channel vs the user's 168 h). Two differences are worth testing:
  (a) the exit is at the *opposite* band instead of the channel middle, and (b) the 200-bar SMA trend filter (1200 h, about 50 days).
- Port: `sig = ch120.where(close > sma1200, 0)`, thr 0.9, **keep -1.0** (stays open until the channel position falls to -0.9,
  which approximates the "exit at lower band" rule), short False, stop 3.0. Holds will often run past 5 days.
- Fit: **medium-high** as an exit and filter variant of the live rule.

### 1.3 IFR2: `IFR2/__init__.py`
- Timeframe: 1h (results for ADA/BAT/NEO/REEF/UNI). Long only.
- Indicators: `RSI(2)`. `ichimoku_cloud(conversion=20, base=30, lagging=120, displacement=60)`. `ht_trendmode` (Hilbert).
- Entry: `RSI2 < 10` and close above both cloud spans and `trend_mode == 1`. Size: full balance.
- Exit: `close > high[-2]` and `close > high[-3]` (closes above the two previous highs). No stop.
- Reported: ADA 1h +141%, 260 trades, 69% winners, average win/loss 0.7.
- Duplicates: a trend-filtered snapback. Holds are hours, not days.
- Port: `sig = (10 - rsi2_4h).clip(0)/10 * trend_ok`, thr 0.0+ (event-like), keep 0. This does not map cleanly to 4-hourly decisions.
- Fit: **low**. Holding period and exit are bar-level.

### 1.4 KDJstrategy: `KDJstrategy/__init__.py` (and `-master/KDJ`)
- Timeframe: 1D (docstring and results file). Long only.
- Indicators: `kdj(candles)` (Jesse default params, UNCLEAR, believed 9/3/3). `ATR(14)`.
- Entry: `J > (K and D)`. **Bug:** Python evaluates `(K and D)` as `D` when K is non-zero, so the test is really `J > D`.
- Exit: in profit and `J` falling, liquidate. Otherwise if `J < (K and D)`, i.e. `J < D`, liquidate. Stop `entry - 2*ATR`.
  The comment calls it a "trailing stop", but it is fixed at entry.
- Sizing: `risk_to_qty(capital, 5, ...)`, i.e. 5% risk.
- Reported: BTC 1D +89.8%, DD -22.4%, Sharpe 1.31.
- Port: `sig = (J - D)/50` on daily bars, thr 0.3, keep 0. Low value.
- Fit: **low**. It is a slow stochastic oscillator with nothing distinctive.

### 1.5 MACD_EMA: `MACD_EMA/__init__.py`
- Timeframe: 1h (docstring). Long only.
- Hyperparameters: `ema=100`, `fastperiod=12`, `slowperiod=26`, `signalperiod=9`.
- Entry: `close > EMA100` and `MACD > signal`. Exit: `MACD < signal` **and** `close < EMA100`. No stop. Full balance.
- Duplicates: a trend rule (similar to `ma168`/`r72`).
- Port: `sig = ma100_dist_vol * (macd > signal)`, or simply `ma_dist(EMA 400h)` when using 4h bars. thr 1.0, keep 0.
- Fit: **low-medium**. Mostly redundant with trend_3d.

### 1.6 MAGen: `MAGen/__init__.py`
- Timeframe: not stated. Long and short.
- Hyperparameters: `stop_loss_atr_rate=2`, `take_profit_atr_rate=5`, `atr_period=32`, `ma_period_slow=20`, `ma_period_fast=5`,
  `ma_source_*=0` (close), `ma_type_slow=ma_type_fast=11` (Jesse `ta.ma` matype 11; which MA that is is UNCLEAR), `adx_period=8`,
  `adx_entry=13`, `adx_exit=15`.
- Entry: fast/slow MA **cross on this bar** and `ADX(8) > 13`, going long on an up-cross and short on a down-cross.
- Exit: long exits when `fast < slow` and `ADX < 15` (mirror for shorts). Also `SL = entry -/+ 2*ATR(32)` and `TP = entry +/- 5*ATR(32)`.
- Sizing: 3% risk per trade.
- Idea worth keeping: **ADX gate** (trend entries only when ADX shows a trend) and **ATR-based TP at 2.5x the stop**.
- Port: `sig = (ma5 - ma20)/ATR32 * (ADX8 > 13)` on 4h bars, thr 0.5, keep 0, short True, stop 2.0. It is event-like.
- Fit: **low-medium** as a strategy. The ADX filter and TP ideas are medium.

### 1.7 RSI2 (Connors): `RSI2/__init__.py`
- Timeframe: results at 3h (BTC 2019-06 to 2020-06, **-43.3%**, DD -50%). Long and short.
- Vars: `fast_sma_period=5`, `slow_sma_period=200`, `rsi_period=2`, `rsi_ob_threshold=90`, `rsi_os_threshold=10`.
- Entry: long if `price > SMA200` and `RSI2 <= 10`. Short if `price < SMA200` and `RSI2 >= 90`. Full balance.
- Exit: long exits at `price > SMA5`, short at `price < SMA5`. No stop.
- Duplicates: snapback_1d, plus a **trend filter in the direction of the long-term trend** that the user's snapback lacks.
- Port: `sig = -X["r24"] * (np.sign(-X["r24"]) == np.sign(X["ma168"]))`, or use a 50-day SMA distance as the trend sign.
  thr 2.5, keep 0.3, short True, no stop or stop 3.
- Fit: **medium-high as a filter on snapback_1d**. The original rule itself is low (a 3h hold horizon and a losing sample).

### 1.8 SMACrossover: `SMACrossover/__init__.py`
- Timeframe: results at 3h (BTC, +84.7%, DD -53.7%). Always in the market, long or short.
- `SMA50` vs `SMA200`: long while fast > slow, short while fast < slow, flip on the cross. Full balance, no stop.
- Duplicates: trend_7d (a slower version).
- Port: `sig = log(SMA150h/SMA600h)/(vol24*sqrt(24))` (3h x 50 = 150 h, 3h x 200 = 600 h). thr about 1, keep 0, short True.
- Fit: **low-medium**. Redundant.

### 1.9 SimpleBollinger: `SimpleBollinger/__init__.py`
- Timeframe: 1h (BTC +271% / ETH, 2019-2021). Long only.
- Indicators: `bollinger_bands(source=hl2)` (Jesse default 20, 2). `ichimoku_cloud()` (Jesse defaults).
- Entry: `close > upper band` and close above the cloud. Exit: `close < middle band`. No stop.
- Reported BTC: 277 trades, 36% winners, average win/loss 2.75.
- Duplicates: a breakout. The upper-band break plays the role of the channel top, and the exit at the middle band matches the user's `keep 0`.
- Port: `sig = (close - SMA_N)/(2*std_N)` with N = 80 h (20 x 4h), gated by `close > cloud`. thr 1.0, keep 0.0, short False.
- Fit: **medium**, but likely correlated with breakout_3d.

### 1.10 TradingView_RSI: `TradingView_RSI/__init__.py`
- Timeframe: 1h results (BTC +179%). Long only.
- Hyperparameters: `rsi=5` (the default is outside its own min=10/max=30 range, an inconsistency), `stop_loss=0.95`, `take_profit=1.1`, `xparam=75`.
- Entry: RSI **crosses above 35**. Exit: RSI crosses below 75, or crosses below 10 (the "emergency exit"). SL -5%, TP +10%.
- `utils.size_to_qty(balance, price, 3, ...)`: the `3` is the *precision* argument, not leverage (based on Jesse's
  signature `size_to_qty(position_size, entry_price, precision=3, fee_rate=0)`, from memory, UNCLEAR).
- Fit: **low**. Cross events on 1h bars.

### 1.11 TurtleRules: `TurtleRules/__init__.py`
- Timeframe: not stated (the original Turtle system is daily). Long and short.
- Vars: `unit_risk_percent=1`, `entry_dc_period=20`, `exit_dc_period=10`, `atr_period=20`, `atr_multiplier=2`,
  `maximum_pyramiding_levels=4`, `pyramiding_threshold=0.5`, `system_type="S1"`.
- Entry: long if `high >= upper(20)`, short if `low <= lower(20)`. The channel includes the current bar, so this means a new 20-bar high or low.
- Exit: the opposite 10-bar breakout (`low <= lower(10)` exits longs), a reverse entry signal, or the stop at `2*ATR(20)`.
  When a unit is added, the stop moves to 2N from the newest unit.
- Sizing: `unit = 1% * balance / ATR(20)`, i.e. vol-normalised. Adds another unit each time price moves `+0.5*ATR` from
  the last fill, up to 4 units.
- **Bug:** the S1 filter ("skip after a profitable trade") depends on `on_take_profit`, but no take-profit is ever set,
  so the filter never activates.
- Duplicates: breakout_7d (a 480 h entry channel). The **ideas** are the asymmetric exit (a shorter opposite channel) and pyramiding.
- Port: `sig = ch480`, thr 0.95, **keep about -0.5** (a rough stand-in for the 10-bar opposite-band exit), short True, stop 2.0.
  The 10-day exit channel cannot be expressed exactly in a single-signal rule. One option is a combined signal: hold while `ch240`
  has not reached -1. Pyramiding is not supported by the engine.
- Fit: **medium** (slow, holds of weeks). The asymmetric-exit idea is **high value to test on breakout_7d**.

---

# 2. Hummingbot (`/home/user/oss-bots/hummingbot/`)

**LICENSE: Apache-2.0.**

## 2.0 Framework: directional controllers and triple barrier

`hummingbot/strategy_v2/controllers/directional_trading_controller_base.py`:
- Defaults: `connector_name="binance_perpetual"`, `trading_pair="WLD-USDT"`, `max_executors_per_side=2`,
  `cooldown_time=300` s, `leverage=20`, `position_mode=HEDGE`, `stop_loss=0.03`, `take_profit=0.02`, `time_limit=2700` s (45 min),
  `take_profit_order_type=LIMIT`, `trailing_stop=None`. Entry orders are MARKET. SL and time-limit exits are MARKET.
- `create_actions_proposal`: if `signal != 0` and fewer than `max_executors_per_side` active executors are open on that side
  and the cooldown has passed, open a new PositionExecutor with `amount = total_amount_quote / price / max_executors_per_side`.
- **There is no signal-based exit.** `stop_actions_proposal` returns `[]`. Positions close only through the triple barrier.
  An opposite signal opens an opposite executor (HEDGE mode) and does not close the existing one.

Triple barrier: `executors/position_executor/data_types.py` and `position_executor.py`:
- `TripleBarrierConfig(stop_loss, take_profit, time_limit, trailing_stop(activation_price, trailing_delta), order types)`.
- The barriers act on **net PnL %** (including fees), `net_pnl_quote / open_filled_amount_quote`, not on raw price.
- Check order per tick (`control_barriers`): stop loss (`pnl <= -SL`), then trailing stop, then take profit, then time limit
  (`now >= timestamp + time_limit`).
- Trailing (`control_trailing_stop`): once `pnl > activation_price`, set `trigger = pnl - trailing_delta`. Close if `pnl < trigger`.
  Ratchet: `if pnl - delta > trigger: trigger = pnl - delta`.
- A LIMIT take-profit is placed as a resting order at `entry*(1 +/- TP)`. A MARKET take-profit fires when `pnl >= TP`.
- `new_instance_with_adjusted_volatility(f)` multiplies SL, TP and both trailing params by a volatility factor `f`
  (used by ai_livestream with `target_pct`). This gives **vol-scaled barriers**.

DCA executor (`executors/dca_executor/`): a ladder of `prices` and `amounts_quote`, MAKER or TAKER mode.
SL is checked only after *all* orders have filled (MAKER), or as `pnl_quote <= -max_amount*SL` (TAKER). TP and trailing work the same
way on the averaged position. TAKER default `activation_bounds=[0.0001, 0.005]`.

Grid executor (`executors/grid_executor/grid_executor.py::_generate_grid_levels`): linear levels between `start_price` and `end_price`.
`n_levels = min(total_quote/min_quote, range/min_step)`. Per-level TP is `max(step, tp)` if `coerce_tp_to_step`.
`limit_price` is a hard stop: the grid closes if mid crosses it.

## 2.1 Directional controllers (`controllers/directional_trading/`)

All default to `interval="3m"`, which is far too fast for the user's bot. The logic still scales to hourly or 4h bars.

### bollinger_v1.py
- Indicators: pandas_ta `bbands(length=100, lower_std=2.0, upper_std=2.0)`, using `BBP` = %B.
- Entry: long if `BBP < 0.0` (close below the lower band), short if `BBP > 1.0`. Signal is +1/-1/0 on the last candle.
- Exit: triple barrier only (defaults SL 3%, TP 2%, 45 min). This is mean reversion.
- Duplicates: snapback_1d (also mean reversion, but measured against a 100-bar mean rather than the 24 h return).
- Port: `sig = -(2*BBP - 1)` = `-(close - SMA100h)/(2*std100h)` on hourly closes. thr 1.0 (outside the band), keep 0.3, short True,
  stop 3. A time-limit idea fits well here: close after about 24-48 h.
- Fit: **medium**, as a different normalisation of the snapback.

### bollinger_v2.py
- Same rule as v1. %B is computed with talib `BBANDS(timeperiod=100, nbdevup=2, nbdevdn=2, matype=SMA)` plus an epsilon guard,
  and `max_records = bb_length*5`. It logs the last 15 rows. Exits are the same triple barrier.
- `scripts/backtest_bollinger_v2.py` defaults: 3m, BB 100/2.0, thresholds 0/1, leverage 20, SL 0.03, TP 0.02, time limit 2700 s, cooldown 300 s.
- Port and fit: as v1.

### macd_bb_v1.py
- BB(100, 2.0) %B plus MACD(fast=21, slow=42, signal=9).
- Long: `BBP < 0` **and** `MACDh > 0` **and** `MACD < 0` (oversold, MACD still negative, but the histogram has turned up).
  Short: `BBP > 1` and `MACDh < 0` and `MACD > 0`.
- Exit: triple barrier only.
- Idea: **a momentum-turn confirmation for mean-reversion entries**, so the snapback does not catch a falling knife.
- Port: `sig = snap_z * ((macdh > 0) & (macd < 0) for longs | mirrored for shorts)` on 4h bars (MACD 21/42/9 on 4h is about 84/168 h).
  thr 1.0, keep 0.3, short True.
- Fit: **medium**.

### supertrend_v1.py
- pandas_ta `supertrend(length=20, multiplier=4.0)`, plus `percentage_distance = |close - SUPERT| / close`.
- Long: `SUPERTd == 1` and `distance < 0.01`. Short: `SUPERTd == -1` and `distance < 0.01`.
  This is **trend direction with entry only on a pullback close to the trailing line**.
- Exit: triple barrier only. The supertrend flip does not close the position.
- Duplicates: a trend rule, but the pullback timing is new.
- Port: `d = |close-ST|/(close*vol24*sqrt(24))` (distance in daily vols). `sig = dir * (1 - d.clip(0, 1))` with ST(20 x 4h bars, mult 4).
  thr 0.5 (enter only within half a daily vol of the line), keep 0.01 (hold while the direction is unchanged), short True, stop 2-3.
  Alternative: use the supertrend line itself as a trailing stop.
- Fit: **medium-high**.

### bollingrid.py
- BB(100, 2.0) %B signal as in bollinger_v1, but executed through a **GridExecutor**. For a long: `start = close*(1 - BBwidth*0.25)`,
  `end = close*(1 + BBwidth*0.75)`, `limit = close*(1 - BBwidth*0.35)` (BBB/100 = band width fraction).
  Shorts mirror this. Other defaults: `min_spread_between_orders=0.005`, `order_frequency=2`, `max_orders_per_batch=1`,
  `min_order_amount_quote=6`, `max_open_orders=5`.
- **Doesn't fit** (the grid needs resting limit orders and intrabar fills). Idea: size the stop and target from band width, i.e. vol-scaled barriers.

### dman_v3.py
- Signal: BB(100, 2.0) %B < 0 is long and > 1 is short (mean reversion).
- Execution: DCAExecutor MAKER ladder. `dca_spreads="0.001,0.018,0.15,0.25"`, amounts equal by default (`dca_amounts_pct=None`
  means 1/n each). If `dynamic_order_spread`, each spread is multiplied by `BBB/200`. `trailing_stop` default `"0.015,0.005"`
  (activate at +1.5%, trail 0.5%). If `dynamic_target`, SL and trailing are also multiplied by `BBB/200`. SL and time limit come from the base config
  (0.03 and 2700 s).
- Doesn't fit as is (maker ladders). **Idea:** scale into mean-reversion trades at deeper levels, with targets and trailing in band-width units.
- Fit: **low** (as a strategy).

### ai_livestream.py
- Gets `{"probabilities": [short, neutral, long], "target_pct": ...}` over MQTT topic `hbot/predictions/<pair>/ML_SIGNALS`.
- Signal -1 if `p_short > 0.5`, else +1 if `p_long > 0.5` (`short_threshold=long_threshold=0.5`). Short is checked first.
- The triple barrier is scaled by `target_pct` (default 0.01) through `new_instance_with_adjusted_volatility`.
- **Doesn't fit** (external model feed). It matches the user's own ML design. Idea: **barriers proportional to the predicted move**.

## 2.2 Generic controllers (`controllers/generic/`)

### grid_strike.py
- Fixed-range grid. Defaults: `connector okx`, `WLD-USDT`, `side=BUY`, `start_price=0.38`, `end_price=0.75`, `limit_price=0.35`,
  `total_amount_quote=1000`, `min_spread_between_orders=0.001`, `min_order_amount_quote=5`, `max_open_orders=2`,
  `max_orders_per_batch=1`, `order_frequency=3`, `keep_position=False`, `leverage=20`.
  The triple barrier is `take_profit=0.001` with LIMIT_MAKER open and TP orders.
- Opens one GridExecutor when none is active and mid is inside `[start, end]`.
- **Doesn't fit** (resting-order grid, needs intrabar fills and a manually chosen range).

### multi_grid_strike.py
- The same as grid_strike, but with a list of `GridConfig(grid_id, start, end, limit, side, amount_quote_pct, enabled)` on one pair
  (`binance_perpetual`, `WLD-USDT`, total 1000). The same grid defaults apply. **Doesn't fit.**

### stat_arb.py (the most interesting generic controller)
- Pair: dominant `SOL-USDT` vs hedge `POPCAT-USDT` on binance_perpetual. `interval="1m"`, `lookback_period=300`.
- Computation (`get_spread_and_z_score`): take the last 300 closes for each leg, build cumulative returns normalised to start at 1,
  and run OLS `hedge_cum = alpha + beta*dominant_cum`. Then `spread_pct = (hedge_cum - pred)/pred*100` and
  `z = (spread_last - mean(spread))/std(spread)`.
- Entry: `z > entry_threshold=2.0` means **long dominant, short hedge** (the hedge is rich). `z < -2.0` means short dominant, long hedge.
- Sizing: `pos_hedge_ratio=1.0` splits `total_amount_quote` into `1/(1+r)` and `r/(1+r)`. Orders are maker quotes of `min_amount_quote=10`,
  priced `quoter_spread=0.0001` beyond the existing orders. Limits: `max_orders_placed_per_side=2`, `max_orders_filled_per_side=2`,
  `max_position_deviation=0.1` (stop quoting the over-weight leg). `quoter_refresh=10` s, `quoter_cooldown=30` s.
- Exits: per-fill TP `take_profit=0.0008`. **Global pair TP `tp_global=0.01` and SL `sl_global=0.05`** on the combined pair PnL %.
  An opposite signal reduces the existing legs.
- Doesn't fit as written (1m, maker quoting). **The signal ports well.**
  Port: for each coin, regress its cumulative return on BTC's (or on the equal-weight basket of the 10 coins) over 168-720 h,
  then `sig = -z(residual)`. thr 2.0, keep 0.3, short True, stop 3. This is cross-coin residual mean reversion, the
  *opposite sign* to rotation_7d's momentum, so test both. Market neutrality could be approximated by pairing with an opposite BTC leg,
  which the engine does not do, so it stays per-coin.
- Fit: **medium-high (as an idea)**.

### quantum_grid_allocator.py
- Spot portfolio allocator (`connector binance`, `leverage 1`). It keeps each asset at `portfolio_allocation` (default `{"SOL": 0.50}`)
  using grids. Deviation zones: `deviation < -long_only_threshold (0.2)` gives buy grids only, `> short_only_threshold (0.2)` gives sell grids only,
  and anything else gives both sides. Grid value is `base_grid_value_pct=0.08` of target, or `max_grid_value_pct=0.15` when |dev| > `max_deviation=0.05`.
  `grid_range=0.002` (or BB(100, 2.0) width if `dynamic_grid_range`), `tp_sl_ratio=0.8`, `interval="1s"`.
- **Doesn't fit** (spot rebalancing with grids). Idea: deviation-zone rebalancing only.

### arbitrage_controller.py
- CEX/DEX arbitrage: `binance SOL-USDT` vs `jupiter/router SOL-USDC`, `min_profitability=0.01`, `delay_between_executors=10`,
  `max_executors_imbalance=1`. **Doesn't fit** (needs multiple venues).

### xemm_multiple_levels.py
- Cross-exchange market making: maker `mexc PEPE-USDT`, taker `binance PEPE-USDT`. Levels `"0.003,10-0.006,20-0.009,30"` (target profitability, amount).
  `min_profitability=0.003`, `max_profitability=0.01`. **Doesn't fit.**

### hedge_asset.py
- Holds a short perp hedge equal to `spot_balance * hedge_ratio` (default `hedge_ratio=0`, `min_notional_size=10`, `cooldown_time=10`).
  **Doesn't fit** (inventory hedging).

### pmm_v1.py / pmm_mister.py (pure market making)
- pmm_v1 replicates legacy PMM: `buy_spreads=sell_spreads="0.01"`, `order_amount=1`, `order_refresh_time=30`, `filled_order_delay=60`,
  `inventory_skew_enabled=False`, `target_base_pct=0.5`, `inventory_range_multiplier=1.0`, with price ceiling/floor -1 (disabled).
- pmm_mister: `buy/sell_spreads="0.0005"`, `target_base_pct=0.5` (min 0.3, max 0.7), `take_profit=0.0001`, `global_take_profit=0.03`,
  `global_stop_loss=0.05` (both disabled by default), `leverage=20`, `executor_refresh_time=30`, and more.
- **Doesn't fit** (order book, sub-minute).

### lp_rebalancer/ (DEX liquidity provision via Gateway). **Doesn't fit.**

### examples/ (basic_order_example, full_trading_example, candles/price/liquidations monitors): API demos, no strategy.

## 2.3 Market-making controllers (`controllers/market_making/`), via `market_making_controller_base.py`

Base defaults: `buy_spreads=sell_spreads="0.01,0.02"`, `executor_refresh_time=300`, `cooldown_time=15`, `leverage=20`, SL 0.03, TP 0.02,
time limit 2700, `position_rebalance_threshold_pct=0.05`.

- **pmm_simple.py**: levels at the configured spreads around mid, each a PositionExecutor with the triple barrier. Doesn't fit.
- **pmm_dynamic.py**: `buy/sell_spreads="1,2,4"` multiplied by `NATR(14)`. Reference price `close*(1 + shift)`, where
  `shift = (0.5*macd_z + 0.5*sign(macdh)) * NATR/2`, `macd_z = -(MACD - mean)/std`, MACD(21, 42, 9). Interval 3m.
  Doesn't fit (MM). The MACD-z skew is a crude mean-reversion tilt.
- **dman_maker_v2.py**: each level is a DCA ladder, `dca_spreads="0.01,0.02,0.04,0.08"`, `dca_amounts="0.1,0.2,0.4,0.8"` (normalised, so
  geometric martingale-like sizing), optional `top_executor_refresh_time`. Doesn't fit.

## 2.4 scripts/

- **v2_funding_rate_arb.py**: tokens `WIF,FET` on `hyperliquid_perpetual,binance_perpetual`. Rates are normalised per second and multiplied
  by 86400 (daily). Enter long on the low-funding venue and short on the high one when `|diff|*86400 >= min_funding_rate_profitability=0.001`
  (0.1%/day). Optionally checks trade profitability after fees. `position_size_quote=100`, `leverage=20`. Exit on PnL plus funding
  `> profitability_to_take_profit=0.01` x size, or when the daily diff `< funding_rate_diff_stop_loss=-0.001`.
  **Doesn't fit** (two exchanges). It confirms that funding carry is a known edge, which supports keeping funding_fade.
- **screener_volatility.py**: 3m candles, `volatility_interval=200`. Ranks pairs by `NATR(200)`, BB(200, 2) width and %B, reporting every 6 h.
  Idea: a **volatility rank filter** to choose which coins rules may trade.
- **simple_pmm.py, simple_xemm.py, simple_vwap.py** (VWAP execution), **xrpl_*, amm_data_feed_example, download_order_book_and_trades,
  candles_example, external_events_example, format_status_example, log_price_example, v2_executors_qa, v2_with_controllers,
  backtest_grid_strike, backtest_pmm_mister**: execution, MM or utility scripts. There are no other directional strategies.

---

# 3. OctoBot-Tentacles (`/home/user/oss-bots/OctoBot-Tentacles/`)

**LICENSE: LGPL-3.0** (GNU Lesser General Public License v3). Porting *ideas* is fine. Copying code into the user's bot
brings LGPL obligations, so reimplementing from these notes is the safer route.

## 3.0 How the scoring works

- Each TA evaluator sets `eval_note` in **[-1, +1]** for one symbol and timeframe. It is `START_PENDING_EVAL_NOTE` when there is no opinion.
- **Sign convention: -1 = bullish/buy, +1 = bearish/sell.** Three places confirm this:
  `InstantMAEvaluator` has the comment "last_price > last_ma_value => sell ? => eval_note > 0", the golden cross returns -1,
  and the GPT evaluator maps "up" to -1. **When porting, use `sig = -eval_note`.**
- Many "momentum" evaluators are actually **contrarian** under this convention: price above the BB/EMA or RSI above 50 gives a positive note,
  which means sell. Only SuperTrend and Golden/Death Cross are clearly trend-following.
- `set_eval_note()` lives in `octobot_evaluators`, which is not in this repo. Upstream it adds to the current note and clips to [-1, 1]
  (from memory, UNCLEAR). This matters for RSIMomentumEvaluator's trend mode, which calls it more than once.
- **Strategy evaluators** (`Evaluator/Strategies/`) read the evaluation "matrix" and output one note per symbol:
  - `SimpleStrategyEvaluator` (`mixed_strategies.py`): a **plain average** of every valid TA note over all configured timeframes, plus
    real-time notes, plus social notes not older than `social_evaluators_notification_timeout=3600` s.
    Config: timeframes `1h, 4h, 1d`, default evaluators `DoubleMovingAverageTrendEvaluator + RSIMomentumEvaluator`, 1000 candles.
  - `TechnicalAnalysisStrategyEvaluator`: a **timeframe-weighted average** of TA notes. JSON weights: `30m:30, 1h:50, 2h:50, 4h:50, 1d:30`
    (`DEFAULT_WEIGHT=50` for timeframes not listed). Same default evaluators.
  - `MoveSignalsStrategyEvaluator`: on each of 30m / 1h / 4h (weights 4 / 3 / 3), `signal` comes from KlingerOscillatorMomentumEvaluator
    and `weight` from BBMomentumEvaluator. A timeframe counts only if `|signal| >= 0.15` **and** `signal*weight > 0` (they agree).
    Then `eval = min(2*signal*weight, 1) * tf_weight * sign`. The final note is the sum divided by total weights (10).
  - `DipAnalyserStrategyEvaluator`: on one timeframe (config `4h`, code default `1h`), if
    `KlingerOscillatorReversalConfirmationMomentumEvaluator` is True, the output is `RSIWeightMomentumEvaluator`'s
    `{price_weight, volume_weight}` dict. Otherwise it is pending.
- **Trading modes** turn the strategy note(s) into orders (section 3.3).

## 3.1 TA evaluators (`Evaluator/TA/`)

Momentum (`momentum_evaluator/momentum.py`):

| Evaluator | Params (defaults) | Rule -> note (remember -1 = buy) | Character |
|---|---|---|---|
| RSIMomentumEvaluator | `period_length=14`, `trend_change_identifier=True`, `short_threshold=70`, `long_threshold=30`. Short averages `[7,5,4,3,2,1]`, long `[40,30,20,15,10]` | Threshold mode: RSI>=70 gives +1, RSI<=30 gives -1, else 0. Trend mode (default): `get_trend` on the RSI (counts whether successive means of the last n values rise). If short trend > 0 > long trend, note -short_trend, and the reverse. Then RSI>50 gives `rsi/200` (+0.25..+0.5), else `(rsi-100)/200` (-0.25..-0.5) | contrarian (overbought means sell) |
| RSIWeightMomentumEvaluator | `period=14`, `slow_eval_count=16`, `fast_eval_count=4`. Default weights: slow threshold 30, fast threshold `[20, price_w 2, volume_w 2]` | If the RSI minimum was just reached (`min_has_just_been_reached(rsi[-5:], 0.95, delay=2)`) and `mean(RSI last 16) < 30` and `mean(RSI last 4) < 20` and RSI now < 20: output `{price_weight: 2, volume_weight: 2}` | dip detector |
| BBMomentumEvaluator | `period_length=20`, std 2 (tulipy bbands) | Above the upper band +1, below the lower -1, otherwise `sign*((close-mid)/half_width)^2` | contrarian |
| EMAMomentumEvaluator | `period_length=21`, `price_threshold_percent=2`, `reverse_signal=False` | close >= EMA*1.02 gives +1, close <= EMA*0.98 gives -1, else 0. `reverse_signal` flips it | contrarian by default |
| ADXMomentumEvaluator | `period_length=14`. Constants `min_adx=7.5`, `neutral_adx=25`, `max_adx=45`. EMA(2) vs EMA(20) for direction | mult = -1 if EMA2<EMA20 else +1. If ADX>25 and ADX is below its 15-bar max: `mult*(ADX-25)/(max-25)`. If ADX is at its max: `mult*min(1, ADX/45)*chance_not_finished`. If ADX<=25: `mult*min(1,(25-ADX)/17.5)` | an uptrend gives a +ve note, i.e. **sell into strength**. UNCLEAR whether intended |
| MACDMomentumEvaluator | 12/26/9 | Shape of the histogram since the last zero-crossings (PatternAnalyser: "W"/"V" when the mean is <0, "M"/"N" when >0). W/V gives -1 (buy), M/N gives +1. Strength = pattern strength (W/M 1, V/N 0.75) x `hist[-1]/extreme_of_current_move` x a move-maturity factor | contrarian (buy at the depth of a negative histogram) |
| KlingerOscillatorMomentumEvaluator | KVO 35/55, signal EMA 13 | `(kvo - ema13(kvo))/std * factor`, where factor = 0.2 before the peak, then 0.5 or 1 after it. Clipped to [-1, 1] | positive volume momentum gives +ve, i.e. sell (contrarian; UNCLEAR whether intended) |
| KlingerOscillatorReversalConfirmation | same | bool: a min of (KVO - signal) just reached within the last <=7 values (`acceptance_window=0.9, delay=1`) | bottom confirmation |

Trend (`trend_evaluator/trend.py`):

| Evaluator | Params | Rule | Character |
|---|---|---|---|
| SuperTrendEvaluator | `factor=3`, `length=10`, `reversals_only=False` | Standard supertrend on HL2 +/- 3*ATR(10) with band ratcheting. Uptrend gives -1 (buy), downtrend +1. With `reversals_only`, only flip bars emit | **trend-following** |
| DeathAndGoldenCrossEvaluator | `fast_length=50`, `slow_length=200`, both `sma` (options EMA/WMA/SMA/LSMA/KAMA/DEMA/TEMA/VWMA) | Only on the cross bar: golden gives -1, death gives +1. Pending otherwise | trend, event-only |
| DoubleMovingAverageTrendEvaluator | `slow_period_length=10`, `fast_period_length=5`, compared against SMA(2) | For N in (5, 10): diff = SMA2 - SMA_N, normalised. mult = +1 if diff>0. Value `min(|norm|*2, 1)` (times a move-maturity factor at the extremes). The note is the mean | price above short MAs gives +ve, i.e. **sell** (contrarian at a ~5-10 bar scale) |
| EMADivergenceTrendEvaluator | `period=50`, `long_value=2`, `short_value=-2` | `diff = close/EMA50*100 - 100`. If diff <= 2 gives -1, elif diff >= -2 gives +1. **Bug/odd:** the ranges overlap, so the output is -1 whenever diff <= 2% and +1 above 2% (binary, contrarian above +2%) | flagged |

Volatility (`volatility_evaluator/volatility.py`):
- StochasticRSIVolatilityEvaluator: `period=14`, `low_level=1`, `high_level=98`. `stochrsi*100 >= 98` gives +1, `<= 1` gives -1, otherwise `stochrsi - 0.5`. Contrarian.

AI (`ai_evaluator/ai.py`):
- GPTEvaluator sends the last `PASSED_DATA_LEN=10` values of the chosen indicator (default: raw close; options EMA/SMA/KAMA/"Hull" (actually maps to kama, a bug)/RSI/DPO)
  with the prompt `"Predict: {up or down} {confidence%} (no other information)"`. "down" gives +1 and "up" gives -1, times confidence/100.
  Confidence >= `min_confidence_threshold` (default 100) is promoted to 100%. Keywords high/medium/low map to 80/50/30.
  **Doesn't fit** (external LLM, not backtestable without stored signals).

Real-time (`Evaluator/RealTime/instant_fluctuations.py`, 1m default):
- InstantFluctuationsEvaluator: compares the last price and volume against averages over `[10,8,6,5,4,3,2,1]`-candle segments with
  user thresholds, then `note = +/-cos(1 - price_trigger*volume_trigger)`. It fires only on a change >= `MIN_TRIGGERING_DELTA=0.15`.
- InstantMAEvaluator: SMA(6), threshold 5%: `note = price/MA - 1` (above the MA means sell). **Doesn't fit** (sub-hour).

Social (`Evaluator/Social/`: Reddit forum, Twitter news, Telegram signal, Google trends): **doesn't fit** (external feeds). Not studied in detail.

## 3.2 Port lines for OctoBot evaluators (remember `sig = -note`)

- **SuperTrendEvaluator** (3, 10): `sig = +1` in an uptrend, -1 in a downtrend (binary). Combine with distance-to-line as in HB supertrend_v1.
  On 4h bars ATR(10) is about 40 h. thr 0.5, keep 0.0, short True, stop 3. Fit **medium-high** (same idea as HB supertrend).
- **BBMomentum** (20, 2): `sig = -sign(z)*min(z^2, 1)` with `z = (close-SMA20)/(2*std20)` on 4h bars (80 h). thr 0.9, keep 0.2. A snapback variant. Fit **medium**.
- **ADXMomentum**: as an *ingredient*, not a rule. ADX(14) on 4h bars as a regime gate: trend and breakout rules only when ADX > 25,
  snapback only when ADX < 20. Fit **medium (idea)**.
- **RSIMomentum / StochRSI / EMAMomentum / EMADivergence / DoubleMA / MACD / Klinger**: contrarian oscillators. As `-note` they
  are snapback variants on slower scales. They are noisy and redundant with snapback_1d. Fit **low** individually.
- **Golden/Death cross** (50/200 SMA): event-only, redundant with trend_7d. Fit **low**.

## 3.3 Trading modes (`Trading/Mode/`)

### daily_trading_mode (`daily_trading.py`, config `DailyTradingMode.json`)
- Producer: `final_eval = mean(strategy notes)`. With `delta_risk = 0.2 * trader.risk` (risk is the user's setting in 0..1; its value is UNCLEAR here):
  `< -0.85+d` gives VERY_LONG, `< -0.25+d` LONG, `< 0.25-d` NEUTRAL, `< 0.85-d` SHORT, otherwise VERY_SHORT.
  Orders are sent only when the **state changes**, and NEUTRAL leaves existing orders alone.
  Any other new state cancels open orders and creates new ones.
- Consumer:
  - VERY_LONG: market buy.
  - LONG: limit buy at `price*factor` with `factor` in [0.98, 0.995] (closer to market for a stronger note or higher risk).
  - SHORT: limit sell in [1.005, 1.02], plus a stop-loss order at `price*[0.95..0.99]` (`use_stop_orders: true`).
  - VERY_SHORT: market sell.
  - Quantity: limit `0.1 + (|note| + risk*0.2)*0.4`, i.e. 10-90% of available; market 30-100%, scaled by the current holding ratio.
  - On futures, SHORT/VERY_SHORT open shorts.
- `target_profits_mode` (default false): TP `5`% and SL `2.5`% chained to the entries. `close_to_current_price_difference 0.005`,
  `max_currency_percent 100`.
- Idea for the user: **a 5-state banded mapping from a continuous score to size**: small size near the threshold and full size at
  |score| > 0.85. Their bot uses a binary thr/k instead.

### signal_trading_mode (`signal_trading.py`)
- A subclass of DailyTradingMode that requires `MoveSignalsStrategyEvaluator` (Klinger x BB on 30m/1h/4h).
  Config: `use_stop_orders true`, `close_to_current_price_difference 0.02`. **Low fit** (30m and 1h inputs, noisy).

### dca_trading_mode (`dca_trading.py`)
- `trigger_mode`: "Time based" (default: buy every `minutes_before_next_buy=10080`, one week, `buy_order_amount "50q"`) or
  "Maximum evaluators signals based": VERY_LONG only when **all** strategy notes == -1 exactly, and VERY_SHORT when all == +1.
  **Sell-side entries are ignored** ("SELL entry side not supported").
- Entry limit offset default 5% (`DEFAULT_ENTRY_LIMIT_PRICE_MULTIPLIER=0.05`). Optional secondary entries (count 0 by default) at the same 5% steps.
  Exit limit `exit_limit_orders_price_percent=5`. Stop loss default 2x the entry multiplier (10%), `use_stop_losses false`.
  `cancel_open_orders_at_each_entry true`, `max_asset_holding_percent 100`.
- **Doesn't fit** (long-only accumulation). Idea: **unanimity gating** (enter only when every component agrees at full strength).

### dip_analyser_trading_mode (`dip_analyser_trading.py`)
- Gets `{price_weight, volume_weight}` from DipAnalyserStrategy (RSI dip + Klinger bottom confirmation, 4h in config).
- Buy: limit at `price*0.995`. Quantity = `market_qty * {light 0.5 | medium 0.7 | heavy 1.0}[volume_weight]` (JSON; the code defaults are
  0.4/0.7/1) x `risk_multiplier = 1 + (risk-0.5)*0.2`, capped by holdings logic (`SOFT_MAX_CURRENCY_RATIO=0.33`, `DEFAULT_FULL_VOLUME=0.5`).
- When the buy fills: `sell_orders_count=3` limit sells spread linearly up to `buy_price*{1.04 | 1.07 | 1.10}[price_weight]`.
  `stop_loss_multiplier=0` (no stop) by default.
- The default RSIWeight output is (2, 2), which means volume 0.7 and a top target of +7%.
- Long only. Port idea: a "capitulation dip" long trigger on 4h bars:
  `sig = (rsi14_4h < 20) & (rsi14.rolling(16).mean() < 30) & (rsi14.rolling(4).mean() < 20) & rsi_turning_up`, as a 0/1 or scaled
  by `(30 - rsi16mean)/10`. thr 0.5, keep 0, short False. **Laddered take-profits** (+2.3/+4.7/+7%) are an exit idea the engine lacks.
- Fit: **low-medium**. Rare events on 10 coins; probably snapback_1d_strong already covers it.

### grid_trading_mode / staggered_orders_trading_mode
- Grid: per-pair `flat_spread`/`flat_increment` (e.g. BTC/USDT 2000/1000), `buy_orders_count=sell_orders_count=25`, optional
  `enable_trailing_up/down`, `funds_redispatch_interval 24`. It subclasses StaggeredOrdersTradingMode.
- Staggered: `mode` in {neutral (multiplier 0.3), mountain, valley, sell slope, buy slope, flat} shapes order sizes across levels.
  Config examples: `spread_percent 6`, `increment_percent 3`, `lower_bound`/`upper_bound`, `operational_depth 100`.
- **Doesn't fit** (resting-order grids).

### market_making_trading_mode
- `asks_count=3`, `bids_count=3`, `min_spread=2`, `max_spread=10` (percent of price, per the input title), `reference_exchange "local"`.
  **Doesn't fit.**

### index_trading_mode
- Rebalances to `index_content` weights every `refresh_interval=1` day when a holding drifts beyond `rebalance_trigger_min_percent=5`
  (quote asset 10%). **Doesn't fit** (spot index). Idea: a **drift-band rebalance** of position sizes instead of the user's `RESIZE_MIN=0.5`.

### arbitrage_trading_mode
- `minimal_price_delta_percent 0.25`, `portfolio_percent_per_trade 25`, `stop_loss_delta_percent 0.1`, multiple exchanges. **Doesn't fit.**

### trading_view_signals / remote_trading_signals / blank
- Execute external webhook or remote signals. **Doesn't fit** (no strategy logic).

---

# 4. Shortlist for the user's bot (4-hourly decisions, 1-5 day holds, 10-coin perps)

1. **Triple-barrier exits** (HB position executor): add optional `tp`, `trail=(activation, delta)` and `max_hours` to cfg, in daily-vol units
   (vol-scaled as in `new_instance_with_adjusted_volatility`). Test on breakout_7d and snapback_1d. Snapback in particular should
   gain from a time limit of about 24-48 h.
2. **Asymmetric breakout exit** (Jesse Donchian/Turtle): breakout_7d with a negative `keep` (-0.5..-1.0) to hold until the opposite side of the
   channel, plus the optional 1200 h (50-day) SMA filter from Donchian.
3. **Trend-filtered snapback** (Connors RSI2): take snapback_1d only in the direction of the long trend (`sign(ma168)` or a 50-day SMA).
4. **Residual mean reversion vs BTC or the basket** (HB stat_arb): `-z` of the OLS residual of cumulative returns over 168-720 h, thr 2.
5. **Supertrend pullback** (HB supertrend_v1 / OctoBot SuperTrend): trend direction, entering only when price is near the trailing line.
6. **BB %B snapback with MACD-turn confirmation** (HB bollinger_v1 / macd_bb_v1): a different normalisation (100 h mean) plus falling-knife protection.
7. **ADX regime gate** (MAGen / OctoBot ADX): trend rules only when ADX > ~25, mean reversion when < ~20.
8. **Dual Thrust daily-open breakout**: a cheap new breakout flavour anchored to the UTC day open.
9. **Multi-horizon weighted score** (OctoBot TechnicalAnalysisStrategyEvaluator 30/50/50/50/30 weights, DailyTradingMode 5-state bands):
   combine ch72/ch168/ch336 or r72/r168 into one score and scale size by |score| instead of using a binary threshold.
10. **Vol-normalised unit sizing and pyramiding** (Turtle: 1% risk / ATR, add at +0.5N up to 4 units): the bot already vol-sizes,
    but pyramiding is new. It needs engine support.

**Clearly unsuitable:** all market making (HB pmm_simple/pmm_dynamic/dman_maker_v2/pmm_v1/pmm_mister/xemm, OctoBot market_making),
grids (grid_strike, multi_grid_strike, bollingrid, quantum_grid_allocator, OctoBot grid and staggered), arbitrage (HB arbitrage_controller,
funding-rate arb script, OctoBot arbitrage), hedge_asset, lp_rebalancer, external-signal feeds (ai_livestream, GPTEvaluator, social
evaluators, TradingView/remote modes), time-based DCA and index rebalancing, and the 1-minute real-time evaluators.

Not covered: `/home/user/oss-bots/freqtrade-strategies/` (out of scope for this note).
