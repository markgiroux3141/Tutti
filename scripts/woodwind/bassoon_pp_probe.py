"""The bassoon's pp (docs/woodwind/BASSOON_PP_HANDOFF.md): the pp notes TinySOL has, Bb1-F3, played
by ``bassoon_b3.play`` (Bn1's pp breath, Grothe's paired lips, the reed's volume to his Veq) under
reed variants. Per variant: the whole notes, the reed pressure's rms re the breath (Grothe's softest
regimes ~1.1-1.2), the radiated level re main's ff of the same note (TinySOL: its pp re its ff,
-16.6 dB median), and the octave bands re the whole against TinySOL's pp (model - TinySOL, dB).

    uv run python scripts/woodwind/bassoon_pp_probe.py base flow0.8

2026-12-06 (reports/woodwind/bassoon/b3/README.md "pp"): base prms/pm 1.81, pp -6.3 dB re ff, 2 kHz
+19.1; flow0.8 1.61, -7.5, +14.7; q0.5 and sr2 no better; flow0.6 / 0.5 (outside Grothe's
0.8-1.2) soft (0.97 / 0.83, -13.9 / -15.2 dB) but 2 of 7 notes stay on their register.
"""

from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b  # noqa: E402

NOTES = ["B1", "C2", "C#2", "D2", "D#2", "E2", "F2", "F#2", "G2", "C#3", "D3", "D#3", "E3", "F3"]
VARIANTS: dict[str, dict] = {
    "base": {},
    "flow0.8": {"flow_coef": 0.8},  # Grothe's global flow parameter, his lower bound
    "q0.5": {"q_scale": 0.5},  # Grothe: Qr "smaller by factor 2"
    "sr2": {"swept_length_m": 2 * 1.5 * 26e-6 / 14e-3},  # Grothe: Sr "greater by factor 2"
    "flow0.6": {"flow_coef": 0.6},  # sensitivity only, outside Grothe's range
    "flow0.5": {"flow_coef": 0.5},
}


def work(args: tuple[str, str, dict]) -> tuple[str, dict, np.ndarray]:
    note, dyn, kw = args
    r = b.play(note, dyn, reed_kw=kw)
    return note, b.analyse(r), r["radiated"]


def probe(name: str, kw: dict, jobs: int = 12) -> dict:
    base = {(r["note"], r["dyn"]): r for r in json.loads((b.OUT / "main.json").read_text())["rows"]}
    sig = np.load(b.OUT / "main_signals.npz")
    notes = [n for n in NOTES if b.tinysol(n, "pp") is not None]
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(work, [(n, "pp", kw) for n in notes]))
    whole, ratio, lvl, lvl_t, bands = 0, [], [], [], []
    for note, a, rad in res:
        if not all(g == "note" for g in a["regimes"]):
            continue
        whole += 1
        ratio.append(a["pr_rms_pa"] / a["pm_pa"])
        x = b._sustain(rad, 48000, b.BODY_S)
        if all(g == "note" for g in base[(note, "ff")]["regimes"]):
            xf = b._sustain(sig[f"{note}_ff_radiated"], 48000, b.BODY_S)
            lvl.append(20 * math.log10(np.std(x) / np.std(xf)))
            tf = b.tinysol(note, "ff")
            if tf is not None:
                lvl_t.append(20 * math.log10(np.std(b.tinysol(note, "pp")[0]) / np.std(tf[0])))
        bands.append(b.band_levels(x, 48000.0) - b.band_levels(*b.tinysol(note, "pp")))
    out = {
        "whole": f"{whole}/{len(notes)}",
        "prms_over_pm": float(np.median(ratio)),
        "pp_re_ff_db": float(np.median(lvl)),
        "tinysol_pp_re_ff_db": float(np.median(lvl_t)),
        "bands_db": dict(zip(b.BANDS_HZ, np.median(bands, axis=0).round(1).tolist(), strict=True)),
    }
    print(name, json.dumps(out), flush=True)
    return out


if __name__ == "__main__":
    for nm in sys.argv[1:] or list(VARIANTS):
        probe(nm, VARIANTS[nm])
