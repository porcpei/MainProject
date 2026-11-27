# Freqtrade community strategies: catalogue

Source: `/home/user/oss-bots/freqtrade-strategies` (commit `f3340ce`, 2026-09-08). Read-only review; no code was run.

- **License: GNU GPL v3** (`LICENSE`). Re-implementing an *idea* (e.g. "triple Supertrend agreement") in your own code is fine. Copying code into `crypto-bot` makes that code a GPLv3 derivative, which matters only if you distribute it. One file (`Bandtastic.py`) also declares `__license__ = "MIT"` in its header.
- 69 `.py` files: 68 strategies plus 1 legacy hyperopt class (`user_data/hyperopts/GodStraHo.py`).
  - `user_data/strategies/`: 27 top-level
  - `berlinguyinca/`: 30
  - `futures/`: 7
  - `lookahead_bias/`: 4, flagged by the repo's own `readme.md` as having lookahead bias
- The README says these are "starting points", with no backtest claims.

## How to read this

**Conventions**
- Paths are relative to `user_data/strategies/` unless noted.
- "L" means long-only and "L/S" means `can_short = True`. Several files in `futures/` emit `enter_short` without setting `can_short`; Freqtrade defaults that to False, so those shorts would never trade. This is flagged per entry.
- Default TA-Lib periods when the code omits them:
  - RSI, MFI, CCI, CMO, ADX, +DI/-DI, ATR, MOM: 14
  - MACD 12/26/9; SAR accel 0.02 / max 0.2
  - STOCH 5/3/3; STOCHF fastk 5 / fastd 3
  - qtpylib `awesome_oscillator`: SMA 5/34 of the median price
- `minimal_roi` keys are minutes since entry, and values are the profit that triggers an exit. Freqtrade stops are fixed fractions; your bot's are in daily-vol units. For reference, a -5% stop is roughly 1.5 to 2 daily vols on BTC and about 1 on DOGE or SOL.
- Many files have `buy_params`/`sell_params` dicts. These override the `*Parameter(default=...)` values, so the effective values quoted below are the dict values.

**Port notes refer to your `intraday.py` engine**
- A rule is a time x coin signal. The engine goes long the top-k with signal > `thr` and shorts the bottom-k with signal < -`thr`.
- It holds a position while the signal stays beyond `thr * keep` (keep is a fraction of thr; the default is 0.3).
- Signals therefore must be **signed and roughly comparable across coins**: vol-normalised, or bounded like channel_pos.
- Existing features I reference: `r24`/`r72`/`r168` (vol-normalised log returns), `ma24`, `ma168`, `vol_z`, `hi_dist`/`lo_dist`, `xd_*`, `channel_pos(bars, h)`.
- Existing rules already cover the following, so overlaps are called out:
  - 3d/7d momentum
  - 72h/168h channel breakout
  - 1d snapback
  - 7d cross-sectional rotation
  - funding fade

**Fit** means fit for a bot that decides every 4 h, holds 1-5 days, trades 10 coin perps, and is long/short.

---

## Summary table

| # | Strategy | Family | TF | Side | Fit |
|---|---|---|---|---|---|
| 1 | Strategy001 | Trend / MA cross | 5m | L | low |
| 2 | Strategy001_custom_exit | Trend / MA cross | 5m | L | low |
| 3 | InformativeSample | Trend / MA cross (example) | 5m | L | low |
| 4 | Freqtrade_backtest_validation_freqtrade1 | Trend / MA cross (test fixture) | 1h | L | medium |
| 5 | AverageStrategy | Trend / MA cross | 4h | L | medium |
| 6 | ReinforcedAverageStrategy | Trend / MA cross + regime | 4h | L | high |
| 7 | AdxSmas | Trend / MA cross + ADX | 1h | L | low |
| 8 | ADXMomentum | Trend / DMI | 1h | L | medium |
| 9 | AwesomeMacd | Trend / momentum | 1h | L | medium |
| 10 | ASDTSRockwellTrading | Trend / MACD | 5m | L | low |
| 11 | hlhb | Trend / EMA+RSI+ADX | 4h | L | high |
| 12 | Supertrend | Trend / Supertrend x3 | 1h | L | high |
| 13 | MultiMa | Trend / TEMA stack | 4h | L | medium |
| 14 | mabStra | Trend / SMA ratios (degenerate) | 4h | L | low |
| 15 | Simple | Momentum breakout | 5m | L | low |
| 16 | PowerTower | Momentum (toy) | 5m | L | low |
| 17 | TrendRiderStrategy | Multi-signal trend + MTF filters | 1h | L | medium |
| 18 | FAdxSmaStrategy | Futures trend | 1h | L/S | high |
| 19 | FReinforcedStrategy | Futures trend | 5m | L/S | medium |
| 20 | FSupertrendStrategy | Futures trend | 1h | L/S intended (can_short missing) | high |
| 21 | FOttStrategy | Futures trend (OTT) | 1h | L/S intended (can_short missing) | high |
| 22 | TrendFollowingStrategy | Futures trend (EMA20+OBV) | 5m | L/S intended (can_short missing) | medium |
| 23 | FSampleStrategy | Futures RSI/BB sample | 1h | L/S | low |
| 24 | VolatilitySystem | Futures volatility breakout | 1h (3h resample) | L/S | high |
| 25 | Strategy002 | Mean reversion | 5m | L | low |
| 26 | Strategy003 | Mean reversion | 5m | L | low |
| 27 | Strategy004 | Mean reversion (stoch) | 5m | L | low |
| 28 | Strategy005 | Mean reversion + volume spike | 5m | L | low |
| 29 | BbandRsi | Mean reversion (BB+RSI) | 1h | L | medium |
| 30 | Bandtastic | Mean reversion (BB) | 15m | L | low |
| 31 | ClucMay72018 | Mean reversion (BB dip) | 5m | L | low |
| 32 | BinHV45 | Mean reversion (BB dip) | 1m | L | low |
| 33 | CombinedBinHAndCluc | Mean reversion (BinHV45 OR Cluc) | 5m | L | low |
| 34 | BinHV27 | Mean reversion / regime | 5m | L | low |
| 35 | Low_BB | Mean reversion (BB) | 1m | L | low |
| 36 | EMASkipPump | Mean reversion (BB + 12-bar low) | 5m | L | low |
| 37 | CMCWinner | Mean reversion (CCI/MFI/CMO) | 15m | L | low |
| 38 | CCIStrategy | Mean reversion (CCI/CMF) | 1m | L | low |
| 39 | SwingHighToSky | Mean reversion (CCI/RSI) | 15m | L | low |
| 40 | SmoothOperator | Mean reversion (multi-osc) | 5m | L | low |
| 41 | MultiRSI | Mean reversion (multi-TF RSI) | 5m | L | low |
| 42 | Quickie | Pullback in downtrend | 5m | L | low |
| 43 | ReinforcedQuickie | Mean reversion + HTF SMA | 5m | L | low |
| 44 | MACDStrategy | Dip + MACD turn | 5m | L | low |
| 45 | MACDStrategy_crossed | Dip + MACD cross | 5m | L | low |
| 46 | UniversalMACD | Dip band on EMA12/26 ratio | 5m | L | low |
| 47 | TechnicalExampleStrategy | CMF sign (example) | 5m | L | low |
| 48 | TDSequentialStrategy | Exhaustion count (TD 9) | 1h | L | medium |
| 49 | multi_tf | Multi-TF RSI oversold (example) | 5m | L | low |
| 50 | Scalp | 1m scalper | 1m | L | low |
| 51 | SmoothScalp | 1m scalper | 1m | L | low |
| 52 | ReinforcedSmoothScalp | 1m scalper | 1m | L | low |
| 53 | CofiBitStrategy | 5m scalper | 5m | L | low |
| 54 | GodStra | Genetic / data-mined | 12h | L | low |
| 55 | GodStraHo (hyperopts/) | Hyperopt space, not a strategy | n/a | n/a | n/a |
| 56 | Heracles | Data-mined (Donchian/Keltner) | 4h | L | low |
| 57 | Diamond | Data-mined OHLCV cross (toy) | 5m | L | low |
| 58 | PatternRecognition | Candlestick pattern (data-mined) | 1d | L | low |
| 59 | Zeus | Lookahead-biased | 4h | L | none |
| 60 | GodStraNew | Lookahead-biased | 4h | L | none |
| 61 | DevilStra | Lookahead-biased + per-pair overfit | 4h | L | none |
| 62 | wtc | Lookahead-biased (WaveTrend) | 30m | L | none |
| 63 | HourBasedStrategy | Calendar / hour-of-day | 1h | L | low |
| 64 | AlmgrenChrissStrategy | Execution example (AC slicing) | 15m | L/S | n/a |
| 65 | TWAPStrategy | Execution example (TWAP slicing) | 15m | L/S | n/a |
| 66 | BreakEven | Utility (wind-down) | 5m | L | n/a |
| 67 | DoesNothingStrategy | Skeleton | 5m | L | n/a |
| 68 | FixedRiskRewardLoss | Risk example (ATR R:R stop) | (unset) | L | n/a (idea useful) |
| 69 | CustomStoplossWithPSAR | Risk example (PSAR trailing stop) | 1h | L | n/a (idea useful) |

**Family counts**

| Family | Count |
|---|---|
| Trend / momentum (long-only) | 17 |
| Futures long/short | 7 |
| Mean reversion / oversold bounce | 25 |
| 1m/5m stochastic scalpers | 4 |
| Genetic / data-mined (incl. hyperopt file) | 5 |
| Lookahead-bias set | 4 |
| Calendar | 1 |
| Execution, risk and utility examples | 6 |

---

## A. Trend-following / MA-cross / momentum (long-only)

### 1. Strategy001 (`Strategy001.py`)

- **Setup:** TF 5m. Long-only. Author Gerald Lonlas.
- **Indicators:** EMA 20/50/100; Heikin-Ashi open/close (qtpylib).
- **Entry:** EMA20 crosses above EMA50, AND HA close > EMA20, AND HA candle green (ha_open < ha_close).
- **Exit:** EMA50 crosses above EMA100, AND HA close < EMA20, AND HA red.
  - The exit condition is odd: EMA50 crossing *above* EMA100 is bullish. It looks like a bug, so the exit signal rarely fires.
  - `exit_profit_only=True`, so the signal is only honoured in profit.
- **Risk / ROI:**
  - ROI {0: 5%, 20: 4%, 30: 3%, 60: 1%}; stoploss -10%.
  - The trailing parameters (0.01 / 0.02) are set but `trailing_stop=False`.
- **Notes:** Heikin-Ashi confirmation. Tutorial strategy; fixed-ROI scalper ladder.
- **Port:** score = (EMA20/EMA50 - 1) / vol on 4h bars, optionally gated by HA colour. In practice this is a short-horizon variant of your trend rules, so it adds little.
- **Fit:** low as written (5m, 1% ROI after an hour).

### 2. Strategy001_custom_exit (`Strategy001_custom_exit.py`)

- Near-duplicate of Strategy001 (identical entry, exit, ROI and SL).
- Adds RSI(14) and `custom_exit`: exits when RSI > 70 and profit > 0.
- **Port:** as Strategy001. "RSI > 70 take-profit" is equivalent to `keep` on an RSI-based score. **Fit:** low.

### 3. InformativeSample (`InformativeSample.py`)

- **Setup:** TF 5m. Long-only. Example of `informative_pairs` / `merge_informative_pair`.
- **Indicators:** EMA 20/50/100 on the pair; BTC/USDT 15m close and SMA(20) of the 15m close.
- **Entry:** EMA20 > EMA50 AND BTC 15m close > BTC 15m SMA20.
- **Exit:** EMA20 < EMA50 AND BTC 15m close < its SMA20.
- **Risk / ROI:** same ROI ladder and SL -10% as Strategy001; `exit_profit_only=True`.
- **Notes:** example only. The useful idea is the **BTC regime filter**.
- **Port:** use the BTC trend as a gate (e.g. zero long scores when BTC `ma168` < 0), not as a rule of its own. **Fit:** low as a strategy.

### 4. Freqtrade_backtest_validation_freqtrade1 (`berlinguyinca/…`)

- **Setup:** TF 1h. Long-only. A validation fixture.
- **Rules:** SMA(14) and SMA(28). Enter while SMA14 > SMA28; exit while SMA14 < SMA28.
- **Risk / ROI:** ROI {0: 204%, 20: 202%, 30: 201%, 40: 200%}, i.e. unreachable; stoploss -90%. Pure signal-driven trading.
- **Notes:** a clean always-in MA rule, intended for backtest validation.
- **Port:** score = log(SMA14/SMA28) / vol24 on 1h bars, thr about 1, keep 0, short allowed. This is a 14h/28h trend, faster than your `trend_3d`.
- **Fit:** medium (simple, symmetric, signal-driven), but horizon is about 1 day.

### 5. AverageStrategy (`berlinguyinca/AverageStrategy.py`)

- **Setup:** TF 4h. Long-only.
- **Indicators:** EMA(short) and EMA(long). Hyperopt ranges short 5-20 (default 8) and long 20-120 (default 21). No buy_params, so EMA8/EMA21.
- **Entry:** EMA8 crosses above EMA21, and volume > 0.
- **Exit:** EMA21 crosses above EMA8.
- **Risk / ROI:** ROI {0: 50%}; stoploss -20%. No trailing.
- **Notes:** native 4h. The same core rule is reused in ReinforcedAverageStrategy and FReinforcedStrategy.
- **Port:** on 1h bars EMA8/21 of 4h bars is about EMA32/EMA84 hours. Score = log(EMA32h/EMA84h) / (vol24·√24), thr about 0.5-1, keep 0, short allowed, stop 3. Overlaps `trend_3d`.
- **Fit:** medium.

### 6. ReinforcedAverageStrategy (`berlinguyinca/ReinforcedAverageStrategy.py`)

- **Setup:** TF 4h. Long-only.
- **Indicators:**
  - EMA(8) and EMA(21); BB(20, 2) on close (computed, unused).
  - Resampled 12x TF (4h x 12 = 48h bars) with SMA(50) of the 48h close, roughly a **100-day SMA** (technical `resample_to_interval` / `resampled_merge`).
- **Entry:** EMA8 crosses above EMA21, AND close > 100d SMA (resampled), AND volume > 0.
- **Exit:** EMA21 crosses above EMA8.
- **Risk / ROI:** ROI {0: 50%}; stoploss -20%. The trailing values (0.01 / 0.02) are set but `trailing_stop=False`. `exit_profit_only=False`.
- **Notes:** higher-timeframe regime filter via resampling. Duplicate core of AverageStrategy.
- **Port:** score = sign-preserving EMA32h/EMA84h gap (as in #5) multiplied by a regime gate. Gate: allow longs only if close > SMA(2400h), and shorts only if close < SMA(2400h). thr about 0.5, keep 0, stop 3.
- **Fit:** high. 4h-native, multi-day holds, with an obvious symmetric short version.

### 7. AdxSmas (`berlinguyinca/AdxSmas.py`)

- **Setup:** TF 1h. Long-only.
- **Indicators:** ADX(14); SMA(3) and SMA(6).
- **Entry:** ADX > 25 AND SMA3 crosses above SMA6.
- **Exit:** ADX < 25 AND SMA6 crosses above SMA3.
- **Risk / ROI:** ROI {0: 10%}; stoploss -25%.
- **Port:** a 3h/6h MA cross is noise at a 4h decision cadence. If ported, use (SMA12h/SMA24h - 1)/vol gated by ADX > 25.
- **Fit:** low.

### 8. ADXMomentum (`berlinguyinca/ADXMomentum.py`)

- **Setup:** TF 1h. Long-only. `startup_candle_count` 20.
- **Indicators:** ADX(14); +DI(25) and -DI(25); MOM(14); SAR (unused).
- **Entry:** ADX > 25, AND MOM14 > 0, AND +DI > 25, AND +DI > -DI.
- **Exit:** ADX > 25, AND MOM14 < 0, AND -DI > 25, AND +DI < -DI.
- **Risk / ROI:** ROI {0: 1%}, so it exits at +1%. Stoploss -25%.
- **Notes:** the 1% ROI makes the backtest a scalper. The signal itself is a classic DMI trend filter.
- **Port:** score = (+DI - -DI)/(+DI + -DI) x 1[ADX > 25], computed on 4h bars (or 1h with period about 56). Symmetric, so it shorts naturally. thr about 0.3, keep 0, stop 3.
- **Fit:** medium.

### 9. AwesomeMacd (`berlinguyinca/AwesomeMacd.py`)

- **Setup:** TF 1h. Long-only.
- **Indicators:** MACD 12/26/9; Awesome Oscillator (5/34 SMA of the median price); ADX(14) (unused).
- **Entry:** MACD > 0, AND AO > 0, AND AO.shift(1) < 0 (AO zero-cross up).
- **Exit:** MACD < 0, AND AO < 0, AND AO.shift(1) > 0.
- **Risk / ROI:** ROI {0: 10%}; stoploss -25%.
- **Port:** score = AO / ATR (vol-normalised), gated by sign(MACD) agreeing. On 1h bars, scale periods x4 (SMA 20/136) for a multi-day horizon. thr about 1, keep 0.
- **Fit:** medium.

### 10. ASDTSRockwellTrading (`berlinguyinca/ASDTSRockwellTrading.py`)

- **Setup:** TF 5m. Long-only.
- **Rules:** MACD 12/26/9. Entry: MACD > 0 AND MACD > signal. Exit: MACD < signal.
- **Risk / ROI:** ROI {0: 5%, 20: 4%, 30: 3%, 60: 1%}; stoploss -30%.
- **Port:** MACD-hist / price / vol as a score. This is a subset of AwesomeMacd/hlhb; nothing new.
- **Fit:** low.

### 11. hlhb (`hlhb.py`)

- **Setup:** TF 4h. Long-only. The "Huck Loves Her Bucks" forex system (babypips link in the docstring).
- **Indicators:**
  - RSI(10) on `price='hl2'`. Note the column named `hl2` is actually (close + open)/2, a mislabel.
  - EMA(5), EMA(10), ADX(14).
- **Entry:** RSI crosses above 50, AND EMA5 crosses above EMA10, AND ADX > 25, AND volume > 0. Both crosses must happen on the same candle.
- **Exit:** RSI crosses below 50, AND EMA5 crosses below EMA10, AND ADX > 25.
- **Risk / ROI:**
  - ROI {0: 62.25%, 703: 21.87%, 2849: 3.63%, 5520: 0}; stoploss -32.11%.
  - Trailing on: +1.17% trail activating at +1.86% (`trailing_only_offset_is_reached=True`).
  - `ignore_roi_if_entry_signal=True`. `position_stacking = "True"` is set but is not a Freqtrade attribute.
- **Notes:** native 4h; holds of about 2-4 days implied by the ROI table.
- **Port:**
  - On 1h bars use EMA20h/EMA40h and RSI(40h).
  - Score = 0.5·(EMA20h/EMA40h - 1)/vol + 0.5·(RSI - 50)/10, gated by ADX(56h) > 25.
  - Settings: thr about 1, keep 0, short allowed, stop 3.
  - The same-candle double-cross is too sparse; use levels, not crosses.
- **Fit:** high (timeframe and hold length match; symmetric).

### 12. Supertrend (`Supertrend.py`)

- **Setup:** TF 1h. Long-only. Author @juankysoriano. Parameters come from `hyperopt --hyperopt-loss ShortTradeDurHyperOptLoss --timerange=20210101-`.
- **Indicators:** `technical.indicators.supertrend` (`ftt.supertrend`, direction only). Six instances, given as (multiplier, ATR period):
  - Buy set: (4, 8), (7, 9), (1, 8).
  - Sell set: (1, 16), (3, 18), (6, 18).
  - Hyperopt ranges: multiplier 1-7, period 7-21. All combinations are precomputed (a heavy `populate_indicators`).
- **Entry:** all three buy-set Supertrends are "up", and volume > 0.
- **Exit:** all three sell-set Supertrends are "down", and volume > 0.
- **Risk / ROI:**
  - ROI {0: 8.7%, 372: 5.8%, 861: 2.9%, 2221: 0}; stoploss -26.5%.
  - Trailing on: +5% trail after +14.4%, `only_offset=False`.
  - `startup_candle_count` 199.
- **Notes:** the hyperopted parameters were chosen with a short-duration loss, so treat them as overfit. The *structure* (agreement of several ATR trailing bands) is robust and well known.
- **Port:**
  - Score = mean of three Supertrend directions (±1), with periods scaled to 4h-ish: e.g. ATR 32/40/72h with multipliers 2/3/4. Range -1..+1.
  - Settings: thr 0.9 (all agree), keep 0.3 (hold while at least 2 of 3 agree), short allowed, stop 3.
  - Continuous alternative: (close - median Supertrend line)/ATR.
- **Fit:** high.

### 13. MultiMa (`MultiMa.py`)

- **Setup:** TF 4h. Long-only. Author @Mablue.
- **Indicators:** TEMA(n) for every n = count·gap with count < 20 and gap < 100.
- **Entry (buy_params `buy_ma_count` 4, `buy_ma_gap` 15):**
  - The loop compares TEMA(m·15) < TEMA((m-1)·15) for m = 0..3, skipping keys ≤ 1.
  - Effective conditions: TEMA30 < TEMA15 AND TEMA45 < TEMA30, i.e. a bullish stack TEMA15 > TEMA30 > TEMA45.
- **Exit (`sell_ma_count` 12, `sell_ma_gap` 68):** OR over m = 2..11 of TEMA(68m) > TEMA(68(m-1)). Any longer TEMA above the next shorter one triggers the exit, with periods 68..748 bars on 4h, which needs about 125 days of history.
- **Risk / ROI:** ROI {0: 52.3%, 1553: 12.3%, 2332: 7.6%, 3169: 0}; stoploss -34.5%. No trailing.
- **Notes:** the file reports 18 trades in its hyperopt result, so it is heavily overfit.
- **Port:** score = number of correctly ordered pairs in a TEMA/EMA ladder (e.g. 15/30/45/60 bars of 4h), scaled -1..+1. thr 0.9, keep 0.3, short allowed.
- **Fit:** medium.

### 14. mabStra (`mabStra.py`)

- **Setup:** TF 4h. Long-only. @Mablue.
- **Indicators:** SMA(7) "mojo", SMA(14) "fast", SMA(28) "slow". No buy_params, so the defaults apply.
- **Entry:** 0.29497 < SMA7/SMA14 < 2.25446 AND 0.29497 < SMA14/SMA28 < 2.25446. Ratios sit near 1, so this is **true almost always**.
  - The `buy_div_max` default 2.25446 is outside its own range (0, 2).
- **Exit:** 2.81436 < SMA14/SMA7 < 1.54593 and the same for SMA28/SMA14. Min is greater than max, so it **never fires**.
- **Risk / ROI:** ROI {0: 59.8%, 644: 16.6%, 3269: 11.5%, 7289: 0}; stoploss -12.8%.
- **Notes:** as shipped it is buy-every-candle plus the ROI ladder (degenerate). The file says "DO NOT USE IT WITHOUT HYPEROPT".
- **Port:** doesn't fit (no real signal). **Fit:** low.

### 15. Simple (`berlinguyinca/Simple.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** MACD 12/26/9; RSI(7); BB(12, 2) on close.
- **Entry:** MACD > 0, AND MACD > signal, AND BB upper rising (upper > upper.shift(1)), AND RSI7 > 70. This is a momentum-burst entry.
- **Exit:** RSI7 > 80.
- **Risk / ROI:** ROI {0: 1%}; stoploss -25%.
- **Port:** a short-horizon burst; your `r24` covers it. **Fit:** low.

### 16. PowerTower (`PowerTower.py`)

- **Setup:** TF 5m. Long-only (`can_short=False`). @Mablue.
- **Entry:** close > close.shift(2)^3.849, AND close.shift(1) > close.shift(3)^3.849, AND close.shift(2) > close.shift(4)^3.849.
- **Exit:** any of the same three comparisons with "<" and power 3.798.
- **Why it is a toy:** raising a *price* to a power is scale-dependent. For prices > 1 the entry is essentially never true; for prices < 1 it is almost always true.
- **Risk / ROI:** ROI {0: 21.3%, 39: 4.8%, 56: 2.9%, 159: 0}; stoploss -28.8%.
- **Port:** doesn't fit (meaningless across coins). **Fit:** low.

### 17. TrendRiderStrategy (`TrendRiderStrategy.py`)

**Setup**
- TF 1h. Long-only (`can_short=False`), leverage 1. `startup_candle_count` 210. Hyperopted 2026-03-23 on 5 pairs.

**Indicators**
- EMA 5..30, 50, 200; RSI 10..20 (`rsi_period`=16 is used).
- ADX/+DI/-DI(14); MACD 12/26/9; BBANDS(20, 2) with bb_width and its SMA(50).
- Volume ratio = volume / EMA20(volume); OBV and its EMA(20); ATR(14) (computed, unused).
- `is_bull` = close > EMA200 and EMA50 > EMA200.

**Informative data (higher timeframes and BTC)**
- 4h: EMA50/200, RSI14, ADX, is_bull.
- 1d: EMA200.
- BTC/USDT:USDT 1h: EMA50/200, RSI14, is_bull.
- Fear & Greed is hard-coded to 50 and funding to 0 (placeholders), so those filters do nothing.

**Effective parameters (buy_params)**
- ema_fast 9, ema_slow 16, rsi_period 16.
- rsi_pullback 30-65, rsi_bounce 35, adx_threshold 18, volume_factor 0.7. Note 0.7 is below its own range of 1.0-2.5.
- rsi_exit 78.

**Six OR-ed long entries.** All six also require volume > 0 and BTC 1h RSI > 35.
1. **trend_pullback:**
   - is_bull, plus low ≤ EMA16·1.02 with close > EMA16 and a green candle.
   - 30 < RSI16 < 65 and RSI16 < 70; ADX > 18; volume ratio > 0.7.
   - +DI > -DI; OBV > OBV EMA20; close > daily EMA200.
2. **ema50_bounce:**
   - is_bull, plus low ≤ EMA50·1.01 with close > EMA50 and a green candle.
   - 30 < RSI16 < 50; ADX > 20; volume ratio > 1.0; MACD hist rising.
3. **rsi_bounce:**
   - close > EMA200; RSI16 crosses up through 35 (prev < 35, now > 35).
   - close > BB lower; green candle; volume ratio > 0.8; OBV > OBV EMA.
4. **ema_crossover:**
   - EMA9 crosses above EMA16; 40 < RSI16 < 75; close > EMA200; volume ratio > 0.5.
5. **bb_bounce:**
   - close ≤ BB lower·1.005; green candle; RSI16 < 45; volume ratio > 0.7; ADX > 18.
6. **macd_reversal:**
   - MACD hist crosses above 0; close > EMA50 and EMA200; 40 < RSI16 < 60.
   - ADX > 15; volume ratio > 0.8.

**`confirm_trade_entry`**
- Builds a 0-17.5 confidence score from RSI zone, ADX, volume, MACD, OBV, BTC RSI, 4h trend, BB position, DI spread, F&G and funding, mapped to 1-10.
- Rejects the entry if the score is < 6 in a "Bear" regime, or < 5 otherwise.

**Exits**
- Signal exits:
  - RSI16 > 78.
  - EMA9 crosses below EMA16 with MACD hist < 0 and RSI16 > 50.
  - close crosses below EMA200·0.99 (prev close ≥ EMA200).
  - close < EMA200·0.995 with RSI16 > 72 and MACD hist falling.
- `custom_exit` time cascade:
  - after 2h, exit if profit < -1.5%;
  - after 4h, if < 0;
  - after 8h, if < +0.5%;
  - after 16h, if < +1%;
  - **hard exit at 24h**.

**Risk / ROI**
- ROI {0: 22.9%, 124: 13.6%, 290: 4.4%, 764: 0}; stoploss -6% (`use_custom_stoploss=False`).
- Trailing: 3% trail after +5%, `only_offset=True`.
- Protections:
  - CooldownPeriod 20 candles.
  - StoplossGuard: 3 stops in 720 candles locks all pairs for 60.
  - MaxDrawdown: 10% over 1440 candles locks for 300, with trade_limit 5.

**Notes**
- The richest file in the repo, but it is a kitchen sink with many free parameters.
- The 24h hard exit is incompatible with 1-5 day holds.
- Reusable pieces:
  - the **BTC-regime filter** (BTC RSI > 35 / BTC EMA50 > EMA200);
  - the **daily EMA200 filter**;
  - the **"cut losers early" time cascade**;
  - portfolio-level protections such as a drawdown circuit-breaker.

**Port**
- Don't port as a rule. Borrow the filters:
  - Gate long scores of any trend rule by BTC above its 200-day EMA, and mirror that for shorts.
  - Add a "no progress after N decisions, exit" option to your engine.

**Fit:** medium (as a source of filters).

---

## B. Futures examples (long/short)

### 18. FAdxSmaStrategy (`futures/FAdxSmaStrategy.py`)

- **Setup:** TF 1h. L/S (`can_short=True`). `startup_candle_count` 14.
- **Indicators:** ADX(14); SMA(12); SMA(48). Defaults apply; hyperopt ranges adx 4-24, sma_short 4-24, sma_long 12-175.
- **Entry long:** ADX14 > 30 AND SMA12 crosses above SMA48.
- **Entry short:** ADX14 > 30 AND SMA12 crosses below SMA48.
- **Exit (both sides):** ADX14 < 30. Note it uses `pos_entry_adx`; `pos_exit_adx` is defined but unused.
- **Risk / ROI:**
  - ROI {0: 5%, 30: 10%, 60: 7.5%}. Non-monotone and odd; effectively take profit at +5% within 30 min, else +7.5% after an hour.
  - Stoploss -5%. No trailing.
- **Notes:** a clean, symmetric trend rule. The ADX exit means "leave when the trend fades".
- **Port:**
  - Score = log(SMA12/SMA48)/(vol24·√12), gated by ADX(14) > 30 (or ADX on 4h).
  - Settings: thr about 0.5-1, keep 0.3 or keep 0 plus an ADX gate on holding, short allowed, stop 3.
  - Drop the ROI ladder.
- **Fit:** high.

### 19. FReinforcedStrategy (`futures/FReinforcedStrategy.py`)

- **Setup:** TF 5m. L/S. This is the futures version of ReinforcedAverageStrategy.
- **Indicators:**
  - ADX(14), EMA(8), EMA(21); BB(20, 2) (unused).
  - Resample 12x5m = 60m, with SMA(50) of hourly closes (about 50h).
- **Entry long:** close > resampled SMA50h AND EMA8 crosses above EMA21.
- **Entry short:** close < SMA50h AND EMA8 crosses below EMA21.
- **Exit (both):** ADX14 < 30.
- **Risk / ROI:** ROI {0: 5%, 30: 10%, 60: 7.5%}; stoploss -5%.
- **Notes:** a 5m version, so the horizon is far too short. Same structure as #6.
- **Port:** use #6's port (4h EMA8/21 with long-SMA regime), symmetric. **Fit:** medium (the idea is high; the 5m params are not).

### 20. FSupertrendStrategy (`futures/FSupertrendStrategy.py`)

- **Setup:** TF 1h. Intended L/S, **but `can_short` is not set**, so Freqtrade would ignore `enter_short`.
- **Indicators:** the same six Supertrends and the same buy_params/sell_params as Supertrend (#12): buy (4, 8), (7, 9), (1, 8); sell (1, 16), (3, 18), (6, 18).
- **Entry long:** all three buy-set Supertrends "up".
- **Entry short:** all three sell-set Supertrends "down".
- **Exit long:** sell-set ST(3, 18) is "down". **Exit short:** buy-set ST(7, 9) is "up".
- **Risk / ROI:**
  - ROI {0: 10%, 30: 75%, 60: 5%, 120: 2.5%}. The 75% is almost certainly a typo for 7.5%.
  - Stoploss -26.5%; trailing 5% after +10%, `only_offset=False`. `startup_candle_count` 18.
- **Notes:** near-duplicate of Supertrend with a symmetric short side and single-band exits, which is the better exit design.
- **Port:** same as #12, with the asymmetric entry/exit bands: enter on 3/3 agreement, exit when a single slower band flips (that is your `keep`). thr 0.9, keep 0.3, short allowed.
- **Fit:** high.

### 21. FOttStrategy (`futures/FOttStrategy.py`)

- **Setup:** TF 1h. Intended L/S, **but `can_short` is not set**.
- **Indicator: OTT (Optimized Trend Tracker, Anıl Özekşi).**
  - VAR is a VIDYA-style adaptive MA: VAR_t = α·|CMO9|·close + (1 - α·|CMO9|)·VAR_{t-1}, with α = 2/(2+1) and CMO over 9 bars.
  - Long stop = VAR·(1 - 1.4%) ratcheting up; short stop = VAR·(1 + 1.4%) ratcheting down.
  - The direction flips when VAR crosses a stop.
  - MT = active stop; OTT = MT·(200 ± 1.4)/200; then **OTT is shifted 2 bars**.
  - Also uses ADX(14).
- **Entry long:** VAR crosses above OTT. **Entry short:** VAR crosses below OTT.
- **Exit (both):** ADX > 60 (exit on trend exhaustion).
- **Risk / ROI:** ROI {0: 10%, 30: 75% (typo?), 60: 5%, 120: 2.5%}; stoploss -26.5%; trailing 5% after +10%.
- **Notes:**
  - The implementation is O(n²): pandas loops nested inside `for i in df["UD"]`.
  - The ratchet loops are written oddly (they re-run vectorised assignments n times). Results are probably close to the reference OTT but unverified.
  - The parameter comment was copy-pasted from Supertrend.
- **Port:**
  - Score = (VAR/OTT - 1)/(vol24·√24) on 1h bars, or simply sign(VAR - OTT).
  - Raise the 1.4% band to about 2-3 daily vols for multi-day holds.
  - Settings: thr about 0.5, keep 0, short allowed.
- **Fit:** high (trailing-band trend follower; symmetric).

### 22. TrendFollowingStrategy (`futures/TrendFollowingStrategy.py`)

- **Setup:** TF 5m. Intended L/S, **but `can_short` is not set**.
- **Indicators:** OBV; "trend" = EMA(20) of close (pandas ewm, `adjust=False`).
- **Entry long:** close crosses above EMA20 (prev close ≤ prev EMA) AND OBV > OBV.shift(1).
- **Entry short:** close crosses below EMA20 AND OBV < OBV.shift(1).
- **Exit long:** close crosses below EMA20 AND OBV > OBV.shift(1). The OBV-rising requirement on a long exit looks like a copy bug.
- **Exit short:** mirror image.
- **Risk / ROI:** ROI {0: 15%, 30: 10%, 60: 5%}; stoploss -26.5%; trailing 5% after +10%.
- **Port:** score = log(close/EMA(n))/vol with n about 72-168h, plus OBV slope agreement. Very close to your `ma168`-style trend. **Fit:** medium.

### 23. FSampleStrategy (`futures/FSampleStrategy.py`)

- **Setup:** TF 1h. L/S. Freqtrade's sample strategy adapted to futures. `startup_candle_count` 30.
- **Indicators used:** RSI(14); TEMA(9); BB(20, 2) on the typical price. Computed but unused: ADX, STOCHF, MACD, MFI, SAR, HT_SINE, bb_percent, bb_width.
- **Entry long:** RSI crosses above 30, AND TEMA ≤ BB mid, AND TEMA rising, AND volume > 0.
- **Entry short:** RSI crosses above 70, AND TEMA > BB mid, AND TEMA falling.
- **Exit long:** identical to the short-entry condition. **Exit short:** identical to the long-entry condition.
- **Risk / ROI:** ROI {0: 100%} (disabled); stoploss -5%.
- **Port:** symmetric RSI(14) mean reversion: score = (50 - RSI)/10 (positive means long), with a TEMA-turn confirmation. Overlaps `snapback_1d`. **Fit:** low.

### 24. VolatilitySystem (`futures/VolatilitySystem.py`)

- **Setup:** TF 1h. L/S (`can_short=True`), leverage 2.0. Based on TradingView script 3hhs0XbR (Wilder's Volatility System).
- **Indicators:** price resampled to 180 min (3h), then:
  - atr = ATR(14 on 3h bars) × 2.0;
  - close_change = 3h close.diff();
  - both merged back to 1h with ffill (technical `resampled_merge`).
- **Entry long:** close_change > atr.shift(1). **Entry short:** -close_change > atr.shift(1).
  - The shift is 1h on the merged frame.
  - The signal stays on for the whole 3h block (the comment notes this).
- **Exit:** exit_short when enter_long, and exit_long when enter_short. Stop-and-reverse only.
- **Risk / ROI:** ROI {0: 10000%} and stoploss -100%, both disabled.
- **Sizing:**
  - `custom_stake_amount` puts 50% of stake on the first entry.
  - `adjust_trade_position` adds the same stake again once on a fresh same-direction signal (max 2 entries, at least 1 candle after the last order).
- **Notes:** always-in reversal system with pyramiding; no fixed TP/SL.
- **Port:**
  - Score = (close_t - close_{t-H}) / (2·ATR14 at H-hour bars), with H scaled up for a multi-day horizon (e.g. H = 12h or 24h).
  - This is a vol-normalised impulse, very close to your `r12`/`r24` but measured against ATR.
  - Settings: thr 1.0, keep 0 or negative (stay in until the opposite impulse), short allowed, no stop.
- **Fit:** high (symmetric, impulse-following, simple). The overlap with `trend_3d` should be checked.

---

## C. Mean reversion / oversold bounce (long-only)

**Common caveat for this family:** almost all of these are 1m/5m/15m dip-buyers with 1-5% ROI ladders and tight or very loose fixed stops. They don't fit a 4h decision cadence as written. The portable idea is "signed oversold z-score". Your `snapback_1d` (-r24) already captures it, so these add at most filters: BB z-score, MFI, CCI, a volume-spike gate.

### 25. Strategy002 (`Strategy002.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** STOCH slowk (5, 3, 3); RSI(14); fisher_rsi = tanh(0.1·(RSI - 50)); BB(20, 2) on the typical price; SAR; CDLHAMMER.
- **Entry:** RSI < 30, AND slowk < 20, AND close < BB lower, AND CDLHAMMER == 100 (hammer candle).
- **Exit:** SAR > close AND fisher_rsi > 0.3 (i.e. RSI > about 53.1).
- **Risk / ROI:** ROI {0: 5%, 20: 4%, 30: 3%, 60: 1%}; stoploss -10%; `exit_profit_only=True`.
- **Port:** oversold plus candle pattern: too sparse and short-horizon. **Fit:** low.

### 26. Strategy003 (`Strategy003.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** MFI(14); STOCHF (5, 3); RSI(14); fisher_rsi; BB lower (20, 2, typical; unused); EMA 5/10/50/100; SAR; SMA(40).
- **Entry:** all of the following:
  - 0 < RSI < 28;
  - close < SMA40;
  - fisher_rsi < -0.94 (RSI < about 32.6, so redundant);
  - MFI < 16;
  - EMA50 > EMA100 OR EMA5 crosses above EMA10;
  - fastd > fastk AND fastd > 0.
- **Exit:** SAR > close AND fisher_rsi > 0.3.
- **Risk / ROI:** same ROI/SL as Strategy002; `exit_profit_only=True`.
- **Port:** "oversold inside an uptrend" (RSI/MFI low while EMA50 > EMA100). On 4h this would be score = -z(close vs SMA) gated by a long-term uptrend. **Fit:** low.

### 27. Strategy004 (`Strategy004.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** ADX(14); ADX(35) "slowadx"; CCI(14); STOCHF(5) fastk/fastd (fastd 3); STOCHF(50) fastk/fastd; EMA(5); mean volume = 12-bar rolling mean of volume.
- **Entry:** all of the following:
  - ADX > 50 OR slowadx > 26;
  - CCI < -100;
  - prev fastk < 20 AND prev fastd < 20;
  - prev slowfastk < 30 AND prev slowfastd < 30;
  - fast stoch crosses up (prev fastk < prev fastd, now fastk > fastd);
  - mean volume > 0.75 (raw units, effectively always true);
  - close > 0.000001.
- **Exit:** slowadx < 25, AND (fastk > 70 OR fastd > 70), AND prev fastk < prev fastd, AND close > EMA5.
- **Risk / ROI:** same ROI ladder; stoploss -10%.
- **Port:** doesn't fit (5m stochastic timing). **Fit:** low.

### 28. Strategy005 (`Strategy005.py`)

- **Setup:** TF 5m. Long-only. Hyperopt params applied.
- **Indicators:** MACD 12/26/9; -DI(14); RSI(14); fisher_rsi and its 0-100 version fisher_rsi_norma; STOCHF; SAR; SMA(40).
- **Entry:** all of the following:
  - close > 0.000002;
  - **volume > 4 × SMA(150) of volume** (a volume spike);
  - close < SMA40;
  - fastd > fastk;
  - RSI > 26;
  - fastd > 1;
  - fisher_rsi_norma < 5 (i.e. RSI < about 27).
  - In other words, an oversold capitulation on a volume spike.
- **Exit (`sell_trigger` "rsi-macd-minusdi"):** RSI crosses above 74, AND MACD < 0, AND -DI > 4.
- **Risk / ROI:** ROI {0: 5%, 20: 4%, 40: 3%, 80: 2%, 1440: 1%}; stoploss -10%; `exit_profit_only=True`.
- **Port:** "capitulation bounce": long if `vol_z` > 2 AND r24 < -2. As a score: -r24 × 1[vol_z > 2], thr about 2.5, keep 0.3, short allowed (blow-off top mirror).
- **Fit:** low as written; the volume-spike gate is a worthwhile filter for `snapback_1d`.

### 29. BbandRsi (`berlinguyinca/BbandRsi.py`)

- **Setup:** TF 1h. Long-only.
- **Indicators:** RSI(14); BB(20, 2) on the typical price.
- **Entry:** RSI < 30 AND close < BB lower. **Exit:** RSI > 70.
- **Risk / ROI:** ROI {0: 10%}; stoploss -25%.
- **Notes:** the cleanest MR rule here, with a signal exit (RSI > 70 is a full swing).
- **Port:**
  - Score = -(close - SMA20)/(2·std20) combined with (50 - RSI14)/20 on 4h bars, or on 1h with x4 periods.
  - Settings: thr about 1 (beyond the band and RSI < 30), keep -0.5 (hold until overbought, i.e. the signal must go through zero), short allowed by symmetry.
  - Overlaps `snapback_1d`.
- **Fit:** medium.

### 30. Bandtastic (`Bandtastic.py`)

- **Setup:** TF 15m. Long-only. Robert Roman; MIT header. `startup_candle_count` 999.
- **Indicators:** RSI, MFI; BB(20) on the typical price at 1, 2, 3, 4 std; EMA for every period in 1..365 (for hyperopt).
- **Effective (defaults, no buy_params):** RSI, MFI and EMA filters disabled; trigger `bb_lower1`.
- **Entry:** close < BB(20, **1σ**) lower, and volume > 0.
- **Exit:** sell_mfi_enabled=True, so MFI > 46 AND close > BB(20, 2σ) upper, and volume > 0.
- **Risk / ROI:**
  - ROI {0: 16.2%, 69: 9.7%, 229: 6.1%, 566: 0}; stoploss -34.5%.
  - Trailing on: 1% trail after +5.8%, `only_offset=False`.
- **Notes:** hyperopt template with switchable guards.
- **Port:** BB z-score MR; see BbandRsi. **Fit:** low.

### 31. ClucMay72018 (`berlinguyinca/ClucMay72018.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:**
  - BB(20, 2) on the typical price.
  - "ema100", which is actually **EMA(50)** (naming bug).
  - Unused: RSI(5), EMA5 of RSI, MACD, ADX.
- **Entry:** close < EMA50, AND close < 0.985 × BB lower, AND volume < 20 × (30-bar mean volume, shifted 1). That last condition excludes extreme volume.
- **Exit:** close > BB middle.
- **Risk / ROI:** ROI {0: 1%}; stoploss -5%.
- **Port:** deep-dip below the lower band; 5m. **Fit:** low.

### 32. BinHV45 (`berlinguyinca/BinHV45.py`)

- **Setup:** TF 1m. Long-only.
- **Indicators:** BB(40, 2) on close; bbdelta = |mid - lower|; closedelta = |close - prev close|; tail = |close - low|.
- **Entry (buy_params bbdelta 7, closedelta 17, tail 25), all of:**
  - lower.shift > 0;
  - bbdelta > close·0.007;
  - closedelta > close·0.017;
  - tail < bbdelta·0.025;
  - close < lower.shift;
  - close ≤ prev close.
  - In words: a sharp 1.7% one-bar drop closing at the low, below the band.
- **Exit:** none (ROI/SL only).
- **Risk / ROI:** ROI {0: 1.25%}; stoploss -5%.
- **Notes:** the IntParameter defaults (30) are outside their ranges; buy_params override them.
- **Port:** doesn't fit (1m microstructure). **Fit:** low.

### 33. CombinedBinHAndCluc (`berlinguyinca/CombinedBinHAndCluc.py`)

- **Setup:** TF 5m. Long-only. OR of BinHV45 and ClucMay72018.
- **BinHV45 leg:** BB(40, 2), bbdelta > close·0.008, closedelta > close·0.0175, tail < bbdelta·0.25, close < lower.shift, close ≤ prev close.
- **Cluc leg:** close < EMA50 and close < 0.985 × BB(20, 2, typical) lower and volume < 20 × 30-bar mean volume (shift 1).
- **Exit:** close > BB(20, 2) middle.
- **Risk / ROI:** ROI {0: 5%}; stoploss -5%; `exit_profit_only=True`.
- **Notes:** duplicate of #31 and #32 combined. **Fit:** low.

### 34. BinHV27 (`berlinguyinca/BinHV27.py`)

**Setup**
- TF 5m. Long-only.

**Indicators**
- RSI(5); emarsi = EMA5 of RSI; ADX(14).
- -DI(14) and its EMA(25); +DI(14) and its EMA(5) (unused).
- lowsma = EMA(60); highsma = EMA(120); fastsma = SMA(120); slowsma = SMA(240).
- bigup = fastsma > slowsma by more than close/300; bigdown = not bigup.
- trend = fastsma - slowsma; preparechangetrend = trend rising.
- preparechangetrendconfirm = trend rising for 2 bars.
- continueup = slowsma rising for 2 bars.
- slowingdown = the fastsma slope is decreasing.

**Entry:** a base condition plus one of four regime branches.
- Base (all required): slowsma > 0, close < EMA120, close < EMA60, -DI > its EMA25, RSI5 ≥ prev RSI5.
- Branches (any one):
  1. not preparechangetrend, not continueup, ADX > 25, bigdown, emarsi ≤ 20;
  2. not preparechangetrend, continueup, ADX > 30, bigdown, emarsi ≤ 20;
  3. not continueup, ADX > 35, bigup, emarsi ≤ 20;
  4. continueup, ADX > 30, bigup, emarsi ≤ 25.

**Exit:** five OR-branches, all mixing trend-change confirmation, close above EMA60 or EMA120, emarsi ≥ 75 or ≥ 80, and bigup/bigdown.

**Risk / ROI:** ROI {0: 100%}; stoploss -50% (signal-driven).

**Port:** regime-conditional oversold. Too intricate and 5m-specific. **Fit:** low.

### 35. Low_BB (`berlinguyinca/Low_BB.py`)

- **Setup:** TF 1m. Long-only.
- **Indicators:** BB(20, 2) on close (this overwrites an earlier typical-price BB); MACD (unused).
- **Entry:** close ≤ 0.98 × BB lower. **Exit:** none.
- **Risk / ROI:** ROI {0: 90%, 1: 5%, 10: 4%, 15: 50%} (incoherent); stoploss -1.5%.
- **Fit:** low.

### 36. EMASkipPump (`berlinguyinca/EMASkipPump.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** EMA 5/12 (21 computed, unused); BB(20, 2) on the typical price; MIN and MAX of close over 12 bars.
- **Entry:** volume < 20 × 30-bar mean volume (shift 1), AND close < EMA5, AND close < EMA12, AND close == 12-bar min, AND close ≤ BB lower.
- **Exit:** close > EMA5, AND close > EMA12, AND close ≥ 12-bar max, AND close ≥ BB upper.
- **Risk / ROI:** ROI {0: 10%}; stoploss -5%.
- **Notes:** this is a channel-extreme MR: buy the 12-bar low and sell the 12-bar high. It is your `channel_pos` sign-flipped.
- **Port:** score = -channel_pos(bars, 72) gated by a BB z below -2. This overlaps with and contradicts `breakout_3d`, so test both. **Fit:** low (as written).

### 37. CMCWinner (`berlinguyinca/CMCWinner.py`)

- **Setup:** TF 15m. Long-only. No `INTERFACE_VERSION`.
- **Indicators:** CCI(14), MFI(14), CMO(14), all evaluated on the previous candle (shift 1).
- **Entry:** CCI < -100, AND MFI < 20, AND CMO < -50.
- **Exit:** CCI > 100, AND MFI > 80, AND CMO > 50.
- **Risk / ROI:** ROI {0: 5%, 20: 3%, 30: 2%, 40: 0}; stoploss -5%.
- **Port:** a three-oscillator oversold vote. On 4h bars: score = mean of standardised (-CCI/100, (50 - MFI)/30, -CMO/50). Symmetric. **Fit:** low.

### 38. CCIStrategy (`berlinguyinca/CCIStrategy.py`)

- **Setup:** TF 1m. Long-only.
- **Indicators:**
  - CCI(170) and CCI(34); RSI and MFI (14); CMF(20) via a custom Chaikin money flow; BB(20, 2).
  - Resampled 5x (5m) SMAs: 100 "sma", 50 "medium", 25 "short", 200 "long". These use `label="right"` and time-interpolation back to 1m, which may leak slightly into the future.
- **Entry:** CCI170 < -100, AND CCI34 < -100, AND CMF < -0.1, AND MFI < 25, AND SMA50(5m) > SMA25(5m), AND SMA200(5m) < close.
- **Exit:** CCI170 > 100, AND CCI34 > 100, AND CMF > 0.3, AND SMA100 < SMA50 < SMA25.
- **Risk / ROI:** ROI {0: 10%}; stoploss -2%.
- **Fit:** low.

### 39. SwingHighToSky (`SwingHighToSky.py`)

- **Setup:** TF 15m. Long-only. Hyperopted; module-level constants duplicate the params and are unused.
- **Entry:** CCI(72) < -175 AND RSI(36) < 90. The RSI condition is nearly always true.
- **Exit:** CCI(66) > -106 AND RSI(45) > 88.
- **Risk / ROI:** ROI {0: 27.058%, 33: 8.53%, 64: 4.093%, 244: 0}; stoploss -34.338%.
- **Notes:** effectively "buy deep CCI(72) oversold, exit via ROI". The 15m CCI(72) is about an 18h lookback.
- **Port:** score = -CCI(72h…288h)/100 on 1h bars, thr about 1.75, keep 0.3, short allowed. Similar to `snapback_1d`. **Fit:** low.

### 40. SmoothOperator (`berlinguyinca/SmoothOperator.py`)

**Setup:** TF 5m. Long-only.

**Indicators**
- CCI(20), RSI(14), ADX, MFI; EMA(11)-smoothed MFI, CCI and RSI.
- BB(20, 2) and BB(20, 1.6); bpercent; bsharp and its SMAs.
- mfi_rsi_cci_smooth = TEMA21 of ((1.125·RSI_s + 1.125·MFI_s + CCI_s)/3).
- average = OHLC4; SMA 50/100/200.

**Entry:** one of three oversold patterns, AND close > prev close.
1. OHLC4 fell for 4 straight bars then turned up, AND prev low < BB mid, AND prev CCI < -100, AND prev RSI < 30.
2. low < BB mid, AND CCI < -200, AND RSI < 30, AND MFI < 30.
3. MFI < 10, AND CCI < -150, AND RSI < MFI.

**Exit:** any of:
- the combo oscillator > 100 and topping (rose for 2 bars, then fell);
- 9 consecutive green candles (`eight_green_candles` checks shifts 0..8);
- CCI > 200 AND RSI > 70.

**Risk / ROI:** ROI {0: 10%}; stoploss -5%.

**Fit:** low.

### 41. MultiRSI (`berlinguyinca/MultiRSI.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** SMA 5/200; RSI(14) on 5m, on 10m resample, and on 40m resample (technical `resample_to_interval` / `resampled_merge`).
- **Entry:** SMA5 ≥ SMA200 AND RSI(5m) < RSI(40m) - 20. This is a short-term dip relative to the higher-TF RSI, in an uptrend.
- **Exit:** RSI(5m) > RSI(10m) AND RSI(5m) > RSI(40m).
- **Risk / ROI:** ROI {0: 1%}; stoploss -5%.
- **Port:** the idea of "fast RSI minus slow RSI in an uptrend" can be rescaled: score = (RSI(16h) - RSI(4h))/20, gated by the trend sign. **Fit:** low.

### 42. Quickie (`berlinguyinca/Quickie.py`)

- **Setup:** TF 5m. Long-only.
- **Indicators:** MACD (unused); TEMA(9); SMA(200); "sma_50", which is actually SMA(200) (bug, unused); ADX(14); BB(20, 2) on close.
- **Entry:** ADX > 30, AND TEMA9 < BB mid, AND TEMA rising, AND SMA200 > close. This is a bounce inside a downtrend.
- **Exit:** ADX > 70, AND TEMA > BB mid, AND TEMA falling.
- **Risk / ROI:** ROI {10: 15%, 15: 6%, 30: 3%, 100: 1%}. There is no "0" key, so no ROI exit in the first 10 minutes. Stoploss -25%.
- **Fit:** low.

### 43. ReinforcedQuickie (`berlinguyinca/ReinforcedQuickie.py`)

**Setup:** TF 5m. Long-only.

**Indicators**
- Resample 12x (60m) SMA(25) of the hourly close, interpolated back (possible slight leak).
- EMA 5/12 (21 unused); BB(20, 2) on close (overwrites the typical-price BB).
- 12-bar MIN/MAX; CCI(14); MFI(14); RSI(7); OHLC4; MACD.

**Entry**
- Either branch:
  - (a) close < EMA5 and < EMA12 and == 12-bar min and ≤ BB lower; or
  - (b) OHLC4 fell for 4 bars then turned up, with prev low < BB mid, prev CCI < -100, prev RSI7 < 30, prev MFI < 30.
- Plus both of:
  - volume < 20 × 30-bar mean volume;
  - 25h SMA < close, with the 25h SMA rising.

**Exit:** either of:
- close > EMA5 and EMA12, ≥ 12-bar max, ≥ BB upper, with MFI > 80;
- 8 consecutive green candles AND RSI7 > 70.

**Risk / ROI:** ROI {0: 1%}; stoploss -5%.

**Notes:** a combination of EMASkipPump (#36) and SmoothOperator (#40) with an HTF uptrend filter.

**Fit:** low.

### 44. MACDStrategy (`berlinguyinca/MACDStrategy.py`)

- **Setup:** TF 5m. Long-only. buy_cci -48, sell_cci 687.
- **Entry:** MACD > signal AND CCI(14) ≤ -48, and volume > 0.
- **Exit:** MACD < signal AND CCI ≥ 687. Essentially never; CCI rarely exceeds about 400.
- **Risk / ROI:** ROI {0: 5%, 20: 4%, 30: 3%, 60: 1%}; stoploss -30%.
- **Fit:** low.

### 45. MACDStrategy_crossed (`berlinguyinca/MACDStrategy_crossed.py`)

- **Setup:** TF 5m. Long-only. Near-duplicate of #44 using crosses.
- **Entry:** MACD crosses above signal AND CCI ≤ -50.
- **Exit:** MACD crosses below signal AND CCI ≥ 100.
- **Risk / ROI:** same ROI and SL as #44.
- **Port:** "dip, then momentum turn", a reasonable MR entry timing on 4h. Score = -CCI/100 × 1[MACD hist > 0]. **Fit:** low.

### 46. UniversalMACD (`UniversalMACD.py`)

- **Setup:** TF 5m. Long-only (`can_short=False`). @Mablue; TradingView "Universal MACD".
- **Indicator:** umacd = EMA12/EMA26 - 1 (a scale-free MACD).
- **Entry:** -0.01416 ≤ umacd ≤ -0.01176, i.e. a narrow band where EMA12 is about 1.2-1.4% below EMA26 (a dip).
- **Exit:** `between(-0.00707, -0.02323)`. The lower bound is above the upper bound, so it **never fires**; exits come from ROI/SL only.
- **Risk / ROI:** ROI {0: 21.3%, 27: 9.9%, 60: 3%, 164: 0}; stoploss -31.8%.
- **Notes:** the scale-free MACD is the one good idea here.
- **Port:** umacd/vol is a clean trend score on any TF (e.g. EMA48h/EMA104h - 1). Use it as a trend score, thr about 1 vol, not as a dip band. **Fit:** low as written.

### 47. TechnicalExampleStrategy (`berlinguyinca/TechnicalExampleStrategy.py`)

- **Setup:** TF 5m. Long-only. Example of the `technical` library.
- **Rules:** CMF(21). Entry when CMF < 0; exit when CMF > 0.
- **Risk / ROI:** ROI {0: 1%}; stoploss -5%.
- **Fit:** low (toy).

### 48. TDSequentialStrategy (`berlinguyinca/TDSequentialStrategy.py`)

- **Setup:** TF 1h. Long-only. `startup_candle_count` 30.
- **Counts:**
  - seq_buy = consecutive-bar count of close < close[4]; seq_sell = the same for close > close[4].
  - exceed_low (perfection test): on count 8, low < low[-2] or low[-1]; on count ≥ 9 it uses lows 2-3 bars before the 6th/7th bar. This is a `iterrows` loop (slow).
- **Entry:** exceed_low AND seq_buy > 8 (a TD "9" buy setup with perfection, or beyond).
- **Exit:** exceed_high OR seq_sell > 8.
- **Risk / ROI:** ROI {0: 500%} (disabled); stoploss -5%.
- **Notes:** the classic DeMark exhaustion count; signal-driven with no ROI.
- **Port:**
  - On 4h bars: score = (seq_sell - seq_buy)/9, sign-flipped for contrarian (positive means long after a down-count).
  - Settings: thr about 1 (count ≥ 9), keep 0 (exit on the opposite setup), short allowed.
- **Fit:** medium. 4h TD counts give 1-3 day reversals; this is a different signal from your existing ones.

### 49. multi_tf (`multi_tf.py`)

- **Setup:** TF 5m. Long-only. Example of the `@informative` decorator.
- **Indicators:** RSI(14) on the pair at 5m, 30m and 1h; BTC/stake 1h RSI(14), RSI(4), RSI(2); ETH/BTC 1h RSI(14).
- **Entry:** all of:
  - BTC 1h RSI14 < 35;
  - ETH/BTC 1h RSI < 50;
  - BTC 1h RSI4 < 40;
  - BTC 1h RSI2 < 30;
  - pair 30m RSI < 40 and 1h RSI < 40;
  - 5m RSI < 30 and 5m RSI < 1h RSI.
- **Exit:** 5m RSI > 70 AND 5m RSI ≥ 1h RSI.
- **Risk / ROI:** ROI {0: 20%}; stoploss -10%. Trailing is defined but off; `exit_profit_offset` 0.01 (inactive).
- **Port:** "everything oversold including BTC": a market-wide capitulation buy. As a filter: the market-wide mean of (50 - RSI) gates long MR. **Fit:** low.

---

## D. 1m/5m stochastic scalpers (long-only)

### 50. Scalp (`berlinguyinca/Scalp.py`)

- **Setup:** TF 1m.
- **Indicators:** EMA5 of high, close and low; STOCHF(5, 3, 0, 3, 0); ADX(14); BB(20, 2) (unused).
- **Entry:** open < EMA5(low), AND ADX > 30, AND fastk < 30, AND fastd < 30, AND fastk crosses above fastd.
- **Exit:** open ≥ EMA5(high) OR fastk/fastd cross above 70.
- **Risk / ROI:** ROI {0: 1%}; stoploss -4%.
- **Port:** doesn't fit (needs 1m bars; 1% target).

### 51. SmoothScalp (`berlinguyinca/SmoothScalp.py`)

- **Setup:** TF 1m. Scalp (#50) with extra conditions.
- **Entry:** Scalp's entry plus MFI < 30 and CCI < -150. Note CCI is recomputed with the default 14, overriding CCI(20).
- **Exit:** (Scalp's exit) AND CCI > 150.
- **Risk / ROI:** ROI {0: 1%}; stoploss -50%.
- **Port:** doesn't fit.

### 52. ReinforcedSmoothScalp (`berlinguyinca/ReinforcedSmoothScalp.py`)

- **Setup:** TF 1m. Uses a resampled 5m SMA(50) trend filter.
- **Entry:** MFI < 22, AND fastd < 30, AND ADX > 32, AND fastk crosses above fastd, AND close > 5m SMA50, and volume > 0. The fastk filter is disabled.
- **Exit:** open > EMA5(high), AND fastd > 79, AND fastk > 70, AND CCI(20) > 183, and volume > 0.
- **Risk / ROI:** ROI {0: 2%}; stoploss -10%. Uses BooleanParameter switches.
- **Port:** doesn't fit.

### 53. CofiBitStrategy (`berlinguyinca/CofiBitStrategy.py`)

- **Setup:** TF 5m. Parameters: buy_fastx 25, buy_adx 25, sell_fastx 75.
- **Entry:** open < EMA5(low), AND fastk crosses above fastd, AND fastk < 25, AND fastd < 25, AND ADX > 25.
- **Exit:** open ≥ EMA5(high) OR fastk/fastd cross above 75.
- **Risk / ROI:** ROI {0: 10%, 20: 7%, 30: 6%, 40: 5%}; stoploss -25%.
- **Notes:** duplicate logic of Scalp on 5m.
- **Port:** doesn't fit.

---

## E. Genetic / hyperopt-mined (@Mablue family)

**Common caveat:** conditions were found by searching over hundreds of indicators and operators against a single backtest, often with fewer than 100 trades. They are not economically motivated and often depend on price scale. Treat them as overfit.

### 54. GodStra (`GodStra.py`)

- **Setup:** TF 12h. Long-only. Uses the `ta` library's `add_all_ta_features` (about 90 columns).
- **Entry:** `trend_ichimoku_base` < 0.06295. The base line is in **raw price units**, so this only selects coins priced under $0.063. It was found on BTC-quoted pairs.
- **Exit:** `np.isclose(trend_kst_diff, 0.8779)` (approximate equality; rare).
- **Risk / ROI:**
  - ROI {0: 35.56%, 4818: 21.275%, 6395: 9.024%, 22372: 0}; stoploss -34.549%.
  - Trailing 22.673% after +26.84%, `only_offset=True`.
- **Notes:** prints a pairlist hint at import.
- **Port:** doesn't fit (scale-dependent, mined). **Fit:** low.

### 55. GodStraHo (`user_data/hyperopts/GodStraHo.py`)

- A legacy `IHyperOpt` class; this interface has been removed from current Freqtrade.
- Search space: per "DNA" slot (DNA_SIZE 1), indicator × cross-indicator from about 90 `ta` columns, int -1..101, real -1.1..1.1, and operator ∈ {D, >, <, =, CA, CB, >I, =I, <I, >R, =R, <R}.
- Not a strategy. **Fit:** n/a.

### 56. Heracles (`Heracles.py`)

- **Setup:** TF 4h. Long-only. `ta` library.
- **Indicators:**
  - Keltner channel width band (`ta.volatility.keltner_channel_wband`, window 20, window_atr 10, original_version=True).
  - Donchian %p (`donchian_channel_pband`, window 10): the position of close in the 10-bar high/low channel, 0..1.
- **Entry (buy_params):** d = dcp.shift(15) / kcw.shift(9), and 0.16 ≤ d ≤ 0.75. This compares Donchian position 60h ago with Keltner width 36h ago (a mined ratio).
- **Exit:** none.
- **Risk / ROI:** ROI {0: 59.8%, 644: 16.6%, 3269: 11.5%, 7289: 0}; stoploss -25.6%.
- **Notes:** the result block shows 25 trades.
- **Port:** doesn't fit as written. The ingredient (Donchian position) is your `channel_pos`. **Fit:** low.

### 57. Diamond (`Diamond.py`)

- **Setup:** TF 5m. Long-only. "Pure OHLCV" hyperopt toy.
- **Entry:** high.shift(7) crosses above volume × 0.942. This compares price to volume, which is meaningless across coins.
- **Exit:** high.shift(10) crosses below low × 1.184.
- **Risk / ROI:**
  - ROI {0: 24.2%, 13: 4.4%, 51: 2%, 170: 0}; stoploss -27.1%.
  - Trailing 1.1% after +5.4%, `only_offset=False`.
- **Port:** doesn't fit. **Fit:** low (toy).

### 58. PatternRecognition (`PatternRecognition.py`)

- **Setup:** TF 1d. Long-only.
- **Indicators:** computes all 61 TA-Lib candlestick-pattern functions.
- **Entry (buy_params):** CDLHIGHWAVE == -100 (a bearish high-wave candle; contrarian buy).
- **Exit:** none (the `exit_long` selection is empty).
- **Risk / ROI:**
  - ROI {0: 93.6%, 5271: 33.2%, 18147: 8.6%, 48152: 0}; stoploss -28.8%.
  - Trailing 3.2% after +8.4%, `only_offset=True`.
- **Port:** a daily-candle pattern as a contrarian flag. Low sample size; candidate *feature* for your daily ML bot at most. **Fit:** low.

---

## F. Lookahead-bias set (`lookahead_bias/`): do not use

The repo's own `readme.md` says these are exercises in spotting lookahead bias. Backtests are invalid.

### 59. Zeus (`lookahead_bias/Zeus.py`)

- **Setup:** TF 4h.
- **Indicators:** Ichimoku base line (9, 26) and KST diff (roc 10/15/20/30, windows 10/10/10/15, signal 9). Both are **min-max normalised over the whole dataframe**, which is the leak.
- **Entry:** normalised base < 0.0128, i.e. near the full-sample low, which is known only in hindsight.
- **Exit:** normalised KST diff ≈ 0.9455.
- **Risk / ROI:** ROI {0: 56.4%, 567: 27.3%, 2814: 12%, 7675: 0}; stoploss -25.6%.
- **Fit:** none.

### 60. GodStraNew (`lookahead_bias/GodStraNew.py`)

- **Setup:** TF 4h. A three-gene version of GodStra over TA-Lib functions.
- **Gene space:** timeperiods [5, 6, 12, 15, 50, 55, 100, 110]; 19 operators including trend states UT/DT/OT/CUT/CDT/COT vs an SMA(4) of the indicator.
- **The leak:** every gene output is passed through `normalize()` = (x - min)/(max - min) over the full dataframe.
- **Defaults (no buy_params):**
  - Entry: SMA-100 / ADD-20 "/<R" 0.89; WILLR-50 "<R" 0.57; CDLHANGINGMAN-20 "CB" CDLEVENINGSTAR-50.
  - Exit: CDLUPSIDEGAP2CROWS-5 "<R" 0.097; gene 1 disabled ("D", i.e. volume > 10); CDL2CROWS-5 "/>R" CDLMATHOLD-6 0.87.
  - Several defaults (ADD-20, ASIN-6, CDLSHOOTINGSTAR-150, …) are not in the categorical choices built from `timeperiods`. **Unclear** how Freqtrade resolves this.
- **Risk / ROI:** ROI {0: 59.8%, 644: 16.6%, 3269: 11.5%, 7289: 0}; stoploss -12.8%.
- **Fit:** none.

### 61. DevilStra (`lookahead_bias/DevilStra.py`)

- **Setup:** TF 4h. Uses the same GodStraNew gene machinery and `normalize()` leak.
- **Per-pair overfitting:** each pair is assigned one of 9 pre-mined parameter "spells" (Zi, Lu, Ra, La, Si, Pa, Cu, De, Gu) by its **index in a static whitelist** (PAIR_LIST_LENGHT 269).
- **Other quirks:** the hyperopt search space is built with `random.choices` at import (non-deterministic). It calls `exit()` if the whitelist is longer than the spell list.
- **Risk / ROI:** ROI {0: 57.4%, 1757: 15.8%, 3804: 8.9%, 6585: 0}; stoploss -28%.
- **Fit:** none.

### 62. wtc (`lookahead_bias/wtc.py`)

**Setup:** TF 30m.

**Indicators**
- WaveTrend (LazyBear style): ap = HLC3; esa = EMA10(ap); d = EMA10(|ap - esa|); ci = (ap - esa)/(0.015·d); wt1 = EMA21(ci); wt2 = SMA4(wt1).
- STOCH slowk (14).
- **The leak:** `sklearn` MinMaxScaler is fit on all columns from index 6 onwards over the full dataframe.
- def = slowk - wt1.

**Rules (buy_params / sell_params)**
- Entry: wt1 crosses above wt2, AND wt1 ∈ [0.0102, 0.8633], AND slowk ∈ [0.6864, 0.9133], AND def ∈ [0.0019, 0.9609].
- Exit: wt1 crosses below wt2, AND wt1 ∈ [0.0628, 0.82], AND slowk ∈ [0.4461, 0.9821], AND def ∈ [-0.5377, -0.7979]. The last interval is inverted (min > max), so the exit never fires.

**Risk / ROI:** ROI {0: 30.873%, 569: 16.689%, 3211: 6.473%, 7617: 0}; stoploss -12.8%.

**Notes:** WaveTrend computed causally (without the scaler) is a legitimate oscillator.

**Fit:** none as written.

---

## G. Calendar

### 63. HourBasedStrategy (`HourBasedStrategy.py`)

- **Setup:** TF 1h. Long-only.
- **Entry:** candle hour (UTC open time) between 4 and 24, i.e. any hour ≥ 04:00.
- **Exit:** hour between 22 and 21. That range is empty, so **no signal exits**.
- **Risk / ROI:** ROI {0: 52.8%, 169: 11.3%, 528: 8.9%, 1837: 0}; stoploss -10%.
- **Notes:** effectively "buy almost any time, exit by ROI/SL".
- **Port:** doesn't fit. Your engine already has `hour`/`dow` features for the ML model. **Fit:** low.

---

## H. Execution, risk and utility examples (not signal strategies)

### 64. AlmgrenChrissStrategy (`AlmgrenChrissStrategy.py`)

- **Setup:** TF 15m. L/S (`can_short=True`). `position_adjustment_enable`.
- **Signal (trivial):** RSI(14) < 45 means long; > 55 means short. `should_exit_partially` triggers when RSI > 55 (long) or < 45 (short).
- **The point is execution.**
  - Entries and exits are split into 10 slices, one minute apart.
  - Slice fractions follow the Almgren-Chriss optimal trajectory: frac = 1 - sinh(κ(m-1))/sinh(κm).
  - κ is estimated per bar from rolling-96 close std, mean H-L spread, and mean volume, with λ = 0.01, η at 1% of volume, γ at 10% of volume, κ default 0.6, max 5.
- **Risk / ROI:** ROI {0: 2%}; stoploss -10%.
- **Port:** doesn't fit as a signal. The execution model is irrelevant to an hourly paper bot unless you model slippage on large size.

### 65. TWAPStrategy (`TWAPStrategy.py`)

- Same as #64, but uses equal 1/10 slices every minute (plain TWAP).
- ROI {0: 2%}; stoploss -10%.
- **Port:** doesn't fit.

### 66. BreakEven (`BreakEven.py`)

- A wind-down utility. No entries; ROI {0: 1%, 10: 0} closes anything at break-even; stoploss -5%.
- **Fit:** n/a.

### 67. DoesNothingStrategy (`berlinguyinca/DoesNothingStrategy.py`)

- Skeleton. ROI {0: 100000}; stoploss -1.
- `dataframe.loc[(), 'enter_long'] = 1` (the effect of an empty-tuple indexer is unclear; the docstring says "just a skeleton").
- **Fit:** n/a.

### 68. FixedRiskRewardLoss (`FixedRiskRewardLoss.py`)

**Setup**
- No `timeframe` set, so it comes from the config. Long-only. Enters on every candle (a demo).

**Stop logic (`custom_stoploss`)**
- Initial stop = entry close - 2×ATR(14), stored per bar.
- Risk distance R = entry - initial stop.
- Once profit ≥ 1R, the stop moves to break-even (plus fees).
- Once profit ≥ 3.5R (`risk_reward_ratio`), the stop is pulled to the take-profit level, which locks in 3.5R.

**Notes**
- Stoploss -0.9 as a backstop.
- Uses `get_loc(..., method='ffill')`, which is deprecated in pandas 2, so it may break.

**Port:** not a signal, but **useful engine idea**: ATR-based stops with break-even after 1R and take-profit at 3.5R. Your `stop` in daily vols already approximates the initial-stop part.

### 69. CustomStoplossWithPSAR (`CustomStoplossWithPSAR.py`)

- **Setup:** TF 1h. Long-only. `startup_candle_count` 199.
- **Stop:** a trailing stop at the Parabolic SAR level, (current - SAR)/current.
- **Entry (the docstring calls it "nonsensical"):** SAR < SAR.shift(1).
- **Exit:** none.
- **Risk:** stoploss -20%.
- **Port:** the idea is a PSAR/chandelier-style trailing stop for trend rules. **Fit:** n/a.

---

## Cross-cutting observations

**Timeframes**
- 1m: 6 strategies.
- 5m: 29 strategies (includes the DoesNothing, BreakEven and Diamond toys).
- 15m: 5.
- 30m: 1.
- 1h: 15.
- 4h: 9 (incl. 3 lookahead).
- 12h: 1.
- 1d: 1.
- Unset: 1.

That is 26 of 68 strategies on 1h or slower bars, and far fewer of those exit on signals rather than an ROI ladder.

**Long/short**
- Only 6 files set `can_short=True`: AlmgrenChriss, TWAP, FAdxSma, FReinforced, FSample, VolatilitySystem.
- 3 more in `futures/` emit `enter_short` without it: FOtt, FSupertrend, TrendFollowing.
- Everything else is long-only spot.

**ROI ladders**
- Most strategies rely on `minimal_roi` take-profit ladders of 1-10% within minutes or hours, plus wide fixed stops of -10% to -35%. This is a scalping / positive-skew-capture design that conflicts with 1-5 day holds.
- Porting means using **signal-only exits** (your `keep`) and **vol-scaled stops**, not the ladders.

**Hyperopt artefacts**
- Inverted ranges that make exits impossible: UniversalMACD sell, mabStra sell, wtc sell, HourBased sell.
- Defaults outside parameter ranges: mabStra, BinHV45, TrendRider `volume_factor`.
- Copy-paste typos: 0.75 at ROI key 30 in FOtt and FSupertrend; EMA50 labelled "ema100" in Cluc; SMA200 labelled "sma_50" in Quickie.

**Resampling leaks**
- CCIStrategy and ReinforcedQuickie use `label="right"` resampling plus time interpolation back to the base TF. The interpolation between resampled points can use a not-yet-closed higher-TF value (a possible leak).
- The `technical` library's `resampled_merge`, used by MultiRSI, ReinforcedAverage, FReinforced, ReinforcedSmoothScalp and VolatilitySystem, is designed to avoid this.

## Shortlist for `intraday.py`, ranked

All ports should use signal exits, vol-scaled stops, and symmetric shorts.

1. **Supertrend / FSupertrendStrategy:** mean of 3 Supertrend directions at about 4h-scaled ATR periods; thr 0.9, keep 0.3. Enter on 3/3 agreement, exit when a slower band flips.
2. **FAdxSmaStrategy:** SMA12/48 (1h) gap / vol, gated by ADX > 30; exit when ADX < 30.
3. **hlhb:** 4h EMA5/10 + RSI10 vs 50, gated by ADX > 25. Use levels, not same-bar crosses.
4. **VolatilitySystem:** H-hour close change / (2·ATR14 at H-hour bars), always-in stop-and-reverse. Check correlation with `trend_3d`.
5. **FOttStrategy:** VAR (CMO-adaptive MA) vs OTT trailing band; widen the 1.4% band for multi-day holds.
6. **ReinforcedAverageStrategy / FReinforced:** 4h EMA8/21 gap with a 100-day SMA regime gate on direction.
7. **ADXMomentum:** DI spread (+DI - -DI)/(+DI + -DI) × 1[ADX > 25] on 4h-scaled periods.
8. **MultiMa (structure only):** TEMA/EMA ladder ordering score (-1..+1).
9. **TDSequentialStrategy on 4h:** contrarian TD-9 exhaustion score; a different signal from your existing set.
10. **BbandRsi:** 4h BB z-score + RSI oversold/overbought, exit at the opposite extreme. This is a filtered `snapback_1d`. Also add Strategy005's **volume-spike gate** (`vol_z` > 2) as a variant.

**Filters worth borrowing:**
- From TrendRider and InformativeSample: a BTC regime gate (BTC above or below its 200-day EMA) and a daily EMA200 gate.
- From TrendRider: a "no progress after N decisions, exit" time-stop.
- From FixedRiskRewardLoss: an ATR stop that moves to break-even after 1R.

**Clearly unsuitable:**
- All 1m/5m scalpers (D) and most 5m berlinguyinca dip-buyers (C).
- The genetic/mined family (E) and the lookahead set (F).
- The calendar strategy (G).
- Execution and utility examples (H).
- Toys: PowerTower, Diamond, mabStra, DoesNothing, BreakEven.
