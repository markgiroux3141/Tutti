"""The Philharmonia bassist's body, mapped from his own notes (docs/fable/BASS_TONE_FABLE.md,
question 2: "inverting the body from many of his notes divided by our bridge force").

Every arco-normal single note he recorded (0.5, 1 and 1.5 s; ppp to ff: ~600 files over 28 pitches)
against the model's bridge force at that pitch (the tone set's mf note): D[n, h] = his harmonic level
- the force's. Each note gets its own level and its own tilt (the dynamic, the bow's place and the
corner's rounding are the note's: they are functions of the harmonic number, smooth ones), and one
curve over frequency B(f) is shared by all: his bass, his room, his microphone. Scored on files left
out of the fit (every third), at several resolutions; then B(f) predicts the god EQ of the E2 in his
legato phrase, with and without the E2 files in the fit.

``eq``: the curves as EQs on the model's existing renders, for the ear (reports/strings/bass/fable/):
the three basses' shared missing EQ (``fable_bass_split.py``'s sixth-octave curve, their mean) and the
bassist's own fine curve, each on today's E2 and on the copied phrase (take A).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_bodymap.py [map|eq]
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
F_LO, F_HI = 40.0, 5000.0
HMAX = 40


def _one(path: str):
    import fable_bass_split as fs

    from tutti.strings.bass import reference as br
    from tutti.strings.violin import reference as vref

    p = Path(path)
    parts = p.stem.split("_")
    m = vref.midi_of(parts[1].replace("s", "#"))
    x, sr = br._load(p)
    runs = br._runs(x, sr, -30.0, 0.2)
    if not runs:
        return None
    a, b = max(runs, key=lambda r: r[1] - r[0])
    q = (b - a) // 4
    seg = x[a + q : b - q].astype(float)
    if seg.size < 0.12 * sr:
        return None
    f0, hp, fl = fs.harmonics(seg, sr, 440 * 2 ** ((m - 69) / 12))
    if abs(1200 * np.log2(f0 / (440 * 2 ** ((m - 69) / 12)))) > 55:
        return None
    return p.stem, m, parts[3], f0, hp.tolist(), fl.tolist()


def notes(workers: int = 10) -> list:
    from tutti.strings.bass import reference as br

    cache = OUT / "bodymap_notes.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    files = [str(p) for p in sorted(br.PHIL.glob("double-bass_*_arco-normal.mp3"))
             if p.stem.split("_")[2] in ("05", "1", "15")]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        out = [r for r in ex.map(_one, files, chunksize=8) if r is not None]
    OUT.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out) + "\n", encoding="utf-8", newline="\n")
    return out


def table(ns: list, forces: dict):
    rows, names = [], []
    for stem, m, _dyn, f0, hp, fl in ns:
        cand = sorted(k for k in forces if k[1] == m)
        if not cand:
            continue
        hf = forces[cand[0]]
        hp, fl = np.array(hp), np.array(fl)
        n = min(hp.size, hf.size, HMAX)
        ok = (hp[:n] > 4 * fl[:n]) & (hf[:n] > 0)
        if ok.sum() < 6:
            continue
        d = 10 * np.log10(np.maximum(hp[:n], 1e-30)) - 10 * np.log10(np.maximum(hf[:n], 1e-30))
        for h in np.flatnonzero(ok):
            rows.append((len(names), h + 1, (h + 1) * f0, d[h]))
        names.append(stem)
    return np.array(rows), names


def edges(per_octave: int) -> np.ndarray:
    return F_LO * 2 ** (np.arange(0, int(np.log2(F_HI / F_LO) * per_octave) + 2) / per_octave)


def solve(rows, n_notes: int, per_octave: int, train=None, lam: float = 0.5):
    """Each note's level and tilt, and B over the bins (ridge). Returns (B, bin centres, the rms left
    on the rows outside ``train`` after each such note's own level and tilt)."""
    e = edges(per_octave)
    nb = e.size - 1
    n = rows.shape[0]
    note = rows[:, 0].astype(int)
    lf = np.log2(rows[:, 2] / 500.0)
    b = np.clip(np.searchsorted(e, rows[:, 2]) - 1, 0, nb - 1)
    tr = np.ones(n, bool) if train is None else train
    # alternate: B from the residual of the notes' lines, the lines from the residual of B
    bb = np.zeros(nb)
    for _ in range(30 if per_octave else 1):
        res = rows[:, 3] - bb[b]
        line = np.zeros(n)
        for k in np.unique(note):
            s = note == k
            c = np.polyfit(lf[s], res[s], 1) if s.sum() > 2 else [0.0, res[s].mean()]
            line[s] = np.polyval(c, lf[s])
        if not per_octave:
            break
        r2 = rows[:, 3] - line
        num = np.bincount(b[tr], r2[tr], nb)
        den = np.bincount(b[tr], minlength=nb) + lam
        bb = num / den
    res = rows[:, 3] - bb[b] - line
    te = ~tr if train is not None else tr
    return bb, np.sqrt(e[:-1] * e[1:]), float(np.sqrt(np.mean(res[te] ** 2)))


def phrase_e2(forces: dict):
    import bass_note_match as nm
    import fable_bass_split as fs

    ref = nm._ref()
    f0, hp, fl = fs.harmonics(ref, 44100.0, 83.1)
    hf = forces[sorted(k for k in forces if k[1] == 40)[0]]
    n = min(hp.size, hf.size, 30)
    d = 10 * np.log10(hp[:n]) - 10 * np.log10(hf[:n])
    return np.arange(1, n + 1) * f0, d, hp[:n] > 4 * fl[:n]


def _line_off(f, y, ok):
    c = np.polyfit(np.log2(f[ok]), y[ok], 1)
    return y - np.polyval(c, np.log2(f))


def do_map() -> None:
    import fable_bass_split as fs

    forces = fs.model_forces()
    ns = notes()
    rows, names = table(ns, forces)
    nn = len(names)
    print(f"{nn} files, {rows.shape[0]} harmonics, pitches {len({n[1] for n in ns})}")
    train = (rows[:, 0].astype(int) % 3) != 0
    print("bins / octave | rms dB left on left-out files (0: the notes' own level and tilt only)")
    for per in (0, 3, 6, 12, 24, 48):
        _, _, r = solve(rows, nn, per, train)
        print(f"   {per:3}        | {r:5.2f}")
    fe, de, clear = phrase_e2(forces)
    res = {}
    print("\nthe phrase's E2: its god EQ (his level - the model force's, its own level and tilt removed)"
          " against the curve at h f0")  # fmt: skip
    is_e2 = np.array([names[int(k)].split("_")[1] == "E2" for k in rows[:, 0]])
    for label, sel in (
        ("all his notes", np.ones(rows.shape[0], bool)),
        ("without the E2 files", ~is_e2),
    ):
        for per in (6, 12, 24):
            bb, fc, _ = solve(rows[sel], nn, per)
            pred = np.interp(np.log(fe), np.log(fc), bb)
            g, p = _line_off(fe, de, clear), _line_off(fe, pred, clear)
            r = np.corrcoef(g[clear], p[clear])[0, 1]
            left = np.std((g - p)[clear])
            print(
                f"  {label:22} {per:2} bins / octave: r {r:+.2f}, {np.std(g[clear]):.1f} dB -> {left:.1f} dB"
            )
            res[f"{label} {per}"] = {"r": float(r), "left_db": float(left)}
    bb, fc, _ = solve(rows, nn, 24)
    cnt = np.bincount(
        np.clip(np.searchsorted(edges(24), rows[:, 2]) - 1, 0, fc.size - 1), minlength=fc.size
    )
    (OUT / "bodymap.json").write_text(
        json.dumps({"centres_hz": fc.tolist(), "curve_db": bb.tolist(), "count": cnt.tolist(),
                    "phrase_e2": res}) + "\n", encoding="utf-8", newline="\n")  # fmt: skip
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    f = np.geomspace(F_LO, F_HI, 4000)
    rad = 10 * np.log10(np.abs(bd.radiativity(db.body(), f)) ** 2)
    fig, ax = plt.subplots(figsize=(11, 5))
    ok = cnt > 3
    ax.semilogx(
        fc[ok],
        bb[ok] - bb[ok].mean(),
        label="the bassist's body from his notes (24 bins / octave; tilt free)",
    )
    c = np.polyfit(np.log2(f), rad, 1)
    ax.semilogx(
        f,
        rad - np.polyval(c, np.log2(f)),
        "k",
        lw=0.6,
        alpha=0.6,
        label="the model's radiativity (today's law, its tilt removed)",
    )
    ax.set_xlabel("Hz")
    ax.set_ylabel("dB")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "bodymap.png", dpi=110)
    plt.close(fig)


def _eq(x: np.ndarray, fs: float, f_hz: np.ndarray, g_db: np.ndarray) -> np.ndarray:
    from scipy import signal

    grid = np.linspace(0, fs / 2, 8193)
    g = np.interp(np.log(np.maximum(grid, 1.0)), np.log(f_hz), g_db)  # held flat outside the curve
    fir = signal.firwin2(16383, grid / (fs / 2), 10 ** (g / 20))
    return signal.fftconvolve(x, fir, mode="same")


def do_eq() -> None:
    """The curves as EQs on existing renders (the model's sound through the body it lacks)."""
    import soundfile as sf

    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    sp = json.loads((OUT / "split.json").read_text(encoding="utf-8"))
    fc6 = np.array(sp["centres_hz"])
    shared = np.nanmean(
        [
            np.where(sp[r]["seen"], sp["missing_eq_db"][r], np.nan)
            for r in ("phil", "iowa01", "iowa12")
        ],
        axis=0,
    )
    keep = np.isfinite(shared) & (fc6 <= 4200)
    bm = json.loads((OUT / "bodymap.json").read_text(encoding="utf-8"))
    fc, curve, cnt = np.array(bm["centres_hz"]), np.array(bm["curve_db"]), np.array(bm["count"])
    ok = cnt > 3
    # the bassist's own curve over the model's radiativity in the same bins (tilt of the difference kept
    # from the sixth-octave fit's: the fine curve's own tilt is the notes')
    f = np.geomspace(F_LO, F_HI, 20000)
    r2 = np.abs(bd.radiativity(db.body(), f)) ** 2
    e = edges(24)
    rad = np.array(
        [10 * np.log10(r2[(f >= a) & (f < b)].mean()) for a, b in zip(e[:-1], e[1:], strict=True)]
    )
    fine = curve - rad
    c = np.polyfit(np.log2(fc[ok]), fine[ok], 1)
    fine = fine - np.polyval(c, np.log2(fc))
    ph = np.array(sp["missing_eq_db"]["phil"])
    seen = np.array(sp["phil"]["seen"]) & (fc6 <= 4200)
    c6 = np.polyfit(np.log2(fc6[seen]), ph[seen], 1)
    fine = fine + np.polyval(c6, np.log2(fc))
    src = {
        "E2_today": ROOT / "reports/strings/bass/note_match/ours_today.wav",
        "phrase_takeA": ROOT / "reports/strings/bass/phil_copy/A_perNote.wav",
    }
    for name, p in src.items():
        x, fs = sf.read(p)
        common.finish("fable", f"{name}_1_as_is", x, root=OUT.parent)
        common.finish(
            "fable",
            f"{name}_2_three_basses_curve",
            _eq(x, fs, fc6[keep], shared[keep]),
            root=OUT.parent,
        )
        common.finish(
            "fable", f"{name}_3_his_body_curve", _eq(x, fs, fc[ok], fine[ok]), root=OUT.parent
        )
    for name, p in (("E2_ref", ROOT / "reports/strings/bass/note_match/ref_E2.wav"),
                    ("phrase_ref", ROOT / "reports/strings/bass/phil_copy/ref.wav")):  # fmt: skip
        x, fs = sf.read(p)
        common.finish("fable", name, x, root=OUT.parent)
    print("wrote the EQ takes to", OUT)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="map", choices=("map", "eq"))
    a = ap.parse_args()
    do_map() if a.what == "map" else do_eq()


if __name__ == "__main__":
    main()
