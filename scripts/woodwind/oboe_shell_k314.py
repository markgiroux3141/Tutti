# ruff: noqa: E501  (the tables' prints)
"""Mozart's K. 314 passages on the oboe (the deep reed, the project's oboe since 2026-12-14: LEDGER
O-181, O-182), played by the per-note player (``oboe_shell_phrase``: every note on its practised
line, the practised arrivals): the played notes of ``oboe_mozart_k314.perform`` (the articulation,
the lengths, the trills and graces, the phrase arc, the hairpins and the long notes' messa di
voce), the dynamic inside a note followed along its line, a vibrato on the long notes, dry and with
the plate.

    uv run python scripts/woodwind/oboe_shell_k314.py passages [--passages 39-47 ...] [--draws N]
    uv run python scripts/woodwind/oboe_shell_k314.py long      # long notes, straight then vibrato

Writes reports/woodwind/mozart_k314/ (``k314_b<bars>[_take2].wav`` dry and ``_plate`` at -20 LUFS,
spectrograms, ``screen_*.txt`` and ``rows_*.json`` the per-note screen, ``performance*.json`` the
played notes). A passage costs ~40 x its length on one core.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import oboe_mozart_k314 as omk  # noqa: E402
import oboe_shell_live as osl  # noqa: E402
import oboe_shell_phrase as osph  # noqa: E402
import oboe_shell_play as osp  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import describe, study  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402

DIR = "mozart_k314"
TUBE, MAP = osph.TUBE, osph.MAP
# The score's velocity as the player's dynamic (0..1, linear in the level along a note's line): the
# share of today's oboe's own soft-to-loud range that the velocity has there, so a swell written
# for the lip law keeps its shape. Source: docs/woodwind/OBOE_DYNAMICS_PLAN.md "Where the dB lie"
# (A4 +8.4 of +12.2 dB and E5 +10.3 of +13.9 below velocity 0.3, about 1 dB from 0.6 to ff): 0.3 ->
# 0.69-0.74, 0.6 -> 0.92-0.93; design: fitted (one exponential through both).
VEL_TAU = 0.235
# Today's ff is this dynamic here: the deep reed's scale is 15.4 dB (the lines' median ends) where
# today's oboe has 12-14 dB, so 0.8 keeps today's range in dB (12.3) and leaves out the last 3 dB:
# the loosest lips at 10 kPa, 10-14 c flat on most notes, at the maps' edge (design: chosen).
DYN_TOP = 0.8
SHAPE_MIN_S = 0.3  # a note this long follows its dynamic curve; shorter ones hold their start's
LEGATO_GAP_S = 0.012  # a tongued note this close behind the last is tongued without a stop
# The vibrato: the breath pulsed, with the lips in phase where the breath alone moves the pitch
# too little. Rate and unevenness: Remley 1996, Tables 14 and 13 (``tutti/woodwind/vibrato.py``).
# The amounts are sized per note from its map's slopes at the point played, toward the preferred
# players' extents (Remley Tables 2 and 4: 27.3-38.2 c and 2.02-3.22 dB peak to trough).
VIB_MIN_S = osl.VIB_MIN_NOTE_S
VIB_RATE_HZ = 5.4
VIB_RATE_SD = 0.15
VIB_CENTS = 30.0
VIB_DB = 2.5
VIB_BREATH_MAX = 0.12  # the breath's relative swing at most (vibrato.py's; a flute's ~10 %)
VIB_LIP_MAX_N = 0.1  # the lip's at most: one step of the maps (design: chosen)
VIB_PAST_MAP = (
    1.1  # a band open at the map's last breath is taken to reach this x it (design: chosen)
)
VIB_ROOM = (
    0.4  # the breath's swing stays inside this share of the way to the band's edge (design: chosen)
)


def dyn_of(vel):
    v = np.clip(vel, 0.0, 1.0)
    return DYN_TOP * (1 - np.exp(-v / VEL_TAU)) / (1 - math.exp(-1 / VEL_TAU))


def all_lines(mapname: str = MAP) -> dict:
    """Every mapped note's line: the chart's notes and D6 (the tube's own fingering)."""
    out = {}
    for nm in [ob.name_of(m) for m in ob.NOTES] + ["D6"]:
        ln = osph.line(nm, mapname)
        if ln:
            out[nm] = ln
    return out


def scale_of(lines: dict) -> tuple[float, float]:
    """The dynamic's scale, as ``oboe_shell_phrase.spec`` reads it from the same lines."""
    return osph.scale(lines)


def slopes(note: str, f: float, p: float, mapname: str = MAP) -> dict | None:
    """What the breath and the lip do to the note at (f N, p Pa), from its map: cents and dB per Pa
    in the nearest row of lip force, cents per N across the rows at this breath, the band's edges."""
    bd = osph.bands(note, mapname)
    if bd is None:
        return None
    breaths, cell, rows = bd
    band = {fr: (k0, k1) for fr, k0, k1 in rows}
    if not band:
        return None
    fs = sorted(band)
    f0 = min(fs, key=lambda q: abs(q - f))
    k0, k1 = band[f0]
    b = np.array(breaths[k0 : k1 + 1])
    if b.size < 2:
        return None
    c = np.array([cell[(f0, q)]["cents"] for q in b])
    lv = np.array([cell[(f0, q)]["level_db"] for q in b])
    near = np.sort(np.argsort(np.abs(b - p))[:3])
    dc_dp = float(np.polyfit(b[near], c[near], 1)[0])
    dl_dp = float(np.polyfit(b[near], lv[near], 1)[0])
    pts = []
    for fr in fs:
        if abs(fr - f0) > 0.21:
            continue
        j0, j1 = band[fr]
        if breaths[j0] <= p <= breaths[j1]:
            bb = breaths[j0 : j1 + 1]
            pts.append((fr, float(np.interp(p, bb, [cell[(fr, q)]["cents"] for q in bb]))))
    dc_df = float(np.polyfit(*zip(*pts, strict=True), 1)[0]) if len(pts) >= 2 else 0.0
    # a band that reaches the map's last breath goes on past it: its top is not an edge
    return {"dc_dp": dc_dp, "dl_dp": dl_dp, "dc_df": dc_df, "forces": fs,
            "bottom": [breaths[band[q][0]] for q in fs],
            "top": [breaths[band[q][1]] * (VIB_PAST_MAP if band[q][1] == len(breaths) - 1 else 1.0) for q in fs]}  # fmt: skip


def vib_of(note: str, f: float, p: float, mapname: str = MAP) -> dict | None:
    """The note's vibrato at (f N, p Pa): the breath's relative swing for VIB_DB (at most
    VIB_BREATH_MAX and VIB_ROOM of the way to the band's edge), the lip's swing in phase for what
    is left of VIB_CENTS (at most VIB_LIP_MAX_N, and the swing's ends inside the band)."""
    s = slopes(note, f, p, mapname)
    if s is None:
        return None

    def room(ff: float, pp: float) -> float:
        return min(
            pp - float(np.interp(ff, s["forces"], s["bottom"])),
            float(np.interp(ff, s["forces"], s["top"])) - pp,
        )

    b = VIB_BREATH_MAX if s["dl_dp"] <= 0 else min(VIB_BREATH_MAX, 0.5 * VIB_DB / s["dl_dp"] / p)
    b = max(min(b, VIB_ROOM * room(f, p) / p), 0.0)
    cents_breath = 2 * b * p * s["dc_dp"]
    lip = 0.0
    if s["dc_df"] > 20.0:  # c per N: the lip is a pitch lever here
        lip = float(np.clip(0.5 * (VIB_CENTS - cents_breath) / s["dc_df"], 0.0, VIB_LIP_MAX_N))
    for _ in range(4):  # the swing's ends stay inside the band
        if min(room(f + lip, p * (1 + b)), room(f - lip, p * (1 - b))) >= 0.0:
            break
        lip *= 0.5
    else:
        lip = 0.0
    return {"rate_hz": VIB_RATE_HZ, "rate_sd": VIB_RATE_SD, "breath": float(b), "lip_n": lip,
            "expect_c": float(cents_breath + 2 * lip * s["dc_df"]), "expect_db": float(2 * b * p * s["dl_dp"])}  # fmt: skip


def items_of(
    passage: str, lines: dict, practice: dict | None, vib: bool = True, shape: bool = True
) -> tuple[list[tuple], list[dict]]:
    """The passage as the phrase player's items (each note's time to the next, its start's dynamic,
    its arrival) and the notes' own rows (bar, velocity, time, sounding length)."""
    played = omk.perform(False, passage)
    shaped = omk.shapes(played, passage)
    sc = scale_of(lines)
    items, meta = [], []
    t = 0.0
    for k, p in enumerate(played):
        nm = ob.name_of(p.midi)
        nxt = played[k + 1] if k + 1 < len(played) else None
        slot = (nxt.t_s - p.t_s) if nxt is not None else p.dur_s
        tongued = k == 0 or not p.slurred_in
        art = "t" if tongued else "s"
        slur_on = nxt is not None and nxt.slurred_in
        legato = nxt is not None and not slur_on and slot - p.dur_s < LEGATO_GAP_S
        sound = slot if (slur_on or legato) else p.dur_s
        # a slur up into a note with a practised entry (C6) from a note too short to have settled
        # (a grace, a trill's note): a light stroke of the tongue instead of the brush (in bar 42's
        # context the brush lands 4 of 6, the stroke 12 of 12: LEDGER O-181)
        if (
            not tongued
            and practice
            and nm in practice.get("up", {})
            and meta[-1]["sound_s"] < practice.get("up_short_s", 0.0)
        ):
            tongued, art = True, "t"
        g = dict(osph.gesture_of(ob.name_of(played[k - 1].midi) if k else None, nm, art, practice))
        if not (slur_on or legato):
            g["sound_s"] = sound
            g.pop("touch_s", None)
        if any(q.startswith("land") for q in g) and sound < 0.3:  # no time to land and leave
            g = {q: v for q, v in g.items() if not q.startswith("land")} | {"acc": osph.ACCENT}
        # an accent's fall ends before the next note's move (a short note's is shorter)
        acc = float(g.get("acc", osph.ACCENT if tongued else 0.0))
        if acc:
            fits = (
                (slot if (slur_on or legato) else sound)
                - 0.03
                - (osp.TONGUE_AT_S if k == 0 else 0.02)
            )
            if fits < float(g.get("acc_s", osph.ACCENT_S)):
                g["acc_s"] = max(fits, 0.012)
        d0 = float(dyn_of(p.vel))
        d_mid = d0
        sh = shaped[k]
        if shape and sound >= SHAPE_MIN_S and not sh.flat():
            g["shape"] = [
                (float(a - p.t_s), float(dyn_of(b)))
                for a, b in zip(sh.knots_t, sh.knots_v, strict=True)
            ]
            d_mid = float(
                np.mean(
                    dyn_of(np.interp(np.linspace(p.t_s, p.t_s + sound, 21), sh.knots_t, sh.knots_v))
                )
            )
        if vib and sound >= VIB_MIN_S and nm in lines:
            v = vib_of(nm, *osph.at(lines[nm], d_mid, sc))
            if v and (v["breath"] > 0 or v["lip_n"] > 0):
                g["vib"] = v
        items.append((nm, slot, d0, art, g))
        meta.append({"note": nm, "bar": p.bar, "vel": p.vel, "dyn": d0, "t_s": t, "sound_s": sound, "tongued": tongued,
                     "stopped": "sound_s" in g, "vib": g.get("vib")})  # fmt: skip
        t += slot
    return items, meta


def judge(r: dict, meta: list[dict]) -> list[dict]:
    """Per note: of 0.12 s and longer the share of its frames on the note, the median cents, the
    level and the most common label; a shorter one whether any frame of it is the note."""
    fr = osl.frames(r)
    out = []
    for k, n in enumerate(meta):
        t0 = n["t_s"] + (osp.TONGUE_AT_S if k == 0 else 0.0)
        long = n["sound_s"] >= 0.12
        a, b = (
            (t0 + min(0.05, 0.3 * n["sound_s"]), n["t_s"] + n["sound_s"] - 0.02)
            if long
            else (t0 + 0.015, n["t_s"] + n["sound_s"])
        )
        i = [j for j, tt in enumerate(fr["t"]) if a <= tt < b]
        labs = [fr["label"][j] for j in i]
        hz = 440.0 * 2 ** ((ob.midi_of(n["note"]) - 69) / 12)
        f0 = fr["f0"][i]
        c = 1200 * np.log2(f0[np.isfinite(f0)] / hz) if i else np.array([])
        row = {q: n[q] for q in ("note", "bar", "t_s", "sound_s", "tongued", "dyn")} | {
            "long": long, "share": labs.count("note") / max(len(labs), 1), "cents": float(np.median(c)) if c.size else None,
            "level_db": float(np.median(fr["level_db"][i])) if i else None, "top": max(set(labs), key=labs.count) if labs else "none"}  # fmt: skip
        if (
            n.get("vib") and n["sound_s"] >= 0.8
        ):  # the vibrato as played: 2 sqrt 2 x the rms about the trend
            j = [q for q in i if fr["t"][q] >= t0 + 0.45 and np.isfinite(fr["f0"][q])]
            if len(j) > 20:
                tt = fr["t"][j]
                cc = 1200 * np.log2(fr["f0"][j] / hz)
                lv = fr["level_db"][j]
                row["vib_c"] = float(
                    2 * math.sqrt(2) * np.std(cc - np.polyval(np.polyfit(tt, cc, 2), tt))
                )
                row["vib_db"] = float(
                    2 * math.sqrt(2) * np.std(lv - np.polyval(np.polyfit(tt, lv, 2), tt))
                )
        out.append(row)
    return out


def _take(name: str, items: list[tuple], meta: list[dict], lines: dict, draw: int) -> dict:
    top = {nm: osph.tops(nm, MAP) for nm in {i[0] for i in items}}
    sp = osph.spec(name, items, TUBE, lines, draw, osph.MOVE_S, top, None)
    r = osph.take(sp)
    x = np.asarray(r["radiated"], float)
    rows = judge(r, meta)
    screen = []
    for n in meta:  # the describer on the notes long enough for it
        if n["sound_s"] < 0.25:
            continue
        try:
            words = describe.sentence(
                describe.describe(
                    x, common.FS, ob.midi_of(n["note"]), n["t_s"], n["t_s"] + n["sound_s"] - 0.02
                )
            )
        except Exception as exc:  # noqa: BLE001 (the screen is a reading)
            words = repr(exc)
        if not words.startswith("note (") or "," in words:
            screen.append(f"bar {n['bar']} {n['note']} at {n['t_s']:.2f} s: {words}")
    done = common.finish(DIR, name, x, root=study.ROOT)
    return {"name": name, "draw": draw, "elapsed_s": r["elapsed_s"], "dur_s": sp["dur_s"], "notes": rows, "screen": screen,
            "vibrato": [n["vib"] | {"note": n["note"], "bar": n["bar"]} for n in meta if n.get("vib")], "finish": done}  # fmt: skip


def _job(args: tuple) -> dict:
    kind, key, draw, opts = args
    lines = all_lines()
    practice = osph.practice_of(TUBE)
    if kind == "passage":
        name = f"k314_b{key}{opts.get('tag', '')}{'' if not draw else f'_take{draw + 1}'}"
        need = sorted(
            {ob.name_of(p.midi) for p in omk.perform(False, key)} - set(lines), key=ob.midi_of
        )
        if need:
            return {"name": name, "passage": key, "missing": need}
        items, meta = items_of(key, lines, practice, opts.get("vib", True), opts.get("shape", True))
        return _take(name, items, meta, lines, draw) | {"passage": key}
    # long notes: each held straight, then with its vibrato
    sc = scale_of(lines)
    items, meta, t = [], [], 0.0
    for nm in key:
        for vib in (False, True):
            g = {"sound_s": LONG_S}
            if vib:
                g["vib"] = vib_of(nm, *osph.at(lines[nm], LONG_DYN, sc))
            items.append((nm, LONG_S + 0.6, LONG_DYN, "t", g))
            meta.append({"note": nm, "bar": 0, "vel": None, "dyn": LONG_DYN, "t_s": t, "sound_s": LONG_S, "tongued": True,
                         "stopped": True, "vib": g.get("vib")})  # fmt: skip
            t += LONG_S + 0.6
    return _take(
        f"long_notes_vibrato{'' if not draw else f'_take{draw + 1}'}",
        items,
        meta,
        lines,
        draw,
    ) | {"long": list(key)}


LONG_NOTES = ("G4", "C5", "E5", "G5", "C6")  # Remley's G4, C5, C6 and the passages' long E5, G5
LONG_S = 2.0
LONG_DYN = float(dyn_of(0.5))


def report(res: list[dict]) -> str:
    lines = [f"Mozart K. 314 on the oboe: the deep reed, the per-note player (tube {TUBE}, lines from the maps '{MAP}'; "
             "oboe_shell_k314.py). Dry and plate at -20 LUFS. The screen per take (the ear is final).", ""]  # fmt: skip
    for r in res:
        if "missing" in r:
            lines.append(f"{r['name']}: not rendered, no line for {' '.join(r['missing'])}")
            continue
        j = [n for n in r["notes"] if n["long"]]
        short = [n for n in r["notes"] if not n["long"]]
        bad = [n for n in j if n["cents"] is None or abs(n["cents"]) > 15 or n["share"] < 0.8]
        mute = [n for n in short if n["share"] == 0.0]
        cs = [abs(n["cents"]) for n in j if n["cents"] is not None]
        lv = [n["level_db"] for n in j if n["level_db"] is not None and n["share"] >= 0.8]
        lines.append(f"{r['name']}.wav / _plate.wav: {len(r['notes'])} notes, {r['dur_s']:.1f} s ({r['elapsed_s']:.0f} s to play). Of the {len(j)} notes "
                     f"of 0.12 s and longer {len(j) - len(bad)} on pitch (15 c, 0.8 of the frames), |cents| median {np.median(cs):.0f}; their levels span "
                     f"{max(lv) - min(lv):.1f} dB. Of the {len(short)} shorter notes {len(short) - len(mute)} have a frame on the note.")  # fmt: skip
        for n in bad:
            lines.append(f"    bar {n['bar']} {n['note']} at {n['t_s']:.2f} s ({'tongued' if n['tongued'] else 'slurred'}, {n['sound_s']:.2f} s, dynamic {n['dyn']:.2f}): "
                         f"{n['top']}, {'-' if n['cents'] is None else format(n['cents'], '+.0f')} c, share {n['share']:.2f}")  # fmt: skip
        if mute:
            lines.append(
                "    short notes with no frame on the note: "
                + ", ".join(f"bar {n['bar']} {n['note']} at {n['t_s']:.2f} s" for n in mute)
            )
        for n in r["notes"]:
            if "vib_c" in n:
                lines.append(
                    f"    vibrato as played, bar {n['bar']} {n['note']} at {n['t_s']:.2f} s: {n['vib_c']:.0f} c and {n['vib_db']:.1f} dB peak to trough"
                )
        lines += [f"    screen: {w}" for w in r["screen"]]
    return "\n".join(lines) + "\n"


def write_performance(res: list[dict], out: Path) -> None:
    """``performance*.json``: the played notes per passage (``oboe_mozart_k314``'s) and the takes'
    summaries (those of earlier runs on this player are kept)."""
    meta = {"source": omk.SOURCE,
            "instrument": f"the oboe's deep reed: tube {TUBE}, lines from the maps '{MAP}', the practised arrivals "
                          "(scripts/woodwind/oboe_shell_k314.py; LEDGER O-181, O-182)",
            "dynamic": {"vel_tau": VEL_TAU, "top": DYN_TOP},
            "vibrato": {"rate_hz": VIB_RATE_HZ, "rate_sd": VIB_RATE_SD, "cents": VIB_CENTS, "db": VIB_DB,
                        "breath_max": VIB_BREATH_MAX, "lip_max_n": VIB_LIP_MAX_N, "room": VIB_ROOM, "min_note_s": VIB_MIN_S}}  # fmt: skip
    for passage in omk.PASSAGES:
        path = out / ("performance.json" if passage == "39-47" else f"performance_{passage}.json")
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        takes = {
            t["take"]: t
            for t in old.get("takes", [])
            if old.get("instrument") == meta["instrument"]
        }
        takes |= {
            r["name"]: r["finish"] for r in res if r.get("passage") == passage and "finish" in r
        }
        path.write_text(json.dumps(meta | {"passage": passage, "notes": omk._score(passage), "takes": list(takes.values())}, indent=1),
                        encoding="utf-8", newline="\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", default="passages", choices=("passages", "long", "sizes"))
    ap.add_argument("--passages", nargs="+", default=["39-47", "32-47", "82-90"])
    ap.add_argument("--notes", nargs="+", default=list(LONG_NOTES))
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--draw0", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-vib", action="store_true")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    if a.cmd == "sizes":  # the vibrato's amounts per note at the long notes' dynamic
        lines = all_lines()
        sc = scale_of(lines)
        print(f"the scale: {sc[0]:.1f} to {sc[1]:.1f} dB")
        for nm in a.notes:
            f, p = osph.at(lines[nm], LONG_DYN, sc)
            print(
                nm,
                f"{f:.2f} N {p / 1e3:.2f} kPa",
                slopes(nm, f, p)
                and {
                    k: (round(v * 1e3, 2) if k.endswith("dp") else v)
                    for k, v in slopes(nm, f, p).items()
                    if k.startswith("d")
                },
                vib_of(nm, f, p),
            )
        return
    opts = {"vib": not a.no_vib, "tag": a.tag}
    draws = range(a.draw0, a.draw0 + a.draws)
    if a.cmd == "long":
        jobs = [("long", tuple(a.notes), d, opts) for d in draws]
    else:
        jobs = [("passage", ps, d, opts) for ps in a.passages for d in draws]
    with ProcessPoolExecutor(min(a.jobs, len(jobs))) as ex:
        res = list(ex.map(_job, jobs))
    out = study.ROOT / DIR
    out.mkdir(parents=True, exist_ok=True)
    text = report(res)
    print(text)
    tag = f"{a.cmd}{a.tag}"
    (out / f"screen_{tag}.txt").write_text(text, encoding="utf-8", newline="\n")
    (out / f"rows_{tag}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    if a.cmd == "passages":
        write_performance(res, out)


if __name__ == "__main__":
    main()
