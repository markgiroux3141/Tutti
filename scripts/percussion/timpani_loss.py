"""The head's loss (docs/percussion/TIMPANI_PLAN.md, TI3): Rhaouti 1999's viscoelastic constant
eta on the coupled modes, fitted to Fleischer's measured T60s (1/08 Abb. 70, 77, 80-82: the large
Kolberg drum with kettle A and the Mylar head at D2 / A2 / D3), then checked on Rhaouti's own drum
against his measured decays (Table V).

    python scripts/percussion/timpani_loss.py [--h-min 0.005] [--skip-rhaouti]

Each tuning's tension is the one that puts (1,1) on the note (a timpanist tunes what he hears;
Fleischer's tensions are kettle B's). Each mode's decay rate is linear in eta to first order:
rate(eta) = rate_radiation + eta * s; s is taken from eta = 0.6e-6 and the line checked at
2 x 0.6e-6. Writes reports/percussion/timpani/loss/loss.json.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from tutti.percussion import membrane as mb
from tutti.percussion import timpani as tp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "loss"
ETA0 = 0.6e-6  # Rhaouti 1999 Table I
KEYS = ("11", "21", "31")  # the order of Fleischer's triples
LN1000 = np.log(1000.0)

# Rhaouti 1999 Table V: t60 measured on their Premier 25" at D3 / their simulation (s)
RHAOUTI_T60 = {
    "01": (0.4, 0.8),
    "11": (2.8, 2.4),
    "21": (4.2, 5.0),
    "02": (0.5, 0.25),
    "31": (8.4, 6.0),
    "12": (2.4, 2.0),
    "41": (4.6, 4.8),
    "22": (0.9, 1.3),
    "03": (1.0, 0.6),
    "51": (5.2, 3.4),
}


def rates(mesh, nh, head, orders, rho, c, f_hi, check=True):
    """Per mode: (Hz, radiation rate, d rate / d eta, rate at 2 eta0 predicted / computed)."""
    base = tp.modes_by_key(mesh, nh, head, orders, rho, c, f_hi)
    out = {}
    for k, mo in base.items():
        if k.startswith("air"):
            continue
        o = tp.Order(mesh, nh, head, mo.m, rho, c, eta_s=ETA0)
        m1 = o.refine(mo.omega)
        s = (m1.omega.imag - mo.omega.imag) / ETA0
        row = {"hz": mo.hz, "rate_rad": mo.omega.imag, "slope": s, "head_share": mo.head_share}
        if check and k in ("01", "11", "21", "31", "41"):
            o2 = tp.Order(mesh, nh, head, mo.m, rho, c, eta_s=2 * ETA0)
            m2 = o2.refine(m1.omega)
            row["lin_check"] = (mo.omega.imag + 2 * ETA0 * s, m2.omega.imag)
        out[k] = row
    return out


def t60(row, eta):
    return LN1000 / (row["rate_rad"] + eta * row["slope"])


def fit_eta(model, meas, tunings):
    """eta minimizing the rms of ln(T60 model / measured) over the given data."""
    pairs = []
    for ds, data in meas.items():
        for tu in tunings:
            if tu not in data:
                continue
            for k, t in zip(KEYS, data[tu], strict=True):
                pairs.append((model[tu][k], t, ds))
    grid = np.geomspace(0.1e-6, 5e-6, 2000)
    err = np.array(
        [np.sqrt(np.mean([np.log(t60(r, e) / t) ** 2 for r, t, _ in pairs])) for e in grid]
    )
    i = int(np.argmin(err))
    return float(grid[i]), float(err[i]), pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--h-min", type=float, default=0.005)
    ap.add_argument("--kettle", default="A")
    ap.add_argument("--skip-rhaouti", action="store_true")
    a = ap.parse_args()
    cfg = tp.config()
    rho = cfg["air"]["density_kg_m3"]["value"]
    c = cfg["air"]["sound_speed_m_s"]["value"]
    ket = tp.kettle(cfg, a.kettle)
    num = tp.Numerics(h_min_m=a.h_min, h_max_m=0.05)
    t0 = time.time()
    h0 = tp.head(cfg, "A2")
    mesh, nh = tp.mesh_cached(h0.radius_m, ket, num)
    print(f"mesh {mesh.n} nodes ({time.time() - t0:.0f} s)")
    meas = {k: v for k, v in cfg["measured_t60_s"].items() if not k.startswith("_")}
    res = {"settings": {"h_min_m": a.h_min, "kettle": a.kettle}, "tunings": {}}
    model = {}
    for tu in ("D2", "A2", "D3"):
        t0 = time.time()
        guess = tp.head(cfg, "E2" if tu == "D2" else tu)
        head, _ = tp.tune(mesh, nh, guess, cfg["notes_hz"][tu], rho, c)
        model[tu] = rates(mesh, nh, head, range(4), rho, c, 420.0)
        res["tunings"][tu] = {"tension_n_m": head.tension_n_m, "modes": model[tu]}
        print(f"{tu}: T = {head.tension_n_m:.0f} N/m ({time.time() - t0:.0f} s)")
        for k in ("helmholtz", "01", "11", "21", "31", "41"):
            if k not in model[tu]:
                continue
            r = model[tu][k]
            lc = r.get("lin_check")
            lin = f"  lin {100 * (lc[0] / lc[1] - 1):+.2f} %" if lc else ""
            print(
                f"  {k:>9} {r['hz']:7.1f} Hz  T60 rad {LN1000 / r['rate_rad']:8.2f} s"
                f"  eta0 {t60(r, ETA0):6.2f} s{lin}"
            )
    # the fit: all data, and without D2 (Fleischer 1/08 9.x: the low tunings' short principal
    # and fifth are not radiation's; the kettle / support ring take them)
    fits = {}
    for name, tunings in (("all", ("D2", "A2", "D3")), ("A2_D3", ("A2", "D3"))):
        eta, err, pairs = fit_eta(model, meas, tunings)
        e0 = np.sqrt(np.mean([np.log(t60(r, ETA0) / t) ** 2 for r, t, _ in pairs]))
        fits[name] = {"eta_s": eta, "rms_ln": err, "rms_ln_at_eta0": float(e0)}
        print(
            f"fit {name}: eta {eta * 1e6:.3f}e-6 s, rms ln ratio {err:.3f}"
            f" (x{np.exp(err):.2f}); at Rhaouti's 0.6e-6: {e0:.3f} (x{np.exp(e0):.2f})"
        )
    # the measurements' own spread: rms ln of each set against the three sets' geometric mean
    spread = []
    for tu in ("D2", "A2", "D3"):
        for i in range(3):
            vals = np.log([meas[ds][tu][i] for ds in meas if tu in meas[ds]])
            spread += list(vals - vals.mean())
    fits["measurement_spread_rms_ln"] = float(np.sqrt(np.mean(np.square(spread))))
    print(f"the three measurements' own spread: rms ln {fits['measurement_spread_rms_ln']:.3f}")
    res["fits"] = fits
    eta_fit = fits["all"]["eta_s"]
    print("\nper partial, T60 (s): rad only / Rhaouti's eta / fitted eta / laser, lab, anechoic")
    table = {}
    for tu in ("D2", "A2", "D3"):
        for i, k in enumerate(KEYS):
            r = model[tu][k]
            ms = [
                meas[ds][tu][i] if tu in meas[ds] else None for ds in ("laser", "lab", "anechoic")
            ]
            table[f"{tu} {k}"] = {
                "radiation": LN1000 / r["rate_rad"],
                "eta0": t60(r, ETA0),
                "fitted": t60(r, eta_fit),
                "measured": ms,
            }
            print(
                f"  {tu} ({k[0]},{k[1]}) {LN1000 / r['rate_rad']:8.2f} {t60(r, ETA0):6.2f}"
                f" {t60(r, eta_fit):6.2f}   {ms}"
            )
        r = model[tu]["01"]
        print(
            f"  {tu} (0,1) {LN1000 / r['rate_rad']:8.2f} {t60(r, ETA0):6.2f} {t60(r, eta_fit):6.2f}"
        )
    res["table"] = table

    if not a.skip_rhaouti:
        # Rhaouti's own drum (as scripts/percussion/timpani_rhaouti.py, the tension fitted to
        # (1,1) = 147 Hz as they fitted theirs)
        head = mb.Head(0.31, 3193.0, 0.262 / 0.19e-3, 0.19e-3, 3.7e9, 0.38, "pinned")
        ket_r = tp.Kettle(radius_m=0.31, height_m=0.5, n=2.0, vent_radius_m=0.013)
        mesh_r, nh_r = tp.mesh_cached(0.31, ket_r, tp.Numerics(h_min_m=a.h_min, h_max_m=0.04))
        head, _ = tp.tune(mesh_r, nh_r, head, 147.0, 1.21, 344.0)
        mr = rates(mesh_r, nh_r, head, range(6), 1.21, 344.0, 470.0, check=False)
        print(f"\nRhaouti's drum at T = {head.tension_n_m:.0f} N/m: T60 (s)")
        print(f"{'mode':>5} {'rad':>7} {'eta0':>6} {'fitted':>7} {'measured':>9} {'their sim':>9}")
        rr = {}
        lr0, lrf, lth = [], [], []
        for k, (me, sim) in RHAOUTI_T60.items():
            if k not in mr:
                print(f"{k:>5} missing")
                continue
            r = mr[k]
            a0, af = t60(r, ETA0), t60(r, eta_fit)
            rr[k] = {
                "hz": r["hz"],
                "radiation": LN1000 / r["rate_rad"],
                "eta0": a0,
                "fitted": af,
                "measured": me,
                "their_sim": sim,
            }
            lr0.append(np.log(a0 / me))
            lrf.append(np.log(af / me))
            lth.append(np.log(sim / me))
            print(f"{k:>5} {LN1000 / r['rate_rad']:7.2f} {a0:6.2f} {af:7.2f} {me:9.2f} {sim:9.2f}")
        summ = {
            "rms_ln_eta0": float(np.sqrt(np.mean(np.square(lr0)))),
            "rms_ln_fitted": float(np.sqrt(np.mean(np.square(lrf)))),
            "rms_ln_their_model": float(np.sqrt(np.mean(np.square(lth)))),
        }
        print(
            f"rms ln vs measured: ours at 0.6e-6 {summ['rms_ln_eta0']:.3f},"
            f" ours fitted {summ['rms_ln_fitted']:.3f},"
            f" their model {summ['rms_ln_their_model']:.3f}"
        )
        res["rhaouti"] = {"tension_n_m": head.tension_n_m, "modes": rr, "summary": summ}

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "loss.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
