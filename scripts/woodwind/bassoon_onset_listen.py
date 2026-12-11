"""Listening files for the soft onset the bisection found (bassoon_onset_bisect.py; the user,
2026-12-10: "after this I'd like to hear some of the notes. Also we'll see if we still run into
trouble with some note snapping to the octave or other 'non note' frequencies").

Per case in reports/woodwind/bassoon/onset_bisect/bisect.json:

- ``<case>_ladder_levels.wav``: held notes (3 s, the gentle start) at the settled breaths whose
  swing is nearest pr_rms / pm 0.1 / 0.2 / 0.3 / 0.45 and the case's loudest, at one gain (the
  file at -20 LUFS): the dynamic as it is;
- ``<case>_ladder_matched.wav``: the same, each note at -20 LUFS, then TinySOL's pp and ff of the
  note (as recorded): the tone;
- ``<case>_swell.wav``: soft -> loud -> soft in one breath (held at the softest ladder breath 0.8 s,
  up to the loudest over 3 s, held 1 s, back over 3 s, then under the threshold), at one gain. It
  starts on the soft branch: a run without noise passing slowly through its threshold delays the
  onset and then grows fast (a fake jump).

Each clip is screened (``tutti.woodwind.describe``): the words, the pitch and the regimes are in
listen/README.txt. The wavs are not committed.

    uv run python scripts/woodwind/bassoon_onset_listen.py --jobs 14
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_onset_bisect as ob  # noqa: E402

from tutti.core.common import FS, loudness_gain  # noqa: E402
from tutti.woodwind import describe as ds  # noqa: E402

LISTEN = ob.OUT / "listen"
TARGETS = (0.1, 0.2, 0.3, 0.45)
HOLD_S = 3.0
GAP_S = 0.6


def ladder_of(rounds: list[dict]) -> list[float]:
    """The breaths: the settled runs nearest TARGETS, and the loudest settled one."""
    rows = [r for rd in rounds for r in rd["rows"] if r.get("kind") == "step" and "error" not in r]
    up = sorted((r for r in rows if ob.state_of(r) == "settled"), key=lambda r: r["pm_pa"])
    if not up:
        return []
    pick = {min(up, key=lambda r: abs(r["final_rel"] - g))["pm_pa"] for g in TARGETS}
    pick.add(up[-1]["pm_pa"])
    return sorted(pick)


def _clip(r: dict) -> np.ndarray:
    # here, not at the top: it patches bassoon_reed.simulate on import, and spawned workers
    # import this script
    import bassoon_reed_dyn_listen as dl
    from scipy import signal

    x = np.asarray(r["radiated"], float)
    if int(r["fs_rad"]) != FS:
        x = signal.resample_poly(x, FS, int(r["fs_rad"]))
    return dl._fade(x)


def _screen(r: dict, note: str) -> str:
    x = np.asarray(r["radiated"], float)
    try:
        return ds.sentence(ds.describe(x, r["fs_rad"], b3.midi(note)))
    except Exception as exc:  # noqa: BLE001 (a silent clip has nothing to describe)
        return f"- ({type(exc).__name__})"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cases", nargs="+", default=None, help="default: every case in bisect.json")
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    d = json.loads((ob.OUT / "bisect.json").read_text(encoding="utf-8"))
    cases = a.cases or list(d)
    tasks, plan = [], {}
    for case in cases:
        breaths = ladder_of(d[case])
        if not breaths:
            print(f"{case}: no settled note, skipped")
            continue
        plan[case] = breaths
        tasks += [("step", case, p, HOLD_S, {"audio": True}) for p in breaths]
        lo = d[case][-1]["next"][0]
        soft, loud = breaths[0], breaths[-1]
        path = [(0.0, soft), (0.8, soft), (3.8, loud), (4.8, loud), (7.8, soft), (8.3, soft),
                (8.8, 0.97 * lo), (9.3, 0.97 * lo)]  # fmt: skip
        tasks.append(("path", case, path, {"audio": True}))
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(ob.run_one, tasks))
    LISTEN.mkdir(parents=True, exist_ok=True)
    import soundfile as sf

    gap = np.zeros(int(GAP_S * FS))
    lines = ["Listening files for the soft onset (bassoon_onset_listen.py); -20 LUFS.", ""]
    for case, breaths in plan.items():
        note = case.split(":")[1]
        steps = sorted((r for r in rows if r["case"] == case and r["kind"] == "step"),
                       key=lambda r: r["pm_pa"])  # fmt: skip
        swell = next(r for r in rows if r["case"] == case and r["kind"] == "path")
        name = case.replace(":", "_").replace("#", "s")
        lines.append(f"{case}: {name}_ladder_levels.wav / _ladder_matched.wav (in order), "
                     f"{name}_swell.wav")  # fmt: skip
        clips = []
        for r in steps:
            if "error" in r:
                lines.append(f"  {r['pm_pa']:7.1f} Pa  ERROR {r['error'][:60]}")
                continue
            clips.append(_clip(r))
            fr = float(np.mean(10 ** (np.asarray(r["env_db"][-15:]) / 20)))
            lines.append(f"  {r['pm_pa']:7.1f} Pa  pr/pm {fr:5.3f}  regimes {r['regimes']}  "
                         f"cents {r['cents'] if r['cents'] is None else round(r['cents'])}  "
                         f">1k {r['above_1k_db']}  | {_screen(r, note)}")  # fmt: skip
        if clips:
            import bassoon_reed_dyn_listen as dl

            y = np.concatenate([c for clip in clips for c in (clip, gap)])
            y = (y * loudness_gain(y)).astype(np.float32)
            sf.write(LISTEN / f"{name}_ladder_levels.wav", y, FS)
            ref = [dl._tinysol(note, dy, HOLD_S) for dy in ("pp", "ff")]
            matched = [c * loudness_gain(c) for c in clips + [x for x in ref if x is not None]]
            y = np.concatenate([c for clip in matched for c in (clip, gap)])
            sf.write(LISTEN / f"{name}_ladder_matched.wav", y.astype(np.float32), FS)
            lines.append(f"  then TinySOL {note} pp, ff" if all(x is not None for x in ref)
                         else "  (TinySOL's pp / ff missing)")  # fmt: skip
        if "error" in swell:
            lines.append(f"  swell ERROR {swell['error'][:60]}")
        else:
            y = _clip(swell)
            sf.write(LISTEN / f"{name}_swell.wav", (y * loudness_gain(y)).astype(np.float32), FS)
            lines.append(f"  swell {breaths[0]:.0f} -> {breaths[-1]:.0f} -> {breaths[0]:.0f} Pa | "
                         f"{_screen(swell, note)}")  # fmt: skip
        lines.append("")
    (LISTEN / "README.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
