"""The tuba's top at mf against TinySOL's (docs/brass/TUBA_PLAN.md "T4"): the closing's own dials,
which T3's sweep did not move, one at a time on the "tuba" lip. The trumpet's soft-lip answer
(docs/fable/TRUMPET_SOFT_LIP_FABLE.md 1.2) found the door's top made by how the lips close: a
stiff contact's bounce and the swing's swept flow into the cup. Each note at its pick of the
slide table, the soft (0.6) and the mf breath, the linear bore, heard as the sound power: the
1.5-4 kHz band re the whole, harmonics 1-8, the pitch, the lips' closed share.

    uv run python scripts/brass/tuba_top.py

-> reports/brass/tuba2/t4/top.json
"""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import tuba_notes as tn  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t4"
TABLE = "tuba_slide"
NOTES = ("C2", "A#2", "F3", "A#3")
BREATHS = (0.6, 1.0)
BASE = tn.LIPS["tuba"]
VARIANTS = {
    "tuba": {},
    "contact_k3": {"contact_k": 3.0},
    "contact_k1": {"contact_k": 1.0},
    "contact_k03": {"contact_k": 0.3},
    "sweep_2mm": {"swing_sweep_m": 2e-3},
    "sweep_0": {"swing_sweep_m": 0.0},
    "smooth_15mm": {"smooth_m": 1.5e-3},
    "smooth_3mm": {"smooth_m": 3e-3},
    "area_exp_1": {"area_exp": 1.0},
    "k1_sweep0": {"contact_k": 1.0, "swing_sweep_m": 0.0},
    "k1_sweep0_smooth3": {"contact_k": 1.0, "swing_sweep_m": 0.0, "smooth_m": 3e-3},
}


def _job(args):
    var, name = args
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tube, _horn, rad = tn.played(float(d["slide_m"]))
    m = tuba.midi_of(name)
    lip = replace(BASE, **VARIANTS[var])
    rows = []
    for b in BREATHS:
        r = lab.held(m, d["notes"][name]["ratio"], b * lab.breath_mf_pa(m), seconds=2.0, geo=tube,
                     lip=lip, radiation=rad)  # fmt: skip
        if not r.get("speaks"):
            rows.append({"speaks": False})
            continue
        rows.append({"cents": r["cents"], "steady": bool(ls.steady(r)), "closed": r["closed"],
                     "rad_db": r["rad_db"], "b15_4k_db": r["bands_db"][1],
                     "h_db": r["rad_h_db"][:8]})  # fmt: skip
    return var, name, rows


def main() -> None:
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tn.played(float(d["slide_m"]))
    jobs = [(v, n) for v in VARIANTS for n in NOTES]
    with ProcessPoolExecutor(8) as ex:
        rows = list(ex.map(_job, jobs))
    ts = {}
    for n in NOTES:
        x, fs = lab.tinysol(tuba.midi_of(n), "mf")
        c = lab.pitch_check(x, fs, tuba.midi_of(n))
        t = lab.tone(x, fs, hz(tuba.midi_of(n)) * 2 ** (c["yin_c"] / 1200))
        ts[n] = round(float(t.bands_db[1]), 1)
    out = {"tinysol_mf_b15_4k_db": ts, "variants": {}}
    print("TinySOL mf 1.5-4 kHz:", ts)
    for var in VARIANTS:
        out["variants"][var] = {n: r for v, n, r in rows if v == var}
        cells = []
        for n in NOTES:
            s, mf = out["variants"][var][n]
            cells.append(
                f"{n}: " + " / ".join(
                    "silent" if not x.get("cents") and x.get("cents") != 0 else
                    f"{x['b15_4k_db']:.0f} dB {x['cents']:+.0f} c cl {x['closed']:.3f}"
                    f"{'' if x['steady'] else ' UNSTEADY'}"
                    for x in (s, mf)
                )
            )  # fmt: skip
        print(f"{var:18s} " + " | ".join(cells))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "top.json"
    path.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8", newline="\n")
    print(f"-> {path}")


if __name__ == "__main__":
    main()
