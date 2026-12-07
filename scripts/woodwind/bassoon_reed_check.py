"""The bassoon's reed alone (docs/woodwind/BASSOON_PLAN.md B2): Grothe's reed
(``tutti/woodwind/bassoon_reed.py``) quasi-statically against his measured readings, then blown on
Shimizu's cone the way Shimizu blew it.

Shimizu, Naoi & Idogawa, "Vibrations of the reed and the air column in the bassoon", J. Acoust. Soc.
Jpn (E) 10 (5), 269-278 (1989): a cone "simulating the bassoon", 2,520 mm long, 4.00 -> 40.00 mm
in diameter, blown by a plastic bassoon reed with artificial lips while the blowing pressure P rose
slowly from 0 to ~9.5 kPa and fell back (Sec. 3.2, Fig. 4). With one lip setting: B♭1 (30 c sharp)
started at P 2.1 kPa and held over 1.7-3.9 kPa; a wolf-like beating over 3.9-5.3 kPa; further B♭1
patterns; B♭2 (+40 c) from 7.6 kPa, falling back at 7.2 kPa. His reed and lips aren't Grothe's,
so it is a check of the regimes' order and rough pressures, not a fit.

    uv run python scripts/woodwind/bassoon_reed_check.py static
    uv run python scripts/woodwind/bassoon_reed_check.py cone [--up 8] [--down 8] [--pmax 9500]
    uv run python scripts/woodwind/bassoon_reed_check.py cone --lip 3   # a lip force (N), Grothe's
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy import signal

from tutti.woodwind import bassoon as bn
from tutti.woodwind import bassoon_reed as br
from tutti.woodwind.air import FS_SIM, Bore, Controls

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/woodwind/bassoon/reed"
BB1_HZ = 440.0 * 2 ** ((34 - 69) / 12)  # 58.27 Hz, Shimizu's reference (A 440)
# Shimizu 1989 Sec. 3.2, Fig. 4 (one lip setting, l ~15 mm)
SHIMIZU = {
    "threshold_pa": 2.1e3, "bb1_stable_pa": (1.7e3, 3.9e3), "wolf_pa": (3.9e3, 5.3e3),
    "bb2_up_pa": 7.6e3, "bb2_down_pa": 7.2e3, "bb1_cents": 30.0, "bb2_cents": 40.0,
}  # fmt: skip


def cone() -> Bore:
    """Shimizu's cone (r 2.0 -> 20.0 mm over 2.52 m) with Grothe's reed channel in front."""
    px, pr, shift = bn.reed_front([0.0, 2.52], [0.002, 0.020])
    return Bore(2.52 + shift, tuple(px), tuple(pr), (), (), ())


def static() -> None:
    reed = br.BassoonReed()
    dp = np.linspace(0, 10e3, 100001)
    q = reed.static_flow(dp)
    k = int(np.argmax(q))
    print(f"S0 {reed.s0_m2 * 1e6:.2f} mm^2, pM {reed.p_m_pa / 1e3:.1f} kPa, gamma {reed.gamma}")
    print(f"saturation {dp[k] / 1e3:.2f} kPa (Grothe Table 3.2: 2.4), qmax {q[k] * 1e3:.3f} l/s "
          f"(0.35)")  # fmt: skip
    for p in (0, 1e3, 2.4e3, 4e3, 6e3, 8e3, 9e3, 9.5e3):
        a = reed.static_area(np.array([p]))[0]
        f = reed.static_flow(np.array([p]))[0]
        print(f"  dp {p / 1e3:4.1f} kPa  S {a * 1e6:5.2f} mm^2  q {f * 1e3:5.3f} l/s")


def harmonic_f0(seg: np.ndarray, fs: float, fmin: float = 40.0) -> tuple[float, int]:
    """The period's fundamental and the pulses per period: the highest f0 >= fmin whose multiples
    (within 2 %) carry 90 % of the energy in the spectrum's strong peaks (within 20 dB of the
    largest, under 1.5 kHz). The bassoon's low notes put several reed pulses in one period
    (Shimizu's patterns; Grothe 2015: "the number of supporting air column modes"), so a pitch
    tracker's period can be the pulses'. Pulses: the strongest peak's harmonic number."""
    nfft = 4 * seg.size
    x = np.abs(np.fft.rfft(seg * np.hanning(seg.size), nfft))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    band = (f > 0.8 * fmin) & (f < 1500.0)
    k = np.flatnonzero(band[1:-1] & (x[1:-1] > x[:-2]) & (x[1:-1] >= x[2:])) + 1
    if k.size == 0:
        return float("nan"), 0
    k = k[x[k] > 0.1 * x[k].max()]
    lx = np.log(x)
    off = 0.5 * (lx[k - 1] - lx[k + 1]) / (lx[k - 1] - 2 * lx[k] + lx[k + 1])
    fk = (k + off) * (fs / nfft)
    ek = x[k] ** 2
    top = fk[np.argmax(ek)]
    for n in range(1, 13):
        f0 = top / n
        if f0 < fmin:
            break
        h = fk / f0
        on = np.abs(h - np.round(h)) < 0.02 * np.maximum(np.round(h), 1)
        if ek[on].sum() >= 0.9 * ek.sum():
            return float(f0), n
    return float("nan"), 0


def analyse(x: np.ndarray, s_rel: np.ndarray, mouth: np.ndarray, fs: float, win_s: float = 0.5):
    """Per window (the traces decimated to fs): P, the first node's swing (rms, Pa), the period's
    f0 and the pulses in it, the share of the time the reed is shut (S < 1 % S0)."""
    w = int(win_s * fs)
    rows = []
    for k in range(0, x.size - w + 1, w // 2):
        seg = x[k : k + w] - x[k : k + w].mean()
        i0, i1 = k, k + w
        rms = float(np.sqrt(np.mean(seg**2)))
        f0, pulses = harmonic_f0(seg, fs)
        closed = float(np.mean(s_rel[i0:i1] < 0.01))
        rows.append(
            {
                "t_s": (i0 + i1) / 2 / fs,
                "p_pa": float(mouth[i0:i1].mean()),
                "rms_pa": rms,
                "f0_hz": f0,
                "pulses": pulses,
                "closed": closed,
            }  # fmt: skip
        )
    return rows


def label(row: dict) -> str:
    if row["rms_pa"] < 0.02 * max(row["p_pa"], 1.0) or not math.isfinite(row["f0_hz"]):
        return "silent"
    c = 1200 * math.log2(row["f0_hz"] / BB1_HZ)
    n = round(c / 1200)
    name = {0: "Bb1", 1: "Bb2", 2: "Bb3"}.get(n)
    if name and abs(c - 1200 * n) < 150:
        return f"{name} {c - 1200 * n:+.0f} c x{row['pulses']}"
    return f"mode{round(row['f0_hz'] / BB1_HZ)} {row['f0_hz']:.1f} Hz x{row['pulses']}"


def run_cone(up_s: float, down_s: float, pmax: float, lip_n: float | None = None) -> None:
    n_up, n_dn = int(up_s * FS_SIM), int(down_s * FS_SIM)
    mouth = np.concatenate([np.linspace(0, pmax, n_up), np.linspace(pmax, 0, n_dn)])
    ctl = Controls(mouth_pa=mouth, tongue=np.zeros(mouth.size), hole_area_m2=np.zeros((1, 0)))
    reed = br.BassoonReed() if lip_n is None else br.embouchure(lip_n)
    out = br.simulate(cone(), ctl, reed)
    dec = signal.decimate(np.stack([out["mouthpiece"], out["reed"] / reed.s0_m2]), 8, ftype="fir")
    name = "cone" if lip_n is None else f"cone_lip{lip_n:g}"
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUT / f"{name}_signals.npz", fs=FS_SIM / 8, mouth=mouth[::8][: dec.shape[1]],
        mouthpiece=dec[0].astype(np.float32), reed_s0=dec[1].astype(np.float32),
    )  # fmt: skip
    meta = {"lip_n": lip_n, "reed": reed.__dict__, "shimizu": SHIMIZU, "up_s": up_s,
            "down_s": down_s, "pmax_pa": pmax}  # fmt: skip
    write_json(OUT / f"{name}_meta.json", meta)
    report(name)


def report(name: str) -> None:
    """The regimes of a saved cone run (``<name>_signals.npz``) -> ``<name>.json``."""
    meta = json.loads((OUT / f"{name}_meta.json").read_text(encoding="utf-8"))
    sig = np.load(OUT / f"{name}_signals.npz")
    reed = meta["reed"]
    lip = meta["lip_n"]
    where = "" if lip is None else f", lip {lip} N at {br.GROTHE_LIP_POS_MM} mm"
    print(f"reed: S0 {reed['s0_m2'] * 1e6:.2f} mm^2, pM {reed['p_m_pa'] / 1e3:.2f} kPa, gamma "
          f"{reed['gamma']}, fr {reed['f_hz']:.0f} Hz, Q {reed['q']:.1f}{where}")  # fmt: skip
    rows = analyse(sig["mouthpiece"].astype(float), sig["reed_s0"].astype(float),
                   sig["mouth"].astype(float), float(sig["fs"]))  # fmt: skip
    prev = None
    for r in rows:
        r["label"] = label(r)
        r["dir"] = "up" if r["t_s"] < meta["up_s"] else "down"
        kind = r["label"].split()[0] + r["label"].split()[-1]
        mark = " <-" if prev is not None and kind != prev else ""
        prev = kind
        print(f"{r['dir']:4} P {r['p_pa'] / 1e3:5.2f} kPa  swing {r['rms_pa']:6.0f} Pa  "
              f"closed {r['closed']:4.2f}  {r['label']}{mark}")  # fmt: skip
    doc = dict(meta, rows=rows)
    write_json(OUT / f"{name}.json", doc)
    print(f"-> {OUT / name}.json")


def write_json(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("static", "cone", "report"))
    ap.add_argument("--name", default="cone", help="report: a saved run (cone, cone_lip3, ...)")
    ap.add_argument("--up", type=float, default=8.0)
    ap.add_argument("--down", type=float, default=8.0)
    ap.add_argument("--pmax", type=float, default=9.5e3)
    ap.add_argument("--lip", type=float, default=None, help="lip force N (Grothe's embouchure)")
    a = ap.parse_args()
    if a.what == "static":
        static()
    elif a.what == "report":
        report(a.name)
    else:
        run_cone(a.up, a.down, a.pmax, a.lip)
