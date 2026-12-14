"""The trumpet past the measured player's range: louder than his ff, softer than his pp
(docs/brass/TRUMPET_PLAN.md "Past ff and under pp"; the user, 2026-12-13: "a really loud and
abrasive trumpet note ... let's experiment and see if we can get that louder range").

The lips' path against the breath (config "dynamics", scripts/brass/trumpet_dynamics.py) runs
past Fletcher & Tarnopolsky's GC at both ends: this plays along it and measures what is there.

    refs    real players' held notes by dynamic: the Philharmonia trumpeter's pianissimo / forte /
            fortissimo single notes and Iowa's pp / mf / ff scales. Per note: the bands' shares of
            the whole (1-2, 2-4, 4-8, 8-16 kHz, dB), the centroid, F&T's Fig. 9 measure (the
            frequency above which every harmonic is 20 dB under the strongest). Their levels are
            not comparable (normalized files), their spectra are.
    loud    our notes held at ff, then every STEP_DB over it to the path's top, through the player
            with nothing random, at F&T's point (1 m on axis): the breath, the level in dB(A), the
            pitch, steady or not, the same spectrum measures. --listen: each note alone at
            -20 LUFS and a ladder per pitch at its true relative levels (the ladder as a whole at
            -20 LUFS). --seeds: with the player's random part instead.
    soft    the same downward from pp, with the time the note takes to speak.
    table   the tables.

    uv run python scripts/brass/trumpet_extremes.py refs
    uv run python scripts/brass/trumpet_extremes.py loud --listen

-> reports/brass/trumpet/extremes/ (refs.json, loud.json, soft.json, listen/).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import radiation  # noqa: E402
from tutti.brass import trumpet_lab as lab  # noqa: E402
from tutti.brass import trumpet_tension as tension  # noqa: E402
from tutti.brass.brass import BREATH_K_PA_HZ, FS_SIM, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trumpet" / "extremes"
PHIL = ROOT / "real instrument samples" / "Philharmonia trumpet" / "trumpet"
FT_POINT = radiation.Radiation(point="ft_1m")
BANDS = ((1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000))
NOTES = (52, 55, 58, 62, 65, 70, 74, 77, 82)  # E3 G3 Bb3 D4 F4 Bb4 D5 F5 Bb5
STEP_DB = 4.0
N_STEPS = 6
CALM = {"swell_db": 0.0, "breath_wander": 0.0, "lip_wander_cents": 0.0, "lip_scatter_cents": 0.0}
NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")


def name(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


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


def spectrum(x: np.ndarray, fs: float, f0: float) -> dict:
    """A held stretch's tone: each band's share of 50 Hz - 16 kHz (dB), the centroid (Hz) and
    F&T's Fig. 9 measure (kHz: the highest harmonic within 20 dB of the strongest)."""
    x = np.asarray(x, dtype=float) - np.mean(x)
    f, p = signal.welch(x, fs, nperseg=min(1 << 14, 1 << int(np.log2(x.size))))
    w = (f >= 50) & (f < 16000)
    total = max(float(p[w].sum()), 1e-300)
    out = {
        f"b{lo // 1000}_{hi // 1000}": round(
            10 * math.log10(max(float(p[(f >= lo) & (f < hi)].sum()) / total, 1e-12)), 1
        )
        for lo, hi in BANDS
    }
    out["centroid_hz"] = round(float(np.sum(f[w] * p[w]) / total))
    m = (f > 0.94 * f0) & (f < 1.06 * f0)
    f0 = float(f[m][np.argmax(p[m])]) if np.any(m) else f0
    lv = []
    for k in range(1, int(16000 / f0) + 1):
        sel = (f > k * f0 * 0.97) & (f < k * f0 * 1.03)
        lv.append(10 * math.log10(max(float(p[sel].max()), 1e-30)) if np.any(sel) else -300.0)
    lv = np.array(lv)
    above = np.flatnonzero(lv > lv.max() - 20.0)
    out["width_khz"] = round(float((above[-1] + 1) * f0) / 1e3, 2)
    out["f0_hz"] = round(f0, 1)
    return out


# --- refs -----------------------------------------------------------------------------------


def _phil(path: Path):
    import soundfile as sf

    from tutti.performance import align

    x, fs = sf.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    hop = int(0.01 * fs)
    env = np.sqrt(np.convolve(x * x, np.ones(hop) / hop, "same"))[::hop]
    on = np.flatnonzero(env > env.max() * 10 ** (-20 / 20))
    if on.size < 30:
        return None
    a, b = int(on[0]) * hop, int(on[-1]) * hop
    q = (b - a) // 4
    seg = x[a + q : b - q]
    trk = align.pitch_track(seg, fs, fmin=140.0, fmax=1600.0, hop_s=0.01)
    pm = trk.midi[np.isfinite(trk.midi)]
    if pm.size < 5:
        return None
    m = float(np.median(pm))
    return path.stem.split("_")[3], round(m), spectrum(seg, fs, hz(m))


def step_refs(workers: int) -> None:
    from tutti.core import reference

    files = [p for p in sorted(PHIL.glob("*_normal.mp3"))
             if p.stem.split("_")[2] in ("1", "15", "long", "very-long")
             and p.stem.split("_")[3] in ("pianissimo", "forte", "fortissimo")]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = [g for g in ex.map(_phil, files, chunksize=4) if g]
    res: dict = {"philharmonia": {}, "iowa": {}}
    for dyn, m, sp in got:
        res["philharmonia"].setdefault(dyn, {}).setdefault(str(m), []).append(sp)
    for dyn in ("pp", "mf", "ff"):
        for octave in reference.TRUMPET.octaves:
            for m, seg in reference.notes(dyn, octave, reference.TRUMPET).items():
                sp = spectrum(seg, 44100.0, hz(m))
                if abs(1200 * math.log2(sp["f0_hz"] / hz(m))) < 60:
                    res["iowa"].setdefault(dyn, {}).setdefault(str(m), []).append(sp)
    save("refs", res)
    show_refs()


KEYS = ("b1_2", "b2_4", "b4_8", "b8_16", "width_khz")


def ref_at(refs: dict, who: str, dyn: str, m: int, span: int = 2) -> dict | None:
    """A player's median tone on the notes within ``span`` semitones of ``m`` at a dynamic."""
    rows = [sp for k, v in refs[who].get(dyn, {}).items() if abs(int(k) - m) <= span for sp in v]
    if not rows:
        return None
    return {k: round(float(np.median([r[k] for r in rows])), 1) for k in KEYS} | {"n": len(rows)}


def fmt(sp: dict | None) -> str:
    if sp is None:
        return " " * 38
    return (f"{sp['b1_2']:6.1f} {sp['b2_4']:6.1f} {sp['b4_8']:6.1f} {sp['b8_16']:6.1f}"
            f"  {sp['width_khz']:5.1f} kHz")  # fmt: skip


def show_refs() -> None:
    refs = load("refs")
    print("== real players, per note +-2 semitones: 1-2k  2-4k  4-8k  8-16k (dB re the whole),"
          " the 20 dB width")  # fmt: skip
    for who, dyns in (("philharmonia", ("pianissimo", "forte", "fortissimo")),
                      ("iowa", ("pp", "mf", "ff"))):  # fmt: skip
        for dyn in dyns:
            print(f"  {who} {dyn}")
            for m in NOTES:
                sp = ref_at(refs, who, dyn, m)
                if sp:
                    print(f"    {name(m):4s} {fmt(sp)}  ({sp['n']} notes)")


# --- ours -----------------------------------------------------------------------------------


def unbound() -> None:
    """Lifts the player's loud bound in this process (``trumpet_lab.LOUD_*``): this study
    measures what lies past it."""
    lab.LOUD_OVER_FF_DB = lab.LOUD_MAX_DBA = math.inf


def _play(args):
    end, m, k, seed, over, keep = args
    unbound()
    from dataclasses import replace

    from tutti.brass import lips
    from tutti.brass import trumpet_player as tp
    from tutti.performance import align

    vel, db = (1.0, k * STEP_DB) if end == "loud" else (0.0, -k * STEP_DB)
    ln = [tp.LineNote(m, 0.2, 1.4, False, vel, db)]
    hab = replace(tp.EXACT, **(CALM if seed == 0 else {"swell_db": 0.0}), **over)
    ctl = tp.controls(ln, tension.chart(), 1.9, hab, max(seed, 1))
    horn, net = lab.net_for()
    sim = lips.simulate(horn, ctl, lab.LIP, net, nl=1.0, radiation=FT_POINT)
    y = sim["radiated"]
    if not np.all(np.isfinite(y)):
        return end, m, k, seed, None, None
    mid = slice(int(0.7 * FS_SIM), int(1.5 * FS_SIM))
    body = {
        "open_mm": round(float(sim["lips"][mid].max()) * 1e3, 2),  # the lips' widest opening
        "shut": round(float(np.mean(sim["lips"][mid] < 1e-5)), 2),  # the cycle's share shut
        "flow_l_s": round(float(sim["flow"][mid].mean()) * 1e3, 3),  # the air used
        "cup_kpa": round(float(np.abs(sim["mouthpiece"][mid]).max()) / 1e3, 1),
    }
    df = _load("df", "trumpet_door_fit.py")
    h = tension.note_health(y, FS_SIM, [(0.2, m, 1.4)])[0]
    tk = align.pitch_track(y, FS_SIM, fmin=140.0, fmax=1500.0, hop_s=0.01)
    sel = (tk.t_s >= 0.7) & (tk.t_s <= 1.5) & np.isfinite(tk.midi)
    held = y[int(0.7 * FS_SIM) : int(1.5 * FS_SIM)]
    pa = float(np.median(ctl.mouth_pa[int(0.7 * FS_SIM) : int(1.5 * FS_SIM)]))
    # the time to speak: from the written onset to within 6 dB of the held level (5 ms frames)
    w = int(0.005 * FS_SIM)
    lv = 10 * np.log10(np.maximum(np.convolve(y * y, np.ones(w) / w, "same")[::w], 1e-30))
    top = float(np.median(lv[int(0.7 / 0.005) : int(1.5 / 0.005)]))
    up = np.flatnonzero(lv[int(0.2 / 0.005) :] >= top - 6.0)
    row = {
        "asked_db": db, "pa": round(pa), "over": round(pa / (BREATH_K_PA_HZ * hz(m)), 3),
        "dba": round(df.a_weighted_db(held, FS_SIM), 2),
        "cents": round(float(100 * (np.median(tk.midi[sel]) - m)), 1) if sel.any() else None,
        "on_pitch": h["on_pitch"], "steady": h["steady"], "cyc_sd_db": h["cyc_sd_db"],
        "alt_db": h["alt_db"], "speaks_ms": round(float(up[0]) * 5.0) if up.size else None,
        **spectrum(held, FS_SIM, hz(m)), **body,
    }  # fmt: skip
    # measured at F&T's point, heard at the listener's (trumpet_lab.RAD)
    return end, m, k, seed, row, (lab.heard(horn, sim) if keep else None)


def step_play(end: str, notes, seeds, workers: int, listen: bool, over: dict, tag: str) -> None:
    from tutti.core import common
    from tutti.woodwind import study

    radiation.bem(FT_POINT)
    jobs = [(end, m, k, s, over, listen and s == seeds[0])
            for m in notes for k in range(N_STEPS + 1) for s in seeds]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_play, jobs, chunksize=1))
    path = OUT / f"{end}{tag}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for _e, m, k, s, row, _y in got:
        res.setdefault(str(m), {}).setdefault(str(k), {})[str(s)] = row
    save(f"{end}{tag}", res)
    if listen:
        for m in notes:
            ys = [(k, y) for _e, mm, k, _s, _r, y in got if mm == m and y is not None]
            seen: list[int] = []
            parts = []
            for k, y in ys:
                row = res[str(m)][str(k)][str(seeds[0])]
                if seen and row["pa"] == res[str(m)][str(seen[-1])][str(seeds[0])]["pa"]:
                    continue  # the path's end: the same breath again
                seen.append(k)
                y48 = study.to48(y)
                sign = "+" if end == "loud" else "-"
                take = f"{end}{tag}_{name(m)}_{sign}{int(k * STEP_DB):02d}"
                common.finish("extremes/listen", take, y48, root=OUT.parent)
                parts.append(y48)
            if parts:  # the ladder: the steps at their true relative levels
                gap = np.zeros(int(0.15 * 48_000))
                common.finish("extremes/listen", f"{end}{tag}_{name(m)}_ladder",
                              np.concatenate([np.concatenate([p, gap]) for p in parts]),
                              root=OUT.parent)  # fmt: skip
    show(end, tag, notes)


def show(end: str, tag: str = "", notes=NOTES) -> None:
    res = load(f"{end}{tag}")
    try:
        refs = load("refs")
    except FileNotFoundError:
        refs = None
    edge = "ff" if end == "loud" else "pp"
    print(f"== {end}{tag}: per note and step from GC's {edge}: the breath, dB(A) at F&T's point"
          f" (re the {edge} step), the pitch, steady; 1-2k 2-4k 4-8k 8-16k (dB re the whole),"
          " the 20 dB width")  # fmt: skip
    for m in notes:
        steps = res.get(str(m))
        if not steps:
            continue
        print(f"  {name(m)} ({m})")
        if refs:
            for who, dyn in (("philharmonia", "fortissimo" if end == "loud" else "pianissimo"),
                             ("iowa", edge)):  # fmt: skip
                sp = ref_at(refs, who, dyn, m)
                if sp:
                    print(f"    {who + ' ' + dyn:44s} {fmt(sp)}")
        last = None
        for k in sorted(steps, key=int):
            rows = [r for r in steps[k].values() if r]
            if not rows:
                print(f"    step {k}: diverged")
                continue
            r0 = rows[0]
            if last is not None and r0["pa"] == last:
                continue
            last = r0["pa"]
            base = [r for r in res[str(m)]["0"].values() if r][0]["dba"]
            dba = float(np.median([r["dba"] for r in rows]))
            cents = [r["cents"] for r in rows if r["cents"] is not None]
            bad = sum(not r["steady"] or r["on_pitch"] < tension.ON_PITCH for r in rows)
            sp = {k2: float(np.median([r[k2] for r in rows])) for k2 in KEYS}
            ms = [r["speaks_ms"] for r in rows if r["speaks_ms"] is not None]
            print(f"    {r0['asked_db']:+5.0f} dB {r0['pa'] / 1e3:5.1f} kPa {dba:6.1f} dB(A)"
                  f" ({dba - base:+5.1f}) {np.median(cents) if cents else float('nan'):+5.0f} c"
                  f" {'ok ' if not bad else f'{bad}/{len(rows)}'}  {fmt(sp)}"
                  + (f"  speaks {np.median(ms):.0f} ms" if end == "soft" and ms else "")
                  + (f"  | lips {r0['open_mm']:.1f} mm, shut {r0['shut']:.2f}, air"
                     f" {r0['flow_l_s']:.2f} l/s, cup {r0['cup_kpa']:.0f} kPa"
                     if "open_mm" in r0 else ""))  # fmt: skip


def match_listen() -> None:
    """One loudness for the folder's takes. ``common.finish`` lowers a file whose peaks would
    clip at -20 LUFS, and the loud steps' waveforms are spiky (peaks 20 dB and more over their
    loudness), so they came out up to 6 dB quieter than the ff step: every take that is not a
    row of steps (``_ladder``, ``fanfare_ff_fff_blare``) is brought down to the quietest one's
    loudness (dry and plate each)."""
    import pyloudnorm
    import soundfile as sf

    meter = pyloudnorm.Meter(48_000)
    for plate in (False, True):
        files = [p for p in sorted((OUT / "listen").glob("*.wav"))
                 if p.stem.endswith("_plate") == plate
                 and "ladder" not in p.stem and "ff_fff_blare" not in p.stem]  # fmt: skip
        if not files:
            continue
        got = []
        for p in files:
            x, _fs = sf.read(p)
            got.append((p, x, float(meter.integrated_loudness(x))))
        low = min(lu for _p, _x, lu in got)
        for p, x, lu in got:
            if lu - low > 0.05:
                sf.write(p, (x * 10 ** ((low - lu) / 20)).astype(np.float32), 48_000,
                         subtype="FLOAT")  # fmt: skip
        print(f"  listen/ ({'plate' if plate else 'dry'}): {len(files)} takes at {low:.1f} LUFS")


# --- a fanfare ------------------------------------------------------------------------------

# An invented fanfare in B flat (concert MIDI, beats of 0.36 s, the note's mark): a tongued
# triplet, accented steps up the chord, a marcato top, a long accented last note.
FANFARE = ((58, 1 / 3, ""), (58, 1 / 3, ""), (58, 1 / 3, ""), (65, 1, "acc"), (70, 1, "acc"),
           (74, 1, "acc"), (77, 1.5, "marc"), (74, 0.5, ""), (70, 0.5, ""),
           (65, 3, "acc"))  # fmt: skip
LEVELS = {"ff": 1.0, "fff": lab.DYNAMICS["fff"], "blare": 1.5}  # velocities (blare: ff + 12 dB)


def _fanfare(args):
    level, seed = args
    unbound()
    from tutti.brass import lips
    from tutti.brass import trumpet_player as tp
    from tutti.woodwind import study

    ln, t = [], 0.3
    for m, beats, art in FANFARE:
        ln.append(tp.LineNote(m, t, beats * 0.36, False, LEVELS[level], 0.0, art))
        t += beats * 0.36
    ctl = tp.controls(ln, tension.chart(), tp.seconds_of(ln), tp.EXACT, seed)
    horn, net = lab.net_for()
    sim = lips.simulate(horn, ctl, lab.LIP, net, nl=1.0, radiation=FT_POINT)
    y = sim["radiated"]
    if not np.all(np.isfinite(y)):
        return level, seed, None, None
    long = [(n.onset_s, n.midi, 0.7 * n.dur_s) for n in ln if n.dur_s >= 0.15]
    health = tension.note_health(y, FS_SIM, long)
    off = [name(m) for (_, m, _), h in zip(long, health, strict=True)
           if h["on_pitch"] < tension.ON_PITCH]  # fmt: skip
    df = _load("df", "trumpet_door_fit.py")
    row = {"off_pitch": off, "notes": len(long),
           "dba": round(df.a_weighted_db(y[int(0.3 * FS_SIM) :], FS_SIM), 1),
           "top_kpa": round(float(ctl.mouth_pa.max()) / 1e3, 1)}  # fmt: skip
    return level, seed, row, study.to48(lab.heard(horn, sim))  # heard at the listener's point


def step_fanfare(seeds, workers: int) -> None:
    from tutti.core import common

    radiation.bem(FT_POINT)
    jobs = [(lv, s) for lv in LEVELS for s in seeds]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_fanfare, jobs, chunksize=1))
    res: dict = {}
    parts = []
    for level, seed, row, y in got:
        res.setdefault(level, {})[str(seed)] = row
        print(f"  {level:6s} seed {seed}: {row}")
        if y is not None and seed == seeds[0]:
            common.finish("extremes/listen", f"fanfare_{level}", y, root=OUT.parent)
            parts.append(y)
    if parts:  # the three in a row at their true relative levels
        common.finish("extremes/listen", "fanfare_ff_fff_blare", np.concatenate(parts),
                      root=OUT.parent)  # fmt: skip
    save("fanfare", res)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("refs", "loud", "soft", "fanfare", "match", "table"))
    ap.add_argument("--notes", nargs="*", type=int, default=list(NOTES))
    ap.add_argument("--seeds", nargs="*", type=int, default=[0],
                    help="0: nothing random; 1..: the player's random part")  # fmt: skip
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--listen", action="store_true")
    ap.add_argument("--set", nargs="*", default=[], metavar="HABIT=VALUE")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    if a.step == "refs":
        step_refs(a.workers)
    elif a.step == "fanfare":
        step_fanfare([s or 1 for s in a.seeds] if a.seeds != [0] else [1, 2, 3], a.workers)
        match_listen()
    elif a.step == "match":
        match_listen()
    elif a.step == "table":
        show_refs()
        for end in ("loud", "soft"):
            for path in sorted(OUT.glob(f"{end}*.json")):
                show(end, path.stem[len(end) :])
    else:
        over = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.set}
        step_play(a.step, a.notes, a.seeds, a.workers, a.listen, over, a.tag)
        if a.listen:
            match_listen()


if __name__ == "__main__":
    main()
