"""The harpist's fingertip on one string: a contact simulation of the whole gesture (the depth
pass's option C, docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md "The finger").

**The string** is its own modes on rigid ends (``strings.Modes``), both polarizations (in-plane,
sideways: ``coupled``'s IN_PLANE / SIDEWAYS), stepped exactly at ``FS_SIM`` as complex amplitudes
(z = q - j (v + sigma q) / omega_d, the coupled items' own form) with the contact force held over
each step. Its displacement at the contact is the raised-cosine average over the patch
(``Modes.spread_weights``), and the force acts with the same weights.

**The fingertip**, in the frame of the pad's surface (n: its outward normal, which pushes the
string; t: along the surface), from the bone (a prescribed path) to the skin:

- the pulp, normal only: Chadefaux et al. 2013's model LE, F = k delta + c(delta) d(delta)/dt,
  c = c_a exp(c_b delta) (delta its compression);
- in series with it the skin layer: a spring and Wiertlewski & Hayward 2012's ~1 N s/m damper;
- the skin's surface node: 0.2 g (Wiertlewski & Hayward's apparent mass), held to the bone
  tangentially by the skin's shear spring and the same damper.

At audio rates the pulp's damper locks (650 N s/m against a string's Z0 of ~1 N s/m), so a
ringing string sees the skin: a landing finger absorbs it.

**The contact** between the string's patch and the skin node is unilateral along n (the string
can leave the pad) and Coulomb along t (it sticks until |F_t| > mu F_n, then slides with
|F_t| = mu F_n), solved implicitly each step (the string's and the skin's step responses are
linear in the force: the violin's finger and bow are the pattern,
``tutti/strings/violin/engine.py``).

**The gesture** (``Gesture``, the player's controls):

1. the bone approaches along the pull's direction at ``land_speed_m_s`` until the skin touches;
2. it pulls, its speed ramping to the speed that reaches the grip in about ``stick_s``;
3. when the force on the string, as the hand feels it (low-passed over ``sense_s``), reaches
   ``grip_n`` the finger turns at ``turn_deg`` per
   ``turn_s`` while the bone keeps pulling (Chadefaux 2013 Sec. II.B.1: "the harpist's finger
   turns around the string"): the pad's surface tilts under the string, so the tangential share
   of the force grows until it passes mu (the friction angle, ~44 deg at mu 0.97) and the
   string slides;
4. after ``slide_m`` of sliding (Chadefaux 2013's d_s, "the initial distance between the
   fingertip and the string") the string reaches the fingertip's rounded end (``Pad.tip_radius_m``,
   a circle tangent to the pad) and goes round it: the contact's normal turns with it, the gap is
   radial, and the string leaves when the end falls away from it. Going round, the string slides
   back toward its rest and the force falls over the last part of the slip (Chadefaux 2012
   Sec. IV.A.1: the force "reach[es] its maximum at the onset of the slipping phase, and then
   decrease[s] during the slipping phase"; Table IV: the string's angle "monotonically
   decreases"). The fall takes about the time the string needs to cross the round end, so it is a
   step against a bass string's period and a fade against a treble one's (darker), and a weak
   pluck, whose displacement is not much more than the radius, gives back most of it (darker and
   quieter: Chadefaux 2013 Table III, his model's D_tr 0.03-7.4 mm for F_max 1-10 N on string 30).

The release's numbers (the string's displacement and velocity at the contact, the kinetic share,
the slipping time, the polarization) emerge; they are checked against Chadefaux 2012's measured
ranges in ``tests/strings/test_harp_finger.py``.

**Placing** (``Gesture.place_s``, the score's choice; 0: none): the finger is set on the string
before the pull, as harpists place, and a ringing string dies under it. The pulp taking the string
is a loss on the patch's velocity, ``Pad.place_z_frac`` of the string's 2 Z0, fading in (raised
cosine) over ``place_ramp_s`` from the placing's start. It goes on through the approach and the
pull (the finger stays on the string) and lets go over the turn, as the string starts to slide.
Over ``place_s`` it is solved exactly on the string's modes with the damper's full matrix; in the
gesture, semi-implicitly on the patch (the loss is a twentieth of the patch's impedance). A silent
string is unchanged (the window only starts earlier). The contact model alone could not place: a
ringing string's swing (+-0.6 mm on G4) bounces off the one-sided pad, and every bounce is a click
(+26 dB re the note's attack above 4 kHz). The skin's whole loss (1 N s/m) placed stopped the
string 10-20x faster than RWC's real damps (the "sudden, like MIDI" damp; the fit and the checks:
reports/strings/harp/damp/README.md).

**Skin noise** (the friction modulated by the fingerprint's ridges) is an option, off: not yet
checked against the real precursor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.linalg import expm

from tutti.strings.harp import strings as hs

FS_SIM = 96_000


@dataclass(frozen=True)
class Pad:
    """The fingertip's mechanics (SI). Sources: Chadefaux et al., JASA 133, 2444 (2013), Tables
    I and V (model LE; k printed N m^-2, read as N/m: the only reading that gives his 1-10 N at
    mm indentations; Serina et al. 1998's ~1 N/mm fingertip agrees; harpists 260-2600, medians
    here); Wiertlewski & Hayward, Rev. Sci. Instrum. 83 (2012) Fig. 11 (the skin at audio rates);
    friction: Chadefaux 2013 Table II (0.87-1.0)."""

    pulp_k_n_m: float = 1000.0
    pulp_c_a_n_s_m: float = 650.0
    pulp_c_b_per_m: float = 70.0
    skin_mass_kg: float = 2.0e-4
    skin_r_n_s_m: float = 1.0
    skin_k_n_m: float = 5.0e3
    """The skin layer's normal stiffness. provisional: model knowledge (stiffer than the pulp; at
    audio rates its 1 N s/m damper dominates above ~800 Hz)."""
    shear_k_n_m: float = 1.0e3
    """The skin's tangential stiffness. provisional: model knowledge (Wiertlewski & Hayward 2012
    measured ~450 N/m at 0.6 N of push, stiffer with the push; harp grips are 2-8 N; Wang &
    Hayward 2007, J. Biomech. 40, cited by Chadefaux 2013, to source)."""
    mu: float = 0.97
    contact_k_n_m: float = 0.0
    """The flesh's give where the string touches, a spring in series with the skin layer along
    the normal (0: none, the contact rigid). An experiment for the flick's grazing, off."""
    place_z_frac: float = 0.05
    """The placed finger's loss on a ringing string, a fraction of the string's 2 Z0 (the
    impedance a point of it presents). design: fitted to RWC's staccato damps (the fall from -3 to
    -10 dB with ``Gesture.place_ramp_s`` 100 ms: inside RWC's IQR on strings 17 / 24 / 30 / 38,
    at its edge on 10, 3x fast on 3; reports/strings/harp/damp/README.md "The fall"). The skin's
    1 N s/m (the pluck's press) stopped the string 10-20x too fast; a light placed finger takes
    less, and less from a thin string, which sinks less into the pulp."""
    width_m: float = 0.02  # the contact along the string (Chadefaux et al. 2012 Sec. IV.A.5)
    tip_radius_m: float | None = None
    """The fingertip's rounded end past the slide, the radius of the circle the string goes round
    as it leaves (0: a sharp edge, the string leaves in one step, the depth pass's release; None:
    per string, ``tip_radius``). The loaded pulp's contact edge, not the fingertip's whole
    curvature; inside 0-6 mm, the round end of the robotic fingertip that reproduced harpists'
    plucks (Chadefaux et al., IROS 2012, Fig. 3 and Sec. V: "cylindrical with round-fingertip"
    against flat ends)."""


@dataclass(frozen=True)
class Gesture:
    """The player's controls for one pluck (SI; angles in degrees). Sources: Chadefaux et al.,
    JASA 131, 844 (2012) and 133, 2444 (2013); the mappings to p / mf / f are provisional."""

    grip_n: float = 5.0  # the force at which the finger turns (2013 Tables III, V: 1.3-8.2 N)
    slide_m: float = 0.8e-3  # sliding to the pad's edge (2013 Table V: 0.2-1.5 mm)
    turn_deg: float = 45.0  # the turn per turn_s (2013 Sec. IV.B.1: the slip's orientation ~45)
    turn_s: float = 0.02  # provisional: model knowledge (10-30 ms)
    stick_s: float = 0.15  # the pull (2012 Table II: 56-431 ms; ~150 chord, ~250 arpeggio)
    angle_deg: float = 25.0  # the pull's direction from the in-plane polarization (HP1's)
    position: float | None = None  # from the board, a fraction of L (None: ``plucking_position``)
    # The finger is placed on the string, not struck (harp technique's "placing"), so the landing
    # is silent: at 0.1 m/s it was a click 39 dB under the note, mostly above 500 Hz, heard before
    # the note (the user, 2026-12-05: "you can hear the finger in ours, not in the real one").
    # The click falls 20 dB a decade of speed: at 4 mm/s it is 67 dB under the note, and the pull
    # is unchanged (-52 dB, below 500 Hz). design: by ear (the user's report; measured on strings
    # 24 / 10 at mf, scratch landing_audible.py)
    land_speed_m_s: float = 0.004
    gap_m: float = 0.04e-3  # the skin's distance from the string at the gesture's start (~10 ms)
    ramp_s: float = 0.02  # the pull's speed ramp. provisional: model knowledge
    ridge_noise: float = 0.0  # the fingerprint's friction noise (off: not yet checked)
    sense_s: float = 0.01
    """The time constant over which the hand feels the pull (the turn starts when the force,
    low-passed over it, reaches the grip: a player cannot answer a ringing string's audio-rate
    force). provisional: model knowledge (the fastest reflex loops are ~20-50 ms)."""
    place_s: float = 0.0
    """The finger rests on the string this long before the gesture (placing; 0: none), stopping a
    ringing string (``_place``). The score's choice (it moves the release later by as much)."""
    flick: bool = False
    """A flick through the string instead of a pull (the user's request, 2026-12-06: a guitarist's
    free stroke on a ringing string): the bone starts ``gap_m`` from the string's rest (not its
    present place), moves at ``land_speed_m_s`` throughout, and the finger turns from where the
    pad crosses the string's rest line (``turn_deg`` per ``turn_s``; the motion is ballistic: a
    ringing string that slaps the finger earlier doesn't start the curl, or a fast string throws
    off a finger already turned; on a silent string it is the touch), so the release comes from
    the motion; no grip is sensed and nothing is placed. An experiment, off."""
    flick_depth_m: float = 0.0
    """How far past the string's rest line the flicking finger pushes before it curls."""
    place_firm: float = 1.0
    """The placing's pressure: its loss is this times ``Pad.place_z_frac``'s, up to the skin's
    ``Pad.skin_r_n_s_m`` (a player presses the placing finger firmer when the music leaves less
    time to settle the string). provisional: model knowledge (harp technique)."""
    place_ramp_s: float = 0.1
    """The placing's loss fades in over this from the placing's start, on into the gesture if it
    is longer than ``place_s`` (the finger settling into the string; a step in the loss is a force
    step R v, a click). design: fitted with ``Pad.place_z_frac`` to RWC's damps."""


DYNAMICS = {
    "p": Gesture(grip_n=3.0, slide_m=0.53e-3),
    "mf": Gesture(grip_n=4.5, slide_m=0.73e-3),
    "f": Gesture(grip_n=10.0, slide_m=1.47e-3),
}
"""p / mf / f as gestures, one for every string: the grip and the slide grow together (Chadefaux
2013 Sec. VI: "when the player touches the string from a longer distance ds from the fingertip, it
may be induced by the intention to play the note louder"), the slide 0.4 mm at 2 N plus 0.133 mm a
newton (the depth pass's mapping). The grips: design: optimized (with ``Pad.tip_radius_m``, the same
fit; p 3 and f 10 N its best, mf 4.5 N between its two best, 4 and 5 N, for RWC's median p-to-mf
step of 5.5 dB); inside the measured forces (Chadefaux 2013 Tables III / V: 1-10 N on string 30;
2012: "up to 15 N"). The fit found no need for a grip per register: with the rounded end one
gesture gives RWC's level profile across the treble (B6 / B5 / E5 within 2-4 dB)."""

POSITION_POINTS = ((2, 0.33), (9, 0.47), (27, 0.47), (28, 0.25), (33, 0.25), (34, 0.43))
"""Where the string is plucked (a fraction of L from the board, the comb's beta), by string, held
at the ends. design: by ear and the references (the user, 2026-12-05: 0.47 "sounds the best",
against B5 / B4 / A#3 renders; reports/strings/harp/timbre/README.md). The references' onset
combs put the pluck at 0.40-0.48 in the upper / upper-middle / middle registers (TU Berlin, RWC,
VCSL; most 0.46-0.48) and 0.40-0.45 on the wound strings (hence 0.43 there; not yet judged by
ear). The top's 0.33 is Chadefaux et al. 2012 Fig. 7's (no reference comb there). Chadefaux's
0.33-0.385 for the rest (his ten harpists on this harp) gave the "plucked near the end, twangy"
tone: no even-partial dip, where the references have 5-13 dB.

The low middle, strings 28-33, at 0.25: the references' onset combs on strings 28-33 read
0.16-0.27, TU Berlin, RWC, VCSL (reports/strings/harp/reference/spectra.json 'beta', low middle);
the user's pick, 2026-12-05 (reports/strings/harp/tone/README.md, call 5 (a)). Players move the
hand down for the bass, so the step falls between strings 27 / 28 and 33 / 34. Chadefaux et al.
2012 Fig. 7's 0.33-0.385 on string 30 is this harp's own players, kept as the replica here."""

TIP_TREBLE = (10, 1.0e-3)
"""The fingertip's rounded end by string (``Pad.tip_radius_m`` None): 1 mm through string 10
(B5), at every grip: the release pass's fit there (design:
optimized, scratch grip_grid / grip_fit, reports/strings/harp/release/README.md: R 1-3 mm x the
grips 2-10 N through the box, against VCSL / RWC's B6 / B5 / E5 brightness per dynamic and RWC's
p-mf-f level steps); a bigger end makes a soft treble pluck brighter (it barely clears the end).
From string ``TIP_PRESS_FROM`` (14, the upper-middle) down the end grows with the press,
``TIP_GRIP_POINTS``; between strings 10 and 14 it is interpolated."""

TIP_PRESS_FROM = 14
TIP_GRIP_POINTS = ((3.0, 3.0e-3), (4.5, 4.0e-3), (10.0, 5.0e-3))
"""From string 14 down, the end's radius by the gesture's grip (N), held at the ends: p 3 / mf 4
/ f 5 mm at the grips 3 / 4.5 / 10 N. The mechanism: the pulp flattens with the press, so the
loaded contact's edge, which the string goes round, grows (Serina, Mote & Rempel 1998, J.
Biomech. 31, 639: the fingertip's contact area measured against a rigid surface at 0.25-7 N;
Pawluk & Howe 1999, J. Biomech. Eng. 121, 178: the fingerpad's pressure distribution under a flat
probe at 0-2 N; read from their abstracts only, so the radii are not theirs). The radii: design:
by ear (the user, 2026-12-05, the tone pass's call 3 (b)) and the references (A#3 p centroid 249
Hz against 235-273; B4 p 496 against 529-587; reports/strings/harp/tone/README.md section 4).
5 mm at f is the earlier fit (the user, 2026-12-05, with the position 0.47; B4 / A#3: the onset's
centroid and 0.8-3 kHz share onto TU Berlin / RWC at p and f, the roll-off -11 to -13 dB / octave
against the references' -11 to -15; reports/strings/harp/timbre/candidates.json). From string
``TIP_LOW_FROM`` down, ``TIP_LOW_GRIP_POINTS`` instead."""

TIP_LOW_FROM = 28
TIP_LOW_GRIP_POINTS = ((3.0, 1.0e-3), (4.5, 1.5e-3), (10.0, 2.0e-3))
"""From string 28 (the low middle) down: p 1 / mf 1.5 / f 2 mm, still growing with the press.
The 3-5 mm end spread the release's last ~5 N drop over ~1 ms and took the attack's snap (the
body answers a sharp force step with a spike); at 1-2 mm it takes 0.1-0.2 ms. On A#2 the 1-2 mm
ends move both the first pulse and the sustain's brightness toward TU Berlin ff (pulse -6.5 /
-5.3 dB against -5.4, now -9.4; above 4 kHz -56 / -50 against -45, now -65), where B4 / A#3 go
past the references' brightness, so the upper-middle keeps 3-5 mm (reports/strings/harp/tone2/
README.md, "After listening", probes/snap.json). design: chosen by ear (the user, 2026-12-05,
tone2 call 7 (b), "1-2 mm from string 28 down"); the press's growth inside it, so that string 30
at Chadefaux's position stays inside his measured kinetic share (it needs p <= 1.2 / mf <= 1.9 /
f <= 4.3 mm). The step at 27 / 28 is the plucking position's (players move the hand down)."""


def plucking_position(label: str) -> float:
    i = -1 if label == "00" else int(label)
    xs, ys = zip(*POSITION_POINTS, strict=True)
    return float(np.interp(i, xs, ys))


def tip_radius(label: str, grip_n: float = DYNAMICS["f"].grip_n) -> float:
    """The fingertip end's radius on string ``label`` for a gesture of grip ``grip_n``."""
    i = -1 if label == "00" else int(label)
    if i >= TIP_LOW_FROM:
        lx, ly = zip(*TIP_LOW_GRIP_POINTS, strict=True)
        return float(np.interp(grip_n, lx, ly))
    gx, gy = zip(*TIP_GRIP_POINTS, strict=True)
    low = float(np.interp(grip_n, gx, gy))  # string 14 and down
    i_top, r_top = TIP_TREBLE
    return float(np.interp(i, (i_top, TIP_PRESS_FROM), (r_top, low)))


@dataclass
class Window:
    """One pluck's contact window, from the gesture's start to the release."""

    q: np.ndarray  # (2, K) modal displacements at the release (in-plane, sideways)
    v: np.ndarray  # (2, K) and velocities
    end_force: np.ndarray  # (2, n) the end forces at the board over the window, at fs_out
    fs_out: float
    n_steps: int  # FS_SIM steps from the start to the release
    landed_s: float  # the first touch
    turn_s: float  # the turn's start (the grip reached)
    slip_s: float  # the sliding's start
    release: dict  # the release's numbers (Chadefaux's)
    trace: dict = field(default_factory=dict)  # per-step diagnostics when asked

    @property
    def seconds(self) -> float:
        return self.n_steps / FS_SIM


def _rot(v: np.ndarray, ang: float) -> np.ndarray:
    c, s = math.cos(ang), math.sin(ang)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def play(
    m: hs.Modes,
    g: Gesture = Gesture(),
    pad: Pad = Pad(),
    q0: np.ndarray | None = None,
    v0: np.ndarray | None = None,
    fs_out: float = 48_000.0,
    max_s: float = 1.5,
    trace: bool = False,
) -> Window:
    """Simulate the gesture on the string's modes ``m`` (rigid ends), from its state (q0, v0:
    (2, K), at rest if None) to the release."""
    s = m.string
    h = 1.0 / FS_SIM
    pos = g.position if g.position is not None else plucking_position(s.label)
    r_tip = pad.tip_radius_m if pad.tip_radius_m is not None else tip_radius(s.label, g.grip_n)
    sw = m.spread_weights(pos * s.length_m, pad.width_m)
    mass = m.modal_mass_kg
    lam = -m.sigma + 1j * m.omega_d
    e_step = np.exp(lam * h)
    w2 = m.omega**2
    kappa = 1.0 - 1j * m.sigma / m.omega_d
    # z' = z E + H F: H = kappa (1 - E) s / (M w^2)  (the force held over the step)
    hz = kappa * (1.0 - e_step) * sw / (mass * w2)
    comp = float(np.sum(sw * hz.real))  # the patch's displacement per newton over a step
    gain = m.bridge_force_gain()
    k_static = 1.0 / float(np.sum(sw * sw / (mass * w2)))  # the patch's static stiffness
    q0 = np.zeros((2, sw.size)) if q0 is None else np.asarray(q0, float)
    v0 = np.zeros((2, sw.size)) if v0 is None else np.asarray(v0, float)
    decim = round(FS_SIM / fs_out)
    n_place, ef_place = 0, None
    r_place = place_loss(m, g, pad)
    placed = g.place_s > 0.0 and bool(np.any(q0) or np.any(v0))
    if placed:
        n_place = round(g.place_s * fs_out) * decim
        q0, v0, ef_place = _place(m, sw, q0, v0, r_place, g.place_ramp_s, n_place, decim)
    elif g.place_s > 0.0:
        n_place = round(g.place_s * fs_out) * decim
        ef_place = np.zeros((2, n_place // decim + 1))
    # the placed loss in the gesture: the patch's velocity response to a force held over a step
    hv = -m.omega_d * hz.imag - m.sigma * hz.real
    comp_v = float(np.sum(sw * hv))
    z = q0 - 1j * (v0 + m.sigma * q0) / m.omega_d  # (2, K)
    rng_ridge = None
    if g.ridge_noise > 0:
        from tutti.core.common import rng

        rng_ridge = rng(0, f"harp finger ridges {s.label}")
    # the frame and the bone
    pull = np.array([math.cos(math.radians(g.angle_deg)), math.sin(math.radians(g.angle_deg))])
    nrm = pull.copy()  # the pad's outward normal (it pushes the string along the pull)
    tan = _rot(nrm, math.pi / 2)
    x = np.array([float(sw @ q0[0]), float(sw @ q0[1])])  # the patch, (in-plane, sideways)
    # the pad surface's rest point (a flick starts from the string's rest, wherever it swings)
    bone = (np.zeros(2) if g.flick else x) - g.gap_m * nrm
    y = bone.copy()  # the skin node
    w = np.zeros(2)  # its velocity
    e_p = e_s = e_t = 0.0  # the pulp's and skin layer's extensions (n), the skin's shear (t)
    # the pull's speed: the bone's travel to the grip over stick_s (statics; the pulp lags, so
    # the real sticking time comes out a little shorter: reported)
    travel = g.grip_n * (
        1 / k_static + 1 / pad.skin_k_n_m + 1 / (pad.pulp_k_n_m + pad.pulp_c_a_n_s_m / g.stick_s)
    )
    v_pull = g.land_speed_m_s if g.flick else travel / max(g.stick_s - 0.5 * g.ramp_s, 1e-3)
    phase = 0  # 0 approach, 1 pull, 2 turn, 3 released
    t_land = t_turn = t_slip = -1.0
    stuck_pt = (0.0, 0.0)  # the string's place on the skin (n, t) while it sticks
    off_edge = 0.0  # the fingertip end's start, along t (set when the slide starts)
    slid = 0.0
    slide_dir = 1.0  # the slide's direction along tan (toward the fingertip's end)
    sliding = False
    tilt = 0.0
    tilt_slip = float("nan")
    at_slip = (float("nan"), float("nan"))
    n_max = int(max_s * FS_SIM)
    # end_f[:, k] is the end force at k / fs_out exactly (the state after step k decim - 1;
    # k = 0 the start), so the window lines up with the output's samples at its seams
    end_f = np.zeros((2, n_max // decim + 2))
    end_f[:, 0] = [float(gain @ q0[0]), float(gain @ q0[1])]
    rec = {k: [] for k in ("f_n", "f_t", "x_a", "x_b", "phase")} if trace else None
    f_vec = np.zeros(2)
    felt = 0.0  # the pull as the hand feels it (low-passed over sense_s)
    travelled = 0.0  # the bone's travel along the pull
    i = 0
    speed = g.land_speed_m_s
    m_h2 = pad.skin_mass_kg / (h * h)
    for i in range(n_max):
        t = (i + 1) * h
        # --- the bone
        if phase == 0:
            speed = g.land_speed_m_s
        elif phase in (1, 2):  # the pull goes on through the turn (the hand keeps closing)
            ramp = min((t - t_land) / g.ramp_s, 1.0)
            speed = g.land_speed_m_s + (v_pull - g.land_speed_m_s) * (
                0.5 - 0.5 * math.cos(math.pi * ramp)
            )
        else:
            speed = 0.0
        bone = bone + speed * h * pull
        travelled += speed * h
        if g.flick and phase < 2 and travelled >= g.gap_m + g.flick_depth_m:  # the curl
            phase, t_turn = 2, t
        if phase == 2:  # the turn: the pad's surface tilts under the string (about the bone)
            d_ang = math.radians(g.turn_deg) / g.turn_s * h
            nrm, tan = _rot(nrm, d_ang), _rot(tan, d_ang)
            tilt += d_ang
        # --- the skin node's step response: y' = y_pred - C F (n, t components)
        c_p = pad.pulp_c_a_n_s_m * math.exp(pad.pulp_c_b_per_m * max(-e_p, 0.0))
        d_s = pad.skin_k_n_m + pad.skin_r_n_s_m / h + pad.pulp_k_n_m + c_p / h
        # f_n(E) = a_n E + b_n (E = e_p' + e_s', the pad's normal extension)
        cs = (pad.pulp_k_n_m + c_p / h) / d_s
        c0 = (pad.skin_r_n_s_m * e_s / h - c_p * e_p / h) / d_s
        a_n = -(pad.skin_k_n_m + pad.skin_r_n_s_m / h) * cs
        b_n = -(pad.skin_k_n_m + pad.skin_r_n_s_m / h) * c0 + pad.skin_r_n_s_m * e_s / h
        a_t = -(pad.shear_k_n_m + pad.skin_r_n_s_m / h)
        b_t = pad.skin_r_n_s_m * e_t / h
        free = y + h * w - bone  # where the node goes with no pad force, rel. the bone
        cn, ct = 1.0 / (m_h2 - a_n), 1.0 / (m_h2 - a_t)
        y_n0 = cn * (b_n + m_h2 * float(free @ nrm))
        y_t0 = ct * (b_t + m_h2 * float(free @ tan))
        # --- the string's free step
        z = z * e_step
        if placed and phase < 3:
            # the placed finger's loss, still fading in, letting go over the turn
            lv = 0.5 - 0.5 * math.cos(math.pi * min((n_place * h + t) / g.place_ramp_s, 1.0))
            if phase == 2:
                lv *= 0.5 + 0.5 * math.cos(math.pi * min((t - t_turn) / g.turn_s, 1.0))
            r = r_place * lv
            if r > 0.0:
                for p in (0, 1):
                    vp = float(sw @ (-m.omega_d * z[p].imag - m.sigma * z[p].real))
                    z[p] += hz * (-r * vp / (1.0 + r * comp_v))
        xf = np.array([float(sw @ z[0].real), float(sw @ z[1].real)])
        # --- the contact
        f_n = f_t = 0.0
        if phase < 3:
            rel = xf - bone  # the string rel. the bone
            # the string rel. the skin's surface point, in the pad's frame (n along nrm, t along
            # tan), after the free step
            r_n = float(rel @ nrm) - y_n0
            r_t = float(rel @ tan) - y_t0
            # the surface under the string: the flat pad, or past the slide (slide_m) the
            # fingertip's rounded end, a circle of radius R tangent to the pad at the edge: the
            # gap is radial and the normal turns as the string goes round
            nl_n, nl_t = 1.0, 0.0  # the local outward normal
            gap = r_n
            on_end = False
            if sliding and r_tip > 0 and slide_dir * (r_t - off_edge) > 0.0:
                on_end = True
                d_n, d_t = r_n + r_tip, r_t - off_edge
                dist = math.hypot(d_n, d_t)
                gap = dist - r_tip
                nl_n, nl_t = d_n / dist, d_t / dist
                if d_n < -0.5 * r_tip:  # wrapped 30 deg under the tip: gone
                    gap = 1.0
            tl_n, tl_t = -nl_t, nl_n
            if gap < 0.0:  # touching: stick first
                if t_land < 0.0:
                    t_land = t
                    stuck_pt = (0.0, r_t)
                if phase == 0:
                    phase = 1
                # the force a n_l + b t_l; the step's compliances G = diag(gn, gt) (the string's
                # patch and the skin node, in series)
                gn, gt = comp + cn, comp + ct
                if pad.contact_k_n_m > 0.0:  # the flesh's give at the touch, in series
                    gn += 1.0 / pad.contact_k_n_m
                gnn = gn * nl_n * nl_n + gt * nl_t * nl_t
                gnt = gn * nl_n * tl_n + gt * nl_t * tl_t
                gtt = gn * tl_n * tl_n + gt * tl_t * tl_t
                d_s = (stuck_pt[0] - r_n) * tl_n + (stuck_pt[1] - r_t) * tl_t
                det = gnn * gtt - gnt * gnt
                a = (-gap * gtt - gnt * d_s) / det
                b = (gnn * d_s + gnt * gap) / det
                mu = pad.mu
                if rng_ridge is not None and sliding:
                    mu *= 1.0 + g.ridge_noise * float(rng_ridge.standard_normal())
                slipping = abs(b) > mu * a
                if slipping:
                    sgn = math.copysign(1.0, b)
                    den = gnn + sgn * mu * gnt
                    a = -gap / den if den > 0.0 else 0.0
                    b = sgn * mu * a
                if a <= 0.0:
                    a = b = 0.0
                f_n = a * nl_n + b * tl_n
                f_t = a * nl_t + b * tl_t
                if slipping and a > 0.0:
                    new_pt = (r_n + gn * f_n, r_t + gt * f_t)
                    if not sliding and phase == 2:
                        slide_dir = math.copysign(1.0, new_pt[1] - stuck_pt[1])
                    slid += abs((new_pt[0] - stuck_pt[0]) * tl_n + (new_pt[1] - stuck_pt[1]) * tl_t)
                    if not sliding and phase == 2:
                        sliding, t_slip, tilt_slip = True, t, tilt
                        at_slip = (math.hypot(f_n, f_t), math.hypot(*xf))
                        off_edge = new_pt[1] + slide_dir * max(g.slide_m - slid, 0.0)
                    stuck_pt = new_pt
                felt += (math.hypot(f_n, f_t) - felt) * h / g.sense_s
                if phase == 1 and felt >= g.grip_n:
                    phase, t_turn = 2, t
                if sliding and r_tip <= 0.0 and slid >= g.slide_m:
                    phase = 3  # the pad's sharp edge: the string leaves
                    release_i = i
                    f_n = f_t = 0.0
                elif on_end and a <= 0.0:
                    phase = 3  # the string has come off the fingertip's end
                    release_i = i
            elif on_end:
                phase = 3  # the end fell away from the string: it leaves
                release_i = i
        f_vec = f_n * nrm + f_t * tan
        # --- apply: the string and the skin node
        z[0] += hz * f_vec[0]
        z[1] += hz * f_vec[1]
        y_n = y_n0 - cn * f_n
        y_t = y_t0 - ct * f_t
        y_new = bone + y_n * nrm + y_t * tan
        w = (y_new - y) / h
        y = y_new
        e_s_new = cs * y_n + c0
        e_p = y_n - e_s_new
        e_s = e_s_new
        e_t = y_t
        if (i + 1) % decim == 0:
            end_f[:, (i + 1) // decim] = [float(gain @ z[0].real), float(gain @ z[1].real)]
        if rec is not None:
            rec["f_n"].append(f_n)
            rec["f_t"].append(f_t)
            rec["x_a"].append(float(sw @ z[0].real))
            rec["x_b"].append(float(sw @ z[1].real))
            rec["phase"].append(phase)
        if phase == 3:
            break
    else:
        raise RuntimeError(f"no release within {max_s} s (string {s.label}, {g})")
    n_steps = release_i + 1
    q = z.real
    v = (lam[None, :] * z).real  # no force now: v = Re(lambda z)
    # the release's numbers (Chadefaux's D_tr, V_tr at the contact): D at the release, V on the
    # free motion's plateau. A released force F makes the contact's velocity jump by ~F / 2 Z0
    # within the patch's crossing time (width / c, 0.07 ms on string 30), and it stays there
    # until the first reflection (~2 ms); Chadefaux read V_tr from 10 kHz video at "the beginning
    # of the string's free oscillations", after that jump. Read at 1.5 crossing times.
    xa, xb = float(sw @ q[0]), float(sw @ q[1])
    zr = z * np.exp(lam * 1.5 * pad.width_m / math.sqrt(s.tension_n / s.mu))
    va, vb = float(sw @ (lam * zr[0]).real), float(sw @ (lam * zr[1]).real)
    ke = 0.5 * mass * float(np.sum(v * v))
    pe = 0.5 * mass * float(np.sum(w2[None, :] * q * q))
    d_tr, v_tr = math.hypot(xa, xb), math.hypot(va, vb)
    # Chadefaux's share: D_tr and V_tr read as triangles over the string (2013 Eqs. 21-22), his
    # way of turning the two numbers into energies; ours is the string's own
    c_wave2 = s.tension_n / s.mu
    y0 = pos * s.length_m
    ratio = v_tr**2 * y0 * (s.length_m - y0) / (3.0 * c_wave2 * d_tr**2) if d_tr > 0 else 0.0
    release = {
        "displacement_m": d_tr,
        "speed_m_s": v_tr,
        "kinetic_share": ke / (ke + pe),
        "kinetic_share_triangles": ratio / (1.0 + ratio),
        "tilt_at_slip_deg": math.degrees(tilt_slip),
        "force_at_slip_n": at_slip[0],
        "displacement_at_slip_m": at_slip[1],
        "energy_j": ke + pe,
        "slip_s": (n_steps * h) - t_slip,
        "stick_s": t_turn - t_land,
        "angle_deg": math.degrees(math.atan2(xb, xa)),
        "velocity_angle_deg": math.degrees(math.atan2(vb, va)),
        "force_before_n": math.hypot(*f_last) if (f_last := _last_force(rec)) else None,
        "static_stiffness_n_m": k_static,
        "position": pos,
    }
    out = end_f[:, : n_steps // decim + 1]  # the samples up to the release, inclusive
    if ef_place is not None:  # its last sample is the gesture's first (the same state)
        out = np.concatenate([ef_place[:, :-1], out], axis=1)
    t_off = n_place * h
    return Window(
        q=q,
        v=v,
        end_force=out,
        fs_out=FS_SIM / decim,
        n_steps=n_place + n_steps,
        landed_s=t_land + t_off,
        turn_s=t_turn + t_off,
        slip_s=t_slip + t_off,
        release=release,
        trace={k: np.array(val) for k, val in rec.items()} if rec is not None else {},
    )


PLACE_LEVELS = 64  # the placing's loss is stepped through this many levels as it fades in
LAND_TOL_M = 5.0e-6
"""The string's swing at the patch (its envelope, either polarization) under which the gesture
lands on it cleanly. design: probed (scratch place2_probe.py: G4 / C4 / B5 / C6 under it land at
-13 to -23 dB re the attack above 4 kHz; at 0.02-0.07 mm the landing bounces, -12 to +10 dB)."""
LAND_TOL_FRAC = 0.004
"""The landing's tolerance for a string that swings wide: this share of its own mf release
displacement, when that is more than ``LAND_TOL_M`` (C6: 4.8 um; the lowest string: ~15 um).
design: probed (scratch settle45.py: string 45 at 20 um lands at +0.1 dB above 4 kHz re the
attack and string 38 at 20-50 um at -8 to -12, inside RWC's wound damps' -15..0; at 5 um the
lowest string needs over a second to settle)."""
QUICK = {"stick_s": 0.03, "ramp_s": 0.01, "turn_s": 0.01}
"""The quick gesture's pull: the contact ~54 ms, Chadefaux et al. 2012 Table II's shortest
(56 ms), for repeats too fast for the full pull (its grip from ``quick_gesture``)."""


def place_loss(m: hs.Modes, g: Gesture, pad: Pad = Pad()) -> float:
    """The placed finger's loss (N s/m) at the gesture's pressure, capped at the skin's."""
    s = m.string
    gentle = pad.place_z_frac * 2.0 * math.sqrt(s.tension_n * s.mu)
    return min(gentle * g.place_firm, max(gentle, pad.skin_r_n_s_m))


def max_firm(m: hs.Modes, pad: Pad = Pad()) -> float:
    """The firmest placing: the skin's whole loss (1 where the gentle loss is already more)."""
    return max(1.0, pad.skin_r_n_s_m / place_loss(m, Gesture(), pad))


_STEPS: dict = {}


def _level_steps(m: hs.Modes, sw: np.ndarray, r_n_s_m: float) -> dict:
    """The placing's exact one-step matrices per level, built on demand (cached per string,
    contact and loss)."""
    key = (m.string.label, m.f_hz.tobytes(), sw.tobytes(), r_n_s_m)
    if key not in _STEPS:
        if len(_STEPS) > 64:
            _STEPS.clear()
        _STEPS[key] = {}
    return _STEPS[key]


def _level_matrix(m: hs.Modes, sw: np.ndarray, r_n_s_m: float, lv: int, steps: dict):
    if lv not in steps:
        k = sw.size
        mass = np.broadcast_to(np.asarray(m.modal_mass_kg, float), (k,))
        a = np.zeros((2 * k, 2 * k))
        a[:k, k:] = np.eye(k)
        a[k:, :k] = -np.diag(m.omega**2)
        a[k:, k:] = -np.diag(2.0 * m.sigma) - r_n_s_m * lv / PLACE_LEVELS * np.outer(sw / mass, sw)
        steps[lv] = expm(a / FS_SIM)
    return steps[lv]


def settle_time(
    m: hs.Modes,
    q0: np.ndarray,
    v0: np.ndarray,
    g: Gesture,
    pad: Pad = Pad(),
    max_s: float = 1.0,
    tol_m: float = LAND_TOL_M,
) -> float | None:
    """How long the finger, placed at ``g``'s pressure on the string in the state (q0, v0), takes
    to bring its swing at the patch under ``tol_m`` (the clean landing); None if not within
    ``max_s``. The player's estimate: the string on rigid ends, alone."""
    s = m.string
    pos = g.position if g.position is not None else plucking_position(s.label)
    sw = m.spread_weights(pos * s.length_m, pad.width_m)
    k = sw.size
    r = place_loss(m, g, pad)
    steps = _level_steps(m, sw, r)
    x = np.vstack([np.asarray(q0, float).T, np.asarray(v0, float).T])
    h = 1.0 / FS_SIM
    check = int(0.5e-3 * FS_SIM)
    for i in range(int(max_s * FS_SIM)):
        if i % check == 0:
            q, v = x[:k].T, x[k:].T
            z = q - 1j * (v + m.sigma * q) / m.omega_d
            if float(np.abs(z @ sw).max()) <= tol_m:
                return i * h
        frac = min((i + 0.5) * h / g.place_ramp_s, 1.0) if g.place_ramp_s > 0 else 1.0
        lv = round((0.5 - 0.5 * math.cos(math.pi * frac)) * PLACE_LEVELS)
        x = _level_matrix(m, sw, r, lv, steps) @ x
    return None


FLICK = {"flick": True, "gap_m": 3.0e-3, "turn_s": 0.01, "flick_depth_m": 1.0e-3}
"""The flick (``Gesture.flick``): from 3 mm off the string's rest line, a 1 mm push past it, a
45 deg curl in 10 ms (reports/strings/harp/flick/README.md). provisional: model knowledge."""
SOFT_PAD = {"skin_mass_kg": 2.0e-5, "contact_k_n_m": 1000.0}
"""The soft fingertip for the flick (the user's pick by ear, 2026-12-06: "soft sounds better"): a
lighter skin surface and the flesh's give at the touch, so the grazes of a ringing string don't
tick like a nail. provisional: model knowledge (reports/strings/harp/flick/README.md)."""


def flick_gesture(m: hs.Modes, g: Gesture, pad: Pad) -> Gesture:
    """A flick with ``pad`` at the speed that releases ``g``'s energy (from rest), bisected."""
    e0 = play(m, g).release["energy_j"]
    lo, hi = 0.05, 3.0
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        try:
            e = play(m, replace(g, **FLICK, land_speed_m_s=mid), pad, max_s=0.5).release["energy_j"]
        except RuntimeError:
            e = 0.0
        lo, hi = (lo, mid) if e > e0 else (mid, hi)
    return replace(g, **FLICK, land_speed_m_s=0.5 * (lo + hi))


def quick_gesture(m: hs.Modes, g: Gesture, pad: Pad = Pad()) -> Gesture:
    """``g`` with the quick pull (``QUICK``), its grip and slide bisected to keep ``g``'s release
    energy: a player aims at the same loudness (a faster pull at the same grip is far louder: the
    bone overshoots the grip within the turn). The slide goes with the grip (``DYNAMICS``'
    mapping: 0.4 mm at 2 N plus 0.133 mm a newton)."""
    e0 = play(m, g, pad).release["energy_j"]
    lo, hi = 0.2, g.grip_n

    def at(grip: float) -> Gesture:
        return replace(g, **QUICK, grip_n=grip, slide_m=0.4e-3 + 0.133e-3 * (grip - 2.0))

    for _ in range(14):
        mid = 0.5 * (lo + hi)
        if play(m, at(mid), pad).release["energy_j"] > e0:
            hi = mid
        else:
            lo = mid
    return at(0.5 * (lo + hi))


def _place(
    m: hs.Modes,
    sw: np.ndarray,
    q0: np.ndarray,
    v0: np.ndarray,
    r_n_s_m: float,
    ramp_s: float,
    n: int,
    decim: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The finger placed on the string for ``n`` steps (FS_SIM) from the state (q0, v0): a damper
    ``r_n_s_m`` on the patch's velocity (spread weights ``sw``), both polarizations, fading in
    (raised cosine) over ``ramp_s`` through ``PLACE_LEVELS`` levels, each step exact for its level
    (the modal state space q'' + 2 sigma q' + w^2 q = -R sw (sw . q') / M). Returns the state after
    it and the end forces (2, n / decim + 1) at the output rate from the start, inclusive."""
    k = sw.size
    gain = m.bridge_force_gain()
    ef = np.zeros((2, n // decim + 1))
    ef[:, 0] = [float(gain @ q0[0]), float(gain @ q0[1])]
    if not (np.any(q0) or np.any(v0)):
        return q0, v0, ef
    h = 1.0 / FS_SIM
    steps = _level_steps(m, sw, r_n_s_m)
    x = np.vstack([q0.T, v0.T])  # (2K, 2): the polarizations as columns
    for i in range(n):
        frac = min((i + 0.5) * h / ramp_s, 1.0) if ramp_s > 0 else 1.0
        lv = round((0.5 - 0.5 * math.cos(math.pi * frac)) * PLACE_LEVELS)
        x = _level_matrix(m, sw, r_n_s_m, lv, steps) @ x
        if (i + 1) % decim == 0:
            ef[:, (i + 1) // decim] = gain @ x[:k]
    return x[:k].T.copy(), x[k:].T.copy(), ef


def _last_force(rec: dict | None) -> tuple[float, float] | None:
    """The contact force on the step before the release (needs a trace)."""
    if not rec or len(rec["f_n"]) < 2:
        return None
    return rec["f_n"][-2], rec["f_t"][-2]
