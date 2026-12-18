"""The replica's ladder against Fleischer's measurements (docs/percussion/TIMPANI_PLAN.md, TI2-TI3):
the head alone in air at A2 (1/08 Tab. VI), then on kettle B at E2 / A2 / D3 (Tab. VIII-X).

    uv run python scripts/percussion/timpani_ladder.py [--h-min 0.005] [--thickness 0.19e-3]
        [--radius 0.365] [--out reports/percussion/timpani/ladder/<name>.json]

Prints a table of (m,1) / (0,1) / Helmholtz frequencies and radiation T60s, ours against his
computed and measured values; writes the same to the JSON.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import time
from pathlib import Path

import numpy as np

from tutti.percussion import timpani as tp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "ladder"


def run(cfg, ket_name, tunings, num, thickness, radius, f_hi=420.0):
    ket = None if ket_name is None else tp.kettle(cfg, ket_name)
    h0 = tp.head(cfg, tunings[0])
    if radius:
        h0 = dataclasses.replace(h0, radius_m=radius)
        if ket is not None:
            ket = dataclasses.replace(ket, radius_m=radius)
    t0 = time.time()
    mesh, nh = tp.build_mesh(h0.radius_m, ket, num)
    print(f"mesh {mesh.n} nodes, {len(mesh.t)} triangles, {time.time() - t0:.1f} s")
    rho = cfg["air"]["density_kg_m3"]["value"]
    c = cfg["air"]["sound_speed_m_s"]["value"]
    out = {}
    for tu in tunings:
        h = tp.head(cfg, tu)
        h = dataclasses.replace(h, radius_m=h0.radius_m)
        if thickness:
            h = dataclasses.replace(h, thickness_m=thickness)
        rows = {}
        for m in range(5):
            o = tp.Order(mesh, nh, h, m, rho, c)
            lo = 3.0 if (m == 0 and ket is not None) else 30.0
            modes = o.band(lo, f_hi)
            for mo in modes:
                key = f"{mo.m}{mo.label.split(',')[1].rstrip(')')}"
                if mo.head_share < 0.05:
                    key = "helmholtz"
                if key in rows:  # a second mode labelled alike: keep the one with more head
                    if rows[key]["head_share"] >= mo.head_share:
                        continue
                rows[key] = {
                    "hz": mo.hz,
                    "t60_radiation_s": mo.t60_s,
                    "head_share": mo.head_share,
                }
        out[tu] = rows
    return out


def table(name, res, meas):
    print(f"\n{name}")
    print(
        f"{'mode':>10} {'ours':>9} {'his calc':>9} {'measured':>9} {'ours/meas':>10} {'T60 rad':>9}"
    )
    for key in ("helmholtz", "01", "11", "21", "31", "41"):
        if key not in res:
            continue
        ours = res[key]["hz"]
        calc = meas.get("computed", {}).get(key)
        mea = meas.get("measured", {}).get(key)
        rel = f"{100 * (ours / mea - 1):+.2f} %" if mea else ""
        print(
            f"{key:>10} {ours:9.2f} {calc if calc else '':>9} {mea if mea else '':>9} {rel:>10}"
            f" {res[key]['t60_radiation_s']:9.3f}"
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--h-min", type=float, default=0.005)
    ap.add_argument("--thickness", type=float, default=None, help="override the head's thickness")
    ap.add_argument("--radius", type=float, default=None, help="override the head's radius")
    ap.add_argument("--kettle", default="B")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cfg = tp.config()
    num = tp.Numerics(h_min_m=a.h_min, h_max_m=0.05)
    res = {
        "settings": {
            "h_min_m": a.h_min,
            "thickness_m": a.thickness,
            "radius_m": a.radius,
            "kettle": a.kettle,
        }
    }
    res["open"] = run(cfg, None, ["A2"], num, a.thickness, a.radius)
    table(
        "head alone in air, A2 (Fleischer 1/08 Tab. VI)",
        res["open"]["A2"],
        cfg["measured"]["open_A2"],
    )
    res["kettle"] = run(cfg, a.kettle, ["E2", "A2", "D3"], num, a.thickness, a.radius)
    for tu in ("E2", "A2", "D3"):
        table(f"kettle {a.kettle}, {tu}", res["kettle"][tu], cfg["measured"][tu])
    errs = []
    for tu in ("E2", "A2", "D3"):
        for key, mea in cfg["measured"][tu]["measured"].items():
            if key in res["kettle"][tu]:
                errs.append(1200 * np.log2(res["kettle"][tu][key]["hz"] / mea))
    for key, mea in cfg["measured"]["open_A2"]["measured"].items():
        if key in res["open"]["A2"]:
            errs.append(1200 * np.log2(res["open"]["A2"][key]["hz"] / mea))
    errs = np.array(errs)
    res["cents_vs_measured"] = {
        "rms": float(np.sqrt(np.mean(errs**2))),
        "max_abs": float(np.abs(errs).max()),
    }
    print(
        f"\nagainst the measured modes: rms {res['cents_vs_measured']['rms']:.1f} c, "
        f"worst {res['cents_vs_measured']['max_abs']:.1f} c"
    )
    if a.out:
        p = Path(a.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
