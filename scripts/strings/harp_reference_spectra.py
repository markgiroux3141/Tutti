"""The onset spectra, the room and H(f) (docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md steps 2-3),
from the atlas:

- per register, partials 2-8's onset levels re partial 1 (the harmonic balance as the ear meets
  it), every source;
- the room: RWC (a Horngacher in a room) against TU Berlin (a Horngacher, anechoic), the same
  balance pooled in third-octave bands of the partial's frequency; TU's front microphone against
  its 32-microphone energy average (how much one direction biases);
- the absolute levels: TU Berlin (Pa at 2.1 m) against the model (Pa at 2.1 m), each partial's
  onset level in dB SPL pooled in third octaves: the pluck x body x radiation chain, real against
  model, at pp / p and ff / f;
- the fastest decays per band: a room cannot decay faster than its own T60, so RWC's fastest
  decays per band against TU's bound the room's;
- the plucking position: beta fitted per note from the onset comb.

    python scripts/strings/harp_reference_spectra.py     (~5 s)
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_reverse as rv  # noqa: E402

from tutti.strings.harp import finger as hf  # noqa: E402

OUT = rv.REF / "spectra.json"
P0 = 20e-6
BANDS = 1000.0 * 2.0 ** (np.arange(-15, 13) / 3.0)  # 31.5 Hz ... 16 kHz


def band_of(f: float) -> float | None:
    k = int(np.argmin(np.abs(np.log2(BANDS / f))))
    return float(BANDS[k]) if abs(math.log2(BANDS[k] / f)) <= 1 / 6 else None


def balance(src: str, dyn: str) -> dict:
    """register -> n -> median of (onset_db(n) - onset_db(1)) over the register's notes."""
    acc = defaultdict(lambda: defaultdict(list))
    for e in rv.load(src):
        if e["dyn"] != dyn:
            continue
        b = {p["n"]: p for p in e["note"]["partials"]}
        if 1 not in b:
            continue
        reg = rv.register_of(rv.LABELS.index(e["string"]))
        for n in range(2, 9):
            if n in b:
                acc[reg][n].append(b[n]["onset_db"] - b[1]["onset_db"])
    return {
        r: {n: float(np.median(v)) for n, v in d.items() if len(v) >= 2} for r, d in acc.items()
    }


def by_band(src: str, dyn: str, value) -> dict:
    acc = defaultdict(list)
    for e in rv.load(src):
        if e["dyn"] != dyn:
            continue
        b = {p["n"]: p for p in e["note"]["partials"]}
        for p in e["note"]["partials"]:
            v = value(p, b)
            fb = band_of(p["f_hz"])
            if v is not None and fb is not None:
                acc[fb].append(v)
    return acc


def summary(acc: dict, min_n: int = 3) -> dict:
    return {
        f"{f:.0f}": {
            "median": float(np.median(v)),
            "q25": float(np.percentile(v, 25)),
            "q75": float(np.percentile(v, 75)),
            "n": len(v),
        }
        for f, v in sorted(acc.items())
        if len(v) >= min_n
    }


def spl(p, b):
    return p["onset_db"] - 20 * math.log10(P0)


def rel1(p, b):
    return p["onset_db"] - b[1]["onset_db"] if 1 in b and p["n"] > 1 else None


def fastest(src: str, dyn: str) -> dict:
    """Per band, the 90th percentile of the early decay rates (sigma_0_300)."""
    acc = by_band(src, dyn, lambda p, b: p.get("sigma_0_300"))
    return {f"{f:.0f}": float(np.percentile(v, 90)) for f, v in sorted(acc.items()) if len(v) >= 4}


def betas(src: str, dyn: str) -> dict:
    acc = defaultdict(list)
    for e in rv.load(src):
        if e["dyn"] != dyn:
            continue
        nb = e["note"]
        if nb.get("beta") is not None and (nb.get("beta_gain_db") or 0) > 1.0:
            acc[rv.register_of(rv.LABELS.index(e["string"]))].append(nb["beta"])
    return {
        r: {
            "median": float(np.median(v)),
            "n": len(v),
            "q25": float(np.percentile(v, 25)),
            "q75": float(np.percentile(v, 75)),
        }
        for r, v in acc.items()
    }


def model_positions() -> dict:
    return {
        r: float(np.median([hf.plucking_position(lab) for lab in rv.LABELS[lo:hi]]))
        for r, lo, hi in rv.REGISTERS
    }


def main() -> None:
    sets = [
        ("tub_front", "ff"),
        ("tub_all", "ff"),
        ("rwc", "F"),
        ("vcsl", "f"),
        ("model", "f"),
        ("tub_front", "pp"),
        ("rwc", "P"),
        ("vcsl", "mf"),
        ("model", "p"),
        ("model", "mf"),
    ]
    out = {"balance": {f"{s} {d}": balance(s, d) for s, d in sets}}
    # the room: RWC re TU (both Horngachers), the balance re partial 1, per band
    for (a, da), (b_, db_) in (
        (("rwc", "F"), ("tub_front", "ff")),
        (("rwc", "P"), ("tub_front", "pp")),
        (("tub_front", "ff"), ("tub_all", "ff")),
    ):
        ra, rb = summary(by_band(a, da, rel1)), summary(by_band(b_, db_, rel1))
        out[f"rel1 {a} {da} - {b_} {db_}"] = {
            f: {"diff": ra[f]["median"] - rb[f]["median"], "n": min(ra[f]["n"], rb[f]["n"])}
            for f in ra
            if f in rb
        }
    # absolute: TU (Pa at 2.1 m) against the model (Pa at 2.1 m)
    for dyn_t, dyn_m in (("ff", "f"), ("pp", "p"), ("ff", "mf")):
        rt = summary(by_band("tub_front", dyn_t, spl))
        ra_ = summary(by_band("tub_all", dyn_t, spl))
        rm = summary(by_band("model", dyn_m, spl))
        out[f"spl tub {dyn_t} vs model {dyn_m}"] = {
            f: {
                "tub_front": rt[f]["median"],
                "tub_all": ra_.get(f, {}).get("median"),
                "model": rm[f]["median"],
                "diff_front": rt[f]["median"] - rm[f]["median"],
                "n": [rt[f]["n"], rm[f]["n"]],
            }
            for f in rt
            if f in rm
        }
    out["fastest_early_p90"] = {
        f"{s} {d}": fastest(s, d)
        for s, d in (
            ("tub_front", "ff"),
            ("rwc", "F"),
            ("vcsl", "f"),
            ("tub_front", "pp"),
            ("rwc", "P"),
        )
    }
    out["beta"] = {f"{s} {d}": betas(s, d) for s, d in sets}
    out["beta"]["model's plucking_position (finger.POSITION_POINTS)"] = model_positions()
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    # print the headline tables
    print("balance (partials 2-8 re 1, dB), per register")
    for r, *_ in rv.REGISTERS:
        print(f" {r}")
        for s, d in sets:
            v = out["balance"][f"{s} {d}"].get(r, {})
            print(
                f"   {s:9s} {d:2s} "
                + " ".join(f"{v[n]:6.1f}" if n in v else "     -" for n in range(2, 9))
            )
    for k in [k for k in out if k.startswith("rel1") or k.startswith("spl")]:
        print(f"\n{k}")
        for f, v in out[k].items():
            print(
                f"   {f:>6s} Hz "
                + " ".join(
                    f"{kk}={vv:.1f}" if isinstance(vv, float) else f"{kk}={vv}"
                    for kk, vv in v.items()
                )
            )
    print("\nfastest early decays (p90, 1/s) per band")
    for k, v in out["fastest_early_p90"].items():
        print(f"  {k:12s} " + " ".join(f"{f}:{x:.1f}" for f, x in v.items()))
    print("\nbeta per register")
    for k, v in out["beta"].items():
        print(
            f"  {k}: "
            + "; ".join(
                f"{r.split()[0]} {x['median']:.3f} (n {x['n']})"
                if isinstance(x, dict)
                else f"{r.split()[0]} {x:.3f}"
                for r, x in v.items()
            )
        )


if __name__ == "__main__":
    main()
