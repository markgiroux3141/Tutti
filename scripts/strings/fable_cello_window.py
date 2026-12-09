"""The friction's force window (docs/fable/CELLO_TONE_FABLE.md "The window, second pass"): the open
D under a steady bow at 72 mm (beta 0.104) over a ladder of forces, for the friction law, the
thermal kernel's contact force and the ribbon's number of contact points, at Galluzzo's 0.05 m/s,
the Bach's crossing speed 0.15 m/s and mf's 0.28 m/s.

Galluzzo 2004 measured Helmholtz on a cello D (a rosined rod, 0.05 m/s) between 0.00086 / beta^2
and 0.13 / beta N: 0.08-1.25 N here; scaled with the speed, 0.24-3.75 N at 0.15 m/s and
0.44-7 N at 0.28 m/s.

- law: "g04" (the default: 1.2 at rest down to 0.1), "w03_s08" (0.8 down to 0.4, S08's levels);
- contact_n (``cello.THERMAL_FORCE_N``): the normal force the kernel's contact area is sized
  for. The default 1.7 N is the whole bow's force, given to each of the ribbon's four points; a
  point's own share is a quarter, 0.425 N; one hair's of ~50 in contact 0.034 N (provisional:
  model knowledge);
- points (``violin.RIBBON_POINTS``): 4 the default, 1 a single contact point (Galluzzo's rod).

Values are set on the modules in this process only.

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
    .venv/Scripts/python.exe scripts/strings/fable_cello_window.py \
        [--cases NAME ...] [--string 2 --midi 50]

-> cache/strings/cello/fable/window2.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"
# name -> (law, contact_n, points)
CASES = {
    "g04": ("g04", 1.7, 4),
    "g04_1pt": ("g04", 1.7, 1),
    "s08": ("w03_s08", 1.7, 4),
    "s08_quarter": ("w03_s08", 0.425, 4),
    "s08_hair": ("w03_s08", 0.034, 4),
    "s08_1pt": ("w03_s08", 1.7, 1),
    "g04_quarter": ("g04", 0.425, 4),
}
SPEEDS = (0.05, 0.15, 0.28)
LADDER = {
    0.05: (0.05, 0.1, 0.2, 0.4, 0.8, 1.25, 2.0, 3.0),
    0.15: (0.15, 0.3, 0.6, 1.0, 1.8, 2.7, 4.0, 6.0),
    0.28: (0.3, 0.6, 1.0, 1.8, 2.7, 4.0, 6.0, 9.0),
}


def run(case: str, s: int, m: int, variant: str) -> list[dict]:
    import fable_cello_ear as ear

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    path = CACHE / "window2.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    law, contact, points = CASES[case]
    ce.THERMAL_LAW, ce.THERMAL_FORCE_N, vn.RIBBON_POINTS = law, contact, points
    fs = en.FS_SIM
    a, b = int(0.9 * fs), int(2.1 * fs)
    f0 = 440 * 2 ** ((m - 69) / 12)
    rows = []
    for speed in SPEEDS:
        for force in LADDER[speed]:
            key = f"{variant}:{case}:{s}:{m}:{speed}:{force}"
            if key not in have:
                ev = [Event(0.05, m, True, 0.5), Event(2.2, m, False)]
                ctl, _ = ce.perform_plan(
                    ev, 2.4, seed=7, natural=False, vibrato=False, only_string=s
                )
                ctl.bow_force_n = ctl.bow_force_n * (
                    force / float(np.median(ctl.bow_force_n[a:b, s]))
                )
                ctl.bow_x_m = ctl.bow_x_m * (0.072 / float(np.median(ctl.bow_x_m[a:b])))
                ctl.bow_v_m_s = ctl.bow_v_m_s * (
                    speed / float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
                )
                out = ce.simulate(ctl)
                dv = out["slip"] * np.sign(ctl.bow_v_m_s)[:, None]
                motion = ce.classify_motion(dv[a:b, s], f0, speed, fs)
                # the time to Helmholtz from the bow's start (six slips a period apart)
                i0 = int(0.05 * fs)
                st = ce.slip_starts(dv[i0:, s], speed)
                ok = np.abs(np.diff(st) / (fs / f0) - 1) < 0.1 if st.size > 7 else np.zeros(0, bool)
                first = next((i for i in range(ok.size - 5) if ok[i : i + 6].all()), None)
                ms = ear.measure(ce.to_wav(out["radiated"][a:b], 48000), 48000.0, f0)
                have[key] = {
                    "motion": motion,
                    "cents": round(1200 * math.log2(ms["f0_hz"] / f0), 1),
                    "off_pct": round(ms["off_pct"], 3),
                    "onset_s": None if first is None else round(float(st[first] / fs), 3),
                }
                path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
            rows.append({"speed": speed, "force_n": force, **have[key]})
    return rows


def good(r: dict) -> bool:
    return r["motion"] == "helmholtz" and abs(r["cents"]) <= 15 and r["off_pct"] < 1.5


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="+", default=list(CASES))
    ap.add_argument("--string", type=int, default=2)
    ap.add_argument("--midi", type=int, default=50)
    ap.add_argument("--variant", default="v0")
    a = ap.parse_args()
    import fable_cello_probe as pr

    pr.apply(a.variant)
    for case in a.cases:
        rows = run(case, a.string, a.midi, a.variant)
        print(f"\n{a.variant} {case}  {CASES[case]}")
        for speed in SPEEDS:
            r = [x for x in rows if x["speed"] == speed]
            ok = [x["force_n"] for x in r if good(x)]
            line = " | ".join(
                f"{x['force_n']}N {'ok ' if good(x) else x['motion'][:4]} {x['cents']:+.0f}c"
                f" {'-' if x['onset_s'] is None else format(x['onset_s'], '.2f')}s"
                for x in r
            )
            span = f"{min(ok)}-{max(ok)} N (x {max(ok) / min(ok):.1f})" if ok else "none"
            print(f"  {speed} m/s: good {span}\n     {line}")


if __name__ == "__main__":
    main()
