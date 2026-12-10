"""The noise's timing in the period (docs/fable/BASS_TONE_FABLE.md, question 3). The real basses'
noise above 2 kHz comes as one burst a period, at the waveform's own tick; the model's is spread over
the period (``fable_bass_noise.py``). Which setting of the model makes the burst?

``sim``: E2 on the D string, mf, natural, per condition: the motion, the noise between the harmonics
over the harmonics (octave bands 1-8 kHz, the note warped to a constant pitch), the share of the period
holding half the noise and the once-a-period depth at 2-4 and 4-8 kHz, on the radiated sound and on the
bridge force. The conditions move the grain's band and level, switch the grain to the sliding speed
(``engine.BowModel.rosin_slip_v_m_s``: none while a point sticks), and the D string's loss at 2 kHz.

``render``: for the ear, at -20 LUFS (reports/strings/bass/fable/): session 3's thermal matched note
and the picked condition, both through the radiation fitted to his note and the same god EQ recipe
(each take's harmonics set to his), so the two differ in the noise only; and ``retime``: the first
take with its own noise above 2 kHz gathered into a burst at the tick by signal processing (his
timing, our noise: the timing alone).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_pulse.py sim [--set grain|ribbon] | render | retime
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
BASE = {"rosin": 3.0, "t60_2k": 0.6, "bow_x": 1.7, "force": 0.6}  # session 3's thermal pick
TODAY = {"rosin": 0.25, "t60_2k": 0.21, "bow_x": 1.0, "force": 1.0}
CONDITIONS = [
    {"name": "session 3 matched", **BASE},
    {"name": "matched, T60 2k 0.21 s", **BASE, "t60_2k": 0.21},
    # (0.15 s and under are outside the two-point loss law: sigma0 < 0 with the D's 500 Hz point)
    {"name": "matched, T60 2k 0.17 s", **BASE, "t60_2k": 0.17},
    {"name": "grain on slip only x3", **BASE, "slip_v": 1.0},
    {
        "name": "slip only, 50-6000 Hz x1",
        **BASE,
        "slip_v": 1.0,
        "band": (50.0, 6000.0),
        "rosin": 1.0,
    },
    {"name": "slip only, 50-6000 Hz x3", **BASE, "slip_v": 1.0, "band": (50.0, 6000.0)},
    {
        "name": "slip only, 1-8 kHz x1",
        **BASE,
        "slip_v": 1.0,
        "band": (1000.0, 8000.0),
        "rosin": 1.0,
    },
    {"name": "slip only, 1-8 kHz x3", **BASE, "slip_v": 1.0, "band": (1000.0, 8000.0)},
    {"name": "always on, 50-6000 Hz x1", **BASE, "band": (50.0, 6000.0), "rosin": 1.0},
    {"name": "today", **TODAY},
    {
        "name": "today, slip only 50-6000 x1",
        **TODAY,
        "slip_v": 1.0,
        "band": (50.0, 6000.0),
        "rosin": 1.0,
    },
    {
        "name": "today, slip only 1-8 kHz x1",
        **TODAY,
        "slip_v": 1.0,
        "band": (1000.0, 8000.0),
        "rosin": 1.0,
    },
    {"name": "today place, grain x1", **TODAY, "rosin": 1.0},
    {"name": "today place, grain x3", **TODAY, "rosin": 3.0},
]
# the ribbon: its contact points (4 across 18 mm today, a quarter of the bow force each) and the
# hair's stiffness along the bow (shared by the points)
RIBBON = [
    {"name": "matched, 4 points", **BASE},
    {"name": "matched, 2 points", **BASE, "points": 2},
    {"name": "matched, 1 point", **BASE, "points": 1},
    {"name": "matched, hair x 0.1", **BASE, "hair": 0.1},
    {"name": "matched, hair x 0.01", **BASE, "hair": 0.01},
    {"name": "matched, 1 point, grain x1", **BASE, "points": 1, "rosin": 1.0},
    {"name": "matched, 1 pt, slip only x3", **BASE, "points": 1, "slip_v": 1.0},
    {"name": "today, 4 points", **TODAY},
    {"name": "today, 1 point", **TODAY, "points": 1},
    {"name": "today, 1 point, grain x1", **TODAY, "points": 1, "rosin": 1.0},
    {"name": "today, 1 point, grain x3", **TODAY, "points": 1, "rosin": 3.0},
    {"name": "today, hair x 0.1", **TODAY, "hair": 0.1},
    {"name": "today, hair x 0.1, grain x1", **TODAY, "hair": 0.1, "rosin": 1.0},
    {"name": "today, no grain, 4 points", **TODAY, "rosin": 0.0},
]
SETS = {"grain": CONDITIONS, "ribbon": RIBBON}


def simulate(job: dict, seed: int = 1):
    import bass_note_match as nm

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    if not hasattr(db, "_fable_hair_k"):
        db._fable_hair_k = db.HAIR_K_N_M
    db.HAIR_K_N_M = db._fable_hair_k * job.get("hair", 1.0)
    vn.RIBBON_POINTS = job.get("points", 4)
    db.PROFILE["ROSIN_NOISE"] = job["rosin"] * player.ROSIN_NOISE
    db.PROFILE["ROSIN_BAND_HZ"] = tuple(job.get("band", (50.0, 1000.0)))
    t2 = [0.05, 0.38, 0.21, 0.54]
    t2[nm.STRING] = job["t60_2k"]
    db.STRING_T60_F2_S = tuple(t2)
    slip_v = job.get("slip_v", 0.0)
    if not hasattr(db, "_fable_bow_model"):
        db._fable_bow_model = db.bow_model
    base_bm = db._fable_bow_model

    def bow_model(kind=db.BOW, speed_m_s=None):
        bm = base_bm(kind, speed_m_s)
        return bm if bm is None or not slip_v else dataclasses.replace(bm, rosin_slip_v_m_s=slip_v)

    db.bow_model = bow_model
    ev = [Event(0.05, nm.MIDI, True, 0.5), Event(nm.SECONDS - 0.3, nm.MIDI, False)]
    ctl, _ = db.perform_plan(
        ev, nm.SECONDS, seed=seed, natural=True, vibrato=False, only_string=nm.STRING
    )
    ctl.bow_x_m = ctl.bow_x_m * job["bow_x"]
    ctl.bow_force_n = ctl.bow_force_n * job["force"]
    out = db.simulate(ctl, bow=job.get("bow"))
    fs = en.FS_SIM
    seg = slice(int(nm.SEG_S[0] * fs), int(nm.SEG_S[1] * fs))
    f0 = 440 * 2 ** ((nm.MIDI - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, nm.STRING] * np.sign(ctl.bow_v_m_s[seg])
    return out, seg, db.classify_motion(dv, f0, vb), dv, vb


def _job(job: dict) -> dict:
    import fable_bass_noise as fn
    from scipy import signal

    out, seg, motion, dv, vb = simulate(job)
    f0 = 440 * 2 ** ((40 - 69) / 12)
    res = {"job": job, "motion": motion}
    # the sticking part of the period: how much of it creeps (a point letting go a little)
    stick = dv > -0.5 * vb
    res["creep_share"] = float(np.mean(np.abs(dv[stick]) > 0.02 * vb))
    for key in ("radiated", "bridge_n"):
        x = signal.resample_poly(out[key][seg], 1, 2)
        res[key] = fn.measures(x, 48000.0, f0)
    return res


def sim(workers: int, which: str = "grain") -> None:
    conditions = SETS[which]
    with ProcessPoolExecutor(min(workers, len(conditions))) as ex:
        rows = list(ex.map(_job, conditions))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"pulse_{which}.json").write_text(
        json.dumps(rows) + "\n", encoding="utf-8", newline="\n"
    )
    print("his E2 (phrase): NHR 1-2 / 2-4 / 4-8 kHz -6 / -1 / +6; duty 0.27 / 0.17; depth 0.32 / 0.64; the burst"
          " at the tick")  # fmt: skip
    print(f"{'condition':30} motion | creep | radiated: NHR 1-2 2-4 4-8 | duty 2-4 4-8 | depth 2-4 4-8 | after tick"
          " || bridge force: duty | depth")  # fmt: skip
    for r in rows:
        m, b = r["radiated"], r["bridge_n"]
        print(f"{r['job']['name']:30} {r['motion'][:5]:6} | {r['creep_share']:.2f}  |"
              f" {m['nhr'][2]:+5.0f} {m['nhr'][3]:+4.0f} {m['nhr'][4]:+4.0f}      |"
              f" {m['pulse_duty'][3]:.2f} {m['pulse_duty'][4]:.2f}    | {m['pulse_depth'][3]:.2f} {m['pulse_depth'][4]:.2f}"
              f"     | {m['burst_after_tick']:.2f}       || {b['pulse_duty'][3]:.2f} {b['pulse_duty'][4]:.2f} |"
              f" {b['pulse_depth'][3]:.2f} {b['pulse_depth'][4]:.2f}")  # fmt: skip


def folds() -> None:
    """The noise's power over the period, real notes against the model's (noise.json, pulse_*.json)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    real = dict(json.loads((OUT / "noise.json").read_text(encoding="utf-8")))
    rib = {
        r["job"]["name"]: r["radiated"]
        for r in json.loads((OUT / "pulse_ribbon.json").read_text(encoding="utf-8"))
    }
    ph = np.arange(-32, 32) / 64
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for name in ("his E2 in the legato phrase", "his single E2_15_mezzo-forte", "iowa01 E2 mf sul D",
                 "iowa01 E2 mf sul E", "iowa12 E2 mf sul A"):  # fmt: skip
        if name in real:
            ax[0].plot(ph, np.roll(real[name]["fold_2_8k"], 32), label=name)
    for name in (
        "today, 4 points",
        "matched, 4 points",
        "today, 1 point",
        "today, 1 point, grain x1",
    ):
        ax[1].plot(ph, np.roll(rib[name]["fold_2_8k"], 32), label=name)
    for a, t in zip(ax, ("three real basses", "the model"), strict=True):
        a.set_title(f"{t}: the noise's power over the period, 2-8 kHz")
        a.set_xlabel("period (0: the waveform's own tick above 2 kHz)")
        a.grid(alpha=0.3)
        a.legend(fontsize=8)
    ax[0].set_ylabel("power over its mean")
    fig.tight_layout()
    fig.savefig(OUT / "noise_fold.png", dpi=110)
    plt.close(fig)


def _god(x: np.ndarray, out: dict, seg: slice) -> np.ndarray:
    """``bass_note_match.render``'s god EQ: every harmonic of this take set to his level."""
    import bass_note_match as nm
    from scipy import signal

    from tutti.core import common
    from tutti.strings.violin import engine as en

    f0 = 440 * 2 ** ((nm.MIDI - 69) / 12)
    _, _, _, hf, hp = nm.spectrum(out["radiated"][seg], en.FS_SIM, f0)
    _, _, _, _, hp_ref = nm.spectrum(nm._ref(), 44100.0, f0 * 2 ** (16 / 1200))
    n = min(hp.size, hp_ref.size)
    g_db = nm._db(hp_ref[:n] / hp_ref[:n].sum()) - nm._db(hp[:n] / hp[:n].sum())
    grid = np.linspace(0, common.FS / 2, 4097)
    fir = signal.firwin2(8191, grid / (common.FS / 2), 10 ** (np.interp(grid, hf[:n], g_db) / 20))
    return signal.fftconvolve(x, fir, mode="same")


def render(pick: str) -> None:
    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    law = json.loads(
        (ROOT / "reports/strings/bass/note_match/sweep2.json").read_text(encoding="utf-8")
    )["rows"][0]["law"]
    db.RADIATION = bd.Radiation(*law, "the bassist's E2 alone (session 3's sweep 2, pick 0)")
    cut = slice(int(0.6 * common.FS), int(2.3 * common.FS))
    jobs = [("noise_1_session3_god", CONDITIONS[0])] + [
        (f"noise_2_{c['name'].replace(' ', '_').replace(',', '')}_god", c)
        for c in CONDITIONS + RIBBON
        if c["name"] == pick
    ]
    for take, job in jobs:
        out, seg, motion, _, _ = simulate(job)
        x = db.to_wav(out["radiated"], common.FS)
        common.finish("fable", take, _god(x, out, seg)[cut], root=OUT.parent)
        print(take, motion)


def retime() -> None:
    """Session 3's thermal god take with its own noise above 2 kHz moved into one burst a period at
    the waveform's tick, each octave's noise power kept: his timing (half the noise in ~0.2 of the
    period), nothing else changed."""
    import fable_bass_noise as fn
    import soundfile as sf

    from tutti.core import common

    x, fs = sf.read(ROOT / "reports/strings/bass/note_match/thermal/ours_god.wav")
    f0 = 440 * 2 ** ((40 - 69) / 12)
    w = fn.warp(x, fs, f0)
    p, n_per = w["p"], w["n_per"]
    hpart, res = fn.split_noise(w)
    tick = (fn._band(hpart, 1.0, 2000 / fs, 8000 / fs) ** 2).reshape(n_per, p).mean(axis=0)
    centre = (
        float(np.angle(np.sum(tick * np.exp(-2j * np.pi * np.arange(p) / p))) / (-2 * np.pi)) % 1.0
    )
    # his noise's window: ~0.35 of the period, centred a little before the tick, ~8 x the power of the
    # rest (reports/strings/bass/fable/noise_fold.png): a raised cosine on the amplitude over a floor
    ph = (np.arange(p) / p - (centre - 0.03) + 0.5) % 1.0 - 0.5
    gate = 1.0 + np.where(np.abs(ph) < 0.18, np.cos(np.pi * ph / 0.36) ** 2, 0.0) * 1.9
    hi = fn._band(res, 1.0, 2000 / fs, 0.5)
    new = (hi.reshape(n_per, p) * gate[None, :]).ravel()
    new *= np.sqrt(np.sum(hi**2) / np.sum(new**2))
    y, span = fn.unwarp(w["y"] - hi + new, w)
    y0, _ = fn.unwarp(w["y"], w)
    common.finish("fable", "noise_3_session3_god_as_is", y0, root=OUT.parent)
    common.finish("fable", "noise_4_session3_god_noise_in_bursts", y, root=OUT.parent)
    for name, sig in (("as is", y0), ("in bursts", y)):
        m = fn.measures(sig, fs, f0)
        print(f"{name:10} NHR 2-4 4-8 {m['nhr'][3]:+.0f} {m['nhr'][4]:+.0f} | duty {m['pulse_duty'][3]:.2f}"
              f" {m['pulse_duty'][4]:.2f} | depth {m['pulse_depth'][3]:.2f} {m['pulse_depth'][4]:.2f} |"
              f" after tick {m['burst_after_tick']:.2f}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("sim", "render", "retime", "folds"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--pick", default="matched, 1 point")
    ap.add_argument("--set", default="grain", choices=tuple(SETS))
    a = ap.parse_args()
    {
        "sim": lambda: sim(a.workers, a.set),
        "render": lambda: render(a.pick),
        "retime": retime,
        "folds": folds,
    }[a.what]()


if __name__ == "__main__":
    main()
