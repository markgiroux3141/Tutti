import sys

sys.path.insert(0, "scripts/woodwind")
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import clarinet_lip_map as M
import numpy as np

from tutti.woodwind import air
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = M.FS


def rc(x):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))


def job(a):
    midi, vel, target, start_share, hold, ease, seed = a
    geo = cl.tune(verbose=False)
    perf = cp.controls([cp.Note(midi, 0.2, 1.2, vel=vel)], M.AS_PLAYED, seed=seed)
    n = perf.ctl.mouth_pa.size
    t = np.arange(n) / FS
    lip = target * start_share + target * (1 - start_share) * rc((t - 0.2 - hold) / ease)
    out = cl.simulate(geo, replace(perf.ctl, lip_pa=lip))
    x = out["mouthpiece"]
    r = out["radiated"]
    f0 = 440 * 2 ** ((midi - 69) / 12)
    w = int(0.04 * FS)
    cents = [
        1200 * np.log2(air.pitch_hz(x[int(s * FS) : int(s * FS) + w], FS, f0) / f0)
        for s in np.arange(0.24, 0.8, 0.04)
    ]
    k = int(0.01 * FS)
    db = 10 * np.log10(np.mean(r[: r.size // k * k].reshape(-1, k) ** 2, axis=1) + 1e-30)
    held = np.median(db[60:100])
    spk = (np.argmax(db[20:] > held - 3) + 20) * 0.01 - 0.2
    return a, spk, cents


if __name__ == "__main__":
    cl.tune(verbose=False)
    T = 1830.0
    jobs = [
        (82, 0.0, T, ss, h, e, 1)
        for ss, h, e in [
            (0, 0.12, 0.2),
            (0.5, 0.12, 0.2),
            (0.75, 0.12, 0.2),
            (1.0, 0, 0.01),
            (0.5, 0.05, 0.1),
            (0.75, 0.05, 0.1),
            (0, 0.05, 0.1),
        ]
    ]
    with ProcessPoolExecutor(8) as ex:
        for a, spk, c in ex.map(job, jobs):
            print(
                f"start {a[3]:.2f} hold {a[4]:.2f} ease {a[5]:.2f}: speaks {spk * 1000:4.0f} ms | "
                f"cents from 40 ms: " + " ".join(f"{x:+.0f}" for x in c)
            )
