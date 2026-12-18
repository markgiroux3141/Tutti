"""Where the stroke's top above 1.5 kHz is lost (docs/percussion/TIMPANI_HANDOFF.md, "The attack's
top"), and the contact's candidates against Rhaouti 1999's measured stroke.

    python scripts/percussion/timpani_top.py where [--tunings A2 ...]
    python scripts/percussion/timpani_top.py felt     # the contacts against Rhaouti's Fig. 11
    python scripts/percussion/timpani_top.py screen [--mallets ...]   # each on the replica

``where``: the stroke is linear in the force outside the tension's few cents, so the sound at the
listener is P(f) = H(f) F(f), H the modes' sum (z_n' = j w_n z_n + j d_n F, p = 2 Re sum l_n z_n):

    H(w) = sum_n  l_n d_n / (w - w_n)  -  conj(l_n d_n) / (w + conj(w_n))

Each band's energy at the listener, sum |H F|^2 df, re the band under 700 Hz, then the same with
one of the three suspects taken away:

- the pulse: F(f) replaced by its impulse F(0) (a delta of the same momentum);
- the window: the high modes driven at the strike point (phi_k(r0)) instead of through
  Rhaouti's 3.6 cm window;
- the high modes' loss: eta x 0.1 on the high modes (their energy goes as 1 / decay rate).

VCSL's nearest drum on the same measure (the recording's whole length; a room adds its own) is
printed beside it, its three layers.

Writes reports/percussion/timpani/top/where.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.special import jn_zeros, jv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "percussion"))

import timpani_first as tf  # noqa: E402

from tutti.percussion import analysis as an  # noqa: E402
from tutti.percussion import stroke as st  # noqa: E402

OUT = ROOT / "reports" / "percussion" / "timpani" / "top"
BANDS = ((0, 700), (700, 1500), (1500, 3000), (3000, 6000), (6000, 12000))


def point_ratio(md: st.Modes, r0: float) -> np.ndarray:
    """phi_k(r0) / <g, phi_k cos m phi> per high mode (1 on the coupled ones)."""
    out = np.ones(len(md.omega))
    a = md.head.radius_m
    sig = md.head.sigma
    for i, lab in enumerate(md.label):
        if md.coupled[i]:
            continue
        m, n = (int(s) for s in lab[1:].split("_"))
        al = jn_zeros(m, n)[n - 1] / a
        norm = 1.0 / np.sqrt(sig * a**2 / 2 * jv(m + 1, al * a) ** 2)
        out[i] = jv(m, al * r0) * norm / md.win[i]
    return out


def transfer(md: st.Modes, f: np.ndarray, drive: np.ndarray, omega: np.ndarray) -> np.ndarray:
    w = 2 * np.pi * f
    ld = md.listen * drive
    H = np.zeros(len(f), complex)
    for c0 in range(0, len(omega), 512):
        sl = slice(c0, c0 + 512)
        H += (ld[sl][None, :] / (w[:, None] - omega[sl][None, :])).sum(1)
        H -= (np.conj(ld[sl])[None, :] / (w[:, None] + np.conj(omega[sl])[None, :])).sum(1)
    return H


def bands_db(f: np.ndarray, S: np.ndarray) -> list[float]:
    e = [float(S[(f >= lo) & (f < hi)].sum()) for lo, hi in BANDS]
    return [10 * np.log10(x / e[0] + 1e-300) for x in e]


def vcsl_bands(name: str, layer: int) -> list[float]:
    x, fs = sf.read(tf.VCSL / f"{name}_hit_v{layer}_rr1_main.wav")
    if x.ndim > 1:
        x = x.mean(axis=1)
    X = np.abs(np.fft.rfft(x)) ** 2
    return bands_db(np.fft.rfftfreq(len(x), 1 / fs), X)


def where(tunings):
    lv = json.loads((tf.OUT / "levels.json").read_text(encoding="utf-8"))
    vel = lv["velocities_m_s"]
    f = np.arange(2.0, 12000.0, 0.5)
    res = {}
    for tu in tunings:
        cfg, md = tf.setup(tu)
        ex = tf.stand_rates(md, tu)
        om = md.omega + 1j * ex
        r0 = md.info["r0_m"]
        pr = point_ratio(md, r0)
        hi = ~md.coupled
        om_lo = om.copy()
        om_lo[hi] = om[hi].real + 1j * 0.1 * om[hi].imag
        H = transfer(md, f, md.drive, om)
        H_pt = transfer(md, f, md.drive * pr, om)
        H_lo = transfer(md, f, md.drive, om_lo)
        row = {"window_rms_db_by_band": []}
        # the window's own reach, mode by mode: |g / phi(r0)| averaged over the band's high modes
        fm = om.real / (2 * np.pi)
        for lo, h in BANDS:
            sel = hi & (fm >= lo) & (fm < h)
            row["window_rms_db_by_band"].append(
                float(10 * np.log10(np.mean(1 / np.abs(pr[sel]) ** 2))) if sel.any() else None
            )
        for dyn, v in vel.items():
            s = st.strike(md, v, seconds=0.05, extra_rate=ex)
            dt = 1.0 / (s.fs * 8)
            F = np.fft.rfft(s.force, 1 << 20) * dt
            fF = np.fft.rfftfreq(1 << 20, dt)
            Ff = np.interp(f, fF, np.abs(F))
            F0 = abs(F[0])
            row[dyn] = {
                "contact_ms": 1e3 * s.contact_s,
                "pulse_db": [
                    float(20 * np.log10(np.interp(x, fF, np.abs(F)) / F0))
                    for x in (500, 1000, 1500, 2000, 3000, 5000)
                ],
                "model": bands_db(f, np.abs(H * Ff) ** 2),
                "impulse": bands_db(f, np.abs(H * F0) ** 2),
                "point": bands_db(f, np.abs(H_pt * Ff) ** 2),
                "low_loss": bands_db(f, np.abs(H_lo * Ff) ** 2),
                "all_three": bands_db(f, np.abs(transfer(md, f, md.drive * pr, om_lo) * F0) ** 2),
            }
        row["vcsl"] = {
            dyn: vcsl_bands(tf.REFS[tu], layer) for dyn, layer in (("pp", 2), ("mf", 3), ("ff", 5))
        }
        res[tu] = row
        print(f"\n{tu}  (bands {BANDS}, dB re 0-700 Hz)")
        print("  the window's reach on the high modes, dB:", _fmt(row["window_rms_db_by_band"]))
        for dyn in vel:
            r = row[dyn]
            print(
                f"  {dyn}: contact {r['contact_ms']:.1f} ms, pulse at 0.5/1/1.5/2/3/5 kHz "
                + _fmt(r["pulse_db"])
            )
            for k in ("model", "impulse", "point", "low_loss", "all_three"):
                print(f"     {k:10s} {_fmt(r[k])}")
        for dyn, b in row["vcsl"].items():
            print(f"  VCSL {tf.REFS[tu]} {dyn}: {_fmt(b)}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "where.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


# Rhaouti 1999 Fig. 11, the measured mallet acceleration (solid line), read off the figure for this
# work: its pixels at 400 dpi, axes by their tick marks (0-12 ms, 0-800 m/s^2), every 0.1 ms; from
# 0.4 to 1.7 ms the measured and simulated lines overlap (the line's upper edge taken), two points
# on the grid's marks dropped. The fall from 6 to 7 ms is straight (~230 m/s^2 per ms) into zero.
FIG11_T_MS = np.round(np.arange(0.2, 7.15, 0.1), 2)
# fmt: off
FIG11_A = np.array([
    8.9, 17.7, 34.1, 50.8, 70.9, 92.4, 116.6, 141.8, 170.3, 193.6, 223.9, 257.0, 283.1, 322.3,
    334.5, 361.5, 391.8, 425.4, 442.2, 473.0, 485.6, 508.0, 528.5, 545.3, 564.0, 581.7, 595.7,
    610.6, 624.1, 635.3, 643.3, 650.3, 652.6, 654.9, 654.5, 651.2, 646.1, 641.4, np.nan, 622.3,
    612.9, 598.5, 584.5, 568.6, 553.2, 534.1, 518.3, 501.5, 479.1, 456.7, 433.4, 411.9, 390.9,
    366.2, 343.8, 317.2, 284.1, 268.2, 245.8, 217.8, 192.7, 171.2, 145.1, 121.3, 98.9, 78.4, 49.4,
    34.5, 17.3, 5.1,
])
# fmt: on
HEAD_RADIUS_M = 0.023  # Rhaouti 1999 IV: the FC7's head is 46 mm across


def rhaouti_drum() -> st.Modes:
    """Rhaouti's 25" Premier at D3 struck 10 cm from the rim, as timpani_mallet.py builds it."""
    from tutti.percussion import membrane as mb
    from tutti.percussion import timpani as tp

    cfg = tp.config()
    head = mb.Head(0.31, 3193.0, 0.262 / 0.19e-3, 0.19e-3, 3.7e9, 0.38, "pinned")
    ket = tp.Kettle(radius_m=0.31, height_m=0.5, n=2.0, vent_radius_m=0.013)
    num = tp.Numerics(h_min_m=0.005, h_max_m=0.04)
    mesh, nh = tp.mesh_cached(0.31, ket, num)
    head, _ = tp.tune(mesh, nh, head, 147.0, 1.21, 344.0, eta_s=0.6e-6)
    return st.build_cached(
        cfg,
        head,
        ket,
        num,
        eta_s=0.6e-6,
        r0_m=0.21,
        listener=st.Listener(rho_m=3.0),
        rho=1.21,
        c=344.0,
    )


def fig11_miss(s: st.Stroke) -> dict:
    """The stroke's mallet acceleration against Fig. 11's: rms over the measured points (m/s^2),
    the peak, its time, the contact, and the slope of the last 1 ms (m/s^2 per ms)."""
    t = s.t_force * 1e3
    a = s.mallet_acc
    on = np.nonzero(a > 0)[0]
    t0 = t[on[0]] if len(on) else 0.0
    am = np.interp(FIG11_T_MS, t - t0, a, right=0.0)
    ok = ~np.isnan(FIG11_A)
    t_end = (on[-1] - on[0] + 1) * (t[1] - t[0]) if len(on) else 0.0
    tail = (t - t0 > t_end - 1.0) & (t - t0 <= t_end)
    slope = float(np.polyfit(t[tail], a[tail], 1)[0]) if tail.sum() > 3 else 0.0
    return {
        "rms_m_s2": float(np.sqrt(np.mean((am[ok] - FIG11_A[ok]) ** 2))),
        "peak_m_s2": float(a.max()),
        "t_peak_ms": float(t[np.argmax(a)] - t0),
        "contact_ms": float(t_end),
        "end_slope_per_ms": slope,
        "dv_m_s": float(np.sum(a) * (t[1] - t[0]) * 1e-3),
    }


_MD = None


def _felt_init():
    global _MD
    _MD = rhaouti_drum()


U_REF_M = 0.002  # the felt's stiffness is given as its relaxed force at 2 mm of compression


def _felt_mallet(alpha: float, eps: float, log_tau: float, log_fr: float) -> st.Mallet:
    eps = float(np.clip(eps, 0.0, 0.95))
    kr = np.exp(log_fr) / U_REF_M**alpha
    return st.Mallet(K=float(kr / (1 - eps)), alpha=alpha, eps=eps, tau_s=float(np.exp(log_tau)))


def _felt_rms(g) -> float:
    alpha, eps, tau, fr = g
    mal = _felt_mallet(alpha, eps, np.log(tau), np.log(fr))
    return fig11_miss(st.strike(_MD, 1.4, mal=mal, seconds=0.03, oversample=8))["rms_m_s2"]


def _felt_refine(start) -> list[float]:
    from scipy.optimize import minimize

    alpha, eps0, tau0, fr0 = start

    def miss(x):
        mal = _felt_mallet(alpha, *x)
        return fig11_miss(st.strike(_MD, 1.4, mal=mal, seconds=0.03, oversample=8))["rms_m_s2"]

    x0 = np.array([max(eps0, 0.1), np.log(tau0), np.log(fr0)])
    fit = minimize(
        miss, x0, method="Nelder-Mead", options={"xatol": 0.005, "fatol": 0.1, "maxfev": 150}
    )
    return [float(v) for v in fit.x]


def felt_patch():
    """The best felt (alpha 3.5) refitted to Fig. 11 with the growing patch on (the contact the
    strokes play); felt.json's patch cases replaced (the patch's first form chattered)."""
    from scipy.optimize import minimize

    fj = OUT / "felt.json"
    res = json.loads(fj.read_text(encoding="utf-8"))
    md = rhaouti_drum()
    m0 = res["cases"]["stulov alpha 3.5"]["mallet"]
    kr0 = m0["K"] * (1 - m0["eps"])
    x0 = np.array([m0["eps"], np.log(m0["tau_s"]), np.log(kr0 * U_REF_M ** m0["alpha"])])

    def mallet(x):
        return st.Mallet(
            **{
                **{k: getattr(_felt_mallet(3.5, *x), k) for k in st.Mallet.__dataclass_fields__},
                "head_radius_m": HEAD_RADIUS_M,
            }
        )

    def run(mal):
        return fig11_miss(st.strike(md, 1.4, mal=mal, seconds=0.03, oversample=8))

    for name, mal in (
        ("rhaouti + patch", st.Mallet(head_radius_m=HEAD_RADIUS_M)),
        ("best + patch (unfitted)", mallet(x0)),
    ):
        res["cases"][name] = {
            "mallet": {k: getattr(mal, k) for k in mal.__dataclass_fields__},
            **run(mal),
        }
    fit = minimize(
        lambda x: run(mallet(x))["rms_m_s2"],
        x0,
        method="Nelder-Mead",
        options={"xatol": 0.005, "fatol": 0.1, "maxfev": 150},
    )
    mal = mallet(fit.x)
    r = run(mal)
    res["cases"]["stulov alpha 3.5 + patch"] = {
        "mallet": {k: getattr(mal, k) for k in mal.__dataclass_fields__},
        **r,
        "F_2mm_relaxed_n": float(np.exp(fit.x[2])),
        "evals": int(fit.nfev),
    }
    for name in ("rhaouti + patch", "best + patch (unfitted)", "stulov alpha 3.5 + patch"):
        c = res["cases"][name]
        print(
            f"  {name:28s} rms {c['rms_m_s2']:6.1f}  peak {c['peak_m_s2']:6.1f} at "
            f"{c['t_peak_ms']:.2f} ms  contact {c['contact_ms']:.2f} ms  end slope "
            f"{c['end_slope_per_ms']:7.1f}/ms  dv {c['dv_m_s']:.2f} m/s  {c['mallet']}"
        )
    fj.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def felt():
    """Each contact on Rhaouti's drum at his 1.4 m/s against his measured Fig. 11; the felt's
    hysteresis fitted to it inside Stulov's range."""
    md = rhaouti_drum()
    ok = ~np.isnan(FIG11_A)
    meas = {
        "peak_m_s2": float(np.nanmax(FIG11_A)),
        "contact_ms": 7.1,
        "end_slope_per_ms": float(np.polyfit(FIG11_T_MS[-11:], FIG11_A[-11:], 1)[0]),
        "dv_m_s": float(np.nansum(FIG11_A) * 1e-4 + 0.5 * 0.2e-3 * FIG11_A[0]),
    }
    print("Fig. 11 measured:", {k: round(v, 3) for k, v in meas.items()})
    res = {"measured": meas, "points": int(ok.sum()), "cases": {}}

    def run(mal, v0=1.4):
        return fig11_miss(st.strike(md, v0, mal=mal, seconds=0.03, oversample=8))

    def show(name, mal, r, extra=None):
        res["cases"][name] = {
            "mallet": {k: getattr(mal, k) for k in mal.__dataclass_fields__},
            **r,
            **(extra or {}),
        }
        print(
            f"  {name:28s} rms {r['rms_m_s2']:6.1f}  peak {r['peak_m_s2']:6.1f} at "
            f"{r['t_peak_ms']:.2f} ms  contact {r['contact_ms']:.2f} ms  end slope "
            f"{r['end_slope_per_ms']:7.1f}/ms  dv {r['dv_m_s']:.2f} m/s {extra or ''}"
        )

    base = st.Mallet()
    show("rhaouti", base, run(base))
    pat = st.Mallet(head_radius_m=HEAD_RADIUS_M)
    show("rhaouti + patch", pat, run(pat))
    # Stulov's hysteresis, with alpha free inside piano felts' measured 2.3-3.5 (Stulov 1995;
    # Rhaouti names errors in K and alpha among the causes of his model's miss): a grid over alpha,
    # eps, tau and the relaxed felt's force at 2 mm, then Nelder-Mead from each alpha's best
    from concurrent.futures import ProcessPoolExecutor

    alphas = (2.54, 3.0, 3.5)
    grid = [(a, 0.0, 1e-5, fr) for a in alphas for fr in np.geomspace(12, 80, 9)]
    grid += [
        (a, eps, tau, fr)
        for a in alphas
        for eps in (0.3, 0.6, 0.9)
        for tau in np.geomspace(1e-5, 3e-3, 7)
        for fr in np.geomspace(12, 80, 9)
    ]
    with ProcessPoolExecutor(12, initializer=_felt_init) as ex:
        rms = list(ex.map(_felt_rms, grid, chunksize=4))
        res["grid"] = [[*(float(x) for x in g), r] for g, r in zip(grid, rms, strict=True)]
        starts = [
            min((r, g) for g, r in zip(grid, rms, strict=True) if g[0] == a)[1] for a in alphas
        ]
        fits = list(ex.map(_felt_refine, starts))
    for start, x in zip(starts, fits, strict=True):
        mal = _felt_mallet(start[0], *x)
        show(
            f"stulov alpha {start[0]:g}",
            mal,
            run(mal),
            {"F_2mm_relaxed_n": float(np.exp(x[2])), "grid_best": [float(v) for v in start]},
        )
    best = min(
        (res["cases"][f"stulov alpha {a:g}"]["rms_m_s2"], a, x)
        for a, x in zip(alphas, fits, strict=True)
    )
    mal = _felt_mallet(best[1], *best[2])
    patched = st.Mallet(
        **{**{k: getattr(mal, k) for k in mal.__dataclass_fields__}, "head_radius_m": HEAD_RADIUS_M}
    )
    show("best + patch (unfitted)", patched, run(patched))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "felt.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


TUB = (
    ROOT
    / "real instrument samples"
    / "TU Berlin directivity database timpani"
    / "1a_DirectivitiesSingleTones_SOFA"
)


def tub_bands() -> dict:
    """TU Berlin's anechoic D2 strokes (Weinzierl et al. 2017; the Hinger pedal drum, soft felt,
    six dynamics, 32 microphones on a 2.1 m sphere): their single-tone files carry calibrated
    pressures (Pa) on a 58.6 Hz grid to ~16 kHz, from the recording's steady part; each band's
    energy over the grid lines, mean over the microphones, re 0-700 Hz. A coarse measure (a grid,
    not the drum's partials, under 700 Hz), a fair one above 1.5 kHz where the modes are dense."""
    import h5py

    out = {}
    for f in sorted((TUB / "Pedal_timpani").glob("Pedal_timpani_d2_v1_*.sofa")):
        with h5py.File(f, "r") as h:
            N = h["N"][:]
            e = (h["Data.Real"][0] ** 2).mean(0)
        lp = 10 * np.log10(e.sum() / 4e-10)
        out[f.stem[-14:-12]] = {"lp_db": float(lp), "bands": bands_db(N, e)}
    return out


def candidates() -> dict:
    """Rhaouti's mallet, and each fitted case of felt.json."""
    out = {"rhaouti": st.Mallet()}
    fj = OUT / "felt.json"
    if fj.exists():
        for name, c in json.loads(fj.read_text(encoding="utf-8"))["cases"].items():
            if name != "rhaouti":
                out[name] = st.Mallet(**c["mallet"])
    return out


def screen(tunings, names):
    lv = json.loads((tf.OUT / "levels.json").read_text(encoding="utf-8"))
    vel = lv["velocities_m_s"]
    cands = candidates()
    names = names or list(cands)
    res = {"tub_d2_soft_felt": tub_bands(), "velocities_m_s": vel, "tunings": {}}
    print("TU Berlin D2 soft felt (Lp at 2.1 m, bands dB re 0-700 Hz):")
    for k, r in res["tub_d2_soft_felt"].items():
        print(f"   {k}: Lp {r['lp_db']:5.1f}  {_fmt(r['bands'])}")
    for tu in tunings:
        cfg, md = tf.setup(tu)
        ex = tf.stand_rates(md, tu)
        row = {"vcsl": {}, "ours": {}}
        print(f"\n{tu}  (bands {BANDS}; attack: first 60 ms > 2 kHz re < 700 Hz)")
        for dyn, layer in (("pp", 2), ("mf", 3), ("ff", 5)):
            x, fs = sf.read(tf.VCSL / f"{tf.REFS[tu]}_hit_v{layer}_rr1_main.wav")
            x = x.mean(axis=1) if x.ndim > 1 else x
            X = np.abs(np.fft.rfft(x)) ** 2
            row["vcsl"][dyn] = {
                "bands": bands_db(np.fft.rfftfreq(len(x), 1 / fs), X),
                "attack": an.attack_top(x, fs),
            }
            r = row["vcsl"][dyn]
            print(
                f"  VCSL {dyn}            {_fmt(r['bands'])}   attack "
                f"{r['attack']['above_2k_db']:6.1f}"
            )
        for name in names:
            mal = cands[name]
            row["ours"][name] = {}
            for dyn, v in vel.items():
                s = st.strike(md, v, mal=mal, seconds=3.0, extra_rate=ex)
                X = np.abs(np.fft.rfft(s.p)) ** 2
                r = row["ours"][name][dyn] = {
                    "contact_ms": 1e3 * s.contact_s,
                    "peak_force_n": s.peak_force_n,
                    "bands": bands_db(np.fft.rfftfreq(len(s.p), 1 / s.fs), X),
                    "attack": an.attack_top(s.p, s.fs),
                    "lw_1s_db": s.power_db["lw_1s_db"],
                }
                print(
                    f"  {name[:16]:16s} {dyn} {_fmt(r['bands'])}   attack "
                    f"{r['attack']['above_2k_db']:6.1f}   contact {r['contact_ms']:.1f} ms, "
                    f"L_W {r['lw_1s_db']:.1f}"
                )
        res["tunings"][tu] = row
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "screen.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def _fmt(xs):
    return " ".join("   -   " if x is None else f"{x:7.1f}" for x in xs)


NEW = "best + patch (unfitted)"  # Stulov's felt fitted to Fig. 11 (eps 0.79), with the patch on
LISTEN = OUT / "listen"


def render():
    """The second listening set: each stroke with the new contact (the dynamics' velocities found
    again by Weinzierl's sound power, as the first set's), the heard stroke (``_before``: the
    first set's contact and velocities, sample for sample the first set's take) and VCSL's, all at
    one loudness (timpani_first._write_set)."""
    mal = candidates()[NEW]
    lv0 = json.loads((tf.OUT / "levels.json").read_text(encoding="utf-8"))
    vel0 = lv0["velocities_m_s"]
    res = {"mallet": {k: getattr(mal, k) for k in mal.__dataclass_fields__}, "ladder": {}}
    mds = {}
    for tu in tf.TUNINGS:
        cfg, md = tf.setup(tu)
        ex = tf.stand_rates(md, tu)
        mds[tu] = (cfg, md, ex)
        rows = []
        for v in tf.LADDER:
            s = st.strike(md, v, mal=mal, seconds=1.2, extra_rate=ex)
            rows.append(
                {
                    "v_m_s": v,
                    "contact_ms": 1e3 * s.contact_s,
                    "peak_force_n": s.peak_force_n,
                    "lw_1s_db": s.power_db["lw_1s_db"],
                }
            )
            print(
                f"{tu} v {v:5.2f}: contact {rows[-1]['contact_ms']:5.2f} ms, L_W "
                f"{rows[-1]['lw_1s_db']:6.1f} dB, F {s.peak_force_n:6.1f} N"
            )
        res["ladder"][tu] = rows

    def v_at(tu, target):
        lw = np.array([r["lw_1s_db"] for r in res["ladder"][tu]])
        vs = np.log(np.array([r["v_m_s"] for r in res["ladder"][tu]]))
        return float(np.exp(np.interp(target, lw, vs)))

    vel = {
        "pp": max(v_at(tu, tf.LW_PP) for tu in tf.TUNINGS),
        "mf": tf.V_MF,
        "ff": min(v_at(tu, tf.LW_FF) for tu in tf.TUNINGS),
    }
    res["velocities_m_s"] = vel
    print("velocities:", vel)
    LISTEN.mkdir(parents=True, exist_ok=True)
    files, takes = {}, {}
    vj = json.loads((ROOT / "reports/percussion/timpani/vcsl/vcsl.json").read_text("utf-8"))
    for tu in tf.TUNINGS:
        cfg, md, ex = mds[tu]
        for dyn in ("pp", "mf", "ff"):
            for tag, m, v in (("felt", mal, vel[dyn]), ("before", st.Mallet(), vel0[dyn])):
                s = st.strike(md, v, mal=m, seconds=6.0, extra_rate=ex)
                name = f"{tu}_{dyn}_{tag}"
                files[LISTEN / f"{name}.wav"] = y = tf._prepare(s.p, s.fs)
                X = np.abs(np.fft.rfft(s.p[: 3 * s.fs])) ** 2
                d = an.describe(s.p, s.fs, cfg["notes_hz"][tu])
                d.update(
                    {
                        "v_m_s": v,
                        "contact_ms": 1e3 * s.contact_s,
                        "peak_force_n": s.peak_force_n,
                        "power": s.power_db,
                        "bands_3s": bands_db(np.fft.rfftfreq(3 * s.fs, 1 / s.fs), X),
                        "peak_dbfs_at_-20_lufs": 20 * np.log10(float(np.abs(y).max())),
                    }
                )
                takes[name] = d
                print(
                    f"{name}: contact {d['contact_ms']:.1f} ms, L_W {s.power_db}, bands "
                    f"{_fmt(d['bands_3s'])}, attack {d['attack']['above_2k_db']:.1f}"
                )
            layer = {"pp": 2, "mf": 3, "ff": 5}[dyn]
            x, fs = sf.read(tf.VCSL / f"{tf.REFS[tu]}_hit_v{layer}_rr1_main.wav")
            x = x.mean(axis=1) if x.ndim > 1 else x
            name = f"{tu}_{dyn}_vcsl_{tf.REFS[tu]}"
            files[LISTEN / f"{name}.wav"] = y = tf._prepare(x, fs)
            d = an.describe(x, fs, vj["drums"][tf.REFS[tu]])
            d["peak_dbfs_at_-20_lufs"] = 20 * np.log10(float(np.abs(y).max()))
            takes[name] = d
    res["takes"] = takes
    res["set_lufs"] = tf._write_set(files)
    print(f"the set at {res['set_lufs']:.1f} LUFS")
    (OUT / "set.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("where", "felt", "felt-patch", "screen", "render"))
    ap.add_argument("--tunings", nargs="+", default=list(tf.TUNINGS))
    ap.add_argument("--mallets", nargs="+", default=None)
    a = ap.parse_args()
    {
        "where": lambda: where(a.tunings),
        "felt": felt,
        "felt-patch": felt_patch,
        "render": render,
        "screen": lambda: screen(a.tunings, a.mallets),
    }[a.stage]()


if __name__ == "__main__":
    main()
