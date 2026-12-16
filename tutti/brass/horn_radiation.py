"""The horn's radiation for the playing loop (docs/brass/HORN_PLAN.md, HN1 and HN6): the
bell's boundary-element solution (``horn_bell.py``, with or without the hand) joined to the 1D
horn as a passive load and an output filter, as ``radiation.py`` does for the trumpet.

``prepare`` returns ``radiation.Prepared`` (the cut horn, its network, the fitted load, the
output's FIR) and enters it in ``radiation``'s own cache, so ``lips.simulate(...,
radiation=rad)`` and ``radiation.horn_response`` take a ``HornRadiation`` as they take the
trumpet's ``Radiation``: neither file is edited. Apart from ``horn_bell.py`` so that a change
here (a listening point, the load's fit) leaves the bell's solutions cached.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tutti.brass import bell, brass, radiation
from tutti.brass.brass import FS_SIM, RHO, C
from tutti.brass.horn_bell import CACHE, TOP_HZ, Hand, code_key, horn_body, responses

# --- the radiation for the loop -------------------------------------------------------------

# Listening points (distance m, degrees from the bell's axis). The horn's bell points back and
# to the player's right; a microphone or a listener in front of the player is ~120-150 degrees
# off the bell's axis, and hears the bell's rear radiation and the room (HN6).
POINTS = {
    "axis_1m": (1.0, 0.0),  # the levels' point, as the trumpet's Fletcher & Tarnopolsky
    "side_90": (1.524, 90.0),
    # provisional: Iowa's horn, the microphone 5 ft in front of the player (the trumpet's
    # distance, assumed), the bell turned away: 135 degrees off its axis (design)
    "front_135": (1.524, 135.0),
    # the sound power as one signal: the far field's rms over the sphere, at the distance.
    # What a hall carries to a listener (the horn is heard by its reflections: its bell points
    # away), and what Paetynen & Lokki's power spectra measure. Design: a dry file's point
    # until the horn sits in a room with its directions.
    "power": (1.524, None),
}
radiation.POINTS.update({k: v for k, v in POINTS.items() if k not in radiation.POINTS})


@dataclass(frozen=True)
class HornRadiation(radiation.Radiation):
    """``radiation.Radiation`` for a horn's bore ``profile`` with ``hand`` in the bell."""

    point: str = "front_135"
    profile: tuple = ()
    hand: Hand | None = None

    def body_obj(self) -> bell.Body:
        return horn_body(self.profile, self.cut_r_m, **dict(self.body))


def grid(rad: HornRadiation) -> np.ndarray:
    return np.arange(1, int(TOP_HZ[1] / rad.df_hz) + 1) * rad.df_hz


def bell_responses(body: bell.Body, hand: Hand | None, f_hz, workers: int = 4) -> dict:
    """The bell's solution on ``f_hz``: ``horn_bell``'s, or ``horn_leak``'s for a hand whose
    leak loses sound (``Hand.gap_m``)."""
    if hand is not None and hand.gap_m > 0:
        from tutti.brass import horn_leak

        return horn_leak.responses(body, hand, f_hz, workers=workers)
    return responses(body, hand, f_hz, workers=workers)


def bem(rad: HornRadiation, workers: int = 4) -> dict:
    return bell_responses(rad.body_obj(), rad.hand, grid(rad), workers=workers)


def transfer(rad: HornRadiation, r: dict) -> np.ndarray:
    """p(point) / U_cut on the grid, the bulk delay d / c removed (the far field at the angle;
    on the axis the exact kernel where the distance was solved)."""
    d, th = radiation.POINTS[rad.point]
    k = 2 * np.pi * r["f_hz"] / C
    if th is None:  # the power's point: the sphere's rms level, the phase the side's (90 deg)
        t = np.radians(r["theta_deg"])
        mean2 = 0.5 * np.trapezoid(np.abs(r["far"]) ** 2 * np.sin(t), t, axis=1)
        side = r["far"][:, int(np.argmin(np.abs(r["theta_deg"] - 90.0)))]
        h = np.sqrt(mean2) * np.exp(1j * np.angle(side)) * np.exp(-1j * k * d) / d
    elif th == 0.0 and np.any(np.isclose(r["axis_m"], d)):
        h = r["axis"][:, int(np.argmin(np.abs(r["axis_m"] - d)))]
    else:
        j = int(np.argmin(np.abs(r["theta_deg"] - th)))
        h = r["far"][:, j] * np.exp(-1j * k * d) / d
    return h * np.exp(1j * k * d)


def fir(rad: HornRadiation, h: np.ndarray) -> np.ndarray:
    """``radiation.fir`` with the horn's top (``TOP_HZ``)."""
    n_fft = int(round(FS_SIM / rad.df_hz))
    f = grid(rad)
    taper = np.where(
        f <= TOP_HZ[0], 1.0, 0.5 * (1 + np.cos(np.pi * (f - TOP_HZ[0]) / (TOP_HZ[1] - TOP_HZ[0])))
    )
    full = np.zeros(n_fft // 2 + 1, complex)
    full[1 : f.size + 1] = h * taper * np.exp(-2j * np.pi * f * radiation.FIR_LATENCY / FS_SIM)
    return np.fft.irfft(full, n_fft)


def end_admittance(rad: HornRadiation, horn: brass.Horn, r: dict | None = None):
    """The BEM's admittance at the cut horn's end node (the bore past its last node as a series
    mass), on the BEM's grid: (f, y, m_rest, the cut horn, its network)."""
    r = r or bem(rad)
    hc = radiation.cut_horn(horn, rad.body_obj())
    net = radiation.without_casing(hc, brass.build(hc))
    length = hc.main.length_m
    m_rest = RHO * hc.main.inertance_len(length - net.extra_m, length)
    y = 1.0 / (r["z"] + 1j * 2 * np.pi * r["f_hz"] * m_rest)
    return r["f_hz"], y, m_rest, hc, net


def prepare(horn: brass.Horn, rad: HornRadiation, workers: int = 4) -> radiation.Prepared:
    """``radiation.prepare`` for the horn: the cut horn, its network, the fitted passive load
    and the output's FIR, entered in ``radiation``'s cache under (horn, rad)."""
    key = (horn, rad)
    if key in radiation._PREP:
        return radiation._PREP[key]
    body = rad.body_obj()
    r = bem(rad, workers)
    f_bem, y_bem, m_rest, hc, net = end_admittance(rad, horn, r)
    if abs(net.end_r_m - body.radius(body.z_cut_m)) > 1e-6:
        raise ValueError("the cut horn's end isn't the bell's cut")
    # above the BEM's band the plane wave leaves the cut whole (Z -> rho c / S): anchors to the
    # grid's Nyquist at a low weight, so the fit stays passive past the band it must match
    zc = RHO * C / float(r["cut_area_m2"])
    f_top = np.arange(TOP_HZ[1] + 250.0, FS_SIM / 2, 250.0)
    f = np.r_[f_bem, f_top]
    y = np.r_[y_bem, 1.0 / (zc + 1j * 2 * np.pi * f_top * m_rest)]
    weight = np.r_[np.ones(f_bem.size), np.full(f_top.size, 0.03)]
    tag = hashlib.sha256(
        code_key().encode() + Path(radiation.__file__).read_bytes() + r["z"].tobytes()
        + np.float64(m_rest).tobytes()
    ).hexdigest()[:16]  # fmt: skip
    cache = CACHE / f"load_{tag}.json"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        load = radiation.Load(
            d["d"], d["w_l"], *(tuple(tuple(x) for x in d[k]) for k in ("real", "pairs"))
        )
        report = d["report"]
    else:
        load, report = radiation.fit_load(f, y, weight=weight, constant=False, n_pairs=N_PAIRS)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({**load.as_json(), "report": report}), encoding="utf-8")
    out = radiation.Prepared(hc, net, load, load.discrete(1.0 / FS_SIM), fir(rad, transfer(rad, r)),
                             report)  # fmt: skip
    radiation._PREP[key] = out
    return out


N_PAIRS = 40  # the load's pole pairs (the trumpet's 24: the horn's flare is ~0.5 m past the
# cut, so the cut's impedance has more resonances in the band; checked in cents against the
# BEM's own admittance, scripts/brass/horn_bell_check.py)


def heard(horn: brass.Horn, sim: dict, rad: HornRadiation) -> np.ndarray:
    """A run's sound at ``rad``'s listening point from the flow out of the cut (FS_SIM)."""
    return prepare(horn, rad).radiate(sim["bell"])
