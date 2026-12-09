"""The cello's pizzicato against the Philharmonia cellist's (docs/strings/CELLO_PLAN.md "Pizzicato's
refit"): his two pizzicato phrases (C2, p and ff: a melody C2-A3, a note ~0.7 s) note by note, and
the model plucking the same pitches at the same spacing and dynamic. Per note: the pluck's colour,
the first 100 ms from the envelope's peak in third octaves dB re the 250-1000 Hz bands; and the
free decay, the level 0.3 and 0.6 s after the peak re the peak (10 ms RMS). The medians over the
notes, ours minus his: a shape and a decay, so the room's level and the recording's gain drop out.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_pizz_phil.py
        [--set NAME=VALUE ...] [--pluck slip_s=1.6e-3 width_m=0.012] [--finger k_n_m=...]
        [--tag NAME]

``--set``: ``cello.PROFILE`` entries (``PIZZ_X_M``, ...); ``--pluck``: ``cello.PLUCK``'s fields.
-> reports/strings/cello/pizz/phil/<tag>.json
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "pizz" / "phil"
BANDS = (250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000)
REF = (250, 315, 400, 500, 630, 800, 1000)
EARLY_S = 0.1
LATER_S = (0.3, 0.6)
DYN_VEL = {"piano": 0.3, "fortissimo": 0.9}
SPACING_S = 0.7


def _env_db(x: np.ndarray, fs: float) -> np.ndarray:
    h = max(int(0.01 * fs), 1)
    return 10 * np.log10(np.convolve(x * x, np.ones(h) / h, "same") + 1e-20)


def note_measure(x: np.ndarray, fs: float, a: float, b: float) -> dict | None:
    """The note plucked near ``a`` (its peak within a - 0.05 .. a + 0.25 s), heard until ``b``."""
    e = _env_db(x, fs)
    i0, i1 = max(int((a - 0.05) * fs), 0), min(int((a + 0.25) * fs), x.size)
    if i1 - i0 < int(0.05 * fs):
        return None
    pk = i0 + int(np.argmax(e[i0:i1]))
    seg = x[max(pk - int(0.005 * fs), 0) : pk + int(EARLY_S * fs)]
    w = seg * np.hanning(seg.size)
    n = 1 << int(np.ceil(np.log2(max(seg.size * 4, 4096))))
    p = np.abs(np.fft.rfft(w, n)) ** 2
    f = np.fft.rfftfreq(n, 1 / fs)

    def band(c):
        return p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum()

    ref = sum(band(c) for c in REF)
    out = {"bands_db": [round(float(10 * np.log10(band(c) / ref + 1e-30)), 2) for c in BANDS]}
    for t in LATER_S:
        j = pk + int(t * fs)
        out[f"at_{t}_db"] = (
            round(float(e[j] - e[pk]), 2) if j < x.size and pk / fs + t < b else None
        )
    return out


def his_notes() -> dict:
    """dyn -> [(onset s, midi, next onset s)] and the measures, from his two phrases."""
    from tutti.strings.violin import philharmonia as ph

    res = {}
    for s in ph.samples("pizz-normal", instrument="cello"):
        x, fs = ph.load(s)
        f0 = 440 * 2 ** ((s.midi - 69) / 12)
        segs = [(a, m) for a, _b, m in ph.phrase_notes(x, fs, f0 / 2 ** (13 / 12), f0 * 2 ** (25 / 12),
                                                       min_s=0.1)]  # fmt: skip
        # one note per pluck: drop splits closer than 0.35 s and the tracker's octave slips under C2
        notes = []
        for a, m in segs:
            if m < 36 or (notes and a - notes[-1][0] < 0.35):
                continue
            notes.append((a, m))
        rows = []
        for k, (a, m) in enumerate(notes):
            b = notes[k + 1][0] if k + 1 < len(notes) else x.size / fs
            r = note_measure(x, fs, a, b)
            if r:
                rows.append({"midi": m, "onset_s": round(a, 3), "next_s": round(b - a, 3), **r})
        res[s.dynamic] = rows
    return res


def _model(job: tuple) -> tuple[str, list]:
    dyn, midis, sets, pluck, finger, engine = job
    from dataclasses import replace

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    for kv in sets:
        k, v = kv.split("=", 1)
        ce.PROFILE[k] = ast.literal_eval(v)
    if finger:
        ce.set_finger(**finger)
    if pluck:
        ce.PLUCK = replace(ce.PLUCK, **{k: float(v) for k, v in (kv.split("=") for kv in pluck)})
    t0 = 0.3
    ev = []
    for k, m in enumerate(midis):
        a = t0 + k * SPACING_S
        ev += [Event(a, m, True, DYN_VEL[dyn]), Event(a + SPACING_S * 0.95, m, False)]
    dur = t0 + len(midis) * SPACING_S + 0.5
    ctl = ce.perform(ev, dur, seed=7, pizz=[(0.0, dur + 1.0)])
    out = ce.simulate(ctl, engine=engine)
    fs = en.FS_SIM
    x = np.asarray(out["radiated"], float)
    rows = []
    for k, m in enumerate(midis):
        a = t0 + k * SPACING_S
        r = note_measure(x, fs, a, a + SPACING_S)
        if r:
            rows.append({"midi": m, **r})
    return dyn, rows


def compare(his: list, ours: list) -> dict:
    d = np.array(
        [np.array(o["bands_db"]) - np.array(h["bands_db"]) for h, o in zip(his, ours, strict=True)]
    )
    med = np.median(d, axis=0)
    hi = [i for i, c in enumerate(BANDS) if c >= 630]
    out = {
        "bands_diff_db": [round(float(v), 1) for v in med],
        "shape_rms_db": round(float(np.sqrt(np.mean(med[hi] ** 2))), 2),
        "top_diff_db": round(float(np.mean(med[[i for i, c in enumerate(BANDS) if c >= 2500]])), 1),
    }
    for t in LATER_S:
        k = f"at_{t}_db"
        v = [
            o[k] - h[k]
            for h, o in zip(his, ours, strict=True)
            if o.get(k) is not None and h.get(k) is not None
        ]
        out[f"decay_{t}_diff_db"] = round(float(np.median(v)), 1) if v else None
        out[f"his_{t}_db"] = round(float(np.median([h[k] for h in his if h.get(k) is not None])), 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--pluck", nargs="*", default=[])
    ap.add_argument("--finger", nargs="*", default=[], help="cello.FINGER fields, k_n_m=...")
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--engine", default=None, help="python: the reference (Pluck.snap)")
    a = ap.parse_args()
    finger = {k: float(v) for k, v in (kv.split("=") for kv in a.finger)}
    his = his_notes()
    jobs = [
        (d, [r["midi"] for r in rows], a.set, a.pluck, finger, a.engine) for d, rows in his.items()
    ]
    with ProcessPoolExecutor(len(jobs)) as ex:
        ours = dict(ex.map(_model, jobs))
    res = {"set": a.set, "pluck": a.pluck, "finger": finger, "bands_hz": list(BANDS)}
    for d in his:
        res[d] = {"notes": len(his[d]), **compare(his[d], ours[d])}
        print(d, json.dumps(res[d]))
    OUT.mkdir(parents=True, exist_ok=True)
    res["his"], res["ours"] = his, ours
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
