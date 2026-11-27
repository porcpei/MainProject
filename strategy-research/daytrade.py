"""Day-trading experiments on intraday.py's engine: hourly decisions and a time
limit on every position, so trades open and close within about a day.

    python daytrade.py test            # candidates on the test years (2021-07 .. 2024)
    python daytrade.py final NAME ...  # chosen candidates on 2025 onward too
    python daytrade.py fees NAME ...   # same, with maker (limit-order) fees
"""
import sys
import numpy as np
import pandas as pd

import intraday as I
import combo as K

TEST_START, VALID_END = K.TEST_START, K.VALID_END


class DayBook(I.Book):
    """Book with a time limit: a position older than max_hold hours is closed at a
    decision bar (a stop hit inside that bar still fills at the stop)."""
    max_hold = None

    def bar(self, t, o, h, l, cl, funding=None, pred_row=None, vol_row=None, cfg=None):
        end = t + pd.Timedelta(hours=1)
        mh = (cfg or {}).get("max_hold")
        if mh and pred_row is not None and end.hour % I.DECIDE_EVERY == 0:
            for c in list(self.pos):
                if c not in cl:
                    continue
                p = self.pos[c]
                if end - pd.Timestamp(p["opened"]) < pd.Timedelta(hours=mh):
                    continue
                if p["qty"] > 0 and l[c] <= p["stop"]:
                    self._close(c, min(o[c], p["stop"]), end, "stop")
                elif p["qty"] < 0 and h[c] >= p["stop"]:
                    self._close(c, max(o[c], p["stop"]), end, "stop")
                else:
                    self._close(c, cl[c], end, "time")
        super().bar(t, o, h, l, cl, funding, pred_row, vol_row, cfg)


def simulate(tape, preds, cfg, start, end=None):
    idx = tape["index"]
    pr = {t: row.dropna() for t, row in preds.iterrows()}
    book = DayBook()
    for i, t in enumerate(idx):
        if t < start or (end is not None and t >= end):
            continue
        cl = tape["c"][i]
        if "BTC" not in cl:
            continue
        book.bar(t, tape["o"][i], tape["h"][i], tape["l"][i], cl,
                 tape["f"][i] if tape["f"] is not None else None, pr.get(t), tape["v"][i], cfg)
    return book


def signals(bars, parts, filt):
    C = I.panel(bars, "close")
    lr = np.log(C).diff()
    daily = lr.rolling(24).std() * np.sqrt(24)
    s = {}
    s["breakout_24h"] = I.channel_pos(bars, 24).reindex(C.index)
    s["breakout_72h"] = I.channel_pos(bars, 72).reindex(C.index)
    s["breakout_7d"] = parts["breakout"]
    s["trend_24h"] = np.tanh(np.log(C / C.shift(24)) / daily / 1.5)
    s["trend_trio"] = (parts["breakout"] + parts["supertrend"] + parts["trend3d"]) / 3
    # pullback in trend: 7-day trend up, last 12h down (or the reverse), faded
    r12 = np.log(C / C.shift(12)) / (daily * np.sqrt(0.5))
    fade = (-r12 / 2.0).clip(-1, 1)
    s["pullback_in_trend"] = fade.where(np.sign(fade) == np.sign(parts["breakout"]) , 0.0)
    gated = {}
    for n, v in s.items():
        gated[n] = v
        gated[n + " +btc"] = v.where(np.sign(v) == filt["btc_trend"], 0.0)
    return gated


BASE = {"k": 3, "stop": 2.0}
CANDIDATES = {
    # name: (signal, settings)
    f"{sig} | {mh}h": (sig, {**BASE, "thr": thr, "keep": keep, "max_hold": mh})
    for sig, thr, keep in [
        ("breakout_24h", 0.9, 0.3), ("breakout_24h +btc", 0.9, 0.3),
        ("breakout_72h", 0.9, 0.3), ("breakout_72h +btc", 0.9, 0.3),
        ("breakout_7d", 0.9, 0.0), ("breakout_7d +btc", 0.9, 0.0),
        ("trend_24h", 0.6, 0.3), ("trend_24h +btc", 0.6, 0.3),
        ("trend_trio +btc", 0.7, 0.2),
        ("pullback_in_trend", 0.6, 0.0), ("pullback_in_trend +btc", 0.6, 0.0),
    ]
    for mh in (12, 24)
}


def line(name, s):
    return (f"{name:<34} {s['total']:+7.1%}  SR {s['sharpe']:+.2f}  dd {s['max_dd']:6.1%}  "
            f"tr/day {s['trades_per_day']:4.1f}  win {s.get('win_rate', 0):4.0%}  "
            f"avg {s.get('avg_trade', 0):+.2%}  PF {s.get('profit_factor') or 0:.2f}  "
            f"hold {s.get('hold_hours_median', 0):4.0f}h  days traded {s.get('days_traded', 0):4.0%}")


def setup(hourly=True):
    if hourly:
        I.DECIDE_EVERY = 1
    bars, tape, parts, filt = K.load()
    return bars, tape, signals(bars, parts, filt)


def run(tape, bars, sig, cfg, a, b=None):
    bk = simulate(tape, K.at_decisions(sig), cfg, a, b)
    return bk, I.stats(bk, bars["BTC"]["close"])


def cmd_test():
    bars, tape, S = setup()
    rows = []
    print("Test years 2021-07 .. 2024, hourly decisions, taker fees:")
    for name, (sig, cfg) in CANDIDATES.items():
        _, s = run(tape, bars, S[sig], cfg, TEST_START, VALID_END)
        print(line(name, s), flush=True)
        rows.append({"candidate": name, **{k: v for k, v in s.items() if not isinstance(v, str)}})
    pd.DataFrame(rows).to_csv(f"{I.DIR}/daytrade_test.csv", index=False)


def cmd_final(names, maker=False):
    if maker:                     # limit orders: lower fee, no slippage
        I.FEE, I.SLIP, I.SLIP_ALT = 0.0002, {}, 0.0
    bars, tape, S = setup()
    for n in names:
        sig, cfg = CANDIDATES[n]
        for tag, a, b in (("test", TEST_START, VALID_END), ("2025+", VALID_END, None)):
            _, s = run(tape, bars, S[sig], cfg, a, b)
            print(f"{tag:<6}", line(n, s), flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    names = [x.strip() for x in " ".join(sys.argv[2:]).split(",") if x.strip()]
    {"test": cmd_test, "final": lambda: cmd_final(names), "fees": lambda: cmd_final(names, True)}[cmd]()
