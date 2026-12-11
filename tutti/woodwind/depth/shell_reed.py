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
Time: Newmark's average acceleration (unconditionally stable, no numerical damping), the tube's dt
split into ``substeps`` (the contact needs dt / 2 at 96 kHz: LEDGER B-169).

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

from tutti.woodwind.depth.reed_shell import _G6, Lip, Pair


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
    # The seam's bands (Blade.seam_m > 0) in contact too, along the whole blade: their vertices
    # join the tip row's in the contact set, and those touching at the lipped rest carry their
    # rest reaction (a constant load against the penalty's, so q = 0 stays the rest).
    band_contact: bool = False
    # A player's lip: a body behind each cushion (mass kg, its own spring N/m, damping N s/m;
    # Gazengel et al. 2007 Table 1's lips). The body rests on the teeth through the spring; the
    # cushion (the contact layer, Lip.k_pa_m) between it and the blade. None: the rig's lip, rigid
    # behind its cushion (Grothe's micrometer).
    lip_body: tuple[float, float, float] | None = None
    # The reduced modes above this (Hz) quasi-static (massless): None = all stepped by Newmark
    quasi_static_hz: float | None = None
    # The lateral gaps' flow area (m^2) added to the tip's: a S / (S + c), (a, c). Grothe 2014
    # p. 87: "the lateral contact area of the reed blade most probably is not air-tight and a gap
    # flow from the sides may also play a role"; (a, c) fitted to Fig. 4.22's flow in excess of
    # Bernoulli through the seam reed's tip (README "V2"). None: the tip's area only.
    side_leak: tuple[float, float] | None = None
    # The air in the gap (docs/fable/REED_LAB_DESIGN.md 1.4, 2.5; the user's option A, 2026-12-08):
    # over the first ``film_rows`` element rows from the tip, per strip across the width, the
    # entry's Bernoulli loss in series with the viscous drop of a thin channel (Reynolds: dp/dx =
    # -12 mu q / (w h^3), the gap linear in each element), the blades' squeeze feeding the strip's
    # flow, the film's pressure above the reed's on the blades' inner faces. Beyond the last row
    # the reed's pressure. 0: off (Bernoulli at the tip, in the caller: today's reed).
    film_rows: int = 0
    film_mu_pa_s: float = 1.8e-5  # air at ~20 C (x a factor in the experiments)
    film_rho: float = 1.2
    film_h_floor_m: float = 1e-6  # the gap where the blades touch: the surfaces' roughness
    # (provisional: model knowledge, a few um; the contact's penalty sits behind it)
    film_squeeze: bool = True
    # The lips' tissue loss (a loss factor): the cushion is viscoelastic, not a pure spring. Each
    # reduced mode gains the damping of the cushion's strain energy in it at its own frequency,
    # lip_loss x (its cushion stiffness) / omega (hysteretic, projected on the modes: diagonal, the
    # cross terms and the bodies' share dropped). 0: the elastic cushion (today's reed).
    # Experiments only (reports/woodwind/bassoon/hb/README.md). The lip's own loss: Gazengel et
    # al. 2007 Table 1's lips as bodies are near critical, zeta = c / (2 sqrt(k m)) 0.64 (small),
    # 1.08 (medium), 1.07 (high): a loss factor 2 zeta ~1.3-2.2 (the tissue taken as lossy as the
    # whole lip: provisional). The bare reed's is 0.23 (Grothe's Qr 4.3).
    lip_loss: float = 0.0
    # The reed's own steps per ``dt`` (the tube's step): Newmark and the contact at dt / substeps,
    # the pressure difference held over them; ``step`` returns the last area and the mean pumped
    # flow. At the tube's 96 kHz step the contact's active set flips on ~1 step in 5 and makes an
    # audible crackle; dt / 2 converges it to a real bassoon's (reports/woodwind/bassoon/tuning/
    # README.md "Aside", LEDGER B-169). 1: one step per dt (as before).
    substeps: int = 1
    # the player's moves while playing (set_lip_press, set_lip_body): off until set (a class
    # default, so reeds pickled before these existed step as they did)
    _press_on = False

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
        k_sa, m_sa = self.pair.k_sa, self.pair.m_sa  # unequal blades (reed_shell.unequal_pair)
        kss, kaa = s.K, a.K
        ksa = sp.csr_matrix((n, n)) if k_sa is None else k_sa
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
        if m_sa is None:
            mc = sp.block_diag([s.M, a.M]).tocsr()[keep][:, keep].tocsc()
        else:
            mc = sp.bmat([[s.M, m_sa], [m_sa, a.M]]).tocsr()[keep][:, keep].tocsc()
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
        self.n_tip_c = cv.size
        lam0 = np.zeros(cv.size)
        if self.band_contact and s.blade.seam_m > 0:
            bl = s.blade
            zb = bl.z_inner(s.pts[:, 0], s.pts[:, 1])
            in_band = zb <= bl.seam_slope * bl.seam_m * (1 + 1e-9)
            band = np.flatnonzero(in_band & (s.vx_i > 0) & (pos[: s.nv] >= 0))
            cv = np.concatenate([cv, band])
            # the rest's contact reactions (> 0: the mid-plane pushes the blade outward)
            fl_rest = np.zeros(n)
            for lip, z in self.lips:
                fl_rest += 0.5 * s.lip_terms(lip, z, ds0 + lip.side * da0)[0]
            react = s.K @ ds0 - fl_rest
            if k_sa is not None:
                react = react + k_sa @ da0
            react = react[: s.nv]
            act0 = self.rest["act"]
            lam0 = np.where(act0[cv], np.maximum(react[cv], 0.0), 0.0)
        self.c_vert = cv
        units = np.zeros((nk, cv.size))
        units[pos[cv], np.arange(cv.size)] = 1.0
        loads = [fp, units]
        if self.lip_body is not None:  # the blades' static shape under each body's unit lift
            for (on, side), _, kw in zip(lip_rows, lip_c0, lip_k, strict=True):
                f_s = np.zeros(n)
                np.add.at(f_s, g["idx"][on], 0.5 * kw[:, None] * g["n"][on])
                loads.append(np.concatenate([f_s, side * f_s])[keep][:, None])
        # ARPACK's start vector fixed: its default is random, and the reduced basis's round-off
        # then differs run to run, which the played note amplifies (the same D3 ff: the share
        # shut 0.061 / 0.057, bands +-0.2 dB; 2026-12-09, the reproducibility rule)
        v0 = np.ones(kc.shape[0])
        vals, vecs = spla.eigsh(kc, k=self.n_modes, M=mc, sigma=0.0, which="LM", v0=v0)
        lu = spla.splu(kc)
        statics = lu.solve(np.column_stack(loads))
        x = np.column_stack([vecs, statics])
        # each column M-normalised first (the static shapes are ~1e-5 of the modes' scale: a
        # relative cut on the unscaled Gram matrix dropped them all, 2026-12-08), then
        # M-orthonormal, K-diagonal (the near-dependent directions dropped)
        x = x / np.sqrt(np.einsum("ij,ij->j", x, mc @ x))[None, :]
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
        self.p_c = self.phi_s[cv]  # w at the contact vertices (the tip row's first)
        self.vol_r = s.volume_functional @ self.phi_s
        nt = self.n_tip_c
        self.tongue_r = -(self.tongue_n / nt) * self.p_c[:nt].sum(axis=0)
        # the lips' compression at their contact Gauss points, per reduced coordinate
        self.lip_b = []
        for (on, side), c0, kw in zip(lip_rows, lip_c0, lip_k, strict=True):
            nn, idx = g["n"][on], g["idx"][on]
            b = np.einsum("gi,gir->gr", nn, self.phi_s[idx] + side * self.phi_a[idx])
            self.lip_b.append((b, c0, kw))
        # Newmark (average acceleration), M = I in these coordinates, at the reed's own step
        dt = self.h
        self.c = self.eta * self.omega
        if self.lip_loss and self.lip_b:
            k_cush = sum(0.5 * (kw[:, None] * b * b).sum(axis=0) for b, _, kw in self.lip_b)
            self.c = self.c + self.lip_loss * k_cush / np.maximum(self.omega, 1.0)
        self.k_eff = self.omega**2 + 2 * self.c / dt + 4 / dt**2
        # the reduced modes far above the audio band (the static shapes' stiff directions) held
        # quasi-static: Newmark's average acceleration leaves them ringing at Nyquist undamped,
        # and the contacts chatter on that ringing (reports/woodwind/bassoon/deep_reed/README.md)
        qs = np.zeros(self.nr, bool)
        if self.quasi_static_hz:
            qs = self.omega > 2 * math.pi * self.quasi_static_hz
            self.k_eff[qs] = self.omega[qs] ** 2
        self._qs = qs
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
        self.flow_area_rest = self.area_rest  # what step returns at rest (the lateral gaps' too)
        if self.side_leak is not None:
            a, c = self.side_leak
            self.flow_area_rest += a * self.area_rest / (self.area_rest + c)
        # small-signal: d area / d q and the pumped volume's compliance (m^3 / Pa)
        self.area_r = 2 * (wts * (self.tip_rest > 0)) @ self.p_tip
        self.vol_compliance_m3_pa = float(np.sum(self.vol_r * self.fp_r / np.maximum(w2, 1e-30)))
        if self.film_rows:
            if self.lip_body is not None:
                raise ValueError("the film with the lips' bodies: not built")
            self._build_film(s, ds0)
        # the step's coefficients: q' = dp fp_k + al q + be v + ga a (+ tongue tg_k), and one
        # product for the tip row's w and the swept volume
        self._al = np.where(qs, 0.0, (4 / dt**2 + 2 * self.c / dt) / self.k_eff)
        self._be = np.where(qs, 0.0, (4 / dt + self.c) / self.k_eff)
        self._ga = np.where(qs, 0.0, 1.0 / self.k_eff)
        self._fp_k = self.fp_r / self.k_eff
        self._tg_k = self.tongue_r / self.k_eff
        self._out = np.vstack([self.p_tip, self.vol_r[None, :], self.p_c])
        self._nt = tip.size
        self._rest_c = s.rest_gap_half[cv] + ds0[cv]
        # the rest's contact reactions as a constant load (zero without band contact)
        self._lam0_k = -(self.p_c.T @ lam0) / self.k_eff
        self._has_lam0 = bool(np.any(lam0 > 0))
        self._near = 0.25 * float(self._rest_c[:nt].min())  # contact is checked from here down
        self._lu_key, self._lu = None, None
        # the lips' bodies (u: each body's outward lift). In these coordinates (Pair's: the half
        # energy of both blades) the cushion's energy is (1/4) sum kw (c0 + b q - u)^2 and the
        # body's (1/4)(m u'^2 + k u^2): everything of the body's halved, so the coupling stays
        # symmetric. The step solves q and u together (Schur's complement on u).
        self.n_body = len(self.lip_b) if self.lip_body is not None else 0
        if self.n_body:
            m_b, k_b, c_b = self.lip_body
            self._bh = np.array([0.5 * (kw[:, None] * b).sum(axis=0) for b, _, kw in self.lip_b])
            k_u = np.array([0.5 * (kw.sum() + k_b) for _, _, kw in self.lip_b])
            self._mu, self._cu, self._ku = 0.5 * m_b, 0.5 * c_b, k_u
            self._ku_eff = k_u + 2 * self._cu / dt + 4 * self._mu / dt**2
            self._h = (self._bh / self.k_eff[None, :]).T  # nr x nb
            self._s_inv = np.linalg.inv(np.diag(self._ku_eff) - self._bh @ self._h)
            ph = self.p_c @ self._h
            self._g_del0 = self.g_del
            self._kb = float(k_b)
            self.g_del = self.g_del + ph @ self._s_inv @ ph.T

    def set_lip_press(self, press_m) -> None:
        """Each lip's body pressed toward its blade by press_m (m; < 0 eased off) from where the
        reed was built: the jaw and lips moving while the note sounds (the bassoon's practising
        player, scripts/woodwind/bassoon_practice_live.py). The body's spring then pulls with
        k_b press more: the lip's force on the blade follows through the body and the cushion.
        Needs the lips' bodies."""
        if not self.n_body:
            raise ValueError("set_lip_press needs lip_body")
        press = np.broadcast_to(np.asarray(press_m, float), (self.n_body,))
        self._press_f = 0.5 * self._kb * press  # halved as the body's energy (see _build)
        self._press_on = bool(np.any(press != 0))

    def set_lip_body(self, k_b: float | None = None, c_b: float | None = None) -> None:
        """The lips' bodies' spring and damping changed while playing (their tension); the
        mass stays. The press keeps its displacement (its force scales with k_b)."""
        if not self.n_body or not hasattr(self, "_g_del0"):
            raise ValueError("set_lip_body needs lip_body (built with this version)")
        dt = self.h
        if k_b is not None:
            self._ku = self._ku - 0.5 * self._kb + 0.5 * k_b
            if self._press_on:
                self._press_f = self._press_f * (k_b / self._kb)
            self._kb = float(k_b)
        if c_b is not None:
            self._cu = 0.5 * c_b
        self._ku_eff = self._ku + 2 * self._cu / dt + 4 * self._mu / dt**2
        self._s_inv = np.linalg.inv(np.diag(self._ku_eff) - self._bh @ self._h)
        ph = self.p_c @ self._h
        self.g_del = self._g_del0 + ph @ self._s_inv @ ph.T
        self._lu_key, self._lu = None, None

    def _build_film(self, s, ds0: np.ndarray) -> None:
        """The film's geometry over rows 0..film_rows (row film_rows at the reed's pressure): the
        nodes' widths and plan areas, their rest half gaps and reduced shapes, and the inner
        faces' reduced loads, a unit pressure under each node's tent (rows 0..film_rows - 1)."""
        nr_, ny = self.film_rows, s.ny
        if nr_ >= s.nx:
            raise ValueError("film_rows must be under the grid's rows")
        vid = np.arange(s.nx * ny).reshape(s.nx, ny)[: nr_ + 1]
        xs = s.pts[vid[:, 0], 0]
        ys = s.pts[vid, 1]
        wv = np.zeros_like(ys)
        wv[:, :-1] += 0.5 * np.diff(ys, axis=1)
        wv[:, 1:] += 0.5 * np.diff(ys, axis=1)
        dx = np.diff(xs)
        trib = np.zeros(nr_ + 1)
        trib[:-1] += 0.5 * dx
        trib[1:] += 0.5 * dx
        self.f_dx = dx[:, None]
        self.f_wseg = 0.5 * (wv[:-1] + wv[1:])
        self.f_vol = (wv * trib[:, None])[:nr_]  # each node's plan area
        self.f_w0 = wv[0]
        v = vid.ravel()
        self.f_g0 = (s.rest_gap_half[v] + ds0[v]).reshape(nr_ + 1, ny)
        self.f_P = self.phi_s[v]
        x_end = xs[nr_]
        f = np.zeros((s.ndof, nr_ * ny))
        for loc, wbasis, area, p in s._elem:
            if p[:, 0].min() >= x_end:
                continue
            for lg, wg in zip(*_G6, strict=True):
                x, y = lg @ p
                if x >= x_end:
                    continue
                i0 = min(int(np.searchsorted(xs, x, side="right")) - 1, nr_ - 1)
                t = (x - xs[i0]) / dx[i0]
                ycol = ys[i0] + t * (ys[i0 + 1] - ys[i0])  # the columns at this x
                k = int(np.clip(np.searchsorted(ycol, y) - 1, 0, ny - 2))
                u = float(np.clip((y - ycol[k]) / (ycol[k + 1] - ycol[k]), 0.0, 1.0))
                wts = np.zeros((nr_, ny))
                for ii, tx in ((i0, 1.0 - t), (i0 + 1, t)):
                    if ii < nr_ and tx > 0:
                        wts[ii, k] += tx * (1 - u)
                        wts[ii, k + 1] += tx * u
                nw, _ = wbasis(x, y)
                f[loc] -= wg * area * np.outer(nw, wts.ravel())
        # a unit inner pressure pushes the blade outward: minus the outer face's load
        self.f_F_r = -(self.phi_s.T @ f)

    def film_flow(self, pm: float, base: float, kp0: float) -> tuple[float, float]:
        """The flow through the tip (into the tube's first node, whose pressure is base + kp0 q)
        and the pressure difference on the outer faces (the mouth less the reed's), the film
        solved per strip: pm - a_e q^2 - sum_r R_r (q - c_r) = p_reed, c_r the squeeze's
        accumulated flow. Stores the film's load for the next step."""
        sh = self.f_g0.shape
        h = 2.0 * (self.f_g0 + (self.f_P @ self.q).reshape(sh))
        hf = np.maximum(h, self.film_h_floor_m)
        ha, hb = hf[:-1], hf[1:]
        rseg = (12 * self.film_mu_pa_s / self.f_wseg) * self.f_dx * (ha + hb) / (2 * ha**2 * hb**2)
        if self.film_squeeze:
            hd = 2.0 * (self.f_P @ self.v).reshape(sh)[:-1]
            hd = np.where(h[:-1] > self.film_h_floor_m, hd, 0.0)
            c = np.cumsum(self.f_vol * hd, axis=0)
        else:
            c = np.zeros_like(rseg)
        a_e = 0.5 * self.film_rho / (self.f_w0 * hf[0]) ** 2
        rtot = rseg.sum(axis=0)
        rc = (rseg * c).sum(axis=0)
        p = self._f_p_reed
        qi = np.zeros_like(rtot)
        for _ in range(40):
            d = pm - p + rc
            ad = np.abs(d)
            qi = np.sign(d) * 2 * ad / (rtot + np.sqrt(rtot * rtot + 4 * a_e * ad))
            g = p - base - kp0 * qi.sum()
            step = g / (1 + kp0 * np.sum(1.0 / (rtot + 2 * a_e * np.abs(qi))))
            p -= step
            if abs(step) < 1e-5:
                break
        d = pm - p + rc
        ad = np.abs(d)
        qi = np.sign(d) * 2 * ad / (rtot + np.sqrt(rtot * rtot + 4 * a_e * ad))
        e = np.cumsum((rseg * (qi[None, :] - c))[::-1], axis=0)[::-1]
        self.film_e = e
        self._f_p_reed = p
        if self.film_squeeze:
            # the squeeze's part, linear in the nodes' closing speeds hd (per strip): de_r / dhd_m
            # = A_m (gamma S_r S_m - S_max(r, m)), S_r = sum_{k >= r} R_k, gamma = dq_in / dD. Taken
            # out of e here and put back implicitly in the next step (``step``: with v_new)
            nr_, ny = rseg.shape
            s_r = np.cumsum(rseg[::-1], axis=0)[::-1]
            gam = 1.0 / (rtot + 2 * a_e * np.abs(qi))
            a_m = self.f_vol * (h[:-1] > self.film_h_floor_m)
            idx = np.arange(nr_)
            s_max = s_r[np.maximum(idx[:, None], idx[None, :])]  # (R, R, ny)
            g = a_m[None, :, :] * (gam[None, None, :] * s_r[:, None, :] * s_r[None, :, :] - s_max)
            gfull = np.zeros((nr_, ny, nr_, ny))
            jj = np.arange(ny)
            gfull[:, jj, :, jj] = np.moveaxis(g, 2, 0)
            gfull = gfull.reshape(nr_ * ny, nr_ * ny)
            p2 = 2.0 * self.f_P[: nr_ * ny]
            self._film_B = (self.f_F_r @ gfull) @ p2
            self._film_B[:, self._qs] = 0.0
            hd = 2.0 * (self.f_P[: nr_ * ny] @ self.v)
            e = e - (gfull @ hd).reshape(e.shape)
        self._film_f_k = (self.f_F_r @ e.ravel()) / self.k_eff
        return float(qi.sum()), pm - p

    # ------------------------------------------------------------------ time
    def reset(self) -> None:
        self.q = np.zeros(self.nr)
        self.v = np.zeros(self.nr)
        self.acc = np.zeros(self.nr)
        nc = self.c_vert.size
        self.active = np.zeros(nc, bool)
        if self._has_lam0:
            self.active = self.rest["act"][self.c_vert].copy()
        self.u = np.zeros(self.n_body)
        self.vu = np.zeros(self.n_body)
        self.au = np.zeros(self.n_body)
        self.vol = 0.0
        self.tip_w_now = self.tip_rest.copy()
        self.lip_lost = 0.0  # the largest lip_margin seen (every 16 steps)
        self.steps = 0
        self._film_f_k = np.zeros(self.nr)
        self._film_B = None
        self._f_p_reed = 0.0

    @property
    def h(self) -> float:
        """The reed's own step (s): dt / substeps (reeds pickled before ``substeps`` step at dt)."""
        return self.dt / getattr(self, "substeps", 1)

    def step(self, dp_pa: float, tongue: float = 0.0) -> tuple[float, float]:
        """One tube step under the pressure difference dp (mouth minus the slit's): (the slit's
        area m^2, the pumped flow into the tube m^3/s). ``substeps`` reed steps, dp held: the
        last area, the mean flow (the volume's change over dt)."""
        n = getattr(self, "substeps", 1)
        if n == 1:
            return self._step_once(dp_pa, tongue)
        swept = 0.0
        for _ in range(n):
            area, s = self._step_once(dp_pa, tongue)
            swept += s
        return area, swept / n

    def _step_once(self, dp_pa: float, tongue: float = 0.0) -> tuple[float, float]:
        """One reed step (dt / substeps)."""
        dt = self.h
        q, v, a = self.q, self.v, self.acc
        qn = dp_pa * self._fp_k + self._al * q + self._be * v + self._ga * a
        if tongue > 0:
            qn += tongue * self._tg_k
        if self._has_lam0:
            qn += self._lam0_k
        if self.film_rows:
            qn += self._film_f_k
            if self._film_B is not None:  # the squeeze, implicit: q' = qp + K^-1 B v'
                kinv = 1.0 / self.k_eff
                b = self._film_B
                a_mat = np.eye(self.nr) - (2.0 / dt) * kinv[:, None] * b
                qn = np.linalg.solve(a_mat, qn - kinv * (b @ ((2.0 / dt) * q + v)))
        if self.n_body:
            u, vu, au = self.u, self.vu, self.au
            r_u = self._mu * ((4 / dt**2) * u + (4 / dt) * vu + au) + self._cu * ((2 / dt) * u + vu)
            if self._press_on:
                r_u = r_u - self._press_f
            un = self._s_inv @ (r_u + self._bh @ qn)
            qn = qn + self._h @ un
        y = self._out @ qn
        nt = self._nt
        g_free = self._rest_c + y[nt + 1 :]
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
                key = ia.tobytes()
                if key != self._lu_key:  # the active set rarely changes: keep its factors
                    mat = np.eye(ia.size) + ka[:, None] * self.g_del[np.ix_(ia, ia)]
                    self._lu_key, self._lu = key, sla.lu_factor(mat)
                lam = sla.lu_solve(self._lu, -ka * g_free[ia] + b_damp[ia])
                g = g_free + self.g_del[:, ia] @ lam
                new = act.copy()
                new[ia[lam < 0]] = False
                new[(~act) & (g < 0)] = True
                if np.array_equal(new, act):
                    break
                act = new
            if ia.size:  # (ia, lam) are one solve's: the set it was solved on
                lam = np.maximum(lam, 0.0)
                imp = self.p_c[ia].T @ lam
                qn = qn + imp / self.k_eff
                if self.n_body:
                    du = self._s_inv @ (self._h.T @ imp)
                    qn = qn + self._h @ du
                    un = un + du
                y = self._out @ qn
            act = np.zeros_like(act)
            act[ia] = lam > 0
        self.active = act
        dq = qn - q
        self.v = (2 / dt) * dq - v
        self.acc = (4 / dt**2) * dq - (4 / dt) * v - a
        if self._qs.any():
            self.v[self._qs] = 0.0
            self.acc[self._qs] = 0.0
        self.q = qn
        if self.n_body:
            du = un - u
            self.vu = (2 / dt) * du - vu
            self.au = (4 / dt**2) * du - (4 / dt) * vu - au
            self.u = un
        vol = float(y[nt])
        u_swept = -(vol - self.vol) / dt
        self.vol = vol
        self.steps += 1
        if self.steps % 16 == 0:
            self.lip_lost = max(self.lip_lost, self.lip_margin())
        gap = self.tip_rest + y[:nt]
        self.tip_w_now = gap
        area = float(2 * np.dot(self.tip_w, np.maximum(gap, 0.0)))
        if self.side_leak is not None:
            area += self.side_leak[0] * area / (area + self.side_leak[1])
        return area, u_swept

    def lip_margin(self) -> float:
        """The share of the lips' rest contact force whose patch has let go (the compression
        fallen below zero; there the linearised cushion pulls, which a cushion can't: 0 = the
        linearisation holds)."""
        out = 0.0
        for i, (b, c0, kw) in enumerate(self.lip_b):
            if c0.size:
                c = c0 + b @ self.q - (self.u[i] if self.n_body else 0.0)
                out = max(out, float(np.sum(kw * np.maximum(-c, 0.0)) / np.sum(kw * c0)))
        return out

    def lip_force_n(self) -> list[float]:
        """Each lip's force now (linear in the state)."""
        return [
            float(np.sum(kw * (c0 + b @ self.q - (self.u[i] if self.n_body else 0.0))))
            for i, (b, c0, kw) in enumerate(self.lip_b)
        ]

    # ------------------------------------------------------------- checks
    def area_response(self, freqs_hz: np.ndarray) -> np.ndarray:
        """The slit's area per pascal of dp against frequency (small signal about rest: the
        contacts active at rest held by their penalty, the lips' bodies free)."""
        om = 2 * math.pi * np.asarray(freqs_hz, float)
        held = np.flatnonzero(self.rest["act"][self.c_vert]) if self._has_lam0 else []
        pa = self.p_c[held]
        nr, nb = self.nr, self.n_body
        rhs = np.concatenate([self.fp_r, np.zeros(nb)])
        out = []
        for o in om:
            a = np.zeros((nr + nb, nr + nb), complex)
            a[:nr, :nr] = np.diag(self.omega**2 - o * o + 1j * o * self.c)
            if len(held):
                kc = self.k_contact_n_m + 1j * o * self.c_contact[held]
                a[:nr, :nr] += pa.T @ (kc[:, None] * pa)
            if nb:
                a[:nr, nr:] = -self._bh.T
                a[nr:, :nr] = -self._bh
                a[nr:, nr:] = np.diag(self._ku - self._mu * o * o + 1j * o * self._cu)
            out.append(self.area_r @ np.linalg.solve(a, rhs)[:nr])
        return np.array(out)
