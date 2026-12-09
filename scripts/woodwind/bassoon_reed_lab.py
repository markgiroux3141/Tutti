"""The reed lab's cheap checks (docs/woodwind/REED_LAB_HANDOFF.md Step 1), on all 60 notes (Bb1-F3 x
pp / mf / ff, ``bassoon_b3.play``: Bn1's breath, Grothe's paired lips, the volume lump, tongued).

``slit`` (Step 1 (a), BASSOON_PLAN.md decision 14 (b)): the slit's viscous flow
(``BassoonReed.slit_l_m``: Poiseuille in series with Bernoulli; off by default) and a nearly-shut
operating point. 'nsX': per note and dynamic, the reed's closing pressure pM' is set so the static
opening at that dynamic's breath (``BassoonReed.operating_point``, the slit included) is X x today's
S0, the small-signal compliance kept (k = pM / (gamma S0): S0' = pM' / (gamma k), the oboe's
``--mean`` rule, OBOE_REED_RESPONSE_PLAN.md R2; so the resonance and the pumping's volume stay).
'vsL': the slit's length L mm. The question: does the bassoon hold its register there?

``lip`` (Step 1 (b)): the lipped resonance lowered to 1.1 / 1.4 kHz (Gazengel 2007's added-mass
effect; a human lipped reed's crow placed it there, reports/woodwind/bassoon/crow/README.md) against
Grothe 2012 Fig. 4's ~1.8 kHz, Q kept.

``flow``: the static check. Grothe 2014 Fig. 4.16 (a)
(``data/datasheets/grothe_2014_fig4_16_flow.csv``): his bare reed's measured flow under a steady
drop, against Bernoulli on his fitted area law (Fig. 4.15: S_inf 6.90 mm^2, pM 8.66 kPa, kappa
1.48, alpha 1.016), the slit at each length and share, and a linear leak (his p. 81) fitted
above pM; with the opening each predicts at 7.7 kPa against his measured area law (his points sit
on it within ~0.1 mm^2). Writes flow.json.

Judged (per variant): whole notes (every sustain window the note), the low notes' |cents|; the
opening in today's S0 (closed < 1 %, mean, 95th percentile); the radiated level re main's ff; the
energy above 1 / 2 kHz (``bassoon_pp_probe.hf_measures``) and the band tilt
(``bassoon_reed_to_room.band_tilt``) against TinySOL per note and dynamic; the reed pressure's
harmonics against Grothe 2014 Fig. 5.17 (> 1 kHz, mf).

    uv run python scripts/woodwind/bassoon_reed_lab.py slit [--variants ...] [--jobs 8]
    uv run python scripts/woodwind/bassoon_reed_lab.py lip
    uv run python scripts/woodwind/bassoon_reed_lab.py leak --variants leak1 leak0.5 leak2
    uv run python scripts/woodwind/bassoon_reed_lab.py summary slit
    uv run python scripts/woodwind/bassoon_reed_lab.py flow

Writes reports/woodwind/bassoon/reed_lab/{slit,lip}.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_pp_probe as ppp  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402
from bassoon_pp_god import refine_f0  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/reed_lab"
DYNS = ("pp", "mf", "ff")
LOW = ("A#1", "B1", "C2", "C#2", "D2", "D#2", "E2", "F2")
FS_RAD = FS_SIM / 2


def _grid_a() -> dict[str, dict]:
    v: dict[str, dict] = {"base": {}}
    for slit in (0.5, 1.0, 2.0, 4.0):
        v[f"vs{slit:g}"] = {"slit_mm": slit}
    # the share of the viscous drop the blades feel (0.5 default: its mean along the slit)
    v["vs1_sh0"] = {"slit_mm": 1.0, "share": 0.0}
    v["vs1_sh1"] = {"slit_mm": 1.0, "share": 1.0}
    for x in (0.2, 0.3, 0.45):
        v[f"ns{x:g}"] = {"open": x}
        for slit in (1.0, 2.0):
            v[f"ns{x:g}_vs{slit:g}"] = {"open": x, "slit_mm": slit}
    return v


GRIDS = {
    "slit": _grid_a(),
    "lip": {"base": {}, "fr1.4": {"f_hz": 1400.0}, "fr1.1": {"f_hz": 1100.0}},
    # Grothe's residual flow (Eq. 4.29, ``BassoonReed.leak_scale``) at his fit, and at half and
    # twice it (Fig. 4.23's points scatter about that much around his line)
    "leak": {"base": {}, "leak1": {"leak": 1.0}, "leak0.5": {"leak": 0.5}, "leak2": {"leak": 2.0}},
}


def nearly_shut(reed: br.BassoonReed, pm_pa: float, x: float) -> br.BassoonReed:
    """The reed with pM' (and S0' = pM' / (gamma k), k kept) so that its operating point at the
    breath pm_pa is x x today's S0."""
    k = reed.k_pa_m2
    target = x * reed.s0_m2

    def at(pm_new: float) -> br.BassoonReed:
        return replace(reed, p_m_pa=pm_new, s0_m2=pm_new / (reed.gamma * k))

    lo, hi = pm_pa * (1 + 1e-6), 20 * reed.p_m_pa
    if at(hi).operating_point(pm_pa)[0] < target:
        raise ValueError("no pM' reaches the target")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if at(mid).operating_point(pm_pa)[0] < target:
            lo = mid
        else:
            hi = mid
    return at(0.5 * (lo + hi))


def reed_kw(spec: dict, note: str, dyn: str) -> tuple[dict, br.BassoonReed]:
    """``bassoon_b3.play``'s reed_kw for the variant, and today's reed (the embouchure)."""
    m = b3.midi(note)
    today = br.embouchure(b3.lip_force_n(m, dyn, "paired"))
    kw: dict = {}
    if spec.get("slit_mm"):
        kw["slit_l_m"] = spec["slit_mm"] * 1e-3
    if "share" in spec:
        kw["slit_share"] = spec["share"]
    if "f_hz" in spec:
        kw["f_hz"] = spec["f_hz"]
    if "leak" in spec:
        kw["leak_scale"] = spec["leak"]
    if "open" in spec:
        r = nearly_shut(replace(today, **kw), b3.breath_pa(m, dyn), spec["open"])
        kw.update(p_m_pa=r.p_m_pa, s0_m2=r.s0_m2)
    return kw, today


def one(args: tuple[str, str, str, str]) -> dict:
    grid, variant, note, dyn = args
    spec = GRIDS[grid][variant]
    kw, today = reed_kw(spec, note, dyn)
    t0 = time.perf_counter()
    r = b3.play(note, dyn, reed_kw=kw or None, full=True)
    a = b3.analyse(r)
    m = b3.midi(note)
    i0 = int(b3.BODY_S * FS_SIM)
    s = np.asarray(r["reed_s0_full"][i0:], float) * r["reed"]["s0_m2"] / today.s0_m2
    rad = np.asarray(r["radiated"][int(b3.BODY_S * FS_RAD) :], float)
    level = 20 * math.log10(float(np.std(rad)) + 1e-12)
    op_today = float(today.operating_point(b3.breath_pa(m, dyn))[0] / today.s0_m2)
    op = br.BassoonReed(**r["reed"]).operating_point(b3.breath_pa(m, dyn))[0] / today.s0_m2
    row = {
        "variant": variant,
        "note": note,
        "dyn": dyn,
        "pM_kpa": r["reed"]["p_m_pa"] / 1e3,
        "pM_today_kpa": today.p_m_pa / 1e3,
        "s0_over_today": r["reed"]["s0_m2"] / today.s0_m2,
        "static_open": float(op),
        "static_open_today": op_today,
        "regimes": a["regimes"],
        "whole": all(g == "note" for g in a["regimes"]),
        "cents": a["cents"],
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "open_mean": float(s.mean()),
        "open_p95": float(np.percentile(s, 95)),
        "open_p5": float(np.percentile(s, 5)),
        "prms_over_pm": a["pr_rms_pa"] / a["pm_pa"],
        "level_db": level,
        "elapsed_s": time.perf_counter() - t0,
    }
    if row["whole"]:
        f0 = r2r.f0_of(rad, FS_RAD, b3.hz(m))
        row["tilt"] = r2r.band_tilt(rad, FS_RAD, f0)
        row.update(ppp.hf_measures(rad, FS_RAD, refine_f0(rad, FS_RAD, f0, span_c=20.0)))
        probe = np.asarray(r["probe_full"][i0:], float)
        fp = r2r.f0_of(probe, FS_SIM, b3.hz(m))
        row["reed_h10"] = r2r.harmonics10(probe, FS_SIM, fp).tolist()
        row["f0_probe"] = fp
    return row


def tinysol_refs() -> dict:
    """TinySOL per (note, dyn): the band tilt, hf_measures and the level re its ff (dB)."""
    out: dict = {}
    for note in bn.FIRST_REGISTER:
        ff = b3.tinysol(note, "ff")
        for dyn in DYNS:
            got = b3.tinysol(note, dyn)
            if got is None:
                continue
            x, fs = got
            f0 = r2r.f0_of(x, fs, b3.hz(b3.midi(note)))
            ref = {"tilt": r2r.band_tilt(x, fs, f0)}
            xs = x[: int(1.0 * fs)]
            ref.update(ppp.hf_measures(xs, fs, refine_f0(xs, fs, f0, span_c=20.0)))
            if ff is not None:
                ref["re_ff_db"] = 20 * math.log10(float(np.std(x)) / float(np.std(ff[0])))
            out[(note, dyn)] = ref
    return out


def ff_levels() -> dict:
    sig = np.load(b3.OUT / "main_signals.npz")
    out = {}
    for note in bn.FIRST_REGISTER:
        key = f"{note}_ff_radiated"
        if key in sig:
            x = b3._sustain(sig[key], 48000, b3.BODY_S)
            out[note] = 20 * math.log10(float(np.std(x)))
    return out


def g517_ref() -> dict:
    meas: dict = {}
    with r2r.G517.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["panel"] == "reed":
                meas.setdefault(int(r["midi"]), {})[int(r["harmonic"])] = float(r["db"])
    return meas


def _med(v: list) -> float | None:
    v = [x for x in v if x is not None and math.isfinite(x)]
    return round(float(np.median(v)), 2) if v else None


def summarize(rows: list[dict]) -> dict:
    ts = tinysol_refs()
    ffl = ff_levels()
    g517 = g517_ref()
    res: dict = {}
    for v in dict.fromkeys(r["variant"] for r in rows):
        rv = [r for r in rows if r["variant"] == v]
        whole = [r for r in rv if r["whole"]]
        s: dict = {
            "whole": len(whole),
            "of": len(rv),
            "low_abs_cents": _med([abs(r["cents"]) for r in whole if r["note"] in LOW]),
        }
        for d in DYNS:
            rd = [r for r in rv if r["dyn"] == d]
            wd = [r for r in rd if r["whole"]]
            dd: dict = {
                "whole": len(wd),
                "static_open": _med([r["static_open"] for r in rd]),
                "pM_over_today": _med([r["pM_kpa"] / r["pM_today_kpa"] for r in rd]),
                "closed": _med([r["closed"] for r in wd]),
                "open_mean": _med([r["open_mean"] for r in wd]),
                "open_p95": _med([r["open_p95"] for r in wd]),
                "prms_over_pm": _med([r["prms_over_pm"] for r in wd]),
                "re_main_ff_db": _med([r["level_db"] - ffl[r["note"]] for r in wd]),
                "ts_re_ff_db": _med(
                    [ts[(r["note"], d)].get("re_ff_db") for r in wd if (r["note"], d) in ts]
                ),
            }
            for k in ("above_1k_db", "above_2k_db"):
                dd[k] = _med([r[k] for r in wd])
                dd[k + "_minus_ts"] = _med(
                    [r[k] - ts[(r["note"], d)][k] for r in wd if (r["note"], d) in ts]
                )
            tilts = [np.subtract(r["tilt"], ts[(r["note"], d)]["tilt"]) for r in wd
                     if (r["note"], d) in ts]  # fmt: skip
            dd["tilt_minus_ts"] = np.median(tilts, axis=0).round(1).tolist() if tilts else None
            if d == "mf":
                g = []
                for r in wd:
                    ref = g517.get(b3.midi(r["note"]), {})
                    ks = [k for k in range(1, 11) if r["f0_probe"] * k >= 1000 and k in ref]
                    if ks:
                        g.append(float(np.mean([r["reed_h10"][k - 1] - ref[k] for k in ks])))
                dd["reed_gt1k_minus_g517"] = _med(g)
            s[d] = dd
        by = {(r["note"], r["dyn"]): r for r in whole}
        s["grow_1_1.4k_pp_ff"] = _med(
            [by[(n, "ff")]["tilt"][1] - by[(n, "pp")]["tilt"][1] for n in bn.FIRST_REGISTER
             if (n, "pp") in by and (n, "ff") in by]
        )  # fmt: skip
        res[v] = s
    return res


def show(res: dict) -> None:
    bands = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k" for lo, hi in r2r.SPLIT_BANDS)
    for v, s in res.items():
        print(f"\n{v}: whole {s['whole']}/{s['of']}, low |c| {s['low_abs_cents']}, "
              f"1-1.4k pp->ff {s['grow_1_1.4k_pp_ff']}")  # fmt: skip
        for d in DYNS:
            x = s[d]
            print(
                f"  {d}: whole {x['whole']:2d}/20  static {x['static_open']} (pM x "
                f"{x['pM_over_today']})  closed {x['closed']}  open mean {x['open_mean']} p95 "
                f"{x['open_p95']}  prms/pm {x['prms_over_pm']}  re ff {x['re_main_ff_db']} "
                f"(TS {x['ts_re_ff_db']})"
            )
            print(
                f"      >1k {x['above_1k_db']} ({x['above_1k_db_minus_ts']} re TS)  >2k "
                f"{x['above_2k_db']} ({x['above_2k_db_minus_ts']} re TS)  tilt - TS ({bands}) "
                f"{x['tilt_minus_ts']}"
                + (f"  reed>1k - G517 {x['reed_gt1k_minus_g517']}" if d == "mf" else "")
                if x["whole"]
                else "      (no whole note)"
            )


def run(grid: str, variants: list[str], jobs: int, notes: list[str], dyns: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{grid}.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    slit = OUT / "slit.json"
    if grid != "slit" and "base" not in variants and slit.exists():  # the same base: borrow it
        have = {(r["variant"], r["note"], r["dyn"]) for r in old}
        base = json.loads(slit.read_text(encoding="utf-8"))["rows"]
        old += [
            r for r in base if r["variant"] == "base" and ("base", r["note"], r["dyn"]) not in have
        ]
    tasks = [(grid, v, n, d) for v in variants for n in notes for d in dyns]
    keep = {(t[1], t[2], t[3]) for t in tasks}
    t0 = time.perf_counter()
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(one, tasks))
    el = time.perf_counter() - t0
    print(f"{len(rows)} runs in {el:.0f} s ({el * jobs / max(len(rows), 1):.1f} s a run a worker)")
    rows = [r for r in old if (r["variant"], r["note"], r["dyn"]) not in keep] + rows
    res = summarize(rows)
    path.write_text(json.dumps({"summary": res, "rows": rows}, indent=1, default=float),
                    encoding="utf-8", newline="\n")  # fmt: skip
    show(res)


G416 = ROOT / "data/datasheets/grothe_2014_fig4_16_flow.csv"


def flow_check() -> None:
    """The slit against Grothe's measured static flow (Fig. 4.16 (a)); see the docstring."""
    with G416.open(encoding="utf-8") as fh:
        pts = [(float(r["dp_kpa"]) * 1e3, float(r["q_m3s"])) for r in csv.DictReader(fh)
               if r["series"] == "meas"]  # fmt: skip
    meas = np.array(sorted(pts))
    dp, q = meas[:, 0], meas[:, 1]
    reed = br.BassoonReed(s0_m2=6.90e-6, p_m_pa=8.66e3, gamma=1.48, flow_coef=1.016)
    hi, above = dp > 4000, dp > reed.p_m_pa
    g_leak = float(np.sum(dp[above] * q[above]) / np.sum(dp[above] ** 2))
    law77 = float(reed.static_area(7714.0))
    picks = (6763.0, 7714.0, 8700.0, 10292.0)
    cases = [("bernoulli", reed, 0.0), ("bernoulli+leak", reed, g_leak)]
    for l_mm in (0.5, 1.0, 2.0, 4.0):
        for sh in (0.5, 0.0, 1.0):
            r = replace(reed, slit_l_m=l_mm * 1e-3, slit_share=sh)
            cases.append((f"slit{l_mm:g}_share{sh:g}", r, 0.0))
    at = [int(np.argmin(abs(dp - d))) for d in picks]
    res = {"leak_m3_s_pa": g_leak, "meas_ml_s": [float(q[k] * 1e6) for k in at], "cases": {}}
    print(
        f"Fig. 4.16 (a): {dp.size} points; a linear leak fitted above pM: {g_leak:.3g} m^3/(s Pa)"
    )
    print("case                 | rms > 4 kPa (ml/s) | model / measured at 6.8 / 7.7 / 8.7 / "
          "10.3 kPa | area at 7.7 kPa / the law's")  # fmt: skip
    for name, r, lk in cases:
        model = np.array([r.operating_point(d)[1] + lk * d for d in dp])
        rms = float(np.sqrt(np.mean((model[hi] - q[hi]) ** 2)) * 1e6)
        ratio = [float(model[np.argmin(abs(dp - d))] / q[np.argmin(abs(dp - d))]) for d in picks]
        area = r.operating_point(7714.0)[0] / law77
        res["cases"][name] = {"rms_ml_s": rms, "ratio": ratio, "area_re_law": area}
        print(
            f"{name:20s} | {rms:6.1f} | " + " / ".join(f"{v:.2f}" for v in ratio) + f" | {area:.2f}"
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "flow.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=[*GRIDS, "summary", "flow"])
    ap.add_argument("grid", nargs="?", default="slit")
    ap.add_argument("--variants", nargs="+")
    ap.add_argument("--notes", nargs="+", default=list(bn.FIRST_REGISTER))
    ap.add_argument("--dyns", nargs="+", default=list(DYNS))
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "flow":
        flow_check()
        return
    if a.cmd == "summary":
        rows = json.loads((OUT / f"{a.grid}.json").read_text(encoding="utf-8"))["rows"]
        show(summarize(rows))
        return
    run(a.cmd, a.variants or list(GRIDS[a.cmd]), a.jobs, a.notes, a.dyns)


if __name__ == "__main__":
    main()
