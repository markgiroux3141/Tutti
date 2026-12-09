"""Col legno battuto, the stick's own sound by hand (docs/strings/CELLO_PLAN.md "Col legno"): the
second ear test. Heard (2026-12-08): "you hear the percussive sound of something getting hit"; the
body's boom (``cello_battuto_boom.py``) was not it. Our stick is a point mass: it pushes the string
but cannot ring or radiate. A real stick struck at a point rings its own bending modes and radiates
them, and the contact's abrupt force makes a click: the sound of wood hitting metal.

Measured first: the share of each note's first 40 ms off the string's harmonics (500-4000 Hz, re the
whole 60 Hz-12 kHz), his five notes against ours. Then, driven by our own strike's force
(``strike_n``), added to our take:

- the stick's modes: a free-free round rod (``STICK_*``: the stick's length, a mean radius,
  pernambuco's stiffness and density, its Q; provisional: model knowledge), struck at ``STICK_HIT``
  of its length, each mode radiating its acceleration times (f / 1 kHz)^``STICK_RAD_EXP``, driven by
  the force as it lands (``landed``: the engine's strike starts at full force in its first sample; a
  wood-on-metal contact builds over its Hertz time, ``CONTACT_S``);
- the click: the contact force's rate (a rigid stick's sudden stop, its acceleration noise), landed
  over ``CLICK_CONTACT_S``;

each with one gain for the take that puts the median off-harmonic share of the five notes at his.
The radiation exponent, the hit and the contact times swept against his off-harmonic bands over the
first 40 ms (``BANDS``; design: fitted, 24 + 5 settings, the five notes): the stick best at exponent
0, the hit 0.4, 0.5 ms (rms 4.9 dB over 60 Hz-4 kHz; a hole left at 0.8-1.5 kHz, -20 dB, his -12);
the click at 1 ms (3.8 dB). Not physics yet: an ear test of whether the stick's ring is the
"whack".

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_battuto_stick.py

-> reports/strings/cello/articulations/col_legno/stick/ (-20 LUFS, seed 7; ~90 s)
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "articulations" / "col_legno" / "stick"
FS = 48_000
# The stick (provisional: model knowledge): a cello bow's stick ~0.72 m, ~11 mm at the frog to
# ~7 mm at the tip (a mean radius 4.5 mm), pernambuco ~30 GPa along the grain at ~1100 kg/m^3, a
# loss factor ~0.01 (Q ~100); struck ~0.4 of its length from the tip (a battuto's mid-bow).
STICK_L_M = 0.72
STICK_R_M = 0.0045
STICK_E_PA = 30e9
STICK_RHO = 1100.0
STICK_Q = 100.0
STICK_HIT = 0.4
STICK_RAD_EXP = 0.0  # the radiation weight f^exp (design: fitted, -1 to 0.5)
# The contact's Hertz time (provisional: model knowledge): a ~20 g stick at ~0.4 m/s, wood across
# the grain (~2 GPa) on a wound string (radius ~0.6 mm) crossing the ~4.5 mm stick: ~0.5 ms.
CONTACT_S = 0.0005
CLICK_CONTACT_S = 0.001  # design: fitted (0.5-3 ms)
BL = [4.7300, 7.8532, 10.9956, 14.1372, 17.2788] + [(2 * n + 1) * np.pi / 2 for n in range(6, 14)]


def stick_modes() -> list[tuple[float, float]]:
    """(f Hz, the mode's shape at the hit, rms-normalized) for a free-free round rod."""
    c = (STICK_R_M / 2) * np.sqrt(STICK_E_PA / STICK_RHO)
    x = np.linspace(0, 1, 2001)
    out = []
    for bl in BL:
        f = bl**2 / (2 * np.pi * STICK_L_M**2) * c
        if f > 8000:
            break
        sg = (np.cosh(bl) - np.cos(bl)) / (np.sinh(bl) - np.sin(bl))
        u = bl * x
        phi = np.cosh(u) + np.cos(u) - sg * (np.sinh(u) + np.sin(u))
        phi /= np.sqrt(np.mean(phi**2))
        out.append((float(f), float(np.interp(STICK_HIT, x, phi))))
    return out


def landed(force: np.ndarray, fs_sim: float, contact_s: float | None = None) -> np.ndarray:
    """The engine's strike starts at full force in its first sample (the stick placed on the string
    moving); a real wood-on-metal contact builds over its Hertz time. Smoothed by a half-sine of
    ``CONTACT_S`` (area one), so the force's total impulse is kept."""
    n = max(int(round((contact_s or CONTACT_S) * fs_sim)), 2)
    w = np.sin(np.pi * (np.arange(n) + 0.5) / n)
    return np.convolve(force, w / w.sum())[: force.size]


def stick_sound(force: np.ndarray, fs_sim: float) -> np.ndarray:
    force = landed(force, fs_sim)
    y = np.zeros_like(force)
    for f, ph in stick_modes():
        w = 2 * np.pi * f
        b, a = signal.bilinear([1.0, 0.0, 0.0], [1.0, w / STICK_Q, w * w], fs_sim)
        y += ph * ph * (f / 1000.0) ** STICK_RAD_EXP * signal.lfilter(b, a, force)
    return y


def click_sound(force: np.ndarray, fs_sim: float) -> np.ndarray:
    return np.gradient(landed(force, fs_sim, CLICK_CONTACT_S)) * fs_sim / 1e4


def off_share_db(x: np.ndarray, t_s: float, f0: float) -> float:
    """Off-harmonic energy 500-4000 Hz over the first 40 ms, re all of 60 Hz-12 kHz, dB."""
    a = int(t_s * FS)
    y = x[a : a + int(0.04 * FS)]
    p = np.abs(np.fft.rfft(y * np.hanning(y.size), 1 << 14)) ** 2
    f = np.fft.rfftfreq(1 << 14, 1 / FS)
    k = f / f0
    off = np.abs(k - np.round(k)) * f0 >= max(30.0, 0.06 * f0)
    band = off & (f >= 500) & (f < 4000)
    return float(10 * np.log10(p[band].sum() / p[(f > 60) & (f < 12000)].sum()))


BANDS = ((60, 300), (300, 800), (800, 1500), (1500, 2500), (2500, 4000), (4000, 8000))


def off_bands_db(x: np.ndarray, t_s: float, f0: float) -> list[float]:
    """The first 40 ms's off-harmonic energy by band, re all of 60 Hz-12 kHz, dB."""
    a = int(t_s * FS)
    y = x[a : a + int(0.04 * FS)]
    p = np.abs(np.fft.rfft(y * np.hanning(y.size), 1 << 14)) ** 2
    f = np.fft.rfftfreq(1 << 14, 1 / FS)
    k = f / f0
    off = np.abs(k - np.round(k)) * f0 >= max(30.0, 0.06 * f0)
    tot = p[(f > 60) & (f < 12000)].sum()
    return [float(10 * np.log10(p[off & (f >= lo) & (f < hi)].sum() / tot)) for lo, hi in BANDS]


def his_signals() -> list[tuple[np.ndarray, float, float]]:
    import cello_col_legno_listen as cl
    import cello_col_legno_ref as ref

    from tutti.strings.violin import philharmonia as ph

    by = {s.midi: s for s in ph.samples("arco-col-legno-battuto", "mezzo-forte", "cello")}
    out = []
    for m in cl.NOTES:
        x, fs = ph.load(by[m])
        x = np.asarray(x, float)
        x = x.mean(1) if x.ndim > 1 else x
        if int(fs) != FS:
            x = signal.resample_poly(x, FS, int(fs))
        out.append((x, ref.onset(x, FS) / FS, 440 * 2 ** ((m - 69) / 12)))
    return out


def his() -> list[float]:
    return [off_share_db(x, t, f0) for x, t, f0 in his_signals()]


def top_share(x: np.ndarray, t_s: float) -> float:
    """The first 10 ms's share above 4 kHz (his 0.1 %: CELLO_PLAN "Col legno")."""
    a = int(t_s * FS)
    y = x[a : a + int(0.01 * FS)]
    p = np.abs(np.fft.rfft(y * np.hanning(y.size))) ** 2
    f = np.fft.rfftfreq(y.size, 1 / FS)
    return float(p[f > 4000].sum() / p[f > 50].sum())


def fit(dry, wet, hits, f0s, target):
    def med(g):
        return float(
            np.median([off_share_db(dry + g * wet, t, f0) for t, f0 in zip(hits, f0s, strict=True)])
        )

    lo, hi = 1e-8, 1e8
    for _ in range(90):
        g = np.sqrt(lo * hi)
        lo, hi = (g, hi) if med(g) < target else (lo, g)
    g = float(np.sqrt(lo * hi))
    return g, [
        round(off_share_db(dry + g * wet, t, f0), 1) for t, f0 in zip(hits, f0s, strict=True)
    ]


def main() -> None:
    import cello_battuto_boom as bb
    import cello_col_legno_listen as cl
    import fable_cello_listen as li

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    OUT.mkdir(parents=True, exist_ok=True)
    names = ("battuto_notes", "battuto_ostinato")
    with ProcessPoolExecutor(2) as ex:
        takes = {n: (r, f, h) for n, r, f, h in ex.map(bb._render, names)}
    target_each = his()
    target = float(np.median(target_each))
    r, f, hits = takes["battuto_notes"]
    f0s = [440 * 2 ** ((m - 69) / 12) for m in cl.NOTES]
    dry = ce.to_wav(r)
    res = {
        "his_db": [round(v, 1) for v in target_each],
        "his_median_db": round(target, 1),
        "ours_plain_db": [
            round(off_share_db(dry, t, f0), 1) for t, f0 in zip(hits, f0s, strict=True)
        ],
        "stick_modes_hz": [round(m[0]) for m in stick_modes()],
    }
    kinds = {"stick": stick_sound, "click": click_sound}
    gains = {}
    for k, fn in kinds.items():
        gains[k], res[f"ours_{k}_db"] = fit(dry, ce.to_wav(fn(f, en.FS_SIM)), hits, f0s, target)
    res["gains"] = gains
    hs = his_signals()
    res["bands_hz"] = [list(b) for b in BANDS]
    res["his_off_bands_db"] = np.round(
        np.median([off_bands_db(x, t, f0) for x, t, f0 in hs], 0), 1
    ).tolist()
    res["his_above_4k_10ms"] = round(float(np.median([top_share(x, t) for x, t, _ in hs])), 4)
    for k, x in (
        ("plain", dry),
        *((k, dry + gains[k] * ce.to_wav(fn(f, en.FS_SIM))) for k, fn in kinds.items()),
    ):
        res[f"ours_{k}_off_bands_db"] = np.round(
            np.median([off_bands_db(x, t, f0) for t, f0 in zip(hits, f0s, strict=True)], 0), 1
        ).tolist()
        res[f"ours_{k}_above_4k_10ms"] = round(float(np.median([top_share(x, t) for t in hits])), 4)
    print(json.dumps(res, indent=1))
    (OUT / "stick.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )

    li.OUT = OUT
    for n in names:
        r, f, _ = takes[n]
        dry = ce.to_wav(r)
        st = ce.to_wav(stick_sound(f, en.FS_SIM))
        li.write(f"{n}_A_plain", dry)
        li.write(f"{n}_B_stick", dry + gains["stick"] * st)
        li.write(f"{n}_C_click", dry + gains["click"] * ce.to_wav(click_sound(f, en.FS_SIM)))
        if n == "battuto_notes":
            li.write(f"{n}_D_stick_plus6dB", dry + 2 * gains["stick"] * st)
            li.write(f"{n}_E_stick_alone", st)
    li.write("real_battuto_notes", cl.real_notes())


if __name__ == "__main__":
    main()
