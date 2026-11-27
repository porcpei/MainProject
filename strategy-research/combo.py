"""Combined rule strategy for intraday.py, built from ideas in open-source bots
(Freqtrade, Jesse, Hummingbot, OctoBot), re-implemented here.

Each ingredient is a per-coin score scaled to roughly -1..+1, sampled at the
4-hourly decision times. The combined signal is an equal-weight average of the
ingredients, optionally gated by regime filters. It runs on the same engine,
costs and risk rules as `python intraday.py rules`.

    python combo.py parts      # each ingredient alone, plus correlations
    python combo.py combos     # combinations and filters (test years only)
    python combo.py final NAME # one combination on the recent years too
"""
import sys
import numpy as np
import pandas as pd

import intraday as I

TEST_START, VALID_END = pd.Timestamp("2021-07-01"), pd.Timestamp(I.VALID_END)


# ----------------------------- helpers -----------------------------------
def to4h(df):
    """4-hour candles aligned so the bar ending at 04/08/.. UTC is stamped on the
    hourly row whose candle closes then (no look-ahead)."""
    r = df.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    r.index = r.index + pd.Timedelta(hours=3)
    return r.dropna()


def atr(d, n):
    pc = d["close"].shift()
    tr = pd.concat([d["high"] - d["low"], (d["high"] - pc).abs(), (d["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def adx(d, n=14):
    up, dn = d["high"].diff(), -d["low"].diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    ndm = dn.where((dn > up) & (dn > 0), 0.0)
    a = atr(d, n)
    pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / a
    ndi = 100 * ndm.ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi)
    return dx.ewm(alpha=1 / n, adjust=False).mean()


def supertrend_dir(d, n, mult):
    """+1 while price is above the Supertrend line, -1 below."""
    a = atr(d, n).to_numpy()
    hl2 = ((d["high"] + d["low"]) / 2).to_numpy()
    c = d["close"].to_numpy()
    ub, lb = hl2 + mult * a, hl2 - mult * a
    fu, fl = ub.copy(), lb.copy()
    out = np.zeros(len(c))
    dirn = 1
    for i in range(1, len(c)):
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        if dirn == 1 and c[i] < fl[i]:
            dirn = -1
        elif dirn == -1 and c[i] > fu[i]:
            dirn = 1
        out[i] = dirn if np.isfinite(a[i]) else 0
    return pd.Series(out, index=d.index)


def on_hours(s4, idx):
    return s4.reindex(idx, method="ffill")


# ----------------------------- ingredients -------------------------------
def ingredients(bars):
    """All per-coin scores as hourly DataFrames (time x coin)."""
    C = I.panel(bars, "close")
    idx = C.index
    lr = np.log(C).diff()
    vol24 = lr.rolling(24).std()
    daily = vol24 * np.sqrt(24)
    out = {}

    # 1. 7-day channel position (the live breakout_7d signal), -1..+1
    out["breakout"] = I.channel_pos(bars, 168).reindex(idx)

    # 2. moving-average ladder order (Freqtrade MultiMa): share of adjacent MA
    #    pairs in order, -1 (all falling) .. +1 (all rising)
    mas = [C.rolling(n).mean() for n in (24, 48, 96, 168, 336)]
    ladder = sum(np.sign(mas[i] - mas[i + 1]) for i in range(len(mas) - 1)) / (len(mas) - 1)
    out["ma_ladder"] = (ladder + np.sign(C - mas[0])) / 2

    # 3. Supertrend vote on 4h bars (Freqtrade Supertrend, Hummingbot supertrend_v1)
    st, adx4, sma50d = {}, {}, {}
    for c, df in bars.items():
        d4 = to4h(df)
        v = (supertrend_dir(d4, 10, 2.0) + supertrend_dir(d4, 14, 3.0) + supertrend_dir(d4, 21, 4.0)) / 3
        st[c] = on_hours(v, idx)
        adx4[c] = on_hours(adx(d4, 14), idx)
    out["supertrend"] = pd.DataFrame(st)

    # 4. dip-buying only against the long trend (Connors RSI2 idea):
    #    fade the last day's move, but only in the direction of the 7-day trend
    r24 = np.log(C / C.shift(24)) / daily
    trend7 = np.sign(np.log(C / C.rolling(168).mean()))
    fade = (-r24 / 2.5).clip(-1, 1)
    out["dip_in_trend"] = fade.where(np.sign(fade) == trend7, 0.0)

    # 5. stretch vs BTC (Hummingbot stat_arb): z-score of the coin/BTC ratio over
    #    30 days, faded (-z), BTC itself scores 0
    ratio = np.log(C.div(C["BTC"], axis=0))
    z = (ratio - ratio.rolling(720).mean()) / ratio.rolling(720).std()
    out["vs_btc_revert"] = (-z / 2).clip(-1, 1)
    out["vs_btc_revert"]["BTC"] = 0.0

    # 6. 3-day momentum in daily moves (trend_3d), squashed
    out["trend3d"] = np.tanh(np.log(C / C.shift(72)) / (daily * np.sqrt(3)) / 1.5)

    # filters (not signals)
    filt = {
        "adx": pd.DataFrame(adx4),
        "long_trend": np.sign(np.log(C / C.rolling(1200).mean())),       # ~50-day SMA
        "btc_trend": pd.DataFrame({c: np.sign(np.log(C["BTC"] / C["BTC"].rolling(1200).mean())) for c in C}),
    }
    return out, filt


def at_decisions(df):
    return df[(df.index.hour + 1) % I.DECIDE_EVERY == 0]


# ----------------------------- combinations ------------------------------
TREND_PARTS = ["breakout", "ma_ladder", "supertrend", "trend3d"]


def combine(parts, filt, names, gate=None):
    s = sum(parts[n] for n in names) / len(names)
    if gate in ("adx", "adx+long", "adx+btc"):
        s = s.where(filt["adx"] > 20, 0.0)
    if gate in ("long", "adx+long"):
        s = s.where(np.sign(s) == filt["long_trend"], 0.0)
    if gate in ("btc", "adx+btc"):
        s = s.where(np.sign(s) == filt["btc_trend"], 0.0)
    return s


COMBOS = {
    # name: (ingredients, gate, trading settings)
    "breakout_7d (live)":     (["breakout"], None, {"thr": 0.9, "k": 3, "keep": 0.0, "stop": 3.0}),
    "breakout_7d hold-to-opposite": (["breakout"], None, {"thr": 0.9, "k": 3, "keep": -0.5, "stop": 3.0}),
    "trend_blend":            (TREND_PARTS, None, {"thr": 0.7, "k": 3, "keep": 0.2, "stop": 3.0}),
    "trend_blend +adx":       (TREND_PARTS, "adx", {"thr": 0.7, "k": 3, "keep": 0.2, "stop": 3.0}),
    "trend_blend +long":      (TREND_PARTS, "long", {"thr": 0.7, "k": 3, "keep": 0.2, "stop": 3.0}),
    "trend_blend +btc":       (TREND_PARTS, "btc", {"thr": 0.7, "k": 3, "keep": 0.2, "stop": 3.0}),
    "trend_blend +adx+long":  (TREND_PARTS, "adx+long", {"thr": 0.7, "k": 3, "keep": 0.2, "stop": 3.0}),
    "all_six":                (TREND_PARTS + ["dip_in_trend", "vs_btc_revert"], None,
                               {"thr": 0.5, "k": 3, "keep": 0.2, "stop": 3.0}),
    "all_six +adx+long":      (TREND_PARTS + ["dip_in_trend", "vs_btc_revert"], "adx+long",
                               {"thr": 0.5, "k": 3, "keep": 0.2, "stop": 3.0}),
}


# ----------------------------- runner ------------------------------------
def load():
    bars, funding = I.load_history()
    tape = I.make_tape(bars, funding)
    parts, filt = ingredients(bars)
    return bars, tape, parts, filt


def run(tape, bars, sig, cfg, start, end=None):
    bk = I.simulate(tape, at_decisions(sig), cfg, start, end)
    return bk, I.stats(bk, bars["BTC"]["close"])


def line(name, s):
    return (f"{name:<32} {s['total']:+7.1%}  Sharpe {s['sharpe']:+.2f}  worst fall {s['max_dd']:6.1%}  "
            f"trades/day {s['trades_per_day']:.2f}  hold {s.get('hold_hours_median', 0) / 24:.1f}d  "
            f"PF {s.get('profit_factor') or 0:.2f}  months+ {s.get('months_green') or 0:.0%}")


def daily_returns(bk):
    m = pd.DataFrame(bk.marks)
    return pd.Series(m["equity"].values, index=pd.to_datetime(m["time"])).resample("1D").last().pct_change()


def cmd_parts():
    bars, tape, parts, filt = load()
    print("\nEach ingredient alone, test years 2021-07 .. 2024 (thr 0.7, keep 0.2, k 3, stop 3):")
    curves = {}
    for n in parts:
        bk, s = run(tape, bars, parts[n], {"thr": 0.7, "k": 3, "keep": 0.2, "stop": 3.0}, TEST_START, VALID_END)
        curves[n] = daily_returns(bk)
        print(line(n, s))
    print("\nDaily-return correlation:")
    print(pd.DataFrame(curves).dropna().corr().round(2).to_string())


def cmd_combos():
    bars, tape, parts, filt = load()
    print("\nCombinations, test years 2021-07 .. 2024 only:")
    rows = []
    for name, (names, gate, cfg) in COMBOS.items():
        bk, s = run(tape, bars, combine(parts, filt, names, gate), cfg, TEST_START, VALID_END)
        print(line(name, s))
        rows.append({"combo": name, **{k: v for k, v in s.items() if not isinstance(v, str)}})
    pd.DataFrame(rows).to_csv(f"{I.DIR}/combos_test.csv", index=False)


def cmd_final(name):
    bars, tape, parts, filt = load()
    names, gate, cfg = COMBOS[name]
    sig = combine(parts, filt, names, gate)
    for tag, a, b in (("test 2021-07..2024", TEST_START, VALID_END), ("recent 2025+", VALID_END, None)):
        _, s = run(tape, bars, sig, cfg, a, b)
        print(f"{tag:<20}", line(name, s), f" BTC {s.get('btc', 0):+.0%}")
    base = COMBOS["breakout_7d (live)"]
    for tag, a, b in (("test 2021-07..2024", TEST_START, VALID_END), ("recent 2025+", VALID_END, None)):
        _, s = run(tape, bars, combine(parts, filt, *base[:2]), base[2], a, b)
        print(f"{tag:<20}", line("breakout_7d (live)", s))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "combos"
    {"parts": cmd_parts, "combos": cmd_combos}.get(cmd, lambda: cmd_final(" ".join(sys.argv[2:])))()
