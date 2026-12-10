"""VA5's first check: the stop's ring (docs/strings/VIOLA_PLAN.md VA5; the cello's ``cello_ring.py``,
CELLO_PLAN.md "The ring"). Each harmonic's decay rate (dB/s, a line through its STFT track over the
early decay: ``cello_ring.partial_rates``) for both Iowa violas' single plucks (pp / mf / ff) and
the model's plucks on the same notes (mf, seed 1, on Iowa's string), open and stopped apart; and the
model's predicted loss per partial split by where it goes: the string itself (the scheme's two-point
fit), the bridge (4 Z0 Re Y per round trip) and the stop (a Kelvin-Voigt end, 4 Z0 r / ((Z0 + r)^2 +
(k / omega)^2) per round trip).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/viola_ring.py
        [--finger k_n_m=... r_n_s_m=...] [--tag NAME] [--workers 4] [--no-model]

-> reports/strings/viola/ring/<tag>.json and a table by octave band, open / stopped.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cello_ring import OCTAVES, by_band, partial_rates  # noqa: E402

OUT = ROOT / "reports" / "strings" / "viola" / "ring"
# open, and 2, 5, 9 semitones up each string (the cello's choice)
NOTES = {s: tuple(m + o for o in (0, 2, 5, 9)) for s, m in enumerate((48, 55, 62, 69))}
FS_REF = {"iowa96": 44100.0, "iowa12": 96000.0}


def iowa() -> list[dict]:
    from tutti.strings.viola import reference as vr

    out = []
    for ref in ("iowa96", "iowa12"):
        for dyn in vr.DYNAMICS:
            for (s, m), x in vr.pizz_notes(ref, dyn).items():
                if m not in NOTES[s]:
                    continue
                f0 = 440 * 2 ** ((m - 69) / 12)
                fs = FS_REF[ref]
                pr = partial_rates(x, fs, f0, 0.0, x.size / fs)
                out.append({"src": ref, "dyn": dyn, "string": s, "midi": m,
                            "open": m == (48, 55, 62, 69)[s], "partials": pr})  # fmt: skip
    return out


def _apply(finger: dict) -> None:
    from tutti.strings.viola import viola as va

    if finger:
        va.set_finger(**finger)


def predicted(string: int, f0: float, finger: dict) -> list[dict]:
    from dataclasses import replace

    from tutti.strings.viola import viola as va
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import fd

    fg = replace(va.FINGER, **finger) if finger else va.FINGER
    t = va.tensions_n()[string]
    rho = va.rho_l()[string]
    ei = va.ei_n_m2()[string]
    z0 = math.sqrt(t * rho)
    c = math.sqrt(t / rho)
    kappa = math.sqrt(ei / rho)
    sig0, sig1 = fd.losses(*va.t60_points()[string], c, kappa)
    fn = f0 * np.arange(1, 17)
    y = bd.admittance(va.body(), fn)
    stopped = f0 > va.OPEN_HZ[string] * 1.01
    rows = []
    for n, f in enumerate(fn, start=1):
        w = 2 * math.pi * f
        xi = (-(c * c) + math.sqrt(c**4 + 4 * kappa**2 * w * w)) / (2 * kappa**2)
        string_db = 20 / math.log(10) * (sig0 + sig1 * xi)
        bridge = 4 * z0 * max(float(np.real(y[n - 1])), 0.0)
        bridge_db = 10 * math.log10(math.e) * bridge * f0
        fin = 0.0
        if stopped:
            xk = fg.k_n_m / w
            fin = 4 * z0 * fg.r_n_s_m / ((z0 + fg.r_n_s_m) ** 2 + xk * xk)
        finger_db = 10 * math.log10(math.e) * fin * f0
        rows.append({"n": n, "hz": round(float(f), 1), "string_db_s": round(string_db, 2),
                     "bridge_db_s": round(bridge_db, 2), "finger_db_s": round(finger_db, 2),
                     "total_db_s": round(string_db + bridge_db + finger_db, 2)})  # fmt: skip
    return rows


def _model_single(job: tuple) -> dict:
    s, m, finger = job
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _apply(finger)  # every job: a pool's worker keeps a module's state between jobs
    t0, hold = 0.3, 1.5
    ev = [Event(t0, m, True, 0.5), Event(t0 + hold, m, False)]
    ctl = va.perform(ev, t0 + hold + 0.1, seed=1, only_string=s, pizz=[(0.0, t0 + hold + 1.0)])
    out = va.simulate(ctl)
    fs = en.FS_SIM
    x = np.asarray(out["radiated"], float)
    f0 = 440 * 2 ** ((m - 69) / 12)
    return {"src": "model", "string": s, "midi": m, "open": m == va.OPEN_MIDI[s],
            "partials": partial_rates(x, fs, f0, t0, t0 + hold)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--finger", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-model", action="store_true")
    a = ap.parse_args()
    finger = {k: float(v) for k, v in (kv.split("=") for kv in a.finger)}
    io = iowa()
    ours = []
    if not a.no_model:
        jobs = [(s, m, finger) for s, ms in NOTES.items() for m in ms]
        with ProcessPoolExecutor(a.workers) as ex:
            ours = list(ex.map(_model_single, jobs))
    pred = [{"string": s, "midi": m, "open": m == NOTES[s][0],
             "partials": predicted(s, 440 * 2 ** ((m - 69) / 12), finger)}
            for s, ms in NOTES.items() for m in ms]  # fmt: skip
    table = {}
    for open_ in (True, False):
        lab = "open" if open_ else "stopped"
        table[lab] = {
            "iowa96": by_band([r for r in io if r["src"] == "iowa96"], open_=open_),
            "iowa12": by_band([r for r in io if r["src"] == "iowa12"], open_=open_),
            "model": by_band(ours, open_=open_),
            "pred_total": by_band(pred, "total_db_s", open_),
            "pred_string": by_band(pred, "string_db_s", open_),
            "pred_bridge": by_band(pred, "bridge_db_s", open_),
            "pred_finger": by_band(pred, "finger_db_s", open_),
        }
    for lab, rows in table.items():
        print(f"\n{lab}: median dB/s (count) by octave band")
        print(f"{'':12s}" + "".join(f"{c:>12d}" for c in OCTAVES))
        for name, d in rows.items():
            print(f"{name:12s}" + "".join(f"{d[c][0]:>8.1f}({d[c][1]:>2d})" if c in d else f"{'':>12s}"
                                          for c in OCTAVES))  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    tab = {
        k: {n: {str(c): v for c, v in d.items()} for n, d in t.items()} for k, t in table.items()
    }
    res = {"finger": finger, "table": tab, "iowa": io, "model": ours, "pred": pred}
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
