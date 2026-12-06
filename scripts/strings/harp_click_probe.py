"""The click at the loud window's end (reports/strings/harp/tone2/README.md, "After listening"):
each render's band above 2 kHz around the window's end, the worst 5 ms frame's excess over the
median of the frames 20-60 ms around it, in dB re the whole band's level over those 50 ms (what
masks it) and as frame / neighbours. Renders: harp_tone_probe.py's cache, 'pre_click' (807f6b7,
before the fix) and 'model'; the window's end from the finger's window and the loud window alone
(neither changed with the fix).

    python scripts/strings/harp_click_probe.py 30:p 32:f ...   -> tone2/probes/click.json
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_render as rr  # noqa: E402
import harp_tone_probe as tp  # noqa: E402

from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import loud as hl  # noqa: E402

FS = 48_000.0
W = 240  # 5 ms


def window_end_s(label: str, dyn: str) -> float:
    """The loud window's end in a tone-probe render (s from its start)."""
    c = hc.coupled()
    m = hc._string_modes(hc.HARP_TUNING, label)
    q0 = np.zeros((2, m.n.size))
    w = hf.play(m, hf.DYNAMICS[dyn], hf.Pad(), q0, q0.copy(), fs_out=FS)
    i_rel = hc.sample_at(rr.PRE_S + w.seconds, FS)
    si = hc.HARP_TUNING.string(label).index
    lam = np.stack([c.s_items[c.items.of(si, p)] for p in (hc.IN_PLANE, hc.SIDEWAYS)])
    zr = (w.q - 1j * (w.v - lam.real * w.q) / lam.imag) * np.exp(
        lam * (i_rel / FS - rr.PRE_S - w.seconds)
    )
    r = hl.ring(m, lam, zr.real, (lam * zr).real, hc.LOUD, FS)
    return i_rel / FS + r.seconds


def click(y: np.ndarray, t_end: float) -> dict:
    hp = signal.sosfiltfilt(signal.butter(4, 2000, "highpass", fs=FS, output="sos"), y)
    i0 = int(round(t_end * FS))
    e = np.array([np.mean(hp[i0 + k * W : i0 + (k + 1) * W] ** 2) for k in range(-12, 12)])
    ref = np.median(np.r_[e[:8], e[16:]])
    k = int(np.argmax(e[8:16])) + 8
    band = np.mean(y[i0 - 5 * W : i0 + 5 * W] ** 2)
    return {
        "frame_ms": (k - 12) * 5,
        "excess_re_band_db": round(float(10 * np.log10(max(e[k] - ref, 1e-40) / band)), 1),
        "frame_re_neighbours_db": round(float(10 * np.log10(e[k] / ref)), 1),
    }


def main() -> None:
    out = {}
    for spec in sys.argv[1:]:
        label, dyn = spec.split(":")
        t_end = window_end_s(label, dyn)
        row = {"window_end_s": round(t_end, 4)}
        for name in ("pre_click", "model"):
            p = tp.path(name, label, dyn, 3.0)
            if p.is_file():
                row[name] = click(np.load(p).astype(float), t_end)
        out[f"{label} {dyn}"] = row
        print(label, dyn, row)
    tp.OUT.mkdir(parents=True, exist_ok=True)
    (tp.OUT / "click.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
