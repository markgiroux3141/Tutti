"""The harp's sound: its body's modes radiating to a microphone (HP4).

docs/strings/HARP_PLAN.md "Radiation"; the options and the user's choice (B, then C) are in
reports/strings/harp/hp4/README.md.

**The sources.** Each body mode moves air through (``body.BodyModes.rad_volume``):
- the board, in ``N_PATCH_ALONG`` x ``N_PATCH_ACROSS`` patches (one row per air cell, 1.9 cm, a
  seventh of a wavelength at the Ritz reach; ten equal shares of the width). A patch's volume is
  its share of the mode's outward displacement, so the board's modes with nodes along or across
  it cancel only as much as their patches do (HP2's 14 full-width strips cancelled every mode
  with a node on the centre line, and so the strings' sideways polarization too);
- the five holes (the air's volume through each);
- HP2's 14 strips, used by the statistical modes only (above the Ritz reach, 2.5 kHz), whose
  volumes are drawn per strip.

**The transfer.** The pressure at a microphone per unit volume acceleration of a source, over
rho: g. The sound is p = rho s^2 sum_m T_m(s) X_m(s), with T_m = sum_i V_mi g_i and X_m the
modal displacement. Two kinds:
- ``'free'``: every source a monopole in free field, g = e^{-jkr} / (4 pi r) (option B);
- ``'box'``: the soundbox as a rigid body (option C). g is the Neumann Green's function of the
  box: by reciprocity the box's surface pressure when a unit point source sits at the
  microphone (``tutti.acoustics.bem3d``; a source is the area-weighted mean over its panels).
  The box is the HP2 air model's shape (a half-ellipse section as wide as the board, its depth
  set by the 0.029 m^3 of air, flat ends); the neck, the pillar and the base are not in it.
  Above ``F_BEM_HZ`` the BEM gives way, over ``F_BLEND_HZ``-``F_BEM_HZ``, to its high-frequency
  limit: each panel radiates into its own half space, 2 e^{-jkr} / (4 pi r) where the microphone
  is in front of it and nothing behind.

T_m is computed on a ``DF_GRID_HZ`` grid with the propagation delay to the box's middle taken
out (what remains is smooth: the sources' path differences are under a metre), and
interpolated to each FFT bin.

**The placement** (the config's ``radiation``): the board tilted ``tilt_deg`` from vertical,
its bass end ``base_height_m`` above the floor, leaning back toward the player as it rises.
World coordinates: X horizontal toward the board's side (the audience), Y up, Z across (the
board's y). The microphones are placed around the vertical axis through the box's middle.
"""

from __future__ import annotations

import ast
import hashlib
import math
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import numpy as np

from tutti.acoustics import bem3d
from tutti.core.common import rng
from tutti.strings.harp import body as hb
from tutti.strings.harp import strings as hs

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "cache" / "harp" / "radiation"  # git-ignored
F_BEM_HZ = 2500.0  # the BEM's reach (panels <= 1.9 cm along, ~4 cm across at the widest)
F_BLEND_HZ = 2000.0
F_BEM_LO_HZ = 20.0  # below, the BEM's ratio to free field at 20 Hz
DF_GRID_HZ = 10.0
N_AROUND = 18  # panels round the box's back
N_RINGS = 4  # rings on each end cap
N_CHIEF = 40
N_SRC_PATCH = hb.N_PATCH_ALONG * hb.N_PATCH_ACROSS
N_HOLES = 5
N_SRC_BACK = hb.N_PATCH_ALONG * N_AROUND  # the shell's panels: the back's, one to one
assert N_AROUND == hb.SHELL_AROUND


# --- the placement ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Placement:
    tilt_deg: float
    base_height_m: float

    @staticmethod
    def from_config() -> Placement:
        r = hs.load()["radiation"]
        return Placement(r["tilt_deg"], r["base_height_m"])

    @property
    def axes(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The board's x (along, up), y (across) and z (its outward normal) in world coordinates."""
        t = math.radians(self.tilt_deg)
        return (
            np.array([-math.sin(t), math.cos(t), 0.0]),
            np.array([0.0, 0.0, 1.0]),
            np.array([math.cos(t), math.sin(t), 0.0]),
        )

    @property
    def origin(self) -> np.ndarray:
        return np.array([0.0, self.base_height_m, 0.0])

    def to_world(self, p: np.ndarray) -> np.ndarray:
        u, l_, n = self.axes
        p = np.atleast_2d(p)
        return self.origin + p[:, :1] * u + p[:, 1:2] * l_ + p[:, 2:3] * n

    def to_board(self, w: np.ndarray) -> np.ndarray:
        u, l_, n = self.axes
        d = np.atleast_2d(w) - self.origin
        return np.stack([d @ u, d @ l_, d @ n], axis=1)

    def floor_image(self, w: np.ndarray) -> np.ndarray:
        return np.atleast_2d(w) * np.array([1.0, -1.0, 1.0])


@dataclass(frozen=True)
class Box:
    """The soundbox's shape: the board's trapezoid, a half-ellipse section (depth ratio x width)."""

    length_m: float
    w0: float
    w1: float
    depth_ratio: float

    def half_width(self, x):
        return 0.5 * (self.w0 + (self.w1 - self.w0) * np.asarray(x) / self.length_m)

    def depth(self, x):
        return self.depth_ratio * 2 * self.half_width(x)

    @property
    def middle(self) -> np.ndarray:
        """The box's middle, in board coordinates: halfway along, halfway down its depth."""
        x = 0.5 * self.length_m
        return np.array([x, 0.0, -0.5 * float(self.depth(x))])


@cache
def box() -> Box:
    """As ``body.system`` builds the air: the section's depth / width ratio from the air volume,
    by the midpoint rule on the air model's cells."""
    geo = hb.geometry(hb.Free.from_config())
    cfg = hs.load()["body"]["box"]
    n = hb.Options().n_cells
    edges = np.linspace(0.0, geo.length_m, n + 1)
    xc = 0.5 * (edges[:-1] + edges[1:])
    w_c = 2 * geo.half_width(xc)
    ratio = cfg["air_volume_m3"] / np.sum(math.pi * w_c**2 / 4 * np.diff(edges))
    return Box(geo.length_m, geo.w0, geo.w1, float(ratio))


def mic(
    distance_m: float, height_m: float, azimuth_deg: float = 0.0, place: Placement | None = None
) -> np.ndarray:
    """A microphone in world coordinates: ``distance_m`` from the vertical axis through the box's
    middle, ``height_m`` above the floor, ``azimuth_deg`` from the front (the board's side) toward
    +Z."""
    place = place or Placement.from_config()
    c = place.to_world(box().middle)[0]
    a = math.radians(azimuth_deg)
    return np.array([c[0] + distance_m * math.cos(a), height_m, distance_m * math.sin(a)])


def listening_mic() -> np.ndarray:
    m = hs.load()["radiation"]["listening_mic"]
    return mic(m["distance_m"], m["height_m"], m["azimuth_deg"])


# --- the mesh and the sources ------------------------------------------------------------------


def _arc_nodes(ratio: float, n: int) -> np.ndarray:
    """phi in [0, pi] at equal arc length round a half-ellipse (half-width 1/2, depth ratio): the
    section is self-similar along the box, so one set of nodes serves every x."""
    ph = np.linspace(0, math.pi, 2001)
    ds = np.hypot(0.5 * np.sin(ph), ratio * np.cos(ph))
    s = np.concatenate([[0.0], np.cumsum(0.5 * (ds[1:] + ds[:-1]) * np.diff(ph))])
    return np.interp(np.linspace(0, s[-1], n + 1), s, ph)


@cache
def mesh() -> bem3d.Mesh:
    """The box's surface in board coordinates: the board's panels first (in ``body.board_patches``'
    order, so panel k is patch k), then the back, then the two end caps. Tags 0 / 1 / 2."""
    bx = box()
    na, nc = hb.N_PATCH_ALONG, hb.N_PATCH_ACROSS
    xe = np.linspace(0.0, bx.length_m, na + 1)
    ue = np.linspace(-1.0, 1.0, nc + 1)
    ph = _arc_nodes(bx.depth_ratio, N_AROUND)

    def board_pt(x, u):
        return np.array([x, u * bx.half_width(x), 0.0])

    def back_pt(x, p, r=1.0):
        return np.array([x, r * bx.half_width(x) * math.cos(p), -r * bx.depth(x) * math.sin(p)])

    quads, tags = [], []
    for i in range(na):
        for j in range(nc):
            quads.append(
                [
                    board_pt(xe[i], ue[j]),
                    board_pt(xe[i + 1], ue[j]),
                    board_pt(xe[i + 1], ue[j + 1]),
                    board_pt(xe[i], ue[j + 1]),
                ]
            )
            tags.append(0)
    for i in range(na):
        for k in range(N_AROUND):
            quads.append(
                [
                    back_pt(xe[i], ph[k]),
                    back_pt(xe[i + 1], ph[k]),
                    back_pt(xe[i + 1], ph[k + 1]),
                    back_pt(xe[i], ph[k + 1]),
                ]
            )
            tags.append(1)
    re_ = np.linspace(0.0, 1.0, N_RINGS + 1)
    for x, flip in ((0.0, False), (bx.length_m, True)):
        for a in range(N_RINGS):
            for k in range(N_AROUND):
                q = [
                    back_pt(x, ph[k], re_[a]),
                    back_pt(x, ph[k], re_[a + 1]),
                    back_pt(x, ph[k + 1], re_[a + 1]),
                    back_pt(x, ph[k + 1], re_[a]),
                ]
                quads.append([q[0], q[3], q[2], q[1]] if flip else q)
                tags.append(2)
    return bem3d.Mesh(np.array(quads), np.array(tags))


@cache
def chief_points() -> np.ndarray:
    """Interior points for CHIEF, seeded, away from the walls."""
    bx = box()
    g = rng(0, "harp radiation chief")
    x = g.uniform(0.05, 0.95, N_CHIEF) * bx.length_m
    s = g.uniform(0.2, 0.7, N_CHIEF)
    p = g.uniform(0.3, math.pi - 0.3, N_CHIEF)
    return np.stack([x, s * bx.half_width(x) * np.cos(p), -s * bx.depth(x) * np.sin(p)], axis=1)


@cache
def source_weights(holes_area_scale: float = 1.0) -> np.ndarray:
    """(n_src, n_panel): each radiation source as an area-weighted set of panels, in
    ``BodyModes.rad_volume``'s order: the board's patches (its panels), the holes (the back's
    panels inside each hole's ellipse, its major axis along the box), HP2's strips (the board's
    panel rows in each). The shell's sources, which follow with the shell: ``shell_weights``."""
    m = mesh()
    cfg = hs.load()["body"]
    holes = cfg["holes"]
    area = m.area
    xc = m.centroid
    n_p = m.n
    w = np.zeros((N_SRC_PATCH + N_HOLES + hb.N_SRC, n_p))
    w[np.arange(N_SRC_PATCH), np.arange(N_SRC_PATCH)] = 1.0
    back = np.nonzero(m.tag == 1)[0]
    big_l = box().length_m
    sa = math.sqrt(holes_area_scale)
    if not hs.load()["radiation"]["hole_major_along_box"]:
        raise NotImplementedError("holes across the box")
    for i in range(N_HOLES):
        xh = holes["along"][i] * big_l
        a2, b2 = 0.5 * holes["major_m"][i] * sa, 0.5 * holes["minor_m"][i] * sa
        inside = ((xc[back, 0] - xh) / a2) ** 2 + (xc[back, 1] / b2) ** 2 <= 1.0
        sel = back[inside]
        if sel.size == 0:  # smaller than a panel: the nearest back panel on the centre line
            d = (xc[back, 0] - xh) ** 2 + xc[back, 1] ** 2
            sel = back[[int(np.argmin(d))]]
        w[N_SRC_PATCH + i, sel] = area[sel] / area[sel].sum()
    rows = np.arange(N_SRC_PATCH) // hb.N_PATCH_ACROSS
    for s, grp in enumerate(np.array_split(np.arange(hb.N_PATCH_ALONG), hb.N_SRC)):
        sel = np.nonzero(np.isin(rows, grp))[0]
        w[N_SRC_PATCH + N_HOLES + s, sel] = area[sel] / area[sel].sum()
    return w


@cache
def shell_weights() -> np.ndarray:
    """(n_src, n_panel): the shell's sources (``BodyModes.rad_volume`` after the rigid box's
    when the body has the shell): its back panels (the BEM's back panels, one to one), then its
    strips (the back's panel rows in each; the statistical modes')."""
    m = mesh()
    if not np.all(m.tag[N_SRC_PATCH : N_SRC_PATCH + N_SRC_BACK] == 1):
        raise ValueError("the back's panels must follow the board's in the mesh")
    w = np.zeros((N_SRC_BACK + hb.N_SRC, m.n))
    w[np.arange(N_SRC_BACK), N_SRC_PATCH + np.arange(N_SRC_BACK)] = 1.0
    back_rows = np.arange(N_SRC_BACK) // N_AROUND
    for s, grp in enumerate(np.array_split(np.arange(hb.N_PATCH_ALONG), hb.N_SRC)):
        sel = N_SRC_PATCH + np.nonzero(np.isin(back_rows, grp))[0]
        w[N_SRC_BACK + s, sel] = m.area[sel] / m.area[sel].sum()
    return w


# --- the transfer ------------------------------------------------------------------------------


def _code_digest(path: Path) -> bytes:
    """A module's syntax tree without its docstrings: the code, not its words or layout (so a
    comment or a docstring edit keeps the cache)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(body, list)
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            body.pop(0)
    return ast.dump(tree).encode()


def _key(*arrays) -> str:
    h = hashlib.sha256()
    h.update(_code_digest(Path(bem3d.__file__)))
    for a in arrays:
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()[:20]


BEM_GRID_HZ = np.arange(F_BEM_LO_HZ, F_BEM_HZ + 0.5 * DF_GRID_HZ, DF_GRID_HZ)  # every solve's


def bem_green(mics_board: np.ndarray, verbose: bool = False) -> np.ndarray:
    """G_N at every panel for every microphone (board coordinates) on ``BEM_GRID_HZ``,
    (F, n_panel, M), complex64. Cached on disk one file per microphone, keyed on bem3d.py, the
    mesh, the CHIEF points, the grid and the microphone; the missing ones are solved together
    (the matrix is the cost, a microphone is one more right-hand side)."""
    mics_board = np.asarray(mics_board, dtype=float).reshape(-1, 3)
    m = mesh()
    paths = [
        CACHE / f"green_{_key(m.corners, chief_points(), BEM_GRID_HZ, mb)}.npy" for mb in mics_board
    ]
    missing = [i for i, p in enumerate(paths) if not p.exists()]
    if missing:
        op = bem3d.operator(m, chief_points())
        new = np.empty((BEM_GRID_HZ.size, m.n, len(missing)), dtype=np.complex64)
        for i, f in enumerate(BEM_GRID_HZ):
            new[i] = bem3d.surface_green(op, mics_board[missing], 2 * math.pi * f / hb.C_AIR)
            if verbose and i % 20 == 0:
                print(f"  BEM {f:7.1f} Hz ({i + 1}/{BEM_GRID_HZ.size})", flush=True)
        CACHE.mkdir(parents=True, exist_ok=True)
        for c, i in enumerate(missing):
            np.save(paths[i], new[:, :, c])
    return np.stack([np.load(p) for p in paths], axis=2)


def free_green(mics_board: np.ndarray, f_hz: np.ndarray, half_space: bool = False) -> np.ndarray:
    """Free-field G at every panel for every microphone, (F, n_panel, M); ``half_space``: each
    panel radiating into its own half space (2 G in front of it, 0 behind)."""
    m = mesh()
    mics_board = np.asarray(mics_board, dtype=float).reshape(-1, 3)
    d = mics_board[None, :, :] - m.centroid[:, None, :]  # (n_panel, M, 3)
    r = np.linalg.norm(d, axis=2)
    k = 2 * math.pi * np.asarray(f_hz, dtype=float) / hb.C_AIR
    g = np.exp(-1j * k[:, None, None] * r[None]) / (4 * math.pi * r[None])
    if half_space:
        front = np.einsum("pmk,pk->pm", d, m.normal) > 0
        g = g * (2.0 * front)[None]
    return g


def panel_green(
    kind: str, mics_board: np.ndarray, f_hz: np.ndarray, verbose: bool = False
) -> np.ndarray:
    """g at every panel, (F, n_panel, M), for 'free' or 'box' (with its limits below and above the
    BEM's band)."""
    f_hz = np.asarray(f_hz, dtype=float)
    mics_board = np.atleast_2d(np.asarray(mics_board, dtype=float))
    if kind == "free":
        return free_green(mics_board, f_hz)
    if kind != "box":
        raise ValueError(kind)
    out = np.empty((f_hz.size, mesh().n, mics_board.shape[0]), dtype=complex)
    g_bem = bem_green(mics_board, verbose)  # all microphones solved (and cached) at once
    # the BEM's ratio to free field is smooth in frequency (the delay is in the free field):
    # interpolated linearly on the grid, held below its bottom
    pos = np.clip((f_hz - F_BEM_LO_HZ) / DF_GRID_HZ, 0.0, BEM_GRID_HZ.size - 1.000001)
    i0 = pos.astype(int)
    w = (pos - i0)[:, None, None]
    a = np.clip((f_hz - F_BLEND_HZ) / (F_BEM_HZ - F_BLEND_HZ), 0.0, 1.0)[:, None, None]
    for lo in range(0, mics_board.shape[0], 8):  # in groups of microphones: memory
        sl = slice(lo, lo + 8)
        mb = mics_board[sl]
        ratio = g_bem[:, :, sl] / free_green(mb, BEM_GRID_HZ)
        rf = (1 - w) * ratio[i0] + w * ratio[i0 + 1]
        g = rf * free_green(mb, f_hz)
        out[:, :, sl] = (1 - a) * g + a * free_green(mb, f_hz, half_space=True)
    return out


@dataclass(frozen=True)
class Radiation:
    """The transfer from every source to one microphone on a frequency grid, the propagation to
    the box's middle taken out: g_src(f) e^{+jk r_ref}, (F_grid, n_src)."""

    kind: str
    mic_world: np.ndarray
    f_grid: np.ndarray
    g_ref: np.ndarray
    r_ref: float
    floor: bool = False
    detail: dict = field(default_factory=dict)
    g_shell: np.ndarray | None = None  # the shell's sources (``shell_weights``), the same way

    def transfer_modes(self, b: hb.BodyModes) -> np.ndarray:
        """T_m on the grid (delay removed), (F_grid, n_modes)."""
        n = self.g_ref.shape[1]
        if b.rad_volume.shape[1] == n:
            return self.g_ref @ b.rad_volume.T
        if self.g_shell is None:
            raise ValueError("a body with the shell needs radiation(..., shell=True)")
        return self.g_ref @ b.rad_volume[:, :n].T + self.g_shell @ b.rad_volume[:, n:].T

    def at(self, t_grid: np.ndarray, f_hz: np.ndarray) -> np.ndarray:
        """Interpolate grid values (F_grid, ...) to ``f_hz`` and restore the delay."""
        f = np.asarray(f_hz, dtype=float)
        pos = np.clip(f / DF_GRID_HZ, 0, self.f_grid.size - 1.000001)
        i = pos.astype(int)
        w = (pos - i).reshape((-1,) + (1,) * (t_grid.ndim - 1))
        val = (1 - w) * t_grid[i] + w * t_grid[i + 1]
        k = 2 * math.pi * f / hb.C_AIR
        return val * np.exp(-1j * k * self.r_ref).reshape(w.shape)


def source_green(
    kind: str,
    mics_world: np.ndarray,
    f_hz: np.ndarray,
    floor: bool = False,
    holes_area_scale: float | None = None,
    verbose: bool = False,
    shell: bool = False,
):
    """g from every source to every microphone (world coordinates), (F, n_src, M). ``floor``:
    with the floor's image (a rigid floor; Le Carrou 2010's semi-anechoic room. The replica is
    anechoic). The box's own image is left out: its effect on the box's field is second order.
    ``shell``: also the shell's sources, returned second."""
    place = Placement.from_config()
    mw = np.atleast_2d(np.asarray(mics_world, dtype=float))
    mics = np.vstack([mw, place.floor_image(mw)]) if floor else mw
    f_eval = np.maximum(np.asarray(f_hz, dtype=float), 1.0)  # k = 0 is pointless
    g = panel_green(kind, place.to_board(mics), f_eval, verbose)
    if floor:
        g = g[:, :, : mw.shape[0]] + g[:, :, mw.shape[0] :]
    if holes_area_scale is None:
        holes_area_scale = hb.Free.from_config().holes_area_scale
    w = source_weights(holes_area_scale)
    out = np.moveaxis(np.moveaxis(g, 2, 1) @ w.T, 2, 1)  # (F, M, P) @ (P, S) -> (F, S, M)
    if not shell:
        return out
    return out, np.moveaxis(np.moveaxis(g, 2, 1) @ shell_weights().T, 2, 1)


def radiation(
    kind: str = "box",
    mic_world: np.ndarray | None = None,
    f_top_hz: float = 24_000.0,
    floor: bool = False,
    holes_area_scale: float | None = None,
    verbose: bool = False,
    shell: bool = False,
) -> Radiation:
    """The transfer to ``mic_world`` (the listening microphone by default), on a grid from 0 to
    ``f_top_hz``; ``shell``: with the shell's sources too (for a body with the shell)."""
    place = Placement.from_config()
    mw = listening_mic() if mic_world is None else np.asarray(mic_world, dtype=float)
    f_grid = np.arange(0.0, f_top_hz + DF_GRID_HZ, DF_GRID_HZ)
    got = source_green(kind, mw, f_grid, floor, holes_area_scale, verbose, shell)
    g_src, g_sh = (got[0][:, :, 0], got[1][:, :, 0]) if shell else (got[:, :, 0], None)
    r_ref = float(np.linalg.norm(place.to_board(mw)[0] - box().middle))
    k = 2 * math.pi * f_grid / hb.C_AIR
    delay = np.exp(1j * k * r_ref)[:, None]
    return Radiation(
        kind,
        mw,
        f_grid,
        g_src * delay,
        r_ref,
        floor,
        g_shell=None if g_sh is None else g_sh * delay,
    )


def pressure_ports(
    b: hb.BodyModes,
    rad: Radiation,
    f_hz: np.ndarray,
    ports: np.ndarray,
    forces: np.ndarray,
    t_grid: np.ndarray | None = None,
) -> np.ndarray:
    """The pressure at ``rad``'s microphone from forces at several ports (as
    ``BodyModes.pressure_ports``): ``forces`` (P, len(f)), ``ports`` (P, n_modes)."""
    f = np.asarray(f_hz, dtype=float)
    s = 2j * math.pi * f
    t = rad.transfer_modes(b) if t_grid is None else t_grid
    coef = rad.at(t, f)  # (freqs, modes)
    modal = forces.T @ ports
    return hb.RHO_AIR * s * s * (coef * modal / b._den(f)).sum(axis=1)


def pressure_at(b: hb.BodyModes, rad: Radiation, f_hz: np.ndarray, drive: np.ndarray) -> np.ndarray:
    """Pa per N of a force with the shape ``drive`` (n_modes,) over the modes."""
    f = np.asarray(f_hz, dtype=float)
    s = 2j * math.pi * f
    coef = rad.at(rad.transfer_modes(b), f)
    return hb.RHO_AIR * s * s * (coef * drive[None, :] / b._den(f)).sum(axis=1)
