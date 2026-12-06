"""Step C's probe, no render (reports/strings/harp/tone2/README.md, "Step C"): where does the low
middle's partial-1 decay come from, and can a polarization split give Le Carrou 2009 Table II's
0.15 /s component on string 31?

For strings 28-33 (and the wound 38 / 42, whose octave partials Le Carrou's sympathetic modes
are), partial 1: the string's own loss as the model has it (W&LA 2019 Eq. 11 as printed, times
their empirical (d_mm + 0.2)), the classical Stokes form (half of Eq. 11, no correction), the
bending share at the config's E and eta_E, and the coupled items' decay per polarization (the
string's own plus the body's diagonal share: ``Coupled.s_items``) with their frequency split.

    python scripts/strings/harp_pin_probe.py      # ~1 min (builds the coupled harp)

Out: reports/strings/harp/tone2/probes/pin_probe.json and a line per string on stdout.
"""

from __future__ import annotations

import json
import math

from tutti.core.common import REPO
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import strings as hs

OUT = REPO / "reports" / "strings" / "harp" / "tone2" / "probes" / "pin_probe.json"


def main() -> None:
    air = hs.load()["air"]
    c = hc.coupled(hc.HARP_TUNING, frozenset(), None, hc._BODY)
    out = {}
    for lab in ("28", "29", "30", "31", "32", "33", "38", "42"):
        s = hs.string(lab)
        f = float(s.mode_hz(1))
        d = s.diameter_m
        m = (d / 4.0) * math.sqrt(2.0 * math.pi * f / air["kinematic_viscosity_m2_s"])
        ratio = air["density_kg_m3"] / s.density_kg_m3
        classical = ratio * (2 * math.sqrt(2) * m + 1) / (2 * m * m)
        printed = 2 * classical * (1e3 * d + 0.2)
        k = math.pi / s.length_m
        lam = s.ei * k * k / (s.tension_n + s.ei * k * k)

        def sig(eta: float, f: float = f) -> float:
            return math.pi * f * eta

        i = s.index
        ids_in = c.items.of(i, hc.IN_PLANE)
        ids_sw = c.items.of(i, hc.SIDEWAYS)
        modes = s.modes()
        row = {
            "f_hz": round(f, 2),
            "d_mm": round(1e3 * d, 3),
            "sigma own (model)": round(float(modes.sigma[0]), 3),
            "sigma air, model's law (Eq. 11 x (d_mm + 0.2))": round(sig(printed), 3),
            "sigma air, classical Stokes": round(sig(classical), 3),
            "sigma bending (config E, eta_E)": round(sig(lam * s.eta_e), 4),
            "sigma coupled in-plane": round(float(-c.s_items[ids_in[0]].real), 3),
            "sigma coupled sideways": round(float(-c.s_items[ids_sw[0]].real), 3),
            "split sideways - in-plane (Hz)": round(
                float((c.s_items[ids_sw[0]].imag - c.s_items[ids_in[0]].imag) / (2 * math.pi)),
                3,
            ),
        }
        if s.material == "wound":
            for kk in (2, 3):
                row[f"sigma own partial {kk}"] = round(float(modes.sigma[kk - 1]), 3)
        out[lab] = row
        print(lab, row)
    doc = {
        "le_carrou_2009_table_ii_string_31": {
            "in-plane (all free)": "123.49 Hz, 0.68 /s",
            "second component": "123.78 Hz, 0.15 /s (gone with string 31 stopped)",
            "with the others damped": "0.54-0.57 /s (strings.py's docstring)",
        },
        "strings": out,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
