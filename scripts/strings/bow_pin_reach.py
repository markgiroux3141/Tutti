"""How far a start's pin reaches in the player's controls (docs/strings/START_FORK_PLAN.md F0).

A phrase of notes from rest on the cello and the bass; one note's ``start_x``, its ``attack_x``
or both pinned; every control array compared with the unpinned take's, sample for sample.
Printed per case: the first and the last sample that differ, in ms from the pinned note's onset,
and the arrays that differ. The fork needs two things of it: nothing before the onset moves (the
engine's state at the fork is the same whichever gesture is tried), and nothing after the pin's
reach moves (the take goes on with the controls it had). Also per case, and with every note
pinned: the take's bowing speed, whose whole cm/s is the thermal kernel's row; a pin that moves
the row changes the take's model from its first sample.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bow_pin_reach.py \
        > reports/strings/bowing/starts/pin_reach.txt
"""

from __future__ import annotations

import dataclasses

import numpy as np

from tutti.strings.bass import bass
from tutti.strings.violin import cello
from tutti.strings.violin import engine as en
from tutti.woodwind.air import Event

MODS = {"cello": cello, "bass": bass}
NOTES = {"cello": (36, 40, 43, 45, 38, 47), "bass": (28, 31, 33, 35, 29, 36)}
# (the phrase's name, each note's length, the gap after it: every note from rest; every other
# note joined to the next; long notes)
PHRASES = {"rests": (0.55, (0.25, 0.25)), "mixed": (0.55, (0.0, 0.25)), "long": (1.6, (0.3, 0.3))}
PINS = {
    "start_x 2": lambda t: {"starts": [(t, 2.0)]},
    "attack_x 2": lambda t: {"gestures": [(t, 2.0)]},
    "both": lambda t: {"starts": [(t, 1.6)], "gestures": [(t, 0.5)]},
}
SEEDS = (1, 2)
PINNED = (0, 2, 4)


def events(midis: tuple[int, ...], length_s: float, gaps_s: tuple[float, float]):
    ev, t, onsets = [], 0.3, []
    for k, m in enumerate(midis):
        onsets.append(t)
        ev.append(Event(t, m, True, 0.5))
        ev.append(Event(t + length_s, m, False))
        t += length_s + gaps_s[k % 2]
    return ev, t + 0.5, onsets


def arrays(ctl):
    for f in dataclasses.fields(ctl):
        v = getattr(ctl, f.name)
        if isinstance(v, np.ndarray):
            yield f.name, v


def reach(a, b, fs: float, t0: float) -> tuple[float, float, list[str]] | None:
    first, last, names = None, None, []
    for (name, x), (_, y) in zip(arrays(a), arrays(b), strict=True):
        if x.shape != y.shape:
            raise ValueError(f"{name}: the pinned take has another shape")
        d = x != y
        if d.ndim > 1:
            d = d.reshape(len(d), -1).any(axis=1)
        idx = np.flatnonzero(d)
        if len(idx):
            names.append(name)
            first = idx[0] if first is None else min(first, idx[0])
            last = idx[-1] if last is None else max(last, idx[-1])
    if first is None:
        return None
    return (first / fs - t0) * 1e3, (last / fs - t0) * 1e3, names


def controls(m, ev, sec, **kw):
    out = m.perform(ev, sec, natural=True, vibrato=False, **kw)
    return out[0] if isinstance(out, tuple) else out


def bowing_cm_s(ctl) -> float:
    """The take's bowing speed, cm/s: the median |speed| while the bow moves (> 2 cm/s), whose
    whole cm/s is the thermal kernel's row (``spec::bowing_speed``, ``spec::thermal``)."""
    a = np.abs(ctl.bow_v_m_s)
    return 100.0 * float(np.median(a[a > 0.02]))


def main() -> None:
    changed: set[str] = set()
    for name, m in MODS.items():
        lo, hi, rows, cases = 0.0, 0.0, 0, 0
        for phrase, (length_s, gaps_s) in PHRASES.items():
            ev, sec, onsets = events(NOTES[name], length_s, gaps_s)
            for seed in SEEDS:
                base = controls(m, ev, sec, seed=seed)
                v0 = bowing_cm_s(base)
                tries = [(f"note {k} {label:10s}", pin(onsets[k]), onsets[k])
                         for k in PINNED for label, pin in PINS.items()]  # fmt: skip
                every = {"starts": [(t, 1.6) for t in onsets],
                         "gestures": [(t, 2.0) for t in onsets]}  # fmt: skip
                for label, pin, t0 in [*tries, ("every note both ", every, None)]:
                    c = controls(m, ev, sec, seed=seed, **pin)
                    v1 = bowing_cm_s(c)
                    speed = f"bowing {v0:6.3f} -> {v1:6.3f} cm/s"
                    cases += 1
                    rows += round(v1) != round(v0)
                    head = f"{name:5s} {phrase:5s} seed {seed} {label}"
                    r = None if t0 is None else reach(base, c, en.FS_SIM, t0)
                    if r is None:
                        print(head, "no difference" if t0 is not None else " " * 13, speed)
                        continue
                    print(head, f"{r[0]:+7.2f} ms to {r[1]:+8.2f} ms", speed, r[2])
                    lo, hi = min(lo, r[0]), max(hi, r[1])
                    changed |= set(r[2])
        print(f"{name}: earliest {lo:+.3f} ms, latest {hi:+.2f} ms from the onset;"
              f" the kernel's row moved in {rows} of {cases} cases")  # fmt: skip
    print("arrays that move:", sorted(changed))


if __name__ == "__main__":
    main()
