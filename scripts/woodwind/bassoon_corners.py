"""The bassoon reed's corners against the measured reed
(docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md steps 1-2): the closing pulse's edges and the
opening's spectrum, ours against Ishibashi & Idogawa 1985
(``data/datasheets/ishibashi_1985_fig8_fig12.csv``, scripts/woodwind/digitize_ishibashi_1985.py).

The measure, on a trace normalized per period as Ishibashi's Fig. 8 (v = 1 - S / S_max: 1 shut, 0 at
the period's widest opening; S / S0 is the tip height's proportion in Grothe's S = 2/3 w h):

- 'close': ½ open -> 10 % (v 0.5 -> 0.9), the closing's last half;
- 'open': 10 % -> ½ (v 0.9 -> 0.5), the reopening;
- 'foot': v 0.3 -> 0.5, the closing's start;
- 'w50' / 'w90': the pulse's width at v 0.5 / 0.9 (the near-shut time);
- 'plateau': the median v between pulses (the open phase's opening, 1 - v of the widest).

The spectra: the harmonic levels of the opening (and the mouthpiece pressure), dB re the strongest,
averaged over 0.5-1 / 1-2 / 2-3 / 3-4 kHz, against Fig. 12's curves (their envelope's mean over the
same bands, re its maximum).

    uv run python scripts/woodwind/bassoon_corners.py data            # Ishibashi's measures
    uv run python scripts/woodwind/bassoon_corners.py run base smooth0.1 --jobs 12
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b  # noqa: E402
from bassoon_pp_god import refine_f0  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/datasheets/ishibashi_1985_fig8_fig12.csv"
OUT = ROOT / "reports/woodwind/bassoon/corners"
LEVELS = (0.3, 0.5, 0.7, 0.9)
BANDS = ((500, 1000), (1000, 2000), (2000, 3000), (3000, 4000))
EDGE_NOTES = ("G2",)  # Fig. 8
SPEC_NOTES = ("C2", "E2")  # Fig. 12
DYNS = ("pp", "mf", "ff")

# Probes (docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md step 2): BassoonReed fields, '_wall' the
# bore's wall loss (a key of bassoon_b3.WALLS).
VARIANTS: dict[str, dict] = {
    "base": {},
    "wall": {"_wall": "grothe"},
    # (a) the area's rounding near closure, se = s^2 / (s + smooth_s S0) (double_reed's form;
    # off in main). Widths x S0, a sweep (design: probe).
    "smooth0.05": {"smooth_s": 0.05},
    "smooth0.1": {"smooth_s": 0.1},
    "smooth0.2": {"smooth_s": 0.2},
    "smooth0.4": {"smooth_s": 0.4},
}


def _measures(t_r: dict, t_f: dict, plateau: float) -> dict:
    return {
        "close_ms": t_r[0.9] - t_r[0.5],
        "open_ms": t_f[0.5] - t_f[0.9],
        "foot_ms": t_r[0.5] - t_r[0.3],
        "w50_ms": t_f[0.5] - t_r[0.5],
        "w90_ms": t_f[0.9] - t_r[0.9],
        "plateau_v": plateau,
    }


def ishibashi_edges() -> dict[str, list[dict]]:
    """Fig. 8's measures per panel: one per pulse and stroke (inner / outer on each flank)."""
    fl: dict[tuple, list] = defaultdict(list)
    up: dict[str, list] = defaultdict(list)
    with open(DATA, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["figure"] != "8":
                continue
            if r["kind"] in ("upper", "lower"):
                if r["kind"] == "upper":
                    up[r["panel"]].append(float(r["y"]))
                continue
            side, tag, pc = r["kind"].split("_")
            fl[(r["panel"], pc, tag, side)].append((float(r["y"]), float(r["x"])))
    out: dict[str, list[dict]] = defaultdict(list)
    for panel, pc, tag, side in sorted(fl):
        if side != "rise":
            continue
        t = {}
        for s in ("rise", "fall"):
            a = np.array(sorted(fl[(panel, pc, tag, s)]))
            t[s] = {lv: float(np.median(a[np.abs(a[:, 0] - lv) < 0.012, 1])) for lv in LEVELS}
        m = _measures(t["rise"], t["fall"], float(np.median(up[panel])))
        out[panel].append({"pulse": int(pc), "stroke": tag, **m})
    return out


def ishibashi_bands() -> dict[str, list[float]]:
    """Fig. 12: the envelope's mean dB re its maximum over BANDS, per panel."""
    acc: dict[str, list] = defaultdict(list)
    with open(DATA, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["figure"] == "12":
                acc[r["panel"]].append((float(r["x"]), float(r["y"])))
    out = {}
    for panel, pts in acc.items():
        a = np.array(pts)
        out[panel] = [float(a[(a[:, 0] >= lo) & (a[:, 0] < hi), 1].mean()) for lo, hi in BANDS]
    return out


def edges(s: np.ndarray, fs: float) -> dict | None:
    """The measures on a model's S / S0 (the sustain), medians over its closing pulses. A pulse:
    S under 0.1 of the sustain's 99th percentile; v per pulse re the widest opening between its
    neighbours."""
    s = np.asarray(s, float)
    smax = np.percentile(s, 99)
    low = s < 0.1 * smax
    d = np.diff(np.concatenate(([0], low.astype(np.int8), [0])))
    st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    if st.size < 4:
        return None
    rows = []
    for k in range(1, st.size - 1):
        a, z = en[k - 1], st[k + 1]
        seg = s[a:z]
        sm = seg.max()
        v = 1 - seg / sm
        pk = int(np.argmax(v[st[k] - a : en[k] - a])) + st[k] - a
        t_r, t_f = {}, {}
        for lv in LEVELS:
            i = pk
            while i > 0 and v[i] >= lv:
                i -= 1
            j = pk
            while j < v.size - 1 and v[j] >= lv:
                j += 1
            if i == 0 or j == v.size - 1:
                break
            t_r[lv] = (i + (lv - v[i]) / (v[i + 1] - v[i])) / fs * 1e3
            t_f[lv] = (j - 1 + (v[j - 1] - lv) / (v[j - 1] - v[j])) / fs * 1e3
        if len(t_r) < len(LEVELS):
            continue
        w = int(round(1e-3 * (t_f[0.5] - t_r[0.5]) * fs))
        mask = np.ones(v.size, bool)
        mask[max(int(t_r[0.3] * fs / 1e3) - w, 0) : int(t_f[0.3] * fs / 1e3) + w] = False
        rows.append(_measures(t_r, t_f, float(np.median(v[mask])) if mask.any() else math.nan))
    if not rows:
        return None
    out = {k: float(np.median([r[k] for r in rows])) for k in rows[0]}
    out["pulses_per_s"] = st.size / (s.size / fs)
    return out


def harmonic_db(x: np.ndarray, fs: float, f0: float, fmax: float = 4000.0) -> tuple:
    """The harmonic frequencies and levels (dB re the strongest) to fmax."""
    x = x - x.mean()
    nfft = 1 << int(np.ceil(np.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    k = np.arange(1, int(fmax / f0) + 1)
    lv = np.array([sp[np.abs(f - kk * f0) < 0.3 * f0].max() for kk in k])
    return k * f0, 20 * np.log10(lv / lv.max() + 1e-12)


def harmonic_bands(x: np.ndarray, fs: float, f0: float) -> list[float]:
    """The harmonic levels (dB re the strongest) averaged over BANDS."""
    x = x - x.mean()
    nfft = 1 << int(np.ceil(np.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    k = np.arange(1, int(4000 / f0) + 1)
    lv = np.array([sp[np.abs(f - kk * f0) < 0.3 * f0].max() for kk in k])
    db = 20 * np.log10(lv / lv.max() + 1e-12)
    fk = k * f0
    return [float(db[(fk >= lo) & (fk < hi)].mean()) for lo, hi in BANDS]


def work(args: tuple[str, str, dict]) -> dict:
    note, dyn, kw = args
    kw = dict(kw)
    wall = kw.pop("_wall", "engine")
    r = b.play(note, dyn, reed_kw=kw or None, wall=wall, full=True)
    a = b.analyse(r)
    fs = float(b.FS_SIM)
    i0 = int(b.BODY_S * fs)
    s = r["reed_s0_full"][i0:]
    mp = r["probe_full"][i0:]  # at Ishibashi's probe, 35 mm from the tip
    out = {"note": note, "dyn": dyn, "regimes": a["regimes"], "cents": a["cents"],
           "closed": a["closed"], "prms_pm": a["pr_rms_pa"] / a["pm_pa"]}  # fmt: skip
    out["edges"] = edges(s, fs)
    f0 = refine_f0(mp[: int(1.0 * fs)] - mp.mean(), fs, b.hz(b.midi(note)), span_c=100.0)
    out["f0_hz"] = f0
    out["opening_bands"] = harmonic_bands(s, fs, f0)
    out["pressure_bands"] = harmonic_bands(mp, fs, f0)
    for key, x in (("opening", s), ("pressure", mp)):
        fk, db = harmonic_db(x, fs, f0, 5000.0)
        out[f"{key}_harm_db"] = db.round(2).tolist()
    rad = r["radiated"][int(b.BODY_S * 48000) :]
    from bassoon_pp_probe import hf_measures

    out["radiated_above_1k_db"] = hf_measures(rad[:48000], 48000.0, f0)["above_1k_db"]
    ts = b.tinysol(note, dyn)
    if ts is not None:
        x = ts[0][: int(ts[1])]
        f0t = refine_f0(x, ts[1], b.hz(b.midi(note)), span_c=80.0)
        out["tinysol_above_1k_db"] = hf_measures(x, ts[1], f0t)["above_1k_db"]
    out["radiated_harm_db"] = harmonic_db(rad, 48000.0, f0, 5000.0)[1].round(2).tolist()
    return out


def show_data() -> None:
    print("Ishibashi & Idogawa 1985 Fig. 8 (G2): per pulse and stroke, ms")
    hdr = "close  open  foot   w50   w90  plateau_v"
    for panel, rows in ishibashi_edges().items():
        print(f" {panel}: {hdr}")
        for r in rows:
            print(
                f"  pulse {r['pulse']:3} {r['stroke']:5} {r['close_ms']:5.2f} {r['open_ms']:5.2f} "
                f"{r['foot_ms']:5.2f} {r['w50_ms']:5.2f} {r['w90_ms']:5.2f} {r['plateau_v']:6.2f}"
            )
    print("Fig. 12: mean dB re max over " + ", ".join(f"{lo}-{hi}" for lo, hi in BANDS))
    for panel, v in ishibashi_bands().items():
        print(f"  {panel:12} " + " ".join(f"{x:+6.1f}" for x in v))


def run(names: list[str], jobs: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data_b = ishibashi_bands()
    for name in names:
        kw = VARIANTS[name]
        tasks = [(n, d, kw) for n in EDGE_NOTES + SPEC_NOTES for d in DYNS]
        with ProcessPoolExecutor(jobs) as ex:
            res = list(ex.map(work, tasks))
        print(f"== {name} {json.dumps(kw)}")
        for r in res:
            e = r["edges"]
            whole = all(g == "note" for g in r["regimes"])
            c = "  -" if r["cents"] is None else f"{r['cents']:+4.0f}c"
            head = f" {r['note']:3} {r['dyn']} {'o' if whole else '.'} {c} closed {r['closed']:.2f}"
            if "radiated_above_1k_db" in r:
                ts = r.get("tinysol_above_1k_db")
                head += f" >1k {r['radiated_above_1k_db']:+5.1f}" + (
                    f" (TinySOL {ts:+5.1f})" if ts is not None else ""
                )
            if e is None:
                print(head + " | no closing pulses")
            else:
                print(
                    head + f" | close {e['close_ms']:.2f} open {e['open_ms']:.2f} foot "
                    f"{e['foot_ms']:.2f} w50 {e['w50_ms']:.2f} w90 {e['w90_ms']:.2f} plateau "
                    f"{e['plateau_v']:.2f} | {e['pulses_per_s'] / r['f0_hz']:.1f} pulses/period"
                )
            if r["note"] in SPEC_NOTES:
                ob, pb = r["opening_bands"], r["pressure_bands"]
                do, dp = data_b[f"{r['note']}_opening"], data_b[f"{r['note']}_pressure"]
                print(
                    "      opening re Ishibashi "
                    + " ".join(f"{x - y:+5.1f}" for x, y in zip(ob, do, strict=True))
                    + " | pressure "
                    + " ".join(f"{x - y:+5.1f}" for x, y in zip(pb, dp, strict=True))
                )
        (OUT / f"{name}.json").write_text(
            json.dumps({"variant": kw, "rows": res}, indent=1) + "\n", encoding="utf-8",
            newline="\n",
        )  # fmt: skip


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("data", "run"))
    ap.add_argument("variants", nargs="*")
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args()
    if a.cmd == "data":
        show_data()
    else:
        run(a.variants or ["base"], a.jobs)
