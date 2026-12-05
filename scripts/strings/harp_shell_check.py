"""The soundbox's shell measured (reports/strings/harp/shell/README.md): no change to the default.

- ``fit``: per hoop depth (the config's, none) and box compliance scale (1.0, 1.25), the joint and
  the end correction fitted to T1 / A0 with the shell on, then HP2's checks (Table II, Fig. 3)
  and the shell's share of T1's and A0's kinetic energy -> ``fit.json`` (~10 min, the first run
  reduces each shell ~100 s);
- ``sound``: strings 24 / 28 / 30 at mf through the box, rigid walls against the shell (the
  config's joint): the admittance at partials 1-4 and the sound's partials 1-8 -> ``sound.json``;
- ``rib``: a probe of HP2's option E (unfitted): the rib's stiffness x 1 / 0.5 / 0.25, strings 25
  (against TU Berlin's anechoic A3) / 28 / 30, and Fig. 3 -> ``rib.json``.

    uv run python scripts/strings/harp_shell_check.py [fit] [sound] [rib]
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
from dataclasses import replace  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from scipy import optimize  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import body as hb  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_body_fit as fit  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "shell"
_PARAMS = hb.shell_params
_FREE = hb.Free.from_config


def _use(free: hb.Free | None = None, hoop_depth_m: float | None = None) -> None:
    """Run with these free values / this hoop depth (the module's caches cleared)."""
    p = _PARAMS() if hoop_depth_m is None else replace(_PARAMS(), hoop_depth_m=hoop_depth_m)
    hb.shell_params = lambda: p
    hb.Free.from_config = staticmethod(lambda: free) if free is not None else _FREE
    hb.system.cache_clear()
    hb.modes.cache_clear()
    hc.coupled.cache_clear()


def fit_variants() -> list:
    out = []
    for hoop in (_PARAMS().hoop_depth_m, 0.0):
        for comp in (1.0, 1.25):
            _use(hoop_depth_m=hoop)
            free = replace(_FREE(), box_compliance_scale=comp)
            on = hb.Options(whole_body=False, stat_to_hz=0.0, shell=True)

            def make(x, free=free):
                return replace(free, joint_n_rad=float(math.exp(x[0])), end_correction=float(x[1]))

            def res(x, make=make, on=on):
                b = hb.modes(make(x), hb.Setup(), 0, on)
                i, j = fit.pair(b)
                return [math.log(b.f_hz[i] / fit.T1_HZ), math.log(b.f_hz[j] / fit.A0_HZ)]

            r = optimize.least_squares(
                res,
                [math.log(2e3), 1.45],
                bounds=([math.log(10.0), 1.2], [math.log(1e7), 1.7]),
                diff_step=1e-3,
            )
            fr = make(r.x)
            b = hb.modes(fr, hb.Setup(), 0, on)
            i, j = fit.pair(b)
            shifts = {}
            for name, st in (
                ("mass", hb.Setup(masses=hb.TABLE_II_MASSES)),
                ("chimney", hb.Setup(chimney_m=0.02)),
                ("closed", hb.Setup(holes_closed=True)),
            ):
                bs = hb.modes(fr, st, 0, on)
                shifts[name] = round(float(bs.f_hz[fit.pair(bs)[0]] - b.f_hz[i]), 1)
            row = {
                "hoop_depth_m": hoop,
                "box_compliance_scale": comp,
                "joint_n_rad": round(fr.joint_n_rad, 1),
                "end_correction": round(fr.end_correction, 3),
                "T1_A0_hz": [round(float(b.f_hz[i]), 1), round(float(b.f_hz[j]), 1)],
                "shell_kinetic_T1_A0": [
                    round(float(b.detail["shell_kinetic"][i]), 4),
                    round(float(b.detail["shell_kinetic"][j]), 4),
                ],
                "table_ii_T1_shift_hz": shifts,
                "table_ii_measured": {"mass": -5.0, "chimney": -1.5, "closed": 2.5},
                "first_modes_hz": [round(float(v), 1) for v in b.f_hz[b.kind == "board"][:12]],
            }
            sr = hb.shell_reduced(hb.geometry(fr), 70)
            vol = sr.cell_volume.sum(axis=0)
            c_air = hs.load()["body"]["box"]["air_volume_m3"] / (hb.RHO_AIR * hb.C_AIR**2)
            row["shell_compliance_over_air"] = round(float(np.sum(vol**2 / sr.omega**2)) / c_air, 4)
            row["shell_first_modes_hz"] = [round(float(v), 1) for v in sr.omega[:8] / (2 * math.pi)]
            full = hb.modes(fr, hb.Setup(), 0, replace(hb.Options(), shell=True))
            fq, db = fit.mobility_23()
            ours = fit.model_db(full, fq)
            band = fq <= 181.0
            row["fig3_rms_db_181_300"] = round(float(np.sqrt(np.mean((ours - db)[~band] ** 2))), 1)
            print(json.dumps(row), flush=True)
            out.append(row)
    _use()
    return out


def sound() -> dict:
    out = {}
    for name, opt in (("rigid", hb.Options()), ("shell", hb.Options(shell=True))):
        _use()
        b = hb.modes(None, hb.Setup(), 0, opt)
        res = {}
        for lab in ("24", "28", "30"):
            s = hs.string(lab)
            y = b.admittance(s.frequency_hz * np.arange(1, 5), s.index)
            perf = hc.perform(
                [hc.FingerAt(0.05, lab, hf.DYNAMICS["mf"])],
                2.0,
                only=frozenset({lab}),
                body_opt=opt,
            )
            res[lab] = {
                "abs_y_db_partials_1_4": [round(20 * math.log10(abs(v)), 1) for v in y],
                "partials_db_re_1": ha.measure(hc.sound(perf), s.frequency_hz, FS)[
                    "partials_db_re_1"
                ],
            }
            print(name, lab, json.dumps(res[lab]), flush=True)
        out[name] = res
    return out


def rib() -> dict:
    out = {
        "real": {
            f"25 TU Berlin {d}": ha.measure(ha.tu_berlin(d), 220.0)["partials_db_re_1"]
            for d in ("pp", "ff")
        }
    }
    for scale in (1.0, 0.5, 0.25):
        fr = replace(_FREE(), rib_stiffness_scale=scale)
        _use(fr)
        b = fit.no_whole(fr)
        i, j = fit.pair(b)
        c = fit.checks(fr)
        row = {
            "T1_A0_hz": [round(float(b.f_hz[i]), 1), round(float(b.f_hz[j]), 1)],
            "fig3_rms_db_to_181": round(c["fig3"]["rms_db_to_181"], 1),
            "fig3_rms_db_181_300": round(c["fig3"]["rms_db_181_300"], 1),
        }
        for lab in ("25", "28", "30"):
            s = hs.string(lab)
            perf = hc.perform(
                [hc.FingerAt(0.05, lab, hf.DYNAMICS["mf"])], 2.0, only=frozenset({lab})
            )
            row[lab] = ha.measure(hc.sound(perf), s.frequency_hz, FS)["partials_db_re_1"]
        out[f"rib x{scale}"] = row
        print(scale, json.dumps(row), flush=True)
    _use()
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for which in sys.argv[1:] or ["fit", "sound", "rib"]:
        res = {"fit": fit_variants, "sound": sound, "rib": rib}[which]()
        (OUT / f"{which}.json").write_text(
            json.dumps(res, indent=1), encoding="utf-8", newline="\n"
        )


if __name__ == "__main__":
    main()
