"""The general bore impedance agrees with the oboe's own (the bassoon's passive check uses it)."""

import numpy as np

from tutti.woodwind import bore_impedance as bi
from tutti.woodwind import double_reed as dr
from tutti.woodwind import oboe_design as od


def test_matches_oboe_design():
    geo = od.main_oboe()
    freqs = np.geomspace(170.0, 3400.0, 300)
    ref = od.input_impedance(geo, freqs)
    area = dr.hole_area(
        dr.hole_heights(geo.keys(), od.fingerings()), np.asarray(geo.bore().hole_b_m)
    )
    got = bi.input_impedance(geo.bore(), area, freqs, geo.reed_volume_m3, geo.hole_viscous)
    assert np.allclose(got, ref, rtol=1e-12, atol=0)
