"""Gap B, check 1: what in the player's soft start takes D5, E5 and F5 off their note?

Each of the four rows with no window (D5 and E5 at vel 0.25, F5 at 0 and 0.25) and two controls
that have one (D sharp 5 at 0.25, D5 at mf), from silence on the steepened bore, with the
player's start changed one thing at a time:

- ``player``: as the player plays it (PLAIN);
- ``no_scoop``: the tongued onset's scoop off (``onset_cents`` 0);
- ``lips_still``: the lips on the row's tension from the first sample (no scoop, and no lips
  following the breath through its rise);
- ``breath_with``: the breath rising as the tongue opens, not built behind it
  (``breath_lead_s`` 0);
- ``fast_tongue``: the tongue opening in 4 ms (the lab's 10 ms start is between);
- ``held``: ``trombone_lab.controls`` (the lab's start: the breath over 20 ms with a 10 ms
  tongue, the lips still), the row's own breath and lips;
- ``linear``: the player's start on the linear bore (``nl`` 0);
- ``scoop_up``: the lips start 30 c over the row and settle down (the scoop turned round).

Each also with the lips 37.5 c higher for the whole note. Read: the period by autocorrelation
0.18-0.54 s in (as the window's), the three strongest lines of the mouthpiece pressure there, and
the same over the first 60 ms.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/b1_start.py [--workers 4]
"""

from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
from common import FS_SIM, ROOT, LineNote, P, acf_cents, controls, hz, lab, run, save, tb, ts

ROWS = (("D5", 0.25), ("E5", 0.25), ("F5", 0.0), ("F5", 0.25), ("D#5", 0.25), ("D5", 0.5))
VARIANTS = ("player", "no_scoop", "lips_still", "breath_with", "fast_tongue", "held", "linear",
            "scoop_up")  # fmt: skip
RAISES = (0.0, 37.5)
T_ON, NOTE_S = 0.15, 0.6


def top_lines(x, t0: float, t1: float, count: int = 3) -> list:
    """The strongest lines of ``x`` over t0..t1: (Hz, dB re 1 Pa rms), a Hann window."""
    y = np.asarray(x, float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    w = np.hanning(y.size)
    sp = np.abs(np.fft.rfft((y - y.mean()) * w)) * 2 / w.sum() / math.sqrt(2)
    f = np.fft.rfftfreq(y.size, 1 / FS_SIM)
    sp[f < 40] = 0.0
    out = []
    for _ in range(count):
        i = int(np.argmax(sp))
        if sp[i] <= 0:
            break
        out.append([round(float(f[i]), 1), round(20 * math.log10(max(float(sp[i]), 1e-9)), 1)])
        sp[(f > 0.92 * f[i]) & (f < 1.08 * f[i])] = 0.0
    return out


def _take(args):
    name, vel, variant, raise_c = args
    m = tb.midi_of(name)
    path = json.loads((ROOT / "reports/brass/trombone/dynamics/path_nl.json").read_text("utf-8"))
    p = next(q for q in path[name]["path"] if float(q["vel"]) == vel)
    f_row = p["ratio"] * hz(m)
    h = P.PLAIN
    ln = [LineNote(m, T_ON, NOTE_S, False, vel)]
    nl = 1.0
    if variant == "no_scoop":
        ln = [replace(ln[0], own=(("onset_cents", 0.0),))]
    elif variant == "scoop_up":
        ln = [replace(ln[0], own=(("onset_cents", 30.0),))]
    elif variant == "breath_with":
        h = replace(h, breath_lead_s=0.0)
    elif variant == "fast_tongue":
        h = replace(h, tongue_release_s=0.004)
    elif variant == "linear":
        nl = 0.0
    ctl, ext, emb = controls(ln, h)
    if variant == "lips_still":
        ctl.lip_hz = np.full_like(ctl.lip_hz, f_row)
    if variant == "held":
        pa = p["breath_x"] * lab.breath_mf_pa(m)
        c = lab.controls(m, p["ratio"], pa, ctl.lip_hz.size / FS_SIM)
        i = int((T_ON - h.lead_s - 0.01) * FS_SIM)  # the lab's tongue opens 10-20 ms in
        for key in ("mouth_pa", "tongue", "lip_hz"):
            a = getattr(c, key)
            setattr(ctl, key, np.concatenate([np.full(i, a[0]), a[: a.size - i]]))
    if raise_c:
        ctl.lip_hz = ctl.lip_hz * 2 ** (raise_c / 1200)
    out = run(ctl, ext, emb, nl=nl)
    x = out["mouthpiece"]
    return {
        "note": name, "vel": vel, "variant": variant, "raise_c": raise_c,
        "cents": acf_cents(x, hz(m), T_ON + 0.18, T_ON + 0.54),
        "lines": top_lines(x, T_ON + 0.18, T_ON + 0.54),
        "first_60ms": top_lines(x, T_ON - 0.02, T_ON + 0.04, 2),
        "at_120ms": top_lines(x, T_ON + 0.06, T_ON + 0.18, 2),
        "partial": lab.CHART[m][1], "note_hz": round(hz(m), 1),
    }  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    lab.ready(lab.GEO, "power")
    assert ts is not None
    jobs = [(n, v, var, c) for n, v in ROWS for c in RAISES for var in VARIANTS]
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(_take, jobs, chunksize=1))
    for n, v in ROWS:
        for c in RAISES:
            print(f"{n} vel {v} raise {c:+.1f}")
            for r in rows:
                if (r["note"], r["vel"], r["raise_c"]) != (n, v, c):
                    continue
                cs = "-" if r["cents"] is None else f"{r['cents']:+7.1f}"
                print(f"   {r['variant']:12s} {cs} c | lines {r['lines']} | first 60 ms"
                      f" {r['first_60ms']} | at 120 ms {r['at_120ms']}")  # fmt: skip
    save("b1_start", rows)


if __name__ == "__main__":
    main()
