"""The lip at run time: one reed build whose lip moves while it plays (LEDGER B-222 on;
docs/woodwind/double_reed/NEXT_STEPS.md "after the map", step 3).

Until now a lip force was a reed build (the blades linearised about their rest under that lip,
the lip's patch glued), so nothing could change inside a note. Here one build (``F_REF_N``) is
the reference and the embouchure is two inputs per sample:

- **the lip's height** (``press``: how far the lip is lowered from the reference build's height,
  m). The lip is the one-way cushion it really is (``TissueReed``'s ``uni``: every Gauss point
  within reach pushes only), so pressing it grows its patch and closes the slit as a true build
  at that force does. A force is asked for through ``press_of``: the heights of the true builds.
- **the pad's place** (``pad``: its front edge, mm from the tip). The pad's viscous layer is
  re-assembled and the step's matrices re-factored when it has moved (every ``CTRL_EVERY`` tube
  steps at most), with a linear taper at its edges so that a moving pad is continuous.

``LiveReed`` is the Python reference (``TissueReed`` with these two inputs); the same loop runs in
Rust (``crates/tutti-woodwind/src/shell.rs``'s ``Live``, through ``shell_rust``;
``tests/woodwind/test_shell_rust.py``). A variant name with ``live`` (``pad3-11_c1.4e5_live_Fx0.7``)
plays any of bassoon_lip_follow / bassoon_lip_map's points on the reference build pressed to the
point's force, to hold against the true build's.

    uv run python scripts/woodwind/bassoon_lip_live.py table      # the builds' lip heights
    uv run python scripts/woodwind/bassoon_lip_live.py static     # one build for the others
    uv run python scripts/woodwind/bassoon_lip_live.py check      # played: live against the builds
    uv run python scripts/woodwind/bassoon_lip_live.py moved      # the pad's place at run time
    uv run python scripts/woodwind/bassoon_lip_live.py law        # each note's embouchure path
    uv run python scripts/woodwind/bassoon_lip_live.py swell [--notes C3] [--dial] [--retrim swells]
    uv run python scripts/woodwind/bassoon_lip_live.py phrase [--names scale_medium]
    uv run python scripts/woodwind/bassoon_lip_live.py listen --out swells

Writes reports/woodwind/bassoon/lip_follow/live/.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import os
import re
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

import bassoon_lip_follow as lf  # noqa: E402

OUT = lf.OUT / "live"
# the reference build's lip force (N). design: optimized (the middle of the forces the map uses,
# 1.3-8 N; the slit's rest area of the builds at 1.8-7.2 N is met within 2.2 % from it, `static`)
F_REF_N = 4.21
PAD = "pad3-11_c1.4e5"
# the pad's place is read every CTRL_EVERY tube steps (0.5 ms at 96 kHz) and re-factored when it
# has moved by more than PAD_EPS_MM (numerical: a player's lip moves over tens of ms)
CTRL_EVERY = 48
PAD_EPS_MM = 1e-3
# the lip's Gauss points kept: those the largest press can bring within REACH_M of touching
# (numerical: the blade's own swing under the lip is tens of um)
REACH_M = 100e-6
# a moving pad's edges: a linear taper this wide (mm; numerical: about a Gauss row's spacing, so
# the damping changes continuously as the pad slides). 0: the hard edge of bassoon_lip_follow
TAPER_MM = 0.5
SETTLE_S = 0.005  # the lip pressed from the reference's height to the note's, before the breath
TUBE = "lip-u1"


# ---- the builds' lip heights ------------------------------------------------------------------


def _table_key() -> str:
    import bassoon_shell_play as sp

    var, k_lip = lf.seam_var()
    return hashlib.sha256(
        json.dumps([sorted(var.items()), k_lip]).encode()
        + (ROOT / "tutti/woodwind/depth/shell_reed.py").read_bytes()
        + (ROOT / "tutti/woodwind/depth/reed_shell.py").read_bytes()
        + (sp.OUT / "rig2.json").read_bytes()
    ).hexdigest()[:16]


def _height(force_n: float) -> tuple[float, float, float]:
    import bassoon_shell_play as sp

    var, k_lip = lf.seam_var()
    sr = sp.build(force_n, False, k_lip=k_lip, var=var)
    return force_n, float(sr.lips[0][1]), float(sr.area_rest)


def press_table(jobs: int = 8, more: tuple[float, ...] = ()) -> dict:
    """{force N: the true build's lip height (m) and rest area (m^2)} over the map's forces
    (every note x 0.3-1.4 of its pp force), read from the builds (cached ones load; a missing
    one is built, ~12.5 s). Kept in live/press_table.json, keyed on the builds' sources."""
    import bassoon_lip_map as lm

    path = OUT / "press_table.json"
    key = _table_key()
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if doc.get("key") != key:
        doc = {"key": key, "rows": {}}
    want = {round(lm.force_of(n, f"{PAD}_Fx{x / 10:g}"), 2) for n in lm.ALL_NOTES
            for x in range(3, 15)} | {F_REF_N} | set(more)  # fmt: skip
    todo = sorted(f for f in want if f"{f:.2f}" not in doc["rows"])
    if todo:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            for f, z, area in ex.map(_height, todo):
                doc["rows"][f"{f:.2f}"] = {"z_m": z, "area_m2": area}
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")
    return doc["rows"]


_TABLE: dict = {}


def press_of(force_n) -> np.ndarray:
    """The press (m) that stands for a lip force (N): the reference build's lip height less the
    true build's at that force, linear between the builds."""
    if not _TABLE:
        rows = press_table()
        f = np.array(sorted(float(k) for k in rows))
        z = np.array([rows[f"{v:.2f}"]["z_m"] for v in f])
        _TABLE.update(f=f, z=z, z_ref=rows[f"{F_REF_N:.2f}"]["z_m"])
    f = np.asarray(force_n, float)
    if np.any(f < _TABLE["f"][0] - 1e-9) or np.any(f > _TABLE["f"][-1] + 1e-9):
        raise ValueError(f"lip force outside the builds' {_TABLE['f'][0]}-{_TABLE['f'][-1]} N")
    return _TABLE["z_ref"] - np.interp(f, _TABLE["f"], _TABLE["z"])


# ---- the reed -----------------------------------------------------------------------------------


class LiveReed(lf.TissueReed):
    """``TissueReed`` on the reference build with the lip's height and the pad's place as inputs
    (the module's doc). ``press_max_m``: the largest press to come (it sets the lip's points
    kept); ``span_mm``: the pad's places to come (front edge, lowest and highest)."""

    def __init__(self, reed, spec: dict, gp: dict | None = None, press_max_m: float = 0.0,
                 taper_mm: float = 0.0, span_mm: tuple[float, float] | None = None):  # fmt: skip
        super().__init__(reed, spec | {"uni": True}, gp)
        r, gp = self.reed, self.gp
        self.uni = [
            tuple(a[(crest + press_max_m + REACH_M > 0) | (on > 0)] for a in (b, crest, kw, on))
            for b, crest, kw, on in self.uni
        ]
        self.press = 0.0
        self.press0 = 0.0  # where reset() settles the lip
        self.taper_mm = float(taper_mm)
        self.pad_a_mm = float(spec["pad"][0])
        self.pad_len_mm = float(spec["pad"][1] - spec["pad"][0])
        lo, hi = span_mm or (self.pad_a_mm, self.pad_a_mm)
        x_mm = gp["x"] * 1e3
        sel = np.flatnonzero((x_mm >= lo - self.taper_mm)
                             & (x_mm <= hi + self.pad_len_mm + self.taper_mm))  # fmt: skip
        self.pad_x, inv = np.unique(x_mm[sel], return_inverse=True)
        d = self._d = np.flatnonzero(self._dyn)
        g = np.zeros((self.pad_x.size, d.size, d.size))
        ix = gp["idx"][sel]
        for side in spec["sides"]:
            b = np.einsum("gi,gir->gr", gp["n"][sel], (r.phi_s[ix] + side * r.phi_a[ix])[:, :, d])
            np.add.at(g, inv, 0.5 * gp["wt"][sel][:, None, None] * b[:, :, None] * b[:, None, :])
        self.pad_g = g  # per place along the blade: the pad's form on the stepped modes
        self.track: tuple[np.ndarray, np.ndarray] | None = None
        self._i_run = 0
        self.refactors = 0
        if self.taper_mm > 0:
            self._refactor()

    # the pad
    def _win(self, a_mm: float) -> np.ndarray:
        x, b, t = self.pad_x, a_mm + self.pad_len_mm, self.taper_mm
        if t <= 0:
            return ((x >= a_mm) & (x <= b)).astype(float)
        return np.clip((x - a_mm) / t + 0.5, 0.0, 1.0) * np.clip((b - x) / t + 0.5, 0.0, 1.0)

    def _refactor(self, settling: bool = False) -> None:
        """The step's matrices with the pad at ``pad_a_mm`` (TissueReed.__init__'s, the pad's
        form from the places' table). ``settling``: no pad and every stepped mode critically
        damped (``settle``'s reed: it comes to rest in a few of its own periods)."""
        r, h, d = self.reed, self.h, self._d
        if settling:
            m_dd = np.eye(d.size)
            c_dd = np.diag(2 * r.omega[d])
        else:
            gram = np.tensordot(self._win(self.pad_a_mm), self.pad_g, 1)
            m_dd = np.eye(d.size) + self.spec["m"] * gram
            c_dd = np.diag(r.c[d]) + self.spec["c"] * gram
        k_dd = np.diag(r.omega[d] ** 2) + (2 / h) * c_dd + (4 / h**2) * m_dd
        dd = np.ix_(d, d)
        self.m_r = np.zeros((r.nr, r.nr))
        self.c_r = np.zeros((r.nr, r.nr))
        self.m_r[dd], self.c_r[dd] = m_dd, c_dd
        self.kinv = np.diag(1.0 / r.omega**2)
        self.kinv[dd] = np.linalg.inv(k_dd)
        self.g1 = self.kinv @ ((4 / h**2) * self.m_r + (2 / h) * self.c_r)
        self.g2 = self.kinv @ ((4 / h) * self.m_r + self.c_r)
        self.g3 = self.kinv @ self.m_r
        self.fp_k = self.kinv @ r.fp_r
        self.tg_k = self.kinv @ r.tongue_r
        self.lam0_k = self.kinv @ (r._lam0_k * r.k_eff)
        self.kp = self.kinv @ r.p_c.T
        self.g_del = r.p_c @ self.kp
        self._lu_key, self._lu = None, None
        self.refactors += 1

    def place(self, a_mm: float) -> None:
        if abs(a_mm - self.pad_a_mm) > PAD_EPS_MM:
            self.pad_a_mm = float(a_mm)
            self._refactor()

    # the lip
    def lip_push(self, q: np.ndarray) -> np.ndarray:
        """The one-way lips at their height now, less the reference's glued spring (in K)."""
        f = np.zeros(self.reed.nr)
        for b, crest, kw, on in self.uni:
            c = crest + b @ q
            f -= 0.5 * (b.T @ (kw * (np.maximum(c + self.press, 0.0) - on * c)))
        return f

    def lip_n(self) -> float:
        """The first lip's force now (N)."""
        b, crest, kw, _ = self.uni[0]
        return float(np.sum(kw * np.maximum(crest + self.press + b @ self.reed.q, 0.0)))

    def _log(self, area: float) -> None:
        r = self.reed
        b, crest, kw, on = self.uni[0]
        c = crest + self.press + b @ r.q
        lg = self.log
        lg["f_lip"].append(float(np.sum(kw * np.maximum(c, 0.0))))
        lg["letgo"].append(float(np.sum(kw * on * (c <= 0)) / np.sum(kw * on)))
        pv = self.pad_b @ r.v
        lg["pad_v2"].append(float(np.sum(self.pad_w * pv * pv)))
        lg["pad_w"].append(float(np.sum(self.pad_w * (self.pad_b[0] @ r.q)) / self.pad_area))
        lg["mode_p"].append(float(np.sum(r.c * r.v * r.v)))
        lg["mode_t"].append(float(np.sum(r.v[self._dyn] ** 2)))
        lg["area"].append(area)

    # the inputs
    def set_tracks(self, press_m, pad_mm=None) -> None:
        """Per tube step from the next one: the press (m) and the pad's front edge (mm); the
        last value holds past their ends."""
        p = np.atleast_1d(np.asarray(press_m, float))
        a = np.full(1, self.pad_a_mm) if pad_mm is None else np.atleast_1d(
            np.asarray(pad_mm, float))  # fmt: skip
        self.track = (np.ascontiguousarray(p), np.ascontiguousarray(a))
        self._i_run = 0

    def step(self, dp_pa: float, tongue: float = 0.0) -> tuple[float, float]:
        tr = self.track
        if tr is not None:
            i = self._i_run
            self.press = float(tr[0][min(i, tr[0].size - 1)])
            if i % CTRL_EVERY == 0:
                self.place(float(tr[1][min(i, tr[1].size - 1)]))
        self._i_run += 1
        return super().step(dp_pa, tongue)

    def settle(self, press_m: float, pad_mm: float | None = None, dur_s: float = SETTLE_S) -> None:
        """The reed at rest under the lip at ``press_m`` (and the pad at ``pad_mm``), no breath:
        the lip moved there over two thirds of ``dur_s`` on a reed without its pad, its modes
        critically damped (the pad's layer would take tens of ms to let the blade creep there),
        then the speeds zeroed and the pad back. In Python for either engine (~1000 reed steps):
        the start of a take is the same state for both. The tracks are left unset."""
        n = int(dur_s / self.reed.dt)
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.clip(np.arange(n) / (2 * n / 3), 0.0, 1.0))
        if pad_mm is not None:
            self.pad_a_mm = float(pad_mm)
        p0 = self.press
        self.track = None
        self._refactor(settling=True)
        logging, self.logging = self.logging, False
        for k in range(n):
            self.press = p0 + (press_m - p0) * float(ramp[k])
            lf.TissueReed.step(self, 0.0)
        self.logging = logging
        self.press = float(press_m)
        self.reed.v[:] = 0.0
        self.reed.acc[:] = 0.0
        self._n_step = 0
        self._refactor()
        self.refactors = 0

    def reset(self) -> None:
        super().reset()
        self.press = 0.0
        self.track = None
        self._i_run = 0
        if self.press0:
            self.settle(self.press0)

    # the Rust loop's side (tutti.woodwind.depth.shell_rust)
    def live_arrays(self) -> dict:
        r, d = self.reed, self._d
        tr = self.track or (np.full(1, self.press), np.full(1, self.pad_a_mm))
        return {
            "live_every": float(CTRL_EVERY), "live_eps": PAD_EPS_MM,
            "live_pad_len": self.pad_len_mm, "live_taper": self.taper_mm,
            "live_pad_c": float(self.spec["c"]), "live_pad_m": float(self.spec["m"]),
            "live_pad_a": self.pad_a_mm, "live_pad_x": self.pad_x, "live_pad_g": self.pad_g,
            "live_omega2": r.omega**2, "live_c_d": r.c[d], "live_fp_r": r.fp_r,
            "live_tg_r": r.tongue_r, "live_lam0_r": r._lam0_k * r.k_eff,
            "live_press_t": tr[0], "live_pad_t": tr[1], "live_i0": float(self._i_run),
        }  # fmt: skip

    def live_state(self, state: dict, n: int) -> None:
        """After a Rust run of n tube steps: the press, the pad's place and the tracks' place."""
        self._i_run += n
        self.press = float(state["live_press"])
        self.refactors += int(state["live_refactors"])
        if abs(float(state["live_pad_a"]) - self.pad_a_mm) > 0:
            self.pad_a_mm = float(state["live_pad_a"])
            self._refactor()
            self.refactors -= 1


def reference(variant: str = PAD, press_max_m: float = 0.0, taper_mm: float = 0.0,
              span_mm: tuple[float, float] | None = None) -> LiveReed:  # fmt: skip
    """The reference build wrapped (``variant``: the pad's name, as bassoon_lip_follow's)."""
    import bassoon_shell_play as sp

    var, k_lip = lf.seam_var()
    sr = sp.build(F_REF_N, False, k_lip=k_lip, var=var)
    return LiveReed(sr, lf.parse(variant) | {"log": True}, lf.gauss(), press_max_m, taper_mm,
                    span_mm)  # fmt: skip


def for_force(force_n: float, spec: dict) -> LiveReed:
    """The reference build pressed to ``force_n`` (a ``live`` variant of bassoon_lip_follow)."""
    import bassoon_shell_play as sp

    var, k_lip = lf.seam_var()
    press = float(press_of(force_n))
    t = LiveReed(sp.build(F_REF_N, False, k_lip=k_lip, var=var), spec | {"log": True}, lf.gauss(),
                 max(press, 0.0))  # fmt: skip
    t.press0 = press
    return t


# ---- checks -------------------------------------------------------------------------------------


def static(forces: list[float]) -> None:
    """The reference build pressed to each force, settled with no breath, against the true
    build at that force: the slit's rest area, the tip row's gaps, the lip's force."""
    import bassoon_shell_play as sp

    var, k_lip = lf.seam_var()
    press_table(more=tuple(forces))
    print(f"the reference: the build at {F_REF_N} N. Each force: the true build | the reference "
          "pressed to its lip height")  # fmt: skip
    print("force N | press um | area mm2: true, pressed (x true) | lip N pressed (x true) | "
          "tip gaps' rms miss um (of rms um) | contacts held: true, pressed")  # fmt: skip
    out = []
    for f in forces:
        true = sp.build(f, False, k_lip=k_lip, var=var)
        press = float(press_of(f))
        t = reference(press_max_m=max(press, 0.0))
        t.reset()
        t.settle(press)
        r = t.reed
        gap = np.asarray(r.tip_w_now)
        area = float(2 * np.dot(r.tip_w, np.maximum(gap, 0.0)))
        miss = float(np.sqrt(np.mean((gap - true.tip_rest) ** 2)))
        held = int(true.rest["act"][true.c_vert].sum()) if true._has_lam0 else 0
        row = {"force_n": f, "press_um": press * 1e6, "area_true_mm2": true.area_rest * 1e6,
               "area_mm2": area * 1e6, "lip_n": t.lip_n(), "gap_miss_um": miss * 1e6,
               "gap_rms_um": float(np.sqrt(np.mean(true.tip_rest**2))) * 1e6,
               "held_true": held, "held": int(np.sum(r.active))}  # fmt: skip
        out.append(row)
        print(f"{f:5.2f} | {row['press_um']:+7.1f} | {row['area_true_mm2']:6.3f} "
              f"{row['area_mm2']:6.3f} ({area / true.area_rest:5.3f}) | {row['lip_n']:5.2f} "
              f"({row['lip_n'] / f:5.3f}) | {row['gap_miss_um']:5.2f} ({row['gap_rms_um']:6.1f}) | "
              f"{held:3d} {row['held']:3d}", flush=True)  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "static.json").write_text(json.dumps({"f_ref_n": F_REF_N, "rows": out}, indent=1),
                                     encoding="utf-8", newline="\n")  # fmt: skip


# ---- playing ------------------------------------------------------------------------------------


def _path(pts, t: np.ndarray) -> np.ndarray:
    a = np.array(pts, float)
    return np.interp(t, a[:, 0], a[:, 1])


def perform(args: tuple) -> dict:
    """A take on a tube with the lip moving. ``notes``: [(name, t_s)] (the first tongued, the
    rest slurred: the fingers start at t_s); ``breath``: [(t s, Pa)]; ``lip``: [(t s, force N)];
    ``pad``: [(t s, front edge mm)] or None (the variant's place held); linear between the
    points. Returns the radiated sound (48 kHz), the mouthpiece pressure, the reed's area and
    the lip's force (traces), and the inputs' tracks."""
    name, tube, notes, dur_s, breath, lip, pad, opts = args
    import bassoon_b3 as b3
    import bassoon_perform as bp
    import bassoon_shell_play as sp
    from scipy import signal

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind import bassoon_tuned as btd
    from tutti.woodwind.air import FS_SIM, Controls

    variant = opts.get("variant", PAD)
    engine = opts.get("engine", lf.ENGINE)
    path = lf.OUT / "tubes" / f"{tube}.json"
    spec = json.loads(path.read_text(encoding="utf-8"))["spec"]
    body = btd.body_from_spec(spec)
    n = int(dur_s * FS_SIM)
    t = np.arange(n) / FS_SIM
    nts = [bp.Note(nm, ts) for nm, ts in notes]
    area = bp.hole_areas(body, nts, n, spec, int(opts.get("seed", 1)))
    pm = _path(breath, t) * (1 + int(opts.get("draw", 0)) * lf.NUDGE)
    mouth = np.clip(t / b3.RISE_S, 0.0, 1.0) * pm
    tongue = b3.attack(t, float(pm[0]), "tongued")[1]
    force = _path(lip, t)
    press = press_of(force)
    pad_t = None if pad is None else _path(pad, t)
    span = None if pad is None else (float(pad_t.min()), float(pad_t.max()))
    taper = float(opts.get("taper_mm", TAPER_MM if pad is not None else 0.0))
    reed = reference(variant, max(float(press.max()), 0.0), taper, span)
    lf.ENGINE = engine
    reed.reset()
    reed.settle(float(press[0]), None if pad is None else float(pad_t[0]))
    reed.set_tracks(press, pad_t)
    channel = body.reed_channel_m3()
    pump = br.RHO * br.C * br.C * abs(reed.vol_compliance_m3_pa)
    veq = br.GROTHE_VEQ_M3 if body.veq_m3 is None else body.veq_m3
    lump = max(veq - channel - pump, 0.0)
    flow = dataclasses.replace(br.embouchure(F_REF_N), s0_m2=reed.flow_area_rest, volume_m3=lump)
    ctl = Controls(mouth, tongue, hole_area_m2=area)
    bore = body.bore(reed=True)
    t0 = time.perf_counter()
    if engine == "rust":
        from tutti.woodwind.depth import shell_rust

        out = shell_rust.simulate(bore, ctl, flow, reed, chimneys=True, log_every=lf.LOG_EVERY)
    else:
        sp._DEEP["reed"] = reed
        out = br.simulate(bore, ctl, flow, chimneys=True)
    el = time.perf_counter() - t0
    rad = signal.decimate(out["radiated"], 2, ftype="fir")
    dec = b3.DEC
    return {
        "name": name, "tube": tube, "notes": notes, "dur_s": dur_s, "variant": variant,
        "engine": engine, "elapsed_s": el, "refactors": reed.refactors,
        "radiated": rad.astype(np.float32), "fs_rad": FS_SIM / 2,
        "mouthpiece": signal.decimate(out["mouthpiece"], dec, ftype="fir").astype(np.float32),
        "area": (out["reed"][::dec] / reed.flow_area_rest).astype(np.float32),
        "fs_trace": FS_SIM / dec,
        "f_lip": np.asarray(reed.log["f_lip"], np.float32), "fs_log": FS_SIM / lf.LOG_EVERY,
        "breath_pa": pm[::dec].astype(np.float32), "force_n": force[::dec].astype(np.float32),
        "pad_mm": None if pad_t is None else pad_t[::dec].astype(np.float32),
    }  # fmt: skip


def track(r: dict, win_s: float = 0.05, hop_s: float = 0.025) -> dict:
    """The take heard in frames: time, the mouthpiece's harmonic f0 (Hz, nan where there is no
    pitch), the radiated level (dB)."""
    import bassoon_reed_check as chk

    x, fs = np.asarray(r["mouthpiece"], float), float(r["fs_trace"])
    y, fr = np.asarray(r["radiated"], float), float(r["fs_rad"])
    w, hop = int(win_s * fs), int(hop_s * fs)
    ts, f0s, lv = [], [], []
    for i in range(0, x.size - w, hop):
        seg = x[i : i + w] - x[i : i + w].mean()
        f0, _ = chk.harmonic_f0(seg, fs, fmin=40.0)
        tm = (i + w / 2) / fs
        j0, j1 = int((tm - win_s / 2) * fr), int((tm + win_s / 2) * fr)
        ts.append(tm)
        f0s.append(f0 if math.isfinite(f0) and f0 > 0 else np.nan)
        lv.append(20 * math.log10(float(np.std(y[max(j0, 0) : j1])) + 1e-12))
    return {"t": np.array(ts), "f0": np.array(f0s), "level_db": np.array(lv)}


# ---- the played check: the live reed against the true builds ---------------------------------

SHOWN = ("1-1.4k", "1.4-2k", "2-4k", "4-8k")
PLACES = "place_lip-u1.json"  # the lines per place (bassoon_lip_map.py place --save; B-221)
MOVED_PAD = "pad4.5-12.5_c1.4e5"  # check_moved's place between the standard pad and the loud end


def check_points(notes: list[str], draws: int, jobs: int, tube: str = TUBE) -> None:
    """Each note's in-tune line at its soft end, middle and loud end: the reference build pressed
    to the point's force (the ``live`` variant) against the true build's draws in the map: the
    same tongued whole note, its pitch, level and bands. live/check_points.json."""
    import bassoon_lip_map as lm

    lines = json.loads((lm.OUT / LINES).read_text(encoding="utf-8"))["lines"]
    g = lm.gathered(lm.load(tube))
    pts = []
    for n in notes:
        ps = sorted(lines[n]["points"], key=lambda q: q["level_db"])
        for q in {id(q): q for q in (ps[0], ps[len(ps) // 2], ps[-1])}.values():
            pts.append((n, q["variant"], q["variant"].replace(PAD, PAD + "_live"), q["pm_pa"]))
    todo = [(n, live, pm, tube, k, 1.5) for n, _v, live, pm in pts for k in range(draws)]
    print(f"{len(todo)} live runs ({len(pts)} points x {draws} draws) on {tube}", flush=True)
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(lm.point, todo, chunksize=1))
    print(f"done in {time.perf_counter() - t0:.0f} s")
    gl = lm.gathered(rows)
    print("note lip N kPa | true: draws whole, cents, dB | live: draws whole, cents, dB | live - "
          "true: cents, dB, " + " ".join(SHOWN))  # fmt: skip
    out, dc, dl, db = [], [], [], []
    for n, v, live, pm in pts:
        a, b = g.get((n, v, round(pm))), gl.get((n, live, round(pm)))
        row = {"note": n, "variant": v, "pm_pa": pm, "true": a, "live": b}
        out.append(row)
        if not (a and b and a["whole"] and b["whole"]):
            print(f"{n:4} {lm.force_of(n, v):5.2f} {pm / 1e3:4.2f} | true {a and a['outcomes']} | "
                  f"live {b and b['outcomes']}")  # fmt: skip
            continue
        bands = [b["bands_db"][k] - a["bands_db"][k] for k in SHOWN]
        dc.append(b["cents"] - a["cents"])
        dl.append(b["level_db"] - a["level_db"])
        db.append(bands)
        print(f"{n:4} {lm.force_of(n, v):5.2f} {pm / 1e3:4.2f} | {a['whole']}/{a['n']} "
              f"{a['cents']:+6.1f} {a['level_db']:+6.1f} | {b['whole']}/{b['n']} "
              f"{b['cents']:+6.1f} {b['level_db']:+6.1f} | {dc[-1]:+5.1f} {dl[-1]:+5.2f} "
              + " ".join(f"{x:+5.1f}" for x in bands))  # fmt: skip
    same = sum(
        1
        for r in out
        if r["true"]
        and r["live"]
        and r["true"]["whole"] == r["true"]["n"]
        and r["live"]["whole"] == r["live"]["n"]
    )
    if dc:
        db_ = np.abs(np.array(db))
        print(f"{same} of {len(out)} points a whole note in every draw of both; the pitch's miss "
              f"median {np.median(np.abs(dc)):.1f} c, worst {np.max(np.abs(dc)):.1f}; the level's "
              f"{np.median(np.abs(dl)):.2f} dB, worst {np.max(np.abs(dl)):.2f}; the bands' "
              f"{np.median(db_):.1f} dB, worst {db_.max():.1f}")  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check_points.json").write_text(
        json.dumps({"tube": tube, "points": out, "rows": rows}, indent=1, default=float),
        encoding="utf-8", newline="\n")  # fmt: skip


def held(r: dict, t0_s: float) -> dict:
    """A take's held end from ``t0_s``: the pitch (cents of its last note), the level, the bands
    (measured as the map's points are)."""
    import bassoon_lip_map as lm

    from tutti.core.common import FS

    tr = track(r)
    note = r["notes"][-1][0]
    m = (tr["t"] >= t0_s + 0.1) & np.isfinite(tr["f0"])
    x = np.asarray(r["radiated"], float)
    i0 = int(t0_s * FS)
    out = {"cents": float(np.median(1200 * np.log2(tr["f0"][m] / _hz(note)))) if m.any() else None,
           "level_db": float(20 * np.log10(np.std(x[i0:]) + 1e-12))}  # fmt: skip
    try:
        out["bands_db"] = lm.bands_of(x[max(i0 - int(0.4 * FS), 0) :], note, FS)
    except Exception as exc:  # noqa: BLE001 (a clip the band measure can't read)
        out["bands_error"] = repr(exc)
    return out


def _moved(args: tuple) -> dict:
    r = perform(args)
    return {"name": r["name"], "refactors": r["refactors"], "elapsed_s": r["elapsed_s"],
            **held(r, args[-1]["hold_from_s"])}  # fmt: skip


def check_moved(notes: list[str], jobs: int, tube: str = TUBE) -> None:
    """The pad's place at run time against the builds with the pad there: per note the loudest
    point on the line of each further-back pad, played (a) with the live pad set there from the
    start, a hard window, (b) the same with the moving pad's tapered window, (c) moved there from
    the standard pad's loud end over 0.5 s with the lip and the breath, then held; the held
    note's pitch, level and bands against the true build's draws. live/check_moved.json."""
    import bassoon_lip_map as lm

    places = json.loads((lm.OUT / PLACES).read_text(encoding="utf-8"))["lines"]
    jobs_, ref = [], {}
    for n in notes:
        v = places.get(n)
        if not v or not v["pads"].get(PAD):
            continue
        q0 = max(v["pads"][PAD], key=lambda q: q["level_db"])
        want = {v["dial"][-1]["pad"], MOVED_PAD}  # the dial's loud end and one place between
        for pad, pts in v["pads"].items():
            if pad == PAD or not pts or pad not in want:
                continue
            q = max(pts, key=lambda q: q["level_db"])
            mm = lm.pad_mm(pad)
            for kind, taper in (("at", 0.0), ("taper", TAPER_MM), ("moved", TAPER_MM)):
                name = f"{n}_{mm:g}mm_{kind}"
                ref[name] = q | {"note": n, "pad_mm": mm, "kind": kind}
                if kind == "moved":

                    def path(a: float, b: float) -> list[tuple[float, float]]:
                        return [(0.0, a), (0.5, a), (1.0, b), (2.2, b)]

                    args = (name, tube, [(n, 0.0)], 2.2, path(q0["pm_pa"], q["pm_pa"]),
                            path(q0["force_n"], q["force_n"]), path(lm.pad_mm(PAD), mm),
                            {"taper_mm": taper, "hold_from_s": 1.2})  # fmt: skip
                else:
                    args = (name, tube, [(n, 0.0)], 1.5, [(0.0, q["pm_pa"]), (1.5, q["pm_pa"])],
                            [(0.0, q["force_n"]), (1.5, q["force_n"])], [(0.0, mm), (1.5, mm)],
                            {"taper_mm": taper, "hold_from_s": 0.5})  # fmt: skip
                jobs_.append(args)
    print(f"{len(jobs_)} takes on {tube}", flush=True)
    press_table(jobs)
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(_moved, jobs_, chunksize=1))
    print("take | the true build: cents, dB | live - true: cents, dB, " + " ".join(SHOWN)
          + " | refactors")  # fmt: skip
    out = []
    miss: dict[str, list] = {}
    for r in rows:
        q = ref[r["name"]]
        row = {**r, "true": {k: q[k] for k in ("variant", "force_n", "pm_pa", "cents", "level_db",
                                                "bands_db")}}  # fmt: skip
        out.append(row)
        if r.get("cents") is None or not r.get("bands_db"):
            print(f"{r['name']:22} | {q['cents']:+6.1f} {q['level_db']:+6.1f} | no pitch")
            miss.setdefault(q["kind"], []).append(None)
            continue
        bands = [r["bands_db"][k] - q["bands_db"][k] for k in SHOWN]
        d = (r["cents"] - q["cents"], r["level_db"] - q["level_db"], *bands)
        miss.setdefault(q["kind"], []).append(d)
        print(
            f"{r['name']:22} | {q['cents']:+6.1f} {q['level_db']:+6.1f} | {d[0]:+5.1f} "
            f"{d[1]:+5.2f} " + " ".join(f"{x:+5.1f}" for x in bands) + f" | {r['refactors']}"
        )
    for kind, ds in miss.items():
        ok = np.abs(np.array([d for d in ds if d is not None]))
        if ok.size:
            print(f"{kind}: {len(ok)} of {len(ds)} with a pitch; the pitch's miss median "
                  f"{np.median(ok[:, 0]):.1f} c, worst {ok[:, 0].max():.1f}; the level's "
                  f"{np.median(ok[:, 1]):.2f} dB, worst {ok[:, 1].max():.2f}; the bands' "
                  f"{np.median(ok[:, 2:]):.1f} dB, worst {ok[:, 2:].max():.1f}")  # fmt: skip
    (OUT / "check_moved.json").write_text(json.dumps({"tube": tube, "takes": out}, indent=1,
                                                     default=float),
                                          encoding="utf-8", newline="\n")  # fmt: skip


# ---- a note's embouchure law, swells and phrases ---------------------------------------------

LINES = "line_lip-u1.json"  # the in-tune lines (bassoon_lip_map.py line --save; LEDGER B-218)
HOLD_S, MOVE_S = 0.7, 2.5  # a swell: soft held, to loud, held, back to soft, held
PHRASES = {
    # invented, each isolating one thing: (notes, seconds a note, the dynamic along it 0..1)
    "scale_medium": (["C3", "D3", "E3", "F3", "G3", "F3", "E3", "D3", "C3"], 0.45, (0.5, 0.5)),
    "arpeggio_cresc": (["C2", "E2", "G2", "C3", "E3", "G3"], 0.6, (0.1, 0.9)),
    "arpeggio_dim": (["G3", "E3", "C3", "G2", "E2", "C2"], 0.6, (0.9, 0.1)),
    "fifth_soft_loud": (["G2", "D3", "G2", "D3"], 0.7, (0.15, 0.85)),
}


KNOT_DB = 1.0  # the path's knots are at least this far apart in level


def law(note: str, lines: dict | None = None) -> dict:
    """The note's embouchure along its in-tune line (B-218). ``knots``: [(level dB, lip force N,
    breath Pa)]: the line's softest point, then per lip force the line's point nearest the
    straight line breath kPa = a + b x lip force N (least squares over the line's points), each
    at least KNOT_DB over the last, to the line's loudest point. Every knot is a played,
    in-tune, steady point: the straight line itself misses the soft end's breath by its fit
    error, and the soft end is near the threshold."""
    if lines is None:
        import bassoon_lip_map as lm

        lines = json.loads((lm.OUT / LINES).read_text(encoding="utf-8"))["lines"]
    pts = sorted(lines[note]["points"], key=lambda q: q["level_db"])
    f = np.array([q["force_n"] for q in pts])
    pm = np.array([q["pm_pa"] for q in pts]) / 1e3
    lv = np.array([q["level_db"] for q in pts])
    b, a = np.polyfit(f, pm, 1)
    by: dict[float, list[int]] = {}
    for k in range(len(pts)):
        by.setdefault(round(float(f[k]), 2), []).append(k)
    near = [min(ks, key=lambda k: abs(pm[k] - (a + b * f[k]))) for _, ks in
            sorted(by.items(), reverse=True)]  # fmt: skip
    last = len(pts) - 1
    order = [0] + [k for k in near if f[last] + 1e-9 < f[k] < f[0] - 1e-9] + [last]
    knots: list[tuple[float, float, float]] = []
    for k in order:
        if knots and lv[k] < knots[-1][0] + KNOT_DB:
            if k != last:
                continue
            if len(knots) > 1:
                knots.pop()  # the loudest point is the end
        knots.append((float(lv[k]), float(f[k]), float(pm[k] * 1e3)))
    return {"a_kpa": float(a), "b_kpa_n": float(b), "f_soft_n": knots[0][1],
            "f_loud_n": knots[-1][1], "rms_kpa": float(np.std(pm - (a + b * f))),
            "level_soft_db": knots[0][0], "level_loud_db": knots[-1][0],
            "points": len(pts), "knots": knots}  # fmt: skip


def at(lw: dict, dyn: float) -> tuple[float, float]:
    """(lip force N, breath Pa) at a dynamic between the line's soft end (0) and loud end (1):
    the dynamic is the level's share of the line's range in dB, linear between the knots."""
    k = np.array(lw["knots"])
    lv = k[0, 0] + float(np.clip(dyn, 0.0, 1.0)) * (k[-1, 0] - k[0, 0])
    return float(np.interp(lv, k[:, 0], k[:, 1])), float(np.interp(lv, k[:, 0], k[:, 2]))


def dial(note: str, places: dict | None = None) -> dict | None:
    """The note's loud end with the lip's place free (B-221): the loudest point on the in-tune
    line of any place, if it is further back and at least 1 dB over the standard pad's loudest;
    ``d1``: the standard line's share of the whole range (dB)."""
    import bassoon_lip_map as lm

    if places is None:
        places = json.loads((lm.OUT / PLACES).read_text(encoding="utf-8"))["lines"]
    v = places.get(note)
    if not v or not v["pads"].get(PAD):
        return None
    std = sorted(v["pads"][PAD], key=lambda q: q["level_db"])
    hi = v["dial"][-1]
    if hi["pad"] == PAD or hi["level_db"] < std[-1]["level_db"] + 1.0:
        return None
    d1 = (std[-1]["level_db"] - std[0]["level_db"]) / (hi["level_db"] - std[0]["level_db"])
    return {"d1": float(d1), "pad_mm": lm.pad_mm(hi["pad"]), "force_n": hi["force_n"],
            "pm_pa": hi["pm_pa"], "level_db": hi["level_db"]}  # fmt: skip


def at_dial(lw: dict, dl: dict | None, dyn: float) -> tuple[float, float, float]:
    """(lip force N, breath Pa, the pad's front edge mm) at a dynamic 0..1 with the place free:
    the standard pad's law up to ``d1``, then straight to the dial's loud end (both ends are in
    tune in the map; between them the pitch is the player's to trim, ``retrim``)."""
    mm0 = float(PAD[3:].split("-")[0])
    if dl is None:
        return (*at(lw, dyn), mm0)
    if dyn <= dl["d1"]:
        return (*at(lw, dyn / dl["d1"]), mm0)
    w = (dyn - dl["d1"]) / (1.0 - dl["d1"])
    f1, pm1 = at(lw, 1.0)
    return (f1 + w * (dl["force_n"] - f1), pm1 + w * (dl["pm_pa"] - pm1),
            mm0 + w * (dl["pad_mm"] - mm0))  # fmt: skip


def swell_job(note: str, tube: str = TUBE, draw: int = 0, trim_kpa=None, pad=None,
              variant: str = PAD) -> tuple:  # fmt: skip
    """A swell on one note along its law: soft, to loud, back to soft. ``trim_kpa``: [(dyn,
    breath's correction kPa)] added along the path (the player's ear, ``retrim``); ``pad``:
    (front edge mm at the soft end, at the loud end): the lip's place moved with the dynamic on
    the standard pad's law, or "dial": the note's own loud end with the place free (``dial``)."""
    lw = law(note)
    dl = dial(note) if pad == "dial" else None
    times = np.cumsum([0.0, HOLD_S, MOVE_S, HOLD_S, MOVE_S, HOLD_S])
    dyn_at = [0.0, 0.0, 1.0, 1.0, 0.0, 0.0]
    ts, ds = [], []
    legs = list(zip(times, dyn_at, strict=True))
    for (t0, d0), (t1, d1) in zip(legs[:-1], legs[1:], strict=True):
        k = 11 if d0 != d1 else 2
        ts += list(np.linspace(t0, t1, k)[:-1])
        ds += list(np.linspace(d0, d1, k)[:-1])
    ts.append(float(times[-1]))
    ds.append(dyn_at[-1])
    lip, breath, pads = [], [], []
    for t, d in zip(ts, ds, strict=True):
        f, pm, mm = at_dial(lw, dl, d)
        if trim_kpa:
            pm += 1e3 * float(np.interp(d, [x for x, _ in trim_kpa], [y for _, y in trim_kpa]))
        lip.append((float(t), f))
        breath.append((float(t), pm))
        if pad == "dial":
            pads.append((float(t), mm))
        elif pad:
            pads.append((float(t), pad[0] + d * (pad[1] - pad[0])))
    tag = "_dial" if pad == "dial" else "_place" if pad else ""
    name = f"swell_{note}{tag}" + ("_trim" if trim_kpa else "") + (f"_d{draw}" if draw else "")
    opts = {"draw": draw, "variant": variant, "dyn": list(zip(ts, ds, strict=True)),
            "dial": dl}  # fmt: skip
    return (name, tube, [(note, 0.0)], float(times[-1]), breath, lip, pads or None, opts)


def phrase_job(name: str, tube: str = TUBE, draw: int = 0) -> tuple:
    """A slurred phrase: each note at its own law's embouchure for the phrase's dynamic there,
    the lip and the breath moved over the legato's breath time as the fingers start."""
    from tutti.woodwind import air

    notes, each_s, (d0, d1) = PHRASES[name]
    ramp = air.LEGATO_BREATH_S
    first = each_s + 0.3  # the first note's attack
    starts = [0.0] + [first + each_s * k for k in range(len(notes) - 1)]
    dur = starts[-1] + each_s + 0.4
    lip, breath, dyn = [], [], []
    for k, (n, t0) in enumerate(zip(notes, starts, strict=True)):
        d = d0 + (d1 - d0) * k / max(len(notes) - 1, 1)
        f, pm = at(law(n), d)
        if k:
            lip.append((t0, lip[-1][1]))
            breath.append((t0, breath[-1][1]))
        lip.append((t0 + (ramp if k else 0.0), f))
        breath.append((t0 + (ramp if k else 0.0), pm))
        dyn.append((n, t0, d, f, pm))
    lip.append((dur, lip[-1][1]))
    breath.append((dur, breath[-1][1]))
    return (f"phrase_{name}" + (f"_d{draw}" if draw else ""), tube,
            list(zip(notes, starts, strict=True)), dur, breath, lip, None,
            {"draw": draw, "plan": dyn})  # fmt: skip


def _hz(note: str) -> float:
    import bassoon_b3 as b3

    return float(b3.hz(b3.midi(note)))


def judge(r: dict, opts: dict) -> dict:
    """A take's frames against its notes: per note (after 0.15 s of it) the pitch's median and
    worst miss (cents), the share of frames within 15 c and off the note (past 50 c or no
    pitch), the level's range; for a swell also the level at its soft and loud holds."""
    tr = track(r)
    t, f0, lv = tr["t"], tr["f0"], tr["level_db"]
    notes = r["notes"]
    out = {"notes": []}
    for k, (n, t0) in enumerate(notes):
        t1 = notes[k + 1][1] if k + 1 < len(notes) else r["dur_s"]
        m = (t >= t0 + 0.15) & (t < t1 - 0.02)
        c = 1200 * np.log2(f0[m] / _hz(n))
        ok = np.isfinite(c)
        on = ok & (np.abs(c) <= 50)
        out["notes"].append({
            "note": n, "frames": int(m.sum()),
            "cents_median": float(np.median(c[on])) if on.any() else None,
            "cents_lo": float(c[on].min()) if on.any() else None,
            "cents_hi": float(c[on].max()) if on.any() else None,
            "in_tune_share": float(np.mean(ok & (np.abs(c) <= 15))) if m.any() else 0.0,
            "off_share": float(np.mean(~on)) if m.any() else 1.0,
            "level_lo_db": float(lv[m].min()) if m.any() else None,
            "level_hi_db": float(lv[m].max()) if m.any() else None,
        })  # fmt: skip
    if "dyn" in opts:  # a swell: the holds' levels and the pitch along the dynamic
        td = np.array(opts["dyn"])
        d = np.interp(t, td[:, 0], td[:, 1])
        c = 1200 * np.log2(f0 / _hz(notes[0][0]))
        hold = lambda a, b: float(np.median(lv[(t >= a + 0.2) & (t < b)]))  # noqa: E731
        soft, loud, back = hold(0.0, HOLD_S), hold(HOLD_S + MOVE_S, 2 * HOLD_S + MOVE_S), \
            hold(2 * HOLD_S + 2 * MOVE_S, r["dur_s"])  # fmt: skip
        up = (t >= HOLD_S) & (t < HOLD_S + MOVE_S)
        down = (t >= 2 * HOLD_S + MOVE_S) & (t < 2 * HOLD_S + 2 * MOVE_S)
        bins = np.linspace(0.0, 1.0, 6)
        prof = []
        for a, b in zip(bins[:-1], bins[1:], strict=True):
            row = []
            for leg in (up, down):
                m = leg & (d >= a) & (d <= b) & np.isfinite(c) & (np.abs(c) <= 50)
                row.append(float(np.median(c[m])) if m.any() else None)
            prof.append([float(0.5 * (a + b)), *row])
        out.update(level_soft_db=soft, level_loud_db=loud, level_back_db=back,
                   range_db=loud - soft, cents_by_dyn=prof)  # fmt: skip
    return out


def _take(args: tuple) -> dict:
    """A take performed, judged and kept (live/takes/<name>.npz: the sound and the traces)."""
    r = perform(args)
    res = judge(r, args[-1])
    path = OUT / "takes"
    path.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path / f"{r['name']}.npz", radiated=r["radiated"], fs_rad=r["fs_rad"],
                        mouthpiece=r["mouthpiece"], area=r["area"], fs_trace=r["fs_trace"],
                        f_lip=r["f_lip"], fs_log=r["fs_log"], breath_pa=r["breath_pa"],
                        force_n=r["force_n"])  # fmt: skip
    return {"name": r["name"], "tube": r["tube"], "notes": r["notes"], "dur_s": r["dur_s"],
            "variant": r["variant"], "engine": r["engine"], "elapsed_s": r["elapsed_s"],
            "refactors": r["refactors"], "breath": args[4], "lip": args[5], "pad": args[6],
            "opts": {k: v for k, v in args[-1].items() if k != "dyn"}, **res}  # fmt: skip


def run_takes(jobs_: list[tuple], jobs: int, out: str) -> list[dict]:
    """Takes in a pool, their rows merged into live/<out>.json by name."""
    path = OUT / f"{out}.json"
    rows = {r["name"]: r for r in (json.loads(path.read_text(encoding="utf-8"))
                                   if path.exists() else [])}  # fmt: skip
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for r in ex.map(_take, jobs_):
            rows[r["name"]] = r
            print(f"[{time.perf_counter() - t0:5.0f} s] {r['name']}: " + show(r), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(list(rows.values()), indent=1, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    return list(rows.values())


def show(r: dict) -> str:
    def c(v):
        return " --" if v is None else f"{v:+4.0f}"

    if "range_db" in r:
        n = r["notes"][0]
        prof = " ".join(f"{c(u)}/{c(v)}" for _, u, v in r["cents_by_dyn"])
        return (f"soft {r['level_soft_db']:+6.1f} loud {r['level_loud_db']:+6.1f} back "
                f"{r['level_back_db']:+6.1f} dB (range {r['range_db']:4.1f}); in tune "
                f"{n['in_tune_share']:.2f}, off {n['off_share']:.2f}; cents up/down by dynamic: "
                f"{prof}")  # fmt: skip
    return "; ".join(f"{n['note']} {c(n['cents_median'])} c ({c(n['cents_lo'])}..{c(n['cents_hi'])}"
                     f") in {n['in_tune_share']:.2f} off {n['off_share']:.2f}"
                     for n in r["notes"])  # fmt: skip


TRIM_MIN_SLOPE = 30.0  # cents per kPa: under this the breath is no lever on the pitch (A#1-B2:
# 5-26 c per kPa; C3 up 36-86) and the swell is left as the map gives it. Tried at 15: C2, C#2,
# E2 and A#2 (17-26 c per kPa) lost their soft ends to a trim of -0.6 kPa (B-223)
TRIM_MAX_KPA = 0.75  # the trim's limit either way


def retrim(row: dict, slope_c_kpa: float) -> list[tuple[float, float]] | None:
    """The player's ear: the breath's correction along the dynamic that would bring the swell's
    pitch to zero (the mean of the way up and the way down, through the map's slope of pitch
    against breath, cents per kPa), added to the row's own trim, within TRIM_MAX_KPA. None where
    the breath is no lever (TRIM_MIN_SLOPE)."""
    if slope_c_kpa < TRIM_MIN_SLOPE:
        return None
    old = row["opts"].get("trim_kpa") or [(0.0, 0.0), (1.0, 0.0)]
    out = []
    for d, up, down in row["cents_by_dyn"]:
        v = [x for x in (up, down) if x is not None]
        was = float(np.interp(d, [x for x, _ in old], [y for _, y in old]))
        new = was - (float(np.mean(v)) / slope_c_kpa if v else 0.0)
        out.append((d, float(np.clip(new, -TRIM_MAX_KPA, TRIM_MAX_KPA))))
    return out


def listen(outs: list[str], sub: str = "listen") -> None:
    """The kept takes as files at -20 LUFS (live/<sub>/<name>.wav), from the rows' files
    ``outs``; a swell whose trimmed take exists is left out."""
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    rows = [r for out in outs
            for r in json.loads((OUT / f"{out}.json").read_text(encoding="utf-8"))]  # fmt: skip
    names = {r["name"] for r in rows}
    (OUT / sub).mkdir(parents=True, exist_ok=True)
    import bassoon_b3 as b3

    from tutti.woodwind import describe as ds

    lines = [
        "The lip at run time (bassoon_lip_live.py; LEDGER B-222, B-223). Every file at "
        "-20 LUFS over its whole length, so the dynamics inside a file are as played.",
        "",
        "swell_<note>: one tongued note, soft 0.7 s, to loud over 2.5 s, 0.7 s, back over "
        "2.5 s, 0.7 s; the lip's force and the breath move, the pad at its standard place.",
        "swell_<note>_dial: the same with the lip's place moved back to the note's loud end.",
        "..._trim: the breath corrected from the untrimmed take's pitch (the player's ear); "
        "it replaces the untrimmed take here.  ..._d<k>: another draw.",
        "phrase_<name>: slurred, each note at its own embouchure for the dynamic there.",
        "Each line: the take's numbers, then (single notes) the describer's screen. Its "
        "'below' on A#1-F#2 is its word for every low bassoon note here (the map's steady "
        "in-tune points read the same): not counted as a fault. It reads a take against its "
        "loud body (speaking = within 10 dB of it), so on a wide swell it times only the loud "
        "part and may call the crescendo a slow start.",
        "",
    ]
    done = 0
    for r in rows:
        base, draw = re.fullmatch(r"(.*?)(_d\d+)?", r["name"]).groups()
        path = OUT / "takes" / f"{r['name']}.npz"
        if base + "_trim" + (draw or "") in names or not path.exists():
            continue
        z = np.load(path)
        x = np.asarray(z["radiated"], float)
        assert abs(float(z["fs_rad"]) - FS) < 1e-6
        x = x[int(0.06 * FS) :]
        sf.write(OUT / sub / f"{r['name']}.wav", (x * loudness_gain(x)).astype(np.float32), FS)
        line = f"{r['name']}.wav  <- {' '.join(n['note'] for n in r['notes'])} | {show(r)}"
        if len(r["notes"]) == 1:  # the describer hears one note at a time
            try:
                line += " | " + ds.sentence(ds.describe(x, FS, b3.midi(r["notes"][0]["note"])))
            except Exception as exc:  # noqa: BLE001 (a silent clip has nothing to describe)
                line += f" | - ({type(exc).__name__})"
        lines.append(line)
        done += 1
    (OUT / sub / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                          newline="\n")  # fmt: skip
    print(f"{done} files in {OUT / sub}")


def main() -> None:
    import bassoon_lip_map as lm

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "cmd", choices=["table", "static", "law", "swell", "phrase", "listen", "check", "moved"]
    )
    ap.add_argument("--forces", type=float, nargs="+",
                    default=[1.26, 1.81, 2.41, 3.01, 3.61, 4.21, 4.82, 5.42, 6.02, 7.22,
                             8.69])  # fmt: skip
    ap.add_argument("--notes", nargs="+", default=None)
    ap.add_argument("--names", nargs="+", default=list(PHRASES))
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--draw0", type=int, default=0, help="the first draw's number")
    ap.add_argument("--place", type=float, nargs=2, default=None, metavar=("SOFT_MM", "LOUD_MM"),
                    help="swell: the pad's front edge at the soft and the loud end")  # fmt: skip
    ap.add_argument(
        "--dial",
        action="store_true",
        help="swell: the lip's place moved to each note's own loud end (B-221)",
    )
    ap.add_argument("--retrim", default=None, help="swell: correct the breath from this run's "
                    "pitch (the rows' file under live/)")  # fmt: skip
    ap.add_argument("--out", default="swells")
    ap.add_argument("--outs", nargs="+", default=None, help="listen: the rows' files")
    ap.add_argument("--sub", default="listen", help="listen: the folder under live/")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--engine", choices=["rust", "python"], default=None)
    a = ap.parse_args()
    if a.engine:
        os.environ["TUTTI_SHELL_ENGINE"] = lf.ENGINE = a.engine
    notes = a.notes or list(lm.ALL_NOTES)
    if a.cmd == "table":
        rows = press_table(a.jobs)
        f = sorted(float(k) for k in rows)
        z = [rows[f"{v:.2f}"]["z_m"] * 1e3 for v in (f[0], f[-1])]
        print(f"{len(f)} builds, {f[0]}-{f[-1]} N; lip height {z[0]:.3f} to {z[1]:.3f} mm")
    elif a.cmd == "static":
        static(a.forces)
    elif a.cmd == "check":
        press_table(a.jobs)
        check_points(notes, a.draws, a.jobs)
    elif a.cmd == "moved":
        check_moved(notes, a.jobs)
    elif a.cmd == "law":
        print("note | breath kPa = a + b x lip N | rms kPa | soft N -> loud N | the line's dB | "
              "the path's knots: dB, lip N, kPa")  # fmt: skip
        for n in notes:
            w = law(n)
            rng = w["level_loud_db"] - w["level_soft_db"]
            ks = "  ".join(f"{lv:+.0f} {f:.2f} {pm / 1e3:.2f}" for lv, f, pm in w["knots"])
            print(f"{n:4} | {w['a_kpa']:5.2f} {w['b_kpa_n']:+6.2f} | {w['rms_kpa']:4.2f} | "
                  f"{w['f_soft_n']:4.2f} -> {w['f_loud_n']:4.2f} | {rng:4.1f} "
                  f"({w['points']} points) | {ks}")  # fmt: skip
    elif a.cmd == "swell":
        press_table(a.jobs)
        trims = {}
        if a.retrim:
            g = lm.gathered(lm.load("lip-t2"))
            old = {r["name"]: r for r in json.loads(
                (OUT / f"{a.retrim}.json").read_text(encoding="utf-8"))}  # fmt: skip
            for n in notes:
                key = f"swell_{n}" + ("_dial" if a.dial else "_place" if a.place else "")
                row = old.get(key + "_trim") or old.get(key)
                if row:
                    trims[n] = retrim(row, breath_slope(g, n))
            notes = [n for n in notes if trims.get(n)]  # the others stay as they were
        jobs_ = []
        for n in notes:
            for k in range(a.draw0, a.draw0 + a.draws):
                j = swell_job(n, draw=k, trim_kpa=trims.get(n), pad="dial" if a.dial else a.place)
                j[-1]["trim_kpa"] = trims.get(n)
                jobs_.append(j)
        run_takes(jobs_, a.jobs, a.out)
    elif a.cmd == "phrase":
        press_table(a.jobs)
        run_takes([phrase_job(nm, draw=k) for nm in a.names
                   for k in range(a.draw0, a.draw0 + a.draws)], a.jobs, a.out)  # fmt: skip
    elif a.cmd == "listen":
        listen(a.outs or [a.out], a.sub)


def breath_slope(g: dict, note: str) -> float:
    """The map's pitch against the breath on a note (cents per kPa, the median over neighbouring
    whole points of one lip force), no smaller than 5 (the lowest notes barely move)."""
    import bassoon_lip_map as lm

    by: dict[str, list] = {}
    for q in lm.note_points(g, note, PAD):
        if q["whole"] == q["n"]:
            by.setdefault(q["variant"], []).append(q)
    sl = []
    for qs in by.values():
        qs.sort(key=lambda q: q["pm_pa"])
        for a, b in zip(qs[:-1], qs[1:], strict=True):
            if b["pm_pa"] - a["pm_pa"] <= 505:
                sl.append((b["cents"] - a["cents"]) / (b["pm_pa"] - a["pm_pa"]) * 1e3)
    return max(float(np.median(sl)) if sl else 5.0, 5.0)


if __name__ == "__main__":
    main()
