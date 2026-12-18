"""The timpano's coupled modes: the head, the air around it and in its kettle
(docs/percussion/TIMPANI_PLAN.md, TI2-TI3; the replica is Fleischer's large Kolberg drum,
config/percussion/timpani_kolberg.json).

Per azimuthal order m the head's in-vacuo modes q (``membrane``, mass-normalized) and the air's
nodal pressures p (``axisym``) solve, with lambda = w^2,

    head:  (Omega^2 - lambda) q = D p                      (D = C_below - C_above)
    air:   (K - G(w)) p / rho = lambda (D^T q + M p / (rho c^2))

C_side[k, i] = int phi_k N_i r dr over the head's nodes on that side (the force on the head is
the pressure below minus above; the air's boundary term is -rho w^2 w above and +rho w^2 w below).
G, the sphere's outgoing condition, depends on w: each mode is found by freezing G, solving the
linear pencil near a guess (shift-invert), and repeating at the new complex w until it settles.
Re w is the mode's frequency, Im w its radiation decay (e^{j w t}: amplitude e^{-Im(w) t};
T60 = ln(1000) / Im w).

**The head's loss** (``Order.eta_s``): Rhaouti, Chaigne & Joly 1999's viscoelastic term,
sigma w_tt = div(T grad(w + eta w_t)) (their Eq. 5), on the head's stiffness: in the modal
basis Omega^2 -> Omega^2 (1 + j w eta), frozen at the mode's w like the sphere's condition. In
vacuo a mode decays at eta Omega^2 / 2 = 2 eta pi^2 f^2 (their Eq. 27). With eta = 0 radiation
is the only loss, as in Fleischer's model (1/08 6.3).
"""

from __future__ import annotations

import hashlib
import json
import pickle
from dataclasses import asdict, dataclass
from functools import cached_property
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.optimize import brentq
from scipy.sparse.linalg import LinearOperator, eigs, splu

from tutti.percussion import axisym as ax
from tutti.percussion import membrane as mb

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "percussion" / "timpani_kolberg.json"
MESH_CACHE = ROOT / "cache" / "percussion" / "meshes"


def config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _v(entry):
    return entry["value"] if isinstance(entry, dict) and "value" in entry else entry


def head(cfg: dict, tuning: str) -> mb.Head:
    h = cfg["head"]
    return mb.Head(
        radius_m=_v(h["radius_m"]),
        tension_n_m=_v(cfg["tensions_n_m"][tuning]),
        density_kg_m3=_v(h["density_kg_m3"]),
        thickness_m=_v(h["thickness_m"]),
        youngs_pa=_v(h["youngs_pa"]),
        poisson=_v(h["poisson"]),
        edge=_v(h["edge"]),
    )


# --- the kettle's profile -----------------------------------------------------------------------


def superellipse_n(volume_m3: float, radius_m: float, height_m: float) -> float:
    """n with pi R^2 H int_0^1 (1 - t^n)^(2/n) dt = the measured volume."""
    target = volume_m3 / (np.pi * radius_m**2 * height_m)
    xg, wg = np.polynomial.legendre.leggauss(200)
    t = 0.5 * (xg + 1)

    def frac(n):
        return float((0.5 * wg * (1 - t**n) ** (2 / n)).sum()) - target

    return brentq(frac, 0.8, 20.0)


@dataclass(frozen=True)
class Kettle:
    radius_m: float
    height_m: float
    n: float
    vent_radius_m: float

    def r_of_z(self, z):
        """The wall's radius at depth z (z <= 0)."""
        t = np.clip(-np.asarray(z) / self.height_m, 0.0, 1.0)
        return self.radius_m * (1 - t**self.n) ** (1 / self.n)

    def polyline(self, n_pts: int = 2000) -> np.ndarray:
        """From the rim (R, 0) down to the vent's edge (r_v, z_v)."""
        z_v = -self.height_m * (1 - (self.vent_radius_m / self.radius_m) ** self.n) ** (1 / self.n)
        # dense in z near both ends (the wall turns there); `axisym.resample` respaces it
        s = 0.5 * (1 - np.cos(np.pi * np.linspace(0.0, 1.0, n_pts)))
        z = z_v * s
        return np.stack([self.r_of_z(z), z], axis=1)


def kettle(cfg: dict, name: str) -> Kettle:
    k = cfg["kettles"][name]
    R = _v(cfg["head"]["radius_m"])
    n = superellipse_n(k["volume_m3"], R, k["height_m"])
    return Kettle(R, k["height_m"], n, 0.5 * _v(cfg["vent"]["diameter_m"]))


# --- geometry and mesh --------------------------------------------------------------------------


@dataclass(frozen=True)
class Numerics:
    h_min_m: float = 0.006  # at the head and the walls
    grade: float = 0.25  # growth of the element size with distance from the walls
    h_max_m: float = 0.04  # in the far air
    sphere_margin_m: float = 0.15  # the sphere's clearance around the body
    vent_h_m: float = 0.003  # at the vent's edge
    seed: int = 0


def build_mesh(head_r: float, ket: Kettle | None, num: Numerics) -> tuple[ax.Mesh, int]:
    """The air's mesh around the head (and the kettle, if any). Returns (mesh, n_head) where
    the wall's first n_head + 1 nodes are the head's, centre to rim."""
    if ket is None:
        zc = 0.0
        R = head_r + num.sphere_margin_m
        body = np.array([[0.0, 0.0], [head_r, 0.0]])
        tips = (False, True)
    else:
        zc = -0.5 * ket.height_m
        R = float(np.hypot(head_r, 0.5 * ket.height_m)) + num.sphere_margin_m
        body = None
        tips = (False, True)
    if ket is not None:
        # the size function's wall: 200 segments are plenty for a distance (2000 made DistMesh's
        # every iteration slow)
        wall_raw = np.vstack([[[0.0, 0.0]], ket.polyline(200)])
        vent_pt = wall_raw[-1]
    else:
        wall_raw = body
        vent_pt = None
    segs_a, segs_b = wall_raw[:-1], wall_raw[1:]

    def size(q):
        d = ax.seg_distance(q, segs_a, segs_b)
        h = np.minimum(num.h_min_m + num.grade * d, num.h_max_m)
        if vent_pt is not None:
            dv = np.hypot(q[:, 0] - vent_pt[0], q[:, 1] - vent_pt[1])
            h = np.minimum(h, num.vent_h_m + num.grade * dv)
        return h

    # the wall resampled at the local size; the head's part kept separately to count it
    head_pts = ax.resample(np.array([[0.0, 0.0], [head_r, 0.0]]), size, num.vent_h_m)
    if ket is not None:
        rest = ax.resample(ket.polyline(), size, num.vent_h_m)
        wall = np.vstack([head_pts, rest[1:]])
    else:
        wall = head_pts
    n_head = len(head_pts) - 1
    th = np.linspace(0.0, np.pi, int(np.pi * R / num.h_max_m) + 1)
    circle = np.stack([R * np.sin(th), zc + R * np.cos(th)], 1)
    pfix = np.vstack([wall, circle])

    def sdf(q):
        return np.maximum(-q[:, 0], np.hypot(q[:, 0], q[:, 1] - zc) - R)

    def hfun(q):
        return size(q) / num.h_min_m

    p, t = ax.distmesh(sdf, hfun, num.h_min_m, ((0.0, zc - R), (R, zc + R)), pfix, seed=num.seed)

    def inside(c):
        if ket is None:
            return c[:, 1] < 0
        return (c[:, 1] < 0) & (c[:, 1] > -ket.height_m) & (c[:, 0] < ket.r_of_z(c[:, 1]))

    w = ax.Wall("body", wall, tips)
    mesh = ax.split(
        p, t, [w], lambda name, c: inside(c), lambda c: inside(c).astype(int), num.h_min_m
    )
    mesh.center_z, mesh.radius = zc, R
    return mesh, n_head


def mesh_cached(head_r: float, ket: Kettle | None, num: Numerics) -> tuple[ax.Mesh, int]:
    """``build_mesh``, kept on disk keyed by its inputs and the mesher's source bytes."""
    src = (Path(ax.__file__).read_bytes(), Path(__file__).read_bytes())
    key = hashlib.sha256(
        repr((head_r, None if ket is None else asdict(ket), asdict(num))).encode()
        + hashlib.sha256(src[0]).digest()
        + hashlib.sha256(_mesher_source(src[1])).digest()
    ).hexdigest()[:20]
    f = MESH_CACHE / f"mesh_{key}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    out = build_mesh(head_r, ket, num)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(out))
    return out


def _mesher_source(src: bytes) -> bytes:
    """The part of this file that makes a mesh (the kettle and ``build_mesh``), so edits to the
    modes below do not miss the cache."""
    text = src.decode("utf-8")
    a = text.index("# --- the kettle's profile")
    b = text.index("def mesh_cached")
    return text[a:b].encode("utf-8")


# --- the coupled modes --------------------------------------------------------------------------


@dataclass
class Mode:
    m: int
    omega: complex  # rad/s
    q: np.ndarray  # head modal amplitudes
    p: np.ndarray  # air pressures (all nodes)
    head_share: float  # the head's share of the kinetic energy
    label: str

    @property
    def hz(self) -> float:
        return float(self.omega.real / (2 * np.pi))

    @property
    def t60_s(self) -> float:
        return float(np.log(1000.0) / self.omega.imag) if self.omega.imag > 0 else np.inf


@dataclass
class Order:
    """One azimuthal order's coupled problem."""

    mesh: ax.Mesh
    n_head: int
    head: mb.Head
    m: int
    rho: float
    c: float
    f_head_max_hz: float = 4000.0
    eta_s: float = 0.0  # the head's viscoelastic loss (Rhaouti 1999 Eq. 5), s

    def head_stiffness(self, omega: complex) -> np.ndarray:
        """The head's modal stiffness at (complex) omega, the loss included."""
        return self.modes.omega**2 * (1 + 1j * omega * self.eta_s)

    @cached_property
    def mat(self) -> ax.Matrices:
        return ax.assemble(self.mesh, self.m)

    @cached_property
    def modes(self) -> mb.Modes:
        return mb.modes(self.head, self.m, self.f_head_max_hz, n_min=3)

    @cached_property
    def sphere(self) -> ax.Sphere:
        k_max = 2 * np.pi * 2000.0 / self.c
        return ax.sphere(self.mesh, self.m, int(1.5 * k_max * self.mesh.radius) + 20)

    @cached_property
    def D(self) -> np.ndarray:
        above, below = self.mesh.walls["body"]
        nh = self.n_head

        def fun(q):
            return self.modes.shape(q[:, 0])

        C_up = ax.wall_projection(self.mesh, above[: nh + 1], fun)
        C_lo = ax.wall_projection(self.mesh, below[: nh + 1], fun)
        return (C_lo - C_up)[:, self.mat.free]

    @cached_property
    def _sphere_free(self) -> np.ndarray:
        pos = -np.ones(self.mesh.n, dtype=int)
        pos[self.mat.free] = np.arange(len(self.mat.free))
        idx = pos[self.sphere.nodes]
        return idx

    def pencil(self, omega: complex):
        """(A, B) at the frozen sphere condition G(omega)."""
        fr = self.mat.free
        K = self.mat.K[fr][:, fr]
        M = self.mat.M[fr][:, fr]
        nf = len(fr)
        idx = self._sphere_free
        ok = idx >= 0
        G = self.sphere.G(omega / self.c)[np.ix_(ok, ok)]
        ii, jj = np.meshgrid(idx[ok], idx[ok], indexing="ij")
        Gs = sparse.csr_matrix((G.ravel(), (ii.ravel(), jj.ravel())), shape=(nf, nf))
        H = (K.astype(complex) - Gs) / self.rho
        Om2 = sparse.diags(self.head_stiffness(omega))
        nk = len(self.modes.omega)
        Ds = sparse.csr_matrix(self.D)
        A = sparse.bmat([[Om2, -Ds], [None, H]], format="csc")
        B = sparse.bmat(
            [[sparse.identity(nk), None], [Ds.T, M / (self.rho * self.c**2)]], format="csc"
        )
        return A, B

    def _eig_near(self, omega: complex, nev: int):
        A, B = self.pencil(omega)
        sigma = omega**2
        lu = splu((A - sigma * B).tocsc())
        n = A.shape[0]
        op = LinearOperator((n, n), matvec=lambda x: lu.solve(B @ x), dtype=complex)
        mu, vec = eigs(op, k=nev, which="LM", tol=1e-12, maxiter=5000)
        lam = sigma + 1.0 / mu
        return lam, vec

    def _mode(self, omega: complex, x: np.ndarray) -> Mode:
        nk = len(self.modes.omega)
        q, pf = x[:nk], x[nk:]
        p = np.zeros(self.mesh.n, complex)
        p[self.mat.free] = pf
        w2 = abs(omega) ** 2
        e_head = w2 * np.vdot(q, q).real
        Kf = self.mat.K[self.mat.free][:, self.mat.free]
        e_air = np.vdot(pf, Kf @ pf).real / (self.rho * w2)
        share = e_head / (e_head + e_air)
        n = int(np.argmax(np.abs(q))) + 1
        return Mode(self.m, omega, q, p, float(share), f"({self.m},{n})")

    def refine(self, omega0: complex, tol: float = 1e-9, max_iter: int = 30) -> Mode:
        """Follow one mode from a guess until the sphere's condition agrees with it."""
        omega = complex(omega0)
        for _ in range(max_iter):
            lam, vec = self._eig_near(omega, 3)
            j = int(np.argmin(np.abs(lam - omega**2)))
            new = np.sqrt(lam[j])
            if new.real < 0:
                new = -new
            done = abs(new - omega) < tol * abs(new)
            omega = new
            if done:
                return self._mode(omega, vec[:, j])
        raise RuntimeError(f"mode near {omega0 / 2 / np.pi:.2f} Hz did not settle (m={self.m})")

    def band(self, f_lo: float, f_hi: float, nev: int = 12) -> list[Mode]:
        """Every coupled mode with Re f in [f_lo, f_hi]: candidates from a frozen G at a few
        shifts, each then refined."""
        shifts = np.linspace(f_lo, f_hi, max(2, int(np.ceil((f_hi - f_lo) / 150.0)) + 1))
        cands = []
        for f in shifts:
            w0 = 2 * np.pi * f
            lam, _ = self._eig_near(complex(w0), nev)
            for lm in lam:
                w = np.sqrt(lm)
                if w.real < 0:
                    w = -w
                if f_lo * 0.9 <= w.real / (2 * np.pi) <= f_hi * 1.1:
                    cands.append(w)
        out: list[Mode] = []
        self.unsettled: list[complex] = []
        for w in sorted(cands, key=lambda z: z.real):
            if any(abs(w - mo.omega) < 1e-4 * abs(w) for mo in out):
                continue
            # A frozen G admits spurious solutions of the outer air (strongly damped, no
            # fixed point): those that do not settle are recorded and skipped.
            try:
                mo = self.refine(w)
            except RuntimeError:
                self.unsettled.append(w)
                continue
            if f_lo <= mo.hz <= f_hi and not any(
                abs(mo.omega - o.omega) < 1e-6 * abs(mo.omega) for o in out
            ):
                out.append(mo)
        return sorted(out, key=lambda mo: mo.hz)


def mode_key(mo: Mode) -> str:
    """'mn' from the label, 'helmholtz' for the air's own mode at the bottom (little head)."""
    if mo.head_share < 0.05:
        return "helmholtz" if mo.m == 0 and mo.hz < 40 else f"air{mo.m}_{mo.hz:.0f}"
    return f"{mo.m}{mo.label.split(',')[1].rstrip(')')}"


def modes_by_key(mesh, n_head, head, orders, rho, c, f_hi, eta_s=0.0) -> dict[str, Mode]:
    """The coupled modes of the given orders up to f_hi, keyed by ``mode_key`` (of two alike,
    the one with more head)."""
    out: dict[str, Mode] = {}
    for m in orders:
        o = Order(mesh, n_head, head, m, rho, c, eta_s=eta_s)
        for mo in o.band(3.0 if m == 0 else 30.0, f_hi):
            k = mode_key(mo)
            if k not in out or out[k].head_share < mo.head_share:
                out[k] = mo
    return out


def tune(
    mesh,
    n_head,
    head: mb.Head,
    f11_hz: float,
    rho: float,
    c: float,
    eta_s: float = 0.0,
    tol_cents: float = 0.02,
    max_iter: int = 12,
) -> tuple[mb.Head, Mode]:
    """The tension that puts the (1,1) mode, the principal, on f11_hz: a timpanist tunes the
    note he hears. Iterates T <- T (f11 / f)^2 from the given head's tension."""
    import dataclasses

    h = head
    guess = None
    for _ in range(max_iter):
        o = Order(mesh, n_head, h, 1, rho, c, eta_s=eta_s)
        if guess is None:
            mo = min(
                (x for x in o.band(30.0, 2.2 * f11_hz) if x.head_share > 0.05),
                key=lambda x: x.hz,
            )
        else:
            mo = o.refine(guess)
        err = 1200 * np.log2(mo.hz / f11_hz)
        if abs(err) < tol_cents:
            return h, mo
        guess = mo.omega * f11_hz / mo.hz
        h = dataclasses.replace(h, tension_n_m=h.tension_n_m * (f11_hz / mo.hz) ** 2)
    raise RuntimeError(f"tension for (1,1) = {f11_hz} Hz did not settle")
