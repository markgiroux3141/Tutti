"""Where the tuba's top is made, stage by stage (docs/fable/TUBA_TOP_FABLE.md, section 2).

A held note of the T3 slide table at its pick: the harmonics of the lips' aperture, of the
area the flow law sees, of the flow into the cup, of the cup's pressure and of the sound power,
each re its strongest; the cup's peak pressure over the breath, the share of the cycle the flow
runs backwards (the cup above the mouth with the lips open), the mean flow. Beside them
TinySOL's tubist at pp / mf / ff, harmonics 1-12.

    .venv/Scripts/python.exe scripts/brass/fable_tuba_stages.py

-> reports/brass/tuba2/fable/stages.json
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
from tutti.brass.brass import FS_SIM, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable"
TABLE = "tuba_slide"
NOTES = ("F#1", "C2", "A#2", "F3", "A#3")
BREATHS = (0.4, 0.6, 1.0, 1.7)
N_H = 12


def harmonics(x: np.ndarray, fs: float, f0: float, n: int = N_H) -> list[float]:
    """The first ``n`` harmonics' levels re the strongest, by ``tuba_lab.tone``'s windows."""
    t = lab.tone(x, fs, f0)
    return [round(float(v), 1) for v in t.harmonics_db[:n]]


def stages(out: dict, midi: int, pm: float, seconds: float) -> dict:
    a = int(0.5 * seconds * FS_SIM)
    cup, h, area, u, rad = (out[k][a:] for k in ("mouthpiece", "h", "lips", "flow", "radiated"))
    f0 = lab.pitch_hz(cup, FS_SIM)
    open_ = h > 0
    return {
        "cents": round(1200 * np.log2(f0 / hz(midi)), 1),
        "closed": round(float(np.mean(~open_)), 4),
        "a_max_mm": round(float(h.max() * 1e3), 3),
        "a_min_mm": round(float(h.min() * 1e3), 3),
        "cup_peak_over_pm": round(float(cup.max() / pm), 3),
        "cup_min_over_pm": round(float(cup.min() / pm), 3),
        "cup_rms_over_pm": round(float(np.std(cup) / pm), 3),
        "backflow_share": round(float(np.mean(u < 0)), 4),
        "flow_mean_l_s": round(float(u.mean() * 1e3), 3),
        "flow_peak_l_s": round(float(u.max() * 1e3), 3),
        "aperture_h_db": harmonics(h, FS_SIM, f0),
        "area_h_db": harmonics(area, FS_SIM, f0),
        "flow_h_db": harmonics(u, FS_SIM, f0),
        "cup_h_db": harmonics(cup, FS_SIM, f0),
        "power_h_db": harmonics(rad, FS_SIM, f0),
        "bands_db": [round(float(v), 1) for v in lab.tone(rad, FS_SIM, f0).bands_db],
    }


def _job(args):
    name, b = args
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tube, _horn, rad = tn.played(float(d["slide_m"]))
    m = tuba.midi_of(name)
    pm = b * lab.breath_mf_pa(m)
    r = lab.held(m, d["notes"][name]["ratio"], pm, seconds=2.0, geo=tube, lip=tn.LIPS["tuba"],
                 radiation=rad, keep=True, bands=False)  # fmt: skip
    if not r.get("speaks"):
        return name, b, {"speaks": False}
    return name, b, {"mouth_pa": round(pm, 1), **stages(r["out"], m, pm, 2.0)}


def tinysol() -> dict:
    out = {}
    for name in NOTES:
        m = tuba.midi_of(name)
        row = {}
        for dyn in ("pp", "mf", "ff"):
            got = lab.tinysol(m, dyn)
            if got is None:
                continue
            x, fs = got
            chk = lab.pitch_check(x, fs, m)
            f0 = hz(m) * 2 ** (chk["yin_c"] / 1200)
            t = lab.tone(x, fs, f0)
            row[dyn] = {"agree": chk["agree"], "h_db": harmonics(x, fs, f0),
                        "bands_db": [round(float(v), 1) for v in t.bands_db]}  # fmt: skip
        out[name] = row
    return out


def main() -> None:
    d = json.loads((tn.OUT / f"table_{TABLE}.json").read_text(encoding="utf-8"))
    tn.played(float(d["slide_m"]))
    jobs = [(n, b) for n in NOTES for b in BREATHS]
    with ProcessPoolExecutor(6) as ex:
        rows = list(ex.map(_job, jobs))
    res = {"tinysol": tinysol(), "ours": {}}
    for n in NOTES:
        res["ours"][n] = {str(b): r for nn, b, r in rows if nn == n}
        print(f"\n{n}")
        for dyn, r in res["tinysol"][n].items():
            print(f"  TinySOL {dyn}: {r['h_db']}  1.5-4k {r['bands_db'][1]}")
        for b, r in res["ours"][n].items():
            if not r.get("cents") and r.get("speaks") is False:
                print(f"  x{b}: silent")
                continue
            print(f"  x{b} ({r['mouth_pa']} Pa): closed {r['closed']} a {r['a_min_mm']}.."
                  f"{r['a_max_mm']} mm cup/pm peak {r['cup_peak_over_pm']} min "
                  f"{r['cup_min_over_pm']} rms {r['cup_rms_over_pm']} back {r['backflow_share']} "
                  f"flow {r['flow_mean_l_s']} l/s  1.5-4k {r['bands_db'][1]}")  # fmt: skip
            for k in ("aperture", "area", "flow", "cup", "power"):
                print(f"     {k:9s} {r[k + '_h_db']}")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "stages.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path}")


if __name__ == "__main__":
    main()
