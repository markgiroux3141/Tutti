"""The authority table (docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md step 4, "check each lever's
authority cheaply before any fit"): each body free value at its ladder's ends against

- the in-plane body loss per register (``body.body_sigma`` on partials 1-3, the median; the share
  of the early decay the references ask the body for, reports/strings/harp/reference/README.md),
- T1 / A0 (measured on this Camac: 152.2 / 168.5 Hz, Le Carrou 2007),
- the onset balance's body part per register: the change of |pressure per unit force| at the
  listening microphone on partials 4-8 re partial 1 (the radiation's transfer from the BEM
  cache, no render).

No render; each body ~1-3 s.

    python scripts/strings/harp_reference_authority.py     (~2 min)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import sys  # noqa: E402
from dataclasses import replace  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.strings.harp import body as hb  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import radiation as hr  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_body_fit as bf  # noqa: E402
import harp_reference_reverse as rv  # noqa: E402

OUT = rv.REF / "authority.json"
LEVERS = [
    ("thickness_scale", 0.6, 1.5),
    ("taper_ratio", 2.0, 5.0),
    ("cross_grain_scale", 0.5, 2.0),
    ("rib_stiffness_scale", 0.25, 2.0),
    ("loss_scale", 0.5, 3.0),
    ("holes_area_scale", 0.5, 1.5),
    ("extra_loss", 0.0, 0.03),
]


def measures(free: hb.Free, rad) -> dict:
    b = hb.modes(free)
    nb = bf.no_whole(free)
    i, j = bf.pair(nb)
    out = {"T1": float(nb.f_hz[i]), "A0": float(nb.f_hz[j]) if j is not None else None}
    ports = hc.ports(b)
    t_grid = rad.transfer_modes(b)
    for reg, lo, hi in rv.REGISTERS:
        sig, bal = [], []
        for lab in rv.LABELS[lo:hi]:
            s = hs.string(lab)
            m = s.modes(f_max_hz=12_000.0)
            k = min(8, m.n.size)
            sb = hb.body_sigma(s, m, b)[:3]
            sig.extend(sb.tolist())
            f = m.f_hz[:k]
            idx = s.index
            force = np.zeros((1, f.size), dtype=complex)
            force[0] = 1.0
            p = hr.pressure_ports(b, rad, f, ports[2 * idx : 2 * idx + 1], force, t_grid)
            db = 20 * np.log10(np.abs(p) + 1e-30)
            if k >= 5:
                bal.append(float(np.mean(db[3:k] - db[0])))
        out[reg] = {
            "body_sigma_p1_3": float(np.median(sig)),
            "h_4_8_re_1_db": float(np.median(bal)) if bal else None,
        }
    return out


def ratio(r: dict, ref: dict, reg: str) -> float:
    return r[reg]["body_sigma_p1_3"] / ref[reg]["body_sigma_p1_3"]


def dh(r: dict, ref: dict, reg: str) -> float:
    return (r[reg]["h_4_8_re_1_db"] or 0) - (ref[reg]["h_4_8_re_1_db"] or 0)


def main() -> None:
    rad = hc.listening(48_000.0)
    base = hb.Free.from_config()
    res = {"replica": measures(base, rad)}
    print("replica", json.dumps(res["replica"]))
    for name, lo, hi in LEVERS:
        for v in (lo, hi):
            free = replace(base, **{name: v})
            r = measures(free, rad)
            res[f"{name}={v}"] = r
            line = f"{name}={v}: T1 {r['T1']:.1f} A0 {r['A0'] or 0:.1f} | " + " | ".join(
                f"{reg.split()[0]} x{ratio(r, res['replica'], reg):.2f}"
                f" H{dh(r, res['replica'], reg):+.1f}"
                for reg, *_ in rv.REGISTERS
            )
            print(line, flush=True)
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
