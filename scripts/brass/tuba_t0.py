"""The tuba's T0 (docs/brass/TUBA_PLAN.md "T0"): the pitch reader held against real tubists, one
note through the door lip timed, and the first tuba's faults measured again with the new
measures so that later numbers have a "before" from the same measure.

    uv run python scripts/brass/tuba_t0.py reader      # both tubists' notes, both estimates
    uv run python scripts/brass/tuba_t0.py door        # one held note, the door lip, timed
    uv run python scripts/brass/tuba_t0.py same        # lips.simulate == tuba.simulate
    uv run python scripts/brass/tuba_t0.py baseline    # the first tuba, every note, mf / ff

-> reports/brass/tuba2/t0/
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t0"


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / name}", flush=True)


def _reader_row(x: np.ndarray, fs: float, m: int) -> dict:
    chk = lab.pitch_check(x, fs, m)
    f = lab.pitch_hz(x, fs)
    t = lab.tone(x, fs, f)
    # the trumpet's reading (the strongest line from 80 Hz up) and the horn's (near the note
    # if within 15 dB of the strongest, else the strongest from 0.75 f): the traps, for the record
    trumpet_c = ls.cents(ls.line_hz(x, fs), m)
    sp = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size)))
    fr = np.fft.rfftfreq(x.size, 1 / fs)
    near = sp[(fr >= 0.75 * hz(m)) & (fr <= 1.4 * hz(m))].max()
    every = sp[(fr >= 0.75 * hz(m)) & (fr <= 1600.0)].max()
    rel = 20 * np.log10(near / every)
    lo = 0.75 * hz(m)
    horn_f = ls.line_hz(x, fs, lo=lo, hi=1.4 * hz(m)) if rel >= -15 else ls.line_hz(x, fs, lo=lo)
    return {
        **chk,
        "trumpet_reader_c": round(trumpet_c, 1),
        "horn_reader_c": round(ls.cents(horn_f, m), 1),
        "h1_under_db": round(lab.h1_under_db(t), 1),
        "strongest": lab.strongest(t),
        "rad_h_db": [round(float(v), 1) for v in t.harmonics_db[:10]],
        "seconds": round(x.size / fs, 2),
    }


def reader() -> None:
    """Every note of both tubists at mf and ff: YIN's pitch against the harmonic comb's, and
    what the trumpet's and the horn's readers would have said."""
    out: dict = {}
    for dyn in ("pp", "mf", "ff"):
        rows = {}
        for m in sorted(lab.tinysol_files(dyn)):
            x, fs = lab.tinysol(m, dyn)
            rows[tuba.name_of(m)] = _reader_row(x, fs, m)
        out[f"tinysol_{dyn}"] = rows
        rows = {}
        for m, (x, fs) in sorted(lab.iowa(dyn).items()):
            if x.size < 0.3 * fs:
                continue
            rows[tuba.name_of(m)] = _reader_row(x, fs, m)
        out[f"iowa_{dyn}"] = rows
    summary = {}
    for k, rows in out.items():
        v = list(rows.values())
        if not v:
            continue

        def frac(key: str, v=v) -> str:
            return f"{sum(abs(r[key]) < 50 for r in v)} / {len(v)}"

        summary[k] = {
            "notes": len(v),
            "agree": sum(r["agree"] for r in v),
            "yin_within_50c": frac("yin_c"),
            "comb_within_50c": frac("comb_c"),
            "trumpet_reader_within_50c": frac("trumpet_reader_c"),
            "horn_reader_within_50c": frac("horn_reader_c"),
            "h1_under_db_median": round(float(np.median([r["h1_under_db"] for r in v])), 1),
        }
        print(k, summary[k], flush=True)
    save("reader.json", {"summary": summary, "notes": out})


def door(note: str, ratio: float, seconds: float) -> None:
    """One held note on the first tuba's tube through the trumpet's door lip, in Rust, timed."""
    m = tuba.midi_of(note)
    geo = lab.tube()
    t = time.perf_counter()
    r = lab.held(m, ratio, seconds=seconds, geo=geo)
    dt = time.perf_counter() - t
    r["wall_s"] = round(dt, 2)
    r["x_real_time"] = round(dt / seconds, 2)
    print(json.dumps(r, indent=1), flush=True)
    save(f"door_{note}.json", r)


def same() -> None:
    """The first tuba's own path (``tuba.blow``: brass.simulate in Python) against
    ``lab.old_blow`` (lips.simulate with brass.py's lip, the tuba's rest opening, Rust): the
    two must agree before the old tuba's faults are re-measured on the faster path."""
    geo = lab.old_tuba()
    m = tuba.midi_of("A#2")
    t = time.perf_counter()
    a = tuba.blow(geo, m, seconds=1.0)
    ta = time.perf_counter() - t
    t = time.perf_counter()
    b = lab.old_blow(geo, m, seconds=1.0, engine="rust")
    tb = time.perf_counter() - t
    n = min(a["mouthpiece"].size, b["mouthpiece"].size)
    d = float(np.max(np.abs(a["mouthpiece"][:n] - b["mouthpiece"][:n])))
    s = float(np.max(np.abs(a["mouthpiece"][:n])))
    r = {"max_abs_diff_pa": d, "max_abs_pa": s, "rel": d / s, "python_s": round(ta, 2),
         "rust_s": round(tb, 2), "n": n}  # fmt: skip
    print(r, flush=True)
    save("same.json", r)


def _base_job(args):
    m, vel = args
    geo = lab.old_tuba()
    out = lab.old_blow(geo, m, vel=vel, seconds=2.0)
    r = lab.measure(out, m, 1.0)
    r["slot_ratio"] = geo.ratio(m)
    return tuba.name_of(m), vel, r


def baseline(workers: int) -> None:
    """The first tuba (one-mode lip, its breath law, its slots and slide), every note held 2 s
    at mf (vel 0.5) and ff (1), measured with the tuba's measures; beside each, the nearest
    notes of both tubists (h1 under the strongest harmonic)."""
    jobs = [(m, v) for v in (0.5, 1.0) for m in tuba.NOTES]
    t = time.perf_counter()
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_base_job, jobs))
    print(f"{len(jobs)} notes in {time.perf_counter() - t:.0f} s", flush=True)
    refs = {}
    for dyn in ("mf", "ff"):
        ref_rows = {}
        for m in tuba.NOTES:
            row = {}
            ts = lab.tinysol(m, dyn)
            if ts is not None:
                x, fs = ts
                f = lab.pitch_hz(x, fs)
                row["tinysol_h1_under_db"] = round(lab.h1_under_db(lab.tone(x, fs, f)), 1)
            ref_rows[tuba.name_of(m)] = row
        io = lab.iowa(dyn)
        for m, (x, fs) in io.items():
            # Iowa's tuba is in C, a whole tone higher: compared by sounding pitch
            if tuba.name_of(m) in ref_rows and x.size > 0.3 * fs:
                f = lab.pitch_hz(x, fs)
                ref_rows[tuba.name_of(m)]["iowa_h1_under_db"] = round(
                    lab.h1_under_db(lab.tone(x, fs, f)), 1
                )
        refs[dyn] = ref_rows
    table: dict = {"mf": {}, "ff": {}}
    for name, vel, r in res:
        dyn = "mf" if vel == 0.5 else "ff"
        table[dyn][name] = {**r, **refs[dyn].get(name, {})}
    for dyn in ("mf", "ff"):
        rows = table[dyn]
        spk = [r for r in rows.values() if r.get("speaks")]
        c = np.array([r["cents"] for r in spk])
        print(dyn, f"speaks {len(spk)} / {len(rows)}; cents median {np.median(c):+.1f}, "
              f"rms {np.sqrt(np.mean(c**2)):.1f}", flush=True)  # fmt: skip
        for name, r in rows.items():
            if r.get("speaks"):
                print(f"  {name:4s} {r['cents']:+7.1f} c (comb {r['comb_c']:+7.1f})  h1 under "
                      f"{r['h1_under_db']:5.1f} dB (TinySOL {r.get('tinysol_h1_under_db')}, "
                      f"Iowa {r.get('iowa_h1_under_db')})  strongest h{r['strongest']}",
                      flush=True)  # fmt: skip
            else:
                print(f"  {name:4s} silent", flush=True)
    save("baseline.json", table)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("reader")
    d = sub.add_parser("door")
    d.add_argument("--note", default="A#1")
    d.add_argument("--ratio", type=float, default=1.15)
    d.add_argument("--seconds", type=float, default=2.0)
    sub.add_parser("same")
    b = sub.add_parser("baseline")
    b.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "reader":
        reader()
    elif a.cmd == "door":
        door(a.note, a.ratio, a.seconds)
    elif a.cmd == "same":
        same()
    else:
        baseline(a.workers)


if __name__ == "__main__":
    main()
