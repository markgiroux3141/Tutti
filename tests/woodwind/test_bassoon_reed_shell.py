"""The blade's shell (tutti/woodwind/depth/reed_shell.py) against plate theory, invariants."""

import math

import numpy as np
import pytest

from tutti.woodwind.depth.reed_shell import Blade, Shell

A_M, B_M, T_M, E_PA, NU, RHO = 0.03, 0.015, 0.5e-3, 5e9, 0.3, 1000.0


@pytest.fixture(autouse=True)
def _keep_bassoon_simulate(monkeypatch):
    """Importing scripts/woodwind/bassoon_shell_play (two tests here) installs the deep reed's
    simulate in bassoon_reed for the whole process: today's is put back after each test (2026-12-09:
    test_bassoon_reed.py run after this file failed 4 tests on the copy)."""
    from tutti.woodwind import bassoon_reed as br

    monkeypatch.setattr(br, "simulate", br.simulate)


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


def test_large_pair_at_small_load_is_linear(pair):
    """Pair.solve(large=True) under a small lip agrees with the linear solve, and its anti residual
    balances: the blades' own von Karman energies reduce to K d at small strain."""
    from tutti.woodwind.depth.reed_shell import Lip

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.01e-3
    lin = pair.solve(np.zeros(pair.sym.ndof), [(lip, z)])
    big = pair.solve(np.zeros(pair.sym.ndof), [(lip, z)], large=True)
    assert big["lip_n"][0] == pytest.approx(lin["lip_n"][0], rel=1e-3)
    assert big["h_m"] == pytest.approx(lin["h_m"], rel=1e-5)


def test_seam_band_geometry():
    """The seam: the default blade is unchanged; with a band the grid has rows at the band's
    distances from each rail, the inner face is continuous at the band's edge and rises from the
    rail at the band's slope, and the centre keeps the rise."""
    plain = _selmer()
    seam = _selmer(seam_m=0.5e-3, seam_slope=0.05)
    y = np.linspace(-7.2e-3, 7.2e-3, 9)
    assert np.allclose(plain.z_inner(0.0, y), 0.69e-3 * (1 - (y / 7.2e-3) ** 2))
    b = 7.2e-3
    e = 0.5e-3
    lo = seam.z_inner(0.0, np.array([b - e - 1e-9]))[0]
    hi = seam.z_inner(0.0, np.array([b - e + 1e-9]))[0]
    assert lo == pytest.approx(hi, rel=1e-5)
    assert lo == pytest.approx(0.05 * e, rel=1e-5)
    assert seam.z_inner(0.0, np.array([b - 1e-6]))[0] == pytest.approx(0.05 * 1e-6, rel=1e-3)
    assert seam.z_inner(0.0, np.array([0.0]))[0] == pytest.approx(0.69e-3)
    sh = Shell(seam, 9, 11, seam_rows=2)
    row0 = np.sort(sh.pts[sh.vx_i == 0, 1])
    assert np.allclose(row0[-3:], [b - e, b - e / 2, b])
    assert np.allclose(row0[:3], [-b, -b + e / 2, -b + e])
    assert sh.tip_centre == int(np.flatnonzero((sh.vx_i == 0) & (np.abs(sh.pts[:, 1]) < 1e-12))[0])


def test_seam_band_clamps_under_a_closing_load():
    """A shallow seam band (contact on the mid-plane) makes the slit stiffer to a closing pressure
    than the parabola to the rail; at rest (no contact) the two blades' modes barely differ."""
    from tutti.woodwind.depth.reed_shell import Pair

    def c0(bl):
        p = Pair(Shell(bl, 13, 11, seam_rows=2), Shell(bl, 13, 11, anti=True, rails_tie=False))
        f = p.sym.pressure_load()
        st = p.solve(200.0 * f, [])
        return (p.sym.slit_area(np.zeros(p.sym.ndof)) - st["slit_area_m2"]) / 200.0, p.sym

    c_plain, s_plain = c0(_selmer())
    # the band's slope under the edge's rotation at 200 Pa (~0.004): it engages
    c_seam, s_seam = c0(_selmer(seam_m=0.6e-3, seam_slope=0.001))
    assert c_seam < 0.8 * c_plain
    assert s_seam.modes(1)[0][0] == pytest.approx(s_plain.modes(1)[0][0], rel=0.1)


def test_shell_reed_band_contact_static_limit():
    """With a seam and band_contact, the lipped rest (its band in contact) stays put at dp = 0, and
    a held dp settles on Pair.solve's state with the band's contact."""
    from tutti.woodwind.depth.reed_shell import Lip, Pair
    from tutti.woodwind.depth.shell_reed import ShellReed

    bl = _selmer(seam_m=0.6e-3, seam_slope=0.02)
    p = Pair(Shell(bl, 11, 11, seam_rows=2), Shell(bl, 11, 11, anti=True, rails_tie=False))
    lip = Lip(10.75e-3, 6.5e-3, 1e9)
    z = p.sym.lip_touch(lip) - 0.4e-3
    sr = ShellReed(p, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12, band_contact=True,
                   k_contact_n_m=1e7)  # fmt: skip
    assert sr.rest["act"].sum() > 0  # the band touches at rest
    for _ in range(2000):
        area, _ = sr.step(0.0)
    assert area == pytest.approx(sr.area_rest, rel=5e-3)
    dp = 1500.0
    ref = p.solve(dp * p.sym.pressure_load(), [(lip, z)], sr.rest)
    for _ in range(6000):
        area, _ = sr.step(dp)
    assert area == pytest.approx(ref["slit_area_m2"], rel=2e-2)


def test_quasi_static_modes_keep_the_statics_and_stop_the_chatter():
    """The reduced modes above 20 kHz held quasi-static: the same static limit with the band in
    contact, the response below 5 kHz unchanged, and a sudden pressure no longer sets the band's
    contacts flipping every step (Newmark's undamped ringing at Nyquist)."""
    from tutti.woodwind.depth.reed_shell import Lip, Pair
    from tutti.woodwind.depth.shell_reed import ShellReed

    bl = _selmer(seam_m=0.6e-3, seam_slope=0.02)
    p = Pair(Shell(bl, 11, 11, seam_rows=2), Shell(bl, 11, 11, anti=True, rails_tie=False))
    lip = Lip(10.75e-3, 6.5e-3, 1e9)
    z = p.sym.lip_touch(lip) - 0.4e-3
    kw = {"eta": 1 / 4.3, "n_modes": 12, "band_contact": True, "k_contact_n_m": 1e7}
    full = ShellReed(p, [(lip, z)], 1 / 96000, **kw)
    qs = ShellReed(p, [(lip, z)], 1 / 96000, quasi_static_hz=2e4, **kw)
    assert qs._qs.any()
    f = np.array([0.0, 1000.0, 3000.0])
    np.testing.assert_allclose(qs.area_response(f), full.area_response(f), rtol=1e-2)
    dp = 1500.0
    ref = p.solve(dp * p.sym.pressure_load(), [(lip, z)], qs.rest)
    nt = qs.n_tip_c
    churn = {}
    for name, sr in (("full", full), ("qs", qs)):
        n = 0
        for _ in range(4000):
            before = sr.active[nt:].copy()
            area, _ = sr.step(dp)
            n += int(np.sum(before != sr.active[nt:]))
        churn[name] = n / 4000
        if name == "qs":
            assert area == pytest.approx(ref["slit_area_m2"], rel=2e-2)
    assert churn["qs"] < 0.1 * max(churn["full"], 1e-9) or churn["qs"] < 0.01


def test_unequal_pair_of_equal_blades_is_the_pair(pair):
    """reed_shell.unequal_pair with both blades the same is today's Pair: the rest under a lip and
    the played reed's modes, exactly."""
    from tutti.woodwind.depth.reed_shell import Lip, unequal_pair
    from tutti.woodwind.depth.shell_reed import ShellReed

    bl = pair.sym.blade
    eq = unequal_pair(bl, bl, 11, 7, rails_tie=False)
    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    f0 = np.zeros(pair.sym.ndof)
    a, b = pair.solve(f0, [(lip, z)]), eq.solve(f0, [(lip, z)])
    assert a["h_m"] == b["h_m"] and np.array_equal(a["da"], b["da"])
    kw = {"eta": 1 / 4.3, "n_modes": 12}
    ra, rb = (ShellReed(p, [(lip, z)], 1 / 96000, **kw) for p in (pair, eq))
    assert np.array_equal(ra.omega, rb.omega)


def test_twisted_pair_is_both_blades_energies():
    """A twisted pair (the lower blade the upper one mirrored, Ewell's lopsided field): Pair's
    half energy in (d_sym, d_anti) is half the two blades' own energies at w_L = d_s + d_a,
    w_U = d_s - d_a, and the mirror reads the field at -y."""
    import dataclasses

    from tutti.woodwind.depth.reed_shell import unequal_pair

    up = _selmer()
    lo = dataclasses.replace(up, mirror=True)
    x, y = np.full(3, 2e-3), np.array([-5e-3, 0.0, 4e-3])
    assert np.allclose(lo.thickness(x, y), up.thickness(x, -y), rtol=1e-12)
    assert abs(up.thickness(x[:1], y[:1])[0] - up.thickness(x[:1], -y[:1])[0]) > 1e-6
    tw = unequal_pair(lo, up, 11, 7, rails_tie=False)
    s_l, s_u = Shell(lo, 11, 7), Shell(up, 11, 7)
    assert abs(tw.k_sa).max() > 1e-3 * abs(tw.sym.K).max()
    rng = np.random.default_rng(1)
    ds, da = (1e-5 * rng.standard_normal(tw.sym.ndof) for _ in range(2))
    for k, kl, ku, ksa in ((tw.sym.K, s_l.K, s_u.K, tw.k_sa), (tw.sym.M, s_l.M, s_u.M, tw.m_sa)):
        half = 0.5 * (ds @ (k @ ds) + da @ (k @ da)) + ds @ (ksa @ da)
        blades = 0.25 * ((ds + da) @ (kl @ (ds + da)) + (ds - da) @ (ku @ (ds - da)))
        assert half == pytest.approx(blades, rel=1e-10)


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


def test_overbite_lips_reach_their_forces(pair):
    """The overbite (scripts/woodwind/bassoon_shell_play.overbite_lips): the lower lip at 10.75 mm
    and the upper one 4 mm further back on the other blade, each pressed to its own force."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "woodwind"))
    import bassoon_shell_play as sp

    lips = sp.overbite_lips(pair, 2.0, 0.8, 10.75e-3, 14.75e-3, 1e8)
    assert [lp.side for lp, _ in lips] == [1, -1]
    st = pair.solve(np.zeros(pair.sym.ndof), lips)
    assert st["lip_n"][0] == pytest.approx(2.0, rel=4e-3)
    assert st["lip_n"][1] == pytest.approx(0.8, rel=4e-3)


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


def test_substeps_are_the_reed_at_a_finer_step(pair):
    """ShellReed.substeps n at dt is the reed at dt / n stepped n times per dt with dp held: the
    same last area and the mean pumped flow, bit for bit (LEDGER B-169: the contact needs it)."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    kw = {"eta": 1 / 4.3, "n_modes": 12}
    two = ShellReed(pair, [(lip, z)], 1 / 48000, substeps=2, **kw)
    fine = ShellReed(pair, [(lip, z)], 1 / 96000, **kw)
    assert two.h == fine.dt
    rng = np.random.default_rng(3)
    for dp in 3000.0 * rng.random(400):  # into contact and out
        a2, s2 = two.step(dp)
        _, sa = fine.step(dp)
        af, sb = fine.step(dp)
        assert a2 == af and s2 == 0.5 * (sa + sb)


def test_shell_reed_builds_the_same_reed_every_time(pair, plate):
    """ARPACK's start vector is fixed (its default is random): the reduced basis, and so a played
    note, is the same bit for bit build after build (2026-12-09: unfixed, the same D3 ff run twice
    gave a shut share 0.061 / 0.057, and G2 played in another state)."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    a, b = (ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12) for _ in range(2))
    assert np.array_equal(a.phi_s, b.phi_s) and np.array_equal(a.omega, b.omega)
    (fa, va), (fb, vb) = plate.modes(4), plate.modes(4)
    assert np.array_equal(fa, fb) and np.array_equal(va, vb)


def test_lip_body_static_is_the_lip_on_its_spring(pair):
    """A lip with a body (ShellReed.lip_body): under a held dp the body settles where its spring
    carries the lip's force change, so the slit is Pair.solve's with the rigid lip moved by
    u = (F - F_rest) / k (a fixed point); the frequency response at 0 Hz says the same."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    k_b = 2e4
    sr = ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12, lip_body=(2e-3, k_b, 13.0))
    dp = 200.0
    fp = pair.sym.pressure_load()
    f0 = sr.rest["lip_n"][0]
    u, st = 0.0, sr.rest
    for _ in range(60):
        st = pair.solve(dp * fp, [(lip, z + u)], st)
        u = (st["lip_n"][0] - f0) / k_b
    for _ in range(6000):
        area, _ = sr.step(dp)
    assert sr.u[0] == pytest.approx(u, rel=2e-2)
    assert area == pytest.approx(st["slit_area_m2"], rel=2e-3)
    a0 = abs(sr.area_response(np.array([0.0]))[0])
    assert a0 * dp == pytest.approx(sr.area_rest - area, rel=1e-2)


def test_lip_press_moves_the_body_on_its_spring(pair):
    """The player's press while playing (ShellReed.set_lip_press): the body's base pushed toward
    the blade by p settles where k_b (u + p) carries the lip's force change, the slit Pair.solve's
    with the rigid lip at z + u. A spring changed while playing (set_lip_body) the same with its
    new k_b. A zero press steps bit for bit as no press."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    k_b = 2e4
    mk = lambda: ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12,  # noqa: E731
                           lip_body=(2e-3, k_b, 13.0))  # fmt: skip
    a = mk()
    free = [a.step(150.0) for _ in range(300)]
    a.reset()
    a.set_lip_press(0.0)
    assert [a.step(150.0) for _ in range(300)] == free
    f0 = a.rest["lip_n"][0]
    for k_now, press in ((k_b, 20e-6), (3 * k_b, 10e-6)):
        sr = mk()
        sr.set_lip_press(press)
        if k_now != k_b:
            sr.set_lip_body(k_b=k_now)
        u, st = 0.0, sr.rest
        for _ in range(80):
            st = pair.solve(np.zeros(pair.sym.ndof), [(lip, z + u)], st)
            u = (st["lip_n"][0] - f0) / k_now - press
        for _ in range(8000):
            area, _ = sr.step(0.0)
        assert sr.u[0] == pytest.approx(u, rel=2e-2)
        assert area == pytest.approx(st["slit_area_m2"], rel=2e-3)
        assert area < a.area_rest  # pressed: the slit narrower


def test_rig_reed_takes_the_reed_walks_knobs():
    """The reed walk's structure (scripts/woodwind/bassoon_reed_walk.py): the grain's anisotropy and
    the tip opening reach the blade; without them the rig's reed is today's."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "woodwind"))
    import bassoon_shell_play as sp

    base, r = sp.rig_reed()
    assert base.sym.blade.e_ratio == r["ratio"]
    pair, _ = sp.rig_reed(var={"e_ratio": 0.03, "a_tip_mm": 0.6})
    assert pair.sym.blade.e_ratio == 0.03 and pair.anti.blade.e_ratio == 0.03
    assert pair.sym.blade.a_tip_m == pytest.approx(0.6e-3)
    assert pair.sym.blade.a_tip_m != base.sym.blade.a_tip_m


def test_lip_loss_damps_the_lipped_modes(pair):
    """The lips' tissue loss (ShellReed.lip_loss): 0 is today's reed; a loss adds damping to each
    mode in proportion to the cushion's share of its stiffness (never more than lip_loss x omega,
    nothing to a mode the lip doesn't strain), keeps the static response, and flattens the reed's
    own resonance in the slit's response."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    mk = lambda loss: ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12,  # noqa: E731
                                lip_loss=loss)  # fmt: skip
    a, b = mk(0.0), mk(2.0)
    np.testing.assert_array_equal(a.c, a.eta * a.omega)
    extra = b.c - b.eta * b.omega
    assert np.all(extra >= 0) and np.all(extra <= 2.0 * b.omega * (1 + 1e-9))
    assert extra.max() > 0.05 * b.omega[np.argmax(extra)]
    f = np.array([1.0, 200.0, 1000.0, 2000.0, 3000.0])
    ra, rb = np.abs(a.area_response(f)), np.abs(b.area_response(f))
    assert rb[0] == pytest.approx(ra[0], rel=1e-6)  # static: damping changes nothing
    assert (rb[1:] / rb[0]).max() < (ra[1:] / ra[0]).max()  # the resonance's rise taken down


def test_lip_body_rigid_limit(pair):
    """A body too heavy and stiff to move is the rig's rigid lip."""
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    rigid = ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12)
    heavy = ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12,
                      lip_body=(10.0, 1e12, 0.0))  # fmt: skip
    f = np.array([0.0, 500.0, 1500.0])
    np.testing.assert_allclose(heavy.area_response(f), rigid.area_response(f), rtol=1e-3)
    for _ in range(500):
        a_r, _ = rigid.step(300.0)
        a_h, _ = heavy.step(300.0)
    assert a_h == pytest.approx(a_r, rel=1e-3)


def _film_reed(pair, **kw):
    from tutti.woodwind.depth.reed_shell import Lip
    from tutti.woodwind.depth.shell_reed import ShellReed

    lip = Lip(10.75e-3, 6.5e-3, 1e8)
    z = pair.sym.lip_touch(lip) - 0.2e-3
    return ShellReed(pair, [(lip, z)], 1 / 96000, eta=1 / 4.3, n_modes=12, film_rows=3, **kw)


def test_film_inviscid_limit_is_bernoulli_at_the_tip(pair):
    """With no viscosity the film's flow is Bernoulli's through the tip's area and its pressure
    on the blades is nil."""
    sr = _film_reed(pair, film_mu_pa_s=1e-12, film_squeeze=False)
    dp = 1000.0
    q, d = sr.film_flow(dp, 0.0, 0.0)
    # (the rails' strips touch: the film keeps them at the roughness gap, +0.02 % of the area)
    assert q == pytest.approx(sr.area_rest * np.sqrt(2 * dp / sr.film_rho), rel=1e-3)
    assert d == pytest.approx(dp, abs=1e-6)
    assert np.abs(sr.film_e[:, 1:-1]).max() < 1e-6 * dp  # the open strips (the rails touch)


def test_film_viscous_limit_is_reynolds(pair):
    """Very viscous: each strip's flow is dp over the channel's resistance, 12 mu / w int dx / h^3
    (here integrated numerically on the gap interpolated linearly between rows), and the film's
    pressure at the tip is the whole drop."""
    mu = 10.0
    sr = _film_reed(pair, film_mu_pa_s=mu, film_squeeze=False)
    dp = 500.0
    q, _ = sr.film_flow(dp, 0.0, 0.0)
    h = 2 * sr.f_g0
    ref = 0.0
    for j in range(h.shape[1]):
        r = 0.0
        for k in range(h.shape[0] - 1):
            t = np.linspace(0, 1, 4001)
            hx = h[k, j] + t * (h[k + 1, j] - h[k, j])
            hx = np.maximum(hx, sr.film_h_floor_m)  # (where the blades touch: the roughness)
            r += 12 * mu / sr.f_wseg[k, j] * np.trapezoid(1 / hx**3, t * sr.f_dx[k, 0])
        ref += dp / r
    assert q == pytest.approx(ref, rel=1e-3)
    assert sr.film_e[0].max() == pytest.approx(dp, rel=1e-2)


def test_film_holds_the_blades_open_and_its_squeeze_is_stable(pair):
    """Under a held drop the viscous film's pressure on the inner faces leaves the slit wider than
    the bare reed's; with the squeeze on, a viscosity x 1e5 steps stably to the same rest (the
    squeeze acts only while the blades move)."""
    dp = 400.0
    bare = _film_reed(pair, film_mu_pa_s=1e-12, film_squeeze=False)
    held = _film_reed(pair, film_mu_pa_s=1.8, film_squeeze=False)
    sq = _film_reed(pair, film_mu_pa_s=1.8, film_squeeze=True)
    out = {}
    for name, sr in (("bare", bare), ("held", held), ("sq", sq)):
        d = 0.0
        for _ in range(8000):
            area, _ = sr.step(d)
            _, d = sr.film_flow(dp, 0.0, 0.0)
        assert np.isfinite(area)
        out[name] = area
    assert out["held"] > out["bare"] * 1.02
    assert out["sq"] == pytest.approx(out["held"], rel=1e-3)
