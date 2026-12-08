"""The onset's whole branch (the human-pp work, 2026-12-08): what makes a quiet, non-beating
oscillation possible on our bassoon. DGK 2000's criterion (``bassoon_onset_dgk.py``) keeps two
harmonics and calls 18 of 20 onsets direct, while every time-domain run jumps to beating within tens
of pascals (reports/woodwind/bassoon/pp_regime/README.md: "the criterion's second-order truncation
misses it"). Two tools on one model, so each checks the other:

``hb``: harmonic balance with all harmonics to ~6 kHz, the branch followed in the fundamental's
amplitude a (P_1 = a, real; Newton on pm, f, P_2..P_N). pm(a) rising from the Hopf point is a direct
onset, falling an inverse one. It finds every periodic state, stable or not.

``twin``: the same model in time (McIntyre, Schumacher & Woodhouse 1983: the tube as its
reflection function r = IFFT[(Z - Z0) / (Z + Z0)], p = Z0 u + 2 r * p+), the breath held with a
little turbulence from rest: which state the instrument actually reaches.

``modes``: each resonance's own Hopf threshold (where the reed's negative conductance reaches Re Y
at the resonance): which goes unstable first as the breath rises.

The model: the reed's area S(t) = D * S_static(pm - p) (``reed``: 'qs' D = 1, quasi-static;
'm<f>q<Q>' a damped mass, the reed-lab's lip (2nd-order low-pass at f Hz); 's<rho>m<f>q<Q>' a
two-rate reed, rho + (1 - rho) x that low-pass; 'd<us>' a pure delay: a lag without loss), the flow
u = c S sqrt(2 dp / rho) (or the viscous slit in series, ``film<x>``). S_static from ``law``
(Grothe's, main's pp reed). The tube: main's with the reed channel and the reed's volume made up to
Grothe's (as ``bassoon_onset_dgk``).

    uv run python scripts/woodwind/bassoon_hb.py hb --notes E2 --laws grothe --reeds qs
    uv run python scripts/woodwind/bassoon_hb.py twin --notes E2 --pm-kpa 1.9 2.0 2.2 --reeds qs
"""

from __future__ import annotations

import argparse
import json
import math
import pickle
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_onset_dgk as dgk  # noqa: E402

from tutti.core.common import rng, smooth_noise  # noqa: E402
from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import bore_impedance as bi  # noqa: E402
from tutti.woodwind.air import RHO, C  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/hb"
CACHE = ROOT / "cache/woodwind/bassoon_hb"
FS_TWIN = 24000.0
N_FFT = 1 << 17  # the tube's grid: fs / N = 0.18 Hz
F_HB_MAX_HZ = 6000.0
MU_AIR = 1.8e-5
TUBE_VERSION = "1"


@dataclass
class Tube:
    note: str
    freqs: np.ndarray  # k fs / N, k = 0..N/2
    z: np.ndarray  # input impedance, Pa s / m^3
    z0: float  # the input's characteristic impedance
    f1: float
    reed: br.BassoonReed

    def y_at(self, f) -> np.ndarray:
        y = 1 / self.z
        f = np.asarray(f, float)
        return np.interp(f, self.freqs, y.real) + 1j * np.interp(f, self.freqs, y.imag)


def tube(note: str, lip_dyn: str = "pp", wall: str = "engine") -> Tube:
    """main's tube for ``note`` with the reed channel and Grothe's Veq (as ``bassoon_onset_dgk``),
    and main's reed at the note's ``lip_dyn`` lip force (b3 'paired'). ``wall``: b3's wall loss
    ('engine', 'grothe'). Cached."""
    path = CACHE / f"{note.replace('#', 's')}_{lip_dyn}_{wall}_v{TUBE_VERSION}.pkl"
    if path.exists():
        d = pickle.loads(path.read_bytes())  # noqa: S301 (our own cache)
        if isinstance(d, dict):
            return Tube(**d)
    body = main_bassoon()
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    reed = br.with_grothe_veq(
        br.embouchure(b3.lip_force_n(b3.midi(note), lip_dyn, "paired")), body.reed_channel_m3()
    )
    vol = reed.volume_m3 + br.pump_volume_m3(reed)
    bore = body.bore(reed=True)
    freqs = np.arange(N_FFT // 2 + 1) * FS_TWIN / N_FFT
    fz = freqs.copy()
    fz[0] = 0.5 * freqs[1]
    w = b3.WALLS[wall]
    z = bi.input_impedance(bore, area, fz, reed_volume_m3=vol, wall=w)[0]
    zd = bi.input_impedance(bore, area, dgk.FREQS, reed_volume_m3=vol, wall=w)[0]
    f1 = dgk.f1_of(1 / zd, zd)
    z0 = RHO * C / (math.pi * float(bore.radius(np.array([0.0]))[0]) ** 2)
    tb = Tube(note, freqs, z, z0, f1, reed)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(dict(tb.__dict__)))
    return tb


# ---- the reed: S_static(dp), the flow u(S, dp), its response D(f) ----


@dataclass
class Law:
    s_static: Callable
    flow: Callable
    p_close: float
    s0: float

    def g(self, dp):
        return self.flow(self.s_static(dp), dp)


def _bernoulli(c: float):
    def flow(s, dp):
        return c * np.maximum(s, 0.0) * np.sign(dp) * np.sqrt(2 * np.abs(dp) / RHO)

    return flow


def law_of(name: str, reed: br.BassoonReed) -> Law:
    """'grothe' (main's reed: S0 (1 - dp / pM)^gamma), 'gamma<x>' (another gamma), 'film<x>'
    (Grothe's area with a viscous slit in series, the air's viscosity x x:
    dp = rho / 2 (u / (c S))^2 + R u, R = 12 mu L / (w h^3), h = S / w, w 14 mm, L 4 mm:
    ShellReed.film_rows = 4's span)."""
    gam = reed.gamma
    if name.startswith("gamma"):
        gam = float(name[5:])

    def s_static(dp):
        return reed.s0_m2 * np.clip(1 - np.asarray(dp, float) / reed.p_m_pa, 0.0, None) ** gam

    if name.startswith("film"):
        mu = MU_AIR * float(name[4:])
        w_m, l_m, c = 14e-3, 4e-3, reed.flow_coef

        def flow(s, dp):
            s = np.maximum(s, 0.0)
            h = np.maximum(s / w_m, 1e-9)
            r = 12 * mu * l_m / (w_m * h**3)
            a = 0.5 * RHO / np.maximum(c * s, 1e-14) ** 2
            ad = np.abs(dp)
            return np.where(s > 0, np.sign(dp) * 2 * ad / (r + np.sqrt(r * r + 4 * a * ad)), 0.0)

        return Law(s_static, flow, reed.p_m_pa, reed.s0_m2)
    if name in ("grothe",) or name.startswith("gamma"):
        return Law(s_static, _bernoulli(reed.flow_coef), reed.p_m_pa, reed.s0_m2)
    raise ValueError(name)


def response(spec: str):
    """The reed's area response D(f) (complex, D(0) = 1) and its discrete form for the twin."""
    if spec == "qs":
        return lambda f: np.ones_like(np.asarray(f, float), complex)
    if "*" in spec:  # a product of responses (e.g. the shell's and a lag: file:x.npz*d250)
        parts = [response(p) for p in spec.split("*")]
        return lambda f: np.prod([p(f) for p in parts], axis=0)
    if spec.startswith("file:"):  # a tabulated response (e.g. the shell's), npz: freqs_hz, d
        tab = np.load(spec[5:])
        fq, dv = tab["freqs_hz"], tab["d"]
        return lambda f: (np.interp(np.asarray(f, float), fq, dv.real)
                          + 1j * np.interp(np.asarray(f, float), fq, dv.imag))  # fmt: skip
    if spec.startswith("s"):  # a two-rate reed: s<rho>m<f>q<Q>, D = rho + (1 - rho) L(f)
        rho = float(spec[1:].split("m")[0])
        low = response(spec[spec.index("m") :])
        return lambda f: rho + (1 - rho) * low(f)
    if spec.startswith("m"):
        fr, q = (float(v) for v in spec[1:].split("q"))
        return lambda f: 1 / (1 - (np.asarray(f) / fr) ** 2 + 1j * np.asarray(f) / (fr * q))
    if spec.startswith("d"):
        tau = float(spec[1:]) * 1e-6
        return lambda f: np.exp(-2j * np.pi * np.asarray(f) * tau)
    raise ValueError(spec)


# ---- the harmonic balance ----


def _unpack(x, a, n):
    pm, f = x[0], x[1]
    p = np.zeros(n + 1, complex)
    p[1] = a
    p[2:] = x[2::2] + 1j * x[3::2]
    return pm, f, p


def _wave(p, m):
    return np.fft.irfft(np.concatenate([p, np.zeros(m // 2 + 1 - p.size)]) * m / 2, m)


def _area(dp, f, m, law: Law, d):
    ss = law.s_static(dp)
    if d is None:
        return ss
    return np.fft.irfft(np.fft.rfft(ss) * d(f * np.arange(m // 2 + 1)), m)


def residual(x, a, n, m, tb: Tube, law: Law, d, scale):
    pm, f, p = _unpack(x, a, n)
    dp = pm - _wave(p, m)
    u = law.flow(_area(dp, f, m, law, d), dp)
    uc = np.fft.rfft(u)[: n + 1] * 2 / m
    r = (tb.y_at(f * np.arange(1, n + 1)) * p[1:] - uc[1:]) / scale
    return np.concatenate(
        [[r[0].real, r[0].imag], np.ravel(np.column_stack([r[1:].real, r[1:].imag]))]
    )


def _band_db(pw: np.ndarray, fn: np.ndarray) -> float:
    return float(10 * np.log10(pw[(fn >= 1000) & (fn <= 1400)].sum() / pw[fn > 0].sum() + 1e-30))


def describe(x, a, n, m, tb: Tube, law: Law, d) -> dict:
    pm, f, p = _unpack(x, a, n)
    dp = pm - _wave(p, m)
    s = _area(dp, f, m, law, d)
    pw = np.abs(p) ** 2
    return {
        "a_pa": float(a),
        "pm_pa": float(pm),
        "f_hz": float(f),
        "swing": float((dp.max() - dp.min()) / law.p_close),
        "s_min": float(s.min() / law.s0),
        "shut": float(np.mean(s <= 1e-3 * law.s0)),
        "band_db": _band_db(pw, f * np.arange(n + 1)),
        "h2_db": float(10 * np.log10(pw[2] / pw[1] + 1e-30)),
        **_levels(pw, f * np.arange(n + 1)),
    }


def _levels(pw: np.ndarray, fn: np.ndarray) -> dict:
    """Absolute levels (dB re 1 Pa^2): the 1-1.4 kHz band, and the total weighted by f^2 (a crude
    radiation: low-frequency monopoles), for pp - ff differences on one note."""
    return {
        "band_abs_db": float(10 * np.log10(pw[(fn >= 1000) & (fn <= 1400)].sum() + 1e-30)),
        "wtot_db": float(10 * np.log10((pw * fn**2)[fn > 0].sum() / 1e4 + 1e-30)),
    }


def threshold_qs(law: Law, y1: float, d1: complex = 1.0) -> float:
    """The mean difference where the reed's negative conductance at a mode (its response there d1)
    reaches Re Y there: -Re[G_b + G_s d1] = y1, on the falling branch."""
    grid = np.linspace(law.p_close * 1e-3, law.p_close * (1 - 1e-6), 20000)
    s = law.s_static(grid)
    h = grid * 1e-6
    g_b = (law.flow(s, grid + h) - law.flow(s, grid - h)) / (2 * h)
    ss = law.s_static(grid + h) - law.s_static(grid - h)
    g_s = (law.flow(s + 0.5 * ss, grid) - law.flow(s - 0.5 * ss, grid)) / (2 * h)
    neg = -(g_b + (g_s * d1).real)
    k = int(np.argmax(neg > y1))
    if k == 0:
        return float("nan")
    t = (y1 - neg[k - 1]) / (neg[k] - neg[k - 1])
    return float(grid[k - 1] + t * (grid[k] - grid[k - 1]))


def branch(tb: Tube, law: Law, d=None, a_max_rel: float = 1.5, n_pts: int = 140) -> list[dict]:
    """Follow the branch from the fundamental's Hopf point in the amplitude a (re pm there)."""
    y1 = float(tb.y_at(tb.f1).real)
    d0 = threshold_qs(law, y1, 1.0 if d is None else complex(d(tb.f1)))
    n = int(min(60, F_HB_MAX_HZ // (1.3 * tb.f1)))
    m = 1 << int(math.ceil(math.log2(16 * n)))
    x = np.zeros(2 * n)
    x[0], x[1] = d0, tb.f1
    rows: list[dict] = []
    a_prev = None
    for a in np.geomspace(1e-4 * d0, a_max_rel * d0, n_pts):
        steps = [a]
        for _ in range(6):
            x_try, good = x.copy(), True
            for aa in steps:
                sol = optimize.root(residual, x_try, args=(aa, n, m, tb, law, d, abs(y1) * aa),
                                    method="hybr", options={"xtol": 1e-10})  # fmt: skip
                if np.max(np.abs(sol.fun)) > 1e-4:
                    good = False
                    break
                x_try = sol.x
            if good:
                x = x_try
                break
            if a_prev is None:
                break
            steps = list(np.geomspace(a_prev, a, 2 * len(steps) + 2)[1:])
        else:
            good = False
        if not good:
            rows.append({"a_pa": float(a), "failed": True})
            break
        rows.append(describe(x, a, n, m, tb, law, d))
        a_prev = a
    return rows


def summary(rows: list[dict]) -> dict:
    good = [r for r in rows if not r.get("failed")]
    pm = np.array([r["pm_pa"] for r in good])
    a = np.array([r["a_pa"] for r in good])
    shut = np.array([r["shut"] for r in good])
    pm0 = pm[0]
    k5 = min(max(int(np.searchsorted(a, 0.05 * pm0)), 1), len(pm) - 1)
    kind = "direct" if pm[k5] > pm0 + 0.5 else ("inverse" if pm[k5] < pm0 - 0.5 else "flat")
    beat = int(np.argmax(shut > 0.005)) if (shut > 0.005).any() else len(good)
    return {
        "kind": kind,
        "pm_hopf_kpa": round(pm0 / 1e3, 4),
        "pm_min_kpa": round(float(pm.min()) / 1e3, 4),
        "beats_at_kpa": round(float(pm[beat]) / 1e3, 4) if beat < len(good) else None,
        "beats_a_re_pm": round(float(a[beat] / pm0), 3) if beat < len(good) else None,
        "nonbeating_span_pa": round(float(pm[:beat].max() - pm0), 1) if beat > 0 else 0.0,
        "band_db_at": {
            f"{r:.2f}": round(float(np.interp(r * pm0, a, [g["band_db"] for g in good])), 1)
            for r in (0.1, 0.3, 0.5)
            if r * pm0 < a[-1]
        },  # fmt: skip
        "failed_at_a": next((r["a_pa"] for r in rows if r.get("failed")), None),
    }


def mode_thresholds(
    tb: Tube, law: Law, d=None, n_modes: int = 5
) -> list[tuple[float, float, float]]:
    """Each resonance's (phase zero near a |Z| peak) own threshold: (f, |Z| MOhm-ish, pm kPa)."""
    y = 1 / tb.z
    f = tb.freqs
    out = []
    band = (f > 0.6 * tb.f1) & (f < 8 * tb.f1)
    for fp, _ in bi.peaks(tb.z[band], f[band], floor=0.05)[:n_modes]:
        i = int(np.searchsorted(f, fp))
        j0, j1 = max(i - 60, 1), min(i + 60, f.size - 1)
        im = y[j0:j1].imag
        s = np.flatnonzero(np.sign(im[1:]) != np.sign(im[:-1]))
        if s.size == 0:
            continue
        k = j0 + s[np.argmin(np.abs(f[j0 + s] - fp))]
        dk = 1.0 if d is None else complex(d(f[k]))
        out.append(
            (float(f[k]), float(abs(tb.z[k]) / 1e6), threshold_qs(law, float(y[k].real), dk) / 1e3)
        )
    return out


# ---- the twin: the same model in time ----


def reflection(tb: Tube, length_s: float = 1.0) -> np.ndarray:
    rf = (tb.z - tb.z0) / (tb.z + tb.z0)
    r = np.fft.irfft(rf, N_FFT)
    return r[: int(length_s * FS_TWIN) + 1]


def _discrete(spec: str):
    """The response as y[n] = b0 x[n] + c[n] (c from the past): a step function and its b0."""
    if spec == "qs":
        return 1.0, None
    if spec.startswith("s"):
        rho = float(spec[1:].split("m")[0])
        b0, (_, b, a) = _discrete(spec[spec.index("m") :])
        return rho + (1 - rho) * b0, ("shelf", (1 - rho) * b, a, rho)
    if spec.startswith("m"):
        fr, q = (float(v) for v in spec[1:].split("q"))
        w = 2 * math.pi * fr
        k = w / math.tan(w / (2 * FS_TWIN))  # Tustin, prewarped at fr
        a0 = k * k + k * w / q + w * w
        b = np.array([w * w, 2 * w * w, w * w]) / a0
        a = np.array([1.0, (2 * w * w - 2 * k * k) / a0, (k * k - k * w / q + w * w) / a0])
        return float(b[0]), ("iir", b, a)
    if spec.startswith("d"):
        nd = max(int(round(float(spec[1:]) * 1e-6 * FS_TWIN)), 1)
        return 0.0, ("delay", nd)
    raise ValueError(spec)


def twin(tb: Tube, law: Law, spec: str, pm_pa: float, dur_s: float = 3.0, turb: float = 2e-3,
         seed: int = 0, r: np.ndarray | None = None) -> dict:  # fmt: skip
    """The breath held at pm from rest, with turbulence (``turb`` x pm rms, low-passed at 2 kHz);
    the last 0.5 s read."""
    if r is None:
        r = reflection(tb)
    n_r = r.size - 1
    r0, r_rev = float(r[0]), r[:0:-1].copy()  # r_L .. r_1
    n = int(dur_s * FS_TWIN)
    g = rng(seed, f"hb-twin-{tb.note}")
    pm_t = pm_pa * (1 + turb * smooth_noise(g, n, 2000.0, FS_TWIN))
    b0, kind = _discrete(spec)
    hist = np.zeros(2 * n_r)
    p_out, s_out = np.zeros(n), np.zeros(n)
    xs = np.zeros(3)  # S_static, newest first (iir)
    ys = np.zeros(3)  # S, newest first
    dl = np.zeros(1 + (kind[1] if kind and kind[0] == "delay" else 0))
    p = 0.0
    zc = tb.z0 * (1 + r0)
    for i in range(n):
        j = i % n_r
        h = float(np.dot(r_rev, hist[j : j + n_r]))
        pmi = pm_t[i]
        if kind is None:
            c_s = 0.0
        elif kind[0] in ("iir", "shelf"):  # ys: the low-pass part's output (all of S for iir)
            b, a = kind[1], kind[2]
            c_s = b[1] * xs[0] + b[2] * xs[1] - a[1] * ys[0] - a[2] * ys[1]
        else:
            c_s = dl[-1]

        def resid(pp, pmi=pmi, c_s=c_s, h=h):
            dp = pmi - pp
            s = b0 * float(law.s_static(dp)) + c_s
            return pp * (1 - r0) - zc * float(law.flow(s, dp)) - 2 * h, s

        for _ in range(30):
            f0, _ = resid(p)
            f1v, _ = resid(p + 1e-2)
            dfdp = (f1v - f0) / 1e-2
            step = f0 / dfdp if dfdp != 0 else 0.0
            p -= step
            if abs(step) < 1e-7 * max(pm_pa, 1.0):
                break
        _, s = resid(p)
        dp = pmi - p
        ss = float(law.s_static(dp))
        if kind is not None and kind[0] in ("iir", "shelf"):
            xs = np.array([ss, xs[0], xs[1]])
            yl = s - kind[3] * ss if kind[0] == "shelf" else s
            ys = np.array([yl, ys[0], ys[1]])
        elif kind is not None:
            dl = np.concatenate([[ss], dl[:-1]])
        u = float(law.flow(s, dp))
        x_plus = 0.5 * (p + tb.z0 * u)
        hist[j] = hist[j + n_r] = x_plus
        p_out[i], s_out[i] = p, s
    tail = slice(n - int(0.5 * FS_TWIN), n)
    pt = p_out[tail] - p_out[tail].mean()
    spec_ = np.abs(np.fft.rfft(pt * np.hanning(pt.size))) ** 2
    fr = np.fft.rfftfreq(pt.size, 1 / FS_TWIN)
    k = int(np.argmax(spec_[1:])) + 1
    return {
        "pm_pa": pm_pa,
        "prms_re_pm": float(np.sqrt(np.mean(pt**2)) / pm_pa),
        "f_hz": float(fr[k]),
        "cents_re_f1": float(1200 * math.log2(fr[k] / tb.f1)) if fr[k] > 0 else None,
        "shut": float(np.mean(s_out[tail] <= 1e-3 * law.s0)),
        "s_min": float(s_out[tail].min() / law.s0),
        "band_db": _band_db(spec_, fr),
        # the Hann-windowed periodogram scaled so a band's sum is its amplitude^2 (as hb's |P_n|^2)
        **_levels(spec_ / (0.375 * pt.size**2 / 4), fr),
        "rms_env_db": [
            round(
                float(
                    20
                    * np.log10(
                        np.sqrt(
                            np.mean((p_out[i0 : i0 + 2400] - p_out[i0 : i0 + 2400].mean()) ** 2)
                        )
                        / pm_pa
                        + 1e-12
                    )
                ),
                1,
            )
            for i0 in range(0, n, int(0.25 * FS_TWIN))
        ],  # fmt: skip
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["hb", "twin", "modes"])
    ap.add_argument("--notes", nargs="+", default=["C2", "E2", "A#2", "D3"])
    ap.add_argument("--laws", nargs="+", default=["grothe"])
    ap.add_argument("--reeds", nargs="+", default=["qs"])
    ap.add_argument("--wall", default="engine", choices=list(b3.WALLS))
    ap.add_argument("--lip", default="pp")
    ap.add_argument("--pm-kpa", type=float, nargs="+", default=[2.0])
    ap.add_argument("--dur-s", type=float, default=3.0)
    ap.add_argument("--tag", default="base")
    ap.add_argument("--rows", action="store_true", help="hb: print the branch's points")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for note in a.notes:
        tb = tube(note, a.lip, a.wall)
        r = reflection(tb) if a.cmd == "twin" else None
        for law_name in a.laws:
            law = law_of(law_name, tb.reed)
            for spec in a.reeds:
                d = None if spec == "qs" else response(spec)
                key = f"{note}/{law_name}/{spec}"
                if a.cmd == "modes":
                    out = mode_thresholds(tb, law, d)
                    res[key] = out
                    cells = [f"{f:6.1f} Hz {zm:5.0f} M {th:.3f} kPa" for f, zm, th in out]
                    print(f"{key:22s} f1 {tb.f1:6.1f} | " + " ; ".join(cells), flush=True)
                elif a.cmd == "hb":
                    rows = branch(tb, law, d)
                    s = summary(rows)
                    res[key] = {"summary": s, "rows": rows}
                    print(f"{key:22s} f1 {tb.f1:6.1f} | " + json.dumps(s), flush=True)
                    if a.rows:
                        for row in rows[::7]:
                            print("    " + json.dumps({k: round(v, 4) if isinstance(v, float) else v
                                                       for k, v in row.items()}))  # fmt: skip
                else:
                    for pm in a.pm_kpa:
                        out = twin(tb, law, spec, pm * 1e3, a.dur_s, r=r)
                        res[f"{key}/{pm}"] = out
                        shown = {k: round(v, 3) if isinstance(v, float) else v
                                 for k, v in out.items()}  # fmt: skip
                        print(f"{key:22s} pm {pm:5.2f} | " + json.dumps(shown), flush=True)
    (OUT / f"{a.cmd}_{a.tag}.json").write_text(
        json.dumps(res, indent=1), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
