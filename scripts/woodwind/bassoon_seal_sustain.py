"""The soft seal's tone without its attack and its noise (the user, 2026-12-10, on the whole-note
files: "if you take out the messiness at the top, our soft seal is closer in tone to pp and ff
tinySOL than I thought ... I'm wondering if the noisiness, or also the intense top heavy spike at
the beginning of the sound is skewing things a bit").

Per clip of ``reports/woodwind/bassoon/soft_seal/listen/<note>/`` (each at -20 LUFS, the order of
bassoon_soft_seal.listen): the attack (the first 120 ms from the onset) and the sustain (from
400 ms to 100 ms before the end), each band's share of the sustain's power, split into the note's
partials (within 0.1 f0 of k f0, f0 searched +-100 c around the written note) and the rest (noise,
the crackle); and the attack's share above 2 kHz re the sustain's (dB; > 0: the start is
top-heavier). Ours minus TinySOL per band: the whole clip (as B-186), the sustain, the sustain's
partials only.

``cut``: for the ear, per note the soft seal's pp and ff with everything above ``--fc`` removed
(a 4th-order low-pass on the output: a listening probe, not a fix), each followed by TinySOL's,
each at -20 LUFS: ``listen/cut/<note>_cut<fc>.wav`` and one file per clip in ``listen/cut/<note>/``.

    uv run python scripts/woodwind/bassoon_seal_sustain.py [show]
    uv run python scripts/woodwind/bassoon_seal_sustain.py cut --fc 4000

Writes reports/woodwind/bassoon/soft_seal/sustain.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

LISTEN = ROOT / "reports/woodwind/bassoon/soft_seal/listen"
OUT = ROOT / "reports/woodwind/bassoon/soft_seal/sustain.json"
NOTES = ("C2", "E2", "G2", "C3", "D3")
BANDS = ((0, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 24000))
NAMES = ("0-0.5k", "0.5-1k", "1-2k", "2-4k", "4-8k", "8-24k")
STEP = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def f_note(note: str) -> float:
    return 440.0 * 2 ** ((STEP[note[0]] + 12 * (int(note[-1]) - 4)) / 12)


def onset(x: np.ndarray, fs: int) -> int:
    hop = fs // 200
    lv = np.array([np.sqrt(np.mean(x[k : k + hop] ** 2)) for k in range(0, x.size - hop, hop)])
    return int(np.flatnonzero(lv > lv.max() * 10 ** (-30 / 20))[0]) * hop


def spectrum(x: np.ndarray, fs: int) -> tuple[np.ndarray, np.ndarray]:
    w = np.hanning(x.size)
    p = np.abs(np.fft.rfft(x * w)) ** 2
    return np.fft.rfftfreq(x.size, 1 / fs), p


def find_f0(f: np.ndarray, p: np.ndarray, f_nom: float) -> float:
    best, f0 = -1.0, f_nom
    for c in range(-100, 101):
        g = f_nom * 2 ** (c / 1200)
        idx = np.searchsorted(f, g * np.arange(1, 11))
        s = float(np.sum(np.sqrt(p[np.clip(idx, 0, p.size - 1)])))
        if s > best:
            best, f0 = s, g
    return f0


def shares(f: np.ndarray, p: np.ndarray, f0: float) -> dict:
    """Each band's share of the total (dB) and its partials' share of the band."""
    k = np.round(f / f0)
    harm = (k >= 1) & (np.abs(f - k * f0) <= 0.1 * f0 + 2 * (f[1] - f[0]))
    tot = float(p.sum())
    out = {}
    for name, (lo, hi) in zip(NAMES, BANDS, strict=True):
        b = (f >= lo) & (f < hi)
        pb, ph = float(p[b].sum()), float(p[b & harm].sum())
        out[name] = {"db": 10 * np.log10(max(pb, 1e-30) / tot),
                     "harm_db": 10 * np.log10(max(ph, 1e-30) / tot),
                     "harm_share": ph / max(pb, 1e-30)}  # fmt: skip
    return out


def clip(path: Path, f_nom: float) -> dict:
    import soundfile as sf

    x, fs = sf.read(path)
    i0 = onset(x, fs)
    att = x[i0 : i0 + int(0.12 * fs)]
    sus = x[i0 + int(0.4 * fs) : x.size - int(0.1 * fs)]
    fw, pw = spectrum(x[i0:], fs)
    fs_, ps = spectrum(sus, fs)
    fa, pa = spectrum(att, fs)
    f0 = find_f0(fs_, ps, f_nom)
    top = lambda f, p: float(np.sum(p[f >= 2000]) / np.sum(p))  # noqa: E731 (> 2 kHz share)
    return {
        "f0_c": 1200 * np.log2(f0 / f_nom),
        "whole": shares(fw, pw, f0),
        "sustain": shares(fs_, ps, f0),
        "attack_top_db": 10 * np.log10(top(fa, pa) / top(fs_, ps)),
    }


def cut(fc: float) -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.core.common import loudness_gain

    out = LISTEN / "cut"
    out.mkdir(exist_ok=True)
    order = (("ours_seal_d150_f0.3_pp", True), ("TinySOL_pp", False),
             ("ours_seal_d150_f0.3_ff", True), ("TinySOL_ff", False))  # fmt: skip
    tag = f"cut{fc / 1000:g}k"
    lines = [f"The soft seal with its top removed (> {fc:g} Hz, a 4th-order low-pass on the "
             "output: a listening probe, not a fix), against TinySOL as recorded. -20 LUFS each, "
             "1.5 s between clips (bassoon_seal_sustain.py cut).", ""]  # fmt: skip
    for n in NOTES:
        d = LISTEN / n
        if not d.exists():
            continue
        each = out / n
        each.mkdir(exist_ok=True)
        for old in each.glob("*.wav"):
            old.unlink()
        clips, names = [], []
        for what, lp in order:
            path = next(d.glob(f"*_{what}.wav"), None)
            if path is None:
                continue
            x, fs = sf.read(path)
            if lp:
                x = signal.sosfiltfilt(signal.butter(4, fc, fs=fs, output="sos"), x)
                what = f"{what}_{tag}"
            x = x * loudness_gain(x)
            clips.append(x)
            names.append(what)
            sf.write(each / f"{len(names)}_{what}.wav", x.astype(np.float32), fs)
        gap = np.zeros(int(1.5 * fs))
        y = np.concatenate([c for x in clips for c in (x, gap)])
        sf.write(out / f"{n}_{tag}.wav", y.astype(np.float32), fs)
        lines.append(f"{n}_{tag}.wav, in order: "
                     + ", ".join(f"{k} {w}" for k, w in enumerate(names, 1)))  # fmt: skip
    (out / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


def main() -> None:
    if sys.argv[1:2] == ["cut"]:
        fc = float(sys.argv[sys.argv.index("--fc") + 1]) if "--fc" in sys.argv else 4000.0
        cut(fc)
        return
    rows = []
    for n in NOTES:
        d = LISTEN / n
        if not d.exists():
            continue
        clips = {p.stem.split("_", 1)[1]: clip(p, f_note(n)) for p in sorted(d.glob("*.wav"))}
        rows.append({"note": n, "clips": clips})
    OUT.write_text(json.dumps({"rows": rows}, indent=1, default=float), encoding="utf-8",
                   newline="\n")  # fmt: skip
    pairs = (("ours_seal_d150_f0.3_pp", "TinySOL_pp"), ("ours_seal_d150_f0.3_ff", "TinySOL_ff"),
             ("ours_bare_ff", "TinySOL_ff"))  # fmt: skip
    print("ours minus TinySOL, dB per band (share of the note's power):")
    print("  whole = the whole clip (B-186); sus = the sustain; part = the sustain's partials only")
    print(f"{'note':4} {'ours':24} {'':5} " + " ".join(f"{b:>7}" for b in NAMES)
          + " | partials' share of ours 2-4k 4-8k | attack's >2k share re sustain's")  # fmt: skip
    for r in rows:
        c = r["clips"]
        for a, b in pairs:
            if a not in c or b not in c:
                continue
            for key, field in (("whole", "db"), ("sustain", "db"), ("sustain", "harm_db")):
                tag = {"db": "whole" if key == "whole" else "sus", "harm_db": "part"}[field]
                diff = [c[a][key][nm][field] - c[b][key][nm][field] for nm in NAMES]
                tail = ""
                if tag == "part":
                    hs = c[a]["sustain"]
                    tail = (
                        f" | {hs['2-4k']['harm_share']:.2f} {hs['4-8k']['harm_share']:.2f}"
                        f" (TS {c[b]['sustain']['2-4k']['harm_share']:.2f}"
                        f" {c[b]['sustain']['4-8k']['harm_share']:.2f})"
                        f" | {c[a]['attack_top_db']:+.1f} (TS {c[b]['attack_top_db']:+.1f})"
                    )
                print(f"{r['note']:4} {a[5:]:24} {tag:5} "
                      + " ".join(f"{v:+7.1f}" for v in diff) + tail)  # fmt: skip
        print()


if __name__ == "__main__":
    main()
