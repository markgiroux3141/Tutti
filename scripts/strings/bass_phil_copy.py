"""The Philharmonia bassist's legato phrase copied note for note (docs/strings/BASS_PLAN.md
"Session 2"), and our bowed tone against his, harmonic by harmonic.

The user (2026-12-09): the pizzicato is closest, the bowed tone "nasal" and short of the rich low
end of ``double-bass_A1_phrase_mezzo-forte_arco-legato.mp3``. The phrase's notes are its yin track
(60 ms frames) cut where the pitch moves 0.45 semitone, each note's octave checked against its
subharmonics (f/2, 3f/2, 5f/2 at -15 to -50 dB under f and 2f: the leaps to G#2, G2 and C3 are
real); the onsets below are those runs' starts, the repeated notes split where he changed bow.

``render`` plays them (mf, legato, no vibrato: his long E2 holds +-3 c) and writes
reports/strings/bass/phil_copy/{ours,ref}.wav at -20 LUFS. ``analyse`` measures every note's harmonics
(the middle of each note; f0 refined on the harmonic comb; bowed tones are periodic, so the
harmonics are exact) in ours, his, and Iowa's two basses' held notes at the same pitches (mf), each
note's harmonics as dB re its total harmonic power (loudness-free), then:
- per harmonic number, ours minus his (and minus Iowa's);
- third-octave bands (each note's harmonics binned by frequency, power-averaged over notes);
- ours split into the bridge force (the string and bow) and the radiation (radiated over bridge
  force, the body): which half makes the difference.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_phil_copy.py render|analyse
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "bass"
NAME = "phil_copy"
CACHE_DIR = ROOT / "cache" / "strings" / "bass"
REF_FILE = "double-bass_A1_phrase_mezzo-forte_arco-legato.mp3"
# (onset s, midi) from the yin runs; the phrase ends at 11.98 s
NOTES = [(0.09, 33), (0.57, 34), (1.04, 33), (1.61, 35), (2.21, 44), (2.63, 35), (3.18, 43),
         (3.60, 48), (4.11, 43), (4.58, 30), (5.05, 37), (5.59, 30), (6.07, 29), (6.58, 38),
         (7.13, 29), (7.54, 28), (8.50, 28), (9.10, 40), (10.50, 28)]  # fmt: skip
END_S = 11.98
VEL = 0.5
FMAX = 6000.0
BANDS = 1000.0 * 2.0 ** (np.arange(-15, 9) / 3)  # 31.5 Hz .. 6.3 kHz third octaves


def events():
    from tutti.woodwind.air import Event

    ev = []
    for k, (t, m) in enumerate(NOTES):
        end = NOTES[k + 1][0] + 0.005 if k + 1 < len(NOTES) else END_S
        ev += [Event(t, m, True, VEL), Event(end, m, False)]
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev


def _cache(take: str) -> Path:
    return CACHE_DIR / f"phil_copy_{take}.npz"


def render(take: str = "ours") -> None:
    from scipy import signal

    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.bass import reference as br
    from tutti.strings.violin import engine as en

    ctl, plan = db.perform_plan(events(), END_S + 1.0, seed=7, natural=True, vibrato=False)
    out = db.simulate(ctl)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    strings = np.array([p.string for _, _, p, _ in plan.notes])
    np.savez(_cache(take), radiated=out["radiated"], bridge=out["bridge_n"], fs=en.FS_SIM, strings=strings)
    common.finish(NAME, take, db.to_wav(out["radiated"], common.FS), root=OUT)
    x, fs = br._load(br.PHIL / REF_FILE)
    common.finish(NAME, "ref", signal.resample_poly(x, common.FS, int(fs)), root=OUT)
    print("strings", strings.tolist())


def harmonics(x: np.ndarray, fs: float, f0: float, fmax: float = FMAX):
    """(f0 refined, harmonic frequencies, powers) of a periodic segment."""
    w = x * np.hanning(x.size)
    n = 1 << int(np.ceil(np.log2(x.size * 4)))
    sp = np.abs(np.fft.rfft(w, n)) ** 2
    df = fs / n

    def comb(f):
        hs = np.arange(1, int(min(fmax, fs / 2 - f) / f) + 1)
        return sp[np.round(hs * f / df).astype(int)].sum()

    grid = f0 * 2 ** (np.linspace(-40, 40, 161) / 1200)
    f0 = grid[np.argmax([comb(f) for f in grid])]
    hs = np.arange(1, int(fmax / f0) + 1)
    pw = []
    for h in hs:
        i = int(round(h * f0 / df))
        r = max(1, int(0.2 * f0 / df))
        pw.append(sp[max(i - r, 0) : i + r + 1].max())
    return f0, hs * f0, np.array(pw)


def _mid(t0: float, t1: float) -> tuple[float, float]:
    d = t1 - t0
    return t0 + 0.3 * d, t0 + 0.85 * d


def analyse(take: str = "ours") -> None:
    from tutti.strings.bass import reference as br

    z = np.load(_cache(take))
    fs_sim = float(z["fs"])
    rad, bridge, strings = z["radiated"], z["bridge"], z["strings"]
    xr, fs_r = br._load(br.PHIL / REF_FILE)
    iowa = {r: br.held_notes(r, "mf") for r in ("iowa01", "iowa12")}
    rows = []
    for k, (t0, m) in enumerate(NOTES):
        t1 = NOTES[k + 1][0] if k + 1 < len(NOTES) else END_S
        a, b = _mid(t0, t1)
        f = 440 * 2 ** ((m - 69) / 12)
        row = {"t": t0, "midi": m, "string": int(strings[k])}
        _, fr, pr = harmonics(xr[int(a * fs_r) : int(b * fs_r)], fs_r, f * 2 ** (20 / 1200))
        row["ref"] = (fr, pr)
        f_o, fo, po = harmonics(rad[int(a * fs_sim) : int(b * fs_sim)], fs_sim, f)
        _, fb, pb = harmonics(bridge[int(a * fs_sim) : int(b * fs_sim)], fs_sim, f_o)
        row["ours"], row["force"] = (fo, po), (fb, pb)
        for r, notes in iowa.items():
            seg = notes.get((int(strings[k]), m))
            if seg is None:
                seg = next((v for (s, mm), v in notes.items() if mm == m), None)
            if seg is not None:
                row[r] = harmonics(seg, 44100.0, f)[1:]
        rows.append(row)
    report(rows, take)


def _db_rel(p: np.ndarray) -> np.ndarray:
    return 10 * np.log10(p / p.sum() + 1e-30)


def report(rows: list[dict], take: str = "ours") -> None:
    srcs = ["ref", "ours", "iowa01", "iowa12", "force"]
    # per harmonic: ours - ref, ours - iowa (dB re each note's total), h1..h16, by register
    res = {}
    print("per harmonic, dB re the note's total harmonic power (median over notes):")
    print("h    " + " ".join(f"{s:>7}" for s in srcs[:4]) + "   ours-ref")
    for h in range(1, 17):
        vals = {}
        for s in srcs[:4]:
            v = [_db_rel(r[s][1])[h - 1] for r in rows if s in r and len(r[s][1]) >= h]
            vals[s] = float(np.median(v)) if v else np.nan
        print(f"h{h:<3} " + " ".join(f"{vals[s]:7.1f}" for s in srcs[:4]) + f"   {vals['ours'] - vals['ref']:+6.1f}")
        res[f"h{h}"] = vals
    # third-octave bands: each note's harmonics by frequency, power-averaged over notes
    print("\nthird-octave bands, dB re total (notes power-averaged); ours split: force + body = ours")
    print("band_hz " + " ".join(f"{s:>7}" for s in srcs) + "  ours-ref  rad/force")
    edges = BANDS * 2 ** (-1 / 6), BANDS * 2 ** (1 / 6)
    table = {}
    for s in srcs:
        acc, cnt = np.zeros(BANDS.size), 0
        for r in rows:
            if s not in r:
                continue
            f, p = r[s]
            p = p / p.sum()
            for i in range(BANDS.size):
                acc[i] += p[(f >= edges[0][i]) & (f < edges[1][i])].sum()
            cnt += 1
        table[s] = 10 * np.log10(acc / max(cnt, 1) + 1e-30)
    # the body's gain per band: radiated over force (absolute, so harmonics' ratio, averaged)
    gain = np.zeros(BANDS.size)
    for i in range(BANDS.size):
        g = []
        for r in rows:
            fo, po = r["ours"]
            fb, pb = r["force"]
            n = min(len(po), len(pb))
            sel = (fo[:n] >= edges[0][i]) & (fo[:n] < edges[1][i])
            if sel.any():
                g.append(10 * np.log10(po[:n][sel].sum() / pb[:n][sel].sum()))
        gain[i] = np.median(g) if g else np.nan
    gain -= np.nanmax(gain)
    for i, b in enumerate(BANDS):
        print(f"{b:7.0f} " + " ".join(f"{table[s][i]:7.1f}" for s in srcs)
              + f"  {table['ours'][i] - table['ref'][i]:+7.1f}  {gain[i]:+7.1f}")  # fmt: skip
    res["bands_hz"] = BANDS.tolist()
    res["bands"] = {s: table[s].tolist() for s in srcs}
    res["body_gain_db"] = gain.tolist()
    (OUT / NAME).mkdir(parents=True, exist_ok=True)
    path = OUT / NAME / f"analysis_{take}.json"
    path.write_text(json.dumps(res, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["render", "analyse"])
    ap.add_argument("--take", default="ours")
    a = ap.parse_args()
    render(a.take) if a.what == "render" else analyse(a.take)


if __name__ == "__main__":
    main()
