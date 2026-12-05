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
4. after ``slide_m`` of sliding the string reaches the pad's edge and leaves (Chadefaux 2013
   Fig. 2): the contact ends. The force falls as a step, softened only by the skin's compliance:
   a stronger pull slides faster, so the slip is shorter and the release brighter.

The release's numbers (the string's displacement and velocity at the contact, the kinetic share,
the slipping time, the polarization) emerge; they are checked against Chadefaux 2012's measured
ranges in ``tests/strings/test_harp_finger.py``.

**Skin noise** (the friction modulated by the fingerprint's ridges) is an option, off: not yet
checked against the real precursor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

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
    width_m: float = 0.02  # the contact along the string (Chadefaux et al. 2012 Sec. IV.A.5)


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


DYNAMICS = {
    "p": Gesture(grip_n=2.0, slide_m=0.4e-3),
    "mf": Gesture(grip_n=5.0, slide_m=0.8e-3),
    "f": Gesture(grip_n=8.0, slide_m=1.2e-3),
}
"""p / mf / f as gestures: the grip and the slide grow together (Chadefaux 2013 Sec. VI: "when the
player touches the string from a longer distance ds from the fingertip, it may be induced by the
intention to play the note louder"; Tables III and V's ranges). provisional: the mapping."""

POSITION_POINTS = ((9, 0.33), (16, 0.35), (23, 0.385), (30, 0.385))
"""Where harpists pluck (fraction of L from the board), by string: Chadefaux et al. 2012 Fig. 7;
held at the ends."""


def plucking_position(label: str) -> float:
    i = -1 if label == "00" else int(label)
    xs, ys = zip(*POSITION_POINTS, strict=True)
    return float(np.interp(i, xs, ys))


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
    bone = x - g.gap_m * nrm  # the pad surface's rest point
    y = bone.copy()  # the skin node
    w = np.zeros(2)  # its velocity
    e_p = e_s = e_t = 0.0  # the pulp's and skin layer's extensions (n), the skin's shear (t)
    # the pull's speed: the bone's travel to the grip over stick_s (statics; the pulp lags, so
    # the real sticking time comes out a little shorter: reported)
    travel = g.grip_n * (
        1 / k_static + 1 / pad.skin_k_n_m + 1 / (pad.pulp_k_n_m + pad.pulp_c_a_n_s_m / g.stick_s)
    )
    v_pull = travel / max(g.stick_s - 0.5 * g.ramp_s, 1e-3)
    phase = 0  # 0 approach, 1 pull, 2 turn, 3 released
    t_land = t_turn = t_slip = -1.0
    stuck_off = 0.0  # the string's tangential place on the skin while it sticks
    slid = 0.0
    sliding = False
    tilt = 0.0
    tilt_slip = float("nan")
    at_slip = (float("nan"), float("nan"))
    n_max = int(max_s * FS_SIM)
    decim = round(FS_SIM / fs_out)
    end_f = np.zeros((2, n_max // decim + 2))
    rec = {k: [] for k in ("f_n", "f_t", "x_a", "x_b", "phase")} if trace else None
    f_vec = np.zeros(2)
    felt = 0.0  # the pull as the hand feels it (low-passed over sense_s)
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
        xf = np.array([float(sw @ z[0].real), float(sw @ z[1].real)])
        # --- the contact
        f_n = f_t = 0.0
        if phase < 3:
            rel = xf - bone  # the string rel. the bone
            gap = float(rel @ nrm) - y_n0
            if gap < 0.0:  # touching: stick first
                if phase == 0:
                    phase, t_land = 1, t
                    stuck_off = float(rel @ tan) - y_t0
                f_n = -gap / (comp + cn)
                f_t = (stuck_off - (float(rel @ tan) - y_t0)) / (comp + ct)
                mu = pad.mu
                if rng_ridge is not None and sliding:
                    mu *= 1.0 + g.ridge_noise * float(rng_ridge.standard_normal())
                if abs(f_t) > mu * f_n:
                    f_t = math.copysign(mu * f_n, f_t)
                    new_off = float(rel @ tan) - y_t0 + (comp + ct) * f_t
                    slid += abs(new_off - stuck_off)
                    stuck_off = new_off
                    if not sliding and phase == 2:
                        sliding, t_slip, tilt_slip = True, t, tilt
                        at_slip = (math.hypot(f_n, f_t), math.hypot(*xf))
                felt += (math.hypot(f_n, f_t) - felt) * h / g.sense_s
                if phase == 1 and felt >= g.grip_n:
                    phase, t_turn = 2, t
                if sliding and slid >= g.slide_m:
                    phase = 3  # the pad's edge: the string leaves
                    release_i = i
                    f_n = f_t = 0.0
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
        if i % decim == 0:
            end_f[:, i // decim] = [float(gain @ z[0].real), float(gain @ z[1].real)]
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
    out = end_f[:, : n_steps // decim + 1]
    return Window(
        q=q,
        v=v,
        end_force=out,
        fs_out=FS_SIM / decim,
        n_steps=n_steps,
        landed_s=t_land,
        turn_s=t_turn,
        slip_s=t_slip,
        release=release,
        trace={k: np.array(val) for k, val in rec.items()} if rec is not None else {},
    )


def _last_force(rec: dict | None) -> tuple[float, float] | None:
    """The contact force on the step before the release (needs a trace)."""
    if not rec or len(rec["f_n"]) < 2:
        return None
    return rec["f_n"][-2], rec["f_t"][-2]
