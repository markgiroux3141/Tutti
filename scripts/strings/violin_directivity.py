"""The violin heard from every side: the machine screen and the fit (DM1) and the listening set
(DM2) of docs/strings/VIOLIN_DIRECTIVITY_PLAN.md.

    PYTHONPATH=. uv run python scripts/strings/violin_directivity.py screen [--law fitted]
    PYTHONPATH=. uv run python scripts/strings/violin_directivity.py fit
    PYTHONPATH=. uv run python scripts/strings/violin_directivity.py save "<source note>"
    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run python scripts/strings/violin_directivity.py listen

``screen`` (closed form from the modes, no render; unit 53 and units 1-8), against real violins:
- **Weinreich's pair** (his Fig. 4, data/datasheets/weinreich_1997_fig4.csv): the ratio of the
  sound along the neck (+y) to that out of the top (+z), in dB, at his 6.2 Hz steps, read through
  the figure's own pixel columns; per band its spread (10th to 90th percentile), its median and
  its crossings of the median per octave (how fast it swings);
- **Bissinger's D** (his Fig. 7, data/datasheets/bissinger_2008_fig7.csv): the rms over the top's
  half-sphere over the back's, per 250 Hz band;
- **TU Berlin's played violin** (Shabtai et al. 2017, the third-octave and single-note spherical
  harmonics, order 4, a player holding it): its own D and neck / top ratio in the violin's frame
  (through the hold in ``directivity.hold``), and the pattern's correlation with ours per band;
- **several violins** (his Fig. 6): the spread of the average of four violins over one's;
- **the washing out** (his Fig. 5): the spread per 1 kHz band from 1 to 5 kHz (reported);
- the all-round (reverberant) spectrum against the reference direction's (reported).
``fit``: rho_inf and a factor on beta (the shared lean) on a grid, against Weinreich's spreads
(0.6-5 kHz) and Bissinger's D (0.6-4 kHz) together -> config/strings/violin/directivity.json.
``listen``: DM2's files (see ``listen``'s doc).

-> reports/strings/violin/directivity/ (screen.json, fit.json, plots, listen/)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "violin" / "directivity"
CONFIG = ROOT / "config" / "strings" / "violin" / "directivity.json"
UNITS = (53, 1, 2, 3, 4, 5, 6, 7, 8)
STEP_HZ = 6.2  # Weinreich's chirp steps
W_BANDS = ((300, 600), (600, 1000), (1000, 2000), (2000, 4000), (4000, 4950))
WASH_BANDS = ((1000, 2000), (2000, 3000), (3000, 4000), (4000, 4950))
TUB_ZIP = (
    ROOT
    / "cache"
    / "sources"
    / "bowed_strings"
    / "viola"
    / "data_tub_directivities"
    / "2_Directivities.zip"
)
NECK = np.array([0.0, 1.0, 0.0])
TOP = np.array([0.0, 0.0, 1.0])


# ---- the model --------------------------------------------------------------------------------


def model(unit: int, law=None):
    from tutti.strings.violin import body_fit
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import violin as vn

    modes = body_fit.modes(body_fit.load(vn.BODY_VIOLIN), vn.BODY, unit)
    b, _a = dv.leans(modes, unit, dv.LAW if law is None else law)
    return modes, b


def sphere(n: int = 400) -> np.ndarray:
    """A Fibonacci sphere: (n, 3) unit vectors, near-uniform."""
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    r = np.sqrt(1 - z * z)
    phi = math.pi * (1 + 5**0.5) * i
    return np.stack([r * np.cos(phi), r * np.sin(phi), z], axis=1)


# ---- Weinreich's pair ---------------------------------------------------------------------------


def weinreich_data():
    import digitize_weinreich_1997 as dw

    return dw.load()


def column_runs(f_grid: np.ndarray, db: np.ndarray, hz_cols: np.ndarray) -> np.ndarray:
    """A curve on a fine grid read through the figure's pixel columns: (columns, 2) lo / hi, each
    column's run over its frequency span (edges halfway between the columns, in log f)."""
    lf = np.log(hz_cols)
    edges = np.exp(
        np.concatenate(
            [
                [lf[0] - (lf[1] - lf[0]) / 2],
                (lf[1:] + lf[:-1]) / 2,
                [lf[-1] + (lf[-1] - lf[-2]) / 2],
            ]
        )
    )
    at_edges = np.interp(edges, f_grid, db)
    out = np.empty((hz_cols.size, 2))
    idx = np.searchsorted(f_grid, edges)
    for j in range(hz_cols.size):
        inside = db[idx[j] : idx[j + 1]]
        vals = np.concatenate([inside, at_edges[j : j + 2]])
        out[j] = vals.min(), vals.max()
    return out


def band_stats(hz_cols: np.ndarray, runs: np.ndarray, bands=W_BANDS) -> dict:
    """Per band: the spread (p90 - p10), p95 - p05 and median of the run-weighted values, and the
    crossings of the median per octave."""
    import digitize_weinreich_1997 as dw

    out = {}
    for lo, hi in bands:
        sel = (hz_cols >= lo) & (hz_cols < hi) & np.isfinite(runs[:, 0])
        if sel.sum() < 4:
            continue
        s = dw.column_samples(runs[sel, 0], runs[sel, 1]).ravel()
        p05, p10, p50, p90, p95 = np.percentile(s, [5, 10, 50, 90, 95])
        mid = runs[sel].mean(axis=1)
        crossings = int(np.sum(np.diff(np.sign(mid - p50)) != 0))
        out[f"{lo}-{hi}"] = {
            "spread_db": float(p90 - p10),
            "spread95_db": float(p95 - p05),
            "median_db": float(p50),
            "crossings_per_oct": crossings / math.log2(hi / lo),
        }
    return out


def model_ratio_db(modes, b, f_grid: np.ndarray, u_a=NECK, u_b=TOP) -> np.ndarray:
    from tutti.strings.violin import directivity as dv

    r = dv.radiativity(modes, b, f_grid, np.stack([u_a, u_b]))
    return 20 * np.log10(np.abs(r[:, 0]) / np.abs(r[:, 1]))


def weinreich_check(models: dict, hz_cols: np.ndarray, data: dict) -> dict:
    f_grid = np.arange(150.0, 5000.0, STEP_HZ)
    res = {"data": {}, "model": {}}
    for v, runs in data.items():
        res["data"][v] = band_stats(hz_cols, runs)
    ratios = {}
    for u, (modes, b) in models.items():
        ratios[u] = model_ratio_db(modes, b, f_grid)
        res["model"][str(u)] = band_stats(hz_cols, column_runs(f_grid, ratios[u], hz_cols))
    # several violins (Fig. 6): the average of four amplitude ratios
    four_d = np.mean([10 ** ((runs[:, 0] + runs[:, 1]) / 40) for runs in data.values()], axis=0)
    four_d = 20 * np.log10(four_d)
    res["data_average_of_4"] = band_stats(hz_cols, np.stack([four_d, four_d], axis=1))
    us = list(models)[:4]
    four_m = 20 * np.log10(np.mean([10 ** (ratios[u] / 20) for u in us], axis=0))
    res["model_average_of_4"] = band_stats(hz_cols, column_runs(f_grid, four_m, hz_cols))
    # the single violins' mid traces through the same averaging, for a like-for-like ratio
    one_d = {
        v: band_stats(hz_cols, np.stack([(r[:, 0] + r[:, 1]) / 2] * 2, axis=1))
        for v, r in data.items()
    }
    res["data_single_mid"] = one_d
    res["model_washing"] = {
        str(u): band_stats(hz_cols, column_runs(f_grid, ratios[u], hz_cols), WASH_BANDS)
        for u in models
    }
    res["data_washing"] = {v: band_stats(hz_cols, runs, WASH_BANDS) for v, runs in data.items()}
    res["_curves"] = {"f": f_grid, "ratios": ratios}
    return res


# ---- Bissinger's D ------------------------------------------------------------------------------


def bissinger_data() -> dict:
    d = np.genfromtxt(
        ROOT / "data" / "datasheets" / "bissinger_2008_fig7.csv", delimiter=",", names=True
    )
    return {"hz": d["band_hz"], "avg": d["d_average"], "lo": d["d_low"], "hi": d["d_high"]}


def d_of(modes, b, bands_hz: np.ndarray, half_width_hz: float = 125.0, dirs=None) -> np.ndarray:
    """The rms over the top's half-sphere (z > 0) over the back's, per band."""
    from tutti.strings.violin import directivity as dv

    dirs = sphere() if dirs is None else dirs
    top = dirs[:, 2] > 0
    out = []
    for fc in bands_hz:
        f = np.linspace(fc - half_width_hz, fc + half_width_hz, 51)
        p2 = np.abs(dv.radiativity(modes, b, f, dirs)) ** 2  # (F, D)
        out.append(math.sqrt(p2[:, top].mean() / p2[:, ~top].mean()))
    return np.array(out)


def bissinger_check(models: dict, data: dict) -> dict:
    bands = data["hz"].copy()
    bands[0] = 280.0
    per = {str(u): d_of(m, b, bands).tolist() for u, (m, b) in models.items()}
    mean = np.mean([per[str(u)] for u in models], axis=0)
    return {
        "bands_hz": bands.tolist(),
        "data_avg": data["avg"].tolist(),
        "data_lo": data["lo"].tolist(),
        "data_hi": data["hi"].tolist(),
        "model": per,
        "model_mean": mean.tolist(),
    }


# ---- TU Berlin ----------------------------------------------------------------------------------


def _ylm_matrix(theta: np.ndarray, phi: np.ndarray, order: int = 4) -> np.ndarray:
    """Rafaely's complex spherical harmonics (TU Berlin's convention: 0_Documentation_Database.pdf
    eq. 2; the Condon-Shortley phase in P, which the harp's two releases confirm: the v2
    coefficients against the v3 per-microphone data correlate best this way, r 0.36-0.38 against
    <= 0.28 for the other sign and rotation variants), (points, (order + 1)^2)."""
    from scipy.special import lpmv

    cols = []
    for n in range(order + 1):
        for m in range(-n, n + 1):
            am = abs(m)
            norm = math.sqrt(
                (2 * n + 1) / (4 * math.pi) * math.factorial(n - am) / math.factorial(n + am)
            )
            y = norm * lpmv(am, n, np.cos(theta)) * np.exp(1j * am * phi)
            if m < 0:
                y = np.conj(y) * (-1) ** am
            cols.append(y)
    return np.stack(cols, axis=1)


def tub_load(name: str):
    import scipy.io

    with zipfile.ZipFile(TUB_ZIP) as z:
        with z.open(f"2_Directivities/{name}") as f:
            return scipy.io.loadmat(f, squeeze_me=True, struct_as_record=False)["radiation"]


def tub_at(pnm: np.ndarray, u_violin: np.ndarray) -> np.ndarray:
    """TU Berlin's pressure at violin-frame directions (the hold maps them into the room)."""
    from tutti.strings.violin import directivity as dv

    u_room = u_violin @ dv.hold().T
    theta = np.arccos(np.clip(u_room[:, 2], -1, 1))
    phi = np.arctan2(u_room[:, 1], u_room[:, 0])
    return _ylm_matrix(theta, phi) @ pnm


def tub_check(models: dict) -> dict:
    from tutti.strings.violin import directivity as dv

    dirs = sphere()
    top = dirs[:, 2] > 0
    out = {}
    for dyn in ("ff", "pp"):
        r = tub_load(f"ThirdOctaves/Violin_modern_et_{dyn}.mat")
        centers = np.asarray(r.bands.center_frequencies, dtype=float)
        rows = []
        for j, fc in enumerate(centers):
            if fc < 250 or fc > 5000:
                continue
            p = np.abs(tub_at(r.pnm[:, j], dirs))
            pn = np.abs(tub_at(r.pnm[:, j], np.stack([NECK, TOP])))
            d_tub = math.sqrt(np.mean(p[top] ** 2) / np.mean(p[~top] ** 2))
            f = np.geomspace(fc * 2 ** (-1 / 6), fc * 2 ** (1 / 6), 41)
            cors, dm = [], []
            for _u, (modes, b) in models.items():
                pm = np.sqrt((np.abs(dv.radiativity(modes, b, f, dirs)) ** 2).mean(axis=0))
                cors.append(float(np.corrcoef(20 * np.log10(pm), 20 * np.log10(p))[0, 1]))
                dm.append(math.sqrt(np.mean(pm[top] ** 2) / np.mean(pm[~top] ** 2)))
            rows.append(
                {
                    "hz": float(fc),
                    "tub_d": d_tub,
                    "tub_neck_over_top_db": float(20 * np.log10(pn[0] / pn[1])),
                    "model_d_mean": float(np.mean(dm)),
                    "pattern_r_median": float(np.median(cors)),
                    "pattern_r_unit53": cors[0],
                }
            )
        out[dyn] = rows
    # single notes (uncentred, as recorded): each partial's neck / top ratio (order 4, so smoothed
    # in angle: a lower bound on the swings)
    r = tub_load("SingleTones/non_centered/Violin_modern_et_ff.mat")
    fr = np.asarray(r.frequencies, dtype=float)  # (notes, 10)
    pnm = np.asarray(r.pnm)  # (25, 10, notes)
    ratios = []
    for k in range(fr.shape[0]):
        for h in range(fr.shape[1]):
            if not np.isfinite(fr[k, h]) or fr[k, h] <= 0 or not np.all(np.isfinite(pnm[:, h, k])):
                continue
            pn = np.abs(tub_at(pnm[:, h, k], np.stack([NECK, TOP])))
            if pn.min() <= 0:
                continue
            ratios.append((fr[k, h], 20 * np.log10(pn[0] / pn[1])))
    ratios = np.array(ratios)
    single = {}
    for lo, hi in W_BANDS:
        s = ratios[(ratios[:, 0] >= lo) & (ratios[:, 0] < hi), 1]
        if s.size >= 8:
            p10, p50, p90 = np.percentile(s, [10, 50, 90])
            single[f"{lo}-{hi}"] = {
                "n": int(s.size),
                "spread_db": float(p90 - p10),
                "median_db": float(p50),
            }
    # the model through the same order-4 smoothing: its pattern projected on order 4 is itself
    # (first order), so the model's partial-wise ratio is its own; reported beside
    out["single_notes_neck_over_top"] = single
    out["_single_ratios"] = ratios
    return out


# ---- the all-round sound ----------------------------------------------------------------------


def power_check(models: dict) -> dict:
    """Per third octave: the sound power's spectrum (the all-round average, what a room's
    reverberation carries) against the reference direction's, dB."""
    from tutti.strings.violin import directivity as dv

    dirs = sphere(200)
    centers = 1000 * 2 ** (np.arange(-12, 13) / 3)
    rows = []
    for fc in centers:
        f = np.geomspace(fc * 2 ** (-1 / 6), fc * 2 ** (1 / 6), 31)
        vals = []
        for modes, b in models.values():
            p2 = np.abs(dv.radiativity(modes, b, f, dirs)) ** 2
            ref = np.abs(dv.radiativity(modes, b, f, TOP)) ** 2
            vals.append(10 * np.log10(p2.mean() / ref.mean()))
        rows.append(
            {
                "hz": float(fc),
                "power_minus_ref_db_mean": float(np.mean(vals)),
                "min": float(np.min(vals)),
                "max": float(np.max(vals)),
            }
        )
    return {"rows": rows}


# ---- screen / fit ---------------------------------------------------------------------------


def screen(law=None, tag: str = "screen") -> dict:
    t0 = time.time()
    hz_cols, wdata = weinreich_data()
    models = {u: model(u, law) for u in UNITS}
    res = {
        "law": None if law is None else law.__dict__,
        "weinreich": weinreich_check(models, hz_cols, wdata),
        "bissinger": bissinger_check(models, bissinger_data()),
        "tub": tub_check(models),
        "power": power_check(models),
    }
    curves = res["weinreich"].pop("_curves")
    single = res["tub"].pop("_single_ratios")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    plots(res, curves, hz_cols, wdata, single, tag)
    print(f"{tag}: {time.time() - t0:.1f} s -> {OUT / (tag + '.json')}")
    summarize(res)
    return res


def summarize(res: dict) -> None:
    w = res["weinreich"]
    print("Weinreich neck / top: spread p10-p90 dB (data median of 4 | model median of 9 units)")
    for band in w["data"]["DAN"]:
        d = [w["data"][v][band]["spread_db"] for v in w["data"] if band in w["data"][v]]
        m = [w["model"][u][band]["spread_db"] for u in w["model"] if band in w["model"][u]]
        dm = [w["data"][v][band]["median_db"] for v in w["data"] if band in w["data"][v]]
        mm = [w["model"][u][band]["median_db"] for u in w["model"] if band in w["model"][u]]
        dc = [w["data"][v][band]["crossings_per_oct"] for v in w["data"] if band in w["data"][v]]
        mc = [w["model"][u][band]["crossings_per_oct"] for u in w["model"] if band in w["model"][u]]
        print(
            f"  {band:>10}: spread {np.median(d):5.1f} ({min(d):.1f}-{max(d):.1f}) | "
            f"{np.median(m):5.1f} ({min(m):.1f}-{max(m):.1f});  median {np.median(dm):+5.1f} | "
            f"{np.median(mm):+5.1f};  crossings/oct {np.median(dc):5.1f} | {np.median(mc):5.1f}"
        )
    b = res["bissinger"]
    print("Bissinger D (data avg [lo-hi] | model mean of 9)")
    print(
        "  "
        + "  ".join(
            f"{int(h)}: {a:.2f} [{lo:.2f}-{hi:.2f}] | {m:.2f}"
            for h, a, lo, hi, m in zip(
                b["bands_hz"],
                b["data_avg"],
                b["data_lo"],
                b["data_hi"],
                b["model_mean"],
                strict=True,
            )
        )
    )
    for dyn in ("ff",):
        print(f"TU Berlin {dyn}: band, D tub | model, neck/top tub, pattern r (median)")
        for r in res["tub"][dyn]:
            print(
                f"  {r['hz']:7.0f}: D {r['tub_d']:.2f} | {r['model_d_mean']:.2f}, "
                f"n/t {r['tub_neck_over_top_db']:+5.1f}, r {r['pattern_r_median']:+.2f}"
            )
    print("TU Berlin single notes, neck/top per partial:", res["tub"]["single_notes_neck_over_top"])
    a4d = res["weinreich"]["data_average_of_4"]
    a4m = res["weinreich"]["model_average_of_4"]
    print(
        "average of 4, spread:",
        {k: round(v["spread_db"], 1) for k, v in a4d.items()},
        "| model",
        {k: round(v["spread_db"], 1) for k, v in a4m.items()},
    )


def plots(res, curves, hz_cols, wdata, single, tag) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(4, 1, figsize=(11, 13))
    ax = axs[0]
    for k, (v, runs) in enumerate(wdata.items()):
        ax.plot(hz_cols, (runs[:, 0] + runs[:, 1]) / 2 - 50 * k, lw=0.7, label=f"Weinreich {v}")
    for k, u in enumerate(list(curves["ratios"])[:4]):
        ax.plot(curves["f"], curves["ratios"][u] - 50 * (k + 4), lw=0.7, label=f"model unit {u}")
    ax.set_xscale("log")
    ax.set_xlim(180, 5000)
    ax.set_title("neck over top (dB, offset 50 dB each): Weinreich's four violins, then the model")
    ax.legend(fontsize=6, ncol=4)
    ax = axs[1]
    b = res["bissinger"]
    ax.fill_between(
        b["bands_hz"], b["data_lo"], b["data_hi"], alpha=0.2, label="Bissinger: 4 plotted"
    )
    ax.plot(b["bands_hz"], b["data_avg"], "k-", lw=2, label="Bissinger: 17-violin average")
    for d in b["model"].values():
        ax.plot(b["bands_hz"], d, lw=0.6, alpha=0.6)
    ax.plot(b["bands_hz"], b["model_mean"], "r-", lw=2, label="model: mean of 9 units")
    tub = res["tub"]["ff"]
    ax.plot([r["hz"] for r in tub], [r["tub_d"] for r in tub], "g--", label="TU Berlin played (ff)")
    ax.set_title("D: rms over the top's half-sphere / the back's")
    ax.legend(fontsize=7)
    ax = axs[2]
    ax.scatter(single[:, 0], single[:, 1], s=4, label="TU Berlin partials (order 4)")
    ax.plot(curves["f"], curves["ratios"][53], lw=0.5, color="r", label="model unit 53")
    ax.set_xscale("log")
    ax.set_xlim(180, 5000)
    ax.set_ylim(-40, 40)
    ax.set_title("neck over top per partial: TU Berlin's played violin (dB)")
    ax.legend(fontsize=7)
    ax = axs[3]
    pr = res["power"]["rows"]
    ax.plot([r["hz"] for r in pr], [r["power_minus_ref_db_mean"] for r in pr], "k-")
    ax.fill_between(
        [r["hz"] for r in pr], [r["min"] for r in pr], [r["max"] for r in pr], alpha=0.2
    )
    ax.set_xscale("log")
    ax.set_title("the all-round (sound power) spectrum minus the reference direction's, dB")
    fig.tight_layout()
    fig.savefig(OUT / f"{tag}.png", dpi=90)
    plt.close(fig)


FIT_GRID = {
    "rho_inf": (0.45, 0.6, 0.75, 0.9, 1.2),
    "f_t_hz": (800.0, 1000.0, 1200.0, 1600.0),
    "onset": (1.0, 1.5, 2.0, 3.0),
}
BETA_MAX = 1.0  # a cardioid: the most a first-order pattern leans (D falls again past it)
BETA_UNITS = (53, *range(1, 33))


def fit_beta(law, modes_u: dict, bands_b: np.ndarray, d_target: np.ndarray, dirs, iters: int = 6):
    """beta per Bissinger band such that the units' mean D meets ``d_target``: a fixed point on
    beta <- beta x beta_from_d(target) / beta_from_d(model) (beta at the bands, log-linear between).
    Returns (law, the mean D)."""
    import dataclasses

    from tutti.strings.violin import directivity as dv

    beta = np.minimum(dv.beta_from_d(d_target), BETA_MAX)
    dmean = None
    for _ in range(iters):
        lw = dataclasses.replace(law, beta_hz=tuple(bands_b), beta=tuple(beta))
        dmean = np.mean(
            [d_of(m, dv.leans(m, u, lw)[0], bands_b, dirs=dirs) for u, m in modes_u.items()], axis=0
        )
        ratio = dv.beta_from_d(d_target) / np.maximum(dv.beta_from_d(dmean), 1e-3)
        beta = np.clip(beta * ratio, 0.0, BETA_MAX)
    lw = dataclasses.replace(law, beta_hz=tuple(bands_b), beta=tuple(beta))
    dmean = np.mean(
        [d_of(m, dv.leans(m, u, lw)[0], bands_b, dirs=dirs) for u, m in modes_u.items()], axis=0
    )
    return lw, dmean


def fit() -> dict:
    """rho_inf, f_t and the onset on a grid, beta per band fitted to Bissinger's average D for
    each (``fit_beta``); the score is the rms of the log ratio of the model's spreads (median of
    the 9 units) to Weinreich's (median of the 4) over 0.3-5 kHz, in dB, plus the rms of the D
    left over (20 log10 of the ratio, from 400 Hz to 4 kHz)."""
    import dataclasses
    import itertools

    from tutti.strings.violin import body_fit
    from tutti.strings.violin import directivity as dv
    from tutti.strings.violin import violin as vn

    hz_cols, wdata = weinreich_data()
    f_grid = np.arange(150.0, 5000.0, STEP_HZ)
    bands_w = list(W_BANDS)
    wd = {
        f"{lo}-{hi}": np.median(
            [band_stats(hz_cols, r, [(lo, hi)])[f"{lo}-{hi}"]["spread_db"] for r in wdata.values()]
        )
        for lo, hi in bands_w
    }
    bdata = bissinger_data()
    bsel = bdata["hz"] >= 400
    bands_b = bdata["hz"][bsel]
    d_target = bdata["avg"][bsel]
    modes_u = {u: body_fit.modes(body_fit.load(vn.BODY_VIOLIN), vn.BODY, u) for u in UNITS}
    dirs = sphere(160)
    rows = []
    best = None
    for rho_inf, f_t, onset in itertools.product(*FIT_GRID.values()):
        law0 = dataclasses.replace(dv.LAW, rho_inf=rho_inf, f_t_hz=f_t, onset=onset)
        law, dmean = fit_beta(law0, modes_u, bands_b, d_target, dirs)
        spreads = {k: [] for k in wd}
        for u in UNITS:
            b, _ = dv.leans(modes_u[u], u, law)
            st = band_stats(
                hz_cols,
                column_runs(f_grid, model_ratio_db(modes_u[u], b, f_grid), hz_cols),
                bands_w,
            )
            for k in wd:
                spreads[k].append(st[k]["spread_db"])
        sm = {k: float(np.median(v)) for k, v in spreads.items()}
        e_w = math.sqrt(np.mean([(20 * math.log10(sm[k] / wd[k])) ** 2 for k in wd]))
        e_d = math.sqrt(np.mean((20 * np.log10(dmean / d_target)) ** 2))
        score = e_w + e_d
        rows.append(
            {
                "rho_inf": rho_inf,
                "f_t_hz": f_t,
                "onset": onset,
                "score": score,
                "e_spread_db": e_w,
                "e_d_db": e_d,
                "spreads": sm,
                "d": dmean.tolist(),
                "beta": list(law.beta),
            }
        )
        print(
            f"rho_inf {rho_inf} f_t {f_t} onset {onset}: spreads {[round(sm[k], 1) for k in wd]}"
            f", spread err {e_w:.2f} dB, D err {e_d:.2f} dB, beta "
            f"{np.round(law.beta, 2).tolist()}",
            flush=True,
        )
        if best is None or score < best["score"]:
            best = rows[-1]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fit.json").write_text(
        json.dumps(
            {
                "grid": FIT_GRID,
                "data_spreads": wd,
                "bissinger_hz": bands_b.tolist(),
                "bissinger_d": d_target.tolist(),
                "rows": rows,
                "best": best,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    # beta again for the best, on 33 units (9 draws chase each band's noise), smoothed over three
    # bands in log f (a lean is a property of violins, not of one band of nine draws)
    law0 = dataclasses.replace(
        dv.LAW, rho_inf=best["rho_inf"], f_t_hz=best["f_t_hz"], onset=best["onset"]
    )
    many = {u: body_fit.modes(body_fit.load(vn.BODY_VIOLIN), vn.BODY, u) for u in BETA_UNITS}
    law, dmean = fit_beta(law0, many, bands_b, d_target, dirs)
    raw = np.array(law.beta)
    beta_s = raw.copy()
    # the rise at 625-875 Hz is steep in Bissinger's data ("surprisingly fast"): smoothed from
    # 875 Hz up only
    k0 = int(np.searchsorted(bands_b, 875.0))
    beta_s[k0:] = np.convolve(np.pad(raw[k0:], 1, mode="edge"), np.ones(3) / 3, "valid")
    print("beta fitted on 33 units", np.round(raw, 3), flush=True)
    law = dataclasses.replace(law, beta=tuple(beta_s))
    dmean = np.mean(
        [d_of(m, dv.leans(m, u, law)[0], bands_b, dirs=dirs) for u, m in many.items()], axis=0
    )
    best = {
        **best,
        "beta": [float(x) for x in beta_s],
        "d": dmean.tolist(),
        "beta_units": list(BETA_UNITS),
        "e_d_db": float(math.sqrt(np.mean((20 * np.log10(dmean / d_target)) ** 2))),
    }
    (OUT / "fit.json").write_text(
        json.dumps(
            {
                "grid": FIT_GRID,
                "data_spreads": wd,
                "bissinger_hz": bands_b.tolist(),
                "bissinger_d": d_target.tolist(),
                "rows": rows,
                "best": best,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("data spreads", {k: round(v, 1) for k, v in wd.items()})
    print(
        "best",
        {k: best[k] for k in ("rho_inf", "f_t_hz", "onset", "score", "e_spread_db", "e_d_db")},
    )
    print("spreads", best["spreads"])
    print(
        "D model",
        np.round(best["d"], 2),
        "\nD data ",
        d_target,
        "\nbeta",
        np.round(best["beta"], 3),
    )
    return best


def save_law(note: str) -> None:
    """The fit's best row -> config/strings/violin/directivity.json."""
    from tutti.strings.violin import directivity as dv

    best = json.loads((OUT / "fit.json").read_text(encoding="utf-8"))["best"]
    bands = json.loads((OUT / "fit.json").read_text(encoding="utf-8"))["bissinger_hz"]
    CONFIG.write_text(
        json.dumps(
            {
                "rho_inf": best["rho_inf"],
                "f_t_hz": best["f_t_hz"],
                "onset": best["onset"],
                "beta_hz": bands,
                "beta": best["beta"],
                "window_oct": dv.LAW.window_oct,
                "source": note,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("->", CONFIG)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("screen")
    s.add_argument("--law", choices=("provisional", "fitted"), default="fitted")
    s.add_argument("--tag", default=None)
    sub.add_parser("fit")
    sv = sub.add_parser("save")
    sv.add_argument("note")
    sub.add_parser("listen")
    a = ap.parse_args()
    if a.cmd == "screen":
        from tutti.strings.violin import directivity as dv

        law = dv.law() if a.law == "fitted" else dv.LAW
        screen(law, a.tag or f"screen_{a.law}")
    elif a.cmd == "fit":
        fit()
    elif a.cmd == "save":
        save_law(a.note)
    elif a.cmd == "listen":
        import violin_directivity_listen as vl

        vl.main()


if __name__ == "__main__":
    main()
