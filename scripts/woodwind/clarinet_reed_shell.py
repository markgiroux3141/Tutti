# ruff: noqa: E501  (the tables' prints)
"""The clarinet's reed as a shell on the mouthpiece's curved lay (docs/woodwind/
CLARINET_DEEP_REED_PLAN.md, the quick test: C-010 on).

**No new engine.** A single reed closing on a rigid lay is one half of a symmetric double reed: the
mirror plane of ``reed_shell.Pair``'s symmetric part is the lay. So the blade's "rise" is the gap
between the reed's flat underside and the lay, its two lips (one a side, alike) are the one lower
lip and its mirror image, and the contact on the mid-plane is the contact on the lay. What a
clarinet needs beyond the oboe's reed, all by subclassing (``reed_shell.py`` and ``shell_reed.py``
are not edited):

- the reed is flat: the shell's rest shape is its own thickness (``LayBlade.z_mid``), the gap is
  only the contact's and the flow's (``LayBlade.z_inner``);
- the reed's edges are free (``fixed_edges=("wire",)``) and bear on the lay's side rails along the
  facing: ``ShellReed.band_contact`` with the rails' vertices every ``ROW_M`` (the contact's
  collocation points; the window between the rails is open, ``WINDOW_M`` deep); the tip row bears
  on the tip rail;
- the mirror image is exact only if nothing moves both "blades" the same way: the antisymmetric
  part is a copy ``ANTI_STIFF`` x stiffer (numerics: its modes leave the band);
- the air enters at the tip and along both side rails ahead of the lip: ``LayReed`` adds the side
  slits to the rows the flow's area is summed over (the engine's area is 2 x sum(w gap): the
  weights are halved here, one reed, not two).

The reed and the lay: Avanzini & van Walstijn 2004 (Acta Acustica 90, 537-547) Table I and
Eqs. 18-19, a Rico Plasticover on a Bundy mouthpiece (``scripts/woodwind/reed_lip_bar.py``
replicates their bar): 34 mm of reed from the ligature, 13 mm wide, 500 kg/m^3, 5.6 GPa (their
tuned value), the lay flat for 9 mm and then curved to 1.26 mm at the tip. Here the reed is
clamped where the lay leaves it (25 mm from the tip: on the flat part it lies on the table). The
thickness is theirs, uniform across (a bar's effective thickness). Across the grain: 0.1 / 3.1 of
the modulus along it (Ukshini & Dirckx 2020 Table 2, wet clarinet reeds, web:
https://pmc.ncbi.nlm.nih.gov/articles/PMC7602428/).

The check: Dalmont, Gilbert & Ollivier 2003 Fig. 8 (a Plasticover No. 3 on a Vandoren B40, the tip
0.6 mm open under the lip; data/datasheets/dalmont_2003_fig8.csv): the opening H and the flow U
against the pressure difference. The lip's height is set for their 0.6 mm; the thickness's scale
and the flow's coefficient are fitted (``fit``), the curves' shapes are then the check.

    uv run python scripts/woodwind/clarinet_reed_shell.py modes
    uv run python scripts/woodwind/clarinet_reed_shell.py static [--lip 12] [--scale 1.0]
    uv run python scripts/woodwind/clarinet_reed_shell.py fit

Writes reports/woodwind/clarinet/deep_reed/reed/ (static.json, fit.json).
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import sys
import time
from functools import cached_property
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.woodwind.air import RHO  # noqa: E402
from tutti.woodwind.depth.reed_shell import Blade, Lip, Pair, Shell  # noqa: E402
from tutti.woodwind.depth.shell_reed import ShellReed  # noqa: E402

OUT = ROOT / "reports/woodwind/clarinet/deep_reed/reed"
FIG8 = ROOT / "data/datasheets/dalmont_2003_fig8.csv"

# Avanzini & van Walstijn 2004 Table I (M: measured, C: tuned in their simulations)
REED_M = 34e-3  # the reed's free length from the ligature (M)
WIDTH_M = 13e-3  # (M)
CANE_RHO = 500.0  # kg/m^3 (M)
E_LONG_PA = 5.6e9  # (C)
LAY_FLAT_M = 9e-3  # the lay's flat part from the ligature (M)
LENGTH_M = REED_M - LAY_FLAT_M  # the blade here: from the tip to where the lay leaves the reed
E_RATIO = 0.1 / 3.1  # Ukshini & Dirckx 2020 Table 2
# The side rails' width and the rows of contact points along them. provisional: model knowledge
# (a clarinet mouthpiece's side rails are 1-2 mm wide); the rows: numerics (the reed is stiff
# over 2 mm everywhere but its last millimetre, which bears on the tip rail).
RAIL_M = 1.5e-3
ROW_M = 2e-3
WINDOW_M = 5e-3  # the chamber under the reed between the rails: never reached (numerics)
BAND_MAX_M = 2e-3  # ShellReed's band test: a gap under this is a contact point (the lay's 1.26 mm)
ANTI_STIFF = 1e4
GRID = (26, 7)  # 1 mm rows, the rails' two columns and five across the window
# The lip: a cylinder across the reed over a cushion. Radius provisional: model knowledge (a lip
# rolled over the lower teeth); the cushion Gazengel et al. 2007 Table 1's medium human lip
# (55 um/N, measured on a clarinet reed) over the contact, ~9 mm x 13 mm (Avanzini & van Walstijn's
# segment): 1 / (55e-6 x 117e-6) = 1.55e8 Pa/m.
LIP_R_M = 5e-3
LIP_K_PA_M = 1.55e8
LIP_X_MM = 12.0  # the lip's line from the tip (Avanzini & van Walstijn Table I: 22 mm from the
# ligature, M)
SIDE_TO_MM = 7.5  # the side slits are open to the mouth up to the lip's front edge (their
# segment's: 12 - 9 / 2 mm from the tip)


def avw_thickness(x_clamp_m: np.ndarray) -> np.ndarray:
    """Eq. 19: the Plasticover's effective thickness (m), x from the ligature."""
    x = np.asarray(x_clamp_m, float)
    return 2.2633e-3 - 4.9483e-2 * x - 4.444 * x**2 + 2.0126e2 * x**3 - 2.4385e3 * x**4


def avw_lay(x_clamp_m: np.ndarray) -> np.ndarray:
    """Eq. 18: the Bundy mouthpiece's lay (m) under the reed, flat to LAY_FLAT_M."""
    d = np.clip(np.asarray(x_clamp_m, float) - LAY_FLAT_M, 0.0, None)
    return 1.6181 * d**2 + 1.8604 * d**3 + 5.5077e2 * d**4


@dataclasses.dataclass(frozen=True)
class LayBlade(Blade):
    """A flat reed over a curved lay. ``z_inner`` is the gap to whatever the reed can touch (the
    lay under the tip row and under the rails' contact rows, the window's floor elsewhere);
    ``z_mid`` the flat reed's own mid-surface."""

    lay_scale: float = 1.0  # the lay's curve x this (a more open or closer facing)
    # The edges' thickness over the centre line's (1: the bar's, uniform across). A cut reed
    # thins toward its edges; the centre line is raised so that the mean of t^3 across (the bar's
    # bending stiffness) stays Eq. 19's.
    edge_share: float = 1.0

    def gap(self, x: np.ndarray) -> np.ndarray:
        return self.lay_scale * avw_lay(REED_M - np.asarray(x, float))

    def thickness(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        x = np.atleast_1d(np.asarray(x, float))
        if self.thick_const_m > 0:
            return np.full(x.size, self.thick_const_m)
        t = avw_thickness(REED_M - x) * self.thick_scale
        if self.edge_share >= 1.0:
            return t
        e = 1.0 - self.edge_share
        eta = np.clip(np.atleast_1d(np.asarray(y, float)) / self.half_width(x), -1, 1)
        u = np.linspace(0.0, 1.0, 201)
        keep = float(np.mean((1 - e * u**2) ** 3)) ** (-1 / 3)
        return t * keep * (1 - e * eta**2)

    def z_inner(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        g = self.gap(x)
        on_rail = np.abs(y) >= self.half_width(x) - 1e-9
        on_row = np.abs(x / ROW_M - np.round(x / ROW_M)) < 1e-6
        return np.where((x < 1e-9) | (on_rail & on_row), g, g + WINDOW_M)

    def z_mid(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        return 0.5 * self.thickness(x, y)


class LayShell(Shell):
    """``Shell`` with the lip on the flat reed's own outer face (the base's is the gap plus the
    thickness, right for a double reed's arched blade)."""

    @cached_property
    def _w_gp(self) -> dict:
        g = dict(Shell._w_gp.func(self))
        g["z_out"] = self.blade.thickness(g["x"], g["y"])
        return g


def blade(thick_scale: float = 1.0, lay_scale: float = 1.0, **kw) -> LayBlade:
    base = {"length_m": LENGTH_M, "tip_w_m": WIDTH_M, "wire_w_m": WIDTH_M, "a_tip_m": 0.0,
            "e_long_pa": E_LONG_PA, "e_ratio": E_RATIO, "rho": CANE_RHO, "seam_m": RAIL_M,
            "seam_slope": BAND_MAX_M / RAIL_M, "thick_scale": thick_scale,
            "lay_scale": lay_scale}  # fmt: skip
    return LayBlade(**(base | kw))


def pair(bl: LayBlade, grid: tuple[int, int] = GRID) -> Pair:
    """The reed and its mirror image in the lay: the symmetric part is the reed; the
    antisymmetric part a stiff copy that takes no part."""
    kw = {"fixed_edges": ("wire",), "seam_rows": 1}
    stiff = dataclasses.replace(bl, e_long_pa=bl.e_long_pa * ANTI_STIFF)
    return Pair(LayShell(bl, *grid, **kw), LayShell(stiff, *grid, anti=True, **kw))


def lips_at(x_l_m: float, z: float, k_lip: float = LIP_K_PA_M) -> list:
    """The lower lip and its mirror image."""
    return [(Lip(x_l_m, LIP_R_M, k_lip, 1), z), (Lip(x_l_m, LIP_R_M, k_lip, -1), z)]


def side_rows(s: Shell, to_m: float) -> tuple[np.ndarray, np.ndarray]:
    """The rails' vertices ahead of ``to_m`` (both rails, the tip row's corners left out) and
    each one's length of side slit (trapezoid along the rail, to the tip and to ``to_m``)."""
    edge = (s.vx_j == 0) | (s.vx_j == s.ny - 1)
    xs = np.unique(s.pts[edge & (s.vx_i > 0), 0])
    xs = xs[(xs <= to_m + 1e-9) & (np.abs(xs / ROW_M - np.round(xs / ROW_M)) < 1e-6)]
    if xs.size == 0:
        return np.zeros(0, int), np.zeros(0)
    knots = np.concatenate([[0.0], xs, [to_m]])
    w = 0.5 * (knots[2:] - knots[:-2])  # each row's share; the tip's own half is the tip row's
    w[0] += 0.5 * (knots[1] - knots[0])
    idx, wt = [], []
    for x, wi in zip(xs, w, strict=True):
        for v in np.flatnonzero(edge & np.isclose(s.pts[:, 0], x)):
            idx.append(int(v))
            wt.append(float(wi))
    return np.array(idx), np.array(wt)


def inlet_area(s: Shell, ds: np.ndarray, to_m: float) -> tuple[float, float, float]:
    """(the tip slit's area, both side slits', the tip's opening at the centre) for a static
    state ``ds`` (the symmetric part)."""
    t = s.tip_row
    gap = np.maximum(s.rest_gap_half[t] + ds[t], 0.0)
    tip = float(np.trapezoid(gap, s.pts[t, 1]))
    idx, wt = side_rows(s, to_m)
    side = float(np.sum(wt * np.maximum(s.rest_gap_half[idx] + ds[idx], 0.0))) if idx.size else 0.0
    return tip, side, float(gap[gap.size // 2])


def set_opening(
    pr: Pair, x_l_m: float, h0_m: float, k_lip: float = LIP_K_PA_M
) -> tuple[float, dict]:
    """The lip's height for a tip opening ``h0_m`` at rest: (z, the rest state)."""
    s = pr.sym
    f0 = np.zeros(s.ndof)
    z0 = s.lip_touch(Lip(x_l_m, LIP_R_M, k_lip, 1))
    tc = s.tip_centre

    def at(depth, st=None):
        st = pr.solve(f0, lips_at(x_l_m, z0 - depth, k_lip), st)
        return st, s.rest_gap_half[tc] + st["ds"][tc] - h0_m

    lo, hi = 0.0, 3e-3
    st_lo, r_lo = at(lo)
    if r_lo < 0:
        raise ValueError("the bare reed's tip is already under the opening asked")
    st = st_lo
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        st, r = at(mid, st_lo)
        if abs(r) < 1e-8:
            break
        if r > 0:
            lo, st_lo = mid, st
        else:
            hi = mid
    return z0 - mid, st


def set_force(
    pr: Pair, x_l_m: float, force_n: float, k_lip: float = LIP_K_PA_M
) -> tuple[float, dict]:
    """The lip's height whose force at rest is ``force_n``: (z, the rest state)."""
    s = pr.sym
    f0 = np.zeros(s.ndof)
    z0 = s.lip_touch(Lip(x_l_m, LIP_R_M, k_lip, 1))
    lo, hi = 0.0, 3e-3
    st_lo = None
    st = None
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        st = pr.solve(f0, lips_at(x_l_m, z0 - mid, k_lip), st_lo)
        r = st["lip_n"][0] - force_n
        if abs(r) < 1e-5 * max(force_n, 1e-3):
            break
        if r < 0:
            lo, st_lo = mid, st
        else:
            hi = mid
    return z0 - mid, st


def static_curve(pr: Pair, lips: list, ps: np.ndarray, to_m: float, st: dict | None = None) -> dict:
    """The reed under the lip and a pressure difference stepped up (the whole outer face, as in
    an artificial mouth's box): the tip's opening, the slits' areas, the lip's force."""
    s = pr.sym
    unit = s.pressure_load()
    rows = {"dp_pa": [], "h_m": [], "tip_m2": [], "side_m2": [], "lip_n": [], "touch": []}
    for p in ps:
        st = pr.solve(p * unit, lips, st)
        tip, side, h = inlet_area(s, st["ds"], to_m)
        rows["dp_pa"].append(float(p))
        rows["h_m"].append(h)
        rows["tip_m2"].append(tip)
        rows["side_m2"].append(side)
        rows["lip_n"].append(float(st["lip_n"][0]))
        rows["touch"].append(int(st["act"].sum()))
    return rows


def fig8() -> dict:
    """Dalmont 2003 Fig. 8: per branch the opening H (m) and the flow U (m^3/s) against dp."""
    out: dict = {}
    with FIG8.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = out.setdefault(r["branch"], {}).setdefault(r["quantity"], ([], []))
            d[0].append(float(r["dp_pa"]))
            d[1].append(float(r["value_si"]))
    return {b: {q: (np.array(v[0]), np.array(v[1])) for q, v in d.items()} for b, d in out.items()}


def flow(area_m2: np.ndarray, dp_pa: np.ndarray, coef: float = 1.0) -> np.ndarray:
    return coef * np.asarray(area_m2) * np.sqrt(2 * np.maximum(np.asarray(dp_pa), 0.0) / RHO)


P_LADDER = np.arange(0.0, 8001.0, 250.0)
FIT_PA = (500.0, 6000.0)  # the flow's coefficient and its miss are taken over the playing range


def compare(rows: dict, coef: float | None = None) -> dict:
    """Against Fig. 8's two branches' mean: the opening's rms miss (um) and the flow's (after the
    best coefficient, or ``coef``), the pressure that shuts the tip, the largest flow's place."""
    ref = fig8()
    dp = np.array(rows["dp_pa"])
    h = np.array(rows["h_m"])
    area = np.array(rows["tip_m2"]) + np.array(rows["side_m2"])
    hm = np.mean([np.interp(dp, *ref[b]["H"]) for b in ref], axis=0)
    um = np.mean([np.interp(dp, *ref[b]["U"]) for b in ref], axis=0)
    u1 = flow(area, dp)
    fit = (dp >= FIT_PA[0]) & (dp <= FIT_PA[1])
    c = (
        float(np.sum(u1[fit] * um[fit]) / max(np.sum(u1[fit] ** 2), 1e-30))
        if coef is None
        else coef
    )
    shut = next((float(p) for p, v in zip(dp, h, strict=True) if v < 0.02 * h[0]), None)
    shut_ref = next((float(p) for p, v in zip(dp, hm, strict=True) if v < 0.02 * hm[0]), None)
    return {"coef": c, "h_rms_um": float(np.sqrt(np.mean((h - hm) ** 2)) * 1e6),
            "u_rms_cm3_s": float(np.sqrt(np.mean((c * u1[fit] - um[fit]) ** 2)) * 1e6),
            "u_max_cm3_s": float((c * u1).max() * 1e6), "u_max_ref_cm3_s": float(um.max() * 1e6),
            "p_at_max_pa": float(dp[np.argmax(u1)]), "p_at_max_ref_pa": float(dp[np.argmax(um)]),
            "shut_pa": shut, "shut_ref_pa": shut_ref,
            "table": [(float(p), float(a * 1e3), float(b * 1e3), float(c * u * 1e6), float(v * 1e6))
                      for p, a, b, u, v in zip(dp, h, hm, u1, um, strict=True)]}  # fmt: skip


def static(lip_mm: float, scale: float, lay_scale: float, h0_mm: float, grid) -> dict:
    t0 = time.perf_counter()
    pr = pair(blade(scale, lay_scale), grid)
    s = pr.sym
    bare = s.rest_gap_half[s.tip_centre]
    z, st = set_opening(pr, lip_mm * 1e-3, h0_mm * 1e-3)
    rows = static_curve(pr, lips_at(lip_mm * 1e-3, z), P_LADDER, SIDE_TO_MM * 1e-3, st)
    cmp_ = compare(rows)
    print(
        f"lip {lip_mm} mm, thickness x {scale}, lay x {lay_scale}: the bare tip {bare * 1e3:.2f} mm, "
        f"under the lip {h0_mm} mm at {rows['lip_n'][0]:.2f} N ({time.perf_counter() - t0:.0f} s)"
    )
    print(" dp kPa | H mm  (Dalmont) | U cm3/s (Dalmont) | tip, side mm2 | lip N | touching")
    for (p, h, hm, u, um), tip, side, f, n in zip(cmp_["table"], rows["tip_m2"], rows["side_m2"],
                                                  rows["lip_n"], rows["touch"], strict=True):  # fmt: skip
        print(
            f" {p / 1e3:5.2f}  | {h:.3f} ({hm:.3f})  | {u:6.1f}  ({um:6.1f})  | {tip * 1e6:5.2f} "
            f"{side * 1e6:5.2f}  | {f:5.2f} | {n}"
        )
    print(
        f"flow coefficient {cmp_['coef']:.2f}; H rms {cmp_['h_rms_um']:.0f} um, U rms "
        f"{cmp_['u_rms_cm3_s']:.0f} cm3/s; shut at {cmp_['shut_pa']} Pa (Dalmont {cmp_['shut_ref_pa']})"
    )
    return {
        "lip_mm": lip_mm,
        "thick_scale": scale,
        "lay_scale": lay_scale,
        "h0_mm": h0_mm,
        "grid": list(grid),
        "rows": rows,
        "compare": cmp_,
    }


def modes(grid) -> None:
    pr = pair(blade(), grid)
    s = pr.sym
    w, _ = s.modes(8)
    print("the bare reed's modes, Hz:", " ".join(f"{v:.0f}" for v in np.asarray(w)))
    print(
        f"the tip {s.blade.thickness(np.array([0.0]), np.array([0.0]))[0] * 1e3:.3f} mm thick, the "
        f"clamp {s.blade.thickness(np.array([LENGTH_M]), np.array([0.0]))[0] * 1e3:.2f} mm; the lay "
        f"{s.blade.gap(np.array([0.0]))[0] * 1e3:.3f} mm at the tip"
    )


class LayReed(ShellReed):
    """``ShellReed`` for one reed on a lay: the rails' contact (``band_contact``), and the flow's
    area over the tip row and the side slits ahead of ``side_to_m`` (one reed: the engine's
    2 x sum(w gap) with the weights halved)."""

    side_to_m: float = SIDE_TO_MM * 1e-3

    def _build(self) -> None:
        super()._build()
        s = self.pair.sym
        nt = self._nt
        idx, wt = side_rows(s, self.side_to_m)
        self.n_tip_row = nt
        self.p_tip = np.vstack([self.p_tip, self.phi_s[idx]]) if idx.size else self.p_tip
        ds0 = self.rest["ds"]
        self.tip_rest = np.concatenate([self.tip_rest, s.rest_gap_half[idx] + ds0[idx]])
        self.tip_w = 0.5 * np.concatenate([self.tip_w, wt])
        self._nt = nt + idx.size
        self._out = np.vstack([self.p_tip, self.vol_r[None, :], self.p_c])
        # one reed sweeps half of what the pair does
        self.vol_r = 0.5 * self.vol_r
        self._out[self._nt] = self.vol_r
        self.area_rest = float(2 * np.sum(self.tip_w * np.maximum(self.tip_rest, 0.0)))
        self.flow_area_rest = self.area_rest
        self.area_r = 2 * (self.tip_w * (self.tip_rest > 0)) @ self.p_tip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("modes", "static", "fit"))
    ap.add_argument("--lip", type=float, default=LIP_X_MM)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--lay", type=float, default=1.0)
    ap.add_argument("--h0", type=float, default=0.6)
    ap.add_argument("--grid", nargs=2, type=int, default=list(GRID))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    grid = tuple(a.grid)
    if a.cmd == "modes":
        modes(grid)
    elif a.cmd == "static":
        r = static(a.lip, a.scale, a.lay, a.h0, grid)
        (OUT / "static.json").write_text(json.dumps(r, indent=1), encoding="utf-8", newline="\n")
    else:
        rows = []
        for lip in (8.0, 10.0, 12.0, 14.0):
            for scale in (0.8, 0.9, 1.0, 1.1):
                try:
                    r = static(lip, scale, a.lay, a.h0, grid)
                except (ValueError, RuntimeError) as exc:
                    print(lip, scale, repr(exc))
                    continue
                rows.append({k: v for k, v in r.items() if k != "rows"})
        (OUT / "fit.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
        print("lip mm  scale | coef | H rms um | U rms cm3/s | shut Pa")
        for r in rows:
            c = r["compare"]
            print(
                f" {r['lip_mm']:5.1f}  {r['thick_scale']:.2f} | {c['coef']:.2f} | {c['h_rms_um']:6.0f}   | "
                f"{c['u_rms_cm3_s']:6.0f}      | {c['shut_pa']}"
            )


if __name__ == "__main__":
    main()
