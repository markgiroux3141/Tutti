"""T7 (docs/woodwind/BASSOON_TUNING_HANDOFF.md): slurs on the tuned bassoon with moving fingers, to
test the moving chimneys. Invented phrases that isolate the transitions, at ff, slurred, both
directions, each with the chimneys on and off (the moving fingers alone).

Each transition is judged on the note after the change:

- **arrival:** the new note whole, in its register (the mouthpiece's f0 per window as b3.analyse /
  bassoon_tuning.window_pitch: 'note' in every window of its sustain), and describe.py's sentence
  on the radiated;
- **time:** from the first cover moving to the pitch held within 20 c of the note's own (the
  harmonic f0 in 20 ms frames every 5 ms, held for 30 ms);
- **click:** the clarinet's measure (fingers.py): the 6-16 kHz band in 2 ms frames from 10 ms before
  the change to 80 ms after, its peak in dB re the note's own held median in the same band (the
  clarinet's closings were +17..+25 dB before the soft landing).

    uv run python scripts/woodwind/bassoon_slurs.py run --jobs 12
    uv run python scripts/woodwind/bassoon_slurs.py listen     # T8's files from the saved takes
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/tuning/slurs"
TUNED = ROOT / "config/woodwind/bassoon_tuned.json"  # the tuned instrument (spec, embouchure)
FIRST_S, NOTE_S, LAST_S = 0.8, 0.6, 0.8  # the first note (its attack), each next, the last held

PHRASES = {
    "a_one_finger": ["D3", "E3", "D3"],  # L2 lifts and comes back (WFG: W 12- | W 1--)
    "b_cross": ["B2", "C#3", "B2"],  # R1 lifts, the LH thumb's D and C# press: several at once
    "c_fifth": ["G2", "D3", "G2"],
    "c_octave": ["D2", "D3", "D2"],  # every key and finger but L1 changes
    "d_register": ["F3", "G3", "A#3", "G3"],  # the half hole, then the whisper key's release
    "e_chromatic": ["C2", "C#2", "D2", "D#2", "E2"],
}


def times(notes: list[str]) -> list[float]:
    return [0.0] + [FIRST_S + NOTE_S * k for k in range(len(notes) - 1)]


def dur(notes: list[str]) -> float:
    return FIRST_S + NOTE_S * (len(notes) - 2) + LAST_S if len(notes) > 1 else FIRST_S


def calibrations(n_jobs: int) -> dict:
    """Each phrase's notes calibrated on its reed (bassoon_perform.calibrate_many), cached in
    slurs/press_cal.json."""
    import bassoon_perform as bp

    doc = json.loads(TUNED.read_text(encoding="utf-8"))
    return bp.calibrate_many(list(PHRASES.values()), doc["spec"], doc["embouchure"], n_jobs,
                             OUT / "press_cal.json")  # fmt: skip


def take(args: tuple) -> dict:
    """One phrase on the tuned bassoon (T5's spec and embouchure table), chimneys on or off, each
    note at its press calibrated on the phrase's reed."""
    import bassoon_perform as bp

    name, notes, chim, seed, cal = args
    doc = json.loads(TUNED.read_text(encoding="utf-8"))
    spec, embs = doc["spec"], doc["embouchure"]
    ref = bp.phrase_ref(notes, embs)
    presses = bp.presses_for(notes, embs, cal)
    nts = [bp.Note(n, t) for n, t in zip(notes, times(notes), strict=True)]
    t0 = time.perf_counter()
    r = bp.perform(nts, dur(notes), spec=spec, embs=embs, seed=seed, chimneys=chim,
                   presses=presses)  # fmt: skip
    tag = f"{name}_{'chim' if chim else 'nochim'}"
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"{tag}_harm.npz", rad=r["radiated"], mouth=r["mouthpiece"],
                        fs_rad=r["fs_rad"], fs_trace=r["fs_trace"])  # fmt: skip
    res = judge(r, notes)
    return {"name": name, "tag": tag, "chimneys": chim, "notes": notes, "seed": seed,
            "reed_built_for": ref, "presses_um": presses,
            "elapsed_s": time.perf_counter() - t0, "transitions": res}  # fmt: skip


def _f0_track(x: np.ndarray, fs: float, nom: float, t0: float, t1: float):
    import bassoon_reed_check as chk

    ts, cs = [], []
    w, hop = int(0.02 * fs), int(0.005 * fs)
    for i in range(int(t0 * fs), int(t1 * fs) - w, hop):
        seg = x[i : i + w] - x[i : i + w].mean()
        f0, _ = chk.harmonic_f0(seg, fs, fmin=0.6 * nom)
        ts.append((i + w / 2) / fs)
        cs.append(1200 * math.log2(f0 / nom) if math.isfinite(f0) and f0 > 0 else np.nan)
    return np.array(ts), np.array(cs)


def _band_db(y: np.ndarray, fs: float, t0: float, t1: float) -> tuple[np.ndarray, np.ndarray]:
    from scipy import signal

    sos = signal.butter(6, [6000, 16000], "bandpass", fs=fs, output="sos")
    b = signal.sosfiltfilt(sos, y)
    w = int(0.002 * fs)
    i0, i1 = max(0, int(t0 * fs)), min(y.size, int(t1 * fs))
    fr = np.array([np.sqrt(np.mean(b[i : i + w] ** 2)) for i in range(i0, i1 - w, w)])
    ts = (np.arange(fr.size) * w + i0 + w / 2) / fs
    return ts, 20 * np.log10(fr + 1e-12)


def judge(r: dict, notes: list[str]) -> list[dict]:
    import bassoon_b3 as b3
    import bassoon_legato_ref as lr
    import bassoon_reed_check as chk
    from bassoon_pp_god import refine_f0

    from tutti.woodwind import describe as ds

    fs, fr = r["fs_trace"], r["fs_rad"]
    x = np.asarray(r["mouthpiece"], float)
    y = np.asarray(r["radiated"], float)
    ts = times(notes) + [x.size / fs]
    out = []
    for k in range(1, len(notes)):
        n, tc, tn = notes[k], ts[k], ts[k + 1]
        nom = b3.hz(b3.midi(n))
        # the sustain: four windows from 0.15 s after the change to its end
        edges = np.linspace(int((tc + 0.15) * fs), int((tn - 0.02) * fs), 5).astype(int)
        regs, cents = [], []
        pm = r["notes"][k]["pm_pa"]
        for i0, i1 in zip(edges, edges[1:], strict=False):
            seg = x[i0:i1] - x[i0:i1].mean()
            if np.sqrt(np.mean(seg**2)) < 0.02 * pm:  # window_pitch's floor: silent
                regs.append("none")
                continue
            f0, _ = chk.harmonic_f0(seg, fs, fmin=0.6 * nom)
            if not math.isfinite(f0):
                regs.append("none")
                continue
            c = 1200 * math.log2(f0 / nom)
            g = b3.regime(c)
            if g == "note":
                c = 1200 * math.log2(refine_f0(seg, fs, f0, span_c=20.0) / nom)
                cents.append(c)
            regs.append(g)
        whole = all(g == "note" for g in regs)
        held = float(np.median(cents)) if cents else None
        # the transition's time: the f0 within 20 c of the held pitch for 30 ms
        t_arr = None
        if held is not None:
            tt, cc = _f0_track(x, fs, nom, tc, min(tn, tc + 0.4))
            ok = np.abs(cc - held) <= 20.0
            need = int(round(0.03 / 0.005))
            for i in range(ok.size - need):
                if ok[i : i + need].all():
                    t_arr = float(tt[i] - tc)
                    break
        # the click: the 6-16 kHz peak around the change re the note's own held median
        tb, db = _band_db(y, fr, tc - 0.01, tc + 0.08)
        th, dh = _band_db(y, fr, tc + 0.15, tn - 0.02)
        click = float(db.max() - np.median(dh)) if db.size and dh.size and whole else None
        d = ds.describe(y, fr, b3.midi(n), tc, tn)
        # the glide, blind as on Philharmonia's legato phrases (bassoon_legato_ref): the last frame
        # of the old note's held run to the first of the new one's, on the radiated
        glide = None
        i0, i1 = int(max(0.0, tc - 0.3) * fr), int(min(tn, tc + 0.4) * fr)
        tt, f0 = lr.yin(y[i0:i1], fr)
        rs = lr.runs(tt + i0 / fr, f0)
        old = [q for q in rs if q["t0"] < tc]
        new = [q for q in rs if q["t0"] >= (old[-1]["t1"] if old else tc)
               and (not old or abs(q["c"] - old[-1]["c"]) >= lr.STEP_C)]  # fmt: skip
        if old and new:
            glide = new[0]["t0"] - old[-1]["t1"]
        out.append({"from": notes[k - 1], "to": n, "t_s": tc, "regimes": regs, "whole": whole,
                    "cents": held, "arrive_s": t_arr, "glide_s": glide, "click_db": click,
                    "describe": ds.sentence(d)})  # fmt: skip
    return out


def run(n_jobs: int, seed: int = 1) -> None:
    cal = calibrations(n_jobs)
    jobs = [(nm, ns, chim, seed, cal) for nm, ns in PHRASES.items() for chim in (True, False)]
    rows = []
    with ProcessPoolExecutor(n_jobs) as ex:
        for r in ex.map(take, jobs):
            rows.append(r)
            for t in r["transitions"]:
                arr = "-" if t["arrive_s"] is None else f"{t['arrive_s'] * 1e3:.0f} ms"
                c = "-" if t["cents"] is None else f"{t['cents']:+.0f} c"
                ck = "-" if t["click_db"] is None else f"{t['click_db']:+.1f} dB"
                gl = "-" if t["glide_s"] is None else f"{t['glide_s'] * 1e3:.0f} ms"
                print(f"{r['tag']:22s} {t['from']:>4s}->{t['to']:4s} whole {t['whole']!s:5s} "
                      f"{c:>7s} arrive {arr:>7s} glide {gl:>7s} click {ck:>8s} | "
                      f"{t['describe']}", flush=True)  # fmt: skip
    (OUT / "t7_slurs.json").write_text(json.dumps(rows, indent=1), encoding="utf-8",
                                       newline="\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.jobs, a.seed)


if __name__ == "__main__":
    main()
