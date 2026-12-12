"""The tuned bassoon (docs/woodwind/BASSOON_TUNING_HANDOFF.md T5): the Petersen fit
(``bassoon_design.main_bassoon()``, the replica and the default) with a spec of changes fitted to
played pitch on the deep reed at ff with the closed chimneys, and the player's per-note embouchure.
It is a design variant behind a switch (``main_bassoon(tuned=True)``); the replica stays the
reference.

``config/woodwind/bassoon_tuned.json`` holds ``{"source": ..., "spec": {...}, "embouchure":
{note: {...}}}``. A spec (every key optional):

- ``bocal_dl_m``: the bocal longer by this (its taper stretched, the whisper pip with it; every hole
  and the bore past the bocal shifted). Heckel's bocal numbers differ by a few mm each
  (provisional: model knowledge).
- ``veq_m3``: the reed's equivalent volume (channel + the blades' pumping + the lump; Grothe's
  1.9 cm^3 by default, thesis Sec. 2.4.2): how far the reed sits on the bocal.
- ``holes``: {hole index: [radius x, chimney x]} on the fitted body's (the provisional holes only,
  within 0.6-1.6 x).
- ``keys``: {key name: [standing, [x mm, ...]]} overriding bassoon.KEYS (the key map's
  alternatives).
- ``fingerings``: {note: chart string} in place of bassoon.fingering(note) (WFG's alternates).
- ``covers``: {note: {finger: cover}}: a half-holed finger's cover in place of WFG's word.
- ``whisper``: [x mm, radius m, chimney m] for the whisper pip (hole 0) moved / resized.
- ``bell_dl_m``: the bore past the last hole longer by this (the bell's end moved, its exit radius
  kept): the low B flat's own length, which no hole reaches (design: optimized; LEDGER B-219).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from tutti.woodwind import bassoon as bn

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/woodwind/bassoon_tuned.json"
BOCAL_END_M = 0.328  # bassoon.PROFILE_X_M's bocal (Grothe's straight bocal, 328 mm)
BELL_CLEAR_M = 0.02  # ``bell_dl_m`` moves the bore from this far past the last hole on


@dataclass
class TunedBody(bn.Body):
    veq_m3: float | None = None  # the reed's equivalent volume (None: Grothe's)


def body_from_spec(spec: dict | None) -> TunedBody:
    """The Petersen fit with the spec's changes."""
    from tutti.woodwind.bassoon_design import main_bassoon

    base = main_bassoon()
    spec = spec or {}
    holes = list(base.holes)
    for k, (bx, tx) in (spec.get("holes") or {}).items():
        i = int(k)
        holes[i] = replace(holes[i], b_m=holes[i].b_m * bx, t_m=holes[i].t_m * tx)
    if spec.get("whisper"):
        x_mm, b_m, t_m = spec["whisper"]
        holes[0] = replace(holes[0], x_m=x_mm * 1e-3, b_m=b_m, t_m=t_m)
    px, pr, length = list(base.profile_x_m), list(base.profile_r_m), base.length_m
    dl = float(spec.get("bocal_dl_m", 0.0))
    if dl:
        st = (BOCAL_END_M + dl) / BOCAL_END_M

        def mv(x: float) -> float:
            return x * st if x <= BOCAL_END_M + 1e-9 else x + dl

        px = [mv(x) for x in px]
        holes = [replace(h, x_m=mv(h.x_m)) for h in holes]
        length += dl
    bell = float(spec.get("bell_dl_m", 0.0))
    if bell:
        x0 = max(h.x_m for h in holes) + BELL_CLEAR_M
        k = (length + bell - x0) / (length - x0)
        px = [x if x <= x0 else x0 + (x - x0) * k for x in px]
        length += bell
    return TunedBody(profile_x_m=tuple(px), profile_r_m=tuple(pr), length_m=length,
                     holes=tuple(holes), veq_m3=spec.get("veq_m3"))  # fmt: skip


def keys_of(spec: dict | None) -> dict:
    keys = dict(bn.KEYS)
    for k, (st, xs) in ((spec or {}).get("keys") or {}).items():
        keys[k] = (st, tuple(xs))
    return keys


def fractions(note: str, spec: dict | None = None) -> dict[int, float]:
    """The note's open holes and shares on the spec's key map, fingering and covers
    (bassoon.hole_fractions's rule; a moved bocal moves the keys' holes with it, so holes are found
    by index)."""
    spec = spec or {}
    keys = keys_of(spec)
    fing = (spec.get("fingerings") or {}).get(note)
    covers = (spec.get("covers") or {}).get(note)
    if fing is None and not covers:
        return bn.hole_fractions(note, keys)
    pressed, cover = bn._pressed(fing or bn.fingering(note))
    for f, v in (covers or {}).items():  # a half hole's cover, tuned (T3)
        if f in cover and 0 < cover[f] < 1:
            cover[f] = float(v)
    if note in bn.CHART and not spec.get("no_lock"):
        pressed |= {"W"}
    out: dict[int, float] = {}
    for name, (standing, xs) in keys.items():
        down = name in pressed
        if standing == "F":
            share = 1.0 - cover.get(name, 0.0)
        else:
            share = 1.0 if (standing == "C" and down) or (standing == "O" and not down) else 0.0
        if share > 0:
            for x in xs:
                out[bn.hole_index(x)] = share
    return out


def hole_areas(body: bn.Body, note: str, spec: dict | None = None) -> np.ndarray:
    """(1, holes): each open hole's share x pi b^2 on the spec's fingering."""
    area = np.zeros((1, len(body.holes)))
    for h, share in fractions(note, spec).items():
        area[0, h] = share * math.pi * body.holes[h].b_m ** 2
    return area


def load() -> dict:
    """The saved tuning: {'source', 'spec', 'embouchure'}."""
    if not CONFIG.exists():
        raise FileNotFoundError(f"{CONFIG} (the tuned bassoon is not saved yet)")
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def tuned_body() -> TunedBody:
    return body_from_spec(load()["spec"])


def embouchure(note: str) -> dict | None:
    """The player's trimmed embouchure for the note on the tuned tube (None: the ff reference's)."""
    return load().get("embouchure", {}).get(note)
