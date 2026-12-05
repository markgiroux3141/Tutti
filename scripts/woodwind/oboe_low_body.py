"""The low register's body (docs/woodwind/OBOE_TOP_HANDOFF.md, step 1): the engine's tube against
its own frequency domain, against measured oboes, and a loss audit. Probes only: nothing here
changes the instrument. Results in ``reports/woodwind/oboe/low_body/``.

    uv run python scripts/woodwind/oboe_low_body.py td       # time vs frequency domain, 0-8 kHz
    uv run python scripts/woodwind/oboe_low_body.py fig7     # Almeida 2016 Fig. 7, the variants
    uv run python scripts/woodwind/oboe_low_body.py audit    # which loss term takes the peaks down

The time-domain probe is ``double_reed.simulate``'s tube, line for line (the bore's cells and their
wall losses, the holes' masses, chimney losses and radiation, the bell), with the reed replaced by a
volume-velocity impulse at the staple's top's node: Z_in = P_0 / U. Small amplitude, so the holes'
jet loss (U |U|) is negligible.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from contextlib import contextmanager
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "low_body"
FS = air.FS_SIM
NL = chr(10)
LOW = ("A#3", "B3", "C4", "C#4", "D4", "D#4", "E4", "F4")
CONTROLS = ("G4", "C5")


def main_geo():
    return od.main_oboe_from(json.loads(od.MAIN_CONFIG.read_text(encoding="utf-8")))


def pressed_of(geo, note: str) -> np.ndarray:
    return np.asarray(geo.keys().fingering(ob.midi_of(note)), dtype=float)


def z_c0(geo) -> float:
    """The characteristic impedance at the reed's tip (the bore's first node)."""
    r0 = float(geo.bore().radius(np.array([0.0]))[0])
    return air.RHO * air.C / (math.pi * r0 * r0)


# --- the time domain -----------------------------------------------------------------------------


def td_impedance(geo, pressed: np.ndarray, seconds: float = 1.0, amp: float = 1e-9):
    """(f_hz, Z_in) from an impulse at the staple's top through ``double_reed.simulate``'s tube."""
    bore = geo.bore()
    C, RHO, COURANT = dr.C, dr.RHO, dr.COURANT
    dt = 1.0 / FS
    dx = C * dt / COURANT
    n_cells = int(bore.length_m / dx)
    extra = bore.length_m - n_cells * dx
    nn = n_cells + 1
    x_node = np.arange(nn) * dx
    r_node = bore.radius(x_node)
    r_half = bore.radius(x_node[:-1] + dx / 2)
    s_node = math.pi * r_node**2
    s_half = math.pi * r_half**2
    vol = s_node * dx
    vol[0] /= 2
    vol[-1] /= 2
    vol[0] += geo.reed().volume_m3
    nh = len(bore.hole_x_m)
    b = np.asarray(bore.hole_b_m)
    t = np.asarray(bore.hole_t_m)
    hole_s = math.pi * b * b
    pos = np.asarray(bore.hole_x_m) / dx
    j = np.floor(pos).astype(int)
    a = pos - j
    w_hole = np.zeros((nn, nh))
    w_hole[j, np.arange(nh)] += 1 - a
    w_hole[j + 1, np.arange(nh)] += a
    vol += w_hole @ (hole_s * t)
    kp = dt * RHO * C * C / vol
    kp_in = kp[1:-1]
    w_inj = kp[:, None] * w_hole
    w_t = np.ascontiguousarray(w_hole.T)
    heights = dr.hole_heights(geo.keys(), pressed[None, :])[0]
    ah = np.maximum(dr.hole_area(heights, b), 1e-14)
    l_in = RHO * (t + dr.HOLE_INNER_CORR * b) / hole_s
    l_out = RHO * dr.HOLE_OUTER_CORR * b / ah
    k_hole = dr.HOLE_LOSS * RHO / (2 * ah * ah)
    g_rad = 1.0 / (ah / (RHO * C) + dt / l_out)
    visc = dr.HOLE_VISCOUS if geo.hole_viscous is None else geo.hole_viscous
    if visc:
        r0_h, rk_h = dr.hole_loss_terms(l_in, b, visc)
        r_visc = r0_h + rk_h.sum(axis=0)
        km_h = np.array([[1 - math.exp(-2 * math.pi * fk * dt)] for fk in dr.LOSS_CORNERS_HZ])
        mh = np.zeros((len(dr.LOSS_CORNERS_HZ), nh))
    z_half = RHO * C / s_half
    scale = dr.LOSS_REF_RADIUS_M / r_half
    alpha0, alpha_k = od.loss_terms()
    a0 = COURANT * alpha0 * dx * scale
    c0 = (1 - a0) / (1 + a0)
    c1 = COURANT / (z_half * (1 + a0))
    km = np.array([[1 - math.exp(-2 * math.pi * fk * dt)] for fk in dr.LOSS_CORNERS_HZ])
    c2 = 2 * COURANT * dx * alpha_k[:, None] * scale[None, :] / (1 + a0)[None, :]
    r_end = float(r_node[-1])
    s_end = math.pi * r_end**2
    l_bell = RHO * (0.61 * r_end + extra) / s_end
    r_bell = RHO * C / s_end
    beta = dt / (2 * l_bell)
    kpn = kp[-1]
    den_n = 1 + kpn * beta / 2 + kpn / r_bell
    kp0 = float(kp[0])
    n = int(seconds * FS)
    p = np.zeros(nn)
    q = np.zeros(nn - 1)
    m = np.zeros((len(dr.LOSS_CORNERS_HZ), nn - 1))
    u = np.zeros(nh)
    phi_o = np.zeros(nh)
    u_bell = 0.0
    u_in = np.zeros(n)
    u_in[0] = amp
    out_p = np.zeros(n)
    for i in range(n):
        dq = q - m
        m += km * dq
        q *= c0
        q -= c1 * (p[1:] - p[:-1])
        q -= (c2 * dq).sum(axis=0)
        ph = w_t @ p
        if visc:
            u = (l_in * u / dt + ph + g_rad * phi_o / l_out + (rk_h * mh).sum(axis=0)) / (
                l_in / dt + k_hole * np.abs(u) + g_rad + r_visc
            )
            mh += km_h * (u - mh)
        else:
            u = (l_in * u / dt + ph + g_rad * phi_o / l_out) / (
                l_in / dt + k_hole * np.abs(u) + g_rad
            )
        phi_o += dt * g_rad * (u - phi_o / l_out)
        p[1:-1] -= kp_in * (q[1:] - q[:-1])
        p -= w_inj @ u
        pn0 = p[-1]
        pn1 = (pn0 + kpn * (q[-1] - u_bell - beta * pn0 / 2)) / den_n
        u_bell = u_bell + beta * (pn0 + pn1)
        p[-1] = pn1
        p[0] = p[0] + kp0 * (u_in[i] - q[0])
        out_p[i] = p[0]
    f = np.fft.rfftfreq(n, dt)
    z = np.fft.rfft(out_p) / np.fft.rfft(u_in)
    return f, z


@contextmanager
def losses(wall_x: float = 1.0, hole_visc_x: float = 1.0):
    """The walls' loss (``loss_terms``, both domains) and the chimneys' viscous loss scaled."""
    keep_lt, keep_hv = od.loss_terms, dr.HOLE_VISCOUS
    a0, ak = keep_lt()
    od.loss_terms = lambda: (a0 * wall_x, ak * wall_x)
    dr.HOLE_VISCOUS = keep_hv * hole_visc_x
    try:
        yield
    finally:
        od.loss_terms, dr.HOLE_VISCOUS = keep_lt, keep_hv


def fd_impedance(geo, pressed: np.ndarray, f_hz: np.ndarray) -> np.ndarray:
    return od.input_impedance(geo, f_hz, pressed[None, :])[0]


def peaks(f: np.ndarray, zdb: np.ndarray, fmin: float = 150.0, prom: float = 2.0) -> list:
    from scipy.signal import find_peaks

    pk, _ = find_peaks(zdb, prominence=prom)
    return [(round(float(f[i]), 1), round(float(zdb[i]), 2)) for i in pk if f[i] > fmin]


def _td_job(note: str) -> dict:
    geo = main_geo()
    pr = pressed_of(geo, note)
    f, ztd = td_impedance(geo, pr)
    sel = (f > 100) & (f <= 8000)
    f, ztd = f[sel], ztd[sel]
    zfd = fd_impedance(geo, pr, f)
    zc = z_c0(geo)
    dtd, dfd = 20 * np.log10(np.abs(ztd) / zc), 20 * np.log10(np.abs(zfd) / zc)
    pt, pf = peaks(f, dtd), peaks(f, dfd)
    pairs = []
    for fp, hp in pf:
        k = int(np.argmin([abs(x[0] - fp) for x in pt])) if pt else None
        if k is not None and abs(pt[k][0] - fp) < 0.03 * fp:
            pairs.append(
                {
                    "f_fd": fp,
                    "db_fd": hp,
                    "f_td": pt[k][0],
                    "db_td": pt[k][1],
                    "cents": round(1200 * math.log2(pt[k][0] / fp), 1),
                    "d_db": round(pt[k][1] - hp, 2),
                }
            )
    bands = {}
    for lo, hi in ((100, 1500), (1500, 3000), (3000, 5000), (5000, 8000)):
        s = (f >= lo) & (f < hi)
        bands[f"{lo}-{hi}"] = round(float(np.sqrt(np.mean((dtd[s] - dfd[s]) ** 2))), 2)
    return {"note": note, "pairs": pairs, "rms_db": bands, "f": f, "td": dtd, "fd": dfd}


def td(a) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    notes = list(LOW + CONTROLS)
    with Pool(min(a.workers, len(notes))) as pool:
        rows = pool.map(_td_job, notes)
    fig, axs = plt.subplots(len(notes) // 2, 2, figsize=(15, 2.6 * len(notes) // 2), sharex=True)
    for ax, r in zip(axs.flat, rows, strict=True):
        ax.plot(r["f"], r["fd"], "k", lw=1.2, label="frequency domain (input_impedance)")
        ax.plot(r["f"], r["td"], "r--", lw=0.9, label="time domain (the engine)")
        ax.set_title(r["note"])
        ax.set_ylim(-35, 30)
        ax.grid(alpha=0.3)
        print(
            f"{r['note']:4s} rms td-fd {r['rms_db']}  peaks: "
            + ", ".join(
                f"{p['f_fd']:.0f} {p['db_fd']:+.1f} ({p['d_db']:+.2f} dB {p['cents']:+.1f} c)"
                for p in r["pairs"][:8]
            )
        )
    axs[0, 0].legend(fontsize=8)
    for ax in axs[-1]:
        ax.set_xlabel("Hz")
    fig.supylabel("|Z_in| dB re Z_c at the reed's tip")
    fig.tight_layout()
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "td_vs_fd.png", dpi=100)
    keep = [{k: v for k, v in r.items() if k not in ("f", "td", "fd")} for r in rows]
    (OUT / "td_vs_fd.json").write_text(
        json.dumps(keep, indent=1) + NL, encoding="utf-8", newline=NL
    )


# --- against Almeida 2016 Fig. 7, and the loss audit ---------------------------------------------

FIG7_CSV = ROOT / "data" / "datasheets" / "almeida_2016_fig7.csv"
# The variants, each inside a physical range (the README sources them). wall: x the walls'
# visco-thermal loss (smooth-wall theory = 1); visc: x the chimneys' viscous loss (wide-tube theory
# = 1); outer: the holes' outer end correction (x b; 0.7 today); cell_r: none.
VARIANTS = {
    "today": {},
    "wall x1.5": {"wall": 1.5},
    "wall x2": {"wall": 2.0},
    "wall x3": {"wall": 3.0},
    "chimney visc x2": {"visc": 2.0},
    "chimney visc x4": {"visc": 4.0},
    "outer corr 0.6": {"outer": 0.6},
    "outer corr 0.85": {"outer": 0.85},
    "wall x2 + visc x2": {"wall": 2.0, "visc": 2.0},
}


def fd_z(bore, area: np.ndarray, f: np.ndarray, reed_volume_m3: float, v: dict) -> np.ndarray:
    """``fable.reeds.tube_impedance`` (the engines' grid, linear) with a variant's knobs."""
    from tutti.woodwind.fable import reeds as fr

    keep = air.HOLE_OUTER_CORR
    air.HOLE_OUTER_CORR = v.get("outer", keep)
    try:
        return fr.tube_impedance(
            bore,
            area,
            2j * math.pi * f,
            reed_volume_m3,
            hole_viscous=dr.HOLE_VISCOUS * v.get("visc", 1.0),
            wall_scale=v.get("wall", 1.0),
        )
    finally:
        air.HOLE_OUTER_CORR = keep


def _band_peaks(pk: list, lo: float, hi: float) -> list:
    return [x for x in pk if lo <= x[0] < hi]


def fig7_rows(geo) -> dict:
    from oboe_darkness import _cut_at

    pts = np.loadtxt(FIG7_CSV, delimiter=",", skiprows=1)
    keys = geo.keys()
    h = dr.hole_heights(keys, np.zeros((1, keys.n_controls)))[0]
    area = air.hole_area(h[None, :], np.asarray(geo.hole_b_m))[0]
    bore, r0 = _cut_at(geo.bore(), ob.STAPLE_AT_M + 1e-4)
    zc = air.RHO * air.C / (math.pi * r0 * r0)
    f = np.linspace(100.0, 4000.0, 3901)
    fm = np.arange(320.0, 3990.0, 2.0)
    zm = np.interp(fm, pts[:, 0], pts[:, 1])
    res = {"measured": {"peaks": peaks(fm, zm, 300.0, 3.0), "f": fm, "db": zm}}
    for name, v in VARIANTS.items():
        zdb = 20 * np.log10(np.abs(fd_z(bore, area, f, 0.0, v)) / zc)
        res[name] = {"peaks": peaks(f, zdb, 300.0, 3.0), "f": f, "db": zdb}
    return res


def fig7(a) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    res = fig7_rows(main_geo())
    summary = {}
    for name, r in res.items():
        pk = r["peaks"]
        first = pk[0] if pk else None
        hi = _band_peaks(pk, 1400.0, 2700.0)
        summary[name] = {
            "first": first,
            "1.4-2.7 kHz": hi,
            "mean_1.4-2.7_db": round(float(np.mean([x[1] for x in hi])), 2) if hi else None,
        }
        print(f"{name:20s} first {first}  1.4-2.7 kHz {hi}")
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(
        res["measured"]["f"],
        res["measured"]["db"],
        color="tab:blue",
        lw=2,
        label="Almeida 2016 Fig. 7, measured (YOB-441)",
    )
    for name, st in (
        ("today", "k-"),
        ("wall x2", "r--"),
        ("chimney visc x4", "g:"),
        ("wall x2 + visc x2", "m-."),
    ):
        ax.plot(res[name]["f"], res[name]["db"], st, lw=1.1, label=f"model: {name}")
    ax.set_xlim(200, 4000)
    ax.set_ylim(-40, 25)
    ax.grid(alpha=0.3)
    ax.set_xlabel("Hz")
    ax.set_ylabel("|Z_in| dB re Z_c at the staple's top")
    ax.set_title(
        "Every key released, reed off (the measured line has gaps where the paper's "
        "simulated line covers it)"
    )
    ax.legend(fontsize=8)
    fig.tight_layout()
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "fig7_variants.png", dpi=100)
    (OUT / "fig7_variants.json").write_text(
        json.dumps(summary, indent=1) + NL, encoding="utf-8", newline=NL
    )


def low_rows(geo, notes) -> dict:
    """Per note and variant at the reed's tip (the playing plane): the peaks, the first peak, f2/f1,
    and the mean height of the peaks in 1.5-4 kHz."""
    bore = geo.bore()
    zc = z_c0(geo)
    f = np.linspace(100.0, 6000.0, 5901)
    out = {}
    for note in notes:
        pr = pressed_of(geo, note)
        h = dr.hole_heights(geo.keys(), pr[None, :])[0]
        area = air.hole_area(h[None, :], np.asarray(geo.hole_b_m))[0]
        for name, v in VARIANTS.items():
            zdb = 20 * np.log10(np.abs(fd_z(bore, area, f, geo.reed().volume_m3, v)) / zc)
            pk = peaks(f, zdb, 150.0, 2.0)
            hi = _band_peaks(pk, 1500.0, 4000.0)
            out[(note, name)] = {
                "first": pk[0],
                "f2_f1": round(pk[1][0] / pk[0][0], 4),
                "mean_1.5-4k_db": round(float(np.mean([x[1] for x in hi])), 2) if hi else None,
                "max_1.5-4k_db": round(max(x[1] for x in hi), 2) if hi else None,
            }
    return out


def audit(a) -> None:
    geo = main_geo()
    res = low_rows(geo, list(LOW + CONTROLS))
    rows = []
    for note in LOW + CONTROLS:
        t = res[(note, "today")]
        line = [
            f"{note:4s} today first {t['first'][0]:.0f} Hz {t['first'][1]:+.1f} "
            f"f2/f1 {t['f2_f1']:.4f} "
            f"1.5-4k mean {t['mean_1.5-4k_db']:+.1f} max {t['max_1.5-4k_db']:+.1f}"
        ]
        for name in VARIANTS:
            if name == "today":
                continue
            r = res[(note, name)]
            line.append(
                f"    {name:18s} first {r['first'][1] - t['first'][1]:+.2f} dB "
                f"{1200 * math.log2(r['first'][0] / t['first'][0]):+.1f} c  "
                f"f2/f1 {r['f2_f1']:.4f}  "
                f"1.5-4k mean {r['mean_1.5-4k_db'] - t['mean_1.5-4k_db']:+.2f} dB"
            )
            rows.append({"note": note, "variant": name} | r)
        rows.append({"note": note, "variant": "today"} | t)
        print(NL.join(line))
    (OUT / "audit.json").write_text(json.dumps(rows, indent=1) + NL, encoding="utf-8", newline=NL)


# --- Plitnik & Strong 1979: the Strasser's measured impedance, the low fingerings ----------------

PS_PDF = ROOT / "cache" / "woodwind" / "sources" / "oboe" / "plitnik_strong_1979_jasa65_816.pdf"
PS_CSV = ROOT / "data" / "datasheets" / "plitnik_strong_1979_measured.csv"
# The measured (upper) panels: (note, page, half, the 50 dB line's row, the 0 dB line's row) at 4x,
# rows found by scanning for the frames' long lines (refined below).
PS_PANELS = (
    ("B3", 7, "L", 180, 766),
    ("C4", 7, "L", 1605, 2205),
    ("D4", 7, "R", 182, 782),
    ("E4", 7, "R", 1599, 2194),
    ("F4", 8, "L", 176, 777),
    ("G4", 8, "L", 1598, 2184),
)


def _deskewed(dark: np.ndarray, c0: int, c1: int, y50: int, y0: int):
    """The panel's crop (with margins) rotated so that its frame's top line is level; returns the
    crop and the row offset of the crop."""
    from scipy import ndimage

    r0 = max(0, y50 - 60)
    crop = dark[r0 : y0 + 60, c0:c1]

    def top_slope(img) -> float:
        # the frame's top line: in its middle 80 %, the first dark pixel near the hint row
        runs = np.flatnonzero(img[30:90].sum(axis=0) > 0)
        if runs.size < 50:
            return 0.0
        lo_c, hi_c = runs.min(), runs.max()
        xs, ys = [], []
        for x in range(lo_c + (hi_c - lo_c) // 10, hi_c - (hi_c - lo_c) // 10, 4):
            hit = np.flatnonzero(img[30:90, x])
            if hit.size:
                xs.append(x)
                ys.append(hit.min())
        return float(np.polyfit(xs, ys, 1)[0]) if len(xs) > 20 else 0.0

    s = top_slope(crop)
    best = (abs(s), crop)
    for sign in (1, -1):
        rot = ndimage.rotate(
            crop.astype(np.uint8), sign * math.degrees(math.atan(s)), reshape=False, order=0
        ).astype(bool)
        r = abs(top_slope(rot))
        if r < best[0]:
            best = (r, rot)
    return best[1], r0


def _groups(idx: np.ndarray) -> list[float]:
    out, s, p = [], None, None
    for x in idx:
        if s is None:
            s = p = x
        elif x == p + 1:
            p = x
        else:
            out.append((s + p) / 2)
            s = p = x
    if s is not None:
        out.append((s + p) / 2)
    return out


def ps_digitize() -> dict:
    """Each measured panel's upper and lower envelope of the line, per pixel column (f_hz, dB): the
    frame's grid lines (every 10 dB, every 500 Hz) give the axes; pixels within 4 px of a grid line
    are left out and filled across."""
    import pymupdf

    doc = pymupdf.open(PS_PDF)
    res = {}
    for note, page, half, y50, y0 in PS_PANELS:
        pix = doc[page - 1].get_pixmap(matrix=pymupdf.Matrix(4, 4))
        im = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[..., :3]
        c0, c1 = (0, pix.width // 2) if half == "L" else (pix.width // 2, pix.width)
        dark, r0 = _deskewed(im.mean(axis=2) < 128, c0, c1, y50, y0)
        y50, y0 = y50 - r0, y0 - r0  # crop coordinates from here on
        band = dark[y50 + 10 : y0 - 10]
        vcols = np.flatnonzero(band.sum(axis=0) > 0.8 * band.shape[0])
        xs = _groups(vcols)
        xs = [x for x in xs if all(abs(x - y) > 30 for y in xs if y < x)]  # one per grid line
        if len(xs) < 4:
            raise RuntimeError(f"{note}: {len(xs)} vertical lines {xs}")
        # each line's frequency: evenly spaced, the rightmost the frame's 3000 Hz edge (F4's 0 and
        # 500 Hz lines are broken in the scan)
        step = float(np.median(np.diff(xs)))
        idx = [6 + round((x - xs[-1]) / step) for x in xs]
        f_of = np.polyfit(xs, np.array(idx) * 500.0, 1)
        if len(xs) < 7:  # the missing lines' places, for the masks and the range
            xs = [float(np.polyval(np.polyfit(idx, xs, 1), k)) for k in range(7)]
        box = dark[y50 - 15 : y0 + 15, int(xs[0]) + 5 : int(xs[-1]) - 5]
        hrows = _groups(np.flatnonzero(box.sum(axis=1) > 0.5 * box.shape[1]) + y50 - 15)
        hrows = [y for i, y in enumerate(hrows) if i == 0 or y - hrows[i - 1] > 60][:6]  # not the
        # lower panel's top line, a few px under this one's 0 dB line
        if len(hrows) != 6:
            raise RuntimeError(f"{note}: {len(hrows)} horizontal lines {hrows}")
        db_of = np.polyfit(hrows, [50, 40, 30, 20, 10, 0], 1)
        from scipy import ndimage

        top, bot = int(hrows[0]) + 5, int(hrows[-1]) - 5
        # the line alone: the grid's bands masked, then only large, tall pieces kept (a grid line's
        # remnant is flat, a stray mark small)
        line = dark.copy()
        for g in hrows:
            line[max(0, int(g) - 6) : int(g) + 7] = False
        for g in xs:
            line[:, max(0, int(g) - 6) : int(g) + 7] = False
        line[:top] = False
        line[bot:] = False
        lab, n = ndimage.label(line, structure=np.ones((3, 3)))
        keep = np.zeros(n + 1, bool)
        for k, sl in enumerate(ndimage.find_objects(lab), start=1):
            size = int((lab[sl] == k).sum())
            keep[k] = size > 150 and (sl[0].stop - sl[0].start) > 12
        line = keep[lab]
        print(
            f"  {note}: grid x {[round(x) for x in xs]} rows {[round(y) for y in hrows]}, "
            f"{int(keep.sum())} pieces of the line"
        )
        f, up, lo = [], [], []
        for x in range(int(xs[0]) + 7, int(xs[-1]) - 6):
            col = np.flatnonzero(line[:, x])
            if col.size == 0:
                continue
            f.append(np.polyval(f_of, x))
            up.append(np.polyval(db_of, col.min()))
            lo.append(np.polyval(db_of, col.max()))
        res[note] = {
            "f": np.array(f),
            "up": np.array(up),
            "lo": np.array(lo),
            "px_per_db": round(abs(1 / db_of[0]), 2),
        }
    return res


def ps_write(res: dict) -> None:
    import hashlib

    lines = ["note,f_hz,upper_db,lower_db"]
    for note, r in res.items():
        lines += [
            f"{note},{f:.1f},{u:.2f},{lo:.2f}"
            for f, u, lo in zip(r["f"], r["up"], r["lo"], strict=True)
        ]
    PS_CSV.write_text(NL.join(lines) + NL, encoding="utf-8", newline=NL)
    prov = {
        "device": "a Strasser oboe (the one whose bore and holes are Tables III-IV), no reed; "
        "measured by "
        "A. H. Benade in 1970 with an impedance head (Plitnik & Strong, Sec. III)",
        "curve": "Figs. 4-9, the upper (Experimental) panels: relative input impedance level "
        "(dB, arbitrary reference) against frequency, 0-3 kHz, for B3, C4, D4, E4, F4, G4",
        "document": "G. R. Plitnik and W. J. Strong, Numerical method for calculating input "
        "impedances of the "
        "oboe, J. Acoust. Soc. Am. 65 (3), 816-825 (1979)",
        "url": "web: https://physics.byu.edu/docs/publication/1526",
        "scan_sha256": hashlib.sha256(PS_PDF.read_bytes()).hexdigest(),
        "digitized_with": "scripts/woodwind/oboe_low_body.py ps (pages rendered at 4x with "
        "pymupdf, each panel deskewed; the "
        "grid lines give the axes; per pixel column the line's top and bottom pixel)",
        "digitized_by": "Claude (Opus 5.5)",
        "digitized_on": "2026-12-05",
        "estimated_error": "the line is about 1 dB thick: upper_db reads a peak about 0.5 dB "
        "high, lower_db "
        "a dip about 0.5 dB low; a scanned print (slightly skewed), +-1 dB and +-15 Hz",
        "files": ["plitnik_strong_1979_measured.csv"],
        "notes": "the dB reference is arbitrary: use the curves' shape (peak heights re the "
        "strongest peak, "
        "peak to dip). The lower (Calculated) panels are the authors' model, not digitized.",
    }
    PS_CSV.with_name("plitnik_strong_1979.provenance.yaml").write_text(
        NL.join(f"{k}: {json.dumps(v)}" for k, v in prov.items()) + NL, encoding="utf-8", newline=NL
    )


def _shape(f: np.ndarray, up: np.ndarray, lo: np.ndarray, fmin: float = 150.0) -> dict:
    """Peaks (on the upper envelope) and dips (on the lower), the peaks re the strongest, and the
    mean peak-to-dip (a peak less the mean of the dips either side) per band."""
    from scipy.signal import find_peaks

    pk, _ = find_peaks(up, prominence=2.5)
    dp, _ = find_peaks(-lo, prominence=2.5)
    pk = [i for i in pk if f[i] > fmin]
    dp = [i for i in dp if f[i] > fmin]
    top = max(up[i] for i in pk)
    peaks_ = [(round(float(f[i])), round(float(up[i] - top), 1)) for i in pk]
    p2d = []
    for i in pk:
        left = [j for j in dp if j < i]
        right = [j for j in dp if j > i]
        sides = ([lo[left[-1]]] if left else []) + ([lo[right[0]]] if right else [])
        if sides:
            p2d.append((float(f[i]), float(up[i] - np.mean(sides))))
    out = {"peaks_re_top": peaks_}
    for lo_hz, hi_hz in ((150, 1200), (1200, 2000), (2000, 3000)):
        sel = [v for ff, v in peaks_ if lo_hz <= ff < hi_hz]
        out[f"re_top {lo_hz}-{hi_hz}"] = round(float(np.mean(sel)), 1) if sel else None
        sel = [v for ff, v in p2d if lo_hz <= ff < hi_hz]
        out[f"p2d {lo_hz}-{hi_hz}"] = round(float(np.mean(sel)), 1) if sel else None
    return out


def ps(a) -> None:
    """The Strasser's measured curves beside the Strasser's and the main oboe's tubes (cut at the
    staple's top, reed off, the engines' grid), and the loss variants: the shape only."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from oboe_darkness import _cut_at

    res = ps_digitize()
    ps_write(res)
    f = np.linspace(100.0, 3000.0, 2901)
    geos = {"strasser": od.strasser(), "main": main_geo()}
    table = {}
    fig, axs = plt.subplots(len(res), 1, figsize=(12, 3.0 * len(res)), sharex=True)
    for ax, (note, r) in zip(axs, res.items(), strict=True):
        table[(note, "measured")] = _shape(r["f"], r["up"], r["lo"])
        top = max(r["up"])
        ax.plot(
            r["f"],
            (r["up"] + r["lo"]) / 2 - top,
            color="tab:blue",
            lw=2,
            label="measured (P&S 1979, the Strasser), re its strongest peak",
        )
        for gname, geo in geos.items():
            pr = pressed_of(geo, note)
            h = dr.hole_heights(geo.keys(), pr[None, :])[0]
            area = air.hole_area(h[None, :], np.asarray(geo.hole_b_m))[0]
            bore, _r0 = _cut_at(geo.bore(), ob.STAPLE_AT_M + 1e-4)
            for vname in ("today", "wall x2", "chimney visc x4", "wall x2 + visc x2"):
                if gname == "main" and vname != "today":
                    continue
                zdb = 20 * np.log10(np.abs(fd_z(bore, area, f, 0.0, VARIANTS[vname])))
                table[(note, f"{gname} {vname}")] = _shape(f, zdb, zdb)
                if vname in ("today", "wall x2"):
                    ax.plot(
                        f,
                        zdb - zdb[f > 150].max(),
                        lw=1.0,
                        ls="-" if vname == "today" else "--",
                        label=f"{gname} {vname}",
                    )
        ax.set_title(note)
        ax.set_ylim(-35, 3)
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=7, ncol=2)
    axs[-1].set_xlabel("Hz")
    fig.supylabel("dB re the strongest peak")
    fig.tight_layout()
    fig.savefig(OUT / "plitnik_strong.png", dpi=100)
    keys = (
        "re_top 150-1200",
        "re_top 1200-2000",
        "re_top 2000-3000",
        "p2d 150-1200",
        "p2d 1200-2000",
        "p2d 2000-3000",
    )
    print(f"{'':32s}" + "".join(f"{k:>18s}" for k in keys))
    for (note, name), s in table.items():
        print(f"{note:4s} {name:27s}" + "".join(f"{str(s[k]):>18s}" for k in keys))
    (OUT / "plitnik_strong.json").write_text(
        json.dumps({f"{n} {m}": s for (n, m), s in table.items()}, indent=1) + NL,
        encoding="utf-8",
        newline=NL,
    )


MM_CSV = ROOT / "data" / "datasheets" / "mamou_mani_2012_fig10_peaks.csv"
MM_VOLUME_M3 = 253e-9  # the coupler's volume, the reed's (Mamou-Mani et al. 2012, Sec. III.A)


def bias(a) -> None:
    """Bb3 against five Howarth S10 oboes measured with BIAS (Mamou-Mani et al. 2012 Fig. 10, the
    peaks read by eye), in absolute units: the model cut at the staple's top with the coupler's
    253 mm^3 in front, as the measurement was made."""
    from oboe_darkness import _cut_at

    meas = np.loadtxt(MM_CSV, delimiter=",", skiprows=1)
    f = np.linspace(100.0, 2500.0, 2401)
    rows = {}
    for gname, geo in (("main", main_geo()), ("strasser", od.strasser())):
        pr = pressed_of(geo, "A#3")
        h = dr.hole_heights(geo.keys(), pr[None, :])[0]
        area = air.hole_area(h[None, :], np.asarray(geo.hole_b_m))[0]
        bore, _r0 = _cut_at(geo.bore(), ob.STAPLE_AT_M + 1e-4)
        for vname in ("today", "wall x1.5", "wall x2"):
            z = np.abs(fd_z(bore, area, f, MM_VOLUME_M3, VARIANTS[vname]))
            pk = peaks(f, 20 * np.log10(z), 150.0, 2.0)[: len(meas)]
            mz = meas[: len(pk), 1]
            d = [round(p[1] - 20 * math.log10(m * 1e6), 1) for p, m in zip(pk, mz, strict=True)]
            rows[f"{gname} {vname}"] = {"peaks_hz": [p[0] for p in pk], "db_re_measured": d}
            print(f"{gname:8s} {vname:9s} dB re measured {d}")
    text = json.dumps(rows, indent=1) + NL
    (OUT / "bias_bb3.json").write_text(text, encoding="utf-8", newline=NL)


ENGINE_VARIANTS = {"today": 1.0, "wall x2": 2.0, "wall x3": 3.0}


def _engine_job(args) -> dict:
    """A held note on the main oboe with the walls' loss scaled in the engine (``double_reed``'s
    ``loss_terms``, which ``reed_rust._tube`` reads): the held second's top, level and pitch. The
    tunings are not refitted (the pitch moves with the loss)."""
    import oboe_settle as st

    name, note, vel = args
    keep = dr.loss_terms
    a0, ak = keep()
    x = ENGINE_VARIANTS[name]
    dr.loss_terms = lambda: (a0 * x, ak * x)
    try:
        m = ob.midi_of(note)
        out, ctl = st.held_run(st.geo_of("main"), m, vel)
        return {"variant": name, "note": note, "vel": round(vel, 3)} | st.body_fast(out, ctl, m)
    finally:
        dr.loss_terms = keep


def engine(a) -> None:
    jobs = [(v, n, vel) for v in ENGINE_VARIANTS for n in LOW + CONTROLS for vel in (2 / 3, 1.0)]
    with Pool(a.workers) as pool:
        rows = pool.map(_engine_job, jobs)
    at = {(r["variant"], r["note"], r["vel"]): r for r in rows}
    pl = json.loads(
        (ROOT / "reports/woodwind/oboe/settle/players.json").read_text(encoding="utf-8")
    )
    for note in LOW + CONTROLS:
        for vel, dyn in ((0.667, "mf"), (1.0, "ff")):
            t = at[("today", note, vel)]
            line = f"{note:4s} {dyn} Iowa top {pl.get(note, {}).get(f'iowa_{dyn}_top')}  today "
            line += f"top {t.get('top_db')} {t.get('cents', 0):+.0f} c" if t["speaks"] else "SILENT"
            for v in ENGINE_VARIANTS:
                if v == "today":
                    continue
                r = at[(v, note, vel)]
                line += (
                    f" | {v}: top {r['top_db'] - t['top_db']:+.1f} dB level "
                    f"{r['level_db'] - t['level_db']:+.1f} {r['cents'] - t['cents']:+.0f} c"
                    if r["speaks"] and t["speaks"]
                    else f" | {v}: silent"
                )
            print(line)
    (OUT / "engine.json").write_text(json.dumps(rows, indent=1) + NL, encoding="utf-8", newline=NL)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("td")
    p.add_argument("--workers", type=int, default=10)
    sub.add_parser("fig7")
    sub.add_parser("audit")
    p = sub.add_parser("engine")
    p.add_argument("--workers", type=int, default=12)
    sub.add_parser("ps")
    sub.add_parser("bias")
    a = ap.parse_args()
    cmds = {"td": td, "fig7": fig7, "audit": audit, "engine": engine, "ps": ps, "bias": bias}
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
