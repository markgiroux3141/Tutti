"""The player's right hand in the horn's bell, as the area it blocks along the bell's axis
(docs/brass/HORN_PLAN.md "The hand").

Apart from ``horn_bell.py`` (the boundary-element solution that takes it): a bell's solution is
cached by the blocked area itself, so this model can change without one bare bell re-solved.

The hand lies in the bell's throat, where the bore is 4 to 12 cm across. It takes a share of the
section away over its length, so less of the wave gets out and more comes back: every resonance
falls a little, the resonances the bare bell doesn't hold (from ~600 Hz up) appear, the sound
darkens; sealed over a stretch but for a narrow leak it is the stopped horn. Here the hand is
its **axisymmetric equivalent**: the area it blocks, taken off the bell's section as a rigid
ring on the inner wall (the passage left on the axis). Below the throat's first cross mode
(1.84 c / 2 pi r: 1.7 kHz at 60 mm across, where the resonances that tune the horn all lie) the
wave is plane across the section and only the area along the axis matters, whichever side the
hand lies on; above it the real hand's one-sided passage radiates differently (open). ``plug``
is the other arrangement (the same area as a body on the axis, the passage a ring at the wall):
the two bracket the real one-sided hand.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

# The hand's own section along its length, from the fingertips (m, m^2). provisional: model
# knowledge of an adult hand (four fingers together ~72 x 14 mm; across the knuckles with the
# thumb alongside ~95 x 27 mm; the palm; the wrist ~60 x 40 mm; the forearm), to be replaced
# by a measured hand (Dell et al. 2010 cast three players' hands; no dimensions published).
HAND_SECTION = (
    (0.000, 0.0),
    (0.012, 8.0e-4),
    (0.070, 10.0e-4),
    (0.095, 24.0e-4),
    (0.170, 26.0e-4),
    (0.195, 19.0e-4),
    (0.260, 26.0e-4),
)


@dataclass(frozen=True)
class Hand:
    """The hand in the bell as the area it blocks along the axis.

    ``tip_m``: how far inside the rim's plane the fingertips lie. ``cup``: 0 the hand flat
    along the wall (it blocks its own section), 1 the palm turned across the bore: over
    ``seal_m`` of the hand's length from ``seal_from_m`` behind the fingertips (with edges of
    ``edge_m``) it blocks the section but for ``leak``. A short seal with a wide leak is a
    cupped hand; a long one with a narrow leak is the stopped horn (the leak's length is what
    stops: Wachter 2008). ``plug``: the same area as a body on the axis instead of a ring on
    the wall. The area is never more than ``1 - leak`` of the bell's section nor, where the
    palm is turned, than the palm's own face (``palm_m2``: it can only close the bell where
    the bell is no wider than the hand), and fades over the last ``fade_m`` before the rim (the
    forearm leaves the bell to one side). ``gap_m``: the width of the gaps a sealing hand's
    leak is made of (0: a lossless hole; ``horn_leak.py``)."""

    tip_m: float
    cup: float = 0.0
    leak: float = 0.02
    seal_from_m: float = 0.060
    seal_m: float = 0.050
    edge_m: float = 0.015
    fade_m: float = 0.040
    palm_m2: float = 75e-4  # provisional: model knowledge (a palm's face, ~85 x 90 mm)
    plug: bool = False
    section: tuple = HAND_SECTION
    gap_m: float = 0.0

    def blocked_m2(self, z, bell_r_m) -> np.ndarray:
        """The area blocked at z (m, the rim's plane at 0, negative inside) where the bell's
        radius is ``bell_r_m``."""
        z = np.asarray(z, float)
        s_bell = math.pi * np.asarray(bell_r_m, float) ** 2
        s = z + self.tip_m  # distance along the hand from the fingertips
        xs = np.array([p[0] for p in self.section])
        ar = np.array([p[1] for p in self.section])
        own = np.where(s >= 0, np.interp(s, xs, ar), 0.0)
        own = np.minimum(own, (1 - self.leak) * s_bell)
        if self.cup > 0:
            # the palm across the bore: a plateau over the seal's length, raised-cosine edges
            u = s - self.seal_from_m
            edge = min(self.edge_m, 0.5 * self.seal_m)
            ramp = np.clip(np.minimum(u, self.seal_m - u) / edge, 0.0, 1.0)
            w = 0.5 * (1.0 - np.cos(np.pi * ramp))
            # a palm turned across can block no more than its own face
            most = np.minimum((1 - self.leak) * s_bell, np.maximum(own, self.palm_m2))
            own = own + self.cup * w * (most - own)
        fade = np.clip(-z / self.fade_m, 0.0, 1.0)
        return own * fade

    def open_m2(self, z, bell_r_m) -> np.ndarray:
        """The passage left at z."""
        return math.pi * np.asarray(bell_r_m, float) ** 2 - self.blocked_m2(z, bell_r_m)
