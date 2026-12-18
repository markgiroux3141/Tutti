"""The tuba's T1 (docs/brass/TUBA_PLAN.md "T1"): the mouthpiece's provisional dimensions checked
against the BE994's measured input impedance.

The PT-50's cup (33 mm) and bore (8.3 mm) are published; its cup depth, throat length, length and
backbore are not (tuba.py: "provisional, fixed"). The bore was fitted with them held, so the fit's
lengths have absorbed them. What a mouthpiece decides that a refit of the lengths cannot undo is
the impedance's shape: where the high resonances stand against the low ones, and how tall the
peaks are toward the top (the cup and backbore's own resonance shapes the envelope). Each
dimension is moved alone inside a tuba mouthpiece's physical range (provisional: model
knowledge) on the open horn of the fit (the 1D bell end of the fit, ``impedance.input_impedance``)
and read as:

- each resonance's cents against the measured, and its shift against the base's with the mean
  shift of resonances 2-5 taken off (what remains after the slide re-tunes the low notes);
- each peak's height against the measured, dB.

    uv run python scripts/brass/tuba_mouthpiece.py check

-> reports/brass/tuba2/t1/mouthpiece.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import impedance, tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import Horn, Profile  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t1"
F = np.arange(20.0, 520.0, 0.25)


@dataclass(frozen=True)
class Mouthpiece:
    """tuba.py's mouthpiece (its module constants) as values to move."""

    cup_depth_m: float = tuba.CUP_DEPTH_M
    throat_len_m: float = tuba.THROAT_LEN_M
    length_m: float = tuba.MOUTHPIECE_M
    shank_r_m: float = tuba.SHANK_R_M
    throat_r_m: float = tuba.THROAT_R_M


def profile(b: tuba.Branch, mp: Mouthpiece, slide_m: float = 0.0) -> Profile:
    """``tuba.main_profile`` with the mouthpiece ``mp`` (the leadpipe keeps its length: a
    longer mouthpiece makes the tube longer)."""
    xs = [0.0, 0.001, mp.cup_depth_m, mp.cup_depth_m + mp.throat_len_m, mp.length_m]
    rs = [tuba.CUP_R_M, tuba.CUP_R_M, mp.throat_r_m, mp.throat_r_m, mp.shank_r_m]
    x = mp.length_m + b.leadpipe_m
    xs.append(x)
    rs.append(tuba.BORE_R_M)
    x += b.valve_section_m + 2 * slide_m
    y = np.linspace(0.0, 1.0, tuba.BRANCH_SAMPLES)
    xs += [x + float(v) * b.length_m for v in y]
    rs += [float(r) for r in tuba.branch_radius(b, y)]
    return Profile(tuple(xs), tuple(rs))


def peaks(f: np.ndarray, z: np.ndarray, fmin: float = 28.0, floor: float = 4e6) -> list:
    """(Hz, |Z|) of the curve's resonances: local maxima over ``floor`` within +-3 points,
    refined by a parabola in log |Z| (tuba.measured_resonances' rule, heights kept)."""
    lz = np.log(z)
    out = []
    for k in range(3, f.size - 3):
        if f[k] < fmin or z[k] < floor or lz[k] < lz[k - 3 : k + 4].max():
            continue
        a, b, c = lz[k - 1], lz[k], lz[k + 1]
        den = a - 2 * b + c
        off = 0.5 * (a - c) / den if den != 0 else 0.0
        out.append((float(np.interp(k + off, np.arange(f.size), f)),
                    float(np.exp(b - 0.25 * (a - c) * off))))  # fmt: skip
    return out


def measured() -> list:
    """The BE994's 12 resonances (the pedal from 31 Hz, as tuba.measured_pedal_hz)."""
    d = np.loadtxt(tuba.MEASURED_Z, delimiter=",", skiprows=1)
    f, z = d[:, 0], d[:, 1]
    above = [p for p in peaks(f, z, fmin=45.0)]
    w = np.flatnonzero((f > 31.0) & (f < 38.0))
    k = int(w[np.argmax(z[w])])
    pedal = peaks(f[k - 3 : k + 4], z[k - 3 : k + 4], fmin=0.0, floor=0.0)
    return [pedal[0], *above]


def model(mp: Mouthpiece) -> list:
    horn = Horn(profile(lab.BRANCH, mp))
    z = np.abs(impedance.input_impedance(horn, np.zeros(0), F))
    return peaks(F, z, floor=0.0)


def compare(meas: list, mod: list) -> dict:
    """Each measured resonance against the model's nearest (cents, height dB)."""
    cents, db = [], []
    for fm, zm in meas:
        fp, zp = min(mod, key=lambda p: abs(np.log(p[0] / fm)))
        cents.append(1200 * np.log2(fp / fm))
        db.append(20 * np.log10(zp / zm))
    return {"f_hz": [round(f, 2) for f, _ in meas], "cents": np.array(cents), "db": np.array(db)}


VARIANTS = {  # provisional: model knowledge (a tuba mouthpiece's physical range, each alone)
    "cup_depth_m": (0.022, 0.027, 0.038, 0.044),
    "throat_len_m": (0.003, 0.010, 0.015, 0.020),
    "length_m": (0.080, 0.100),
    "shank_r_m": (11e-3 / 2, 16e-3 / 2),
    "throat_r_m": (7.0e-3 / 2, 9.5e-3 / 2),
}


def check() -> dict:
    base_mp = Mouthpiece()
    same = profile(lab.BRANCH, base_mp) == tuba.main_profile(lab.BRANCH)
    meas = measured()
    base = compare(meas, model(base_mp))
    hi = np.array([f for f, _ in meas]) > 300.0

    def row(c: dict) -> dict:
        return {"cents": [round(float(v), 1) for v in c["cents"]],
                "rms_c": round(float(np.sqrt(np.mean(c["cents"] ** 2))), 2),
                "height_db": [round(float(v), 1) for v in c["db"]],
                "height_db_above_300": round(float(np.mean(c["db"][hi])), 2),
                "height_db_under_300": round(float(np.mean(c["db"][~hi])), 2)}  # fmt: skip

    out = {"same_as_tuba_main_profile": bool(same), "measured_hz": base["f_hz"],
           "base": {"mouthpiece": asdict(base_mp), **row(base)}, "variants": []}  # fmt: skip
    print(f"profile == tuba.main_profile: {same}")
    print(f"measured Hz {base['f_hz']}")
    print(f"base: rms {out['base']['rms_c']} c, heights {out['base']['height_db']}")
    for name, values in VARIANTS.items():
        for v in values:
            c = compare(meas, model(replace(base_mp, **{name: v})))
            d = c["cents"] - base["cents"]
            shape = d - np.mean(d[1:5])  # after the slide re-tunes resonances 2-5
            dh = row(c)["height_db_above_300"] - out["base"]["height_db_above_300"]
            r = {"set": {name: v}, **row(c),
                 "shift_c": [round(float(x), 1) for x in d],
                 "shape_c": [round(float(x), 1) for x in shape],
                 "shape_top_c": round(float(np.mean(shape[6:])), 1),
                 "d_height_above_300_db": round(dh, 2)}  # fmt: skip
            out["variants"].append(r)
            print(
                f"{name} {v * 1e3:6.1f} mm: rms {r['rms_c']:5.1f} c, shape 7-12 "
                f"{r['shape_top_c']:+5.1f} c, shape {r['shape_c']}, heights>300 "
                f"{r['d_height_above_300_db']:+.2f} dB"
            )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mouthpiece.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                         newline="\n")  # fmt: skip
    print(f"-> {OUT / 'mouthpiece.json'}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("check",))
    ap.parse_args()
    check()


if __name__ == "__main__":
    main()
