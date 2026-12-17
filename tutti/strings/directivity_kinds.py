"""The bowed strings heard from every side: what each instrument's directions need
(docs/strings/VIOLIN_DIRECTIVITY_PLAN.md DM6; the method is ``tutti.strings.violin.directivity``);
and the winds' holds (``WindKind``, docs/rooms/SECOND_ORDER_PLAN.md SO2).

Each instrument (``KINDS``): its body's modes with their areas for a draw ``unit`` and the body
built from them (the violin and the viola drive the modes directly, ``body.direct_state_space``;
the cello and the bass through the bridge's own states, ``body.state_space``, whose areas are only
in the output row, so the four channels are still four output rows on one set of poles), its mute,
the leans' own random stream, its body's length (the transition f_t scales inversely with it) and
how its player holds it (the instrument's frame in TU Berlin's room, ``hold``).

The instrument's frame is the violin's: x across the top toward the highest string's side, y along
the strings toward the scroll, z out of the top.
"""

from __future__ import annotations

import importlib
import math
from dataclasses import dataclass
from functools import partial

import numpy as np

from tutti.strings.violin import body as bd

# TU Berlin's 32 microphones, (azimuth, polar angle from up) in degrees
# (0_Documentation_Database.pdf, Table 1; the room's frame: the player looks along +x, z up)
TUB_MICS = {
    1: (36, 37.4), 2: (36, 79.2), 3: (72, 100.8), 4: (0, 100.8), 5: (72, 142.6), 6: (0, 142.6),
    7: (72, 63.4), 8: (36, 116.6), 9: (108, 37.4), 10: (108, 79.2), 11: (144, 100.8),
    12: (144, 142.6), 13: (0, 0), 14: (144, 63.4), 15: (108, 116.6), 16: (0, 180),
    17: (180, 37.4), 18: (252, 37.4), 19: (180, 79.2), 20: (252, 79.2), 21: (216, 100.8),
    22: (216, 142.6), 23: (216, 63.4), 24: (180, 116.6), 25: (324, 37.4), 26: (324, 79.2),
    27: (288, 100.8), 28: (288, 142.6), 29: (0, 63.4), 30: (288, 63.4), 31: (252, 116.6),
    32: (324, 116.6),
}  # fmt: skip


def mic(k: int) -> np.ndarray:
    az, polar = (math.radians(v) for v in TUB_MICS[k])
    s = math.sin(polar)
    return np.array([s * math.cos(az), s * math.sin(az), math.cos(polar)])


def frame(top: np.ndarray, scroll: np.ndarray) -> np.ndarray:
    """The instrument's axes in the room, (3, 3), columns x, y, z: z the top's normal as given,
    y the scroll's aim made square to it, x = y x z."""
    z = np.asarray(top, dtype=float)
    z = z / np.linalg.norm(z)
    y = np.asarray(scroll, dtype=float)
    y = y - (y @ z) * z
    y = y / np.linalg.norm(y)
    return np.stack([np.cross(y, z), y, z], axis=1)


def _slerp(a: np.ndarray, b: np.ndarray, t: float) -> np.ndarray:
    om = math.acos(float(np.clip(a @ b, -1, 1)))
    return (math.sin((1 - t) * om) * a + math.sin(t * om) * b) / math.sin(om)


@dataclass(frozen=True)
class Kind:
    name: str
    module_name: str
    tub: str  # TU Berlin's file prefix (``2_Directivities/ThirdOctaves/<tub>_modern_et_ff.mat``)
    body_length_m: float
    length_source: str
    hold_source: str

    @property
    def stream(self) -> str:
        return f"{self.name} leans"

    def module(self):
        return importlib.import_module(self.module_name)

    def default_unit(self, body: str | None = None) -> int:
        mod = self.module()
        if self.name == "violin":
            from tutti.strings.violin import body_fit

            name = mod.BODY_VIOLIN if body is None else body
            return body_fit.radiation_unit(name) if name else 1
        return int(mod.BODY_UNIT)

    def modes(self, unit: int | None = None, body: str | None = None) -> list[bd.Mode]:
        """The body's modes with their areas, as the instrument's ``body(unit)`` builds them
        (``body``: the violin's measured one, None its default)."""
        mod = self.module()
        unit = self.default_unit(body) if unit is None else unit
        if self.name == "violin":
            from tutti.strings.violin import body_fit

            name = mod.BODY_VIOLIN if body is None else body
            if not name:
                raise ValueError("the violin's provisional body has no directions")
            return body_fit.modes(body_fit.load(name), mod.BODY, unit)
        if self.name == "viola":
            return mod.radiating_modes(unit)  # what ``viola.body`` builds (it caches the body)
        spec, modes = self._captured(unit)
        return list(modes)

    def _captured(self, unit: int):
        """The cello's and the bass's ``body(unit)``: its ``body.state_space`` call's spec and
        modes (``spec._spy``, as the Rust spec reads them)."""
        from tutti.strings import spec as sp

        calls, _ = sp._spy(bd, "state_space", lambda: self.module().body(unit))
        if len(calls) != 1:
            raise ValueError(f"{self.name}.body built {len(calls)} state spaces")
        return calls[0]["spec"], calls[0]["modes"]

    def build(self, unit: int | None = None):
        """The body from modes (their areas only in its output row)."""
        if self.name in ("violin", "viola"):
            return bd.direct_state_space
        spec, _ = self._captured(self.default_unit() if unit is None else unit)
        return partial(bd.state_space, spec)

    def output_sos(self) -> np.ndarray | None:
        """The filter the instrument puts on its radiated pressure after the body (the viola's
        cancellation below A0, ``viola.CANCEL_HZ``: as ``spec``'s output stage), or None. Linear
        and the same toward every direction: it goes on all four channels."""
        hz = getattr(self.module(), "CANCEL_HZ", None)
        if not hz:
            return None
        from scipy import signal

        from tutti.strings.violin import engine as en

        return signal.butter(2, hz, "highpass", fs=en.FS_SIM, output="sos")

    def mute(self) -> tuple[float, float]:
        """The mute's clip (f Hz, Q), ``body.with_mute``'s."""
        mod = self.module()
        return float(mod.MUTE_F_HZ), float(mod.MUTE_Q)

    def hold(self) -> np.ndarray:
        """The instrument's axes in TU Berlin's room, (3, 3), columns x, y, z."""
        if self.name in ("violin", "viola"):
            # the same words for both: "Normal of the soundboard aiming at Mic#25, Scroll aiming
            # at between Mic#02 and Mic#03" (0_Documentation_Musical_Instruments.pdf)
            from tutti.strings.violin import directivity as dv

            return dv.hold()
        if self.name == "cello":
            # "Normal of the soundboard aiming at Mic#04, slightly turned to Mic#29, Scroll aiming
            # at between Mic#19 and Mic#17": the two aims are 159 deg apart, not square. TU
            # Berlin's own cello leans toward its top's side within 12-32 deg of Mic#04 at 1.2-3.2
            # kHz (scripts/strings/strings_directivity.py holds), so the normal is kept (turned a
            # quarter of the way to Mic#29, "slightly": provisional) and the scroll made square to
            # it: the cello upright, its top to the front
            return frame(_slerp(mic(4), mic(29), 0.25), mic(19) + mic(17))
        # the bass: "Normal of the soundboard aiming at Mic#18, Scroll aiming at Mic#12" (up and
        # to the right behind; down and to the left behind), 138 deg apart, and TU Berlin's own
        # bass leans forward and down at 1-6 kHz, 76-148 deg from Mic#18: not used. Provisional:
        # model knowledge, a bassist stands behind the bass, its top to the front, the scroll up
        return frame(np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]))

    def room_to_instrument(self, u_room: np.ndarray) -> np.ndarray:
        return np.asarray(u_room, dtype=float) @ self.hold()


_HOLD = "TU Berlin 2017, 0_Documentation_Musical_Instruments.pdf (the player's hold)"
KINDS = {
    "violin": Kind(
        "violin",
        "tutti.strings.violin.violin",
        "Violin",
        0.355,
        "provisional: model knowledge, a full-size violin's body (viola.AREA_SCALE's)",
        _HOLD,
    ),
    "viola": Kind(
        "viola",
        "tutti.strings.viola.viola",
        "Viola",
        0.410,
        "provisional: a 16 inch viola (viola.AREA_SCALE's; Maestre gives no length; TU Berlin's "
        "viola 41.5 cm)",
        _HOLD,
    ),
    "cello": Kind(
        "cello",
        "tutti.strings.violin.cello",
        "Cello",
        0.750,
        "provisional: model knowledge of a cello's body (cello.py's areas)",
        _HOLD + ", its normal kept, the scroll made square (``Kind.hold``)",
    ),
    "bass": Kind(
        "bass",
        "tutti.strings.bass.bass",
        "Double_bass",
        1.11,
        "B04 / Pantelic: 1.10 m (bass.AREA_SCALE's)",
        "provisional: model knowledge (TU Berlin's stated hold disagrees with its own data)",
    ),
}


@dataclass(frozen=True)
class WindKind:
    """A wind heard from every side (docs/rooms/SECOND_ORDER_PLAN.md SO2): its channels come from
    the tube's own sources (``tutti.woodwind.directions``), in the wind's frame: x along the bore
    from the mouthpiece toward the bell, z out of the pipe's top (the tone holes' side), y = z x x.
    ``bell_mic`` and ``top_mic``: TU Berlin's microphones the player's hold aims them at."""

    name: str
    tub: str  # TU Berlin's file prefix (``2_Directivities/ThirdOctaves/<tub>_modern_et_ff.mat``)
    bell_mic: int
    top_mic: int
    hold_source: str

    def hold(self) -> np.ndarray:
        """The wind's axes in TU Berlin's room, (3, 3), columns x, y, z: x the bell's aim, z the
        top's normal made square to it."""
        x = mic(self.bell_mic)
        z = mic(self.top_mic)
        z = z - (z @ x) * x
        z = z / np.linalg.norm(z)
        return np.stack([x, np.cross(z, x), z], axis=1)

    def room_to_instrument(self, u_room: np.ndarray) -> np.ndarray:
        return np.asarray(u_room, dtype=float) @ self.hold()

    def places(self) -> dict[str, float]:
        """The wind's room sources (SO2b: the holes', the bell's, in the channels' order) and
        each one's centre along the bore from its middle, m, toward the bell (+x): the frozen
        instrument's (``tutti.woodwind.spec.places``)."""
        from tutti.woodwind import spec

        return spec.places(self.name)


_WIND_HOLD = (
    'TU Berlin 2017, 0_Documentation_Musical_Instruments.pdf: "Bell aiming at Mic#06, normal of '
    'the top of the pipe aiming at Mic#29" (79 deg apart: the top made square to the bell)'
)
WIND_KINDS = {
    "clarinet": WindKind("clarinet", "Clarinet", 6, 29, _WIND_HOLD + ", Clarinet_modern"),
    "oboe": WindKind("oboe", "Oboe", 6, 29, _WIND_HOLD + ", Oboe_modern"),
}


@dataclass(frozen=True)
class HarpKind:
    """The harp heard from every side (docs/strings/HARP_RUST_PLAN.md HR5): its nine channels
    are its body's modes leaned by the BEM box (``tutti.strings.harp.spec.leans``), already in
    the player's frame, x forward (the soundboard toward the audience), y the player's left, z
    up: the room's frame for a player looking along +x, so the hold is the identity."""

    name: str
    hold_source: str

    def hold(self) -> np.ndarray:
        return np.eye(3)

    def room_to_instrument(self, u_room: np.ndarray) -> np.ndarray:
        return np.asarray(u_room, dtype=float) @ self.hold()


OTHER_KINDS = {
    "harp": HarpKind(
        "harp",
        "provisional: model knowledge (the harpist sits behind the box, the board toward the "
        "audience; tutti.strings.harp.spec.player_to_world)",
    ),
}


def kind(name: str) -> Kind | WindKind | HarpKind:
    if name in KINDS:
        return KINDS[name]
    return WIND_KINDS[name] if name in WIND_KINDS else OTHER_KINDS[name]


def f_t_hz(k: Kind, violin_f_t_hz: float) -> float:
    """The transition scaled from the violin's by the bodies' lengths (Weinreich 1997 sec. I B:
    a source turns directional where it is no longer small against the wavelength)."""
    return violin_f_t_hz * KINDS["violin"].body_length_m / k.body_length_m
