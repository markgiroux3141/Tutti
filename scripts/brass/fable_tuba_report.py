"""The tables of docs/fable/TUBA_TOP_FABLE.md, from the stored files alone (nothing is played).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_report.py [--notes C2 A#2 F3 A#3]

Per note and dynamic, the 1.5-4 kHz band (dB re the whole) and harmonics 1-8 (dB re the
strongest) of:

    tinysol     TinySOL's tubist                              reference.json
    iowa        Iowa's tubist                                 reference.json
    tuberlin    TU Berlin's anechoic tuba, with its sound power   tuberlin.json
    today       T3's lip with the bore's steepening, at the breath that plays the players' sound
                power for the dynamic (interpolated between the sweep's breaths)
                                                              regime_tuba_nl.json
    handoff     T3's lip at the provisional mf breath (x 1.1 of the sweep, the nearest to x 1):
                the take the handoff measured                 regime_tuba_nl.json
    fable       the candidate lip at its picked tension and breath   check_fable.json

and the brightening from soft to loud (the band's rise pp -> mf -> ff) of each.

-> reports/brass/tuba2/fable/report.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_lip as fl  # noqa: E402

from tutti.brass import tuba  # noqa: E402

OUT = fl.FABLE
DYNS = ("pp", "mf", "ff")


def load(name: str):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def at_level(rows: list, target_db: float) -> dict | None:
    """A sweep's rows (rising breath) read where they cross a level: the band and the harmonics
    interpolated in dB over the level."""
    rows = [r for r in rows if r.get("speaks")]
    for a, b in zip(rows, rows[1:], strict=False):
        if a["rad_db"] <= target_db <= b["rad_db"] and b["rad_db"] > a["rad_db"]:
            t = (target_db - a["rad_db"]) / (b["rad_db"] - a["rad_db"])

            def mix(x, y, t=t):
                return x + t * (y - x)

            return {
                "breath_x": round(math.exp(mix(math.log(a["breath"]), math.log(b["breath"]))), 3),
                "mouth_pa": round(math.exp(mix(math.log(a["mouth_pa"]), math.log(b["mouth_pa"])))),
                "lw_db": round(target_db + fl.POWER_DB, 1),
                "band_db": round(mix(a["b15_4k_db"], b["b15_4k_db"]), 1),
                "h_db": [
                    round(mix(x, y), 1) for x, y in zip(a["h_db"][:8], b["h_db"][:8], strict=True)
                ],  # fmt: skip
                "steady": bool(a["steady"] and b["steady"]),
                "cents": round(mix(a["cents"], b["cents"]), 1),
            }
    return None


def fmt_h(h) -> str:
    return " ".join(f"{v:4.0f}" for v in h[:8])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--notes", nargs="+", default=["F#1", "G#1", "C2", "A#2", "F3", "A#3"])
    a = ap.parse_args()
    ref, tub = load("reference.json"), load("tuberlin.json")
    today = load("regime_tuba_nl.json")
    check = load("check_fable.json")
    picks = load("picks_fable.json")
    out: dict = {}
    for name in a.notes:
        m = tuba.midi_of(name)
        rows: dict = {}
        for dyn in DYNS:
            lp = fl.lp_db(m, dyn)
            cell: dict = {"target_lw_db": round(lp + fl.POWER_DB, 1)}
            for src in ("tinysol", "iowa"):
                r = (ref[src].get(name) or {}).get(dyn)
                if r:
                    cell[src] = {"band_db": r["b15_4k_db"], "h_db": r["h_db"][:8]}
            r = (tub.get(name) or {}).get(dyn)
            if r:
                cell["tuberlin"] = {"band_db": r["b15_4k_db"], "h_db": r["h_db"][:8],
                                    "lw_db": r["lw_db"]}  # fmt: skip
            trows = [r for r in (today or {}).get("rows", []) if r["note"] == name]
            if trows:
                t = at_level(trows, lp)
                if t:
                    cell["today"] = t
                if dyn == "mf":
                    h = min(trows, key=lambda r: abs(math.log(r["breath"])))
                    cell["handoff"] = {
                        "breath_x": h["breath"],
                        "mouth_pa": h["mouth_pa"],
                        "lw_db": round(h["rad_db"] + fl.POWER_DB, 1),
                        "band_db": h["b15_4k_db"],
                        "h_db": h["h_db"][:8],
                    }
            c = ((check or {}).get("notes", {}).get(name) or {}).get(dyn)
            if c and c.get("speaks"):
                cell["fable"] = {
                    "breath_x": picks["notes"][name]["at"][dyn]["breath"],
                    "mouth_pa": c["mouth_pa"], "lw_db": round(c["rad_db"] + fl.POWER_DB, 1),
                    "band_db": c["bands_db"][1],  # tuba_lab's bands: [1] is 1.5-4 kHz
                    "h_db": c["rad_h_db"][:8],
                    "steady": c["steady"], "cents": c["cents"], "closed": c.get("closed"),
                }  # fmt: skip
            rows[dyn] = cell
        out[name] = rows
        print(f"\n{name}")
        for dyn in DYNS:
            cell = rows[dyn]
            print(f"  {dyn}  (the players' sound power {cell['target_lw_db']} dB)")
            for src in ("tinysol", "iowa", "tuberlin", "handoff", "today", "fable"):
                if src not in cell:
                    continue
                c = cell[src]
                keys = ("lw_db", "breath_x", "mouth_pa", "cents", "steady", "closed")
                extra = "  ".join(f"{k} {c[k]}" for k in keys if k in c)
                print(f"    {src:9s} band {c['band_db']:6.1f}  h {fmt_h(c['h_db'])}  {extra}")
        rise = {}
        for src in ("tinysol", "iowa", "tuberlin", "today", "fable"):
            b = {dyn: rows[dyn][src]["band_db"] for dyn in DYNS if src in rows[dyn]}
            steps = (("pp", "mf"), ("mf", "ff"), ("pp", "ff"))
            rise[src] = {f"{x}->{y}": round(b[y] - b[x], 1) for x, y in steps if x in b and y in b}
        out[name]["band_rise_db"] = rise
        print("  the band's rise:", rise)
    (OUT / "report.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / 'report.json'}")


if __name__ == "__main__":
    main()
