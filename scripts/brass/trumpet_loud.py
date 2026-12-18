"""The loud trumpet's tone against real players' (docs/brass/TRUMPET_PLAN.md "The loud tone";
the user, 2026-12-13: the soft dynamic "sounds more realistic and fuller than the loud dynamic
which sounds a bit thinner and more synthesized").

    refs     real held notes, measured: Iowa's pp / mf / ff (anechoic, a KM 84 at 5 ft) and the
             Philharmonia trumpeter's pianissimo / forte / fortissimo (a dry room).
    ours     the same notes through the player at pp / mf / ff, heard on the bell's axis (the
             trumpet's listening point until this study; ``trumpet_lab.RAD_AXIS``).
    table    ours against theirs, per dynamic: where the loud notes differ more than the soft.
    angles   the same notes heard from 0 to 90 degrees off the bell's axis and all round (the
             BEM's pattern: one run of the horn serves every point). ``--balance``: the ff
             balanced over the register (``balance_db``).
    where    each listening point against the recordings (``--balance``: the balanced ff's).
    listen   real phrases, one performance heard from the axis, 30 and 45 degrees, all round,
             and a seat in a room (``--balance``: the balanced ff's takes).

The measure (``tone_stats``), on a note's held middle: each band's harmonics re the whole, the
fundamental, the body (h1-h3); what lies between the harmonics re the harmonics, per band (the
breath's noise, a rough or doubled cycle); how much the level, the bands and the pitch move
(20 ms frames, less the slow trend); the cycles' own spread (``lip_soft.steadiness``).

    uv run python scripts/brass/trumpet_loud.py refs ours table angles where listen

-> reports/brass/trumpet/loud/ (refs.json, ours.json, angles.json, balance.json, listen/).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trumpet" / "loud"
PHIL = ROOT / "real instrument samples" / "Philharmonia trumpet" / "trumpet"
BANDS = ((0, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))
BAND_KEYS = ("0_1", "1_2", "2_4", "4_8", "8_16")
NOTES = (52, 55, 58, 62, 65, 70, 74, 77, 82)  # E3 G3 Bb3 D4 F4 Bb4 D5 F5 Bb5
DYNS = ("pp", "mf", "ff")
PHIL_DYN = {"pianissimo": "pp", "mezzo-forte": "mf", "forte": "f", "fortissimo": "ff"}
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
N_FFT = 4096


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


def _db(v: float) -> float:
    return 10 * math.log10(max(float(v), 1e-30))


def _detrended_sd(v: np.ndarray, span: int) -> float:
    """The sd of a frame series less its slow trend (a moving median over ``span`` frames)."""
    v = np.asarray(v, dtype=float)
    if v.size < span + 2:
        return float("nan")
    half = span // 2
    trend = np.array([np.median(v[max(0, k - half) : k + half + 1]) for k in range(v.size)])
    return float(np.std((v - trend)[half:-half]))


def tone_stats(x: np.ndarray, fs: float, f0: float) -> dict | None:
    """A held stretch's tone and its unsteadiness (the module's docstring). ``f0``: a guess
    within 3 %."""
    from tutti.brass import lip_soft as ls

    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    hop = N_FFT // 4
    if x.size < 3 * N_FFT:
        return None
    win = np.hanning(N_FFT)
    f = np.fft.rfftfreq(N_FFT, 1 / fs)
    df = f[1]
    n_h = int(min(16000.0, 0.45 * fs) / f0)
    ks = np.arange(1, n_h + 1)
    frames = []
    for a in range(0, x.size - N_FFT + 1, hop):
        p = np.abs(np.fft.rfft(x[a : a + N_FFT] * win)) ** 2
        # the frame's f0: the low harmonics' peaks (a parabola through each peak's three
        # bins of log power), each over its number, weighted by its power
        est, wts = [], []
        for k in ks[: min(8, n_h)]:
            lo, hi = int(k * f0 * 0.97 / df), int(k * f0 * 1.03 / df) + 2
            j = lo + int(np.argmax(p[lo:hi]))
            if 0 < j < p.size - 1 and p[j] > 0:
                la, lb, lc = np.log(np.maximum(p[j - 1 : j + 2], 1e-300))
                den = la - 2 * lb + lc
                est.append((j + (0.5 * (la - lc) / den if den < 0 else 0.0)) * df / k)
                wts.append(p[j])
        fk = float(np.average(est, weights=wts)) if est else f0
        harm = np.zeros(n_h)
        noise = np.zeros(n_h)
        for i, k in enumerate(ks):
            d = np.abs(f - k * fk)
            on = d <= max(0.2 * fk, 3 * df)
            off = (d >= 0.3 * fk) & (d <= 0.5 * fk)
            harm[i] = p[on].sum()
            # the slot's noise: the power density between the harmonics over the whole slot
            noise[i] = np.median(p[off]) * (fk / df) if off.any() else 0.0
        frames.append((fk, harm, noise))
    fks = np.array([fr[0] for fr in frames])
    harm = np.array([fr[1] for fr in frames])  # frames x harmonics
    noise = np.array([fr[2] for fr in frames])
    hm, nm = harm.mean(axis=0), noise.mean(axis=0)
    total = hm.sum()
    out = {"f0_hz": round(float(np.median(fks)), 2), "frames": len(frames)}
    out["h1_db"] = round(_db(hm[0] / total), 1)
    out["body_db"] = round(_db(hm[:3].sum() / total), 1)
    out["centroid_h"] = round(float(np.sum(ks * hm) / total), 2)  # in harmonics
    out["centroid_hz"] = round(float(np.sum(ks * hm) / total * np.median(fks)))
    out["noise_db"] = round(_db(nm.sum() / total), 1)
    lv = 10 * np.log10(np.maximum(harm.sum(axis=1), 1e-30))
    span = max(int(0.5 * fs / hop) | 1, 5)
    out["level_sd_db"] = round(_detrended_sd(lv, span), 3)
    out["pitch_sd_c"] = round(_detrended_sd(1200 * np.log2(fks / np.median(fks)), span), 2)
    out["level_range_db"] = round(float(np.ptp(lv)), 2)
    for (lo, hi), key in zip(BANDS, BAND_KEYS, strict=True):
        sel = (ks * f0 >= lo) & (ks * f0 < hi)
        if not sel.any() or hm[sel].sum() <= 0:
            continue
        out[f"b{key}"] = round(_db(hm[sel].sum() / total), 1)
        out[f"n{key}"] = round(_db(nm[sel].sum() / hm[sel].sum()), 1)
        band = 10 * np.log10(np.maximum(harm[:, sel].sum(axis=1), 1e-30))
        out[f"sd{key}"] = round(_detrended_sd(band - lv, span), 3)  # the band re the whole
    out["harm_db"] = [round(_db(v / total), 1) for v in hm[:40]]
    st = ls.steadiness(x, x, fs, float(np.median(fks)))
    out |= {k: st[k] for k in ("cyc_sd_db", "per_sd_c", "alt_db")}
    return out


def held(x: np.ndarray, fs: float) -> np.ndarray | None:
    """The middle half of a note's sounding part (within 20 dB of its loudest 10 ms)."""
    hop = int(0.01 * fs)
    env = np.sqrt(np.convolve(x * x, np.ones(hop) / hop, "same"))[::hop]
    on = np.flatnonzero(env > env.max() * 10 ** (-20 / 20))
    if on.size < 40:
        return None
    a, b = int(on[0]) * hop, int(on[-1]) * hop
    q = (b - a) // 4
    return x[a + q : b - q]


# --- refs -----------------------------------------------------------------------------------


def _phil(path: Path):
    import soundfile as sf

    from tutti.performance import align

    x, fs = sf.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    seg = held(x, fs)
    if seg is None:
        return None
    trk = align.pitch_track(seg, fs, fmin=140.0, fmax=1600.0, hop_s=0.01)
    pm = trk.midi[np.isfinite(trk.midi)]
    if pm.size < 5:
        return None
    m = float(np.median(pm))
    st = tone_stats(seg, fs, hz(m))
    return None if st is None else (PHIL_DYN[path.stem.split("_")[3]], round(m), st)


def step_refs(workers: int) -> None:
    from tutti.core import reference

    files = [p for p in sorted(PHIL.glob("*_normal.mp3"))
             if p.stem.split("_")[2] in ("1", "15", "long", "very-long")
             and p.stem.split("_")[3] in PHIL_DYN]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = [g for g in ex.map(_phil, files, chunksize=4) if g]
    res: dict = {"philharmonia": {}, "iowa": {}}
    for dyn, m, st in got:
        res["philharmonia"].setdefault(dyn, {}).setdefault(str(m), []).append(st)
    for dyn in DYNS:
        for octave in reference.TRUMPET.octaves:
            for m, seg in reference.notes(dyn, octave, reference.TRUMPET).items():
                st = tone_stats(seg, 44100.0, hz(m))
                if st and abs(1200 * math.log2(st["f0_hz"] / hz(m))) < 60:
                    res["iowa"].setdefault(dyn, {}).setdefault(str(m), []).append(st)
    save("refs", res)
    for who, dyns in res.items():
        print(who, {d: sum(len(v) for v in rows.values()) for d, rows in dyns.items()})


# --- ours -----------------------------------------------------------------------------------


def _ours(args):
    m, dyn, seed = args
    from dataclasses import replace

    from tutti.brass import trumpet_player as tp
    from tutti.woodwind import study

    ln = [tp.LineNote(m, 0.2, 1.6, False, lab.DYNAMICS[dyn])]
    hab = replace(tp.EXACT, swell_db=0.0)
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), 2.1, hab, seed, moves=moves)
    horn, net = lab.net_for()
    y = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD_AXIS)["radiated"]
    y48 = np.asarray(study.to48(y), dtype=float)
    seg = held(y48, 48000.0)
    if seg is None or not np.all(np.isfinite(y)):
        return m, dyn, seed, None
    return m, dyn, seed, tone_stats(seg, 48000.0, hz(m))


def step_ours(workers: int, seeds) -> None:
    jobs = [(m, dyn, s) for m in NOTES for dyn in DYNS for s in seeds]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_ours, jobs))
    res: dict = {}
    for m, dyn, _seed, st in got:
        if st:
            res.setdefault(dyn, {}).setdefault(str(m), []).append(st)
    save("ours", res)


# --- where the listener is ------------------------------------------------------------------

# degrees off the bell's axis, at Iowa's 5 ft; 45 is the trumpet's listening point since
# 2026-12-13 (trumpet_lab.RAD, the user's ear on this study's takes), the axis (0) the study's
# start and still the fits' point (trumpet_lab.RAD_AXIS)
ANGLES = (0, 10, 20, 30, 40, 45, 50, 60, 90)
# The loud end's balance over the register (an experiment; design). GC's ff, which the
# breath's map is fitted to, rises 8 dB an octave from E3 to B flat 5 (92 -> 112 dB(A));
# Iowa's player's ff rises 4.7 (one take per file: `loud_spread`), his pp 7.2 like ours
# (8.6). So at ff the low notes are played up and the top held back, by up to
# FF_BALANCE_DB at the range's ends (the loud bound's 3 dB), nothing at G4, and nothing at
# mf and under.
FF_BALANCE_DB = 3.0
FF_PIVOT = 67
FF_SPAN = 15.0


def balance_db(midi: int, vel: float) -> float:
    share = min(max((vel - lab.DYNAMICS["mf"]) / (1.0 - lab.DYNAMICS["mf"]), 0.0), 1.0)
    return share * FF_BALANCE_DB * min(max((FF_PIVOT - midi) / FF_SPAN, -1.0), 1.0)


VIEWS = tuple(f"a{a}" for a in ANGLES) + ("room",)


def views(horn) -> dict:
    """The listening points as ``radiation.Prepared`` (one load, so one run of the horn serves
    them all): ``aNN`` the bell's far field NN degrees off its axis at 5 ft (the BEM's pattern,
    ``bell.responses``' ``far``), ``room`` the pattern's power average over the sphere (what a
    room's reverberant field is fed) with the axis' phase."""
    from dataclasses import replace

    from tutti.brass import radiation

    out = {}
    for a in ANGLES:
        radiation.POINTS[f"a{a}"] = (radiation.POINTS["iowa"][0], float(a))
        out[f"a{a}"] = radiation.prepare(horn, replace(lab.RAD_AXIS, point=f"a{a}"))
    out["a0"] = radiation.prepare(horn, lab.RAD_AXIS)  # the axis: the near field's solution
    r = radiation.bem(lab.RAD_AXIS)
    th = np.radians(r["theta_deg"])
    w = np.sin(th)
    w[[0, -1]] = np.sin(np.radians(2.5)) / 2  # the caps' share
    power = np.sqrt((np.abs(r["far"]) ** 2 * w).sum(axis=1) / w.sum())
    h0 = radiation.transfer(lab.RAD_AXIS, r)
    h = power / radiation.POINTS["iowa"][0] * np.exp(1j * np.angle(h0))
    out["room"] = replace(out["a0"], fir=radiation.fir(lab.RAD_AXIS, h))
    return out


def pattern() -> None:
    """The bell's pattern per band: each angle's level re the axis, the power average's."""
    from tutti.brass import radiation

    r = radiation.bem(lab.RAD_AXIS)
    f, far = r["f_hz"], np.abs(r["far"]) ** 2
    th = np.radians(r["theta_deg"])
    w = np.sin(th)
    w[[0, -1]] = np.sin(np.radians(2.5)) / 2
    print("== the bell's pattern (BEM): dB re the axis per band, at the angles and the power "
          "average over the sphere")  # fmt: skip
    print("   band        " + " ".join(f"{a:5d}" for a in ANGLES) + "   room")
    for lo, hi in ((250, 500), (500, 1000), *BANDS[1:]):
        sel = (f >= lo) & (f < hi)
        cells = []
        for a in ANGLES:
            j = int(np.argmin(np.abs(r["theta_deg"] - a)))
            cells.append(_db(far[sel, j].mean() / far[sel, 0].mean()))
        room = _db(((far[sel] * w).sum(axis=1) / w.sum()).mean() / far[sel, 0].mean())
        print(f"   {lo:5d}-{hi:5d} " + " ".join(f"{c:5.1f}" for c in cells) + f"  {room:5.1f}")


def _angle(args):
    m, dyn, seed, balance = args
    from dataclasses import replace

    from tutti.brass import trumpet_player as tp
    from tutti.woodwind import study

    db = balance_db(m, lab.DYNAMICS[dyn]) if balance else 0.0
    ln = [tp.LineNote(m, 0.2, 1.6, False, lab.DYNAMICS[dyn], db)]
    moves: list = []
    ctl = tp.controls(ln, tension.chart(), 2.1, replace(tp.EXACT, swell_db=0.0), seed, moves=moves)
    horn, net = lab.net_for()
    sim = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD_AXIS)
    row = {}
    for view, prep in views(horn).items():
        y = np.asarray(study.to48(prep.radiate(sim["bell"])), dtype=float)
        seg = held(y, 48000.0)
        row[view] = None if seg is None else tone_stats(seg, 48000.0, hz(m))
        if row[view]:
            row[view]["rms_db"] = round(20 * math.log10(float(np.std(seg)) / 2e-5), 2)
    return m, dyn, row


def step_angles(workers: int, seed: int, balance: bool = False) -> None:
    jobs = [(m, dyn, seed, balance) for m in NOTES for dyn in (DYNS[2:] if balance else DYNS)]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_angle, jobs))
    res: dict = {}
    for m, dyn, row in got:
        res.setdefault(dyn, {})[str(m)] = row
    save("balance" if balance else "angles", res)


ANGLE_KEYS = ("b1_2", "b2_4", "b4_8", "b8_16", "noise_db")
THEIRS = {  # ours' dynamic -> (who, their dynamic, semitones either side)
    "pp": (("iowa", "pp", 0), ("philharmonia", "pp", 1)),
    "mf": (("philharmonia", "mf", 2),),
    "ff": (("iowa", "ff", 0), ("philharmonia", "ff", 1), ("philharmonia", "f", 1)),
}


def show_angles(tag: str = "angles") -> None:
    if tag == "angles":
        pattern()
    refs, res = load("refs"), load(tag)
    print(f"== {tag}")
    print("== ours - theirs per listening point: 1-2k / 2-4k / 4-8k / 8-16k re the whole and "
          "what lies between the harmonics (dB; medians over E3-F4, then Bb4-Bb5), and the "
          "rms miss over the four bands")  # fmt: skip
    for dyn in [d for d in DYNS if d in res]:
        for who, their, span in THEIRS[dyn]:
            print(f"   ours {dyn} against {who} {their}")
            for view in VIEWS:
                cells, miss = [], []
                for part in (NOTES[:5], NOTES[5:]):
                    gaps = {k: [] for k in ANGLE_KEYS}
                    for m in part:
                        st = res[dyn][str(m)].get(view)
                        rows = near(refs[who].get(their, {}), m, span)
                        if not st or not rows:
                            continue
                        for k in ANGLE_KEYS:
                            if k in st and med(rows, k) == med(rows, k):
                                gaps[k].append(st[k] - med(rows, k))
                    g = [float(np.median(v)) if v else float("nan") for v in gaps.values()]
                    cells.append(" ".join(f"{v:+6.1f}" for v in g))
                    miss.append(float(np.sqrt(np.nanmean(np.square(g[:4])))))
                both = f"{miss[0]:4.1f} / {miss[1]:4.1f}"
                print(f"      {view:5s} {cells[0]}  |  {cells[1]}   miss {both}")


# --- for the ear ----------------------------------------------------------------------------

LISTEN = ("la_rejouissance", "ave_maria_climax", "ave_maria_opening", "fanfare_ff")
LISTEN_VIEWS = {"axis": "a0", "30deg": "a30", "45deg": "a45", "room": "room"}
HALL_DIRECT = "a30"
# An invented fanfare in B flat (scripts/brass/trumpet_ends.py's): concert MIDI, beats of
# 0.36 s, the note's mark.
FANFARE = ((58, 1 / 3, ""), (58, 1 / 3, ""), (58, 1 / 3, ""), (65, 1, "acc"), (70, 1, "acc"),
           (74, 1, "acc"), (77, 1.5, "marc"), (74, 0.5, ""), (70, 0.5, ""),
           (65, 3, "acc"))  # fmt: skip


def _classics():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "trumpet_classics", ROOT / "scripts" / "brass" / "trumpet_classics.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["trumpet_classics"] = mod
    spec.loader.exec_module(mod)
    return mod


def _listen(args):
    """One performance (the drift on, as heard on 2026-12-13), heard from each point."""
    take, seed, drift, balance = args
    from dataclasses import replace

    import soundfile as sf
    from scipy import signal

    from tutti.brass import trumpet_player as tp
    from tutti.core import common
    from tutti.woodwind import study

    if take == "fanfare_ff":
        line, t = [], 0.3
        for m, beats, art in FANFARE:
            line.append(tp.LineNote(m, t, beats * 0.36, False, lab.DYNAMICS["ff"], 0.0, art))
            t += beats * 0.36
        habits, seconds = tp.Habits(), tp.seconds_of(line)
    else:
        tc = _classics()
        ex = tc.EXCERPTS[take]
        line, _rows = tc.line_of(ex, 1.0 if drift else 0.0, seed)
        habits = tp.LYRICAL if ex.habits == "lyrical" else tp.Habits()
        seconds = tp.seconds_of(line, tc.TAIL_S)
    if balance:
        line = [replace(n, dyn_db=n.dyn_db + balance_db(n.midi, n.vel)) for n in line]
        take += "_balanced"
    moves: list = []
    ctl = tp.controls(
        line, tension.chart(), seconds, replace(habits, drift=drift), seed, moves=moves
    )
    horn, net = lab.net_for()
    sim = tp.simulate(horn, ctl, moves, net, nl=1.0, radiation=lab.RAD_AXIS)
    preps = views(horn)
    heard = {v: np.asarray(study.to48(preps[v].radiate(sim["bell"])), float) for v in preps}
    for label, view in LISTEN_VIEWS.items():
        common.finish("loud/listen", f"{take}_{label}", heard[view], root=OUT.parent)
    # a hall: the direct sound off the axis and the room's reverberation fed by what the bell
    # sends all round (the pattern's power average), mixed as common.finish mixes its plate
    x = heard[HALL_DIRECT]
    wet = signal.fftconvolve(heard["room"], common.plate_response())[: x.size + int(2.5 * 48000)]
    mix = np.pad(x, (0, wet.size - x.size)) + common.PLATE_WET * wet * np.sqrt(
        np.sum(x * x) / max(np.sum(wet * wet), 1e-30)
    )
    mix = mix * common.loudness_gain(mix)
    mix *= min(1.0, 0.99 / float(np.max(np.abs(mix))))
    sf.write(OUT / "listen" / f"{take}_hall.wav", mix.astype(np.float32), 48000, subtype="FLOAT")
    return take


def step_listen(workers: int, seed: int, drift: float, balance: bool = False) -> None:
    from tutti.core import common

    common.plate_response()
    with ProcessPoolExecutor(min(workers, len(LISTEN))) as ex:
        takes = [t for t in LISTEN if not (balance and t == "ave_maria_opening")]
        for take in ex.map(_listen, [(t, seed, drift, balance) for t in takes]):
            print("  ", take)
    print("->", OUT / "listen")


# --- table ----------------------------------------------------------------------------------

SHOW = (
    ("h1_db", "the fundamental re the whole, dB"),
    ("body_db", "h1-h3 re the whole, dB"),
    ("centroid_h", "the centroid, harmonics"),
    ("b1_2", "1-2 kHz re the whole, dB"),
    ("b2_4", "2-4 kHz"),
    ("b4_8", "4-8 kHz"),
    ("b8_16", "8-16 kHz"),
    ("noise_db", "between the harmonics re the whole, dB"),
    ("n1_2", "  the same in 1-2 kHz re the band's harmonics"),
    ("n2_4", "  in 2-4 kHz"),
    ("n4_8", "  in 4-8 kHz"),
    ("n8_16", "  in 8-16 kHz"),
    ("level_sd_db", "the level's movement, dB sd (20 ms frames)"),
    ("sd2_4", "  2-4 kHz re the whole, dB sd"),
    ("sd4_8", "  4-8 kHz re the whole, dB sd"),
    ("pitch_sd_c", "the pitch's movement, c sd"),
    ("cyc_sd_db", "cycle to cycle, dB sd"),
    ("per_sd_c", "the period, c sd"),
)


def med(rows: list[dict], key: str) -> float:
    v = [r[key] for r in rows if r.get(key) is not None and r[key] == r[key]]
    return float(np.median(v)) if v else float("nan")


def near(src: dict, m: int, span: int) -> list[dict]:
    return [st for k, v in src.items() if abs(int(k) - m) <= span for st in v]


def show() -> None:
    refs, ours = load("refs"), load("ours")
    theirs = {"iowa": refs["iowa"], "philharmonia": refs["philharmonia"]}
    for key, label in SHOW:
        print(f"== {label}: ours / Iowa / Philharmonia per note, then ours - theirs' mean")
        for dyn in DYNS:
            cells, gaps = [], []
            for m in NOTES:
                o = med(near(ours.get(dyn, {}), m, 0), key)
                i = med(near(theirs["iowa"].get(dyn, {}), m, 0), key)
                p = med(near(theirs["philharmonia"].get(dyn, {}), m, 1), key)
                cells.append(f"{o:6.1f}/{i:6.1f}/{p:6.1f}")
                ref = np.nanmean([i, p]) if (i == i or p == p) else float("nan")
                gaps.append(o - ref)
            print(f"   {dyn:3s} " + " ".join(cells))
            lows, highs = np.nanmedian(gaps[:5]), np.nanmedian(gaps[5:])
            print(f"       ours - theirs: E3-F4 {lows:+6.1f}   Bb4-Bb5 {highs:+6.1f}")
    print("   notes:", " ".join(name(m) for m in NOTES))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "steps", nargs="+", choices=("refs", "ours", "table", "angles", "where", "listen")
    )
    ap.add_argument("--drift", type=float, default=1.0, help="the listening takes' drift")
    ap.add_argument(
        "--balance", action="store_true", help="the ff balanced over the register (FF_BALANCE_DB)"
    )
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    args = ap.parse_args()
    for step in args.steps:
        if step == "refs":
            step_refs(args.workers)
        elif step == "ours":
            step_ours(args.workers, args.seeds)
        elif step == "angles":
            step_angles(args.workers, args.seeds[0], args.balance)
        elif step == "where":
            show_angles("balance" if args.balance else "angles")
        elif step == "listen":
            step_listen(args.workers, args.seeds[0], args.drift, args.balance)
        else:
            show()


if __name__ == "__main__":
    main()
