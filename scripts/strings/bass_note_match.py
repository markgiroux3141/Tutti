"""One note matched to the Philharmonia bassist (docs/strings/BASS_PLAN.md "Session 3").

The user (2026-12-09): the bowed takes sound low-passed beside the bassist, who has "really nice high
frequency energy of rosin on the strings"; match one sustained note, whatever it does to the rest of
the instrument, to see whether it can be done. His E2 in the legato phrase
(``double-bass_A1_phrase_mezzo-forte_arco-legato.mp3``, 9.10-10.34 s, +16 c, held +-3 c) against ours
(E2 on the D string, mf, no vibrato, the steady 1.0-2.0 s of a 2.6 s stroke). Per note:
- the harmonics to 10 kHz (dB re their total), banded in third octaves;
- the energy between the harmonics over the harmonics', per band (NHR): the rosin's noise. The body
  filters a band's harmonics and noise alike, so NHR is the string's and the bow's;
- the motion (Helmholtz or not).

``sweep``: the levers for highs on one note, each candidate's radiation law then fitted to this
note's harmonic bands (``bass_tone`` 5-parameter law on our draw), ranked on the harmonic residual
and the NHR's distance to his. ``render``: the best (or ``--pick``) as a wav beside his note and
today's default, at -20 LUFS: reports/strings/bass/note_match/.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_note_match.py sweep|render
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "bass"
NAME = "note_match"
REF_FILE = "double-bass_A1_phrase_mezzo-forte_arco-legato.mp3"
REF_SPAN_S = (9.30, 10.30)
MIDI = 40
STRING = 2
SECONDS = 2.6
SEG_S = (1.0, 2.0)
FMAX = 10_000.0
BANDS = 1000.0 * 2.0 ** (np.arange(-12, 11) / 3)  # 63 Hz .. 10 kHz
# the levers: the rosin's grain (x the violin's ROSIN_NOISE; the bass has the cello's 0.25), the D
# string's T60 at 2 kHz (today 0.21 s, Iowa's radiated pluck decay: a lower bound on the string's own),
# the bow's distance from the bridge (x today's), the force (x today's)
GRIDS = {
    1: {"rosin": (0.25, 1.0, 3.0), "t60_2k": (0.21, 0.6, 1.5), "bow_x": (1.0, 0.7, 0.5),
        "force": (1.0, 1.5)},
    # sweep 1: the grain sets the noise between the harmonics (today 10-13 dB under his); his
    # harmonics 6, 12, 18, 24 are missing (-44, -43, -44, -50 dB): the bow at a node of those modes,
    # 1 / 6 of the string (~157 mm on the stopped 0.944 m; today's 110 mm is 1 / 8.6). Sweep 2 bows there
    # (x 1.43) and past it, with the forces a farther bow wants (Schelleng's window falls with beta)
    2: {"rosin": (2.0, 3.0, 5.0), "t60_2k": (0.21, 0.6), "bow_x": (1.0, 1.43, 1.7),
        "force": (0.6, 1.0, 1.5)},
    # sweep 3: the thermal law fills the bow-node notch (bass_comb_probe.py: h6 -1 dB under its
    # neighbours, -13 dB with the friction curve, on one contact point as on the ribbon), so the plain
    # friction curve on the ribbon ("ribbon") against today's thermal bow ("full"), bowed at 1 / 6
    3: {"rosin": (2.0, 3.0), "t60_2k": (0.21,), "bow_x": (1.43,), "force": (0.6, 0.8, 1.0),
        "bow": ("full", "ribbon")},
}


def _ref() -> np.ndarray:
    from tutti.strings.bass import reference as br

    x, fs = br._load(br.PHIL / REF_FILE)
    assert fs == 44100
    return x[int(REF_SPAN_S[0] * fs) : int(REF_SPAN_S[1] * fs)].astype(float)


def simulate(p: dict, seed: int = 1):
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player
    from tutti.woodwind.air import Event

    db.PROFILE["ROSIN_NOISE"] = p["rosin"] * player.ROSIN_NOISE
    t2 = list(db.STRING_T60_F2_S)
    t2[STRING] = p["t60_2k"]
    db.STRING_T60_F2_S = tuple(t2)
    ev = [Event(0.05, MIDI, True, 0.5), Event(SECONDS - 0.3, MIDI, False)]
    ctl, _ = db.perform_plan(ev, SECONDS, seed=seed, natural=True, vibrato=False, only_string=STRING)
    ctl.bow_x_m = ctl.bow_x_m * p["bow_x"]
    ctl.bow_force_n = ctl.bow_force_n * p["force"]
    out = db.simulate(ctl, bow=p.get("bow"))
    fs = en.FS_SIM
    seg = slice(int(SEG_S[0] * fs), int(SEG_S[1] * fs))
    f0 = 440 * 2 ** ((MIDI - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, STRING] * np.sign(ctl.bow_v_m_s[seg])
    return out, seg, db.classify_motion(dv, f0, vb)


def spectrum(x: np.ndarray, fs: float, f0: float):
    """(f0, harmonic powers per band, noise powers per band, harmonic freqs, harmonic powers)."""
    w = x * np.hanning(x.size)
    n = 1 << int(np.ceil(np.log2(x.size * 2)))
    sp = np.abs(np.fft.rfft(w, n)) ** 2
    fr = np.fft.rfftfreq(n, 1 / fs)
    df = fs / n

    def comb(f):
        hs = np.arange(1, int(min(FMAX, fs / 2 - f) / f) + 1)
        return sp[np.round(hs * f / df).astype(int)].sum()

    grid = f0 * 2 ** (np.linspace(-40, 40, 161) / 1200)
    f0 = float(grid[np.argmax([comb(f) for f in grid])])
    hs = np.arange(1, int(FMAX / f0) + 1)
    near = np.zeros(fr.size, dtype=bool)
    hp = []
    for h in hs:
        m = np.abs(fr - h * f0) <= 0.2 * f0
        near |= m
        hp.append(sp[m].sum())
    hp = np.array(hp)
    lo, hi = BANDS * 2 ** (-1 / 6), BANDS * 2 ** (1 / 6)
    hb = np.array([hp[(hs * f0 >= a) & (hs * f0 < b)].sum() for a, b in zip(lo, hi, strict=True)])
    nb = np.array([sp[(~near) & (fr >= a) & (fr < b)].sum() * (0.6 / 0.4) for a, b in zip(lo, hi, strict=True)])
    # (x 0.6 / 0.4: the noise outside the +-0.2 f0 windows stands for the whole band's)
    return f0, hb, nb, hs * f0, hp


def _db(x):
    return 10 * np.log10(np.maximum(x, 1e-30))


def _shape(b):
    d = _db(b / b.sum())
    return d


def _job(p: dict) -> dict:
    from tutti.strings.violin import engine as en

    out, seg, motion = simulate(p)
    fs = en.FS_SIM
    f0 = 440 * 2 ** ((MIDI - 69) / 12)
    _, hb_f, nb_f, hf, hp_f = spectrum(out["bridge_n"][seg], fs, f0)
    _, hb_r, nb_r, _, _ = spectrum(out["radiated"][seg], fs, f0)
    return {"p": p, "motion": motion, "force_hb": hb_f.tolist(), "force_hf": hf.tolist(),
            "force_hp": hp_f.tolist(), "rad_hb": hb_r.tolist(), "rad_nb": nb_r.tolist(),
            "force_nb": nb_f.tolist()}  # fmt: skip


def fit_law(hf: np.ndarray, hp: np.ndarray, target_hb: np.ndarray):
    """The radiation law (bass_tone's) fitted so the force's harmonics through the body match the
    target's harmonic bands (shape, 63 Hz-10 kHz). Returns (law, residual rms dB, model bands)."""
    import bass_tone as bt
    from scipy import optimize

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    modes = bd.unit_modes(db.BODY, db.BODY_UNIT)
    _, basis = bt.radiativity_basis(hf)
    lo, hi = BANDS * 2 ** (-1 / 6), BANDS * 2 ** (1 / 6)
    sel = [(hf >= a) & (hf < b) for a, b in zip(lo, hi, strict=True)]
    keep = target_hb > 0

    def bands(x):
        h2 = np.abs(bt.areas(modes, bt.law_of(x)) @ basis) ** 2
        p = hp * h2
        return np.array([p[s].sum() for s in sel])

    tgt = _shape(target_hb)[keep]

    def resid(x):
        d = _shape(bands(x))[keep] - tgt
        return d - d.mean()

    starts = [bt.X0[:5]] + [np.array([a, p, s_, math.log(k), sl]) for a, p, s_, k, sl in
                             ((-2.0, -1.0, 2.0, 2000.0, -1.0), (0.0, 0.0, -2.0, 500.0, 1.0),
                              (-3.0, -2.0, 3.0, 8000.0, -2.0), (1.0, 1.0, 0.0, 1000.0, 0.5))]  # fmt: skip
    sols = [optimize.least_squares(resid, np.clip(x0, bt.LO[:5], bt.HI[:5]), bounds=(bt.LO[:5], bt.HI[:5]))
            for x0 in starts]  # fmt: skip
    sol = min(sols, key=lambda s_: s_.cost)
    return bt.law_of(sol.x, "fitted to the bassist's E2 alone (bass_note_match.py)"), \
        float(np.sqrt(np.mean(sol.fun**2))), bands(sol.x)  # fmt: skip


def sweep(workers: int, which: int = 1) -> None:
    import sys

    sys.path.insert(0, str(ROOT / "scripts" / "strings"))
    ref = _ref()
    f0r = 440 * 2 ** ((MIDI - 69) / 12) * 2 ** (16 / 1200)
    _, hb_ref, nb_ref, _, _ = spectrum(ref, 44100.0, f0r)
    nhr_ref = _db(nb_ref) - _db(hb_ref)
    g = GRIDS[which]
    keys = list(g)
    grid = [dict(zip(keys, v, strict=True)) for v in itertools.product(*g.values())]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_job, grid))
    mid = (BANDS >= 500) & (BANDS <= 8000)
    rows = []
    for r in res:
        law, rms, _ = fit_law(np.array(r["force_hf"]), np.array(r["force_hp"]), hb_ref)
        nhr = _db(np.array(r["rad_nb"])) - _db(np.array(r["rad_hb"]))
        d_nhr = float(np.sqrt(np.mean((nhr - nhr_ref)[mid] ** 2)))
        bias = float(np.mean((nhr - nhr_ref)[mid]))
        # today's law, no refit: the harmonic shape as is
        d_now = _shape(np.array(r["rad_hb"])) - _shape(hb_ref)
        rows.append({**r, "law": [law.air, law.plate, law.stat, law.knee_hz, law.slope],
                     "fit_rms_db": rms, "nhr_rms_db": d_nhr, "nhr_bias_db": bias,
                     "now_rms_db": float(np.sqrt(np.mean((d_now - d_now.mean()) ** 2))),
                     "nhr": nhr.tolist()})  # fmt: skip
    rows.sort(key=lambda r: (r["motion"] != "helmholtz", r["fit_rms_db"] + r["nhr_rms_db"]))
    print("ref NHR by band (dB):", " ".join(f"{b:.0f}:{v:+.0f}" for b, v in zip(BANDS, nhr_ref, strict=True)))
    print("rosin t60_2k bow_x force bow | motion | harmonics: now / refit rms | NHR rms / bias (dB) | h6 dip")
    for r in rows:
        p = r["p"]
        h = _db(np.array(r["force_hp"]))
        dip = h[5] - 0.5 * (h[4] + h[6])
        print(f"{p['rosin']:5} {p['t60_2k']:6} {p['bow_x']:5} {p['force']:5} {p.get('bow', 'full'):6} |"
              f" {r['motion'][:5]} | {r['now_rms_db']:5.1f} / {r['fit_rms_db']:4.1f} |"
              f" {r['nhr_rms_db']:5.1f} / {r['nhr_bias_db']:+5.1f} | {dip:+5.1f}")
    (OUT / NAME).mkdir(parents=True, exist_ok=True)
    (OUT / NAME / f"sweep{which}.json").write_text(json.dumps({"bands_hz": BANDS.tolist(), "ref_nhr": nhr_ref.tolist(),
                                                       "rows": rows}, indent=1) + "\n",
                                           encoding="utf-8", newline="\n")  # fmt: skip


def render(pick: int, which: int = 1) -> None:
    import sys

    sys.path.insert(0, str(ROOT / "scripts" / "strings"))
    from scipy import signal

    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    d = json.loads((OUT / NAME / f"sweep{which}.json").read_text(encoding="utf-8"))
    row = d["rows"][pick]
    print("pick", pick, row["p"], row["motion"], "law", [round(v, 4) for v in row["law"]])
    base = {"rosin": 0.25, "t60_2k": 0.21, "bow_x": 1.0, "force": 1.0}
    cut = slice(int(0.6 * common.FS), int(2.3 * common.FS))
    for take, p, law in (("ours_today", base, None), ("ours_matched", row["p"], row["law"])):
        if law is not None:
            db.RADIATION = bd.Radiation(*law, "the bassist's E2 alone")
        out, seg, motion = simulate(p)
        x = db.to_wav(out["radiated"], common.FS)
        common.finish(NAME, take, x[cut], root=OUT)
        print(take, motion)
    # the hand of God on the matched note: every harmonic set to his level (an exact EQ through the
    # harmonics, interpolated in dB between them), the noise, the motion and the wobble left ours
    from tutti.strings.violin import engine as en

    f0 = 440 * 2 ** ((MIDI - 69) / 12)
    _, _, _, hf, hp = spectrum(out["radiated"][seg], en.FS_SIM, f0)
    _, _, _, _, hp_ref = spectrum(_ref(), 44100.0, f0 * 2 ** (16 / 1200))
    n = min(hp.size, hp_ref.size)
    g_db = _db(hp_ref[:n] / hp_ref[:n].sum()) - _db(hp[:n] / hp[:n].sum())
    grid = np.linspace(0, common.FS / 2, 4097)
    gain = 10 ** (np.interp(grid, hf[:n], g_db) / 20)
    fir = signal.firwin2(8191, grid / (common.FS / 2), gain)
    y = signal.fftconvolve(x, fir, mode="same")
    common.finish(NAME, "ours_god", y[cut], root=OUT)
    print("god EQ: per-harmonic gain dB h1-h24", " ".join(f"{v:+.0f}" for v in g_db[:24]))
    from tutti.strings.bass import reference as br

    x, fs = br._load(br.PHIL / REF_FILE)
    seg = x[int(9.10 * fs) : int(10.34 * fs)]
    common.finish(NAME, "ref_E2", signal.resample_poly(seg, common.FS, int(fs)), root=OUT)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("sweep", "render"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--pick", type=int, default=0)
    ap.add_argument("--grid", type=int, default=1)
    a = ap.parse_args()
    sweep(a.workers, a.grid) if a.what == "sweep" else render(a.pick, a.grid)


if __name__ == "__main__":
    main()
