"""Two cycles of a held note, drawn: the aperture, the flow, the cup's pressure over the breath
(docs/fable/TUBA_TOP_FABLE.md, section 2).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_cycle.py F3 1.0 [lip-json] [tag]

-> reports/brass/tuba2/fable/cycle_<note>_<breath>[_tag].png
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import tuba_notes as tn  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import FS_SIM  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable"


def main() -> None:
    name, b = sys.argv[1], float(sys.argv[2])
    over = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    tag = f"_{sys.argv[4]}" if len(sys.argv) > 4 else ""
    ratio = over.pop("ratio", None)
    d = json.loads((tn.OUT / "table_tuba_slide.json").read_text(encoding="utf-8"))
    tube, _horn, rad = tn.played(float(d["slide_m"]))
    m = tuba.midi_of(name)
    pm = b * lab.breath_mf_pa(m)
    lip = replace(tn.LIPS["tuba"], **over)
    r = lab.held(m, ratio or d["notes"][name]["ratio"], pm, seconds=2.0, geo=tube, lip=lip,
                 radiation=rad, keep=True)  # fmt: skip
    print({k: v for k, v in r.items() if k != "out"})
    o = r["out"]
    f0 = lab.pitch_hz(o["mouthpiece"][FS_SIM:], FS_SIM)
    n = int(2.2 * FS_SIM / f0)
    s = slice(int(1.5 * FS_SIM), int(1.5 * FS_SIM) + n)
    t = np.arange(n) / FS_SIM * 1e3
    fig, ax = plt.subplots(4, 1, figsize=(9, 9), sharex=True)
    ax[0].plot(t, o["h"][s] * 1e3)
    ax[0].axhline(0, color="k", lw=0.5)
    ax[0].set_ylabel("aperture, mm")
    ax[1].plot(t, o["flow"][s] * 1e3)
    ax[1].axhline(0, color="k", lw=0.5)
    ax[1].set_ylabel("flow, l/s")
    ax[2].plot(t, o["mouthpiece"][s] / pm)
    ax[2].axhline(1, color="r", lw=0.5)
    ax[2].axhline(0, color="k", lw=0.5)
    ax[2].set_ylabel("cup / breath")
    ax[3].plot(t, o["swing"][s] * 1e3)
    ax[3].set_ylabel("swing, mm")
    ax[3].set_xlabel("ms")
    ax[0].set_title(f"{name} x{b} ({pm:.0f} Pa){tag}: {r.get('cents')} c, closed {r.get('closed')}")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"cycle_{name.replace('#', 's')}_{b}{tag}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    print(f"-> {path}")


if __name__ == "__main__":
    main()
