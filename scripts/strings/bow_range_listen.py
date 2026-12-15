"""Listening files for the bowed strings' dynamic range (docs/strings/BOWING_RANGE_PLAN.md): a
short invented phrase played at a ladder of dynamics in one file, so the steps between them are
heard as played (the file as a whole at -20 LUFS).

The steps past today's pp and ff are bowings ``bow_study.py``'s sweeps found clean on held notes:
below pp the bow slower, farther from the bridge (toward and over the fingerboard's end) and
lighter (flautando); above ff the bow faster and a little nearer the bridge. Each is a factor on
the player's own pp / ff bowing: (speed x, distance from the bridge x, force x, the share of the
hair ribbon on the string). A soft step's notes start with a lean (the force the square root of
the factor until the bow is at speed, eased to the factor over 0.25 s: Guettler's "soft tones
with short buildup", a high force first and quickly reduced).

    uv run python scripts/strings/bow_range_listen.py soft --inst cello
    uv run python scripts/strings/bow_range_listen.py loud --inst cello
    uv run python scripts/strings/bow_range_listen.py fade --inst cello
    uv run python scripts/strings/bow_range_listen.py tilt --inst cello
    uv run python scripts/strings/bow_range_listen.py map --inst cello [--legato]

``map`` plays the steps as the player has them since their adoption (2026-12-14: the velocities
0.12 and 0.05 under pp, 0.95 above ff on the viola and the cello; ``player.DYNAMICS_SOFT`` /
``DYNAMICS_LOUD``), with no rewriting of the controls: ``<inst>_map_soft_ladder.wav``,
``<inst>_map_loud_ladder.wav``; ``--legato`` joins each step's notes in slurs of two (bow
changes and slurs on the soft steps: ``<inst>_map_soft_legato.wav``).

-> reports/strings/bowing/listen/range/: ``<inst>_soft_ladder.wav`` (mf, pp, then the new
steps), ``<inst>_loud_ladder.wav`` (mf, ff, then the new steps), ``<inst>_<study>_alone_<step>.wav``
(each step of a ladder alone at -20 LUFS: its tone without its level), ``<inst>_fade.wav`` (one
note from pp down to the softest step and back), ``<inst>_tilt_flat.wav`` / ``_tilted.wav`` (pp
and the new soft steps on the whole ribbon and on a quarter of it); the notes' measures (level,
the string's start, the share between the harmonics) in reports/strings/bowing/range/<inst>.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_listen as bl  # noqa: E402
import bow_study as bs  # noqa: E402

FS = 96_000
OUT = bs.OUT / "listen" / "range"

# The phrase per instrument (midi), on the lower and middle strings and one higher note
PHRASE = {
    "violin": (62, 67, 71, 74, 69),
    "viola": (55, 60, 64, 67, 62),
    "cello": (43, 48, 52, 55, 50),
    "bass": (33, 38, 40, 43, 36),
}
NOTE_S, GAP_S, STEP_GAP_S = 1.1, 0.25, 0.8

# The steps: (name, the player's velocity, (speed x, place x, force x, share) or None).
# design: read from the sweeps (reports/strings/bowing/soft/, loud/: the cells clean on every
# note studied), each a bowing a player has (a slow bow near and over the fingerboard's end at a
# light force; a fast bow)
STEPS = {
    "cello": {
        "soft": (
            ("mf", 0.5, None),
            ("pp", 0.2, None),
            ("ppp", 0.2, (0.7, 1.5, 0.35, 1.0)),
            ("pppp", 0.2, (0.5, 2.2, 0.2, 1.0)),
        ),
        "loud": (
            ("mf", 0.5, None),
            ("ff", 0.85, None),
            ("fff", 0.85, (1.4, 1.0, 1.0, 1.0)),
            ("fff+", 0.85, (2.0, 1.0, 1.0, 1.0)),
        ),
    },
    "bass": {
        "soft": (
            ("mf", 0.5, None),
            ("pp", 0.2, None),
            ("ppp", 0.2, (0.7, 1.5, 0.35, 1.0)),
            ("pppp", 0.2, (0.35, 1.5, 0.2, 1.0)),
        ),
        # the bass's ff has no clean step above it in the sweep (three notes): the try
        "loud": (
            ("mf", 0.5, None),
            ("ff", 0.85, None),
            ("fff", 0.85, (1.4, 1.0, 1.0, 1.0)),
        ),
    },
    "viola": {
        "soft": (
            ("mf", 0.5, None),
            ("pp", 0.2, None),
            ("ppp", 0.2, (0.7, 1.5, 0.6, 1.0)),
            ("pppp", 0.2, (0.35, 1.5, 0.6, 1.0)),
        ),
        "loud": (
            ("mf", 0.5, None),
            ("ff", 0.85, None),
            ("fff", 0.85, (1.0, 0.55, 1.0, 1.0)),
            ("fff+", 0.85, (1.4, 0.55, 1.4, 1.0)),
        ),
    },
    "violin": {
        "soft": (
            ("mf", 0.5, None),
            ("pp", 0.2, None),
            ("ppp", 0.2, (0.7, 1.5, 0.6, 1.0)),
            ("pppp", 0.2, (0.5, 1.5, 0.35, 1.0)),
        ),
        "loud": (
            ("mf", 0.5, None),
            ("ff", 0.85, None),
            ("fff", 0.85, (1.0, 0.55, 1.0, 1.0)),
            ("fff+", 0.85, (1.4, 0.55, 1.4, 1.0)),
        ),
    },
}
LEAN_EASE_S = 0.25
# the steps as adopted: the style's levels (config/styles/strings/default.json)
MAP_STEPS = {
    "soft": (("mf", 0.5, None), ("pp", 0.2, None), ("ppp", 0.12, None), ("pppp", 0.05, None)),
    "loud": (("mf", 0.5, None), ("ff", 0.85, None), ("fff", 0.95, None)),
}


def layout(inst: str, steps) -> tuple[list, list, float]:
    """(the notes (t, length, midi, vel), each step's (t0, t1), the take's length)."""
    notes, spans, t = [], [], 0.3
    for _name, vel, _rec in steps:
        t0 = t
        for p in PHRASE[inst]:
            notes.append((round(t, 3), NOTE_S, p, vel))
            t += NOTE_S + GAP_S
        spans.append((t0, t - GAP_S))
        t += STEP_GAP_S - GAP_S
    return notes, spans, t + 0.4


def apply(ctl, spans, steps, lean: bool = True) -> None:
    """Each step's factors on its span of the take (switched in the rests around it); with
    ``lean`` a soft step's notes start at the force's square-root factor."""
    n = ctl.bow_v_m_s.size
    sx, px, fx, sh = np.ones(n), np.ones(n), np.ones(n), np.ones(n)
    v0 = np.abs(ctl.bow_v_m_s)
    for (t0, t1), (_name, _vel, rec) in zip(spans, steps, strict=True):
        if rec is None:
            continue
        a, b = int((t0 - 0.12) * FS), min(int((t1 + 0.3) * FS), n)
        sx[a:b], px[a:b], fx[a:b], sh[a:b] = rec
        if lean and rec[2] < 1.0:
            start_x = rec[2] ** 0.5
            ne = int(LEAN_EASE_S * FS)
            e = 0.5 - 0.5 * np.cos(np.pi * np.arange(ne) / ne)
            for i_on in bl.bow_starts_from_rest(ctl):
                if not a <= i_on < b:
                    continue
                _a0, i_sp = bl.ramp_of(v0, i_on)
                fx[max(i_on - int(0.01 * FS), a) : i_sp] = start_x
                end = min(i_sp + ne, b)
                fx[i_sp:end] = start_x + (rec[2] - start_x) * e[: end - i_sp]
    ctl.bow_v_m_s = ctl.bow_v_m_s * sx
    ctl.bow_x_m = ctl.bow_x_m * px
    ctl.bow_force_n = ctl.bow_force_n * fx[:, None]
    if (sh < 1.0).any():
        ctl.bow_contact = sh


def take(inst: str, steps, seed: int, lean: bool = True, legato: bool = False):
    m = bs.module(inst)
    notes, spans, seconds = layout(inst, steps)
    kw = {}
    if legato:  # each step's notes joined (the keys overlapping), slurred in twos
        k = len(PHRASE[inst])
        joined, strokes = [], []
        for i, (t, _d, p, vel) in enumerate(notes):
            last = i % k == k - 1
            joined.append((t, NOTE_S if last else NOTE_S + GAP_S + 0.01, p, vel))
            if (i % k) % 2 == 0:
                two = not last
                strokes.append((t, t + (2 * (NOTE_S + GAP_S) if two else NOTE_S)))
        notes, kw = joined, {"strokes": strokes}
    ctl = m.perform(bl.events_of(notes), seconds, seed=seed, natural=True, vibrato=False, **kw)
    apply(ctl, spans, steps, lean)
    out = m.simulate(ctl)
    return out, bl.note_measures(out, ctl, notes), notes


def report(name: str, rows: list[dict], steps, inst: str) -> dict:
    bl.table(name, rows)
    k = len(PHRASE[inst])
    levels = {}
    for i, (step, _vel, _rec) in enumerate(steps):
        lv = [r["level_db"] for r in rows[i * k : (i + 1) * k] if "level_db" in r]
        levels[step] = round(float(np.median(lv)), 1)
    print("  median level per step (dB):", levels)
    return levels


def save(inst: str, key: str, value) -> None:
    path = bs.OUT / "range" / f"{inst}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old[key] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline="\n")


def ladder(args) -> None:
    steps = STEPS[args.inst][args.study]
    out, rows, _ = take(args.inst, steps, args.seed, not args.no_lean)
    name = f"{args.inst}_{args.study}_ladder{'_nolean' if args.no_lean else ''}.wav"
    bl.write(OUT / name, out["radiated"])
    if not args.no_lean:  # each step alone, at -20 LUFS: its tone without the level
        _notes, spans, _end = layout(args.inst, steps)
        for (t0, t1), (step, _vel, _rec) in zip(spans, steps, strict=True):
            a, b = int((t0 - 0.2) * FS), int((t1 + 0.6) * FS)
            bl.write(OUT / f"{args.inst}_{args.study}_alone_{step}.wav", out["radiated"][a:b])
    levels = report(name, rows, steps, args.inst)
    save(args.inst, name, {"steps": [list(map(str, s)) for s in steps], "levels_db": levels,
                           "notes": rows})  # fmt: skip


def as_adopted(args) -> None:
    """The ladders on the player's own velocities (the adopted steps), against the study's."""
    for study in ("soft",) if args.legato else ("soft", "loud"):
        steps = MAP_STEPS[study]
        out, rows, _ = take(args.inst, steps, args.seed, legato=args.legato)
        name = f"{args.inst}_map_{study}_{'legato' if args.legato else 'ladder'}.wav"
        bl.write(OUT / name, out["radiated"])
        levels = report(name, rows, steps, args.inst)
        save(args.inst, name, {"levels_db": levels, "notes": rows})


def fade(args) -> None:
    """One note from the player's pp down to the softest step and back, twice (two pitches)."""
    from tutti.woodwind.air import Event

    m = bs.module(args.inst)
    rec = STEPS[args.inst]["soft"][-1][2]
    ev, t = [], 0.3
    marks = []
    for p in PHRASE[args.inst][:2]:
        ev += [Event(t, p, True, 0.2), Event(t + 7.0, p, False)]
        marks.append(t)
        t += 7.6
    ctl = m.perform(ev, t + 0.4, seed=args.seed, natural=True, vibrato=False)
    n = ctl.bow_v_m_s.size
    w = np.zeros(n)
    for t0 in marks:  # 1 s as played, 2.5 s down, 1 s there, 2 s back
        a, b, c, d = (int((t0 + x) * FS) for x in (1.0, 3.5, 4.5, 6.5))
        w[a:b] = 0.5 - 0.5 * np.cos(np.pi * np.arange(b - a) / (b - a))
        w[b:c] = 1.0
        w[c:d] = 0.5 + 0.5 * np.cos(np.pi * np.arange(d - c) / (d - c))
    ctl.bow_v_m_s = ctl.bow_v_m_s * rec[0] ** w
    ctl.bow_x_m = ctl.bow_x_m * rec[1] ** w
    ctl.bow_force_n = ctl.bow_force_n * (rec[2] ** w)[:, None]
    out = m.simulate(ctl)
    name = f"{args.inst}_fade.wav"
    bl.write(OUT / name, out["radiated"])
    x = out["radiated"]
    for t0 in marks:
        lv = [
            10 * np.log10(np.mean(x[int((t0 + a) * FS) : int((t0 + a + 0.4) * FS)] ** 2) + 1e-30)
            for a in (0.5, 3.8, 6.5)
        ]
        print(f"{name}: note at {t0:.1f} s: pp {lv[0] - lv[0]:+.1f}, softest {lv[1] - lv[0]:+.1f},"
              f" back {lv[2] - lv[0]:+.1f} dB")  # fmt: skip


def tilt(args) -> None:
    """The softest steps' phrase on the whole ribbon and on a quarter of it."""
    soft = STEPS[args.inst]["soft"]
    for label, share in (("flat", 1.0), ("tilted", 0.25)):
        steps = tuple(
            (nm, vel, None if rec is None else (*rec[:3], share)) for nm, vel, rec in soft[1:]
        )
        steps = ((soft[1][0], soft[1][1], (1.0, 1.0, 1.0, share)), *steps[1:])
        out, rows, _ = take(args.inst, steps, args.seed)
        name = f"{args.inst}_tilt_{label}.wav"
        bl.write(OUT / name, out["radiated"])
        levels = report(name, rows, steps, args.inst)
        save(args.inst, name, {"levels_db": levels, "notes": rows})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=("soft", "loud", "fade", "tilt", "map"))
    ap.add_argument("--legato", action="store_true")
    ap.add_argument("--inst", required=True, choices=("violin", "viola", "cello", "bass"))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--no-lean", action="store_true")
    args = ap.parse_args()
    studies = {"soft": ladder, "loud": ladder, "fade": fade, "tilt": tilt, "map": as_adopted}
    studies[args.study](args)


if __name__ == "__main__":
    sys.exit(main())
