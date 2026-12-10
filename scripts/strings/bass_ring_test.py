"""One staccato note and one détaché note on the open D, the bow lifting off at full speed and
nothing damping the string after (the user, 2026-12-10: "hit one staccato note and let the bow
lift off completely without trying to damp it at all ... then do the same for detache"). The open
string (no finger to lift), mf, 4 s of ring. Staccato: the stroke at the bass's 0.36 s spacing
(his), the bow lifting after 0.4 of it (the cello's stroke). Détaché: the bow through the whole
0.38 s note, lifting at its end. Both: ``player.RELEASE_S`` 20 ms at RELEASE_SPEED 1 (no slowing,
so the string isn't dragged aside by a stopping bow and let go like a pluck).

Then each note's ring decay (dB/s, 0.2-1.2 s after the lift) and his staccato and détaché
phrases' last note's tail the same way: a free bass string's ring against what he leaves.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/bass_ring_test.py
-> reports/strings/bass/articulations/listen/ring_test/
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
OUT = ROOT / "reports" / "strings" / "bass" / "articulations" / "listen"
FOLDER = "ring_test"
D2 = 38
T0 = 0.2
SETTINGS = {"RELEASE_S": 0.02, "RELEASE_SPEED": 1.0, "STACCATO_SHARE": 0.4, "DETACHE_SHARE": None,
            "RELEASE_RING_S": 10.0, "DAMP_OPEN": 0.0}  # fmt: skip


def render(kind: str) -> tuple[np.ndarray, float]:
    from tutti.strings.bass import bass as db
    from tutti.woodwind.air import Event

    dur = 0.36 if kind == "staccato" else 0.38
    saved = dict(db.PROFILE)
    db.PROFILE.update(SETTINGS)
    try:
        ev = [Event(T0, D2, True, 0.5), Event(T0 + dur, D2, False)]
        arts = [(T0, T0 + dur, "staccato")] if kind == "staccato" else None
        ctl = db.perform(ev, T0 + dur + 4.0, seed=7, strokes=[(T0, T0 + dur)], articulations=arts)
    finally:
        db.PROFILE.clear()
        db.PROFILE.update(saved)
    out = db.simulate(ctl)
    f = np.asarray(ctl.bow_force_n).sum(axis=1)
    from tutti.strings.violin import engine as en

    on = np.flatnonzero(f > 1e-6)
    lift_s = (on[-1] + 1) / en.FS_SIM if on.size else T0 + dur
    return np.asarray(out["radiated"], float), lift_s


def decay_db_s(x: np.ndarray, fs: float, t_from: float, span_s: float = 1.0) -> float:
    from tutti.strings.violin import philharmonia as ph

    t, db = ph.envelope_db(x, fs, win_s=0.05, hop_s=0.01)
    m = (t >= t_from) & (t < t_from + span_s)
    return round(float(np.polyfit(t[m], db[m], 1)[0]), 1)


def his_tail(tech: str) -> dict:
    """His phrases' last note: the fall from 0.2 s after its level leaves its sustain."""
    from tutti.strings.violin import philharmonia as ph

    rows = []
    for s in ph.samples(tech, instrument="double-bass"):
        x, fs = ph.load(s)
        t, db = ph.envelope_db(x, fs, win_s=0.05, hop_s=0.01)
        top = np.percentile(db, 99)
        last = np.flatnonzero(db > top - 12)[-1]  # the last moment near the phrase's level
        a = last + 20  # 0.2 s on
        b = min(a + 100, db.size)
        if b - a < 30:
            continue
        rows.append({"note": s.note, "fall_db_s": round(float(np.polyfit(t[a:b], db[a:b], 1)[0]), 1),
                     "left_after_1s_db": round(float(db[min(a + 100, db.size - 1)] - db[last]), 1)})  # fmt: skip
    return {"phrases": rows, "median_fall_db_s": float(np.median([r["fall_db_s"] for r in rows]))}


def main() -> None:
    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en

    res = {"settings": SETTINGS}
    for kind in ("staccato", "detache"):
        x, lift_s = render(kind)
        res[kind] = {"bow_off_s": round(lift_s - T0, 3),
                     "ring_fall_db_s": decay_db_s(x, en.FS_SIM, lift_s + 0.2)}  # fmt: skip
        common.finish(
            FOLDER, f"ours_{kind}_open_D_bow_lifts_free", db.to_wav(x, common.FS), root=OUT
        )
        for extra in ("_plate.wav", ".png"):
            (OUT / FOLDER / f"ours_{kind}_open_D_bow_lifts_free{extra}").unlink(missing_ok=True)
        print(kind, res[kind], flush=True)
    for tech in ("arco-staccato", "arco-detache"):
        res[f"his_{tech}"] = his_tail(tech)
        print(tech, res[f"his_{tech}"], flush=True)
    (OUT / FOLDER / "ring.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8",
                                            newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
