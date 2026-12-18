"""Every note of the chart on a lip, with the breath set by the players' sound power
(docs/fable/TUBA_TOP_FABLE.md, section 4).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_table.py grid --lip fable    # ~18 min
    .venv/Scripts/python.exe scripts/brass/fable_tuba_table.py pick --lip fable
    .venv/Scripts/python.exe scripts/brass/fable_tuba_table.py check --lip fable   # nl 1, ~8 min

``grid``: every note of ``tuba.CHART`` x 11 tensions (the opening's resonance over the note,
1.0-1.25 of T3's grid) x ``BREATHS`` (x ``tuba_lab.breath_mf_pa``, used only as a unit of
pressure), 2 s a note, the linear bore, the lip's slide (``fable_tuba_lip.slide_of``). The first
pass (17 tensions, 9 breaths from x 0.14, the constant 3 kg/m^2 lip on T3's slide) is kept as
``table_fable_pass1.json`` / ``picks_fable_pass1.json``. ``pick``: per note and tension the breath
that plays the players' pp, mf and ff sound power (``fable_tuba_lip.lp_db``; the level
interpolated over the log of the breath) and the pitch there; the tension is the one steady at
the breaths around all three and closest to pitch at mf (its neighbours steady too where one is:
``horn_notes.pick``'s rule with the dynamics by level). ``check``: each note played at its three
breaths with the bore's steepening on: pitch, steadiness, level, tone.

-> reports/brass/tuba2/fable/table_<lip>.json, picks_<lip>.json, check_<lip>.json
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
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_lip as fl  # noqa: E402
import tuba_notes as tn  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402

OUT = fl.FABLE
BREATHS = (0.07, 0.1, 0.14, 0.2, 0.28, 0.4, 0.56, 0.8, 1.13, 1.6, 2.26)
RYS = tuple(r for r in tn.RYS if 1.0 <= r <= 1.25)  # the tensions a note of the first pass held at
DYNS = ("pp", "mf", "ff")
KEEP = ("speaks", "cents", "comb_c", "closed", "a_max_mm", "rad_db", "cup_db", "cyc_sd_db",
        "alt_db", "per_sd_c", "bands_db", "rad_h_db", "h1_under_db", "mouth_pa")  # fmt: skip


def _cell(args):
    lip_name, m, ry = args
    tube, _horn, rad = tn.played(fl.slide_of(lip_name))
    rows = []
    for b in BREATHS:
        r = lab.held(m, ry, b * lab.breath_mf_pa(m), seconds=2.0, geo=tube,
                     lip=fl.lip_of(lip_name, m, ry), radiation=rad)  # fmt: skip
        rows.append({k: r.get(k) for k in KEEP if k in r})
    return m, ry, rows


def grid(lip_name: str, workers: int) -> None:
    tn.played(fl.slide_of(lip_name))
    jobs = [(lip_name, m, ry) for m in tuba.NOTES for ry in RYS]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_cell, jobs, chunksize=2))
    out = {tuba.name_of(m): [{"ratio": ry, "rows": r} for mm, ry, r in rows if mm == m]
           for m in tuba.NOTES}  # fmt: skip
    save(f"table_{lip_name}.json", {"lip": lip_name, "slide_m": fl.slide_of(lip_name),
                                    "breaths": BREATHS, "notes": out})  # fmt: skip


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / name}", flush=True)


def holds(x: dict) -> bool:
    return bool(x.get("speaks")) and bool(ls.steady(x)) and abs(x["cents"]) < 60.0


def at_level(rows: list, target_db: float, breaths=BREATHS) -> dict | None:
    """Where a tension's rows cross a level: the breath (x the unit), the pitch there, and
    whether the two rows around it hold. None: the level is outside what the rows reach."""
    pts = [(math.log(b), r) for b, r in zip(breaths, rows, strict=True) if r.get("speaks")]
    for (xa, ra), (xb, rb) in zip(pts, pts[1:], strict=False):
        la, lb = ra["rad_db"], rb["rad_db"]
        if la <= target_db <= lb and lb > la:
            t = (target_db - la) / (lb - la)
            return {
                "breath": round(math.exp(xa + t * (xb - xa)), 4),
                "cents": round(ra["cents"] + t * (rb["cents"] - ra["cents"]), 1),
                "holds": holds(ra) and holds(rb),
            }
    return None


def pick(lip_name: str) -> dict:
    tab = json.loads((OUT / f"table_{lip_name}.json").read_text(encoding="utf-8"))
    d, breaths = tab["notes"], tab["breaths"]
    out = {}
    for name, cells in d.items():
        m = tuba.midi_of(name)
        cand = []
        for c in cells:
            at = {dyn: at_level(c["rows"], fl.lp_db(m, dyn), breaths) for dyn in DYNS}
            cand.append((c["ratio"], at))
        ok = [all(a is not None and a["holds"] for a in at.values()) for _ry, at in cand]
        soft = [at["mf"] is not None and at["mf"]["holds"] and at["pp"] is not None
                and at["pp"]["holds"] for _ry, at in cand]  # fmt: skip
        use, grade = (ok, "pp-ff") if any(ok) else (soft, "pp-mf")
        best = None
        for k, (ry, at) in enumerate(cand):
            if not use[k]:
                continue
            secure = 0 < k < len(cand) - 1 and use[k - 1] and use[k + 1]
            cost = abs(at["mf"]["cents"]) + 0.5 * abs(at["pp"]["cents"]) + (0 if secure else 30)
            cost += 0.25 * abs(at["ff"]["cents"]) if at["ff"] else 0.0
            if best is None or cost < best[0]:
                best = (cost, ry, at, secure)
        if best is None:
            out[name] = {"ratio": None, "midi": m}
            print(f"  {name:4s}: no tension holds pp and mf")
            continue
        _c, ry, at, secure = best
        out[name] = {"midi": m, "ratio": ry, "secure": secure, "range": grade, "at": at}
        print(f"  {name:4s} tension {ry:5.3f} {'secure' if secure else '      '} {grade}: " +
              "  ".join(f"{dyn} x{at[dyn]['breath']:.3f} {at[dyn]['cents']:+5.1f} c"
                        if at[dyn] else f"{dyn} out of reach" for dyn in DYNS))  # fmt: skip
    c = np.array([v["at"]["mf"]["cents"] for v in out.values() if v.get("ratio")])
    summary = {
        "held": int(c.size),
        "of": len(out),
        "mf_cents_mean": round(float(c.mean()), 1),
        "mf_cents_sd": round(float(c.std()), 1),
        "mf_within_10": int(np.sum(np.abs(c) <= 10)),
        "pp_to_ff": sum(1 for v in out.values() if v.get("range") == "pp-ff"),
    }
    print(summary)
    res = {"lip": lip_name, "slide_m": tab.get("slide_m"), "summary": summary, "notes": out}
    save(f"picks_{lip_name}.json", res)
    return out


def _check(args):
    lip_name, name, ry, dyn, b, nl = args
    tube, _horn, rad = tn.played(fl.slide_of(lip_name))
    m = tuba.midi_of(name)
    r = lab.held(m, ry, b * lab.breath_mf_pa(m), seconds=2.5, geo=tube,
                 lip=fl.lip_of(lip_name, m, ry), radiation=rad, nl=nl)  # fmt: skip
    row = {k: r.get(k) for k in KEEP if k in r}
    row["steady"] = bool(ls.steady(r)) if r.get("speaks") else False
    return name, dyn, row


def check(lip_name: str, workers: int, nl: float) -> None:
    p = json.loads((OUT / f"picks_{lip_name}.json").read_text(encoding="utf-8"))["notes"]
    tn.played(fl.slide_of(lip_name))
    jobs = [(lip_name, n, v["ratio"], dyn, v["at"][dyn]["breath"], nl)
            for n, v in p.items() if v.get("ratio") for dyn in DYNS if v["at"][dyn]]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_check, jobs))
    out: dict = {}
    for name, dyn, row in rows:
        out.setdefault(name, {})[dyn] = row
    summ = {}
    for dyn in DYNS:
        rs = [(n, v[dyn]) for n, v in out.items() if dyn in v]
        sp = [(n, r) for n, r in rs if r.get("speaks")]
        c = np.array([r["cents"] for _n, r in sp])
        miss = np.array([r["rad_db"] - fl.lp_db(tuba.midi_of(n), dyn) for n, r in sp])
        summ[dyn] = {
            "played": len(rs), "speak": len(sp),
            "steady": sum(1 for _n, r in sp if r["steady"]),
            "cents_mean": round(float(c.mean()), 1),
            "cents_rms": round(float(np.sqrt(np.mean(c**2))), 1),
            "within_10": int(np.sum(np.abs(c) <= 10)),
            "worst_c": round(float(c[np.argmax(np.abs(c))]), 1),
            "level_miss_db_rms": round(float(np.sqrt(np.mean(miss**2))), 2),
            "unsteady": [n for n, r in sp if not r["steady"]],
            "over_10c": [f"{n} {r['cents']:+.0f}" for n, r in sp if abs(r["cents"]) > 10],
        }  # fmt: skip
        print(dyn, summ[dyn])
    save(f"check_{lip_name}.json", {"lip": lip_name, "nl": nl, "summary": summ, "notes": out})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("grid", "pick", "check"))
    ap.add_argument("--lip", default="fable", choices=fl.NAMES)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--nl", type=float, default=1.0)
    a = ap.parse_args()
    if a.cmd == "grid":
        grid(a.lip, a.workers)
    elif a.cmd == "pick":
        pick(a.lip)
    else:
        check(a.lip, a.workers, a.nl)


if __name__ == "__main__":
    main()
