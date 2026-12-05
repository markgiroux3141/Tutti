"""Calibrate the harp's body to what is measured (HP2, docs/strings/HARP_PLAN.md).

The replica (config/strings/harp/atlantide.json "body") leaves a few values that no source gives;
each is fitted here inside its physical range to one measured number, and the rest of the
measurements are checks, not targets:

1. the long edges' rotational stiffness and the holes' end correction, to Le Carrou 2007's T1
   (152.2 Hz) and A0 (168.5 Hz): the lowest two board-and-air modes;
2. ``extra_loss`` (the mounting, the shell, the paper-damped strings), to T1's damping (2.3 %);
3. the four whole-body modes' masses, to Fig. 3's mobility at point 23 (driven at 34), 30-181 Hz.

Checks (printed, and in tests/strings/test_harp_body.py): Table II's shifts (masses, chimney,
holes closed), A0's damping, Fig. 3 within ~6 dB, Bell Fig. 7.22's shape.

    uv run python scripts/strings/harp_body_fit.py          # fit: values for the config's builder
    uv run python scripts/strings/harp_body_fit.py --check  # the checks on the config's values
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from dataclasses import replace

import numpy as np
from scipy import optimize

from tutti.core.common import REPO
from tutti.strings.harp import body as hb
from tutti.strings.harp import strings as hs

T1_HZ, A0_HZ = 152.2, 168.5
T1_ZETA, A0_ZETA = 0.023, 0.014


def pair(b: hb.BodyModes) -> tuple[int, int | None]:
    """T1 and A0: the two lowest board-and-air modes, in Le Carrou's order (T1 below A0). With
    the holes closed (no A0), T1 is the mode most mobile at point 34 below 200 Hz (the box's
    first sloshing air mode can sit below it then: Le Carrou's 'two additional peaks')."""
    idx = np.nonzero(b.kind == "board")[0]
    if b.detail["hole_kinetic"].max() > 0.0:
        return int(idx[0]), int(idx[1])
    low = [i for i in idx if b.f_hz[i] < 200.0]
    return int(max(low, key=lambda i: b.phi_points["p34"][i] ** 2)), None


_SETUP = hb.Setup()


def no_whole(free: hb.Free, setup: hb.Setup = _SETUP) -> hb.BodyModes:
    return hb.modes(free, setup, 0, hb.Options(whole_body=False, stat_to_hz=0.0))


BETA_RANGE = (1.2, 1.7)  # the holes' total end correction / a: unflanged-flanged both ends


def fit_pair(free: hb.Free) -> hb.Free:
    """The long edges' rotational stiffness and the holes' end correction (inside its physical
    range), to T1 and A0. The cavity's compliance is ``free``'s (scripts' scan: 1.25)."""

    def make(p):
        return replace(free, edge_rotation_n_rad=float(math.exp(p[0])), end_correction=float(p[1]))

    def res(p):
        b = no_whole(make(p))
        i, j = pair(b)
        return [math.log(b.f_hz[i] / T1_HZ), math.log(b.f_hz[j] / A0_HZ)]

    r = optimize.least_squares(
        res,
        [math.log(1000.0), 1.45],
        bounds=([math.log(10.0), BETA_RANGE[0]], [math.log(1e6), BETA_RANGE[1]]),
        diff_step=1e-3,
    )
    print("fit_pair: T1, A0 off by", [f"{100 * (math.exp(v) - 1):+.1f} %" for v in r.fun])
    return make(r.x)


def fit_loss(free: hb.Free) -> hb.Free:
    def res(x):
        b = no_whole(replace(free, extra_loss=float(x)))
        return b.zeta[pair(b)[0]] - T1_ZETA

    x = optimize.brentq(res, 0.0, 0.5)
    return replace(free, extra_loss=float(x))


def mobility_23() -> tuple[np.ndarray, np.ndarray]:
    rows = list(
        csv.DictReader(
            (REPO / "data/datasheets/lecarrou_2007_fig3_mobility23.csv").open(encoding="utf-8")
        )
    )
    f = np.array([float(r["frequency_hz"]) for r in rows])
    db = np.array([float(r["mobility_db_re_5e-8_m_s_n"]) for r in rows])
    return f, db


def model_db(b: hb.BodyModes, f: np.ndarray) -> np.ndarray:
    y = b.admittance(f, "p23", drive="p34")
    return 20 * np.log10(np.abs(y) / 5e-8)


def fit_masses(free: hb.Free) -> hb.Free:
    """The four whole-body modes' masses, each to its own peak in Fig. 3 (the whole curve
    below 181 Hz is the check: fitted to it, mode 1 is driven out by its neighbours' tails)."""
    f, db = mobility_23()
    band = np.isin(f, hs.load()["body"]["whole_body_modes"]["f_hz"])

    def res(p):
        b = hb.modes(
            replace(free, whole_body_mass_kg=tuple(np.exp(p))),
            hb.Setup(),
            0,
            hb.Options(stat_to_hz=0.0),
        )
        return model_db(b, f[band]) - db[band]

    p0 = np.log(np.array(free.whole_body_mass_kg))
    r = optimize.least_squares(res, p0, bounds=(np.log(0.3), np.log(200.0)), diff_step=1e-3)
    return replace(free, whole_body_mass_kg=tuple(float(v) for v in np.exp(r.x)))


def bell_shape(b: hb.BodyModes) -> dict:
    """Our admittance at each string's own fundamental against Bell Fig. 7.22's, both in dB with
    their means removed: the rms difference, the correlation, the trend (dB per string)."""
    rows = list(
        csv.DictReader((REPO / "data/datasheets/bell_1988_fig7_22.csv").open(encoding="utf-8"))
    )
    nos = [int(r["string_no"]) for r in rows]
    bell = np.array([float(r["admittance_db_re_1_s_per_kg_at_116"]) for r in rows]) - 116.0
    ours = []
    for no in nos:
        s = hs.string(str(no))
        ours.append(20 * math.log10(abs(b.admittance(np.array([s.frequency_hz]), s.index)[0])))
    ours = np.array(ours)
    x = np.array(nos, dtype=float)
    return {
        "strings": nos,
        "bell_db": [round(v, 1) for v in bell],
        "ours_db": [round(v, 1) for v in ours],
        "offset_db": float(np.mean(ours - bell)),
        "rms_after_offset_db": float(np.sqrt(np.mean((ours - bell - np.mean(ours - bell)) ** 2))),
        "correlation": float(np.corrcoef(ours, bell)[0, 1]),
        "trend_db_per_string": {
            "bell": float(np.polyfit(x, bell, 1)[0]),
            "ours": float(np.polyfit(x, ours, 1)[0]),
        },
    }


def checks(free: hb.Free) -> dict:
    b = no_whole(free)
    i, j = pair(b)
    out = {
        "T1": {"hz": float(b.f_hz[i]), "zeta": float(b.zeta[i]), "measured": [T1_HZ, T1_ZETA]},
        "A0": {"hz": float(b.f_hz[j]), "zeta": float(b.zeta[j]), "measured": [A0_HZ, A0_ZETA]},
        "zeta_parts": {k: [float(v[i]), float(v[j])] for k, v in b.detail["zeta_parts"].items()},
    }
    # Table II: the shifts of the peaks (the model's modes; the measured peaks at point 34)
    m = hb.Setup(masses=hb.TABLE_II_MASSES)
    c = hb.Setup(chimney_m=0.02)
    cl = hb.Setup(holes_closed=True)
    bm, bc, bcl = no_whole(free, m), no_whole(free, c), no_whole(free, cl)
    im, jm = pair(bm)
    ic, jc = pair(bc)
    icl, jcl = pair(bcl)
    out["table_ii"] = {
        "T1": {
            "mass": float(bm.f_hz[im] - b.f_hz[i]),
            "chimney": float(bc.f_hz[ic] - b.f_hz[i]),
            "closed": float(bcl.f_hz[icl] - b.f_hz[i]),
            "a0_when_closed": jcl,
            "measured": {"mass": -5.0, "chimney": -1.5, "closed": +2.5},
        },
        "A0": {
            "mass": float(bm.f_hz[jm] - b.f_hz[j]),
            "chimney": float(bc.f_hz[jc] - b.f_hz[j]),
            "measured": {"mass": -3.5, "chimney": -3.0, "closed": "gone"},
        },
    }
    # the board and the hole-5 piston: in phase for T1, out of phase for A0 (Le Carrou 2007,
    # Sec. IV).
    # His "in phase" is a common direction in the room: below fB = 160 Hz, where a board pushed out
    # must draw air in through the holes, he finds all "in phase". In outward volumes (the sign
    # printed here) his "in phase" is -1.
    hv = b.detail["hole_volume"]
    out["phase"] = {
        "T1_board_vs_hole5": float(np.sign(b.detail["board_volume"][i] * hv[i, -1])),
        "A0_board_vs_hole5": float(np.sign(b.detail["board_volume"][j] * hv[j, -1])),
        "measured": "T1 in phase in the room (-1 in outward volumes), A0 out of phase (+1)",
    }
    full = hb.modes(free)
    f, db = mobility_23()
    ours = model_db(full, f)
    band = f <= 181.0
    out["fig3"] = {
        "f_hz": f.tolist(),
        "measured_db": db.tolist(),
        "model_db": [round(float(v), 1) for v in ours],
        "rms_db_to_181": float(np.sqrt(np.mean((ours[band] - db[band]) ** 2))),
        "max_abs_db_to_181": float(np.max(np.abs(ours[band] - db[band]))),
        "rms_db_181_300": float(np.sqrt(np.mean((ours[~band] - db[~band]) ** 2))),
    }
    out["bell"] = bell_shape(full)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="only the checks, on the config's values")
    a = ap.parse_args()
    free = hb.Free.from_config()
    if not a.check:
        free = replace(free, edge_rotation_n_rad=1000.0, box_compliance_scale=1.25)
        free = fit_pair(free)
        free = fit_loss(free)
        free = fit_masses(free)
        print(
            "fitted:",
            json.dumps(
                {
                    "edge_rotation_n_rad": round(free.edge_rotation_n_rad, 1),
                    "end_correction": round(free.end_correction, 4),
                    "extra_loss": round(free.extra_loss, 5),
                    "box_compliance_scale": round(free.box_compliance_scale, 4),
                    "whole_body_mass_kg": [round(v, 2) for v in free.whole_body_mass_kg],
                }
            ),
        )
    print(json.dumps(checks(free), indent=1))


if __name__ == "__main__":
    main()
