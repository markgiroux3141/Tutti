"""The tone, made visible (reports/strings/harp/timbre/): "round, an oo" against "nasal" as
numbers, from the reference analysis's atlas (every partial's level in six time slices, the same
analyser for the references and the model).

Per register and dynamic, for TU Berlin (microphone 2, on the board's normal, as the model's
microphone), RWC, VCSL and the model:

- **the spectral envelope over time**: in each slice, each partial's energy as a share of the
  note's total (the found partials), pooled into third-octave bands of the partial's frequency,
  median over the register's notes (dB);
- **the energy's split**: low (< 800 Hz), mid (0.8-3 kHz: where a nasal tone has its excess),
  high (> 3 kHz), per slice;
- **the centroid** over time;
- **the even partials against their odd neighbours** at the onset (the plucking position's
  signature: a pluck near the middle hollows the even ones).

    python scripts/strings/harp_timbre.py     (~5 s; after harp_reference_atlas.py)
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_figures as rf  # noqa: E402
import harp_reference_reverse as rv  # noqa: E402

from tutti.core.common import REPO  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "timbre"
SLICES = ("0-50 ms", "50-200 ms", "0.2-0.5 s", "0.5-1 s")  # the analyser's first four
BANDS_HZ = 1000.0 * 2.0 ** (np.arange(-15, 13) / 3.0)  # 31.5 Hz ... 16 kHz
SPLIT_HZ = (800.0, 3000.0)
SETS = {
    "f": {
        "TU Berlin (anechoic)": ("tub_front", "ff"),
        "RWC (room)": ("rwc", "F"),
        "VCSL (room)": ("vcsl", "f"),
        "model": ("model", "f"),
    },
    "p": {
        "TU Berlin (anechoic)": ("tub_front", "pp"),
        "RWC (room)": ("rwc", "P"),
        "VCSL (room)": ("vcsl", "mf"),
        "model": ("model", "p"),
    },
}


def note_shares(note: dict, k: int):
    """One note, slice k: (f_hz, share_db) of its partials, its centroid, its split shares."""
    f, e = [], []
    for p in note["partials"]:
        v = p["slices_db"][k]
        if v is not None:
            f.append(p["f_hz"])
            e.append(10.0 ** (v / 10.0))
    if len(f) < 3:
        return None
    f, e = np.array(f), np.array(e)
    tot = e.sum()
    split = [
        e[f < SPLIT_HZ[0]].sum(),
        e[(f >= SPLIT_HZ[0]) & (f < SPLIT_HZ[1])].sum(),
        e[f >= SPLIT_HZ[1]].sum(),
    ]
    return f, 10 * np.log10(e / tot), float((f * e).sum() / tot), [x / tot for x in split]


def even_odd(note: dict) -> float | None:
    """Mean onset level of partials 2, 4, 6, 8 minus the mean of their odd neighbours' (dB)."""
    lv = {p["n"]: p["onset_db"] for p in note["partials"] if p["onset_db"] is not None}
    d = []
    for n in (2, 4, 6, 8):
        if n in lv and n - 1 in lv and n + 1 in lv:
            d.append(lv[n] - 0.5 * (lv[n - 1] + lv[n + 1]))
    return float(np.mean(d)) if len(d) >= 2 else None


def roll_off(note: dict) -> float | None:
    """The onset levels' slope over partials 1-12 (dB per octave of partial number, a straight
    line in log n). An ideal pluck (a triangle at rest) falls 12 dB / octave under its comb; a
    sharper kink or a velocity jump at the release falls slower (6 dB: a struck string), a wide
    soft contact faster. The comb's nulls scatter about the line, not its slope."""
    pts = [
        (p["n"], p["onset_db"])
        for p in note["partials"]
        if p["onset_db"] is not None and p["n"] <= 12
    ]
    if len(pts) < 5:
        return None
    n, lv = np.array(pts, dtype=float).T
    return float(np.polyfit(np.log2(n), lv, 1)[0])


def collect(src: str, dyn: str) -> dict:
    acc = defaultdict(
        lambda: {
            "band": defaultdict(lambda: defaultdict(list)),
            "centroid": defaultdict(list),
            "split": defaultdict(list),
            "even_odd": [],
            "roll_off": [],
        }
    )
    for e in rv.load(src):
        if e["dyn"] != dyn:
            continue
        reg = rv.register_of(rv.LABELS.index(e["string"]))
        a = acc[reg]
        eo = even_odd(e["note"])
        if eo is not None:
            a["even_odd"].append(eo)
        ro = roll_off(e["note"])
        if ro is not None:
            a["roll_off"].append(ro)
        for k in range(len(SLICES)):
            r = note_shares(e["note"], k)
            if r is None:
                continue
            f, sh, cen, split = r
            a["centroid"][k].append(cen)
            a["split"][k].append(split)
            # pool the partials into bands: the energy share per band, this note
            idx = np.clip(np.searchsorted(BANDS_HZ * 2 ** (1 / 6), f), 0, BANDS_HZ.size - 1)
            per = defaultdict(float)
            for i, s in zip(idx, sh, strict=True):
                per[int(i)] += 10.0 ** (s / 10.0)
            for i, v in per.items():
                a["band"][k][i].append(10 * np.log10(v))
    out = {}
    for reg, a in acc.items():
        out[reg] = {
            "envelope_db": {
                SLICES[k]: {
                    f"{BANDS_HZ[i]:.0f}": round(float(np.median(v)), 1)
                    for i, v in sorted(a["band"][k].items())
                    if len(v) >= 2
                }
                for k in a["band"]
            },
            "centroid_hz": {
                SLICES[k]: round(float(np.median(v)), 0)
                for k, v in a["centroid"].items()
                if len(v) >= 2
            },
            "split_low_mid_high": {
                SLICES[k]: [round(float(x), 3) for x in np.median(np.array(v), axis=0)]
                for k, v in a["split"].items()
                if len(v) >= 2
            },
            "even_minus_odd_db": round(float(np.median(a["even_odd"])), 1)
            if len(a["even_odd"]) >= 2
            else None,
            "roll_off_db_per_octave": round(float(np.median(a["roll_off"])), 1)
            if len(a["roll_off"]) >= 2
            else None,
            "n_notes": max((len(v) for v in a["centroid"].values()), default=0),
        }
    return out


def figure(res: dict, dyn: str) -> None:
    regs = [r for r, *_ in rv.REGISTERS]
    fig, axes = plt.subplots(len(SLICES), len(regs), figsize=(17, 10), sharex=True, sharey=True)
    for col, reg in enumerate(regs):
        for row, sl in enumerate(SLICES):
            ax = axes[row, col]
            rf.style(ax)
            for name, (c, mk) in rf.SERIES.items():
                env = res[name].get(reg, {}).get("envelope_db", {}).get(sl)
                if not env:
                    continue
                f = [float(k) for k in env]
                ax.plot(f, list(env.values()), color=c, marker=mk, ms=4, lw=1.8, label=name)
            ax.set_xscale("log")
            ax.set_ylim(-45, 2)
            ax.axvspan(*SPLIT_HZ, color="#e6e6e6", alpha=0.5, lw=0)
            if row == 0:
                ax.set_title(reg, fontsize=9, color=rf.INK)
            if col == 0:
                ax.set_ylabel(f"{sl}\nshare of the note (dB)", fontsize=8, color=rf.INK)
            if row == len(SLICES) - 1:
                ax.set_xlabel("partial frequency (Hz, third octaves)", fontsize=8, color=rf.INK)
    h, lab = axes[0, 2].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(
        f"The tone over time at {dyn}: each band's share of the note's energy (grey: "
        "0.8-3 kHz, where a nasal tone has its excess)",
        fontsize=10,
        color=rf.INK,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / f"envelope_{dyn}.png", dpi=105)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for dyn, sets in SETS.items():
        res[dyn] = {name: collect(*v) for name, v in sets.items()}
        figure(res[dyn], dyn)
    (OUT / "timbre.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    for dyn in SETS:
        print(f"\n=== {dyn}: mid (0.8-3 kHz) share %, per slice | centroid Hz | even-odd dB")
        for reg, *_ in rv.REGISTERS:
            print(f"  {reg}")
            for name in SETS[dyn]:
                r = res[dyn][name].get(reg)
                if not r:
                    continue
                mid = " ".join(
                    f"{100 * r['split_low_mid_high'][s][1]:5.1f}"
                    if s in r["split_low_mid_high"]
                    else "    -"
                    for s in SLICES
                )
                cen = " ".join(f"{r['centroid_hz'].get(s, 0):5.0f}" for s in SLICES)
                print(
                    f"    {name:22s} mid {mid} | cen {cen} | e-o {r['even_minus_odd_db']}"
                    f" | roll {r['roll_off_db_per_octave']}"
                )


if __name__ == "__main__":
    main()
