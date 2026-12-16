"""The winds' players as data (docs/woodwind/WINDS_RUST_PLAN.md WR3): every size the clarinet's
player reads, frozen for its Rust port (``crates/tutti-woodwind``'s ``player``), which plays a line
to the same controls as ``clarinet_player.controls``, to the bit
(tests/woodwind/test_clarinet_player_rust.py).

The player is three layers, each frozen here from the module as it plays today:

- ``air.perform`` (``air``): the keywork (which control moves which hole, how each stands, the
  covers' lifts, the designed vents' ``requires`` / ``blocked_by``), the chart (concert MIDI -> the
  controls pressed), the fingers' and the breath's sizes, the breath noise's Butterworth as
  second-order sections;
- ``clarinet.perform`` (``clarinet``): the players' breath law (``loudness.PLAYERS_KPA``, each
  note's level curve ``config/woodwind/clarinet_loudness.json`` made non-decreasing), the tongued
  attack's overshoot, the breath's release, the soft landing's filter (``fingers.SEAL_S`` by the
  bilinear transform, its ``lfilter_zi``);
- ``clarinet_player`` (``player``): its constants, ``PLAIN`` and ``UNPRACTISED`` (``Habits``), the
  dynamics' accent curve (``dynamics.FP_*``), the evening's table (``clarinet_player.evening``,
  empty before it is measured), the soft end's settles (``clarinet_player.settle_table``,
  ``Habits.soft_db``), the practised lip (``clarinet_player.lip_table``, ``Habits.lip``), and the
  breath starts' leads (``breath_lead``) over
  the chart's notes at the score's dynamics (``LEAD_VELS``); a lead the table lacks is played on
  demand by the Rust engine, as ``breath_lead`` plays it.

    uv run python -m tutti.woodwind.player_spec --freeze clarinet
    uv run python -m tutti.woodwind.player_spec --check clarinet

The leads are measured by playing the instrument (~1 s a note and dynamic, three seeds; ~16 min
for the table), cached in cache/woodwind/clarinet_player_leads.json: a fresh freeze is quick once
they are.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
from pathlib import Path

from tutti.core.common import REPO

CONFIG = REPO / "config" / "woodwind"
INSTRUMENTS = ("clarinet",)
# The dynamics a score's notes are played at (pp, p, mf, between, f, ff: ``clarinet_player.Note``)
LEAD_VELS = (0.0, 0.12, 0.25, 0.4, 0.6, 0.85)
LEAD_RISE_S = 0.25  # ``Habits.breath_rise_s``'s


def path(name: str) -> Path:
    return CONFIG / name / "player.json"


def _habits(h) -> dict:
    return {f.name: getattr(h, f.name) for f in dataclasses.fields(h)}


def lead_tag() -> str:
    """``clarinet_player.breath_lead``'s key before the rise: the reed, the vents, the lower
    vent."""
    from tutti.woodwind import clarinet as cl

    return f"{cl.reed_tag()}|{cl.VENTS}|{cl.lower_vent_tag()}"


def build(name: str) -> dict:
    if name != "clarinet":
        raise ValueError(f"{name!r}: frozen so far: {', '.join(INSTRUMENTS)}")
    import numpy as np
    from scipy import signal

    from tutti.woodwind import air, dynamics, fingers, loudness
    from tutti.woodwind import clarinet as cl
    from tutti.woodwind import clarinet_player as cp

    kw = cl.KEYWORK
    chart = {}
    for written, controls in sorted(cl.CHART.items()):
        chart[str(written - cl.WRITTEN_SHIFT)] = sorted(cl.CI[c] for c in controls)
    with cl.air_reed():
        p_m = float(air.REED_CLOSING_PA)
        sos = signal.butter(2, 2000 / (air.FS_SIM / 2), output="sos")
    w = 1.0 / fingers.SEAL_S
    b, a = signal.bilinear([w * w], [1.0, 2.0 * w, w * w], fs=air.FS_SIM)
    zi = signal.lfilter_zi(b, a)
    table = {}
    for m, (g, lv) in sorted(loudness.clarinet_table().items()):
        table[str(m)] = {"gamma": [float(x) for x in g], "level_db": [float(x) for x in lv]}
    tag = lead_tag()
    leads = {}
    for v in LEAD_VELS:
        for m in cl.NOTES:
            leads[f"{tag}|{LEAD_RISE_S:.3f}|{m}|{round(v, 2):.2f}"] = cp.breath_lead(
                m, v, LEAD_RISE_S
            )
    evening = {"vels": [], "add": {}}
    if cp.EVENING.exists():
        vels, add = cp.evening()
        evening = {"vels": vels, "add": {str(m): r for m, r in sorted(add.items())}}
    settle = {
        str(m): {"level_db": [float(x) for x in lv], "share": [float(x) for x in sh]}
        for m, (lv, sh) in sorted(cp.settle_table().items())
    }
    lip_vels, lip_rows = cp.lip_table()
    lip = {
        "vels": [float(x) for x in lip_vels],
        "lip_pa": {str(m): [float(x) for x in r] for m, r in sorted(lip_rows.items())},
        "settle": {
            str(m): {
                "level_db": [float(x) for x in lv],
                "share": [float(x) for x in sh],
                "lip_pa": [float(x) for x in lp],
            }
            for m, (lv, sh, lp) in sorted(cp.lip_settle_table().items())
        },  # fmt: skip
        "evening": {"vels": [], "add": {}},
    }
    if cp.lip_evening() is not None:
        lvels, ladd = cp.lip_evening()
        lip["evening"] = {"vels": lvels, "add": {str(m): r for m, r in sorted(ladd.items())}}
    return {
        "name": "clarinet",
        "family": "woodwind",
        "fs": float(air.FS_SIM),
        "keywork": {
            "controls": list(cl.CONTROLS),
            "standing": list(kw.standing),
            "links": [list(x) for x in kw.links],
            "lift_m": [float(x) for x in kw.lift_m],
            "requires": [list(x) for x in kw.requires],
            "blocked_by": [list(x) for x in kw.blocked_by],
            "rng_name": kw.rng_name,
            "breath_rng_name": kw.rng_name.replace("fingers", "breath").replace("keys", "breath"),
        },
        "chart": chart,
        "hole_b_m": [float(x) for x in cl.HOLE_B],
        "air": {
            "finger_close_s": air.FINGER_CLOSE_S,
            "finger_open_s": air.FINGER_OPEN_S,
            "finger_bias_s": air.FINGER_BIAS_S,
            "finger_jitter_s": air.FINGER_JITTER_S,
            "finger_speed_spread": air.FINGER_SPEED_SPREAD,
            "breath_gamma": list(air.BREATH_GAMMA),
            "breath_on_s": air.BREATH_ON_S,
            "legato_breath_s": air.LEGATO_BREATH_S,
            "tongue_delay_s": air.TONGUE_DELAY_S,
            "tongue_move_s": air.TONGUE_MOVE_S,
            "breath_hold_s": air.BREATH_HOLD_S,
            "breath_off_s": air.BREATH_OFF_S,
            "breath_noise": air.BREATH_NOISE,
            "p_m_pa": p_m,
            "noise_sos": [[float(x) for x in row] for row in np.asarray(sos)],
        },
        "clarinet": {
            "attack_over": cl.ATTACK_OVER,
            "attack_hold_s": cl.ATTACK_HOLD_S,
            "attack_fall_s": cl.ATTACK_FALL_S,
            "breath_release_s": cl.BREATH_RELEASE_S,
            "seal_b": [float(x) for x in b],
            "seal_a": [float(x) for x in a],
            "seal_zi": [float(x) for x in zi],
            "players_kpa": [list(map(float, r)) for r in loudness.PLAYERS_KPA],
            "pp_db": loudness.CLARINET_PP_DB,
            "mf_vel": loudness.CLARINET_MF_VEL,
            "loudness": table,
        },
        "player": {
            "slur_overlap_s": cp.SLUR_OVERLAP_S,
            "breath_fingers_ahead_s": cp.BREATH_FINGERS_AHEAD_S,
            "register": cl.CI["Reg"],
            "right_hand": [cl.CI[c] for c in cl.RH_DOWN],
            "upper_vent_midi": cl.midi_of("G5") - cl.WRITTEN_SHIFT,
            "clarion_midi": cl.midi_of("B4") - cl.WRITTEN_SHIFT,
            "fp_hold_s": dynamics.FP_HOLD_S,
            "fp_fall_s": dynamics.FP_FALL_S,
            "curve_points_s": 0.005,
            "apply_step": dynamics.STEP,
            "plain": _habits(cp.PLAIN),
            "unpractised": _habits(cp.UNPRACTISED),
            "lead_tag": tag,
            "leads": leads,
            "evening": evening,
            "settle": settle,
            "lip": lip,
        },
        "sources": {
            "air": "tutti.woodwind.air (the fingers: provisional, after Almeida et al. 2009; the "
            "breath and tongue: design) inside clarinet.air_reed() (p_M: clarinet.EMBOUCHURE)",
            "keywork": "tutti.woodwind.clarinet.KEYWORK and CHART (the Boehm system, the designed "
            "vents; provisional: model knowledge)",
            "clarinet": "tutti.woodwind.clarinet (the attack: design; the release: Pamies-Vila et "
            "al. 2018), loudness.PLAYERS_KPA and config/woodwind/clarinet_loudness.json, "
            "fingers.SEAL_S",
            "player": "tutti.woodwind.clarinet_player (PLAIN, UNPRACTISED: each size's source at "
            "Habits); leads: clarinet_player.breath_lead played on the clarinet; evening: "
            "config/woodwind/clarinet_evening.json (scripts/woodwind/clarinet_evening.py); settle: "
            "config/woodwind/clarinet_settle.json (scripts/woodwind/clarinet_soft_probe.py)",
        },
    }


def _text(spec: dict) -> str:
    return json.dumps(spec, indent=1) + "\n"


def freeze(name: str) -> Path:
    p = path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(_text(build(name)), encoding="utf-8", newline="\n")
    return p


def frozen_text(name: str) -> str:
    return path(name).read_text(encoding="utf-8")


def stale(name: str) -> bool:
    p = path(name)
    return not p.exists() or p.read_text(encoding="utf-8") != _text(build(name))


def note_dict(n) -> dict:
    """A ``clarinet_player.Note`` as the Rust player reads it."""
    return {
        "midi": int(n.midi),
        "onset_s": float(n.onset_s),
        "dur_s": float(n.dur_s),
        "slurred": bool(n.slurred),
        "vel": float(n.vel),
        "art": n.art,
        "shape": [[float(s), float(v)] for s, v in n.shape],
        "own": [[k, float(v)] for k, v in n.own],
    }


def controls(
    name: str,
    line,
    habits=None,
    seed: int = 1,
    tail_s: float = 0.6,
    leads: bool = True,
    lip: bool = False,
):
    """``clarinet_player.controls`` in Rust (``tutti_engines.winds_controls``): (mouth Pa, tongue,
    the holes' areas n x holes, seconds), and with ``lip`` the lip's track (Pa; None: the
    embouchure alone) after them. ``habits``: a ``Habits`` (None: ``PLAIN``). ``leads``: a breath
    start's lead the table lacks played on demand by the frozen instrument (False: an error)."""
    import numpy as np
    import tutti_engines

    from tutti.woodwind import clarinet_player as cp
    from tutti.woodwind import spec

    h = _habits(habits or cp.PLAIN)
    req = json.dumps({"line": [note_dict(n) for n in line], "habits": h, "seed": int(seed),
                      "tail_s": float(tail_s)})  # fmt: skip
    inst = spec.frozen_text(name) if leads else ""
    mouth, tongue, area, seconds, lips = tutti_engines.winds_controls(frozen_text(name), inst, req)
    area = np.asarray(area).reshape(mouth.size, -1)
    if lip:
        return mouth, tongue, area, seconds, (lips if lips.size else None)
    return mouth, tongue, area, seconds


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--freeze", nargs="*", metavar="INSTRUMENT")
    ap.add_argument("--check", nargs="*", metavar="INSTRUMENT")
    a = ap.parse_args()
    for name in INSTRUMENTS if a.freeze == [] else a.freeze or []:
        print(f"{name}: {freeze(name)}")
    for name in INSTRUMENTS if a.check == [] else a.check or []:
        print(f"{name}: {'stale' if stale(name) else 'fresh'}")


if __name__ == "__main__":
    main()
