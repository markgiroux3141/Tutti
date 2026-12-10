"""Why does our bowed string keep the harmonics with a node under the bow? (docs/strings/BASS_PLAN.md
"Session 3": the Philharmonia bassist's E2 lacks h6, h12, h18, h24 at -44..-50 dB, his bow at 1 / 6 of
the string; ours bowed there keeps h6 at ~-21 dB re the total.)

A real bowed string's mode with a node at the bow takes no power from the bow, so its losses empty it
(Schelleng's missing harmonics); ours must be fed some other way. Each probe removes one path: E2 on
the D string, mf, no wander or vibrato, a 5 mm ribbon, the bow at exactly 1 / 6 of the speaking length
(the finger stop's correction included):
- ``base``: as above;
- ``rigid``: the body's modes 1000 x heavier (the bridge nearly still: no coupling through it);
- ``ribbon``: the ribbon without the thermal law (the friction curve);
- ``point``: one contact point, the friction curve;
- ``loss5``: the D string's 500 Hz T60 / 5 (a mode left alone dies 5 x faster);
- ``off5mm``: the bow 5 mm off the node (how sharp the notch is);
- ``thermal1``: the thermal law on one contact point (no differential force across the ribbon);
- ``nograin``: the thermal ribbon without the rosin's grain (each point's own fluctuation).
Prints h1-h24 of the bridge force (dB re the total) and h6's dip under its neighbours h5 / h7.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_comb_probe.py
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
PROBES = ("base", "rigid", "ribbon", "point", "loss5", "off5mm", "thermal1", "nograin")


def run(name: str):
    import bass_note_match as nm

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player
    from tutti.woodwind.air import Event

    db.RIBBON_WIDTH_M = 0.005
    db.PROFILE["ROSIN_NOISE"] = 0.0 if name == "nograin" else 3.0 * player.ROSIN_NOISE
    bow = "full"
    if name == "thermal1":
        from tutti.strings.violin import violin as vn

        vn.RIBBON_POINTS = 1
    if name == "rigid":
        orig = db.body

        def heavy(unit=None, law=None):
            law = db.RADIATION if law is None else law
            modes = bd.unit_modes(db.BODY, db.BODY_UNIT if unit is None else unit)
            areas = db.radiating_areas(modes, law)
            out = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg * 1000, a) for m, a in zip(modes, areas, strict=True)]
            return bd.state_space(db.BODY, out)

        db.body = heavy
        del orig
    if name == "ribbon":
        bow = "ribbon"
    if name == "point":
        bow = "point"
    if name == "loss5":
        t1 = list(db.STRING_T60_F1_S)
        t1[nm.STRING] /= 5
        db.STRING_T60_F1_S = tuple(t1)
    off = nm.MIDI - db.OPEN_MIDI[nm.STRING]
    speaking = db.LENGTH_M * 2 ** (-off / 12) - db.stop_correction_m()(nm.STRING, off)
    x = speaking / 6 + (0.005 if name == "off5mm" else 0.0)
    ev = [Event(0.05, nm.MIDI, True, 0.5), Event(nm.SECONDS - 0.3, nm.MIDI, False)]
    ctl, _ = db.perform_plan(ev, nm.SECONDS, seed=1, natural=False, vibrato=False, only_string=nm.STRING)
    scale = x / float(np.median(ctl.bow_x_m[int(1.0 * en.FS_SIM) : int(2.0 * en.FS_SIM)]))
    ctl.bow_x_m = ctl.bow_x_m * scale
    ctl.bow_force_n = ctl.bow_force_n * 0.8
    out = db.simulate(ctl, bow=bow)
    seg = slice(int(1.0 * en.FS_SIM), int(2.0 * en.FS_SIM))
    f0 = 440 * 2 ** ((nm.MIDI - 69) / 12)
    _, _, _, _, hp = nm.spectrum(out["bridge_n"][seg], en.FS_SIM, f0)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, nm.STRING] * np.sign(ctl.bow_v_m_s[seg])
    h = nm._db(hp / hp.sum())[:24]
    return name, x, speaking, db.classify_motion(dv, f0, vb), h


def main() -> None:
    with ProcessPoolExecutor(len(PROBES)) as ex:
        for name, x, sp, mo, h in ex.map(run, PROBES):
            dip = h[5] - 0.5 * (h[4] + h[6])
            print(f"{name:7} x {x * 1000:5.1f} mm of {sp * 1000:.0f} {mo[:4]:5} h6 dip {dip:+5.1f} dB |",
                  " ".join(f"{v:4.0f}" for v in h))


if __name__ == "__main__":
    main()
