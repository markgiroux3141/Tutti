"""One coupled violin per sample (docs/strings/VIOLIN_PLAN.md, "The engine").

The four strings (``fd``, one transverse polarization: the bow's, parallel to the top plate)
end on the bridge's top, whose horizontal motion they share; the bridge rocks on the body
(``body``: one linear system, diagonalized and stepped exactly per sample with the strings'
force held over the step). The string ends move with the bridge (implicit: the strings' end
springs T / h are solved with the bridge's step; explicit, the light bridge and the lightest
body modes went unstable).

Contacts, each through a spreading vector on its string (``fd.Grid.spread``), solved
implicitly inside the step:
- **the bow** at a distance from the bridge, its hair moving at the bow's speed and pressed
  with a normal force per string (the bow's angle shares it out); the friction force
  follows the rosin curve with stick, its root chosen with hysteresis (McIntyre, Schumacher
  & Woodhouse 1983: stay stuck while the static limit holds, keep to the slipping branch
  that continues the last sample's);
- **a finger**: a spring and a damper from the string to the fingerboard, both growing as
  the finger presses (a light touch damps, a pressed finger clamps), averaged over the step
  (energy-conserving for the spring).

**Torsion** (optional, ``torsion``: a grid per string, docs/strings/VIOLIN_PLAN.md "VN1"): the bow
grips the string's surface, which moves at u_t + r theta_t, so the friction force also twists
the string. Each string's twist is a second grid for its surface's displacement r theta (a
wave of the torsional speed, mass per length I / r^2, rigid at the bridge and the nut: the
bridge takes almost no torque, Woodhouse & Loach 1999 via Mores 2019), driven by the same
friction force at the bow, its free surface velocity added to the transverse one in the
friction solve (the impedance the bow sees is the two in parallel, Z0 ZT / (Z0 + ZT): Cremer;
Schoonderwaldt). A finger grips the surface as it grips the string (the same contact).

**The bow's contact** (optional, ``BowModel``, docs/strings/VIOLIN_PLAN.md "VN4"): instead of one
point with the rosin's friction curve,
- the hair ribbon as several contact points across its width (Pitteroff & Woodhouse 1998's
  finite-width bow: each point sticks and slips on its own, "differential slipping"), spaced at
  least two grid spacings apart so their spreading vectors don't overlap (within a step the
  explicit scheme couples nothing farther apart): as many as the width allows on each string,
  the normal force shared equally;
- each point's hair compliant along the bowing direction (a massless spring of the ribbon's
  stiffness shared by the points: the hair's contact moves at the bow's speed less the rate of
  its stretch, dv = v_string - v_bow + (F - F_prev) / (K k)); or, with ``hair_waves``
  (docs/strings/VIOLIN_PLAN.md "The hair's longitudinal modes"), the hair's two halves as lossy
  waveguides from the contact to the frog and to the tip (clamped ends: velocity waves reflect
  inverted, a one-pole low-pass per round trip, unity at DC, for the loss): the contact's hair
  moves at v_in - F / (2 Z), Z each half's wave impedance per point (``HairWaves``), so the
  friction drives the hair's quarter-wave modes; at low frequencies the two lines are the
  spring E A (1 / L1 + 1 / L2);
- **thermal friction** (``thermal``: tutti.strings.violin.thermal, Woodhouse 2003): each point's
  friction coefficient a function of its own contact temperature, heated by its friction
  power, Coulomb's within the step;
- per point, the rosin's fast fluctuation of the friction (``Controls.rosin``); with
  ``BowModel.rosin_slip_v_m_s`` > 0 its amplitude grows with the point's own sliding speed, as
  (|dv| / rosin_slip_v_m_s) ** rosin_slip_exp (capped at ``rosin_slip_cap``), and vanishes while
  the point sticks (docs/strings/VIOLIN_PLAN.md "The bow's noise": a rough contact's friction noise rises
  with the sliding speed, Ben Abdelounis et al., Wear 268, 2010; 0: the old fluctuation).

**A plucking finger** (optional, ``Pluck`` and ``Controls.pluck_*``, docs/strings/VIOLIN_PLAN.md
"Pizzicato"), after Chadefaux, Le Carrou & Fabre's harp plucking (JASA 131, 2012; 133, 2013):
the fingertip's pad a spring and a damper in parallel (their Kelvin-Voigt finger) from the
string, over the pad's width, to the fingertip's lateral position, solved implicitly as the
stopping finger is but toward the fingertip instead of the fingerboard (the sticking phase);
when the pad's force reaches the grip's limit (the skin's friction times the finger's push,
``pluck_release_n``) the string slips off the skin, the contact fading over ``slip_s`` (the
slipping phase), and the finger stays off the string until it is lifted (press 0) and touches
again. With ``Pluck.snap`` < 1 the string leaves the pad's edge part-way through the fade, the
grip still left falling at once (Chadefaux's force falls over the slip, then the release is a
step; docs/strings/CELLO_PLAN.md "The fingertip's snap").

**The second polarization** (optional, ``vertical``: the coupling c, docs/strings/VIOLIN_PLAN.md
"Pizzicato"): each string's motion normal to the top plate on a twin grid, its end on the
bridge's vertical motion, which is c times the body's coordinate (a vertical force drives the
body as c F: the vertical admittance c^2 times the measured horizontal one, the same modes;
provisional, fitted to the Iowa pizzicato's decays). The bow drives the horizontal polarization
only; a stopping finger holds both; a plucking finger pulls at ``Pluck.angle_rad`` from the
bowing plane (one isotropic pad: it lets go when its force's magnitude reaches the grip).

**The stick's modes** (optional, ``Stick``, docs/strings/VIOLIN_PLAN.md "The stick's modes"): the string
drives the bow. The friction force along the hair (summed over the strings) excites the bow's
modes above the bounce (resonators with no response at DC: the steady pull is the player's), and
their sum modulates every string's bow force one sample later, fn (1 + m). The friction is
periodic in Helmholtz motion, at f0 and above, past the modes; irregular slipping is broadband and
drives them at resonance.

**The bow's bounce** (optional, ``Bounce``, with ``vertical``; docs/fable/BASS_TONE_FABLE.md
"Round 5"): the bow's normal force is no longer the player's number but the hair's. The bow is
Askenfelt & Guettler's rigid stick turning about the frog (CASJ 3(6), 1998): at the contact a mass
J / r^2 on the hair's transverse spring T L / (r (L - r)), which presses each bowed string's
vertical polarization (one spreading vector of the ribbon's width) and pushes only. The player's
``bow_force_n`` is the force they hold on a string at rest: the bow's coordinate y is its
departure from the place that holds that force (the hair's own compression and the string's
static yield F x (x_f - x) / (T x_f) under it are the player's, fed forward), so

    N = max(0, F + K (y + y_s - u) + R (y' - u')),    M y'' + D y' = F - N,

u the string's vertical displacement at the bow. N presses the vertical polarization and is the
friction's normal force. On a string at rest N = F; the string's vertical vibration works against
the hair with the heavy stick as its anchor (N swings at the string's frequencies, and leaves the
string when the swing passes F), and the stick answers at the bounce mode, sqrt(K_series / M)
(12-15 Hz on a violin, Q ``Bounce.q``). One bow coordinate per string (a double stop's two
strings each carry the whole stick: provisional).

**The bow's inertia** (optional, ``Hand``; docs/fable/BASS_TONE_FABLE.md "Round 9"): the string
pushes back on the bow. Without it the bow moves at the plan's speed whatever the friction does
(a fair picture of a violin: ~0.3 N on a 60 g bow and an arm; on a bass's E string the friction is
5-10 N on a ~140 g bow). With it the bow is a mass M held to the plan by the hand's spring K and
damper R, the plan's own acceleration fed forward (off the string it follows the plan exactly):

    M v' = M v_plan' + K x + R (v_plan - v) - F,    x' = v_plan - v,

F the friction on the strings (summed), v the speed every contact sees, one sample later (as the
stick's modes). ``hand_speed`` gives v back from a run's ``bow_n``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import sparse
from scipy.sparse._sparsetools import csr_matvec as _csr_matvec

from tutti.strings.violin import fd
from tutti.strings.violin import thermal as th

FS_SIM = 96_000


@dataclass(frozen=True)
class Friction:
    """mu(dv) = mu_d + (mu_s - mu_d) v0 / (v0 + |dv|) while slipping, up to mu_s sticking."""

    mu_s: float
    mu_d: float
    v0_m_s: float


@dataclass(frozen=True)
class Finger:
    """A finger's contact: stiffness and damping when fully pressed, and how pressing
    reaches them (``press`` 0..1: the damping from the first touch, the stiffness once the
    string is pushed onto the board, past ``clamp_from``)."""

    k_n_m: float
    r_n_s_m: float
    width_m: float
    clamp_from: float = 0.5
    # the fingertip's pulp on the speaking string beside the clamp (docs/strings/VIOLIN_PLAN.md
    # "Pizzicato"): a damper only, ``pulp_offset_m`` toward the bridge from the stopping point
    # over ``pulp_width_m``, growing with the press as the damping does (0: none)
    pulp_r_n_s_m: float = 0.0
    pulp_offset_m: float = 0.004
    pulp_width_m: float = 0.006


@dataclass(frozen=True)
class Pluck:
    """A plucking fingertip: the pad's stiffness and damping, its contact's width along the
    string, and the slipping phase's length (the contact fading as the string slides off)."""

    k_n_m: float
    r_n_s_m: float
    width_m: float
    slip_s: float
    angle_rad: float = 0.0  # the pull's direction from the bowing plane (the second polarization)
    # the share of the slipping phase after which the string leaves the pad (the grip left then
    # falls at once); 1: the contact fades to nothing
    snap: float = 1.0


@dataclass(frozen=True)
class Strike:
    """A struck stick (col legno battuto, docs/strings/CELLO_PLAN.md "Col legno"): the stick's
    mass taking part at the contact, arriving at the string with its speed along the bowing
    direction (``Controls.strikes``) on a contact that only pushes (the wood's Hertz contact,
    linearized: ``k_n_m``, with ``r_n_s_m``), spread over ``width_m``; it leaves when it has
    turned away and the contact has opened."""

    mass_kg: float
    k_n_m: float
    r_n_s_m: float
    width_m: float


@dataclass(frozen=True, eq=False)
class StruckBow:
    """The bow striking with its stick (col legno battuto, ``struck_bow``): the bow's modes as a
    state space stepped exactly over a sample with the contact's force held (x+ = phi x + gam f,
    f along the strike toward the bow's own side, the contact point's travel c . x), a swing
    about the hand at unit speed at the contact (``x_unit``); a Hertz contact of the wood on each
    string (``hertz_k``, N / m^1.5, per string) with Hunt and Crossley's damping for a
    ``restitution``; the strike's direction ``angle_rad`` from the bowing plane (pi / 2 normal to
    the top: the vertical polarization, ``simulate(vertical=)``); the bow starting ``gap_s`` of its
    speed short of the string; its contact spread over ``width_m``."""

    phi: np.ndarray
    gam: np.ndarray
    c: np.ndarray
    x_unit: np.ndarray
    hertz_k: tuple[float, ...]
    restitution: float
    angle_rad: float
    gap_s: float
    width_m: float
    # the stick sliding while it is down (normal to the top only): across the string at
    # ``lateral_ratio`` x the strike's speed with the wood's ``friction`` on the horizontal
    # polarization; skewed ``skew_rad`` from square, so along the string too, over the winding's
    # turns (``ridge_pitch_m`` per string, round wires of ``ridge_wire_r_m``) under the stick's
    # ``stick_r_m``: the contact rides up and down their crowns (x ``ridge_depth``; 0 smooth)
    friction: Friction | None = None
    lateral_ratio: float = 0.0
    skew_rad: float = 0.0
    ridge_pitch_m: tuple[float, ...] = ()
    ridge_wire_r_m: tuple[float, ...] = ()
    stick_r_m: float = 0.0
    ridge_depth: float = 0.0
    # the hand holding the stick on the string after the strike (0: off, the stick bounces away):
    # ``hold_n`` pressing it toward the string at the contact for ``hold_s`` from the strike's
    # start, the string's vibration striking it again and again (a buzz the impacts' loss damps),
    # then let go
    hold_n: float = 0.0
    hold_s: float = 0.0


@dataclass(frozen=True)
class Board:
    """The fingerboard under the strings (snap pizzicato, docs/strings/VIOLIN_PLAN.md "Snap
    pizzicato"): a one-sided barrier on each string's vertical polarization (the twins,
    ``simulate(vertical=)``) from ``end_m`` (the board's end, from the bridge) to the nut, the
    string's height over it on the open string ``end_height_m`` at the board's end and
    ``nut_height_m`` at the nut, per string, straight between (the board's scoop left out). A
    stopped string lies on the board at its stop (the stopping finger nearest the bridge pressed
    past half), so its height there is 0 and the line to the bridge rises from it. The contact a
    spring and damper per unit length (``k_n_m2``, ``r_n_s_m2``) on each node it overlaps,
    pushing only, solved implicitly as the finger is."""

    end_m: float
    end_height_m: tuple[float, ...]
    nut_height_m: tuple[float, ...]
    k_n_m2: float
    r_n_s_m2: float


def board_heights(
    board: Board, s: int, x_m: np.ndarray, length_m: float, stop_m: float
) -> np.ndarray:
    """The string's rest line's height over the board at ``x_m`` (from the bridge; NaN off the
    board), the string stopped at ``stop_m`` (``length_m``: open)."""
    he, hn = board.end_height_m[s], board.nut_height_m[s]
    # the bridge's height over the board's plane, from the open string's line through the
    # board's end and the nut
    hb = (he - hn * board.end_m / length_m) / (1.0 - board.end_m / length_m)
    if stop_m >= length_m - 1e-9:  # open: the line from the bridge to the nut
        h = hb + (hn - hb) * x_m / length_m
    else:  # stopped: on the board at the stop, beyond it to the nut
        h = np.where(
            x_m <= stop_m,
            hb * (1.0 - x_m / stop_m),
            hn * (x_m - stop_m) / max(length_m - stop_m, 1e-9),
        )
    return np.where(x_m >= board.end_m, h, np.nan)


@dataclass(frozen=True)
class Pad:
    """The stopping finger as a body (docs/strings/FINGER_PLAN.md; ``simulate(pad=)``, with the
    vertical polarization): the fingertip a mass ``mass_kg`` under the player's force
    (``Controls.finger_force_n``, toward the board; the hand's own damping ``hand_r_n_s_m``),
    arriving at the string with a speed (``Controls.finger_v_m_s``, read at the landing: the tap).

    - **The pulp** between the fingertip and the string, normal to the board, pushing only: the
      elastic force of its compression c, N = (b / m)(exp(m c) - 1) (``pulp_b_n_m``,
      ``pulp_m_per_m``: Pawluk & Howe's fingerpad), its tangent stiffness k_n = m N + b, with a
      damping ``pulp_tau_s`` x k_n on the compression's rate.
    - **The board** under the finger (``board``: the strings' heights; the string's rest line is
      the open string's): a one-sided spring and damper (``board_k_n_m``, ``board_r_n_s_m``) on
      the string's displacement there, through the finger's own spreading vector (the stop glides
      between the nodes as the finger does).
    - **The grip** on the string's motion across the board (the bowed polarization): the pulp in
      shear, a spring ``shear_ratio`` x k_n with the pulp's damping (``pulp_tau_s`` x it), and,
      as the board takes the finger's force, the clamp: the string seated between the pulp and the
      board, the string's ``Finger`` (its fitted ``k_n_m`` and ``r_n_s_m``) reached when the board's
      force is ``seat_n``. The whole grip holds at most ``mu`` x the pulp's force (the skin's
      friction): past it the string slides under the finger (a light touch damps by friction).
      The skin and the clamp hold the string where it lay as they took it; those offsets from the
      string's rest line decay in ``return_s`` (0: they stay, and a string caught aside is let go
      at the lift, a pull-off).

    A finger whose force is NaN is not a fingertip but a clamp (the bass's C extension: its gate
    and keys): it stops the string as ``Finger`` does, on its press track, both polarizations.
    ``length_m``: per string, where the board's line ends (the nut; None: the grid's end. The
    bass's extended E string runs past its nut, the gate)."""

    mass_kg: float
    hand_r_n_s_m: float
    pulp_b_n_m: float
    pulp_m_per_m: float
    pulp_tau_s: float
    shear_ratio: float
    mu: float
    seat_n: float
    board: Board
    board_k_n_m: float
    board_r_n_s_m: float
    length_m: tuple | None = None
    return_s: float = 0.0


def open_height(board: Board, s: int, x_m, length_m: float):
    """The open string's height over the board's plane at ``x_m`` from the bridge (the line from
    the bridge through the board's end to the nut; also short of the board's end)."""
    he, hn = board.end_height_m[s], board.nut_height_m[s]
    hb = (he - hn * board.end_m / length_m) / (1.0 - board.end_m / length_m)
    return hb + (hn - hb) * x_m / length_m


def ridge_height(u_m: float, pitch_m: float, wire_r_m: float, stick_r_m: float) -> float:
    """The stick's height over a wound string's surface (<= 0, 0 on a crown) at u along the
    string: a cylinder of ``stick_r_m`` resting on round wires of ``wire_r_m`` every
    ``pitch_m``."""
    d = abs(u_m - pitch_m * round(u_m / pitch_m))
    rr = stick_r_m + wire_r_m
    return math.sqrt(max(rr * rr - d * d, 0.0)) - rr


@dataclass(frozen=True)
class Stick:
    """The bow's modes driven by the friction (the module's docstring): their frequencies, Q,
    and the gain at resonance, the bow force's relative change per newton of friction."""

    modes_hz: tuple[float, ...]
    q: float
    gain_per_n: float


@dataclass(frozen=True)
class Bounce:
    """The bow's vertical motion at the contact (the module's docstring): the stick's mass there
    (J / r^2, kg), the hair's transverse stiffness there (T L / (r (L - r)), N/m), the bounce
    mode's Q on a rigid string (the hand's damping of the stick: D = sqrt(K M) / Q; inf: none),
    and the hair's own loss against the string's vertical motion (N s/m)."""

    mass_kg: float
    k_n_m: float
    q: float = math.inf
    r_n_s_m: float = 0.0


@dataclass(frozen=True)
class Hand:
    """The bow's inertia along its stroke (the module's docstring): the mass the friction works
    against (the bow and what of the hand moves with it, kg), the hand's stiffness (N/m) and
    damping (N s/m) holding it to the planned motion."""

    mass_kg: float
    k_n_m: float
    r_n_s_m: float


def hand_speed(bow_v_m_s: np.ndarray, bow_n: np.ndarray, hand: Hand) -> np.ndarray:
    """The bow's own speed in a run with ``hand`` (``simulate``'s recursion on its ``bow_n``)."""
    k = 1.0 / FS_SIM
    f = np.asarray(bow_n).reshape(bow_v_m_s.size, -1).sum(axis=1)
    out = np.empty(bow_v_m_s.size)
    v, x = float(bow_v_m_s[0]), 0.0
    for i in range(out.size):
        out[i] = v
        vp = float(bow_v_m_s[i])
        x += k * (vp - v)
        ff = float(bow_v_m_s[i + 1]) - vp if i + 1 < out.size else 0.0
        v += ff + k * (hand.k_n_m * x + hand.r_n_s_m * (vp - v) - f[i]) / hand.mass_kg
    return out


@dataclass(frozen=True)
class HairWaves:
    """The hair's longitudinal waves (the module's docstring): the bundle's wave impedance
    E A / c (kg/s), each half's round trip in samples (frog side, tip side), the loss filter's
    pole (each round trip y = (1 - a) x + a y)."""

    z_kg_s: float
    delays: tuple[int, int]
    loss_a: float


@dataclass(frozen=True)
class BowModel:
    """The bow's contact (the module's docstring). ``hair_k_n_m``: the ribbon's longitudinal
    stiffness at the contact, inf for rigid hair; ``thermal``: the contact's heat kernel, None
    for the friction curve (``Friction``, which also calibrates the thermal law)."""

    width_m: float = 0.0
    max_points: int = 4
    hair_k_n_m: float = math.inf
    thermal: th.Kernel | None = None
    thermal_law: str = th.LAW
    rosin_slip_v_m_s: float = 0.0
    rosin_slip_exp: float = 0.75
    rosin_slip_cap: float = 10.0
    hair_waves: HairWaves | None = None
    # the contact's heat while the bow is off the string (a study, docs/strings/VIOLIN_PLAN.md "Spiccato's
    # landing, the friction"): 0 it keeps (frozen, the default), 1 it decays as in contact (the
    # kernel's own lags), inf it is gone (each landing on cold rosin); between, the lags' decay per
    # step raised to this power
    flight_cool: float = 0.0


@dataclass
class Body:
    """A linear system driven by the horizontal force F at the bridge's top:
    x' = A x + b F, the top's displacement w = cw . x, the sound p = cp . x + dp F (Pa at
    1 m; ``dp`` the force's direct part: modes driven at the bridge accelerate by F / m at
    once).

    ``bv`` / ``cv`` (optional): the body's own answer to a vertical force (normal to the top) at
    the bridge's top, x' = A x + b F + bv F_v, the top's vertical displacement cv . x (the
    bridge's vertical bounce in them: the force reaches the modes only through its spring, so the
    sound has no direct part in it). Without them a vertical polarization drives the body as
    ``simulate(vertical=c)``'s c times the horizontal (the same modes, c^2 the admittance)."""

    a: np.ndarray
    b: np.ndarray
    cw: np.ndarray
    cp: np.ndarray
    dp: float = 0.0
    bv: np.ndarray | None = None
    cv: np.ndarray | None = None


@dataclass
class Controls:
    """Per sample at FS_SIM. ``bow_force_n`` (n x strings); ``bow_x_m`` the bow's distance
    from the bridge; ``fingers``: per finger (string index (n, int; -1 off), its distance
    from the bridge (n), press 0..1 (n))."""

    bow_v_m_s: np.ndarray
    bow_force_n: np.ndarray
    bow_x_m: np.ndarray
    finger_string: np.ndarray  # (n, fingers) int
    finger_x_m: np.ndarray  # (n, fingers)
    finger_press: np.ndarray  # (n, fingers)
    noise: np.ndarray | None = None  # (n,) the bow force's relative fluctuation (hair, rosin)
    # (n, BowModel.max_points): each contact point's own fluctuation of its friction, relative
    rosin: np.ndarray | None = None
    # plucking fingers (n, P): string (int, -1 off), distance from the bridge, the fingertip's
    # lateral position (m, along the bowing direction), the pad's press 0..1 (0: off the
    # string; a touch from 0 re-arms the grip), the grip's limit (N; inf: a damping touch that
    # never lets go)
    pluck_string: np.ndarray | None = None
    pluck_x_m: np.ndarray | None = None
    pluck_y_m: np.ndarray | None = None
    pluck_press: np.ndarray | None = None
    pluck_release_n: np.ndarray | None = None
    # (n,) the share of the hair ribbon's points touching the string, 0..1 (None: all of them):
    # the hairs landing one by one (a tilted bow's fingerboard-side edge first: the points nearest
    # the fingerboard carry the force), docs/strings/VIOLIN_PLAN.md "Off-the-string strokes"
    bow_contact: np.ndarray | None = None
    # an open-loop study (None: off): (sample, string, factor) entries, each string's motion
    # (displacement and velocity, its torsion too) scaled by the factor before that sample's step
    # (spiccato's landing on a stronger or quieter old corner, docs/strings/VIOLIN_PLAN.md "Spiccato's
    # landing, the old corner")
    state_scale: list | None = None
    # struck sticks (col legno battuto, ``Strike``): (sample, string, distance from the bridge m,
    # the stick's speed m/s along the bowing direction at the string) entries
    strikes: list | None = None
    # (n, P) each plucking finger's pull direction from the bowing plane (rad; None: the
    # ``Pluck``'s ``angle_rad`` for all): a snap pizzicato pulls the string up off the board
    # (pi / 2)
    pluck_angle: np.ndarray | None = None
    # the stopping fingers as bodies (``Pad``, ``simulate(pad=)``): (n, fingers) the player's force
    # on each fingertip toward the board (N; a finger is on its string while its force is above
    # 0), and its speed toward the board as it reaches the string (m/s, read at the landing; None:
    # 0)
    finger_force_n: np.ndarray | None = None
    finger_v_m_s: np.ndarray | None = None


@dataclass
class _Contact:
    """A spreading vector cached for its position: nodes [i0, i1) of its string."""

    x: float = -1.0
    i0: int = 0
    i1: int = 0
    j: np.ndarray = field(default_factory=lambda: np.zeros(0))
    jj: float = 0.0  # h sum J^2


def _place(c: _Contact, g: fd.Grid, x_m: float, width_m: float, tol_m: float) -> _Contact:
    if abs(x_m - c.x) < tol_m:
        return c
    j = g.spread(x_m, width_m)
    nz = np.flatnonzero(j)
    i0, i1 = int(nz[0]), int(nz[-1]) + 1
    jj = float(np.sum(j[i0:i1] ** 2) * g.h)
    return _Contact(x_m, i0, i1, j[i0:i1].copy(), jj)


def _discretize(body: Body, k: float):
    """Diagonal exact (zero-order hold) step of the body: q+ = lam q + beta F,
    w = Re(cw' q), p = Re(cp' q)."""
    ev, vec = np.linalg.eig(body.a)
    inv = np.linalg.inv(vec)
    lam = np.exp(ev * k)
    beta = (lam - 1) / ev * (inv @ body.b)
    return lam, beta, body.cw @ vec, body.cp @ vec


def friction_force(
    dv_free: float, c: float, fn: float, fr: Friction, prev_dv: float, stuck: bool
) -> tuple[float, float, bool]:
    """The friction force F on the string, with the relative slip after it, where dv =
    dv_free + c F (c > 0). Returns (F, dv, stuck)."""
    if fn <= 0.0:
        return 0.0, dv_free, False
    f_stick = -dv_free / c
    can_stick = abs(f_stick) <= fr.mu_s * fn
    if stuck and can_stick:
        return f_stick, 0.0, True
    roots = {}
    a = c * fn
    for side in (1.0, -1.0):
        # side * dv > 0: dv = dv_free - side a (mu_d + dmu v0 / (v0 + side dv))
        # y = side dv: y^2 + (v0 - s) y - s v0 + a dmu v0 = 0, s = side dv_free - a mu_d
        s = side * dv_free - a * fr.mu_d
        bq = fr.v0_m_s - s
        cq = -s * fr.v0_m_s + a * (fr.mu_s - fr.mu_d) * fr.v0_m_s
        disc = bq * bq - 4 * cq
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        ys = [y for y in ((-bq + sq) / 2, (-bq - sq) / 2) if y > 0]
        if ys:
            roots[side] = ys
    if not stuck:
        side = 1.0 if prev_dv > 0 else -1.0
        if side in roots:
            y = min(roots[side], key=lambda y: abs(y - side * prev_dv))
            dv = side * y
            return (dv - dv_free) / c, dv, False
    if can_stick:
        return f_stick, 0.0, True
    # leaving stick (or the slipping branch ended): the far root, in the direction the
    # string is pulled
    side = 1.0 if dv_free > 0 else -1.0
    if side not in roots:
        side = -side
    if side not in roots:  # cannot happen with c > 0; stick at the limit
        f = -math.copysign(fr.mu_s * fn, dv_free)
        return f, dv_free + c * f, False
    dv = side * max(roots[side])
    return (dv - dv_free) / c, dv, False


def simulate(
    grids: list[fd.Grid],
    body: Body,
    friction: Friction,
    finger: Finger | tuple,
    bow_width_m: float,
    ctl: Controls,
    probes: tuple[int, ...] = (),
    torsion: list[fd.Grid] | None = None,
    bow_model: BowModel | None = None,
    pluck: Pluck | None = None,
    vertical: float | None = None,
    stick: Stick | None = None,
    engine: str = "python",
    strike: Strike | StruckBow | None = None,
    board: Board | None = None,
    bounce: Bounce | None = None,
    hand: Hand | None = None,
    pad: Pad | None = None,
    stretch: tuple | None = None,
) -> dict[str, np.ndarray]:
    """The sound (``radiated``, Pa at 1 m), the bridge's horizontal force (``bridge_n``), the
    bow's relative slip per string (``slip``, n x strings; with a ``bow_model`` its points'
    mean) and the bow's friction force (``bow_n``); with a thermal bow, each string's mean
    contact temperature above ambient (``temperature_k``); with plucking fingers, each one's
    force on the string (``pluck_n``, n x P) and the samples it let go at (``pluck_release``);
    with struck sticks (``strike``, ``Controls.strikes``) their force on the strings
    (``strike_n``, n); with a struck bow (``StruckBow``) also its contact point's travel
    (``strike_bow_m``, n, along the strike, re its start); with a fingerboard (``board``, the
    vertical polarization's barrier) its force on the strings (``board_n``, n); with a bouncing
    bow (``bounce``) the hair's normal force per string (``normal_n``, n x strings).
    ``stretch`` (docs/strings/FINGER_PLAN.md "The stretch"): per string (E A in N, the largest
    tension rise the grid holds in N): Kirchhoff-Carrier's tension, T = T0 + (E A / 2 L) x the
    integral of u_x^2 over the string's two polarizations, each sample from the string as it lies
    (capped at the grid's stability bound); returns ``tension_n`` (n x strings, the rise).
    ``pad``: the stopping fingers as bodies (``Pad``, with ``vertical``); returns ``finger_n``
    (n x fingers x 3: the pulp's force, the board's, the grip's force across).
    ``engine``: "python" (this loop, the reference) or "rust" (``engine_rust``, the same to
    rounding)."""
    if engine == "rust":
        from tutti.strings.violin import engine_rust

        return engine_rust.simulate(
            grids, body, friction, finger, bow_width_m, ctl, probes, torsion, bow_model, pluck,
            vertical, stick, bounce, hand, strike, board, pad, stretch,
        )  # fmt: skip
    if engine != "python":
        raise ValueError(f"engine {engine!r}: 'python' or 'rust'")
    if bounce is not None and vertical is None:
        raise ValueError("the bow's bounce needs the vertical polarization")
    k = 1.0 / FS_SIM
    n = ctl.bow_v_m_s.size
    nh = len(grids)  # the strings (their horizontal polarization)
    vert = vertical is not None
    if vert:
        grids = list(grids) + list(grids)  # the twins: the vertical polarization
    ns = len(grids)
    sizes = [g.n - 1 for g in grids]
    zoff = np.concatenate([[0], np.cumsum([s + 1 for s in sizes])])  # z blocks: [w, u...]
    # the operators onto z's layout (the bridge rows empty: the bridge sets them)
    zi = np.concatenate([np.arange(zoff[s] + 1, zoff[s + 1]) for s in range(ns)])
    sel = sparse.csr_matrix((np.ones(zi.size), (zi, np.arange(zi.size))), shape=(zoff[-1], zi.size))
    a1 = (sel @ sparse.block_diag([g.a1 for g in grids])).tocsr()
    a0 = (sel @ sparse.block_diag([g.a0 for g in grids])).tocsr()
    a1.sort_indices()
    a0.sort_indices()
    nz = zoff[-1]
    zw = zoff[:-1]  # the bridge entries in z
    z1 = zoff[:-1] + 1  # each string's node 1
    z, zp, zn = np.zeros(nz), np.zeros(nz), np.zeros(nz)
    lam, beta, cw, cp = _discretize(body, k)
    vmodes = vertical is not None and body.bv is not None
    if vmodes:  # the body's own vertical drive (``Body.bv``): c unused
        ev_, vec_ = np.linalg.eig(body.a)
        beta_v = (lam - 1) / ev_ * np.linalg.solve(vec_, body.bv)
        cwv = body.cv @ vec_
        # the bridge's two displacements per the two forces held over a step
        y_hh, y_hv = float(np.real(cw @ beta)), float(np.real(cw @ beta_v))
        y_vh, y_vv = float(np.real(cwv @ beta)), float(np.real(cwv @ beta_v))
    # one stop per string (``finger`` a Finger for all, or a sequence of four)
    fingers = list(finger) if isinstance(finger, (list, tuple)) else [finger] * nh
    dp = body.dp
    q = np.zeros(lam.size, dtype=complex)
    tmp = np.zeros(lam.size, dtype=complex)
    bow = [_Contact() for _ in range(nh)]
    nf = ctl.finger_x_m.shape[1]
    fing = [_Contact() for _ in range(nf)]
    pulp = [_Contact() for _ in range(nf)]
    fing_string = [-1] * nf
    stuck = [True] * nh
    prev_dv = [0.0] * nh
    out_p = np.zeros(n)
    out_f = np.zeros(n)
    out_slip = np.zeros((n, nh))
    out_bow = np.zeros((n, nh))
    st_on = stick is not None and stick.gain_per_n != 0.0
    if st_on:
        from scipy import signal as _sg

        st_ba = [_sg.iirpeak(f, stick.q, fs=FS_SIM) for f in stick.modes_hz]
        st_x = [[0.0, 0.0, 0.0, 0.0] for _ in st_ba]  # x1, x2, y1, y2 per mode
        st_m = 0.0
        out_stick = np.zeros(n)
    bnc = bounce is not None
    if bnc:
        bn_m, bn_k, bn_r = bounce.mass_kg, bounce.k_n_m, bounce.r_n_s_m
        # the hand's damper, half a step's worth (the stick's leapfrog, its damping centred)
        bn_a = 0.0 if math.isinf(bounce.q) else k * math.sqrt(bn_k * bn_m) / bounce.q / (2 * bn_m)
        bn_w = bow_width_m if bow_model is None else bow_model.width_m
        bn_c = [_Contact() for _ in range(nh)]
        bn_on = [False] * nh
        bn_y = [0.0] * nh  # the stick at the contact, re the place that holds the player's force
        bn_v = [0.0] * nh  # its speed, half a step behind
        out_nrm = np.zeros((n, nh))
    hd_on = hand is not None
    hd_v = float(ctl.bow_v_m_s[0]) if n else 0.0  # the bow's own speed, the plan's lead on it
    hd_x = 0.0
    out_probe = np.zeros((n, len(probes)))
    t_h = np.array([g.tension_n / g.h for g in grids])
    k_end = float(t_h.sum())
    if vert:
        cvec = np.array([1.0] * nh + [float(vertical)] * nh)
        ct_h = cvec * t_h
        k_end_c = float(np.sum(cvec * ct_h))
    y0 = float(np.real(cw @ beta))  # the bridge's displacement per force held over a step
    noise = ctl.noise
    contact = ctl.bow_contact
    bow_v, bow_f, bow_x = ctl.bow_v_m_s, ctl.bow_force_n, ctl.bow_x_m
    f_s, f_x, f_p = ctl.finger_string, ctl.finger_x_m, ctl.finger_press
    mv1 = (nz, nz, a1.indptr, a1.indices, a1.data)
    mv0 = (nz, nz, a0.indptr, a0.indices, a0.data)
    bk = [g.b for g in grids]
    hk = [g.h for g in grids]
    k2 = 2 * k
    # torsion: the surfaces' grids, rigid at both ends (their bridge entries stay 0)
    tor = torsion is not None
    if tor:
        toff = np.concatenate([[0], np.cumsum([g.n for g in torsion])])
        ti = np.concatenate([np.arange(toff[s] + 1, toff[s + 1]) for s in range(ns)])
        tsel = sparse.csr_matrix(
            (np.ones(ti.size), (ti, np.arange(ti.size))), shape=(toff[-1], ti.size)
        )
        ta1 = (tsel @ sparse.block_diag([g.a1 for g in torsion])).tocsr()
        ta0 = (tsel @ sparse.block_diag([g.a0 for g in torsion])).tocsr()
        ta1.sort_indices()
        ta0.sort_indices()
        nt = toff[-1]
        tv1 = (nt, nt, ta1.indptr, ta1.indices, ta1.data)
        tv0 = (nt, nt, ta0.indptr, ta0.indices, ta0.data)
        y_t, yp_t, yn_t = np.zeros(nt), np.zeros(nt), np.zeros(nt)
        tbk = [g.b for g in torsion]
        thk = [g.h for g in torsion]
        tbow = [_Contact() for _ in range(ns)]
        tfing = [_Contact() for _ in range(nf)]
    bm = bow_model
    if bm is not None:
        pts = [_Points() for _ in range(nh)]
        rosin = ctl.rosin
        out_temp = np.zeros((n, nh))
        hw = bm.hair_waves
        if hw is not None:
            out_hair = np.zeros((n, nh))
            hw_a, hw_b = hw.loss_a, 1.0 - hw.loss_a
        if bm.thermal is not None:
            th_e, th_w = bm.thermal.step(k)
            npl = th_e.size
            k_per = bm.thermal.k_per_m_s or th.kelvin_per_m_s()
            mu_t = th.law(bm.thermal_law, friction.mu_s, friction.mu_d, friction.v0_m_s)
    plucking = ctl.pluck_string is not None
    if plucking:
        if pluck is None:
            raise ValueError("plucking controls need a Pluck")
        npk = ctl.pluck_string.shape[1]
        pk = [_Contact() for _ in range(npk)]
        pk_string = [-1] * npk
        pk_state = [0] * npk  # 0 off, 1 gripping, 2 slipping, 3 let go (until lifted)
        pk_slip = [0] * npk  # samples into the slipping phase
        slip_n = max(int(round(pluck.slip_s * FS_SIM)), 1)
        snap_n = max(int(round(pluck.snap * slip_n)), 1)
        pk_y = np.zeros(npk)
        out_pk = np.zeros((n, npk))
        cos_a, sin_a = math.cos(pluck.angle_rad), math.sin(pluck.angle_rad)
        pols = ((0, cos_a), (nh, sin_a)) if vert else ((0, 1.0),)
        p_ang = ctl.pluck_angle
        if p_ang is not None and not vert and np.any(p_ang != 0.0):
            raise ValueError("a pluck off the bowing plane needs the vertical polarization")
        releases: list[tuple[int, int]] = []
        p_s, p_x, p_y = ctl.pluck_string, ctl.pluck_x_m, ctl.pluck_y_m
        p_p, p_r = ctl.pluck_press, ctl.pluck_release_n
    striking = bool(ctl.strikes)
    if striking and strike is None:
        raise ValueError("struck sticks need a Strike")
    st_start: dict[int, list[tuple[int, float, float]]] = {}
    for i_, s_, x_, v_ in ctl.strikes or ():
        st_start.setdefault(int(i_), []).append((int(s_), float(x_), float(v_)))
    # [string, contact, the stick's y (m), its speed, touched, start, direction]
    st_active: list[list] = []
    out_st = np.zeros(n)
    sbow = isinstance(strike, StruckBow)
    if sbow:
        sb_ca, sb_sa = math.cos(strike.angle_rad), math.sin(strike.angle_rad)
        if abs(sb_sa) > 1e-12 and not vert:
            raise ValueError("a struck bow off the bowing plane needs the vertical polarization")
        sb_pols = ((0, sb_ca), (nh, sb_sa)) if vert else ((0, 1.0),)
        sb_cg = float(strike.c @ strike.gam)  # the bow's travel per newton over a step
        out_sb = np.zeros(n)
        sb_slide = strike.friction is not None and abs(sb_sa) > 0.999
        sb_ridges = strike.ridge_depth > 0.0 and abs(strike.skew_rad) > 0.0
    brd = board is not None
    if brd:
        if not vert:
            raise ValueError("the fingerboard needs the vertical polarization")
        brd_x = [grids[s].x() for s in range(nh)]
        brd_len = [grids[s].length_m for s in range(nh)]
        brd_key = [None] * nh
        brd_idx: list[np.ndarray] = [np.zeros(0, int)] * nh
        brd_h: list[np.ndarray] = [np.zeros(0)] * nh
        brd_ok: list[np.ndarray] = [np.zeros(0, int)] * nh
        out_brd = np.zeros(n)
    scales: dict[int, list[tuple[int, float]]] = {}
    for i_, s_, f_ in ctl.state_scale or ():
        scales.setdefault(int(i_), []).append((int(s_), float(f_)))
        if vert:
            scales[int(i_)].append((int(s_) + nh, float(f_)))
    strch = stretch is not None
    if strch:
        t_h0 = t_h.copy()
        st_ea = [float(e_) for e_, _ in stretch]
        st_cap = [float(c_) for _, c_ in stretch]
        st_len = [grids[s].length_m for s in range(nh)]
        out_tension = np.zeros((n, nh))
    padm = pad is not None
    if padm:
        if not vert:
            raise ValueError("the pad needs the vertical polarization")
        if tor:
            raise ValueError("the pad with torsion isn't built")
        if ctl.finger_force_n is None:
            raise ValueError("the pad needs Controls.finger_force_n")
        pd_f, pd_vl = ctl.finger_force_n, ctl.finger_v_m_s
        pd_q = [0.0] * nf  # the pulp's free surface, its depth under the string's rest line (m)
        pd_v = [0.0] * nf  # its speed toward the board, half a step behind
        pd_as = [0.0] * nf  # where the skin holds the string across the board
        pd_ac = [0.0] * nf  # where the clamp holds it
        pd_b, pd_m, pd_tau = pad.pulp_b_n_m, pad.pulp_m_per_m, pad.pulp_tau_s
        pd_kb, pd_rb = pad.board_k_n_m, pad.board_r_n_s_m
        pd_a = k * pad.hand_r_n_s_m / (2 * pad.mass_kg)
        # (a step's share of the holds' offsets kept: no exp, the same bits in Rust)
        pd_ret = 1.0 / (1.0 + k / pad.return_s) if pad.return_s > 0.0 else 1.0
        pd_fp: list[list[tuple[int, int]]] = [[] for _ in range(nh)]  # footprints per string
        pd_len = [g_.length_m for g_ in grids[:nh]] if pad.length_m is None else pad.length_m
        out_pad = np.zeros((n, nf, 3))
    for i in range(n):
        for s_, f_ in scales.get(i, ()):
            zs_ = slice(zoff[s_] + 1, zoff[s_ + 1])
            z[zs_] *= f_
            zp[zs_] *= f_
            if tor:
                ts_ = slice(toff[s_] + 1, toff[s_ + 1])
                y_t[ts_] *= f_
                yp_t[ts_] *= f_
        zn.fill(0.0)
        _csr_matvec(*mv1, z, zn)
        _csr_matvec(*mv0, zp, zn)  # every interior node, free of the contacts
        if strch:
            # the tension's rise from the string as it lies (both polarizations): its part of
            # the step, b dT Dxx u, and of the pull on the bridge
            for s in range(nh):
                pols_ = (s, s + nh) if vert else (s,)
                e_ = 0.0
                for sp in pols_:
                    u_ = z[zoff[sp] : zoff[sp + 1]]
                    du_ = u_[1:] - u_[:-1]
                    e_ += float(du_ @ du_) + float(u_[-1]) ** 2
                dt_ = min(st_ea[s] / (2.0 * st_len[s] * hk[s]) * e_, st_cap[s])
                out_tension[i, s] = dt_
                cf_ = bk[s] * dt_ / (hk[s] * hk[s])
                for sp in pols_:
                    a_, b_ = zoff[sp], zoff[sp + 1]
                    u_ = z[a_:b_]
                    zn[a_ + 1 : b_ - 1] += cf_ * (u_[:-2] - 2.0 * u_[1:-1] + u_[2:])
                    zn[b_ - 1] += cf_ * (u_[-2] - 2.0 * u_[-1])
                    t_h[sp] = t_h0[sp] + dt_ / hk[sp]
            k_end = float(t_h.sum())
            if vert:
                ct_h = cvec * t_h
                k_end_c = float(np.sum(cvec * ct_h))
        if tor:
            yn_t.fill(0.0)
            _csr_matvec(*tv1, y_t, yn_t)
            _csr_matvec(*tv0, yp_t, yn_t)
        # the bow on each string it touches
        vb = hd_v if hd_on else bow_v[i]
        for s in range(nh):
            fn = bow_f[i, s]
            if bnc and fn <= 0.0:
                bn_on[s] = False
            elif bnc:  # the hair's force on the vertical polarization: the normal force
                g = grids[s]
                cb = bn_c[s] = _place(bn_c[s], g, bow_x[i], bn_w, 0.05 * hk[s])
                zv = slice(zoff[s + nh] + 1 + cb.i0, zoff[s + nh] + 1 + cb.i1)
                phi_free = hk[s] * float(cb.j @ zn[zv])
                phi_m = hk[s] * float(cb.j @ zp[zv])
                # the string's static yield under the player's force (the stop: the pressed
                # finger nearest the bridge)
                xf = g.length_m
                for m in range(nf):
                    if int(f_s[i, m]) == s and f_p[i, m] > 0.5 and f_x[i, m] < xf:
                        xf = float(f_x[i, m])
                xb = bow_x[i]
                y_s = fn * xb * (xf - xb) / (g.tension_n * xf) if xb < xf else 0.0
                if not bn_on[s]:  # landing: the hair on the string as it lies
                    bn_y[s] = hk[s] * float(cb.j @ z[zv]) - y_s
                    bn_v[s] = 0.0
                    bn_on[s] = True
                gg = bk[s] * cb.jj
                # N = F + K (y + y_s - (phi+ + phi-) / 2) + R (y' - (phi+ - phi-) / (2 k)), phi+ =
                # phi_free + gg N
                num = phi_free + gg * (
                    fn + bn_k * (bn_y[s] + y_s - phi_m / 2) + bn_r * (bn_v[s] + phi_m / k2)
                )
                phi_n = num / (1 + gg * bn_k / 2 + gg * bn_r / k2)
                nrm = (phi_n - phi_free) / gg if gg > 0 else fn
                if nrm > 0.0:
                    zn[zv] += ((phi_n - phi_free) / cb.jj) * cb.j
                else:  # the hair off the string
                    nrm = 0.0
                bn_v[s] = ((1 - bn_a) * bn_v[s] + k * (fn - nrm) / bn_m) / (1 + bn_a)
                bn_y[s] += k * bn_v[s]
                out_nrm[i, s] = nrm
                fn = nrm
            if fn <= 0.0:
                stuck[s], prev_dv[s] = False, 0.0
                if bm is not None:
                    pts[s].lift()
                    if bm.thermal is not None and bm.flight_cool > 0.0:
                        for xs in pts[s].temp:
                            if math.isinf(bm.flight_cool):
                                xs.fill(0.0)
                            else:
                                xs *= th_e if bm.flight_cool == 1.0 else th_e**bm.flight_cool
                    if hw is not None:
                        pts[s].hair_reset()
                continue
            if noise is not None:
                fn *= 1.0 + noise[i]
            if st_on:
                fn *= max(1.0 + st_m, 0.0)
            if bm is not None:
                ps = pts[s]
                g = grids[s]
                if abs(bow_x[i] - ps.x) >= 0.05 * hk[s]:
                    npt = (
                        1
                        if bm.width_m <= 0
                        else min(bm.max_points, int(bm.width_m / (2 * hk[s])) + 1)
                    )
                    ps.place(
                        npt,
                        bow_x[i],
                        bm.width_m,
                        g,
                        torsion[s] if tor else None,
                        0 if bm.thermal is None else npl,
                        None if hw is None else hw.delays,
                    )
                npt = ps.n
                m0 = 0  # the first point touching (the ribbon's fingerboard side touches first)
                if contact is not None and contact[i] < 1.0:
                    m0 = npt - max(1, min(npt, int(round(contact[i] * npt))))
                    for m_ in range(m0):  # the hairs not yet down
                        ps.stuck[m_], ps.prev_dv[m_], ps.f_prev[m_] = False, 0.0, 0.0
                n_on = npt - m0
                fp = fn / n_on
                if hw is not None:  # the two halves' lines in parallel at the contact
                    c_hair = n_on / (2.0 * hw.z_kg_s)
                elif math.isfinite(bm.hair_k_n_m):
                    c_hair = n_on / (bm.hair_k_n_m * k)
                else:
                    c_hair = 0.0
                dv_sum = 0.0
                vh_sum = 0.0
                f_sum = 0.0
                t_sum = 0.0
                for m_ in range(m0, npt):
                    c_ = ps.c[m_]
                    zs = slice(zoff[s] + 1 + c_.i0, zoff[s] + 1 + c_.i1)
                    v_free = hk[s] * float(c_.j @ (zn[zs] - zp[zs])) / k2
                    comp = bk[s] * c_.jj / k2 + c_hair
                    if tor:
                        ct = ps.ct[m_]
                        ts = slice(toff[s] + 1 + ct.i0, toff[s] + 1 + ct.i1)
                        v_free += thk[s] * float(ct.j @ (yn_t[ts] - yp_t[ts])) / k2
                        comp += tbk[s] * ct.jj / k2
                    if hw is not None:  # the waves coming back from the frog and the tip
                        hb = ps.hbuf[m_]
                        ps.hlp[m_, 0] = hw_b * -hb[0][ps.hpos[0]] + hw_a * ps.hlp[m_, 0]
                        ps.hlp[m_, 1] = hw_b * -hb[1][ps.hpos[1]] + hw_a * ps.hlp[m_, 1]
                        v_in = ps.hlp[m_, 0] + ps.hlp[m_, 1]
                        dvf = v_free - vb - v_in
                    else:
                        dvf = v_free - vb - c_hair * ps.f_prev[m_]
                    if rosin is None:
                        jitter = 1.0
                    elif bm.rosin_slip_v_m_s > 0.0:
                        g_ = min(
                            (abs(ps.prev_dv[m_]) / bm.rosin_slip_v_m_s) ** bm.rosin_slip_exp,
                            bm.rosin_slip_cap,
                        )
                        jitter = max(1.0 + rosin[i, m_] * g_, 0.05)
                    else:
                        jitter = 1.0 + rosin[i, m_]
                    if bm.thermal is None:
                        f, dv, st = friction_force(
                            dvf, comp, fp * jitter, friction, ps.prev_dv[m_], ps.stuck[m_]
                        )
                        ps.stuck[m_], ps.prev_dv[m_] = st, dv
                    else:
                        xs = ps.temp[m_]
                        temp = float(xs.sum())
                        mu = mu_t(temp) * jitter
                        f, dv, st = th.coulomb(dvf, comp, fp, mu)
                        ps.prev_dv[m_] = dv  # (read only by the slip-scaled rosin)
                        u = 0.0 if st else mu * abs(dv) * k_per
                        np.multiply(xs, th_e, out=xs)
                        if u:
                            xs += th_w * u
                        t_sum += temp
                    ps.f_prev[m_] = f
                    if hw is not None:  # the hair at the contact, and the waves it sends out
                        v_h = v_in - c_hair * f
                        hb[0][ps.hpos[0]] = v_h - ps.hlp[m_, 0]
                        hb[1][ps.hpos[1]] = v_h - ps.hlp[m_, 1]
                        vh_sum += v_h
                    zn[zs] += (bk[s] * f) * c_.j
                    if tor:
                        yn_t[ts] += (tbk[s] * f) * ct.j
                    dv_sum += dv
                    f_sum += f
                out_slip[i, s] = dv_sum / n_on
                out_bow[i, s] = f_sum
                if hw is not None:
                    out_hair[i, s] = vh_sum / n_on
                    ps.hpos[0] = (ps.hpos[0] + 1) % hw.delays[0]
                    ps.hpos[1] = (ps.hpos[1] + 1) % hw.delays[1]
                if bm.thermal is not None:
                    out_temp[i, s] = t_sum / n_on
                continue
            g = grids[s]
            c_ = bow[s] = _place(bow[s], g, bow_x[i], bow_width_m, 0.05 * hk[s])
            zs = slice(zoff[s] + 1 + c_.i0, zoff[s] + 1 + c_.i1)
            v_free = hk[s] * float(c_.j @ (zn[zs] - zp[zs])) / k2
            comp = bk[s] * c_.jj / k2
            if tor:
                ct = tbow[s] = _place(tbow[s], torsion[s], bow_x[i], bow_width_m, 0.05 * thk[s])
                ts = slice(toff[s] + 1 + ct.i0, toff[s] + 1 + ct.i1)
                v_free += thk[s] * float(ct.j @ (yn_t[ts] - yp_t[ts])) / k2
                comp += tbk[s] * ct.jj / k2
            f, dv, st = friction_force(v_free - vb, comp, fn, friction, prev_dv[s], stuck[s])
            stuck[s], prev_dv[s] = st, dv
            zn[zs] += (bk[s] * f) * c_.j
            if tor:
                yn_t[ts] += (tbk[s] * f) * ct.j
            out_slip[i, s] = dv
            out_bow[i, s] = f
        if st_on:  # the friction drives the stick: next sample's force
            f_tot = float(out_bow[i].sum())
            st_m = 0.0
            for (b_, a_), xs in zip(st_ba, st_x, strict=True):
                y_ = b_[0] * f_tot + b_[1] * xs[0] + b_[2] * xs[1] - a_[1] * xs[2] - a_[2] * xs[3]
                xs[1], xs[0], xs[3], xs[2] = xs[0], f_tot, xs[2], y_
                st_m += y_
            st_m *= stick.gain_per_n
            out_stick[i] = st_m
        if hd_on:  # the friction pushes back on the bow: the next sample's speed
            f_tot = float(out_bow[i].sum())
            vp = bow_v[i]
            hd_x += k * (vp - hd_v)
            ff = bow_v[i + 1] - vp if i + 1 < n else 0.0
            hd_v += ff + k * (hand.k_n_m * hd_x + hand.r_n_s_m * (vp - hd_v) - f_tot) / hand.mass_kg
        # the fingers
        if padm:
            for fp_ in pd_fp:
                fp_.clear()
        for m in range(nf):
            s = int(f_s[i, m])
            # the finger as a body: the pulp and the board, then the grip (a NaN force: a
            # clamp, the press branch below)
            if padm and not math.isnan(pd_f[i, m]):
                fo = float(pd_f[i, m])
                if s < 0 or fo <= 0.0:
                    fing_string[m] = -1
                    continue
                g = grids[s]
                fg = fingers[s]
                landing = fing_string[m] != s
                if landing:
                    fing[m] = _Contact()
                    fing_string[m] = s
                c_ = fing[m] = _place(fing[m], g, f_x[i, m], fg.width_m, 0.002 * hk[s])
                zv = slice(zoff[s + nh] + 1 + c_.i0, zoff[s + nh] + 1 + c_.i1)
                zs = slice(zoff[s] + 1 + c_.i0, zoff[s] + 1 + c_.i1)
                pd_fp[s].append((c_.i0, c_.i1))
                if landing:  # the pulp on the string as it lies, arriving at its speed
                    pd_q[m] = -hk[s] * float(c_.j @ z[zv])
                    pd_v[m] = 0.0 if pd_vl is None else float(pd_vl[i, m])
                    pd_as[m] = pd_ac[m] = hk[s] * float(c_.j @ z[zs])
                gg = bk[s] * c_.jj
                s_free = -hk[s] * float(c_.j @ zn[zv])
                s_m = -hk[s] * float(c_.j @ zp[zv])
                hgt = float(open_height(pad.board, s, f_x[i, m], pd_len[s]))
                s_n, n_p, n_b = _pad_normal(
                    s_free, s_m, gg, pd_q[m], pd_v[m], hgt, pd_b, pd_m, pd_tau, pd_kb, pd_rb, k2
                )
                zn[zv] += ((s_free - s_n) / c_.jj) * c_.j
                vq = ((1 - pd_a) * pd_v[m] + k * (fo - n_p) / pad.mass_kg) / (1 + pd_a)
                pd_v[m] = vq
                pd_q[m] += k * vq
                phi_free = hk[s] * float(c_.j @ zn[zs])
                phi_m = hk[s] * float(c_.j @ zp[zs])
                f_h = 0.0
                if n_p > 0.0:
                    ks = pad.shear_ratio * (pd_m * n_p + pd_b)
                    rs = pd_tau * ks
                    gs = _smooth(n_b / pad.seat_n)
                    kc = max(fg.k_n_m - ks, 0.0) * gs
                    rc = max(fg.r_n_s_m - rs, 0.0) * gs
                    kt, rt = ks + kc, rs + rc
                    a_s, a_c = pd_as[m], pd_ac[m]
                    # F = -ks (phi - a_s) - kc (phi - a_c) - rt phi', phi+ = phi_free + gg F
                    num = phi_free + gg * (-kt * phi_m / 2 + ks * a_s + kc * a_c + rt * phi_m / k2)
                    phi_n = num / (1 + gg * kt / 2 + gg * rt / k2)
                    f_h = (phi_n - phi_free) / gg
                    lim = pad.mu * n_p
                    if abs(f_h) > lim:  # the string slides under the skin: the holds move with it
                        f_h = math.copysign(lim, f_h)
                        phi_n = phi_free + gg * f_h
                        avg = 0.5 * (phi_n + phi_m)
                        f_lin = -ks * (avg - a_s) - kc * (avg - a_c) - rt * (phi_n - phi_m) / k2
                        d_ = (f_h - f_lin) / kt
                        pd_as[m] = a_s + d_
                        pd_ac[m] = a_c + d_
                    zn[zs] += ((phi_n - phi_free) / c_.jj) * c_.j
                    if gs <= 0.0:  # not on the board yet: the clamp will take the string as it lies
                        pd_ac[m] = 0.5 * (phi_n + phi_m)
                else:
                    pd_as[m] = pd_ac[m] = 0.5 * (phi_free + phi_m)
                pd_as[m] *= pd_ret
                pd_ac[m] *= pd_ret
                out_pad[i, m, 0] = n_p
                out_pad[i, m, 1] = n_b
                out_pad[i, m, 2] = f_h
                continue
            p = f_p[i, m]
            if s < 0 or p <= 0.0:
                fing_string[m] = -1
                continue
            g = grids[s]
            fg = fingers[s]
            if fing_string[m] != s:
                fing[m] = _Contact()
                pulp[m] = _Contact()
                if tor:
                    tfing[m] = _Contact()
                fing_string[m] = s
            c_ = fing[m] = _place(fing[m], g, f_x[i, m], fg.width_m, 0.002 * hk[s])
            r = fg.r_n_s_m * _smooth(p / fg.clamp_from)
            kk = fg.k_n_m * _smooth((p - fg.clamp_from) / (1 - fg.clamp_from))
            gg = bk[s] * c_.jj
            for sp in (s, s + nh) if vert else (s,):
                zs = slice(zoff[sp] + 1 + c_.i0, zoff[sp] + 1 + c_.i1)
                phi_free = hk[s] * float(c_.j @ zn[zs])
                phi_m = hk[s] * float(c_.j @ zp[zs])
                # phi+ = phi_free + gg F, F = -kk (phi+ + phi-) / 2 - r (phi+ - phi-) / (2 k)
                num = phi_free - gg * kk * phi_m / 2 + gg * r * phi_m / k2
                phi_n = num / (1 + gg * kk / 2 + gg * r / k2)
                zn[zs] += ((phi_n - phi_free) / c_.jj) * c_.j
            if fg.pulp_r_n_s_m > 0.0:
                x_p = f_x[i, m] - fg.pulp_offset_m
                cp_ = pulp[m] = _place(pulp[m], g, x_p, fg.pulp_width_m, 0.002 * hk[s])
                rp = fg.pulp_r_n_s_m * _smooth(p / fg.clamp_from)
                ggp = bk[s] * cp_.jj
                for sp in (s, s + nh) if vert else (s,):
                    zs = slice(zoff[sp] + 1 + cp_.i0, zoff[sp] + 1 + cp_.i1)
                    phi_free = hk[s] * float(cp_.j @ zn[zs])
                    phi_m = hk[s] * float(cp_.j @ zp[zs])
                    phi_n = (phi_free + ggp * rp * phi_m / k2) / (1 + ggp * rp / k2)
                    zn[zs] += ((phi_n - phi_free) / cp_.jj) * cp_.j
            if tor:  # the finger grips the surface too
                g = torsion[s]
                ct = tfing[m] = _place(tfing[m], g, f_x[i, m], fg.width_m, 0.002 * thk[s])
                ts = slice(toff[s] + 1 + ct.i0, toff[s] + 1 + ct.i1)
                gg = tbk[s] * ct.jj
                phi_free = thk[s] * float(ct.j @ yn_t[ts])
                phi_m = thk[s] * float(ct.j @ yp_t[ts])
                num = phi_free - gg * kk * phi_m / 2 + gg * r * phi_m / k2
                phi_n = num / (1 + gg * kk / 2 + gg * r / k2)
                yn_t[ts] += ((phi_n - phi_free) / ct.jj) * ct.j
        # the plucking fingers (after the stopping ones: a pluck on a stopped string)
        if plucking:
            for m in range(npk):
                s = int(p_s[i, m])
                press = p_p[i, m]
                if s < 0 or press <= 0.0:
                    pk_state[m] = 0
                    pk_string[m] = -1
                    pk_y[m] = p_y[i, m]
                    continue
                if pk_state[m] == 3:
                    pk_y[m] = p_y[i, m]
                    continue
                if pk_state[m] == 0:
                    pk_state[m] = 1
                g = grids[s]
                if pk_string[m] != s:
                    pk[m] = _Contact()
                    pk_string[m] = s
                c_ = pk[m] = _place(pk[m], g, p_x[i, m], pluck.width_m, 0.002 * hk[s])
                grip = _smooth(press)
                if pk_state[m] == 2:
                    grip *= 1.0 - _smooth(pk_slip[m] / slip_n)
                kk = pluck.k_n_m * grip
                r = pluck.r_n_s_m * grip
                y1 = p_y[i, m]
                ym0 = 0.5 * (y1 + pk_y[m])
                yv0 = (y1 - pk_y[m]) / k
                pk_y[m] = y1
                gg = bk[s] * c_.jj
                f2 = 0.0
                f_pk = 0.0
                pols_m = pols
                if p_ang is not None and vert:  # this finger's own pull direction
                    a_ = float(p_ang[i, m])
                    pols_m = ((0, math.cos(a_)), (nh, math.sin(a_)))
                for off, share in pols_m:
                    zs = slice(zoff[s + off] + 1 + c_.i0, zoff[s + off] + 1 + c_.i1)
                    ym, yv = share * ym0, share * yv0
                    phi_free = hk[s] * float(c_.j @ zn[zs])
                    phi_m = hk[s] * float(c_.j @ zp[zs])
                    # F = kk (y - (phi+ + phi-) / 2) + r (y' - (phi+ - phi-) / (2 k)), phi+ =
                    # phi_free + gg F
                    num = phi_free + gg * kk * (ym - phi_m / 2) + gg * r * (yv + phi_m / k2)
                    phi_n = num / (1 + gg * kk / 2 + gg * r / k2)
                    f_pol = (phi_n - phi_free) / gg if gg > 0 else 0.0
                    zn[zs] += ((phi_n - phi_free) / c_.jj) * c_.j
                    f2 += f_pol * f_pol
                    if off == 0:
                        f_pk = f_pol
                if vert:
                    f_pk = math.copysign(math.sqrt(f2), f_pk if f_pk else 1.0)
                out_pk[i, m] = f_pk
                if pk_state[m] == 1 and abs(f_pk) >= p_r[i, m]:
                    pk_state[m] = 2
                    pk_slip[m] = 0
                    releases.append((i, m))
                elif pk_state[m] == 2:
                    pk_slip[m] += 1
                    if pk_slip[m] >= snap_n:
                        pk_state[m] = 3
        # the struck sticks (after the fingers): the stick's place y and speed v (its own
        # leapfrog: y at this step, v half a step behind) on a contact that only pushes
        if striking and sbow:
            for s_, x_, v_ in st_start.get(i, ()):
                c_ = _place(_Contact(), grids[s_], x_, strike.width_m, 0.0)
                sl = [slice(zoff[s_ + o] + 1 + c_.i0, zoff[s_ + o] + 1 + c_.i1) for o, _ in sb_pols]
                side = 1.0 if v_ >= 0.0 else -1.0
                u0 = side * sum(
                    sh * hk[s_] * float(c_.j @ z[z_])
                    for (_, sh), z_ in zip(sb_pols, sl, strict=True)
                )
                va = abs(v_)
                # [string, contact, slices, side, bow state, the travel's origin, speed, the
                # overlap a step and two steps back, touched, start]
                y0_ = u0 - va * strike.gap_s
                # the slide's state: the place along the string, stuck, the last slip
                st_active.append(
                    [s_, c_, sl, side, va * strike.x_unit, y0_, va, -1.0, -1.0, False, i, 0.0,
                     False, 0.0]
                )  # fmt: skip
            keep = []
            for st in st_active:
                s_, c_, sl, side, xb, y0_, va, d_prev, d_pp, touched, i_on, u_ax, s_stuck, s_dv = st
                gg = bk[s_] * c_.jj
                phis = [hk[s_] * float(c_.j @ zn[z_]) for z_ in sl]
                u_free = side * sum(sh * ph for (_, sh), ph in zip(sb_pols, phis, strict=True))
                held = strike.hold_n > 0.0 and i - i_on < strike.hold_s * FS_SIM
                xf = strike.phi @ xb
                if held:  # the hand's push toward the string over the step
                    xf = xf + strike.gam * strike.hold_n
                y_free = y0_ + float(strike.c @ xf)
                d_free = y_free - u_free  # the overlap with no force
                if sb_ridges:  # the stick over the winding's turns, sliding along the string
                    u_ax += strike.lateral_ratio * va * math.sin(strike.skew_rad) * k
                    d_free += strike.ridge_depth * ridge_height(
                        u_ax, strike.ridge_pitch_m[s_], strike.ridge_wire_r_m[s_], strike.stick_r_m
                    )
                pf = 0.0
                d_new = d_free
                if d_free > 0.0:
                    kh = strike.hertz_k[s_]
                    hc_lam = 1.5 * (1.0 - strike.restitution) / max(va, 1e-3)
                    cc = gg + sb_cg
                    d_back = max(d_pp, 0.0)

                    # Hunt and Crossley's damping on the overlap's rate, centred (d+ - d-) / 2k
                    # as the strings' scheme asks (a one-sided rate drove them unstable)
                    def hertz(d, kh=kh, hc=hc_lam, d0=d_back):
                        return max(kh * d**1.5 * (1.0 + hc * (d - d0) * FS_SIM / 2), 0.0)

                    lo, hi = 0.0, d_free  # (d_free - d) / cc = hertz(d): one root, bisected
                    for _ in range(60):
                        mid = 0.5 * (lo + hi)
                        if (d_free - mid) / cc > hertz(mid):
                            lo = mid
                        else:
                            hi = mid
                    d_new = 0.5 * (lo + hi)
                    pf = (d_free - d_new) / cc
                if pf > 0.0:
                    touched = True
                    for (_, sh), z_ in zip(sb_pols, sl, strict=True):
                        zn[z_] += ((gg * side * sh * pf) / c_.jj) * c_.j
                    xb = xf - strike.gam * pf
                else:
                    xb = xf
                if sb_slide and pf > 0.0:  # the wood's friction across the string
                    zh = slice(zoff[s_] + 1 + c_.i0, zoff[s_] + 1 + c_.i1)
                    v_h = hk[s_] * float(c_.j @ (zn[zh] - zp[zh])) / k2
                    comp_h = bk[s_] * c_.jj / k2
                    vb_ = strike.lateral_ratio * va
                    f_t, s_dv, s_stuck = friction_force(
                        v_h - vb_, comp_h, pf, strike.friction, s_dv, s_stuck
                    )
                    zn[zh] += (bk[s_] * f_t) * c_.j
                elif sb_slide:
                    s_stuck, s_dv = False, 0.0
                out_st[i] += pf
                out_sb[i] = float(strike.c @ xb)
                # the bow gone: having touched, off the string and moving away, or a second
                away = touched and not held and pf == 0.0 and d_new < d_prev and d_new < -2e-4
                if not away and i - i_on < FS_SIM:
                    keep.append(
                        [s_, c_, sl, side, xb, y0_, va, d_new, d_prev, touched, i_on, u_ax,
                         s_stuck, s_dv]
                    )  # fmt: skip
            st_active = keep
        elif striking:
            for s_, x_, v_ in st_start.get(i, ()):
                c_ = _place(_Contact(), grids[s_], x_, strike.width_m, 0.0)
                zs = slice(zoff[s_] + 1 + c_.i0, zoff[s_] + 1 + c_.i1)
                side = 1.0 if v_ >= 0.0 else -1.0
                st_active.append([s_, c_, hk[s_] * float(c_.j @ z[zs]), v_, False, i, side])
            keep = []
            for s_, c_, y_s, v_s, touched, i_on, side in st_active:
                zs = slice(zoff[s_] + 1 + c_.i0, zoff[s_] + 1 + c_.i1)
                gg = bk[s_] * c_.jj
                phi_free = hk[s_] * float(c_.j @ zn[zs])
                phi_m = hk[s_] * float(c_.j @ zp[zs])
                kk, r = strike.k_n_m, strike.r_n_s_m
                num = phi_free + gg * kk * (y_s - phi_m / 2) + gg * r * (v_s + phi_m / k2)
                phi_n = num / (1 + gg * kk / 2 + gg * r / k2)
                f = (phi_n - phi_free) / gg if gg > 0 else 0.0
                if f * side > 0.0:
                    zn[zs] += ((phi_n - phi_free) / c_.jj) * c_.j
                    touched = True
                else:
                    f = 0.0
                out_st[i] += f
                v_s -= f / strike.mass_kg * k
                y_s += v_s * k
                if not (touched and f == 0.0 and v_s * side < 0.0) and i - i_on < FS_SIM:
                    keep.append([s_, c_, y_s, v_s, touched, i_on, side])
            st_active = keep
        # the fingerboard under each string's vertical polarization (after every other contact):
        # a node whose free step lands under the board is pushed back, F = K (d+ + d-) / 2 +
        # R (d+ - d-) / 2k on its overlap d = -h - u, implicit, pushing only
        if brd:
            for s in range(nh):
                xf = brd_len[s]  # the stop: the pressed finger on s nearest the bridge
                for m in range(nf):  # (a pad pushes the string down itself: clamps only)
                    if padm and not math.isnan(pd_f[i, m]):
                        continue
                    if int(f_s[i, m]) == s and f_p[i, m] > 0.5 and f_x[i, m] < xf:
                        xf = float(f_x[i, m])
                key = round(xf, 4)
                if brd_key[s] != key:
                    hgt = board_heights(board, s, brd_x[s], brd_len[s], xf)
                    ok = np.flatnonzero(np.isfinite(hgt))
                    brd_idx[s] = zoff[s + nh] + 1 + ok
                    brd_h[s] = hgt[ok]
                    brd_key[s] = key
                    brd_ok[s] = ok
                idx = brd_idx[s]
                uf = zn[idx]
                pen = uf < -brd_h[s]
                if padm:  # under a finger the board is the pad's own
                    for i0_, i1_ in pd_fp[s]:
                        pen &= (brd_ok[s] < i0_) | (brd_ok[s] >= i1_)
                if pen.any():
                    ii = idx[pen]
                    hp = brd_h[s][pen]
                    d_f = -hp - uf[pen]
                    d_m = -hp - zp[ii]
                    ggb = bk[s] / hk[s]
                    kb, rb = board.k_n_m2 * hk[s], board.r_n_s_m2 * hk[s]
                    fb_ = (0.5 * kb * (d_f + d_m) + rb * (d_f - d_m) / k2) / (
                        1.0 + 0.5 * ggb * kb + ggb * rb / k2
                    )
                    fb_ = np.maximum(fb_, 0.0)
                    zn[ii] += ggb * fb_
                    out_brd[i] += float(fb_.sum())
        # the strings' pull on the bridge and the bridge's step together: w+ = w_free +
        # y0 F, F = sum T (u_1+ - w+) / h (the end springs implicit)
        q *= lam
        w_free = float(np.real(cw @ q))
        u1 = zn[z1]
        if vmodes:
            # the two polarizations' pulls, the bridge's horizontal and vertical steps together:
            # w+ = w_free + Y F, F = P - K w+  ->  (I + Y K) w+ = w_free + Y P
            p_h = float(t_h[:nh] @ u1[:nh])
            p_v = float(t_h[nh:] @ u1[nh:])
            k_h = float(t_h[:nh].sum())
            k_v = float(t_h[nh:].sum())
            wv_free = float(np.real(cwv @ q))
            m11, m12 = 1.0 + y_hh * k_h, y_hv * k_v
            m21, m22 = y_vh * k_h, 1.0 + y_vv * k_v
            r1 = w_free + y_hh * p_h + y_hv * p_v
            r2 = wv_free + y_vh * p_h + y_vv * p_v
            det = m11 * m22 - m12 * m21
            w_next = (r1 * m22 - m12 * r2) / det
            wv_next = (m11 * r2 - m21 * r1) / det
            f_br = p_h - k_h * w_next
            f_v = p_v - k_v * wv_next
            q += beta * f_br + beta_v * f_v
            zn[zw[:nh]] = w_next
            zn[zw[nh:]] = wv_next
        elif vert:
            # the vertical twins' ends at c w; the body driven by F_h + c F_v
            pull = float(ct_h @ u1)
            w_next = (w_free + y0 * pull) / (1 + y0 * k_end_c)
            f_br = pull - k_end_c * w_next
            np.multiply(beta, f_br, out=tmp)
            q += tmp
            zn[zw] = cvec * w_next
        else:
            w_next = (w_free + y0 * float(t_h @ u1)) / (1 + y0 * k_end)
            f_br = float(t_h @ u1) - k_end * w_next
            np.multiply(beta, f_br, out=tmp)
            q += tmp
            zn[zw] = w_next
        zp, z, zn = z, zn, zp
        if tor:
            yp_t, y_t, yn_t = y_t, yn_t, yp_t
        out_p[i] = float(np.real(cp @ q)) + dp * f_br
        out_f[i] = f_br
        for j, node in enumerate(probes):
            out_probe[i, j] = z[node]
    out = {
        "radiated": out_p,
        "bridge_n": out_f,
        "slip": out_slip,
        "bow_n": out_bow,
        "probe": out_probe,
    }
    if bm is not None and bm.thermal is not None:
        out["temperature_k"] = out_temp
    if bm is not None and bm.hair_waves is not None:
        out["hair_v_m_s"] = out_hair
    if st_on:
        out["stick"] = out_stick
    if striking:
        out["strike_n"] = out_st
        if sbow:
            out["strike_bow_m"] = out_sb
    if plucking:
        out["pluck_n"] = out_pk
        out["pluck_release"] = np.array(releases, dtype=int).reshape(-1, 2)
    if brd:
        out["board_n"] = out_brd
    if bnc:
        out["normal_n"] = out_nrm
    if strch:
        out["tension_n"] = out_tension
    if padm:
        out["finger_n"] = out_pad
    return out


def _pad_normal(
    s_free: float,
    s_m: float,
    gg: float,
    q: float,
    vq: float,
    hgt: float,
    b: float,
    m: float,
    tau: float,
    kb: float,
    rb: float,
    k2: float,
) -> tuple[float, float, float]:
    """A pad's step normal to the board (``Pad``; depths under the string's rest line): the
    string's depth under the finger after the step, s+ = s_free + gg (N_pulp - N_board), with the
    pulp's force on its compression q - (s+ + s-) / 2 and the compression's rate, and the board's
    on the string's depth past ``hgt``; both push only. One root (the forces are monotone in s+):
    Newton's steps kept inside a bracket. Returns (s+, N_pulp, N_board)."""

    def forces(sp: float) -> tuple[float, float, float, float]:
        mid = 0.5 * (sp + s_m)
        rate = (sp - s_m) / k2
        n_p = dn_p = 0.0
        c = q - mid
        if c > 0.0:
            ex = math.exp(m * min(c, 0.01))
            el = b * (ex - 1.0) / m
            damp = 1.0 + tau * m * (vq - rate)
            if damp > 0.0:
                n_p = el * damp
                dn_p = -0.5 * b * ex * damp - el * tau * m / k2
        n_b = dn_b = 0.0
        e = mid - hgt
        if e > 0.0:
            n_b = kb * e + rb * rate
            if n_b > 0.0:
                dn_b = 0.5 * kb + rb / k2
            else:
                n_b = 0.0
        return n_p, n_b, dn_p, dn_b

    n_p, n_b, dn_p, dn_b = forces(s_free)
    if n_p == 0.0 and n_b == 0.0:
        return s_free, 0.0, 0.0
    lo, hi = s_free - gg * n_b, s_free + gg * n_p
    sp = s_free
    for _ in range(100):
        f = sp - s_free - gg * (n_p - n_b)
        if f > 0.0:
            hi = sp
        elif f < 0.0:
            lo = sp
        else:
            break
        new = sp - f / (1.0 - gg * (dn_p - dn_b))
        if not lo < new < hi:
            new = 0.5 * (lo + hi)
        done = abs(new - sp) < 1e-15
        sp = new
        n_p, n_b, dn_p, dn_b = forces(sp)
        if done:
            break
    return sp, n_p, n_b


class _Points:
    """One string's contact points across the bow's width: their spreading vectors (string,
    torsion), stick states, hair forces and temperatures (the kernel's lags)."""

    def __init__(self) -> None:
        self.x = -1.0
        self.n = 0
        self.c: list[_Contact] = []
        self.ct: list[_Contact] = []
        self.stuck: list[bool] = []
        self.prev_dv: list[float] = []
        self.f_prev: list[float] = []
        self.temp: list[np.ndarray] = []
        self.hbuf: list = []  # per point, the outgoing waves toward the frog and the tip
        self.hlp = np.zeros((0, 2))  # per point, each side's returning wave (its loss filter)
        self.hpos = [0, 0]

    def place(
        self, npt: int, x_m: float, width_m: float, g: fd.Grid, gt, npl: int, delays=None
    ) -> None:
        offsets = [0.0] if npt == 1 else list(np.linspace(-width_m / 2, width_m / 2, npt))
        self.c = [_place(_Contact(), g, x_m + o, 0.0, 0.0) for o in offsets]
        self.ct = [] if gt is None else [_place(_Contact(), gt, x_m + o, 0.0, 0.0) for o in offsets]
        if npt != self.n:  # a new set of points: carried states don't map
            self.stuck = [True] * npt
            self.prev_dv = [0.0] * npt
            self.f_prev = [0.0] * npt
            self.temp = [np.zeros(npl) for _ in range(npt)]
            if delays is not None:
                self.hbuf = [(np.zeros(delays[0]), np.zeros(delays[1])) for _ in range(npt)]
                self.hlp = np.zeros((npt, 2))
                self.hpos = [0, 0]
        self.n = npt
        self.x = x_m

    def lift(self) -> None:
        """The bow off the string: the hair relaxes; the contact keeps cooling only while it
        touches (a lifted bow's next contact starts from the hair's last temperature)."""
        self.stuck = [False] * self.n
        self.prev_dv = [0.0] * self.n
        self.f_prev = [0.0] * self.n

    def hair_reset(self) -> None:
        """The lifted hair at rest (its waves die away off the string)."""
        for a, b in self.hbuf:
            a.fill(0.0)
            b.fill(0.0)
        self.hlp.fill(0.0)


def _smooth(x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    return x * x * (3 - 2 * x)
