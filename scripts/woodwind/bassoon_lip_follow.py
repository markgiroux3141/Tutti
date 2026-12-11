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
    uv run python scripts/woodwind/bassoon_lip_follow.py show [--out NAME]

``F<n>`` in a name sets the lip's force (N) in place of the note's table value (``onset`` only: the
old embouchures don't fit a damped lip; LEDGER B-198). A silent or near-threshold run takes ~3 x a
sounding one, so pick breaths that speak.

Writes reports/woodwind/bassoon/lip_follow/ (linear_<note>_<dyn>.json;
lipD_<variant>_<note>_<dyn>.npz for the HB tools; <out>.json, one row per note, dyn, variant,
with what the lip saw; <out>/<note>/<variant>_<dyn>.wav at -20 LUFS; onset.json and
onset/<note>/<variant>_<kPa>kPa[_t].wav).
LEDGER B-195 to B-204.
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
F_LIN = np.array([100, 200, 300, 500, 700, 1000, 1400, 2000, 3000, 4000, 6000, 8000, 12000,
                  16000], float)  # fmt: skip


def parse(name: str) -> dict:
    """A variant's name -> its parts (see the module's doc)."""
    spec = {"c": 0.0, "m": 0.0, "uni": False, "pad": PAD_MM, "sides": (1, -1), "seal": False,
            "log": False, "force": None}  # fmt: skip
    for tok in name.split("_"):
        if tok in ("bare", ""):
            continue
        if tok == "uni":
            spec["uni"] = True
        elif tok == "one":
            spec["sides"] = (1,)
        elif tok == "seal":
            spec["seal"] = True
        elif tok == "log":
            spec["log"] = True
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

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()
        self._lu_key, self._lu = None, None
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
        if self.logging:
            self._log(area)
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
                    self._lu_key, self._lu = key, sla.lu_factor(mat)
                lam = sla.lu_solve(self._lu, -ka * g_free[ia] + b_damp[ia])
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
        """Over the sustain: what the lip sees (see ``probe``)."""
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
        held["t"] = TissueReed(orig(*a, **k), spec | {"log": True})
        return held["t"]

    sp.build = build
    if spec["force"] is not None:
        b3.lip_force_n = lambda _m, _dyn="mf", _lips="mean", _f=spec["force"]: _f
    try:
        row = ob.run_one(step)
    finally:
        sp.build, b3.lip_force_n = orig, orig_force
    row["variant"] = name
    if "t" in held and "error" not in row:
        row["lip"] = held["t"].stats(FS_SIM, b3.BODY_S)
        row["lip_n"] = held["t"].stats_rest_n()
    return row


def onset(note: str, names: list[str], lo_pa: float, hi_pa: float, n: int, dur_s: float,
          jobs: int, tongue: bool) -> None:  # fmt: skip
    """The padded reed's playing range and its onset's kind (LEDGER B-178's measure): n breaths
    evenly from lo to hi, each risen (gently, or tongued with ``tongue``) and held dur_s on
    main's tube. A direct onset settles at swings that grow from zero with the breath; an
    inverse one decays or lands loud. Each sounding run's clip (-20 LUFS) and its bands against
    TinySOL's pp and ff (bassoon_seal_vs_sphere.py's measure) are kept."""
    import bassoon_onset_listen as ol
    import bassoon_seal_vs_sphere as svs
    import bassoon_sphere as bs
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    pms = np.linspace(lo_pa, hi_pa, n)
    opts = {"audio": True} | ({"tongue": True} if tongue else {})
    tasks = [(v, ("step", f"main:{note}", float(p), dur_s, opts)) for v in names for p in pms]
    t0 = time.perf_counter()
    rows = []
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for r in ex.map(onset_one, tasks):  # in the tasks' order: a line each as they land
            rows.append(r)
            what = r.get("state", r.get("error", "?"))
            print(f"[{time.perf_counter() - t0:5.0f} s] {r['variant']} {r['pm_pa'] / 1e3:.2f} kPa: "
                  f"{what} {r.get('regimes')}", flush=True)  # fmt: skip
    refs = ROOT / "reports/woodwind/bassoon/soft_seal/listen"
    ts = {}
    for d in ("pp", "ff"):
        ref = next((refs / note).glob(f"*_TinySOL_{d}.wav"), None)
        ts[d] = None if ref is None else svs.clip_bands(ref, note)
    out = OUT / "onset" / note
    out.mkdir(parents=True, exist_ok=True)
    for r in rows:
        r["tongue"] = tongue
        if "radiated" not in r:
            continue
        x = np.asarray(r["radiated"], float)
        i0 = int(0.5 * r["fs_rad"])
        r["level_db"] = float(20 * np.log10(np.std(x[i0:]) + 1e-12))
        if r.get("whole"):
            clip = ol._clip(r)
            wav = out / f"{r['variant']}_{r['pm_pa'] / 1e3:.2f}kPa{'_t' if tongue else ''}.wav"
            sf.write(wav, (clip * loudness_gain(clip)).astype(np.float32), FS)
            bd = svs.clip_bands(wav, note)
            r["bands_db"] = {k: round(bd[k]["db"], 1) for k in bs.NAMES}
        del r["radiated"]
    path = OUT / "onset.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for v in names:
        mine = [r for r in rows if r["variant"] == v]
        key = f"{note}:{v}"
        keep = [r for r in old.get(key, [])
                if r.get("tongue", False) != tongue
                or all(abs(r["pm_pa"] - m["pm_pa"]) > 0.5 for m in mine)]  # fmt: skip
        old[key] = sorted(keep + mine, key=lambda r: r["pm_pa"])
    old["_tinysol"] = old.get("_tinysol", {}) | {
        f"{note}:{d}": {k: round(b[k]["db"], 1) for k in bs.NAMES}
        for d, b in ts.items() if b is not None
    }  # fmt: skip
    path.write_text(json.dumps(old, indent=1, default=float), encoding="utf-8", newline="\n")
    for v in names:
        show_onset(note, v, old)


def show_onset(note: str, name: str, data: dict) -> None:
    rows = data.get(f"{note}:{name}", [])
    ts = data.get("_tinysol", {})
    print(f"\n{note} {name}: breath kPa | state    swing/breath | regime  cents | open min | "
          f"level dB | bands re < 500 Hz: " + " ".join(f"{b:>6}" for b in BANDS_SHOWN)
          + " | lip N rest min max | pad p-p um")  # fmt: skip
    for d in ("pp", "ff"):
        b = ts.get(f"{note}:{d}")
        if b:
            print(f"{'':10}TinySOL {d}{'':58}" + " ".join(f"{b[k]:+6.1f}" for k in BANDS_SHOWN))
    for r in rows:
        head = f"  {r['pm_pa'] / 1e3:5.2f}{' t' if r.get('tongue') else '  '}"
        if "error" in r:
            print(f"{head} | error {r['error'][:70]}")
            continue
        reg = "note" if r.get("whole") else "/".join(dict.fromkeys(r.get("regimes") or ["-"]))
        c = r["cents"] if r.get("cents") is not None else float("nan")
        om = r["open_min"] if r.get("open_min") is not None else float("nan")
        b = r.get("bands_db") or {}
        bands = " ".join(f"{b.get(k, float('nan')):+6.1f}" for k in BANDS_SHOWN)
        s = r.get("lip") or {}
        lip = (f"{s['lip_rest_n']:5.2f} {s['lip_min_n']:+6.2f} {s['lip_max_n']:+6.2f} | "
               f"{s['pad_w_pp_um']:6.1f}") if s else ""  # fmt: skip
        print(
            f"{head}{'':12} | {r['state']:8} {r['final_rel']:8.3f}   | {reg[:7]:7} {c:+5.0f} | "
            f"{om:7.2f}  | {r.get('level_db', float('nan')):+7.1f}  | {'':19}{bands} | {lip}"
        )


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
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check", "linear", "dump", "onset", "run", "show"])
    ap.add_argument("--lo", type=float, default=1.0, help="onset: the lowest breath, kPa")
    ap.add_argument("--hi", type=float, default=2.4, help="onset: the highest breath, kPa")
    ap.add_argument("--n", type=int, default=13, help="onset: breaths per variant")
    ap.add_argument("--dur", type=float, default=3.0, help="onset: each run's length, s")
    ap.add_argument("--tongue", action="store_true", help="onset: a tongued start")
    ap.add_argument("--note", default="E2")
    ap.add_argument("--dyn", default="ff")
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--variants", nargs="+", default=["bare"])
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--out", default="listen", help="run: the folder (and json) under lip_follow/")
    a = ap.parse_args()
    if a.cmd == "check":
        check()
        return
    if a.cmd == "show":
        show(json.loads((OUT / f"{a.out}.json").read_text(encoding="utf-8"))["rows"])
        return
    gauss()  # built once here, read by the workers
    if a.cmd == "linear":
        linear(a.note, a.dyn, a.variants)
        return
    if a.cmd == "dump":
        dump(a.note, a.dyn, a.variants)
        return
    if a.cmd == "onset":
        onset(a.note, a.variants, a.lo * 1e3, a.hi * 1e3, a.n, a.dur, a.jobs, a.tongue)
        return
    run(a.notes, a.variants, a.jobs, a.out)


if __name__ == "__main__":
    main()
