"""What is missing at the trumpet's two ends: the loud end's saturation, the soft end's start
(docs/brass/TRUMPET_PLAN.md "The two ends' physics"; the user, 2026-12-13: "is there any physics
or real player techniques, lip params that we're missing for the different dynamics?").

    throat   the mouthpiece throat's loss on the air's dynamic head. The linear horn passes any
             flow through the 3.65 mm throat for nothing; at ff the air there moves at 100-150 m/s
             (a dynamic head of 5-12 kPa, the size of the blowing pressure). Held notes at
             Fletcher & Tarnopolsky's GC's own pressures (their Fig. 1) and past his top, with
             the loss K x rho / 2 (U / S_throat)^2 for several K: the level against the breath
             beside his, the air used, the tone. The loss is put on the throat's cell as the
             valves' ports carry theirs (no engine edit: ``lips.setup`` wrapped here; the cell's
             wall loss is dropped, "K 0" shows what that alone does).
    starts   the soft end: real players' time to speak at pp (the Philharmonia trumpeter, Iowa)
             against ours along the path, and what a start's kick of air does.
    attacks  what a player could do at a start: the tongue's release, a push or a kick of the
             air, the lips' rest opening, against the Philharmonia trumpeter's starts.
    bound    the loud end held at a player's (trumpet_lab.LOUD_*): f, ff, fff on single notes
             and a fanfare, for the ear.
    draws    the player's two rules at the ends, over his draws: single soft notes from Bb4 up
             (where the lips' path ends at pp) and two notes that landed on the partial above,
             with and without the soft floor (Habits.floor_*) and the draws' bound
             (Habits.lip_draw_max_cents).
    table    the tables.

    uv run python scripts/brass/trumpet_ends.py throat
    uv run python scripts/brass/trumpet_ends.py throat --listen

-> reports/brass/trumpet/ends/ (throat.json, starts.json, attacks.json, bound.json, draws.json,
listen/).
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import radiation  # noqa: E402
from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.brass.brass import BREATH_K_PA_HZ, FS_SIM, RHO, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trumpet" / "ends"
FIG1 = ROOT / "data" / "datasheets" / "fletcher_tarnopolsky_1999_fig1.csv"
FT_POINT = radiation.Radiation(point="ft_1m")
THROAT_R_M = 1.825e-3  # trumpet.PROFILE's narrowest (Bach's #27 drill, 3.65 mm)
THROAT_A_M2 = math.pi * THROAT_R_M**2
# The loss coefficient on the throat's dynamic head. A jet that leaves the throat and never
# recovers loses (1 - S_t / S_exit)^2 = 0.66 (Borda-Carnot to the backbore's 4.2 mm end); the
# backbore as a diffuser (5 deg included, area ratio 5.3) recovers most of the head, K ~ 0.15-0.3
# (provisional: model knowledge, conical diffuser maps at Re ~ 2e4; unmeasured on a mouthpiece).
KS = (None, 0.0, 0.15, 0.3, 0.66)
GC_NOTES = {"C4": 60, "F4": 65, "C5": 72, "F5": 77}  # Fig. 1's notes at their sounding pitch
PAST = (1.25, 1.5, 2.0)  # x his highest pressure
CALM = {"swell_db": 0.0, "breath_wander": 0.0, "lip_wander_cents": 0.0, "lip_scatter_cents": 0.0}


def _load(tag: str, path: str):
    spec = importlib.util.spec_from_file_location(tag, ROOT / "scripts" / "brass" / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def save(tag: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(tag: str):
    return json.loads((OUT / f"{tag}.json").read_text(encoding="utf-8"))


def gc_points() -> dict[str, list[tuple[float, float]]]:
    """GC's (blowing pressure Pa, dB(A) at 1 m) per note, Fletcher & Tarnopolsky's Fig. 1."""
    out: dict[str, list[tuple[float, float]]] = {}
    with FIG1.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out.setdefault(row["note"], []).append((float(row["p_pa"]), float(row["spl_dba"])))
    return out


def throat_loss(k_loss: float | None) -> None:
    """Wraps ``lips.setup`` in this process: the throat's cell becomes a port whose loss is
    ``k_loss`` x rho / 2 (U / S_throat)^2 (None: the engine as it is)."""
    from tutti.brass import lips

    base = getattr(lips.setup, "_base", lips.setup)
    if k_loss is None:
        lips.setup = base
        return

    def setup(horn, ctl, net):
        s = base(horn, ctl, net)
        cell = int(np.argmin(net.area[:40]))  # the mouthpiece's narrowest cell
        col = np.ones((ctl.mouth_pa.size, 1))
        s["pc"] = np.append(s["pc"], cell)
        s["port_mass"] = np.hstack([s["port_mass"], col * net.mass[cell]])
        s["port_k"] = np.hstack([s["port_k"], col * (k_loss * 0.5 * RHO / THROAT_A_M2**2)])
        s["shut"] = np.hstack([s["shut"], col < 0])
        return s

    setup._base = base
    lips.setup = setup


def _held(args):
    """One note held at a breath (Pa) with a throat loss: the level and what the lips do."""
    m, k_loss, pa, seed, keep = args
    from dataclasses import replace

    from tutti.brass import trumpet_player as tp
    from tutti.performance import align

    ex = _load("ex", "trumpet_extremes.py")
    ex.unbound()  # breaths past his top
    throat_loss(k_loss)
    vel, db = lab.dynamic_of(m, pa / (BREATH_K_PA_HZ * hz(m)))
    ln = [tp.LineNote(m, 0.2, 1.4, False, vel, db)]
    hab = replace(tp.EXACT, **(CALM if seed == 0 else {"swell_db": 0.0}))
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), 1.9, hab, max(seed, 1), moves=moves)
    horn, net = lab.net_for()
    sim = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=FT_POINT)
    y = sim["radiated"]
    if not np.all(np.isfinite(y)):
        return m, k_loss, pa, seed, None, None
    a, b = int(0.7 * FS_SIM), int(1.5 * FS_SIM)
    df = _load("df", "trumpet_door_fit.py")
    h = tension.note_health(y, FS_SIM, [(0.2, m, 1.4)])[0]
    tk = align.pitch_track(y, FS_SIM, fmin=140.0, fmax=1500.0, hop_s=0.01)
    sel = (tk.t_s >= 0.7) & (tk.t_s <= 1.5) & np.isfinite(tk.midi)
    w = int(0.005 * FS_SIM)
    lv = 10 * np.log10(np.maximum(np.convolve(y * y, np.ones(w) / w, "same")[::w], 1e-30))
    top = float(np.median(lv[int(0.7 / 0.005) : int(1.5 / 0.005)]))
    up = np.flatnonzero(lv[int(0.2 / 0.005) :] >= top - 6.0)
    flow = sim["flow"][a:b]
    row = {
        "pa": round(float(np.median(ctl.mouth_pa[a:b]))),
        "dba": round(df.a_weighted_db(y[a:b], FS_SIM), 2),
        "cents": round(float(100 * (np.median(tk.midi[sel]) - m)), 1) if sel.any() else None,
        "on_pitch": h["on_pitch"], "steady": h["steady"],
        "speaks_ms": round(float(up[0]) * 5.0) if up.size else None,
        "flow_l_s": round(float(flow.mean()) * 1e3, 3),
        "flow_peak_l_s": round(float(np.percentile(flow, 99.5)) * 1e3, 3),
        "throat_m_s": round(float(np.percentile(flow, 99.5)) / THROAT_A_M2, 1),
        "open_mm": round(float(sim["lips"][a:b].max()) * 1e3, 2),
        "cup_kpa": round(float(np.abs(sim["mouthpiece"][a:b]).max()) / 1e3, 1),
        **ex.spectrum(y[a:b], FS_SIM, hz(m)),
    }  # fmt: skip
    # measured at F&T's point, heard at the listener's (trumpet_lab.RAD)
    return m, k_loss, pa, seed, row, (lab.heard(horn, sim) if keep else None)


def ktag(k: float | None) -> str:
    return "off" if k is None else f"{k:g}"


def step_throat(workers: int, listen: bool, ks, seeds) -> None:
    radiation.bem(FT_POINT)
    gc = gc_points()
    jobs = []
    for nm, m in GC_NOTES.items():
        ps = [p for p, _ in gc[nm]]
        ps += [round(ps[-1] * x) for x in PAST]
        jobs += [(m, k, p, s, listen) for k in ks for p in ps for s in seeds]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_held, jobs, chunksize=1))
    path = OUT / "throat.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for m, k, p, s, row, _y in got:
        res.setdefault(str(m), {}).setdefault(ktag(k), {}).setdefault(str(round(p)), {})[str(s)] = (
            row
        )
    save("throat", res)
    if listen:
        from tutti.core import common
        from tutti.woodwind import study

        for m, k, p, _s, row, y in got:
            if y is None or row is None:
                continue
            nm = next(n for n, mm in GC_NOTES.items() if mm == m)
            take = f"throat_{nm}_{round(p / 100):03d}hPa_K{ktag(k)}"
            common.finish("ends/listen", take, study.to48(y),
                          root=OUT.parent)  # fmt: skip
    show_throat()


def show_throat() -> None:
    res = load("throat")
    gc = gc_points()
    for nm, m in GC_NOTES.items():
        rows = res.get(str(m), {})
        if not rows:
            continue
        ks = list(rows)
        ps = sorted({int(p) for k in ks for p in rows[k]})
        top = max(p for p, _ in gc[nm])
        print(f"== {nm} ({hz(m):.0f} Hz): dB(A) at 1 m against the breath; GC's top"
              f" {top / 1e3:.1f} kPa")  # fmt: skip
        print("   kPa     GC  " + "".join(f"  K {k:>5s}       " for k in ks))
        for p in ps:
            g = next((f"{lv:5.1f}" for pp, lv in gc[nm] if round(pp) == p), "    .")
            cells = []
            for k in ks:
                seeds = rows[k].get(str(p), {})
                r = next((v for v in seeds.values() if v), None)
                if r is None:
                    cells.append(f"{'':16s}")
                    continue
                flag = "" if r["on_pitch"] and r["steady"] else ("?" if r["on_pitch"] else "x")
                cells.append(f"{r['dba']:6.1f} {r['flow_l_s']:4.2f}l/s{flag:1s}  ")
            print(f"  {p / 1e3:5.2f}  {g}  " + "".join(cells))
        # the slope at the top: dB per doubling of the breath over his top three points, and
        # from his top to 1.5 x it (F5's 1.5 x is past the 25 kPa a player has: the breath's cap)
        inside = [p for p in ps if p <= top]
        a, b, c = inside[-3], inside[-1], ps[-2]
        for k in ks:
            lv = {}
            for p in (a, b, c):
                r = next((v for v in rows[k].get(str(p), {}).values() if v), None)
                lv[p] = r["dba"] if r else None
            if None in lv.values():
                continue
            s1 = (lv[b] - lv[a]) / math.log2(b / a)
            s2 = (lv[c] - lv[b]) / math.log2(c / b)
            print(f"   K {k:>5s}: {s1:5.1f} dB per doubling over his top three, {s2:5.1f} past")
        g = sorted(gc[nm])
        s1 = (g[-1][1] - g[-3][1]) / math.log2(g[-1][0] / g[-3][0])
        print(f"   GC     : {s1:5.1f} dB per doubling over his top three")


# --- the soft end's start -------------------------------------------------------------------

PHIL = ROOT / "real instrument samples" / "Philharmonia trumpet" / "trumpet"
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def rise(x: np.ndarray, fs: float) -> dict | None:
    """A note's start: the time (ms) its level takes from 30 dB under the held level to 6 dB
    under it, and how far the start overshoots the held level (dB, the loudest 5 ms frame of
    the 150 ms after it speaks). The held level: the median of the note's middle half."""
    x = np.asarray(x, dtype=float)
    w = max(int(0.005 * fs), 1)
    env = np.convolve(x * x, np.ones(w) / w, "same")[:: max(w // 5, 1)]  # 1 ms steps
    lv = 10 * np.log10(np.maximum(env, 1e-30))
    on = np.flatnonzero(lv > lv.max() - 20.0)
    if on.size < 200:
        return None
    a, b = int(on[0]), int(on[-1])
    q = (b - a) // 4
    held = float(np.median(lv[a + q : b - q]))
    t6 = np.flatnonzero(lv >= held - 6.0)
    if t6.size == 0:
        return None
    t6 = int(t6[0])
    under = np.flatnonzero(lv[:t6] < held - 30.0)
    if under.size == 0:
        return None  # the file starts inside the note
    t30 = int(under[-1]) + 1
    return {
        "rise_ms": t6 - t30,
        "over_db": round(float(lv[t6 : t6 + 150].max()) - held, 1),
        "len_s": round((b - a) / 1000, 2),
    }


def _phil_start(path: Path):
    import soundfile as sf

    x, fs = sf.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    r = rise(x, fs)
    parts = path.stem.split("_")
    return parts[1], parts[2], parts[3], r


def step_starts(workers: int) -> None:
    import soundfile as sf

    files = [p for p in sorted(PHIL.glob("*_normal.mp3"))
             if p.stem.split("_")[3] in ("pianissimo", "piano", "mezzo-forte", "forte",
                                         "fortissimo")]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_phil_start, files, chunksize=8))
    res: dict = {"philharmonia": {}, "ours": {}}
    for nm, ln, dyn, r in got:
        if r:
            res["philharmonia"].setdefault(dyn, []).append({"note": nm, "length": ln, **r})
    for sub in ("extremes", "ends"):
        for p in sorted((ROOT / "reports" / "brass" / "trumpet" / sub / "listen").glob("*.wav")):
            if "ladder" in p.stem or "plate" in p.stem or "fanfare" in p.stem:
                continue
            x, fs = sf.read(p)
            r = rise(x, fs)
            if r:
                res["ours"][f"{sub}/{p.stem}"] = r
    save("starts", res)
    show_starts()


def show_starts() -> None:
    res = load("starts")
    print("== the Philharmonia trumpeter's starts: -30 to -6 dB of the held level (ms),"
          " the start's overshoot (dB)")  # fmt: skip
    for dyn, rows in res["philharmonia"].items():
        t = np.array([r["rise_ms"] for r in rows])
        o = np.array([r["over_db"] for r in rows])
        print(f"  {dyn:12s} {len(rows):3d} notes  rise {np.median(t):4.0f} ms"
              f" ({np.percentile(t, 10):.0f}-{np.percentile(t, 90):.0f})"
              f"  overshoot {np.median(o):4.1f} dB"
              f" ({np.percentile(o, 10):.1f}-{np.percentile(o, 90):.1f})")  # fmt: skip
    print("== ours")
    for k, r in res["ours"].items():
        print(f"  {k:44s} rise {r['rise_ms']:4d} ms  overshoot {r['over_db']:4.1f} dB")


# --- the attack by dynamic ------------------------------------------------------------------

# What the player could do differently at a loud start and at a soft one (habit overrides, lip
# overrides, the note's marks); each measured as the Philharmonia trumpeter's starts are.
LOUD_NOTES = (52, 58, 65, 70, 77)
LOUD_WAYS = {
    "base": ({}, {}, ""),
    "rel20": ({"tongue_release_s": 0.020}, {}, ""),
    "rel30": ({"tongue_release_s": 0.030}, {}, ""),
    "rel45": ({"tongue_release_s": 0.045}, {}, ""),
    "push20": ({"breath_lead_s": 0.0, "breath_on_s": 0.02}, {}, ""),
    "push40": ({"breath_lead_s": 0.0, "breath_on_s": 0.04}, {}, ""),
    "rel20push40": ({"tongue_release_s": 0.02, "breath_lead_s": 0.0, "breath_on_s": 0.04}, {}, ""),
    "onset0": ({"onset_cents": 0.0}, {}, ""),
}
SOFT_NOTES = (52, 55, 58, 65)
SOFT_DB = (0.0, -4.0, -8.0)
SOFT_WAYS = {
    "base": ({}, {}, ""),
    "kick3": ({"accent_db": 3.0}, {}, "acc"),
    "kick6": ({"accent_db": 6.0}, {}, "acc"),
    "kick6s": ({"accent_db": 6.0, "accent_hold_s": 0.02, "accent_decay_s": 0.06}, {}, "acc"),
    "rel6": ({"tongue_release_s": 0.006}, {}, ""),
    "open50": ({}, {"h_offset_m": 0.05e-3}, ""),
    "open100": ({}, {"h_offset_m": 0.10e-3}, ""),
}


def _attack(args):
    m, vel, db, way, spec, keep = args
    from dataclasses import replace

    from tutti.brass import lips
    from tutti.brass import trumpet_player as tp
    from tutti.core import common
    from tutti.performance import align
    from tutti.woodwind import study

    hab_over, lip_over, art = spec
    ln = [tp.LineNote(m, 0.2, 1.4, False, vel, db, art)]
    hab = replace(tp.EXACT, **CALM, **hab_over)
    ctl = tp.controls(ln, tension.chart(), 1.9, hab, 1)
    horn, net = lab.net_for()
    lip = replace(lab.lip_for(m), **lip_over) if lip_over else lab.lip_for(m)
    sim = lips.simulate(horn, ctl, lip, net, nl=1.0, radiation=FT_POINT)
    y = sim["radiated"]
    if not np.all(np.isfinite(y)):
        return m, vel, db, way, None
    df = _load("df", "trumpet_door_fit.py")
    h = tension.note_health(y, FS_SIM, [(0.2, m, 1.4)])[0]
    tk = align.pitch_track(y, FS_SIM, fmin=140.0, fmax=1500.0, hop_s=0.01)
    sel = (tk.t_s >= 0.7) & (tk.t_s <= 1.5) & np.isfinite(tk.midi)
    r = rise(y, FS_SIM) or {}
    row = {
        **r,
        "dba": round(df.a_weighted_db(y[int(0.7 * FS_SIM) : int(1.5 * FS_SIM)], FS_SIM), 2),
        "cents": round(float(100 * (np.median(tk.midi[sel]) - m)), 1) if sel.any() else None,
        "on_pitch": h["on_pitch"], "steady": h["steady"],
    }  # fmt: skip
    if keep:
        end = "loud" if vel >= 1.0 else "soft"
        take = f"attack_{end}_{name(m)}_{db:+03.0f}_{way}"
        common.finish("ends/listen", take, study.to48(lab.heard(horn, sim)), root=OUT.parent)
    return m, vel, db, way, row


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def step_attacks(workers: int, listen: bool) -> None:
    radiation.bem(FT_POINT)
    jobs = [(m, 1.0, 0.0, w, s, listen) for m in LOUD_NOTES for w, s in LOUD_WAYS.items()]
    jobs += [(m, 0.0, db, w, s, listen)
             for m in SOFT_NOTES for db in SOFT_DB for w, s in SOFT_WAYS.items()]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_attack, jobs, chunksize=1))
    res: dict = {"loud": {}, "soft": {}}
    for m, vel, db, way, row in got:
        end = "loud" if vel >= 1.0 else "soft"
        res[end].setdefault(f"{name(m)} {db:+.0f}", {})[way] = row
    save("attacks", res)
    show_attacks()


def show_attacks() -> None:
    res = load("attacks")
    for end, ways in (("loud", LOUD_WAYS), ("soft", SOFT_WAYS)):
        print(f"== {end} starts: rise ms / overshoot dB (cents; ? unsteady, x off pitch)")
        print("  " + " " * 9 + "".join(f"{w:>17s}" for w in ways))
        for key, rows in res[end].items():
            cells = []
            for w in ways:
                r = rows.get(w)
                if not r or "rise_ms" not in r:
                    cells.append(f"{'.':>17s}")
                    continue
                flag = "" if r["on_pitch"] and r["steady"] else ("?" if r["on_pitch"] else "x")
                c = "   ." if r["cents"] is None else f"{r['cents']:+4.0f}"
                cells.append(f"{r['rise_ms']:5d}/{r['over_db']:4.1f} {c}{flag:1s}")
            print(f"  {key:9s}" + "".join(f"{c:>17s}" for c in cells))


# --- the bound ------------------------------------------------------------------------------

BOUND_NOTES = (52, 58, 65, 70, 74, 77, 82)
BOUND_DYNS = ("f", "ff", "fff")
# An invented fanfare in B flat (concert MIDI, beats of 0.36 s, the note's mark):
# scripts/brass/trumpet_extremes.py's, here inside the bound.
FANFARE = ((58, 1 / 3, ""), (58, 1 / 3, ""), (58, 1 / 3, ""), (65, 1, "acc"), (70, 1, "acc"),
           (74, 1, "acc"), (77, 1.5, "marc"), (74, 0.5, ""), (70, 0.5, ""),
           (65, 3, "acc"))  # fmt: skip


def _bound(args):
    """f, ff and fff in one take (a note's ladder, or the fanfare three times) with the bound
    on, at F&T's point: each note's level and tone. The listening file is the same run at the
    listener's point."""
    kind, m = args
    from dataclasses import replace

    from tutti.brass import trumpet_player as tp
    from tutti.core import common
    from tutti.woodwind import study

    df = _load("df", "trumpet_door_fit.py")
    spectrum = _load("ex", "trumpet_extremes.py").spectrum
    ln, spans, t = [], [], 0.3
    for dyn in BOUND_DYNS:
        v = lab.DYNAMICS[dyn]
        if kind == "note":
            ln.append(tp.LineNote(m, t, 1.3, False, v))
            spans.append((dyn, m, t + 0.4, t + 1.2))
            t += 1.7
        else:
            for mm, beats, art in FANFARE:
                ln.append(tp.LineNote(mm, t, beats * 0.36, False, v, 0.0, art))
                if beats >= 1:
                    spans.append((dyn, mm, t + 0.3 * beats * 0.36, t + 0.8 * beats * 0.36))
                t += beats * 0.36
            t += 0.5
    hab = tp.EXACT if kind == "fanfare" else replace(tp.EXACT, **CALM)
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), tp.seconds_of(ln), hab, 1, moves=moves)
    horn, net = lab.net_for()
    sim = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=FT_POINT)
    y = sim["radiated"]
    health = tension.note_health(y, FS_SIM, [(a, mm, b - a) for _d, mm, a, b in spans])
    rows = []
    for (dyn, mm, a, b), h in zip(spans, health, strict=True):
        seg = y[int(a * FS_SIM) : int(b * FS_SIM)]
        rows.append({
            "dyn": dyn, "midi": mm, "dba": round(df.a_weighted_db(seg, FS_SIM), 1),
            "kpa": round(float(np.median(ctl.mouth_pa[int(a * FS_SIM) : int(b * FS_SIM)])) / 1e3,
                         2),
            "on_pitch": h["on_pitch"], "steady": h["steady"],
            **spectrum(seg, FS_SIM, hz(mm)),
        })  # fmt: skip
    take = f"bound_{name(m)}_f_ff_fff" if kind == "note" else "bound_fanfare_f_ff_fff"
    common.finish("ends/listen", take, study.to48(lab.heard(horn, sim)), root=OUT.parent)
    return kind, m, rows


def step_bound(workers: int) -> None:
    from tutti.core import common

    radiation.bem(FT_POINT)
    common.plate_response()
    jobs = [("note", m) for m in BOUND_NOTES] + [("fanfare", 0)]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        got = list(ex.map(_bound, jobs, chunksize=1))
    save("bound", {(name(m) if kind == "note" else "fanfare"): rows for kind, m, rows in got})
    show_bound()


def show_bound() -> None:
    res = load("bound")
    print("== inside the bound: dB(A) at 1 m, the breath, 4-8 kHz re the whole, the 20 dB width")
    for key, rows in res.items():
        print(f"  {key}")
        for r in rows:
            flag = "" if r["on_pitch"] >= 0.5 and r["steady"] is not False else " BAD"
            print(f"    {r['dyn']:3s} {name(r['midi']):4s} {r['dba']:6.1f} dB(A)"
                  f" {r['kpa']:5.2f} kPa  4-8k {r['b4_8']:6.1f}  width {r['width_khz']:5.1f} kHz"
                  f"{flag}")  # fmt: skip


# --- draws: the soft floor and the draws' bound --------------------------------------------

# (note, velocity): pp from Bb4 up, where the path ends at pp; G5 at pp and Ab4 at p, which
# landed on the partial above on one draw (seed 7)
DRAW_NOTES = ((70, 0.0), (72, 0.0), (74, 0.0), (79, 0.0), (82, 0.0), (68, 0.15))
DRAW_WAYS = {
    "both": {},
    "no floor": {"floor_share": 1.0},
    "no bound": {"lip_draw_max_cents": 0.0},
    "neither": {"floor_share": 1.0, "lip_draw_max_cents": 0.0},
}
DRAW_SEEDS = tuple(range(1, 9))


def _draw(job: tuple) -> dict:
    m, vel, way, seed = job
    from dataclasses import replace

    from tutti.brass import trumpet_player as tp
    from tutti.performance import align

    ln = [tp.LineNote(m, 0.3, 1.5, False, vel)]
    moves: list = []
    ctl = tp.controls(
        ln, tension.chart(), 2.1, replace(tp.LYRICAL_EXACT, **DRAW_WAYS[way]), seed, moves=moves
    )
    horn, net = lab.net_for()
    y = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD)["radiated"]
    tk = align.pitch_track(y, FS_SIM, fmin=140.0, fmax=1500.0, hop_s=0.01)
    sel = (tk.t_s >= 0.4) & (tk.t_s <= 1.7) & np.isfinite(tk.midi)
    c = 100 * (tk.midi[sel] - m)
    return {
        "midi": m, "vel": vel, "way": way, "seed": seed,
        "low": float(np.mean(c < -600)) if c.size else 1.0,
        "off": float(np.mean(np.abs(c) > 50)) if c.size else 1.0,
        "cents": float(np.median(c)) if c.size else None,
    }  # fmt: skip


def step_draws(workers: int) -> None:
    jobs = [(m, v, w, s) for m, v in DRAW_NOTES for w in DRAW_WAYS for s in DRAW_SEEDS]
    with ProcessPoolExecutor(workers) as ex:
        save("draws", list(ex.map(_draw, jobs, chunksize=1)))
    show_draws()


def show_draws() -> None:
    res = load("draws")
    print(f"== the player's draws on single notes ({len(DRAW_SEEDS)} seeds): notes with over a"
          " tenth of their frames an octave low / over 50 c off; the worst median")  # fmt: skip
    for m, v in DRAW_NOTES:
        print(f"  {name(m)} vel {v:.2f}")
        for way in DRAW_WAYS:
            rows = [r for r in res if r["midi"] == m and r["vel"] == v and r["way"] == way]
            low = sum(r["low"] > 0.1 for r in rows)
            off = sum(r["off"] > 0.1 for r in rows)
            worst = max((abs(r["cents"]) for r in rows if r["cents"] is not None), default=0.0)
            print(f"    {way:9s} octave low {low} of {len(rows)}, off pitch {off},"
                  f" worst {worst:5.0f} c")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("throat", "starts", "attacks", "bound", "draws", "table"))
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--listen", action="store_true")
    ap.add_argument("--k", type=float, nargs="*", default=None, help="loss coefficients")
    ap.add_argument("--seeds", type=int, nargs="*", default=[0])
    a = ap.parse_args()
    if a.step == "throat":
        ks = KS if a.k is None else (None, *a.k)
        step_throat(a.workers, a.listen, ks, a.seeds)
    elif a.step == "starts":
        step_starts(a.workers)
    elif a.step == "attacks":
        step_attacks(a.workers, a.listen)
    elif a.step == "bound":
        step_bound(a.workers)
    elif a.step == "draws":
        step_draws(a.workers)
    else:
        show_bound()
        show_draws()
        show_throat()
        show_starts()
        show_attacks()


if __name__ == "__main__":
    main()
