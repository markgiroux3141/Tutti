"""The noise between the loud top notes' harmonics (docs/brass/TRUMPET_PLAN.md "The noise
between the harmonics"; gap 2 of its "Status", the "second oscillation": D5-Bb5 at ff carried
lines and a noise floor between the harmonics, a candidate for the "synthesized" the user hears
in the loud dynamic). Found: the lips' contact was switched on whole samples, a pseudo-random
kick twice a cycle; ``lips.Lip.contact_timed`` times it inside the step.

    lines    each note held at f and ff (nothing random): the strongest lines between the
             harmonics in the cup, the lips' aperture, the swing, the flow and the sound on the
             axis and at the listening point, with the horn's resonances for the fingering and
             the lip's linear modes at that breath (``lip_soft.modes``).
    cells    a note held on a grid of breath x tension around its ff point: what lies between
             the harmonics and the pitch (``--set _throat=0.3``: with the mouthpiece throat's
             loss, ``--set contact_timed=1``: with the contact timed).
    range    every note at pp .. ff through the player (``trumpet_dynamics.py check``'s
             players) with the contact on whole samples and timed: the level against GC's, the
             pitch, steady, and what lies between the harmonics at the listening point.
    breath   the breath's noise swept in size with the contact timed, against Iowa's and the
             Philharmonia trumpeter's share between the harmonics (``trumpet_loud.py refs``),
             and the law fitted to them (``BREATH_LAW``).
    listen   one performance of six takes three ways: before, the contact timed (``_after``),
             and with the breath's noise at the players' size (``_after_breath``).
    doubles  gap 5 measured again (the low register's soft notes doubling their period now
             and then: written B3-E4 and A4 at pp, p, mp, short and long, the player as it
             performs, several seeds), on the trumpet before 2026-12-17 and since.

    uv run python scripts/brass/trumpet_second.py lines range breath listen

-> reports/brass/trumpet/second/ (lines.json, cells_<tag>_nl1.json, range.json, breath.json,
listen.json, listen/, plots/).
"""

from __future__ import annotations

import argparse
import json
import math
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

OUT = ROOT / "reports" / "brass" / "trumpet" / "second"
NOTES = (70, 72, 74, 75, 77, 79, 81, 82)  # Bb4 C5 D5 Eb5 F5 G5 A5 Bb5
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
SIGNALS = ("mouthpiece", "h", "swing", "flow", "radiated", "heard")


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def save(tag: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def load(tag: str):
    return json.loads((OUT / f"{tag}.json").read_text(encoding="utf-8"))


# --- the measure ----------------------------------------------------------------------------


def spectrum(x: np.ndarray, fs: float = FS_SIM) -> tuple[np.ndarray, np.ndarray]:
    """(frequencies, power) of a held stretch, one Hann window over the whole of it."""
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    p = np.abs(np.fft.rfft(x * np.hanning(x.size))) ** 2
    return np.fft.rfftfreq(x.size, 1 / fs), p


def between(x: np.ndarray, f0: float, fs: float = FS_SIM, top_hz: float = 16000.0) -> dict:
    """What lies between a stretch's harmonics: the share of the whole (dB), and the strongest
    line of each slot (its place between harmonic k and k + 1, its level re the stronger
    neighbour). ``f0`` exact to the bin (``ls.line_hz`` on the same stretch)."""
    f, p = spectrum(x, fs)
    df = f[1]
    n_h = int(min(top_hz, 0.45 * fs) / f0)
    guard = max(0.08 * f0, 6 * df)  # a harmonic's own skirt (Hann: 4 bins to the first null)
    harm = np.array([
        p[(f > k * f0 - guard) & (f < k * f0 + guard)].sum() for k in range(1, n_h + 1)
    ])  # fmt: skip
    slots = []
    for k in range(0, n_h):
        sel = np.flatnonzero((f > k * f0 + guard) & (f < (k + 1) * f0 - guard) & (f > 20.0))
        if not sel.size:
            continue
        j = sel[int(np.argmax(p[sel]))]
        line = p[max(j - 3, 0) : j + 4].sum()
        nb = max(harm[k - 1] if k >= 1 else 0.0, harm[k] if k < n_h else 0.0)
        slots.append({
            "k": k,
            "place": round(float(f[j] / f0 - k), 3),
            "hz": round(float(f[j]), 1),
            "line_db": round(10 * math.log10(max(line, 1e-300) / max(nb, 1e-300)), 1),
            "slot_db": round(10 * math.log10(max(p[sel].sum(), 1e-300) / harm.sum()), 1),
        })  # fmt: skip
    total = sum(10 ** (s["slot_db"] / 10) for s in slots)
    return {
        "between_db": round(10 * math.log10(max(total, 1e-30)), 1),
        "slots": slots,
    }


def ff_cell(m: int, vel: float = 1.0) -> tuple[float, float]:
    """(the breath over 7 Pa/Hz x f, the opening's resonance over the note) the player holds
    the note at for a velocity: the breath's map and the lips' path."""
    over = lab.breath_pa(m, vel) / (7.0 * hz(m))
    ratio = tension.table()[m]["ratio"] * float(lab.lip_follow(m, over))
    return over, ratio


def play(m: int, over: float, ratio: float, seconds: float, nl: float, lip: lips.Lip) -> dict:
    """One held cell (``lip_soft.held``'s note), every output kept, with the sound at the
    listening point as 'heard'."""
    res = ls.held(lip, m, ratio, over, seconds=seconds, nl=nl, keep=True, bands=False)
    out = res.pop("out")
    horn, _net = lab.net_for()
    out["heard"] = lab.heard(horn, out)
    return {"res": res, "out": out}


def analyse(out: dict, m: int, t0: float, t1: float) -> dict:
    a, b = int(t0 * FS_SIM), int(t1 * FS_SIM)
    cup = out["mouthpiece"][a:b]
    f0 = ls.line_hz(cup, FS_SIM, 0.7 * hz(m), 1.4 * hz(m))
    row = {"f0_hz": round(f0, 2), "cents": round(1200 * math.log2(f0 / hz(m)), 1)}
    for sig in SIGNALS:
        row[sig] = between(out[sig][a:b], f0)
    return row


# --- lines ----------------------------------------------------------------------------------


def _line(args):
    m, vel, nl = args
    over, ratio = ff_cell(m, vel)
    got = play(m, over, ratio, 2.0, nl, lab.lip_for(m))
    row = analyse(got["out"], m, 0.9, 1.9)
    row |= {"over": round(over, 3), "ratio": round(ratio, 4), **got["res"]}
    z = ls.impedance(m, geo=lab.GEO)
    row["peaks"] = [(round(f, 1), round(a / 1e6, 1), round(q, 1)) for f, a, q in ls.peaks(z)]
    ms, s = ls.modes(lab.lip_for(m), ratio * hz(m), over * 7.0 * hz(m), z)
    row["modes"] = [
        (round(md.f_hz, 1), round(md.gain, 2), round(md.lip_deg, 0)) for md in (ms or [])[:8]
    ]
    row["a_eq_mm"] = round(s.a_eq * 1e3, 3)
    return m, vel, nl, row


def step_lines(workers: int, vels, nls) -> None:
    jobs = [(m, v, nl) for m in NOTES for v in vels for nl in nls]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_line, jobs))
    res = {f"{m}|{v}|{nl}": row for m, v, nl, row in got}
    save("lines", res)
    show_lines()


def show_lines() -> None:
    res = load("lines")
    for key, row in res.items():
        m, v, nl = key.split("|")
        m = int(m)
        f0 = row["f0_hz"]
        print(f"== {name(m)} vel {v} nl {nl}: {f0:.1f} Hz ({row['cents']:+.0f} c), breath "
              f"{row['over']:.2f} x, lips {row['ratio']:.3f} (swing at "
              f"{row['ratio'] * lab.LIP.swing_ratio:.3f} of the note), cyc sd "
              f"{row.get('cyc_sd_db')} dB, closed {row.get('closed')}")  # fmt: skip
        print("   horn peaks (Hz, MOhm, Q):", " ".join(
            f"{f:.0f}({f / f0:.2f} f0; {a:.0f}; Q{q:.0f})"
            for f, a, q in row["peaks"] if f < 2.2 * f0
        ))  # fmt: skip
        print("   linear modes (Hz / f0, gain):", " ".join(
            f"{f / f0:.3f}:{g:.2f}" for f, g, _d in row["modes"]
        ))  # fmt: skip
        for sig in SIGNALS:
            b = row[sig]
            top = sorted(b["slots"], key=lambda s: -s["line_db"])[:4]
            cells = " ".join(f"k{s['k']}+{s['place']:.3f}:{s['line_db']:+.0f}" for s in top)
            print(f"   {sig:10s} between {b['between_db']:6.1f} dB re the harmonics; lines {cells}")


# --- cells ----------------------------------------------------------------------------------


THROAT_A_M2 = math.pi * 1.825e-3**2  # trumpet.PROFILE's narrowest (scripts/brass/trumpet_ends.py)


def throat_loss(k_loss: float | None) -> None:
    """``trumpet_ends.throat_loss``: in this process the throat's cell becomes a port with the
    loss ``k_loss`` x rho / 2 (U / S_throat)^2 (None: the engine as it is)."""
    from tutti.brass.brass import RHO

    base = getattr(lips.setup, "_base", lips.setup)
    if k_loss is None:
        lips.setup = base
        return

    def setup(horn, ctl, net):
        s = base(horn, ctl, net)
        cell = int(np.argmin(net.area[:40]))
        col = np.ones((ctl.mouth_pa.size, 1))
        s["pc"] = np.append(s["pc"], cell)
        s["port_mass"] = np.hstack([s["port_mass"], col * net.mass[cell]])
        s["port_k"] = np.hstack([s["port_k"], col * (k_loss * 0.5 * RHO / THROAT_A_M2**2)])
        s["shut"] = np.hstack([s["shut"], col < 0])
        return s

    setup._base = base
    lips.setup = setup


def _cell(args):
    m, over, ratio, nl, kw = args
    kw = dict(kw)
    throat_loss(kw.pop("_throat", None))
    lip = replace(lab.lip_for(m), **kw) if kw else lab.lip_for(m)
    try:
        got = play(m, over, ratio, 1.6, nl, lip)
    except Exception as e:  # a cell that blows up is a cell that doesn't play
        return {"m": m, "over": over, "ratio": ratio, "nl": nl, "kw": kw, "error": repr(e)}
    res = got["res"]
    row = {"m": m, "over": over, "ratio": ratio, "nl": nl, "kw": args[4], **res}
    if res.get("speaks"):
        an = analyse(got["out"], m, 0.8, 1.55)
        row["f0_cents"] = an["cents"]
        for sig in ("mouthpiece", "radiated", "heard"):
            row[f"{sig}_between_db"] = an[sig]["between_db"]
        top = max(an["mouthpiece"]["slots"][:3], key=lambda s: s["line_db"])
        row["line"] = (top["k"], top["place"], top["line_db"])
    return row


def step_cells(workers: int, notes, nl: float, tag: str, kw: dict) -> None:
    jobs = []
    for m in notes:
        over0, ratio0 = ff_cell(m)
        for o in (0.63, 0.8, 1.0, 1.25):
            for dc in (-60, -40, -20, -10, 0, 10, 20, 40, 60):
                jobs.append((m, over0 * o, ratio0 * 2 ** (dc / 1200), nl, kw))
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_cell, jobs, chunksize=2))
    save(f"cells_{tag}_nl{nl:g}", got)
    show_cells(nl, tag)


def show_cells(nl: float, tag: str) -> None:
    got = load(f"cells_{tag}_nl{nl:g}")
    for m in sorted({r["m"] for r in got}):
        rows = [r for r in got if r["m"] == m]
        overs = sorted({r["over"] for r in rows})
        ratios = sorted({r["ratio"] for r in rows})
        over0, ratio0 = ff_cell(m)
        print(f"== {tag}: {name(m)} (ff: breath {over0:.2f} x, lips {ratio0:.3f}), nl {nl:g}: the "
              "heard sound between the harmonics (dB re the harmonics) / pitch (c); rows the "
              "breath re ff, columns the lips re ff (c)")  # fmt: skip
        print("        " + " ".join(f"{1200 * math.log2(r / ratio0):+9.0f}" for r in ratios))
        for o in overs:
            cells = []
            for r in ratios:
                c = next(x for x in rows if x["over"] == o and x["ratio"] == r)
                if not c.get("speaks") or "heard_between_db" not in c:
                    cells.append("     -   ")
                else:
                    cells.append(f"{c['heard_between_db']:5.0f}/{c['f0_cents']:+4.0f}")
            lv = [x.get("rad_db", float("nan")) for x in rows if x["over"] == o]
            print(f"   {o / over0:4.2f} " + " ".join(cells) + f"   axis {np.nanmedian(lv):5.1f} dB")


# --- range ----------------------------------------------------------------------------------

DYNS = ("pp", "p", "mp", "mf", "f", "ff")
CALM = {"swell_db": 0.0, "breath_wander": 0.0, "lip_wander_cents": 0.0, "lip_scatter_cents": 0.0}
WHO = {"follow": (CALM, (1,)), "player": ({}, (1, 2))}  # trumpet_dynamics.py's check players


def _ranged(args):
    """``trumpet_dynamics._played`` with the lip given: one note held through the player at
    F&T's point (the level, the pitch, on the note, steady) and, at the listening point, what
    lies between its harmonics."""
    who, m, dyn, seed, timed = args
    import importlib.util

    from tutti.brass import radiation
    from tutti.brass import trumpet_player as tp
    from tutti.performance import align

    spec = importlib.util.spec_from_file_location(
        "df", ROOT / "scripts" / "brass" / "trumpet_door_fit.py"
    )
    df = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(df)
    over, _seeds = WHO[who]
    ln = [tp.LineNote(m, 0.2, 1.2, False, lab.DYNAMICS[dyn])]
    moves: list = []
    ctl = tp.controls(
        ln, tension.chart(), 1.7, replace(tp.EXACT, **BREATH_BEFORE, **over), seed, moves=moves
    )
    horn, net = lab.net_for()
    lip = replace(lab.LIP, contact_timed=timed)
    sim = tp.simulate(
        horn, ctl, moves, net, lip=lip, nl=1.0, radiation=radiation.Radiation(point="ft_1m")
    )
    y = sim["radiated"]
    key = (who, m, dyn, seed, timed)
    if not np.all(np.isfinite(y)):
        return key, None
    h = tension.note_health(y, FS_SIM, [(0.2, m, 1.2)])[0]
    tk = align.pitch_track(y, FS_SIM, fmin=140.0, fmax=1500.0, hop_s=0.01)
    sel = (tk.t_s >= 0.6) & (tk.t_s <= 1.3) & np.isfinite(tk.midi)
    cents = float(100 * (np.median(tk.midi[sel]) - m)) if sel.any() else float("nan")
    a, b = int(0.6 * FS_SIM), int(1.3 * FS_SIM)
    row = {
        "dba": round(df.a_weighted_db(y[a:b], FS_SIM), 2),
        "cents": round(cents, 1),
        "on_pitch": h["on_pitch"],
        "steady": h["steady"],
        "cyc_sd_db": h["cyc_sd_db"],
    }
    if h["on_pitch"] >= tension.ON_PITCH:
        f0 = ls.line_hz(sim["mouthpiece"][a:b], FS_SIM, 0.8 * hz(m), 1.25 * hz(m))
        row["between_db"] = between(lab.heard(horn, sim)[a:b], f0)["between_db"]
    return key, row


def step_range(workers: int, who: list[str], timeds) -> None:
    from tutti.brass import radiation

    radiation.bem(radiation.Radiation(point="ft_1m"))
    notes = sorted(tension.table())
    jobs = [(w, m, d, sd, t) for w in who for m in notes for d in DYNS for sd in WHO[w][1]
            for t in timeds]  # fmt: skip
    try:
        res = load("range")
    except FileNotFoundError:
        res = {}
    with ProcessPoolExecutor(workers) as ex:
        for key, row in ex.map(_ranged, jobs, chunksize=2):
            res["|".join(str(k) for k in key)] = row
    save("range", res)
    show_range()


def show_range() -> None:
    res = load("range")
    cfg = lab.config()
    keys = [k.split("|") for k in res]
    for w in sorted({k[0] for k in keys}):
        for timed in sorted({k[4] for k in keys if k[0] == w}):
            print(f"== {w}, the contact timed {timed}: per dynamic the level re GC's (median, "
                  "worst), the pitch (rms, worst), off pitch, unsteady, and what lies between "
                  "the harmonics at the listening point (median; E3-A4 / Bb4-Bb5)")  # fmt: skip
            for d in DYNS:
                err, cents, off, uns, lo, hi, n = [], [], [], [], [], [], 0
                for k in keys:
                    if k[0] != w or k[2] != d or k[4] != timed:
                        continue
                    r = res["|".join(k)]
                    m = int(k[1])
                    n += 1
                    if r is None or r["on_pitch"] < tension.ON_PITCH:
                        off.append(f"{name(m)}/s{k[3]}")
                        continue
                    row = cfg["breath"][k[1]]
                    t = float(np.interp(lab.DYNAMICS[d], row["vels"], row["target_dba"]))
                    err.append(r["dba"] - t)
                    cents.append(r["cents"])
                    (lo if m < 70 else hi).append(r["between_db"])
                    if not r["steady"]:
                        uns.append(f"{name(m)}/s{k[3]}")
                print(f"  {d:3s} level {np.median(err):+5.1f} dB (worst {max(err, key=abs):+5.1f}),"
                      f" pitch {np.sqrt(np.mean(np.square(cents))):4.1f} c rms (worst "
                      f"{max(cents, key=abs):+5.1f}); off {len(off)} of {n} {off[:6]}; unsteady "
                      f"{len(uns)} {uns[:8]}; between {np.median(lo):5.1f} / {np.median(hi):5.1f}"
                      f" dB (worst {max(lo + hi):5.1f})")  # fmt: skip


# --- the breath's noise ---------------------------------------------------------------------

BREATHS = (0.003, 0.006, 0.01, 0.015, 0.02, 0.03)  # brass.BREATH_NOISE: 0.003 (the clarinet's)
NOISE_KEYS = ("noise_db", "n0_1", "n1_2", "n2_4", "n4_8", "n8_16")
# The breath's noise sized to the players' (design: fitted on this sweep to Iowa's and the
# Philharmonia trumpeter's share between the harmonics, pp to ff): twice the clarinet's at pp to
# mf, growing in proportion to the breath past 1.5 x 7 Pa/Hz x f (ff: x 1.8-2.7).
BREATH_LAW = {"breath_noise": 0.006, "breath_noise_loud": 1.0, "breath_noise_over": 1.5}
LAW = -1.0  # the sweep's column for BREATH_LAW
# The breath's noise before it (``brass.BREATH_NOISE``, the clarinet's fit, at every dynamic).
# The law is the player's default since the ear chose it (2026-12-17): the takes "before" and
# "after", and the steps measured on the old noise, ask for this one by name.
BREATH_BEFORE = {"breath_noise": None, "breath_noise_loud": 0.0}


def _breath(args):
    """One note held through the player (its breath's noise the only random part) with the
    contact timed: ``trumpet_loud.tone_stats`` at the listening point."""
    m, dyn, noise, timed = args
    from tutti.brass import brass
    from tutti.brass import trumpet_player as tp
    from tutti.woodwind import study

    tl = _script("trumpet_loud")
    habits = replace(tp.EXACT, swell_db=0.0, **BREATH_BEFORE)
    if noise == LAW:
        habits = replace(habits, **BREATH_LAW)
    else:
        brass.BREATH_NOISE = noise
    ln = [tp.LineNote(m, 0.2, 1.6, False, lab.DYNAMICS[dyn])]
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), 2.1, habits, 1, moves=moves)
    horn, net = lab.net_for()
    lip = replace(lab.LIP, contact_timed=timed)
    y = tp.simulate(horn, ctl, moves, net, lip=lip, nl=1.0, radiation=lab.RAD)["radiated"]
    seg = tl.held(np.asarray(study.to48(y), dtype=float), 48000.0)
    st = tl.tone_stats(seg, 48000.0, hz(m)) if seg is not None else None
    keep = ("cyc_sd_db", "pitch_sd_c", "level_sd_db", *NOISE_KEYS)
    return m, dyn, noise, timed, st and {k: st.get(k) for k in keep}


def step_breath(workers: int) -> None:
    tl = _script("trumpet_loud")
    jobs = [(m, d, 0.003, 0.0) for m in tl.NOTES for d in tl.DYNS]
    jobs += [(m, d, b, 1.0) for m in tl.NOTES for d in tl.DYNS for b in (0.0, *BREATHS, LAW)]
    try:
        res = load("breath")
    except FileNotFoundError:
        res = {}
    jobs = [j for j in jobs if f"{j[0]}|{j[1]}|{j[2]}|{j[3]}" not in res]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_breath, jobs, chunksize=2))
    save("breath", res | {f"{m}|{d}|{b}|{t}": st for m, d, b, t, st in got})
    show_breath()


def show_breath() -> None:
    tl = _script("trumpet_loud")
    res = load("breath")
    refs = json.loads((tl.OUT / "refs.json").read_text(encoding="utf-8"))
    cols = [("before", 0.003, 0.0), *[(f"{b:g}", b, 1.0) for b in (0.0, *BREATHS)],
            ("the law", LAW, 1.0)]  # fmt: skip
    for key in NOISE_KEYS:
        print(f"== {key}: between the harmonics (dB; noise_db re the whole, nA_B re that band's "
              "harmonics), ours at the listening point - the players' (Iowa's and the "
              "Philharmonia's mean), medians over E3-F4 / Bb4-Bb5; columns: the contact on "
              "whole samples, then timed with the breath's noise at each size")  # fmt: skip
        print("        " + " ".join(f"{c[0]:>13s}" for c in cols))
        for dyn in tl.DYNS:
            cells = []
            for _label, b, t in cols:
                parts = []
                for part in (tl.NOTES[:5], tl.NOTES[5:]):
                    gaps = []
                    for m in part:
                        st = res.get(f"{m}|{dyn}|{b}|{t}")
                        theirs = [
                            tl.med(tl.near(refs[who].get(dyn, {}), m, span), key)
                            for who, span in (("iowa", 0), ("philharmonia", 1))
                        ]
                        theirs = [v for v in theirs if v == v]
                        if st and st.get(key) is not None and theirs:
                            gaps.append(st[key] - float(np.mean(theirs)))
                    parts.append(float(np.median(gaps)) if gaps else float("nan"))
                cells.append(f"{parts[0]:+6.1f}/{parts[1]:+6.1f}")
            print(f"   {dyn:3s}  " + " ".join(cells))


# --- for the ear ----------------------------------------------------------------------------

LISTEN = ("held_top_ff", "top_scale_f", "fanfare_ff", "la_rejouissance", "ave_maria_climax",
          "ave_maria_opening")  # fmt: skip
# the take's label -> (the contact timed, the breath's noise sized to the players')
LABELS = {"before": (0.0, False), "after": (1.0, False), "after_breath": (1.0, True)}


def _script(name: str):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "brass" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _listen(args):
    """One performance (the player as it performs, its drift at its own degree) played three
    ways: the lip with the contact on whole samples, timed, and timed with the breath's noise
    at the players' size (the same notes and gestures in all three)."""
    take, seed = args
    from tutti.brass import trumpet_player as tp
    from tutti.core import common
    from tutti.woodwind import study

    ff, f = lab.DYNAMICS["ff"], lab.DYNAMICS["f"]
    habits, tail = tp.Habits(), 0.4
    if take == "held_top_ff":
        line = [
            tp.LineNote(m, 0.3 + 1.9 * k, 1.5, False, ff) for k, m in enumerate((74, 77, 79, 82))
        ]
    elif take == "top_scale_f":
        line = [
            tp.LineNote(m, 0.3 + 0.45 * k, 0.45, False, f)
            for k, m in enumerate((70, 72, 74, 75, 77, 79, 81, 82, 82, 81, 79, 77, 75, 74, 72, 70))
        ]
    elif take == "fanfare_ff":
        line, t = [], 0.3
        for m, beats, art in _script("trumpet_loud").FANFARE:
            line.append(tp.LineNote(m, t, beats * 0.36, False, ff, 0.0, art))
            t += beats * 0.36
    else:
        tc = _script("trumpet_classics")
        ex = tc.EXCERPTS[take]
        line, _rows = tc.line_of(ex, tc.FEEL, seed)
        habits = tp.LYRICAL if ex.habits == "lyrical" else tp.Habits()
        tail = tc.TAIL_S
    seconds = tp.seconds_of(line, tail)
    written, line = line, tp.timed(line, habits, seed)
    horn, net = lab.net_for()
    rows = {}
    for label, (timed, breath) in LABELS.items():
        hab = replace(habits, **(BREATH_LAW if breath else BREATH_BEFORE))
        moves: list = []
        ctl = tp.controls(written, tension.chart(), seconds, hab, seed, moves=moves)
        lip = replace(lab.LIP, contact_timed=timed)
        y = tp.simulate(horn, ctl, moves, net, lip=lip, nl=1.0, radiation=lab.RAD)["radiated"]
        health = tension.note_health(y, FS_SIM, [(n.onset_s, n.midi, n.dur_s) for n in line])
        long = [h for h, n in zip(health, line, strict=True) if n.dur_s >= 0.25]
        rows[label] = {
            "notes": len(line),
            "off_pitch": sum(h["on_pitch"] < tension.ON_PITCH for h in health),
            "unsteady_long": sum(not h["steady"] for h in long),
            "cyc_sd_db_median": float(np.nanmedian([h["cyc_sd_db"] for h in long]))
            if long
            else None,
        }
        common.finish("second/listen", f"{take}_{label}", study.to48(y), root=OUT.parent)
    return take, rows


def step_listen(workers: int, seed: int) -> None:
    from tutti.core import common

    common.plate_response()
    res = {}
    with ProcessPoolExecutor(min(workers, len(LISTEN))) as ex:
        for take, rows in ex.map(_listen, [(t, seed) for t in LISTEN]):
            res[take] = rows
            print(f"   {take}: " + "; ".join(
                f"{lb}: {r['off_pitch']} of {r['notes']} off pitch, {r['unsteady_long']} long "
                f"notes unsteady, cycles {r['cyc_sd_db_median']:.3f} dB sd"
                for lb, r in rows.items()
            ), flush=True)  # fmt: skip
    save("listen", res)
    plots = OUT / "plots"
    plots.mkdir(exist_ok=True)
    for png in (OUT / "listen").glob("*.png"):
        png.replace(plots / png.name)
    print("->", OUT / "listen")


# --- doubles --------------------------------------------------------------------------------

DOUBLE_NOTES = (57, 58, 59, 60, 61, 62, 67)  # written B3 .. E4 and A4, concert
DOUBLE_VELS = ("pp", "p", "mp")
DOUBLE_DURS = (0.25, 0.5, 1.0)


def _doubles(args):
    dyn, dur, seed, label = args
    from tutti.brass import trumpet_player as tp

    vel = lab.DYNAMICS[dyn]
    ln = [tp.LineNote(m, 0.3 + k * (dur + 0.3), dur, False, vel)
          for k, m in enumerate(DOUBLE_NOTES)]  # fmt: skip
    timed, breath = LABELS[label]
    hab = replace(tp.Habits(), **(BREATH_LAW if breath else BREATH_BEFORE))
    seconds = tp.seconds_of(ln, 0.3)
    line = tp.timed(ln, hab, seed)
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), seconds, hab, seed, moves=moves)
    horn, net = lab.net_for()
    lip = replace(lab.LIP, contact_timed=timed)
    y = tp.simulate(horn, ctl, moves, net, lip=lip, nl=1.0, radiation=lab.RAD)["radiated"]
    health = tension.note_health(y, FS_SIM, [(n.onset_s, n.midi, n.dur_s) for n in line])
    rows = [{"midi": n.midi, "on_pitch": h["on_pitch"], "alt_db": h["alt_db"],
             "cyc_sd_db": h["cyc_sd_db"]} for h, n in zip(health, line, strict=True)]  # fmt: skip
    return dyn, dur, seed, label, rows


def step_doubles(workers: int, seeds: list[int]) -> None:
    jobs = [(d, dur, s, lb) for lb in ("before", "after_breath") for d in DOUBLE_VELS
            for dur in DOUBLE_DURS for s in seeds]  # fmt: skip
    res: dict = {}
    with ProcessPoolExecutor(workers) as ex:
        for dyn, dur, seed, label, rows in ex.map(_doubles, jobs):
            take = {"dyn": dyn, "dur_s": dur, "seed": seed, "notes": rows}
            res.setdefault(label, []).append(take)
    save("doubles", res)
    show_doubles()


def show_doubles() -> None:
    res = load("doubles")
    print(
        "== gap 5: soft low notes that double their period (alternate cycles over "
        f"{tension.STEADY_ALT_DB} dB apart), off pitch, of all"
    )
    for label, takes in res.items():
        for dyn in DOUBLE_VELS:
            cells = []
            for dur in DOUBLE_DURS:
                notes = [n for t in takes if t["dyn"] == dyn and t["dur_s"] == dur
                         for n in t["notes"]]  # fmt: skip
                dbl = sum(n["alt_db"] > tension.STEADY_ALT_DB for n in notes)
                off = sum(n["on_pitch"] < tension.ON_PITCH for n in notes)
                cells.append(f"{dur:g} s: {dbl} doubled, {off} off, of {len(notes)}")
            print(f"   {label:12s} {dyn:2s}  " + ";  ".join(cells))
        allv = [n for t in takes for n in t["notes"]]
        by = {m: sum(n["alt_db"] > tension.STEADY_ALT_DB for n in allv if n["midi"] == m)
              for m in DOUBLE_NOTES}  # fmt: skip
        notes = " ".join(f"{name(m)} {k}" for m, k in by.items())
        print(f"   {label:12s} by note (concert): {notes}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "steps",
        nargs="+",
        choices=("lines", "cells", "show", "range", "listen", "breath", "doubles", "show-doubles"),
    )
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--notes", type=int, nargs="+", default=[74, 77, 82])
    ap.add_argument("--vels", type=float, nargs="+", default=[0.65, 1.0])
    ap.add_argument("--nl", type=float, nargs="+", default=[1.0, 0.0])
    ap.add_argument("--tag", default="now")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--who", nargs="+", default=["follow"], choices=list(WHO))
    ap.add_argument("--timed", type=float, nargs="+", default=[0.0, 1.0])
    ap.add_argument("--set", nargs="*", default=[], help="lip fields or _throat, NAME=VALUE")
    args = ap.parse_args()
    for step in args.steps:
        if step == "lines":
            step_lines(args.workers, args.vels, args.nl)
        elif step == "cells":
            kw = {k: float(v) for k, v in (kv.split("=") for kv in args.set)}
            for nl in args.nl:
                step_cells(args.workers, args.notes, nl, args.tag, kw)
        elif step == "breath":
            step_breath(args.workers)
        elif step == "listen":
            step_listen(args.workers, args.seed)
        elif step == "range":
            step_range(args.workers, args.who, args.timed)
        elif step == "doubles":
            step_doubles(args.workers, args.seeds)
        elif step == "show-doubles":
            show_doubles()
        else:
            show_lines()


if __name__ == "__main__":
    main()
