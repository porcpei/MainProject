# Open-source strategy research for Crypto-bot

These notes come from reading the code of four open-source trading bot projects. None of their code was run. Each strategy is written up with its exact rules and then judged for one target: `intraday.py` in `porcpei/Crypto-bot`, which trades 10 coin perpetuals on hourly bars, decides every 4 hours, goes long and short, and holds for 1-5 days.

| File | What's in it |
|---|---|
| [freqtrade.md](freqtrade.md) | All 68 strategies in `freqtrade/freqtrade-strategies` (plus one hyperopt-settings file): indicators, entry and exit rules, ROI and stop settings, bugs, port notes, fit rating |
| [jesse_hummingbot_octobot.md](jesse_hummingbot_octobot.md) | Jesse's 11 example strategies, Hummingbot's controllers and its triple-barrier exits, and OctoBot's evaluators and trading modes |

## Licences: copy ideas, not code

| Project | Licence | What it means here |
|---|---|---|
| freqtrade-strategies | GPL-3.0 (`Bandtastic.py` says MIT) | Write the rules yourself rather than pasting their code |
| Jesse example-strategies | MIT | Free to reuse, but keep the notice |
| Hummingbot | Apache-2.0 | Free to reuse, but keep the notice |
| OctoBot-Tentacles | LGPL-3.0 | Write the rules yourself |

## What most of it turned out to be

- **Short timeframes:** most Freqtrade strategies run on 1m or 5m bars with fixed take-profit ladders that close trades in minutes or hours. Only 26 of the 68 use 1h or slower bars, and only 6 enable shorting.
- **Leaking future data:** four Freqtrade strategies (Zeus, GodStraNew, DevilStra, wtc) scale their indicators using the whole price history, so their backtests see the future. The repo itself files them in a lookahead-bias folder. Their results mean nothing.
- **Not directional:** most of Hummingbot and OctoBot is market making, grids, arbitrage or DCA. Those need an order book, resting orders or several exchanges, not a signal your bot can use.
- **Overlap with what you have:** what remains is mostly the families you already test: trend, channel breakout and snapback. The useful additions are **exits, filters and a few signal variants**, not new edges.

## Shortlist for `intraday.py`

Each candidate can be added as a `RULES` entry, `name: (signal(X, b), {thr, k, keep, short, stop})`, unless the "Needs" column says otherwise. They should use signal-based exits and your volatility-scaled stops, not the take-profit ladders in the original code.

### A. Changes to rules you already have (cheapest to test)

| # | Idea | Source | How to express it | Needs |
|---|---|---|---|---|
| A1 | Let a breakout run until price reaches the **opposite side of the channel** | Jesse Donchian / TurtleRules | `breakout_7d` with `keep` from -0.5 to -1.0, instead of 0 | Nothing |
| A2 | Only take a breakout **in the direction of the long trend** | Jesse Donchian (SMA50 daily), Freqtrade ReinforcedAverage (about 100-day SMA) | `b["ch168"]` set to 0 where its sign disagrees with the price vs 50-day SMA (1200h) | One extra helper |
| A3 | **ADX regime gate:** trend and breakout rules only when ADX(14) > 25; snapback only when ADX < 20 | Jesse MAGen, OctoBot ADX, Freqtrade FAdxSma / ADXMomentum / hlhb | Multiply the signal by an ADX mask | An ADX helper on 4h bars |
| A4 | **Snapback only against the long trend:** buy dips only in uptrends, short spikes only in downtrends | Connors RSI2 (Jesse) | `-X["r24"]`, zeroed where its sign disagrees with the 7-day or 50-day trend | Nothing or one helper |
| A5 | **Exit when a trade goes nowhere** (a time limit) | Hummingbot triple barrier, Freqtrade TrendRider | New setting `max_hold`, e.g. 48h for snapback and 5 days for breakout | Small engine change in `simulate` |
| A6 | **Take profit and trailing stop** in daily-move units, with the stop moved to break-even after 1R | Hummingbot triple barrier, Freqtrade FixedRiskRewardLoss | New settings `tp` and `trail` beside `stop` | Small engine change |
| A7 | Only trade alts **when BTC is in an uptrend** (longs) or downtrend (shorts) | Freqtrade TrendRider / InformativeSample | Mask by the sign of BTC's 200-day EMA trend | `crypto_bot.py` already has `btc_trend` |

### B. New signals worth one backtest each

| # | Signal | Source | Per-coin score (suggested `thr` / `keep`) |
|---|---|---|---|
| B1 | **Supertrend vote** | Freqtrade Supertrend / FSupertrend, Hummingbot supertrend_v1, OctoBot | Average of three Supertrend directions (ATR period and multiplier e.g. 10/1, 14/2, 21/3 on 4h) gives -1..+1 (0.9 / 0.3) |
| B2 | **Supertrend pullback** | Hummingbot supertrend_v1 | Enter in the trend direction only when price is within about 0.5 daily move of the Supertrend line |
| B3 | **Volatility system** | Freqtrade VolatilitySystem (futures) | Close change over H hours ÷ (2 × ATR14); always in the market. Check correlation with `trend_3d` first |
| B4 | **SMA gap with ADX** | Freqtrade FAdxSmaStrategy (1h, long/short) | (SMA12 − SMA48) ÷ daily vol, only while ADX > 30; exit when ADX < 30 |
| B5 | **EMA gap plus RSI** | Freqtrade hlhb (native 4h) | EMA5/10 gap and RSI10 − 50, only with ADX > 25; use the level instead of a same-bar cross |
| B6 | **MA ladder order** | Freqtrade MultiMa | Share of a moving-average ladder (e.g. 24/48/96/168/336h) that is in order, from -1 to +1 (0.8 / 0.2) |
| B7 | **Reversion against BTC** | Hummingbot stat_arb | Z-score of each coin's residual against BTC (or the basket) over 168-720h; signal `-z`, thr 2. This is the opposite of `rotation_7d` |
| B8 | **Bollinger snapback with MACD turn** | Hummingbot bollinger_v1 / macd_bb_v1, Freqtrade BbandRsi | −(%B z-score over 100h), only once the MACD histogram turns; a filtered `snapback_1d` |
| B9 | **TD Sequential exhaustion** | Freqtrade TDSequential | Contrarian TD-9 count on 4h bars; unlike anything in `RULES` |
| B10 | **Dual Thrust** | Jesse DUAL_THRUST | Breakout from the UTC day open by k × the 21-day range. The Jesse code reads the low column where it should read the high, so rewrite it correctly |

### C. Bigger ideas, after A and B

- **Size by signal strength instead of one threshold** (OctoBot DailyTradingMode): 5 bands at ±0.25 and ±0.85.
- **Blend several horizons into one score** (OctoBot TA strategy with time-frame weights 30/50/50/50/30).
- **Turtle pyramiding:** add a unit every +0.5 ATR, up to 4 units. This needs engine support for adding to a position.

## How to test without fooling yourself

Your search already guards against overfitting (deflated Sharpe, random-pick baselines, a 2025+ hold-out). These candidates should go through the same checks.

- Run them all through `python intraday.py rules`, so they share the same costs, funding and risk rules as `breakout_7d`. Compare the **test** columns; look at **recent** only at the end.
- Testing about 20 new rules raises the bar a lucky winner can clear. Count every variant you try, and check each against the trend rule it's closest to.
- Check daily-return correlation with `breakout_7d`. A rule that is 0.9 correlated adds nothing, even if its Sharpe is higher.
- Freqtrade's backtest figures for these strategies come from short 2021-era bull markets with ROI ladders. They aren't evidence for your setup.
