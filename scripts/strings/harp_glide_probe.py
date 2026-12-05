"""A cheap probe for the pitch glide (reports/strings/harp/reference/README.md, "The glide"): the
tension modulation's mean pitch rise from the finger model's release state, the Kirchhoff-Carrier
estimate (the string's stretch averaged along it, as in Legge & Fletcher 1984's treatment of
tension-modulated strings):

    dT = EA / (2 L) * integral (dy/dx)^2 dx = EA / 4 * sum (n pi a_n / L)^2,
    df / f = dT / (2 T)

with a_n each mode's amplitude (sqrt(q^2 + (v / omega)^2), both polarizations) and EA the
string's axial stiffness (the whole section for gut / nylon, the core for wound, as
``strings.HarpString.ei``). The glide read at 30-130 ms falls as the amplitude does: the
partials' early decay over ~80 ms (the model's in-plane rates) is applied.

    python scripts/strings/harp_glide_probe.py     (~1 min)
"""

from __future__ import annotations

import json
import math

import numpy as np

from tutti.core.common import REPO
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import finger as hf

OUT = REPO / "reports" / "strings" / "harp" / "reference" / "glide_probe.json"
STRINGS = ("3", "10", "17", "25", "31", "36", "40", "44")


def glide(label: str, dyn: str) -> dict:
    s = hc.HARP_TUNING.string(label)
    m = hc._string_modes(hc.HARP_TUNING, label)
    k = min(30, m.n.size)
    w = hf.play(m, hf.DYNAMICS[dyn], hf.Pad(), np.zeros((2, m.n.size)), np.zeros((2, m.n.size)))
    om = m.omega[:k]
    a2 = (w.q[:, :k] ** 2 + (w.v[:, :k] / om) ** 2).sum(axis=0)  # both polarizations
    d = s.core_diameter_m or s.diameter_m
    ea = s.youngs_modulus_pa * math.pi * d * d / 4
    kn = m.n[:k] * math.pi / s.length_m
    t_mean = s.tension_n
    rel0 = ea / 4 * np.sum(kn**2 * a2) / (2 * t_mean)
    rel80 = ea / 4 * np.sum(kn**2 * a2 * np.exp(-2 * m.sigma[:k] * 0.08)) / (2 * t_mean)
    return {
        "glide_at_release_cents": 1200 * math.log2(1 + rel0),
        "glide_at_80ms_cents": 1200 * math.log2(1 + rel80),
        "ea_n": ea,
        "tension_n": t_mean,
    }


def main() -> None:
    res = {}
    for lab in STRINGS:
        res[lab] = {dyn: glide(lab, dyn) for dyn in ("p", "f")}
        print(
            f"string {lab}: p {res[lab]['p']['glide_at_80ms_cents']:+.1f} c, "
            f"f {res[lab]['f']['glide_at_80ms_cents']:+.1f} c (at 80 ms; "
            f"at release f {res[lab]['f']['glide_at_release_cents']:+.1f})"
        )
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
