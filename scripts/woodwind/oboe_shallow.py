"""R1 of docs/woodwind/OBOE_REED_HANDOFF.md: the user's shallower reed on the low notes.

Probes only: nothing in the engine, the instrument or its config changes. Three ways to make the
reed vibrate less deeply, each a hook in ``oboe_reed_edge`` (every hook off = the reference to the
last bit, ``oboe_reed_edge.py check``):

- (a) ``dm:x``: the lips' damping x (a control factor, ramped geometrically after ``@t0-t1``);
- (b) ``xl:depth[,knee]``: a depth limiter on the opening the air sees (non-physical);
- (c) ``xs:alpha``: the reed's motion scaled for the air (non-physical); ``br:x`` the breath.

Each run is a held note (2.1 s, the note 0.05-2.0 s, as ``oboe_settle.held_run``) on the Python
reference, scored by ``oboe_reed_edge.score`` (the flow's closing edge by ``oboe_emitter``'s pulse
fit, the shut share and minimum of the reed's slit and of the air's), ``oboe_settle.body_fast``
(pitch, level and their steadiness, the 4-16 kHz top on the held second) and the describer. The
players' targets: ``oboe_emitter``'s inversion through the body (``targets``: ``pulses.json``'s
notes plus B3, F4 and C5 computed the same way, into ``targets.json`` here) and their tops
(``oboe_settle.players``). Results in ``reports/woodwind/oboe/shallow/`` (README.md there).

    uv run python scripts/woodwind/oboe_shallow.py targets
    uv run python scripts/woodwind/oboe_shallow.py screen --variants today dm:2@0.2-0.45 xl:0.6 ...
        [--notes ...] [--seeds 1 2 3] [--vel 1.0] [--out screen.json]
    uv run python scripts/woodwind/oboe_shallow.py table [--src screen.json] [--notes ...]
    uv run python scripts/woodwind/oboe_shallow.py listen --variants label=variant ... [--notes ...]
    uv run python scripts/woodwind/oboe_shallow.py phrases --variants label=variant ...
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

import oboe_reed_edge as ore  # noqa: E402

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "shallow"
FS = air.FS_SIM
MF = 2 / 3
SECONDS = 2.1  # oboe_settle.held_run's: tongued at 0.05 s, released at 2.0 s
NL = chr(10)
KAZOO = ("A#3", "B3", "C4", "D4", "E4", "F4")  # the low notes (the handoff's)
CONTROLS = ("G4", "C5")
NOTES = KAZOO + CONTROLS
EMIT = ROOT / "reports" / "woodwind" / "oboe_emitter"


# --- the players' targets ------------------------------------------------------------------------


def targets(a) -> None:
    """The players' flow by ``oboe_emitter.pulses``' method (the body's inversion, the pulse fit,
    ``shape_stats``), for every note: ``pulses.json``'s / ``emitter.json``'s where they exist,
    else computed here; their tops from ``oboe_settle.players``. Into ``targets.json``."""
    from oboe_emitter import (
        align,
        body,
        coherent,
        fit_pulse,
        lanczos,
        period,
        references,
        shape_stats,
    )
    from oboe_settle import players

    pu = json.loads((EMIT / "pulses.json").read_text("utf-8"))
    em = json.loads((EMIT / "emitter.json").read_text("utf-8"))
    tops = players(a.notes)
    geo = od.main_oboe()
    res = {}
    for note in a.notes:
        m = ob.midi_of(note)
        row = {}
        have = note in pu and note in em
        if not have:
            f_note = air.hz(m)
            n_h = int(16_000 // f_note)
            at = body(geo, m)
            srcs = {}
            for who, (x, fs) in references(note, m).items():
                rows, f0r = coherent(x, fs, f_note, n_h)
                f0 = float(np.median(f0r))
                hr, _ = at(f0 * np.arange(1, n_h + 1))
                ur = rows / hr[None, :]
                srcs[who] = (align(ur), np.mean(np.abs(ur) ** 2, axis=0), f0)
        for who in ("iowa_mf", "iowa_ff", "phil_mf", "phil_ff"):
            if have:
                if who not in pu[note] or who not in em[note]:
                    continue
                r = {"fall_ms": pu[note][who]["pulse"]["fall_ms"],
                     "ta_ms": pu[note][who]["pulse"]["ta_ms"]} | em[note][who]["shape"]  # fmt: skip
            else:
                if who not in srcs:
                    continue
                u_al, u_p, f0 = srcs[who]
                fit = fit_pulse(u_p, f0)
                r = {"fall_ms": fit["fall_ms"], "ta_ms": fit["ta_ms"]} | shape_stats(
                    period(lanczos(u_al))
                )
            r["top"] = tops.get(note, {}).get(f"{who}_top")
            row[who] = r
        row["source"] = "oboe_emitter pulses.json / emitter.json" if have else "computed here"
        res[note] = row
        print(f"== {note} ({row['source']})")
        for who, r in row.items():
            if who != "source":
                print(f"  {who:8s} " + " ".join(f"{k} {v}" for k, v in r.items()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "targets.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


# --- the screen ----------------------------------------------------------------------------------


def _job(args) -> dict:
    note, variant, seed, vel = args
    from oboe_settle import body_fast

    from tutti.woodwind import describe as ds

    row = {"note": note, "variant": variant, "seed": seed, "vel": round(vel, 3)}
    try:
        out, ctl, s0 = ore.run(note, variant, seed, vel, seconds=SECONDS)
        m = ob.midi_of(note)
        row |= ore.score(out, s0, note, ore.window_start(variant))
        if row.get("speaks"):
            bf = body_fast(out, ctl, m)
            row |= {f"b_{k}": v for k, v in bf.items() if k != "speaks"}
            d = ds.describe(out["radiated"], FS, m, 0.0, 1.95)
            row["words"] = sorted({s["word"] for s in d["segments"]})
    except Exception as e:  # noqa: BLE001 (a probe: report and go on)
        row["error"] = repr(e)
    return row


def screen(a) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(n, v, s, a.vel) for n in a.notes for v in a.variants for s in a.seeds]
    path = OUT / a.out
    old = json.loads(path.read_text("utf-8")) if path.exists() else []
    from multiprocessing import get_context

    rows = []
    with get_context("spawn").Pool(a.workers, initializer=ore._init_worker) as pool:
        for row in pool.imap_unordered(_job, jobs):
            rows.append(row)
            print(f"{row['note']:4s}" + ore.fmt_row(row), flush=True)
    keyed = {(r["note"], r["variant"], r["seed"], r.get("vel", round(MF, 3))): r for r in old}
    keyed.update({(r["note"], r["variant"], r["seed"], r["vel"]): r for r in rows})
    path.write_text(json.dumps(list(keyed.values()), indent=1), encoding="utf-8", newline=NL)


TABLE_KEYS = ("b_cents", "b_cents_sd", "b_level_db", "b_level_sd_db", "b_top_db", "fall_ms",
              "near_min", "steepest_fall", "shut", "reed_min", "air_shut", "air_min",
              "coherence")  # fmt: skip


def _cell(xs: list[float]) -> str:
    if not xs:
        return ""
    med = round(float(np.median(xs)), 3)
    spread = xs[-1] - xs[0]
    return f"{med:g} ({xs[0]:g}..{xs[-1]:g})" if spread > max(0.15 * abs(med), 1.0) else f"{med:g}"


def table(a) -> None:
    """The screen's JSON as a markdown table per note: the players' rows (``targets.json``), then
    each variant's median over seeds (the range where the seeds spread) and the words."""
    rows = json.loads((OUT / a.src).read_text("utf-8"))
    tg = json.loads((OUT / "targets.json").read_text("utf-8"))
    vel = round(a.vel, 3)
    rows = [r for r in rows if r.get("vel", round(MF, 3)) == vel]
    hdr = ["variant", "speaks", *(k.removeprefix("b_") for k in TABLE_KEYS), "words"]
    out = []
    order = list(dict.fromkeys(r["variant"] for r in rows))
    for note in a.notes:
        out += ["", f"#### {note}", "", "| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
        dyn = "ff" if vel >= 0.99 else "mf"
        for who in (f"iowa_{dyn}", f"phil_{dyn}"):
            p = tg.get(note, {}).get(who)
            if p is None:
                continue
            cells = []
            for k in TABLE_KEYS:
                v = p.get({"b_top_db": "top"}.get(k, k))
                cells.append("" if v is None else str(v))
            out.append(f"| *{who}* | | " + " | ".join(cells) + " | |")
        for v in order:
            grp = [r for r in rows if r["note"] == note and r["variant"] == v]
            if not grp:
                continue
            ok = [r for r in grp if r.get("speaks")]
            cells = [_cell(sorted(r[k] for r in ok if r.get(k) is not None)) for k in TABLE_KEYS]
            words = sorted({w for r in ok for w in r.get("words", [])})
            out.append(f"| {v} | {len(ok)}/{len(grp)} | " + " | ".join(cells)
                       + f" | {' '.join(words)} |")  # fmt: skip
    text = NL.join(out)
    print(text)
    if a.md:
        (OUT / a.md).write_text(text + NL, encoding="utf-8", newline=NL)


# --- listening -----------------------------------------------------------------------------------


def listen(a) -> None:
    """-20 LUFS files of whole held notes: today's main oboe (``a_today``), each variant
    (``label=variant``, the label the file's name), Iowa and Philharmonia at the same dynamic, in
    ``listen/``."""
    from clarinet_depth import write_wav
    from oboe_blade import write_references

    lst = OUT / a.dir
    dyn = "ff" if a.vel >= 0.99 else "mf"
    for note in a.notes:
        tag = note.replace("#", "s")
        for spec in ["a_today=today", *a.variants]:
            label, _, v = spec.partition("=")
            out, _c, _s = ore.run(note, v, 1, a.vel, seconds=SECONDS)
            name = f"{tag}_{dyn}_{label}.wav"
            write_wav(lst / name, out["radiated"][int(0.05 * FS) :])
            print(f"  wrote {name}  ({v})", flush=True)
        write_references(lst, [note], dyns=(dyn,))


def low_phrases() -> dict:
    """The low halves of ``oboe_settle``'s listening phrases (the notes up to G4)."""
    from oboe_settle import LISTEN_SCALE, LISTEN_SLURRED

    scale = [list(LISTEN_SCALE[0][:5]) + [("G4", 0.8, "t")]]
    # the slurred half: C4 D4 E4 F4 E4 D4 C4, then the tongued A#3
    low = [n for n in LISTEN_SLURRED[0] if n[0] in ("C4", "D4", "E4", "F4")]
    slurred = [low[:4] + low[-3:] + [("A#3", 1.0, "t")]]
    return {"scale_tongued": scale, "phrase_slurred": slurred}


def phrases(a) -> None:
    """The low phrases at mf, the hooks on throughout (no ramp: a variant that can't speak shows
    it), control factors (``dm``, ``br``, ...) applied to the phrase's control arrays. The
    describer's words per note; -20 LUFS files in ``listen/``."""
    from clarinet_depth import write_wav
    from reed_phrases import schedule

    from tutti.woodwind import describe as ds

    lst = OUT / a.dir
    res = {}
    for pname, groups in low_phrases().items():
        ev, notes, _sw, seconds = schedule("oboe", groups, MF)
        for spec in ["a_today=today", *a.variants]:
            label, _, v = spec.partition("=")
            hooks, fac = ore.parse_variant(v)
            hooks.pop("RAMP_T", None)
            geo = od.main_oboe()
            ctl = od.perform(geo, ev, seconds, seed=a.seed)
            reed = geo.reed()
            n = ctl.mouth_pa.size
            factors = (
                ("dm", "damping_s", reed.damping_s),
                ("br", "mouth_pa", None),
                ("pm", "p_m_pa", reed.p_m_pa),
                ("fr", "reed_hz", reed.f_hz),
            )
            for key, attr, base in factors:
                if key in fac:
                    arr = getattr(ctl, attr)
                    if arr is None:
                        if base is None:
                            raise ValueError(f"{key}: no control array and no reed value")
                        arr = np.full(n, base)
                    setattr(ctl, attr, np.asarray(arr, float) * fac[key])
            keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
            if geo.smooth_s is not None:
                dr.SMOOTH_S = geo.smooth_s
            if geo.hole_viscous is not None:
                dr.HOLE_VISCOUS = geo.hole_viscous
            try:
                out = ore.edge_simulate(geo.bore(), ctl, reed, hooks)
            finally:
                dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
            x = out["radiated"]
            words = []
            for m, t0, t1, _kind in notes:
                d = ds.describe(x, FS, m, t0, t1)
                ws = sorted({s["word"] for s in d["segments"]})
                words.append(f"{ob.name_of(m)}:" + "/".join(ws))
            name = f"{pname}_mf_{label}.wav"
            write_wav(lst / name, x)
            res[f"{pname}/{label}"] = {"variant": v, "words": words}
            print(f"  {name}  ({v})  " + " ".join(words), flush=True)
    path = OUT / "phrases.json"
    old = json.loads(path.read_text("utf-8")) if path.exists() else {}
    old.update(res)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline=NL)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("targets")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p = sub.add_parser("screen")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p.add_argument("--variants", nargs="+", default=["today"])
    p.add_argument("--seeds", nargs="+", type=int, default=[1])
    p.add_argument("--vel", type=float, default=MF)
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="screen.json")
    p = sub.add_parser("table")
    p.add_argument("--src", default="screen.json")
    p.add_argument("--notes", nargs="+", default=list(NOTES))
    p.add_argument("--vel", type=float, default=MF)
    p.add_argument("--md", default="")
    p = sub.add_parser("listen")
    p.add_argument("--notes", nargs="+", default=list(KAZOO))
    p.add_argument("--variants", nargs="+", default=[])
    p.add_argument("--vel", type=float, default=MF)
    p.add_argument("--dir", default="listen")
    p = sub.add_parser("phrases")
    p.add_argument("--variants", nargs="+", default=[])
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--dir", default="listen")
    a = ap.parse_args()
    {"targets": targets, "screen": screen, "table": table, "listen": listen, "phrases": phrases}[
        a.cmd
    ](a)


if __name__ == "__main__":
    main()
