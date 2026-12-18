"""A timpano struck by a felt mallet: the drum's modes driven at the strike point, the mallet's
contact solved implicitly each step, the head's tension rising with its stretch, the sound at a
listening point (docs/percussion/TIMPANI_PLAN.md, TI3-TI5).

**The modes.** Two families, together the head's whole response:

- *Coupled* (``timpani.Order``): every mode of the head, the kettle's air and the outer air up
  to ``f_coupled_hz``, with the head's loss and radiation. The pencil T(w) = A(w) - w^2 B is not
  symmetric and depends on w (the sphere's condition, the head's loss), so a mode's response
  needs its left vector y (y^T T(w_n) = 0) beside its right one x: near a pole
  T(w)^-1 ~ x y^T / ((w - w_n) y^T T'(w_n) x). In time each mode is one complex amplitude,
  z' = j w_n z + j y^T e(t) / (y^T T' x), the field 2 Re(x z); checked on a single oscillator
  (``tests/percussion/test_timpani_stroke.py``) and against the direct solve T(w)^-1 e
  (``scripts/percussion/timpani_response.py``).
- *High* head modes: per order the ones past the coupled band's highest head mode, up
  to a wavenumber ``k_top`` (600 / m) where the mallet's window no longer reaches (its projection
  on a mode 53 dB under the low modes'; Rhaouti's x^4 window has a sidelobe at -22 dB near 300 / m,
  -40 dB at 400; scripts/percussion/timpani_response.py). Each has the ideal membrane's shape,
  the stiff film's frequency and the air's mass on both sides as a subsonic plane wave's (the
  coupled modes show it: (1,6) at A2 866 Hz in vacuo, 795 Hz coupled, 801 Hz by this); their
  radiation damping is dropped (the head's own loss dominates there; Rhaouti 1999 Sec. IV.A: the
  upper modes are "only slightly perturbed by the air loading"); the head's own loss stays.
  Their sound is the baffled head's (the Rayleigh integral in the far field: the kettle closes
  the underside), each mode at its own frequency.

The force on the head is the mallet's, spread over Rhaouti's window g (Table I: exp(-1e7
((x - x0)^4 + (y - y0)^4)), normalized to a unit integral): on head mode (m, k) of
``membrane`` (mass-normalized, the azimuthal factor pi_m dropped) it is -F <g, phi_k cos m phi>
/ pi_m, pi_m = 2 pi for m = 0 and pi otherwise.

**The mallet** (Rhaouti 1999 Eqs. 1-3): a mass on the felt, F = K [(W - y)+]^alpha, W the
head's displacement averaged over the window, y the felt's tip. Solved implicitly each step
(the force held over the step, the modes advanced exactly for it), at ``oversample`` x the
output rate while the mallet is near the head.

**The tension** (Berger's average, as Bilbao's and Torin's drums): the head's mean area strain
S / A, S = int |grad w|^2 / 2 dA = sum_m pi_m sum_k q_k^2 Omega_T,k^2 / (2 T0), raises the
tension by dT = E h S / (2 A (1 - nu)) (the film stretched equally both ways, the rim fixed), so
every head mode feels -(dT / T0) Omega_T,k^2 q_k, Omega_T,k^2 = T0 alpha_k^2 / sigma its
stiffness from the tension alone. Applied to the coupled modes through their left vectors; the
high modes ring linearly (they hold a negligible share of the stretch).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.special import jn_zeros, jv

from tutti.percussion import axisym as ax
from tutti.percussion import membrane as mb
from tutti.percussion import timpani as tp

# --- the mallet's window ------------------------------------------------------------------------


@dataclass(frozen=True)
class Window:
    """Rhaouti 1999 Table I's spatial window around the strike point (r0, phi = 0)."""

    r0_m: float
    sharp: float = 1e7  # 1/m^4: exp(-sharp ((x - x0)^4 + (y - y0)^4))
    half_m: float = 0.04  # the grid's half width
    n: int = 81

    def grid(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(r, phi, weight) of the grid's points; sum(weight) = 1."""
        s = np.linspace(-self.half_m, self.half_m, self.n)
        x, y = np.meshgrid(self.r0_m + s, s, indexing="ij")
        g = np.exp(-self.sharp * ((x - self.r0_m) ** 4 + y**4))
        w = g / g.sum()
        return np.hypot(x, y).ravel(), np.arctan2(y, x).ravel(), w.ravel()

    def project(self, m: int, shape_fn) -> np.ndarray:
        """<g, phi_k cos(m phi)> for shapes shape_fn(r) -> (K, P)."""
        r, ph, w = self.grid()
        return shape_fn(r) @ (w * np.cos(m * ph))


def pi_m(m: int) -> float:
    return 2 * np.pi if m == 0 else np.pi


# --- the listening point and the sphere of directions for the sound power -----------------------


@dataclass(frozen=True)
class Listener:
    """A listening point: distance, polar angle from the head's axis (up), azimuth from the
    strike point."""

    rho_m: float = 3.0
    theta: float = np.radians(60.0)
    phi: float = np.pi


def power_grid(n: int = 24) -> tuple[np.ndarray, np.ndarray]:
    """Polar angles and weights for a mean over the sphere (Gauss in cos theta; the azimuth is
    analytic: cos^2(m phi) averages to 1 for m = 0, 1/2 otherwise); sum(w) = 1."""
    x, wg = np.polynomial.legendre.leggauss(n)
    return np.arccos(x), wg / 2.0


# --- the modes ----------------------------------------------------------------------------------


@dataclass
class Modes:
    """All modes of one drum at one tuning, for a stroke at one point. Arrays over modes n:
    the field is 2 Re(sum_n v_n z_n), z_n' = j w_n z_n + j drive_n F + (the tension's part)."""

    omega: np.ndarray  # (N,) complex rad/s
    m: np.ndarray  # (N,) azimuthal order
    win: np.ndarray  # (N,) window-averaged head displacement per unit z
    drive: np.ndarray  # (N,) per newton of mallet force
    listen: np.ndarray  # (N,) pressure at the listener per unit z (the path's delay taken out)
    far: np.ndarray  # (N, n_theta) far-field pressure at 1 m on the power grid's polar angles
    coupled: np.ndarray  # (N,) bool
    label: list = field(default_factory=list)
    # the tension: q = 2 Re(Q z) on the coupled modes' head coordinates, dz = j L f
    Q: sparse.csr_matrix | None = None
    L: sparse.csr_matrix | None = None
    omega_t2: np.ndarray | None = None  # (K,) Omega_T,k^2 of the head coordinates
    pim: np.ndarray | None = None  # (K,) pi_m of each head coordinate
    head: mb.Head | None = None
    area_m2: float = 0.0
    stretch: float = 0.0  # E h / (2 (1 - nu))  N/m
    info: dict = field(default_factory=dict)


def _dpencil(o: tp.Order, omega: complex, h_rel: float = 1e-6) -> sparse.csc_matrix:
    """dT/dw = dA/dw - 2 w B at the frozen sphere condition's own derivative."""
    fr = o.mat.free
    nf = len(fr)
    idx = o._sphere_free
    ok = idx >= 0
    h = h_rel * abs(omega)
    dG = (o.sphere.G((omega + h) / o.c) - o.sphere.G((omega - h) / o.c))[np.ix_(ok, ok)] / (2 * h)
    ii, jj = np.meshgrid(idx[ok], idx[ok], indexing="ij")
    dGs = sparse.csr_matrix((dG.ravel(), (ii.ravel(), jj.ravel())), shape=(nf, nf))
    dhead = sparse.diags(1j * o.eta_s * o.modes.omega**2)
    dA = sparse.bmat([[dhead, None], [None, -dGs / o.rho]], format="csc")
    _, B = o.pencil(omega)
    return (dA - 2 * omega * B).tocsc()


def left_vector(o: tp.Order, mo: tp.Mode, iters: int = 3) -> np.ndarray:
    """y with y^T T(w_n) = 0, by inverse iteration on the transposed pencil."""
    A, B = o.pencil(mo.omega)
    T = (A - mo.omega**2 * (1 + 1e-9) * B).tocsc()
    lu = splu(T.T.tocsc())
    y = np.ones(T.shape[0], complex)
    for _ in range(iters):
        y = lu.solve(y)
        y /= np.linalg.norm(y)
    return y


def coupled_modes(o: tp.Order, f_hi: float) -> list[tuple[tp.Mode, np.ndarray, complex]]:
    """The order's coupled modes up to f_hi with their left vectors and y^T T' x."""
    out = []
    for mo in o.band(3.0 if o.m == 0 else 20.0, f_hi):
        x = np.concatenate([mo.q, mo.p[o.mat.free]])
        y = left_vector(o, mo)
        d = y @ (_dpencil(o, mo.omega) @ x)
        out.append((mo, y, d))
    return out


def _rayleigh_far(
    m: int, shape_fn, a: float, k: np.ndarray, theta: np.ndarray, n_r: int = 400
) -> np.ndarray:
    """int_0^a phi(r) J_m(k r sin theta) r dr for shapes (K, r), each at its own k: (K, n_theta)."""
    xg, wg = np.polynomial.legendre.leggauss(n_r)
    r = 0.5 * a * (xg + 1)
    w = 0.5 * a * wg * r
    s = shape_fn(r)  # (K, n_r)
    arg = k[:, None, None] * r[None, None, :] * np.sin(theta)[None, :, None]
    return np.einsum("kr,ktr,r->kt", s, jv(m, arg.real), w)


def build(
    cfg: dict,
    tuning_head: mb.Head,
    ket: tp.Kettle,
    num: tp.Numerics,
    *,
    eta_s: float,
    r0_m: float,
    listener: Listener,
    f_coupled_hz: float = 800.0,
    k_top: float = 600.0,
    rho: float = 1.204,
    c: float = 343.2,
    orders: range | None = None,
    log=print,
) -> Modes:
    """Every mode for a stroke at r0 on the drum ``tuning_head`` on kettle ``ket``."""
    head = tuning_head
    a = head.radius_m
    mesh, nh = tp.mesh_cached(a, ket, num)
    win = Window(r0_m=r0_m)
    th_grid, _ = power_grid()
    m_top = int(np.ceil(k_top * a)) + 2
    if orders is None:
        orders = range(m_top + 1)
    rows = {k: [] for k in ("omega", "m", "win", "drive", "listen", "far", "coupled", "label")}
    q_blocks, ot2, pim_all = [], [], []
    ncols = 0
    for m in orders:
        # the coupled band: only for orders whose first in-vacuo mode is in it
        f1 = jn_zeros(m, 1)[0] * head.wave_speed / (2 * np.pi * a)
        cm, nk = [], 0
        if f1 < 1.3 * f_coupled_hz:
            o = tp.Order(mesh, nh, head, m, rho, c, eta_s=eta_s)
            vac = o.modes
            nk = len(vac.omega)
            gwin = win.project(m, vac.shape)  # (K,)
            e = np.zeros(nk + len(o.mat.free), complex)
            e[:nk] = -gwin / pi_m(m)
            cm = coupled_modes(o, f_coupled_hz)
        n_max = 0
        qcols, lrows = [], []
        for mo, y, d in cm:
            if mo.head_share >= 0.3:
                n_max = max(n_max, int(np.argmax(np.abs(mo.q))) + 1)
            k_air = mo.omega / c
            rows["omega"].append(mo.omega)
            rows["m"].append(m)
            rows["win"].append(gwin @ mo.q)
            rows["drive"].append((y @ e) / d)
            ps = mo.p[o.sphere.nodes]
            lis = o.sphere.at(ps, k_air, listener.rho_m, np.array([listener.theta]), m)[0]
            lis *= np.cos(m * listener.phi) * np.exp(1j * k_air * listener.rho_m)
            rows["listen"].append(lis)
            rows["far"].append(o.sphere.far(ps, k_air, th_grid, m))
            rows["coupled"].append(True)
            rows["label"].append(tp.mode_key(mo))
            qcols.append(mo.q)
            lrows.append(y[:nk] / d)
        if cm:
            o.unsettled_count = len(o.unsettled)
            q_blocks.append((np.array(qcols).T, np.array(lrows), ncols))
            ncols += len(cm)
            ot2.append(head.tension_n_m * vac.alpha**2 / head.sigma)
            pim_all.append(np.full(nk, pi_m(m)))
        # the high modes: ideal shapes past the coupled band's highest head mode
        zs = jn_zeros(m, max(1, int(k_top * a / np.pi) + 4))
        alpha = zs / a
        alpha = alpha[(np.arange(len(alpha)) >= n_max) & (alpha <= k_top)]
        if len(alpha):
            norm = 1.0 / np.sqrt(head.sigma * a**2 / 2 * jv(m + 1, alpha * a) ** 2)

            def shape(r, alpha=alpha, norm=norm, m=m):
                return jv(m, alpha[:, None] * np.asarray(r)[None, :]) * norm[:, None]

            om_t2 = head.tension_n_m * alpha**2 / head.sigma
            om2 = head.bending * alpha**4 / head.sigma + om_t2
            # the air's mass on a subsonic head: the evanescent near field adds rho / sqrt(k_m^2
            # - k^2) a side (Fahy, Sound and Structural Vibration, 2nd ed., 3.x: a plane bending
            # wave below coincidence), here on both sides; k = w / c, so iterated
            mu = np.zeros_like(alpha)
            for _ in range(4):
                kk = np.sqrt(om2 / (1 + mu)) / c
                mu = 2 * rho / (head.sigma * np.sqrt(np.maximum(alpha**2 - kk**2, 1e-6)))
            om = np.sqrt(om2 / (1 + mu)) + 0.5j * eta_s * om_t2 / (1 + mu)  # first order in loss
            g = win.project(m, shape)
            k_air = om.real / c
            ray = _rayleigh_far(m, shape, a, k_air, np.array([listener.theta]))[:, 0]
            # p = -w^2 rho j^m cos(m phi) e^{-jk R} / R int ..., the delay taken out
            lis = -(om.real**2) * rho * (1j) ** m * np.cos(m * listener.phi) / listener.rho_m * ray
            farv = (
                -(om.real[:, None] ** 2)
                * rho
                * (1j) ** m
                * _rayleigh_far(m, shape, a, k_air, th_grid)
            )
            farv[:, th_grid > np.pi / 2] = 0.0  # the baffle: nothing below the head's plane
            # one oscillator of modal mass pi_m (1 + mu): z' = jwz + j F_gen / (-2 w pi_m (1 + mu))
            drive = (-g / pi_m(m)) / (-2 * om * (1 + mu))
            for i in range(len(alpha)):
                rows["omega"].append(om[i])
                rows["m"].append(m)
                rows["win"].append(g[i])
                rows["drive"].append(drive[i])
                rows["listen"].append(lis[i])
                rows["far"].append(farv[i])
                rows["coupled"].append(False)
                rows["label"].append(f"v{m}_{n_max + i + 1}")
        if m % 10 == 0:
            log(f"  order {m}: {len(cm)} coupled, {len(alpha)} high")
    nc = ncols
    out = Modes(
        omega=np.array(rows["omega"]),
        m=np.array(rows["m"]),
        win=np.array(rows["win"]),
        drive=np.array(rows["drive"]),
        listen=np.array(rows["listen"]),
        far=np.array(rows["far"]),
        coupled=np.array(rows["coupled"]),
        label=rows["label"],
        head=head,
        area_m2=np.pi * a**2,
        stretch=head.youngs_pa * head.thickness_m / (2 * (1 - head.poisson)),
    )
    # the coupled modes come first within each order but orders interleave: index them
    cidx = np.nonzero(out.coupled)[0]
    assert len(cidx) == nc
    kk = sum(b[0].shape[0] for b in q_blocks)
    Q = sparse.lil_matrix((kk, len(out.omega)), dtype=complex)
    L = sparse.lil_matrix((len(out.omega), kk), dtype=complex)
    r0 = 0
    for qb, lb, c0 in q_blocks:
        cols = cidx[c0 : c0 + qb.shape[1]]
        Q[r0 : r0 + qb.shape[0], cols] = qb
        L[cols, r0 : r0 + qb.shape[0]] = lb
        r0 += qb.shape[0]
    out.Q, out.L = Q.tocsr(), L.tocsr()
    out.omega_t2 = np.concatenate(ot2) if ot2 else np.zeros(0)
    out.pim = np.concatenate(pim_all) if pim_all else np.zeros(0)
    out.info = {"n_coupled": int(nc), "n_high": int((~out.coupled).sum()), "r0_m": r0_m}
    return out


# --- the stroke ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Mallet:
    """Rhaouti 1999 Table I and Sec. IV.A: their hard felt (Vibrawell FC7).

    Two options, both off by default (Rhaouti's model, which the first listening set played):

    - **The felt's hysteresis** (``eps`` > 0): Stulov's hereditary felt (Stulov 1995, JASA 97,
      2577: the piano hammer's), F = K [u^alpha - (eps / tau) int_0^t u^alpha(s) e^{(s - t) / tau}
      ds], K then the instantaneous stiffness, K (1 - eps) the relaxed one. Off the head the felt
      recovers on its own (F = 0 fixes its compression), so the force can end while the felt is
      still compressed: the measured stroke's straight fall to zero (Rhaouti 1999 Fig. 11).
    - **A contact patch growing from a point** (``head_radius_m`` set): the window is a Hertz
      pressure disc sqrt(1 - rho^2 / a^2) (Johnson, Contact Mechanics, 1985, ch. 4) whose radius
      follows the contact: a^2 = R u (the felt's sphere of radius R compressed by u) + F R / (2 pi
      T0) (the head wrapping round it: a membrane's slope F / (2 pi T0 a) under a ring load meets
      the sphere's a / R). On the high modes it is exact (Graf's addition theorem: the disc's mean
      of J_m(alpha r) cos(m phi) is J_m(alpha r0) 3 j_1(alpha a) / (alpha a)); the coupled modes
      (under 800 Hz, wavelengths over 12 cm) keep the built window. The patch spreads the force
      only: the felt's compression is read against the head averaged over Rhaouti's window (not
      reciprocal on the high modes: a provisional split, see the loop).
    """

    mass_kg: float = 0.028  # effective, 20 % over the head's static mass
    K: float = 1.6e8  # N / m^alpha
    alpha: float = 2.54
    eps: float = 0.0  # Stulov's hysteresis; 0 = Rhaouti's elastic felt
    tau_s: float = 1e-5  # Stulov's relaxation time
    head_radius_m: float | None = None  # the felt ball's radius for the growing patch


@dataclass
class Stroke:
    p: np.ndarray  # (n,) Pa at the listener
    fs: int
    force: np.ndarray  # (n_c,) N during the contact phase, at fs * oversample
    t_force: np.ndarray
    contact_s: float
    peak_force_n: float
    mallet_acc: np.ndarray  # m/s^2 at the contact's rate
    glide: np.ndarray  # dT / T0 at fs
    power_db: dict
    felt_u: np.ndarray | None = None  # the felt's compression (m) at the contact's rate
    patch_m: np.ndarray | None = None  # the patch's radius (m) at the contact's rate


def _solve_force_h(d: float, C: float, K: float, alpha: float, kb: float, h: float):
    """Stulov's felt over one step: F = K (kb (d - C F)_+^alpha - h), F >= 0. Returns (F, u):
    u the felt's compression (d - C F in contact, else the free felt's own (h / kb)^(1 / alpha))."""
    u_free = (h / kb) ** (1.0 / alpha) if h > 0 else 0.0
    if d <= u_free:
        return 0.0, u_free
    lo, hi = 0.0, min(d / C, K * kb * d**alpha)
    f = hi
    for _ in range(80):
        u = d - C * f
        if u <= 0:
            hi = f
            f = 0.5 * (lo + hi)
            continue
        g = f - K * (kb * u**alpha - h)
        if g > 0:
            hi = f
        else:
            lo = f
        dg = 1 + K * kb * alpha * u ** (alpha - 1) * C
        fn = f - g / dg
        f = fn if lo < fn < hi else 0.5 * (lo + hi)
        if hi - lo < 1e-13 * max(1.0, hi):
            break
    return f, d - C * f


def _high_point(md: Modes) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For the high modes: their indices, wavenumbers alpha and phi_k(r0) (the point's window)."""
    hi = np.nonzero(~md.coupled)[0]
    a = md.head.radius_m
    r0 = md.info["r0_m"]
    alpha = np.zeros(len(hi))
    by_m: dict[int, list[tuple[int, int]]] = {}
    for j, i in enumerate(hi):
        m, n = (int(s) for s in md.label[i][1:].split("_"))
        by_m.setdefault(m, []).append((j, n))
    for m, rows in by_m.items():
        zs = jn_zeros(m, max(n for _, n in rows))
        for j, n in rows:
            alpha[j] = zs[n - 1] / a
    mm = md.m[hi]
    norm = 1.0 / np.sqrt(md.head.sigma * a**2 / 2 * jv(mm + 1, alpha * a) ** 2)
    return hi, alpha, jv(mm, alpha * r0) * norm


def hertz_disc(x: np.ndarray) -> np.ndarray:
    """3 j_1(x) / x: a Hertz pressure disc's mean of J_0(alpha rho), x = alpha a."""
    x = np.asarray(x, float)
    s = np.ones_like(x)
    big = x > 1e-3
    xb = x[big]
    s[big] = 3 * (np.sin(xb) - xb * np.cos(xb)) / xb**3
    s[~big] = 1 - x[~big] ** 2 / 10
    return s


def _solve_force(delta_free: float, C: float, mal: Mallet) -> float:
    """F = K (delta_free - C F)_+^alpha, F >= 0 (monotone: Newton from the bracket's top)."""
    if delta_free <= 0:
        return 0.0
    lo, hi = 0.0, delta_free / C
    f = min(hi, mal.K * delta_free**mal.alpha)
    for _ in range(60):
        d = delta_free - C * f
        if d <= 0:
            hi = f
            f = 0.5 * (lo + hi)
            continue
        g = f - mal.K * d**mal.alpha
        if g > 0:
            hi = f
        else:
            lo = f
        dg = 1 + mal.K * mal.alpha * d ** (mal.alpha - 1) * C
        fn = f - g / dg
        f = fn if lo < fn < hi else 0.5 * (lo + hi)
        if hi - lo < 1e-12 * max(1.0, hi):
            break
    return f


def strike(
    md: Modes,
    v0_m_s: float,
    *,
    mal: Mallet = Mallet(),
    fs: int = 48000,
    seconds: float = 6.0,
    oversample: int = 8,
    tension: bool = True,
    extra_rate: np.ndarray | None = None,
    guard_s: float = 0.004,
) -> Stroke:
    """One stroke: the mallet's tip at the head at t = 0, coming down at v0."""
    om = md.omega.copy()
    if extra_rate is not None:
        om = om + 1j * extra_rate
    n_out = int(seconds * fs)
    dt = 1.0 / (fs * oversample)
    Ec = np.exp(1j * om * dt)
    phi_c = (Ec - 1) / om  # z += drive F phi for a force held over the step
    S_win = float(np.sum(2 * np.real(md.win * md.drive * phi_c)))
    C = -S_win + dt**2 / (2 * mal.mass_kg)
    # the contact's options (Mallet's docstring); off, the loop below is Rhaouti's to the bit
    hyst = mal.eps > 0
    patch = mal.head_radius_m is not None
    win, drive = md.win, md.drive
    if hyst:
        E_h = np.exp(-dt / mal.tau_s)
        q_h = dt / mal.tau_s
        c2 = mal.tau_s * (1 - (1 - E_h) / q_h)  # int_0^dt (s / dt) e^{(s - dt) / tau} ds
        c1 = mal.tau_s * (1 - E_h) - c2
        kb = 1 - mal.eps * c2 / mal.tau_s
        I_h, b_prev = 0.0, 0.0
    if patch:
        win, drive = md.win.copy(), md.drive.copy()
        hi_i, al_hi, wp_hi = _high_point(md)
        d_per_w = md.drive[hi_i] / md.win[hi_i]
        T0p = md.head.tension_n_m
        Rb = mal.head_radius_m
    u_rec, a_rec = [], []
    u_now, F_prev = 0.0, 0.0
    z = np.zeros(len(om), complex)
    y, v = 0.0, -v0_m_s
    co = md.coupled
    cidx = np.nonzero(co)[0]
    if md.L is None or not len(cidx):
        tension = False
        Lc = Qc = None
    else:
        Lc = md.L[cidx]
        Qc = md.Q[:, cidx]
    ot2 = md.omega_t2
    T0 = md.head.tension_n_m if md.head is not None else 1.0

    def tension_force(zc):
        q = 2 * np.real(Qc @ zc)
        S = 0.5 * np.sum(md.pim * q**2 * ot2) / T0
        dT = md.stretch * S / md.area_m2
        return -(dT / T0) * ot2 * q, dT / T0

    p = np.zeros(n_out)
    glide = np.zeros(n_out)
    forces, accs = [], []
    t_sep = None
    step = 0
    i_out = 0
    # the contact phase, oversampled
    while True:
        if patch:
            a_p = np.sqrt(max(Rb * u_now + F_prev * Rb / (2 * np.pi * T0p), 0.0))
            # the force spread over the patch; the felt's compression still read against the head
            # averaged over Rhaouti's measured window (his K and alpha, and the fit to his Fig.
            # 11, are against it; read over the patch itself, the patch's mean of the dimple
            # under it fed back into the force and chattered at ff: 28 contacts at E2)
            drive[hi_i] = d_per_w * wp_hi * hertz_disc(al_hi * a_p)
            C = -float(np.sum(2 * np.real(win * drive * phi_c))) + dt**2 / (2 * mal.mass_kg)
            a_rec.append(a_p)
        wf = float(np.sum(2 * np.real(win * z * Ec)))
        yf = y + dt * v
        if hyst:
            h_h = mal.eps / mal.tau_s * (E_h * I_h + c1 * b_prev)
            F, u_now = _solve_force_h(wf - yf, C, mal.K, mal.alpha, kb, h_h)
            b_now = u_now**mal.alpha
            I_h = E_h * I_h + c1 * b_prev + c2 * b_now
            b_prev = b_now
        else:
            F = _solve_force(wf - yf, C, mal)
            u_now = max(wf - yf - C * F, 0.0)
        u_rec.append(u_now)
        F_prev = F
        ft = np.zeros(len(cidx), complex)
        g = 0.0
        if tension and len(cidx):
            fh, g = tension_force(z[cidx])
            ft = 1j * (Lc @ fh)
        z = Ec * z + drive * phi_c * F
        if len(cidx):
            z[cidx] += ft * phi_c[cidx]
        y = yf + dt**2 / (2 * mal.mass_kg) * F
        v = v + dt * F / mal.mass_kg
        forces.append(F)
        accs.append(F / mal.mass_kg)
        step += 1
        if step % oversample == 0:
            p[i_out] = float(np.sum(2 * np.real(md.listen * z)))
            glide[i_out] = g
            i_out += 1
        w_now = float(np.sum(2 * np.real(win * z)))
        if F == 0 and step > 10:
            if t_sep is None:
                t_sep = step * dt
            if step * dt - t_sep > guard_s and y > w_now and step % oversample == 0:
                break
        elif F > 0:
            t_sep = None
        if i_out >= n_out:
            break
    force = np.array(forces)
    t_force = np.arange(len(force)) * dt
    on = np.nonzero(force > 0)[0]
    contact = (on[-1] - on[0] + 1) * dt if len(on) else 0.0
    # the ring: coupled modes stepped at fs with the tension; high modes in closed form
    hi = np.nonzero(~co)[0]
    z_hi0 = z[hi].copy()
    i0 = i_out
    if len(cidx):
        dto = 1.0 / fs
        Eo = np.exp(1j * om[cidx] * dto)
        phio = (Eo - 1) / om[cidx]
        zc = z[cidx]
        lc = md.listen[cidx]
        zrec = np.zeros((len(cidx), n_out - i0), np.complex64)
        for i in range(i0, n_out):
            if tension:
                fh, g = tension_force(zc)
                zc = Eo * zc + 1j * (Lc @ fh) * phio
                glide[i] = g
            else:
                zc = Eo * zc
            p[i] = float(np.sum(2 * np.real(lc * zc)))
            zrec[:, i - i0] = zc
    # high modes from i0 on, chunked, each until it is 100 dB down
    t_rel = (np.arange(n_out - i0) + 1) / fs  # z_hi0 is the state at sample i0 - 1
    if len(hi):
        rate = om[hi].imag
        t_end = np.log(1e5) / np.maximum(rate, 1e-3)
        a = md.listen[hi] * z_hi0
        for c0 in range(0, len(t_rel), 8192):
            tt = t_rel[c0 : c0 + 8192]
            alive = t_end > tt[0]
            if not alive.any():
                break
            ph = np.exp(1j * np.outer(om[hi][alive], tt))
            p[i0 + c0 : i0 + c0 + len(tt)] += 2 * np.real(a[alive] @ ph)
    # the sound power: the coupled modes' field on the power grid from their record, the high
    # modes' as a sum of their energies; over the first second and over the whole take
    _, wth = power_grid()
    pw = {}
    if len(cidx):
        mc = md.m[cidx]
        ms_total = {}
        for T_win in (1.0, seconds):
            n_w = min(zrec.shape[1], int(T_win * fs))
            e = 0.0
            for mm in np.unique(mc):
                sel = np.nonzero(mc == mm)[0]
                sig = 2 * np.real(md.far[cidx[sel]].T @ zrec[sel, :n_w])  # (n_theta, n)
                e += (1.0 if mm == 0 else 0.5) * float(wth @ np.sum(sig**2, axis=1)) / fs
            # the high modes' energy, each mode 2 |a|^2 int e^{-2 gamma t} (half of it a cos^2)
            ahi = md.far[hi] * z_hi0[:, None]
            gam = om[hi].imag
            frac = 1 - np.exp(-2 * gam * T_win)
            azi = np.where(md.m[hi] == 0, 1.0, 0.5)
            e += float(np.sum(azi * (np.abs(ahi) ** 2 @ wth) * frac / gam))
            ms_total[T_win] = e
            pw[f"lw_{T_win:g}s_db"] = float(
                10 * np.log10(max(e / T_win, 1e-30) / (20e-6) ** 2) + 10 * np.log10(4 * np.pi)
            )
    return Stroke(
        p,
        fs,
        force,
        t_force,
        contact,
        float(force.max()),
        np.array(accs),
        glide,
        pw,
        felt_u=np.array(u_rec),
        patch_m=np.array(a_rec) if patch else None,
    )


# --- a tuning's modes, kept on disk -------------------------------------------------------------


def build_cached(cfg: dict, head: mb.Head, ket: tp.Kettle, num: tp.Numerics, **kw) -> Modes:
    """``build``, kept in cache/percussion/modes/ keyed by its inputs and the source bytes of the
    modules that make the modes (this one up to the stroke's own code)."""
    import hashlib
    import pickle
    from dataclasses import asdict
    from pathlib import Path

    srcs = b"".join(Path(mod.__file__).read_bytes() for mod in (ax, mb, tp))
    me = Path(__file__).read_bytes()
    me = me[: me.index(b"# --- the stroke ---")]
    kw_key = {
        k: (asdict(v) if hasattr(v, "__dataclass_fields__") else v)
        for k, v in kw.items()
        if k != "log"
    }
    key = hashlib.sha256(
        repr((asdict(head), asdict(ket), asdict(num), sorted(kw_key.items(), key=str))).encode()
        + hashlib.sha256(srcs + me).digest()
    ).hexdigest()[:20]
    f = tp.ROOT / "cache" / "percussion" / "modes" / f"modes_{key}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    md = build(cfg, head, ket, num, **kw)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(md))
    return md
