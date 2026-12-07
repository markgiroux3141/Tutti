"""How far a bassoon's upper harmonics move re its low ones with direction (decision 12 (a)).

Grothe & Kob 2019 (ISMA 2019, 139-145; data: Grothe & Kob, HfM Detmold 2020,
urn:nbn:de:hbz:575-opus4-971, CC BY 4.0; cache/woodwind/sources/bassoon/physics/
grothe_kob_2019_bassoon_directivity_data/bassoon_53.mat) measured a modern German bassoon fingered
F3, without a player, driven by Grothe & Amengual Gari 2019's valve, at 2 m on a 5 deg sphere:
RR (37 x 73 x 12) is the level per direction for the harmonics f = 176 ... 2096 Hz, each re its own
maximum, floored 40 dB down. The bassoon's axis is y (vertical, Fig. 2); index i is the polar angle
from +z (5 i deg), j the azimuth from +x toward +y (5 j deg; j = 72 repeats j = 0).

Each harmonic is referred to its sphere's power mean (its directivity, as if every harmonic carried
equal sound power), then the bands of ``bassoon_reed_to_room.py split`` are taken re the 50-500 Hz
band, per direction. The spread of that tilt over directions says how much one microphone can
brighten or darken a recording. Caveats (the paper): the valve's output falls ~10 dB by 1.5 kHz and
~25 dB by 2 kHz (Fig. 1); the 5 deg grid aliases from ~1 kHz; one fingering; no player.

Ours: the F3 pulse of ``bassoon_reed_to_room`` with each opening's flow returned
(``bassoon_reed.simulate(sources=True)``), radiated as monopoles on the unfolded bore's line to 2 m
from its middle at every angle from the axis (so our pattern is axisymmetric).

    uv run python scripts/woodwind/bassoon_directivity.py measured
    uv run python scripts/woodwind/bassoon_directivity.py model

Writes reports/woodwind/bassoon/directivity/{measured,model}.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

MAT = (
    ROOT
    / "cache/woodwind/sources/bassoon/physics"
    / "grothe_kob_2019_bassoon_directivity_data/bassoon_53.mat"
)
OUT = ROOT / "reports/woodwind/bassoon/directivity"
# bassoon_reed_to_room.band_tilt's bands (Hz); the reference is 50-500 Hz
BANDS = {"0.5-1": (500, 1000), "1-1.4": (1000, 1400), "1.4-2": (1400, 2000), "2-2.1": (2000, 2200)}
REF = (50, 500)
DIST_M = 2.0  # the paper's microphone distance
PCT = (5, 25, 50, 75, 95)


def load_measured() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Levels (dB re each harmonic's max; n_theta x n_phi x 12), f (Hz), theta, phi (rad)."""
    import scipy.io

    m = scipy.io.loadmat(MAT)
    rr = np.asarray(m["RR"], float)[:, :-1, :] - 40.0  # drop the repeated 360 deg column
    f = np.asarray(m["f"], float).ravel()
    th = np.deg2rad(5.0 * np.arange(rr.shape[0]))
    ph = np.deg2rad(5.0 * np.arange(rr.shape[1]))
    return rr, f, th, ph


def directivity(lev_db: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Each harmonic (last axis) re its own area-weighted power mean."""
    p = 10 ** (lev_db / 10)
    mean = (p * w[..., None]).sum(axis=tuple(range(w.ndim))) / w.sum()
    return lev_db - 10 * np.log10(mean)


def band_tilt(d_db: np.ndarray, f: np.ndarray) -> dict[str, np.ndarray]:
    """Per direction: each band's power (harmonics equal-powered) re the 50-500 Hz band, dB."""
    p = 10 ** (d_db / 10)

    def band(lo: float, hi: float) -> np.ndarray:
        k = (f >= lo) & (f < hi)
        return 10 * np.log10(p[..., k].mean(axis=-1))

    ref = band(*REF)
    return {name: band(lo, hi) - ref for name, (lo, hi) in BANDS.items()}


def wpct(x: np.ndarray, w: np.ndarray) -> list[float]:
    """Weighted percentiles PCT of x."""
    x, w = x.ravel(), np.broadcast_to(w, x.shape).ravel()
    o = np.argsort(x)
    c = np.cumsum(w[o]) / w.sum()
    return [round(float(np.interp(q / 100, c, x[o])), 1) for q in PCT]


def stats(tilt: dict[str, np.ndarray], w: np.ndarray, mask: np.ndarray) -> dict[str, list[float]]:
    return {b: wpct(v[mask], w[mask]) for b, v in tilt.items()}


def measured() -> dict:
    rr, f, th, ph = load_measured()
    tt, pp = np.meshgrid(th, ph, indexing="ij")
    w = np.sin(tt) + 1e-3  # area weights (the poles keep a sliver)
    uy = np.sin(tt) * np.sin(pp)  # the direction's component along the bassoon's axis
    elev = np.rad2deg(np.arcsin(np.clip(uy, -1, 1)))  # re the plane across the bassoon's axis
    d = directivity(rr, w)
    tilt = band_tilt(d, f)
    zones = {
        "sphere": np.ones_like(w, bool),
        "across the axis (|elev| <= 10)": np.abs(elev) <= 10,
        "recording (elev -10..+45)": (elev >= -10) & (elev <= 45),
    }
    res: dict = {"f_hz": f.tolist(), "percentiles": list(PCT), "bands_re_50_500": {}}
    print("Grothe & Kob 2019, F3, no player: band re 50-500 Hz, re the sphere's power mean (dB)")
    print(f"percentiles {PCT}")
    for zn, mask in zones.items():
        s = stats(tilt, w, mask)
        res["bands_re_50_500"][zn] = s
        for b, v in s.items():
            print(f"  {zn:32} {b:6}: {' '.join(f'{x:+6.1f}' for x in v)}")
    # per harmonic, re the two lowest: the 5-95 % span over the sphere
    ref = 10 * np.log10((10 ** (d[..., :2] / 10)).mean(axis=-1))
    span = {}
    for k in range(len(f)):
        q = wpct(d[..., k] - ref, w)
        span[int(f[k])] = q
    res["harmonic_re_h1h2_sphere"] = span
    print("per harmonic re h1-h2, sphere 5/50/95 %:")
    print(
        "  "
        + "  ".join(f"{int(fk)}: {v[0]:+.0f}/{v[2]:+.0f}/{v[4]:+.0f}" for fk, v in span.items())
    )
    # two microphones 30 deg apart in azimuth across the axis: how different their tilts
    j30 = 6
    for b in ("1-1.4", "1.4-2"):
        dd = np.abs(tilt[b] - np.roll(tilt[b], j30, axis=1))
        m = zones["across the axis (|elev| <= 10)"]
        res.setdefault("mics_30deg_apart_abs_diff", {})[b] = wpct(dd[m], w[m])
        print(f"  two mics 30 deg apart (around the axis), |diff| {b}: {wpct(dd[m], w[m])}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "measured.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def model() -> dict:
    import bassoon_b3 as b3
    import bassoon_reed_to_room as r2r

    from tutti.woodwind import bassoon as bn
    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.air import FS_SIM, Controls
    from tutti.woodwind.bassoon_design import main_bassoon

    note = "F3"
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    n = int(r2r.DUR_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    ctl = Controls(np.zeros(n), np.zeros(n), hole_area_m2=area)
    lip = b3.lip_force_n(b3.midi(note), "mf", "paired")
    reed = br.with_grothe_veq(br.embouchure(lip), body.reed_channel_m3())
    drive = r2r.PULSE_PEAK_M3S * np.exp(-0.5 * ((t - r2r.PULSE_T0_S) / r2r.PULSE_SIGMA_S) ** 2)
    out = br.simulate(bore, ctl, reed, drive_flow_m3s=drive, sources=True)
    flows = np.column_stack([out["hole_flows"], out["bell_flow"]])
    xs = np.array([*bore.hole_x_m, bore.length_m]) - bore.length_m / 2
    _, f, _, _ = load_measured()
    q_in = np.array([np.sum(drive * np.exp(-2j * math.pi * fk * t)) for fk in f])
    qk = np.array(
        [[np.sum(flows[:, s] * np.exp(-2j * math.pi * fk * t)) for s in range(len(xs))] for fk in f]
    )
    qk /= q_in[:, None]  # each opening's flow per unit drive, per harmonic
    th = np.deg2rad(np.arange(0, 181, 5.0))  # the angle from the bore's line (toward the bell)
    lev = np.zeros((th.size, f.size))
    for i, a in enumerate(th):
        lx, ly = DIST_M * math.cos(a), DIST_M * math.sin(a)
        r = np.hypot(lx - xs, ly)
        k = 2 * math.pi * f[:, None] / br.C
        pr = (1j * 2 * math.pi * f[:, None] * qk * np.exp(-1j * k * r[None, :]) / r[None, :]).sum(
            axis=1
        )
        lev[i] = 20 * np.log10(np.abs(pr))
    w = np.sin(th) + 1e-3
    d = directivity(lev, w)
    tilt = band_tilt(d, f)
    abeam = int(np.argmin(np.abs(th - math.pi / 2)))
    res: dict = {
        "percentiles": list(PCT),
        "bands_re_50_500_sphere": stats(tilt, w, np.ones_like(w, bool)),
        "abeam": {b: round(float(v[abeam]), 1) for b, v in tilt.items()},
        "per_angle_deg": {
            int(round(math.degrees(a))): {b: round(float(v[i]), 1) for b, v in tilt.items()}
            for i, a in enumerate(th)
            if i % 3 == 0
        },
    }
    print(
        "ours, F3 pulse, monopoles on the unfolded line, 2 m: band re 50-500 Hz re sphere mean (dB)"
    )
    for b, v in res["bands_re_50_500_sphere"].items():
        print(f"  sphere {b:6}: {' '.join(f'{x:+6.1f}' for x in v)}   abeam {res['abeam'][b]:+.1f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("measured", "model"))
    a = ap.parse_args()
    measured() if a.what == "measured" else model()


if __name__ == "__main__":
    main()
