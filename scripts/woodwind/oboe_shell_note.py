# ruff: noqa: E501  (the tables' prints)
"""One note on the oboe's deep reed, designed for its tone and dynamics (the user's test,
2026-12-13: "pick a super easy note, and design a reed and a tube just around getting that note
to match the tone and dynamics of the reference oboe. If you can't do this, then this is
basically falsified").

The measure is the held note's harmonics (each harmonic's power re their sum, to 8 kHz) against
the Iowa oboist's and the Philharmonia oboist's pp, mf and ff; the two players' distance from
each other is the floor, today's oboe's distance the mark to beat. The free things: the lips'
force and place, the breath, the pad's place and damping, the blade (its thickness, modulus, tip
opening, scrape), the tube. Nothing here changes a default.

    uv run python scripts/woodwind/oboe_shell_note.py refs --note D4
    uv run python scripts/woodwind/oboe_shell_note.py grid --note D4 --out g1
    uv run python scripts/woodwind/oboe_shell_note.py table --note D4 --out g1
    uv run python scripts/woodwind/oboe_shell_note.py listen --note D4 --out g1
    uv run python scripts/woodwind/oboe_shell_note.py render --note D4 --sub listen3 --out D4_deep_c_four_levels.wav
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oboe_reed_shell as ors  # noqa: E402
import oboe_shell_play as osp  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402

OUT = osp.OUT / "note"
DYNS = ("pp", "mf", "ff")
TOP_HZ = 8000.0
FLOOR_DB = -45.0  # a harmonic under this (re the harmonics' sum) counts as this
CENTS_OK = 60.0  # a single note's tube is trimmed afterwards: the tone is judged within this
DUR_S = 1.0
# the level's steps between the dynamics a pick must have (the Iowa oboist's D4: pp -> mf 9.4 dB,
# mf -> ff 3.6 dB; his pp -> ff 13-18 dB over the range)
STEP_PP_MF = (6.0, 12.0)
STEP_MF_FF = (2.0, 7.0)
_BLADE0, _KEY0, _SCRAPES0 = osp.the_blade, osp.blade_key, dict(ors.SCRAPES)
_GEO0 = osp.geo_of


def geo_of(tube: str | None = None):
    """``oboe_shell_play.geo_of``, and "<tube>x<s>": that tube with every length along the bore
    (the profile's stations, the holes' places) x s: the same oboe built that much longer, its
    resonances all lower by the same interval (the single note's tuning; design: optimized)."""
    if tube and "x" in tube:
        import dataclasses

        base, s = tube.rsplit("x", 1)
        geo = _GEO0(base or None)
        return dataclasses.replace(geo, profile_x_m=tuple(float(s) * x for x in geo.profile_x_m),
                                   hole_x_m=tuple(float(s) * x for x in geo.hole_x_m))  # fmt: skip
    return _GEO0(tube)


osp.geo_of = geo_of


def hz_of(note: str) -> float:
    return 440.0 * 2 ** ((ob.midi_of(note) - 69) / 12)


def f0_of(x: np.ndarray, fs: float, hz: float, span_c: float = 100.0) -> float:
    """The fundamental within ``span_c`` of ``hz``: the comb with the most power over 8 harmonics."""
    n = 1 << int(math.ceil(math.log2(x.size * 4)))
    p = np.abs(np.fft.rfft(np.hanning(x.size) * x, n)) ** 2
    best, arg = -1.0, hz
    for f in hz * 2 ** (np.linspace(-span_c, span_c, 401) / 1200):
        k = np.round(f * np.arange(1, 9) * n / fs).astype(int)
        v = float(p[k[k < p.size]].sum())
        if v > best:
            best, arg = v, f
    return arg


def harmonics(x: np.ndarray, fs: float, hz: float) -> dict:
    """Each harmonic's power to TOP_HZ (dB re their sum), the fundamental's cents from ``hz``, and
    the share of the power not within 12 % of f0 of a harmonic (noise, anything inharmonic)."""
    x = np.asarray(x, float)
    f0 = f0_of(x, fs, hz)
    p = np.abs(np.fft.rfft(np.hanning(x.size) * x)) ** 2
    f = np.fft.rfftfreq(x.size, 1 / fs)
    nh = int(TOP_HZ / hz)
    h = np.array(
        [float(p[(f > (k - 0.12) * f0) & (f < (k + 0.12) * f0)].sum()) for k in range(1, nh + 1)]
    )
    tot = float(p[(f > 0.5 * f0) & (f < (nh + 0.5) * f0)].sum())
    return {"f0": f0, "cents": 1200 * math.log2(f0 / hz),
            "h_db": [round(float(v), 2) for v in 10 * np.log10(h / h.sum() + 1e-30)],
            "between_db": 10 * math.log10(max(tot - h.sum(), 1e-30) / tot)}  # fmt: skip


def distance(a_db: list[float], b_db: list[float]) -> float:
    """The rms dB difference over the harmonics either has above the floor."""
    n = min(len(a_db), len(b_db))
    a, b = np.maximum(np.array(a_db[:n]), FLOOR_DB), np.maximum(np.array(b_db[:n]), FLOOR_DB)
    use = (a > FLOOR_DB) | (b > FLOOR_DB)
    return float(np.sqrt(np.mean((a[use] - b[use]) ** 2)))


# --- the references --------------------------------------------------------------------------


def refs(note: str) -> dict:
    """The players' and today's oboe's harmonics on the note at pp, mf, ff. Cached."""
    path = OUT / note.replace("#", "s") / "refs.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    import oboe_behaviour as ob_b
    import oboe_dynamics as odyn
    import oboe_shell_map as osm

    m, hz = ob.midi_of(note), hz_of(note)
    row: dict = {"iowa": {}, "phil": {}, "today": {}}
    for dyn in DYNS:
        x, _oct = ob_b.iowa_held(dyn, m)
        if x is not None:
            row["iowa"][dyn] = harmonics(x, 44100.0, hz) | {
                "level_db": 20 * math.log10(float(np.std(x)) + 1e-12)
            }
        got = ob_b.phil_held_and_whole(m, dyn)
        if got is not None:
            seg, _y, fs, _name = got
            row["phil"][dyn] = harmonics(seg, fs, hz)
        out = odyn._simulate(odyn._ctl(m, osm.TODAY_S, osm.VEL[dyn]))
        rad = osp.to48(np.asarray(out["radiated"], float))[int(osp.BODY_S * common.FS) :]
        row["today"][dyn] = harmonics(rad, common.FS, hz) | {
            "level_db": 20 * math.log10(float(np.std(rad)) + 1e-12)
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(row, indent=1), encoding="utf-8", newline="\n")
    return row


# --- the reed's variants ---------------------------------------------------------------------


def set_blade(bv: dict | None) -> None:
    """The blade of this job (set on every job: a pool's worker keeps its module state). ``bv``:
    e, tip, thick (factors on the fitted modulus, the tip's opening and the thickness), scrape (a
    name, or the centre line's table)."""
    ors.SCRAPES.clear()
    ors.SCRAPES.update(_SCRAPES0)
    if not bv:
        osp.the_blade, osp.blade_key = _BLADE0, _KEY0
        return
    r = osp.fitted()
    scrape = bv.get("scrape", osp.SCRAPE)
    if not isinstance(scrape, str):
        tab = tuple(tuple(float(v) for v in p) for p in scrape)
        scrape = "t" + hashlib.sha256(json.dumps(tab).encode()).hexdigest()[:8]
        ors.SCRAPES[scrape] = tab
    kw = {"thick_scale": float(bv["thick"])} if bv.get("thick", 1.0) != 1.0 else {}
    tag = hashlib.sha256(
        json.dumps(
            [bv.get("e", 1.0), bv.get("tip", 1.0), bv.get("thick", 1.0), ors.SCRAPES[scrape]]
        ).encode()
    ).hexdigest()[:8]
    osp.the_blade = lambda: ors.blade(
        r["e_long_gpa"] * 1e9 * bv.get("e", 1.0),
        r["a_tip_mm"] * 1e-3 * bv.get("tip", 1.0),
        scrape,
        **kw,
    )
    osp.blade_key = lambda: f"{_KEY0()[:8]}{tag}"


def play(a: dict) -> dict:
    """``oboe_shell_play.play`` with the player's breath noise (``noise``: x ``double_reed``'s
    BREATH_NOISE, under 2 kHz, as the oboe's player's; the draw is its seed) and the start's
    options (``tongued``, ``touch``, ``rise_s``, ``var`` for the build)."""
    from scipy import signal

    from tutti.woodwind import double_reed as dr

    geo = osp.geo_of(a["tube"])
    dur, draw = a.get("dur_s", DUR_S), int(a.get("draw", 0))
    sr, gp = osp.build(a["force_n"], a["lip_mm"], a.get("var"))
    sr.reset()
    t = osp.lf.TissueReed(sr, osp.lf.parse(a["variant"]), gp)
    ctl = osp.controls(geo, ob.midi_of(a["note"]), dur, a["pm_pa"] * (1 + draw * osp.NUDGE), a.get("tongued", True),
                       a.get("touch", osp.TONGUE_TOUCH), a.get("rise_s", osp.BREATH_ON_S), accent=a["accent"])  # fmt: skip
    if a.get("noise", 0.0):
        g = common.rng(1 + draw, "oboe_shell_note:breath")
        nz = signal.sosfilt(
            signal.butter(2, 2000 / (osp.FS / 2), output="sos"),
            g.standard_normal(ctl.mouth_pa.size),
        )
        ctl.mouth_pa = ctl.mouth_pa * (
            1 + a["noise"] * dr.BREATH_NOISE * nz / max(float(np.sqrt(np.mean(nz**2))), 1e-30)
        )
    out = osp.shell_rust.simulate(geo.bore(), ctl, osp.flow_reed(sr, a.get("lump_m3", 0.0)), t)
    out["rest_area_m2"] = sr.area_rest
    return out


def one(a: dict) -> dict:
    row = {
        k: a[k]
        for k in ("note", "force_n", "pm_pa", "variant", "lip_mm", "tube", "blade", "accent")
    }
    row |= {
        k: a[k] for k in ("noise", "draw", "tongued", "touch", "rise_s", "var", "lump_m3") if k in a
    }
    t0 = time.perf_counter()
    try:
        set_blade(a["blade"])
        out = play(a)
    except Exception as exc:  # noqa: BLE001 (a reed that can't be built: a row, not a dead batch)
        return row | {"error": repr(exc)[:200]}
    dur = a.get("dur_s", DUR_S)
    row |= osp.judge(out, a["note"], a["pm_pa"], dur)
    row["rest_mm2"] = out["rest_area_m2"] * 1e6
    rad = osp.to48(np.asarray(out["radiated"], float))
    if row.get("state") != "silent":
        row |= harmonics(
            rad[int(osp.BODY_S * common.FS) : int((dur - 0.02) * common.FS)],
            common.FS,
            hz_of(a["note"]),
        )
    # the start: the first 80 ms' peak over the sustain's rms (a clean start is a few x)
    held = float(np.std(rad[int(osp.BODY_S * common.FS) :])) + 1e-12
    row["start_peak_re_rms"] = float(np.max(np.abs(rad[: int(0.08 * common.FS)]))) / held
    row["mp_start_max_pa"] = float(
        np.max(np.abs(np.asarray(out["mouthpiece"], float)[: int(0.08 * osp.FS)]))
    )
    row["elapsed_s"] = time.perf_counter() - t0
    if a.get("wav"):
        row["radiated"] = rad.astype(np.float32)
    return row


def run(jobs_: list[dict], jobs: int) -> list[dict]:
    if jobs <= 1:
        return [one(j) for j in jobs_]
    with ProcessPoolExecutor(jobs) as ex:
        return list(ex.map(one, jobs_, chunksize=4))


def pad(a_mm: float, c: float = 1.4e5, len_mm: float = 4.0) -> str:
    return f"pad{a_mm:g}-{a_mm + len_mm:g}_c{c:g}"


def grid(note: str, out: str, forces, breaths, pads, lips, blades, tube, accent, jobs: int, extra: dict | None = None) -> None:  # fmt: skip
    """``extra``: keys for every job (lump_m3, noise, var {"substeps": 8}, tongued, ...)."""
    jobs_ = [{"note": note, "force_n": f, "pm_pa": p, "variant": v, "lip_mm": lp, "tube": tube, "blade": bv, "accent": accent} | (extra or {})
             for bv, lp, v, f, p in itertools.product(blades, lips, pads, forces, breaths)]  # fmt: skip
    t0 = time.perf_counter()
    rows = run(jobs_, jobs)
    path = OUT / note.replace("#", "s") / f"{out}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(old + rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)} runs, {time.perf_counter() - t0:.0f} s -> {path.relative_to(osp.ROOT)}; "
          f"{sum(1 for r in rows if r.get('whole'))} whole notes, {sum(1 for r in rows if 'error' in r)} errors")  # fmt: skip


def load(note: str, outs: list[str]) -> list[dict]:
    rows = []
    for o in outs:
        rows += json.loads((OUT / note.replace("#", "s") / f"{o}.json").read_text(encoding="utf-8"))
    return [r for r in rows if r.get("whole") and r.get("h_db") and abs(r["cents"]) <= CENTS_OK]


def reed_of(r: dict) -> str:
    return json.dumps([r["blade"], r["lip_mm"], r["tube"]], sort_keys=True)


def table(note: str, outs: list[str], top: int) -> None:
    rf = refs(note)
    rows = load(note, outs)
    nh = len(rf["iowa"]["mf"]["h_db"])
    print(
        f"{note}: {len(rows)} whole notes within {CENTS_OK:g} c; harmonics h1..h{min(nh, 14)} (dB re their sum)"
    )
    for src in ("iowa", "phil", "today"):
        for dyn, v in rf[src].items():
            d = "  ".join(f"{k} {distance(v['h_db'], rf['iowa'][k]['h_db']):4.1f}" for k in DYNS)
            lv = f"level {v['level_db']:6.1f}" if "level_db" in v else " " * 12
            print(
                f"  {src:5s} {dyn}: "
                + " ".join(f"{x:4.0f}" for x in v["h_db"][:14])
                + f" | {lv} | to Iowa: {d}"
            )
    print(
        "the floor (Philharmonia to Iowa, same dynamic): "
        + ", ".join(
            f"{k} {distance(rf['phil'][k]['h_db'], rf['iowa'][k]['h_db']):.1f}"
            for k in DYNS
            if k in rf["phil"]
        )
    )
    print(
        "the mark (today's oboe to Iowa, same dynamic):   "
        + ", ".join(
            f"{k} {distance(rf['today'][k]['h_db'], rf['iowa'][k]['h_db']):.1f}" for k in DYNS
        )
    )
    for dyn in DYNS:
        for src in ("iowa", "phil"):
            if dyn not in rf[src]:
                continue
            t = rf[src][dyn]["h_db"]
            best = sorted(rows, key=lambda r: distance(r["h_db"], t))[:top]
            print(f"\nnearest to {src}'s {dyn}:")
            for r in best:
                print(f"   {distance(r['h_db'], t):4.1f} dB | " + " ".join(f"{x:4.0f}" for x in r["h_db"][:14]) + f" | {r['variant']} lips {r['lip_mm']:g} F {r['force_n']:g} N {r['pm_pa'] / 1e3:g} kPa "
                      f"{r['cents']:+.0f} c level {r['level_db']:.1f} shut {r['shut']:.2f} blade {r['blade']} tube {r['tube']}")  # fmt: skip
    # one reed (blade, lips' place, tube) for the three dynamics: the embouchure free, the level's
    # steps a player's (STEP_PP_MF, STEP_MF_FF)
    print("\none reed for pp, mf, ff (to Iowa; the sum of the three distances):")
    res = []
    for key in sorted({reed_of(r) for r in rows}):
        mine = [r for r in rows if reed_of(r) == key]
        best = None
        cand = {
            d: sorted(mine, key=lambda r, d=d: distance(r["h_db"], rf["iowa"][d]["h_db"]))[:25]
            for d in DYNS
        }
        for a, b, c in itertools.product(cand["pp"], cand["mf"], cand["ff"]):
            if not (
                STEP_PP_MF[0] <= b["level_db"] - a["level_db"] <= STEP_PP_MF[1]
                and STEP_MF_FF[0] <= c["level_db"] - b["level_db"] <= STEP_MF_FF[1]
            ):
                continue
            ds = [
                distance(q["h_db"], rf["iowa"][d]["h_db"])
                for q, d in zip((a, b, c), DYNS, strict=True)
            ]
            if best is None or sum(ds) < sum(best[0]):
                best = (ds, (a, b, c))
        if best:
            res.append((key, best))
    for key, (ds, trio) in sorted(res, key=lambda q: sum(q[1][0]))[:top]:
        print(
            f"  {key}: "
            + ", ".join(f"{d} {v:.1f}" for d, v in zip(DYNS, ds, strict=True))
            + f"; range {trio[2]['level_db'] - trio[0]['level_db']:.1f} dB"
        )
        for d, q in zip(DYNS, trio, strict=True):
            print(
                f"      {d}: {q['variant']} F {q['force_n']:g} N {q['pm_pa'] / 1e3:g} kPa {q['cents']:+.0f} c level {q['level_db']:.1f} shut {q['shut']:.2f} | "
                + " ".join(f"{x:4.0f}" for x in q["h_db"][:14])
            )
    (OUT / note.replace("#", "s") / f"pick_{'_'.join(outs)}.json").write_text(
        json.dumps([{"reed": json.loads(k), "dist": ds, "points": [{kk: q[kk] for kk in ("force_n", "pm_pa", "variant", "lip_mm", "tube", "blade", "accent", "cents", "level_db")} for q in trio]}
                    for k, (ds, trio) in sorted(res, key=lambda q: sum(q[1][0]))[:top]], indent=1), encoding="utf-8", newline="\n")  # fmt: skip


def listen(note: str, outs: list[str], rank: int, sub: str, dur_s: float) -> None:
    """The picked reed's pp, mf, ff as one file, beside the Iowa oboist's and today's oboe's; every
    file at -20 LUFS."""
    import oboe_behaviour as ob_b
    import oboe_dynamics as odyn
    import oboe_shell_map as osm
    import soundfile as sf
    from scipy import signal

    from tutti.woodwind import describe

    d = OUT / note.replace("#", "s") / sub
    d.mkdir(parents=True, exist_ok=True)
    pick = json.loads(
        (OUT / note.replace("#", "s") / f"pick_{'_'.join(outs)}.json").read_text(encoding="utf-8")
    )[rank]
    gap = np.zeros(int(0.3 * common.FS))
    fade = int(0.04 * common.FS)

    def join(parts):
        parts = [np.asarray(p, float).copy() for p in parts]
        for p in parts:
            p[-fade:] *= np.linspace(1, 0, fade)
        y = np.concatenate([np.concatenate([p, gap]) for p in parts])
        return y * common.loudness_gain(y)

    rows = run([q | {"note": note, "dur_s": dur_s, "wav": True} for q in pick["points"]], 3)
    m, lines = ob.midi_of(note), []
    for dyn, r in zip(DYNS, rows, strict=True):
        scr = describe.sentence(
            describe.describe(r["radiated"].astype(float), common.FS, m, 0.0, dur_s - 0.02)
        )
        lines.append(
            f"  {dyn}: {r['variant']} lips {r['lip_mm']:g} mm, {r['force_n']:g} N, {r['pm_pa'] / 1e3:g} kPa: {r['state']}, whole {r['whole']}, {r.get('cents', float('nan')):+.0f} c, level {r['level_db']:.1f} dB; {scr}"
        )
    sf.write(
        d / f"{note}_deep.wav", join([r["radiated"] for r in rows]).astype(np.float32), common.FS
    )
    today = []
    for dyn in DYNS:
        out = odyn._simulate(odyn._ctl(m, dur_s, osm.VEL[dyn]))
        today.append(osp.to48(np.asarray(out["radiated"], float)))
    sf.write(d / f"{note}_today.wav", join(today).astype(np.float32), common.FS)
    iowa = [
        signal.resample_poly(np.asarray(ob_b.iowa_whole(dyn, m), float), 160, 147)[
            : int(dur_s * common.FS)
        ]
        for dyn in DYNS
    ]
    sf.write(d / f"{note}_iowa.wav", join(iowa).astype(np.float32), common.FS)
    text = (f"{note}, soft / medium / loud, every file at -20 LUFS (oboe_shell_note.py listen):\n"
            f"  {note}_deep.wav   the deep reed designed for this note: {json.dumps(pick['reed'])}\n" + "\n".join("  " + ln for ln in lines) + "\n"
            f"  {note}_today.wav  today's oboe (the lumped reed) at velocity 0, 2/3, 1\n"
            f"  {note}_iowa.wav   the Iowa oboist's pp, mf, ff (each recording's own level)\n"
            f"harmonics' distance to Iowa's pp, mf, ff: {', '.join(f'{v:.1f}' for v in pick['dist'])} dB\n")  # fmt: skip
    print(text)
    (d / "README.txt").write_text(text, encoding="utf-8", newline="\n")


def render(note: str, sub: str, name: str) -> None:
    """A listening file from ``<sub>/pick.json`` ({"base": the job's keys, "points": [[force N,
    breath Pa], ...]}): the points one after another as tongued notes, the levels between them
    kept, the file at -20 LUFS."""
    import soundfile as sf

    d = OUT / note.replace("#", "s") / sub
    pick = json.loads((d / "pick.json").read_text(encoding="utf-8"))
    rows = run(
        [pick["base"] | {"force_n": f, "pm_pa": q, "wav": True} for f, q in pick["points"]], 4
    )
    fade, gap = int(0.04 * common.FS), np.zeros(int(0.3 * common.FS))
    parts = []
    for r in rows:
        x = r["radiated"].astype(float)
        x[-fade:] *= np.linspace(1, 0, fade)
        parts += [x, gap]
        print(f"{r['force_n']:g} N, {r['pm_pa'] / 1e3:g} kPa: {r['state']}, whole {r['whole']}, {r.get('cents') or 0:+.0f} c, "
              f"level {r['level_db']:.1f} dB, start {r['start_peak_re_rms']:.1f} x rms")  # fmt: skip
    y = np.concatenate(parts)
    sf.write(d / name, (y * common.loudness_gain(y)).astype(np.float32), common.FS)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("refs", "grid", "table", "listen", "render"))
    ap.add_argument("--note", default="D4")
    ap.add_argument("--out", nargs="+", default=["g1"])
    ap.add_argument("--forces", nargs="+", type=float, default=[2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2])
    ap.add_argument(
        "--breaths",
        nargs="+",
        type=float,
        default=[2000, 2500, 3000, 3500, 4000, 5000, 6000, 7000, 8000],
    )
    ap.add_argument(
        "--pads",
        nargs="+",
        type=float,
        default=[3, 4, 5, 6, 7],
        help="the pad's start (mm from the tip)",
    )
    ap.add_argument("--pad-c", nargs="+", type=float, default=[1.4e5])
    ap.add_argument("--pad-len", nargs="+", type=float, default=[4.0])
    ap.add_argument("--lips", nargs="+", type=float, default=[osp.LIP_X_MM])
    ap.add_argument(
        "--blades", default="[null]", help="a JSON list of blade variants (null: the fitted blade)"
    )
    ap.add_argument("--tube", default=None)
    ap.add_argument("--accent", type=float, default=0.0)
    ap.add_argument("--extra", default="{}", help="JSON: keys for every job of a grid")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--rank", type=int, default=0)
    ap.add_argument("--sub", default="listen")
    ap.add_argument("--dur", type=float, default=2.0)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "refs":
        refs(a.note)
    elif a.cmd == "grid":
        pads = [pad(x, c, ln) for x, c, ln in itertools.product(a.pads, a.pad_c, a.pad_len)]
        grid(
            a.note,
            a.out[0],
            a.forces,
            a.breaths,
            pads,
            a.lips,
            json.loads(a.blades),
            a.tube,
            a.accent,
            a.jobs,
            json.loads(a.extra),
        )
    elif a.cmd == "table":
        table(a.note, a.out, a.top)
    elif a.cmd == "render":
        render(a.note, a.sub, a.out[0] if a.out[0].endswith(".wav") else f"{a.note}_deep.wav")
    else:
        listen(a.note, a.out, a.rank, a.sub, a.dur)


if __name__ == "__main__":
    main()
