"""A listening set for the bass as it stands (docs/strings/BASS_PLAN.md "Status"), each model take
beside the real basses where one plays the same thing.

Every take is the radiated pressure 1 m from the body, written at -20 LUFS dry and through the EMT
140 plate (``tutti.core.common.finish``: the references too, so loudness can't lie). Model takes:
- ``open_strings``: E1 A1 D2 G2 bowed in turn at mf, 2.2 s each, no vibrato;
- ``scale_e``: E major over two octaves, E1-E3 and back, detached quarters at mf, vibrato;
- ``swell_a1``: the open A held while the dynamic swells pp -> ff -> pp, one stroke per level;
- ``legato_d2``: an invented slow legato phrase on the D and G strings (D2-B2), mf, vibrato;
- ``frere_jacques``: the round's tune in D minor as Mahler 1 iii's bass solo begins it (the notes
  from memory; sounding D2-Bb2, the low A1), p, legato, vibrato (no mute yet);
- ``pizz_open`` / ``pizz_walk``: orchestral pizzicato, the open strings at mf, then a slow line.
References (the real basses, the same notes where they have them):
- ``ref_iowa12_open_strings`` / ``ref_iowa01_open_strings``: Iowa's two basses' open strings, mf;
- ``ref_phil_swell_a1``: the Philharmonia bassist's crescendo-decrescendo on A1;
- ``ref_phil_legato``: his legato phrase at mf (an articulation reference: what a bass legato is);
- ``ref_iowa12_pizz_open`` / ``ref_iowa01_pizz_open``: their open-string plucks at mf.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_listen.py [--only NAME ...] [--out NAME]

-> reports/strings/bass/<out>/ (<take>.wav, <take>_plate.wav, <take>.png, summary.json)
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "bass"
MF = 0.5


def _seq(notes, start=0.2, gap=0.0, vel=MF, legato=False):
    from tutti.woodwind.air import Event

    ev, t = [], start
    for k, item in enumerate(notes):
        m, d = item[0], item[1]
        v = item[2] if len(item) > 2 else vel
        ev.append(Event(t, m, True, v))
        last = k == len(notes) - 1
        ev.append(Event(t + d + (0.005 if legato and not last else -gap), m, False))
        t += d
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev, t + 1.0


def takes() -> dict:
    out = {}
    out["open_strings"] = (*_seq([(m, 2.2) for m in (28, 33, 38, 43)], gap=0.3), {"vibrato": False})
    up = [28, 30, 32, 33, 35, 37, 39, 40, 42, 44, 45, 47, 49, 51, 52]
    out["scale_e"] = (*_seq([(m, 0.7) for m in up + up[-2::-1]], gap=0.08), {})
    sw = [(33, 1.8, v) for v in (0.15, 0.35, 0.55, 0.75, 0.9, 0.55, 0.2)]
    out["swell_a1"] = (*_seq(sw, gap=0.1), {"vibrato": False})
    leg = [(38, 1.0), (40, 0.5), (42, 0.5), (43, 1.3), (47, 1.0), (45, 0.5), (43, 0.5),
           (42, 1.0), (40, 0.7), (38, 1.8)]  # fmt: skip
    out["legato_d2"] = (*_seq(leg, legato=True), {})
    q = 60 / 54  # a quarter at 54 (Mahler: "Feierlich und gemessen, ohne zu schleppen")
    e = q / 2
    fj = [(38, q), (40, q), (41, q), (38, q)] * 2 + [(41, q), (43, q), (45, 2 * q)] * 2
    fj += [(45, e), (46, e), (45, e), (43, e), (41, q), (38, q)] * 2
    fj += [(38, q), (33, q), (38, 2 * q)] * 2
    out["frere_jacques"] = (*_seq(fj, vel=0.3, legato=False, gap=0.03), {})
    out["pizz_open"] = (*_seq([(m, 2.0) for m in (28, 33, 38, 43)], gap=0.0), {"pizz": True})
    walk = [(38, 0.8), (41, 0.8), (45, 0.8), (43, 0.8), (40, 0.8), (37, 0.8), (38, 1.6)]
    out["pizz_walk"] = (*_seq(walk), {"pizz": True})
    return out


REFS = {
    "ref_iowa12_open_strings": ("iowa12", "mf", [(0, 28), (1, 33), (2, 38), (3, 43)]),
    "ref_iowa01_open_strings": ("iowa01", "mf", [(0, 28), (1, 33), (2, 38), (3, 43)]),
    "ref_iowa12_pizz_open": ("iowa12", "mf-pizz", [(0, 28), (1, 33), (2, 38), (3, 43)]),
    "ref_iowa01_pizz_open": ("iowa01", "mf-pizz", [(0, 28), (1, 33), (2, 38), (3, 43)]),
    "ref_phil_swell_a1": ("phil", "double-bass_A1_phrase_cresc-decresc_arco-normal.mp3", None),
    "ref_phil_legato": ("phil", "double-bass_A1_phrase_mezzo-forte_arco-legato.mp3", None),
}


def _ref(name: str) -> np.ndarray:
    from scipy import signal

    from tutti.core import common
    from tutti.strings.bass import reference as br

    ref, what, notes = REFS[name]
    if ref == "phil":
        x, fs = br._load(br.PHIL / what)
        return signal.resample_poly(x, common.FS, int(fs))
    gap = np.zeros(int(0.3 * 44100))
    if what.endswith("-pizz"):
        got = br.pizz_notes(ref, what[:-5])
        segs = [got[k][: int(2.0 * 44100)] for k in notes if k in got]
    else:
        got = br.held_notes(ref, what)
        segs = [got[k] for k in notes if k in got]
    y = np.concatenate([np.concatenate([s, gap]) for s in segs])
    return signal.resample_poly(y, common.FS, 44100)


def render(name: str, out_name: str) -> dict:
    from tutti.core import common

    if name in REFS:
        return {**common.finish(out_name, name, _ref(name), root=OUT), "take": name}
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en

    ev, seconds, kw = takes()[name]
    vib = kw.pop("vibrato", True)
    if kw.pop("pizz", False):
        kw["pizz"] = [(0.0, seconds)]
    ctl, plan = db.perform_plan(ev, seconds, seed=7, natural=True, vibrato=vib, **kw)
    out = db.simulate(ctl)
    fs = en.FS_SIM
    motion, per, held = [], [], []
    times = [nt[0] for nt in plan.notes] + [seconds]
    offs = sorted(e.t_s for e in ev if not e.on)  # the releases (a detached note's gap is no bow)
    for k, (t, midi, p, _leg) in enumerate(plan.notes):
        off = next((o for o in offs if o > t + 0.02), seconds)  # a legato release is 5 ms over
        t1 = min(times[k + 1], off, t + 2.0)
        a, b = int((t + min(0.15, 0.4 * (t1 - t))) * fs), int(t1 * fs)
        if "pizz" in kw or b - a < int(0.05 * fs):
            continue
        f0 = 440 * 2 ** ((midi - 69) / 12)
        vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
        dv = out["slip"][a:b, p.string] * np.sign(ctl.bow_v_m_s[a:b])
        motion.append(db.classify_motion(dv, f0, vb, fs))
        per.append(round(db.slip_starts(dv, vb).size / (dv.size * f0 / fs), 2))
        h = slice(dv.size // 2, None)  # the held part: the note's second half (the cello's lesson)
        held.append(db.classify_motion(dv[h], f0, float(np.median(np.abs(ctl.bow_v_m_s[a:b][h]))), fs))
    x = db.to_wav(out["radiated"], common.FS)
    s_ = common.finish(out_name, name, x, root=OUT)
    return {
        **s_,
        "take": name,
        "notes": [(round(t, 3), m, [p.string, p.finger, p.offset, p.position])
                  for t, m, p, _ in plan.notes],  # fmt: skip
        "motion": motion,
        "slips_per_period": per,
        "held_motion": held,
        "held_helmholtz_share": round(float(np.mean([r == "helmholtz" for r in held])), 3) if held else None,
        "helmholtz_share": round(float(np.mean([r == "helmholtz" for r in motion])), 3)
        if motion else None,  # fmt: skip
        "spl_db_rms_1m": round(float(20 * np.log10(np.sqrt(np.mean(out["radiated"] ** 2)) / 2e-5)), 1),
    }


def _job(args):
    return render(*args)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--out", default="listen")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    names = a.only or [*takes(), *REFS]
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(_job, [(n, a.out) for n in names]))
    path = OUT / a.out / "summary.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update({r["take"]: r for r in res})
    path.write_text(json.dumps(old, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in res:
        print(r["take"], r.get("helmholtz_share"), r.get("spl_db_rms_1m"))


if __name__ == "__main__":
    main()
