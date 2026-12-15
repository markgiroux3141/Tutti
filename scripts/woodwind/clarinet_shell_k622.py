# ruff: noqa: E501  (the tables' prints)
"""K. 622 on the clarinet's shell reed beside today's clarinet: the same take played twice
(docs/woodwind/CLARINET_DEEP_REED_PLAN.md, the quick test: C-010 on).

The take is today's player's: the notes, the fingers, the tongue, the breath's shape. Only two
things differ on the shell reed:

- the reed (``clarinet_shell_play.simulate``);
- the breath's size per note. The shell reed needs more breath than today's for the same level
  (most in the low clarion), so each note's breath is carried over by level: today's level at
  today's breath, then the shell reed's breath for that level (``levels``: held notes over a
  ladder of breaths on both reeds; ``to_shell``). Where the shell reed cannot play as softly as
  today's, it plays its softest (the table says where).

    uv run python scripts/woodwind/clarinet_shell_k622.py levels [--jobs 8]
    uv run python scripts/woodwind/clarinet_shell_k622.py show
    uv run python scripts/woodwind/clarinet_shell_k622.py practise       # the shell reed's breath starts
    uv run python scripts/woodwind/clarinet_shell_k622.py rehearse       # ... inside each passage
    uv run python scripts/woodwind/clarinet_shell_k622.py render [--only II_b1-8] [--seeds 1]
    uv run python scripts/woodwind/clarinet_shell_k622.py attacks        # tongued starts, both reeds
    uv run python scripts/woodwind/clarinet_shell_k622.py tone           # held notes against Iowa's
    uv run python scripts/woodwind/clarinet_shell_k622.py held           # held notes, both reeds, to hear

The order matters: ``levels`` before everything, ``practise`` then ``rehearse`` before ``render``
(the gentle takes read leads.json and starts.json).

Writes reports/woodwind/clarinet/deep_reed/shell/levels.json, attacks.json, tone.json and
reports/woodwind/mozart_k622/shell/ (k622_<passage>_<gentle|printed>_<today|shell>.wav and
held_<note>_*.wav at -20 LUFS with _plate versions, leads.json, starts.json, screen.json).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import clarinet_k622_gentle as g  # noqa: E402
import clarinet_mozart_k622 as k  # noqa: E402
import clarinet_shell_play as csp  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, audit  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402

FS = air.FS_SIM
LEVELS = csp.OUT / "levels.json"
OUT = ROOT / "reports/woodwind/mozart_k622"
SHELL_LEADS = OUT / "shell" / "leads.json"
# the shell reed's starts practised inside each passage: per take, per phrase, seconds added to
# the breath's lead (``rehearse``; a start from silence alone lands up to 230 ms off in context)
SHELL_STARTS = OUT / "shell" / "starts.json"
REHEARSALS = 3
PASSAGES = ("II_b1-8", "I_b57-64", "I_b134-140")
BREATHS_KPA = tuple(round(1.8 + 0.2 * i, 1) for i in range(21))  # 1.8 .. 5.8
DRAWS = 2
GROW_DB = 1.5
WEAK_DB = -20.0  # a note whose loudest held level on today's clarinet is under this never spoke
SWITCH_S = air.LEGATO_BREATH_S  # a note's breath table gives way to the next one's over this


def passage_midis(keys=PASSAGES) -> list[int]:
    out: set[int] = set()
    for key in keys:
        k.SWELLS = False
        out |= {p.midi for p in k.perform(key)}
    return sorted(out)


def held_at(midi: int, pm_pa: float, dur_s: float = 1.0, seed: int = 1):
    """A tongued held note at a breath of ``pm_pa`` in its body (the player's start and noise)."""
    ctl = csp.held(midi, 0.25, dur_s, seed)
    body = float(np.median(ctl.mouth_pa[int(0.3 * FS) : int(0.9 * dur_s * FS)]))
    return replace(ctl, mouth_pa=ctl.mouth_pa * (pm_pa / body))


def _level_job(a: tuple) -> dict:
    midi, kpa, which, draw = a
    ctl = held_at(midi, kpa * 1e3)
    try:
        if which == "today":
            out = cl.simulate(cl.tune(verbose=False), ctl)
        else:
            out = csp.simulate(csp.geometry(), ctl, None, draw)
    except Exception as exc:  # noqa: BLE001
        return {"midi": midi, "kpa": kpa, "reed": which, "draw": draw, "error": repr(exc)[:160]}
    r = csp.judge(out, midi, 1.0)
    return {"midi": midi, "kpa": kpa, "reed": which, "draw": draw} | {
        x: r.get(x) for x in ("state", "cents", "level_db", "grow_db", "speak_ms", "bands_db")
    }


def levels(midis: list[int], jobs: int) -> None:
    csp.build()
    cl.tune(verbose=False)
    jobs_ = []
    for m in midis:
        for p in BREATHS_KPA:
            jobs_.append((m, p, "today", 0))
            jobs_ += [(m, p, "shell", d) for d in range(DRAWS)]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_level_job, jobs_, chunksize=4))
    old = json.loads(LEVELS.read_text(encoding="utf-8"))["rows"] if LEVELS.exists() else []
    keep = [r for r in old if r["midi"] not in set(midis)]
    LEVELS.write_text(json.dumps({"emb": csp.EMB, "pad": csp.PAD, "rows": keep + rows}, indent=1),
                      encoding="utf-8", newline="\n")  # fmt: skip
    print(f"{len(rows)} runs, {time.perf_counter() - t0:.0f} s -> {LEVELS.relative_to(ROOT)}")


def _speaks(r: dict) -> bool:
    return r.get("state") == "note" and abs(r.get("grow_db") or 9.0) < GROW_DB


_TABLE: dict | None = None


def table() -> dict:
    """Per note: the ladder, today's level on it and the shell reed's (NaN where the note does
    not sound whole on every draw), the shell reed's pitch."""
    global _TABLE
    if _TABLE is None:
        rows = json.loads(LEVELS.read_text(encoding="utf-8"))["rows"]
        out: dict = {}
        for m in sorted({r["midi"] for r in rows}):
            ps = sorted({r["kpa"] for r in rows if r["midi"] == m})
            lt, ls, cs, ct = [], [], [], []
            for p in ps:
                t = [r for r in rows if r["midi"] == m and r["kpa"] == p and r["reed"] == "today"]
                s = [r for r in rows if r["midi"] == m and r["kpa"] == p and r["reed"] == "shell"]
                lt.append(t[0]["level_db"] if t and _speaks(t[0]) else math.nan)
                ct.append(t[0]["cents"] if t and _speaks(t[0]) else math.nan)
                ok = bool(s) and all(_speaks(r) for r in s)
                ls.append(float(np.mean([r["level_db"] for r in s])) if ok else math.nan)
                cs.append(float(np.mean([r["cents"] for r in s])) if ok else math.nan)
            out[m] = {"kpa": np.array(ps), "today": np.array(lt), "shell": np.array(ls),
                      "cents": np.array(cs), "cents_today": np.array(ct)}  # fmt: skip
        _TABLE = out
    return _TABLE


def _run(v: np.ndarray) -> tuple[int, int]:
    """The longest run of sounding cells (first, last index)."""
    ok = np.isfinite(v)
    best, i = (0, -1), 0
    while i < ok.size:
        if ok[i]:
            j = i
            while j + 1 < ok.size and ok[j + 1]:
                j += 1
            if j - i > best[1] - best[0]:
                best = (i, j)
            i = j + 1
        else:
            i += 1
    return best


def curve(midi: int) -> dict:
    """The breath's carry-over for one note: knots (today's Pa -> the shell reed's Pa) and what
    the shell reed cannot reach."""
    tb = table()
    m = min(tb, key=lambda x: abs(x - midi))  # a note off the table: its neighbour's
    t = tb[m]
    p = t["kpa"] * 1e3
    today = t["today"]
    if not np.any(today > WEAK_DB):  # today's written B4 does not speak inside a 1 s note (the
        # known lower vent): its dynamics are read from the next note up that does
        up = next((x for x in sorted(tb) if x > m and np.any(tb[x]["today"] > WEAK_DB)), None)
        if up is not None:
            today = tb[up]["today"]
    a0, a1 = _run(today)
    b0, b1 = _run(t["shell"])
    if a1 < a0 or b1 < b0:
        return {"midi": m, "x": np.array([0.0, 1e4]), "y": np.array([0.0, 1e4]), "none": True}
    t = t | {"today": today}
    ls = np.maximum.accumulate(t["shell"][b0 : b1 + 1])
    ps = p[b0 : b1 + 1]
    xs, ys = [0.0], [0.0]
    for i in range(a0, a1 + 1):
        lv = t["today"][i]
        y = float(np.interp(lv, ls, ps)) if ls[-1] > ls[0] else float(ps[0])
        xs.append(float(p[i]))
        ys.append(y)
    ys = list(np.maximum.accumulate(ys))
    # beyond today's ladder: the last knot's ratio
    xs.append(1.2e4)
    ys.append(ys[-1] * 1.2e4 / xs[-2])
    return {"midi": m, "x": np.array(xs), "y": np.array(ys), "none": False,
            "soft_short_db": float(ls[0] - t["today"][a0]), "loud_short_db": float(t["today"][a1] - ls[-1]),
            "today_kpa": (float(p[a0] / 1e3), float(p[a1] / 1e3)), "shell_kpa": (float(ps[0] / 1e3), float(ps[-1] / 1e3)),
            "today_db": (float(t["today"][a0]), float(t["today"][a1])), "shell_db": (float(ls[0]), float(ls[-1]))}  # fmt: skip


def to_shell(ctl, notes: list[tuple[int, float]]):
    """The take's breath carried to the shell reed: each sample through its note's curve
    (``notes``: (midi, the time its key goes down), in order), crossfaded at each key."""
    n = ctl.mouth_pa.size
    t = np.arange(n) / FS
    pm = np.asarray(ctl.mouth_pa, float)
    out = np.zeros(n)
    wsum = np.zeros(n)
    notes = sorted(notes, key=lambda x: x[1])
    for i, (m, t_on) in enumerate(notes):
        t_next = notes[i + 1][1] if i + 1 < len(notes) else math.inf
        w = np.clip((t - (t_on - SWITCH_S / 2)) / SWITCH_S, 0, 1) if i else np.ones(n)
        if math.isfinite(t_next):
            w = w * (1 - np.clip((t - (t_next - SWITCH_S / 2)) / SWITCH_S, 0, 1))
        sel = w > 0
        c = curve(m)
        out[sel] += w[sel] * np.interp(pm[sel], c["x"], c["y"])
        wsum[sel] += w[sel]
    out = np.where(wsum > 0, out / np.maximum(wsum, 1e-12), pm)
    return replace(ctl, mouth_pa=out)


def show() -> None:
    tb = table()
    print(
        "written | today: kPa range, level dB range | shell: kPa range, level dB range | soft end short dB, "
        "loud end short dB | shell cents (soft .. loud) | today cents"
    )
    for m in tb:
        c = curve(m)
        w = cl.name_of(m + cl.WRITTEN_SHIFT)
        if c["none"]:
            print(f"{w:5s}   | no sounding run on one of the reeds")
            continue
        t = tb[m]
        cs = t["cents"][np.isfinite(t["cents"])]
        ct = t["cents_today"][np.isfinite(t["cents_today"])]
        print(f"{w:5s}   | {c['today_kpa'][0]:.1f}-{c['today_kpa'][1]:.1f}  {c['today_db'][0]:6.1f} .. {c['today_db'][1]:6.1f} | "
              f"{c['shell_kpa'][0]:.1f}-{c['shell_kpa'][1]:.1f}  {c['shell_db'][0]:6.1f} .. {c['shell_db'][1]:6.1f} | "
              f"{max(c['soft_short_db'], 0):5.1f} {max(c['loud_short_db'], 0):5.1f} | {cs[0]:+4.0f} .. {cs[-1]:+4.0f} (median {np.median(cs):+4.0f}) | "
              f"{np.median(ct):+4.0f}")  # fmt: skip


# --- the takes -------------------------------------------------------------------------------


def _screen(out: dict, played: list, slurs: list[list]) -> dict:
    y = csp.to48(np.asarray(out["radiated"], float))
    notes = [(p.midi, p.t_s, p.t_s + p.dur_s) for p in played if p.dur_s > 0.08]
    aud = audit.audit(out["radiated"], FS, notes)
    summary = audit.summary(aud)
    faulted = [{"written": cl.name_of(r["midi"] + cl.WRITTEN_SHIFT), "t0_s": r["t0_s"],
                "faults": list(audit.faults(r)), "excursions": r.get("excursions")}
               for r in aud if r.get("frames") and (r["breaks"] > 0 or audit.faults(r))]  # fmt: skip
    rows = k.check(played, out["mouthpiece"])
    env = g.envelope(y, common.FS, min(air.hz(p.midi) for p in played))
    js = g.joins(env, common.FS, slurs)
    return {"y": y, "rows": rows, "summary": summary, "joins": js, "env": env, "faulted": faulted}


def _starts() -> dict[str, list[float]]:
    if not SHELL_STARTS.exists():
        return {}
    return json.loads(SHELL_STARTS.read_text(encoding="utf-8"))


def _moved(phr: list, leads: list[float], fix: list[float]) -> list[float]:
    """The phrases' leads with the rehearsed corrections, each kept inside the silence before
    its phrase."""
    out, prev_end = [], None
    for ph, lead, d in zip(phr, leads, fix, strict=True):
        room = 10.0 if prev_end is None else ph[0].t_s - prev_end - 0.02 - g.FINGERS_AHEAD_S
        out.append(min(max(lead + d, 0.05), max(room, 0.05)))
        prev_end = ph[-1].t_s + ph[-1].dur_s
    return out


def rehearse(jobs: int) -> None:
    """The gentle takes on the shell reed played REHEARSALS times, each start's lead moved by how
    late it spoke the time before; the pass whose starts are nearest their beats in sum is kept."""
    want = [(key, "gentle", "shell", 1) for key in PASSAGES]
    fix: dict[str, list[float]] = {}
    best: dict[str, tuple[float, list[float]]] = {}
    for n in range(REHEARSALS + 1):
        SHELL_STARTS.parent.mkdir(parents=True, exist_ok=True)
        SHELL_STARTS.write_text(json.dumps(fix, indent=1), encoding="utf-8", newline="\n")
        with ProcessPoolExecutor(min(jobs, len(want))) as ex:
            res = list(ex.map(_take_job, want))
        for r in res:
            key = r["take"].split("_gentle")[0].removeprefix("k622_")
            late = [b["late_ms"] if b["late_ms"] is not None else 300 for b in r["begun"]]
            now = fix.get(key, [0.0] * len(late))
            worst = sum(abs(x) for x in late)
            print(f"pass {n} {key}: late ms {late}, leads moved ms {[round(1e3 * x) for x in now]}", flush=True)  # fmt: skip
            if key not in best or worst < best[key][0]:
                best[key] = (worst, list(now))
            fix[key] = [round(a + 1e-3 * b, 4) for a, b in zip(now, late, strict=True)]
    fix = {key: v for key, (_w, v) in best.items()}
    SHELL_STARTS.write_text(json.dumps(fix, indent=1), encoding="utf-8", newline="\n")
    for key, (w, v) in best.items():
        print(f"kept {key}: the starts {w:.0f} ms off in sum, leads moved ms {[round(1e3 * x) for x in v]}")  # fmt: skip


def _take_job(a: tuple) -> dict:
    key, kind, reed, seed = a
    geo = cl.tune(verbose=False)
    if kind == "gentle":
        keys = g.keys
        if reed == "shell":  # this reed's own practised breath starts (``practise``, ``rehearse``)
            g.LEADS = SHELL_LEADS
            fix = _starts().get(key)
            if fix:
                g.keys = lambda phr, leads: keys(phr, _moved(phr, leads, fix))
        try:
            # the fingers and the lengths as this closed study was heard (C-012)
            ctl, phr, starts, kinds, _pulses, seconds = g.controls(key, seed, crossing=None)
        finally:
            g.keys = keys
        played = [p for ph in phr for p in ph]
        slurs = phr
    else:
        k.RELEASE, k.SWELLS, k.MARKS = "breath", False, False
        k.use_clarinet("now")
        played = k.perform(key)
        ev = k.events(played)
        seconds = max(e.t_s for e in ev) + 0.6
        ctl = cl.perform(ev, seconds, seed=seed, law="players", releases=k.breath_ends(played, key))
        ctl = k.with_dynamics(ctl, played, key, "breath")
        slurs = []
        for q in played:
            if q.slurred_in and slurs:
                slurs[-1].append(q)
            else:
                slurs.append([q])
        starts, kinds = [], []
    t0 = time.perf_counter()
    if reed == "today":
        out = cl.simulate(geo, ctl)
    else:
        ctl = to_shell(ctl, [(p.midi, p.t_s) for p in played])
        out = csp.simulate(csp.geometry(geo), ctl)
    sc = _screen(out, played, slurs)
    begun = []
    if kind == "gentle":
        for ph, at, kd in zip(phr, starts, kinds, strict=True):
            p = ph[0]
            o = g.onset(sc["env"], common.FS, at, p.t_s + min(max(p.dur_s, 0.25), 0.6))
            begun.append({"bar": p.bar, "written": p.written, "start": kd,
                          "late_ms": None if o["t_s"] is None else round(1e3 * (o["t_s"] - p.t_s)),
                          "rise_ms": o["rise_ms"]})  # fmt: skip
    name = f"k622_{key}_{kind}_{reed}"
    common.finish("shell", name, sc["y"], root=OUT)
    rows = sc["rows"]
    bad = [r for r in rows if r.get("state", r.get("label", "ok")) != "ok"]
    cents = [r["cents"] for r in rows if r.get("cents") is not None]
    holes = [j for j in sc["joins"] if j["hole_db"] < g.HOLE_DB]
    dips = [j["hole_db"] for j in sc["joins"]]
    return {"take": name, "key": key, "kind": kind, "reed": reed, "seed": seed,
            "notes": len(rows), "not_ok": len(bad), "bad": bad[:12],
            "cents_median": float(np.median(cents)) if cents else None,
            "cents_abs_median": float(np.median(np.abs(cents))) if cents else None,
            "cents_out_15": int(np.sum(np.abs(np.array(cents)) > 15)) if cents else None,
            "audit": sc["summary"], "faulted": sc["faulted"], "joins": len(sc["joins"]),
            "holes": len(holes), "dip_median_db": float(np.median(dips)) if dips else None,
            "hole_list": holes, "begun": begun, "seconds": seconds,
            "elapsed_s": time.perf_counter() - t0}  # fmt: skip


def render(keys: list[str], seeds: list[int], kinds: list[str], jobs: int) -> None:
    csp.build()
    cl.tune(verbose=False)
    table()
    jobs_ = [(key, kind, reed, s) for key in keys for kind in kinds for reed in ("today", "shell")
             for s in seeds]  # fmt: skip
    with ProcessPoolExecutor(min(jobs, len(jobs_))) as ex:
        res = list(ex.map(_take_job, jobs_))
    path = OUT / "shell" / "screen.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    names = {r["take"] for r in res}
    path.write_text(json.dumps([r for r in old if r["take"] not in names] + res, indent=1, default=str),
                    encoding="utf-8", newline="\n")  # fmt: skip
    print(
        "take | notes, not ok | cents: median, |median|, beyond 15 | audit faults | joins, holes, median dip dB | starts late ms | s"
    )
    for r in res:
        late = [b["late_ms"] for b in r["begun"]]
        fl = [(f["written"], f["t0_s"], f["faults"], f["excursions"]) for f in r["faulted"]]
        print(f"{r['take']:38s} | {r['notes']:3d} {r['not_ok']:2d} | {r['cents_median']:+5.1f} {r['cents_abs_median']:4.1f} "
              f"{r['cents_out_15']:3d} | {fl} | {r['joins']:3d} {r['holes']:2d} {r['dip_median_db']:5.1f} | {late} | {r['elapsed_s']:.0f}")  # fmt: skip
        for h in r["hole_list"]:
            print(
                f"      hole bar {h['bar']} {h['from']} -> {h['to']}: {h['hole_db']} dB, {h['under_ms']} ms"
            )


# --- the shell reed's own breath starts ---------------------------------------------------------


def _lead_job(job: tuple) -> tuple:
    kind, midi, vel, seed = job
    rise_s, over = g.KINDS[kind]
    a, hold = 0.2, 1.8
    ev = [air.Event(a - g.FINGERS_AHEAD_S, midi, True, vel), air.Event(a + hold, midi, False)]
    ctl = cl.perform(ev, a + hold + 0.4, seed=seed, attack=False, releases="breath")
    ctl = g.breath_only(ctl, [(a, rise_s, over)], [a + hold], [])
    out = csp.simulate(csp.geometry(), to_shell(ctl, [(midi, 0.0)]))
    env = g.envelope(csp.to48(np.asarray(out["radiated"], float)), common.FS, air.hz(midi))
    o = g.onset(env, common.FS, a, a + 1.1)
    c = g.cents(out["mouthpiece"], midi, a + 0.8, a + 1.15)
    ok = o["t_s"] is not None and c is not None and abs(c) <= 50
    return kind, midi, vel, (o["t_s"] - a) if ok else None


def practise(jobs: int) -> None:
    """``clarinet_k622_gentle.practise`` on the shell reed: every phrase start of the passages
    as a single note from silence, each way of starting, three seeds; the median time from the
    breath's start to half level is that start's lead."""
    csp.build()
    cl.tune(verbose=False)
    table()
    notes = sorted({(p[0].midi, round(p[0].vel, 2)) for key in PASSAGES for p in g.phrases(key)})
    want = [(kind, m, v) for kind in g.KINDS for m, v in notes]
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(_lead_job, [(*w, s) for w in want for s in g.SEEDS]))
    tab = {}
    today = json.loads(g.LEADS.read_text(encoding="utf-8"))
    print("start | lead ms on the shell reed (today's)")
    for w in want:
        got = [x[3] for x in res if x[:3] == w and x[3] is not None]
        key = g._lead_key(*w)
        if len(got) == len(g.SEEDS):
            tab[key] = round(float(np.median(got)), 4)
        t = today.get(key)
        print(f"   {w[0]:6s} {cl.name_of(w[1] + cl.WRITTEN_SHIFT):3s} vel {w[2]:.2f}: "
              + (f"{1e3 * tab[key]:4.0f}" if key in tab else f"{len(got)} of {len(g.SEEDS)} spoke")
              + ("" if t is None else f" ({1e3 * t:.0f})"))  # fmt: skip
    SHELL_LEADS.parent.mkdir(parents=True, exist_ok=True)
    SHELL_LEADS.write_text(json.dumps(tab, indent=1), encoding="utf-8", newline="\n")


# --- tongued starts on both reeds -------------------------------------------------------------

ATTACK_NOTES = ("E3", "G3", "C4", "E4", "G4", "A4", "B4", "C5", "E5", "G5", "A5", "C6")
ATTACK_VELS = (0.25, 0.6)


def _attack_job(a: tuple) -> dict:
    written, vel, reed, draw = a
    m = cl.midi_of(written) - cl.WRITTEN_SHIFT
    ctl = csp.held(m, vel, 0.8, seed=1 + draw)
    if reed == "today":
        out = cl.simulate(cl.tune(verbose=False), ctl)
    else:
        out = csp.simulate(csp.geometry(), to_shell(ctl, [(m, 0.0)]), None, draw)
    y = csp.to48(np.asarray(out["radiated"], float))
    fs = common.FS
    f0 = air.hz(m)
    env = g.envelope(y, fs, f0)
    body = float(np.median(env[int(0.5 * fs) : int(0.75 * fs)]))
    t_rel = 0.02 + air.TONGUE_DELAY_S  # the tongue leaves the reed
    i0 = int(t_rel * fs)
    seg = env[i0:]

    def cross(share):
        idx = np.flatnonzero(seg > share * body)
        return None if idx.size == 0 else float(idx[0] / fs * 1e3)

    t10, t90 = cross(0.1), cross(0.9)
    pre = float(np.max(env[int(0.012 * fs) : i0])) / max(body, 1e-12)
    click = float(np.max(env[: int(0.012 * fs)])) / max(body, 1e-12)
    r = csp.judge(out, m, 0.8)
    return {"note": written, "vel": vel, "reed": reed, "draw": draw, "t10_ms": t10, "t90_ms": t90,
            "rise_ms": None if t10 is None or t90 is None else t90 - t10,
            "periods_to_90": None if t90 is None else t90 * 1e-3 * f0,
            "pre_db": 20 * math.log10(max(pre, 1e-9)), "click_db": 20 * math.log10(max(click, 1e-9)),
            "state": r.get("state"), "cents": r.get("cents"),
            "level_db": r.get("level_db")}  # fmt: skip


def attacks(jobs: int) -> None:
    csp.build()
    cl.tune(verbose=False)
    table()
    jobs_ = [(n, v, reed, d) for n in ATTACK_NOTES for v in ATTACK_VELS for reed in ("today", "shell")
             for d in range(3)]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_attack_job, jobs_, chunksize=2))
    (csp.OUT / "attacks.json").write_text(
        json.dumps(rows, indent=1), encoding="utf-8", newline="\n"
    )
    print(
        "note  vel  | today: to 90 % ms (periods), sounding | shell: to 90 % ms (periods), sounding, under the tongue dB"
    )
    for n in ATTACK_NOTES:
        for v in ATTACK_VELS:
            cells = []
            for reed in ("today", "shell"):
                part = [r for r in rows if r["note"] == n and r["vel"] == v and r["reed"] == reed]
                t = [r["t90_ms"] for r in part if r["t90_ms"] is not None and r["state"] == "note"]
                pr = [
                    r["periods_to_90"]
                    for r in part
                    if r["t90_ms"] is not None and r["state"] == "note"
                ]
                pre = max(max(r["pre_db"], r["click_db"]) for r in part)
                cells.append(f"{np.median(t):5.0f} ({np.median(pr):4.0f}) {len(t)}/3" + (f" {pre:+5.0f}" if reed == "shell" else "")
                             if t else "  --          0/3" + (f" {pre:+5.0f}" if reed == "shell" else ""))  # fmt: skip
            print(f"{n:4s} {v:.2f} | {cells[0]} | {cells[1]}")


# --- the held tone of both reeds against the Iowa clarinettist's -------------------------------

TONE_VEL = {"mf": 0.25, "ff": 0.85}  # clarinet_tonguing.TONE_DYN's


def _tone_job(job: tuple) -> tuple:
    from tutti.core import reference as ref

    m, dyn, reed = job
    ctl = csp.held(m, TONE_VEL[dyn], 1.0, seed=1)
    if reed == "today":
        out = cl.simulate(cl.tune(verbose=False), ctl)
    else:
        out = csp.simulate(csp.geometry(), to_shell(ctl, [(m, 0.0)]))
    r = csp.judge(out, m, 1.0)
    t = ref.tone(np.asarray(out["radiated"], float)[int(0.5 * FS) : int(0.95 * FS)], FS, air.hz(m))
    return m, dyn, reed, t.harmonics_db.tolist(), t.bands_db.tolist(), r.get("state")


def tone(jobs: int) -> None:
    """Held notes at mf and ff on both reeds (the shell reed's breath carried over by level)
    against the Iowa clarinettist's: each band's share of the note (``reference.BANDS_HZ``) and
    the distance (rms dB over 12 harmonics and the bands, ``clarinet_tonguing.tone_change``'s)."""
    import clarinet_tonguing as ct

    from tutti.core import reference as ref

    csp.build()
    cl.tune(verbose=False)
    tab = table()
    iowa = {d: ref.reference_tones(d, verify_cents=60.0) for d in TONE_VEL}
    notes = [m for m in sorted(int(x) for x in tab) if all(m in iowa[d] for d in TONE_VEL)]
    want = [(m, d, reed) for m in notes for d in TONE_VEL for reed in ("today", "shell")]
    with ProcessPoolExecutor(jobs) as ex:
        got = list(ex.map(_tone_job, want))
    ours = {(m, d, reed): (np.array(h), np.array(b), st) for m, d, reed, h, b, st in got}
    res: dict = {"bands_hz": ref.BANDS_HZ, "notes": [cl.name_of(m + cl.WRITTEN_SHIFT) for m in notes], "by_register": {}}  # fmt: skip
    print(f"bands {ref.BANDS_HZ}: ours - Iowa's dB (medians), and the distance (rms dB)")
    for reg in (*ct.REGISTERS, "all"):
        for d in TONE_VEL:
            row = {}
            for reed in ("today", "shell"):
                ms = [m for m in notes
                      if (reg == "all" or ct.register_of(cl.name_of(m + cl.WRITTEN_SHIFT)) == reg)
                      and ours[m, d, reed][2] == "note"]  # fmt: skip
                if not ms:
                    continue
                dh = [
                    np.clip(ours[m, d, reed][0][:12] - iowa[d][m].harmonics_db[:12], -30, 30)
                    for m in ms
                ]
                db = [ours[m, d, reed][1] - iowa[d][m].bands_db for m in ms]
                both = np.concatenate([np.ravel(dh), np.ravel(db)])
                row[reed] = {"notes": len(ms), "bands_db": np.median(db, axis=0).round(1).tolist(),
                             "distance_db": round(float(np.sqrt(np.mean(both**2))), 2)}  # fmt: skip
            res["by_register"][f"{reg}_{d}"] = row
            print(f"  {reg:10s} {d}: " + "   ".join(f"{k_} ({v['notes']}) {v['bands_db']} dist {v['distance_db']}" for k_, v in row.items()))  # fmt: skip
    (csp.OUT / "tone.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


HELD_NOTES = ("G3", "A4", "G5")  # written: a chalumeau, a throat and a clarion note


def _held_job(job: tuple) -> np.ndarray:
    m, dyn, reed = job
    ctl = csp.held(m, TONE_VEL[dyn], 1.2, seed=1)
    if reed == "today":
        out = cl.simulate(cl.tune(verbose=False), ctl)
    else:
        out = csp.simulate(csp.geometry(), to_shell(ctl, [(m, 0.0)]))
    return csp.to48(np.asarray(out["radiated"], float))


def held_set(jobs: int) -> None:
    """Per note of HELD_NOTES one file: mf on today's reed, mf on the shell reed, ff on today's,
    ff on the shell reed (each pair at one level by the carry-over, the file at -20 LUFS)."""
    csp.build()
    cl.tune(verbose=False)
    table()
    ms = [cl.midi_of(n) - cl.WRITTEN_SHIFT for n in HELD_NOTES]
    want = [(m, d, reed) for m in ms for d in TONE_VEL for reed in ("today", "shell")]
    with ProcessPoolExecutor(jobs) as ex:
        got = dict(zip(want, ex.map(_held_job, want), strict=True))
    gap = np.zeros(int(0.35 * common.FS))
    for n, m in zip(HELD_NOTES, ms, strict=True):
        parts = []
        for d in TONE_VEL:
            for reed in ("today", "shell"):
                y = got[m, d, reed]
                parts += [y, gap]
                print(
                    f"   {n} {d} {reed}: {20 * math.log10(np.std(y[int(0.4 * common.FS) :]) + 1e-12):.1f} dB"
                )
        common.finish(
            "shell", f"held_{n}_mf_today_shell_ff_today_shell", np.concatenate(parts), root=OUT
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "cmd",
        choices=("levels", "show", "practise", "rehearse", "render", "attacks", "tone", "held"),
    )
    ap.add_argument("--only", nargs="+", default=list(PASSAGES))
    ap.add_argument("--kinds", nargs="+", default=["gentle", "printed"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[1])
    ap.add_argument("--notes", nargs="+", default=None, help="written names, for levels")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    csp.OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "levels":
        midis = ([cl.midi_of(n) - cl.WRITTEN_SHIFT for n in a.notes] if a.notes
                 else sorted(set(passage_midis(a.only))
                             | {cl.midi_of(n) - cl.WRITTEN_SHIFT for n in ATTACK_NOTES}))  # fmt: skip
        levels(midis, a.jobs)
        show()
    elif a.cmd == "show":
        show()
    elif a.cmd == "practise":
        practise(a.jobs)
    elif a.cmd == "held":
        held_set(a.jobs)
    elif a.cmd == "tone":
        tone(a.jobs)
    elif a.cmd == "rehearse":
        rehearse(a.jobs)
    elif a.cmd == "render":
        render(a.only, a.seeds, a.kinds, a.jobs)
    else:
        attacks(a.jobs)


if __name__ == "__main__":
    main()
