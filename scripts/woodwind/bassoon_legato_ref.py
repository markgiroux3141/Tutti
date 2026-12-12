"""T7's real reference: the slurred transitions' glide time in Philharmonia's mf legato bassoon
phrases (real instrument samples/Philharmonia bassoon/bassoon/*_phrase_mezzo-forte_legato.mp3).

The notes aren't labelled, so the pitch is tracked blind (YIN, de Cheveigne & Kawahara 2002: 40 ms
frames every 5 ms, 45-900 Hz, threshold 0.15). A note is a run of frames held within 30 c of its
median for 80 ms or more; a transition joins two consecutive notes at least 80 c apart. Its glide:
from the last frame of the old note's run to the first of the new one's (each run's own +-30 c), the
same measure bassoon_slurs.py reports on ours as 'glide_s'.

    uv run python scripts/woodwind/bassoon_legato_ref.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "real instrument samples/Philharmonia bassoon/bassoon"
OUT = ROOT / "reports/woodwind/bassoon/tuning/slurs"
HOP_S, WIN_S, FMIN, FMAX, THR = 0.005, 0.04, 45.0, 900.0, 0.15
HOLD_C, MIN_RUN_S, STEP_C = 30.0, 0.08, 80.0


def yin(x: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    w, hop = int(WIN_S * fs), int(HOP_S * fs)
    tmin, tmax = int(fs / FMAX), int(fs / FMIN)
    ts, f0 = [], []
    lv = []
    for i in range(0, x.size - w - tmax, hop):
        fr = x[i : i + w + tmax]
        lv.append(np.sqrt(np.mean(fr[:w] ** 2)))
        d = np.array([np.sum((fr[:w] - fr[t : t + w]) ** 2) for t in range(tmax + 1)])
        cm = d[1:] * np.arange(1, tmax + 1) / np.maximum(np.cumsum(d[1:]), 1e-20)
        cm = np.concatenate([[1.0], cm])
        cand = np.flatnonzero(cm[tmin:] < THR)
        if cand.size == 0:
            f0.append(np.nan)
        else:
            t = cand[0] + tmin
            while t + 1 <= tmax and cm[t + 1] < cm[t]:
                t += 1
            a, b, c = cm[t - 1], cm[t], cm[min(t + 1, tmax)]
            den = a - 2 * b + c
            tt = t + (0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0)
            f0.append(fs / tt)
        ts.append((i + w / 2) / fs)
    lv = np.array(lv)
    f0 = np.array(f0)
    f0[lv < 0.02 * lv.max()] = np.nan  # silence
    return np.array(ts), f0


def runs(ts: np.ndarray, f0: np.ndarray) -> list[dict]:
    c = 1200 * np.log2(f0 / 440.0)
    out, i, n = [], 0, c.size
    while i < n:
        if not np.isfinite(c[i]):
            i += 1
            continue
        j = i
        while (j + 1 < n and np.isfinite(c[j + 1])
               and abs(c[j + 1] - np.median(c[i : j + 2])) <= HOLD_C):  # fmt: skip
            j += 1
        if ts[j] - ts[i] >= MIN_RUN_S:
            med = float(np.median(c[i : j + 1]))
            out.append({"t0": float(ts[i]), "t1": float(ts[j]), "c": med})
        i = j + 1
    return out


def click_db(x: np.ndarray, fs: float, t_old: float, t_new: float, t_end: float) -> float | None:
    """bassoon_slurs' click on a recording: the 6-16 kHz band's peak (2 ms frames) from 10 ms
    before the old note's run ends to 80 ms after, re its median over the new note's run."""
    from scipy import signal

    sos = signal.butter(6, [6000, min(16000, 0.45 * fs)], "bandpass", fs=fs, output="sos")
    b = signal.sosfiltfilt(sos, x)
    w = int(0.002 * fs)

    def frames(t0, t1):
        i0, i1 = max(0, int(t0 * fs)), min(b.size, int(t1 * fs))
        return np.array([20 * np.log10(np.sqrt(np.mean(b[i : i + w] ** 2)) + 1e-12)
                         for i in range(i0, i1 - w, w)])  # fmt: skip

    pk, held = frames(t_old - 0.01, t_old + 0.08), frames(t_new + 0.02, t_end)
    return float(pk.max() - np.median(held)) if pk.size and held.size else None


def main() -> None:
    files = sorted(REF.glob("*_phrase_mezzo-forte_legato.mp3"))
    res, glides = {}, []
    for f in files:
        x, fs = sf.read(f, always_2d=True)
        x = x.mean(axis=1)
        ts, f0 = yin(x, fs)
        rs = runs(ts, f0)
        tr = []
        for a, b in zip(rs, rs[1:], strict=False):
            if abs(b["c"] - a["c"]) >= STEP_C and b["t0"] - a["t1"] < 0.3:  # slurred, not a rest
                tr.append({"from_c": a["c"], "to_c": b["c"], "glide_s": b["t0"] - a["t1"],
                           "click_db": click_db(x, fs, a["t1"], b["t0"], b["t1"])})  # fmt: skip
        res[f.name] = tr
        glides += [t["glide_s"] for t in tr]
        print(f"{f.name}: {len(tr)} transitions, glide median "
              f"{np.median([t['glide_s'] for t in tr]) * 1e3 if tr else float('nan'):.0f} ms",
              flush=True)  # fmt: skip
    cl = np.array([t["click_db"] for tr in res.values() for t in tr if t["click_db"] is not None])
    g = np.array(glides)
    summ = {"n": int(g.size), "median_ms": float(np.median(g) * 1e3),
            "p10_ms": float(np.percentile(g, 10) * 1e3),
            "p90_ms": float(np.percentile(g, 90) * 1e3),
            "click_db_median": float(np.median(cl)), "click_db_p90": float(np.percentile(cl, 90)),
            "click_db_max": float(cl.max())}  # fmt: skip
    print(summ)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "t7_legato_ref.json").write_text(json.dumps({"summary": summ, "files": res}, indent=1),
                                            encoding="utf-8", newline="\n")  # fmt: skip
    _ = sys


if __name__ == "__main__":
    main()
