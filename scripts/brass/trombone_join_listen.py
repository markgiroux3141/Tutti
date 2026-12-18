"""The joins between partials by ear (docs/fable/TROMBONE_GAPS_FABLE.md "The order I would work
in", step 2): one question, may a lip slur at mf dip as far as a soft tongue?

A phrase whose every join is between partials among D4 to A4 (Fable's rule's scope: partials 5 to
8), D4 F4 G4 A4 G4 E4 G4 F4 D4, slurred and soft-tongued, at p and mf, played three ways with the
player's random part (``Habits()``, seed 1):

- ``today``: the player as it is (the practised reach, the slur's 30 % ease, 20 ms under the note
  going down, a soft tongue's ease bounded by the note's softest breath);
- ``r5``: Fable's rule R5 (docs/fable/trombone_gaps/a3_rules_more.json; design: found by playing):
  the lips 250 c past the note going up, 175 c under it going down at pp and p and 150 c from mp,
  no dwell, the air eased 0.8 and not bounded by the softest breath, the practised table off;
  ``Habits.lip_draw_room_cents`` 30;
- ``r5_06``: the same with the air eased 0.6.

The gesture is written on the player's controls in memory at each glide's own start, as
``a3_rules.py`` writes it on a two-note join; nothing of the player is edited. Every file at
-20 LUFS (``trombone_play.write``), at the listening point.

    .venv/Scripts/python.exe scripts/brass/trombone_join_listen.py [--workers 6]

-> reports/brass/trombone/player/joins_listen/ (<phrase>_<dyn>_<version>.wav, _plate, screen.json)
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

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import trombone_play as tpy  # noqa: E402

from tutti.brass import horn_player  # noqa: E402
from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_player as P  # noqa: E402
from tutti.brass import trombone_slide as ts  # noqa: E402
from tutti.brass import trumpet_player as tp  # noqa: E402
from tutti.brass.brass import FS_SIM  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

SUB = "joins_listen"
MELODY = ("D4", "F4", "G4", "A4", "G4", "E4", "G4", "F4", "D4")
NOTE_S, LAST_S, T0 = 0.6, 1.2, 0.15
DYNS = {"p": 0.2, "mf": 0.5}  # docs/fable/trombone_gaps/common.py's V
# (up reach c, down reach c by dynamic, ease); None: the player as it is
VERSIONS: dict[str, tuple | None] = {
    "today": None,
    "r5": (250.0, {"p": 175.0, "mf": 150.0}, 0.8),
    "r5_06": (250.0, {"p": 175.0, "mf": 150.0}, 0.6),
}
ROOM_C = 30.0  # R5's Habits.lip_draw_room_cents


def line(how: str, vel: float, ease: float | None) -> list[LineNote]:
    out = []
    for k, name in enumerate(MELODY):
        last = k == len(MELODY) - 1
        joined = k > 0
        own = ()
        if joined and ease is not None and how == "soft":
            own = (("leg_ease", float(ease)),)  # a3_rules.py's: the note's own, unbounded
        out.append(LineNote(tb.midi_of(name), T0 + k * NOTE_S, LAST_S if last else NOTE_S,
                            joined and how == "slur", vel,
                            art="leg" if joined and how == "soft" else "", own=own))  # fmt: skip
    return out


def take(args) -> dict:
    how, dyn, version = args
    rule = VERSIONS[version]
    vel = DYNS[dyn]
    h = P.Habits()
    seed = 1
    fol = P.follow()
    if rule is not None:
        ms = [tb.midi_of(n) for n in MELODY]
        pairs = {(fol.partial(a), fol.partial(b)) for a, b in zip(ms, ms[1:], strict=False)}
        zero = tuple((p0, p1, 0.0) for p0, p1 in sorted(pairs))
        h = replace(h, slur_practised=False, slur_up_pairs=zero, slur_down_pairs=zero,
                    lip_draw_room_cents=ROOM_C)  # fmt: skip
        if how == "slur":
            h = replace(h, slur_ease=rule[2])  # a3_rules.py's: every join here is between partials
    ln = line(how, vel, None if rule is None else rule[2])
    ctl, ext = P.controls(ln, None, h, seed)
    emb = P.embouchure(ln, h, seed, ctl.lip_hz.size)
    with P.playing():
        played = tp.timed(P.legato_line(ln, h), h, seed)
        hs = tp._note_habits(h, played, seed)
        gl = horn_player.glides(played, h, hs)
    if rule is not None:
        t = np.arange(ctl.lip_hz.size) / FS_SIM
        cents = np.zeros(t.size)
        for k in range(1, len(played)):
            if gl[k] is None:
                continue
            t0, slur, _kind = gl[k]
            up = played[k].midi > played[k - 1].midi
            reach = rule[0] if up else rule[1][dyn]
            t1 = t0 + slur
            cents += np.interp(t, [t0, t1, t1 + h.slur_settle_s],
                               [0.0, (1.0 if up else -1.0) * reach, 0.0],
                               left=0.0, right=0.0)  # fmt: skip
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents / 1200)
    out = ts.simulate(lab.ready(lab.GEO, None), ctl, lab.LIP, ext, nl=1.0, embouchure=emb)
    name = f"{how}_{dyn}_{version}"
    info = tpy.write(name, out["radiated"], SUB)
    info["notes"] = tpy.screen(out, ln)
    y = np.asarray(out["radiated"], float)
    info["joins"] = [dict(join_at(y, played[k].onset_s), to=tb.name_of(played[k].midi))
                     for k in range(1, len(played))]  # fmt: skip
    return info


def join_at(y: np.ndarray, tc: float) -> dict:
    """The join at ``tc`` as Lisboa et al. read a legato transition (``trombone_play.joins``'s
    lines, for slurred and soft-tongued notes alike: docs/fable/trombone_gaps/a3_rules.py's)."""
    t, r = tpy.rms_curve(y)
    lv0 = float(np.median(r[(t > tc - 0.25) & (t < tc - 0.1)]))
    lv1 = float(np.median(r[(t > tc + 0.1) & (t < tc + 0.25)]))
    iw = np.flatnonzero((t > tc - 0.08) & (t < tc + 0.1))
    imin = iw[int(np.argmin(r[iw]))]
    ib = imin
    while ib > 0 and r[ib] < 0.9 * lv0 and t[ib] > tc - 0.2:
        ib -= 1
    ie = imin
    while ie < r.size - 1 and r[ie] < 0.9 * lv1 and t[ie] < tc + 0.2:
        ie += 1
    if ie <= ib + 1 or min(lv0, lv1) <= 0:
        return {}
    seg = r[ib : ie + 1]
    line_ = np.linspace(r[ib], r[ie], seg.size)
    return {"dur_ms": round(1e3 * (t[ie] - t[ib]), 1),
            "ei": round(float(np.sum(np.minimum(seg, line_)) / np.sum(line_)), 3),
            "dip_db": round(20 * math.log10(max(r[imin], 1e-12) / min(lv0, lv1)), 1)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    lab.ready(lab.GEO, None)
    jobs = [(how, d, v) for how in ("slur", "soft") for d in DYNS for v in VERSIONS]
    with ProcessPoolExecutor(a.workers) as ex:
        infos = list(ex.map(take, jobs, chunksize=1))
    for info in infos:
        cs = []
        for r in info["notes"]:
            c = r.get("acf_cents") if r.get("acf_cents") is not None else r["cents"]
            cs.append(None if c is None else round(c))
        js = [j for j in info["joins"] if "ei" in j]
        ei = np.median([j["ei"] for j in js]) if js else float("nan")
        dip = np.median([j["dip_db"] for j in js]) if js else float("nan")
        dur = np.median([j["dur_ms"] for j in js]) if js else float("nan")
        off = sum(1 for c in cs if c is None or abs(c) > 25)
        print(f"{info['take']:16s} off {off}  cents {cs}")
        print(f"{'':16s} joins {len(js)}: EI {ei:.2f} (Lisboa 0.59), dip {dip:.1f} dB,"
              f" {dur:.0f} ms (Lisboa 98)")  # fmt: skip
    f = tpy.OUT / SUB / "screen.json"
    f.write_text(json.dumps({"lip": lab.LIP_NAME, "point": lab.POINT, "takes": infos}, indent=1),
                 encoding="utf-8", newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
