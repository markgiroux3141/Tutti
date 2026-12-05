"""A cheap probe of authority (reports/strings/harp/reference/README.md, "Amplitude-dependent
loss"): does the air's quadratic drag on a string at large amplitude give the real harp's
loud-note early decay?

One string's own modes (both polarizations, the model's linear losses from the coupled harp's
in-plane items), started from the finger model's release (``finger.play``) at p and at f, then
free, with the drag force per length f = -1/2 rho C_D d |v| v (v the string's local velocity, a
vector over both polarizations) on a 96-point grid, projected on the modes every step (symplectic
Euler at 96 kHz; the linear part exact per step). Out: the partials' levels per time slice re
their 0-50 ms level, against the analyser's slices of the real notes and the model's renders.

C_D: a cylinder in oscillatory flow at Keulegan-Carpenter numbers 10-50 and Re 100-1000:
1.2-2 (provisional: model knowledge, after Keulegan & Carpenter 1958 and Sarpkaya's data; the
steady-flow value at Re 100-1000 is ~1.0-1.5).

    python scripts/strings/harp_drag_probe.py     (~2 min)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import analysis as an  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_reverse as rv  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "reference" / "drag_probe.json"
RHO = 1.2
FS_P = 96_000.0
SECONDS = 2.2
K_MAX = 24
STRINGS = ("3", "10", "17", "25", "31")


def simulate(label: str, dyn: str, c_d: float) -> dict:
    s = hc.HARP_TUNING.string(label)
    m = hc._string_modes(hc.HARP_TUNING, label)
    k = min(K_MAX, m.n.size)
    w = hf.play(m, hf.DYNAMICS[dyn], hf.Pad(), np.zeros((2, m.n.size)), np.zeros((2, m.n.size)))
    q = w.q[:, :k].copy()
    v = w.v[:, :k].copy()
    om = m.omega[:k]
    sig = m.sigma[:k].copy()
    # the body's in-plane share from the coupled harp's diagonal (as the model renders)
    c = hc.coupled()
    it = c.items
    idx = it.of(hs_index(label), hc.IN_PLANE)[:k]
    sig_body = np.maximum(-c.s_items.real[idx] - it.sigma[idx], 0.0)
    sig_tot = sig + sig_body
    x = (np.arange(96) + 0.5) / 96 * s.length_m
    phi = np.sin(np.outer(m.n[:k], np.pi * x / s.length_m))  # (k, 96)
    dx = s.length_m / 96
    mass = s.mu * s.length_m / 2  # the modal mass for sin shapes
    kdrag = 0.5 * RHO * c_d * s.diameter_m
    dt = 1 / FS_P
    n_steps = int(SECONDS * FS_P)
    # the linear part, exact per step (damped oscillator), per mode
    wd = np.sqrt(np.maximum(om**2 - sig_tot**2, 0))
    e = np.exp(-sig_tot * dt)
    cs, sn = np.cos(wd * dt), np.sin(wd * dt)
    rec_every = 48
    amp = []
    for step in range(n_steps):
        if c_d > 0:
            vx = v @ phi  # (2, 96)
            speed = np.sqrt((vx * vx).sum(axis=0))
            fx = -kdrag * speed[None, :] * vx  # N/m
            v = v + dt * (fx @ phi.T) * dx / mass
        q_new = e * (q * (cs + sig_tot / wd * sn) + v / wd * sn)
        v = e * (v * (cs - sig_tot / wd * sn) - q * (om**2 / wd) * sn)
        q = q_new
        if step % rec_every == 0:
            # each mode's amplitude (both polarizations, in-plane drives the board)
            a = np.sqrt(q[0] ** 2 + (v[0] / om) ** 2)
            amp.append(a)
    amp = np.array(amp)  # (t, k)
    t = np.arange(amp.shape[0]) * rec_every / FS_P
    out = {}
    for n in (1, 2, 3):
        p = amp[:, n - 1] ** 2
        lv = []
        for a_, b_ in an.SLICES_S:
            sel = (t >= a_) & (t < b_)
            lv.append(
                float(10 * np.log10(np.mean(p[sel]))) if sel.any() and b_ <= SECONDS else None
            )
        out[n] = [None if v_ is None else round(v_ - lv[0], 1) for v_ in lv]
    v_peak = float(np.max(np.abs(w.v[0, :k] @ phi)))
    return {"slices": out, "v_peak_m_s": v_peak, "d_m": s.diameter_m}


def hs_index(label: str) -> int:
    return hc.labels().index(label)


def real_slices(src: str, dyn: str, label: str) -> dict:
    out = {}
    for e in rv.load(src):
        if e["dyn"] == dyn and e["string"] == label:
            for p in e["note"]["partials"]:
                if p["n"] <= 3 and p["slices_db"][0] is not None:
                    s = p["slices_db"]
                    out[p["n"]] = [None if v is None else round(v - s[0], 1) for v in s]
    return out


def main() -> None:
    res = {}
    for label in STRINGS:
        r = {}
        for dyn in ("p", "f"):
            for c_d in (0.0, 1.2, 2.0):
                r[f"{dyn} C_D {c_d}"] = simulate(label, dyn, c_d)
        r["real"] = {
            "tub_front ff": real_slices("tub_front", "ff", label),
            "tub_front pp": real_slices("tub_front", "pp", label),
            "rwc F": real_slices("rwc", "F", label),
            "rwc P": real_slices("rwc", "P", label),
        }
        res[label] = r
        print(
            f"string {label}: v_peak f {r['f C_D 0.0']['v_peak_m_s']:.2f} m/s, "
            f"p {r['p C_D 0.0']['v_peak_m_s']:.2f}"
        )
        for key in ("p C_D 0.0", "p C_D 1.2", "f C_D 0.0", "f C_D 1.2", "f C_D 2.0"):
            print(f"   {key:10s} p1 {r[key]['slices'][1][1:5]}  p2 {r[key]['slices'][2][1:5]}")
        for key, d in r["real"].items():
            if 1 in d:
                print(f"   {key:10s} p1 {d[1][1:5]}  p2 {d.get(2, [None] * 6)[1:5]}")
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
