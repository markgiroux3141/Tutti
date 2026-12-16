"""The clarinet's soft end, probed (2026-12-16; docs/woodwind/CLARINET_RANGE_HANDOFF.md).

Three cheap checks on today's clarinet and player (``cp.UNEVEN``: the written dynamic, not evened),
no engine change:

- ``table``: per note, the loudness table's softest steady point against the breath law's pp / mf /
  ff / fff (radiated level, dB; ``config/woodwind/clarinet_loudness.json``).
- ``ramp``: a pp note, then the breath backed off slowly (to ``--end`` of pp's over 4 s): how soft
  it goes before it stops.
- ``hold``: a pp start, then the breath stepped down to a share of pp's over 0.5 s and held 3 s: the
  settled level (dB re pp's) and pitch (cents re pp's), or the note's death.

Found on 2026-12-16: a pp start backed off 2-4 % settles 5-10 dB under pp, within 2 c; 6 % dies.
"""

from __future__ import annotations

import argparse

import numpy as np

from tutti.woodwind import air, loudness
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = air.FS_SIM


def table() -> None:
    t = loudness.clarinet_table()
    rows = []
    for midi in sorted(t):
        g, lv = np.asarray(t[midi][0]), np.asarray(t[midi][1])
        at = {
            v: float(np.interp(loudness.clarinet_players_gamma(midi, v), g, lv))
            for v in (0, 0.25, 0.85, 1.0)
        }
        pp_kpa = loudness.clarinet_players_gamma(midi, 0) * air.REED_CLOSING_PA / 1e3
        lo_kpa = g[0] * air.REED_CLOSING_PA / 1e3
        rows.append((midi, lv[0], lo_kpa, at[0], pp_kpa, at[0.25], at[0.85], at[1.0]))
    print("midi  softest(dB @kPa)  pp(dB @kPa)   mf    ff   fff | pp-ff  softest-ff  pp-softest")
    for m, lo, lok, pp, ppk, mf, ff, fff in rows:
        print(
            f"{m:4} {lo:6.1f} @{lok:4.2f}   {pp:6.1f} @{ppk:4.2f} {mf:6.1f} {ff:5.1f} {fff:5.1f}"
            f" | {ff - pp:5.1f} {ff - lo:7.1f} {pp - lo:9.1f}"
        )
    a, b, c = np.median([[r[6] - r[3], r[6] - r[1], r[3] - r[1]] for r in rows], axis=0)
    print(f"median pp-ff {a:.1f}  softest-ff {b:.1f}  pp-softest {c:.1f}")


def _pp_take(midi: int, seconds: float):
    perf = cp.controls([cp.Note(midi, 0.2, seconds, vel=0.0)], cp.UNEVEN, seed=1)
    mouth = perf.ctl.mouth_pa.copy()
    p0 = float(np.median(mouth[int(1.0 * FS) : int(1.5 * FS)]))
    return perf, mouth, p0


def ramp(notes: list[int], end: float) -> None:
    hold, span = 1.6, 4.0  # s at pp, s of the ramp
    geo = cl.tune(verbose=False)
    for midi in notes:
        perf, mouth, p0 = _pp_take(midi, 7.0)
        t = np.arange(len(mouth)) / FS
        f = np.clip((t - hold) / span, 0, 1)
        a = int(hold * FS)
        mouth[a:] = np.minimum(mouth[a:], (p0 * (1 - (1 - end) * f))[a:])
        out = cl.simulate(geo, cl.Controls(mouth, perf.ctl.tongue, perf.ctl.hole_area_m2))
        x = np.asarray(out["radiated"], float)
        w = int(0.1 * FS)
        rms = np.sqrt(np.convolve(x**2, np.ones(w) / w, "same"))
        ref = float(np.median(rms[int(1.0 * FS) : int(1.5 * FS)]))
        cells = []
        for ts in np.arange(1.5, hold + span + 0.01, 0.5):
            k = int(ts * FS)
            cells.append(f"{mouth[k] / 1e3:4.2f}kPa {20 * np.log10(rms[k] / ref + 1e-9):6.1f}")
        print(f"{midi:4} pp {p0 / 1e3:.2f} kPa | " + " | ".join(cells), flush=True)


def _period_hz(x: np.ndarray, midi: int) -> float:
    f0 = 440 * 2 ** ((midi - 69) / 12)
    z = np.flatnonzero((x[:-1] <= 0) & (x[1:] > 0))
    if len(z) < 10:
        return float("nan")
    fr = z + (-x[z]) / (x[z + 1] - x[z])  # sub-sample crossings
    hz = FS / np.median(np.diff(fr))
    return hz if 0.7 * f0 < hz < 1.4 * f0 else float("nan")


def hold(notes: list[int], shares: list[float]) -> None:
    geo = cl.tune(verbose=False)
    for midi in notes:
        cells = []
        for share in shares:
            perf, mouth, p0 = _pp_take(midi, 5.6)
            t = np.arange(len(mouth)) / FS
            f = np.clip((t - 1.6) / 0.5, 0, 1)
            mouth = np.where(t > 1.6, np.minimum(mouth, p0 * (1 - (1 - share) * f)), mouth)
            out = cl.simulate(geo, cl.Controls(mouth, perf.ctl.tongue, perf.ctl.hole_area_m2))
            x = np.asarray(out["mouthpiece"], float)
            r = np.asarray(out["radiated"], float)
            a0, a1 = int(1.0 * FS), int(1.5 * FS)  # pp
            b0, b1 = int(4.6 * FS), int(5.4 * FS)  # settled, 2.5 s after the step
            lv = 20 * np.log10(np.std(r[b0:b1]) / np.std(r[a0:a1]) + 1e-12)
            c = 1200 * np.log2(_period_hz(x[b0:b1], midi) / _period_hz(x[a0:a1], midi))
            cells.append(f"x{share:.2f} {share * p0 / 1e3:4.2f}kPa {lv:6.1f} dB {c:+5.0f} c")
        print(f"{midi:4} pp {p0 / 1e3:.2f} kPa | " + " | ".join(cells), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table")
    r = sub.add_parser("ramp")
    r.add_argument("--notes", type=int, nargs="+", default=[50, 57, 64, 67, 70, 74, 79])
    r.add_argument("--end", type=float, default=0.6, help="the breath's end, a share of pp's")
    h = sub.add_parser("hold")
    h.add_argument("--notes", type=int, nargs="+", default=[50, 64, 70, 79])
    h.add_argument("--shares", type=float, nargs="+", default=[0.98, 0.96, 0.94, 0.92])
    a = ap.parse_args()
    if a.cmd == "table":
        table()
    elif a.cmd == "ramp":
        ramp(a.notes, a.end)
    else:
        hold(a.notes, a.shares)


if __name__ == "__main__":
    main()
