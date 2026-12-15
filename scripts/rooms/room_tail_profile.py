"""Where the time goes in the tail at the microphones (docs/rooms/ROOM_SPEED_HANDOFF.md step 3):
`shoebox._traced_tail`'s loop for one group of microphones and one engine source, at the
Serenade's sizes (96 plane waves, nine bands, 262 144-point spectra, a pair of microphones),
each line of the loop timed on its own.

    uv run python scripts/rooms/room_tail_profile.py [--repeat 3]

The envelopes are made up (a decay per plane wave and band); the arithmetic and the array
sizes are the loop's own.
"""

from __future__ import annotations

import argparse
import time
import zlib

import numpy as np
import scipy.fft as sfft

from tutti.rooms import entries
from tutti.rooms import field as big
from tutti.rooms.air import SPEED_OF_SOUND_M_S
from tutti.rooms.shoebox import TAIL_DIRECTIONS, band_weights_at, fibonacci_sphere

FS = 48000
N = 151_216  # the Serenade's detailed responses
N_FFT = 262_144


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repeat", type=int, default=3)
    args = ap.parse_args()
    c = SPEED_OF_SOUND_M_S
    bands = big.WIDE_BANDS_HZ
    f_fine = np.fft.rfftfreq(N_FFT, 1.0 / FS)
    bw_fine = band_weights_at(f_fine, bands)
    dirs = fibonacci_sphere(TAIL_DIRECTIONS)
    nt = int(np.ceil(N / FS / big.BIN_S)) + 1
    tb = (np.arange(nt) + 0.5) * big.BIN_S
    rng0 = np.random.default_rng(1)
    wg = (
        1e-6
        * np.exp(
            -6.9 * tb[None, None, :] / rng0.uniform(1.5, 2.5, (TAIL_DIRECTIONS, len(bands), 1))
        )
        * rng0.uniform(0.5, 1.5, (TAIL_DIRECTIONS, len(bands), nt))
    )
    lead_g = dirs @ np.array([3.5, 0.5, -3.0]) / c
    table = entries.ideal_table("omni", FS)
    fg = table.f_grid
    idx = np.clip(np.searchsorted(fg, f_fine, side="right") - 1, 0, len(fg) - 2)
    w = np.clip((f_fine - fg[idx]) / (fg[idx + 1] - fg[idx]), 0, 1)
    total: dict[str, float] = {}

    def lap(name: str, t0: float) -> float:
        now = time.perf_counter()
        total[name] = total.get(name, 0.0) + now - t0
        return now

    for _ in range(args.repeat):
        t = time.perf_counter()
        # a microphone's view (once per microphone of the group, for all its sources)
        views = []
        for mic in range(2):
            ang = np.arccos(np.clip(dirs @ np.array([-1.0, 0.0, 0.0]), -1, 1))
            e_front, e_rear = table.at(ang, np.full(len(dirs), np.inf))
            lead_s = (dirs @ np.array([3.5, 0.5 - mic, -3.0])) / c
            ph = np.empty((len(dirs), len(f_fine)), complex)
            ph[:, 0] = 1.0
            ph[:, 1:] = np.exp(2j * np.pi * f_fine[1] * lead_s)[:, None]
            np.cumprod(ph, axis=1, out=ph)
            views.append(
                [(ent[:, idx] * (1 - w) + ent[:, idx + 1] * w) * ph for ent in (e_front, e_rear)]
            )
        t = lap("views (a pair; once per group)", t)
        # one source's field at this group
        rng = np.random.default_rng([3, zlib.crc32(b"room tail")])
        white = rng.standard_normal((TAIL_DIRECTIONS, N_FFT))
        t = lap("the white noise's draw", t)
        noise_spec = np.zeros((TAIL_DIRECTIONS, len(f_fine)), complex)
        for b in range(len(bands)):
            at = big.at_samples(wg[:, b], lead_g, N_FFT, FS)
            t = lap("the envelopes on the samples (at_samples)", t)
            env = np.sqrt(4 * np.pi * c / FS * at)
            t = lap("their square roots", t)
            shaped = white * env
            t = lap("noise x envelope", t)
            spec = sfft.rfft(shaped, axis=1, workers=-1)
            t = lap("the spectra (rfft, all cores)", t)
            noise_spec += bw_fine[b][None, :] * spec
            t = lap("the bands' weights and their sum", t)
        for view in views:
            for e in range(2):
                spec = np.einsum("if,if->f", view[e], noise_spec)
                t = lap("the microphones' sums over the waves (einsum)", t)
                sfft.irfft(spec, N_FFT, workers=-1)[:N]
                t = lap("the inverse transforms", t)
    whole = sum(v for k, v in total.items() if not k.startswith("views")) / args.repeat
    print(f"one (group, source), a pair of microphones: {whole:.2f} s")
    for k, v in total.items():
        print(f"  {v / args.repeat:6.2f} s  {k}")


if __name__ == "__main__":
    main()
