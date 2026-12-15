"""A video of the Serenade's recording: the room, the players' places, the microphones and the
sound going out from each player, drawn from the same scene the recording was made of, with
the recording as its sound (for showing the strings and the room, e.g. on YouTube).

    uv run python scripts/rooms/serenade_video.py                    # cut_ending's recording
    uv run python scripts/rooms/serenade_video.py --src reports/rooms/serenade
    uv run python scripts/rooms/serenade_video.py --still 12.0       # one frame as a PNG

-> `<src>/video/serenade_mid_detailed.mp4` (1920 x 1080, 30 fps, the WAV as AAC 320 kb/s).

What is drawn and from where:

- the room: config/rooms/scoring_stage.yaml's box (plan and a section through the players'
  middle); the seats and the middle pair: `serenade.SEATS`, `serenade.mics()` (the scene the
  recording was rendered from);
- each player's level: its take's omni channel (W) at its player's level (`levels.gain`), the
  same signal the room was given; the microphones' lanes: the recording itself;
- each player's radiation pattern (the outline about its seat, and the waves' strength by
  direction): its four channels turned as the scene turns them (`scene.seated`), toward u the
  pressure W + u . (X, Y, Z), its rms over the whole piece (so a pattern averaged over the
  music, not one note's);
- the waves: an illustration, not the room engine's field. They leave each player with its
  level and spread at 10 m/s (sound is 34 x faster: at the true speed a wave crosses the room
  in under a tenth of a second, 2-3 frames), mirrored in the walls to the second reflection
  (image sources, each wall keeping 0.7 of the wave: design, for the picture), and the later
  reverberation as a glow: the players' summed power through a decay of the room's 2.2 s
  (the measured 2.1-2.2 s at 500 Hz-2 kHz, docs/rooms/ROOM_PLAN.md).

The recording's time zero is the takes' first sample (the room appends its response, it adds
nothing before), and every take starts -0.3 s into the score (`takes/starts.json`): the bar
counter reads 6/8 at eighth = 126 from there.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import serenade as sr  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.rooms import ensemble as en  # noqa: E402
from tutti.rooms import levels, presets  # noqa: E402
from tutti.rooms import scene as sc  # noqa: E402
from tutti.strings import directivity_kinds as dk  # noqa: E402

W_PX, H_PX, FPS = 1920, 1080, 30
HOP_S = 0.01  # the levels' step
V_MS = 10.0  # the drawn waves' speed (sound's 343 m/s / 34)
LAMBDA_M = 2.0  # the drawn ripples' spacing: 5 a second at 10 m/s, 6 frames each at 30 fps
WALL_KEEP = 0.7  # what a wall keeps of a drawn wave (design: for the picture)
MAX_ORDER = 2  # reflections drawn as waves; later ones are the glow
RT60_S = 2.2  # the scoring stage's reverberation (config/rooms/scoring_stage.yaml)
TONE = 0.45  # the waves' brightness (1 - exp(-TONE x))
RANGE_DB = 40.0  # the levels drawn: 40 dB under the loudest
BAR_S = 6 * 60.0 / 126.0  # 6/8, eighth = 126
SCORE_AT_S = -0.3  # the takes' first sample in the score's time (takes/starts.json)

NAMES = {
    "vn1": "Violin I",
    "vn2": "Violin II",
    "va": "Viola",
    "vc": "Cello",
    "cb": "Double bass",
}
COLORS = {
    "vn1": "#ffd166",
    "vn2": "#ff8c69",
    "va": "#2ee6a8",
    "vc": "#4cc9f0",
    "cb": "#b794ff",
}
# where a player's name sits from its seat in the close view (m); default 0.78 m outward
LABEL_SHIFT = {"cb": np.array([1.25, 0.35])}
BG = "#0a0e16"
ROOM_BASE = np.array([0.075, 0.095, 0.14])
GLOW = np.array([0.16, 0.22, 0.36])


def rgb(hexcolor: str) -> np.ndarray:
    return np.array([int(hexcolor[i : i + 2], 16) / 255.0 for i in (1, 3, 5)])


# --------------------------------------------------------------------------- the data


def prepare(src: Path, wav: Path) -> dict:
    """Everything the frames need, from the recording's takes and scene (small arrays)."""
    room = presets.room(sr.ROOM)
    dims = np.asarray(room["dims_m"], float)
    starts = json.loads((src / "takes" / "starts.json").read_text(encoding="utf-8"))
    first = min(starts.values())
    rec, fs = sf.read(wav, dtype="float64")
    assert fs == FS
    dur = rec.shape[0] / FS
    hop = int(HOP_S * FS)
    n_hops = int(np.ceil(rec.shape[0] / hop))

    def rms_track(x: np.ndarray) -> np.ndarray:
        x = np.pad(x, (0, n_hops * hop - len(x))) if len(x) < n_hops * hop else x[: n_hops * hop]
        return np.sqrt(np.mean(x.reshape(n_hops, hop) ** 2, axis=1))

    parts = {}
    for part, (instrument, _seed) in sr.PARTS.items():
        x, fs = sf.read(src / "takes" / f"{part}_wxyz.wav", dtype="float64")
        assert fs == FS and x.shape[1] == 4
        k = int(round((starts[part] - first) * FS))
        ch = levels.gain(instrument) * np.pad(x.T, ((0, 0), (k, 0)))
        seat = sr.SEATS[part]
        ch = sc.seated(ch, sc.facing(seat.faces_deg, dk.kind(instrument).hold()))
        cov = ch @ ch.T / ch.shape[1]  # toward u: a^T C a, a = (1, u)
        parts[part] = {
            "pos": np.asarray(seat.place_m, float),
            "faces_deg": seat.faces_deg,
            "env": rms_track(ch[0]),
            "cov": cov,
        }
    top = max(20 * np.log10(p["env"].max()) for p in parts.values())

    def vis(env: np.ndarray, ref_db: float) -> np.ndarray:
        db = 20 * np.log10(np.maximum(env, 1e-12))
        v = 10 ** ((db - ref_db) / RANGE_DB)  # -RANGE_DB -> 0.1: a soft curve over 40 dB
        return np.clip((v - 0.1) / 0.9, 0.0, 1.0)

    for p in parts.values():
        p["vis"] = vis(p["env"], top)
    # the late field: the players' summed power through the room's decay
    power = sum(p["env"] ** 2 for p in parts.values())
    keep = 10 ** (-6.0 * HOP_S / RT60_S)
    late = np.zeros_like(power)
    acc = 0.0
    for i, pw in enumerate(power):
        acc = keep * acc + (1 - keep) * pw
        late[i] = acc
    mics = {m.name: np.asarray(m.position_m, float) for m in sr.mics() if m.name.startswith("mid")}
    rec_env = [rms_track(rec[:, c]) for c in (0, 1)]
    rec_top = 20 * np.log10(max(e.max() for e in rec_env))
    return {
        "dims": dims,
        "dur": dur,
        "t": np.arange(n_hops) * HOP_S + HOP_S / 2,
        "parts": parts,
        "late": vis(np.sqrt(late), 10 * np.log10(late.max())),
        "mics": mics,
        "rec_vis": [vis(e, rec_top) for e in rec_env],
        "middle": np.asarray(sr.MIDDLE_M, float),
    }


def gain_toward(cov: np.ndarray, u: np.ndarray) -> np.ndarray:
    """The pattern's rms pressure toward unit vectors u (..., 3) over its omni rms."""
    a = np.concatenate([np.ones(u.shape[:-1] + (1,)), u], axis=-1)
    q = np.einsum("...i,ij,...j->...", a, cov, a)
    return np.sqrt(np.maximum(q, 0.0) / cov[0, 0])


# --------------------------------------------------------------------------- the waves


def images_1d(c: float, length: float) -> list[tuple[float, int, bool]]:
    """A coordinate's mirror images in a box [0, length]: (place, order, mirrored)."""
    out = [(c, 0, False), (-c, 1, True), (2 * length - c, 1, True)]
    if MAX_ORDER >= 2:
        out += [(2 * length + c, 2, False), (-2 * length + c, 2, False)]
    return out


class Plane:
    """The drawn waves on a slice of the room: axes `ax` (two of x, y, z) over `lims`, the
    third coordinate held at `at`."""

    def __init__(self, d: dict, ax: tuple[int, int], lims, at: float, res_m: float):
        (x0, x1), (y0, y1) = lims
        nx, ny = int(round((x1 - x0) / res_m)), int(round((y1 - y0) / res_m))
        gx = x0 + (np.arange(nx) + 0.5) * (x1 - x0) / nx
        gy = y0 + (np.arange(ny) + 0.5) * (y1 - y0) / ny
        px, py = np.meshgrid(gx, gy)  # (ny, nx), row 0 at y0
        self.shape = (ny, nx)
        dims = d["dims"]
        third = 3 - ax[0] - ax[1]
        self.rows = []  # per part: (delay_s, weight, phase, glow)
        for part, p in d["parts"].items():
            pos = p["pos"]
            dl, wt = [], []
            glow = None
            for ca, oa, ma in images_1d(pos[ax[0]], dims[ax[0]]):
                for cb, ob, mb in images_1d(pos[ax[1]], dims[ax[1]]):
                    order = oa + ob
                    if order > MAX_ORDER:
                        continue
                    v = np.zeros(px.shape + (3,))
                    v[..., ax[0]] = px - ca
                    v[..., ax[1]] = py - cb
                    v[..., third] = at - pos[third]
                    dist = np.linalg.norm(v, axis=-1)
                    u = v / np.maximum(dist, 1e-6)[..., None]
                    # the emission's direction at the real player: undo each mirror
                    if ma:
                        u[..., ax[0]] *= -1
                    if mb:
                        u[..., ax[1]] *= -1
                    g = gain_toward(p["cov"], u)
                    w = WALL_KEEP**order * g / np.sqrt(1.0 + dist / 1.5)
                    dl.append(dist.ravel())
                    wt.append(w.ravel())
                    if order == 0:
                        glow = np.exp(-(dist.ravel() ** 2) / (2 * 0.35**2)) * 1.4
            dl = np.array(dl, np.float32)
            self.rows.append(
                (
                    part,
                    dl / V_MS,
                    np.array(wt, np.float32),
                    (2 * np.pi / LAMBDA_M) * dl,
                    glow.astype(np.float32),
                )
            )
        self.extent = (x0, x1, y0, y1)
        rng = np.random.default_rng(7)  # the glow's grain (a fixed picture, no data)
        n = rng.standard_normal((ny // 4 + 2, nx // 4 + 2))
        from scipy.ndimage import gaussian_filter, zoom

        n = gaussian_filter(n, 1.2)
        n = zoom(n, (ny / n.shape[0], nx / n.shape[1]), order=1)[:ny, :nx]
        self.grain = (0.75 + 0.5 * (n - n.min()) / (np.ptp(n) + 1e-9)).reshape(-1)

    def frame(self, d: dict, t: float) -> np.ndarray:
        out = np.zeros((self.shape[0] * self.shape[1], 3), np.float32)
        tt = d["t"]
        wt = 2 * np.pi * V_MS / LAMBDA_M * t
        for part, delay, w, phase, glow in self.rows:
            vis = d["parts"][part]["vis"]
            amp = np.interp(t - delay, tt, vis, left=0.0, right=0.0).astype(np.float32)
            c = 0.5 + 0.5 * np.cos(phase - wt)
            c2 = c * c
            val = (amp * w * (0.06 + 0.94 * c2 * c2)).sum(axis=0)
            val += glow * float(np.interp(t, tt, vis))
            out += val[:, None] * rgb(COLORS[part])[None, :].astype(np.float32)
        late = float(np.interp(t, tt, d["late"]))
        img = 1.0 - np.exp(-TONE * out)
        base = ROOM_BASE + late * 0.55 * GLOW * self.grain[:, None]
        img = base + (1 - base) * img
        return np.clip(img, 0, 1).reshape(self.shape + (3,))


# --------------------------------------------------------------------------- the picture

PLAN_PX = (30, 335, 1150)  # left, bottom, width (the height follows the room)
ZOOM = ((6.2, 13.4), (5.4, 11.4))  # the close view, m
ZOOM_PX = (1225, 400, 665)
SIDE_PX = (1225, 72, 665)
LANES_PX = (30, 40, 1150, 250)
WINDOW_S = (-8.0, 3.0)


class Picture:
    def __init__(self, d: dict):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

        self.d = d
        dims = d["dims"]
        plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "#e8ecf3"})
        fig = plt.figure(figsize=(W_PX / 100, H_PX / 100), dpi=100, facecolor=BG)
        self.fig = fig

        def axes(left, bottom, width, height):
            a = fig.add_axes((left / W_PX, bottom / H_PX, width / W_PX, height / H_PX))
            a.set_facecolor(BG)
            a.set_xticks([])
            a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
            return a

        # the header
        fig.text(
            30 / W_PX,
            1040 / H_PX,
            "Tchaikovsky  ·  Serenade for Strings, Op. 48  ·  I. Pezzo in forma di sonatina",
            fontsize=22,
            weight="bold",
            va="center",
        )
        fig.text(
            30 / W_PX,
            1003 / H_PX,
            "Andante non troppo, bars 1-15  ·  five physically modelled string players  ·  "
            "a simulated scoring stage",
            fontsize=13.5,
            color="#9aa6b8",
            va="center",
        )
        self.clock = fig.text(
            1890 / W_PX, 1040 / H_PX, "", fontsize=22, ha="right", va="center", family="monospace"
        )
        self.bar = fig.text(
            1890 / W_PX, 1003 / H_PX, "", fontsize=13.5, ha="right", va="center", color="#9aa6b8"
        )

        # the plan of the whole room
        left, bottom, width = PLAN_PX
        height = width * dims[1] / dims[0]
        a = axes(left, bottom, width, height)
        self.plan = Plane(d, (0, 1), ((0, dims[0]), (0, dims[1])), 1.0, 0.07)
        self.plan_im = a.imshow(
            self.plan.frame(d, 0.0), extent=self.plan.extent, origin="lower", aspect="equal"
        )
        a.set_xlim(0, dims[0])
        a.set_ylim(0, dims[1])
        a.add_patch(Rectangle((0, 0), dims[0], dims[1], fill=False, ec="#d8dee9", lw=3, zorder=5))
        (zx0, zx1), (zy0, zy1) = ZOOM
        a.add_patch(
            Rectangle(
                (zx0, zy0),
                zx1 - zx0,
                zy1 - zy0,
                fill=False,
                ec="#d8dee9",
                lw=1,
                ls=(0, (4, 4)),
                alpha=0.55,
                zorder=5,
            )
        )
        for part, p in d["parts"].items():
            a.plot(*p["pos"][:2], "o", ms=5, color=COLORS[part], mec="white", mew=0.6, zorder=6)
        for m in d["mics"].values():
            a.plot(*m[:2], "s", ms=4, color="white", zorder=6)
        a.plot([0.8, 5.8], [0.8, 0.8], color="#d8dee9", lw=2, zorder=6)
        a.text(3.3, 1.05, "5 m", ha="center", va="bottom", fontsize=11, color="#d8dee9", zorder=6)
        a.text(
            dims[0] - 0.4,
            0.45,
            f"Plan  ·  scoring stage {dims[0]:.1f} × {dims[1]:.1f} m, {dims[2]:.1f} m high  ·  "
            f"reverberation ≈ {RT60_S:.1f} s",
            ha="right",
            va="bottom",
            fontsize=12.5,
            color="#d8dee9",
            zorder=6,
        )

        # the close view: seats, patterns, the pair
        zl, zb, zw = ZOOM_PX
        zh = zw * (zy1 - zy0) / (zx1 - zx0)
        z = axes(zl, zb, zw, zh)
        self.zoom = Plane(d, (0, 1), ZOOM, 1.0, 0.025)
        self.zoom_im = z.imshow(
            self.zoom.frame(d, 0.0), extent=self.zoom.extent, origin="lower", aspect="equal"
        )
        z.set_xlim(zx0, zx1)
        z.set_ylim(zy0, zy1)
        z.add_patch(
            Rectangle(
                (zx0, zy0),
                zx1 - zx0,
                zy1 - zy0,
                fill=False,
                ec="#d8dee9",
                lw=1.2,
                ls=(0, (4, 4)),
                alpha=0.7,
                zorder=5,
            )
        )
        self.dots = {}
        mid = d["middle"]
        ang = np.radians(np.arange(0, 361, 3))
        for part, p in d["parts"].items():
            pos = p["pos"]
            u = np.stack([np.cos(ang), np.sin(ang), np.zeros_like(ang)], -1)
            g = gain_toward(p["cov"], u)
            r = 0.62 * g / g.max()
            z.add_patch(
                Polygon(
                    np.c_[pos[0] + r * np.cos(ang), pos[1] + r * np.sin(ang)],
                    closed=True,
                    fill=False,
                    ec=COLORS[part],
                    lw=1.3,
                    alpha=0.85,
                    zorder=6,
                )
            )
            f = np.radians(p["faces_deg"])
            z.add_patch(
                FancyArrowPatch(
                    pos[:2] - 0.18 * np.array([np.cos(f), np.sin(f)]),
                    pos[:2] + 0.32 * np.array([np.cos(f), np.sin(f)]),
                    arrowstyle="-|>",
                    mutation_scale=11,
                    color="white",
                    lw=1.2,
                    zorder=8,
                )
            )
            halo = Circle(pos[:2], 0.12, color=COLORS[part], alpha=0.35, zorder=7, lw=0)
            core = Circle(pos[:2], 0.1, color=COLORS[part], ec="white", lw=1.0, zorder=7)
            z.add_patch(halo)
            z.add_patch(core)
            self.dots[part] = halo
            out = pos[:2] - mid
            out = out / np.linalg.norm(out)
            lp = pos[:2] + LABEL_SHIFT.get(part, 0.78 * out)
            z.text(
                lp[0],
                lp[1],
                NAMES[part],
                ha="center",
                va="center",
                fontsize=12.5,
                color=COLORS[part],
                weight="bold",
                zorder=9,
            )
        self.mic_halo = {}
        for name, m in d["mics"].items():
            z.add_patch(Circle(m[:2], 0.38, fill=False, ec="white", lw=0.8, ls=":", zorder=6))
            h = Circle(m[:2], 0.1, color="white", alpha=0.3, lw=0, zorder=7)
            z.add_patch(h)
            z.add_patch(Circle(m[:2], 0.075, color="#e8ecf3", ec="#0a0e16", lw=1, zorder=8))
            z.text(
                m[0] + 0.5,
                m[1],
                "L" if name.endswith("L") else "R",
                fontsize=12,
                va="center",
                ha="left",
                color="white",
                weight="bold",
                zorder=9,
            )
            self.mic_halo[name] = h
        mx = d["mics"]["mid_L"][0]
        z.annotate(
            "",
            xy=(mx - 0.12, mid[1] - 2.45),
            xytext=(mid[0], mid[1] - 2.45),
            arrowprops={"arrowstyle": "<->", "color": "#9aa6b8", "lw": 1},
            zorder=6,
        )
        z.text(
            (mid[0] + mx) / 2,
            mid[1] - 2.38,
            f"{en.PAIR_FROM_M:.1f} m",
            ha="center",
            va="bottom",
            fontsize=11,
            color="#9aa6b8",
            zorder=6,
        )
        z.text(
            mx,
            d["mics"]["mid_R"][1] + 0.55,
            f"Spaced omni pair\n{en.PAIR_APART_M:.0f} m apart, {en.PAIR_UP_M:.0f} m up",
            ha="center",
            va="bottom",
            fontsize=11.5,
            color="#e8ecf3",
            zorder=9,
            linespacing=1.3,
        )
        fig.text(
            zl / W_PX,
            (zb + zh + 30) / H_PX,
            "The players and the microphones (close view)",
            ha="left",
            va="bottom",
            fontsize=12.5,
            color="#d8dee9",
        )
        fig.text(
            zl / W_PX,
            (zb + zh + 8) / H_PX,
            "outline: each instrument's radiation pattern  ·  arrow: where its player faces",
            ha="left",
            va="bottom",
            fontsize=10,
            color="#9aa6b8",
        )

        # the side view: a section along the room through the players' middle
        sl, sb, sw = SIDE_PX
        sh = sw * dims[2] / dims[0]
        s = axes(sl, sb, sw, sh)
        self.side = Plane(d, (0, 2), ((0, dims[0]), (0, dims[2])), mid[1], 0.09)
        self.side_im = s.imshow(
            self.side.frame(d, 0.0), extent=self.side.extent, origin="lower", aspect="equal"
        )
        s.set_xlim(0, dims[0])
        s.set_ylim(0, dims[2])
        s.add_patch(Rectangle((0, 0), dims[0], dims[2], fill=False, ec="#d8dee9", lw=2.5, zorder=5))
        for part, p in d["parts"].items():
            s.plot(
                p["pos"][0],
                p["pos"][2],
                "o",
                ms=5,
                color=COLORS[part],
                mec="white",
                mew=0.6,
                zorder=6,
            )
        m = d["mics"]["mid_L"]
        s.plot([m[0], m[0]], [0, m[2]], color="#d8dee9", lw=1, zorder=6)
        s.plot(m[0], m[2], "s", ms=4, color="white", zorder=6)
        fig.text(
            sl / W_PX,
            (sb + sh + 8) / H_PX,
            f"Section along the room  ·  {dims[2]:.1f} m to the ceiling",
            ha="left",
            va="bottom",
            fontsize=12.5,
            color="#d8dee9",
        )
        s.text(m[0] + 0.4, m[2] + 0.2, "mics", fontsize=10, color="#d8dee9", zorder=6)

        # the lanes: each player's level and the two microphones', scrolling
        ll, lb, lw_, lh = LANES_PX
        ln = axes(ll + 120, lb, lw_ - 120, lh)
        self.lanes = ln
        rows = [(NAMES[p], COLORS[p], d["parts"][p]["vis"]) for p in d["parts"]]
        rows += [("Mic L", "#e8ecf3", d["rec_vis"][0]), ("Mic R", "#e8ecf3", d["rec_vis"][1])]
        n = len(rows)
        tt = d["t"]
        for i, (name, color, v) in enumerate(rows):
            y = n - 1 - i
            ln.fill_between(tt, y - 0.42 * v, y + 0.42 * v, color=color, lw=0, alpha=0.9)
            ln.axhline(y, color="#1c2433", lw=0.6, zorder=0)
            fig.text(
                (ll + 110) / W_PX,
                (lb + (y + 0.5) * lh / n) / H_PX,
                name,
                ha="right",
                va="center",
                fontsize=11.5,
                color=color,
                weight="bold",
            )
        ln.axhline(1.5, color="#3a4458", lw=1)
        ln.set_ylim(-0.5, n - 0.1)
        # the bar lines
        for b in range(0, 17):
            x = b * BAR_S - SCORE_AT_S
            ln.axvline(x, color="#26303f", lw=0.8, zorder=0)
            if 1 <= b + 1 <= 15:
                ln.text(
                    x + 0.06,
                    n - 0.48,
                    str(b + 1),
                    fontsize=8.5,
                    color="#5d6a80",
                    va="bottom",
                    clip_on=True,
                )
        self.head = ln.axvline(0, color="white", lw=1.6, zorder=10)
        self.future = Rectangle((0, -1), 100, n + 2, color=BG, alpha=0.55, lw=0, zorder=9)
        ln.add_patch(self.future)
        fig.text(
            (ll + 120) / W_PX,
            (lb + lh + 6) / H_PX,
            "Levels: each player's own sound, and the recording at the two microphones",
            fontsize=11,
            color="#9aa6b8",
            va="bottom",
        )
        fig.text(
            30 / W_PX,
            12 / H_PX,
            "Waves drawn 34× slower than sound, mirrored in the walls to the second reflection; "
            "the later reverberation as the room's glow.  Sound: the recording, unprocessed.",
            fontsize=10,
            color="#6b778a",
            va="bottom",
        )
        self.plt = plt

    def draw(self, t: float) -> bytes:
        d = self.d
        self.plan_im.set_data(self.plan.frame(d, t))
        self.zoom_im.set_data(self.zoom.frame(d, t))
        self.side_im.set_data(self.side.frame(d, t))
        tt = d["t"]
        for part, h in self.dots.items():
            v = float(np.interp(t, tt, d["parts"][part]["vis"]))
            h.set_radius(0.12 + 0.3 * v)
            h.set_alpha(0.15 + 0.5 * v)
        for i, h in enumerate(self.mic_halo.values()):
            v = float(np.interp(t, tt, d["rec_vis"][i]))
            h.set_radius(0.08 + 0.28 * v)
            h.set_alpha(0.15 + 0.55 * v)
        self.lanes.set_xlim(t + WINDOW_S[0], t + WINDOW_S[1])
        self.head.set_xdata([t, t])
        self.future.set_x(t)
        self.clock.set_text(f"{int(t // 60)}:{t % 60:04.1f}")
        score_t = t + SCORE_AT_S
        bar = int(np.floor(score_t / BAR_S)) + 1
        if score_t < 0:
            self.bar.set_text("")
        elif bar <= 15:
            self.bar.set_text(f"bar {bar} of 15")
        else:
            self.bar.set_text("the room rings on")
        self.fig.canvas.draw()
        buf = np.asarray(self.fig.canvas.buffer_rgba())
        assert buf.shape[:2] == (H_PX, W_PX), buf.shape
        return buf[:, :, :3].tobytes()


# --------------------------------------------------------------------------- the video

_PIC = None


def _segment(job: tuple) -> str:
    data, frames, path = job
    global _PIC
    if _PIC is None:
        _PIC = Picture(data)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W_PX}x{H_PX}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        str(path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames:
        proc.stdin.write(_PIC.draw(f / FPS))
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit(f"ffmpeg failed on {path}")
    return str(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default="reports/rooms/serenade/cut_ending")
    ap.add_argument("--wav", default="serenade_mid_detailed.wav")
    ap.add_argument("--still", type=float, help="write one frame at this time as a PNG")
    ap.add_argument("--jobs", type=int, default=max(1, min(10, (os.cpu_count() or 2) - 4)))
    args = ap.parse_args()
    src = REPO / args.src
    wav = src / args.wav
    out = src / "video"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    data = prepare(src, wav)
    print(f"prepared in {time.time() - t0:.1f} s, {data['dur']:.2f} s of sound", flush=True)
    if args.still is not None:
        pic = Picture(data)
        t1 = time.time()
        raw = pic.draw(args.still)
        print(f"one frame {time.time() - t1:.2f} s", flush=True)
        from PIL import Image

        png = out / f"still_{args.still:05.1f}s.png"
        Image.frombytes("RGB", (W_PX, H_PX), raw).save(png)
        print(png)
        return
    n = int(np.ceil(data["dur"] * FPS))
    chunks = np.array_split(np.arange(n), args.jobs * 3)
    seg_dir = out / "segments"
    seg_dir.mkdir(exist_ok=True)
    jobs = [(data, c.tolist(), seg_dir / f"seg_{i:03d}.mp4") for i, c in enumerate(chunks)]
    with Pool(args.jobs) as pool:
        done = 0
        for _ in pool.imap(_segment, jobs):
            done += 1
            print(f"[{time.time() - t0:6.0f} s] {done} of {len(jobs)} pieces", flush=True)
    listing = seg_dir / "list.txt"
    listing.write_text(
        "".join(f"file '{j[2].name}'\n" for j in jobs), encoding="utf-8", newline="\n"
    )
    mp4 = out / f"{wav.stem}.mp4"
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(listing),
        "-i",
        str(wav),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        str(FS),
        "-movflags",
        "+faststart",
        str(mp4),
    ]
    subprocess.run(cmd, check=True)
    for j in jobs:
        j[2].unlink()
    listing.unlink()
    seg_dir.rmdir()
    print(f"{mp4} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
