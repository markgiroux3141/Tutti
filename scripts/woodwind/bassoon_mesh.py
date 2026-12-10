"""The deep reed on a finer mesh (the user, 2026-12-10: "let's do the work to test all our new
hypothesis about the reed including the finer mesh").

The shell's grid is 27 x 15 (``bassoon_reed_seam.GRID``): across the tip, 15 vertices, the seam
band's two rows each side at 0.225 mm and the inner 10 intervals ~1.35 mm, so the corner zone
closes as one element and the slit's area falls in steps. Does a finer grid make the closing
progressive (the corners before the middle, over a fraction of a millisecond) and the flow darker
above 1.4 kHz? Unknown before running: the tip's motion was self-similar to the rest lens at 27 x 15
(soft_seal/ profile, LEDGER B-182), which a finer grid may keep.

    fit:  the seam reed (0.45 mm / 0.09 / p 1) refitted at the grid (E along from the 1306 Hz mode,
          the thickness from F(0.25 mm) at 10.75 mm, as bassoon_reed_seam.py full --refit), its
          checks (V1, Fig. 4.12, V3, V4); needs rig2.json's row at the grid
          (bassoon_reed_shell.py rig2 --grid nx ny --ratios 0.2533 --geoms selmer --k-lip 1e8).
    play: bassoon_soft_seal.one's bare reed (bassoon_shell_play.one on the onset rig's reed),
          built at the grid with the refit's E and thickness; per run the tip's profile (each
          vertex's touching share, its first touch re the centre's closing) and the flow's bands.

    uv run python scripts/woodwind/bassoon_mesh.py fit --grid 27 31
    uv run python scripts/woodwind/bassoon_mesh.py play --grid 27 31 --jobs 10
    uv run python scripts/woodwind/bassoon_mesh.py show

Writes reports/woodwind/bassoon/mesh/mesh.json ({"fit": {grid: ...}, "rows": [...]}).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/mesh"
PATH = OUT / "mesh.json"
NOTES = ("C2", "E2", "G2", "C3", "D3")
DYNS = ("pp", "ff")
SEAM = (0.45, 0.09, 1.0)  # mm, slope, power: the seam reed (LEDGER B-153 ff.)


def _load() -> dict:
    return (
        json.loads(PATH.read_text(encoding="utf-8")) if PATH.exists() else {"fit": {}, "rows": []}
    )


def _save(d: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")


def gkey(grid) -> str:
    return f"{grid[0]}x{grid[1]}"


def fit(grid: tuple[int, int]) -> dict:
    import bassoon_reed_seam as seam

    seam.GRID = tuple(grid)
    t0 = time.perf_counter()
    bl = dataclasses.replace(seam.rig2_blade(), seam_m=SEAM[0] * 1e-3, seam_slope=SEAM[1],
                             seam_power=SEAM[2])  # fmt: skip
    bl = seam.refit(bl)
    r = seam.full(bl)
    r["blade"] = {"seam_mm": SEAM[0], "slope": SEAM[1], "power": SEAM[2], "refit": True,
                  "e_long_gpa": bl.e_long_pa / 1e9, "thick_scale": bl.thick_scale,
                  "k_lip_pa_m": seam.K_LIP, "grid": list(grid)}  # fmt: skip
    seam.show_full(f"seam {SEAM} refit at {gkey(grid)}", r)
    r["elapsed_s"] = time.perf_counter() - t0
    return r


class Log:
    """The reed, its tip vertices' gaps and contacts logged per tube step."""

    def __init__(self, reed):
        self.reed = reed
        self.gaps, self.act = [], []

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()

    def step(self, dp: float, tongue: float = 0.0):
        out = self.reed.step(dp, tongue)
        self.gaps.append(np.array(self.reed.tip_w_now, np.float32))
        a = np.zeros(len(self.reed.tip_w_now), bool)
        a[self.reed.c_idx] = self.reed.active[: self.reed.n_tip_c]
        self.act.append(a)
        return out


def profile(w: Log, fs: float) -> dict:
    """Over the last 0.8 s: per tip vertex (y from the centre) its touching share and its first
    touch re the centre's closing (median ms, - = before), and the slit area's closing time (90 to
    10 % of its swing, median ms)."""
    n = int(0.8 * fs)
    g = np.asarray(w.gaps[-n:], float)
    act = np.asarray(w.act[-n:], bool)
    y = np.asarray(w.reed.tip_y, float)
    yc = y - y.mean()
    ic = int(np.argmin(np.abs(yc)))
    gc = g[:, ic]
    thr = gc.min() + 0.2 * (gc.max() - gc.min())
    dn = np.flatnonzero((gc[1:] < thr) & (gc[:-1] >= thr))
    out = []
    for j in range(len(y)):
        lags = []
        for k in dn:
            lo = max(k - 400, 0)
            seg = act[lo : k + 400, j]
            on = np.flatnonzero(seg[1:] & ~seg[:-1])
            if on.size:
                lags.append((on[0] + lo - k) / fs * 1e3)
        out.append({"y_mm": float(yc[j] * 1e3), "touch": float(act[:, j].mean()),
                    "swing_um": float((g[:, j].max() - g[:, j].min()) * 1e6),
                    "lag_ms": float(np.median(lags)) if lags else None})  # fmt: skip
    tw = np.asarray(w.reed.tip_w, float)
    area = 2 * (np.maximum(g, 0) @ tw)
    hi, lo_ = area.min() + 0.9 * np.ptp(area), area.min() + 0.1 * np.ptp(area)
    falls = []
    for k in np.flatnonzero((area[1:] < hi) & (area[:-1] >= hi)):
        j = np.flatnonzero(area[k : k + 2000] < lo_)
        if j.size:
            falls.append(j[0] / fs * 1e3)
    return {"vertices": out, "close_90_10_ms": float(np.median(falls)) if falls else None}


def play_one(args: tuple) -> dict:
    note, dyn, grid, e_gpa, scale = args
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp
    import bassoon_soft_seal as ss

    from tutti.woodwind.air import FS_SIM

    got = {}
    orig = sp.build

    def build(force_n, seal, grid_=None, k_lip=1e8, var=None):
        w = Log(orig(force_n, seal, tuple(grid), k_lip, var))
        got["w"] = w
        return w

    sp.build = build
    if e_gpa is not None:
        so.SEAM = dict(so.SEAM, e_long_gpa=e_gpa, thick_scale=scale)
    try:
        row = ss.one((note, dyn, "bare"))
    finally:
        sp.build = orig
    row["grid"] = list(grid)
    row["variant"] = f"mesh{gkey(grid)}"
    w = got.get("w")
    if w is not None and w.gaps:
        row["profile"] = profile(w, FS_SIM)
        np.savez_compressed(
            OUT / f"profile_{gkey(grid)}_{note}_{dyn}.npz",
            gaps=np.asarray(w.gaps[-int(0.8 * FS_SIM) :], np.float32),
            y=np.asarray(w.reed.tip_y),
            rest=np.asarray(w.reed.tip_rest),
        )
    return row


def _ms(x) -> str:
    return "-" if x is None else f"{x:+.2f}"


def show(d: dict) -> None:
    for k, f in d.get("fit", {}).items():
        b = f["blade"]
        print(f"fit {k}: E {b['e_long_gpa']:.3f} GPa, thick x {b['thick_scale']:.4f}, mode "
              f"{f['mode_hz']:.0f} Hz, F(0.25) {f['f_drop_n']:.3f} N")  # fmt: skip
    rows = d.get("rows", [])
    if not rows:
        return
    import bassoon_soft_seal as ss

    ss.show(rows)
    print("\nthe tip's closing: slit area 90-10 % (ms) | per vertex y mm: touching share / first "
          "touch re the centre's closing (ms)")  # fmt: skip
    for r in rows:
        p = r.get("profile")
        if not p:
            continue
        half = [v for v in p["vertices"] if v["y_mm"] >= -1e-6]
        cl = p["close_90_10_ms"]
        print(f"{r['note']:4} {r['dyn']} {r['variant']:11} | "
              f"{'-' if cl is None else f'{cl:.3f}'} | " + "  ".join(
                  f"{v['y_mm']:.1f}:{v['touch']:.2f}/"
                  + _ms(v["lag_ms"]) for v in half))  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["fit", "play", "show"])
    ap.add_argument("--grid", type=int, nargs=2, default=(27, 31))
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--dyns", nargs="+", default=list(DYNS))
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    d = _load()
    grid = tuple(a.grid)
    if a.cmd == "show":
        show(d)
        return
    if a.cmd == "fit":
        d["fit"][gkey(grid)] = fit(grid)
        _save(d)
        return
    if grid == (27, 15):
        e = sc = None  # the onset rig's own (so.SEAM)
    else:
        b = d["fit"][gkey(grid)]["blade"]
        e, sc = b["e_long_gpa"], b["thick_scale"]
    tasks = [(n, dy, grid, e, sc) for n in a.notes for dy in a.dyns]
    t0 = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(play_one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    done = {(r["note"], r["dyn"], r["variant"]) for r in rows}
    d["rows"] = [r for r in d["rows"] if (r["note"], r["dyn"], r["variant"]) not in done] + rows
    _save(d)
    show(d)


if __name__ == "__main__":
    main()
