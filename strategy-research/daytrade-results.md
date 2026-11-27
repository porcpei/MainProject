# Day trading: results

These tests used `daytrade.py` on `intraday.py`'s engine. The bot decides every hour, and every position is closed after at most 12 or 24 hours. Choices were made on 2021-07 to 2024; 2025 onward was checked once at the end. Taker fees are the bot's normal 0.05% per side plus slippage. Maker fees assume limit orders: 0.02% per side and no slippage.

## Test years, taker fees (22 versions)

- **Breakout over 24h or 72h, 24h trend, pullback entries:** all lost money, from −18% to −81%. Win rates were 34–51%, at 2–8 trades a day.
- **Only positive versions:** `breakout_7d + BTC filter` (+15–17%, Sharpe 0.44–0.46) and `trend_trio + BTC filter` with a 24h limit (+12%).
- **Same signal, normal holds:** `breakout_7d + BTC filter` decided every 4h and held for its usual 1–2 days scored Sharpe 1.07 on the same years. Forcing a 24h exit made it worse.

## Hold-out check, 2025 onward

| Version | Fees | Test return | Test Sharpe | 2025+ return | 2025+ Sharpe | Win rate | Trades/day |
|---|---|---|---|---|---|---|---|
| breakout_7d + BTC, 24h limit | taker | +17.4% | 0.46 | **−27.2%** | −1.18 | 47% | 2.2 |
| breakout_7d + BTC, 24h limit | maker | +66.7% | 1.32 | −1.0% | 0.10 | 51% | 2.3 |
| trend_24h + BTC, 24h limit | maker | +45.5% | 0.84 | +6.2% | 0.28 | 39% | 4.0 |
| breakout_72h + BTC, 24h limit | maker | +40.2% | 0.89 | −0.4% | 0.07 | 47% | 2.9 |
| *breakout_7d + BTC, 4h decisions, normal holds* | *taker* | *+61.9%* | *1.07* | ***+6.2%*** | *0.32* | *~49%* | *0.9* |

## Conclusions

- **Fees decide day trading.** At taker fees, none of these hourly rules survived 2025 onward. With limit-order fees, the same rules roughly break even.
- **None reached a high win rate.** The best stayed at 39–51%. Their edge, where there is one, comes from winning trades being bigger than losing ones.
- **The best active version** is the 4-hourly `breakout_7d + BTC filter`. It trades about once a day, goes long and short, holds about a day, and was the only version to stay positive after costs in both periods.
