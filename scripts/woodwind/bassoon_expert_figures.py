"""Figures for the questions to Grothe and Almeida (docs/woodwind/expert_emails/, 2026-12-08),
from results already on disk (no new simulation):

1. ``fig1_onset.png``: the reed pressure's swing / breath against the breath on a falling ramp (C2,
   F2, A#2, D3; reports/woodwind/bassoon/pp_regime/onset.json, variant 'base': the lumped Grothe
   reed on our tube). An inverse onset: the swing stays ~1-2 x the breath down to where the note
   dies.
2. ``fig2_brightness.png``: our radiated bands re < 500 Hz minus the players' (TinySOL, Iowa), per
   note: our ff (practice/live_ff.json, the shell reed) and the held pp ends of run 4 that reached
   H0's level as a whole note (the describer's word, as bassoon_practice_summary.py).
3. ``fig3_reed_to_room.png``: a copy of reports/woodwind/bassoon/reed_to_room/reed_to_room.png (ours
   against Grothe & Amengual 2019, 40 Hz-1.4 kHz: where their measurement stops).

Each figure's numbers also go to a CSV beside it.

    uv run python scripts/woodwind/bassoon_expert_figures.py     # seconds
"""

from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "docs/woodwind/expert_emails"
REP = ROOT / "reports/woodwind/bassoon"
# categorical slots 1-4 (the dataviz reference palette, validated for CVD; labelled directly)
COL = ["#257de0", "#f47230", "#00b894", "#f2a600"]
BANDS = ["0.5-1", "1-1.4", "1.4-2", "2-4"]
INK, INK2 = "#1f1f1f", "#6b6b6b"


def _style(ax) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK)
    ax.grid(True, color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)


def fig_onset() -> None:
    runs = json.loads((REP / "pp_regime/onset.json").read_text(encoding="utf-8"))["runs"]
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
    _style(ax)
    ax.axvspan(1.3, 2.2, color="#eeeeee", zorder=0)
    ax.text(1.75, 2.28, "Fuks & Sundberg: a bassoonist's pp breath", ha="center", va="bottom",
            fontsize=8, color=INK2)  # fmt: skip
    rows_out = []
    for k, note in enumerate(("C2", "F2", "A#2", "D3")):
        r = next(x for x in runs if x["note"] == note and x["variant"] == "base")
        pts = [(x["p_pa"] / 1e3, x["prms_over_pm"], x["regime"]) for x in r["rows"]]
        pts.sort()
        p = np.array([a for a, _, _ in pts])
        s = np.array([b for _, b, _ in pts])
        ok = np.array([g == "note" for _, _, g in pts])
        ax.plot(p, s, color=COL[k], lw=2, zorder=3)
        ax.plot(p[ok], s[ok], "o", ms=4, color=COL[k], mec="white", mew=1, zorder=4)
        ax.annotate(note, (p[-1], s[-1]), xytext=(6, 0), textcoords="offset points", va="center",
                    color=INK, fontsize=9)  # fmt: skip
        rows_out += [{"note": note, "breath_kpa": a, "swing_over_breath": b, "regime": g}
                     for a, b, g in pts]  # fmt: skip
    ax.plot([0.85, 1.6], [0.0, 0.9], ls="--", color=INK2, lw=1.2)
    ax.text(1.62, 0.9, "a direct onset would grow\nfrom zero like this", fontsize=8, color=INK2,
            va="center")  # fmt: skip
    ax.set_xlabel("blowing pressure (kPa), falling ramp", color=INK)
    ax.set_ylabel("reed-pressure swing (rms) / blowing pressure", color=INK)
    ax.set_title("Our bassoon (Grothe's reed on the tube): the note dies from a full swing",
                 loc="left", fontsize=10, color=INK)  # fmt: skip
    ax.set_xlim(0, 2.85)
    ax.set_ylim(0, 2.45)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_onset.png")
    plt.close(fig)
    _csv("fig1_onset.csv", rows_out)


def fig_brightness() -> None:
    import bassoon_b3 as b3
    import bassoon_practice_live as pl
    import soundfile as sf

    from tutti.woodwind import describe as ds

    per = json.loads((ROOT / "reports/woodwind/bassoon/human/target.json").read_text(
        encoding="utf-8"))["per_note"]  # fmt: skip
    refs = json.loads((REP / "practice/live_ff.json").read_text(encoding="utf-8"))
    ff_rows, pp_rows = [], []
    for k, r in refs.items():
        n, rest = k.split(" ", 1)
        if rest != "x10.75" or r.get("ear") != pl.EAR or r.get("ok") is False:
            continue
        if f"{n} ff" not in per.get("TinySOL", {}) or f"{n} ff" not in per.get("Iowa", {}):
            continue
        bd = r["live"]["rad_bands_db"]
        ours = np.array(bd[1:]) - bd[0]
        ref = np.mean([per[s][f"{n} ff"]["tilt"] for s in ("TinySOL", "Iowa")], axis=0)
        ff_rows.append({"note": n, **{b: float(d) for b, d in zip(BANDS, ours - ref, strict=True)}})
    for f in sorted((REP / "practice").glob("live_*_ear3.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        j = r.get("held_judged", {})
        n = r["note"]
        if not (-17 <= j.get("re_ff_db", 0) <= -11) or "tilt_db" not in r:
            continue
        x, fs = sf.read(f.with_name(f.stem + "_held.wav"))
        if not ds.sentence(ds.describe(x, fs, b3.midi(n))).startswith("note"):
            continue  # the twelfth or another regime at pp's level: not the note's pp
        if f"{n} pp" not in per.get("TinySOL", {}) or f"{n} pp" not in per.get("Iowa", {}):
            continue
        ref = np.mean([per[s][f"{n} pp"]["tilt"] for s in ("TinySOL", "Iowa")], axis=0)
        d = np.array(r["tilt_db"]) - ref
        pp_rows.append({"note": n, "session": f.stem, **{b: float(x) for b, x in
                                                          zip(BANDS, d, strict=True)}})  # fmt: skip
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
    _style(ax)
    ax.axhspan(-3, 3, color="#eeeeee", zorder=0)
    ax.axhline(0, color=INK2, lw=1)
    xs = np.arange(len(BANDS))
    for k, (rows, lab, dx) in enumerate(
        (
            (ff_rows, f"our ff ({len(ff_rows)} notes)", -0.13),
            (pp_rows, f"our pp ({len(pp_rows)} held ends)", 0.13),
        )
    ):
        if not rows:
            continue
        m = np.array([[r[b] for b in BANDS] for r in rows])
        jit = np.linspace(-0.05, 0.05, len(rows))
        for i in range(len(BANDS)):
            ax.plot(xs[i] + dx + jit, m[:, i], "o", ms=4, color=COL[k], alpha=0.55, mec="none")
        med = np.median(m, axis=0)
        ax.plot(xs + dx, med, "-", color=COL[k], lw=2, label=lab, zorder=4)
        ax.plot(xs + dx, med, "o", ms=8, color=COL[k], mec="white", mew=2, zorder=5)
        ax.annotate(f"{med[-1]:+.0f} dB", (xs[-1] + dx, med[-1]), xytext=(10, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)  # fmt: skip
    ax.set_xticks(xs, [f"{b} kHz" for b in BANDS])
    ax.set_ylabel("ours minus players (dB), bands re < 500 Hz", color=INK)
    ax.set_title("Radiated brightness vs TinySOL / Iowa (same note, same dynamic)", loc="left",
                 fontsize=10, color=INK)  # fmt: skip
    ax.text(-0.45, 2.2, "within 3 dB", fontsize=8, color=INK2)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.0, 0.93))
    fig.tight_layout()
    fig.savefig(OUT / "fig2_brightness.png")
    plt.close(fig)
    _csv("fig2_brightness_ff.csv", ff_rows)
    _csv("fig2_brightness_pp.csv", pp_rows)


def _csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    with (OUT / name).open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_onset()
    fig_brightness()
    shutil.copyfile(REP / "reed_to_room/reed_to_room.png", OUT / "fig3_reed_to_room.png")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
