# ruff: noqa: E501  (the tables' prints and sources)
"""The clarinet's lip x breath map (step 3 of docs/woodwind/CLARINET_LIP_HANDOFF.md, 2026-12-16).

Per note and played velocity (the velocity the breath law reads, after the evening and the soft
end: under 0 the settle table's share of pp's breath), a tongued held note played with the lip's
static pressure on the reed (``air.Controls.lip_pa``, Pa over today's embouchure: + firmer): the
note tongued at today's embouchure, then the lip eased to the cell's from ``LIP_HOLD_S`` after the
beat over ``LIP_EASE_S`` (a firm lip held from the start slows the tongued start: Bb5 at +2 kPa
takes ~0.5 s to speak, at +2.25 kPa ~1 s; map_const_bb5.json, the lip held from the start). Read: the pitch held (cents re equal temperament, A4 = 440), the level (dB,
radiated rms, absolute), and whether the note holds (no death, no other regime), over seeds.

The lip's static pressure is Gazengel et al. 2025's F / A_r (Acta Acustica 9, 5: A_r ~ 3 cm^2,
so 1 kPa ~ 0.3 N of lip force over today's; at today's stiffness 1e7 Pa/m, 1 kPa closes the
reed's rest opening 0.1 mm). clarinet_lip_reach.py's "lay" variant is the same reed.

``map`` writes reports/woodwind/clarinet/lip/map.json; ``show`` prints per note and velocity the
lip that puts it in tune and the margin to where it stops holding.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace

import numpy as np

from tutti.core.common import REPO
from tutti.woodwind import air
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = air.FS_SIM
OUT = REPO / "reports" / "woodwind" / "clarinet" / "lip"

NOTES = tuple(range(50, 83))  # concert D3 .. A#5 (written E3 .. C6): the clarinet's chart
VELS = (-0.2, -0.12, -0.06, 0.0, 0.06, 0.12, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0)
LIPS_PA = tuple(float(x) for x in np.arange(-2000.0, 3001.0, 250.0))
SEEDS = (1, 2)
ONSET_S, DUR_S = 0.2, 1.6
# The lip's move after the tongued start: the soft end's settle times (``cp.Habits.settle_hold_s``,
# ``settle_s``; design)
LIP_HOLD_S, LIP_EASE_S = cp.PLAIN.settle_hold_s, cp.PLAIN.settle_s
JUDGE_FROM_S = 0.8  # s: the held note's window, to its key's release - 0.05 s
DEATH_DB = 10.0  # design, as clarinet_soft_probe.py: a dip this deep is heard as a break
FLIP_C = 50.0  # design, as clarinet_soft_probe.py
# The played velocity as given: no evening, no soft end's stretch (a velocity under 0 is still
# settled by the settle table, ``cp.settled``)
AS_PLAYED = replace(cp.UNEVEN, even=0.0, soft_db=0.0)


def _geo():
    if not hasattr(_geo, "g"):
        _geo.g = cl.tune(verbose=False)
    return _geo.g


def _hz(x: np.ndarray, f0: float) -> tuple[float, float]:
    """(the low-passed pitch, the frame's strongest spectral peak) in Hz."""
    f = air.pitch_hz(x, FS, f0)
    spec = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size), 8 * x.size))
    fr = np.fft.rfftfreq(8 * x.size, 1 / FS)
    band = fr > 0.4 * f0
    return f, float(fr[band][np.argmax(spec[band])])


def judge_take(out: dict, midi: int, a: int, b: int) -> dict:
    """A held note's pitch, level and holding over samples a .. b of a take's outputs."""
    x = np.asarray(out["mouthpiece"], float)
    r = np.asarray(out["radiated"], float)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    w = int(0.1 * FS)
    hz, peak = zip(*(_hz(x[i : i + w], f0) for i in range(a, b - w + 1, w)), strict=True)
    hz, peak = np.array(hz), np.array(peak)
    c = 1200 * np.log2(hz / f0)
    k = int(0.02 * FS)
    seg = r[a:b]  # the held note only: its start is today's
    fr_db = 10 * np.log10(np.mean(seg[: seg.size // k * k].reshape(-1, k) ** 2, axis=1) + 1e-30)
    level = float(10 * np.log10(np.mean(r[a:b] ** 2) + 1e-30))
    med = float(np.nanmedian(c)) if np.any(np.isfinite(c)) else float("nan")
    pk = 1200 * np.log2(peak / hz)
    flip = bool(
        not np.all(np.isfinite(c))
        or np.any(np.abs(c - med) > FLIP_C)
        or np.any(np.abs(pk) > FLIP_C)
    )
    return {
        "cents": round(med, 2),
        "spread_c": round(float(np.nanmax(c) - np.nanmin(c)), 2)
        if np.any(np.isfinite(c))
        else None,
        "level_db": round(level, 2),
        "min_frame_db": round(float(fr_db.min() - np.median(fr_db)), 2),
        "dead": bool(fr_db.min() - np.median(fr_db) < -DEATH_DB),
        "flip": flip,
    }


def column(job: tuple) -> list[dict]:
    """One note, velocity and seed over every lip."""
    midi, vel, seed = job
    perf = cp.controls([cp.Note(midi, ONSET_S, DUR_S, vel=vel)], AS_PLAYED, seed=seed)
    geo = _geo()
    a, b = int(JUDGE_FROM_S * FS), int((perf.keys[0][1] - 0.05) * FS)
    n = perf.ctl.mouth_pa.size
    t = np.arange(n) / FS
    ease = 0.5 - 0.5 * np.cos(np.pi * np.clip((t - ONSET_S - LIP_HOLD_S) / LIP_EASE_S, 0.0, 1.0))
    rows = []
    for lip in LIPS_PA:
        ctl = replace(perf.ctl, lip_pa=None if lip == 0.0 else lip * ease)
        res = judge_take(cl.simulate(geo, ctl), midi, a, b)
        res.update(midi=midi, vel=vel, seed=seed, lip_pa=lip,
                   breath_pa=round(float(np.median(perf.ctl.mouth_pa[a:b])), 1))  # fmt: skip
        rows.append(res)
    return rows


# --- the soft end with the lip (folding clarinet_soft_probe.py's settle in) -------------------------
#
# A take: a tongued pp note (played velocity 0), its breath eased to ``share`` of pp's and its lip
# to ``lip`` over the settle's times (``cp.PLAIN.settle_hold_s`` after the beat, over
# ``settle_s``), judged on the held note as the map's. The notes flat at pp (the lip firms them):
# the others' soft end stays the settle table's.
SOFT_NOTES = (50, 51, 52, 68, 69, 70, 71, 74, 75, 76, 79, 80, 81, 82)
SOFT_SHARES = tuple(round(1.0 - 0.02 * k, 2) for k in range(16))
SOFT_LIPS_PA = tuple(float(x) for x in np.arange(0.0, 2501.0, 250.0))


def soft_column(job: tuple) -> list[dict]:
    midi, share, seed = job
    perf = cp.controls([cp.Note(midi, ONSET_S, DUR_S, vel=0.0)], AS_PLAYED, seed=seed)
    geo = _geo()
    a, b = int(JUDGE_FROM_S * FS), int((perf.keys[0][1] - 0.05) * FS)
    n = perf.ctl.mouth_pa.size
    t = np.arange(n) / FS
    ease = 0.5 - 0.5 * np.cos(np.pi * np.clip((t - ONSET_S - LIP_HOLD_S) / LIP_EASE_S, 0.0, 1.0))
    mouth = perf.ctl.mouth_pa * (1.0 - (1.0 - share) * ease)
    rows = []
    for lip in SOFT_LIPS_PA:
        ctl = replace(perf.ctl, mouth_pa=mouth, lip_pa=None if lip == 0.0 else lip * ease)
        res = judge_take(cl.simulate(geo, ctl), midi, a, b)
        res.update(midi=midi, share=share, seed=seed, lip_pa=lip)
        rows.append(res)
    return rows


def run_soft(workers: int) -> None:
    from concurrent.futures import ProcessPoolExecutor

    _geo()
    path = OUT / "soft.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    done = {(r["midi"], r["share"], r["seed"]) for r in rows}
    jobs = [(m, s, sd) for m in SOFT_NOTES for s in SOFT_SHARES for sd in SEEDS]
    jobs = [j for j in jobs if j not in done]
    print(f"{len(jobs)} columns of {len(SOFT_LIPS_PA)} lips", flush=True)
    with ProcessPoolExecutor(workers) as pool:
        for k, col in enumerate(pool.map(soft_column, jobs, chunksize=1)):
            rows += col
            if (k + 1) % 24 == 0 or k + 1 == len(jobs):
                path.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
                print(f"  {k + 1} / {len(jobs)}", flush=True)


def run_map(workers: int, notes: tuple[int, ...]) -> None:
    from concurrent.futures import ProcessPoolExecutor

    _geo()
    jobs = [(m, v, s) for m in notes for v in VELS for s in SEEDS]
    path = OUT / "map.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    done = {(r["midi"], r["vel"], r["seed"]) for r in rows}
    jobs = [j for j in jobs if j not in done]
    print(f"{len(jobs)} columns of {len(LIPS_PA)} lips", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:
        for k, col in enumerate(pool.map(column, jobs, chunksize=1)):
            rows += col
            if (k + 1) % 24 == 0 or k + 1 == len(jobs):
                path.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
                print(f"  {k + 1} / {len(jobs)}", flush=True)


def load() -> dict[tuple[int, float], dict]:
    """Per (note, velocity): lips (ascending), cents (seeds' median), level (median), holds (all
    seeds), breath."""
    rows = json.loads((OUT / "map.json").read_text(encoding="utf-8"))
    by: dict[tuple[int, float], dict[float, list[dict]]] = {}
    for r in rows:
        by.setdefault((r["midi"], r["vel"]), {}).setdefault(r["lip_pa"], []).append(r)
    out = {}
    for key, cells in by.items():
        lips = sorted(cells)
        out[key] = {
            "lips": np.array(lips),
            "cents": np.array([np.nanmedian([r["cents"] for r in cells[lp]]) for lp in lips]),
            "level": np.array([np.median([r["level_db"] for r in cells[lp]]) for lp in lips]),
            "holds": np.array(
                [all(not r["dead"] and not r["flip"] for r in cells[lp]) for lp in lips]
            ),
            "breath": cells[lips[0]][0]["breath_pa"],
        }
    return out


def in_tune(cell: dict, target_c: float = 0.0) -> tuple[float | None, float, float]:
    """(the lip that puts the cell at ``target_c`` inside the run of holding lips around today's
    embouchure (None: out of reach, then the nearest holding lip's), its pitch, the margin in Pa
    to the nearest lip that does not hold)."""
    lips, c, ok = cell["lips"], cell["cents"], cell["holds"]
    i0 = int(np.argmin(np.abs(lips)))
    if not ok[i0]:
        return None, float("nan"), 0.0
    lo = i0
    while lo > 0 and ok[lo - 1]:
        lo -= 1
    hi = i0
    while hi < lips.size - 1 and ok[hi + 1]:
        hi += 1
    ls, cs = lips[lo : hi + 1], c[lo : hi + 1]
    best = None
    for j in range(ls.size - 1):  # pitch rises with the lip: the crossing of the target
        if (cs[j] - target_c) * (cs[j + 1] - target_c) <= 0 and cs[j] != cs[j + 1]:
            best = ls[j] + (target_c - cs[j]) * (ls[j + 1] - ls[j]) / (cs[j + 1] - cs[j])
            break
    edge_lo = ls[0] - (
        250.0 if lo > 0 else 0.0
    )  # the first lip that does not hold (or the grid's end)
    edge_hi = ls[-1] + (250.0 if hi < lips.size - 1 else 0.0)
    if best is None:
        j = int(np.argmin(np.abs(cs - target_c)))
        return None, float(cs[j]), float(min(ls[j] - edge_lo, edge_hi - ls[j]))
    return float(best), target_c, float(min(best - edge_lo, edge_hi - best))


# The practised lip kept this far inside the lips that hold (design: ~0.05 mm of the reed's opening,
# ~0.15 N of lip force at Gazengel's A_r; a margin for the player's own wander and a slur's arrival)
MARGIN_PA = 500.0
# The lip moves the level too (a firmer lip at a soft breath is louder, 2-4 dB in the clarion at pp):
# the practised lip stops where the level has moved this far from the embouchure's (design: a guard;
# the walk steps only while the pitch improves, and the evening levels the notes after)
LEVEL_MAX_DB = 12.0
# A lip under which the held note falls more than this under the embouchure's level does not hold
# (design: a pinched regime the death and flip tests miss; A4, written B4, at v 1.0 fell 12 dB at
# +0.5 kPa, and the practised lip had sat on that edge at f)
LEVEL_DROP_DB = 6.0


def walk(lips, c, lv, lo: int, hi: int, i0: int) -> float:
    """From the embouchure (``i0``) toward the equal-tempered pitch through the lips that hold
    (``lo`` .. ``hi``), one map lip at a time while each brings the pitch nearer and the level
    stays within ``LEVEL_MAX_DB`` of the embouchure's: the crossing of the pitch where it is
    passed (linear), else the last lip that helped."""
    if c[i0] == 0.0:
        return 0.0
    d = 1 if c[i0] < 0 else -1  # flat: firmer; sharp: looser
    # the first crossing that way (near the embouchure the first lips can move the pitch a few
    # cents the wrong way as the level rises off the threshold: A4 and E3 at pp, -7 -> -8 c)
    j = i0
    while lo <= j + d <= hi and abs(lv[j + d] - lv[i0]) <= LEVEL_MAX_DB:
        k = j + d
        if c[j] * c[k] <= 0:
            return float(lips[j] + (0.0 - c[j]) * (lips[k] - lips[j]) / (c[k] - c[j]))
        j = k
    j = i0  # none: as far as each lip brings the pitch nearer
    while lo <= j + d <= hi:
        k = j + d
        if abs(lv[k] - lv[i0]) > LEVEL_MAX_DB:
            break
        if c[j] * c[k] <= 0:  # passed: the crossing
            return float(lips[j] + (0.0 - c[j]) * (lips[k] - lips[j]) / (c[k] - c[j]))
        if abs(c[k]) >= abs(c[j]):
            break
        j = k
    return float(lips[j])


def practised(cell: dict) -> dict:
    """The cell's practised lip: in tune where the holding lips reach it, kept ``MARGIN_PA``
    inside them (else the nearest such lip); its pitch and level from the map (linear between the
    map's lips)."""
    lips, c, lv, ok = cell["lips"], cell["cents"], cell["level"], cell["holds"]
    i0 = int(np.argmin(np.abs(lips)))
    today = {"cents": float(c[i0]), "level_db": float(lv[i0])}
    ok = ok & (lv >= lv[i0] - LEVEL_DROP_DB)  # a lip that pinches the note is no lip to hold
    if not ok[i0]:
        return {"lip_pa": 0.0, "reached": False, **{f"{k}_today": v for k, v in today.items()},
                "cents": today["cents"], "level_db": today["level_db"], "margin_pa": 0.0}  # fmt: skip
    lo = i0
    while lo > 0 and ok[lo - 1]:
        lo -= 1
    hi = i0
    while hi < lips.size - 1 and ok[hi + 1]:
        hi += 1
    edge_lo = lips[lo] - (250.0 if lo > 0 else 0.0)
    edge_hi = lips[hi] + (250.0 if hi < lips.size - 1 else 0.0)
    want = walk(lips, c, lv, lo, hi, i0)
    lip = float(np.clip(want, min(edge_lo + MARGIN_PA, 0.0), max(edge_hi - MARGIN_PA, 0.0)))
    return {
        "lip_pa": round(lip, 1),
        "reached": bool(abs(float(np.interp(lip, lips, c))) < 2.0),
        "cents_today": today["cents"],
        "level_db_today": today["level_db"],
        "cents": round(float(np.interp(lip, lips, c)), 1),
        "level_db": round(float(np.interp(lip, lips, lv)), 2),
        "margin_pa": round(float(min(lip - edge_lo, edge_hi - lip)), 1),
    }


# A row whose lip moves more than this between neighbouring velocities is left at the embouchure
# (design: a crescendo would slam the lip; D3 and D#3, the bore's length, need 2.5 kPa for half
# their 25 c)
JUMP_MAX_PA = 1000.0
SOFT_MARGIN_PA = 250.0  # design: one map lip each way holds (the soft end's window is narrow)
SOFT_CLIFF_DB = 4.0  # design: a 2 % step of breath falling more than this is the window's cliff


def soft_rows() -> dict[int, dict]:
    """Per soft note, its settle with the lip: per breath share (descending from pp's) the lip in
    tune among the lips that hold ``SOFT_MARGIN_PA`` either way (the crossing nearest the share
    before's lip), its level re the same at pp's breath; to the floor, the lowest share before
    the line first fails or its level stops falling."""
    path = OUT / "soft.json"
    if not path.exists():
        return {}
    rows = json.loads(path.read_text(encoding="utf-8"))
    by: dict[tuple[int, float], dict[float, list[dict]]] = {}
    for r in rows:
        by.setdefault((r["midi"], r["share"]), {}).setdefault(r["lip_pa"], []).append(r)
    out = {}
    for midi in SOFT_NOTES:
        line, prev = [], None
        for share in SOFT_SHARES:
            cells = by.get((midi, share))
            if cells is None:
                break
            lips = np.array(sorted(cells))
            c = np.array([np.nanmedian([r["cents"] for r in cells[lp]]) for lp in lips])
            lv = np.array([np.median([r["level_db"] for r in cells[lp]]) for lp in lips])
            ok = np.array([all(not r["dead"] and not r["flip"] for r in cells[lp]) for lp in lips])
            safe = ok & np.r_[ok[1:], True] & np.r_[True, ok[:-1]]
            found = []
            for j in range(lips.size - 1):
                if safe[j] and safe[j + 1] and c[j] * c[j + 1] <= 0 and c[j] != c[j + 1]:
                    x = lips[j] + (0.0 - c[j]) * (lips[j + 1] - lips[j]) / (c[j + 1] - c[j])
                    found.append((x, float(np.interp(x, lips, lv))))
            if not found:
                break
            lip, level = min(found, key=lambda f: abs(f[0] - (prev if prev is not None else f[0])))
            if line and (level >= line[-1][2] or line[-1][2] - level > SOFT_CLIFF_DB):
                break
            line.append((share, lip, level))
            prev = lip
        if len(line) >= 2:
            ref = line[0][2]
            out[midi] = {
                "level_db": [round(lv - ref, 2) for _, _, lv in line][::-1],
                "share": [s for s, _, _ in line][::-1],
                "lip_pa": [round(lp, 1) for _, lp, _ in line][::-1],
            }
    return out


def table() -> None:
    """config/woodwind/clarinet_lip.json: per note and played velocity, the practised lip."""
    from tutti.woodwind import loudness

    m = load()
    soft = soft_rows()
    notes, report = {}, {}
    for midi in NOTES:
        if any((midi, v) not in m for v in VELS):
            continue
        rows = [practised(m[(midi, v)]) for v in VELS]
        notes[str(midi)] = [r["lip_pa"] for r in rows]
        if np.max(np.abs(np.diff(notes[str(midi)]))) > JUMP_MAX_PA:  # out of the lip's reach
            notes[str(midi)] = [0.0] * len(VELS)
            print(f"{cl.name_of(midi)}: the lip jumps between dynamics: left at the embouchure")
        if midi in soft:  # at pp and under: the soft end's line (its pp lip; under, by level)
            notes[str(midi)] = [soft[midi]["lip_pa"][-1] if v <= 0 else x
                                for v, x in zip(VELS, notes[str(midi)], strict=True)]  # fmt: skip
        report[str(midi)] = {k: [r[k] for r in rows] for k in rows[0]}
    d = {
        "source": "measured on the clarinet (scripts/woodwind/clarinet_lip_map.py map + table): per "
        "note and played velocity a tongued held note at the embouchure, its lip eased after the "
        f"start to each of {len(LIPS_PA)} lips ({LIPS_PA[0]:.0f}..{LIPS_PA[-1]:.0f} Pa), seeds "
        f"{list(SEEDS)}; the lip interpolated to the held note's equal-tempered pitch, kept "
        f"{MARGIN_PA:.0f} Pa (design) inside the lips that hold. The lip: its static pressure on "
        "the reed over the embouchure's (Gazengel et al. 2025's F / A_r).",
        "lower_vent": cl.lower_vent_tag(),
        "vels": list(VELS),
        "lip_pa": notes,
        "settle": {str(m): r for m, r in soft_rows().items()},
        "settle_source": "measured on the clarinet (clarinet_lip_map.py soft): per note flat at pp, "
        "a pp start, its breath eased to a share of pp's and its lip to each of "
        f"{len(SOFT_LIPS_PA)} lips over the settle's times, seeds {list(SEEDS)}; per share the lip "
        f"in tune among lips holding {SOFT_MARGIN_PA:.0f} Pa either way (design), its level re "
        "pp's breath in tune; to the floor, where the line fails or stops falling. The lipped "
        "player's settle for these notes (``clarinet_player.settle_share``, ``lip_of``).",
        "map": report,
    }
    path = loudness.CONFIG / "clarinet_lip.json"
    path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {path} ({len(notes)} notes)")
    print("note  " + "".join(f"{v:>15}" for v in VELS))
    for midi in sorted(report, key=int):
        r = report[midi]
        cells = [
            f"{lp / 1e3:+5.2f} {ct:+4.0f}>{c:+3.0f}{'' if ok else '*'}"
            for lp, ct, c, ok in zip(
                r["lip_pa"], r["cents_today"], r["cents"], r["reached"], strict=True
            )
        ]
        print(f"{cl.name_of(int(midi)):5} " + "".join(f"{c:>15}" for c in cells))
    print("kPa  cents today > with the lip  (* not reached)")
    dl = [
        (int(mm), v, r["level_db"][i] - r["level_db_today"][i])
        for mm, r in report.items() for i, v in enumerate(VELS)
    ]  # fmt: skip
    big = sorted(dl, key=lambda x: -abs(x[2]))[:15]
    print(
        "largest level changes (dB):",
        ", ".join(f"{cl.name_of(a)}@{v}: {d:+.1f}" for a, v, d in big),
    )


def show() -> None:
    m = load()
    print(
        "per note: velocity -> the lip in tune (kPa; * out of reach: the nearest, its cents), [margin kPa], today's cents"
    )
    print("note   " + "".join(f"{v:>16}" for v in VELS))
    for midi in NOTES:
        cells = []
        for v in VELS:
            cell = m.get((midi, v))
            if cell is None:
                cells.append(f"{'':>16}")
                continue
            lip, c, margin = in_tune(cell)
            today = float(cell["cents"][int(np.argmin(np.abs(cell["lips"])))])
            if lip is None:
                cells.append(f"{'*':>3}{c:+4.0f}c[{margin / 1e3:3.1f}]{today:+4.0f}")
            else:
                cells.append(f"{lip / 1e3:+5.2f}[{margin / 1e3:3.1f}]{today:+5.0f}c ")
        print(f"{cl.name_of(midi):5}" + "".join(f"{c:>16}" for c in cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("map")
    r.add_argument("--workers", type=int, default=12)
    r.add_argument("--notes", type=int, nargs="*", default=list(NOTES))
    sub.add_parser("show")
    sub.add_parser("table")
    so = sub.add_parser("soft")
    so.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.cmd == "soft":
        run_soft(a.workers)
    elif a.cmd == "map":
        run_map(a.workers, tuple(a.notes))
    elif a.cmd == "table":
        table()
    else:
        show()
