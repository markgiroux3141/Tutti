"""Check 1: the tongued G4 after F4 at p, as the player plays it. What is in the tube when the
tongue releases, and what the controls do through the stop.

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1_seed.py
"""

from __future__ import annotations

import numpy as np
from common import FS_SIM, controls, line, pitch_cents, rms, run, save, tb

CASES = {
    "F4_G4_p": [("F4", 0.6, "p", "t"), ("G4", 0.6, "p", "t")],
    "G4_alone_p": [("G4", 0.6, "p", "t")],
    "E4_G4_p": [("E4", 0.6, "p", "t"), ("G4", 0.6, "p", "t")],
    "A#3_G4_p": [("A#3", 0.6, "p", "t"), ("G4", 0.6, "p", "t")],
    "F4_rest_G4_p": [("F4", 0.6, "p", "t"), ("-", 0.25, "p", "t"), ("G4", 0.6, "p", "t")],
    "F4_G4_mf": [("F4", 0.6, "mf", "t"), ("G4", 0.6, "mf", "t")],
    "F4_G4_f": [("F4", 0.6, "f", "t"), ("G4", 0.6, "f", "t")],
}


def describe(name: str, spec) -> dict:
    ln = line(spec)
    ctl, ext, emb = controls(ln)
    out = run(ctl, ext, emb)
    last = ln[-1]
    t0 = last.onset_s
    row = {"case": name, "notes": []}
    for nt in ln:
        a, b = nt.onset_s + 0.3 * nt.dur_s, nt.onset_s + 0.9 * nt.dur_s
        row["notes"].append({"note": tb.name_of(nt.midi), "cents": pitch_cents(out, nt.midi, a, b),
                             "cup_rms_pa": round(rms(out["mouthpiece"], a, b), 1)})  # fmt: skip
    # the controls and the cup through the stop, 10 ms steps from 160 ms before the onset
    tl = []
    for k in range(-16, 13):
        t = t0 + 0.01 * k
        i = int(t * FS_SIM)
        if i < 480:
            continue
        tl.append({
            "t_ms": 10 * k,
            "tongue": round(float(ctl.tongue[i]), 2),
            "mouth_pa": round(float(ctl.mouth_pa[i]), 0),
            "lip_hz": round(float(ctl.lip_hz[i]), 1),
            "ext_cm": round(100 * float(ext[i]), 2),
            "cup_rms_pa": round(rms(out["mouthpiece"], t - 0.005, t + 0.005), 1),
            "h_um": round(1e6 * float(np.max(out["h"][i - 480 : i + 480])), 0),
        })  # fmt: skip
    row["timeline"] = tl
    return row


def main() -> None:
    rows = []
    for name, spec in CASES.items():
        r = describe(name, spec)
        rows.append(r)
        print(name, [(n["note"], n["cents"], n["cup_rms_pa"]) for n in r["notes"]])
        if name in ("F4_G4_p", "G4_alone_p"):
            for t in r["timeline"]:
                print("   ", t)
    save("e1_seed", rows)


if __name__ == "__main__":
    main()
