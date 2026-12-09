"""Col legno battuto, the real cellist's (docs/strings/CELLO_PLAN.md "Col legno"): the Philharmonia
cellist's 18 battuto notes (0.25 s, mezzo-forte) against his ordinary 0.25 s notes (forte and
mezzo-piano, the nearest pitch) and Iowa's mf pizzicato on the same pitch (a strike and a pluck both
leave a free string). Per note: the peak and the 0-250 ms level (dBFS); the envelope (5 ms RMS, re
its peak) at 5-300 ms; the decay rate fitted over 30-200 ms; the centroid over 0-20 and 20-150 ms
(Hz and in harmonics); the fundamental re the strongest harmonic over 20-150 ms; the share of the
first 10 ms above 4 kHz. Medians over the notes. -> reports/strings/cello/articulations/col_legno/
reference.json

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_col_legno_ref.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "articulations" / "col_legno"
ENV_MS = (5, 10, 20, 50, 100, 200, 300)


def onset(x: np.ndarray, fs: float) -> int:
    """The first sample within 20 dB of the 1 ms envelope's peak, less 2 ms."""
    h = max(int(0.001 * fs), 1)
    e = np.convolve(x * x, np.ones(h) / h, "same")
    i = int(np.argmax(e > e.max() * 0.01))
    return max(i - int(0.002 * fs), 0)


def centroid(x: np.ndarray, fs: float) -> float:
    w = np.hanning(x.size)
    p = np.abs(np.fft.rfft(x * w)) ** 2
    f = np.fft.rfftfreq(x.size, 1 / fs)
    m = (f > 50) & (f < 16000)
    return float((f[m] * p[m]).sum() / p[m].sum())


def h1_re_max(x: np.ndarray, fs: float, f0: float) -> float:
    n = max(x.size, int(fs * 0.25))
    p = np.abs(np.fft.rfft(x * np.hanning(x.size), n)) ** 2
    f = np.fft.rfftfreq(n, 1 / fs)
    h = [p[np.abs(f - k * f0) < 0.3 * f0].max() for k in range(1, 11) if k * f0 < fs / 2.2]
    return float(10 * np.log10(h[0] / max(h)))


def measure(x: np.ndarray, fs: float, f0: float) -> dict:
    x = np.asarray(x, float)
    a = onset(x, fs)
    y = x[a:]
    w = max(int(0.005 * fs), 1)
    env = 10 * np.log10(np.maximum(np.convolve(y * y, np.ones(w) / w, "same"), 1e-20))
    pk = int(np.argmax(env[: int(0.05 * fs)]))
    e_at = {}
    for ms in ENV_MS:
        i = pk + int(ms * 1e-3 * fs)
        e_at[f"env_{ms}ms_db"] = round(float(env[i] - env[pk]), 1) if i < env.size else None
    i0, i1 = pk + int(0.03 * fs), min(pk + int(0.2 * fs), env.size)
    t = np.arange(i0, i1) / fs
    slope = float(np.polyfit(t, env[i0:i1], 1)[0]) if i1 - i0 > 10 else None
    s0, s1, s2 = y[: int(0.02 * fs)], y[int(0.02 * fs) : int(0.15 * fs)], y[: int(0.01 * fs)]
    p = np.abs(np.fft.rfft(s2 * np.hanning(s2.size))) ** 2
    f = np.fft.rfftfreq(s2.size, 1 / fs)
    return {
        "peak_dbfs": round(float(20 * np.log10(np.abs(y).max() + 1e-12)), 1),
        "level_0_250ms_dbfs": round(float(10 * np.log10(np.mean(y[: int(0.25 * fs)] ** 2))), 1),
        **e_at,
        "decay_db_s": round(slope, 1) if slope is not None else None,
        "centroid_0_20ms_hz": round(centroid(s0, fs)),
        "centroid_20_150ms_hz": round(centroid(s1, fs)),
        "centroid_20_150ms_harm": round(centroid(s1, fs) / f0, 2),
        "h1_re_max_db": round(h1_re_max(s1, fs, f0), 1),
        "above_4k_0_10ms": round(float(p[f > 4000].sum() / p[f > 50].sum()), 3),
    }


def _med(rows: list[dict]) -> dict:
    out = {}
    for k in rows[0]:
        v = [r[k] for r in rows if r.get(k) is not None]
        out[k] = round(float(np.median(v)), 3) if v else None
    return out


def main() -> None:
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import philharmonia as ph

    OUT.mkdir(parents=True, exist_ok=True)
    ords = {}
    for dyn in ("forte", "mezzo-piano"):
        for s in ph.samples("arco-normal", dyn, instrument="cello"):
            if "_025_" in s.path.name:
                ords.setdefault(dyn, {})[s.midi] = s
    pizz = cr.pizz_notes("mf")
    rows = {"battuto": [], "ordinary_forte": [], "ordinary_mezzo-piano": [], "iowa_pizz_mf": []}
    per = []
    for s in ph.samples("arco-col-legno-battuto", "mezzo-forte", instrument="cello"):
        f0 = 440 * 2 ** ((s.midi - 69) / 12)
        x, fs = ph.load(s)
        b = measure(x, fs, f0)
        rows["battuto"].append(b)
        row = {"midi": s.midi, "battuto": b}
        for dyn in ("forte", "mezzo-piano"):
            near = min(ords[dyn], key=lambda m, mm=s.midi: abs(m - mm))
            if abs(near - s.midi) <= 2:
                xo, fso = ph.load(ords[dyn][near])
                o = measure(xo, fso, 440 * 2 ** ((near - 69) / 12))
                rows[f"ordinary_{dyn}"].append(o)
                row[f"ordinary_{dyn}"] = o
        hits = [k for k in pizz if k[1] == s.midi]
        if hits:
            ip = measure(pizz[hits[0]], 44100.0, f0)
            rows["iowa_pizz_mf"].append(ip)
            row["iowa_pizz_mf"] = ip
        per.append(row)
    res = {
        "median": {k: _med(v) for k, v in rows.items() if v},
        "n": {k: len(v) for k, v in rows.items()},
    }
    res["per_note"] = per
    for k, v in res["median"].items():
        print(k, res["n"][k], v)
    (OUT / "reference.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
