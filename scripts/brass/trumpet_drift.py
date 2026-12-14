"""A player's drift: what real trumpeters' gestures spread by, and ours with the drift on
(docs/brass/TRUMPET_PLAN.md "A player's drift"; the user, 2026-12-13: the pieces are "very exact
and clinical", add "all the imperfections in parameters that would exist in a real player's
performance").

    refs     real trumpeters' spreads, note to note: URMP's 22 trumpet parts (each part's rows
             from scripts/brass/trumpet_performance_measure.py: the attack's rise, the release,
             the scoop, the pitch, the swell, a slur's dip, the level re the pitch's mean, a
             detached note's share of its spacing, the vibrato), per part the robust spread,
             its note-to-note part (successive differences) and the lag-1 correlation; the
             medians over the parts. And the three pieces played against their scores
             (reports/brass/trumpet_pieces/: the onsets' noise, the level's contour).
    listen   the real phrases (scripts/brass/trumpet_classics.py) exact and with the drift, for
             the ear: every excerpt exact and at drift 1 with the phrasing; three of them also
             at half and at 1.5, with the gestures' drift alone and with the phrasing alone.
    ours     the same spreads measured on those takes: exact against drift.
    table    the tables.

    uv run python scripts/brass/trumpet_drift.py refs listen ours

-> reports/brass/trumpet/drift/ (refs.json, listen.json, ours.json, listen/<excerpt>_<variant>.wav
and _plate.wav, -20 LUFS).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PERF = ROOT / "reports" / "brass" / "trumpet" / "performance"
PIECES = ROOT / "reports" / "brass" / "trumpet_pieces"
OUT = ROOT / "reports" / "brass" / "trumpet" / "drift"
LYRICAL = ("07_", "09_", "20_", "42_", "18_", "43_")  # trumpet_performance_measure.py's
# variant: (the player's drift, the phrasing)
VARIANTS = {
    "exact": (0.0, 0.0),
    "drift": (1.0, 1.0),
    "half": (0.5, 0.5),
    "more": (1.5, 1.5),
    "gestures": (1.0, 0.0),
    "phrasing": (0.0, 1.0),
}
ALL = ("exact", "drift")
SPLIT = ("ave_maria_opening", "danse_napolitaine", "la_rejouissance")
MIN_NOTES = 12
SHOWN = ("exact", "half", "drift", "more")


def _classics():
    spec = importlib.util.spec_from_file_location(
        "trumpet_classics", ROOT / "scripts" / "brass" / "trumpet_classics.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["trumpet_classics"] = mod
    spec.loader.exec_module(mod)
    return mod


def save(tag: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(tag: str):
    return json.loads((OUT / f"{tag}.json").read_text(encoding="utf-8"))


# --- the spreads ----------------------------------------------------------------------------


def _rsd(v) -> float:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return float(1.4826 * np.median(np.abs(v - np.median(v)))) if v.size >= 6 else float("nan")


def _stats(v) -> dict | None:
    """A quantity over a part's notes in order: its robust spread, the note-to-note part (the
    successive differences' spread over root 2: what is left when slow trends are taken out)
    and the lag-1 correlation."""
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    if ok.sum() < MIN_NOTES:
        return None
    pairs = ok[:-1] & ok[1:]
    lag = float("nan")
    if pairs.sum() >= MIN_NOTES:
        lag = float(np.corrcoef(v[:-1][pairs], v[1:][pairs])[0, 1])
    d = np.diff(v)
    return {"n": int(ok.sum()), "sd": _rsd(v[ok]), "note": _rsd(d) / math.sqrt(2), "lag1": lag}


def spreads(rows: list[dict]) -> dict:
    """The gestures' spreads over one part's notes (``articulation.as_rows``)."""

    def col(key: str) -> np.ndarray:
        return np.array(
            [float("nan") if r.get(key) is None else float(r[key]) for r in rows], float
        )

    on, dur, midi, lv = col("onset_s"), col("dur_s"), col("midi"), col("level_db")
    rel = lv - np.array([np.nanmean(lv[midi == m]) for m in midi])
    sp = np.append(np.diff(on), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        share = np.where((sp > 0.12) & (dur / sp < 1.0) & (dur / sp > 0.3), dur / sp, np.nan)
        kinds = np.array([r.get("kind") for r in rows])
        tongued = np.isin(kinds, ["detached", "tongued", "start", "repeat"])
        vib = np.array([bool(r.get("vibrato")) for r in rows])
        q = {
            "the attack's rise, % (log)": np.where(
                tongued, 100 * np.log(np.maximum(col("rise_ms"), 1e-3)), np.nan
            ),
            "the release, % (log)": 100 * np.log(np.maximum(col("release_ms"), 1e-3)),
            "the scoop, c": np.where(tongued, col("scoop_cents"), np.nan),
            "the pitch, c": col("cents"),
            "the swell, dB": col("swell_db"),
            "a slur's dip, dB": col("slur_dip_db"),
            "the level re its pitch, dB": rel,
            "the sounding share, points": 100 * share,
            "the vibrato's rate, Hz": np.where(vib, col("vib_hz"), np.nan),
            "the vibrato's depth, c": np.where(vib, col("vib_cents"), np.nan),
        }
    return {k: s for k, v in q.items() if (s := _stats(v)) is not None}


def pooled(parts: list[dict]) -> dict:
    """The medians over the parts of each quantity's spread, note-to-note part and lag-1."""
    out = {}
    for key in dict.fromkeys(k for p in parts for k in p):
        have = [p[key] for p in parts if key in p]

        def med(name: str, have=have) -> float:
            v = [h[name] for h in have if np.isfinite(h[name])]
            return float(np.median(v)) if v else float("nan")

        out[key] = {"parts": len(have), "sd": med("sd"), "note": med("note"), "lag1": med("lag1")}
    return out


def step_refs() -> None:
    groups: dict[str, list[dict]] = {"lyrical": [], "articulated": []}
    names: dict[str, list[str]] = {"lyrical": [], "articulated": []}
    for f in sorted(PERF.glob("*_tpt_*.json")):
        rows = json.loads(f.read_text(encoding="utf-8").replace("NaN", "null"))
        g = "lyrical" if f.name[6:9] in LYRICAL else "articulated"
        groups[g].append(spreads(rows))
        names[g].append(f.stem)
    pieces = {}
    for name in ("air", "arioso", "jesu"):
        d = json.loads((PIECES / f"{name}.json").read_text(encoding="utf-8"))["analysis"]["urmp"]
        pieces[name] = {
            k: d[k]
            for k in (
                "note_timing_robust_pct",
                "note_timing_lag1",
                "level_note_rms_db",
                "level_contour_rms_db",
                "tempo_arch_pct",
                "tempo_wander_pct",
                "final_ritard_pct",
                "level_arch_db",
                "breath_taken_s_median",
                "breath_gap_s_median",
                "phrase_s_median",
            )  # fmt: skip
        }
    save("refs", {
        "source": "URMP (Li et al. 2018) trumpet parts through tutti.performance.articulation "
                  "(reports/brass/trumpet/performance/) and, for three pieces, against their "
                  "scores (reports/brass/trumpet_pieces/, analysis.urmp)",
        "parts": names,
        "spreads": {g: pooled(p) for g, p in groups.items()},
        "pieces": pieces,
    })  # fmt: skip
    show_refs()


def show_refs() -> None:
    res = load("refs")
    for g, tab in res["spreads"].items():
        print(f"== URMP's trumpeters, {g} ({len(res['parts'][g])} parts): each quantity's spread"
              " over a part (robust sd), its note-to-note part, the lag-1 correlation")  # fmt: skip
        for key, s in tab.items():
            print(f"   {key:30s} {s['sd']:6.1f}  note to note {s['note']:6.1f}  lag-1"
                  f" {s['lag1']:+.2f}  [{s['parts']} parts]")  # fmt: skip
    print("== against the score (the Air, the Arioso, Jesu)")
    for key in next(iter(res["pieces"].values())):
        vals = "  ".join(f"{res['pieces'][p][key]:7.2f}" for p in res["pieces"])
        print(f"   {key:28s} {vals}")


# --- the listening set ----------------------------------------------------------------------


def step_listen(workers: int, seed: int, only: list[str]) -> None:
    from tutti.core import common

    tc = _classics()
    common.plate_response()
    jobs = []
    for name in tc.EXCERPTS:
        for var in VARIANTS:
            if var in ALL or name in SPLIT:
                if not only or name in only or var in only:
                    drift, feel = VARIANTS[var]
                    jobs.append((name, seed, drift, feel, "drift/listen", f"{name}_{var}"))
    res = load("listen") if (OUT / "listen.json").exists() else {}
    with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
        for (name, _s, drift, feel, _f, take), (_t, rows) in zip(
            jobs, pool.map(tc._render, jobs, chunksize=1), strict=True
        ):
            res[take] = {"excerpt": name, "drift": drift, "feel": feel, "notes": rows}
            print(f"  {take}: {len(rows)} notes", flush=True)
    save("listen", res)
    show_listen()


def show_listen() -> None:
    res = load("listen")
    print("== the takes: notes off pitch / unsteady (the measure reads short notes as unsteady:"
          " compare with the exact take), the take's length")  # fmt: skip
    for take, d in res.items():
        rows = d["notes"]
        off = sum(r["on_pitch"] is not None and r["on_pitch"] < 0.5 for r in rows)
        rough = sum(r["steady"] is False for r in rows)
        end = rows[-1]["onset_s"] + rows[-1]["dur_s"]
        print(f"   {take:34s} drift {d['drift']:.1f} feel {d['feel']:.1f}  {len(rows):3d} notes"
              f"  off {off:2d}  unsteady {rough:2d}  {end:5.1f} s"
              f"  breaths {sum(bool(r.get('breath_after')) for r in rows)}")  # fmt: skip


# --- ours, measured as theirs ---------------------------------------------------------------


def _measure(take: str) -> tuple[str, list[dict]]:
    import soundfile as sf

    from tutti.performance import articulation as art

    rows = load("listen")[take]["notes"]
    x, fs = sf.read(OUT / "listen" / f"{take}.wav")
    notes = [art.NoteIn(r["onset_s"], r["midi"], r["dur_s"]) for r in rows]
    return take, art.as_rows(art.measure(x, fs, notes))


def step_ours(workers: int) -> None:
    takes = list(load("listen"))
    with ProcessPoolExecutor(min(workers, len(takes))) as pool:
        got = dict(pool.map(_measure, takes))
    res = {}
    for var in VARIANTS:
        parts = [spreads(rows) for take, rows in got.items() if take.endswith(f"_{var}")]
        res[var] = {"takes": len(parts), "spreads": pooled(parts)}
    save("ours", res)
    show_ours()


def show_ours() -> None:
    res, refs = load("ours"), load("refs")["spreads"]
    keys = list(refs["lyrical"])
    print("== each quantity's note-to-note spread (medians over parts / takes): URMP's lyrical"
          " and articulated parts, ours exact, at half, at 1, at 1.5")  # fmt: skip
    for key in keys:
        cells = [refs[g].get(key, {}).get("note") for g in ("lyrical", "articulated")]
        cells += [res[v]["spreads"].get(key, {}).get("note") for v in SHOWN]
        print(f"   {key:30s} " + "  ".join("     ." if c is None or c != c else f"{c:6.1f}"
                                            for c in cells))  # fmt: skip
    print("== the same, the whole spread (robust sd)")
    for key in keys:
        cells = [refs[g].get(key, {}).get("sd") for g in ("lyrical", "articulated")]
        cells += [res[v]["spreads"].get(key, {}).get("sd") for v in SHOWN]
        print(f"   {key:30s} " + "  ".join("     ." if c is None or c != c else f"{c:6.1f}"
                                            for c in cells))  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("steps", nargs="+", choices=("refs", "listen", "ours", "table"))
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only", nargs="*", default=[], help="excerpts or variants to render")
    a = ap.parse_args()
    for step in a.steps:
        if step == "refs":
            step_refs()
        elif step == "listen":
            step_listen(a.workers, a.seed, a.only)
        elif step == "ours":
            step_ours(a.workers)
        else:
            show_refs()
            show_listen()
            show_ours()


if __name__ == "__main__":
    main()
