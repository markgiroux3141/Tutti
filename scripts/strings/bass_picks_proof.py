"""Step 0's proof (docs/strings/BASS_ARTICULATIONS_HANDOFF.md): the user's bowed-tone picks made the
bass's defaults render ``ode11_7`` (``fable_bass_attack.py`` set "ode11") the same, sample for
sample, on the body it was approved on (draw 1, A0 not cancelling, the radiation before the refit,
from git).

    python scripts/strings/bass_picks_proof.py before   # the explicit job (run on the old code)
    python scripts/strings/bass_picks_proof.py after    # only the piece's own notes: the defaults
    python scripts/strings/bass_picks_proof.py compare  # samples, and against the approved file

``before`` and ``after`` write cache/strings/bass/picks_proof_<which>.npy (the raw radiated take).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
CACHE = ROOT / "cache" / "strings" / "bass"
OLD_RADIATION_REV = "a8d2d86"  # the bass branch's commit before the refit


def old_body() -> None:
    """The approved take's body: draw 1, A0's area its own, the radiation of ``a8d2d86``, and the
    import-time dynamics map read from draw 1's tensions."""
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    r = json.loads(
        subprocess.run(
            ["git", "show", f"{OLD_RADIATION_REV}:config/strings/bass/radiation.json"],
            cwd=ROOT, capture_output=True, text=True, check=True, encoding="utf-8",
        ).stdout
    )  # fmt: skip
    db.BODY_UNIT = 1
    db.A0_CANCELS = False
    db.RADIATION = bd.Radiation(
        r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], r["source"]
    )
    db.SIGNATURE_REL = dict(r.get("signature_rel", {}))
    db.DYNAMICS_POINTS, db.FORCE_RE_CELLO = db._dynamics_points()
    db.PROFILE["DYNAMICS_POINTS"] = db.DYNAMICS_POINTS


def job(which: str) -> dict:
    import fable_bass_phrase as fph

    piece = {"strokes": fph.Ode.SLURS, "vels": fph.Ode.VELS, "vibrato": True}
    if which == "after":
        return piece
    acc = ((0.2, 4.0), (0.5, 4.0), (0.7, 4.0))
    return {
        **fph.PICK8,
        **piece,
        "damp_open": 0.4,
        "hand": {"m": 0.6, "k": 300.0},
        "hair_waves": {"q": 2.0},
        "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.0, "ATTACK_ACCEL": acc,
                    "ATTACK_STRING": None},
    }  # fmt: skip


def render(which: str) -> None:
    import fable_bass_phrase as fph

    old_body()
    r = fph.play({**job(which), "piece": "ode", "keep_audio": True})
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(CACHE / f"picks_proof_{which}.npy", r["wav"])
    print(which, "faults", r["faults"], "late", r["late_notes"], "samples", r["wav"].size)


def compare() -> None:
    import fable_bass_attack as fa
    import fable_bass_bodymap as bm
    import fable_bass_stutter as fs_
    import soundfile as sf

    from tutti.core import common

    a = np.load(CACHE / "picks_proof_before.npy")
    b = np.load(CACHE / "picks_proof_after.npy")
    print(f"before vs after: {a.size} / {b.size} samples, max |diff| {np.max(np.abs(a - b)):.3g}"
          f" (peak {np.max(np.abs(a)):.3g}), identical: {np.array_equal(a, b)}")  # fmt: skip
    # the approved file: the take through the two EQs, -20 LUFS
    fc, g = fs_.shared_curve()
    w = bm._eq(a, common.FS, fc, g)
    w = bm._eq(w, common.FS, np.array([100.0, 250.0, *fa.TRIM_HZ]),
               np.array([0.0, 0.0, *fa.ODE_TRIM_DB]))  # fmt: skip
    appr, _ = sf.read(
        ROOT / "reports/strings/bass/fable/ode11_7_no_extra_force_hair_absorbs_more.wav"
    )
    from scipy import signal

    w = signal.sosfilt(signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), w)
    w *= common.loudness_gain(w)
    n = min(w.size, appr.size)
    d = np.max(np.abs(w[: n - int(0.02 * common.FS)] - appr[: n - int(0.02 * common.FS)]))
    print(f"before through the two EQs vs the approved file: max |diff| {d:.3g} "
          f"(peak {np.max(np.abs(appr)):.3g}; float32 file)")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("before", "after", "compare"))
    a = ap.parse_args()
    if a.what == "compare":
        compare()
    else:
        render(a.what)


if __name__ == "__main__":
    main()
