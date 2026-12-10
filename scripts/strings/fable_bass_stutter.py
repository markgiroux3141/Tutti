"""The bow's "stutter" (docs/fable/BASS_TONE_FABLE.md "Round 2"): what the bassist's top end does in
time that ours doesn't.

The user (2026-12-09) on the first listening set: the noise moved into bursts sounded like the take
it was made from, so the period fold of the noise alone is not what the ear follows. His bow "sounds
like it's slipping across on chunks rather than continuously, almost like a consistent evenly
spaced stutter"; is the bass's rosin (soft, sticky) the cause?

This measures the whole top band (2-8 kHz, harmonics and noise together), not the noise alone:
- ``crest``: the period-folded envelope power's peak over its mean (one sharp tick a period reads
  high, a hiss spread over the period reads ~1), and ``width``: the share of the period holding
  half of the band's power;
- the envelope's fluctuation by rate: its power at 4-30 Hz ("chunks" of several periods), from
  30 Hz to 0.75 f0, at f0 / 2 (every other period stronger), all over its power at f0 itself;
- ``shimmer``: the period-to-period spread of the band's energy (CV), and ``alt``: its lag-1
  correlation (negative: alternating periods).

``measure`` prints them for the real notes and today's model takes (``fable_bass_noise.sources``);
``sim --set rosin`` simulates the held E2 under a stickier cold rosin (``thermal.W03_MU[0]``:
provisional, no bass rosin is measured) and a softer one (``W03_FALL_K``); ``sim --set patch`` under
a rosin that is patchy along the hair (a slow fluctuation of the friction); ``render --pick`` writes
chosen takes at -20 LUFS through the three basses' shared curve.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_stutter.py measure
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
BAND = (2000.0, 8000.0)
NFOLD = 64


def measure(x: np.ndarray, fs: float, f0_nominal: float, band=BAND) -> dict:
    import fable_bass_noise as fn
    from scipy import signal

    w = fn.warp(np.asarray(x, float), fs, f0_nominal)
    y, p = w["y"], int(w["p"])
    fsw = p * w["f0"]  # the warped note's rate: p samples a period
    sos = signal.butter(4, [band[0], min(band[1], 0.45 * fsw)], btype="band", fs=fsw, output="sos")
    env = np.abs(signal.hilbert(signal.sosfiltfilt(sos, y))) ** 2
    n = (env.size // p) * p
    per = env[:n].reshape(-1, p)[2:-2]
    fold = per.mean(axis=0)
    fold = (
        fold.reshape(NFOLD, -1).mean(axis=1)
        if p % NFOLD == 0
        else np.interp(np.arange(NFOLD) / NFOLD * p, np.arange(p), fold)
    )
    srt = np.sort(fold)[::-1]
    width = float((np.searchsorted(np.cumsum(srt), 0.5 * srt.sum()) + 1) / NFOLD)
    e = per.sum(axis=1)
    ec = e - e.mean()
    alt = float((ec[:-1] * ec[1:]).sum() / max((ec**2).sum(), 1e-30))
    # the envelope's spectrum, in the warped note (f0 is exactly fsw / p)
    ev = per.reshape(-1)
    ev = (ev / ev.mean() - 1.0) * np.hanning(ev.size)
    sp = np.abs(np.fft.rfft(ev)) ** 2
    f = np.fft.rfftfreq(ev.size, 1 / fsw)
    f0 = w["f0"]

    def pw(lo, hi):
        return float(sp[(f >= lo) & (f < hi)].sum())

    at_f0 = pw(0.94 * f0, 1.06 * f0)
    fr, pp = signal.welch(np.asarray(x, float), fs, nperseg=1 << 13)

    def bp(lo, hi):
        return float(pp[(fr >= lo) & (fr < hi)].sum())

    return {
        "f0": float(f0), "crest": float(fold.max() / fold.mean()), "width": width,
        "chunks_db": 10 * np.log10(pw(4.0, 30.0) / at_f0 + 1e-30),
        "mid_db": 10 * np.log10(pw(30.0, 0.75 * f0) / at_f0 + 1e-30),
        "half_db": 10 * np.log10(pw(0.47 * f0, 0.53 * f0) / at_f0 + 1e-30),
        "top_db": 10 * np.log10(bp(5657, 11314) / bp(2828, 5657) + 1e-30),
        "hi_db": 10 * np.log10(bp(2828, 11314) / bp(20, 20000) + 1e-30),
        "shimmer": float(e.std() / e.mean()), "alt": alt, "fold": (fold / fold.mean()).tolist(),
    }  # fmt: skip


def show(rows: list) -> None:
    print(
        f"{'':44} crest width | chunks  30Hz-.75f0  f0/2 (dB re f0's) | shimmer  alt | 8k re 4k  4k+8k re all"
    )
    for label, m in rows:
        print(f"{label:44} {m['crest']:5.1f} {m['width']:.2f}  | {m['chunks_db']:+6.1f}   {m['mid_db']:+6.1f}"
              f"    {m['half_db']:+6.1f}            | {m['shimmer']:.2f}   {m['alt']:+.2f} |  {m['top_db']:+5.1f}    {m['hi_db']:+5.1f}")  # fmt: skip


PICK = {"mu_s": 1.4, "slip_v": 1.0, "band": (3000.0, 12000.0), "rosin": 8.0}
FAV = {**PICK, "ribbon_m": 0.036, "points": 6}
VIOLIN_STICK = (59.0, 157.0, 169.0)
STIFF_STICK = (83.0, 220.0, 237.0)
SETS = {
    "rosin": {
        "cello's rosin (today)": {},
        "sticky 1.4": {"mu_s": 1.4},
        "sticky 1.6": {"mu_s": 1.6},
        "sticky 1.8": {"mu_s": 1.8},
        "soft x 0.7": {"fall": 0.7},
        "sticky 1.6, firm x 1.5": {"mu_s": 1.6, "fall": 1.5},
        "sticky 1.4, 1 point": {"mu_s": 1.4, "points": 1},
        "cello's, grain 1 x": {"rosin": 1.0},
        "sticky 1.4, grain 1 x": {"mu_s": 1.4, "rosin": 1.0},
        "sticky 1.6, grain 1 x": {"mu_s": 1.6, "rosin": 1.0},
    },
    # the top end: the grain as friction noise made by sliding (broadband, scaled by the sliding
    # speed, none while sticking). x: of the violin's ROSIN_NOISE; band Hz
    "top": {
        "today": {},
        "sliding 1-12 kHz, 1 x": {"slip_v": 1.0, "band": (1000.0, 12000.0), "rosin": 1.0},
        "sliding 1-12 kHz, 2 x": {"slip_v": 1.0, "band": (1000.0, 12000.0), "rosin": 2.0},
        "sliding 1-12 kHz, 4 x": {"slip_v": 1.0, "band": (1000.0, 12000.0), "rosin": 4.0},
        "sliding 1-12 kHz, 8 x": {"slip_v": 1.0, "band": (1000.0, 12000.0), "rosin": 8.0},
        "sliding 3-12 kHz, 4 x": {"slip_v": 1.0, "band": (3000.0, 12000.0), "rosin": 4.0},
        "sliding 3-12 kHz, 8 x": {"slip_v": 1.0, "band": (3000.0, 12000.0), "rosin": 8.0},
        "sliding 3-12 kHz, 16 x": {"slip_v": 1.0, "band": (3000.0, 12000.0), "rosin": 16.0},
        "always on, 1-12 kHz, 2 x": {"band": (1000.0, 12000.0), "rosin": 2.0},
        "sliding 50 Hz-12 kHz, 4 x": {"slip_v": 1.0, "band": (50.0, 12000.0), "rosin": 4.0},
    },
    # the string driving the bow (``engine.Stick``, off in the bass): the friction along the hair
    # excites the stick's modes, which modulate the bow's force. The violin bow's modes 59, 157,
    # 169 Hz, Q ~30 (Askenfelt & Guettler 1998, Fig. 6); a bass bow's are not measured (provisional:
    # the violin's, and x 1.4); the gain (the force's relative change per newton of friction at
    # resonance) provisional. On the bass the notes sit among these modes (E2's h2 is 165 Hz)
    "stick": {
        "the user's pick (top 8 x, sticky 1.4)": {**PICK},
        "stick 0.02 / N": {**PICK, "stick": {"modes": VIOLIN_STICK, "q": 30.0, "gain": 0.02}},
        "stick 0.05 / N": {**PICK, "stick": {"modes": VIOLIN_STICK, "q": 30.0, "gain": 0.05}},
        "stick 0.1 / N": {**PICK, "stick": {"modes": VIOLIN_STICK, "q": 30.0, "gain": 0.1}},
        "stick 0.2 / N": {**PICK, "stick": {"modes": VIOLIN_STICK, "q": 30.0, "gain": 0.2}},
        "stick 0.4 / N": {**PICK, "stick": {"modes": VIOLIN_STICK, "q": 30.0, "gain": 0.4}},
        "stick x 1.4, 0.1 / N": {**PICK, "stick": {"modes": STIFF_STICK, "q": 30.0, "gain": 0.1}},
        "stick x 1.4, 0.2 / N": {**PICK, "stick": {"modes": STIFF_STICK, "q": 30.0, "gain": 0.2}},
        "stick 0.1 / N, Q 10": {**PICK, "stick": {"modes": VIOLIN_STICK, "q": 10.0, "gain": 0.1}},
        "stick 0.1 / N, no top noise": {
            "mu_s": 1.4,
            "stick": {"modes": VIOLIN_STICK, "q": 30.0, "gain": 0.1},
        },
    },
    # the bow's bounce (``engine.Bounce``, ``fable_bass_bounce.bounce_of``) on the user's pick of
    # round 4 (the 36 mm ribbon of 6 points, the top end 8 x, sticky 1.4)
    "bounce": {
        "round 4's pick (no bounce)": {**FAV},
        "second polarization alone, c 0.3": {**FAV, "bounce": {"bounce": False}},
        "bounce, c 0": {**FAV, "bounce": {"c": 0.0}},
        "bounce, c 0.3": {**FAV, "bounce": {}},
        "bounce, c 1": {**FAV, "bounce": {"c": 1.0}},
        "bounce, c 0.3, near the frog (0.10 m)": {**FAV, "bounce": {"hair_m": 0.10}},
        "bounce, c 0.3, near the tip (0.46 m)": {**FAV, "bounce": {"hair_m": 0.46}},
        "bounce, c 0.3, no loss in the hair": {**FAV, "bounce": {"q_axis": None}},
        "bounce, c 1, hair x 3": {**FAV, "bounce": {"c": 1.0, "k_scale": 3.0}},
        "bounce, c 1, hair x 10": {**FAV, "bounce": {"c": 1.0, "k_scale": 10.0}},
        "bounce, c 0.3, today's ribbon (18 mm)": {**PICK, "bounce": {}},
        "today's ribbon, top 8 x (no bounce)": {**PICK},
    },
    # the top end's noise uneven along the hair (``grain_patch``: the depth, rms, of a 4-30 Hz
    # wander of the grain's level; 0.28 m/s puts 1-7 cm of hair in that band). provisional
    "grain": {
        "round 4's pick": {**FAV},
        "grain uneven 0.3": {**FAV, "grain_patch": 0.3},
        "grain uneven 0.6": {**FAV, "grain_patch": 0.6},
        "grain uneven 1.0": {**FAV, "grain_patch": 1.0},
        "grain uneven 0.6, per point": {**FAV, "grain_patch": 0.6, "patch_each": True},
        "grain uneven 1.0, per point": {**FAV, "grain_patch": 1.0, "patch_each": True},
        "grain uneven 0.6, 2-12 Hz": {**FAV, "grain_patch": 0.6, "patch_band": (2.0, 12.0)},
        "grain uneven 0.6, 10-60 Hz": {**FAV, "grain_patch": 0.6, "patch_band": (10.0, 60.0)},
        "grain uneven 0.6, 18 mm ribbon": {**PICK, "grain_patch": 0.6},
        "grain uneven 0.6 and the bounce": {**FAV, "grain_patch": 0.6, "bounce": {}},
        "grain uneven 0.4, 2-12 Hz": {**FAV, "grain_patch": 0.4, "patch_band": (2.0, 12.0)},
        "grain uneven 0.3, 2-12 Hz": {**FAV, "grain_patch": 0.3, "patch_band": (2.0, 12.0)},
    },
    # the rosin's patches along the hair: one slow fluctuation of every point's friction (rms, of
    # the friction; 4-30 Hz at 0.28 m/s is 1-7 cm of hair). provisional: no measured hair
    "patch": {
        "today": {},
        "patch 5 %": {"patch": 0.05},
        "patch 10 %": {"patch": 0.10},
        "patch 20 %": {"patch": 0.20},
        "patch 10 %, sticky 1.4": {"patch": 0.10, "mu_s": 1.4},
        "patch 10 %, sticky 1.6": {"patch": 0.10, "mu_s": 1.6},
        "patch 20 %, sticky 1.6": {"patch": 0.20, "mu_s": 1.6},
        "patch 10 %, 10-60 Hz": {"patch": 0.10, "patch_band": (10.0, 60.0)},
        "force tremor 10 %": {"tremor": 5.0},
        "patch 10 %, per point": {"patch": 0.10, "patch_each": True},
    },
}


def _sim(item) -> tuple:
    import bass_note_match as nm

    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player
    from tutti.strings.violin import thermal as th
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    label, var = item
    # every setting set in every job (a pool's processes are reused)
    keep = _sim.__dict__.setdefault(
        "keep", (th.W03_MU, th.W03_FALL_K, vn.RIBBON_POINTS, db.RIBBON_WIDTH_M)
    )
    th.W03_MU = (var.get("mu_s", keep[0][0]), keep[0][1])
    th.W03_FALL_K = keep[1] * var.get("fall", 1.0)
    vn.RIBBON_POINTS = var.get("points", keep[2])
    db.PROFILE["ROSIN_NOISE"] = var.get("rosin", 0.25) * player.ROSIN_NOISE
    db.PROFILE["ROSIN_BAND_HZ"] = tuple(var.get("band", (50.0, 1000.0)))
    db.PROFILE["ROSIN_POINTS"] = max(var.get("points", 0), player.ROSIN_POINTS)
    # the grain growing with each point's sliding speed and gone while it sticks
    # (``BowModel.rosin_slip_v_m_s``: the engine's option, off by default)
    base_bm = _sim.__dict__.setdefault("bow_model", db.bow_model)
    slip_v = var.get("slip_v", 0.0)

    def bow_model(kind=db.BOW, speed_m_s=None):
        bm = base_bm(kind, speed_m_s)
        return bm if bm is None or not slip_v else dataclasses.replace(bm, rosin_slip_v_m_s=slip_v)

    db.bow_model = bow_model
    seed = var.get("seed", 1)
    ev = [Event(0.05, nm.MIDI, True, 0.5), Event(nm.SECONDS - 0.3, nm.MIDI, False)]
    ctl, _ = db.perform_plan(
        ev, nm.SECONDS, seed=seed, natural=True, vibrato=False, only_string=nm.STRING
    )
    n = ctl.bow_v_m_s.size
    if var.get("patch"):
        band = tuple(var.get("patch_band", (4.0, 30.0)))
        cols = ctl.rosin.shape[1]
        if var.get("patch_each"):
            slow = np.stack(
                [player._wander(n, seed, f"fable bass patch {m}", band) for m in range(cols)],
                axis=1,
            )
        else:
            slow = player._wander(n, seed, "fable bass patch", band)[:, None]
        ctl.rosin = ctl.rosin + var["patch"] * slow
    if var.get("grain_patch"):
        # the sliding noise's own level uneven along the hair (the rosin's patches as the bow
        # travels): the grain x (1 + depth x a slow wander), per point or all points together
        band = tuple(var.get("patch_band", (4.0, 30.0)))
        cols = ctl.rosin.shape[1]
        if var.get("patch_each"):
            slow = np.stack(
                [player._wander(n, seed, f"fable bass grain {m}", band) for m in range(cols)],
                axis=1,
            )
        else:
            slow = player._wander(n, seed, "fable bass grain", band)[:, None]
        ctl.rosin = ctl.rosin * np.maximum(1.0 + var["grain_patch"] * slow, 0.0)
    if var.get("tremor"):
        ctl.noise = ctl.noise * var["tremor"]
    import fable_bass_phrase as fph

    db.RIBBON_WIDTH_M = var.get("ribbon_m", keep[3])
    out = fph.simulate(ctl, None, var.get("stick"), var.get("bounce"))
    fs = en.FS_SIM
    seg = slice(int(nm.SEG_S[0] * fs), int(nm.SEG_S[1] * fs))
    f0 = 440 * 2 ** ((nm.MIDI - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, nm.STRING] * np.sign(ctl.bow_v_m_s[seg])
    m = measure(out["radiated"][seg], fs, f0)
    m["motion"] = db.classify_motion(dv, f0, vb)
    if "normal_n" in out:
        import fable_bass_bounce as fbb

        m["normal"] = fbb.normal_stats(
            out["normal_n"][seg, nm.STRING], ctl.bow_force_n[seg, nm.STRING]
        )
    return label, m, db.to_wav(out["radiated"], common.FS)


def shared_curve() -> tuple[np.ndarray, np.ndarray]:
    """The three real basses' shared missing EQ (``fable_bass_split.py``), sixth octaves to 4.2 kHz."""
    sp = json.loads((OUT / "split.json").read_text(encoding="utf-8"))
    fc = np.array(sp["centres_hz"])
    refs = ("phil", "iowa01", "iowa12")
    g = np.nanmean([np.where(sp[r]["seen"], sp["missing_eq_db"][r], np.nan) for r in refs], axis=0)
    keep = np.isfinite(g) & (fc <= 4200)
    return fc[keep], g[keep]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("measure", "sim", "render"))
    ap.add_argument("--set", default="rosin", choices=tuple(SETS))
    ap.add_argument("--pick", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    if a.what == "measure":
        import fable_bass_noise as fn

        rows = [(label, measure(x, fs, f0)) for label, x, fs, f0 in fn.sources()]
        show(rows)
        (OUT / "stutter.json").write_text(
            json.dumps(rows, indent=1, default=float) + "\n", encoding="utf-8", newline="\n"
        )
        return
    if a.what == "render":
        # --pick "<label>=<file name>" ...: the chosen takes through the three basses' curve
        import fable_bass_bodymap as bm

        from tutti.core import common

        z = np.load(OUT / f"stutter_{a.set}_audio.npz")
        fc, g = shared_curve()
        for item in a.pick:
            label, name = item.split("=")
            common.finish("fable", name, bm._eq(z[label], common.FS, fc, g), root=OUT.parent)
            print("wrote", name)
        return
    jobs = SETS[a.set]
    with ProcessPoolExecutor(min(a.workers, len(jobs))) as ex:
        res = list(ex.map(_sim, jobs.items()))
    show([(f"{label} [{m['motion']}]", m) for label, m, _ in res])
    for label, m, _ in res:
        if "normal" in m:
            q = m["normal"]
            print(f"{label:44} the hair's force {q['lo']:.2f}..{q['hi']:.2f} of the player's, "
                  f"rms {q['rms']:.3f}, off the string {100 * q['off']:.1f} %")  # fmt: skip
    (OUT / f"stutter_{a.set}.json").write_text(
        json.dumps([(label, m) for label, m, _ in res], indent=1, default=float) + "\n",
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    np.savez(OUT / f"stutter_{a.set}_audio.npz", **{label: wav for label, _, wav in res})


if __name__ == "__main__":
    main()
