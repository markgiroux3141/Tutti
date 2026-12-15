"""The violin heard from every side: a direction per body mode
(docs/strings/VIOLIN_DIRECTIVITY_PLAN.md).

Today's sound is the pressure 1 m away with every body mode a point source of one signed area,
p = rho / (4 pi r) sum_i A_i x_i'' (``body.direct_state_space``): the same in every direction. Here
each mode keeps its area and gets a **lean** b_i (m^2), a vector in the violin's own frame:

    p(u, t) = rho / (4 pi r) sum_i [A_i + b_i . (u - u0)] x_i''(t)

u is the unit vector from the violin to the listener, u0 the **reference direction**: toward u0
every mode has today's area, so the reference direction is today's sound exactly. The sum splits
into four channels, W = sum (A_i - b_i . u0) x_i'' and X, Y, Z = sum b_i x_i'' along the frame's
axes, so p(u) = W + X u_x + Y u_y + Z u_z: a first-order ambisonic recording of what leaves the
instrument. One take gives every direction; the channels are four weighted sums of the same mode
motions, made after the take from its bridge force (``channels``).

**The frame**: x across the top toward the E string's side, y along the strings toward the
scroll, z out of the top. **u0 = +z**: CNSM's recordings, to which the areas were fitted
(``config/strings/violin/radiation/stoppani.json``), were made with "a DPA 4010 pair above the
player" (arXiv 2605.18305 sec. 2.4.2), and a violin is held top up; Weinreich 1997's "direction
1" too. Provisional: the microphones' exact place isn't stated.

**The leans** (``leans``): each mode has an all-round part a_i and a lean b_i = beta(f_i) a_i
n_top + r_i, n_top = +z: beta(f) the shared lean toward the top (from Bissinger 2008's D, the top's
half-sphere over the back's), r_i the mode's own random lean, its three components of scale
sigma_i = rho(f_i) L_i. L_i is the scale of an area at the mode's mass (``local_rms_area``: the
areas around it, A_j / sqrt(m_j), times sqrt(m_i)), rho(f) = rho_inf x^n / sqrt(1 + x^2n), x =
f / f_t: a source small against the wavelength radiates its lean weaker than its all-round part,
in proportion to its size over the wavelength (n = 1; f_t ~800 Hz: Weinreich 1997 sec. I B, a
violin "radius" of 7 cm equal to the wavelength over 2 pi).

Toward u0 the area A_i is given (today's), and it is the all-round part plus the lean's
component along u0. So the random lean's u0 component is drawn **given A_i**: it takes the share
r = rho^2 of A_i that its variance is of the area's expected square L_i^2, plus a noise of
variance sigma^2 (1 - r) (the two parts' joint normal law conditioned on their sum); the other
two components are drawn freely. Drawn independently of A_i instead (the plan's first form), the
pinned direction gets none of the random part's variance and the opposite one four times it: the
back came out louder than the top (D 0.8-1.0 against Bissinger's 1.3-1.6). It needs rho <= 1:
the lean's part along u0 can't carry more than the level recorded there. The draws come from the
unit's own stream (``tutti.core.common.rng(unit, "violin leans")``): today's modes and areas
don't move.

**Second order** (docs/rooms/SECOND_ORDER_PLAN.md SO3: nine channels, eight numbers a mode).
Each mode also gets an order-2 lean c_i, five numbers on the room's functions V, T, R, S, U
(``tutti.rooms.directivity.order2``, SN3D; Y2(u) below), and its area toward u becomes

    A_i + b_i . (u - u0) + c_i . (Y2(u) - Y2(u0)):

toward u0 still today's area. ``leans2`` draws c_i **given today's draw**: b_i and the all-round
part a_i of ``leans`` stay as they are (so X, Y, Z are today's to the bit), and c_i is

- a shared part gamma(f_i) a_i Y2(n_top): the pattern a_i (1 + gamma (P2(cos theta) - 1)) about
  the top's normal, gamma > 0 louder toward the top and the back than edge-on;
- a random part of scale sigma2_i = rho2(f_i) L_i on each of the five, its part along Y2(u0)
  drawn given a_i (the conditional normal: the all-round part a_i is the random all-round part
  plus that component, so it takes the share kappa = sigma2^2 / Var(a_i) of a_i, plus a noise of
  variance sigma2^2 (1 - kappa); Var(a_i) = L_i^2 (1 - rho^2) / (1 + beta)^2, ``leans``' law). So
  on average every direction is equally loud (the order-1 lean's argument again), and rho2 is
  capped where kappa would pass 1.

W is then A - b . u0 - c . Y2(u0), the pattern's mean over the sphere (the convention's
projection), **not today's W**: the four channels without order 2 are today's; with it, W moves
by the order-2 part's value toward u0, and the nine channels toward u0 are today's sound.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from tutti.core.common import rng
from tutti.strings.violin import body as bd
from tutti.strings.violin import engine as en

U0 = np.array([0.0, 0.0, 1.0])  # out of the top (see the module's doc)
N_TOP = np.array([0.0, 0.0, 1.0])


@dataclass(frozen=True)
class Law:
    """How the leans are drawn. ``beta_hz`` / ``beta``: the shared lean toward the top at these
    frequencies (log-linear between, held at the ends; 0 below the first point)."""

    rho_inf: float
    f_t_hz: float
    beta_hz: tuple[float, ...]
    beta: tuple[float, ...]
    window_oct: float
    source: str
    onset: float = 1.0  # n in rho's x^n / sqrt(1 + x^2n)
    # second order (the module's doc): the shared order-2 lean gamma at ``gamma_hz`` (log-linear
    # between, held above, 0 below the first point) and the random order-2 lean's share of the
    # order-1's, rho2 = share x rho (held at both ends); none: first order only
    gamma_hz: tuple[float, ...] = ()
    gamma: tuple[float, ...] = ()
    share_hz: tuple[float, ...] = ()
    share: tuple[float, ...] = ()
    source2: str = ""

    @property
    def second_order(self) -> bool:
        return bool(self.gamma_hz or self.share_hz)

    def rho(self, f_hz: np.ndarray) -> np.ndarray:
        x = (np.asarray(f_hz, dtype=float) / self.f_t_hz) ** self.onset
        return np.minimum(self.rho_inf * x / np.sqrt(1.0 + x * x), 1.0)

    def beta_at(self, f_hz: np.ndarray) -> np.ndarray:
        f = np.asarray(f_hz, dtype=float)
        lf = np.log(np.maximum(f, 1.0))
        out = np.interp(lf, np.log(self.beta_hz), self.beta)
        return np.where(f < self.beta_hz[0], 0.0, out)

    def gamma_at(self, f_hz: np.ndarray) -> np.ndarray:
        f = np.asarray(f_hz, dtype=float)
        if not self.gamma_hz:
            return np.zeros_like(f)
        out = np.interp(np.log(np.maximum(f, 1.0)), np.log(self.gamma_hz), self.gamma)
        return np.where(f < self.gamma_hz[0], 0.0, out)

    def rho2(self, f_hz: np.ndarray) -> np.ndarray:
        """The random order-2 lean's scale over the area's (before ``leans2``'s cap)."""
        f = np.asarray(f_hz, dtype=float)
        if not self.share_hz:
            return np.zeros_like(f)
        s = np.interp(np.log(np.maximum(f, 1.0)), np.log(self.share_hz), self.share)
        return np.maximum(s, 0.0) * self.rho(f)


def beta_from_d(d: np.ndarray) -> np.ndarray:
    """The lean beta of a pattern 1 + beta cos(theta) whose rms over the top's half-sphere over
    the back's is D: D^2 = (1 + beta + beta^2 / 3) / (1 - beta + beta^2 / 3), solved."""
    d2 = np.asarray(d, dtype=float) ** 2
    # (1 - d2) / 3 beta^2 + (1 + d2) beta + (1 - d2) = 0
    a = (1.0 - d2) / 3.0
    b = 1.0 + d2
    c = 1.0 - d2
    with np.errstate(invalid="ignore", divide="ignore"):
        root = (-b + np.sqrt(b * b - 4 * a * c)) / (2 * a)
    return np.where(np.abs(a) < 1e-12, -c / b, root)


# Bissinger 2008 Fig. 7, the 17 violins' average D per 250 Hz band (read from the scan's pixels:
# data/datasheets/bissinger_2008_fig7.csv); its first band is A0's
BISSINGER_HZ = (
    400.0,
    625.0,
    875.0,
    1125.0,
    1375.0,
    1625.0,
    1875.0,
    2125.0,
    2375.0,
    2625.0,
    2875.0,
    3125.0,
    3375.0,
    3625.0,
    3875.0,
)
BISSINGER_D = (
    0.98,
    1.19,
    1.41,
    1.33,
    1.29,
    1.30,
    1.31,
    1.33,
    1.32,
    1.50,
    1.47,
    1.60,
    1.60,
    1.61,
    1.54,
)

# provisional until DM1's fit (scripts/strings/violin_directivity.py fit): beta from D directly,
# rho_inf 1
LAW = Law(
    rho_inf=1.0,
    f_t_hz=800.0,
    beta_hz=BISSINGER_HZ,
    beta=tuple(float(b) for b in beta_from_d(np.array(BISSINGER_D))),
    window_oct=1.0 / 3.0,
    source="provisional: beta from Bissinger 2008 Fig. 7's average D without the random part; "
    "rho_inf 1; f_t 800 Hz (Weinreich 1997 sec. I B)",
)


def law(instrument: str = "violin") -> Law:
    """The fitted law (``config/strings/<instrument>/directivity.json``: the violin's DM1 fit,
    scripts/strings/violin_directivity.py; the others' scripts/strings/strings_directivity.py),
    else the violin's provisional ``LAW`` (the violin only)."""
    import json
    from pathlib import Path

    p = Path(__file__).resolve().parents[3] / "config" / "strings" / instrument / "directivity.json"
    if not p.exists():
        if instrument != "violin":
            raise FileNotFoundError(f"{p}: no directivity fitted for the {instrument}")
        return LAW
    d = json.loads(p.read_text(encoding="utf-8"))
    o2 = d.get("order2", {})

    def floats(key: str) -> tuple[float, ...]:
        return tuple(float(x) for x in o2.get(key, ()))

    return Law(
        rho_inf=float(d["rho_inf"]),
        f_t_hz=float(d["f_t_hz"]),
        beta_hz=tuple(float(x) for x in d["beta_hz"]),
        beta=tuple(float(x) for x in d["beta"]),
        window_oct=float(d["window_oct"]),
        source=str(d["source"]),
        onset=float(d.get("onset", 1.0)),
        gamma_hz=floats("gamma_hz"),
        gamma=floats("gamma"),
        share_hz=floats("share_hz"),
        share=floats("share"),
        source2=str(o2.get("source", "")),
    )


def first_order(lw: Law) -> Law:
    """``lw`` without its order-2 part (today's four channels)."""
    import dataclasses

    return dataclasses.replace(lw, gamma_hz=(), gamma=(), share_hz=(), share=(), source2="")


def local_rms_area(modes: list[bd.Mode], window_oct: float) -> np.ndarray:
    """Per mode, the scale of an area at its own mass: sqrt(m_i) x the rms of A_j / sqrt(m_j) over
    the radiating modes within ``window_oct`` (total width) of it. A mode's area at the bridge is
    its shape's integral over sqrt(M / m) (``body.with_areas``: a mode light at the bridge moves
    its plates less per bridge displacement), and so is its lean: both scale with sqrt(m)."""
    f = np.array([m.f_hz for m in modes])
    m = np.array([m.mass_kg for m in modes])
    a = np.array([m.area_m2 for m in modes]) / np.sqrt(m)
    live = np.array([m.name != "residual" for m in modes])
    lf = np.log2(f)
    out = np.zeros(len(modes))
    for i in range(len(modes)):
        sel = live & (np.abs(lf - lf[i]) <= window_oct / 2)
        out[i] = math.sqrt(float(np.mean(a[sel] ** 2)) * m[i]) if sel.any() else 0.0
    return out


def leans(
    modes: list[bd.Mode],
    unit: int,
    law: Law = LAW,
    u0: np.ndarray = U0,
    stream: str = "violin leans",
) -> tuple[np.ndarray, np.ndarray]:
    """(the leans b, (modes, 3) in m^2; the all-round parts a, (modes,)) for one violin's draw.
    Toward ``u0`` each mode's area is its own: a_i + b_i . u0 = A_i. ``stream``: the draws' name
    (another instrument's own: ``directivity_kinds``)."""
    f = np.array([m.f_hz for m in modes])
    area = np.array([m.area_m2 for m in modes])
    g = rng(unit, stream)
    e = g.standard_normal((len(modes), 3))  # along u0, then the two square to it
    rho = law.rho(f)
    sigma = rho * local_rms_area(modes, law.window_oct)
    beta = law.beta_at(f)
    u0 = np.asarray(u0, dtype=float)
    p1 = np.cross(u0, [1.0, 0.0, 0.0] if abs(u0[0]) < 0.9 else [0.0, 1.0, 0.0])
    p1 /= np.linalg.norm(p1)
    p2 = np.cross(u0, p1)
    # the random lean's u0 part given A (the module's doc), the others free
    r0 = rho**2 * area + sigma * np.sqrt(1.0 - rho**2) * e[:, 0]
    r = (
        r0[:, None] * u0[None, :]
        + (sigma * e[:, 1])[:, None] * p1
        + (sigma * e[:, 2])[:, None] * p2
    )
    # A = a (1 + beta n_top . u0) + r . u0
    a = (area - r0) / (1.0 + beta * float(N_TOP @ u0))
    b = beta[:, None] * a[:, None] * N_TOP[None, :] + r
    dead = np.array([m.name == "residual" for m in modes])
    a[dead] = 0.0
    b[dead] = 0.0
    return b, a


def y2(u: np.ndarray) -> np.ndarray:
    """The order-2 functions V, T, R, S, U toward unit vectors (..., 3): (..., 5) (the room's
    convention, ``tutti.rooms.directivity.order2``)."""
    from tutti.rooms import directivity as rd

    u = np.asarray(u, dtype=float)
    return rd.order2(u.reshape(-1, 3)).reshape(*u.shape[:-1], 5)


def leans2(
    modes: list[bd.Mode],
    unit: int,
    law: Law,
    a: np.ndarray,
    u0: np.ndarray = U0,
    stream: str = "violin leans",
) -> np.ndarray:
    """The order-2 leans c, (modes, 5) in m^2 on V, T, R, S, U (the module's doc), given ``a``,
    the all-round parts ``leans`` drew with the same ``law`` and ``unit``. Their own stream
    (``stream`` + " order 2"): ``leans``' draws don't move. Zero where the law has no order 2."""
    f = np.array([m.f_hz for m in modes])
    n = len(modes)
    if not law.second_order:
        return np.zeros((n, 5))
    big_l = local_rms_area(modes, law.window_oct)
    rho = law.rho(f)
    beta = law.beta_at(f) * float(N_TOP @ np.asarray(u0, dtype=float))
    # Var(a) = L^2 (1 - rho^2) / (1 + beta)^2 (``leans``' law); kappa = sigma2^2 / Var(a) <= 1
    sd_a = big_l * np.sqrt(np.maximum(1.0 - rho**2, 0.0)) / (1.0 + beta)
    sigma2 = np.minimum(law.rho2(f) * big_l, sd_a)
    with np.errstate(invalid="ignore", divide="ignore"):
        kappa = np.where(sd_a > 0, (sigma2 / np.where(sd_a > 0, sd_a, 1.0)) ** 2, 0.0)
    e = rng(unit, stream + " order 2").standard_normal((n, 5))
    y0 = y2(np.asarray(u0, dtype=float))  # unit length (SN3D's addition theorem)
    e0 = e @ y0
    along = kappa * a + sigma2 * np.sqrt(1.0 - kappa) * e0
    c = (
        sigma2[:, None] * (e - e0[:, None] * y0[None, :])
        + along[:, None] * y0[None, :]
        + (law.gamma_at(f) * a)[:, None] * y2(N_TOP)[None, :]
    )
    c[np.array([m.name == "residual" for m in modes])] = 0.0
    return c


def channel_areas(
    modes: list[bd.Mode], b: np.ndarray, u0: np.ndarray = U0, c: np.ndarray | None = None
) -> np.ndarray:
    """The channels' areas per mode: (4, modes), W's A - b . u0, then b along x, y, z; with the
    order-2 leans ``c`` (9, modes), W's A - b . u0 - c . Y2(u0), then b, then c's V T R S U."""
    area = np.array([m.area_m2 for m in modes])
    if c is None:
        return np.vstack([area - b @ u0, b.T])
    return np.vstack([area - b @ u0 - c @ y2(u0), b.T, c.T])


def areas_toward(
    modes: list[bd.Mode],
    b: np.ndarray,
    u: np.ndarray,
    u0: np.ndarray = U0,
    c: np.ndarray | None = None,
):
    """Each mode's area toward the unit vector ``u`` (violin frame): A + b . (u - u0), plus
    c . (Y2(u) - Y2(u0)) with the order-2 leans ``c``."""
    area = np.array([m.area_m2 for m in modes])
    u = np.asarray(u, dtype=float)
    out = area + b @ (u - u0)
    return out if c is None else out + c @ (y2(u) - y2(u0))


def mode_responses(
    modes: list[bd.Mode], f_hz: np.ndarray, distance_m: float = 1.0, build=None
) -> np.ndarray:
    """Each mode's pressure per unit area per unit bridge force, (F, modes), Pa / N / m^2:
    rho / (4 pi r) x_i'' / F, x_i'' / F = s^2 / (m_i (s^2 + s w_i / Q_i + w_i^2)) (the modes are
    driven directly at the bridge: ``body.direct_state_space``). ``build``: the body from its
    modes otherwise (the cello's and the bass's ``body.state_space``, the bridge's own states
    between), x_i'' from its state space: row 2 i + 1 of A over (s - A)^-1 b, plus b's."""
    if build is not None:
        n = len(modes)
        body = build([bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, 0.0) for m in modes])
        lam, vec = np.linalg.eig(body.a)
        w = np.linalg.solve(vec, body.b.astype(complex))
        rows = body.a[1 : 2 * n : 2] @ vec  # (modes, poles)
        s = 2j * math.pi * np.asarray(f_hz, dtype=float)[:, None]
        acc = (w[None, :] / (s - lam[None, :])) @ rows.T + body.b[1 : 2 * n : 2][None, :]
        return bd.RHO_AIR / (4 * math.pi * distance_m) * acc
    s = 2j * math.pi * np.asarray(f_hz, dtype=float)[:, None]
    w = 2 * math.pi * np.array([m.f_hz for m in modes])[None, :]
    q = np.array([m.q for m in modes])[None, :]
    m = np.array([m.mass_kg for m in modes])[None, :]
    return bd.RHO_AIR / (4 * math.pi * distance_m) * s * s / (m * (s * s + s * w / q + w * w))


def radiativity(
    modes: list[bd.Mode],
    b: np.ndarray,
    f_hz: np.ndarray,
    u: np.ndarray,
    u0: np.ndarray = U0,
    build=None,
    c: np.ndarray | None = None,
) -> np.ndarray:
    """The pressure 1 m away toward ``u`` (violin frame) per unit bridge force, complex Pa / N.
    ``u`` (3,) or (D, 3) -> (F,) or (F, D). ``build``: as ``mode_responses``'. ``c``: the
    order-2 leans (``leans2``), or None."""
    h = mode_responses(modes, f_hz, build=build)
    u = np.asarray(u, dtype=float)
    if u.ndim == 1:
        return h @ areas_toward(modes, b, u, u0, c)
    area = np.array([m.area_m2 for m in modes])
    au = area[:, None] + b @ (u - u0[None, :]).T  # (modes, D)
    if c is not None:
        au = au + c @ (y2(u) - y2(u0)[None, :]).T
    return h @ au


def channels(
    modes: list[bd.Mode],
    b: np.ndarray,
    bridge_n: np.ndarray,
    mute: tuple | None = None,
    build=None,
    c: np.ndarray | None = None,
) -> np.ndarray:
    """W, X, Y, Z at the engine's rate from a take's bridge force: (4, samples), Pa at 1 m; with
    the order-2 leans ``c``, W X Y Z V T R S U (9, samples).

    The engine's own body step (``engine._discretize``: the exact zero-order hold of the modes,
    q+ = lam q + beta F, p = Re(cp . q) + dp F) on four sets of areas: the body's poles are the
    same for all four, only the output rows differ. ``mute``: (mass kg, f Hz, Q) as
    ``body.with_mute`` (linear in the output row). ``build``: the body from its modes (None
    ``body.direct_state_space``; the areas only in its output row). Toward u0 it reproduces the
    take's ``radiated`` to the engines' round-off."""
    from scipy import signal

    build = bd.direct_state_space if build is None else build
    rows = channel_areas(modes, b, c=c)
    bodies = []
    for r in rows:
        ms = [
            bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, float(a)) for m, a in zip(modes, r, strict=True)
        ]
        body = build(ms)
        if mute is not None:
            body = bd.with_mute(body, *mute)
        bodies.append(body)
    k = 1.0 / en.FS_SIM
    lam, beta, _cw, _cp = en._discretize(bodies[0], k)
    ev, vec = np.linalg.eig(bodies[0].a)
    cps = np.array([bb.cp @ vec for bb in bodies])  # (channels, poles)
    dps = np.array([bb.dp for bb in bodies])
    f = np.asarray(bridge_n, dtype=float)
    out = dps[:, None] * f[None, :]
    for j in range(lam.size):
        q = signal.lfilter([beta[j]], [1.0, -lam[j]], f)
        out += np.real(cps[:, j : j + 1] * q[None, :])
    return out


# ---- a saved take heard from any side (DM3) ---------------------------------------------------
# ``violin_meditation.play`` saves beside a take's ``radiated`` the bridge forces it is made of
# (``<name>_signals.npz``: ``bridge_n_0`` the take's base, each later layer, a muted or tratto
# render, spliced over the sound so far by ``weight_<i>``; ``layer_mute_kg`` the mute on the body
# per layer) and the body it played on (``body``, ``unit``).

TAKE_CHECK = 1e-4  # the reference direction against the saved ``radiated``, of its peak (float32)


@dataclass(frozen=True)
class Take:
    radiated: np.ndarray
    layers: tuple  # (bridge force N, the mute's mass kg, the splice's weight or None)
    instrument: str
    body: str
    unit: int
    fs: float
    vertical_drive: bool


def take_arrays(
    layers, instrument: str, body: str, unit: int, fs: float, vertical_drive: bool
) -> dict:
    """The arrays a take saves for its directions (``np.savez`` keywords): ``layers`` as
    ``Take.layers``."""
    out = {}
    for i, (f, _m, w) in enumerate(layers):
        out[f"bridge_n_{i}"] = np.asarray(f).astype(np.float32)
        if w is not None:
            out[f"weight_{i}"] = np.asarray(w).astype(np.float32)
    out["layer_mute_kg"] = np.array([m for _f, m, _w in layers], dtype=float)
    out["instrument"] = np.array(instrument)
    out["body"] = np.array(body)
    out["unit"] = np.array(int(unit))
    out["fs"] = np.array(float(fs))
    out["vertical_drive"] = np.array(bool(vertical_drive))
    return out


def load_take(path) -> Take:
    """A take's ``_signals.npz`` (its path, or the take's stem: ``.../name``)."""
    from pathlib import Path

    p = Path(path)
    if not p.name.endswith("_signals.npz"):
        p = p.with_name(p.name + "_signals.npz")
    d = np.load(p)
    if "bridge_n_0" not in d:
        raise ValueError(f"{p.name}: no bridge force (a take saved before DM3: render it again)")
    mute = d["layer_mute_kg"]
    layers = tuple(
        (
            d[f"bridge_n_{i}"].astype(float),
            float(mute[i]),
            d[f"weight_{i}"].astype(float) if f"weight_{i}" in d else None,
        )
        for i in range(mute.size)
    )
    return Take(
        d["radiated"].astype(float),
        layers,
        str(d["instrument"]),
        str(d["body"]),
        int(d["unit"]),
        float(d["fs"]),
        bool(d["vertical_drive"]),
    )


def take_modes(tk: Take) -> list[bd.Mode]:
    """The body modes the take played on (the instrument's ``body``'s, with their areas)."""
    from tutti.strings import directivity_kinds as dk

    if tk.unit < 0:
        raise ValueError(f"{tk.instrument}: the take didn't record its body's draw")
    return dk.kind(tk.instrument).modes(tk.unit, tk.body or None)


def take_channels(
    tk: Take, lean_unit: int | None = None, lw: Law | None = None, check: bool = True
) -> np.ndarray:
    """W, X, Y, Z of a saved take (``channels`` per layer, spliced as the take's sound was): its
    body's modes, the leans of ``lean_unit`` (None: the body's own unit, the same instrument)
    under ``lw`` (None: the instrument's fitted ``law``); nine channels where ``lw`` has an order
    2 (``first_order(lw)`` for today's four). ``check``: toward u0 it must give the saved
    ``radiated`` (a take with struck or snapped notes drives the body vertically too, which isn't
    saved)."""
    from tutti.strings import directivity_kinds as dk

    if tk.vertical_drive:
        raise ValueError("struck or snapped notes: the body's vertical drive isn't saved (DM6)")
    k = dk.kind(tk.instrument)
    modes = take_modes(tk)
    lw = law(tk.instrument) if lw is None else lw
    unit = tk.unit if lean_unit is None else lean_unit
    b, a = leans(modes, unit, lw, stream=k.stream)
    c2 = leans2(modes, unit, lw, a, stream=k.stream) if lw.second_order else None
    build = k.build(tk.unit)
    sos = k.output_sos()  # each render's own output stage, before the splice (as the take's)
    ch = None
    for f, mute_kg, w in tk.layers:
        mute = (mute_kg, *k.mute()) if mute_kg > 0 else None
        c = channels(modes, b, f, mute, build, c2)
        if sos is not None:
            from scipy import signal

            c = signal.sosfilt(sos, c, axis=1)
        ch = c if w is None else (1.0 - w) * ch + w * c
    if check:
        peak = float(np.max(np.abs(tk.radiated)))
        err = float(np.max(np.abs(toward(ch, U0) - tk.radiated))) / max(peak, 1e-30)
        if err > TAKE_CHECK:
            raise ValueError(f"toward u0 the take's channels miss its radiated by {err:.1e}")
    return ch


def toward(ch: np.ndarray, u: np.ndarray) -> np.ndarray:
    """The pressure toward the unit vector ``u`` (violin frame) from the channels: W + X . u, and
    + V . Y2(u) with nine (``y2``)."""
    u = np.asarray(u, dtype=float)
    out = ch[0] + u @ ch[1:4]
    return out if ch.shape[0] == 4 else out + y2(u) @ ch[4:9]


def walk(ch: np.ndarray, u_of_t: np.ndarray) -> np.ndarray:
    """The pressure heard by a listener moving round the violin: ``u_of_t`` (samples, 3), one
    direction per sample (violin frame)."""
    u = np.asarray(u_of_t, dtype=float)
    out = ch[0] + np.einsum("ns,sn->n", u, ch[1:4])
    return out if ch.shape[0] == 4 else out + np.einsum("ns,sn->n", y2(u), ch[4:9])


# ---- the player's hold: the violin's frame in the room --------------------------------------
# The room's frame as TU Berlin's (the player looks along +X, Z up, +Y the player's left;
# azimuth counter-clockwise from +X, the polar angle from +Z). Their violinists held the violin
# with "Normal of the soundboard aiming at Mic#25, Scroll aiming at between Mic#02 and Mic#03"
# (0_Documentation_Musical_Instruments.pdf, Violin_modern, Rino Yamamoto), the microphones at
# (azimuth, polar) 25: (324, 37.4), 2: (36, 79.2), 3: (72, 100.8) degrees
# (0_Documentation_Database.pdf, Table 1). One player's hold, provisional.


def _sph(az_deg: float, polar_deg: float) -> np.ndarray:
    az, th = math.radians(az_deg), math.radians(polar_deg)
    return np.array([math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)])


def hold() -> np.ndarray:
    """The violin's axes in the room: (3, 3), its columns x, y, z (room frame)."""
    z = _sph(324.0, 37.4)
    y = _sph(36.0, 79.2) + _sph(72.0, 100.8)
    y = y - (y @ z) * z  # the scroll's aim made square to the top's normal (it is within 1 deg)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    return np.stack([x, y, z], axis=1)


def room_to_violin(u_room: np.ndarray) -> np.ndarray:
    """Room-frame unit vectors (..., 3) in the violin's frame."""
    return np.asarray(u_room, dtype=float) @ hold()


def room_direction(az_deg: float, el_deg: float = 0.0) -> np.ndarray:
    """A room direction from the player: azimuth counter-clockwise from straight ahead (+X: the
    audience), elevation up from the horizontal."""
    return _sph(az_deg, 90.0 - el_deg)
