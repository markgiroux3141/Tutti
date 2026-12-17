"""The tuba's mf breath against TinySOL's mf tone (docs/brass/TUBA_PLAN.md "T4"): four notes
held at fractions of the provisional mf breath (``tuba_lab.breath_mf_pa``), the bore's steepening
on (``nl`` 1) and off, heard as the sound power, against TinySOL's pp / mf / ff on the same
notes (the 1.5-4 kHz band re the whole and harmonics 1-8, ``tuba_lab.tone`` on every file).

    uv run python scripts/brass/tuba_mf_breath.py

-> reports/brass/tuba2/t4/mf_breath.json
"""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import tuba_notes as tn  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_radiation as tr  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t4"
TABLE = "tuba_slide"
NOTES = ("C2", "A#2", "F3", "A#3")
BREATHS = (0.4, 0.6, 0.8, 1.0)
NLS = (0.0, 1.0)


def _tone(x, fs, f0) -> dict:
    t = lab.tone(x, fs, f0)
    return {"b15_4k_db": round(float(t.bands_db[1]), 1),
            "h_db": [round(float(v), 1) for v in t.harmonics_db[:8]]}  # fmt: skip


def _job(args):
    name, b, nl = args
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tube, horn, rad = tn.played(float(d["slide_m"]))
    m = tuba.midi_of(name)
    r = lab.held(m, d["notes"][name]["ratio"], b * lab.breath_mf_pa(m), seconds=2.0, geo=tube,
                 lip=tn.LIPS[d["lip"]], radiation=rad, nl=nl, keep=True)  # fmt: skip
    sim = r.pop("out")
    if not r.get("speaks"):
        return name, b, nl, {"speaks": False}
    f0 = hz(m) * 2 ** (r["cents"] / 1200)
    y = tr.heard(horn, sim, rad)[FS_SIM:]
    return name, b, nl, {"cents": r["cents"], "power_db": round(10 * np.log10(np.mean(y**2)), 1),
                         **_tone(y, FS_SIM, f0)}  # fmt: skip


def main() -> None:
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tn.played(float(d["slide_m"]))
    jobs = [(n, b, nl) for n in NOTES for b in BREATHS for nl in NLS]
    with ProcessPoolExecutor(12) as ex:
        rows = list(ex.map(_job, jobs))
    out = {"players": {}, "ours": {}}
    for n in NOTES:
        m = tuba.midi_of(n)
        for dyn in ("pp", "mf", "ff"):
            x, fs = lab.tinysol(m, dyn)
            c = lab.pitch_check(x, fs, m)
            out["players"].setdefault(n, {})[dyn] = {
                "rms_dbfs": round(20 * np.log10(np.std(x)), 1),
                **_tone(x, fs, hz(m) * 2 ** (c["yin_c"] / 1200)),
            }
    for n, b, nl, r in rows:
        out["ours"].setdefault(n, {})[f"x{b}_nl{nl:g}"] = r
    for n in NOTES:
        p = out["players"][n]
        print(n, "TinySOL 1.5-4k pp / mf / ff:", [p[k]["b15_4k_db"] for k in ("pp", "mf", "ff")])
        for k, r in out["ours"][n].items():
            print(f"   {k:10s} {r}")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "mf_breath.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path}")


if __name__ == "__main__":
    main()
