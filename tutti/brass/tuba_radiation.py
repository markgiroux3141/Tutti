"""The tuba's bell by boundary elements, joined to the playing loop (docs/brass/TUBA_PLAN.md
"T2"): ``horn_bell``'s bare bell (no hand) on the tuba's fitted profile, as ``horn_radiation``
joins the horn's, with two things the tuba's size asks for.

- **The cut.** ``horn_bell.horn_body`` keeps the last 1.6 m of the bore and the trumpet's and
  the horn's cut is at r = 20 mm. The tuba's branch flares slowly over 4.7 m to a 483 mm bell:
  r = 20 mm lies 2.6 m inside the rim (outside the kept part), and a cut far inside costs
  panels by the square. The cut here (``CUT_R_M``) is placed where the tuba's wall has the
  slope the horn's has at its cut, or further out (design: the 1D model's plane wave is as good
  there as at the horn's cut); two cuts' input impedances agreeing is the check
  (``scripts/brass/tuba_bell.py cuts``).
- **The top.** ``horn_bell``'s third mesh band (2.9 mm panels to 12 kHz) needs ~6-11 GB a
  worker on a bell this size. A tuba radiates little up there: TinySOL's bass tuba at ff has a
  median -54 dB of its sound above 5.7 kHz and -64 dB above 8.5 kHz (max -39 / -49; at mf the
  recording's floor), so the solution stops at 8.5 kHz (``TOP_HZ``: the output rolls off over
  7.5-8.5 kHz; above it the load is the plane wave's rho c / S, as the horn's above 12 kHz).
  Only ``horn_bell``'s first two bands are used, by the grid alone: ``horn_bell`` is not edited.

``prepare`` enters the result in ``radiation``'s cache, so ``lips.simulate(..., radiation=rad)``
takes a ``TubaRadiation`` as it takes the horn's.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tutti.brass import bell, brass, horn_bell, radiation
from tutti.brass import horn_radiation as hr
from tutti.brass.brass import FS_SIM, RHO, C

CACHE = horn_bell.CACHE
TOP_HZ = (7_500.0, 8_500.0)  # the output rolls off to zero over this span; the BEM's top
if TOP_HZ[1] > horn_bell.BANDS[1][0]:
    raise ValueError("the tuba's top must stay in horn_bell's first two mesh bands")
# design: a cut where the tuba's wall slope (0.066 at r = 80 mm, z = -0.48 m) is near the
# horn's at its cut (0.047 at r = 20 mm); scripts/brass/tuba_bell.py cuts holds it against 60 mm
CUT_R_M = 80e-3
# the body's bore: the cut (0.48 m in) and its tail (horn_bell.TAIL_M, 0.15 m) with a margin;
# inside tuba_bore.BELL_M (0.75 m), the bell a refit holds
BODY_M = 0.74
N_PAIRS = 40  # the load's pole pairs (the horn's; checked in cents, tuba_bell.py check)
POINTS = hr.POINTS  # the horn's listening points (axis, 90, 135 deg, the sound power)


@dataclass(frozen=True)
class TubaRadiation(hr.HornRadiation):
    """``horn_radiation.HornRadiation`` for the tuba: no hand, the cut at ``CUT_R_M``, the top
    at ``TOP_HZ``."""

    cut_r_m: float = CUT_R_M
    point: str = "power"

    def body_obj(self) -> bell.Body:
        """``horn_bell.horn_body`` on the profile's last ``BODY_M`` only: the mesh needs the
        bell from the cut and its tail behind it, and ``horn_body`` keys the solution on every
        point it keeps (the last 1.6 m), so a bore refitted before the bell keeps its bell's
        solution (``tuba_bore``)."""
        x = np.array([p[0] for p in self.profile])
        prof = tuple(p for p, xx in zip(self.profile, x, strict=True) if xx > x[-1] - BODY_M)
        return horn_bell.horn_body(prof, self.cut_r_m, **dict(self.body))


def grid(rad: TubaRadiation) -> np.ndarray:
    return np.arange(1, int(TOP_HZ[1] / rad.df_hz) + 1) * rad.df_hz


def bem(rad: TubaRadiation, f_hz: np.ndarray | None = None, workers: int = 2) -> dict:
    """The bare bell's solution on ``f_hz`` (default the loop's grid): ``horn_bell.responses``."""
    f = grid(rad) if f_hz is None else np.asarray(f_hz, float)
    if f.max() > TOP_HZ[1] + 1e-9:
        raise ValueError("past the tuba's top")
    return horn_bell.responses(rad.body_obj(), None, f, workers=workers)


def fir(rad: TubaRadiation, h: np.ndarray) -> np.ndarray:
    """``horn_radiation.fir`` with the tuba's top."""
    n_fft = int(round(FS_SIM / rad.df_hz))
    f = grid(rad)
    taper = np.where(
        f <= TOP_HZ[0], 1.0, 0.5 * (1 + np.cos(np.pi * (f - TOP_HZ[0]) / (TOP_HZ[1] - TOP_HZ[0])))
    )
    full = np.zeros(n_fft // 2 + 1, complex)
    full[1 : f.size + 1] = h * taper * np.exp(-2j * np.pi * f * radiation.FIR_LATENCY / FS_SIM)
    return np.fft.irfft(full, n_fft)


def load_points(rad: TubaRadiation, horn: brass.Horn, r: dict):
    """The admittance the load is fitted to: the BEM's at the cut horn's end node, and above the
    top the plane wave leaving the cut whole (Z -> rho c / S), at a low weight. Returns
    (f, y, weight, m_rest, the cut horn, its network)."""
    f_bem, y_bem, m_rest, hc, net = hr.end_admittance(rad, horn, r)
    zc = RHO * C / float(r["cut_area_m2"])
    f_top = np.arange(TOP_HZ[1] + 250.0, FS_SIM / 2, 250.0)
    f = np.r_[f_bem, f_top]
    y = np.r_[y_bem, 1.0 / (zc + 1j * 2 * np.pi * f_top * m_rest)]
    weight = np.r_[np.ones(f_bem.size), np.full(f_top.size, 0.03)]
    return f, y, weight, m_rest, hc, net


def prepare(horn: brass.Horn, rad: TubaRadiation, workers: int = 2) -> radiation.Prepared:
    """``horn_radiation.prepare`` for the tuba: the cut horn, its network, the fitted passive
    load and the output's FIR, entered in ``radiation``'s cache under (horn, rad)."""
    key = (horn, rad)
    if key in radiation._PREP:
        return radiation._PREP[key]
    body: bell.Body = rad.body_obj()
    r = bem(rad, workers=workers)
    f, y, weight, m_rest, hc, net = load_points(rad, horn, r)
    if abs(net.end_r_m - body.radius(body.z_cut_m)) > 1e-6:
        raise ValueError("the cut horn's end isn't the bell's cut")
    tag = hashlib.sha256(
        horn_bell.code_key().encode() + Path(radiation.__file__).read_bytes() + r["z"].tobytes()
        + np.float64(m_rest).tobytes() + json.dumps([TOP_HZ, N_PAIRS]).encode()
    ).hexdigest()[:16]  # fmt: skip
    cache = CACHE / f"tuba_load_{tag}.json"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        load = radiation.Load(
            d["d"], d["w_l"], *(tuple(tuple(x) for x in d[k]) for k in ("real", "pairs"))
        )
        report = d["report"]
    else:
        load, report = radiation.fit_load(f, y, weight=weight, constant=False, n_pairs=N_PAIRS)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({**load.as_json(), "report": report}), encoding="utf-8",
                         newline="\n")  # fmt: skip
    out = radiation.Prepared(hc, net, load, load.discrete(1.0 / FS_SIM),
                             fir(rad, hr.transfer(rad, r)), report)  # fmt: skip
    radiation._PREP[key] = out
    return out


def heard(horn: brass.Horn, sim: dict, rad: TubaRadiation) -> np.ndarray:
    """A run's sound at ``rad``'s listening point from the flow out of the cut (FS_SIM)."""
    return prepare(horn, rad).radiate(sim["bell"])


__all__ = ["CUT_R_M", "N_PAIRS", "POINTS", "TOP_HZ", "TubaRadiation", "bem", "fir", "grid",
           "heard", "load_points", "prepare"]  # fmt: skip
