"""The deep reed that plays (D3, docs/woodwind/BASSOON_DEEP_REED_PLAN.md): ``reed_shell.Pair``'s
blades reduced and stepped in time, for the tube's first node.

The embouchure: lips held at heights z (Grothe 2014's artificial mouth, Prototype II: the lip
module on micrometer screws, rigid behind its cushion; p. 54-55). The blades are linearised about
the reed at rest under the lips (dp = 0): K = [[K_s + sum K_l / 2, sum side K_l / 2], [sum side
K_l / 2, K_a + sum K_l / 2]] (``Pair.solve``'s Jacobian, the cushions' tangent at rest: their
contact patches held, and ``ShellReed.lip_margin`` checks that the blade never leaves a lip), M the
blades'. The large-deflection terms are left out (~1 % on the lips' curves, reports/woodwind/
bassoon/deep_reed/README.md).

The reduction: a Ritz basis of the coupled system's lowest modes and its static shapes under the
pressure and under a unit load at each tip vertex (the symmetric part, the slit), made M-orthonormal
and K-diagonal. Each reduced mode is damped at c = eta omega (the blade's loss factor as a viscous
damping at its own frequency; eta = 1 / Qr, Grothe 2014 Table 3.2's bare reed, Qr 4.3: the reed's
mode dominates its response). The slit's contact: the tip row's vertices on the mid-plane, a stiff
damped penalty, implicit within the active set (``k_contact_n_m``, numerical: small penetration).
Time: Newmark's average acceleration (unconditionally stable, no numerical damping), the tube's dt.

The pressure difference dp acts on the blades' outer faces: over the whole face (Grothe's
Prototype II doesn't seal, p. 54) or, with ``seal``, only ahead of the foremost lip's line (a human
mouth, and his Prototype I: "the mouth pressure acts only on the surfaces of the reed blades
protruding from the lips into the mouth cavity", p. 53). The area: the tip row's gaps (trapezoid).
The pumped flow: the symmetric part's swept volume (the antisymmetric part moves both blades the
same way and sweeps none).
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import scipy.linalg as sla
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from tutti.woodwind.depth.reed_shell import Lip, Pair


@dataclasses.dataclass
class ShellReed:
    pair: Pair
    lips: list[tuple[Lip, float]]  # each lip and its height (its lowest line, outward frame)
    dt: float
    eta: float
    n_modes: int = 24
    seal: bool = False
    k_contact_n_m: float = 1e5  # per tip vertex (numerical: 0.1 um under 10 mN)
    tongue_n: float = 4.0  # the tongue's force on the tip row at tg = 1 (provisional: model
    # knowledge, holds the slit shut against the attack's breath: dp 8 kPa x ~0.3 cm^2 ahead of
    # the lip ~ 2.4 N)

    def __post_init__(self) -> None:
        self._build()
        self.reset()

    def __getstate__(self) -> dict:
        """Picklable without the blades (their element closures): stepping needs only the
        reduced arrays; ``pair`` comes back as None."""
        state = dict(self.__dict__)
        state["pair"] = None
        return state

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        s, a = self.pair.sym, self.pair.anti
        n = s.ndof
        x_front = min((lip.x_l_m for lip, _ in self.lips), default=s.blade.length_m)
        weight = (lambda x, y: 1.0 if x < x_front else 0.0) if self.seal else None
        fp_s = s.pressure_load(weight)
        self.rest = self.pair.solve(np.zeros(n), self.lips)
        ds0, da0 = self.rest["ds"], self.rest["da"]
        kss, kaa, ksa = s.K, a.K, sp.csr_matrix((n, n))
        g = s._w_gp
        lip_rows, lip_c0, lip_k = [], [], []
        for lip, z in self.lips:
            d_l = ds0 + lip.side * da0
            _, kl, _, _ = s.lip_terms(lip, z, d_l)
            kss = kss + 0.5 * kl
            kaa = kaa + 0.5 * kl
            ksa = ksa + 0.5 * lip.side * kl
            w = np.einsum("gi,gi->g", g["n"], d_l[g["idx"]])
            surf = z + (g["x"] - lip.x_l_m) ** 2 / (2 * lip.radius_m)
            c = g["z_out"] + w - surf
            on = np.flatnonzero(c > 0)
            lip_rows.append((on, lip.side))
            lip_c0.append(c[on])
            lip_k.append(lip.k_pa_m * g["wt"][on])
        keep = np.concatenate([s.free, n + a.free])
        kc = sp.bmat([[kss, ksa], [ksa, kaa]]).tocsr()[keep][:, keep].tocsc()
        mc = sp.block_diag([s.M, a.M]).tocsr()[keep][:, keep].tocsc()
        nk = keep.size
        fp = np.zeros(2 * n)
        fp[:n] = fp_s
        fp = fp[keep]
        pos = np.full(2 * n, -1)
        pos[keep] = np.arange(nk)
        tip = s.tip_row
        self.tip_y = s.pts[tip, 1]
        self.tip_rest = s.rest_gap_half[tip] + ds0[tip]
        cv = tip[pos[tip] >= 0]  # the free tip vertices (the rails are held in the sym part)
        self.c_idx = np.flatnonzero(pos[tip] >= 0)
        units = np.zeros((nk, cv.size))
        units[pos[cv], np.arange(cv.size)] = 1.0
        vals, vecs = spla.eigsh(kc, k=self.n_modes, M=mc, sigma=0.0, which="LM")
        lu = spla.splu(kc)
        statics = lu.solve(np.column_stack([fp, units]))
        x = np.column_stack([vecs, statics])
        # M-orthonormal, K-diagonal (drop the near-dependent directions first)
        mr = x.T @ (mc @ x)
        ev, evec = sla.eigh(mr)
        ok = ev > ev.max() * 1e-12
        t = evec[:, ok] / np.sqrt(ev[ok])
        x = x @ t
        kr = x.T @ (kc @ x)
        w2, psi = sla.eigh(0.5 * (kr + kr.T))
        phi = x @ psi  # nk x nr
        self.omega = np.sqrt(np.maximum(w2, 0.0))
        self.nr = phi.shape[1]
        full = np.zeros((2 * n, self.nr))
        full[keep] = phi
        self.phi_s, self.phi_a = full[:n], full[n:]
        self.fp_r = phi.T @ fp
        self.p_tip = self.phi_s[tip]  # w at the tip row (rails: zero rows)
        self.p_c = self.p_tip[self.c_idx]
        self.vol_r = s.volume_functional @ self.phi_s
        self.tongue_r = -(self.tongue_n / cv.size) * self.p_c.sum(axis=0)
        # the lips' compression at their contact Gauss points, per reduced coordinate
        self.lip_b = []
        for (on, side), c0, kw in zip(lip_rows, lip_c0, lip_k, strict=True):
            nn, idx = g["n"][on], g["idx"][on]
            b = np.einsum("gi,gir->gr", nn, self.phi_s[idx] + side * self.phi_a[idx])
            self.lip_b.append((b, c0, kw))
        # Newmark (average acceleration), M = I in these coordinates
        dt = self.dt
        self.c = self.eta * self.omega
        self.k_eff = self.omega**2 + 2 * self.c / dt + 4 / dt**2
        self.g_del = (self.p_c / self.k_eff) @ self.p_c.T
        m_eff = 1.0 / np.einsum("ir,ir->i", self.p_c, self.p_c)
        self.c_contact = 2 * np.sqrt(self.k_contact_n_m * m_eff)
        self.kappa = self.k_contact_n_m + 2 * self.c_contact / dt
        # the slit's area: trapezoid weights on the tip row (both blades: 2 x the half gap)
        y = self.tip_y
        wts = np.zeros(y.size)
        wts[:-1] += 0.5 * np.diff(y)
        wts[1:] += 0.5 * np.diff(y)
        self.tip_w = wts
        self.area_rest = float(2 * np.sum(wts * np.maximum(self.tip_rest, 0.0)))
        # small-signal: d area / d q and the pumped volume's compliance (m^3 / Pa)
        self.area_r = 2 * (wts * (self.tip_rest > 0)) @ self.p_tip
        self.vol_compliance_m3_pa = float(np.sum(self.vol_r * self.fp_r / np.maximum(w2, 1e-30)))
        # the step's coefficients: q' = dp fp_k + al q + be v + ga a (+ tongue tg_k), and one
        # product for the tip row's w and the swept volume
        self._al = (4 / dt**2 + 2 * self.c / dt) / self.k_eff
        self._be = (4 / dt + self.c) / self.k_eff
        self._ga = 1.0 / self.k_eff
        self._fp_k = self.fp_r / self.k_eff
        self._tg_k = self.tongue_r / self.k_eff
        self._out = np.vstack([self.p_tip, self.vol_r[None, :]])
        self._rest_c = self.tip_rest[self.c_idx].copy()
        self._near = 0.25 * float(self._rest_c.min())  # contact is checked from here down

    # ------------------------------------------------------------------ time
    def reset(self) -> None:
        self.q = np.zeros(self.nr)
        self.v = np.zeros(self.nr)
        self.acc = np.zeros(self.nr)
        nc = self.c_idx.size
        self.active = np.zeros(nc, bool)
        self.vol = 0.0
        self.tip_w_now = self.tip_rest.copy()
        self.lip_lost = 0.0  # the largest lip_margin seen (every 16 steps)
        self.steps = 0

    def step(self, dp_pa: float, tongue: float = 0.0) -> tuple[float, float]:
        """One step under the pressure difference dp (mouth minus the slit's): (the slit's area
        m^2, the pumped flow into the tube m^3/s)."""
        dt = self.dt
        q, v, a = self.q, self.v, self.acc
        qn = dp_pa * self._fp_k + self._al * q + self._be * v + self._ga * a
        if tongue > 0:
            qn += tongue * self._tg_k
        y = self._out @ qn
        g_free = self._rest_c + y[self.c_idx]
        act = self.active
        if act.any() or g_free.min() < self._near:
            act = act | (g_free < 0)
        if act.any():
            gc = self._rest_c + self.p_c @ q
            b_damp = self.c_contact * ((2 / dt) * gc + self.p_c @ v)
            ia, lam = np.zeros(0, int), np.zeros(0)
            for _ in range(20):
                ia = np.flatnonzero(act)
                if not ia.size:
                    lam = np.zeros(0)
                    break
                ka = self.kappa[ia]
                mat = np.eye(ia.size) + ka[:, None] * self.g_del[np.ix_(ia, ia)]
                lam = np.linalg.solve(mat, -ka * g_free[ia] + b_damp[ia])
                g = g_free + self.g_del[:, ia] @ lam
                new = act.copy()
                new[ia[lam < 0]] = False
                new[(~act) & (g < 0)] = True
                if np.array_equal(new, act):
                    break
                act = new
            if ia.size:  # (ia, lam) are one solve's: the set it was solved on
                lam = np.maximum(lam, 0.0)
                qn = qn + (self.p_c[ia].T @ lam) / self.k_eff
                y = self._out @ qn
            act = np.zeros_like(act)
            act[ia] = lam > 0
        self.active = act
        dq = qn - q
        self.v = (2 / dt) * dq - v
        self.acc = (4 / dt**2) * dq - (4 / dt) * v - a
        self.q = qn
        vol = float(y[-1])
        u_swept = -(vol - self.vol) / dt
        self.vol = vol
        self.steps += 1
        if self.steps % 16 == 0:
            self.lip_lost = max(self.lip_lost, self.lip_margin())
        gap = self.tip_rest + y[:-1]
        self.tip_w_now = gap
        return float(2 * np.dot(self.tip_w, np.maximum(gap, 0.0))), u_swept

    def lip_margin(self) -> float:
        """The share of the lips' rest contact force whose patch has let go (the compression
        fallen below zero; there the linearised cushion pulls, which a cushion can't: 0 = the
        linearisation holds)."""
        out = 0.0
        for b, c0, kw in self.lip_b:
            if c0.size:
                c = c0 + b @ self.q
                out = max(out, float(np.sum(kw * np.maximum(-c, 0.0)) / np.sum(kw * c0)))
        return out

    def lip_force_n(self) -> list[float]:
        """Each lip's force now (linear in the state)."""
        return [float(np.sum(kw * (c0 + b @ self.q))) for b, c0, kw in self.lip_b]

    # ------------------------------------------------------------- checks
    def area_response(self, freqs_hz: np.ndarray) -> np.ndarray:
        """The slit's area per pascal of dp against frequency (small signal about rest)."""
        om = 2 * math.pi * np.asarray(freqs_hz, float)
        ab = self.area_r * self.fp_r
        return np.array([np.sum(ab / (self.omega**2 - o * o + 1j * o * self.c)) for o in om])
