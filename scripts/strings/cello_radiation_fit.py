"""The cello's radiation law refitted where Wofford's radiativity can't pin it, with held-out checks
(docs/strings/CELLO_PLAN.md "The body and its radiation, session 7").

The body (admittance, the signature modes' areas and signs) stays fitted to Wofford 2018's measured
cellos (``cello_body_fit.py``). Three recordings (``cello_reference_check.py``) agree that the model
is too dark above 5 kHz (Wofford's curves end at 5.1 kHz: the statistical law's slope there was an
extrapolation) and its A0 too loud; Iowa alone is bright at 1.5-3 kHz (its microphone).

Here the law's free terms (``body.Radiation``: ``air`` = A0's area factor, ``stat`` / ``knee_hz`` /
``slope`` = the statistical modes'; ``plate`` = the other signature modes', fixed at Wofford's 1
unless named) are fitted to the Philharmonia cello's held notes (shape, pp / mf / ff, mf x 2, the
notes both have by pitch, the model's notes on Iowa's strings averaged per pitch), and judged on the
two recordings left out: Iowa (its notes, per dynamic) and URMP (11 pieces' cello stems, against the
model's mf over all its notes; loose: the pieces' notes differ).

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_radiation_fit.py \
        [--free air stat knee slope] [--write]
-> reports/strings/cello/body/radiation_fit.json; --write: config/strings/cello/radiation.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "body"
NAMES = ("air", "plate", "stat", "knee", "slope")


def phil_per_midi(dyn: str, midis: set[int]) -> dict[int, np.ndarray]:
    import cello_reference_check as rc
    import soundfile as sf

    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import philharmonia as ph

    d = cr.SAMPLES / "Philharmonia strings" / "cello"
    best: dict[int, Path] = {}
    rank = {"15": 0, "1": 1}
    for p in sorted(d.glob(f"cello_*_{rc.PHIL_DYN[dyn]}_arco-normal.mp3")):
        note, length = p.name.split("_")[1:3]
        if length not in rank:
            continue
        m = ph._midi(note.replace("s", "#"))
        if m in midis and (m not in best or rank[length] < rank[best[m].name.split("_")[2]]):
            best[m] = p
    out = {}
    for m, p in best.items():
        x, fs = sf.read(p)
        x = x if x.ndim == 1 else x.mean(axis=1)
        out[m] = rc._ltas(x[int(0.3 * fs) : x.size - int(0.15 * fs)], fs)
    return out


def bd_admittance(ce, f: np.ndarray) -> np.ndarray:
    from tutti.strings.violin import body as bd

    return bd.admittance(ce.body(), f)


def main() -> None:
    import cello_reference_check as rc
    import cello_tone as ct

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    ap = argparse.ArgumentParser()
    ap.add_argument("--free", nargs="+", default=["air", "stat", "knee", "slope"])
    ap.add_argument("--fmin", type=float, default=150.0, help="the fit's lowest band (Hz)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--bridge", nargs=2, type=float, metavar=("HZ", "Q"),
                    help="a screen: the bridge's resonance set (the bowed forces kept), not written")  # fmt: skip
    a = ap.parse_args()
    if a.bridge:
        ce.BRIDGE_HZ, ce.BRIDGE_Q = a.bridge
        ce.BODY = ce._spec(ce.WOLF_TRIM, ce.ELIMINATOR)
        a.write = False

    have = ct.render(12, keyed=False)
    f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
    modes, basis = ct.radiativity_basis(f)
    iowa = ct.iowa_bands()
    by = {d: [r for r in have.values() if r["dyn"] == d and (r["string"], r["midi"]) in iowa[d]]
          for d in ct.VEL}  # fmt: skip
    phil = {d: phil_per_midi(d, {r["midi"] for r in by[d]}) for d in ct.VEL}
    real = {d: ct._shape(sum(phil[d].values())) for d in ct.VEL}
    weight = {"pp": 1.0, "mf": 2.0, "ff": 1.0}
    urmp, _n = rc.urmp()
    urmp = ct._shape(urmp)
    law0 = ce.RADIATION
    x0 = np.array([math.log(law0.air), math.log(law0.plate), math.log(law0.stat),
                   math.log(law0.knee_hz), law0.slope])  # fmt: skip
    free = np.array([n in a.free for n in NAMES])
    # below ~150 Hz the references disagree: Philharmonia and Iowa fall ~25-30 dB from the 99 Hz band
    # to the 78 Hz (a studio low cut, or the cancellation below A0), URMP (a room) doesn't
    band = ct.FIT & (ct.BANDS_HZ >= a.fmin)

    def full(xf: np.ndarray) -> np.ndarray:
        x = x0.copy()
        x[free] = xf
        return x

    def model_phil(d: str, rad2: np.ndarray) -> np.ndarray:
        tot = np.zeros(ct.BANDS_HZ.size)
        for m in phil[d]:
            rs = [r for r in by[d] if r["midi"] == m]
            tot += sum(ct._bands(f, np.asarray(r["bridge_psd"]) * rad2) for r in rs) / len(rs)
        return ct._shape(tot)

    def resid(xf: np.ndarray) -> np.ndarray:
        rad2 = np.abs(ct.areas(modes, ct.law_of(full(xf))) @ basis) ** 2
        out = []
        for d in ct.VEL:
            dd = (model_phil(d, rad2) - real[d])[band]
            out.append(math.sqrt(weight[d]) * (dd - dd.mean()))
        return np.concatenate(out)

    def judge(x: np.ndarray) -> dict:
        rad2 = np.abs(ct.areas(modes, ct.law_of(x)) @ basis) ** 2
        res = {}
        for d in ct.VEL:
            mp = model_phil(d, rad2)
            mi = ct._shape(ct._model_bands(by[d], f, rad2))
            ri = ct._shape(sum(iowa[d][(r["string"], r["midi"])] for r in by[d]))
            res[d] = {"vs_philharmonia_rms_db": round(float(np.std((mp - real[d])[ct.FIT])), 2),
                      "vs_iowa_rms_db": round(float(np.std((mi - ri)[ct.FIT])), 2),
                      "model_db": mi.round(2).tolist(), "iowa_db": ri.round(2).tolist(),
                      "model_phil_db": mp.round(2).tolist(),
                      "philharmonia_db": real[d].round(2).tolist()}  # fmt: skip
            if d == "mf":
                res[d]["vs_urmp_rms_db"] = round(float(np.std((mi - urmp)[ct.FIT])), 2)
        return res

    lo, hi = ct.LO.copy(), ct.HI.copy()
    hi[2] = math.log(200.0)  # the statistical level: the unit area's scale is arbitrary
    sol = optimize.least_squares(resid, x0[free], bounds=(lo[free], hi[free]))
    x1 = full(sol.x)
    src = (f"{', '.join(a.free)} fitted to the Philharmonia cello's held notes (pp / mf / ff, "
           f"shape, third octaves {a.fmin:.0f} Hz-11 kHz) by scripts/strings/cello_radiation_fit.py; "
           "the rest (A0's and the signature modes' areas and signs, the body) fitted to Wofford "
           "2018 Figs 2.8-2.10 (scripts/strings/cello_body_fit.py); held out: Iowa MIS, URMP")  # fmt: skip
    law1 = ct.law_of(x1, src)
    rec = {"free": a.free, "fmin_hz": a.fmin, "before": dict(zip(NAMES, [round(float(v), 4) for v in
           [*np.exp(x0[:4]), x0[4]]], strict=True)),
           "after": dict(zip(NAMES, [round(float(v), 4) for v in [*np.exp(x1[:4]), x1[4]]],
                             strict=True)),
           "judge_before": judge(x0), "judge_after": judge(x1),
           "bands_hz": ct.BANDS_HZ.round(1).tolist(), "urmp_db": urmp.round(2).tolist()}  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    tag = "_".join(a.free) + f"_{a.fmin:.0f}"
    if a.bridge:
        tag += f"_bridge{a.bridge[0]:.0f}_q{a.bridge[1]:g}"
    (OUT / f"radiation_fit_{tag}.json").write_text(json.dumps(rec, indent=1) + "\n",
                                                   encoding="utf-8", newline="\n")  # fmt: skip
    print("free", a.free, "bridge", ce.BRIDGE_HZ, ce.BRIDGE_Q)
    import cello_body_check as bc

    w = bc.wofford()
    fw = w["mob_a"][0]
    fc = ct.BANDS_HZ
    sel = (fc >= 78) & (fc <= 4000)
    mob = bc.bands(fw, np.abs(bd_admittance(ce, fw)), fc)
    wa, wb = bc.bands(*w["mob_a"], fc), bc.bands(*w["mob_b"], fc)
    wm = 10 * np.log10(0.5 * (10 ** (wa / 10) + 10 ** (wb / 10)))
    print(
        "mobility rms off Wofford's mean",
        round(float(np.sqrt(np.nanmean((mob - wm)[sel] ** 2))), 2),
    )
    hi_b = (fc > 1500) & (fc < 3500)
    for d in ct.VEL:
        v = rec["judge_after"][d]
        dd = np.array(v["model_phil_db"]) - np.array(v["philharmonia_db"])
        dd = dd - dd[band].mean()
        print(d, "model - Philharmonia", dict(zip(fc[hi_b].round().astype(int).tolist(),
                                                     dd[hi_b].round(1).tolist(), strict=True)))  # fmt: skip
    print("before", rec["before"])
    print("after ", rec["after"])
    for k in ("judge_before", "judge_after"):
        print(k, {d: {kk: v for kk, v in r.items() if kk.endswith("rms_db")}
                  for d, r in rec[k].items()})  # fmt: skip
    if a.write:
        path = ROOT / "config" / "strings" / "cello" / "radiation.json"
        out = {"air": law1.air, "plate": law1.plate, "stat": law1.stat, "knee_hz": law1.knee_hz,
               "slope": law1.slope, "unit": ce.BODY_UNIT, "source": src}  # fmt: skip
        path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
        print("wrote", path)


if __name__ == "__main__":
    main()
