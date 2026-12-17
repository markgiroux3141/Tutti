"""The harp's fingers against Chadefaux's measured plucks (docs/strings/HARP_FINGERS_HANDOFF.md F1).

Each finger (``finger.FINGERS``, the right hand) at p / mf / f on string 30 at Chadefaux's
plucking position (0.36, his Fig. 7), the condition of his measurements, and on strings 38 / 30 /
10 at the player's positions:

- the release inside his cloud (Chadefaux et al. 2012: Fig. 8's D_tr 0.5-8 mm and V_tr 0.2-5 m/s,
  Table III's slip 1.2-6 ms, Table VI's polarization 7-44 deg from the strings' plane per harpist,
  the kinetic share 15-37 %; ``tests/strings/test_harp_finger.py``'s bounds);
- the ring finger against the forefinger, as he measured them: the release's direction (Table VI:
  the ring finger's a median 8 deg lower, IQR -13.6 to -1 over 17 pairs), the displacement and
  speed (Fig. 8: "usually close", no number), the force at the slip (2013 Table V: x 1.31, IQR
  1.13-1.54).

    python scripts/strings/harp_fingers_check.py -> reports/strings/harp/fingers/release.json

Parked (the user heard no difference worth it, 2026-12-16): the fingers' code is
reports/strings/harp/fingers/fingers_f1.patch; ``git apply`` it before running this.
"""

from __future__ import annotations

import dataclasses
import json

from tutti.core.common import REPO
from tutti.strings.harp import finger as hf
from tutti.strings.harp import strings as hs

OUT = REPO / "reports" / "strings" / "harp" / "fingers"
CHADEFAUX_POSITION = 0.36


def pluck(label: str, dyn: str, fk: str, position: float | None) -> dict:
    f = hf.FINGERS[fk]
    g = hf.DYNAMICS[dyn]
    grip = g.grip_n * f.grip
    g = dataclasses.replace(
        g,
        grip_n=grip,
        slide_m=g.slide_m + 0.133e-3 * (grip - g.grip_n),
        angle_deg=g.angle_deg + f.angle_deg,
        position=position,
    )
    g, pad = hf.fingered(g, hf.Pad(), fk, "right")
    w = hf.play(hs.string(label).modes(), g, pad)
    r = w.release
    return {
        "grip_n": round(grip, 3),
        "displacement_mm": round(r["displacement_m"] * 1e3, 3),
        "speed_m_s": round(r["speed_m_s"], 3),
        "angle_deg": round(r["angle_deg"], 2),
        "slip_ms": round(r["slip_s"] * 1e3, 3),
        "kinetic_share": round(r["kinetic_share"], 3),
        "energy_mj": round(r["energy_j"] * 1e3, 4),
        "force_at_slip_n": round(r["force_at_slip_n"], 3),
    }


def main() -> None:
    out: dict = {"source": __doc__.split("\n\n")[1], "chadefaux_string30": {}, "player": {}}
    for dyn in hf.DYNAMICS:
        rows = {fk: pluck("30", dyn, fk, CHADEFAUX_POSITION) for fk in hf.FINGERS}
        ring, fore = rows["4"], rows["2"]
        rows["ring_vs_fore"] = {
            "angle_diff_deg": round(abs(ring["angle_deg"]) - abs(fore["angle_deg"]), 2),
            "displacement_ratio": round(ring["displacement_mm"] / fore["displacement_mm"], 3),
            "speed_ratio": round(ring["speed_m_s"] / fore["speed_m_s"], 3),
            "force_at_slip_ratio": round(ring["force_at_slip_n"] / fore["force_at_slip_n"], 3),
        }
        rows["inside_cloud"] = {
            fk: 0.5 <= r["displacement_mm"] <= 8
            and 0.2 <= r["speed_m_s"] <= 5
            and 1.2 <= r["slip_ms"] <= 6
            and 0.145 <= r["kinetic_share"] < 0.375
            for fk, r in rows.items()
            if fk in hf.FINGERS
        }
        out["chadefaux_string30"][dyn] = rows
        print("30 @ 0.36", dyn, json.dumps(rows))
    for lab in ("38", "30", "10"):
        out["player"][lab] = {
            dyn: {fk: pluck(lab, dyn, fk, None) for fk in hf.FINGERS} for dyn in hf.DYNAMICS
        }
        print(lab, json.dumps(out["player"][lab]["mf"]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "release.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
