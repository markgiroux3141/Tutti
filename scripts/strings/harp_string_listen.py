"""HP1's listening set: the modal harp string on a rigid end, beside real harps.

Writes reports/strings/harp/hp1/listen/ (git-ignored renders, a tracked README and manifest):

- ``s30_forces`` / ``s16_forces``: the same string plucked at three forces, with a gap between
  (levels kept: the force ladder is a dynamics ladder);
- ``s30_slip`` / ``s30_position``: ladders of one value, each step matched to -28 LUFS (they are
  about colour, not level: "loudness lies");
- ``ref_*``: VCSL's harp at the nearest note (C3, C5: a semitone below the flat strings; the
  discs are HP5) at -28 LUFS, trimmed from its onset;
- a spectrogram beside every file, and ``manifest.json`` with each step's value and the measured
  numbers (T60 of the first partials, the spectral centroid).

The string pushes on a board that does not move, so the output is the force on the board's end,
not a harp's sound: no body yet (HP2). Expect it thin and wiry, and its decays far longer than a
real harp's: the body's share of the damping is not in yet either.

    uv run python scripts/strings/harp_string_listen.py
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from tutti.core.common import FS, LUFS_TARGET, REPO, loudness_gain
from tutti.strings.harp import strings as hs

OUT = REPO / "reports" / "strings" / "harp" / "hp1" / "listen"


def _main_checkout() -> Path:
    """The repo's main checkout: a worktree has no git-ignored recordings of its own."""
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(common).parent


REFS = next(
    r / "real instrument samples" / "VCSL concert harp"
    for r in (REPO, _main_checkout())
    if (r / "real instrument samples" / "VCSL concert harp").is_dir()
)
SECONDS = 4.0
GAP_S = 0.4


def partial_t60_s(x: np.ndarray, f_hz: float, bw_hz: float = 12.0) -> float | None:
    """T60 of the partial at ``f_hz``: its band's envelope in dB, a line fitted from 0.15 s after
    its peak down to 30 dB below it (or the floor); None when the band is too short or noisy."""
    t = np.arange(x.size) / FS
    z = x * np.exp(-2j * math.pi * f_hz * t)
    sos = signal.butter(4, bw_hz / (FS / 2), output="sos")
    env = np.abs(signal.sosfiltfilt(sos, z.real) + 1j * signal.sosfiltfilt(sos, z.imag))
    db = 20 * np.log10(np.maximum(env, 1e-12))
    hop = FS // 100
    db = db[::hop]
    tt = t[::hop]
    i0 = int(np.argmax(db[: len(db) // 2])) + 15
    floor = db[i0:].max() - 30.0
    below = np.nonzero(db[i0:] < floor)[0]
    i1 = i0 + (int(below[0]) if below.size else len(db) - i0)
    if i1 - i0 < 25:
        return None
    slope = np.polyfit(tt[i0:i1], db[i0:i1], 1)[0]
    return float(-60.0 / slope) if slope < 0 else None


def centroid_hz(x: np.ndarray, seconds: float = 0.5) -> float:
    n = int(seconds * FS)
    spec = np.abs(np.fft.rfft(x[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / FS)
    return float(np.sum(f * spec) / np.sum(spec))


LUFS = -28.0
"""This set's loudness target. The project's -20 LUFS (``common.LUFS_TARGET``) clips a plucked
note: VCSL's C5 forte peaks need -27 LUFS to stay under 0 dBFS. Every file here is matched to
the same -28, so the set is loudness-matched (the hard rule) at a different level."""


def gain(x: np.ndarray) -> float:
    """The gain that puts ``x`` at ``LUFS`` (common.loudness_gain's measure, this set's target)."""
    return loudness_gain(x) * 10.0 ** ((LUFS - LUFS_TARGET) / 20.0)


def matched(x: np.ndarray) -> np.ndarray:
    return x * gain(x)


def write(name: str, x: np.ndarray, extra: dict) -> dict:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    OUT.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(x)))
    if peak > 0.99:
        x = x * (0.99 / peak)
        extra["lowered_db"] = 20 * math.log10(0.99 / peak)
    sf.write(OUT / f"{name}.wav", x.astype(np.float32), FS, subtype="FLOAT")
    f, t, s = signal.spectrogram(x, FS, nperseg=4096, noverlap=3072)
    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.pcolormesh(t, f, 10 * np.log10(s + 1e-14), vmin=-130, vmax=-40, shading="auto")
    ax.set_ylim(0, 6000)
    ax.set_xlabel("s")
    ax.set_ylabel("Hz")
    ax.set_title(name)
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=80)
    plt.close(fig)
    return {"file": f"{name}.wav", "seconds": x.size / FS, **extra}


def stats(s: hs.HarpString, y: np.ndarray) -> dict:
    n = np.arange(1, 7)
    f = s.mode_hz(n)
    return {
        "t60_s_measured": {int(k): partial_t60_s(y, float(fk)) for k, fk in zip(n, f, strict=True)},
        "centroid_hz": centroid_hz(y),
    }


def ladder(
    name: str, s: hs.HarpString, values: list, make, label: str, match: bool, note: str
) -> dict:
    """One file: the same pluck repeated, ``make(value)`` giving each step's ``Pluck``."""
    modes = s.modes()
    parts, steps = [], []
    for v in values:
        y, rel = hs.pluck(s, make(v), seconds=SECONDS, modes=modes)
        meas = stats(s, y)
        parts.append(matched(y) if match else y)
        steps.append(
            {
                label: v,
                "release_mm": 1e3 * rel.displacement_m,
                "kinetic_share": rel.kinetic_share,
                **meas,
            }
        )
    if not match:  # one gain for the whole ladder: its middle step at LUFS, the rest relative
        g = gain(parts[len(parts) // 2])
        parts = [p * g for p in parts]
    gap = np.zeros(int(GAP_S * FS))
    x = np.concatenate([p for y in parts for p in (y, gap)])
    return write(
        name,
        x,
        {"string": s.label, "ladder": label, "levels_matched": match, "note": note, "steps": steps},
    )


def reference(name: str, src: str, midi_note: str, f0_hz: float) -> dict:
    x, fs = sf.read(REFS / src, always_2d=True)
    x = x.mean(axis=1)
    if fs != FS:
        g = math.gcd(int(fs), FS)
        x = signal.resample_poly(x, FS // g, int(fs) // g)
    on = int(np.argmax(np.abs(x) > 10 ** (-50 / 20) * np.max(np.abs(x))))
    x = x[max(on - int(0.01 * FS), 0) : max(on - int(0.01 * FS), 0) + int(SECONDS * FS)]
    x = np.pad(x, (0, max(int(SECONDS * FS) - x.size, 0)))
    x[-int(0.02 * FS) :] *= np.linspace(1, 0, int(0.02 * FS))
    y = matched(x)
    n = np.arange(1, 7)
    meas = {
        "t60_s_measured": {int(k): partial_t60_s(y, float(k * f0_hz)) for k in n},
        "centroid_hz": centroid_hz(y),
    }
    return write(name, y, {"source": f"VCSL concert harp (CC0): {src}", "note": midi_note, **meas})


def main() -> None:
    s30, s16 = hs.string("30"), hs.string("16")
    forces = [2.0, 5.0, 9.5]
    items = [
        ladder(
            "s30_forces",
            s30,
            forces,
            lambda f: hs.Pluck(force_n=f),
            "force_n",
            False,
            "string 30 (C#3 = D-flat 3, 138.6 Hz), 2 / 5 / 9.5 N, levels as rendered",
        ),
        ladder(
            "s16_forces",
            s16,
            forces,
            lambda f: hs.Pluck(force_n=f),
            "force_n",
            False,
            "string 16 (C#5 = D-flat 5, 554 Hz), 2 / 5 / 9.5 N, levels as rendered",
        ),
        ladder(
            "s30_slip",
            s30,
            [1.2e-3, 2.4e-3, 3.6e-3, 4.8e-3, 6.1e-3],
            lambda v: hs.Pluck(slip_s=v),
            "slip_s",
            True,
            "the slipping phase, Chadefaux's 1.2-6.1 ms: the attack's edge",
        ),
        ladder(
            "s30_position",
            s30,
            [0.15, 0.25, 0.35, 0.45, 0.5],
            lambda v: hs.Pluck(position=v),
            "position_from_board",
            True,
            "where along the string (fraction of L from the board): near the board is thinner",
        ),
        reference("ref_vcsl_C3_mf", "KSHarp_C3_mf3.wav", "C3: a semitone below string 30", 130.81),
        reference("ref_vcsl_C3_f", "KSHarp_C3_f2.wav", "C3, forte", 130.81),
        reference("ref_vcsl_C5_mf", "KSHarp_C5_mf1.wav", "C5: a semitone below string 16", 523.25),
        reference("ref_vcsl_C5_f", "KSHarp_C5_f1.wav", "C5, forte", 523.25),
    ]
    (OUT / "manifest.json").write_text(
        json.dumps(items, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for it in items:
        print(it["file"], f"{it['seconds']:.1f} s", it.get("lowered_db", ""))


if __name__ == "__main__":
    main()
