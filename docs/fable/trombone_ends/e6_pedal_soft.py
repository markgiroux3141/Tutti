"""Check for problem 2: the pedals under the grid's softest breath.

reports/brass/trombone/ends/pedal_grid.json starts at 0.5 x the mf law, and the pedals' pp in
path_nl.json is that first column. Here the breaths under it (0.15-0.4 x), over the lips' mass
(x the pedal lip's law), their tension, and the opening's width (the pedal lip's 25 mm, the
horn's low lip's 17.5 mm, the trombone lip's 13 mm), on the linear bore, 2 s a note.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e6_pedal_soft.py [--workers 5]
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from common import ROOT, lab, save, tb

sys.path.insert(0, str(ROOT / "scripts" / "brass"))

NOTES = {"A#1": 0.0, "G#1": 0.1426}  # reports/brass/trombone/dynamics/path_nl.json's ext_m
WIDTHS = (25e-3, 17.5e-3, 13e-3)
MASSES = (0.5, 0.7, 1.0, 1.4, 2.0)
RYS = (1.0, 1.05, 1.1, 1.15, 1.2)
BREATHS = (0.15, 0.2, 0.25, 0.3, 0.4, 0.5)
SECONDS = 2.0


def job(args) -> dict:
    import trombone_ends as ends

    from tutti.brass import lip_soft as ls

    name, width, mass, ry, b = args
    m = tb.midi_of(name)
    base = lab.LIPS["pedal"]
    lip = replace(base, width_m=width, mu_hz=mass * base.mu_hz)
    r = lab.held(m, ry, NOTES[name], b * lab.breath_mf_pa(m), seconds=SECONDS, nl=0.0, lip=lip,
                 point="power", bands=False, keep=True)  # fmt: skip
    acf = ends.acf_cents(r["out"]["mouthpiece"], ends.tb_hz(m), t0=0.5 * SECONDS)
    steady = bool(ls.steady(r)) if r.get("speaks") else False
    cents = r.get("cents")
    ok = bool(steady and cents is not None and acf is not None and abs(acf - cents) <= 50
              and abs(cents) <= 30)  # fmt: skip
    lw = None if r.get("rad_db") is None else round(r["rad_db"] + ends.LW_DB, 1)
    return {"note": name, "width_mm": round(width * 1e3, 1), "mass": mass, "ry": ry, "breath_x": b,
            "speaks": bool(r.get("speaks")), "cents": cents, "acf_cents": acf, "steady": steady,
            "ok": ok, "lw": lw, "closed": r.get("closed")}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    lab.ready(lab.GEO, "power")
    jobs = [(n, w, ms, ry, b) for n in NOTES for w in WIDTHS for ms in MASSES for ry in RYS
            for b in BREATHS]  # fmt: skip
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(job, jobs, chunksize=3))
    save("e6_pedal_soft", rows)
    tub = json.loads((ROOT / "reports/brass/trombone/tuberlin.json").read_text(encoding="utf-8"))
    for n in NOTES:
        tu = tub["notes"].get(n, {}).get("pp", {}).get("lw_db")
        print(f"\n{n}: TU Berlin's pp {tu} dB")
        for w in WIDTHS:
            ok = [
                r for r in rows if r["note"] == n and abs(r["width_mm"] - w * 1e3) < 0.1 and r["ok"]
            ]
            print(f"  width {w * 1e3:.1f} mm: {len(ok)} cells in tune and steady")
            for b in BREATHS:
                at = sorted((r for r in ok if r["breath_x"] == b), key=lambda r: r["lw"])
                if at:
                    r = at[0]
                    print(
                        f"    breath {b:.2f}: softest {r['lw']} dB ({r['cents']:+.0f} c,"
                        f" mass x {r['mass']}, tension {r['ry']}, shut {r['closed']});"
                        f" {len(at)} cells"
                    )
                else:
                    sp = [r for r in rows if r["note"] == n and abs(r["width_mm"] - w * 1e3) < 0.1
                          and r["breath_x"] == b and r["speaks"]]  # fmt: skip
                    print(f"    breath {b:.2f}: none ({len(sp)} cells sound)")


if __name__ == "__main__":
    main()
