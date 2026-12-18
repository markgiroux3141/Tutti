"""The tuba as it is played from T5 on (docs/brass/TUBA_PLAN.md "T5"): the lip of
docs/fable/TUBA_TOP_FABLE.md, a line played with the lip's mass per sample, and the tube with the
BE994's compensating valves.

**The lip** (``LIP``, ``mass_track``): T3's lip (``LIP_T3``, ``tuba_notes.LIPS["tuba"]``: the
trumpet's door lip with the opening as wide as the PT-50's cup, the mass x 0.35 of its law, the
outward resonance x 0.8; design: optimized, TUBA_PLAN.md "T3") with the two changes of the
write-up's candidate (its section 4, every source there):

- a closure without a spring that loses energy: ``contact_k`` 0, ``q_closed`` 1 (T3's contact
  spring period-doubles where the lips begin to touch, which is where a tubist's pp and mf lie
  on F3-B flat 3; design: optimized, ``fable_tuba_settle.py``; trombonists' lips shut 6-10 % of
  the cycle, Boutin et al., JASA 137, 2015; players' lip Q 1-2.5, Newton 2009);
- a mass per area that stops falling with the note at ``MU_FLOOR_KG_M2`` (T3's law
  ``mu_hz`` / f_lip under it, where the lips' resonance is under 79 Hz, about C sharp 2; design:
  optimized on the three tubists' tone at their own sound power, regime_*.json).

``lips.Lip`` takes ``mu`` or ``mu_hz``, not the larger, and the lips' resonance moves inside a
line, so the mass is carried per sample by the Rust loop's opt-in embouchure input
(``horn_embouchure.simulate``, the horn's): the mass law per sample is
max(T3's ``mu_hz``, floor x f_lip), so the mass is max(T3's law, the floor) at every step. No
engine change (the user's choice of the two the write-up named was left open: this is the one
without an engine change). A held note so played is the write-up's per-note lip
(``lip_at``) to round-off (tests/brass/test_tuba_horn.py).

**The compensating valves** (``Tube.comp_loops_m``): the BE994 is a 3 + 1 compensating tuba
(Besson's catalogue, as in ``tuba.py``'s docstring). With the fourth valve down the air
returns through the first three, and each of those then adds its compensating loop. Here as on
the horn's F side (``horn.Geometry.f_loops_m``): three more valves in the same valve section
(``COMP_SPANS_M``, between the four valves' spans; positions provisional: model knowledge, the
valve section is a cylinder at the valve bore, so where a loop joins it moves nothing but the
loop's own place), pressed with valve k when valve 4 is down (``keys_down``). Their lengths
are cut on the input impedance as a maker cuts the slides (``scripts/brass/tuba_comp.py``).
Without them (``comp_loops_m`` None) the horn is ``tuba_bore.horn_of``'s, to the bit.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from tutti.brass import brass, horn_embouchure, lips, trumpet_lab, tuba
from tutti.brass import tuba_bore as tb
from tutti.brass import tuba_lab as lab
from tutti.brass.brass import Horn, Profile, Valve, hz

# --- the lip ------------------------------------------------------------------------------------

CUP_W_M = 33e-3  # the PT-50's cup (tuba.CUP_R_M x 2, published)
LIP_T3 = replace(
    trumpet_lab.LIP_WIDE,
    width_m=CUP_W_M,
    mu_hz=0.35 * trumpet_lab.LIP_WIDE.mu_hz,
    swing_ratio=0.8 * trumpet_lab.LIP_WIDE.swing_ratio,
)
MU_FLOOR_KG_M2 = 3.0
LIP = replace(LIP_T3, contact_k=0.0, q_closed=1.0)


def lip_at(f_lip_hz: float) -> lips.Lip:
    """The lip for a held note whose lips' resonance is ``f_lip_hz`` (the write-up's
    ``fable_tuba_lip.lip_for``): the mass as a value, max(T3's law, the floor)."""
    return replace(LIP, mu_hz=0.0, mu=max(MU_FLOOR_KG_M2, LIP.mu_hz / max(f_lip_hz, 1.0)))


def mass_track(lip_hz: np.ndarray, mass_x=1.0) -> np.ndarray:
    """The mass law per sample (kg/m^2 x Hz, ``Lip.mu_hz``'s unit) that gives the floor.

    ``mass_x``: the low register's lip by the note (TUBA_PLAN.md "T8"), a factor on the law and
    the floor together, one value or one per sample (1: the lip of T5, to the bit)."""
    law = np.maximum(LIP.mu_hz, MU_FLOOR_KG_M2 * np.maximum(np.asarray(lip_hz, float), 1.0))
    if np.isscalar(mass_x) and mass_x == 1.0:
        return law
    return law * np.asarray(mass_x, float)


# --- the tube -----------------------------------------------------------------------------------

COMP_SPANS_M = ((0.16, 0.19), (0.26, 0.29), (0.37, 0.40))  # in the valve section, re its start
FOURTH = 4  # the valve that routes the air back through the first three's compensating loops


@dataclass(frozen=True)
class Tube:
    """The refitted bore (``tuba_bore.Bore``), the four valves' loops, the three compensating
    loops (None: four plain valves) and the main slide's pull."""

    bore: tb.Bore
    loops_m: tuple[float, ...]
    comp_loops_m: tuple[float, ...] | None = None
    slide_m: float = 0.0

    @property
    def n_valves(self) -> int:
        return tuba.N_VALVES + (0 if self.comp_loops_m is None else len(COMP_SPANS_M))

    def horn(self) -> Horn:
        h = tb.horn_of(self.bore, self.loops_m, self.slide_m)
        if self.comp_loops_m is None:
            return h
        at = self.bore.valve_section_at_m + 2 * self.slide_m
        r = tuba.BORE_R_M
        comp = tuple(
            Valve(f"comp {k + 1}", at + a, at + c, Profile((0.0, length), (r, r)), r)
            for k, ((a, c), length) in enumerate(zip(COMP_SPANS_M, self.comp_loops_m, strict=True))
        )
        return Horn(h.main, h.valves + comp)


def keys_down(keys, tube: Tube) -> np.ndarray:
    """The valves down (0 / 1 per valve of the tube) for a fingering named by its keys (1-4):
    with valve 4 down each of 1-3 pressed adds its compensating loop."""
    v = np.zeros(tube.n_valves)
    for k in keys:
        v[k - 1] = 1.0
    if tube.comp_loops_m is not None and FOURTH in keys:
        for k in keys:
            if k < FOURTH:
                v[tuba.N_VALVES + k - 1] = 1.0
    return v


def keys_of(midi: int, fingers: dict | None = None) -> tuple[int, ...] | None:
    """A note's fingering (keys 1-4): ``fingers``' (concert MIDI -> keys), else ``tuba.CHART``'s."""
    if fingers and midi in fingers:
        return tuple(fingers[midi])
    entry = tuba.CHART.get(midi)
    return None if entry is None else tuple(entry[0])


# --- playing ------------------------------------------------------------------------------------


def controls(midi: int, ratio: float, mouth_pa: float, seconds: float, tube: Tube,
             keys=None) -> brass.Controls:  # fmt: skip
    """``tuba_lab.controls`` on this tube: one note tongued at 10 ms and held, the lips'
    (opening's) resonance ``ratio`` x the note, the breath ``mouth_pa``; ``keys`` the fingering
    (default the chart's)."""
    keys = keys_of(midi) if keys is None else tuple(keys)
    valves = keys_down(keys, tube)
    chart = brass.Chart(tube.n_valves, lambda _m: (valves, ratio * hz(midi)), "tuba horn")
    ev = [brass.Event(0.01, midi, True, 0.5), brass.Event(seconds + 1.0, midi, False)]
    with tuba.engine():
        ctl = brass.perform(chart, ev, seconds, ideal=True)
    ctl.mouth_pa = ctl.mouth_pa / max(float(ctl.mouth_pa.max()), 1e-9) * mouth_pa
    return ctl


def simulate(tube: Tube, ctl: brass.Controls, nl: float = 0.0, radiation=None,
             engine: str = "rust", horn: Horn | None = None, mass_x=1.0) -> dict:  # fmt: skip
    """A take on the tuba with its pistons (inside ``tuba.engine``), the lip ``LIP`` with its
    mass per sample (``mass_track``, ``mass_x`` the note's factor) through the embouchure
    input."""
    horn = horn or tube.horn()
    width = np.full(ctl.mouth_pa.size, LIP.width_m)
    with tuba.engine():
        return horn_embouchure.simulate(horn, ctl, LIP, width, mass_track(ctl.lip_hz, mass_x),
                                        nl=nl, radiation=radiation, engine=engine)  # fmt: skip


def held(midi: int, ratio: float, mouth_pa: float, tube: Tube, seconds: float = 2.0,
         nl: float = 0.0, radiation=None, keys=None, bands: bool = True,
         keep: bool = False, engine: str = "rust", mass_x: float = 1.0) -> dict:  # fmt: skip
    """One note held, read by ``tuba_lab.measure`` over its last half (``mass_x``: the lip's
    mass by the note, ``mass_track``)."""
    ctl = controls(midi, ratio, mouth_pa, seconds, tube, keys)
    out = simulate(tube, ctl, nl, radiation, engine, mass_x=mass_x)
    res = lab.measure(out, midi, 0.5 * seconds, bands=bands)
    res["mouth_pa"] = round(mouth_pa, 1)
    if keep:
        res["out"] = out
    return res


__all__ = ["COMP_SPANS_M", "CUP_W_M", "FOURTH", "LIP", "LIP_T3", "MU_FLOOR_KG_M2", "Tube",
           "controls", "held", "keys_down", "keys_of", "lip_at", "mass_track",
           "simulate"]  # fmt: skip
