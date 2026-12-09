"""A listening set for the cello as it stands (docs/strings/CELLO_PLAN.md, "Status").

Each take is the radiated pressure 1 m from the body, written at -20 LUFS dry and through the EMT
140 plate (``tutti.core.common.finish``: every take loudness-matched, the Iowa references too),
with a spectrogram, and each bowed note's motion classified (S08's way) into summary.json:
- ``open_strings``: C2 G2 D3 A3 bowed in turn at mf, 2 s each, no vibrato (the tuning, the strings);
- ``scale_c``: C major over two octaves, C2-C4 up and down, detached quarter notes at mf with
  vibrato (crossings, shifts on the A string);
- ``legato_tenor``: an invented slow legato phrase in the tenor register (G3-E4, the A and D
  strings' positions), mf, with vibrato and shifts: the cello's singing voice;
- ``dynamics_g2``: the open G held while the dynamic swells pp -> ff -> pp (one stroke per level);
- ``bach_1007``: the Prelude of Bach's Suite No. 1, BWV 1007, bars 1-4 (public domain; the notes
  as in every edition: G2 D3 B3 A3 B3 D3 B3 D3 twice a bar, bars 3-4 on E3 / C4), a half bar slurred
  per stroke, at quarter = 66, mf;
- ``iowa_*``: the real cello (Iowa MIS, anechoic): the open C, D3 and A3 at mf, a stopped E3 on the
  G string at mf (no vibrato in Iowa's), for the tone.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_listen.py [--only NAME ...]

-> reports/strings/cello/listen/ (<take>.wav, <take>_plate.wav, <take>.png, summary.json)
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello"
NAME = "listen"
MF = 0.5


def _seq(notes, start=0.2, gap=0.0, vel=MF, legato=False):
    """(midi, seconds[, vel]) in a row -> events; ``legato``: each key pressed 5 ms before the
    last is released (slurred), else released ``gap`` before the next (detached)."""
    from tutti.woodwind.air import Event

    ev, t = [], start
    for k, item in enumerate(notes):
        m, d = item[0], item[1]
        v = item[2] if len(item) > 2 else vel
        ev.append(Event(t, m, True, v))
        last = k == len(notes) - 1
        off = t + d + (0.005 if legato and not last else -gap)
        ev.append(Event(off, m, False))
        t += d
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev, t + 0.8


def takes() -> dict:
    out = {}
    out["open_strings"] = (
        *_seq([(m, 2.0) for m in (36, 43, 50, 57)], gap=0.25),
        {"vibrato": False},
    )
    up = [36, 38, 40, 41, 43, 45, 47, 48, 50, 52, 53, 55, 57, 59, 60]
    out["scale_c"] = (*_seq([(m, 0.55) for m in up + up[-2::-1]], gap=0.06), {})
    tenor = [
        (55, 0.9),
        (57, 0.45),
        (59, 0.45),
        (60, 1.2),
        (64, 0.9),
        (62, 0.45),
        (60, 0.45),
        (59, 0.9),
        (57, 0.6),
        (55, 1.6),
    ]
    out["legato_tenor"] = (*_seq(tenor, legato=True), {})
    dyn = [
        (43, 1.6, 0.15),
        (43, 1.6, 0.35),
        (43, 1.6, 0.55),
        (43, 1.6, 0.75),
        (43, 1.6, 0.9),
        (43, 1.6, 0.55),
        (43, 1.6, 0.2),
    ]
    out["dynamics_g2"] = (*_seq(dyn, gap=0.08), {"vibrato": False})
    s16 = 60 / 66 / 4
    bar1 = [43, 50, 59, 57, 59, 50, 59, 50]
    bar3 = [43, 52, 60, 59, 60, 52, 60, 52]
    notes = [(m, s16) for m in bar1 * 4 + bar3 * 4]
    ev, end = _seq(notes, legato=True)
    strokes = [(0.2 + k * 8 * s16, 0.2 + (k + 1) * 8 * s16) for k in range(8)]
    out["bach_1007"] = (ev, end, {"strokes": strokes})
    return out


IOWA = {  # take -> (dyn, string, midi)
    "iowa_open_c_mf": ("mf", 0, 36),
    "iowa_open_d_mf": ("mf", 2, 50),
    "iowa_open_a_mf": ("mf", 3, 57),
    "iowa_e3_sulG_mf": ("mf", 1, 52),
}


def render(name: str) -> dict:
    from tutti.core import common

    if name in IOWA:
        from scipy import signal

        from tutti.strings.violin import cello_reference as cr

        dyn, s, m = IOWA[name]
        x = cr.held_notes(dyn).get((s, m))
        if x is None:
            return {"take": name, "missing": True}
        y = signal.resample_poly(x, common.FS, 44100)
        s_ = common.finish(NAME, name, y, root=OUT)
        return {**s_, "take": name}
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    ev, seconds, kw = takes()[name]
    vib = kw.pop("vibrato", True)
    ctl, plan = ce.perform_plan(ev, seconds, seed=7, natural=True, vibrato=vib, **kw)
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    motion, onsets = [], []
    times = [nt[0] for nt in plan.notes] + [seconds]
    for k, (t, midi, p, _leg) in enumerate(plan.notes):
        t1 = min(times[k + 1], t + 1.5)
        f0 = 440 * 2 ** ((midi - 69) / 12)
        # the note's time to Helmholtz: six slips in a row a period apart (within 10 %)
        i0, i1 = int(t * fs), int(t1 * fs)
        vb0 = float(np.median(np.abs(ctl.bow_v_m_s[i0:i1])))
        st = ce.slip_starts(out["slip"][i0:i1, p.string] * np.sign(ctl.bow_v_m_s[i0:i1]), vb0)
        ok = np.abs(np.diff(st) / (fs / f0) - 1) < 0.1 if st.size > 7 else np.zeros(0, bool)
        first = next((i for i in range(ok.size - 5) if ok[i : i + 6].all()), None)
        onsets.append((round(st[first] / fs, 3) if first is not None else None, round(t1 - t, 3)))
        a, b = int((t + min(0.12, 0.4 * (t1 - t))) * fs), int(t1 * fs)
        if b - a < int(0.05 * fs):
            continue
        vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
        dv = out["slip"][a:b, p.string] * np.sign(ctl.bow_v_m_s[a:b])
        motion.append(ce.classify_motion(dv, f0, vb, fs))
    x = ce.to_wav(out["radiated"], common.FS)
    s_ = common.finish(NAME, name, x, root=OUT)
    return {
        **s_,
        "take": name,
        "notes": [
            (round(t, 3), m, [p.string, p.finger, p.offset, p.position])
            for t, m, p, _ in plan.notes
        ],
        "motion": motion,
        "helmholtz_share": round(float(np.mean([r == "helmholtz" for r in motion])), 3)
        if motion
        else None,
        "onsets_s": onsets,
        "helmholtz_within_half_note": round(
            float(np.mean([o is not None and o < 0.5 * d for o, d in onsets])), 3
        ),
        "spl_db_rms_1m": round(
            float(20 * np.log10(np.sqrt(np.mean(out["radiated"] ** 2)) / 2e-5)), 1
        ),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    names = a.only or [*takes(), *IOWA]
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(render, names))
    path = OUT / NAME / "summary.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update({r["take"]: r for r in res})
    path.write_text(json.dumps(old, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in res:
        print(r["take"], r.get("helmholtz_within_half_note"), r.get("helmholtz_share"))


if __name__ == "__main__":
    main()
