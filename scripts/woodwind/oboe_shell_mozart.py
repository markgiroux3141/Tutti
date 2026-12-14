# ruff: noqa: E501  (the tables' prints)
"""Mozart's K. 314 passages on the oboe's deep reed (docs/woodwind/OBOE_DEEP_REED_PLAN.md): the
same played notes as ``oboe_mozart_k314.py`` (its articulation, lengths, trills, graces and
dynamics), performed by the deep reed's player (``oboe_shell_live``): every note on its practised
path, a tongued note started on a mapped start and moved to its dynamic, a slur with the oboe's
own fingers, the tongue stopping a note that is not slurred on, the breath let down in rests, the
dynamic inside a note followed along the path, a breath vibrato on the long notes.

    uv run python scripts/woodwind/oboe_shell_mozart.py [--passages 39-47 ...] [--draws N]

Writes reports/woodwind/oboe/deep_reed/mozart/ (dry + plate at -20 LUFS, spectrograms, rows.json,
README.txt); today's oboe's takes of the same passages are in reports/woodwind/mozart_k314/.
Nothing here is the instrument's default.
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
import oboe_shell_play as osp  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import audit, study  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402

DIR = "oboe/deep_reed/mozart"
LEAD_S = 0.06  # the take's lead-in before the first note
KEY_LEAD_S = 0.03  # a tongued note's fingers are set this long before it (under the tongue)
REST_S = 0.25  # a longer silence: the breath is let down and raised again
# The score's velocity as the player's dynamic. design: chosen (the lip law the velocities were
# written for has most of its dB under velocity 0.3: a concave map; the ear's to move).
VEL_GAMMA = 0.5
SAMPLE_S = 0.04  # the dynamic inside a note is followed at this step


def dyn_of(vel):
    return np.clip(vel, 0.0, 1.0) ** VEL_GAMMA


def _move(tr: list, ta: float, tb: float, value: float) -> None:
    """The track holds its value to ``ta`` and reaches ``value`` at ``tb`` (never before its last
    point: fast notes' moves follow one another)."""
    ta = max(ta, tr[-1][0] + 1e-4)
    tr += [(ta, tr[-1][1]), (max(tb, ta + 1e-3), value)]


def score_spec(
    name: str, passage: str, tube: str = osl.TUBE, draw: int = 0, vib: bool = True
) -> dict:
    """The passage as a take's tracks. Returns {"missing": [...]} if a note has no path."""
    played = omk.perform(False, passage)
    shaped = omk.shapes(played, passage)
    laws = {p.midi: osl.law(ob.name_of(p.midi)) for p in played}
    missing = sorted(ob.name_of(m) for m, lw in laws.items() if lw is None)
    if missing:
        return {"name": name, "missing": missing}
    shift = LEAD_S - played[0].t_s
    touch = osp.TONGUE_TOUCH
    g = common.rng(1 + draw, f"oboe_shell_mozart:vibrato:{passage}")
    notes, items, vibs = [], [], []
    lip, pad = [], []
    breath, tongue = [(0.0, 0.0)], [(0.0, 0.0)]
    last = None  # the embouchure the note before ends on
    tongue_on = False  # the tongue is on the reed (a stop)
    prev_stop = 0.0
    t_end = 0.0
    for k, p in enumerate(played):
        lw, sh = laws[p.midi], shaped[k]
        t = p.t_s + shift
        tongued = k == 0 or not p.slurred_in
        nxt = played[k + 1] if k + 1 < len(played) else None
        slur_on = nxt is not None and nxt.slurred_in
        t_end = (nxt.t_s + shift) if slur_on else t + p.dur_s
        d0 = float(osl.frac(lw, dyn_of(p.vel)))
        if tongued:
            dk, (f, pm, x), acc = osl.knot(lw, d0)
        else:
            dk, (f, pm, x), acc = d0, osl.at(lw, d0), 0.0
        notes.append(
            (
                ob.name_of(p.midi),
                0.0 if k == 0 else (max(t - KEY_LEAD_S, prev_stop + 0.005) if tongued else t),
            )
        )
        if tongued:
            if last is None:
                lip.append((0.0, f))
                pad.append((0.0, x))
            else:  # the embouchure is set under the tongue
                _move(lip, t - 0.02, t, f)
                _move(pad, t - 0.02, t, x)
            _move(breath, t - 0.02, t, pm * (1 + acc))
            if not tongue_on:
                tongue += [(t - osl.TOUCH_S - osl.STOP_ON_S, 0.0), (t - osl.TOUCH_S, touch)]
            tongue += [(t + 0.002, touch), (t + 0.002 + osp.TONGUE_MOVE_S, 0.0)]
            tongue_on = False
            breath += osl._accented(pm, acc, t + 0.002)
        else:  # a slur: the embouchure moves with the fingers, the pad's place more slowly
            _move(lip, t - osl.MOVE_S / 2, t + osl.MOVE_S / 2, f)
            _move(breath, t - osl.MOVE_S / 2, t + osl.MOVE_S / 2, pm)
            _move(pad, t - osl.PAD_MOVE_S / 2, t + osl.PAD_MOVE_S / 2, x)
        last = (f, pm, x)
        dur = t_end - t
        if dur >= osl.PLACE_MIN_S:  # the dynamic inside the note, along its path
            ts = np.arange(t + osl.PLACE_AT_S, t_end - 0.05, SAMPLE_S)
            want = osl.frac(lw, dyn_of(np.interp(ts - shift, sh.knots_t, sh.knots_v)))
            w = 0.5 - 0.5 * np.cos(
                math.pi * np.clip((ts - t - osl.PLACE_AT_S) / osl.PLACE_S, 0.0, 1.0)
            )
            for tu, du in zip(ts, dk + (want - dk) * w, strict=True):
                last = osl.at(lw, float(du))
                lip.append((float(tu), last[0]))
                breath.append((float(tu), last[1]))
                pad.append((float(tu), last[2]))
            if vib and dur >= osl.VIB_MIN_NOTE_S:
                vibs.append(
                    (t, t_end, float(osl.VIB_RATE_HZ * (1 + osl.VIB_RATE_SD * g.standard_normal())))
                )
        items.append({"note": ob.name_of(p.midi), "t_s": t, "end_s": t_end, "tongued": tongued,
                      "vel": p.vel, "bar": p.bar})  # fmt: skip
        if not slur_on:  # the tongue stops the note
            tongue += [(t_end, 0.0), (t_end + osl.STOP_ON_S, touch)]
            tongue_on = True
            prev_stop = t_end
            gap = math.inf if nxt is None else nxt.t_s + shift - t_end
            if gap > REST_S:
                _move(breath, t_end + 0.02, t_end + 0.10, 0.0)
    tracks = {"lip": lip, "breath": breath, "tongue": tongue, "pad": pad}
    for key, tr in tracks.items():
        if any(b[0] < a[0] - 1e-9 for a, b in zip(tr, tr[1:], strict=False)):
            raise ValueError(f"{name}: the {key} track goes back in time")
    variant, pad_track = osl._pad_of(pad)
    return {"name": name, "notes": notes, "dur_s": t_end + 0.3, "tube": tube, "variant": variant,
            "draw": draw, "lip": lip, "breath": breath, "tongue": tongue, "pad": pad_track,
            "vibrato": vibs, "items": items}  # fmt: skip


def judge(x: np.ndarray, items: list[dict]) -> list[dict]:
    """Per note of 0.12 s and longer: the share of its frames that are the note, its cents."""
    rows = []
    for it in items:
        if it["end_s"] - it["t_s"] < 0.12:
            continue
        m = ob.midi_of(it["note"])
        tr = audit.track(x, common.FS, m, it["t_s"] + 0.04, it["end_s"] - 0.02)
        lab = list(tr.label)
        c = np.asarray(tr.cents)[np.isfinite(tr.cents)]
        rows.append(it | {"share": lab.count("note") / max(len(lab), 1),
                          "cents": float(np.median(c)) if c.size else None,
                          "state": max(set(lab), key=lab.count) if lab else "none"})  # fmt: skip
    return rows


def _job(args: tuple) -> dict:
    passage, draw = args
    name = f"k314_b{passage}_deep{'' if not draw else f'_take{draw + 1}'}"
    spec = score_spec(name, passage, draw=draw)
    if "missing" in spec:
        return {"name": name, "passage": passage, "missing": spec["missing"]}
    r = osl.take(spec)
    x = np.asarray(r["radiated"], float)
    rows = judge(x, spec["items"])
    done = common.finish(DIR, name, x, root=study.ROOT)
    return {"name": name, "passage": passage, "draw": draw, "elapsed_s": r["elapsed_s"], "dur_s": spec["dur_s"],
            "notes": len(spec["items"]), "pad_moves": spec["pad"] is not None, "judged": rows, "finish": done}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--passages", nargs="+", default=["39-47", "32-47", "82-90"])
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    jobs = [(ps, d) for ps in a.passages for d in range(a.draws)]
    with ProcessPoolExecutor(min(a.jobs, len(jobs))) as ex:
        res = list(ex.map(_job, jobs))
    out = study.ROOT / DIR
    out.mkdir(parents=True, exist_ok=True)
    lines = [f"Mozart K. 314 on the oboe's deep reed (tube {osl.TUBE}, map {osl.MAP}; oboe_shell_mozart.py). "
             "Dry and plate at -20 LUFS. Today's oboe: reports/woodwind/mozart_k314/.", ""]  # fmt: skip
    for r in res:
        if "missing" in r:
            lines.append(f"{r['name']}: not rendered, no path for {' '.join(r['missing'])}")
            continue
        j = r["judged"]
        bad = [n for n in j if n["cents"] is None or abs(n["cents"]) > 15 or n["share"] < 0.8]
        cs = [abs(n["cents"]) for n in j if n["cents"] is not None]
        lines.append(f"{r['name']}.wav: {r['notes']} notes, {r['dur_s']:.1f} s ({r['elapsed_s']:.0f} s to play); of the {len(j)} notes of 0.12 s "
                     f"and longer {len(j) - len(bad)} on pitch (15 c, 0.8 of the frames), |cents| median {np.median(cs):.0f}")  # fmt: skip
        for n in bad:
            lines.append(f"    bar {n['bar']} {n['note']} at {n['t_s']:.2f} s ({'tongued' if n['tongued'] else 'slurred'}, {n['end_s'] - n['t_s']:.2f} s): "
                         f"{n['state']}, {'-' if n['cents'] is None else format(n['cents'], '+.0f')} c, share {n['share']:.2f}")  # fmt: skip
    text = "\n".join(lines) + "\n"
    print(text)
    (out / "README.txt").write_text(text, encoding="utf-8", newline="\n")
    (out / "rows.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
