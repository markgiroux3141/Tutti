"""The onset tools (scripts/woodwind/bassoon_hb.py; reports/woodwind/bassoon/hb/README.md): the
reed's responses and their discrete forms, the thresholds against DGK's, and the harmonic balance
against the time-domain twin on a one-resonance tube (where the quasi-static onset is direct and
stable)."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "woodwind"))

import bassoon_hb as hb  # noqa: E402
import bassoon_onset_dgk as dgk  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402


def test_responses_limits() -> None:
    f = np.array([0.0, 1e5])
    assert hb.response("qs")(f) == pytest.approx(np.ones(2))
    sh = hb.response("s0.4m200q0.7")(f)
    assert sh[0] == pytest.approx(1.0)
    assert abs(sh[1]) == pytest.approx(0.4, abs=1e-3)
    assert np.abs(hb.response("d150")(np.array([10.0, 900.0]))) == pytest.approx(np.ones(2))


@pytest.mark.parametrize("spec", ["m500q0.5", "s0.5m150q0.5"])
def test_discrete_response_matches_the_continuous(spec: str) -> None:
    """The twin's Tustin filter (y = b0 x + c) against D(f) below 2 kHz."""
    from scipy.signal import lfilter

    b0, kind = hb._discrete(spec)
    n = 1 << 14
    x = np.zeros(n)
    x[0] = 1.0
    b, a = kind[1], kind[2]
    rho = kind[3] if kind[0] == "shelf" else 0.0
    h = np.fft.rfft(lfilter(b, a, x) + rho * x)
    fr = np.fft.rfftfreq(n, 1 / hb.FS_TWIN)
    keep = (fr > 20) & (fr < 2000)
    d = hb.response(spec)(fr[keep])
    assert np.max(np.abs(h[keep] - d)) < 0.02
    assert rho + b[0] == pytest.approx(b0)


def test_threshold_is_dgks() -> None:
    reed = br.embouchure(4.0)
    law = hb.law_of("grothe", reed)
    for y1 in (4e-9, 9e-9, 2e-8):
        assert hb.threshold_qs(law, y1) == pytest.approx(
            dgk.threshold(law.g, y1, reed.p_m_pa), rel=2e-3
        )


@pytest.fixture(scope="module")
def one_mode() -> hb.Tube:
    """One resonance at 200 Hz, Q 20, 150 MOhm; an open tube's Z0."""
    freqs = np.arange(hb.N_FFT // 2 + 1) * hb.FS_TWIN / hb.N_FFT
    f = np.maximum(freqs, freqs[1] / 2)
    fp, q, zp = 200.0, 20.0, 1.5e8
    z = zp / (1 + 1j * q * (f / fp - fp / f))
    z0 = 412.0 / (math.pi * 1.5e-3**2)
    return hb.Tube("one", freqs, z, z0, fp, br.embouchure(4.0))


def test_harmonic_balance_agrees_with_the_twin(one_mode: hb.Tube) -> None:
    law = hb.law_of("grothe", one_mode.reed)
    rows = [r for r in hb.branch(one_mode, law, n_pts=60, a_max_rel=0.6) if not r.get("failed")]
    pm = np.array([r["pm_pa"] for r in rows])
    a = np.array([r["a_pa"] for r in rows])
    assert pm[-1] > pm[0] + 50  # direct on one mode
    pm_test = pm[0] + 0.6 * (pm[-1] - pm[0])
    a_hb = float(np.interp(pm_test, pm, a))
    out = hb.twin(one_mode, law, "qs", pm_test, dur_s=1.2, turb=1e-3)
    # the twin's fundamental amplitude: prms of a near-sinusoid ~ a / sqrt(2)
    a_twin = out["prms_re_pm"] * pm_test * math.sqrt(2)
    assert out["shut"] == 0.0
    assert a_twin == pytest.approx(a_hb, rel=0.08)
