"""The viola's body as modes at the bridge (docs/strings/VIOLA_PLAN.md VA2): Maestre, Scavone & Smith
2013's measured viola (SMAC 2013, CC BY 3.0; Fig. 7's |Yhh| and arg Yhh, the horizontal
driving-point admittance at the bridge's edge, digitized:
``data/datasheets/maestre_2013_viola_measured.csv``).

The violin's method (``tutti.strings.violin.body_fit``, the CNSM violins), its helpers reused: the
measurement holds the bridge (its hill ~2.1 kHz), so the modes are driven directly at the bridge's
top.
- ``F_FROM_HZ`` to ``F_SPLIT_HZ``: poles by vector fitting on the complex Y (Re Y > 0 in every point
  from 100 Hz to 6 kHz), then masses by non-negative least squares, then every mode refined on log
  Y. Below ``F_FROM_HZ`` nothing: the peaks under ~100 Hz are the holding rig (the paper says so).
- Above ``F_SPLIT_HZ`` (to the data's 10 kHz): statistical modes (``body_fit.stat_modes``), their
  level from |Y| alone (the plotted phase there is not passive: Re Y > 0 in 61 % of points, so the
  violin's conductance rule is not used). The figure, digitized on a 1/48-octave grid, can't resolve
  them (the fit's top octave held 6 poles: 500 Hz apart, the scatter's Q 8, the search's floor), so
  their spacing and Q are the three CNSM violins' measured tails (``config/strings/violin/bodies/``:
  115.5 Hz, Q 12.9, means), the spacing times the plates' area ratio (355 / 410 mm body lengths)^2
  (provisional: a 16 inch viola; Maestre gives no size).

The level is the figure's dB read as re 1 m/s/N: checked twice, his cello against Wofford 2018's two
cellos (+2-3 dB at 100 Hz-1.5 kHz, ``scripts/strings/viola_maestre_check.py``) and his violin
against the three CNSM violins (+0.2 dB at 250-1600 Hz, -3.7 dB at 2-6.3 kHz, inside CNSM's 3.4 dB
spread; ``scripts/strings/viola_maestre_rig.py``): no correction is applied.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import nnls

from tutti.strings.violin import body as bd
from tutti.strings.violin import body_fit as vf

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "datasheets" / "maestre_2013_viola_measured.csv"
BODY_JSON = ROOT / "config" / "strings" / "viola" / "body.json"
F_FROM_HZ = 180.0  # the violin's; above the rig's peaks (< 100 Hz: at 120 Hz the fit kept one
# mode of their tail, 3 kg, under the open C), below A0 (247 Hz)
F_SPLIT_HZ = (
    vf.F_SPLIT_HZ
)  # 6 kHz: the phase passive up to here; Maestre's own model "accurate" to it
F_DATA_HZ = 10_000.0  # the figure's top
F_TOP_HZ = 16_000.0  # the statistical tail's top (the violin's)
SEED = "viola body maestre"
TAIL_SPACING_HZ = 115.5 * (0.355 / 0.410) ** 2  # the CNSM violins' mean x the area ratio
TAIL_Q = 12.9  # the CNSM violins' mean (Stoppani 15.2, Klimke 13.2, Levaggi 10.2)
# the fitted modes' upper Q: poles above it are dropped and the rest refined again (``fit``)
Q_MAX_FIT = 200.0


def measured() -> tuple[np.ndarray, np.ndarray]:
    """(f_hz, Yhh complex m/s/N) as digitized."""
    d = np.genfromtxt(DATA, delimiter=",", names=True)
    return d["hz"], d["hh_m_s_per_n"] * np.exp(1j * d["hh_rad"])


def _tail_level(f: np.ndarray, y: np.ndarray, fitted: list[bd.Mode], spacing: float, q: float,
                mass: float) -> float:  # fmt: skip
    """The tail's mean mass that puts the model's rms |Y| over the band on the measurement's (the
    fitted modes' own share included; the draw averaged over four units)."""
    target = float(np.sqrt(np.mean(np.abs(y) ** 2)))
    y_fit = vf.modal_admittance(f, fitted)
    for _ in range(6):
        lv = []
        for unit in range(1, 5):
            tail = vf.stat_modes(unit, F_SPLIT_HZ, F_TOP_HZ, spacing, q, mass, SEED)
            lv.append(np.sqrt(np.mean(np.abs(y_fit + vf.modal_admittance(f, tail)) ** 2)))
        mass *= float(np.mean(lv)) / target
    return mass


def fit() -> dict:
    f, y = measured()
    band = (f >= F_FROM_HZ) & (f <= F_SPLIT_HZ)
    fb, yb = f[band], y[band]
    s = 2j * math.pi * fb
    # every band alike: the grid is log-spaced (1/48 octave), so the weight is 1 / |Y| smoothed over
    # ~1/6 octave (8 points)
    w = 1 / np.maximum(vf._smooth_abs(yb, 9), 1e-6)
    start = np.geomspace(F_FROM_HZ, F_SPLIT_HZ, 44)
    p0 = 2 * math.pi * start * (-0.01 + 1j)
    poles = vf.vector_fit(s, yb, w, p0)
    fp = np.abs(poles) / (2 * math.pi)
    qp = np.abs(poles) / (-2 * poles.real)
    keep = (fp > 0.9 * F_FROM_HZ) & (fp < F_SPLIT_HZ) & (qp > vf.Q_MIN) & (qp < 400)
    fp, qp = fp[keep], qp[keep]
    spacing = TAIL_SPACING_HZ
    hi = (f > F_SPLIT_HZ) & (f <= F_DATA_HZ)

    basis = vf._mobility(s, fp, qp) * w[:, None]
    amat = np.vstack([basis.real, basis.imag])
    rhs = np.concatenate([(yb * w).real, (yb * w).imag])
    g, _ = nnls(amat, rhs, maxiter=50 * amat.shape[1])
    used = g > 0
    # the tail (its Q from the scatter in dB, its level from |Y|), then the modes refined with it
    mass0 = 1 / (4 * spacing * float(np.mean(np.abs(y[hi]))))
    q_stat = TAIL_Q
    fitted0 = [bd.Mode(f"f{i}", a, b, 1 / c, 0.0)
               for i, (a, b, c) in enumerate(zip(fp[used], qp[used], g[used], strict=True))]  # fmt: skip
    mass_stat = _tail_level(f[hi], y[hi], fitted0, spacing, q_stat, mass0)
    tail = vf.stat_modes(1, F_SPLIT_HZ, F_TOP_HZ, spacing, q_stat, mass_stat, SEED)
    fq, qq, mq, _scale, m_res = vf._refine(fb, yb, tail, fp[used], qp[used], 1 / g[used])
    # Poles that run to the refinement's Q bound (500) are heavy at the bridge (1.7-128 kg), 13-30 dB
    # under the measured |Y| at their frequencies: the admittance can't pin their Q, and the areas'
    # rule (~ sqrt(mass)) gave them large radiating areas, so they rang as narrow whistles (3515 Hz at Q
    # 500, its area 0.16 m^2: the radiated harmonics +7 dB over every reference there). Dropped, and
    # the rest refined again (design: Q_MAX_FIT; the CNSM violins' fitted modes: median Q 36-44,
    # 90th percentile 70-124)
    for _ in range(6):  # a refinement can push another pole to the bound: until none is left
        ok = qq < Q_MAX_FIT
        if ok.all():
            break
        fq, qq, mq, _scale, m_res = vf._refine(fb, yb, tail, fq[ok], qq[ok], mq[ok])
    fitted = [
        bd.Mode(f"f{i}", a, b, c, 0.0) for i, (a, b, c) in enumerate(zip(fq, qq, mq, strict=True))
    ]
    fitted.append(bd.Mode("residual", vf.RESIDUAL_HZ, vf.RESIDUAL_Q, m_res, 0.0))
    mass_stat = _tail_level(f[hi], y[hi], fitted, spacing, q_stat, mass_stat)
    tail = vf.stat_modes(1, F_SPLIT_HZ, F_TOP_HZ, spacing, q_stat, mass_stat, SEED)
    model = vf.modal_admittance(fb, fitted + tail)
    err_db = 20 * np.log10(np.abs(model) / np.abs(yb))
    err_hi_db = 20 * np.log10(np.abs(vf.modal_admittance(f[hi], fitted + tail)) / np.abs(y[hi]))
    return {
        "source": "fitted by tutti/strings/viola/body_fit.py to Maestre, Scavone & Smith 2013's measured "
        "viola, Fig. 7 |Yhh| / arg Yhh (data/datasheets/maestre_2013_viola_measured.csv)",
        "band_hz": [F_FROM_HZ, F_SPLIT_HZ],
        "modes": [
            {"name": m.name, "f_hz": float(m.f_hz), "q": float(m.q), "mass_kg": float(m.mass_kg)}
            for m in fitted
        ],  # fmt: skip
        "tail": {
            "from_hz": F_SPLIT_HZ,
            "to_hz": F_TOP_HZ,
            "spacing_hz": spacing,
            "q": q_stat,
            "mass_kg": mass_stat,
            "source": "statistical: spacing and Q the CNSM violins' tails (the spacing x (355 / 410)^2, "
            f"provisional); level from the measured rms |Y| {F_SPLIT_HZ:.0f}-{F_DATA_HZ:.0f} Hz",
        },
        "fit": {
            "rms_db": float(np.sqrt(np.mean(err_db**2))),
            "median_abs_db": float(np.median(np.abs(err_db))),
            "above_split_rms_db": float(np.sqrt(np.mean(err_hi_db**2))),
            "above_split_mean_db": float(np.mean(err_hi_db)),
            "poles": int(keep.sum()),
            "modes": len(fitted),
        },
    }


def save(body: dict) -> Path:
    BODY_JSON.parent.mkdir(parents=True, exist_ok=True)
    BODY_JSON.write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8", newline="\n")
    return BODY_JSON


def load() -> dict:
    return json.loads(BODY_JSON.read_text(encoding="utf-8"))


def modes(body: dict, unit: int = 1) -> list[bd.Mode]:
    """The fitted modes plus the unit's statistical tail (no areas: ``viola.body`` gives them)."""
    t = body["tail"]
    fitted = [bd.Mode(m["name"], m["f_hz"], m["q"], m["mass_kg"], 0.0) for m in body["modes"]]
    tail = vf.stat_modes(
        unit, t["from_hz"], t["to_hz"], t["spacing_hz"], t["q"], t["mass_kg"], SEED
    )
    return fitted + tail
