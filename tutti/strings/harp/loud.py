"""The loud window: a plucked string's first moments, while it swings wide enough for two
amplitude-dependent effects the linear harp leaves out (reports/strings/harp/reference/README.md,
"A deeper simulation", candidates 1 and 2).

1. **The air's quadratic drag.** The string's linear air loss (``strings``: Woodhouse & Lynch-Aird
   2019's oscillating-cylinder law) is the small-amplitude limit. At the amplitudes of a loud
   pluck (Keulegan-Carpenter numbers 2 pi A / d of ~5-50) the flow separates and the drag per
   length grows with the square of the speed (Morison's form):

       f = -1/2 rho C_D d |v| v      (v the string's local velocity, both polarizations)

   The real harps' loud notes lose energy 2-3x faster than soft ones over their first half second,
   which the linear harp cannot do (the reference analysis; its probe reproduced it with this law).
2. **Tension modulation** (Kirchhoff-Carrier). The stretch of a displaced string raises its
   tension, uniformly along it (the longitudinal waves are 3-10x faster than the transverse):

       dT = E A / (2 L) * integral (u_x^2 + w_x^2) dx = E A / 4 * sum_n k_n^2 (q_n^2 + p_n^2)

   so every mode's stiffness rises while the note is loud, and the pitch glides down as it
   decays (the real f notes start 4-15 cents sharp; at p, 0).

**The window.** At the finger's release the string is still out of the coupled harp (the finger
took it out, ``coupled.FingerAt``). Here it runs on, on its own modes, each mode at its coupled
item's own complex frequency (``Coupled.s_items``: the string's loss plus the body's diagonal
share, with the body's pitch shift), stepped exactly; the two nonlinear forces, projected on the
modes, are held over each step. Its end forces drive the body as the finger's do. The window ends
when the drag drains under ``Loud.end_share`` of the linear losses' power (the tension's glide
falls with the same amplitude), and the string goes back into the coupled harp.

What the window leaves out: the strings' sympathetic exchange during it (the other strings build
up from the string's energy only after it returns), and the nonlinear forces on modes above
``Loud.f_max_hz`` (they evolve linearly; the drag would add the same few /s as on the low ones,
small against their own losses). Both are small against the effects modelled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from tutti.strings.harp import strings as hs

RHO_AIR = 1.2  # kg/m3 (the config's air: 20 C)


@dataclass(frozen=True)
class Loud:
    """The loud window's values."""

    c_d: float = 1.5
    """The drag coefficient of a cylinder in oscillatory flow at Keulegan-Carpenter numbers 5-50
    and Stokes numbers d^2 f / nu of ~10-300. provisional: model knowledge (Keulegan & Carpenter
    1958; Sarpkaya's U-tube data: 1.2-2 there; the steady value at Re 100-1000 is ~1.0-1.5); to
    be chosen inside 1.2-2 against the real loud decays of several strings."""
    tension_modulation: bool = True
    f_max_hz: float = 6000.0  # the modes the nonlinear forces act on
    k_max: int = 64  # and at most this many
    grid_per_mode: int = 4  # the drag's quadrature points per mode (at least 32 along the string)
    end_share: float = 0.03
    """The window ends when the drag's power, averaged over ``check_s``, falls under this share
    of the linear losses' power ..."""
    end_rise: float = 2e-4
    """... and the tension's mean rise under this share of the tension (0.17 cents)."""
    check_s: float = 0.01
    max_s: float = 2.0


@dataclass
class Ring:
    """What the loud window leaves: the string's state at its end, its end forces and its axial
    force at the board over it."""

    q: np.ndarray  # (2, K) modal displacements at the end (in-plane, sideways)
    v: np.ndarray  # (2, K) and velocities
    end_force: np.ndarray  # (2, n) the end forces at the board, at fs
    slopes: list  # per polarization: (top, n) k_n q_n(t) of the modes below fs / 4 (for the axial)
    fs: float
    n_steps: int
    drag_share: np.ndarray  # (n_checks,) the drag's share of the losses' power, per check
    tension_rise: np.ndarray  # (n_checks,) dT / T, per check
    driven: np.ndarray | None = None  # (P, n): ``drive``'s outputs over the window, at fs

    @property
    def seconds(self) -> float:
        return self.n_steps / self.fs


def ring(
    m: hs.Modes,
    lam: np.ndarray,
    q0: np.ndarray,
    v0: np.ndarray,
    loud: Loud = Loud(),
    fs: float = 48_000.0,
    drive: np.ndarray | None = None,
) -> Ring:
    """Run string ``m`` from its release state (q0, v0: (2, K)) with each mode at the complex
    frequency ``lam`` ((2, K): the coupled items' own, ``Coupled.s_items``) and the loud window's
    forces, until the drag fades. Exact steps at ``fs``: the tension's rise held in each mode's
    stiffness over the step, the drag an impulse after it. ``drive`` (P, 2 K complex): outputs
    linear in the string's item-space state (``coupled.put_string``'s, in-plane then sideways),
    recorded each sample in ``Ring.driven`` (the other strings' forced motion at their ports,
    ``coupled.perform``)."""
    s = m.string
    big_k = m.n.size
    h = 1.0 / fs
    sig = -lam.real
    wd = lam.imag
    e_step = np.exp(lam * h)
    mass = m.modal_mass_kg
    w2 = np.abs(lam) ** 2  # the undamped frequency squared of each item
    z = q0 - 1j * (v0 + sig * q0) / wd  # (2, K), the items' own form
    gain = m.bridge_force_gain()
    kn = m.n * math.pi / s.length_m
    # the nonlinear modes
    k_nl = int(min(loud.k_max, max(1, np.count_nonzero(m.f_hz < loud.f_max_hz)), big_k))
    n_grid = max(32, loud.grid_per_mode * k_nl)
    x = (np.arange(n_grid) + 0.5) / n_grid * s.length_m
    phi = np.sin(np.outer(kn[:k_nl], x))  # (k_nl, n_grid)
    dx = s.length_m / n_grid
    k_drag = 0.5 * RHO_AIR * loud.c_d * s.diameter_m
    d = s.core_diameter_m or s.diameter_m
    ea = s.youngs_modulus_pa * math.pi * d * d / 4.0
    t0 = s.tension_n
    lam_nl = lam[:, :k_nl]
    k2 = kn[:k_nl] ** 2
    # the axial force's slopes: modes below fs / 4 above -80 dB of the largest slope at the start
    low = m.f_hz < fs / 4
    a0 = np.abs(z) * kn[None, :]
    tops = []
    for p in range(2):
        on = low & (a0[p] > 1e-4 * max(a0.max(), 1e-30))
        tops.append(int(np.nonzero(on)[0].max()) + 1 if on.any() else 0)
    n_max = int(loud.max_s * fs)
    end_f = np.zeros((2, n_max))
    slopes = [np.zeros((tops[p], n_max)) for p in range(2)]
    n_check = max(1, int(round(loud.check_s * fs)))
    driven = None if drive is None else np.zeros((drive.shape[0], n_max))
    root_m = math.sqrt(mass)
    # the nonlinear modes step as real (q, v) by a symplectic split (Strang): half a kick of the
    # nonlinear forces, the exact linear step (each a damped oscillator at its item's frequency),
    # the other half kick. The tension's force is the gradient of the stretch's energy
    # E A L S^2 / 32 (S = sum k_n^2 q_n^2), so the split keeps its energy without drift (a
    # stiffness held over each step instead pumped the top strings' fast modes); the drag, a
    # loss, kicks explicitly. The other modes stay linear, in the items' form.
    qn = z[:, :k_nl].real.copy()
    vn = (lam_nl * z[:, :k_nl]).real
    sig_nl = sig[:, :k_nl]
    w2_nl = w2[:, :k_nl]
    wd_nl = wd[:, :k_nl]
    e_nl = np.exp(-sig_nl * h)
    cs, sn = np.cos(wd_nl * h), np.sin(wd_nl * h)
    a_qq = e_nl * (cs + sig_nl / wd_nl * sn)
    a_qv = e_nl * sn / wd_nl
    a_vq = -e_nl * w2_nl / wd_nl * sn
    a_vv = e_nl * (cs - sig_nl / wd_nl * sn)
    stiff = k2[None, :] / s.mu  # the rise of omega^2 per newton of tension
    lin = slice(k_nl, big_k)

    def kick_acc(qv: np.ndarray, vv_: np.ndarray) -> tuple[np.ndarray, float, float]:
        """The nonlinear forces' modal accelerations, the tension's rise and the drag's power."""
        acc = np.zeros_like(qv)
        rise = pw = 0.0
        if loud.tension_modulation:
            rise = ea / 4.0 * float(np.sum(k2[None, :] * qv * qv))
            acc -= rise * stiff * qv
        if loud.c_d > 0.0:
            vx = vv_ @ phi  # (2, n_grid)
            speed = np.sqrt(vx[0] * vx[0] + vx[1] * vx[1])
            fx = -k_drag * speed[None, :] * vx  # N/m
            acc += (fx @ phi.T) * dx / mass
            pw = float(k_drag * np.sum(speed**3) * dx)
        return acc, rise, pw

    p_drag = p_lin = rise_sum = 0.0
    shares, rises = [], []
    acc, dt_rise, pw = kick_acc(qn, vn)
    i = 0
    for i in range(n_max):
        rise_sum += dt_rise
        p_drag += pw
        # the linear losses' power: 2 sigma times each item's energy
        z_l = z[:, lin]
        vv = (lam[:, lin] * z_l).real
        qq = z_l.real
        p_lin += float(np.sum(sig_nl * mass * (vn * vn + w2_nl * qn * qn)))
        p_lin += float(np.sum(sig[:, lin] * mass * (vv * vv + w2[:, lin] * qq * qq)))
        # record, then step
        for p in range(2):
            end_f[p, i] = float(gain[:k_nl] @ qn[p]) + float(gain[lin] @ qq[p])
            if tops[p]:
                t_nl = min(tops[p], k_nl)
                slopes[p][:t_nl, i] = kn[:t_nl] * qn[p, :t_nl]
                if tops[p] > k_nl:
                    slopes[p][k_nl:, i] = kn[k_nl : tops[p]] * qq[p, : tops[p] - k_nl]
        if driven is not None:
            q_all = np.concatenate([qn, qq], axis=1)
            v_all = np.concatenate([vn, vv], axis=1)
            a_all = root_m * (q_all - 1j * (v_all + m.sigma * q_all) / m.omega_d)
            driven[:, i] = (drive @ a_all.ravel()).real
        vn = vn + 0.5 * h * acc
        qn, vn = a_qq * qn + a_qv * vn, a_vq * qn + a_vv * vn
        acc, dt_rise, pw = kick_acc(qn, vn)
        vn = vn + 0.5 * h * acc
        z[:, lin] = z_l * e_step[:, lin]
        if (i + 1) % n_check == 0:
            share = p_drag / max(p_lin, 1e-30)
            rise = rise_sum / n_check / t0
            shares.append(share)
            rises.append(rise)
            p_drag = p_lin = rise_sum = 0.0
            if share < loud.end_share and rise < loud.end_rise:
                break
    n = i + 1
    q = z.real.copy()
    v = (lam * z).real
    q[:, :k_nl], v[:, :k_nl] = qn, vn
    return Ring(
        q=q,
        v=v,
        end_force=end_f[:, :n],
        slopes=[sl[:, :n] for sl in slopes],
        fs=fs,
        n_steps=n,
        drag_share=np.array(shares),
        tension_rise=np.array(rises),
        driven=None if driven is None else driven[:, :n],
    )
