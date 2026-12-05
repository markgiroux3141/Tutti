"""The reed-deep spike's checks against the real reed, after D1
(reports/woodwind/reed_deep/README.md).

Two measured references, no simulation:

- ``closing``: how fast a played reed's slit shuts. Almeida, Vergez, Causse & Rodet 2002
  Fig. 10 (``data/datasheets/almeida_2002_fig10.csv``: the slit's area by image analysis of
  stroboscopic films, one frame ~31 us, a cane reed free and "bitten" by a sponge) beside the
  engine's A#3 and E4 slits (``reed_deep_trace.py``'s traces,
  ``cache/woodwind/reed_deep/trace_*.npz``).
- ``curve``: the shape of the measured static flow curve (Almeida, Vergez & Causse 2007
  Fig. 13, ``data/datasheets/almeida_2007_fig13.csv``, no lips): the peak's pressure, the fall,
  and the residual flow once the blades touch (the paper, Sec. III: "it is very hard to
  completely close the reed"; narrow channels between the blades stay open "like rigid
  capillary ducts").

    uv run python scripts/woodwind/reed_deep_real.py closing
    uv run python scripts/woodwind/reed_deep_real.py curve

Results to ``reports/woodwind/reed_deep/real_reed.json``.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

import reed_deep_flow as R  # noqa: E402

DATA = ROOT / "data" / "datasheets"
OUT = ROOT / "reports" / "woodwind" / "reed_deep" / "real_reed.json"


def _rows(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _save(key: str, value) -> None:
    doc = json.loads(OUT.read_text("utf-8")) if OUT.exists() else {}
    doc[key] = value
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1)
    print("  ->", OUT)


def _shut_time(t: np.ndarray, a: np.ndarray, lvl: float, floor: float = 0.02) -> list[float]:
    """Every closing's last stretch, in us: from each shut (the first sample under floor x the
    top, the 98th percentile) back to the last sample above lvl x top (no interpolation: the
    films' frames are the resolution). Backwards, because a played reed's area dips and recovers
    inside its open phase."""
    top = np.percentile(a, 98)
    out = []
    for j in range(1, len(a)):
        if a[j - 1] > floor * top >= a[j]:
            i = j - 1
            while i > 0 and a[i] < lvl * top:
                i -= 1
            if a[i] >= lvl * top:
                out.append(round(float(t[j] - t[i]) * 1e6, 1))
    return out


def closing(_a) -> None:
    res = {"floor": 0.02}
    rows = _rows("almeida_2002_fig10.csv")
    for kind in ("unbitten", "bitten"):
        g = [r for r in rows if r["kind"] == kind]
        t = np.array([float(r["t_s"]) for r in g])
        a = np.array([float(r["area_m2"]) for r in g])
        for lvl in (0.55, 0.3):
            res[f"almeida_2002_{kind}_from_{lvl}_us"] = _shut_time(t, a, lvl)
        res[f"almeida_2002_{kind}_frame_us"] = round(float(np.median(np.diff(t))) * 1e6, 1)
    for note in ("As3", "E4"):
        tr = dict(np.load(R.CACHE / f"trace_{note}.npz"))
        s = R.geometric_area(tr)
        s = s[len(s) // 2 :]  # held
        t = np.arange(s.size) / float(tr["fs"])
        for lvl in (0.55, 0.3):
            res[f"engine_{note}_from_{lvl}_us"] = _shut_time(t, s, lvl)[:4]
    for k, v in res.items():
        print(f"{k:30s} {v}")
    _save("closing", res)


def curve(_a) -> None:
    """Bin each branch's markers in dp (they scatter); then the peak, the fall's slope and
    the floor."""
    rows = [r for r in _rows("almeida_2007_fig13.csv") if r["kind"] == "measured"]
    res = {}
    for br in ("rising", "falling"):
        d = np.array([[float(r["dp_pa"]), float(r["q_m3_s"])] for r in rows if r["branch"] == br])
        edges = np.linspace(0.0, d[:, 0].max(), 41)
        c = np.digitize(d[:, 0], edges)
        keep = [k for k in np.unique(c) if (c == k).sum() >= 3]
        b = np.array([[d[c == k, 0].mean(), d[c == k, 1].mean()] for k in keep])
        i_pk = int(np.argmax(b[:, 1]))
        q_max, dp_pk = float(b[i_pk, 1]), float(b[i_pk, 0])
        after = b[i_pk:]
        # the floor: the flow's minimum after the peak, and where it is reached
        i_fl = int(np.argmin(after[:, 1]))
        q_fl, dp_fl = float(after[i_fl, 1]), float(after[i_fl, 0])
        # the fall between 80 % and 20 % of the way from the peak to the floor: a line's slope
        u = (after[: i_fl + 1, 1] - q_fl) / (q_max - q_fl)
        m = (u < 0.8) & (u > 0.2)
        slope = float(np.polyfit(after[: i_fl + 1, 0][m], after[: i_fl + 1, 1][m], 1)[0])
        lin = float(np.corrcoef(after[: i_fl + 1, 0][m], after[: i_fl + 1, 1][m])[0, 1])
        res[br] = {
            "q_max_ml_s": round(q_max * 1e6, 1),
            "dp_peak_kpa": round(dp_pk / 1e3, 2),
            "floor_ml_s": round(q_fl * 1e6, 1),
            "floor_share": round(q_fl / q_max, 3),
            "dp_floor_kpa": round(dp_fl / 1e3, 1),
            "peak_over_floor_dp": round(dp_pk / dp_fl, 3),
            "fall_slope_ml_s_per_kpa": round(slope * 1e9, 2),
            "fall_linearity_r": round(lin, 4),
            "binned_dp_kpa": [round(float(x) / 1e3, 2) for x in b[:, 0]],
            "binned_q_ml_s": [round(float(x) * 1e6, 1) for x in b[:, 1]],
        }
        print(br, {k: v for k, v in res[br].items() if not k.startswith("binned")})
    _save("curve", res)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("closing")
    sub.add_parser("curve")
    a = ap.parse_args()
    {"closing": closing, "curve": curve}[a.cmd](a)


if __name__ == "__main__":
    main()
