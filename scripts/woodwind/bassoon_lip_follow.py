"""The lip that follows the reed (the user, 2026-12-10: "when we have soft lips pushing on the
reed, does the lip pressure persist and damp the reed through its entire motion? ... the lips will
move as well to follow the reed, always touching it and damping it ... the inertia of the lips and
the interplay of that and the inertia of the reed").

What the deep reed's lip is today (``ShellReed``): a Winkler spring glued to the blade's rest
patch (``Lip.k_pa_m``; the patch held, the spring pulls if the blade leaves it), rigid behind
(Grothe's micrometer lip), lossless unless ``lip_loss`` (a hysteretic loss per mode, the modes'
cross terms dropped; LEDGER B-133 / B-134), its inertia only as one body behind the cushion (V8,
B-069: a mass in series behind a soft spring never reaches the blade at kHz).

This wrapper (the engine untouched, as bassoon_soft_seal.py's) steps the same reduced reed with
full matrices, so the lip can be what the user describes:

- **a pad of tissue on the blade** (``pad<a>-<b>``: from a to b mm from the tip, on both blades;
  ``one``: the lower blade only), moving with it:
  - ``c<Pa s/m>``: a viscous layer, pressure = c x the blade's speed into the lip, everywhere
    under the pad, all cycle (the whole damping matrix: a strong pad pins the blade there, which
    a per-mode loss can't show);
  - ``m<kg/m^2>``: tissue carried by the blade (wet, incompressible tissue has no spring between
    it and the blade: the mass sits on the blade itself, not behind the cushion);
- **a lip that can let go** (``uni``): each static lip's spring pushes only (and its patch grows
  where the blade comes out to meet the cylinder), in place of the glued patch.

Names join the parts with "_": ``bare``, ``uni``, ``pad6-14_c1e5``, ``pad6-14_m6_uni``, and
``seal`` adds the soft seal d150_f0.3 (B-181), the pp the user means. Values: Gazengel et al. 2007
Table 1's human lips (mass 2.0-6.3 g, damping 5.8-29 N s/m, on a clarinet reed) over the pad's
area; the pad's place and length are provisional: model knowledge (a lip ~8 mm along the blade).

    uv run python scripts/woodwind/bassoon_lip_follow.py check          # dense = the engine's step
    uv run python scripts/woodwind/bassoon_lip_follow.py linear [--note E2 --dyn ff]
    uv run python scripts/woodwind/bassoon_lip_follow.py dump --note C3 --variants c1.4e5
    uv run python scripts/woodwind/bassoon_lip_follow.py run --variants bare uni ... [--out NAME]
    uv run python scripts/woodwind/bassoon_lip_follow.py onset --note C3 --variants c1.4e5_F3 \
        --lo 3 --hi 5 --n 3 --dur 1.5 [--tongue]
    uv run python scripts/woodwind/bassoon_lip_follow.py onset --notes A#1 B1 C2 \
        --variants pad3-11_c1.4e5_Fx0.8 bare_Fx0.8 --breaths 3 4 --dur 1.5 --tongue [--tube tuned]
    uv run python scripts/woodwind/bassoon_lip_follow.py table --notes C3 D3 --like pad3-11
    uv run python scripts/woodwind/bassoon_lip_follow.py summary --notes C3 D3 --like pad3-11_c1.4e5
    uv run python scripts/woodwind/bassoon_lip_follow.py listen --picks picks.json --out listen2
    uv run python scripts/woodwind/bassoon_lip_follow.py steady --picks picks_listen_range.json \
        --dur 1.5 [--draws 8] [--points D3:pad3-11_c1.4e5_Fx0.75:4 --tube tuned]
    uv run python scripts/woodwind/bassoon_lip_follow.py agree [--sample 100 --draws 3]

The time loop runs in Rust (``--engine rust``, the default: ``tutti.woodwind.depth.shell_rust``,
B-215; ``--engine python`` is the reference, ~15 x slower). A tongued start amplifies round-off,
so a point with two states lands in either: ``steady`` draws a point several times.
    uv run python scripts/woodwind/bassoon_lip_follow.py show [--out NAME]

``live`` in a name plays the point on one reference reed build with its lip pressed to the
force (bassoon_lip_live.py, the lip at run time), in place of the build at that force.
``F<n>`` in a name sets the lip's force (N) in place of the note's table value, ``Fx<k>`` sets it
to k x the note's pp force (Grothe's paired, to 0.01 N) (``onset`` only: the old embouchures don't
fit a damped lip; LEDGER B-198). A silent or near-threshold run takes ~3 x a sounding one, so pick
breaths that speak. ``--tube tuned``: the tuned instrument's tube, fingerings, reed seat and
closed chimneys (bassoon_onset_bisect.run_one). TinySOL's reference exists for any note
(``tinysol_ref``: refs/<note>/TinySOL_<dyn>.wav).

Writes reports/woodwind/bassoon/lip_follow/ (linear_<note>_<dyn>.json;
lipD_<variant>_<note>_<dyn>.npz for the HB tools; <out>.json, one row per note, dyn, variant,
with what the lip saw; <out>/<note>/<variant>_<dyn>.wav at -20 LUFS; onset.json, keys
``<note>[@<tube>]:<variant>``, written under a lock, and
onset/<note>[_<tube>]/<variant>_<kPa>kPa[_t].wav, '#' as 's' in folders).
LEDGER B-195 to B-204, B-205 on.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
import scipy.linalg as sla  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/lip_follow"
CACHE = ROOT / "cache/woodwind/shell_reed"
NOTES = ("C2", "E2", "G2", "C3", "D3")
PAD_MM = (6.0, 14.0)  # provisional: model knowledge (a lip ~8 mm along the blade, about
# Grothe's lip line at 10.75 mm)
SEAL = (150.0, 0.3)  # the soft seal the user heard (B-181: d 150 um, F_seal 0.3 N)
LOG_EVERY = 8  # what the lip saw is logged every 8th tube step (12 kHz): logging every step was
# 37 % of a run (profiled 2026-12-11); the statistics are over the sustain
# ``onset``'s time loop: "rust" (tutti.woodwind.depth.shell_rust: the reed's step and the tube in
# crates/tutti-woodwind/src/shell.rs, LEDGER B-215) or "python" (the reference: TissueReed.step
# inside bassoon_shell_play's patched bassoon_reed.simulate). ``--engine`` sets it, through the
# environment so the pool's workers read it too. ``run`` (the soft seal's wrapper) is Python's.
ENGINE = os.environ.get("TUTTI_SHELL_ENGINE", "rust")
# a draw: the breath x (1 + k NUDGE), which is what round-off does to a run. A tongued start
# amplifies it (two runs of one engine agree to 1e-12 until the tongue lets go and are apart by
# order one 10 ms later, B-215), so a point with two states lands in either: `steady`, `agree`
NUDGE = 1e-13
F_LIN = np.array([100, 200, 300, 500, 700, 1000, 1400, 2000, 3000, 4000, 6000, 8000, 12000,
                  16000], float)  # fmt: skip


def parse(name: str) -> dict:
    """A variant's name -> its parts (see the module's doc)."""
    spec = {"c": 0.0, "m": 0.0, "uni": False, "pad": PAD_MM, "sides": (1, -1), "seal": False,
            "log": False, "force": None, "force_x": None, "live": False}  # fmt: skip
    for tok in name.split("_"):
        if tok in ("bare", ""):
            continue
        if tok.startswith("Fx"):  # the lip's force as a share of the note's pp force (Grothe's)
            spec["force_x"] = float(tok[2:])
        elif tok == "uni":
            spec["uni"] = True
        elif tok == "one":
            spec["sides"] = (1,)
        elif tok == "seal":
            spec["seal"] = True
        elif tok == "log":
            spec["log"] = True
        elif tok == "live":  # the reference build with its lip pressed to the force
            spec["live"] = True  # (bassoon_lip_live.py: the lip at run time)
        elif tok.startswith("pad"):
            a, b = tok[3:].split("-")
            spec["pad"] = (float(a), float(b))
        elif tok[0] == "F":
            spec["force"] = float(tok[1:])
        elif tok[0] == "c":
            spec["c"] = float(tok[1:])
        elif tok[0] == "m":
            spec["m"] = float(tok[1:])
        else:
            raise ValueError(f"variant part not known: {tok}")
    return spec


def seam_var() -> tuple[dict, float]:
    """The onset rig's reed as bassoon_soft_seal.one builds it: (build's var, k_lip)."""
    import bassoon_shell_onset as so

    var = dict(so.SEAM)
    return var, var.pop("k_lip")


def gauss() -> dict:
    """The blade's Gauss points (places, weights, shape values and dofs, the outer face's rest
    height, the thickness and the density): built once from the pair, kept in the cache (the
    pickled reeds carry no blades)."""
    import bassoon_shell_play as sp

    var, k_lip = seam_var()
    key = hashlib.sha256(
        json.dumps([sorted(var.items()), k_lip]).encode()
        + (ROOT / "tutti/woodwind/depth/reed_shell.py").read_bytes()
        + (sp.OUT / "rig2.json").read_bytes()
    ).hexdigest()[:16]
    path = CACHE / f"gauss_{key}.npz"
    if path.exists():
        with np.load(path) as z:
            return {k: z[k] for k in z.files}
    pair, _ = sp.rig_reed((27, 15), k_lip, var)
    s = pair.sym
    g = s._w_gp
    bl = s.blade
    out = {"idx": g["idx"], "n": g["n"], "wt": g["wt"], "x": g["x"], "y": g["y"],
           "z_out": g["z_out"], "thick": bl.thickness(g["x"], g["y"]),
           "rho": np.array(bl.rho), "length": np.array(bl.length_m)}  # fmt: skip
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(path, **out)
    return out


class TissueReed:
    """The reed stepped with full reduced matrices (Newmark's average acceleration, as the
    engine's; the modes the engine holds quasi-static stay massless and undamped): the pad's
    mass and viscous layer added, the static lips optionally one-way. The state lives on the
    wrapped reed, so bassoon_soft_seal.SoftSeal and the analysis read it as before."""

    def __init__(self, reed, spec: dict, gp: dict | None = None):
        if reed.n_body or reed.film_rows:
            raise ValueError("the lips' bodies and the film: not built here")
        self.reed = r = reed
        self.spec = spec
        self.sub = getattr(r, "substeps", 1)
        h = self.h = r.h
        nr = r.nr
        dyn = ~r._qs
        gp = gauss() if gp is None else gp
        self.gp = gp
        x_mm = gp["x"] * 1e3
        sel = np.flatnonzero((x_mm >= spec["pad"][0]) & (x_mm <= spec["pad"][1]))
        self.pad_w = gp["wt"][sel]
        self.pad_area = float(self.pad_w.sum())
        self.pad_blade_kg_m2 = float(
            np.sum(self.pad_w * gp["thick"][sel]) * float(gp["rho"]) / max(self.pad_area, 1e-30)
        )
        self.pad_b = []
        dm = np.zeros((nr, nr))
        dc = np.zeros((nr, nr))
        for side in spec["sides"]:
            b = np.einsum("gi,gir->gr", gp["n"][sel],
                          r.phi_s[gp["idx"][sel]] + side * r.phi_a[gp["idx"][sel]])  # fmt: skip
            self.pad_b.append(b)
            gram = 0.5 * (b.T * self.pad_w) @ b  # Pair's half energy (as the cushion's K)
            dm += spec["m"] * gram
            dc += spec["c"] * gram
        self.pad_b = np.array(self.pad_b)  # (sides, g, nr)
        p = dyn.astype(float)
        self.m_r = np.diag(p) + dm * p[:, None] * p[None, :]
        self.c_r = np.diag(r.c * p) + dc * p[:, None] * p[None, :]
        k_eff = np.diag(r.omega**2) + (2 / h) * self.c_r + (4 / h**2) * self.m_r
        self.kinv = np.linalg.inv(k_eff)
        self.g1 = self.kinv @ ((4 / h**2) * self.m_r + (2 / h) * self.c_r)
        self.g2 = self.kinv @ ((4 / h) * self.m_r + self.c_r)
        self.g3 = self.kinv @ self.m_r
        self.fp_k = self.kinv @ r.fp_r
        self.tg_k = self.kinv @ r.tongue_r
        self.lam0_k = self.kinv @ (r._lam0_k * r.k_eff)  # the engine's -(p_c' lam0) / k_eff
        self.kp = self.kinv @ r.p_c.T
        self.g_del = r.p_c @ self.kp
        self._lu_key, self._lu = None, None
        self._dyn = dyn
        # the static lips, one-way: every Gauss point within reach of each lip's cylinder, its
        # compression at rest (< 0: clear of the lip), its spring, its shape
        self.uni = []
        ds0, da0 = r.rest["ds"], r.rest["da"]
        for (lip, z), (_, c0, kw0) in zip(r.lips, r.lip_b, strict=True):
            w = np.einsum("gi,gi->g", gp["n"], (ds0 + lip.side * da0)[gp["idx"]])
            crest = gp["z_out"] + w - (z + (gp["x"] - lip.x_l_m) ** 2 / (2 * lip.radius_m))
            near = np.flatnonzero(crest > -1e-3)
            on = crest[near] > 0
            if abs(np.sum(lip.k_pa_m * gp["wt"][near][on] * crest[near][on])
                   - np.sum(kw0 * c0)) > 1e-6 * np.sum(kw0 * c0):  # fmt: skip
                raise RuntimeError("the lip's rest patch rebuilt here is not the reed's")
            ix = gp["idx"][near]
            b = np.einsum("gi,gir->gr", gp["n"][near], r.phi_s[ix] + lip.side * r.phi_a[ix])
            self.uni.append((b, crest[near], lip.k_pa_m * gp["wt"][near], on.astype(float)))
        self.uni_on = bool(spec["uni"])
        self.log: dict[str, list] = {k: [] for k in ("f_lip", "letgo", "pad_v2", "pad_w",
                                                     "mode_p", "mode_t", "area")}  # fmt: skip
        self.logging = bool(spec["log"])
        self._n_step = 0

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()
        self._lu_key, self._lu = None, None
        self._n_step = 0
        for v in self.log.values():
            v.clear()

    def lip_push(self, q: np.ndarray) -> np.ndarray:
        """The one-way lips' force less the glued spring's (already in K), reduced."""
        f = np.zeros(self.reed.nr)
        for b, crest, kw, on in self.uni:
            c = crest + b @ q
            f -= 0.5 * (b.T @ (kw * (np.maximum(c, 0.0) - on * c)))
        return f

    def step(self, dp_pa: float, tongue: float = 0.0) -> tuple[float, float]:
        swept = 0.0
        area = 0.0
        for _ in range(self.sub):
            area, s = self._once(dp_pa, tongue)
            swept += s
        if self.logging and self._n_step % LOG_EVERY == 0:
            self._log(area)
        self._n_step += 1
        return area, swept / self.sub

    def _once(self, dp_pa: float, tongue: float) -> tuple[float, float]:
        r, h = self.reed, self.h
        q, v, a = r.q, r.v, r.acc
        qn = dp_pa * self.fp_k + self.g1 @ q + self.g2 @ v + self.g3 @ a
        if tongue > 0:
            qn += tongue * self.tg_k
        if r._has_lam0:
            qn += self.lam0_k
        if self.uni_on:
            qn += self.kinv @ self.lip_push(q)
        y = r._out @ qn
        nt = r._nt
        g_free = r._rest_c + y[nt + 1 :]
        act = r.active
        if act.any() or g_free.min() < r._near:
            act = act | (g_free < 0)
        if act.any():
            gc = r._rest_c + r.p_c @ q
            b_damp = r.c_contact * ((2 / h) * gc + r.p_c @ v)
            ia, lam = np.zeros(0, int), np.zeros(0)
            for _ in range(20):
                ia = np.flatnonzero(act)
                if not ia.size:
                    lam = np.zeros(0)
                    break
                ka = r.kappa[ia]
                key = ia.tobytes()
                if key != self._lu_key:
                    mat = np.eye(ia.size) + ka[:, None] * self.g_del[np.ix_(ia, ia)]
                    self._lu_key, self._lu = key, sla.lu_factor(mat, check_finite=False)
                lam = sla.lu_solve(self._lu, -ka * g_free[ia] + b_damp[ia], check_finite=False)
                g = g_free + self.g_del[:, ia] @ lam
                new = act.copy()
                new[ia[lam < 0]] = False
                new[(~act) & (g < 0)] = True
                if np.array_equal(new, act):
                    break
                act = new
            if ia.size:
                lam = np.maximum(lam, 0.0)
                qn = qn + self.kp[:, ia] @ lam
                y = r._out @ qn
            act = np.zeros_like(act)
            act[ia] = lam > 0
        r.active = act
        dq = qn - q
        vn = (2 / h) * dq - v
        an = (4 / h**2) * dq - (4 / h) * v - a
        if r._qs.any():
            vn[r._qs] = 0.0
            an[r._qs] = 0.0
        r.q, r.v, r.acc = qn, vn, an
        vol = float(y[nt])
        u_swept = -(vol - r.vol) / h
        r.vol = vol
        r.steps += 1
        if r.steps % 16 == 0:
            r.lip_lost = max(r.lip_lost, r.lip_margin())
        gap = r.tip_rest + y[:nt]
        r.tip_w_now = gap
        area = float(2 * np.dot(r.tip_w, np.maximum(gap, 0.0)))
        if r.side_leak is not None:
            area += r.side_leak[0] * area / (area + r.side_leak[1])
        return area, u_swept

    def _log(self, area: float) -> None:
        r = self.reed
        b, crest, kw, on = self.uni[0]
        c = crest + b @ r.q
        lg = self.log
        if self.uni_on:
            lg["f_lip"].append(float(np.sum(kw * np.maximum(c, 0.0))))
            lg["letgo"].append(float(np.sum(kw * on * (c <= 0)) / np.sum(kw * on)))
        else:
            lg["f_lip"].append(float(np.sum(kw * on * c)))
            lg["letgo"].append(
                float(np.sum(kw * on * np.maximum(-c, 0.0)) / np.sum(kw * on * crest))
            )
        pv = self.pad_b @ r.v  # (sides, g): the blade's speed into each lip
        lg["pad_v2"].append(float(np.sum(self.pad_w * pv * pv)))
        lg["pad_w"].append(float(np.sum(self.pad_w * (self.pad_b[0] @ r.q)) / self.pad_area))
        lg["mode_p"].append(float(np.sum(r.c * r.v * r.v)))
        lg["mode_t"].append(float(np.sum(r.v[self._dyn] ** 2)))
        lg["area"].append(area)

    def stats_rest_n(self) -> float:
        """The first lip's force at rest (N)."""
        _, crest, kw, on = self.uni[0]
        return float(np.sum(kw * on * crest))

    def stats(self, fs: float, body_s: float) -> dict:
        """Over the sustain: what the lip sees (see ``probe``); ``fs``: the tube's rate (the log
        holds every LOG_EVERY-th step)."""
        fs = fs / LOG_EVERY
        i0 = int(body_s * fs)
        lg = {k: np.asarray(v[i0:], float) for k, v in self.log.items()}
        if lg["area"].size < fs // 4:
            return {}
        r = self.reed
        b, crest, kw, on = self.uni[0]
        f_rest = float(np.sum(kw * on * crest))
        # reduced powers (Pair's half energy on both sides of each ratio)
        pad_p = 0.5 * lg["pad_v2"].mean()  # per unit c (Pa s/m)
        return {
            "lip_rest_n": f_rest,
            "lip_min_n": float(lg["f_lip"].min()),
            "lip_max_n": float(lg["f_lip"].max()),
            "letgo_mean": float(lg["letgo"].mean()),
            "letgo_max": float(lg["letgo"].max()),
            "pull_time_share": float(np.mean(lg["f_lip"] < 0)),
            "pad_v_rms_m_s": float(
                np.sqrt(lg["pad_v2"].mean() / (len(self.pad_b) * self.pad_area))
            ),
            "pad_w_pp_um": float(np.ptp(lg["pad_w"]) * 1e6),
            "cushion_rest_um": float(np.sum(kw * on * crest) / np.sum(kw * on) * 1e6),
            "pad_area_mm2": self.pad_area * 1e6,
            "pad_blade_kg_m2": self.pad_blade_kg_m2,
            # the viscous layer (Pa s/m) whose loss equals the blades' own, at this motion
            "c_equal_loss_pa_s_m": float(lg["mode_p"].mean() / max(pad_p, 1e-30)),
            # the carried mass (kg/m^2) whose kinetic energy equals the blades' own
            "m_equal_kinetic_kg_m2": float(lg["mode_t"].mean() / max(lg["pad_v2"].mean(), 1e-30)),
            "reed_loss_w": float(2 * lg["mode_p"].mean()),
            "eta": float(r.eta),
        }


def reed_for(note: str, dyn: str):
    import bassoon_b3 as b3
    import bassoon_shell_play as sp

    var, k_lip = seam_var()
    return sp.build(b3.lip_force_n(b3.midi(note), dyn, "paired"), False, k_lip=k_lip, var=var)


def check() -> None:
    """The dense step with no pad against the engine's own, the same drive: max |diff|."""
    import copy

    sr = reed_for("E2", "ff")
    a = copy.deepcopy(sr)
    a.reset()
    t = TissueReed(copy.deepcopy(sr), parse("bare"))
    t.reset()
    rng = np.random.default_rng(1)  # a check's drive, not a result
    n = 6000
    dp = 2500 * (1 + np.sin(2 * np.pi * 82.4 * np.arange(n) / 96000)) + 200 * rng.standard_normal(n)
    worst = 0.0
    for k in range(n):
        s1, u1 = a.step(float(dp[k]))
        s2, u2 = t.step(float(dp[k]))
        worst = max(worst, abs(s1 - s2) / sr.area_rest, abs(u1 - u2) / 1e-4)
    print(
        f"dense vs the engine over {n} steps (area / S0, pumped / 1e-4 m^3/s): max |diff| "
        f"{worst:.2e}; nr {sr.nr}, quasi-static {int(sr._qs.sum())}, contacts {sr.c_vert.size}"
    )
    # the Rust step against the dense one (the same drive), and the dense one against itself
    # with its drive changed by 1e-13: what round-off does through the contacts
    from tutti.woodwind.depth import shell_rust

    for name in ("bare", "pad3-11_c1.4e5"):
        runs = []
        for scale, rust in ((1.0, False), (1.0, True), (1.0 + 1e-13, False)):
            t = TissueReed(copy.deepcopy(sr), parse(name) | {"log": True})
            t.reset()
            if rust:
                t0 = time.perf_counter()
                runs.append(np.column_stack(shell_rust.steps(t, dp, log_every=LOG_EVERY)))
                t_rust = time.perf_counter() - t0
            else:
                t0 = time.perf_counter()
                runs.append(np.array([t.step(float(p) * scale) for p in dp]))
                t_py = time.perf_counter() - t0
        err = [
            max(
                float(np.max(np.abs(r[:, 0] - runs[0][:, 0]))) / sr.area_rest,
                float(np.max(np.abs(r[:, 1] - runs[0][:, 1]))) / 1e-4,
            )
            for r in runs[1:]
        ]
        print(
            f"{name}: Rust vs dense max |diff| {err[0]:.2e} (dense vs itself with the drive x "
            f"(1 + 1e-13): {err[1]:.2e}); {n} steps in {t_py:.2f} s Python, {t_rust:.3f} s Rust"
        )


def response(t: TissueReed, freqs: np.ndarray) -> np.ndarray:
    """The slit's area per pascal (small signal about rest, the contacts held at rest held), with
    the pad: ``ShellReed.area_response`` with the full matrices."""
    r = t.reed
    held = np.flatnonzero(r.rest["act"][r.c_vert]) if r._has_lam0 else np.zeros(0, int)
    pa = r.p_c[held]
    out = []
    for o in 2 * np.pi * freqs:
        a = np.diag(r.omega**2).astype(complex) - o * o * t.m_r + 1j * o * t.c_r
        if held.size:
            kc = r.k_contact_n_m + 1j * o * r.c_contact[held]
            a += pa.T @ (kc[:, None] * pa)
        out.append(r.area_r @ np.linalg.solve(a, r.fp_r))
    return np.array(out)


def modes(t: TissueReed, n: int = 8) -> list[tuple[float, float]]:
    """The lowest modes' (Hz, damping ratio) with the pad and the contacts held at rest: the
    quadratic eigenproblem on the stepped modes (the massless ones condensed out)."""
    r = t.reed
    held = np.flatnonzero(r.rest["act"][r.c_vert]) if r._has_lam0 else np.zeros(0, int)
    k = np.diag(r.omega**2)
    c = t.c_r.copy()
    if held.size:
        pa = r.p_c[held]
        k = k + r.k_contact_n_m * pa.T @ pa
        c = c + pa.T @ (r.c_contact[held][:, None] * pa)
    d, s = t._dyn, ~t._dyn
    if s.any():  # static condensation of the massless modes
        kss_inv = np.linalg.inv(k[np.ix_(s, s)])
        k = k[np.ix_(d, d)] - k[np.ix_(d, s)] @ kss_inv @ k[np.ix_(s, d)]
    else:
        k = k[np.ix_(d, d)]
    m, c = t.m_r[np.ix_(d, d)], c[np.ix_(d, d)]
    nd = k.shape[0]
    minv = np.linalg.inv(m)
    comp = np.block([[np.zeros((nd, nd)), np.eye(nd)], [-minv @ k, -minv @ c]])
    lam = np.linalg.eigvals(comp)
    lam = lam[np.abs(lam) > 1.0]
    lam = lam[np.argsort(np.abs(lam))]
    out, seen = [], []
    for v in lam:
        w = abs(v)
        if any(abs(w - u) < 1e-6 * w for u in seen):
            continue
        seen.append(w)
        out.append((w / (2 * np.pi), float(-v.real / w)))
        if len(out) == n:
            break
    return out


def linear(note: str, dyn: str, names: list[str]) -> None:
    sr = reed_for(note, dyn)
    gp = gauss()
    rows = {}
    print(f"{note} {dyn}: the slit's area per pascal re the bare reed's at 100 Hz (dB / deg)")
    print(f"{'':22}" + "".join(f"{f / 1e3:>10g}k" for f in F_LIN))
    ref = None
    for name in ["bare"] + [n for n in names if n != "bare"]:  # bare first: the reference
        t = TissueReed(sr, parse(name), gp)
        d = response(t, F_LIN)
        ref = abs(d[0]) if ref is None else ref
        db = 20 * np.log10(np.abs(d) / ref)
        ph = np.degrees(np.angle(d / d[0]))
        md = modes(t)
        rows[name] = {"db": db.round(2).tolist(), "deg": ph.round(1).tolist(),
                      "modes_hz_zeta": [(round(f, 1), round(z, 3)) for f, z in md]}  # fmt: skip
        print(f"{name:22}" + "".join(f"{a:+6.1f}/{p:+4.0f}" for a, p in zip(db, ph, strict=True)))
    print("\nthe lowest modes (Hz, damping ratio), the contacts at rest held:")
    for name, row in rows.items():
        print(f"{name:22}" + " ".join(f"{f:6.0f}/{z:.2f}" for f, z in row["modes_hz_zeta"]))
    t = TissueReed(sr, parse("bare"), gp)
    print(
        f"\npad {PAD_MM[0]:g}-{PAD_MM[1]:g} mm: {t.pad_area * 1e6:.0f} mm^2 a blade, the blade "
        f"itself {t.pad_blade_kg_m2:.2f} kg/m^2 there; Gazengel's lips over it: "
        + ", ".join(f"{c} N s/m = {c / t.pad_area:.1e} Pa s/m" for c in (5.8, 13.0, 29.0))
        + "; "
        + ", ".join(f"{m} g = {m * 1e-3 / t.pad_area:.0f} kg/m^2" for m in (2.0, 6.3))
    )
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"linear_{note}_{dyn}.json"
    if path.exists():  # earlier variants are kept (all are re the bare reed at 100 Hz)
        rows = json.loads(path.read_text(encoding="utf-8"))["rows"] | rows
    path.write_text(
        json.dumps({"note": note, "dyn": dyn, "f_hz": F_LIN.tolist(), "rows": rows}, indent=1),
        encoding="utf-8", newline="\n")  # fmt: skip


def dump(note: str, dyn: str, names: list[str]) -> None:
    """D(f) / D(0) per variant for bassoon_hb's 'file:' responses (the lumped onset tools:
    bassoon_hb_thresholds.py NOTE=<npz>, bassoon_hb_kind.py ... file:<npz>)."""
    sr = reed_for(note, dyn)
    gp = gauss()
    fgrid = np.concatenate([[0.0], np.geomspace(10, 6000, 400)])
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        d = response(TissueReed(sr, parse(name), gp), fgrid)
        path = OUT / f"lipD_{name}_{note}_{dyn}.npz"
        np.savez(path, freqs_hz=fgrid, d=d / d[0])
        print(path)


def one(args: tuple) -> dict:
    """bassoon_soft_seal.one with the reed wrapped in TissueReed (inside its SoftSeal)."""
    name = args[2]
    import bassoon_b3 as b3
    import bassoon_soft_seal as ss

    from tutti.woodwind.air import FS_SIM

    spec = parse(name) | {"log": True}
    ss.VARIANTS[name] = (SEAL[0], SEAL[1], None) if spec["seal"] else (0.0, 0.0, None)
    orig = ss.SoftSeal
    held = {}

    def wrap(reed, d_m, fseal_n, k_tip=None, extra=None):
        held["t"] = TissueReed(reed, spec)
        return orig(held["t"], d_m, fseal_n, k_tip, extra)

    ss.SoftSeal = wrap
    try:
        row = ss.one(args)
    finally:
        ss.SoftSeal = orig
    t = held.get("t")
    if t is not None and "error" not in row:
        row["lip"] = t.stats(FS_SIM, b3.BODY_S)
    return row


def onset_one(args: tuple) -> dict:
    """bassoon_onset_bisect.run_one (a breath held, the note's pp embouchure or ``F<newtons>``'s)
    with the reed wrapped; what the lip saw added."""
    name, step = args
    import bassoon_b3 as b3
    import bassoon_onset_bisect as ob
    import bassoon_shell_play as sp

    from tutti.woodwind.air import FS_SIM

    spec = parse(name)
    orig, orig_force = sp.build, b3.lip_force_n
    held = {}

    def build(*a, **k):
        if spec["live"]:
            import bassoon_lip_live as ll

            sp.build = orig  # the reference's own build
            try:
                held["t"] = ll.for_force(a[0], spec)
            finally:
                sp.build = build
        else:
            held["t"] = TissueReed(orig(*a, **k), spec | {"log": True})
        return held["t"]

    sp.build = build
    force = spec["force"]
    if spec["force_x"] is not None:  # x the note's pp force, to 0.01 N (one reed build per value)
        note = step[1].split(":")[1]
        force = round(spec["force_x"] * orig_force(b3.midi(note), "pp", "paired"), 2)
    if force is not None:
        b3.lip_force_n = lambda _m, _dyn="mf", _lips="mean", _f=force: _f
    from tutti.woodwind import bassoon_reed as br

    orig_sim = br.simulate
    if ENGINE == "rust":
        from tutti.woodwind.depth import shell_rust

        def sim(bore, ctl, reed, **kw):  # b3.play's call, the reed's motion the wrapped shell's
            return shell_rust.simulate(bore, ctl, reed, sp._DEEP["reed"], log_every=LOG_EVERY, **kw)

        br.simulate = sim
    elif ENGINE != "python":
        raise ValueError(f"engine {ENGINE!r}: 'rust' or 'python'")
    try:
        row = ob.run_one(step)
    except Exception as exc:  # noqa: BLE001 (a reed that can't be built: a row, not a dead batch)
        row = {"kind": step[0], "case": step[1], "pm_pa": step[2], "dur_s": step[3],
               "error": repr(exc)}  # fmt: skip
    finally:
        sp.build, b3.lip_force_n, br.simulate = orig, orig_force, orig_sim
    row["variant"] = name
    row["engine"] = ENGINE
    if "t" in held and "error" not in row:
        row["lip"] = held["t"].stats(FS_SIM, b3.BODY_S)
        row["lip_n"] = force if spec["live"] else held["t"].stats_rest_n()
    return row


def folder(note: str, tube: str = "main") -> str:
    """A note's folder under onset/, refs/ and the listening sets ('#' as 's'; another tube's
    as a suffix)."""
    return note.replace("#", "s") + ("" if tube == "main" else f"_{tube}")


def key_of(note: str, variant: str, tube: str = "main") -> str:
    """onset.json's key: ``<note>:<variant>`` on main's tube, ``<note>@<tube>:<variant>`` else."""
    return f"{note}:{variant}" if tube == "main" else f"{note}@{tube}:{variant}"


def tinysol_ref(note: str, dyn: str) -> dict | None:
    """TinySOL's note as the reference for any note: 2 s from its onset at -20 LUFS
    (refs/<note>/TinySOL_<dyn>.wav; bassoon_reed_dyn_listen._tinysol, the as-recorded file where
    there is one, else the retuned one: as bassoon_soft_seal.listen made the first five), and
    its sustain's partials per band (bassoon_seal_vs_sphere.clip_bands). None: no recording."""
    import bassoon_reed_dyn_listen as dl
    import bassoon_seal_vs_sphere as svs
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    path = OUT / "refs" / folder(note) / f"TinySOL_{dyn}.wav"
    if not path.exists():
        x = dl._tinysol(note, dyn, 2.0)
        if x is None:
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(path, (x * loudness_gain(x)).astype(np.float32), FS)
    return svs.clip_bands(path, note)


def _merge_onset(new: dict[str, list[dict]], ts: dict) -> dict:
    """onset.json read, the new rows merged in (a row replaces one of the same key, start and
    breath) and written back, under a lock file: several calls may run at once."""
    path = OUT / "onset.json"
    lock = OUT / "onset.json.lock"
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.perf_counter() - t0 > 120:  # a killed call's lock
                lock.unlink(missing_ok=True)
            time.sleep(0.2)
    try:
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        for key, mine in new.items():
            keep = [r for r in old.get(key, [])
                    if not any(r.get("tongue", False) == m.get("tongue", False)
                               and abs(r["pm_pa"] - m["pm_pa"]) <= 0.5 for m in mine)]  # fmt: skip
            old[key] = sorted(keep + mine, key=lambda r: r["pm_pa"])
        old["_tinysol"] = old.get("_tinysol", {}) | ts
        path.write_text(json.dumps(old, indent=1, default=float), encoding="utf-8", newline="\n")
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)
    return old


def onset(notes: list[str], names: list[str], pms_pa: list[float], dur_s: float, jobs: int,
          tongue: bool, tube: str = "main", points: list[tuple[str, str, float]] | None = None,
          controls: bool = False) -> None:  # fmt: skip
    """The padded reed's playing range and its onset's kind (LEDGER B-178's measure): every note
    x variant x breath in one pool, each breath risen (gently, or tongued with ``tongue``) and
    held dur_s on ``tube`` (main's, or the tuned instrument's: bassoon_onset_bisect.run_one). A
    direct onset settles at swings that grow from zero with the breath; an inverse one decays or
    lands loud. Each sounding run is screened (tutti.woodwind.describe); each whole note's clip
    (-20 LUFS) and its bands against TinySOL's pp and ff (bassoon_seal_vs_sphere.py's measure)
    are kept. A line a run as it lands; onset.json is rewritten every 14 runs. ``points``:
    single (note, variant, breath Pa) runs in place of the product; ``controls``: each padded
    run's bare control (the same lip force and breath) added, unless onset.json has it."""
    from concurrent.futures import as_completed

    import bassoon_onset_listen as ol
    import bassoon_seal_vs_sphere as svs
    import bassoon_sphere as bs
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    todo = points or [(n, v, float(p)) for n in notes for v in names for p in pms_pa]
    if controls:
        path = OUT / "onset.json"
        have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        for n, v, p in list(todo):
            c = control_of(v)
            ran = any(q.get("tongue", False) == tongue and abs(q["pm_pa"] - p) <= 0.5
                      and "error" not in q for q in have.get(key_of(n, c, tube), []))  # fmt: skip
            if c != v and not ran and (n, c, p) not in todo:
                todo.append((n, c, p))
    notes = list(dict.fromkeys(n for n, _, _ in todo))
    names = list(dict.fromkeys(v for _, v, _ in todo))
    ts = {}
    for n in notes:
        for d in ("pp", "ff"):
            b = tinysol_ref(n, d)
            if b is not None:
                ts[f"{n}:{d}"] = {k: round(b[k]["db"], 1) for k in bs.NAMES}
    opts = {"audio": True} | ({"tongue": True} if tongue else {})
    tasks = [(v, ("step", f"{tube}:{n}", p, dur_s, opts)) for n, v, p in todo]
    t0 = time.perf_counter()
    pending: dict[str, list[dict]] = {}
    done = 0
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for fut in as_completed([ex.submit(onset_one, t) for t in tasks]):
            r = fut.result()
            note = r["case"].split(":")[1]
            r["tongue"], r["tube"] = tongue, tube
            if "radiated" in r:
                x = np.asarray(r["radiated"], float)
                r["level_db"] = float(20 * np.log10(np.std(x[int(0.5 * r["fs_rad"]) :]) + 1e-12))
                r["screen"] = ol._screen(r, note)
                if r.get("whole"):
                    clip = ol._clip(r)
                    out = OUT / "onset" / folder(note, tube)
                    out.mkdir(parents=True, exist_ok=True)
                    wav = out / (f"{r['variant']}_{r['pm_pa'] / 1e3:.2f}kPa"
                                 f"{'_t' if tongue else ''}.wav")  # fmt: skip
                    sf.write(wav, (clip * loudness_gain(clip)).astype(np.float32), FS)
                    bd = svs.clip_bands(wav, note)
                    r["bands_db"] = {k: round(bd[k]["db"], 1) for k in bs.NAMES}
                del r["radiated"]
            pending.setdefault(key_of(note, r["variant"], tube), []).append(r)
            done += 1
            c = r.get("cents")
            cents = "" if c is None else f" {c:+.0f} c"
            regs = "/".join(dict.fromkeys(r.get("regimes") or ["-"]))
            print(f"[{time.perf_counter() - t0:5.0f} s {done}/{len(tasks)}] {note} {r['variant']} "
                  f"{r['pm_pa'] / 1e3:.2f} kPa: {r.get('state', r.get('error', '?'))} "
                  f"{regs}{cents} | {r.get('screen', '')}", flush=True)  # fmt: skip
            if done % 14 == 0:
                _merge_onset(pending, ts)
                pending = {}
    data = _merge_onset(pending, ts)
    for n, v in dict.fromkeys((n, v) for n, v, _ in todo):
        show_onset(n, v, data, tube)


def agree(n: int, jobs: int, seed: int = 1, like: list[str] | None = None,
          draws: int = 2) -> None:  # fmt: skip
    """The Rust engine against the Python engine's stored runs: a seeded sample of onset.json's
    1.5 s rows made in Python (rows without ``engine``, or with "python"), each run again in
    Rust, the two compared (the state and regimes, the pitch, the level, the shut share, the
    envelope, the bands of whole notes). ``draws``: each row run that many times in Rust, the
    k-th with its breath x (1 + k e-13), which is what round-off does: a tongued start amplifies
    it (two runs of ONE engine agree to 1e-12 until the tongue lets go and are apart by order
    one 10 ms later, B-215), so a point with two states lands in either, in either engine. The
    share of rows whose draws disagree is what to hold the engines' disagreement against.
    Nothing goes into onset.json; writes agree.json.
    ``like``: only rows whose key holds every part (a tube '@lip-s2', a variant's part)."""
    import tempfile
    from concurrent.futures import as_completed

    import bassoon_onset_listen as ol
    import bassoon_seal_vs_sphere as svs
    import bassoon_sphere as bs
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain, rng

    if ENGINE != "rust":
        raise SystemExit("agree: the Rust engine against the stored Python rows (--engine rust)")
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    rows = [(k, r) for k, v in sorted(data.items()) if not k.startswith("_") for r in v
            if r.get("engine", "python") == "python" and r.get("kind") == "step"
            and "error" not in r and r.get("dur_s") == 1.5
            and all(p in k for p in like or [])]  # fmt: skip
    pick = sorted(rng(seed, "lip_follow agree").choice(len(rows), min(n, len(rows)), replace=False))
    old = [rows[i] for i in pick]
    tasks = [(i, k, (r["variant"], ("step", r["case"], r["pm_pa"] * (1 + k * NUDGE), r["dur_s"],
                                    {"audio": True, "tongue": True} if r.get("tongue")
                                    else {"audio": True})))
             for i, (_, r) in enumerate(old) for k in range(draws)]  # fmt: skip
    sig = ("state", "regimes", "whole")
    got: dict[int, dict[int, dict]] = {i: {} for i in range(len(old))}
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex, tempfile.TemporaryDirectory() as tmp:
        futs = {ex.submit(onset_one, t): (i, k) for i, k, t in tasks}
        for done, fut in enumerate(as_completed(futs), 1):
            i, k = futs[fut]
            (key, a), b = old[i], fut.result()
            note = a["case"].split(":")[1]
            d = {"draw": k, "error": b.get("error"), "rust_s": b.get("elapsed_s"),
                 "same": all(a.get(s) == b.get(s) for s in sig)}  # fmt: skip
            d |= {s: b.get(s) for s in sig}
            for s in ("cents", "closed", "open_min", "prms_over_pm"):
                if a.get(s) is not None and b.get(s) is not None:
                    d[s] = b[s] - a[s]
            if "env_db" in a and "env_db" in b and len(a["env_db"]) == len(b["env_db"]):
                d["env_db"] = float(np.max(np.abs(np.array(a["env_db"]) - np.array(b["env_db"]))))
            if "radiated" in b:
                x = np.asarray(b["radiated"], float)
                if a.get("level_db") is not None:
                    lvl = float(20 * np.log10(np.std(x[int(0.5 * b["fs_rad"]) :]) + 1e-12))
                    d["level_db"] = lvl - a["level_db"]
                if b.get("whole") and a.get("bands_db"):
                    clip = ol._clip(b)
                    wav = Path(tmp) / f"{i}_{k}.wav"
                    sf.write(wav, (clip * loudness_gain(clip)).astype(np.float32), FS)
                    bd = svs.clip_bands(wav, note)
                    d["bands_db"] = max(abs(round(bd[s]["db"], 1) - a["bands_db"][s])
                                        for s in bs.NAMES if s in BANDS_SHOWN)  # fmt: skip
            got[i][k] = d
            print(f"[{time.perf_counter() - t0:5.0f} s {done}/{len(tasks)}] {key} "
                  f"{a['pm_pa'] / 1e3:.2f} kPa draw {k}: {'same' if d['same'] else 'DIFFERENT'} "
                  + " ".join(f"{s} {d[s]:+.2g}" for s in ("cents", "level_db", "closed", "env_db",
                                                           "bands_db") if s in d)
                  + (f" | {d['error']}" if d["error"] else ""), flush=True)  # fmt: skip
    out = [{"key": key, "pm_pa": a["pm_pa"], "tongue": bool(a.get("tongue")),
            "python_s": a.get("elapsed_s"), "python": {s: a.get(s) for s in sig},
            "draws": [got[i][k] for k in range(draws)]}
           for i, (key, a) in enumerate(old)]  # fmt: skip
    for d in out:
        d["steady"] = all(all(x[s] == d["draws"][0][s] for s in sig) for x in d["draws"])
    (OUT / "agree.json").write_text(
        json.dumps({"seed": seed, "like": like or [], "draws": draws, "rows": out}, indent=1,
                   default=float),
        encoding="utf-8", newline="\n")  # fmt: skip
    errors = sum(bool(x["error"]) for d in out for x in d["draws"])
    first = [d["draws"][0] for d in out]
    steady = [d for d in out if d["steady"]]
    print(
        f"\n{len(out)} of {len(rows)} stored Python rows run again in Rust (seed {seed}), "
        f"{draws} draws each, {errors} errors"
    )
    print(
        f"  Rust's first draw against Python: {sum(x['same'] for x in first)} of {len(out)} with "
        f"the same state and regimes"
    )
    if draws > 1:
        print(
            f"  Rust against itself (the breath x (1 + k e-13)): {len(steady)} of {len(out)} rows "
            f"with every draw in the same state and regimes; of those {len(steady)}, "
            f"{sum(d['draws'][0]['same'] for d in steady)} as Python"
        )
    like_runs = [d["draws"][0] for d in steady if d["draws"][0]["same"]]
    for s, unit in (("cents", "c"), ("level_db", "dB"), ("closed", ""), ("open_min", ""),
                    ("env_db", "dB"), ("bands_db", "dB")):  # fmt: skip
        v = np.abs([x[s] for x in like_runs if s in x])
        if v.size:
            print(
                f"  |{s}| over {v.size} steady rows: median {np.median(v):.2g} {unit}, 95 % "
                f"{np.percentile(v, 95):.2g}, max {v.max():.2g}"
            )
    py = [d["python_s"] for d in out if d.get("python_s")]
    rs = [x["rust_s"] for d in out for x in d["draws"] if x.get("rust_s")]
    if py and rs:
        print(
            f"  a run: Python median {np.median(py):.0f} s (as stored), Rust {np.median(rs):.1f} s"
            f" here, {jobs} at once; the batch {time.perf_counter() - t0:.0f} s"
        )
    for d in out:
        if not (d["steady"] and d["draws"][0]["same"]):
            states = " | ".join(
                f"{x['state']} {''.join(r[0] for r in x['regimes'] or [])}" for x in d["draws"]
            )
            p = d["python"]
            print(
                f"  {'unsteady ' if not d['steady'] else 'DIFFERENT'} {d['key']} "
                f"{d['pm_pa'] / 1e3:.2f} kPa: Python {p['state']} "
                f"{''.join(r[0] for r in p['regimes'] or [])}; Rust {states}"
            )


def picked_points(path: Path) -> list[tuple[str, str, float, str]]:
    """The points (note, variant, breath Pa, tube) of a picks file: `summary`'s
    (``picks_<tube>.json``) or `listen`'s (clips ``onset/<folder>/<variant>_<kPa>kPa_t.wav``)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    if "picks" in d:
        return [(n, p["variant"], float(p["pm_pa"]), d.get("tube", "main"))
                for n, p in d["picks"].items() if p]  # fmt: skip
    out = []
    for note, clips in d.items():
        for src in clips.values():
            if not str(src).startswith("onset/"):
                continue
            fold, stem = Path(src).parts[1], Path(src).stem.removesuffix("_t")
            variant, kpa = stem.rsplit("_", 1)
            tube = fold[len(folder(note)) + 1 :] or "main"
            out.append((note, variant, float(kpa.removesuffix("kPa")) * 1e3, tube))
    return list(dict.fromkeys(out))


def steady(points: list[tuple[str, str, float, str]], draws: int, jobs: int, dur: float) -> None:
    """Is a point one note or a coin toss: each point (note, variant, breath, tube) tongued
    ``draws`` times in Rust, the k-th's breath x (1 + k NUDGE), and how the draws came out (the
    regimes of the four quarters, whole notes, the spread of the pitch and of the mouthpiece's
    swing over the breath). Merged into steady.json; nothing goes into onset.json."""
    from collections import Counter
    from concurrent.futures import as_completed

    if ENGINE != "rust":
        raise SystemExit("steady: many draws a point, the Rust engine's work (--engine rust)")
    tasks = [(i, (v, ("step", f"{tube}:{n}", pm * (1 + k * NUDGE), dur, {"tongue": True})))
             for i, (n, v, pm, tube) in enumerate(points) for k in range(draws)]  # fmt: skip
    got: dict[int, list[dict]] = {i: [] for i in range(len(points))}
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        futs = {ex.submit(onset_one, t): i for i, t in tasks}
        for fut in as_completed(futs):
            got[futs[fut]].append(fut.result())
    path = OUT / "steady.json"
    store = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    print(f"{len(points)} points x {draws} draws, {dur:g} s tongued, in "
          f"{time.perf_counter() - t0:.0f} s; a point: its draws by outcome (the quarters' "
          f"regimes, * a whole note), whole notes' cents and swing / breath, min-max")  # fmt: skip
    n_one = 0
    for i, (n, v, pm, tube) in enumerate(points):
        rows = got[i]
        bad = [r["error"] for r in rows if "error" in r]
        rows = [r for r in rows if "error" not in r]
        kinds = Counter("".join(x[0] for x in r["regimes"]) + ("*" if r["whole"] else "")
                        for r in rows)  # fmt: skip
        whole = [r for r in rows if r["whole"] and r.get("cents") is not None]
        cents = [r["cents"] for r in whole]
        swing = [r["prms_over_pm"] for r in whole if r.get("prms_over_pm") is not None]
        one = len(whole) == draws
        n_one += one
        store[f"{key_of(n, v, tube)}@{pm:.0f}"] = {
            "draws": draws, "dur_s": dur, "outcomes": dict(kinds), "whole": len(whole),
            "cents": cents, "prms_over_pm": swing, "errors": bad}  # fmt: skip
        print(f"  {'steady  ' if one else 'UNSTEADY'} {n:4} {v:28} {pm / 1e3:5.2f} kPa "
              f"{'' if tube == 'main' else '@' + tube:8} "
              + " ".join(f"{k} x{c}" for k, c in kinds.most_common())
              + (f"   {min(cents):+.1f}..{max(cents):+.1f} c" if cents else "")
              + (f"  swing {min(swing):.3f}..{max(swing):.3f}" if swing else "")
              + (f"   {len(bad)} errors: {bad[0]}" if bad else ""))  # fmt: skip
    print(f"{n_one} of {len(points)} points a whole note in every draw")
    path.write_text(json.dumps(store, indent=1, default=float), encoding="utf-8", newline="\n")


def show_onset(note: str, name: str, data: dict, tube: str = "main") -> None:
    rows = data.get(key_of(note, name, tube), [])
    ts = data.get("_tinysol", {})
    print(f"\n{note} {name}{'' if tube == 'main' else ' @' + tube}: breath kPa | state    "
          f"swing/breath | regime  cents | open min shut | level dB | bands re < 500 Hz: "
          + " ".join(f"{b:>6}" for b in BANDS_SHOWN)
          + " | lip N rest min max | pad p-p um | screen")  # fmt: skip
    for d in ("pp", "ff"):
        b = ts.get(f"{note}:{d}")
        if b:
            print(f"{'':10}TinySOL {d}{'':63}" + " ".join(f"{b[k]:+6.1f}" for k in BANDS_SHOWN))
    for r in rows:
        head = f"  {r['pm_pa'] / 1e3:5.2f}{' t' if r.get('tongue') else '  '}"
        if "error" in r:
            print(f"{head} | error {r['error'][:70]}")
            continue
        reg = "note" if r.get("whole") else "/".join(dict.fromkeys(r.get("regimes") or ["-"]))
        c = r["cents"] if r.get("cents") is not None else float("nan")
        om = r["open_min"] if r.get("open_min") is not None else float("nan")
        sh = r["closed"] if r.get("closed") is not None else float("nan")
        b = r.get("bands_db") or {}
        bands = " ".join(f"{b.get(k, float('nan')):+6.1f}" for k in BANDS_SHOWN)
        s = r.get("lip") or {}
        lip = (f"{s['lip_rest_n']:5.2f} {s['lip_min_n']:+6.2f} {s['lip_max_n']:+6.2f} | "
               f"{s['pad_w_pp_um']:6.1f}") if s else " " * 29  # fmt: skip
        print(
            f"{head}{'':12} | {r['state']:8} {r['final_rel']:8.3f}   | {reg[:7]:7} {c:+5.0f} | "
            f"{om:7.2f} {sh:4.2f} | {r.get('level_db', float('nan')):+7.1f}  | {'':19}{bands} | "
            f"{lip} | {r.get('screen', '')[:50]}"
        )


def table(notes: list[str], like: list[str], tube: str, ref_dyn: str = "ff",
          only_whole: bool = False) -> None:  # fmt: skip
    """Every run of the notes whose variant holds each of ``like``'s parts, one line each: the
    whole notes' bands as ours minus TinySOL's ``ref_dyn`` (the like-for-like table)."""
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    ts = data.get("_tinysol", {})
    print(f"ours minus TinySOL's {ref_dyn} (dB, the sustain's partials per band re < 500 Hz)"
          f"{'' if tube == 'main' else ', the ' + tube + ' tube'}")  # fmt: skip
    print("note variant                     kPa  lip N | regime  cents | shut | level | "
          + " ".join(f"{b:>6}" for b in BANDS_SHOWN) + " | screen")  # fmt: skip
    for n in notes:
        ref = ts.get(f"{n}:{ref_dyn}")
        pre = key_of(n, "", tube)
        for key in sorted(k for k in data if k.startswith(pre)):
            v = key[len(pre) :]
            if not all(part in v for part in like):
                continue
            for r in data[key]:
                if "error" in r or (only_whole and not r.get("whole")):
                    continue
                reg = ("note" if r.get("whole")
                       else "/".join(dict.fromkeys(r.get("regimes") or ["-"])))  # fmt: skip
                c = r["cents"] if r.get("cents") is not None else float("nan")
                b = r.get("bands_db")
                bands = (" ".join(f"{b[k] - ref[k]:+6.1f}" for k in BANDS_SHOWN)
                         if b and ref else " " * 41)  # fmt: skip
                print(f"{n:4} {v:27} {r['pm_pa'] / 1e3:4.1f}{'t' if r.get('tongue') else ' '} "
                      f"{r.get('lip_n', float('nan')):5.2f} | {reg[:7]:7} {c:+5.0f} | "
                      f"{r.get('closed') or 0:4.2f} | {r.get('level_db', float('nan')):+5.1f} | "
                      f"{bands} | {r.get('screen', '')[:44]}")  # fmt: skip


IN_TUNE_C = 15.0  # the handoff's bar
OTHER_STATE_DB = -25.0  # 0.5-1 kHz this far under TinySOL's ff on a "note": another state (B-202)


def control_of(variant: str) -> str:
    """The bare control's name for a padded variant: the same lip force, no pad."""
    keep = [t for t in variant.split("_") if t[:1] == "F" or t in ("uni", "seal")]
    return "_".join(["bare", *keep])


def _same_run(rows: list[dict], r: dict) -> dict | None:
    return next((q for q in rows if q.get("tongue", False) == r.get("tongue", False)
                 and abs(q["pm_pa"] - r["pm_pa"]) <= 0.5 and "error" not in q), None)  # fmt: skip


def _cell(r: dict | None) -> str:
    if r is None:
        return "    -    "
    if "error" in r:
        return "  error  "
    if r.get("whole"):
        return f"note{r['cents']:+5.0f}"
    regs = list(dict.fromkeys(r.get("regimes") or ["-"]))
    return ("silent" if regs == ["none"] else "/".join(g[:3] for g in regs))[:9].ljust(9)


def pick_of(rows: list[dict], ref: dict | None) -> dict | None:
    """A note's pick among its runs: a whole note in its own state (its 0.5-1 kHz band not lost),
    in tune if any is (then the cleanest by the describer, then the nearest pitch), else the
    nearest pitch."""
    ok = [r for r in rows if r.get("whole") and r.get("cents") is not None and "error" not in r
          and not (ref and r.get("bands_db")
                   and r["bands_db"]["0.5-1k"] - ref["0.5-1k"] < OTHER_STATE_DB)]  # fmt: skip
    if not ok:
        return None
    tuned = [r for r in ok if abs(r["cents"]) <= IN_TUNE_C]
    clean = [r for r in tuned if r.get("screen", "").startswith("note")]
    return min(clean or tuned or ok, key=lambda r: abs(r["cents"]))


def summary(notes: list[str], like: list[str], tube: str, save: str | None = None) -> None:
    """The range's table. Per note, over the variants whose names hold ``like``'s parts: the grid
    (regime and cents per variant and breath), then the pick (``pick_of``) with its bands minus
    TinySOL's ff and its bare control at the same lip force and breath."""
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    ts = data.get("_tinysol", {})
    picks = {}
    print(f"the grid{'' if tube == 'main' else ' on the ' + tube + ' tube'} "
          f"(variants holding {like}): regime, cents")  # fmt: skip
    for n in notes:
        pre = key_of(n, "", tube)
        keys = sorted(k for k in data if k.startswith(pre) and all(p in k[len(pre) :] for p in like)
                      and not k[len(pre) :].startswith("bare"))  # fmt: skip
        rows = [dict(r, variant=k[len(pre) :]) for k in keys for r in data[k]]
        pms = sorted({r["pm_pa"] for r in rows})
        for k in keys:
            cells = [_cell(next((r for r in data[k] if r["pm_pa"] == p), None)) for p in pms]
            print(f"  {n:4} {k[len(pre) :]:28} " + " | ".join(
                f"{p / 1e3:.1f} kPa {c}" for p, c in zip(pms, cells, strict=True)))  # fmt: skip
        picks[n] = pick_of(rows, ts.get(f"{n}:ff"))
    print(
        "\nthe picks: ours minus TinySOL's ff (dB per band re < 500 Hz); 'bare': the same lip "
        "force and breath without the pad\nnote lip N  kPa | cents level open min | "
        + " ".join(f"{b:>6}" for b in BANDS_SHOWN)
        + " | bare: regime cents level   4-8k | screen"
    )
    out = {}
    for n in notes:
        r, ref = picks[n], ts.get(f"{n}:ff")
        if r is None:
            print(f"{n:4} no whole note")
            out[n] = None
            continue
        b = r.get("bands_db") or {}
        d = {k: round(b[k] - ref[k], 1) for k in BANDS_SHOWN} if b and ref else {}
        ctl = _same_run(data.get(key_of(n, control_of(r["variant"]), tube), []), r)
        cb = (ctl or {}).get("bands_db")
        c48 = f"{cb['4-8k'] - ref['4-8k']:+6.1f}" if cb and ref else "      "
        cl = (ctl or {}).get("level_db")
        ctxt = (f"{_cell(ctl)} {'' if cl is None else f'{cl:+5.1f}':>5} {c48}"
                if ctl else "not run".ljust(22))  # fmt: skip
        nan = float("nan")
        om = r.get("open_min") or 0.0
        print(f"{n:4} {r.get('lip_n', nan):5.2f} {r['pm_pa'] / 1e3:4.1f} | "
              f"{r['cents']:+5.0f} {r.get('level_db', nan):+5.1f}  {om:6.2f}  | "
              + " ".join(f"{d.get(k, float('nan')):+6.1f}" for k in BANDS_SHOWN)
              + f" | {ctxt} | {r.get('screen', '')[:40]}")  # fmt: skip
        out[n] = {"variant": r["variant"], "lip_n": r.get("lip_n"), "pm_pa": r["pm_pa"],
                  "cents": r["cents"], "level_db": r.get("level_db"), "closed": r.get("closed"),
                  "screen": r.get("screen"), "minus_tinysol_ff": d,
                  "bare": None if ctl is None else {
                      "whole": ctl.get("whole"), "regimes": ctl.get("regimes"),
                      "cents": ctl.get("cents"), "level_db": cl,
                      "minus_tinysol_ff": ({k: round(cb[k] - ref[k], 1) for k in BANDS_SHOWN}
                                           if cb and ref else None)}}  # fmt: skip
    if save:
        (OUT / save).write_text(json.dumps({"tube": tube, "like": like, "picks": out}, indent=1),
                                encoding="utf-8", newline="\n")  # fmt: skip


# The loud note's target (docs/woodwind/BASSOON_LIP_HANDOFF.md step 2): the mids within +-4 dB of
# TinySOL's ff, the top no more than +6 dB over it, in tune, and 6 dB over the damped lip's own pp
TARGET_MIDS_DB, TARGET_TOP_DB, TARGET_OVER_PP_DB = 4.0, 6.0, 6.0
PP_LEVEL_DB = {"C2": -22.1, "E2": -20.7, "G2": -21.2, "C3": -31.9, "D3": -26.2}  # B-204's points


def ff_map(note: str, like: list[str], tube: str, pp_level_db: float | None = None,
           max_cents: float = 50.0) -> list[dict]:  # fmt: skip
    """The loud end's map for one note: every whole note (its own state, within ``max_cents``) of
    the variants holding ``like``'s parts, with the mids' gap (1-1.4 and 1.4-2 kHz minus TinySOL's
    ff), the top's excess (2-4 and 4-8 kHz) and the target's four checks; sorted by the distance
    to the target (the worst band's miss, dB; 0: the bands meet it)."""
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    ref = data["_tinysol"][f"{note}:ff"]
    pp = PP_LEVEL_DB.get(note) if pp_level_db is None else pp_level_db
    pre = key_of(note, "", tube)
    rows = []
    for key in (k for k in data if k.startswith(pre) and all(p in k[len(pre) :] for p in like)):
        for r in data[key]:
            b = r.get("bands_db")
            if not (r.get("whole") and b) or abs(r["cents"]) > max_cents:
                continue
            d = {k: b[k] - ref[k] for k in BANDS_SHOWN}
            if d["0.5-1k"] < OTHER_STATE_DB:
                continue
            miss = max(abs(d["1-1.4k"]) - TARGET_MIDS_DB, abs(d["1.4-2k"]) - TARGET_MIDS_DB,
                       d["2-4k"] - TARGET_TOP_DB, d["4-8k"] - TARGET_TOP_DB, 0.0)  # fmt: skip
            loud = None if pp is None else r["level_db"] - pp
            rows.append({
                "variant": key[len(pre) :], "pm_kpa": r["pm_pa"] / 1e3, "lip_n": r.get("lip_n"),
                "cents": r["cents"], "level_db": r["level_db"], "over_pp_db": loud, "d": d,
                "miss_db": miss, "in_tune": abs(r["cents"]) <= IN_TUNE_C,
                "loud": loud is not None and loud >= TARGET_OVER_PP_DB,
                "screen": r.get("screen", ""), "closed": r.get("closed"),
                "open_min": r.get("open_min"),
            })  # fmt: skip
    rows.sort(key=lambda r: (r["miss_db"], abs(r["cents"])))
    print(f"{note}{'' if tube == 'main' else ' @' + tube}: whole notes within {max_cents:g} c, "
          f"nearest the target first (mids +-{TARGET_MIDS_DB:g} dB, top <= +{TARGET_TOP_DB:g} dB, "
          f"+-{IN_TUNE_C:g} c, >= {TARGET_OVER_PP_DB:g} dB over its pp at {pp} dB); "
          "ours minus TinySOL's ff")  # fmt: skip
    print("variant                       kPa lip N | cents level re pp | "
          + " ".join(f"{b:>6}" for b in BANDS_SHOWN)
          + " | miss  tune loud | shut  open | screen")  # fmt: skip
    nan = float("nan")
    for r in rows:
        d = r["d"]
        over = nan if r["over_pp_db"] is None else r["over_pp_db"]
        shut = nan if r["closed"] is None else r["closed"]
        o_min = nan if r["open_min"] is None else r["open_min"]
        print(f"{r['variant']:28} {r['pm_kpa']:4.1f} {r['lip_n'] or nan:5.2f} | {r['cents']:+5.0f} "
              f"{r['level_db']:+5.1f} {over:+5.1f} | "
              + " ".join(f"{d[k]:+6.1f}" for k in BANDS_SHOWN)
              + f" | {r['miss_db']:4.1f}  {'yes' if r['in_tune'] else ' no'}  "
              f"{'yes' if r['loud'] else ' no'} | {shut:4.2f} {o_min:5.2f} | "
              + r["screen"][:28])  # fmt: skip
    return rows


def harmonics(note: str, clips: list[str], f_max_hz: float = 4000.0) -> dict:
    """Each clip's harmonics one by one (dB re its partials under 500 Hz, clip_bands' window and
    rule), to ``f_max_hz``. ``clips``: ``name=source``, the source a wav under lip_follow/ or
    ``tinysol:ff``; the first clip is the reference the others are shown against."""
    import bassoon_sphere as bs
    import soundfile as sf

    out = {}
    for item in clips:
        name, src = item.split("=", 1)
        if src.startswith("tinysol:"):
            tinysol_ref(note, src.split(":")[1])
            path = OUT / "refs" / folder(note) / f"TinySOL_{src.split(':')[1]}.wav"
        else:
            path = OUT / src
        x, fs = sf.read(path)
        x = x.mean(axis=1) if x.ndim > 1 else x
        x = x[int(0.4 * fs) : x.size - int(0.1 * fs)]
        p = bs.spectrum(x[:, None])[:, 0]
        f = np.fft.rfftfreq(x.size, 1 / fs)
        f0 = bs.find_f0(f, p, bs.f_nom(note))
        k = np.round(f / f0)
        harm = (k >= 1) & (np.abs(f - k * f0) <= 0.1 * f0 + 2 * (f[1] - f[0]))
        ref = float(p[harm & (f < 500)].sum())
        hs = np.arange(1, int(f_max_hz / f0) + 1)
        each = [max(float(p[harm & (k == h)].sum()), 1e-30) / ref for h in hs]
        out[name] = {"f0_hz": f0, "db": [float(10 * np.log10(v)) for v in each]}
    names = list(out)
    f0 = out[names[0]]["f0_hz"]
    print(f"{note}: harmonics, dB re the partials under 500 Hz; then each minus {names[0]}")
    print("  h    Hz | " + " ".join(f"{n[:12]:>12}" for n in names) + " | "
          + " ".join(f"{n[:12]:>12}" for n in names[1:]))  # fmt: skip
    for i in range(len(out[names[0]]["db"])):
        a = [out[n]["db"][i] if i < len(out[n]["db"]) else float("nan") for n in names]
        print(f" {i + 1:2d} {(i + 1) * f0:5.0f} | " + " ".join(f"{v:+12.1f}" for v in a) + " | "
              + " ".join(f"{v - a[0]:+12.1f}" for v in a[1:]))  # fmt: skip
    return out


LISTEN_CUT_S = 0.06  # our clips' first 60 ms: the simulation's start click (a known fault)
LISTEN_FADE_S = 0.02


def listen(picks_path: Path, sub: str) -> None:
    """The listening set as a command. ``picks_path``: a JSON {note: {file name: source}}, the
    source a clip under lip_follow/ (``onset/C3/<variant>_4.00kPa_t.wav``, ``round2/C3/...``) or
    ``tinysol:ff`` / ``tinysol:pp``. Ours lose their first 60 ms with a 20 ms fade-in and are
    re-normalised to -20 LUFS; TinySOL's clips (refs/, -20 LUFS) are copied untouched. Each clip is
    screened (tutti.woodwind.describe) into <sub>/README.txt; the picks are copied beside it."""
    import bassoon_b3 as b3
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain
    from tutti.woodwind import describe as ds

    picks = json.loads(picks_path.read_text(encoding="utf-8"))
    out = OUT / sub
    out.mkdir(parents=True, exist_ok=True)
    lines = [
        f"The damped lip, by ear (bassoon_lip_follow.py listen --picks {picks_path.name} "
        f"--out {sub}). Every clip at -20 LUFS; ours without their first 60 ms.",
        "",
    ]
    for note, files in picks.items():
        each = out / folder(note)
        each.mkdir(exist_ok=True)
        for old in each.glob("*.wav"):
            old.unlink()
        lines.append(f"{note}:")
        for name, src in files.items():
            if src.startswith("tinysol:"):
                dyn = src.split(":")[1]
                if tinysol_ref(note, dyn) is None:
                    lines.append(f"  {name}: no TinySOL {dyn}")
                    continue
                x, fs = sf.read(OUT / "refs" / folder(note) / f"TinySOL_{dyn}.wav")
            else:
                x, fs = sf.read(OUT / src)
                if fs != FS:
                    raise ValueError(f"{src}: {fs} Hz")
                x = x[int(LISTEN_CUT_S * FS) :].copy()
                n = int(LISTEN_FADE_S * FS)
                x[:n] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
                x = x * loudness_gain(x)
            sf.write(each / f"{name}.wav", x.astype(np.float32), FS)
            try:
                word = ds.sentence(ds.describe(x, fs, b3.midi(note)))
            except Exception as exc:  # noqa: BLE001 (nothing to describe)
                word = f"- ({type(exc).__name__})"
            lines.append(f"  {name}.wav  <- {src}  | {word}")
        lines.append("")
    (out / "picks.json").write_text(json.dumps(picks, indent=1), encoding="utf-8", newline="\n")
    (out / "README.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))


def run(notes: list[str], names: list[str], jobs: int, sub: str) -> None:
    """Each note's pp and ff per variant, played and judged: the regime, the level, the shut
    share, what the lip saw, and the sustain's partials per band against TinySOL's clip (the
    measure of bassoon_seal_vs_sphere.py, on -20 LUFS clips written to lip_follow/<sub>/<note>/)."""
    import bassoon_onset_listen as ol
    import bassoon_seal_vs_sphere as svs
    import bassoon_sphere as bs
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    tasks = [(n, d, v, True) for v in names for n in notes for d in ("pp", "ff")]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    out = OUT / sub
    refs = ROOT / "reports/woodwind/bassoon/soft_seal/listen"
    ts: dict = {}
    for r in rows:
        n, d = r["note"], r["dyn"]
        if (n, d) not in ts:
            p = next((refs / n).glob(f"*_TinySOL_{d}.wav"), None)
            ts[(n, d)] = None if p is None else svs.clip_bands(p, n)
        if "radiated" not in r:
            continue
        x = ol._clip(r)
        r["screen"] = ol._screen(r, n)
        (out / n).mkdir(parents=True, exist_ok=True)
        path = out / n / f"{r['variant']}_{d}.wav"
        sf.write(path, (x * loudness_gain(x)).astype(np.float32), FS)
        b = svs.clip_bands(path, n)
        r["bands_db"] = {k: round(b[k]["db"], 1) for k in bs.NAMES}
        if ts[(n, d)] is not None:
            r["bands_re_tinysol"] = {k: round(b[k]["db"] - ts[(n, d)][k]["db"], 1)
                                     for k in bs.NAMES}  # fmt: skip
        del r["radiated"]
    path = OUT / f"{sub}.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    done = {(r["note"], r["dyn"], r["variant"]) for r in rows}
    old = [r for r in old if (r["note"], r["dyn"], r["variant"]) not in done]
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"rows": old + rows}, indent=1, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    show(old + rows)


BANDS_SHOWN = ("0.5-1k", "1-1.4k", "1.4-2k", "2-4k", "4-8k", "8-16k")


def show(rows: list[dict]) -> None:
    order = {n: i for i, n in enumerate(NOTES)}
    rows = sorted(rows, key=lambda r: (order.get(r["note"], 99), r["dyn"] != "pp"))
    ff = {r["note"]: r["level_db"] for r in rows
          if r.get("variant") == "bare" and r["dyn"] == "ff" and "error" not in r}  # fmt: skip
    print("note dyn variant            | regime   c  | re bare ff | shut  min  | ours - TinySOL: "
          + " ".join(f"{b:>6}" for b in BANDS_SHOWN)
          + " | lip N rest   min    max | let go | pad w p-p um | screen")  # fmt: skip
    for r in rows:
        head = f"{r['note']:4} {r['dyn']} {r['variant']:18}"
        if "error" in r:
            print(f"{head} | error {r['error'][:80]}")
            continue
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"])))  # fmt: skip
        c = r["cents"] if r["cents"] is not None else float("nan")
        lvl = r["level_db"] - ff.get(r["note"], float("nan"))
        b = r.get("bands_re_tinysol") or {}
        bands = " ".join(f"{b.get(k, float('nan')):+6.1f}" for k in BANDS_SHOWN)
        s = r.get("lip") or {}
        lip = (f"{s['lip_rest_n']:5.2f} {s['lip_min_n']:+6.2f} {s['lip_max_n']:+6.2f} | "
               f"{s['letgo_max']:5.2f}  | {s['pad_w_pp_um']:7.1f}") if s else " " * 40  # fmt: skip
        print(
            f"{head} | {reg[:7]:7} {c:+4.0f} | {lvl:+6.1f}     | {r['closed']:.2f} "
            f"{r['open_min']:5.2f} | {'':16}{bands} | {lip} | {r.get('screen', '')[:40]}"
        )


def main() -> None:
    global ENGINE
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check", "linear", "dump", "onset", "run", "show", "table",
                                    "summary", "map", "harmonics", "listen", "agree",
                                    "steady"])  # fmt: skip
    ap.add_argument("--sample", type=int, default=100, help="agree: stored Python rows to rerun")
    ap.add_argument("--seed", type=int, default=1, help="agree: the sample's seed")
    ap.add_argument("--draws", type=int, default=None,
                    help="agree (2), steady (8): runs a point in Rust, the k-th's breath "
                         "x (1 + k e-13)")  # fmt: skip
    ap.add_argument("--pp-level", type=float, default=None,
                    help="map: the note's own pp level, dB (default B-204's)")  # fmt: skip
    ap.add_argument("--max-cents", type=float, default=50.0, help="map: the widest pitch shown")
    ap.add_argument("--clips", nargs="+", default=[],
                    help="harmonics: name=source (a wav here, or tinysol:ff)")  # fmt: skip
    ap.add_argument("--save", default=None, help="summary: the picks' JSON (under lip_follow/)")
    ap.add_argument("--lo", type=float, default=1.0, help="onset: the lowest breath, kPa")
    ap.add_argument("--hi", type=float, default=2.4, help="onset: the highest breath, kPa")
    ap.add_argument("--n", type=int, default=13, help="onset: breaths per variant")
    ap.add_argument("--breaths", type=float, nargs="+", default=None,
                    help="onset: the breaths, kPa (in place of --lo --hi --n)")  # fmt: skip
    ap.add_argument("--points", nargs="+", default=[],
                    help="onset: single runs NOTE:VARIANT:KPA, not the product")  # fmt: skip
    ap.add_argument("--controls", action="store_true",
                    help="onset: add each padded run's bare control")  # fmt: skip
    ap.add_argument("--dur", type=float, default=3.0, help="onset: each run's length, s")
    ap.add_argument("--tongue", action="store_true", help="onset: a tongued start")
    ap.add_argument("--tube", default="main",
                    help="onset / table: main's tube, 'tuned' (the tuned instrument's) or "
                    "'lip-<name>' (tubes/lip-<name>.json, bassoon_lip_tune.py)")  # fmt: skip
    ap.add_argument("--note", default="E2")
    ap.add_argument("--dyn", default="ff")
    ap.add_argument("--notes", nargs="+", default=None,
                    help="run: default the five; onset / table: several notes")  # fmt: skip
    ap.add_argument("--variants", nargs="+", default=["bare"])
    ap.add_argument("--like", nargs="*", default=[], help="table: parts the variant's name holds")
    ap.add_argument("--ref", default="ff", help="table: TinySOL's dynamic to subtract")
    ap.add_argument("--whole", action="store_true", help="table: whole notes only")
    ap.add_argument("--picks", default=None, help="listen: the picks' JSON (under lip_follow/)")
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--out", default="listen", help="run: the folder (and json) under lip_follow/")
    ap.add_argument("--engine", choices=["rust", "python"], default=ENGINE,
                    help="onset: the time loop (python: the reference, ~40 x slower)")  # fmt: skip
    a = ap.parse_args()
    ENGINE = os.environ["TUTTI_SHELL_ENGINE"] = a.engine  # the pool's workers read the environment
    if a.cmd == "check":
        check()
        return
    if a.cmd == "show":
        show(json.loads((OUT / f"{a.out}.json").read_text(encoding="utf-8"))["rows"])
        return
    if a.cmd == "table":
        table(a.notes or [a.note], a.like, a.tube, a.ref, a.whole)
        return
    if a.cmd == "summary":
        summary(a.notes or [a.note], a.like, a.tube, a.save)
        return
    if a.cmd == "harmonics":
        harmonics(a.note, a.clips)
        return
    if a.cmd == "map":
        for n in a.notes or [a.note]:
            ff_map(n, a.like, a.tube, a.pp_level, a.max_cents)
        return
    if a.cmd == "listen":
        if a.picks is None or a.out == "listen":
            raise SystemExit("listen: --picks FILE and --out NAME (not 'listen': B-203's set)")
        listen(OUT / a.picks, a.out)
        return
    gauss()  # built once here, read by the workers
    if a.cmd == "linear":
        linear(a.note, a.dyn, a.variants)
        return
    if a.cmd == "dump":
        dump(a.note, a.dyn, a.variants)
        return
    if a.cmd == "agree":
        agree(a.sample, a.jobs, a.seed, a.like, a.draws or 2)
        return
    if a.cmd == "steady":  # --picks FILE and / or --points NOTE:VARIANT:KPA on --tube
        pts = picked_points(OUT / a.picks) if a.picks else []
        pts += [(n, v, float(p) * 1e3, a.tube) for n, v, p in (s.split(":") for s in a.points)]
        steady(pts, a.draws or 8, a.jobs, a.dur)
        return
    if a.cmd == "onset":
        pms = (np.array(a.breaths) if a.breaths else np.linspace(a.lo, a.hi, a.n)) * 1e3
        pts = [(n, v, float(p) * 1e3) for n, v, p in (s.split(":") for s in a.points)]
        onset(a.notes or [a.note], a.variants, pms.tolist(), a.dur, a.jobs, a.tongue, a.tube,
              pts or None, a.controls)  # fmt: skip
        return
    run(a.notes or list(NOTES), a.variants, a.jobs, a.out)


if __name__ == "__main__":
    main()
