"""The bow as a struck body (col legno battuto, docs/strings/CELLO_PLAN.md "Col legno"): the stick
a tapered pernambuco beam in its bending (the in-plane direction, the plane of stick and hair),
with its head and frog, held at the frog by the hand, struck on the string through a Hertz contact
of wood across its grain on the string.

Sources:

- **G11** Gough, "The violin bow: Taper, camber and flexibility", JASA 130 (2011) 4105-4116 (web:
  https://knutsacoustics.com/files/gough-taper,-jasa-camber-and-flexibility.pdf): the Tourte taper
  (Vuillaume / Fetis, eq. 13 / 19: d = -6.22 + 5.14 log10(x + 175) mm from the head end over the
  upper 590 mm, 8.6 mm over the lower 110 mm of a 700 mm stick) and its generalization (eq. 21,
  d_U + (d_L - d_U) log(x / K + 1) / log(L / K + 1)); Woolhouse's measured cello bow (Fig. 6:
  6.3 mm at the head end to 9.4 mm, the tapered length ~590 mm, the points to ~720 mm); the
  frog and head as levers 24 / 18 mm high (Fig. 7).
- **G12** Gough, "Violin bow vibrations", JASA 131 (2012) 4152-4163 (web:
  https://knutsacoustics.com/files/gough-violin-bow-vibrations.pdf): E 22 GPa along the grain,
  rho 1200 kg/m^3 (Askenfelt's typical values); a rigid head of 1.2 g and frog of 10 g; the free
  bow's computed in-plane modes with the frog 50.7 / 141 / 280 / 468 / 698 / 979 / 1288 Hz,
  without it 56.9 / 152.3 / 296 / 489 / 728 / 1015 / 1345 (Table I); holding the bow damps its
  modes "dramatically" (Fig. 5; Bissinger & Ye: x 2.5 in damping, -2.6 % in frequency), his
  model's illustrative stick Q 10; the bow's own radiation negligible ("almost certainly much
  less than" taps on the bridge, p. 4158), so the bow's sound reaches the air through the string.

The beam: Euler-Bernoulli Hermite elements with the taper's EI and rho A per element, the hair's
tension as an axial compression (its geometric stiffness), the head and frog as point masses with
rotary inertia, the hair's mass shared between them; the hand a spring and damper to the arm at
the grip. ``check_g12()`` replicates G12's free violin bow.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import linalg


@dataclass(frozen=True)
class BowSpec:
    length_m: float  # the stick, frog end (x = 0) to head end
    d_head_m: float  # the diameter at the head end
    d_frog_m: float  # the diameter over the cylindrical lower part
    taper_m: float  # the tapered length (from the head end)
    taper_k_m: float  # G11 eq. 21's K
    e_pa: float
    rho: float
    head_kg: float
    head_x_m: float  # the head's centre, from the frog end
    head_j: float  # its rotary inertia, kg m^2
    frog_kg: float
    frog_x_m: float
    frog_j: float
    extra: tuple = ()  # (x m, kg): the button, the lapping, the hair's ends
    hair_tension_n: float = 0.0
    grip_x_m: float | None = None  # the hand: None a free bow
    grip_k_n_m: float = 0.0
    grip_r_n_s_m: float = 0.0
    q: float = 30.0  # the stick's modal Q (G12's illustrative free bow 30, held 10)
    source: str = ""

    def diameter(self, x_m: np.ndarray) -> np.ndarray:
        """The stick's diameter at x from the frog end (G11 eq. 21; eq. 19 is its K 175 mm,
        d 5.3 -> 8.6 mm case)."""
        u = np.clip(self.length_m - np.asarray(x_m, float), 0.0, None)  # from the head end
        r = np.log(np.minimum(u, self.taper_m) / self.taper_k_m + 1.0)
        r /= math.log(self.taper_m / self.taper_k_m + 1.0)
        return self.d_head_m + (self.d_frog_m - self.d_head_m) * r


def violin_g12(frog: bool = True) -> BowSpec:
    """G12's finite-element violin bow: 700 mm, the Vuillaume taper (5.3 -> 8.6 mm, K 175 mm over
    590 mm), 22 GPa, 1200 kg/m^3, a 1.2 g head and 10 g frog (their rotary inertia from G11
    Fig. 7's geometry: the head ~10 x 18 mm, the frog ~50 x 24 mm, provisional), free."""
    return BowSpec(
        length_m=0.700, d_head_m=5.3e-3, d_frog_m=8.6e-3, taper_m=0.590, taper_k_m=0.175,
        e_pa=22e9, rho=1200.0,
        head_kg=1.2e-3, head_x_m=0.700, head_j=1.2e-3 * (0.010**2 + 0.018**2) / 12,
        frog_kg=10e-3 if frog else 0.0, frog_x_m=0.030,
        frog_j=10e-3 * (0.050**2 + 0.024**2) / 12 if frog else 0.0,
        source="G12 (Table I's model)",
    )  # fmt: skip


@dataclass
class Modes:
    f_hz: np.ndarray
    x_m: np.ndarray  # the nodes
    shapes: np.ndarray  # nodes x modes: the transverse displacement, mass-normalized
    mass_kg: float
    balance_m: float
    m: np.ndarray = field(repr=False)  # the full mass matrix (w, theta per node)
    k: np.ndarray = field(repr=False)
    vecs: np.ndarray = field(repr=False)  # all dofs x modes


def fe(spec: BowSpec, n_el: int = 144, f_max_hz: float = 12000.0) -> Modes:
    """The beam's modes below ``f_max_hz`` (with the hand's spring; its damper is the strike's)."""
    x = np.linspace(0.0, spec.length_m, n_el + 1)
    h = np.diff(x)
    xm = 0.5 * (x[:-1] + x[1:])
    d = spec.diameter(xm)
    ei = spec.e_pa * math.pi * d**4 / 64
    ra = spec.rho * math.pi * d**2 / 4
    nd = 2 * (n_el + 1)
    m = np.zeros((nd, nd))
    k = np.zeros((nd, nd))
    for e in range(n_el):
        L = h[e]
        ke = (ei[e] / L**3) * np.array(
            [[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
             [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]]
        )  # fmt: skip
        me = (ra[e] * L / 420) * np.array(
            [[156, 22 * L, 54, -13 * L], [22 * L, 4 * L * L, 13 * L, -3 * L * L],
             [54, 13 * L, 156, -22 * L], [-13 * L, -3 * L * L, -22 * L, 4 * L * L]]
        )  # fmt: skip
        kg = (spec.hair_tension_n / (30 * L)) * np.array(
            [[36, 3 * L, -36, 3 * L], [3 * L, 4 * L * L, -3 * L, -L * L],
             [-36, -3 * L, 36, -3 * L], [3 * L, -L * L, -3 * L, 4 * L * L]]
        )  # fmt: skip
        s = slice(2 * e, 2 * e + 4)
        k[s, s] += ke - kg  # the hair compresses the stick
        m[s, s] += me

    def node(xp: float) -> int:
        return int(np.argmin(np.abs(x - xp)))

    for xp, kg_, j in ((spec.head_x_m, spec.head_kg, spec.head_j),
                       (spec.frog_x_m, spec.frog_kg, spec.frog_j),
                       *((xp, kg_, 0.0) for xp, kg_ in spec.extra)):  # fmt: skip
        i = node(xp)
        m[2 * i, 2 * i] += kg_
        m[2 * i + 1, 2 * i + 1] += j
    if spec.grip_x_m is not None:
        i = node(spec.grip_x_m)
        k[2 * i, 2 * i] += spec.grip_k_n_m
    w2, v = linalg.eigh(k, m)
    w2 = np.clip(w2, 0.0, None)
    f = np.sqrt(w2) / (2 * math.pi)
    keep = f < f_max_hz
    v = v[:, keep]
    mass = float(np.sum(m[0::2, 0::2]))
    mx = m[0::2, 0::2].sum(axis=1)
    balance = float(np.sum(mx * x) / mx.sum())
    return Modes(f[keep], x, v[0::2, :], mass, balance, m, k, v)


def check_g12() -> dict:
    """The free violin bow against G12 Table I (computed, with and without the frog): the rigid
    modes (0 Hz) dropped."""
    out = {}
    for frog, ref in ((True, (50.7, 141, 280, 468, 698, 979, 1288)),
                      (False, (56.9, 152.3, 296, 489, 728, 1015, 1345))):  # fmt: skip
        md = fe(violin_g12(frog))
        fl = md.f_hz[md.f_hz > 5.0][: len(ref)]
        out["with frog" if frog else "without frog"] = {
            "ours_hz": [round(float(v), 1) for v in fl],
            "g12_hz": list(ref),
            "error_pct": [round(100 * (a / b - 1), 1) for a, b in zip(fl, ref, strict=True)],
            "mass_g": round(1e3 * md.mass_kg, 1),
        }
    return out


# The cello bow (provisional where marked). The stick: G11 Fig. 6's Woolhouse cello bow, 6.3 mm at
# the head end to 9.4 mm, the generalized taper (eq. 21) over 590 mm with K 175 mm (through his
# points within ~0.1 mm: 7.05 / 7.6 / 8.4 / 8.8 / 9.14 mm at 75 / 150 / 300 / 400 / 500 mm, read off
# 7.1 / 7.6 / 8.45 / 8.85 / 9.15), 720 mm long (his points reach ~720 mm; ~70-73 cm, cello.py's
# PROFILE); G12's wood (22 GPa, 1200 kg/m^3). The head 2 g (G12's violin head 1.2 g scaled up,
# provisional); the hair's 4.7 g (190 hairs, W18, of 0.2 mm at G12's 1300 kg/m^3 over 0.61 m) half
# at each end. The hair's tension isn't a compression of the stick here: tied at both ends it
# leaves the in-plane stick mode "almost constant" as it is tightened (G12 p. 4157, Fig. 6; the
# compression alone pulls the cello stick's lowest mode from 52 to 26 Hz). The bow ~80 g (web:
# https://reverb.com/news/an-explanation-of-violin-viola-and-cello-bow-weights, 77-84 g): the
# frog's fittings (the button and screw 3 g at the end, the lapping 4 g over the grip; G12's 49 g
# violin bow leaves them out; provisional), the frog the rest (~17.5 g). It balances 247 mm from the
# frog end, the makers' ~230 mm (web: the same, 9-9.25 in): the stick's own weight sets it (the
# fittings moved about the frog shift it under 5 mm), Woolhouse's 19th-century stick a little
# heavy toward the head; left so.
CELLO_BOW_MASS_KG = 0.080
_HAIR_KG = 190 * math.pi * 0.1e-3**2 * 1300 * 0.61


def _cello_spec(fittings_kg: float) -> BowSpec:
    base = BowSpec(
        length_m=0.720, d_head_m=6.3e-3, d_frog_m=9.4e-3, taper_m=0.590, taper_k_m=0.175,
        e_pa=22e9, rho=1200.0,
        head_kg=2.0e-3 + _HAIR_KG / 2, head_x_m=0.720,
        head_j=2.0e-3 * (0.012**2 + 0.022**2) / 12,
        frog_kg=0.0, frog_x_m=0.035, frog_j=0.0,
        extra=((0.0, 3 / 7 * fittings_kg), (0.09, 4 / 7 * fittings_kg), (0.035, _HAIR_KG / 2)),
        source="G11 Fig. 6 (Woolhouse's cello bow), G12's wood; masses provisional",
    )  # fmt: skip
    frog = CELLO_BOW_MASS_KG - fe(base, f_max_hz=10.0).mass_kg
    # the frog ~55 x 28 mm (G11 Fig. 7's violin frog scaled, provisional)
    frog_j = frog * (0.055**2 + 0.028**2) / 12
    return BowSpec(**{**base.__dict__, "frog_kg": frog, "frog_j": frog_j})


def cello_bow(hand: bool = True) -> BowSpec:
    """The cello bow, held by the hand: the grip at the frog's front (``GRIP_X_M``), the hand a
    spring and damper to the arm (``GRIP_*``, provisional: its suspension tens of Hz, far under the
    strike's milliseconds), the stick's modes damped to ``HELD_Q`` (G12's held bow)."""
    spec = _cello_spec(0.007)
    if hand:
        spec = BowSpec(
            **{**spec.__dict__, "grip_x_m": GRIP_X_M, "grip_k_n_m": GRIP_K_N_M,
               "grip_r_n_s_m": GRIP_R_N_S_M, "q": HELD_Q},
        )  # fmt: skip
    return spec


# The violin bow as struck (docs/strings/VIOLIN_PLAN.md "Col legno"): G12's stick (the Vuillaume
# taper, its 1.2 g head and 10 g frog, 49.3 g), the hair's ~4 g shared between its ends (~160
# hairs of ~0.18 mm, horsehair ~1300 kg/m^3, 0.65 m: provisional, model knowledge, as
# ``violin.HAIR_K_N_M``'s), the frog's fittings (the button at the end, the lapping over the grip,
# 3 : 4 as the cello bow's; provisional) making up Guettler's 60 g bow (``player.BOW_MASS_KG``;
# Guettler, "Some Physical Properties of the Modern Violin Bow", CISM lecture: 60 g balancing at
# 190 mm).
VIOLIN_BOW_MASS_KG = 0.060
_VN_HAIR_KG = 160 * math.pi * 0.09e-3**2 * 1300 * 0.65


def violin_bow(hand: bool = True) -> BowSpec:
    """The violin bow (G12's stick with its hair and the fittings to 60 g), held by the hand as
    ``cello_bow`` is (``GRIP_*``, ``HELD_Q``)."""
    g = violin_g12(frog=True)
    base = BowSpec(
        **{**g.__dict__, "head_kg": g.head_kg + _VN_HAIR_KG / 2,
           "extra": ((g.frog_x_m, _VN_HAIR_KG / 2),),
           "source": "G12's violin bow with its hair and fittings to Guettler's 60 g "
                     "(provisional)"},
    )  # fmt: skip
    fittings = VIOLIN_BOW_MASS_KG - fe(base, f_max_hz=10.0).mass_kg
    spec = BowSpec(
        **{
            **base.__dict__,
            "extra": base.extra + ((0.0, 3 / 7 * fittings), (0.08, 4 / 7 * fittings)),
        },
    )  # fmt: skip
    if hand:
        spec = BowSpec(
            **{**spec.__dict__, "grip_x_m": GRIP_X_M, "grip_k_n_m": GRIP_K_N_M,
               "grip_r_n_s_m": GRIP_R_N_S_M, "q": HELD_Q},
        )  # fmt: skip
    return spec


# The hand (provisional: model knowledge): the thumb at the frog's front, 60 mm from the end; the
# grip's stiffness and damping to the arm. G12: holding the bow lowers its modes ~2.6 % and
# damps them x 2.5 (Bissinger & Ye), his model's held stick Q 10.
GRIP_X_M = 0.06
GRIP_K_N_M = 5.0e3
GRIP_R_N_S_M = 20.0
HELD_Q = 10.0


# The contact (provisional: model knowledge): the wood across its grain ~2.2 GPa (along the grain
# 22 GPa, G12; across it "approximately a power of ten less", web:
# https://support.ircam.fr/docs/Modalys/3.6/Objects/ObjectProperties/object_properties_wood.html),
# Poisson ~0.4, the string's metal rigid beside it; crossed cylinders as a sphere of R =
# sqrt(R_stick R_string): F = 4/3 E* sqrt(R) d^1.5. The strings' diameters (C G D A ~1.45 / 1.10 /
# 0.85 / 0.70 mm, model knowledge of wound cello strings). Wood on steel bounces with a
# restitution ~0.6 (Hunt and Crossley's damping). The strike normal to the top (the stick dropped
# onto the string: the vertical polarization).
WOOD_E_ACROSS_PA = 2.2e9
WOOD_NU = 0.4
# The touch softened by ear (the user, 2026-12-09: the hit "a bit loud"; x 1 / 0.3 / 0.1 / 0.03
# heard, 0.07 "about perfect"): the contact's stiffness times this, the string's give under the
# stick (a wound string's turns over its core aren't solid metal) and the varnished wood's, which
# the solid-wood Hertz law leaves out (design: by ear; CELLO_PLAN.md "The body's boom").
CONTACT_SOFTNESS = 0.07
STRING_D_M = (1.45e-3, 1.10e-3, 0.85e-3, 0.70e-3)
RESTITUTION = 0.6
ANGLE_RAD = math.pi / 2
GAP_S = 5e-4
WIDTH_M = 0.008
# The stick sliding while it is down (CELLO_PLAN.md "Col legno", the wound strings' rasp): battuto
# played as a spiccato with the wood, the bow moving across the string as spiccato's does
# (Demoucron's mf 0.33 m/s, player.SPICC_SPEED, over the battuto's mf strike 0.38 m/s: x 0.87,
# provisional), held ~5 degrees off square to the string (provisional: model knowledge), so it
# also slides along the string over the winding's turns. The windings round wires touching turn to
# turn, ~0.20 / 0.20 / 0.15 / 0.10 mm across on C G D A (provisional: model knowledge; many outer
# windings are flat ribbon, smoother: ``RIDGE_DEPTH`` scales the crowns' relief, 1 round wire).
# The Hertz contact on a winding's crown: the wire's radius along the string, the string's around.
LATERAL_RATIO = 0.87
SKEW_RAD = math.radians(5.0)
WIRE_D_M = (0.20e-3, 0.20e-3, 0.15e-3, 0.10e-3)
RIDGE_DEPTH = 1.0


def _at(md: Modes, x_m: float) -> np.ndarray:
    """The modes' displacements at x (linear between the nodes)."""
    return np.array([np.interp(x_m, md.x_m, md.shapes[:, k]) for k in range(md.f_hz.size)])


def strike_model(
    spec: BowSpec, hit_x_m: float, fs: float, friction=None, string_d_m=None, wire_d_m=None
):
    """The struck bow for ``engine.simulate`` (``engine.StruckBow``), hit at ``hit_x_m`` from the
    frog end; ``friction`` (``engine.Friction``, the wood on the string): the stick slides while
    it is down (``LATERAL_RATIO``, ``SKEW_RAD``, the windings ``WIRE_D_M``, ``RIDGE_DEPTH``); None
    it doesn't. ``string_d_m`` / ``wire_d_m``: the strings' and windings' diameters per string
    (None: the cello's, ``STRING_D_M`` / ``WIRE_D_M``)."""
    from tutti.strings.violin import engine as en

    string_d = STRING_D_M if string_d_m is None else tuple(string_d_m)
    wire_d = WIRE_D_M if wire_d_m is None else tuple(wire_d_m)

    md = fe(spec)
    n = md.f_hz.size
    w = 2 * math.pi * md.f_hz
    # damping: the stick's Q on its bending modes, the hand's damper at the grip
    nd = md.m.shape[0]
    cfull = np.zeros((nd, nd))
    if spec.grip_x_m is not None:
        i = int(np.argmin(np.abs(md.x_m - spec.grip_x_m)))
        cfull[2 * i, 2 * i] = spec.grip_r_n_s_m
    cm = md.vecs.T @ cfull @ md.vecs + np.diag(np.where(md.f_hz > 70.0, w / spec.q, 0.0))
    a = np.zeros((2 * n, 2 * n))
    a[:n, n:] = np.eye(n)
    a[n:, :n] = -np.diag(w**2)
    a[n:, n:] = -cm
    phi_hit = _at(md, hit_x_m)
    b = np.concatenate([np.zeros(n), phi_hit])
    aug = np.zeros((2 * n + 1, 2 * n + 1))
    aug[: 2 * n, : 2 * n] = a / fs
    aug[: 2 * n, 2 * n] = b / fs
    e = linalg.expm(aug)
    c = np.concatenate([phi_hit, np.zeros(n)])
    # the swing: the bow turning about the grip (or its frog end), unit speed at the contact
    piv = spec.grip_x_m if spec.grip_x_m is not None else 0.0
    vfull = np.zeros(nd)
    vfull[0::2] = (md.x_m - piv) / (hit_x_m - piv)
    vfull[1::2] = 1.0 / (hit_x_m - piv)
    qd = md.vecs.T @ md.m @ vfull
    x_unit = np.concatenate([np.zeros(n), qd])
    r_stick = 0.5 * float(spec.diameter(np.array([hit_x_m]))[0])
    e_star = CONTACT_SOFTNESS * WOOD_E_ACROSS_PA / (1 - WOOD_NU**2)
    hk = []
    for d, w in zip(string_d, wire_d, strict=True):
        r_along = 1.0 / (2.0 / w + 1.0 / r_stick)  # the crown along the string, the stick's round
        hk.append(4 / 3 * e_star * math.sqrt(math.sqrt(r_along * 0.5 * d)))
    return en.StruckBow(
        phi=e[: 2 * n, : 2 * n], gam=e[: 2 * n, 2 * n], c=c, x_unit=x_unit, hertz_k=tuple(hk),
        restitution=RESTITUTION, angle_rad=ANGLE_RAD, gap_s=GAP_S, width_m=WIDTH_M,
        friction=friction, lateral_ratio=LATERAL_RATIO if friction else 0.0,
        skew_rad=SKEW_RAD, ridge_pitch_m=wire_d, ridge_wire_r_m=tuple(w / 2 for w in wire_d),
        stick_r_m=r_stick, ridge_depth=RIDGE_DEPTH if friction else 0.0,
    )  # fmt: skip


def effective_mass_kg(spec: BowSpec, hit_x_m: float, f_hz: float) -> float:
    """The bow's driving-point mass at the hit, |F / (i w v)| at one frequency (no damping)."""
    md = fe(spec)
    ph = _at(md, hit_x_m)
    w = 2 * math.pi * f_hz
    w0 = 2 * math.pi * md.f_hz
    receptance = float(np.sum(ph**2 / (w0**2 - w**2)))  # x / F
    return abs(1.0 / (w * w * receptance))
