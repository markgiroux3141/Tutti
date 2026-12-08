"""The blade's shell (tutti/woodwind/depth/reed_shell.py) against plate theory, invariants."""

import math

import numpy as np
import pytest

from tutti.woodwind.depth.reed_shell import Blade, Shell

A_M, B_M, T_M, E_PA, NU, RHO = 0.03, 0.015, 0.5e-3, 5e9, 0.3, 1000.0


def _plate(**kw) -> Blade:
    return Blade(
        length_m=A_M,
        tip_w_m=B_M,
        wire_w_m=B_M,
        a_tip_m=0.0,
        e_long_pa=E_PA,
        e_ratio=1.0,
        rho=RHO,
        nu_lt=NU,
        g_ratio=1 / (2 * (1 + NU)),
        thick_const_m=T_M,
        **kw,
    )


@pytest.fixture(scope="module")
def plate() -> Shell:
    return Shell(_plate(), nx=41, ny=21, flat=True, fixed_edges=("wire_ss", "rails", "tip"))


def test_plate_modes_are_leissas(plate):
    """A simply supported isotropic plate:
    f_mn = pi / 2 ((m / a)^2 + (n / b)^2) sqrt(D / (rho t))."""
    d = E_PA * T_M**3 / (12 * (1 - NU**2))
    ana = sorted(
        math.pi / 2 * ((m / A_M) ** 2 + (n / B_M) ** 2) * math.sqrt(d / (RHO * T_M))
        for m, n in ((1, 1), (2, 1), (3, 1), (1, 2))
    )
    fr, _ = plate.modes(4)
    assert np.allclose(fr, ana, rtol=0.02)


def test_plate_deflection_is_timoshenkos(plate):
    """Uniform pressure, b / a = 2: w_centre = 0.01013 q b^4 / D (Timoshenko & Woinowsky-Krieger
    Table 8, a the short side)."""
    d = E_PA * T_M**3 / (12 * (1 - NU**2))
    disp = plate.static(plate.pressure_load())
    ic = np.argmin(np.hypot(plate.pts[:, 0] - A_M / 2, plate.pts[:, 1]))
    assert disp[ic] == pytest.approx(-0.01013 * B_M**4 / d, rel=0.02)


def test_curved_shell_rigid_rotations_cost_nothing():
    """On a shallow shell w = th x, u = -th z0 (and w = th y, v = -th z0) are rigid rotations: no
    strain. A uniform rise and thickness, so the six-node membrane holds z0 exactly."""

    class Arch(Blade):
        def rise(self, x):
            return np.full(np.shape(x), 1e-3)

    bl = Arch(
        length_m=A_M,
        tip_w_m=B_M,
        wire_w_m=B_M,
        a_tip_m=1e-3,
        e_long_pa=E_PA,
        e_ratio=0.3,
        rho=RHO,
        thick_const_m=T_M,
    )
    sh = Shell(bl, nx=13, ny=9, fixed_edges=())
    mids = 0.5 * (sh.pts[sh.edges[:, 0]] + sh.pts[sh.edges[:, 1]])
    allp = np.vstack([sh.pts, mids])
    z0 = bl.z_mid(allp[:, 0], allp[:, 1])
    n1, nv = sh.n1, sh.nv
    bend = Shell(bl, nx=13, ny=9, fixed_edges=())  # the scale: a bending field's energy
    wq = np.zeros(sh.ndof)
    wq[:nv] = (sh.pts[:, 0] / A_M) ** 2 * 1e-4
    scale = wq @ (bend.K @ wq)
    for k in (0, 1):
        d = np.zeros(sh.ndof)
        d[:nv] = 1e-3 * sh.pts[:, k]
        normal = np.array([1.0, 0.0]) if k == 0 else np.array([0.0, 1.0])
        # the mid-edge slopes of w = th x (or y): n . grad w on each edge's normal
        tv = sh.pts[sh.edges[:, 1]] - sh.pts[sh.edges[:, 0]]
        nrm = np.column_stack([tv[:, 1], -tv[:, 0]]) / np.linalg.norm(tv, axis=1)[:, None]
        d[nv:n1] = 1e-3 * nrm @ normal
        d[(k + 1) * n1 : (k + 2) * n1] = -1e-3 * z0
        assert d @ (sh.K @ d) < 1e-9 * scale


def _selmer(**kw) -> Blade:
    """A Selmer-outline plastic blade (Grothe 2014 p. 62), the rig2 reed's order of magnitude."""
    return Blade(
        length_m=26.5e-3,
        tip_w_m=14.4e-3,
        wire_w_m=7.2e-3,
        a_tip_m=0.69e-3,
        e_long_pa=1.9e9,
        e_ratio=0.25,
        rho=950.0,
        thick_scale=1.07,
        rise_slope=(4.4e-3 - 1.6e-3) / 2 / 26.5e-3,
        **kw,
    )


@pytest.fixture(scope="module")
def pair():
    from tutti.woodwind.depth.reed_shell import Pair

    bl = _selmer()
    return Pair(Shell(bl, 11, 7), Shell(bl, 11, 7, anti=True, rails_tie=False))


def test_large_deflection_tangent_is_its_gradient(pair):
    """internal() is energy()'s gradient and its tangent internal()'s Jacobian (finite
    differences), and the tangent at rest is K."""
    sh = pair.sym
    rng = np.random.default_rng(0)
    d = np.zeros(sh.ndof)
    d[sh.free] = 2e-5 * rng.standard_normal(sh.free.size)
    f, kt = sh.internal(d)
    _, k0 = sh.internal(np.zeros(sh.ndof))
    assert abs(k0 - sh.K).max() < 1e-9 * abs(sh.K).max()
    dv = np.zeros(sh.ndof)
    dv[sh.free] = rng.standard_normal(sh.free.size) * 1e-6
    eps = 1e-3
    de = (sh.energy(d + eps * dv) - sh.energy(d - eps * dv)) / (2 * eps)
    assert de == pytest.approx(f @ dv, rel=1e-6)
    df = (sh.internal(d + eps * dv, False)[0] - sh.internal(d - eps * dv, False)[0]) / (2 * eps)
    assert np.allclose(df, kt @ dv, rtol=1e-5, atol=1e-8 * np.abs(df).max())


def test_lip_force_balances_the_blades(pair):
    """A lip pressed on one blade, no pressure: its force is what the blades push back (the sym
    part's reactions at the wire and the rails, summed over w at the vertices = the lip's force
    / 2, the same in the anti part), and it narrows the slit."""
    from tutti.woodwind.depth.reed_shell import Lip

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.3e-3
    st = pair.solve(np.zeros(pair.sym.ndof), [(lip, z)])
    s, a = pair.sym, pair.anti
    f_lip = st["lip_n"][0]
    assert f_lip > 0
    # the reactions on w at the held vertices: K d at the fixed dofs (vertex w rows)
    held_s = np.setdiff1d(np.arange(s.nv), s.free)
    held_a = np.setdiff1d(np.arange(a.nv), a.free)
    r_s = -(s.K @ st["ds"])[held_s].sum()
    r_a = -(a.K @ st["da"])[held_a].sum()
    assert r_s == pytest.approx(-0.5 * f_lip, rel=1e-6)
    assert r_a == pytest.approx(-0.5 * f_lip, rel=1e-6)
    assert st["h_m"] < 2 * 0.69e-3


def test_shell_reed_static_limit_and_pumping(pair):
    """ShellReed under a held dp settles on the linearised static state (Pair.solve's within the
    linearisation, small dp, no contact); its pumped volume's compliance is the static volume
    change per pascal; at rest its area is Pair's."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    sr = ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12)
    assert sr.area_rest == pytest.approx(sr.rest["slit_area_m2"], rel=1e-9)
    dp = 200.0
    fp = pair.sym.pressure_load()
    ref = pair.solve(dp * fp, [(lip, z)], sr.rest)
    vol = 0.0
    for _ in range(3000):
        area, u = sr.step(dp)
        vol -= u * sr.dt
    assert area == pytest.approx(ref["slit_area_m2"], rel=2e-3)
    v_static = float(pair.sym.volume_functional @ (ref["ds"] - sr.rest["ds"]))
    # the volume feels the cushion's patch, linearised here (Pair.solve's is unilateral): ~1 %
    assert vol == pytest.approx(v_static, rel=2e-2)
    assert sr.vol_compliance_m3_pa * dp == pytest.approx(vol, rel=1e-3)
    assert sr.lip_margin() == 0.0
