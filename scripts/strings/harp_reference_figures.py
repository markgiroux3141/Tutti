"""The reference analysis's figures (reports/strings/harp/reference/*.png), from the atlas and the
probes. Series colours: the dataviz skill's categorical slots 1-4 in fixed order (validated:
light mode, all checks pass, contrast warned, so every series has a marker shape and a legend).

    python scripts/strings/harp_reference_figures.py     (~10 s)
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
import harp_reference_reverse as rv  # noqa: E402

from tutti.strings.harp import analysis as an  # noqa: E402

REF = rv.REF
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = {  # fixed order: slot 1 blue, 2 orange, 3 aqua, 4 yellow
    "TU Berlin (anechoic)": ("#257de0", "o"),
    "RWC (room)": ("#f47230", "s"),
    "VCSL (room)": ("#00b894", "^"),
    "model": ("#f2a600", "D"),
}
LOUD = {
    "TU Berlin (anechoic)": ("tub_front", "ff"),
    "RWC (room)": ("rwc", "F"),
    "VCSL (room)": ("vcsl", "f"),
    "model": ("model", "f"),
}
SOFT = {
    "TU Berlin (anechoic)": ("tub_front", "pp"),
    "RWC (room)": ("rwc", "P"),
    "VCSL (room)": ("vcsl", "mf"),
    "model": ("model", "p"),
}
T_MID = [np.sqrt(max(a, 0.01) * b) for a, b in an.SLICES_S]


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def slices(src, dyn, n=1):
    acc = defaultdict(list)
    for e in rv.load(src):
        if e["dyn"] != dyn:
            continue
        reg = rv.register_of(rv.LABELS.index(e["string"]))
        for p in e["note"]["partials"]:
            if p["n"] == n and p["slices_db"][0] is not None:
                s = p["slices_db"]
                acc[reg].append([np.nan if v is None else v - s[0] for v in s])
    return {
        r: np.nanmedian(np.array(v, dtype=float), axis=0) for r, v in acc.items() if len(v) >= 2
    }


def fig_decays():
    fig, axes = plt.subplots(2, 6, figsize=(16, 6.2), sharex=True, sharey=True)
    for row, (sets, label) in enumerate(((LOUD, "f / ff"), (SOFT, "p / pp / mf"))):
        data = {k: slices(*v) for k, v in sets.items()}
        for col, (reg, *_) in enumerate(rv.REGISTERS):
            ax = axes[row, col]
            style(ax)
            for k, (c, mk) in SERIES.items():
                y = data[k].get(reg)
                if y is None:
                    continue
                ax.plot(T_MID[1:], y[1:], color=c, marker=mk, ms=5, lw=2, label=k)
            if row == 0:
                ax.set_title(reg, fontsize=9, color=INK)
            if col == 0:
                ax.set_ylabel(f"{label}\npartial 1, dB re 0-50 ms", fontsize=8, color=INK)
            ax.set_xscale("log")
            ax.set_ylim(-65, 12)
            if row == 1:
                ax.set_xlabel("time (s, slice middle)", fontsize=8, color=INK)
    h, lab = axes[0, 1].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(
        "Partial 1 over time, per register: real harps against the model "
        "(medians over the register's notes)",
        fontsize=10,
        color=INK,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(REF / "decays_by_register.png", dpi=110)
    plt.close(fig)


def fig_balance():
    sp = json.loads((REF / "spectra.json").read_text(encoding="utf-8"))["balance"]
    fig, axes = plt.subplots(1, 6, figsize=(16, 3.6), sharey=True)
    keys = {
        "TU Berlin (anechoic)": "tub_front ff",
        "RWC (room)": "rwc F",
        "VCSL (room)": "vcsl f",
        "model": "model f",
    }
    for col, (reg, *_) in enumerate(rv.REGISTERS):
        ax = axes[col]
        style(ax)
        for k, (c, mk) in SERIES.items():
            d = sp[keys[k]].get(reg, {})
            n = sorted(int(x) for x in d)
            if n:
                ax.plot(n, [d[str(i)] for i in n], color=c, marker=mk, ms=5, lw=2, label=k)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_title(reg, fontsize=9, color=INK)
        ax.set_xlabel("partial", fontsize=8, color=INK)
    axes[0].set_ylabel("onset level re partial 1 (dB)", fontsize=8, color=INK)
    axes[0].legend(fontsize=7, frameon=False)
    fig.suptitle("Harmonic balance at the onset (0-50 ms), f / ff", fontsize=10, color=INK)
    fig.tight_layout()
    fig.savefig(REF / "balance_by_register.png", dpi=110)
    plt.close(fig)


def fig_drag():
    d = json.loads((REF / "drag_probe.json").read_text(encoding="utf-8"))
    labs = [lab for lab in ("10", "17", "25") if lab in d]
    fig, axes = plt.subplots(1, len(labs), figsize=(12, 3.8), sharey=True)
    lines = [
        ("f C_D 0.0", "probe, linear (the model's losses)", "#f2a600", "D", "-"),
        ("f C_D 1.2", "probe + quadratic drag, C_D 1.2", "#6a4ce2", "v", "-"),
        ("f C_D 2.0", "probe + quadratic drag, C_D 2.0", "#6a4ce2", "v", ":"),
    ]
    for ax, lab in zip(axes, labs, strict=True):
        style(ax)
        for key, name, c, mk, ls in lines:
            y = d[lab][key]["slices"]["1"]
            ax.plot(T_MID[1:5], y[1:5], color=c, marker=mk, ls=ls, lw=2, ms=5, label=name)
        for key, name, c, mk in (
            ("tub_front ff", "TU Berlin ff", "#257de0", "o"),
            ("rwc F", "RWC F", "#f47230", "s"),
        ):
            y = d[lab]["real"][key].get("1")
            if y:
                ax.plot(
                    T_MID[1:5],
                    [np.nan if v is None else v for v in y[1:5]],
                    color=c,
                    marker=mk,
                    lw=2,
                    ms=5,
                    label=name,
                )
        ax.set_xscale("log")
        ax.set_title(f"string {lab}, f", fontsize=9, color=INK)
        ax.set_xlabel("time (s)", fontsize=8, color=INK)
    axes[0].set_ylabel("partial 1, dB re 0-50 ms", fontsize=8, color=INK)
    axes[0].legend(fontsize=7, frameon=False, loc="lower left")
    fig.suptitle(
        "The drag probe: one string's modes from the finger's release, "
        "with and without the air's quadratic drag",
        fontsize=10,
        color=INK,
    )
    fig.tight_layout()
    fig.savefig(REF / "drag_probe.png", dpi=110)
    plt.close(fig)


def main() -> None:
    fig_decays()
    fig_balance()
    fig_drag()
    print("figures written")


if __name__ == "__main__":
    main()
