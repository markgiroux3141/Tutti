"""Gap A, check 3: a rule set for the joined notes, played over the handoff's 76 joins.

The joins and dynamics are ``scripts/brass/trombone_play.py``'s (``JOINS`` x ``JOIN_DYNS``: the
first answer's pairs, tongued, slurred and soft-tongued, at pp, p, mp, mf), on the placed fit,
steepened bore, with nothing random (seed 0, ``trombone_player.PLAIN``) and with the player's
random part (seeds 1-3, ``Habits()``). A rule set changes, in memory only:

- the lips' gesture of a slur between partials (``up`` / ``down``) and of a soft-tongued join
  between partials (``leg_up`` / ``leg_down``): (reach c, dwell s, ease); the player's own reach
  is switched off for the pair and the gesture written on its controls at the glide's own start
  (``horn_player.glides``): to the reach over the slur's time, held for the dwell, back over the
  settle. ``ease`` None keeps the player's own (a slur's 0.3; a soft tongue's 0.8 bounded by the
  note's softest breath); a dict gives it by dynamic;
- ``habits``: fields of ``trombone_player.Habits`` (the random part's bounds).

``today`` changes nothing and must give the stored joins (player/joins_today.json).

Read: the arriving note's period 0.18-0.54 s in (lands within 30 c), and the join as Lisboa et
al. measured a legato transition (``trombone_play.joins``'s lines: the RMS curve's dip between
the two notes, its duration and energy index), on the sound at the listening point.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/a3_rules.py --rule today --check
    .venv/Scripts/python.exe docs/fable/trombone_gaps/a3_rules.py --rule R1 [--seeds 3]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
from common import (
    FS_SIM,
    HERE,
    LAND_C,
    ROOT,
    LineNote,
    P,
    V,
    acf_cents,
    hz,
    lab,
    load,
    run,
    save,
    tb,
)

sys.path.insert(0, str(ROOT / "scripts" / "brass"))
import trombone_play as tpy  # noqa: E402

from tutti.brass import horn_player  # noqa: E402
from tutti.brass import trumpet_player as tp  # noqa: E402

T0, NOTE_S = 0.15, 0.6
T1 = T0 + NOTE_S

# name -> the rule set (see the module's text). Every size is design: found by playing
# (a1_gesture.py's grids, a2_draws.py's draws), none measured on a trombonist.
RULES: dict[str, dict] = {
    "today": {},
}


def rule_file() -> dict:
    """Rule sets added without editing this file while a batch runs (a3_rules_more.json)."""
    f = HERE / "a3_rules_more.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def by_dyn(v, dyn: str):
    return v[dyn] if isinstance(v, dict) else v


def join_measure(y: np.ndarray, tc: float) -> dict:
    """The join at ``tc`` as ``trombone_play.joins`` reads a legato transition."""
    t, r = tpy.rms_curve(y)
    m = (t > tc - 0.25) & (t < tc - 0.1)
    n2 = (t > tc + 0.1) & (t < tc + 0.25)
    lv0, lv1 = float(np.median(r[m])), float(np.median(r[n2]))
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


def take(args) -> dict:
    name, a, b, how, dyn, seed = args
    rule = {**RULES, **rule_file()}[name]
    ma, mb = tb.midi_of(a), tb.midi_of(b)
    fol = P.follow()
    p0, p1 = fol.partial(ma), fol.partial(mb)
    up = mb > ma
    h = P.PLAIN if seed == 0 else P.Habits()
    if rule.get("habits"):
        h = replace(h, **rule["habits"])
    kind = None
    if p0 != p1 and how in ("s", "leg"):
        kind = ("leg_" if how == "leg" else "") + ("up" if up else "down")
    g = rule.get(kind) if kind else None
    own = ()
    if g is not None:
        reach, dwell, ease = by_dyn(g[0], dyn), by_dyn(g[1], dyn), by_dyn(g[2], dyn)
        h = replace(h, slur_practised=False, slur_up_pairs=((p0, p1, 0.0),),
                    slur_down_pairs=((p0, p1, 0.0),))  # fmt: skip
        if ease is not None and how == "leg":
            own = (("leg_ease", float(ease)),)
        elif ease is not None:
            h = replace(h, slur_ease=float(ease))
    ln = [LineNote(ma, T0, NOTE_S, False, V[dyn]),
          LineNote(mb, T1, NOTE_S, how == "s", V[dyn], art="leg" if how == "leg" else "",
                   own=own)]  # fmt: skip
    s = max(seed, 1)
    ctl, ext = P.controls(ln, None, h, s)
    emb = P.embouchure(ln, h, s, ctl.lip_hz.size)
    with P.playing():
        played = tp.timed(P.legato_line(ln, h), h, s)
        hs = tp._note_habits(h, played, s)
        gl = horn_player.glides(played, h, hs)
    if g is not None and gl[1] is not None:
        t0, slur, _kind = gl[1]
        t = np.arange(ctl.lip_hz.size) / FS_SIM
        sign = 1.0 if up else -1.0
        t1 = t0 + slur
        cents = np.interp(t, [t0, t1, t1 + dwell, t1 + dwell + h.slur_settle_s],
                          [0.0, sign * reach, sign * reach, 0.0], left=0.0, right=0.0)  # fmt: skip
        ctl.lip_hz = ctl.lip_hz * 2 ** (cents / 1200)
    out = run(ctl, ext, emb)
    x = np.asarray(out["mouthpiece"], float)
    c1 = acf_cents(x, hz(mb), T1 + 0.18, T1 + 0.54)
    row = {"rule": name, "from": a, "to": b, "how": how, "dyn": dyn, "seed": seed,
           "first": acf_cents(x, hz(ma), 0.33, 0.66), "cents": c1,
           "lands": c1 is not None and abs(c1) <= LAND_C, "kind": kind}  # fmt: skip
    if how != "t":
        row.update(join_measure(np.asarray(out["radiated"], float), played[1].onset_s))
    return row


def show(name: str, rows: list[dict], seeds: int) -> None:
    mine = [r for r in rows if r["rule"] == name]
    for a, b, how in tpy.JOINS:
        got = []
        for d in tpy.JOIN_DYNS:
            key = (a, b, how, d)
            rs = sorted((r for r in mine if (r["from"], r["to"], r["how"], r["dyn"]) == key),
                        key=lambda r: r["seed"])  # fmt: skip
            got.append(f"{d}:" + ",".join("-" if r["cents"] is None else f"{r['cents']:+.0f}"
                                          for r in rs))  # fmt: skip
        print(f"{a:>3s} -> {b:<3s} {how:3s}  " + "  ".join(got))
    for s_ in range(seeds + 1):
        rs = [r for r in mine if r["seed"] == s_]
        if rs:
            print(f"{'nothing random' if s_ == 0 else f'seed {s_}'}: "
                  f"{sum(r['lands'] for r in rs)} of {len(rs)} land")  # fmt: skip
    for how in ("s", "leg"):
        rs = [r for r in mine if r["how"] == how and r["seed"] == 0 and r["lands"] and "ei" in r]
        if rs:
            what = "slurs" if how == "s" else "soft-tongued joins"
            print(f"the {what} that land, nothing random:"
                  f" dip {np.median([r['dip_db'] for r in rs]):.1f} dB (median), transition"
                  f" {np.median([r['dur_ms'] for r in rs]):.0f} ms, energy index"
                  f" {np.median([r['ei'] for r in rs]):.2f}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rule", default="today")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--check", action="store_true",
                    help="today's rule on ten stored joins (player/joins_today.json)")  # fmt: skip
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    f = HERE / "a3_rules.json"
    old = {(r["rule"], r["from"], r["to"], r["how"], r["dyn"], r["seed"]): r
           for r in (load("a3_rules") if f.exists() else [])}  # fmt: skip
    if a.check:
        stored = json.loads(
            (ROOT / "reports/brass/trombone/player/joins_today.json").read_text("utf-8")
        )["rows"]
        pick = stored[5::31][:10]
        lab.ready(lab.GEO, "power")
        with ProcessPoolExecutor(a.workers) as ex:
            got = list(ex.map(take, [("today", r["from"], r["to"], r["how"], r["dyn"], r["seed"])
                                     for r in pick], chunksize=1))  # fmt: skip
        for r, g in zip(pick, got, strict=True):
            print(f"{r['from']:>3s} -> {r['to']:<3s} {r['how']:3s} {r['dyn']:2s} seed {r['seed']}:"
                  f" stored {r['cents']}, here {g['cents']}")  # fmt: skip
        return
    if not a.show:
        jobs = [(a.rule, x, y, how, d, s) for x, y, how in tpy.JOINS for d in tpy.JOIN_DYNS
                for s in range(a.seeds + 1) if (a.rule, x, y, how, d, s) not in old]  # fmt: skip
        print(f"{len(jobs)} takes on {a.workers} workers, rule {a.rule}", flush=True)
        lab.ready(lab.GEO, "power")
        with ProcessPoolExecutor(a.workers) as ex:
            for n, r in enumerate(ex.map(take, jobs, chunksize=1), 1):
                old[(r["rule"], r["from"], r["to"], r["how"], r["dyn"], r["seed"])] = r
                if n % 40 == 0:
                    print(f"{n} of {len(jobs)}", flush=True)
                    save("a3_rules", list(old.values()))
        save("a3_rules", list(old.values()))
    show(a.rule, list(old.values()), a.seeds)


if __name__ == "__main__":
    main()
