"""The bassoon's double reed (docs/woodwind/BASSOON_PLAN.md B2): Grothe's measured synthetic reed
(Selmer 270M) with its stiffening blades, on the double-reed engine's tube.

Grothe, "Experimental investigation of bassoon acoustics" (TU Dresden thesis, 2014):

- **The opening**, Fig. 4.13, model (c), the best of three fits to the reed's measured intake area
  under steady pressure: S = S0 (1 - dp / pM)^gamma, S0 8.44 mm^2, pM 9.5 kPa, gamma 1.47. The
  blades stiffen as they close ("the progressive characteristics of a reed-blade equivalent spring",
  p. 75); this, not the flow's losses, shapes the reed's flow curve (Sec. 4.2.3).
- **The flow**: Bernoulli through the intake, q = S sqrt(2 dp / rho). Grothe's global flow parameter
  (the vena contracta and the duct's losses lumped) is ~1 (0.8-1.2, Sec. 4.2.3), and a pressure
  recovery in the channel "does not significantly change" the curve (Sec. 4.1, finding 2), so the
  oboe's staple recovery (``double_reed.C_P``) is off here. Table 3.2's flow readings follow from
  the opening alone: the saturation at dp / pM = 1 / (1 + 2 gamma) = 0.253 (2.40 kPa; measured 2.4)
  and qmax = S0 0.747^gamma sqrt(2 x 2400 / rho) = 0.346 l/s (measured 0.35).
- **The dynamics**, Table 3.2: fr 1306 Hz, Qr 4.3 (the reed's admittance peak), and the blades'
  surface Sr 26 mm^2 ("rough estimates, ... greater (Sr) or smaller (Qr) by factor 2", p. 50). The
  blades' pumped flow is dV = 2 Sr dx with dS = -(4/3) w dx (S = 2/3 w h, h = h0 - 2x), a swept
  length 3 Sr / (2 w) = 2.79 mm at w 14 mm.

In the engine's terms the reed is ``double_reed``'s oscillator in area, its spring made nonlinear:
S'' + g S' = -(w_r^2 / k) (dp_c - pM (1 - (S / S0)^(1 / gamma))), k = pM / (gamma S0) so that the
small swing at rest resonates at fr; the static law is then Grothe's. The blades meeting are the
engine's stiff contact. ``simulate`` is ``double_reed.simulate``'s tube update line for line (kept
here, so the oboe's caches, keyed on double_reed.py's bytes, stay valid); with gamma 1 and the
oboe's recovery it gives ``double_reed.simulate``'s output (tests/woodwind/test_bassoon_reed.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from tutti.woodwind import double_reed as dr
from tutti.woodwind.air import (
    AIR_VISCOSITY,
    COURANT,
    FS_SIM,
    HOLE_INNER_CORR,
    HOLE_LOSS,
    HOLE_OUTER_CORR,
    LISTENER_M,
    LOSS_CORNERS_HZ,
    LOSS_REF_RADIUS_M,
    RHO,
    Bore,
    C,
    Controls,
    loss_terms,
)
from tutti.woodwind.bore_impedance import WallLoss, node_shunts

GROTHE_S0_M2 = 8.44e-6  # Fig. 4.13 model (c)
GROTHE_PM_PA = 9.5e3  # Fig. 4.13 model (c); Table 3.2's optical reading too
GROTHE_GAMMA = 1.47  # Fig. 4.13 model (c)
GROTHE_FR_HZ = 1306.0  # Table 3.2
GROTHE_QR = 4.3  # Table 3.2
GROTHE_SR_M2 = 26e-6  # Table 3.2 (rough, x 2)
GROTHE_W_M = 14e-3  # Table 3.1 / 3.2: the channel's width at the tip
GROTHE_QRES_SLOPE = 1.138e-9  # Eq. 4.29: the residual flow's slope, m^3 / (s Pa)
GROTHE_QRES_0 = 0.289e-5  # Eq. 4.29: its constant, m^3 / s
LEAK_RAMP_PA = 100.0  # the residual flow's constant ramps in over this drop (provisional: numerics)
# The closed chimneys (``simulate(chimneys=True)``): a closed hole is a side tube shut at its
# far end, admittance j (S_h / rho c) tan(k t_e), t_e = t + HOLE_INNER_CORR b (with 0.7 b this
# gives Petersen 2021 Table II's measured chimney resonances to ~2 %: 2909 / 2579 / 2681 Hz against
# 2913 / 2599 / 2747). The engine's closed hole is that admittance's low-frequency limit, the
# chimney's volume S_h t on the bore, which cannot resonate. Petersen 2021 Secs. V-VI: the closed
# chimneys' resonances (2.2-3.7 kHz) make a "region of rejection", 2200-3500 Hz (TL > 30 dB at
# 2800 Hz), the reason the radiated spectrum lacks harmonics above ~2.2 kHz below C3. With chimneys
# on, each closed hole is tan's partial fractions to the first pole, tan x = 8 x / (pi^2 - 4 x^2) +
# the rest (~ (1 - 8 / pi^2) x at low frequency): a series mass-volume branch (volume 8 / pi^2 S_h
# t, resonance pi c / (2 t_e)) beside the remaining 1 - 8 / pi^2 of the volume on the bore. The
# low-frequency volume is unchanged, so the tuning stays. Its loss is the wall's, 2 alpha c with
# alpha = 3e-5 sqrt(f) / b (Fletcher & Rossing, The Physics of Musical Instruments, 2nd ed.,
# Eq. 8.20): Q ~ 40. Only chimneys resonating below CHIMNEY_MAX_HZ get the branch (the whisper
# pip's 2 mm resonates at ~36 kHz, beyond the band and the explicit step's limit). A hole that
# opens or shuts during the run keeps its chimney, its outer end following the cover
# (``chimney_cells``; 2026-12-09, docs/woodwind/BASSOON_TUNING_HANDOFF.md T6).
CHIMNEY_BRANCH = 8 / math.pi**2
WALL_ALPHA = 3e-5  # Fletcher & Rossing Eq. 8.20: alpha = 3e-5 sqrt(f) / a (1 / m; f Hz, a m)
CLOSED_AREA_M2 = 1e-12  # an area at or below this is a closed hole
CHIMNEY_MAX_HZ = FS_SIM / 8
# A moving hole is the moving chimney while nearly shut and today's open hole once its cover has
# opened this share of the hole's area (blended linearly in between; a lifted finger passes it
# at ~b / 8 of lift): numerics, so that both limits are exact (chimney_cells' lumped open limit
# alone plays a moved-open hole 4-13 c flat on the bassoon's slurs, 2026-12-09)
MOVING_OPEN_SHARE = 0.25
# Thesis Sec. 2.4.2: the reed's equivalent volume, 1.9 cm^3 (a cylinder r 3.6 mm, l 47 mm; ~2.3 x
# the reed's geometric volume), from the played pitches against the tube's resonances.
GROTHE_VEQ_M3 = 1.9e-6
# The wall loss fitted to Grothe's measured input impedance (thesis Fig. 2.14 e, g: the heights and
# Q of B♭1's first six peaks and F3's first; scripts/woodwind/bassoon_wall_fit.py, 1.1 dB rms):
# the boundary layer's thermal share as a shunt, its loss x 1.17, plus a frequency-independent
# shunt of 0.026 Np/m at the reference radius. The engine's own loss gave B♭1's first peak Q 32
# against the measured 8.5 (design: fitted (reports/woodwind/bassoon/pp/wall_fit.json)).
GROTHE_WALL = WallLoss(scale=1.175, thermal=True, shunt_np_m=0.0265)


@dataclass(frozen=True)
class BassoonReed:
    """The reed under the lips. Defaults: Grothe's reed as measured (no lips: Table 3.2 and
    Fig. 4.13 were taken without a lip force; the lips' effect is B3's embouchure)."""

    s0_m2: float = GROTHE_S0_M2
    p_m_pa: float = GROTHE_PM_PA
    gamma: float = GROTHE_GAMMA
    f_hz: float = GROTHE_FR_HZ
    q: float = GROTHE_QR
    swept_length_m: float = 1.5 * GROTHE_SR_M2 / GROTHE_W_M
    smooth_s: float = 0.0  # double_reed's closure smoothing (x S0); 0: Grothe's area as is
    inv_sc2: float = 0.0  # double_reed's recovery C_P / S_c^2 (Grothe: none)
    volume_m3: float = 0.0  # a lumped volume at the first node (the channel is in the bore)
    # Grothe's global flow parameter (thesis Sec. 4.2.3: the vena contracta and the duct's losses
    # lumped, 0.8-1.2 measured, ~1): q = flow_coef S sqrt(2 dp / rho)
    flow_coef: float = 1.0
    # The slit's viscous flow (docs/woodwind/REED_LAB_HANDOFF.md Step 1 (a); off at 0): Poiseuille's
    # drop 12 mu l w^2 q / S^3 (a rectangular slit of width w, height S / w, length l) in series
    # with Bernoulli. Grothe 2014 pp. 72-81: below ~0.3 mm the vena contracta vanishes and
    # Poiseuille fits the measured flow past 0.5 pM. l is the length over which the blades stand
    # nearly parallel at the tip (provisional: model knowledge, 0.5-4 mm, the oboe's hook ``vs``);
    # w is the tip's width (Grothe Table 3.1; a lens of the same area gives pi^2 / 12 = 0.82 x the
    # drop). ``slit_share``: the share of the viscous drop the blades feel (0.5: its mean along the
    # slit, the oboe's VISC_SHARE; provisional: model knowledge).
    slit_l_m: float = 0.0
    slit_share: float = 0.5
    slit_w_m: float = GROTHE_W_M
    # Grothe's residual flow (thesis Eq. 4.29, Fig. 4.23; off at 0, 1 = his fit): the lipped reed
    # passes q_res = 1.138e-9 dp + 2.89e-6 m^3/s even shut, "independently of the embouchure"; he
    # adds it to the flow for any dp > 0 (Eq. 4.30) and fitted Tables 4.1-4.2 with it ("the
    # lateral contact area of the reed blade most probably is not air-tight"). Here a conductance
    # in parallel with the intake, solved with the node. The constant term ramps in over the first
    # LEAK_RAMP_PA of drop (provisional: numerics, so the flow is continuous at dp = 0).
    leak_scale: float = 0.0

    @property
    def slit_k(self) -> float:
        """Poiseuille's R S^3 (Pa s m^3): R = slit_k / S^3."""
        return 12 * AIR_VISCOSITY * self.slit_l_m * self.slit_w_m**2

    @property
    def k_pa_m2(self) -> float:
        """The spring's scale: the small swing at rest resonates at f_hz."""
        return self.p_m_pa / (self.gamma * self.s0_m2)

    @property
    def damping_s(self) -> float:
        return 2 * math.pi * self.f_hz / self.q

    def static_area(self, dp_pa: np.ndarray) -> np.ndarray:
        """Grothe's S(dp): the intake's area under a steady pressure difference."""
        x = np.clip(1 - np.asarray(dp_pa, float) / self.p_m_pa, 0.0, None)
        return self.s0_m2 * x**self.gamma

    def static_flow(self, dp_pa: np.ndarray) -> np.ndarray:
        """Bernoulli through it (m^3/s)."""
        dp = np.asarray(dp_pa, float)
        return self.static_area(dp) * np.sqrt(2 * np.clip(dp, 0.0, None) / RHO)

    def operating_point(self, dp_pa: float) -> tuple[float, float]:
        """The reed at rest under a steady drop dp across it (the tube's DC drop neglected), with
        the slit's viscous flow: (area m^2, flow m^3/s). The blades feel the Bernoulli drop plus
        ``slit_share`` of the viscous one, so the opening lies between static_area(dp) and that at
        (1 - slit_share) of it. Without the slit: (static_area(dp), static_flow(dp))."""
        if self.slit_l_m <= 0 or dp_pa <= 0:
            return float(self.static_area(dp_pa)), float(self.static_flow(dp_pa))

        def flow(s: float) -> float:  # dp = rho q^2 / (2 (cf s)^2) + R(s) q
            if s <= 0:
                return 0.0
            a = 0.5 * RHO / (self.flow_coef * s) ** 2
            rv = self.slit_k / s**3
            return 2 * dp_pa / (rv + math.sqrt(rv * rv + 4 * a * dp_pa))

        def resid(s: float) -> float:
            q = flow(s)
            felt = dp_pa - (1 - self.slit_share) * self.slit_k / s**3 * q if s > 0 else dp_pa
            return s - float(self.static_area(felt))

        lo, hi = float(self.static_area(dp_pa)), self.s0_m2  # resid(lo) <= 0 <= resid(hi)
        if resid(lo) >= 0:
            return lo, flow(lo)
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if resid(mid) < 0:
                lo = mid
            else:
                hi = mid
        s = 0.5 * (lo + hi)
        return s, flow(s)


# Grothe 2014 Tables 4.1-4.2 (p. 90): the reed's flow parameters under a lip, regressed on the
# pressure difference dp (kPa) and the lip force Fl (N) at five lip positions (mm from the tip):
# qA = a0 + a1 dp + a2 Fl + a3 1e-3 dp^2 + a4 Fl^2 (l/s), pM likewise (kPa), for his Eq. 4.28,
# q = qA (1 - dp / pM)^(3/2) (dp / pM)^(1/2): this reed's law at gamma 3/2,
# S0 = qA / sqrt(2 pM / rho).
LIP_POS_MM = (7.0, 8.25, 9.5, 10.75, 12.0)
QA_COEF = ((1.633, -0.032, -0.734, -0.336, 0.081), (1.667, -0.026, -0.639, -0.583, 0.064),
           (1.591, -0.022, -0.462, -0.316, 0.035), (1.588, -0.019, -0.383, -0.236, 0.025),
           (1.558, -0.017, -0.301, 0.012, 0.017))  # fmt: skip
PM_COEF = ((13.245, -0.197, -3.469, 0.923, 0.259), (12.696, -0.192, -2.402, 3.151, 0.073),
           (12.325, -0.148, -1.801, 2.314, 0.045), (12.284, -0.131, -1.483, 2.561, 0.037),
           (12.189, -0.097, -1.333, 1.115, 0.053))  # fmt: skip
GROTHE_LIP_POS_MM = 10.75  # Grothe 2012 / 2015: "an intermediate value for the ... lower lip"
# Grothe 2012 (Acoustics 2012 Nantes) Fig. 4: the lipped reed's resonance and quality factor against
# its initial slit height h (mm; the lip at 10.75 mm), increasing-pressure markers, read by eye from
# the 300-dpi page (Claude, 2026-12-06; +-0.02 kHz, +-0.3).
FIG4_H_MM = (0.27, 0.35, 0.53, 0.65, 0.77, 0.92, 1.03, 1.17, 1.33)
FIG4_FR_KHZ = (1.79, 1.80, 1.83, 1.84, 1.82, 1.79, 1.73, 1.61, 1.40)
FIG4_QR = (5.45, 5.6, 5.6, 5.6, 5.55, 6.3, 6.9, 9.0, 10.1)


def _regress(coef: tuple, fl_n: float, dp_kpa: float) -> float:
    a0, a1, a2, a3, a4 = coef
    return a0 + a1 * dp_kpa + a2 * fl_n + a3 * 1e-3 * dp_kpa**2 + a4 * fl_n**2


def embouchure(
    lip_force_n: float, lip_pos_mm: float = GROTHE_LIP_POS_MM, at_dp_pa: float = 0.0, **kw
) -> BassoonReed:
    """Grothe's reed under a lip (Tables 4.1-4.2, linear between his lip positions), its rest
    opening and closing pressure read at ``at_dp_pa`` (0: the reed at rest under the lip, a
    reduction of his pressure-dependent fit; the fit spans lip forces ~1-6 N, Fig. 4.22c). gamma
    3/2 (his Eq. 4.28); the resonance and quality factor from Grothe 2012 Fig. 4 at the slit
    height h = S0 / (2/3 w), unless given in ``kw``."""
    xs = LIP_POS_MM
    k = int(np.clip(np.searchsorted(xs, lip_pos_mm) - 1, 0, len(xs) - 2))
    a = (lip_pos_mm - xs[k]) / (xs[k + 1] - xs[k])
    dp = at_dp_pa / 1e3

    def at(table):
        return (1 - a) * _regress(table[k], lip_force_n, dp) + a * _regress(
            table[k + 1], lip_force_n, dp
        )

    qa = at(QA_COEF) * 1e-3
    pm = at(PM_COEF) * 1e3
    if qa <= 0 or pm <= 0:
        raise ValueError(f"lip force {lip_force_n} N is outside Grothe's fit")
    s0 = qa / math.sqrt(2 * pm / RHO)
    h_mm = 1.5 * s0 / GROTHE_W_M * 1e3
    kw.setdefault("f_hz", float(np.interp(h_mm, FIG4_H_MM, FIG4_FR_KHZ)) * 1e3)
    kw.setdefault("q", float(np.interp(h_mm, FIG4_H_MM, FIG4_QR)))
    return BassoonReed(s0_m2=s0, p_m_pa=pm, gamma=1.5, **kw)


def pump_volume_m3(reed: BassoonReed) -> float:
    """The blades' pumped flow as a small-signal volume at rest: rho c^2 l_b |dS/dp|."""
    return RHO * C * C * reed.swept_length_m * reed.gamma * reed.s0_m2 / reed.p_m_pa


def with_grothe_veq(reed: BassoonReed, channel_m3: float) -> BassoonReed:
    """The reed with a lumped volume at its tip that makes its equivalent volume Grothe's (the
    channel, in the bore, plus the blades' pumping, plus the lump = GROTHE_VEQ_M3): B3, decision
    8(b) (the user, 2026-12-06). It brings the low notes to pitch and the formants to Grothe's."""
    lump = max(GROTHE_VEQ_M3 - channel_m3 - pump_volume_m3(reed), 0.0)
    return replace(reed, volume_m3=lump)


def chimney_cells(b_m, t_m) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """A moving hole's chimney (``simulate(chimneys=True)`` with a fingering that changes;
    docs/woodwind/BASSOON_TUNING_HANDOFF.md T6): the same side tube whether its cover is up or
    down, its outer end an orifice whose area follows the cover. Lumped as the bore, an inner mass
    m_a (with the wall's resistance r), a volume c at X, an outer mass m_b, then the orifice
    (``simulate``'s l_out, jet loss and radiation at the area ah(t)):

    - shut (ah -> 0, the orifice's mass and loss unbounded): X is closed, and m_a, c, r are the
      fixed branch's m_br, c_br, r_br (CHIMNEY_BRANCH of the volume, the resonance pi c / (2 t_e):
      Petersen 2021 Table II's chimney resonances to ~2 %, as the fixed branch);
    - open: m_a + m_b is the open hole's inner mass l_in = rho t_e / S_h, today's low-frequency
      inertance; but the volume c sits behind m_a, not on the bore, which alone plays a moved-open
      hole 4-13 c flat. So ``simulate`` blends the cells into today's open hole (its chimney's
      whole volume on the bore) as the cover opens past MOVING_OPEN_SHARE: both limits exact.

    m_b is held at >= 5 % of l_in (for t_e > 2 t; no bassoon hole). Returns (m_a, c, r, m_b)."""
    b = np.asarray(b_m, float)
    t = np.asarray(t_m, float)
    s_h = math.pi * b * b
    t_e = t + HOLE_INNER_CORR * b
    c = CHIMNEY_BRANCH * s_h * t / (RHO * C * C)
    w0 = math.pi * C / (2 * t_e)
    m_a = 1 / (w0**2 * c)
    r = 2 * WALL_ALPHA * np.sqrt(w0 / (2 * math.pi)) / b * C * m_a
    l_in = RHO * t_e / s_h
    return m_a, c, r, np.maximum(l_in - m_a, 0.05 * l_in)


def _elastic(s: float, s0: float, inv_gamma: float) -> float:
    """1 - sgn(s) |s / s0|^(1 / gamma): the spring's pressure / pM (linear for gamma 1)."""
    if inv_gamma == 1.0:
        return 1.0 - s / s0
    r = abs(s) / s0
    return 1.0 - math.copysign(r**inv_gamma, s) if r > 0 else 1.0


def simulate(
    bore: Bore,
    ctl: Controls,
    reed: BassoonReed,
    chimneys: bool = False,
    wall: WallLoss | None = None,
    forced_area_m2: np.ndarray | None = None,
    probe_x_m: float | None = None,
    drive_flow_m3s: np.ndarray | None = None,
    sources: bool = False,
    reed_track: dict[str, np.ndarray] | None = None,
) -> dict[str, np.ndarray]:
    """Runs the instrument (``double_reed.simulate``'s tube; this reed). Returns 'radiated' (Pa at
    1 m), 'mouthpiece' (Pa at the first node), 'reed' (the intake's area, m^2) and 'flow' (m^3/s),
    at FS_SIM. ``chimneys``: the closed holes resonate (CHIMNEY_BRANCH); a hole that is shut for
    some of the run and moves is a chimney whose outer end follows the cover (chimney_cells).
    ``wall``: the bore's wall loss (``bore_impedance.WallLoss``; None: the engine's).
    ``forced_area_m2``: the intake's area per sample, imposed in place of the reed's motion (the
    "hand of God" diagnostic, scripts/woodwind/bassoon_pp_god.py; the flow law, the blades' pumping
    and the tube stay). ``probe_x_m``: also return 'probe', the bore's pressure that far from the
    tip (linear between the nodes; Ishibashi & Idogawa 1985's probe sat 30-40 mm in, Grothe 2015's
    at 30 mm). ``drive_flow_m3s``: the volume flow into the first node per sample, in place of the
    reed's (held at rest, no pumping): a linear flow source, as Grothe & Amengual Gari 2019's valve
    (the reed-to-room transfer, scripts/woodwind/bassoon_reed_to_room.py). ``sources``: also return
    'hole_flows' (n x holes) and 'bell_flow' (m^3/s out of each opening), to radiate to other places
    (scripts/woodwind/bassoon_directivity.py). ``reed_track``: the reed under a moving lip, per
    sample: 's0_m2', 'p_m_pa', 'f_hz', 'q' (arrays of n; the blades' position carries over, the
    lump stays ``reed.volume_m3``; scripts/woodwind/bassoon_crow.py's human takes). None: ``reed``
    throughout."""
    dt = 1.0 / FS_SIM
    dx = C * dt / COURANT
    n_cells = int(bore.length_m / dx)
    extra = bore.length_m - n_cells * dx
    nn = n_cells + 1
    x_node = np.arange(nn) * dx
    r_node = bore.radius(x_node)
    r_half = bore.radius(x_node[:-1] + dx / 2)
    s_node = math.pi * r_node**2
    s_half = math.pi * r_half**2
    vol = s_node * dx
    vol[0] /= 2
    vol[-1] /= 2
    vol[0] += reed.volume_m3
    nh = len(bore.hole_x_m)
    b = np.asarray(bore.hole_b_m, float)
    t = np.asarray(bore.hole_t_m, float)
    hole_s = math.pi * b * b
    pos = np.asarray(bore.hole_x_m, float) / dx
    j = np.floor(pos).astype(int)
    a = pos - j
    if np.any(j < 1) or np.any(j + 1 > n_cells - 1):
        raise ValueError(f"holes must sit inside the bore: {bore.hole_x_m}")
    w_hole = np.zeros((nn, nh))
    w_hole[j, np.arange(nh)] += 1 - a
    w_hole[j + 1, np.arange(nh)] += a
    ah = np.maximum(
        np.asarray(ctl.hole_area_m2, float).reshape(-1, nh) if nh else np.ones((1, 0)), 1e-14
    )
    shut = np.zeros(nh, bool)
    mov = np.zeros(nh, bool)
    if chimneys and nh:
        f_chim = C / (4 * (t + HOLE_INNER_CORR * b))
        # a hole whose area changes in the run and is shut some of it: the moving chimney
        # (chimney_cells); a hole shut throughout: the fixed branch below; the rest as without
        # chimneys (open throughout, or moving but never shut: the open hole with its area)
        closes = np.any(ah <= CLOSED_AREA_M2, axis=0)
        varies = np.any(ah != ah[:1], axis=0)
        mov = varies & closes & (f_chim < CHIMNEY_MAX_HZ)
        shut = (ah[0] <= CLOSED_AREA_M2) & ~varies & (f_chim < CHIMNEY_MAX_HZ)
    vol += w_hole @ (hole_s * t * np.where(shut | mov, 1 - CHIMNEY_BRANCH, 1.0))
    ib = np.flatnonzero(shut)
    t_e = t[ib] + HOLE_INNER_CORR * b[ib]
    c_br = CHIMNEY_BRANCH * hole_s[ib] * t[ib] / (RHO * C * C)
    w0_br = math.pi * C / (2 * t_e)
    m_br = 1 / (w0_br**2 * c_br)
    r_br = 2 * WALL_ALPHA * np.sqrt(w0_br / (2 * math.pi)) / b[ib] * C * m_br
    u_br = np.zeros(ib.size)
    v_br = np.zeros(ib.size)
    kp = dt * RHO * C * C / vol
    kp_in = kp[1:-1]
    w_inj = kp[:, None] * w_hole
    w_t = np.ascontiguousarray(w_hole.T)
    w_inj_br = w_inj[:, ib]
    l_in = RHO * (t + HOLE_INNER_CORR * b) / hole_s
    l_out = RHO * HOLE_OUTER_CORR * b / ah
    k_hole = HOLE_LOSS * RHO / (2 * ah * ah)
    g_rad = 1.0 / (ah / (RHO * C) + dt / l_out)
    visc = bool(dr.HOLE_VISCOUS) and nh > 0
    if visc:
        r0_h, rk_h = dr.hole_loss_terms(l_in, b)
        r_visc = r0_h + rk_h.sum(axis=0)
        km_h = np.array([[1 - math.exp(-2 * math.pi * fk * dt)] for fk in LOSS_CORNERS_HZ])
        mh = np.zeros((len(LOSS_CORNERS_HZ), nh))
    # The moving chimneys (chimney_cells): bore - m_a - X (the branch's volume) - m_b - the outer
    # orifice under the cover (today's l_out, jet loss and radiation at the area ah(t)), blended
    # into today's open hole (with its whole chimney volume on the bore) as the cover opens past
    # MOVING_OPEN_SHARE of the hole: shut it is the fixed branch exactly, open today's open hole.
    im = np.flatnonzero(mov)
    if im.size:
        m_a, c_m, r_m, m_b = chimney_cells(b[im], t[im])
        ua_m = np.zeros(im.size)
        px_m = np.zeros(im.size)
        ub_m = np.zeros(im.size)
        uo_m = np.zeros(im.size)  # today's open hole's own flow (its state)
        phi_m = np.zeros(im.size)
        if visc:
            r_visc_m, rk_m = r_visc[im], rk_h[:, im]
            mh_m = np.zeros((len(LOSS_CORNERS_HZ), im.size))
        w_open = np.clip(ah[:, im] / (MOVING_OPEN_SHARE * hole_s[im]), 0.0, 1.0)
        nodes_m = np.unique(np.concatenate([j[im], j[im] + 1]))
        vol_m0 = vol[nodes_m].copy()
        dv_m = w_hole[nodes_m][:, im] * (CHIMNEY_BRANCH * hole_s[im] * t[im])[None, :]
        w_last = np.full(im.size, -1.0)
    z_half = RHO * C / s_half
    scale = LOSS_REF_RADIUS_M / r_half
    if wall is None:
        alpha0, alpha_k = loss_terms()
    else:
        alpha0, alpha_k, _, _ = wall.terms()
    a0 = COURANT * alpha0 * dx * scale
    c0 = (1 - a0) / (1 + a0)
    c1 = COURANT / (z_half * (1 + a0))
    km = np.array([[1 - math.exp(-2 * math.pi * fk * dt)] for fk in LOSS_CORNERS_HZ])
    c2 = 2 * COURANT * dx * alpha_k[:, None] * scale[None, :] / (1 + a0)[None, :]
    r_end = float(r_node[-1])
    s_end = math.pi * r_end**2
    l_bell = RHO * (0.61 * r_end + extra) / s_end
    r_bell = RHO * C / s_end
    beta = dt / (2 * l_bell)
    kpn = kp[-1]
    den_n = 1 + kpn * beta / 2 + kpn / r_bell
    # The wall's shunt loss at the nodes (bore_impedance.node_shunts): a flow g0 p plus, per
    # corner, gk times the pressure's high-pass (p minus its low-pass pl), as the cells' series
    # loss does with the flow. Explicit: kp g < 2 c dt alpha r_ref / r ~ 1e-2.
    shunt = wall is not None and (wall.thermal or wall.shunt_np_m > 0)
    if shunt:
        g0_sh, gk_sh = node_shunts(wall, r_node, s_node, dx)
        kg0 = kp * g0_sh
        kgk = kp[None, :] * gk_sh
        pl = np.zeros((len(LOSS_CORNERS_HZ), nn))
    # The reed.
    w2 = (2 * math.pi * reed.f_hz) ** 2
    k_r = reed.k_pa_m2
    s0, pm_r = reed.s0_m2, reed.p_m_pa
    inv_gamma = 1.0 / reed.gamma
    g_reed = reed.damping_s
    w2_c = dr.CONTACT_STIFFNESS * w2
    g_c = 2 * math.sqrt(w2_c)
    sm = reed.smooth_s
    inv_sc2 = reed.inv_sc2
    cf = reed.flow_coef
    lb = reed.swept_length_m
    kp0 = float(kp[0])
    slit_k = reed.slit_k if reed.slit_l_m > 0 else 0.0
    slit_share = reed.slit_share
    leak_a = reed.leak_scale * GROTHE_QRES_SLOPE
    leak_b = reed.leak_scale * GROTHE_QRES_0
    if leak_a > 0 and slit_k > 0:
        raise NotImplementedError("the residual flow and the slit together")

    n = ctl.mouth_pa.size
    p = np.zeros(nn)
    q = np.zeros(nn - 1)
    m = np.zeros((len(LOSS_CORNERS_HZ), nn - 1))
    u = np.zeros(nh)
    phi_o = np.zeros(nh)
    u_hist = np.zeros((n, nh))
    bell_hist = np.zeros(n)
    u_bell = 0.0
    s = s_prev = s0
    dpc = 0.0
    out_flow = np.zeros(n)
    out_mp = np.zeros(n)
    out_s = np.zeros(n)
    out_q = np.zeros(n)
    if probe_x_m is not None:
        jp = min(int(probe_x_m / dx), nn - 2)
        ap = probe_x_m / dx - jp
        out_probe = np.zeros(n)
    pm_arr, tongue_arr = ctl.mouth_pa, ctl.tongue
    if reed_track is not None:
        tr_s0, tr_pm = reed_track["s0_m2"], reed_track["p_m_pa"]
        tr_f, tr_q = reed_track["f_hz"], reed_track["q"]
    one_row = ah.shape[0] == 1
    for i in range(n):
        ih = 0 if one_row else i
        dq = q - m
        m += km * dq
        q *= c0
        q -= c1 * (p[1:] - p[:-1])
        q -= (c2 * dq).sum(axis=0)
        if nh:
            if im.size:
                u[im] = uo_m  # today's open hole steps on its own state
                wm = w_open[ih]
                if np.any(wm != w_last):  # the blended share's chimney volume on the bore
                    vol_n = vol_m0 + dv_m @ wm
                    kp[nodes_m] = dt * RHO * C * C / vol_n  # (kp_in is kp's view)
                    w_inj[nodes_m] = kp[nodes_m, None] * w_hole[nodes_m]
                    w_inj_br[nodes_m] = w_inj[nodes_m][:, ib]
                    if shunt:
                        kg0[nodes_m] = kp[nodes_m] * g0_sh[nodes_m]
                        kgk[:, nodes_m] = kp[None, nodes_m] * gk_sh[:, nodes_m]
                    w_last = wm
            ph = w_t @ p
            lo = l_out[ih]
            gr = g_rad[ih]
            if visc:
                u = (l_in * u / dt + ph + gr * phi_o / lo + (rk_h * mh).sum(axis=0)) / (
                    l_in / dt + k_hole[ih] * np.abs(u) + gr + r_visc
                )
                mh += km_h * (u - mh)
            else:
                u = (l_in * u / dt + ph + gr * phi_o / lo) / (
                    l_in / dt + k_hole[ih] * np.abs(u) + gr
                )
            phi_o += dt * gr * (u - phi_o / lo)
            if ib.size:  # the closed chimneys' mode, symplectic Euler (no numerical damping)
                u_br = (m_br * u_br / dt + ph[ib] - v_br / c_br) / (m_br / dt + r_br)
                v_br += dt * u_br
            if im.size:  # the moving chimneys, the same scheme: inner mass, outer, then X
                uo_m = u[im].copy()
                ua_m = (m_a * ua_m / dt + ph[im] - px_m) / (m_a / dt + r_m)
                lo_m, gr_m = lo[im], gr[im]
                if visc:
                    ub_m = (m_b * ub_m / dt + px_m + gr_m * phi_m / lo_m
                            + (rk_m * mh_m).sum(axis=0)) / (
                        m_b / dt + k_hole[ih][im] * np.abs(ub_m) + gr_m + r_visc_m
                    )  # fmt: skip
                    mh_m += km_h * (ub_m - mh_m)
                else:
                    ub_m = (m_b * ub_m / dt + px_m + gr_m * phi_m / lo_m) / (
                        m_b / dt + k_hole[ih][im] * np.abs(ub_m) + gr_m
                    )
                phi_m += dt * gr_m * (ub_m - phi_m / lo_m)
                px_m += dt * (ua_m - ub_m) / c_m
                u[im] = (1 - wm) * ua_m + wm * uo_m  # the bore feels the blend
        # The reed, from the constriction's pressure difference at step i.
        pm = pm_arr[i]
        tg = tongue_arr[i]
        if reed_track is not None:
            s0 = float(tr_s0[i])
            pm_r = float(tr_pm[i])
            w2 = (2 * math.pi * float(tr_f[i])) ** 2
            k_r = pm_r / (reed.gamma * s0)
            g_reed = 2 * math.pi * float(tr_f[i]) / float(tr_q[i])
            w2_c = dr.CONTACT_STIFFNESS * w2
            g_c = 2 * math.sqrt(w2_c)
        force = -(w2 / k_r) * (dpc - pm_r * _elastic(s, s0, inv_gamma))
        g = g_reed
        if s < 0:
            force -= w2_c * s
            g += g_c
        if tg > 0:
            force -= tg * w2_c * s
            g += tg * g_c
        hg = 0.5 * g * dt
        s_new = (2 * s - (1 - hg) * s_prev + dt * dt * force) / (1 + hg)
        if forced_area_m2 is not None:
            s_new = forced_area_m2[i]
        if drive_flow_m3s is not None:
            s_new = s
        u_swept = -lb * (max(s_new, 0.0) - max(s, 0.0)) / dt
        s_prev, s = s, s_new
        # Pressures to step i + 1.
        if shunt:
            dpl = p - pl
            pl += km * dpl
            p -= kg0 * p + (kgk * dpl).sum(axis=0)
        p[1:-1] -= kp_in * (q[1:] - q[:-1])
        if nh:
            p -= w_inj @ u
            if ib.size:
                p -= w_inj_br @ u_br
        pn0 = p[-1]
        pn1 = (pn0 + kpn * (q[-1] - u_bell - beta * pn0 / 2)) / den_n
        u_bell_new = u_bell + beta * (pn0 + pn1)
        bell_out = 0.5 * (u_bell + u_bell_new) + pn1 / r_bell
        u_bell = u_bell_new
        p[-1] = pn1
        # The first node with the reed's flow, implicit: p0' = base + kp0 q.
        base = p[0] + kp0 * (u_swept - q[0])
        d = pm - base
        se = s * s / (s + sm * s0) if s > 0 else 0.0
        # Grothe's residual flow in parallel (leak_a dp + ql, dp = d - kp0 q): the intake's solve
        # with the node's gain kq and drop dq in place of kp0 and d, exactly.
        kq, dq = kp0, d
        leaky = leak_a > 0 and d > 0 and drive_flow_m3s is None
        if leaky:
            ql = leak_b * min(d / LEAK_RAMP_PA, 1.0)
            kq = kp0 / (1 + kp0 * leak_a)
            dq = (d - kp0 * ql) / (1 + kp0 * leak_a)
        if drive_flow_m3s is not None:
            qr = float(drive_flow_m3s[i])
            dpc = d
        elif se > 1e-13 and dq != 0:
            inv_s2 = 1.0 / (cf * cf * se * se)
            gq = max(inv_s2 - inv_sc2, dr.RECOVERY_FLOOR * inv_s2) if dq > 0 else inv_s2
            aa = 0.5 * RHO * gq
            if slit_k > 0:  # Poiseuille's R in series, implicit with the node
                rv = slit_k / (se * se * se)
                kk = kp0 + rv
                qr = math.copysign(2 * abs(d) / (kk + math.sqrt(kk * kk + 4 * aa * abs(d))), d)
                dpc = 0.5 * RHO * qr * abs(qr) * inv_s2 + slit_share * rv * qr
            else:
                qr = math.copysign(2 * abs(dq) / (kq + math.sqrt(kq * kq + 4 * aa * abs(dq))), dq)
                dpc = 0.5 * RHO * qr * abs(qr) * inv_s2
        else:
            qr = 0.0
            dpc = dq
        if leaky:
            qr += leak_a * dpc + ql
        p[0] = base + kp0 * qr
        out_flow[i] = bell_out + u.sum()
        u_hist[i] = u
        if im.size:  # a moving chimney radiates what leaves its orifice
            u_rad = (1 - wm) * ub_m + wm * uo_m
            out_flow[i] += (u_rad - u[im]).sum()
            u_hist[i, im] = u_rad
        bell_hist[i] = bell_out
        out_mp[i] = p[0]
        out_s[i] = max(se, 0.0)
        out_q[i] = qr
        if probe_x_m is not None:
            out_probe[i] = (1 - ap) * p[jp] + ap * p[jp + 1]
    if LISTENER_M > 0:  # each source from its own distance and delay, abeam the middle
        t_s = np.arange(n) * dt
        mid = bore.length_m / 2
        xs = list(bore.hole_x_m) + [bore.length_m]
        flows = [u_hist[:, k] for k in range(nh)] + [bell_hist]
        radiated = np.zeros(n)
        for xk, fk in zip(xs, flows, strict=True):
            r = math.hypot(LISTENER_M, xk - mid)
            dk = np.gradient(fk, dt)
            radiated += np.interp(t_s - r / C, t_s, dk, left=0.0) * (LISTENER_M / r)
        radiated *= RHO / (4 * math.pi)
    else:
        radiated = RHO / (4 * math.pi) * np.gradient(out_flow, dt)
    out = {"radiated": radiated, "mouthpiece": out_mp, "reed": out_s, "flow": out_q}
    if probe_x_m is not None:
        out["probe"] = out_probe
    if sources:
        out["hole_flows"] = u_hist
        out["bell_flow"] = bell_hist
    return out
