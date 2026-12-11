"""The violin section's texture: why four violins stacked sound nasal (diagnostics, no rendering).

The user (2026-12-10) on ``reports/strings/section/telemann201_adagio/telemann_4parts.wav``:
stacked violins give "a weird nasally unpleasant texture", the scratch doesn't smooth out and
resonances build up. This script reads only audio already on disk.

``reference``: the long-term spectrum's 0.8-1.7 kHz band over its 2-4 kHz band (the "hump": dB,
power means of 1/6-octave bands) for our takes and solo renders, against real violins: URMP's
violin stems (pieces, players recorded separately to a guide) and their two-violin dry sums, the
CNSM recordings of the three violins our bodies were measured on (Zenodo 10.5281/zenodo.18696785,
per excerpt), Iowa MIS (mf / ff scales) and the Philharmonia violinist (mf / f notes).

``remix``: the Telemann takes re-mixed (the same alignment as ``violin_ensemble.py mix``):
  - ``mono``: as the original (a check that the alignment is the same);
  - ``mono_match``, ``mono_cut``: **diagnostics, not fixes** -- the mix through the EQ that puts our
    takes' pooled spectrum on URMP's violins' (0.6-5 kHz), and that EQ's cuts only. They answer
    whether the hump is what the ear calls nasal;
  - ``seated``, ``seated_match``: stereo, the four players on an arc (provisional layout below)
    picked up by an ORTF pair (cardioids at +-55 deg, 17 cm: the standard), the plate per channel.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/section_texture.py reference
    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/section_texture.py remix
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from tutti.core import common
from tutti.strings.violin import cnsm
from tutti.strings.violin import philharmonia as ph
from tutti.strings.violin import reference as iowa

ROOT = Path(__file__).resolve().parents[2]
SECTION = ROOT / "reports" / "strings" / "section"
OUT = SECTION / "texture"
TELEMANN = SECTION / "telemann201_adagio"
URMP = ph.SAMPLES / "URMP_strings" / "Dataset"
SOLO = [
    ROOT / "reports/strings/violin/air/air_defaults.wav",
    ROOT / "reports/strings/violin/tchaikovsky/canzonetta.wav",
    ROOT / "reports/strings/violin/tchaikovsky/theme.wav",
]

EDGES = 125 * 2 ** (np.arange(0, 7 * 6 + 1) / 6)  # 1/6 octave, 125 Hz - 16 kHz
FC = np.sqrt(EDGES[:-1] * EDGES[1:])
NORM = (FC > 600) & (FC < 6000)  # curves are shown re their 0.6-6 kHz mean
HUMP_HZ = (800, 1700)
PRESENCE_HZ = (2000, 4000)
MATCH_HZ = (600, 5000)  # the diagnostic EQ acts here only
MATCH_CLAMP_DB = 10.0

# The seated mix (provisional: model knowledge): four players on an arc of 4 m radius, I-IV left
# to right at -40, -13, +13, +40 deg, an ORTF pair at its centre. Air absorption over 4 m is under
# 0.5 dB at 8 kHz (provisional: ISO 9613-1's order of magnitude), left out.
SEATS_DEG = {"I": -40.0, "II": -13.0, "III": 13.0, "IV": 40.0}
RADIUS_M = 4.0
ORTF_HALF_DEG, ORTF_SPACING_M, C_M_S = 55.0, 0.17, 343.0


def ltas(x: np.ndarray, fs: float) -> np.ndarray:
    """1/6-octave band power densities (linear), the file's energy normalized to 1."""
    x = x.mean(axis=1) if x.ndim > 1 else x
    f, p = signal.welch(x, fs, nperseg=8192)
    p = p / max(p.sum(), 1e-30)
    return np.array(
        [p[(f >= lo) & (f < hi)].mean() for lo, hi in zip(EDGES[:-1], EDGES[1:], strict=True)]
    )


def band_db(b: np.ndarray, lo: float, hi: float) -> float:
    m = (FC >= lo) & (FC < hi)
    return float(10 * np.log10(np.mean(b[m]) + 1e-30))


def hump(b: np.ndarray) -> float:
    return band_db(b, *HUMP_HZ) - band_db(b, *PRESENCE_HZ)


def curve(b: np.ndarray) -> np.ndarray:
    db = 10 * np.log10(b + 1e-30)
    return db - db[NORM].mean()


def read(p) -> tuple[np.ndarray, int]:
    x, fs = sf.read(p, dtype="float64")
    return x, fs


def group(name: str, items: list[tuple[str, np.ndarray]]) -> dict:
    """Per item humps (median, range) and the pooled spectrum's hump."""
    h = np.array([hump(b) for _, b in items])
    pooled = np.mean([b for _, b in items], axis=0)
    return {
        "name": name,
        "n": len(items),
        "pooled_hump_db": round(hump(pooled), 1),
        "median_db": round(float(np.median(h)), 1),
        "min_db": round(float(h.min()), 1),
        "max_db": round(float(h.max()), 1),
        "items": {k: round(hump(b), 1) for k, b in items},
        "_pooled": pooled,
    }


def ours_takes() -> list[tuple[str, np.ndarray]]:
    return [(p.stem, ltas(*read(p))) for p in sorted((TELEMANN / "takes").glob("*_p0.wav"))]


def urmp_stems() -> list[tuple[str, np.ndarray]]:
    return [
        (p.parent.name + "/" + p.stem, ltas(*read(p)))
        for p in sorted(URMP.glob("*/AuSep_*_vn_*.wav"))
    ]


def reference(_args) -> None:
    groups = []
    groups.append(group("ours: Telemann takes (4 parts)", ours_takes()))
    x, fs = read(TELEMANN / "telemann_4parts.wav")
    groups.append(group("ours: Telemann mix", [("mix", ltas(x, fs))]))
    groups.append(
        group("ours: solo renders", [(p.stem, ltas(*read(p))) for p in SOLO if p.exists()])
    )
    groups.append(group("URMP violin stems (pieces)", urmp_stems()))
    pairs = []
    for d in sorted(URMP.iterdir()):
        vns = sorted(d.glob("AuSep_*_vn_*.wav"))
        if len(vns) >= 2:
            xs = [read(p) for p in vns]
            n = min(x.size for x, _ in xs)
            pairs.append((d.name, ltas(sum(x[:n] for x, _ in xs), xs[0][1])))
    groups.append(group("URMP violins summed dry, per piece", pairs))
    z = cnsm._zip()
    rows = list(csv.DictReader(io.StringIO(z.read("recordings/dataset.csv").decode())))
    for v in cnsm.VIOLINS:
        items = []
        for r in rows:
            if r["violin"] == v:
                x, fs = sf.read(io.BytesIO(z.read("recordings/" + r["path"])), dtype="float64")
                items.append((r["excerpt"] + " " + r["player_id"] + " t" + r["take"], ltas(x, fs)))
        g = group(f"CNSM {v} (real players, scale + excerpts)", items)
        by = {}
        for k, val in g["items"].items():
            by.setdefault(k.split(" ")[0], []).append(val)
        g["by_excerpt_median_db"] = {k: round(float(np.median(v_)), 1) for k, v_ in by.items()}
        g["items"] = {}  # too many to keep
        groups.append(g)
    for dyn in ("mf", "ff"):
        items = [
            (p.name, ltas(*read(p))) for p in sorted(iowa.ROOT.glob(f"{iowa.PREFIX}.{dyn}.*.aiff"))
        ]
        groups.append(group(f"Iowa MIS {dyn} (scales)", items))
    for dyn in ("mezzo-forte", "forte"):
        files = sorted(
            (ph.SAMPLES / "Philharmonia strings" / "violin").glob(f"*_{dyn}_arco-normal.mp3")
        )
        items = []
        for p in files:
            try:
                items.append((p.name, ltas(*read(p))))
            except Exception:  # noqa: BLE001  (a few of the set's mp3s don't decode)
                continue
        g = group(f"Philharmonia {dyn} (single notes)", items)
        g["items"] = {}
        groups.append(g)

    OUT.mkdir(parents=True, exist_ok=True)
    print(f"{'group':52s} {'n':>4} {'pooled':>7} {'median':>7} {'range':>13}")
    for g in groups:
        print(
            f"{g['name']:52s} {g['n']:4d} {g['pooled_hump_db']:7.1f} {g['median_db']:7.1f}"
            f"   {g['min_db']:5.1f}..{g['max_db']:5.1f}"
        )
        if "by_excerpt_median_db" in g:
            print("    by excerpt:", g["by_excerpt_median_db"])
    curves = {g["name"]: curve(g["_pooled"]).round(2).tolist() for g in groups}
    np.save(OUT / "urmp_pooled.npy", groups[3]["_pooled"])
    np.save(OUT / "ours_pooled.npy", groups[0]["_pooled"])
    summary = {
        "metric": f"dB: power mean of 1/6-octave bands {HUMP_HZ} Hz minus {PRESENCE_HZ} Hz, "
        "each file energy-normalized, Welch 8192",
        "groups": [{k: v for k, v in g.items() if not k.startswith("_")} for g in groups],
        "band_hz": FC.round(1).tolist(),
        "curves_db_re_0p6_6khz": curves,
    }
    (OUT / "reference.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    plot(groups)


def plot(groups) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    show = {
        "ours: Telemann takes (4 parts)": ("#c0392b", 2.2),
        "ours: solo renders": ("#e67e22", 1.6),
        "URMP violin stems (pieces)": ("#2c3e50", 2.2),
        "CNSM Stoppani (real players, scale + excerpts)": ("#2980b9", 1.6),
        "Iowa MIS mf (scales)": ("#7f8c8d", 1.2),
        "Philharmonia mezzo-forte (single notes)": ("#95a5a6", 1.2),
    }
    fig, ax = plt.subplots(figsize=(10, 5))
    for g in groups:
        if g["name"] in show:
            col, lw = show[g["name"]]
            ax.semilogx(
                FC,
                curve(g["_pooled"]),
                color=col,
                lw=lw,
                label=f"{g['name']}: {g['pooled_hump_db']:+.1f} dB",
            )
    for lo, hi, c in (HUMP_HZ + ("#f5b7b1",), PRESENCE_HZ + ("#aed6f1",)):
        ax.axvspan(lo, hi, color=c, alpha=0.25, lw=0)
    ax.set_xlim(200, 14000)
    ax.set_ylim(-35, 20)
    ax.set_xlabel("Hz")
    ax.set_ylabel("dB re the 0.6-6 kHz mean")
    ax.set_title("Long-term spectra: the 0.8-1.7 kHz hump over 2-4 kHz (legend)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / "reference.png", dpi=100)
    plt.close(fig)


def match_fir(fs: int, cuts_only: bool) -> tuple[np.ndarray, np.ndarray]:
    """A linear-phase FIR putting our takes' pooled spectrum on URMP's (MATCH_HZ, clamped)."""
    ours, real = np.load(OUT / "ours_pooled.npy"), np.load(OUT / "urmp_pooled.npy")
    g = 10 * np.log10(real + 1e-30) - 10 * np.log10(ours + 1e-30)
    m = (FC > MATCH_HZ[0]) & (FC < MATCH_HZ[1])
    g = g - g[m].mean()  # level is matched later; only the shape
    g = np.convolve(np.pad(g, 1, mode="edge"), np.ones(3) / 3, mode="valid")  # 1/2-octave smoothing
    g = np.clip(g, -MATCH_CLAMP_DB, MATCH_CLAMP_DB)
    if cuts_only:
        g = np.minimum(g, 0.0)
    w = np.clip((np.log2(FC / MATCH_HZ[0]) * 3), 0, 1) * np.clip(
        (np.log2(MATCH_HZ[1] / FC) * 3), 0, 1
    )
    g = g * w  # 0 dB outside, a 1/3-octave taper in
    f = np.concatenate([[0.0], FC, [fs / 2]])
    gains = 10 ** (np.concatenate([[0.0], g, [0.0]]) / 20)
    return signal.firwin2(8191, f, gains, fs=fs), g


def takes_aligned() -> tuple[list[tuple[str, np.ndarray]], int]:
    takes = []
    fs = common.FS
    for part in SEATS_DEG:
        j = json.loads((TELEMANN / "takes" / f"{part}_p0.json").read_text(encoding="utf-8"))
        x, fs = read(TELEMANN / "takes" / f"{part}_p0.wav")
        takes.append((part, j["first_onset_s"] - j["lead_s"], x))
    t0 = min(o for _, o, _ in takes)
    n = max(int(round((o - t0) * fs)) + x.size for _, o, x in takes)
    out = []
    for part, o, x in takes:
        y = np.zeros(n)
        k = int(round((o - t0) * fs))
        y[k : k + x.size] = x
        out.append((part, y))
    return out, fs


def seat(x: np.ndarray, deg: float, fs: int) -> np.ndarray:
    """One player through the ORTF pair: cardioid gains and each capsule's own arrival time."""
    th = np.radians(deg)
    src = RADIUS_M * np.array([np.sin(th), np.cos(th)])
    ys = []
    for side in (-1, 1):
        mic = np.array([side * ORTF_SPACING_M / 2, 0.0])
        d = np.linalg.norm(src - mic)
        g = 0.5 * (1 + np.cos(th - np.radians(side * ORTF_HALF_DEG))) * (RADIUS_M / d)
        delay = (d - RADIUS_M) / C_M_S * fs  # re the arc's centre, fractional samples
        n = np.arange(-32, 33)
        h = np.sinc(n - (delay - np.floor(delay))) * np.hanning(n.size)
        y = np.convolve(x, h / h.sum(), mode="same")
        ys.append(g * np.roll(y, int(np.floor(delay))))
    return np.stack(ys, axis=1)


def write(name: str, y: np.ndarray, fs: int, eq: dict) -> None:
    wet = common.plate_response()
    if y.ndim == 1:
        w = signal.fftconvolve(y, wet)[: y.size + int(2.5 * fs)]
    else:
        w = np.stack(
            [signal.fftconvolve(y[:, c], wet)[: y.shape[0] + int(2.5 * fs)] for c in range(2)], 1
        )
    pad = [(0, w.shape[0] - y.shape[0])] + ([(0, 0)] if y.ndim > 1 else [])
    plate = np.pad(y, pad) + common.PLATE_WET * w  # as violin_ensemble.py mix
    for suffix, z in (("_lufs20", y), ("_plate_lufs20", plate)):
        z = z * common.loudness_gain(z)
        peak = float(np.max(np.abs(z)))
        if peak > 0.99:
            z = z * (0.99 / peak)
        sf.write(OUT / f"{name}{suffix}.wav", z.astype(np.float32), fs, subtype="FLOAT")
    eq[name] = None


def remix(_args) -> None:
    if not (OUT / "urmp_pooled.npy").exists():
        raise SystemExit("run `reference` first")
    takes, fs = takes_aligned()
    mono = sum(y for _, y in takes)
    orig, _ = read(TELEMANN / "telemann_4parts.wav")
    n = min(orig.size, mono.size)
    err = float(np.max(np.abs(orig[:n] - mono[:n])) / np.max(np.abs(orig)))
    print(f"mono vs the original mix: max diff {err:.2e} of peak")
    eqs = {}
    h_match, g_match = match_fir(fs, cuts_only=False)
    h_cut, g_cut = match_fir(fs, cuts_only=True)

    def eq(y, h):
        k = (h.size - 1) // 2
        if y.ndim == 1:
            return signal.fftconvolve(y, h)[k : k + y.size]
        return np.stack([signal.fftconvolve(y[:, c], h)[k : k + y.shape[0]] for c in range(2)], 1)

    write("mono", mono, fs, eqs)
    write("mono_match", eq(mono, h_match), fs, eqs)
    write("mono_cut", eq(mono, h_cut), fs, eqs)
    seated = sum(seat(y, SEATS_DEG[p], fs) for p, y in takes)
    write("seated", seated, fs, eqs)
    write("seated_match", eq(seated, h_match), fs, eqs)
    corr = float(np.corrcoef(seated[:, 0], seated[:, 1])[0, 1])
    summary = {
        "mono_vs_original_max_diff_re_peak": err,
        "seated_lr_correlation": round(corr, 3),
        "eq_band_hz": FC.round(1).tolist(),
        "eq_match_db": g_match.round(2).tolist(),
        "eq_cut_db": g_cut.round(2).tolist(),
        "seats_deg": SEATS_DEG,
        "radius_m": RADIUS_M,
        "ortf": {"half_angle_deg": ORTF_HALF_DEG, "spacing_m": ORTF_SPACING_M},
        "files": sorted(eqs),
        "note": "diagnostics: *_match / *_cut are EQs toward URMP's violins, not a fix; "
        "all at -20 LUFS",
    }
    (OUT / "remix.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print("EQ toward URMP (dB) at bands:")
    for f, a, b in zip(FC, g_match, g_cut, strict=True):
        if MATCH_HZ[0] * 0.8 < f < MATCH_HZ[1] * 1.25:
            print(f"  {f:6.0f} Hz  match {a:+5.1f}  cut {b:+5.1f}")
    print(f"seated L/R correlation {corr:.3f}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("reference").set_defaults(fn=reference)
    sub.add_parser("remix").set_defaults(fn=remix)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
