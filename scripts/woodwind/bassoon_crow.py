"""The reed alone ("the crow"): a player's cane reed against ours (decision 13 (b), 2026-12-07).

The player: "Beginning Bassoon Basics: Embouchure" (Bassoon Master, YouTube WCgUjBlSzFU), the
audio the user saved with stills and the transcript in cache/woodwind/sources/bassoon/reed only
explanations and recordings/video 1/. A cane reed (thread-wrapped), moistened, taken in "almost all
the way up to the wires", lips over the teeth ("oh"). The transcript names three sounds:
- 1:11 "way too high-pitched ... a single tone, no crow ... embouchure way too tight";
- 1:18-1:30 "a whine whistle, very little sound at all ... no support from the jaw or the air";
- 1:54 "dropped the pitch of the crow quite a bit ... a lot more sound ... a good sound to aim for";
  2:18-2:38 "that buzzy sound right in the middle ... your good solid crow".
The segments below were picked from the spectrogram between the speech. A phone/camera microphone in
a room, MP3 128 kb/s: pitch is robust, the spectrum's balance a rough bar.

Ours: Grothe's reed channel alone (``bassoon.REED_STATIONS_MM``, the tip to the 5.3 mm outlet; no
bocal),
radiating from the outlet, ``bassoon_reed.simulate`` with Grothe's reed under his lip
(``embouchure``), with and without the lump that makes its volume Grothe's 1.9 cm^3, held breaths.

    uv run python scripts/woodwind/bassoon_crow.py video
    uv run python scripts/woodwind/bassoon_crow.py ours [--jobs 12]

Writes reports/woodwind/bassoon/crow/{video,ours}.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM, Bore, Controls  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/crow"
VIDEO = (
    ROOT
    / "cache/woodwind/sources/bassoon/reed only explanations and recordings/video 1"
    / "beginning-bassoon-basics-embouchure-128-ytshorts.savetube.me.mp3"
)
SEGS = {  # (start, end) s, the sound the transcript names
    "tight 1:09": (69.0, 71.5, "tight"),
    "tight 1:22": (81.5, 84.0, "tight"),
    "whine 1:26": (85.5, 88.5, "whine"),
    "whine 1:34": (93.5, 96.5, "whine"),
    "crow 1:49": (109.0, 114.5, "crow"),
    "crow 2:03": (123.0, 126.5, "crow"),
    "crow 2:27": (146.5, 150.5, "crow"),
    "crow 2:44": (164.0, 168.0, "crow"),
    "crow 2:51": (170.5, 174.5, "crow"),
}
LIPS_N = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)  # Grothe's fit spans ~1-6 N
BREATH_PA = (1500.0, 2500.0, 4000.0, 6000.0, 8000.0)  # Grothe 2015: 1.1-12 kPa in play
DUR_S = 0.6
READ_S = 0.3  # the last READ_S analysed


def measure(x: np.ndarray, fs: float) -> dict:
    """The period (autocorrelation, 80 Hz-3 kHz), the strongest peak, the centroid and the shares
    above 1 / 2 kHz (dB re 100 Hz-8 kHz), from a Welch spectrum."""
    x = x - x.mean()
    f, pw = signal.welch(x, fs, nperseg=min(16384, x.size // 2), noverlap=None)
    band = (f >= 100) & (f < 8000)
    p = pw[band]
    fb = f[band]
    tot = p.sum()
    ac = np.correlate(x[: int(0.2 * fs)], x[: int(0.2 * fs)], "full")[int(0.2 * fs) - 1 :]
    lo, hi = int(fs / 3000), int(fs / 80)
    lag = lo + int(np.argmax(ac[lo:hi]))
    rms = float(np.sqrt(np.mean(x**2)))
    return {
        "period_hz": round(fs / lag, 1),
        "peak_hz": round(float(fb[np.argmax(p)]), 1),
        "centroid_hz": round(float((fb * p).sum() / tot), 0),
        "above_1k_db": round(10 * math.log10(p[fb >= 1000].sum() / tot), 1),
        "above_2k_db": round(10 * math.log10(p[fb >= 2000].sum() / tot), 1),
        "rms": rms,
    }


def video() -> dict:
    import soundfile as sf

    x, fs = sf.read(VIDEO)
    x = x.mean(axis=1) if x.ndim > 1 else x
    res = {}
    for name, (a, b, kind) in SEGS.items():
        m = measure(x[int(a * fs) : int(b * fs)], fs)
        m["kind"] = kind
        res[name] = m
        print(f"{name:11} {json.dumps(m)}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "video.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def reed_alone() -> Bore:
    st = bn.REED_STATIONS_MM
    xs = np.linspace(0.0, st[-1][0], 23)
    return Bore(
        length_m=st[-1][0] * 1e-3,
        profile_x_m=tuple(xs * 1e-3),
        profile_r_m=tuple(bn._reed_radius(x) for x in xs),
        hole_x_m=(),
        hole_b_m=(),
        hole_t_m=(),
    )


def one(args: tuple) -> dict:
    """(lip N, breath Pa, lump, optional reed kw: 'f_hz' / 'q' for the lipped reed's resonance)."""
    lip, pm, lump, *rest = args
    kw = rest[0] if rest else {}
    bore = reed_alone()
    n = int(DUR_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    mouth = pm * np.clip(t / 0.03, 0, 1)
    ctl = Controls(mouth, np.zeros(n), hole_area_m2=np.zeros((1, 0)))
    reed = br.embouchure(lip, **kw)
    if lump:
        channel = float(
            np.trapezoid(math.pi * bore.radius(np.linspace(0, bore.length_m, 400)) ** 2,
                         np.linspace(0, bore.length_m, 400))
        )  # fmt: skip
        reed = br.with_grothe_veq(reed, channel)
    out = br.simulate(bore, ctl, reed)
    k = int(READ_S * FS_SIM)
    rad = out["radiated"][-k:]
    s = out["reed"][-k:] / reed.s0_m2
    row = {"lip_n": lip, "pm_pa": pm, "lump": lump, "fr_hz": reed.f_hz, "q": reed.q}
    swing = float(s.max() - s.min())
    row["swing_s0"] = round(swing, 3)
    row["closed"] = round(float(np.mean(s < 0.01)), 3)
    if swing > 0.02:
        row.update(measure(rad, FS_SIM))
    return row


def ours(jobs: int) -> list[dict]:
    tasks = [(lip, pm, lump) for lump in (True, False) for lip in LIPS_N for pm in BREATH_PA]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(one, tasks))
    for r in rows:
        tag = "lump" if r["lump"] else "bare"
        if "period_hz" in r:
            print(
                f"{tag} lip {r['lip_n']:.0f} N pm {r['pm_pa'] / 1e3:3.1f} kPa "
                f"(fr {r['fr_hz']:.0f}, "
                f"Q {r['q']:.1f}): period {r['period_hz']:6.1f} Hz peak {r['peak_hz']:6.0f} "
                f"centroid {r['centroid_hz']:5.0f} >1k {r['above_1k_db']:+5.1f} "
                f">2k {r['above_2k_db']:+5.1f} closed {r['closed']:.2f} swing {r['swing_s0']:.2f}"
            )
        else:
            print(f"{tag} lip {r['lip_n']:.0f} N pm {r['pm_pa'] / 1e3:3.1f} kPa: silent")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ours.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    return rows


SWEEP_FR_HZ = (1800.0, 1400.0, 1100.0, 900.0, 700.0)  # a heavier lip lowers it (Gazengel 2007)
SWEEP_Q = (5.5, 1.5)  # Grothe's artificial lip / Gazengel's human lip + plate


def sweep(jobs: int) -> list[dict]:
    """The lipped reed's resonance lowered and damped (with the lump), at 2 / 4 N and 2.5-6 kPa."""
    tasks = [
        (lip, pm, True, {"f_hz": fr, "q": q})
        for fr in SWEEP_FR_HZ
        for q in SWEEP_Q
        for lip in (2.0, 4.0)
        for pm in (2500.0, 4000.0, 6000.0)
    ]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(one, tasks))
    for r in rows:
        head = (
            f"fr {r['fr_hz']:5.0f} Q {r['q']:3.1f} lip {r['lip_n']:.0f} pm {r['pm_pa'] / 1e3:.1f}"
        )
        if "period_hz" in r:
            print(
                f"{head}: period {r['period_hz']:6.1f} peak {r['peak_hz']:6.0f} "
                f"centroid {r['centroid_hz']:5.0f} >1k {r['above_1k_db']:+5.1f} "
                f">2k {r['above_2k_db']:+5.1f} closed {r['closed']:.2f}"
            )
        else:
            print(f"{head}: silent")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sweep.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    return rows


# Listening: ours (lip N, breath Pa, lump, reed kw) beside the player's clips, each -20 LUFS, dry.
LISTEN_OURS = {
    "ours_a_tight_grothe_4N_4kPa": (4.0, 4000.0, True, {}),
    "ours_b_crowlike_grothe_3N_2.5kPa": (3.0, 2500.0, True, {}),
    "ours_c_crowlike_fr1400_2N_2.5kPa": (2.0, 2500.0, True, {"f_hz": 1400.0, "q": 5.5}),
    "ours_d_crowlike_fr1100_2N_2.5kPa": (2.0, 2500.0, True, {"f_hz": 1100.0, "q": 5.5}),
    "ours_e_loose_grothe_1N_4kPa": (1.0, 4000.0, True, {}),
    "ours_f_whinelike_fr1100_q1.5_2N_2.5kPa": (2.0, 2500.0, True, {"f_hz": 1100.0, "q": 1.5}),
    "ours_g_no_lump_grothe_3N_4kPa": (3.0, 4000.0, False, {}),
}
LISTEN_HER = {
    "her_a_tight_1m09": (69.0, 71.0),
    "her_b_whine_1m26": (85.8, 87.8),
    "her_c_crow_1m49": (110.0, 112.0),
    "her_d_crow_2m27": (147.0, 149.0),
}
LISTEN_S = 2.0
FADE_S = 0.02


def _finish(y: np.ndarray, fs: float) -> np.ndarray:
    from tutti.core.common import FS, loudness_gain

    if fs != FS:
        y = signal.resample_poly(y, FS, int(fs))
    y = y - y.mean()
    n = int(FADE_S * FS)
    ramp = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    y[:n] *= ramp
    y[-n:] *= ramp[::-1]
    return (y * loudness_gain(y)).astype(np.float32)


def _render(args: tuple) -> tuple[str, np.ndarray]:
    name, (lip, pm, lump, kw) = args
    bore = reed_alone()
    n = int((LISTEN_S + 0.1) * FS_SIM)
    t = np.arange(n) / FS_SIM
    ctl = Controls(pm * np.clip(t / 0.03, 0, 1), np.zeros(n), hole_area_m2=np.zeros((1, 0)))
    reed = br.embouchure(lip, **kw)
    if lump:
        xs = np.linspace(0, bore.length_m, 400)
        reed = br.with_grothe_veq(reed, float(np.trapezoid(math.pi * bore.radius(xs) ** 2, xs)))
    out = br.simulate(bore, ctl, reed)
    return name, out["radiated"][int(0.1 * FS_SIM) :]


def listen(jobs: int) -> None:
    import soundfile as sf

    from tutti.core.common import FS

    dst = OUT / "listen"
    dst.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(jobs) as ex:
        for name, y in ex.map(_render, LISTEN_OURS.items()):
            sf.write(dst / f"{name}.wav", _finish(y, FS_SIM), FS)
            print(name)
    x, fs = sf.read(VIDEO)
    x = x.mean(axis=1) if x.ndim > 1 else x
    for name, (a, b) in LISTEN_HER.items():
        sf.write(dst / f"{name}.wav", _finish(x[int(a * fs) : int(b * fs)].copy(), fs), FS)
        print(name)
    print(f"-> {dst} (-20 LUFS, dry)")


WAVER_FRAME_S = 0.04
WAVER_HOP_S = 0.01
WAVER_BANDS_HZ = {"slow": (0.0, 4.0), "tremor": (4.0, 15.0), "fast": (15.0, 50.0)}


def tracks(x: np.ndarray, fs: float) -> dict[str, np.ndarray]:
    """Frame by frame (WAVER_FRAME_S Hann, WAVER_HOP_S): the level (dB), the strongest peak's
    frequency held within +-4 semitones of the segment's own (cents re its median: an octave jump
    of the strongest partial is not a waver) and the centroid (cents re its median), 100-8000 Hz."""
    w = int(WAVER_FRAME_S * fs)
    h = int(WAVER_HOP_S * fs)
    win = np.hanning(w)
    nfft = 1 << int(math.ceil(math.log2(8 * w)))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    band = (f >= 100) & (f < 8000)
    frames = np.stack([x[k : k + w] * win for k in range(0, x.size - w, h)])
    mag = np.abs(np.fft.rfft(frames, nfft, axis=1)) ** 2
    lev = 10 * np.log10(mag[:, band].sum(axis=1) + 1e-30)
    cen = (mag[:, band] * f[band]).sum(axis=1) / (mag[:, band].sum(axis=1) + 1e-30)
    f_ref = f[band][np.argmax(mag[:, band].sum(axis=0))]
    near = (f > f_ref * 2 ** (-4 / 12)) & (f < f_ref * 2 ** (4 / 12))
    idx = np.flatnonzero(near)
    pk = []
    for row in mag:
        j = idx[int(np.argmax(row[idx]))]
        a, b, c = np.log(row[j - 1 : j + 2] + 1e-30)
        d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
        pk.append(f[j] + d * (f[1] - f[0]))
    pk = np.asarray(pk)
    return {
        "level_db": lev,
        "peak_c": 1200 * np.log2(pk / np.median(pk)),
        "centroid_c": 1200 * np.log2(cen / np.median(cen)),
    }


def waver_stats(x: np.ndarray, fs: float) -> dict:
    """Each track's std, whole and split into WAVER_BANDS_HZ (the track sampled at 1 / hop)."""
    out = {}
    ft = 1 / WAVER_HOP_S
    for k, v in tracks(x, fs).items():
        v = v - v.mean()
        out[f"{k}_std"] = round(float(np.std(v)), 2)
        for b, (lo, hi) in WAVER_BANDS_HZ.items():
            if lo == 0:
                sos = signal.butter(2, hi, "lowpass", fs=ft, output="sos")
            else:
                sos = signal.butter(2, (lo, min(hi, 0.45 * ft)), "bandpass", fs=ft, output="sos")
            out[f"{k}_{b}"] = round(float(np.std(signal.sosfiltfilt(sos, v))), 2)
    return out


def waver() -> dict:
    """How much the player's reed wavers (the SEGS) against our renders in listen/."""
    import soundfile as sf

    x, fs = sf.read(VIDEO)
    x = x.mean(axis=1) if x.ndim > 1 else x
    res = {}
    for name, (a, b, _) in SEGS.items():
        res[f"her {name}"] = waver_stats(x[int(a * fs) : int(b * fs)], fs)
    for p in sorted((OUT / "listen").glob("ours_*.wav")):
        y, fsy = sf.read(p)
        res[p.stem] = waver_stats(y[int(0.1 * fsy) : -int(0.1 * fsy)], fsy)
    keys = [f"{k}_{b}" for k in ("level_db", "peak_c", "centroid_c") for b in WAVER_BANDS_HZ]
    print(f"{'':42}" + " ".join(f"{k:>17}" for k in keys))
    for name, r in res.items():
        print(f"{name:42}" + " ".join(f"{r[k]:17.2f}" for k in keys))
    (OUT / "waver.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


# The human takes: the player's muscles never hold still. ``feedback.fluctuation`` (the oboe's
# listening player: an Ornstein-Uhlenbeck wander over WANDER_S plus a 6-10 Hz physiological tremor;
# provisional, model knowledge) on the breath, the lip force (bite) and how much lip is on the reed
# (cushion: the lipped reed's resonance x (1 - CUSHION_HZ c), its damping x (1 + CUSHION_DAMPING
# c)); plus the reeds' breath turbulence (double_reed.BREATH_NOISE, the clarinet's fit, below
# 2 kHz). Each scaled: (wander, tremor, turbulence) x their sizes, fitted to the player's waver
# (``waver``), a reed alone in a teaching video: a bar for this diagnostic, not a player's model.
HUMAN_S = 4.0
HUMAN_SCALES = ((1.0, 1.0, 1.0), (3.0, 3.0, 1.0), (10.0, 10.0, 1.0), (20.0, 20.0, 1.0))
HUMAN_TAKES = {  # the crow-like takes of LISTEN_OURS
    "b_grothe_3N_2.5kPa": (3.0, 2500.0, {}),
    "d_fr1100_2N_2.5kPa": (2.0, 2500.0, {"f_hz": 1100.0, "q": 5.5}),
}


def _tag(sc: tuple[float, float, float]) -> str:
    w, tr, tb = sc
    return f"x{w:g}" if w == tr and tb == 1.0 else f"w{w:g}_tr{tr:g}_turb{tb:g}"


def _human(args: tuple) -> tuple[str, tuple, int, np.ndarray]:
    from tutti.woodwind import double_reed as dr
    from tutti.woodwind import feedback as fb

    name, scale, seed = args
    sw, st, sturb = scale
    lip0, pm, kw = HUMAN_TAKES[name]
    bore = reed_alone()
    n = int((HUMAN_S + 0.1) * FS_SIM)
    t = np.arange(n) / FS_SIM
    f = {
        k: fb.fluctuation(n, seed, f"crow {k}", sw * fb.WANDER[k], st * fb.TREMOR[k])
        for k in fb.WANDER
    }
    from tutti.core.common import rng

    turb = signal.sosfilt(
        signal.butter(2, 2000 / (FS_SIM / 2), output="sos"),
        rng(seed, "crow turbulence").standard_normal(n),
    )
    turb /= max(float(np.std(turb)), 1e-30)
    wave = np.clip(1 + f["breath"], 0.2, None)
    mouth = pm * np.clip(t / 0.03, 0, 1) * wave * (1 + sturb * dr.BREATH_NOISE * turb)
    ctl = Controls(mouth, np.zeros(n), hole_area_m2=np.zeros((1, 0)))
    hop = fb.HOP
    ks = np.arange(0, n + hop, hop)
    lips = np.clip(lip0 * (1 + f["bite"][np.minimum(ks, n - 1)]), 1.0, 6.0)  # Grothe's fit
    grid = [br.embouchure(float(lf), **kw) for lf in lips]
    cush = f["cushion"][np.minimum(ks, n - 1)]
    track = {
        "s0_m2": np.array([r.s0_m2 for r in grid]),
        "p_m_pa": np.array([r.p_m_pa for r in grid]),
        "f_hz": np.array([r.f_hz for r in grid]) * np.clip(1 - fb.CUSHION_HZ * cush, 0.5, 1.5),
        "q": np.array([r.q for r in grid]) / np.clip(1 + fb.CUSHION_DAMPING * cush, 0.3, 3.0),
    }
    track = {k: np.interp(np.arange(n), ks, v) for k, v in track.items()}
    xs = np.linspace(0, bore.length_m, 400)
    reed = br.with_grothe_veq(
        br.embouchure(lip0, **kw), float(np.trapezoid(math.pi * bore.radius(xs) ** 2, xs))
    )
    out = br.simulate(bore, ctl, reed, reed_track=track)
    return name, scale, seed, out["radiated"][int(0.1 * FS_SIM) :]


def human(jobs: int, seed: int, scales: list[tuple[float, float, float]]) -> None:
    """Ours with the player's muscles moving, at ``scales``: waver against hers, and listen/."""
    import soundfile as sf

    from tutti.core.common import FS

    dst = OUT / "listen"
    dst.mkdir(parents=True, exist_ok=True)
    tasks = [(name, sc, seed) for name in HUMAN_TAKES for sc in scales]
    path = OUT / f"human_seed{seed}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    with ProcessPoolExecutor(jobs) as ex:
        for name, sc, _, y in ex.map(_human, tasks):
            stem = f"ours_human_{name}_{_tag(sc)}"
            sf.write(dst / f"{stem}.wav", _finish(y, FS_SIM), FS)
            r = waver_stats(y, FS_SIM)
            r.update({k: v for k, v in measure(y, FS_SIM).items() if k != "rms"})
            res[stem] = r
            print(f"{stem:42} {json.dumps(r)}")
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("video", "ours", "sweep", "listen", "waver", "human"))
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument(
        "--scales", nargs="*", help="wander,tremor,turbulence factors (default HUMAN_SCALES)"
    )
    a = ap.parse_args()
    scales = [tuple(float(v) for v in s.split(",")) for s in a.scales] if a.scales else HUMAN_SCALES
    run = {"video": video, "ours": lambda: ours(a.jobs), "sweep": lambda: sweep(a.jobs)}
    run["listen"] = lambda: listen(a.jobs)
    run["waver"] = waver
    run["human"] = lambda: human(a.jobs, a.seed, list(scales))
    run[a.what]()


if __name__ == "__main__":
    main()
