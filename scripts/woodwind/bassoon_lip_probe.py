"""Probe (decision 12 (c)): the reed under a human lip in place of Grothe's artificial one.

Grothe's lip (thesis Sec. 3.3.3) is a glycerin-filled balloon over 3 mm of cellular rubber on a rib,
after Gazengel et al. 2007 (ISMA 2007; cache/woodwind/sources/oboe/EXPERIMENTAL_INVESTIGATION_...).
Gazengel's Table 1: the glycerin lip's damping 0.7-2.7 N s/m against the human lip's 5.8-29 (x5-11),
its compliance 163-1400 um/N against 11-300 (x3-15 softer), its mass 1.8-2.8 g against 2-6.3. Our
reed's resonance and Q are Grothe 2012 Fig. 4's, measured under his artificial lip (Q 5.5-10).

Variants (``reed_kw`` of ``bassoon_b3.play``; the model's defaults untouched):
- 'base': today's (Fig. 4's Q).
- 'q1.5': Q 1.5, the human lip + plate's measured Q (Gazengel Table 1, 1.45-1.61).
- 'q0.65': Q 0.65, the firmest human lip on a clarinet reed (q_r 1.54: Gazengel as cited by
  Karkar, Vergez & Cochelin 2012).
- 'g_x5' / 'g_x11': the lip's share of the damping (Fig. 4's Q against its loosest lip's Q 10.1, the
  reed's own) scaled by Gazengel's human / glycerin damping ratio (x5 medium, x11 high tension).

Judged as decision 12 (c) asks: the whole notes (of 60, Bb1-F3 x pp/mf/ff), the low notes' pitch,
the band tilt re 50-500 Hz against TinySOL (``bassoon_reed_to_room.band_tilt``), its growth from pp
to ff, and Bb1 ff against DAGA 2021 Fig. 3's bassoonist.

    uv run python scripts/woodwind/bassoon_lip_probe.py [--variants base q1.5 ...] [--jobs 14]

Writes reports/woodwind/bassoon/lip/probe.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/lip"
Q_BARE = 10.1  # Fig. 4's loosest lip (h 1.33 mm): taken as the reed's own damping (provisional)
VARIANTS = {"base": None, "q1.5": 1.5, "q0.65": 0.65, "g_x5": 5.0, "g_x11": 11.0}
DYNS = ("pp", "mf", "ff")
LOW = ("A#1", "B1", "C2", "C#2", "D2", "D#2", "E2", "F2")


def reed_kw(variant: str, note: str, dyn: str) -> dict | None:
    v = VARIANTS[variant]
    if v is None:
        return None
    if variant.startswith("q"):
        return {"q": v}
    reed = br.embouchure(b3.lip_force_n(b3.midi(note), dyn, "paired"))
    w = 2 * math.pi * reed.f_hz
    g_art = w / reed.q
    g_bare = w / Q_BARE
    g = g_bare + v * max(g_art - g_bare, 0.0)
    return {"q": w / g}


def one(args: tuple[str, str, str]) -> dict:
    variant, note, dyn = args
    kw = reed_kw(variant, note, dyn)
    r = b3.play(note, dyn, reed_kw=kw, full=True)
    a = b3.analyse(r)
    rad = np.asarray(r["radiated"][int(b3.BODY_S * FS_SIM / 2) :], float)
    mp = np.asarray(r["mouthpiece_full"][int(b3.BODY_S * FS_SIM) :], float)
    whole = all(g == "note" for g in a["regimes"])
    row = {
        "variant": variant,
        "note": note,
        "dyn": dyn,
        "q": None if kw is None else kw["q"],
        "regimes": a["regimes"],
        "whole": whole,
        "cents": a["cents"],
        "closed": a["closed"],
        "rad_rms_pa": float(np.sqrt(np.mean(rad**2))),
    }
    if whole:
        f0 = r2r.f0_of(mp, FS_SIM, b3.hz(b3.midi(note)))
        row["tilt"] = r2r.band_tilt(rad, FS_SIM / 2, f0)
        if note == "A#1":
            row["daga_bands"] = r2r.harmonic_bands(*r2r.harmonic_powers(rad, FS_SIM / 2, f0))
    return row


def tinysol_tilts() -> dict:
    out = {}
    for note in bn.FIRST_REGISTER:
        for dyn in DYNS:
            ts = b3.tinysol(note, dyn)
            if ts is None:
                continue
            x, fs = ts
            x = b3._sustain(x, fs, b3.BODY_S)
            out[(note, dyn)] = r2r.band_tilt(x, fs, r2r.f0_of(x, fs, b3.hz(b3.midi(note))))
    return out


def summarize(rows: list[dict], ts: dict) -> dict:
    import digitize_grothe_2021 as g21

    _, f, db = g21.load()
    daga = r2r.harmonic_bands(f, 10 ** (db / 10))
    res = {}
    for v in VARIANTS:
        rv = [r for r in rows if r["variant"] == v]
        if not rv:
            continue
        whole = [r for r in rv if r["whole"]]
        low = [abs(r["cents"]) for r in whole if r["note"] in LOW and r["cents"] is not None]
        diffs = {d: [] for d in DYNS}
        for r in whole:
            t = ts.get((r["note"], r["dyn"]))
            if t is not None:
                diffs[r["dyn"]].append(np.subtract(r["tilt"], t))
        # pp -> ff growth of 1-1.4 kHz, notes whole at both
        by = {(r["note"], r["dyn"]): r for r in whole}
        grow = [
            by[(n, "ff")]["tilt"][1] - by[(n, "pp")]["tilt"][1]
            for n in bn.FIRST_REGISTER
            if (n, "pp") in by and (n, "ff") in by
        ]
        grow_ts = [
            ts[(n, "ff")][1] - ts[(n, "pp")][1]
            for n in bn.FIRST_REGISTER
            if (n, "pp") in ts and (n, "ff") in ts
        ]
        bb = by.get(("A#1", "ff"))
        res[v] = {
            "whole": len(whole),
            "of": len(rv),
            "low_abs_cents_median": float(np.median(low)) if low else None,
            "vs_tinysol_median": {
                d: (
                    np.median(diffs[d], axis=0).round(1).tolist() if diffs[d] else None,
                    len(diffs[d]),
                )
                for d in DYNS
            },
            "grow_1_1.4k_pp_ff": (float(np.median(grow)) if grow else None, len(grow)),
            "tinysol_grow_1_1.4k_pp_ff": float(np.median(grow_ts)) if grow_ts else None,
            "bb1_ff_minus_daga": (
                np.subtract(bb["daga_bands"], daga).round(1).tolist() if bb else None
            ),
            "rad_rms_ff_over_pp_db": float(
                np.median(
                    [
                        20 * math.log10(by[(n, "ff")]["rad_rms_pa"] / by[(n, "pp")]["rad_rms_pa"])
                        for n in bn.FIRST_REGISTER
                        if (n, "pp") in by and (n, "ff") in by
                    ]
                )
            )
            if grow
            else None,
        }
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = [(v, n, d) for v in a.variants for n in bn.FIRST_REGISTER for d in DYNS]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(one, tasks))
    print(f"{len(rows)} runs in {time.perf_counter() - t0:.0f} s")
    ts = tinysol_tilts()
    res = summarize(rows, ts)
    bands = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k" for lo, hi in r2r.SPLIT_BANDS)
    for v, s in res.items():
        print(
            f"\n{v}: whole {s['whole']}/{s['of']}, low notes |c| median {s['low_abs_cents_median']}"
        )
        for d, (m, n) in s["vs_tinysol_median"].items():
            print(f"  ours - TinySOL {d} ({bands}), median of {n}: {m}")
        g, n = s["grow_1_1.4k_pp_ff"]
        print(
            f"  1-1.4 kHz pp->ff: ours {g} dB ({n} notes), "
            f"TinySOL {s['tinysol_grow_1_1.4k_pp_ff']:.1f}; "
            f"level ff/pp {s['rad_rms_ff_over_pp_db']}"
        )
        print(f"  Bb1 ff - DAGA (0.5-1 .. 6-10 kHz): {s['bb1_ff_minus_daga']}")
    (OUT / "probe.json").write_text(
        json.dumps({"summary": res, "rows": rows}, indent=1, default=float),
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
