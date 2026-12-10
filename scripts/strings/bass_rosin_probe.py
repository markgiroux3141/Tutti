"""Bass rosin against the cello's (docs/strings/BASS_PLAN.md "Session 2"; the user, 2026-12-09: bass
rosin is soft and sticky, "almost like taffy", the hair black and coarser: are we modelling that?).

The bass plays the cello's thermal law (``thermal`` "g04": W03's friction falling from 1.2 at
ambient by 0.85 over 40 K, carried on to 0.1). A softer rosin softens at a smaller temperature rise
(the fall over fewer kelvin: ``fall``), a stickier one (and coarser hair) grips harder cold
(``mu_s``). No bass rosin is measured (provisional); this probe asks what each does:
- each open string and a fifth up at mf (seed 1): motion, held pitch, and the bridge force's
  brightness (harmonics 8-16 over 1-3, dB; E1-E2's excess over the real basses is there);
- the open E from rest at Iowa's own 2 kHz loss (0.31 s, 500 Hz 0.73 s), pp and mf, three seeds:
  the loss session 1 had to raise (``bass.STRING_T60_F2_S``) because the E slipped twice.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_rosin_probe.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

VARIANTS = {
    "cello": {},
    "fall0.7": {"fall": 0.7},
    "fall0.5": {"fall": 0.5},
    "mu1.4": {"mu_s": 1.4},
    "mu1.4_fall0.7": {"mu_s": 1.4, "fall": 0.7},
    "mu1.6_fall0.5": {"mu_s": 1.6, "fall": 0.5},
}


def _setup(var: dict, iowa_e: bool = False) -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import thermal as th

    th.W03_FALL_K = 40.0 * var.get("fall", 1.0)
    th.W03_MU = (var.get("mu_s", 1.2), th.W03_MU[1])
    if iowa_e:
        db.STRING_T60_F1_S = (0.73, *db.STRING_T60_F1_S[1:])
        db.STRING_T60_F2_S = (0.31, *db.STRING_T60_F2_S[1:])


def _brightness(x: np.ndarray, fs: float, f0: float) -> float:
    w = x * np.hanning(x.size)
    n = 1 << int(np.ceil(np.log2(x.size * 2)))
    sp = np.abs(np.fft.rfft(w, n)) ** 2
    df = fs / n

    def h(k):
        i = int(round(k * f0 / df))
        r = max(1, int(0.2 * f0 / df))
        return sp[i - r : i + r + 1].max()

    hi = sum(h(k) for k in range(8, 17))
    lo = sum(h(k) for k in range(1, 4))
    return float(10 * np.log10(hi / lo))


def _one(args):
    name, s, off, vel, seed, iowa_e = args
    _setup(VARIANTS[name], iowa_e)
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    m = db.OPEN_MIDI[s] + off
    ev = [Event(0.05, m, True, vel), Event(2.2, m, False)]
    ctl, _ = db.perform_plan(ev, 2.4, seed=seed, natural=True, vibrato=False, only_string=s)
    out = db.simulate(ctl)
    seg = slice(int(0.8 * fs), int(2.0 * fs))
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    dv = out["slip"][seg, s] * np.sign(ctl.bow_v_m_s[seg])
    f0 = db.OPEN_HZ[s] * 2 ** (off / 12)
    mo = db.classify_motion(dv, f0, vb)
    st = db.slip_starts(dv, vb)
    c = 1200 * np.log2(fs / np.median(np.diff(st)) / f0) if st.size > 3 else np.nan
    br = _brightness(out["bridge_n"][seg], fs, f0)
    return args, mo, float(c), br, float(np.max(out["temperature_k"][seg]))


def main() -> None:
    jobs = []
    for name in VARIANTS:
        jobs += [(name, s, off, 0.5, 1, False) for s in range(4) for off in (0, 7)]
        jobs += [(name, 0, 0, v, seed, True) for v in (0.2, 0.5) for seed in (1, 2, 3)]
    res = {}
    with ProcessPoolExecutor(12) as ex:
        for args, mo, c, br, tk in ex.map(_one, jobs):
            res.setdefault(args[0], []).append((args, mo, c, br, tk))
    for name, rows in res.items():
        notes = [r for r in rows if not r[0][5]]
        e = [r for r in rows if r[0][5]]
        print(f"== {name}")
        print("   notes (string+off: motion, cents, bright h8-16/h1-3 dB, peak K):")
        print("   " + "  ".join(f"{'EADG'[a[1]]}+{a[2]}:{mo[:4]},{c:+.0f}c,{br:+.1f},{tk:.0f}K"
                                 for a, mo, c, br, tk in notes))  # fmt: skip
        print(f"   bright mean {np.mean([r[3] for r in notes]):+.1f} dB; Helmholtz "
              f"{sum(r[1] == 'helmholtz' for r in notes)}/{len(notes)}")
        print("   open E at Iowa's loss (vel, seed: motion, cents):",
              "  ".join(f"{a[3]},{a[4]}:{mo[:4]},{c:+.0f}c" for a, mo, c, _, _ in e))


if __name__ == "__main__":
    main()
