"""The low notes' loud tone (docs/brass/TRUMPET_PLAN.md "The low notes' source"; gaps 1 and 3
of its "Status": E3-F4 at f and ff are short of the recorded players' 2-16 kHz at the listening
point, and their fundamental is too strong at every dynamic).

    now      each low note held at pp .. ff through the player (nothing random but its breath's
             noise): the sound at the listening point and the cup's pressure, harmonic by
             harmonic (``trumpet_loud.tone_stats``), the lips' closed share, their opening and
             the flow; against Iowa's and the Philharmonia trumpeter's (``trumpet_loud.py
             refs``).
    lips     three of the notes held at mf and ff with trial lips (``TRIALS``: the trumpet's
             lip with one or two values moved), each at today's breath over a ladder of
             tensions; the steady cell nearest today's pitch is the trial's.

    level    chosen trial lips over a ladder of breaths x tensions: per breath the steady
             cell nearest today's pitch, and the tone read at today's level at the listening
             point (between the two breaths that bracket it): what a lip does to a low note
             of a given loudness, the question the dynamics' fit would ask of it.

    listen   for the ear: E3 G3 Bb3 D4 F4 held at mf and at ff with today's lip and with
             trial lips, each note at today's pitch and level (from ``level``'s cells, the
             tension refined), one file a lip and dynamic.

    phrases  for the ear, after the low register was fitted again on its own embouchure
             (trumpet_lab.embouchure_of): invented phrases in the low register and across
             the join to the lip's own (F4 to B flat 4), through the player, one take a fit
             (``--fit``), screened note by note (on pitch, steady).

``--fit``: the trumpet the steps play. ``wide`` (the default) is the trumpet as it is: the
low register on its wide, light lips and their fit. ``narrow`` is the one-width fit this
study was made on (config/brass/trumpet_narrow.json, one lip for every note): ``now``,
``lips``, ``level`` and ``listen`` measured against it (their stored results reproduce with
``--fit narrow``).

    uv run python scripts/brass/trumpet_low.py now show

-> reports/brass/trumpet/low/ (now.json, lips_<tag>.json).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import lips  # noqa: E402
from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trumpet" / "low"
# The one-width fit (every note on trumpet_lab.LIP), kept when the low register was fitted
# again on its own embouchure (2026-12-18).
NARROW = ROOT / "config" / "brass" / "trumpet_narrow.json"
FITS = ("wide", "narrow")
FIT_ENV = "TUTTI_TRUMPET_LOW_FIT"


def use_fit(fit: str) -> None:
    """The trumpet this process plays: ``wide`` as it is, ``narrow`` the one-width fit (its
    config, every note on ``trumpet_lab.LIP``). Set from ``$TUTTI_TRUMPET_LOW_FIT`` on import,
    so a pool's workers play the same."""
    if fit not in FITS:
        raise ValueError(f"fit {fit!r}: one of {FITS}")
    if fit == "narrow":
        lab._CONFIG.clear()
        lab._CONFIG.update(json.loads(NARROW.read_text(encoding="utf-8")))
        lab.embouchure_of = lambda _m: (lab.LIP.width_m, lab.LIP.mu_hz)
        lab.lip_for = lambda _m: lab.LIP


FIT = os.environ.get(FIT_ENV, "wide")
use_fit(FIT)
NOTES = (52, 55, 58, 62, 65, 70)  # E3 G3 Bb3 D4 F4, and Bb4 (the top's side of the join)
DYNS = ("pp", "mf", "f", "ff")
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
# ours' dynamic -> the recordings it is held against (who, their dynamic)
THEIRS = {
    "pp": (("iowa", "pp"), ("philharmonia", "pp")),
    "mf": (("iowa", "mf"),),
    "f": (("philharmonia", "f"),),
    "ff": (("iowa", "ff"), ("philharmonia", "ff")),
}
BANDS = ("b0_1", "b1_2", "b2_4", "b4_8", "b8_16")


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def save(tag: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(tag: str):
    return json.loads((OUT / f"{tag}.json").read_text(encoding="utf-8"))


def _script(name_: str):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name_, ROOT / "scripts" / "brass" / f"{name_}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name_] = mod
    spec.loader.exec_module(mod)
    return mod


# --- the measure ----------------------------------------------------------------------------


def stats(sim: dict, m: int, t0: float, t1: float, horn=None) -> dict | None:
    """A held stretch: the sound at the listening point and the cup's pressure by harmonic,
    the lips' closed share and opening, the flow, the level at the listening point."""
    from tutti.woodwind import study

    tl = _script("trumpet_loud")
    a, b = int(t0 * FS_SIM), int(t1 * FS_SIM)
    cup = np.asarray(sim["mouthpiece"][a:b], dtype=float)
    if not np.all(np.isfinite(cup)) or np.std(cup) < 50.0:
        return None
    f0 = ls.line_hz(cup, FS_SIM, 0.7 * hz(m), 1.4 * hz(m))
    if not (math.isfinite(f0) and 0.7 * hz(m) <= f0 <= 1.4 * hz(m)):
        return None
    y = sim["radiated"] if horn is None else lab.heard(horn, sim)
    y = np.asarray(y[a:b], dtype=float)
    h = np.asarray(sim["h"][a:b], dtype=float)
    u = np.asarray(sim["flow"][a:b], dtype=float)
    rad = tl.tone_stats(np.asarray(study.to48(y), dtype=float), 48000.0, f0)
    cp = tl.tone_stats(np.asarray(study.to48(cup), dtype=float), 48000.0, f0)
    if rad is None or cp is None:
        return None
    keep = ("h1_db", "body_db", "centroid_h", "noise_db", "harm_db", "alt_db", "cyc_sd_db", *BANDS)
    return {
        "cents": round(1200 * math.log2(f0 / hz(m)), 1),
        "rad_db": round(20 * math.log10(max(float(np.std(y)), 1e-12) / 20e-6), 2),
        "cup_db": round(20 * math.log10(float(np.std(cup)) / 20e-6), 2),
        "closed": round(float(np.mean(h <= 0)), 4),
        "a_max_mm": round(float(h.max() * 1e3), 3),
        "flow_max_lps": round(float(u.max() * 1e3), 3),
        "flow_mean_lps": round(float(u.mean() * 1e3), 3),
        "flow_min_lps": round(float(u.min() * 1e3), 3),
        "rad": {k: rad[k] for k in keep if k in rad},
        "cup": {k: cp[k] for k in ("h1_db", "centroid_h", "harm_db") if k in cp},
    }


# --- now ------------------------------------------------------------------------------------


def _now(args):
    m, dyn = args
    from tutti.brass import trumpet_player as tp

    ln = [tp.LineNote(m, 0.2, 1.6, False, lab.DYNAMICS[dyn])]
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), 2.1, replace(tp.EXACT, swell_db=0.0), 1, moves=moves)
    horn, net = lab.net_for()
    sim = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD)
    return m, dyn, stats(sim, m, 0.9, 1.7)


def step_now(workers: int) -> None:
    jobs = [(m, d) for m in NOTES for d in DYNS]
    res: dict = {}
    with ProcessPoolExecutor(workers) as ex:
        for m, dyn, st in ex.map(_now, jobs):
            res.setdefault(dyn, {})[str(m)] = st
            if st:
                print(f"   {name(m):4s} {dyn:2s} {st['cents']:+6.1f} c  {st['rad_db']:6.1f} dB  "
                      f"closed {st['closed']:.3f}  a_max {st['a_max_mm']:.2f} mm  h1 "
                      f"{st['rad']['h1_db']:+.1f} (cup {st['cup']['h1_db']:+.1f})",
                      flush=True)  # fmt: skip
    save("now" if FIT == "narrow" else f"now_{FIT}", res)


# --- lips -----------------------------------------------------------------------------------

LIP_NOTES = (52, 58, 65)
LIP_DYNS = ("mf", "ff")
LADDER_C = tuple(range(-300, 301, 60))  # the lips' resonance re today's, cents
# The trumpet's lip with one or two values moved (a pilot: which value moves the low notes'
# tone; none is a candidate before it is sourced or fitted).
TRIALS: dict[str, dict] = {
    "now": {},
    "w13": {"width_m": 13e-3},
    "w165": {"width_m": 16.5e-3},  # the cup's rim (provisional: a 7C's inner diameter)
    "m05": {"mu_hz": 0.5},  # x the lip's own
    "m07": {"mu_hz": 0.7},
    "m15": {"mu_hz": 1.5},
    "w165_m05": {"width_m": 16.5e-3, "mu_hz": 0.5},  # the horn's low register's lesson
    "t35": {"thick_m": 3.5e-3},  # the horn's channel
    "t10": {"thick_m": 1.0e-3},
    "rest+": {"h_offset_m": 2e-4},
    "rest-": {"h_offset_m": -2e-4},
    "q2": {"q": 2.0},
    "q8": {"q": 8.0},
    "qs1": {"q_swing": 1.0},
    "qs3": {"q_swing": 3.0},
    "so07": {"swing_open": 0.7},
    "so14": {"swing_open": 1.4},
    "sr085": {"swing_ratio": 0.85},  # x the lip's own
    "sr115": {"swing_ratio": 1.15},
    "eye03": {"smooth_m": 0.3e-3},
    "eye15": {"smooth_m": 1.5e-3},
    "lever0": {"lever": 0.0},
    "lever1": {"lever": 1.0},
    "qc1": {"contact_k": 0.0, "q_closed": 1.0},  # the tuba's contact
    "ck30": {"contact_k": 30.0},
    "len6": {"swing_len_m": 6e-3},
    "sweep0": {"swing_sweep_m": 0.0},
    "sweep8": {"swing_sweep_m": 8e-3},
}
SCALED = ("mu_hz", "swing_ratio")  # a trial's value is x the lip's own


def trial_lip(tag: str) -> lips.Lip:
    """A trial's lip. ``<trial>+k<K>`` is the trial with the mouthpiece throat's loss (below)."""
    tag = tag.split("+k")[0]
    kw = {k: (v * getattr(lab.LIP, k) if k in SCALED else v) for k, v in TRIALS[tag].items()}
    return replace(lab.LIP, **kw)


def trial_throat(tag: str) -> None:
    """Sets this process's engine for a trial: ``<trial>+k<K>`` plays with the mouthpiece
    throat's loss K x rho / 2 (U / S_throat)^2 (``trumpet_ends.throat_loss``: docs/brass/
    TRUMPET_PLAN.md "The two ends' physics"; K 0.15-0.3 a diffuser, 0.66 a jet that never
    recovers), any other trial without. Set on every job: a pool's worker keeps the last."""
    k = float(tag.split("+k")[1]) if "+k" in tag else None
    _script("trumpet_ends").throat_loss(k)


def today(m: int, vel: float) -> tuple[float, float]:
    """(the breath over 7 Pa/Hz x f, the opening's resonance over the note) the player holds
    the note at: the breath's map and the lips' path."""
    over = lab.breath_pa(m, vel) / (7.0 * hz(m))
    return over, tension.table()[m]["ratio"] * float(lab.lip_follow(m, over))


def _cell(args):
    tag, m, dyn, dc = args
    trial_throat(tag)
    over, ratio = today(m, lab.DYNAMICS[dyn])
    res = ls.held(trial_lip(tag), m, ratio * 2 ** (dc / 1200), over, seconds=1.3, nl=1.0,
                  rad=lab.RAD, keep=True, bands=False, geo=lab.GEO)  # fmt: skip
    try:
        st = stats(res.pop("out"), m, 0.55, 1.25) if res.get("speaks") else None
    except (ValueError, FloatingPointError):  # no line to measure: not a note
        st = None
    return tag, m, dyn, dc, st


def step_lips(workers: int, tags: list[str] | None, out_tag: str) -> None:
    tags = tags or list(TRIALS)
    path = OUT / f"lips_{out_tag}.json"
    res: dict = load(f"lips_{out_tag}") if path.exists() else {}
    with ProcessPoolExecutor(workers) as ex:
        for t in tags:
            if t in res:  # a trial is saved whole: a stopped run goes on from here
                continue
            jobs = [(t, m, d, dc) for m in LIP_NOTES for d in LIP_DYNS for dc in LADDER_C]
            row: dict = {}
            for _tag, m, dyn, dc, st in ex.map(_cell, jobs, chunksize=2):
                row.setdefault(dyn, {}).setdefault(str(m), {})[str(dc)] = st
            res[t] = row
            save(f"lips_{out_tag}", res)
            print(f"   {t}", flush=True)


def pick(cells: dict, cents: float) -> tuple[int, dict] | None:
    """The steady cell nearest ``cents`` (no period doubling, the cycles even)."""
    ok = [(int(dc), st) for dc, st in cells.items()
          if st and st["rad"]["alt_db"] < 0.5 and st["rad"]["cyc_sd_db"] < 0.5]  # fmt: skip
    return min(ok, key=lambda c: abs(c[1]["cents"] - cents)) if ok else None


def show_lips(out_tag: str) -> None:
    res = load(f"lips_{out_tag}")
    base = {}
    print(
        "== trial lips at today's breath: the steady cell nearest today's pitch; the tone re "
        "today's lip (dB)"
    )
    print(
        "   lip       note dyn   at    pitch  level  closed a_max  flow  |  h1    2-4k  4-8k "
        "8-16k | cup h3..h8 re h1"
    )
    for tag in res:
        for dyn in LIP_DYNS:
            for m in LIP_NOTES:
                cells = res[tag].get(dyn, {}).get(str(m), {})
                if tag == "now":
                    base[(dyn, m)] = cells.get("0")
                b = base.get((dyn, m))
                if not b:
                    continue
                got = pick(cells, b["cents"])
                if got is None:
                    print(f"   {tag:9s} {name(m):4s} {dyn:2s}   no steady cell")
                    continue
                dc, st = got
                cup, cup0 = np.array(st["cup"]["harm_db"][:8]), np.array(b["cup"]["harm_db"][:8])
                dcup = (cup - cup[0]) - (cup0 - cup0[0])
                r, r0 = st["rad"], b["rad"]
                dp, dl = st["cents"] - b["cents"], st["rad_db"] - b["rad_db"]
                print(f"   {tag:9s} {name(m):4s} {dyn:2s} {dc:+5d} {dp:+6.1f} {dl:+6.1f}  "
                      f"{st['closed']:.3f} {st['a_max_mm']:5.2f} "
                      f"{st['flow_max_lps']:5.2f}  | {r['h1_db'] - r0['h1_db']:+5.1f} "
                      + " ".join(f"{r.get(k, np.nan) - r0.get(k, np.nan):+5.1f}" for k in BANDS[2:])
                      + " | " + " ".join(f"{v:+4.0f}" for v in dcup[2:]), flush=True)  # fmt: skip


# --- level ----------------------------------------------------------------------------------

BREATHS_X = (0.32, 0.4, 0.5, 0.63, 0.8, 1.0, 1.25)  # x today's breath
LEVEL_LADDER_C = (-180, -120, -60, 0, 60)
TONE = ("h1_db", "b1_2", "b2_4", "b4_8", "b8_16")


def _level_cell(args):
    tag, m, dyn, bx, dc = args
    trial_throat(tag)
    over, ratio = today(m, lab.DYNAMICS[dyn])
    res = ls.held(trial_lip(tag), m, ratio * 2 ** (dc / 1200), over * bx, seconds=1.3, nl=1.0,
                  rad=lab.RAD, keep=True, bands=False, geo=lab.GEO)  # fmt: skip
    try:
        st = stats(res.pop("out"), m, 0.55, 1.25) if res.get("speaks") else None
    except (ValueError, FloatingPointError):
        st = None
    return m, dyn, bx, dc, st


def step_level(
    workers: int, tags: list[str] | None, out_tag: str, breaths=None, notes=None
) -> None:
    tags = tags or ["now"]
    breaths = breaths or BREATHS_X
    notes = notes or LIP_NOTES
    path = OUT / f"level_{out_tag}.json"
    res: dict = load(f"level_{out_tag}") if path.exists() else {}
    with ProcessPoolExecutor(workers) as ex:
        for t in tags:
            if t in res:
                continue
            jobs = [(t, m, d, bx, dc) for m in notes for d in LIP_DYNS for bx in breaths
                    for dc in LEVEL_LADDER_C]  # fmt: skip
            row: dict = {}
            for m, dyn, bx, dc, st in ex.map(_level_cell, jobs, chunksize=2):
                row.setdefault(dyn, {}).setdefault(str(m), {}).setdefault(str(bx), {})[str(dc)] = st
            res[t] = row
            save(f"level_{out_tag}", res)
            print(f"   {t}", flush=True)


def at_level(cells: dict, cents: float, level_db: float) -> dict | None:
    """The trial's tone at ``level_db``: per breath the steady cell nearest ``cents``, then
    each measure read between the two breaths whose levels bracket it."""
    pts = []
    for bx, by_dc in cells.items():
        got = pick(by_dc, cents)
        if got and abs(got[1]["cents"] - cents) <= 15.0:
            pts.append((got[1]["rad_db"], float(bx), got[0], got[1]))
    pts.sort(key=lambda r: r[0])
    for (la, ba, _da, a), (lb, bb, _db, b) in zip(pts, pts[1:], strict=False):
        if la <= level_db <= lb and lb > la:
            w = (level_db - la) / (lb - la)

            def mix(fa, fb, w=w):
                return (1 - w) * fa + w * fb

            cup_a, cup_b = np.array(a["cup"]["harm_db"][:8]), np.array(b["cup"]["harm_db"][:8])
            return {
                "breath_x": ba * (bb / ba) ** w,
                "dc": mix(_da, _db),
                "cents": mix(a["cents"], b["cents"]),
                "closed": mix(a["closed"], b["closed"]),
                "a_max_mm": mix(a["a_max_mm"], b["a_max_mm"]),
                "flow_max_lps": mix(a["flow_max_lps"], b["flow_max_lps"]),
                **{k: mix(a["rad"].get(k, np.nan), b["rad"].get(k, np.nan)) for k in TONE},
                "cup": mix(cup_a - cup_a[0], cup_b - cup_b[0]),
            }
    return None


def show_level(out_tag: str) -> None:
    res, rf = load(f"level_{out_tag}"), refs()
    base = res["now"]
    print(
        "== trial lips at today's level and pitch (the listening point): the tone re today's "
        "lip (dB), and today's lip less the players'"
    )
    print(
        "   lip       note dyn  breath  a_max  flow |  h1    1-2k  2-4k  4-8k 8-16k | "
        "cup h2..h8 re h1, re today's"
    )
    for dyn in LIP_DYNS:
        for m in sorted(int(k) for k in base[dyn]):
            b0 = base[dyn][str(m)]["1.0"].get("0")
            if not b0:
                continue
            ref = at_level(base[dyn][str(m)], b0["cents"], b0["rad_db"])
            for who, their in THEIRS[dyn]:
                rows = their_rows(rf, who, their, m)
                if rows:
                    d = " ".join(f"{b0['rad'].get(k, np.nan) - _mean(rows, k):+5.1f}" for k in TONE)
                    print(f"   today - {who[:4]} {their:2s} {name(m):4s} {dyn:2s}"
                          f"                 | {d}")  # fmt: skip
            for tag in res:
                got = at_level(res[tag][dyn][str(m)], b0["cents"], b0["rad_db"])
                if got is None or ref is None:
                    print(f"   {tag:9s} {name(m):4s} {dyn:2s}  not at today's level in tune")
                    continue
                d = " ".join(f"{got[k] - ref[k]:+5.1f}" for k in TONE)
                dc = " ".join(f"{v:+4.0f}" for v in (got["cup"] - ref["cup"])[1:])
                print(f"   {tag:9s} {name(m):4s} {dyn:2s}  x{got['breath_x']:.2f}  "
                      f"{got['a_max_mm']:5.2f} {got['flow_max_lps']:5.2f} | {d} | {dc}",
                      flush=True)  # fmt: skip


# --- listen ---------------------------------------------------------------------------------

LISTEN_NOTES = (52, 55, 58, 62, 65)
LISTEN_NAMES = {"now": "today", "m05": "light", "w165_m05": "wide_light"}


def _listen(args):
    """One note of the listening set: the trial at today's pitch and level (the tension
    refined on three cells around ``level``'s), its sound at the listening point."""
    tag, m, dyn, bx, dc, cents = args
    trial_throat(tag)
    over, ratio = today(m, lab.DYNAMICS[dyn])
    lip = trial_lip(tag)

    def run(d, seconds=1.0):
        """The cell, with its pitch as the line near the note (``lip_soft.measure`` reads the
        cup's strongest line: the second harmonic on a wide, light lip's loud E3)."""
        r = ls.held(lip, m, ratio * 2 ** (d / 1200), over * bx, seconds=seconds, nl=1.0,
                    rad=lab.RAD, keep=True, bands=False, geo=lab.GEO)  # fmt: skip
        if r.get("speaks"):
            cup = r["out"]["mouthpiece"][int(0.5 * seconds * FS_SIM) :]
            f0 = ls.line_hz(cup, FS_SIM, 0.7 * hz(m), 1.4 * hz(m))
            r["cents"] = round(1200 * math.log2(f0 / hz(m)), 1)
        return r

    if tag != "now":
        pts = [(d, run(d)) for d in (dc - 40, dc, dc + 40)]
        pts = [(d, r["cents"]) for d, r in pts if r.get("speaks")]
        if len(pts) >= 2:
            slope, at0 = np.polyfit([d for d, _ in pts], [c for _, c in pts], 1)
            if slope > 0.02:
                dc = float(np.clip((cents - at0) / slope, dc - 60, dc + 60))
    res = run(dc, seconds=1.4)
    y = np.asarray(res["out"]["radiated"], dtype=float)
    n = int(0.03 * FS_SIM)
    y[-n:] *= np.linspace(1.0, 0.0, n)
    row = {"breath_x": bx, "tension_c": dc, "cents": res.get("cents"),
           "rad_db": res.get("rad_db"), "closed": res.get("closed")}  # fmt: skip
    return tag, m, dyn, y, row


def step_listen(workers: int, tags: list[str] | None, out_tag: str) -> None:
    from tutti.core import common
    from tutti.woodwind import study

    res = load(f"level_{out_tag}")
    tags = tags or list(LISTEN_NAMES)
    common.plate_response()
    jobs = []
    for tag in tags:
        for dyn in LIP_DYNS:
            for m in LISTEN_NOTES:
                b0 = res["now"][dyn][str(m)]["1.0"]["0"]
                got = {"breath_x": 1.0, "dc": 0.0} if tag == "now" else at_level(
                    res[tag][dyn][str(m)], b0["cents"], b0["rad_db"])  # fmt: skip
                if got is None:
                    raise SystemExit(f"{tag} {name(m)} {dyn}: not at today's level in tune")
                jobs.append((tag, m, dyn, got["breath_x"], got["dc"], b0["cents"]))
    out: dict = {}
    rows: dict = {}
    with ProcessPoolExecutor(workers) as ex:
        for tag, m, dyn, y, row in ex.map(_listen, jobs):
            out.setdefault((tag, dyn), []).append(y)
            rows.setdefault(tag, {}).setdefault(dyn, {})[str(m)] = row
            print(f"   {tag:9s} {dyn} {name(m):4s} breath x{row['breath_x']:.2f}  tension "
                  f"{row['tension_c']:+.0f} c  {row['cents']:+.1f} c  {row['rad_db']:.1f} dB",
                  flush=True)  # fmt: skip
    gap = np.zeros(int(0.25 * FS_SIM))
    for (tag, dyn), notes in out.items():
        y = np.concatenate([np.concatenate([n, gap]) for n in notes])
        label = LISTEN_NAMES.get(tag, tag.replace("+", "_").replace(".", ""))
        common.finish("low/listen", f"held_{dyn}_{label}", study.to48(y), root=OUT.parent)
    save("listen", rows)


# --- phrases --------------------------------------------------------------------------------


def _run(notes, start: float, dur: float, gap: float, vel: float, slur: bool, art: str = ""):
    from tutti.brass import trumpet_player as tp

    out, t = [], start
    for k, m in enumerate(notes):
        out.append(tp.LineNote(m, t, dur, slur and k > 0, vel, 0.0, art))
        t += dur + gap
    return out


def phrases() -> dict:
    """Invented phrases (concert MIDI) that isolate the low register and the join: (line,
    habits). Design."""
    from tutti.brass import trumpet_player as tp

    d = lab.DYNAMICS
    up = (53, 58, 62, 65, 70, 74)  # F3 B flat 3 D4 F4 B flat 4 D5
    arp = _run(up, 0.3, 0.32, 0.0, d["mf"], True)
    arp += _run(up[::-1], 2.6, 0.26, 0.06, d["mf"], False)
    call = [tp.LineNote(m, t, du, False, d["ff"], 0.0, a) for m, t, du, a in (
        (58, 0.3, 0.28, "acc"), (58, 0.6, 0.13, ""), (58, 0.75, 0.13, ""), (65, 0.9, 0.55, ""),
        (62, 1.5, 0.28, ""), (65, 1.8, 0.28, ""), (70, 2.1, 0.55, ""),
        (65, 2.7, 0.28, ""), (62, 3.0, 0.28, ""), (58, 3.3, 1.1, ""))]  # fmt: skip
    melody = _run((52, 55, 57, 60, 59, 62, 60, 57, 55), 0.3, 0.42, 0.0, d["p"], True)
    melody[-1].dur_s = 1.2
    scale = _run(range(65, 73), 0.3, 0.24, 0.0, d["mp"], True)
    scale += _run(range(72, 64, -1), 2.4, 0.2, 0.04, d["mp"], False)
    shape = ((0.0, 0.0), (0.5, 24.0), (1.0, 0.0))  # pp up 24 dB (about GC's ff) and back
    swell = [tp.LineNote(58, 0.3, 4.0, False, d["pp"], 0.0, "", shape),
             tp.LineNote(53, 4.8, 4.0, False, d["pp"], 0.0, "", shape)]  # fmt: skip
    return {
        "arpeggio_mf": (arp, tp.Habits()),
        "call_ff": (call, tp.Habits()),
        "melody_p": (melody, tp.LYRICAL),
        "join_scale_mp": (scale, tp.Habits()),
        "swell_pp_ff": (swell, tp.Habits()),
    }


def _phrase(name_: str):
    from tutti.brass import trumpet_player as tp

    line, hab = phrases()[name_]
    seconds = tp.seconds_of(line, 0.6)
    moves: list = []
    ctl = tp.controls(line, tension.chart(), seconds, hab, 1, moves=moves)
    horn, net = lab.net_for()
    sim = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD)
    y = np.asarray(sim["radiated"], dtype=float)
    played = tp.timed(line, hab, 1)
    health = tension.note_health(y, FS_SIM, [(n.onset_s, n.midi, n.dur_s) for n in played])
    rows = [{"midi": n.midi, "on_pitch": round(h["on_pitch"], 2), "steady": bool(h["steady"]),
             "level": round(h["level"], 1)}
            for n, h in zip(played, health, strict=True)]  # fmt: skip
    return name_, y, rows


def step_phrases(workers: int) -> None:
    from tutti.core import common
    from tutti.woodwind import study

    common.plate_response()
    try:
        res = load("phrases")
    except FileNotFoundError:
        res = {}
    with ProcessPoolExecutor(workers) as ex:
        for name_, y, rows in ex.map(_phrase, list(phrases())):
            common.finish("low/join/listen", f"{name_}_{FIT}", study.to48(y), root=OUT.parent)
            res.setdefault(name_, {})[FIT] = rows
            off = [name(r["midi"]) for r in rows if r["on_pitch"] < tension.ON_PITCH]
            uns = [name(r["midi"]) for r in rows if not r["steady"]]
            print(f"   {name_:14s} {FIT:6s} {len(rows)} notes: off pitch {off}, "
                  f"unsteady {uns}", flush=True)  # fmt: skip
    save("phrases", res)


# --- show -----------------------------------------------------------------------------------


def refs() -> dict:
    p = ROOT / "reports" / "brass" / "trumpet" / "loud" / "refs.json"
    return json.loads(p.read_text(encoding="utf-8"))


def their_rows(rf: dict, who: str, dyn: str, m: int, span: int = 1) -> list[dict]:
    out = []
    for k in range(m - span, m + span + 1):
        out += rf[who].get(dyn, {}).get(str(k), [])
    return out


def _mean(rows: list[dict], key: str) -> float:
    v = [r[key] for r in rows if key in r]
    return float(np.mean(v)) if v else float("nan")


def _harm(rows: list[dict], n: int) -> np.ndarray:
    out = np.full((len(rows), n), np.nan)
    for i, r in enumerate(rows):
        hd = r["harm_db"][:n]
        out[i, : len(hd)] = hd
    return np.nanmean(out, axis=0) if rows else np.full(n, np.nan)


def show(tag: str = "now", n_h: int = 12) -> None:
    res, rf = load(tag), refs()
    print(f"== {tag}: ours less the players' (dB re the whole note; the listening point)")
    print("   note dyn  against          h1     " + "  ".join(f"{b[1:]:>6s}" for b in BANDS[1:])
          + "   | harmonics 1.." + str(n_h))  # fmt: skip
    for dyn in DYNS:
        for m in NOTES:
            st = res.get(dyn, {}).get(str(m))
            if not st:
                continue
            for who, their in THEIRS[dyn]:
                rows = their_rows(rf, who, their, m)
                if not rows:
                    continue
                d1 = st["rad"]["h1_db"] - _mean(rows, "h1_db")
                db = [st["rad"].get(b, float("nan")) - _mean(rows, b) for b in BANDS[1:]]
                ours = np.array(st["rad"]["harm_db"][:n_h])
                dh = ours - _harm(rows, n_h)[: ours.size]
                print(f"   {name(m):4s} {dyn:2s}  {who[:4]} {their:2s} ({len(rows)})  {d1:+6.1f}   "
                      + "  ".join(f"{v:+6.1f}" for v in db) + "   | "
                      + " ".join(f"{v:+4.0f}" for v in dh), flush=True)  # fmt: skip
    print("== the cup's pressure, ours (dB re the whole; harmonics 1..10), and the lips")
    for dyn in DYNS:
        for m in NOTES:
            st = res.get(dyn, {}).get(str(m))
            if st:
                cup = " ".join(f"{v:+5.1f}" for v in st["cup"]["harm_db"][:10])
                print(f"   {name(m):4s} {dyn:2s}  {cup}   closed {st['closed']:.3f}  a_max "
                      f"{st['a_max_mm']:.2f} mm  flow {st['flow_min_lps']:+.2f}.."
                      f"{st['flow_max_lps']:.2f} l/s  {st['rad_db']:.1f} dB")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "steps",
        nargs="+",
        choices=("now", "show", "lips", "show-lips", "level", "show-level", "listen", "phrases"),
    )
    ap.add_argument("--fit", default="wide", choices=FITS, help="the trumpet to play")
    ap.add_argument("--notes", nargs="*", type=int, default=None)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tag", default="now")
    ap.add_argument("--trials", nargs="*", default=None)
    ap.add_argument("--breaths", nargs="*", type=float, default=None, help="x today's breath")
    args = ap.parse_args()
    global FIT
    FIT = os.environ[FIT_ENV] = args.fit  # the pools' workers read it on import
    use_fit(FIT)
    for step in args.steps:
        print(f"== {step}", flush=True)
        if step == "now":
            step_now(args.workers)
        elif step == "show":
            show(args.tag)
        elif step == "lips":
            step_lips(args.workers, args.trials, args.tag)
        elif step == "show-lips":
            show_lips(args.tag)
        elif step == "level":
            step_level(args.workers, args.trials, args.tag, args.breaths, args.notes)
        elif step == "phrases":
            step_phrases(args.workers)
        elif step == "listen":
            step_listen(args.workers, args.trials, args.tag)
        elif step == "show-level":
            show_level(args.tag)


if __name__ == "__main__":
    main()
