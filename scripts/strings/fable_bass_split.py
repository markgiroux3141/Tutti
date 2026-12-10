"""The harmonic shape: string or body? (docs/fable/BASS_TONE_FABLE.md, question 2).

Each real bass's held notes (the Philharmonia bassist's 1-1.5 s single notes, Iowa 2001, Iowa 2012,
mf) against the model's bridge force for the same pitch (the tone set's cache, default bowing): per
note n and harmonic h, D[n, h] = the recording's harmonic level - the model force's (dB). A body (with
its microphone) is a function of frequency, shared by every note; a bowing or string difference is a
function of the harmonic number. Three least-squares models of D, each with a free level per note:

- ``tilt``: a slope per octave of frequency (a tilt can't be told apart: f = h f0);
- ``body``: tilt + a curve over frequency B(f), sixth-octave bins;
- ``string``: tilt + a curve over harmonic number s(h);

each scored on notes left out of the fit (every third note), so a curve that only absorbs its own
notes shows. Then B(f) against the model body's radiativity (today's law): the EQ the model lacks as a
function of frequency, and whether the curve from the bassist's single notes predicts the god EQ of
his E2 in the legato phrase (a note it never saw).

``dip``: every single note's level at 440-560 Hz against its neighbours either side, by pitch (is the
500 Hz hole in his E2 a bow node or the body?).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_split.py [split|dip]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
FMAX = 5000.0
EDGES = 40.0 * 2 ** (np.arange(0, 44) / 6)  # sixth-octave bins, 40 Hz .. 5.7 kHz
CENTRES = np.sqrt(EDGES[:-1] * EDGES[1:])
HMAX = 40


def harmonics(x: np.ndarray, fs: float, f0: float, fmax: float = FMAX):
    """(f0 refined, harmonic powers, the noise floor's power beside each harmonic)."""
    w = x * np.hanning(x.size)
    n = 1 << int(np.ceil(np.log2(x.size * 4)))
    sp = np.abs(np.fft.rfft(w, n)) ** 2
    df = fs / n
    hs0 = np.arange(1, int(min(fmax, fs / 2 - f0) / f0) + 1)

    def comb(f):
        return sp[np.round(hs0 * f / df).astype(int)].sum()

    grid = f0 * 2 ** (np.linspace(-60, 60, 241) / 1200)
    f0 = float(grid[np.argmax([comb(f) for f in grid])])
    hs = np.arange(1, int(fmax / f0) + 1)
    hp, fl = [], []
    half = max(int(round(0.12 * f0 / df)), 2)
    for h in hs:
        c = int(round(h * f0 / df))
        hp.append(sp[c - half : c + half + 1].sum())
        a, b = int(round((h - 0.5) * f0 / df)), int(round((h + 0.5) * f0 / df))
        side = np.concatenate([sp[a : c - 2 * half], sp[c + 2 * half : b]])
        fl.append(np.median(side) * (2 * half + 1) if side.size else 0.0)
    return f0, np.array(hp), np.array(fl)


def _psd_harmonics(f: np.ndarray, p: np.ndarray, f0: float):
    hs = np.arange(1, int(FMAX / f0) + 1)
    return np.array([p[np.abs(f - h * f0) <= 0.12 * f0].sum() for h in hs])


def model_forces() -> dict:
    """(string, midi) -> the default model's bridge-force harmonic powers (mf), from the tone set."""
    import bass_tone as bt

    path = bt.CACHE / f"tone_notes_{bt.source_key()}.json"
    have = json.loads(path.read_text(encoding="utf-8"))
    from tutti.strings.violin import engine as en

    f = np.fft.rfftfreq(bt.NPER, 1 / en.FS_SIM)
    out = {}
    for r in have.values():
        if r["dyn"] != "mf" or r["motion"] != "helmholtz":
            continue
        f0 = 440 * 2 ** ((r["midi"] - 69) / 12) * 2 ** (r["held_cents"] / 1200)
        out[(r["string"], r["midi"])] = _psd_harmonics(
            f, np.asarray(r["bridge_psd"], dtype=float), f0
        )
    return out


def ref_notes(ref: str) -> dict:
    """(string, midi) -> (f0, harmonic powers, floors)."""
    from tutti.strings.bass import reference as br

    out = {}
    for (s, m), x in br.held_notes(ref, "mf").items():
        if m < 28 or x.size < 0.25 * 44100:
            continue
        out[(s, m)] = harmonics(np.asarray(x, dtype=float), 44100.0, 440 * 2 ** ((m - 69) / 12))
    return out


def rows_for(ref: str, forces: dict):
    """(note index, harmonic, frequency, D dB) rows, and the notes' keys."""
    notes = ref_notes(ref)
    rows, keys = [], []
    for (s, m), (f0, hp, fl) in sorted(notes.items(), key=lambda kv: kv[0][1]):
        cand = [(s, m)] if s >= 0 else sorted(k for k in forces if k[1] == m)
        cand = [k for k in cand if k in forces]
        if not cand:
            continue
        hf = forces[cand[0]]
        n = min(hp.size, hf.size, HMAX)
        ok = (hp[:n] > 4 * fl[:n]) & (hf[:n] > 0)  # the harmonic 6 dB clear of its floor
        d = 10 * np.log10(np.maximum(hp[:n], 1e-30)) - 10 * np.log10(np.maximum(hf[:n], 1e-30))
        for h in np.flatnonzero(ok):
            rows.append((len(keys), h + 1, (h + 1) * f0, d[h]))
        keys.append((s, m))
    return np.array(rows), keys


def _design(rows, n_notes: int, kind: str):
    n = rows.shape[0]
    cols = [np.zeros((n, n_notes))]
    cols[0][np.arange(n), rows[:, 0].astype(int)] = 1.0
    cols.append(np.log2(rows[:, 2] / 500.0)[:, None])
    if kind == "body":
        b = np.clip(np.searchsorted(EDGES, rows[:, 2]) - 1, 0, CENTRES.size - 1)
        m = np.zeros((n, CENTRES.size))
        m[np.arange(n), b] = 1.0
        cols.append(m)
    if kind == "string":
        m = np.zeros((n, HMAX))
        m[np.arange(n), rows[:, 1].astype(int) - 1] = 1.0
        cols.append(m)
    return np.hstack(cols)


def fit(rows, n_notes: int, kind: str, train=None):
    """Least squares (a small ridge on the curve); returns (coefficients, residual rms on the rows
    not in ``train``, or on all)."""
    a = _design(rows, n_notes, kind)
    tr = np.ones(rows.shape[0], bool) if train is None else train
    lam = 0.3
    reg = np.zeros(a.shape[1])
    reg[n_notes + 1 :] = lam
    ata = a[tr].T @ a[tr] + np.diag(reg) + 1e-9 * np.eye(a.shape[1])
    x = np.linalg.solve(ata, a[tr].T @ rows[tr, 3])
    te = ~tr if train is not None else tr
    res = rows[te, 3] - a[te] @ x
    if train is not None:  # a left-out note's own level is free: remove its mean
        for k in np.unique(rows[te, 0]):
            sel = rows[te, 0] == k
            res[sel] -= res[sel].mean()
    return x, float(np.sqrt(np.mean(res**2)))


def model_radiativity_db() -> np.ndarray:
    """The model body's radiated power per unit force (today's law), in the bins, dB."""
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    f = np.geomspace(EDGES[0], EDGES[-1], 6000)
    r2 = np.abs(bd.radiativity(db.body(), f)) ** 2
    return np.array(
        [
            10 * np.log10(r2[(f >= a) & (f < b)].mean())
            for a, b in zip(EDGES[:-1], EDGES[1:], strict=True)
        ]
    )


def _detrend(y: np.ndarray, ok: np.ndarray) -> np.ndarray:
    x = np.log2(CENTRES / 500.0)
    c = np.polyfit(x[ok], y[ok], 1)
    return y - np.polyval(c, x)


def split() -> None:
    forces = model_forces()
    rad = model_radiativity_db()
    res = {"centres_hz": CENTRES.tolist(), "model_radiativity_db": rad.tolist()}
    curves = {}
    print(
        "ref     notes rows | rms dB on left-out notes: tilt / +body(f) / +string(h) | tilt dB/oct"
    )
    for ref in ("phil", "iowa01", "iowa12"):
        rows, keys = rows_for(ref, forces)
        nn = len(keys)
        train = (rows[:, 0].astype(int) % 3) != 0
        # a left-out note has no level of its own in the fit: its column is all zero in training,
        # which the ridge's 1e-9 leaves at 0; ``fit`` removes each left-out note's mean
        out = {k: fit(rows, nn, k, train)[1] for k in ("tilt", "body", "string")}
        x, _ = fit(rows, nn, "body")
        tilt = x[nn]
        b = x[nn + 1 :]
        seen = np.array(
            [
                np.any((rows[:, 2] >= a) & (rows[:, 2] < bb))
                for a, bb in zip(EDGES[:-1], EDGES[1:], strict=True)
            ]
        )
        curves[ref] = (b + tilt * np.log2(CENTRES / 500.0), seen)
        print(f"{ref:7} {nn:5} {rows.shape[0]:4} | {out['tilt']:5.2f} / {out['body']:5.2f} / {out['string']:5.2f}"
              f" | {tilt:+5.1f}")  # fmt: skip
        res[ref] = {"notes": [list(k) for k in keys], "left_out_rms_db": out, "tilt_db_oct": float(tilt),
                    "implied_body_db": curves[ref][0].tolist(), "seen": seen.tolist()}  # fmt: skip
    # the EQ the model lacks, by frequency: each bass's implied body over the model's radiativity
    print(
        "\nthe implied body over the model's radiativity (dB, each curve's mean over 80 Hz-3 kHz removed)"
    )
    band = (CENTRES >= 80) & (CENTRES <= 3000)
    print("   Hz   | phil  iowa01 iowa12 | mean of three")
    g = {}
    for ref, (c, seen) in curves.items():
        d = c - rad
        g[ref] = d - d[band & seen].mean()
    for i, fc in enumerate(CENTRES):
        if fc > 4200:
            break
        v = [g[r][i] if curves[r][1][i] else float("nan") for r in ("phil", "iowa01", "iowa12")]
        print(f" {fc:6.0f} | {v[0]:+5.1f} {v[1]:+6.1f} {v[2]:+6.1f} | {np.nanmean(v):+5.1f}")
    res["missing_eq_db"] = {r: g[r].tolist() for r in g}
    ok = band & curves["phil"][1] & curves["iowa01"][1] & curves["iowa12"][1]
    print(
        "\nthe three missing EQs against each other, 80 Hz-3 kHz, tilt removed (correlation, rms dB):"
    )
    dt = {r: _detrend(g[r], ok) for r in g}
    for a, b in (("phil", "iowa01"), ("phil", "iowa12"), ("iowa01", "iowa12")):
        print(f"  {a} vs {b}: r {np.corrcoef(dt[a][ok], dt[b][ok])[0, 1]:+.2f},"
              f" rms {np.sqrt(np.mean((dt[a][ok] - dt[b][ok]) ** 2)):.1f} dB; each alone"
              f" {np.std(dt[a][ok]):.1f} / {np.std(dt[b][ok]):.1f} dB")  # fmt: skip
    # does the single notes' curve predict the phrase's E2 (the god EQ)?
    import bass_note_match as nm

    ref = nm._ref()
    f0e, hp, fl = harmonics(ref, 44100.0, 440 * 2 ** ((40 - 69) / 12) * 2 ** (16 / 1200))
    hf = (
        forces[(2, 40)] if (2, 40) in forces else forces[sorted(k for k in forces if k[1] == 40)[0]]
    )
    n = min(hp.size, hf.size, 30)
    fh = np.arange(1, n + 1) * f0e
    r2 = 10 * np.log10(np.abs(_rad_at(fh)) ** 2)
    god = 10 * np.log10(hp[:n]) - (10 * np.log10(hf[:n]) + r2)
    god -= god.mean()
    pred = np.interp(np.log(fh), np.log(CENTRES), g["phil"])
    pred -= pred.mean()
    clear = hp[:n] > 4 * fl[:n]
    print(
        "\nthe god EQ of his phrase E2 (per harmonic) against the single notes' missing EQ at h f0:"
    )
    print("  h   Hz   god  predicted")
    for h in range(n):
        print(
            f" {h + 1:2} {fh[h]:5.0f} {god[h]:+6.1f} {pred[h]:+6.1f}{'' if clear[h] else '  (in the floor)'}"
        )
    c = np.corrcoef(god[clear], pred[clear])[0, 1]
    left = god[clear] - pred[clear]
    print(f"  correlation {c:+.2f}; god EQ rms {np.std(god[clear]):.1f} dB, after the curve"
          f" {np.std(left):.1f} dB")  # fmt: skip
    res["phrase_e2"] = {"f_hz": fh.tolist(), "god_db": god.tolist(), "predicted_db": pred.tolist(),
                        "clear": clear.tolist(), "r": float(c)}  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "split.json").write_text(json.dumps(res) + "\n", encoding="utf-8", newline="\n")
    _plot(curves, rad, g)


def _rad_at(f: np.ndarray) -> np.ndarray:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    return bd.radiativity(db.body(), f)


def _plot(curves, rad, g) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    band = (CENTRES >= 80) & (CENTRES <= 3000)
    for ref, (c, seen) in curves.items():
        ax[0].semilogx(
            CENTRES[seen],
            (c - c[band & seen].mean())[seen],
            label=f"{ref}: recording / model force",
        )
        ax[1].semilogx(CENTRES[seen], g[ref][seen], label=ref)
    ax[0].semilogx(
        CENTRES, rad - rad[band].mean(), "k--", label="the model's radiativity (today's law)"
    )
    ax[0].set_ylabel("dB (mean over 80 Hz-3 kHz removed)")
    ax[0].set_title("What each real bass's body must be, given the model's bridge force")
    ax[1].set_ylabel("dB")
    ax[1].set_title("The EQ the model lacks, by frequency (implied body - model radiativity)")
    ax[1].set_xlabel("Hz")
    for a in ax:
        a.grid(alpha=0.3, which="both")
        a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "split.png", dpi=110)
    plt.close(fig)


def dip() -> None:
    """Each of the bassist's single notes: the harmonics in 440-560 Hz against those in 330-440 and
    560-720 Hz, and the harmonic numbers that fall there."""
    notes = ref_notes("phil")
    print(
        "midi  f0   harmonics in 440-560 Hz | level there re the mean of 330-440 and 560-720 Hz (dB)"
    )
    vals = []
    for (_, m), (f0, hp, _fl) in sorted(notes.items(), key=lambda kv: kv[0][1]):
        f = np.arange(1, hp.size + 1) * f0
        lv = 10 * np.log10(np.maximum(hp, 1e-30))
        mid = (f >= 440) & (f < 560)
        lo, hi = (f >= 330) & (f < 440), (f >= 560) & (f < 720)
        if not mid.any() or not lo.any() or not hi.any():
            continue
        d = lv[mid].mean() - 0.5 * (lv[lo].mean() + lv[hi].mean())
        vals.append(d)
        print(
            f" {m:3} {f0:6.1f}  {','.join(str(h + 1) for h in np.flatnonzero(mid)):12} | {d:+6.1f}"
        )
    print(f"median {np.median(vals):+.1f} dB over {len(vals)} notes; below -6 dB in"
          f" {sum(v < -6 for v in vals)}; above +6 dB in {sum(v > 6 for v in vals)}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="split", choices=("split", "dip"))
    a = ap.parse_args()
    split() if a.what == "split" else dip()


if __name__ == "__main__":
    main()
    _ = math
