"""A pedal moved under a ringing string (docs/strings/HARP_PLAYER_PLAN.md P3, HARP_PLAN.md
"Discs, pedals and buzz"): the ear's check of ``coupled.PedalAt`` / ``coupled.disc_map`` against
Commons' pedal slide (`real instrument samples/Commons harp techniques/PedSlide.ogg`: an A flat 4
plucked, the A pedal moved to natural about half a second later, 415 -> 441 Hz).

    uv run python scripts/strings/harp_pedal_listen.py [names] [--force]
        -> reports/strings/harp/pedals/listen/<name>.wav, .png, .json

- ``slide_none``: A flat 4 plucked at mf, no pedal moved (the control);
- ``slide_up``: the same, the A pedal to natural at 0.5 s (a disc grips the ringing string);
- ``slide_up2``: then on to sharp at 1.2 s (the second disc);
- ``slide_down``: A natural 4 plucked, the pedal to flat at 0.5 s (a disc lets go);
- ``commons``: the recording, mono, at 48 kHz.

Every file -28 LUFS (``harp_string_listen.LUFS``), so the set is loudness-matched. The harp is
today's (the pooled finger, drift off so the four takes pluck alike); the Python reference plays
it (the Rust engine agrees: tests/strings/test_harp_rust.py ``test_pedal_take_forces``).
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy import signal  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_string_listen as h1  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import player as hp  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "pedals" / "listen"
REF = REPO / "real instrument samples" / "Commons harp techniques" / "PedSlide.ogg"
SECONDS = 3.4  # the recording's length
A_FLAT = hc.HARP_TUNING.with_pedals(
    {k: (hc.FLAT if k == "A" else hc.NATURAL) for k in hc.PEDAL_LETTERS}
)

TAKES = {
    "slide_none": (A_FLAT, 68, ()),
    "slide_up": (A_FLAT, 68, (hc.PedalAt(0.5, "A", hc.NATURAL),)),
    "slide_up2": (
        A_FLAT,
        68,
        (hc.PedalAt(0.5, "A", hc.NATURAL), hc.PedalAt(1.2, "A", hc.SHARP)),
    ),
    "slide_down": (A_FLAT.with_pedal("A", hc.NATURAL), 69, (hc.PedalAt(0.5, "A", hc.FLAT),)),
}


def pitch_track(y: np.ndarray, f_lo: float = 380.0, f_hi: float = 500.0) -> list:
    """(t_s, the strongest line between f_lo and f_hi) every 0.1 s."""
    f, t, s = signal.stft(y, FS, nperseg=8192, noverlap=8192 - 4800)
    sel = (f > f_lo) & (f < f_hi)
    m = np.abs(s[sel])
    peak = f[sel][np.argmax(m, axis=0)]
    return [[round(float(tt), 2), round(float(pk), 1)] for tt, pk in zip(t, peak, strict=True)]


def render(name: str, force: bool) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / f"{name}.wav").exists() and not force:
        return
    t0 = time.time()
    if name == "commons":
        x, fs = sf.read(REF, always_2d=True)
        x = x.mean(axis=1)
        g = math.gcd(int(fs), FS)
        y = signal.resample_poly(x, FS // g, int(fs) // g)
        extra = {"source": "Wikimedia Commons, public domain: PedSlide.ogg (the README there)"}
    else:
        tuning, midi, pedals = TAKES[name]
        note = hp.Note(0.0, midi, "RH", "mf")
        pl = hp.plan([note], tuning, hp.EXACT, seed=1, fs=FS, pedals=pedals)
        perf = hc.perform(pl.events, pl.lead_s + SECONDS, fs=FS, tuning=tuning)
        y = hc.sound(perf)
        # from 10 ms before the pluck, as the recording is cut
        i0 = max(int(round((pl.lead_s - 0.01) * FS)), 0)
        y = y[i0 : i0 + int(SECONDS * FS)]
        extra = {"notes": pl.notes, "pedals": pl.pedals}
    y = np.pad(y, (0, max(int(SECONDS * FS) - y.size, 0)))
    y[-int(0.02 * FS) :] *= np.linspace(1, 0, int(0.02 * FS))
    h1.OUT = OUT
    rec = h1.write(
        name,
        h1.matched(y.astype(float)),
        {"lufs": h1.LUFS, "render_s": round(time.time() - t0, 1), **extra},
    )
    rec["pitch_hz"] = pitch_track(y)
    (OUT / f"{name}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    print(f"{name}: {rec['render_s']} s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for n in a.names or [*TAKES, "commons"]:
        render(n, a.force)


if __name__ == "__main__":
    main()
