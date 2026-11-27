# Combining the strategies: results

Every test below used `intraday.py`'s own engine, costs, funding and risk rules on Binance hourly futures data. The harness reproduces the live `breakout_7d` backtest exactly (+43.8%, Sharpe 0.74, worst fall −20.5%).

Choices were made on the test years (2021-07 to 2024) only. 2025 onward was checked once, at the end.

The code is in `combo.py`. Copy it next to `intraday.py` in Crypto-bot, then run `python combo.py parts`, `python combo.py combos` or `python combo.py final NAME`.

## Ingredients alone (test years)

| Ingredient | Source idea | Return | Sharpe |
|---|---|---|---|
| 7-day breakout | live rule | +68.8% | 1.00 |
| Supertrend vote (4h) | Freqtrade / Hummingbot | +19.9% | 0.43 |
| 3-day trend | trend_3d | +32.8% | 0.57 |
| Dip in trend | Connors RSI2 (Jesse) | +1.3% | 0.10 |
| Moving-average ladder | Freqtrade MultiMa | −40.3% | −0.80 |
| Stretch vs BTC, faded | Hummingbot stat_arb | −30.5% | −0.68 |

These ingredient tests used thr 0.7 and keep 0.2, not the live thr 0.9 and keep 0, so the breakout row doesn't match the live numbers. The three trend signals move together (daily-return correlation about 0.7), so blending them adds little diversification.

## Best combinations

| Strategy | Test Sharpe | Test return | **2025+ Sharpe** | **2025+ return** | 2025+ worst fall |
|---|---|---|---|---|---|
| breakout_7d (live) | 0.74 | +43.8% | 0.17 | +1.6% | −24.4% |
| **breakout_7d + BTC trend filter** | **1.07** | **+61.9%** | **0.32** | **+6.2%** | **−16.9%** |
| Trend trio (breakout + Supertrend + 3-day trend) + BTC filter | 1.23 | +87.0% | −0.33 | −14.0% | −27.4% |

BTC fell 35% over the 2025+ period.

The **BTC trend filter** goes long only when BTC is above its 50-day average and short only when it is below. It improved every version it was added to in the test years, and it was the only change that also beat the live rule in 2025+. It cut the worst fall by about a third.

The **trend trio** was the best combination on the test years and lost money afterwards. That is what overfitting looks like, and it's why the hold-out matters.

About 20 variants were tried. Expect some of the test-year improvement to be luck, which the hold-out partly confirms.

## Recommendation

Do not replace the live rule yet. Paper-trade `breakout_7d + BTC filter` as a shadow next to it, the same way Crypto-bot already shadows runners-up, and switch only if it keeps beating the live rule live.
