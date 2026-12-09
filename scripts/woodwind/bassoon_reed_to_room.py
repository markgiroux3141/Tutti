"""Our bassoon's reed-to-room transfer against Grothe & Amengual Garí 2019's measured one.

Grothe & Amengual Garí 2019 (Acta Acustica 105(6), Fig. 3; data/datasheets/grothe_2019_fig3.csv)
drove a bassoon's air column with a valve's flow pulses and measured, for Bb1 (all closed) and F3
(finger holes open), h_s,r: the room pressure over the mouthpiece pressure, its parts h_s^-1 (the
excitation over the mouthpiece pressure, ~ the input admittance) and h_r (the room pressure over
the excitation), anechoic, 40 Hz-1.4 kHz. Here the same on ours: ``bassoon_reed.simulate`` with a
Gaussian flow pulse in place of the reed (``drive_flow_m3s``), the radiated sound (Pa at 1 m,
abeam the bore's middle) over the pressure at the first node.

The paper's receiver distance and direction aren't stated, so the levels are compared as shapes:
the third-octave band powers, ours minus theirs, less its median. The passive-path variants:
'base' (main), 'chim' (the closed holes' chimneys), 'wall' (GROTHE_WALL), 'chim_wall'.

    uv run python scripts/woodwind/bassoon_reed_to_room.py run [--variants base chim ...]
    uv run python scripts/woodwind/bassoon_reed_to_room.py show
    uv run python scripts/woodwind/bassoon_reed_to_room.py run --notes D3 C2 G3   # ours only
    uv run python scripts/woodwind/bassoon_reed_to_room.py apply --notes Bb1 F3 D3 C2 G3

Writes reports/woodwind/bassoon/reed_to_room/{variant}_{note}.npz and a summary (git-ignored
plots). ``apply``: the transfers on the deep reed's ff mouthpiece harmonics
(``bassoon_fizz_split.py``'s ``*_harm.npz``) against the players' ff, to 5 kHz.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import digitize_grothe_2019 as g19  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM, Controls  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/reed_to_room"
NOTES = {"Bb1": "A#1", "F3": "F3"}  # the paper's names -> ours
VARIANTS = {
    "base": {"chimneys": False, "wall": None},
    "chim": {"chimneys": True, "wall": None},
    "wall": {"chimneys": False, "wall": "grothe"},
    "chim_wall": {"chimneys": True, "wall": "grothe"},
}
DUR_S = 1.2  # Bb1's slowest mode (Q ~ 30 at 58 Hz) is down > 80 dB by then
# The pulse: a Gaussian volume flow, 1e-6 m^3/s peak (a few hundred Pa at the reed's end: the holes'
# loss stays linear), sigma 20 us (flat within 1 dB to ~5 kHz). provisional: chosen, not measured.
PULSE_PEAK_M3S = 1e-6
PULSE_SIGMA_S = 20e-6
PULSE_T0_S = 0.001
F_LO_HZ, F_HI_HZ = 50.0, 1400.0  # the figure's range, less its first 10 Hz


def note_map(names: list[str] | None) -> dict[str, str]:
    """--notes: the file's name -> ours. The paper's notes keep their names (Bb1 -> A#1); any other
    note of ours (D3, C2, G3: no measurement, compared with each other and the players) its own."""
    if not names:
        return dict(NOTES)
    back = {v: k for k, v in NOTES.items()}
    out = {}
    for n in names:
        key = n if n in NOTES else back.get(n, n)
        out[key] = NOTES.get(key, n)
    return out


def run_one(args: tuple[str, str, str]) -> tuple[str, str, dict]:
    note, ours, variant = args
    v = VARIANTS[variant]
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    # the played fingering, half-holes as played (bassoon_b3.play's; on Bb1 and F3 the same as
    # every open hole full, the 2026-12-07 files)
    for h, share in bn.hole_fractions(ours).items():
        area[0, h] = share * math.pi * body.holes[h].b_m ** 2
    n = int(DUR_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    ctl = Controls(np.zeros(n), np.zeros(n), hole_area_m2=area)
    # the played mf reed: its volume sits at the driven node (h_s,r doesn't see it, h_s does)
    lip = b3.lip_force_n(b3.midi(ours), "mf", "paired")
    reed = br.with_grothe_veq(br.embouchure(lip), body.reed_channel_m3())
    drive = PULSE_PEAK_M3S * np.exp(-0.5 * ((t - PULSE_T0_S) / PULSE_SIGMA_S) ** 2)
    out = br.simulate(
        bore,
        ctl,
        reed,
        chimneys=v["chimneys"],
        wall=br.GROTHE_WALL if v["wall"] == "grothe" else None,
        drive_flow_m3s=drive,
    )
    nf = 1 << int(math.ceil(math.log2(n)))
    f = np.fft.rfftfreq(nf, 1 / FS_SIM)
    q = np.fft.rfft(drive, nf)
    p0 = np.fft.rfft(out["mouthpiece"], nf)
    rad = np.fft.rfft(out["radiated"], nf)
    keep = (f >= 20) & (f <= 5000)
    tail = float(np.max(np.abs(out["mouthpiece"][-n // 20 :])) / np.max(np.abs(out["mouthpiece"])))
    return (
        note,
        variant,
        {
            "f": f[keep],
            "hsr": rad[keep] / p0[keep],  # Pa (1 m) / Pa
            "hs": p0[keep] / q[keep],  # the input impedance, Pa s / m^3
            "hr": rad[keep] / q[keep],  # the transfer impedance to 1 m
            "tail_rel": tail,
        },
    )


def run(variants: list[str], jobs: int, notes: dict[str, str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = [(n, o, v) for v in variants for n, o in notes.items()]
    with ProcessPoolExecutor(jobs) as ex:
        for note, variant, r in ex.map(run_one, tasks):
            np.savez(OUT / f"{variant}_{note}.npz", **r)
            print(f"{variant:9} {note}: tail {20 * math.log10(r['tail_rel']):.0f} dB", flush=True)


def third_octaves() -> np.ndarray:
    k = np.arange(-30, 30)
    fc = 1000 * 2 ** (k / 3)
    return fc[(fc / 2 ** (1 / 6) >= F_LO_HZ) & (fc * 2 ** (1 / 6) <= F_HI_HZ)]


def band_db(f: np.ndarray, db: np.ndarray, fc: np.ndarray) -> np.ndarray:
    """Band powers (dB) of a level curve: resampled on a fine log grid, power-averaged per band."""
    grid = np.geomspace(F_LO_HZ, F_HI_HZ, 4000)
    lev = np.interp(grid, f, db)
    out = []
    for c in fc:
        m = (grid >= c / 2 ** (1 / 6)) & (grid < c * 2 ** (1 / 6))
        out.append(10 * math.log10(np.mean(10 ** (lev[m] / 10))))
    return np.array(out)


def resonances(f: np.ndarray, db_adm: np.ndarray, n: int = 8) -> list[float]:
    """The first n minima of the admittance's level (the impedance's peaks), 40 Hz up."""
    m = f >= 40
    f, y = f[m], db_adm[m]
    idx = [i for i in range(1, len(y) - 1) if y[i] < y[i - 1] and y[i] <= y[i + 1]]
    deep = [i for i in idx if y[i] < np.max(y[max(0, i - 40) : i + 40]) - 6]
    return [float(f[i]) for i in deep[:n]]


def show(variants: list[str]) -> dict:
    """Against the measured h_s,r: the paper's notes only (Bb1, F3)."""
    meas = g19.load()
    fc = third_octaves()
    summary: dict = {"bands_hz": fc.round(0).tolist()}
    print("third-octave bands (Hz):", " ".join(f"{c:5.0f}" for c in fc))
    for note in NOTES:
        mf, mdb = meas[(note, "hsr", "anechoic")]
        mb = band_db(mf, mdb, fc)
        af, adb = meas[(note, "hs_inv", "both")]
        print(f"\n{note}  measured h_s,r anechoic (dB):", " ".join(f"{x:5.0f}" for x in mb))
        print(f"{note}  measured resonances (Hz): {[round(x) for x in resonances(af, adb)]}")
        summary[note] = {"measured": mb.round(1).tolist()}
        for v in variants:
            path = OUT / f"{v}_{note}.npz"
            if not path.exists():
                continue
            d = np.load(path)
            f = d["f"]
            ours = band_db(f, 20 * np.log10(np.abs(d["hsr"])), fc)
            diff = ours - mb
            off = float(np.median(diff))
            shape = diff - off
            print(
                f"{note}  {v:9} ours - measured, less {off:+.0f} dB:",
                " ".join(f"{x:+5.0f}" for x in shape),
            )
            if v == variants[0]:
                adm = -20 * np.log10(np.abs(d["hs"]))
                print(
                    f"{note}  {v:9} our resonances (Hz): {[round(x) for x in resonances(f, adm)]}"
                )
            summary[note][v] = {"offset_db": round(off, 1), "shape_db": shape.round(1).tolist()}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8", newline="\n")
    return summary


def plot(variants: list[str]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    meas = g19.load()
    fig, axs = plt.subplots(3, 2, figsize=(12, 9), sharex=True)
    for j, note in enumerate(NOTES):
        for i, (q, key) in enumerate((("hsr", "hsr"), ("hr", "hr"), ("hs_inv", "hs"))):
            ax = axs[i, j]
            room = "both" if q == "hs_inv" else "anechoic"
            mf, mdb = meas[(note, q, room)]
            ax.semilogx(mf, mdb, "r", lw=0.8, label="Grothe 2019 (anechoic)")
            for v, col in zip(variants, ("k", "tab:blue", "tab:green", "tab:purple"), strict=False):
                path = OUT / f"{v}_{note}.npz"
                if not path.exists():
                    continue
                d = np.load(path)
                f = d["f"]
                y = 20 * np.log10(np.abs(d[key]))
                y = -y if key == "hs" else y
                m = (f >= 40) & (f <= 1400)
                # the paper's scaling is unknown: ours shifted to its median in 0.1-1.4 kHz
                sel = (f >= 100) & (f <= 1400)
                off = np.median(np.interp(f[sel], mf, mdb)) - np.median(y[sel])
                ax.semilogx(f[m], y[m] + off, col, lw=0.6, label=f"ours {v} ({off:+.0f} dB)")
            ax.set_title(f"{note} {q}", fontsize=9)
            ax.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(OUT / "reed_to_room.png", dpi=110)
    print(OUT.relative_to(ROOT) / "reed_to_room.png")


SPLIT_NOTES = ("A#1", "C2", "E2", "F3")
SPLIT_BANDS = ((500, 1000), (1000, 1400), (1400, 2000), (2000, 4000))
REF_BAND = (50, 500)


def f0_of(x: np.ndarray, fs: float, nominal: float) -> float:
    """The f0 within +-60 c of nominal that maximises the first ten harmonics' summed magnitude."""
    x = x - x.mean()
    nfft = 1 << int(math.ceil(math.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft))
    df = fs / nfft
    best, arg = -1.0, nominal
    for c in np.arange(-60, 60.5, 1.0):
        f = nominal * 2 ** (c / 1200)
        s = sum(sp[int(round(k * f / df))] for k in range(1, 11))
        if s > best:
            best, arg = s, f
    return float(arg)


def band_tilt(x: np.ndarray, fs: float, f0: float) -> list[float]:
    """The harmonics' power per SPLIT_BANDS, dB re their power in REF_BAND (the harmonics below
    500 Hz: the formant's region and under)."""
    x = x - x.mean()
    nfft = 1 << int(math.ceil(math.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft)) ** 2
    f = np.fft.rfftfreq(nfft, 1 / fs)
    fk = f0 * np.arange(1, int(4000 / f0) + 1)
    pk = np.array([sp[np.abs(f - h) < 0.3 * f0].max() for h in fk])

    def bp(lo, hi):
        return float(np.sum(pk[(fk >= lo) & (fk < hi)]))

    ref = bp(*REF_BAND)
    return [10 * math.log10(bp(lo, hi) / ref + 1e-30) for lo, hi in SPLIT_BANDS]


def _split_one(args: tuple[str, str]) -> dict:
    note, dyn = args
    r = b3.play(note, dyn, full=True)
    a = b3.analyse(r)
    t0 = int(b3.BODY_S * FS_SIM)
    mp = np.asarray(r["mouthpiece_full"][t0:], float)
    rad = np.asarray(r["radiated"][int(b3.BODY_S * FS_SIM / 2) :], float)
    f0 = f0_of(mp, FS_SIM, b3.hz(b3.midi(note)))
    out = {
        "note": note,
        "dyn": dyn,
        "regime": a.get("regime"),
        "f0": f0,
        "ours_rad": band_tilt(rad, FS_SIM / 2, f0),
        "ours_mp": band_tilt(mp, FS_SIM, f0),
    }
    ts = b3.tinysol(note, dyn)
    if ts is not None:
        x, fs = ts
        x = b3._sustain(x, fs, b3.BODY_S)
        out["tinysol"] = band_tilt(x, fs, f0_of(x, fs, b3.hz(b3.midi(note))))
    return out


def split(jobs: int) -> None:
    """Ours and TinySOL's radiated tilt (harmonic power per band re 50-500 Hz), with our mouthpiece
    pressure's: where our radiated exceeds TinySOL's at 0.5-1.4 kHz, our pipe being right there
    (show), the source is too bright."""
    tasks = [(n, d) for n in SPLIT_NOTES for d in ("pp", "mf", "ff")]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_split_one, tasks))
    (OUT / "split.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k" for lo, hi in SPLIT_BANDS)
    print(f"band power re 50-500 Hz (dB): {hdr}")
    print(
        "note dyn regime  | ours radiated           | TinySOL                 "
        "| ours - TinySOL          | ours mouthpiece"
    )
    for r in rows:
        ts = r.get("tinysol")
        fmt = lambda v: " ".join(f"{x:+6.1f}" for x in v)  # noqa: E731
        d = fmt(np.subtract(r["ours_rad"], ts)) if ts else " " * 27
        print(
            f"{r['note']:4} {r['dyn']:3} {str(r['regime'])[:6]:6} | {fmt(r['ours_rad'])} | "
            f"{fmt(ts) if ts else ' ' * 27} | {d} | {fmt(r['ours_mp'])}"
        )


G517 = ROOT / "data/datasheets/grothe_2014_fig5_17_spectra.csv"
G517_FLOOR_DB = -24.0  # the figure's range: a missing dot is under it


def harmonics10(x: np.ndarray, fs: float, f0: float) -> np.ndarray:
    """Harmonics 1-10, dB re the strongest of them (Fig. 5.17's measure)."""
    x = x - x.mean()
    nfft = 1 << int(math.ceil(math.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    lv = np.array([sp[np.abs(f - k * f0) < 0.3 * f0].max() for k in range(1, 11)])
    return 20 * np.log10(lv / lv.max())


def _g517_one(args: tuple[str, str]) -> dict:
    note, dyn = args
    r = b3.play(note, dyn, full=True)
    t0 = int(b3.BODY_S * FS_SIM)
    probe = np.asarray(r["probe_full"][t0:], float)
    rad = np.asarray(r["radiated"][t0 // 2 :], float)
    f0 = f0_of(probe, FS_SIM, b3.hz(b3.midi(note)))
    return {
        "note": note,
        "dyn": dyn,
        "f0": f0,
        "cents": 1200 * math.log2(f0 / b3.hz(b3.midi(note))),
        "reed": harmonics10(probe, FS_SIM, f0).tolist(),
        "sound": harmonics10(rad, FS_SIM / 2, f0).tolist(),
    }


def g517(jobs: int) -> None:
    """Our reed pressure (35 mm in) and radiated harmonics 1-10 against Grothe 2014 Fig. 5.17's (his
    reed pressure 30 mm in, sound at 1.5 m, moderate dynamic), Bb1-F3. Per note: ours minus his,
    dB, averaged over the harmonics below 500 Hz / at 0.5-1 kHz / above 1 kHz, where his dot is
    present; 'cens' counts his missing dots (< -24 dB) where ours is over -24 (an excess at least
    that large)."""
    meas: dict = {}
    with G517.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            meas.setdefault((r["panel"], int(r["midi"])), {})[int(r["harmonic"])] = float(r["db"])
    notes = [b3.NAMES[m % 12] + str(m // 12 - 1) for m in range(34, 54)]
    tasks = [(n, d) for n in notes for d in ("pp", "mf", "ff")]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_g517_one, tasks))
    (OUT / "g517.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    bands = ((0, 500), (500, 1000), (1000, 2000))
    summ: dict = {}
    print(
        "ours - Grothe Fig. 5.17 (dB, re each one's strongest of harmonics 1-10); cens: his < -24"
    )
    print("note dyn  cents | reed <0.5k 0.5-1k  >1k  cens | sound <0.5k 0.5-1k  >1k  cens")
    for r in rows:
        m = b3.midi(r["note"])
        line = f"{r['note']:4} {r['dyn']:3} {r['cents']:+5.0f} |"
        for panel in ("reed", "sound"):
            ref = meas.get((panel, m), {})
            ours = np.array(r[panel])
            fk = r["f0"] * np.arange(1, 11)
            for lo, hi in bands:
                ks = [k for k in range(1, 11) if lo <= fk[k - 1] < hi and k in ref]
                v = float(np.mean([ours[k - 1] - ref[k] for k in ks])) if ks else float("nan")
                summ.setdefault((panel, r["dyn"], lo), []).append(v)
                line += f" {v:+5.1f}"
            cens = [
                ours[k - 1] - G517_FLOOR_DB
                for k in range(1, 11)
                if k not in ref and ours[k - 1] > G517_FLOOR_DB
            ]
            line += f" {len(cens):2d}/{10 - len(ref):<2d}|"
        print(line)
    print("\nmedians over the notes (dB): reed <0.5k 0.5-1k >1k | sound <0.5k 0.5-1k >1k")
    for dyn in ("pp", "mf", "ff"):
        vals = [np.nanmedian(summ[(p, dyn, lo)]) for p in ("reed", "sound") for lo, _ in bands]
        print(f"  {dyn}: " + " ".join(f"{v:+5.1f}" for v in vals))


DAGA_BANDS = ((500, 1000), (1000, 1400), (1400, 2000), (2000, 4000), (4000, 6000), (6000, 10000))
IOWA_BN = ROOT / "real instrument samples/Iowa MIS bassoon"
PHIL_BN = ROOT / "real instrument samples/Philharmonia bassoon/bassoon"


def harmonic_bands(fk: np.ndarray, pk: np.ndarray) -> list[float]:
    """Harmonic power per DAGA_BANDS, dB re REF_BAND's."""

    def bp(lo, hi):
        return float(np.sum(pk[(fk >= lo) & (fk < hi)]))

    ref = bp(*REF_BAND)
    return [10 * math.log10(bp(lo, hi) / ref + 1e-30) for lo, hi in DAGA_BANDS]


def harmonic_powers(x: np.ndarray, fs: float, f0: float, top_hz: float = 10000) -> tuple:
    x = x - x.mean()
    nfft = 1 << int(math.ceil(math.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft)) ** 2
    f = np.fft.rfftfreq(nfft, 1 / fs)
    fk = f0 * np.arange(1, int(top_hz / f0) + 1)
    return fk, np.array([sp[np.abs(f - h) < 0.3 * f0].max() for h in fk])


def first_note(x: np.ndarray, fs: float) -> np.ndarray:
    """The first note of a recording (Iowa's files hold several): its loud part, 0.1 s in from each
    end (within 6 dB of its median), as bassoon_b3.tinysol."""
    hop = int(0.01 * fs)
    lv = np.array(
        [10 * np.log10(np.mean(x[k : k + hop] ** 2) + 1e-20) for k in range(0, x.size - hop, hop)]
    )
    on = lv > lv.max() - 30
    start = int(np.argmax(on))
    end = start + int(np.argmax(~on[start:])) if not on[start:].all() else lv.size
    seg = lv[start:end]
    med = np.median(seg)
    idx = np.flatnonzero(seg > med - 6) + start
    a, b = idx[0] + 10, idx[-1] - 10
    return x[a * hop : b * hop]


def _daga_ours(dyn: str) -> dict:
    r = b3.play("A#1", dyn, full=True)
    a = b3.analyse(r)
    rad = np.asarray(r["radiated"][int(b3.BODY_S * FS_SIM / 2) :], float)
    mp = np.asarray(r["mouthpiece_full"][int(b3.BODY_S * FS_SIM) :], float)
    f0 = f0_of(mp, FS_SIM, b3.hz(b3.midi("A#1")))
    rms = float(np.sqrt(np.mean(rad**2)))
    return {
        "dyn": dyn,
        "regime": a.get("regime"),
        "rms": rms,
        "bands": harmonic_bands(*harmonic_powers(rad, FS_SIM / 2, f0)),
    }


def daga(jobs: int) -> None:
    """DAGA 2021 Fig. 3 (a bassoonist's Bb1 in a room, Grothe's bassoon) against our Bb1 and the
    recorded players' Bb1 (TinySOL, Iowa, Philharmonia): harmonic power per band re 50-500 Hz.
    Also the room's own tilt to 1.4 kHz: Grothe 2019's Bb1 h_s,r in the room minus anechoic."""
    import digitize_grothe_2021 as g21
    import soundfile as sf

    k, f, db = g21.load()
    rows: dict = {"DAGA 2021 player (room)": harmonic_bands(f, 10 ** (db / 10))}
    with ProcessPoolExecutor(min(jobs, 3)) as ex:
        ours = list(ex.map(_daga_ours, ("pp", "mf", "ff")))
    for o in ours:
        rows[f"ours {o['dyn']} ({o['regime']}, rms {o['rms']:.2g} Pa)"] = o["bands"]
    nom = b3.hz(b3.midi("A#1"))
    for dyn in ("pp", "mf", "ff"):
        ts = b3.tinysol("A#1", dyn)
        if ts is not None:
            x, fs = ts
            rows[f"TinySOL {dyn}"] = harmonic_bands(*harmonic_powers(x, fs, f0_of(x, fs, nom)))
        p = IOWA_BN / f"Bassoon.{dyn}.Bb1B1.aiff"
        if p.exists():
            x, fs = sf.read(p)
            x = first_note(x if x.ndim == 1 else x.mean(axis=1), fs)
            rows[f"Iowa {dyn}"] = harmonic_bands(*harmonic_powers(x, fs, f0_of(x, fs, nom)))
    for dyn in ("piano", "mezzo-piano", "forte", "fortissimo"):
        for length in ("15", "1", "05"):
            p = PHIL_BN / f"bassoon_As1_{length}_{dyn}_normal.mp3"
            if p.exists():
                x, fs = sf.read(p)
                x = first_note(x if x.ndim == 1 else x.mean(axis=1), fs)
                rows[f"Philharmonia {dyn} ({length})"] = harmonic_bands(
                    *harmonic_powers(x, fs, f0_of(x, fs, nom))
                )
                break
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in DAGA_BANDS)
    print(f"Bb1: harmonic power per band re 50-500 Hz (dB)\n{'':42} {hdr}")
    for name, v in rows.items():
        print(f"{name:42} " + " ".join(f"{x:+7.1f}" for x in v))
    # the room's tilt: Grothe 2019 Bb1 h_s,r, room minus anechoic, at the harmonics k x 58.74 Hz
    meas = g19.load()
    fh = 58.74 * np.arange(1, int(1400 / 58.74) + 1)
    lv = {room: np.interp(fh, *meas[("Bb1", "hsr", room)]) for room in ("anechoic", "room")}
    tilt = {}
    for room, v in lv.items():
        p = 10 ** (v / 10)
        ref = p[(fh >= 50) & (fh < 500)].sum()
        tilt[room] = [
            10 * math.log10(p[(fh >= lo) & (fh < hi)].sum() / ref)
            for lo, hi in ((500, 1000), (1000, 1400))
        ]
    room_tilt = np.subtract(tilt["room"], tilt["anechoic"]).round(1).tolist()
    print(
        "Grothe 2019 Bb1 h_s,r, room minus anechoic, 0.5-1 / 1-1.4 kHz re 50-500 Hz: "
        f"{room_tilt} dB"
    )
    out = {"bands_hz": DAGA_BANDS, "rows": rows, "room_minus_anechoic_2019": room_tilt}
    (OUT / "daga.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


APPLY_BANDS = ((500, 1000), (1000, 1400), (1400, 2000), (2000, 4000), (4000, 5000))
HB = ROOT / "reports/woodwind/bassoon/hb"


def players_ff(notes: list[str]) -> dict:
    """The players' ff harmonics per APPLY_BANDS re REF_BAND (dB), per set (TinySOL, Iowa,
    Philharmonia), on the human target's sustains (bassoon_human.measures, widened to 5 kHz)."""
    import bassoon_human as bh

    inner = bh.measures

    def measures(x, fs, note):
        m = inner(x, fs, note)
        if m is not None:
            fk, pk = harmonic_powers(x, fs, f0_of(x, fs, b3.hz(b3.midi(note))), 5000.0)
            m["ext"] = bands_re(fk, pk)
        return m

    bh.measures = measures
    try:
        sets = {"TinySOL": bh.tinysol(), "Iowa": bh.iowa(), "Philharmonia": bh.philharmonia()}
    finally:
        bh.measures = inner
    return {n: {s: d[(n, "ff")]["ext"] for s, d in sets.items() if (n, "ff") in d} for n in notes}


def bands_re(fk: np.ndarray, pk: np.ndarray) -> list[float]:
    """Harmonic power per APPLY_BANDS, dB re REF_BAND's."""
    ref = float(np.sum(pk[(fk >= REF_BAND[0]) & (fk < REF_BAND[1])]))
    return [
        10 * math.log10(float(np.sum(pk[(fk >= lo) & (fk < hi)])) / ref + 1e-30)
        for lo, hi in APPLY_BANDS
    ]


def fizz_file(note: str) -> Path | None:
    """The fizz split's harmonics for this note, played as its ff reference (live_ff.json's kind:
    'ff', or 'ff_mf' where the ff lips don't start it), today's reed (tag 0)."""
    refs = json.loads((ROOT / "reports/woodwind/bassoon/practice/live_ff.json").read_text(
        encoding="utf-8"))  # fmt: skip
    kind = refs.get(f"{note} x10.75", {}).get("kind", "ff")
    for k in (kind, "ff", "ff_mf"):
        p = HB / f"fizz_{note}_{k}_0_harm.npz"
        if p.exists():
            return p
    return None


def apply(variants: list[str], notes: dict[str, str]) -> None:
    """Each variant's h_s,r applied to the deep reed's ff mouthpiece harmonics (the fizz split's),
    open loop (the variant's change to the input impedance, and so to the reed's answer, is not
    in it): the radiated bands re 50-500 Hz against the players' ff. 'radiated' is the played
    note's own (base path), the check that 'base' reproduces it."""
    ours = list(notes.values())
    play = players_ff(ours)
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in APPLY_BANDS)
    out: dict = {"bands_hz": APPLY_BANDS, "notes": {}}
    for key, note in notes.items():
        path = fizz_file(note)
        if path is None:
            print(f"{note}: no fizz split harmonics (run bassoon_fizz_split.py {note})")
            continue
        h = np.load(path)
        fk, mp, rad = h["fk"], h["mouthpiece"] ** 2, h["radiated"] ** 2
        rows = {"mouthpiece": bands_re(fk, mp), "radiated (played)": bands_re(fk, rad)}
        for v in variants:
            p = OUT / f"{v}_{key}.npz"
            if not p.exists():
                continue
            d = np.load(p)
            g = np.interp(fk, d["f"], np.abs(d["hsr"]) ** 2, right=np.nan)
            ok = np.isfinite(g)
            rows[f"est {v}"] = bands_re(fk[ok], mp[ok] * g[ok])
            rows[f"path {v}"] = list(np.subtract(rows[f"est {v}"], rows["mouthpiece"]))
        for s, b in play.get(note, {}).items():
            rows[f"{s} ff"] = b
        if note == "A#1":  # a bassoonist on Grothe's bassoon, a room, dynamic unstated (B-031)
            import digitize_grothe_2021 as g21

            _, fd, db = g21.load()
            rows["DAGA 2021 bassoonist"] = bands_re(np.asarray(fd), 10 ** (np.asarray(db) / 10))
        ref = [play[note][s] for s in ("TinySOL", "Iowa") if s in play.get(note, {})]
        mean = np.mean(ref, axis=0) if ref else None
        if mean is not None:
            for v in variants:
                if f"est {v}" in rows:
                    rows[f"est {v} - players"] = list(np.subtract(rows[f"est {v}"], mean))
            rows["played - players"] = list(np.subtract(rows["radiated (played)"], mean))
        if "DAGA 2021 bassoonist" in rows:
            for v in variants:
                if f"est {v}" in rows:
                    rows[f"est {v} - DAGA"] = list(
                        np.subtract(rows[f"est {v}"], rows["DAGA 2021 bassoonist"])
                    )
        print(f"\n{note} ({path.name}): harmonic power per band re 50-500 Hz (dB)\n{'':26} {hdr}")
        for k, b in rows.items():
            print(f"{k:26} " + " ".join(f"{x:+7.1f}" for x in b))
        out["notes"][note] = {k: [round(float(x), 2) for x in b] for k, b in rows.items()}
        out["notes"][note]["file"] = path.name
    name = "apply.json" if set(notes) == set(NOTES) else f"apply_{'_'.join(ours)}.json"
    (OUT / name).write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {(OUT / name).relative_to(ROOT)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("run", "show", "split", "g517", "daga", "apply"))
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument(
        "--notes",
        nargs="+",
        default=None,
        help="run / apply: notes beyond the paper's Bb1 and F3 (the default), e.g. D3 C2 G3",
    )
    a = ap.parse_args()
    notes = note_map(a.notes)
    if a.cmd == "apply":
        apply(a.variants, notes)
        return
    if a.cmd == "g517":
        g517(a.jobs)
        return
    if a.cmd == "daga":
        daga(a.jobs)
        return
    if a.cmd == "split":
        split(a.jobs)
        return
    if a.cmd == "run":
        run(a.variants, a.jobs, notes)
    show(a.variants)
    plot(a.variants)


if __name__ == "__main__":
    main()
