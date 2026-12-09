"""The pizzicato's top (docs/strings/CELLO_ARTICULATIONS_HANDOFF_2.md B): is the Philharmonia
cellist's 6-8 kHz in the first 100 ms a click at the release (a burst of a few ms) or the
string's own high partials (decaying with the note)? Per note of his two phrases and the model's
on the same pitches (``cello_pizz_phil``'s): the band's envelope (1 ms RMS) from the broadband
peak, re the band's own peak; the share of the band's first-100-ms energy inside its first 5 ms;
the band's level re the 250-1000 Hz bands over 0-5 ms and 5-100 ms.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_pizz_click.py
        [--pluck NAME=VALUE ...] [--engine python] [--tag NAME]

-> reports/strings/cello/pizz/click/<tag>.json
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "pizz" / "click"
TOP = (5600.0, 9000.0)  # the 6.3 and 8 kHz third octaves
REF = (220.0, 1120.0)  # the 250-1000 Hz third octaves
PROFILE_MS = (-5, 0, 1, 2, 3, 5, 8, 12, 20, 30, 50, 80)


def _band_env(x: np.ndarray, fs: float, lo: float, hi: float) -> np.ndarray:
    sos = signal.butter(4, (lo, hi), "bandpass", fs=fs, output="sos")
    y = signal.sosfiltfilt(sos, x)
    h = max(int(0.001 * fs), 1)
    return np.convolve(y * y, np.ones(h) / h, "same")


def measure(x: np.ndarray, fs: float, a: float) -> dict | None:
    i0, i1 = max(int((a - 0.05) * fs), 0), min(int((a + 0.25) * fs), x.size)
    if i1 - i0 < int(0.05 * fs):
        return None
    seg0 = max(i0 - int(0.05 * fs), 0)
    xx = x[seg0 : min(i1 + int(0.2 * fs), x.size)]
    broad = np.convolve(xx * xx, np.ones(int(0.01 * fs)) / int(0.01 * fs), "same")
    k0 = i0 - seg0
    pk = k0 + int(np.argmax(broad[k0 : k0 + (i1 - i0)]))
    top = _band_env(xx, fs, *TOP)
    ref = _band_env(xx, fs, *REF)
    # the band's onset: its first sample within 20 dB of its peak over the note's first 100 ms
    w0, w1 = max(pk - int(0.03 * fs), 0), min(pk + int(0.1 * fs), xx.size)
    tp = top[w0:w1]
    on = w0 + int(np.argmax(tp > tp.max() * 0.01))
    e100 = top[on : on + int(0.1 * fs)].sum()
    e5 = top[on : on + int(0.005 * fs)].sum()
    r_early = ref[on : on + int(0.005 * fs)].mean()
    r_late = ref[on + int(0.005 * fs) : on + int(0.1 * fs)].mean()
    prof = []
    for ms in PROFILE_MS:
        j = on + int(ms * 1e-3 * fs)
        prof.append(
            round(float(10 * np.log10(top[j] / tp.max() + 1e-20)), 1) if 0 <= j < top.size else None
        )
    return {
        "first5ms_share": round(float(e5 / (e100 + 1e-30)), 3),
        "top_re_ref_0_5ms_db": round(
            float(10 * np.log10(top[on : on + int(0.005 * fs)].mean() / r_early)), 1
        ),
        "top_re_ref_5_100ms_db": round(
            float(10 * np.log10(top[on + int(0.005 * fs) : on + int(0.1 * fs)].mean() / r_late)), 1
        ),
        "onset_vs_peak_ms": round(float((on - pk) / fs * 1e3), 1),
        "profile_db": prof,
    }  # fmt: skip


def his() -> dict:
    from cello_pizz_phil import his_notes

    from tutti.strings.violin import philharmonia as ph

    notes = his_notes()
    out = {}
    for s in ph.samples("pizz-normal", instrument="cello"):
        x, fs = ph.load(s)
        rows = []
        for r in notes[s.dynamic]:
            m = measure(np.asarray(x, float), fs, r["onset_s"])
            if m:
                rows.append({"midi": r["midi"], **m})
        out[s.dynamic] = rows
    return out


def _model(job: tuple) -> tuple[str, list]:
    dyn, midis, pluck, engine = job
    from dataclasses import replace

    from cello_pizz_phil import DYN_VEL, SPACING_S

    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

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
    x = ce.to_wav(np.asarray(out["radiated"], float), 48000)
    rows = []
    for k, m in enumerate(midis):
        r = measure(x, 48000.0, t0 + k * SPACING_S)
        if r:
            rows.append({"midi": m, **r})
    return dyn, rows


def summary(rows: list) -> dict:
    def med(k):
        return round(float(np.median([r[k] for r in rows])), 2)

    prof = np.array([[np.nan if v is None else v for v in r["profile_db"]] for r in rows])
    return {
        "first5ms_share": med("first5ms_share"),
        "top_re_ref_0_5ms_db": med("top_re_ref_0_5ms_db"),
        "top_re_ref_5_100ms_db": med("top_re_ref_5_100ms_db"),
        "profile_ms": list(PROFILE_MS),
        "profile_db": [round(float(v), 1) for v in np.nanmedian(prof, axis=0)],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pluck", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--engine", default=None, help="rust | python (cello.ENGINE)")
    a = ap.parse_args()
    h = his()
    jobs = [(d, [r["midi"] for r in rows], a.pluck, a.engine) for d, rows in h.items()]
    with ProcessPoolExecutor(len(jobs)) as ex:
        ours = dict(ex.map(_model, jobs))
    res = {"pluck": a.pluck}
    for d in h:
        res[d] = {"his": summary(h[d]), "ours": summary(ours[d])}
        print(d, "his ", json.dumps(res[d]["his"]))
        print(d, "ours", json.dumps(res[d]["ours"]))
    res["rows"] = {"his": h, "ours": ours}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
