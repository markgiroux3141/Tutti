"""T8, the low register and the pedal (docs/brass/TUBA_PLAN.md "T8"; the playbook's T8).

    scan    the tone against the two tubists by the harmonic's frequency: every note of T5's
            check (held 2.5 s through the even player, steepened, reports/brass/tuba2/t5/
            check.json: the radiated sound power's first ten harmonics re the strongest) against
            Iowa's and TinySOL's tubists at pp, mf, ff; each tone's ten harmonics re their own
            sum, ours less theirs, pooled in third octaves of the harmonic's frequency (the
            horn's ``horn_join/tone_scan_adopted.py`` on the tuba); and each note's fundamental
            re its strongest harmonic -> t8/scan.json
    pilot   the lip's dials (mass, largest opening, q) on C1, F1, A sharp 1, D2 at today's mf
            breath over the lips' tension, the linear bore -> t8/pilot.json
    mass    the lip's mass x 1 to 0.25 on every note B0-E2, the same way -> t8/mass.json
    pedal   the pedal B flat 0 (open) on today's lips: held 2.5 s on the steepened bore over a
            grid of tensions (x the open horn's 1st resonance's... read from the chart's B0
            row's lips scaled down) and breaths, read by ``tuba_lab.measure`` -> t8/pedal.json

    .venv/Scripts/python.exe scripts/brass/tuba_low.py STEP [--workers 12]

-> reports/brass/tuba2/t8/
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t8"
CHECK = ROOT / "reports" / "brass" / "tuba2" / "t5" / "check.json"
DYNS = {"pp": "0.0", "mf": "0.5", "ff": "1.0"}
NH = 10
REF_AGREE_C = 50.0  # a recorded note is used only if its pitch is within this of the note


def ref_tone(x: np.ndarray, fs: float, m: int):
    f = lab.pitch_hz(x, fs)
    if not np.isfinite(f) or abs(1200 * math.log2(f / hz(m))) > REF_AGREE_C:
        return None
    return [float(v) for v in lab.tone(x, fs, f).harmonics_db[:NH]]


def shape(h) -> np.ndarray:
    h = np.asarray(h, float)
    return h - 10 * np.log10(np.sum(10 ** (h / 10)))


def bins(pts: list[dict]) -> list[dict]:
    edges = 25 * 2 ** (np.arange(0, 22) / 3)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        q = [p for p in pts if lo <= p["hz"] < hi]
        if not q:
            continue
        rows.append({"lo_hz": round(float(lo)), "hi_hz": round(float(hi)), "n": len(q),
                     "median_db": round(float(np.median([p["d"] for p in q])), 1),
                     "h1_db": (round(float(np.median([p["d"] for p in q if p["h"] == 1])), 1)
                               if any(p["h"] == 1 for p in q) else None)})  # fmt: skip
    return rows


def step_scan() -> None:
    check = json.loads(CHECK.read_text(encoding="utf-8"))["notes"]
    out: dict = {"source": str(CHECK.relative_to(ROOT)), "dyns": {}}
    for dyn, vel in DYNS.items():
        iowa = lab.iowa(dyn)
        refs = {"iowa": {}, "tinysol": {}}
        for m_s in check:
            m = int(m_s)
            if m in iowa:
                refs["iowa"][m] = ref_tone(iowa[m][0], iowa[m][1], m)
            ts = lab.tinysol(m, dyn)
            if ts is not None:
                refs["tinysol"][m] = ref_tone(ts[0], ts[1], m)
        row: dict = {"bins": {}, "h1_re_strongest": {}}
        for who, rs in refs.items():
            pts = []
            for m_s, by_vel in check.items():
                m = int(m_s)
                r, ours = rs.get(m), by_vel.get(vel, {}).get("rad_h_db")
                if r is None or not ours:
                    continue
                d = shape(ours) - shape(r)
                pts += [{"midi": m, "h": k + 1, "hz": (k + 1) * hz(m), "d": float(d[k])}
                        for k in range(NH)]  # fmt: skip
            row["bins"][who] = bins(pts)
        for m_s, by_vel in check.items():
            m = int(m_s)
            ours = by_vel.get(vel, {}).get("rad_h_db")
            vals = [None if not ours else round(float(ours[0] - max(ours)), 1)]
            for who in ("iowa", "tinysol"):
                r = refs[who].get(m)
                vals.append(None if r is None else round(float(r[0] - max(r)), 1))
            row["h1_re_strongest"][tuba.name_of(m)] = vals
        out["dyns"][dyn] = row
        print(f"== {dyn}: ours less the tubists' by the harmonic's frequency (median dB, "
              "the fundamentals alone, harmonics)")  # fmt: skip
        by = {who: {b["lo_hz"]: b for b in row["bins"][who]} for who in refs}
        for lo in sorted(set(by["iowa"]) | set(by["tinysol"])):
            cells = []
            for who in ("iowa", "tinysol"):
                b = by[who].get(lo)
                cells.append("        -           " if b is None else
                             f"{b['median_db']:+6.1f} (h1 {b['h1_db']!s:>5}) "
                             f"n{b['n']:3d}")  # fmt: skip
            hi = (by["iowa"].get(lo) or by["tinysol"].get(lo))["hi_hz"]
            print(f"  {lo:5d}-{hi:5d} Hz  Iowa {cells[0]}   TinySOL {cells[1]}")
        print("  the fundamental re the strongest harmonic, ours / Iowa's / TinySOL's:")
        print("   " + "  ".join(f"{n} {v}" for n, v in list(row["h1_re_strongest"].items())[:24]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "scan.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


# --- the lip's dials on the low notes (a pilot, the linear bore) ---------------------------------

PILOT_NOTES = ("C1", "F1", "A#1", "D2")
# the lip's dials, one at a time and one pair (the lip is as wide as the cup already: 33 mm)
VARIANTS = {
    "today": {},
    "mass 0.7": {"mu_hz": 0.7},
    "mass 0.5": {"mu_hz": 0.5},
    "mass 0.35": {"mu_hz": 0.35},
    "opening 1.5": {"h_max_m": 1.5},
    "opening 2": {"h_max_m": 2.0},
    "mass 0.5 opening 1.5": {"mu_hz": 0.5, "h_max_m": 1.5},
    "q 3": {"q": 0.75},
    "q 6": {"q": 1.5},
}
TENSIONS = (0.86, 0.9, 0.94, 0.97, 1.0, 1.03, 1.06, 1.1, 1.15)


def _mf(m: int) -> tuple[float, float, tuple[int, ...]]:
    """(the lips' resonance, Hz, the breath, Pa, the keys) today's player plays a note with
    at mf (the player's own chart, not ``tuba.CHART``)."""
    from tutti.brass import tuba_player as tpl

    with tuba.engine(), tpl.playing() as follow:
        over = follow.over(m, 0.5)
        own = float(follow.lip_follow(m, over)) * follow.row(m)["ratio"]
        keys = tuple(follow.row(m)["keys"])
        return own * hz(m), float(follow.breath_pa(m, 0.5)), keys


def _pilot_job(args):
    from dataclasses import replace

    from tutti.brass import tuba_horn as th
    from tutti.brass import tuba_player as tpl

    name, variant, x = args
    m = tuba.midi_of(name)
    f_lip, pa, keys = _mf(m)
    dial = VARIANTS[variant]
    th.LIP = replace(th.LIP, **{k: getattr(th.LIP, k) * v for k, v in dial.items()})
    # the mass floor scales with the mass law
    th.MU_FLOOR_KG_M2 = 3.0 * dial.get("mu_hz", 1.0)
    t, _horn, rad = tpl.played()  # the radiated sound power, as the scan's (T5's check)
    r = th.held(m, x * f_lip / hz(m), pa, t, seconds=2.0, keys=keys, radiation=rad)
    keep = ("speaks", "cents", "comb_c", "cyc_sd_db", "alt_db", "rad_db", "closed",
            "h1_under_db", "rad_h_db", "cup_h_db")  # fmt: skip
    return {"note": name, "variant": variant, "x": x, **{k: r.get(k) for k in keep}}


def step_pilot(workers: int) -> None:
    jobs = [(n, v, x) for n in PILOT_NOTES for v in VARIANTS for x in TENSIONS]
    print(f"{len(jobs)} held notes (linear bore, 2 s)", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_pilot_job, jobs, chunksize=2))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pilot.json").write_text(json.dumps(got, indent=1, default=float), encoding="utf-8",
                                    newline="\n")  # fmt: skip
    print("the fundamental under the strongest harmonic (dB) where the note holds within 15 c, "
          "steady; the tensions (x today's at mf) that do")  # fmt: skip
    for v in VARIANTS:
        cells = []
        for n in PILOT_NOTES:
            ok = [r for r in got if r["note"] == n and r["variant"] == v and r["speaks"]
                  and abs(r["cents"]) < 15 and (r["cyc_sd_db"] or 0) < 0.5]  # fmt: skip
            if not ok:
                cells.append(f"{n:>3s}   -           ")
                continue
            best = min(ok, key=lambda r: abs(r["x"] - 1.0))
            cells.append(f"{n:>3s} {best['h1_under_db']:5.1f} ({min(r['x'] for r in ok):.2f}-"
                         f"{max(r['x'] for r in ok):.2f})")  # fmt: skip
        print(f"  {v:22s} " + "  ".join(cells), flush=True)


# --- the lip's mass by the note (the linear bore, the radiated sound power) ---------------------

MASS_NOTES = tuple(range(tuba.midi_of("B0"), tuba.midi_of("E2") + 1))
MASS_XS = (1.0, 0.7, 0.5, 0.35, 0.25)
MASS_TENSIONS = tuple(round(0.88 + 0.02 * k, 2) for k in range(13))


def _mass_job(args):
    from tutti.brass import tuba_horn as th
    from tutti.brass import tuba_player as tpl

    m, mx, x = args
    f_lip, pa, keys = _mf(m)
    t, _horn, rad = tpl.played()
    r = th.held(m, x * f_lip / hz(m), pa, t, seconds=2.0, keys=keys, radiation=rad, mass_x=mx)
    keep = ("speaks", "cents", "comb_c", "cyc_sd_db", "rad_db", "h1_under_db", "rad_h_db")
    return {"midi": m, "mass_x": mx, "x": x, **{k: r.get(k) for k in keep}}


def holds(r: dict, tune_c: float = 15.0) -> bool:
    if not r.get("speaks") or r.get("cents") is None:
        return False
    return abs(r["cents"]) < tune_c and (r.get("cyc_sd_db") or 9.0) < 0.5


def step_mass(workers: int) -> None:
    jobs = [(m, mx, x) for m in MASS_NOTES for mx in MASS_XS for x in MASS_TENSIONS]
    print(f"{len(jobs)} held notes (linear bore, 2 s, mf)", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_mass_job, jobs, chunksize=2))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mass.json").write_text(json.dumps(got, indent=1, default=float), encoding="utf-8",
                                   newline="\n")  # fmt: skip
    show_mass(got)


def show_mass(got: list[dict]) -> None:
    scan = json.loads((OUT / "scan.json").read_text(encoding="utf-8"))["dyns"]["mf"]
    print(
        "the fundamental under the strongest (dB) at the tension nearest x 1 that holds "
        "(within 15 c, steady), and how many of the tensions hold; the tubists' at mf"
    )
    print("       " + "".join(f"{mx:>14}" for mx in MASS_XS) + "   Iowa TinySOL")
    for m in MASS_NOTES:
        cells = []
        for mx in MASS_XS:
            ok = [r for r in got if r["midi"] == m and r["mass_x"] == mx and holds(r)]
            if not ok:
                cells.append(f"{'-':>14s}")
                continue
            best = min(ok, key=lambda r: abs(r["x"] - 1.0))
            cells.append(f"{best['h1_under_db']:7.1f} ({len(ok):2d})")
        ref = scan["h1_re_strongest"].get(tuba.name_of(m), [None, None, None])
        print(
            f"  {tuba.name_of(m):4s} " + "".join(cells) + f"   {ref[1]!s:>5} {ref[2]!s:>5}",
            flush=True,
        )


# --- the pedal B flat 0 ---------------------------------------------------------------------

PEDAL = "A#0"
PEDAL_TENSIONS = (0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.45, 1.6)
PEDAL_BREATHS = (0.3, 0.5, 0.75, 1.0, 1.5, 2.0)  # x tuba_lab.breath_mf_pa at the note


def _pedal_job(args):
    from tutti.brass import tuba_horn as th
    from tutti.brass import tuba_player as tpl

    ratio, b, nl = args
    m = tuba.midi_of(PEDAL)
    pa = b * lab.breath_mf_pa(m)
    ctl = th.controls(m, ratio, pa, 2.5, tpl.tube(), keys=())
    t, horn, rad = tpl.played()
    out = th.simulate(t, ctl, nl=nl, radiation=rad, horn=horn)
    r = lab.measure(out, m, 1.25)
    if r.get("speaks"):
        cup = np.asarray(out["mouthpiece"])[int(1.25 * lab.FS_SIM) :]
        r.update(lab.pitch_check(cup, lab.FS_SIM, m))
        r["lw"] = round(float(r["rad_db"]), 1)
    keep = ("speaks", "cents", "comb_c", "yin_c", "agree", "cyc_sd_db", "alt_db", "rad_db",
            "h1_under_db", "rad_h_db")  # fmt: skip
    return {"ratio": ratio, "breath_x": b, "mouth_pa": round(pa, 1), "nl": nl,
            **{k: r.get(k) for k in keep}}  # fmt: skip


def step_pedal(workers: int, nl: float) -> None:
    jobs = [(x, b, nl) for x in PEDAL_TENSIONS for b in PEDAL_BREATHS]
    print(f"{len(jobs)} held pedals (nl {nl}, 2.5 s, open)", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_pedal_job, jobs, chunksize=1))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"pedal{'' if nl else '_linear'}.json").write_text(
        json.dumps(got, indent=1, default=float), encoding="utf-8", newline="\n"
    )
    print("the pedal B flat 0: cents (YIN / comb), steady, h1 under the strongest; rows the lips' "
          "tension x the note, columns the breath x mf's unit")  # fmt: skip
    print("        " + "".join(f"{b:>22.2f}" for b in PEDAL_BREATHS))
    for x in PEDAL_TENSIONS:
        cells = []
        for b in PEDAL_BREATHS:
            r = next(r for r in got if r["ratio"] == x and r["breath_x"] == b)
            if not r["speaks"]:
                cells.append(f"{'-':>22s}")
                continue
            st = "s" if (r["cyc_sd_db"] or 9) < 0.5 else "u"
            cells.append(f"{r['yin_c']!s:>7}/{r['comb_c']!s:>7} {st} {r['h1_under_db']!s:>4}")
        print(f"  {x:5.2f} " + "".join(cells), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("step", choices=("scan", "pilot", "mass", "show-mass", "pedal"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--nl", type=float, default=0.0)
    a = ap.parse_args()
    if a.step == "scan":
        step_scan()
    elif a.step == "pilot":
        step_pilot(a.workers)
    elif a.step == "mass":
        step_mass(a.workers)
    elif a.step == "show-mass":
        show_mass(json.loads((OUT / "mass.json").read_text(encoding="utf-8")))
    else:
        step_pedal(a.workers, a.nl)


if __name__ == "__main__":
    main()
