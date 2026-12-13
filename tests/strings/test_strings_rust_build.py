"""The strings' builders in Rust (crates/tutti-strings, docs/strings/STRINGS_RUST_PLAN.md SR2)
against the Python references: Bilbao's grid (``tutti_strings::grid::build``) against ``fd.build``
on every string of the four instruments as they are built today (each instrument's tension,
density, stiffness and losses, the violin's and cello's torsion grids, the bass's C extension),
bit for bit."""

from __future__ import annotations

import json

import numpy as np
import pytest

from tutti.core import engines
from tutti.strings.violin import fd


def _captured(make) -> list[tuple]:
    """The ``fd.build`` calls ``make`` makes, with the grids they returned."""
    calls = []
    real = fd.build

    def spy(*a, **kw):
        g = real(*a, **kw)
        calls.append((a, kw, g))
        return g

    fd.build = spy
    try:
        make()
    finally:
        fd.build = real
    return calls


def _instrument_grids():
    from tutti.strings.bass import bass
    from tutti.strings.viola import viola
    from tutti.strings.violin import cello, violin

    return {
        "violin": violin.grids,
        "violin torsion": violin.torsion_grids,
        "viola": viola.grids,
        "cello": cello.grids,
        "cello torsion": cello.torsion_grids,
        "bass": bass.grids,
    }


@pytest.mark.parametrize("name", list(_instrument_grids()))
def test_the_rust_grid_is_fd_build(name: str) -> None:
    engines.check_build()
    import tutti_engines

    calls = _captured(_instrument_grids()[name])
    assert len(calls) == 4, name
    for a, kw, g in calls:
        length, tension, rho, ei, t60, fs = a[:6]
        h_scale = a[6] if len(a) > 6 else kw.get("h_scale", 1.0)
        spec = {"length_m": length, "tension_n": tension, "rho_l": rho, "ei": ei, "t60": list(t60)}
        r = json.loads(tutti_engines.strings_grid(json.dumps(spec), float(fs), float(h_scale)))
        assert (r["n"], r["h"], r["b"]) == (g.n, g.h, g.b), name
        for op in ("a1", "a0"):
            m = getattr(g, op).tocsr()
            m.sort_indices()
            m.eliminate_zeros()
            ours = r[op]
            np.testing.assert_array_equal(ours["indptr"], m.indptr, err_msg=f"{name} {op}")
            np.testing.assert_array_equal(ours["indices"], m.indices, err_msg=f"{name} {op}")
            # the same arithmetic in the same order: bit for bit
            np.testing.assert_array_equal(ours["data"], m.data, err_msg=f"{name} {op}")
