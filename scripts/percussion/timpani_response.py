"""Each mode's response at the strike point (docs/percussion/TIMPANI_PLAN.md, TI4): the modal sum
(coupled modes by their left vectors, high head modes in vacuo) against the direct solve of the
coupled finite-element system, per order; the drum's point admittance at the normal strike point
against Fleischer 1/05 Abb. 38 (the large Kolberg drum, 12 cm from the rim, D / A / d); the
window's reach in wavenumber; the baffled head's sound against the coupled modes' at the seam.

    python scripts/percussion/timpani_response.py [--tuning A2] [--orders 0,1,2,3,6]

Writes reports/percussion/timpani/response/<tuning>.json (and a plot, git-ignored).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import spsolve
from scipy.special import jn_zeros, jv

from tutti.percussion import stroke as st
from tutti.percussion import timpani as tp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "response"


def direct_w(o: tp.Order, gwin: np.ndarray, f_hz: np.ndarray) -> np.ndarray:
    """Window displacement per newton, T(w)^-1 e, at real frequencies."""
    nk = len(o.modes.omega)
    e = np.zeros(nk + len(o.mat.free), complex)
    e[:nk] = -gwin / st.pi_m(o.m)
    out = np.zeros(len(f_hz), complex)
    for i, f in enumerate(f_hz):
        w = 2 * np.pi * f
        A, B = o.pencil(complex(w))
        x = spsolve((A - w**2 * B).tocsc(), e)
        out[i] = gwin @ x[:nk]
    return out


def modal_w(md: st.Modes, f_hz: np.ndarray, sel=None) -> np.ndarray:
    """The modal sum's window displacement per newton: sum over n of the pair at w_n and
    -conj(w_n): x y^T e / (w - w_n) T' ..., i.e. -win drive / (w - w_n) + conj pair."""
    w = 2 * np.pi * f_hz[:, None]
    om, wi, dr = md.omega, md.win, md.drive
    if sel is not None:
        om, wi, dr = om[sel], wi[sel], dr[sel]
    # z' = j w_n z + j d F  ->  Z = d F / (w - w_n); its conjugate -conj(d) F / (w + conj(w_n))
    a = wi * dr
    return np.sum(a / (w - om) - np.conj(a) / (w + np.conj(om)), axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tuning", default="A2")
    ap.add_argument("--orders", default="0,1,2,3,6")
    ap.add_argument("--kettle", default="A")
    ap.add_argument("--rim-m", type=float, default=0.12, help="strike point from the rim")
    ap.add_argument("--orders-only", action="store_true")
    a = ap.parse_args()
    cfg = tp.config()
    rho = cfg["air"]["density_kg_m3"]["value"]
    c = cfg["air"]["sound_speed_m_s"]["value"]
    eta = cfg["loss"]["eta_s"]["value"]
    ket = tp.kettle(cfg, a.kettle)
    num = tp.Numerics(h_min_m=0.005, h_max_m=0.05)
    h0 = tp.head(cfg, "E2" if a.tuning == "D2" else a.tuning)
    mesh, nh = tp.mesh_cached(h0.radius_m, ket, num)
    head, _ = tp.tune(mesh, nh, h0, cfg["notes_hz"][a.tuning], rho, c, eta_s=eta)
    r0 = head.radius_m - a.rim_m
    res = {"tuning": a.tuning, "tension_n_m": head.tension_n_m, "r0_m": r0, "orders": {}}
    win = st.Window(r0_m=r0)

    # the window's reach: |<g, phi>| of the m = 0 and m = 10 modes against wavenumber
    reach = {}
    for m in (0, 10):
        al = jn_zeros(m, 200) / head.radius_m
        al = al[al < 700]

        def shape(r, al=al, m=m):
            return (
                jv(m, al[:, None] * np.asarray(r)[None, :])
                / np.sqrt(head.sigma * head.radius_m**2 / 2 * jv(m + 1, al * head.radius_m) ** 2)[
                    :, None
                ]
            )

        g = np.abs(win.project(m, shape))
        reach[m] = {"k": al.tolist(), "g": g.tolist()}
        big = g[: max(3, len(g) // 10)].max()
        k1e3 = al[np.nonzero(g > 1e-3 * big)[0][-1]] if (g > 1e-3 * big).any() else 0
        print(f"window reach m={m}: last mode over 1e-3 of the low ones at k = {k1e3:.0f} /m")
    res["window_reach"] = reach

    # per order: modal against direct
    f = np.linspace(20.0, 1500.0, 2400)
    for m in [int(x) for x in a.orders.split(",")]:
        t0 = time.time()
        md = st.build(
            cfg,
            head,
            ket,
            num,
            eta_s=eta,
            r0_m=r0,
            listener=st.Listener(),
            orders=range(m, m + 1),
            rho=rho,
            c=c,
            log=lambda *_: None,
        )
        o = tp.Order(mesh, nh, head, m, rho, c, eta_s=eta)
        gwin = win.project(m, o.modes.shape)
        wd = direct_w(o, gwin, f)
        wm = modal_w(md, f)
        # 1/6-octave band averages of |W|^2 (a small shift of a peak is not a level error)
        edges = 2 ** np.arange(np.log2(20.0), np.log2(1500.0), 1 / 6)
        cen, db = [], []
        for lo, hi in zip(edges[:-1], edges[1:], strict=True):
            sel = (f >= lo) & (f < hi)
            if sel.sum() < 2:
                continue
            cen.append(np.sqrt(lo * hi))
            db.append(10 * np.log10(np.mean(np.abs(wm[sel]) ** 2) / np.mean(np.abs(wd[sel]) ** 2)))
        cen, db = np.array(cen), np.array(db)
        band = cen < 800
        res["orders"][m] = {
            "n_coupled": md.info["n_coupled"],
            "n_high": md.info["n_high"],
            "db_rms_below_800": float(np.sqrt(np.mean(db[band] ** 2))),
            "db_rms_800_1500": float(np.sqrt(np.mean(db[~band] ** 2))),
            "db_max_abs": float(np.abs(db).max()),
        }
        print(
            f"order {m}: {md.info['n_coupled']} coupled, {md.info['n_high']} high;"
            f" modal / direct rms {res['orders'][m]['db_rms_below_800']:.2f} dB under 800 Hz,"
            f" {res['orders'][m]['db_rms_800_1500']:.2f} dB 800-1500 Hz"
            f" ({time.time() - t0:.0f} s)"
        )
        # the seam: each coupled mode's sound at the listener against the baffled head's
        seam = []
        for i in np.nonzero(md.coupled)[0]:
            hz = md.omega[i].real / 2 / np.pi
            if hz < 300:
                continue
            seam.append((hz, md.label[i]))
        res["orders"][m]["seam_modes"] = seam

    if a.orders_only:
        return
    # the whole drum's admittance, every order, against Abb. 38's shape
    t0 = time.time()
    md = st.build_cached(
        cfg, head, ket, num, eta_s=eta, r0_m=r0, listener=st.Listener(), rho=rho, c=c
    )
    print(f"all orders: {md.info} ({time.time() - t0:.0f} s)")
    f2 = np.linspace(1.0, 500.0, 2000)
    Y = np.abs(1j * 2 * np.pi * f2 * modal_w(md, f2))
    res["admittance"] = {"f_hz": f2.tolist(), "abs_m_s_n": Y.tolist()}
    # the seam for the listener: coupled modes' sound 500-800 Hz against the high modes' just over
    co = md.coupled
    hz = md.omega.real / 2 / np.pi
    for lo, hi, name in ((500, 800, "coupled 500-800"), (800, 1100, "high 800-1100")):
        sel = (hz >= lo) & (hz < hi) & (co if name.startswith("coupled") else ~co)
        g = np.abs(md.listen[sel] * md.drive[sel] / md.omega[sel])
        res[f"listen_{name}"] = float(np.sqrt(np.mean(g**2))) if sel.any() else None
        print(f"{name}: {sel.sum()} modes, rms |listen drive / w| {res[f'listen_{name}']}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.tuning}.json").write_text(json.dumps(res), encoding="utf-8", newline="\n")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7, 3.2))
        ax.plot(f2, Y / Y[(f2 > 100) & (f2 < 125)].max() * 0.82, lw=0.8)
        ax.set_xlim(0, 500)
        ax.set_ylim(0, 2)
        ax.set_xlabel("Hz")
        ax.set_ylabel("normalized |v / F|")
        ax.set_title(f"point admittance {a.tuning}, {a.rim_m * 100:.0f} cm from the rim")
        fig.tight_layout()
        fig.savefig(OUT / f"{a.tuning}_admittance.png", dpi=120)
    except Exception as e:  # noqa: BLE001
        print("no plot:", e)


if __name__ == "__main__":
    main()
