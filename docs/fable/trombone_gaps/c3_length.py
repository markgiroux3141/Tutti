"""Gap C, check 4: is the 88H's miss a length the drawing leaves out (the rotary valve's)?

The 88H's drawing (``trombone.GEO_88H``) with a cylinder of the local bore put into its back at
a place: 2, 4 and 8 cm at the neckpipe's start, at its middle and before the tuning slide.
Through the transfer-matrix model with the wall's dispersion and the drawing's own cached
boundary-element load (the bell is the same bell: its solution is read once from
``trombone.GEO_88H`` and never asked for a changed bore, which would key a new solve), against
Braden's measurement (Fig. 8.3 / 8.4): the equivalent fundamental pitch re resonance 4 (which
takes the whole length out) and the 4th resonance's own frequency (which does not).

    .venv/Scripts/python.exe docs/fable/trombone_gaps/c3_length.py
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass

import numpy as np
from c1_where import F, loaded
from common import ROOT, lab, save, tb

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_bore as bore  # noqa: E402


@dataclass(frozen=True)
class H88Longer(tb.Braden88H):
    """The 88H's drawing with ``more_m`` of cylinder at ``at_m`` from the slide's end."""

    at_m: float = 0.0
    more_m: float = 0.0

    def back(self):
        pts = list(super().back())
        xs, rs = [p[0] for p in pts], [p[1] for p in pts]
        r = float(np.interp(self.at_m, xs, rs))
        out = [p for p in pts if p[0] < self.at_m] + [(self.at_m, r), (self.at_m + self.more_m, r)]
        return out + [(x + self.more_m, rr) for x, rr in pts if x > self.at_m]


def main() -> None:
    cases = {"88H drawing": tb.GEO_88H}
    # the neckpipe runs 0 to 0.27 m from the slide's end (Fig. 9.5: 165.23 to 192.42 cm)
    places = ((0.005, "neckpipe start"), (0.135, "neckpipe middle"), (0.265, "neckpipe end"))
    for at, where in places:
        for more in (0.02, 0.04, 0.08):
            cases[f"+{100 * more:.0f} cm at the {where}"] = H88Longer(at_m=at, more_m=more)
    _pts, load = loaded(tb.GEO_88H)
    cut_r = lab.rad_for(tb.GEO_88H, "power").cut_r_m
    rows = []
    print(
        f"{'bore':32s} | off re 4:   2    3    5    6    7    8    9   10 | rms 2-10 | the 4th, Hz"
    )
    for name, geo in cases.items():
        full = list(geo.points(0.0))
        xs, rs = np.array([q[0] for q in full]), np.array([q[1] for q in full])
        k = int(np.flatnonzero(rs < cut_r)[-1])
        x_cut = float(np.interp(cut_r, rs[k : k + 2], xs[k : k + 2]))
        pts = [q for q in full if q[0] < x_cut] + [(x_cut, cut_r)]
        z = bore.tmm(pts, F, load)
        a = bore.against_braden(z, F)["rows"]
        off = {q["n"]: q["efp_re4_off"] for q in a}
        al = math.sqrt(np.mean([off[n] ** 2 for n in range(2, 11)]))
        f4 = bore.peaks(z, F)[3][0]
        rows.append({"name": name, "off": off, "rms_2_10": al, "f4_hz": f4})
        offs = " ".join(f"{off[n]:+4.0f}" for n in (2, 3, 5, 6, 7, 8, 9, 10))
        print(f"{name:32s} |           {offs} |   {al:5.1f}  | {f4:7.2f}")
    save("c3_length", rows)


if __name__ == "__main__":
    main()
