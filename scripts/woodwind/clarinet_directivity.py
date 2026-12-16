"""The clarinet heard from every side against TU Berlin's (docs/rooms/SECOND_ORDER_PLAN.md SO2,
docs/woodwind/WINDS_RUST_PLAN.md WR2).

Ours: the frozen clarinet (config/woodwind/clarinet/instrument.json) plays every note of its range
(concert D3-Bb5, ``clarinet.NOTES``) alone, tongued, held 1.2 s, at pp (vel 0) and ff (0.85), by
``clarinet_player.controls``; the time loop gives each hole's and the bell's flow, and from them:

- ``line``: the model's own far field, every source a monopole on the axis delayed by tau mu
  (``directions``' premise, no truncation), on 32 Gauss-Legendre rings mu = u . axis;
- ``o1``: today's room source, W + X mu (``directions.channels(order=1)``);
- ``o2``: SO2's, W + X mu + c P2(mu) (``directions.channels``);
- ``ls2``: ``line``'s least-squares order 2 (a0 + a1 mu + a2 P2, the projections by quadrature:
  W replaced by the mean over the sphere);
- ``ls4``: ``line`` cut at order 4 (TU Berlin's order);
- ``bell``: an option, not the model: ``line`` with the bell's monopole replaced by our own
  bell's pattern from the trumpet's BEM (``tutti.brass.bell``: the clarinet's catenoid from
  ``Geometry.bore()``, cut where its radius is 9 mm, a 4 mm wooden wall (provisional: model
  knowledge), solved at three frequencies a band), normalized to the monopole's power and its
  order-0 phase, so it only redistributes the bell's sound (in the frequency domain; ``line_f``,
  the same without the bell's pattern, checks the frequency-domain sum against ``line``);
- ``bellA2``: ``bell`` at the room's order, nine channels about the bore's middle (option A);
- ``bellB2``: ``bell`` as two room sources, the bell and the holes, each at order 2 about its own
  middle (the bell's mouth; the holes' middle), their powers added (option B, the estimate);
- ``B2``: option B as built (SO2b): the frozen instrument's two room sources
  (``directions.room_channels``: the holes by the time kernels, the bell by its frozen filters),
  each its pattern W + X mu + c P2(mu) on the rings, put at its centre along the axis (its lead
  tau mu in the frequency domain) and summed: the two sources' far field, as a far microphone
  in a free field hears them;
- ``B2pw``: the same with the two sources' powers added (``bellB2``'s way, to compare).

Each pattern's power per third octave (Hann-windowed 0.4-1.15 s of each note, the notes' energies
summed as a scale played at one dynamic), placed in TU Berlin's room by the player's hold
(``directivity_kinds.WIND_KINDS["clarinet"]``: the bell toward Mic#06). TU Berlin's: their
third-octave pnm (order 4, 2.1 m, ``ThirdOctaves/Clarinet_modern_et_<dyn>.mat``), |p|^2.

Per band: the loudest direction (its angle from the bell's axis), the spread (the loudest over the
mean, dB; the quietest tenth of directions' mean under the mean, dB), the patterns' correlation (dB
over the sphere); and the ceiling for any pattern symmetric about the bell (TU Berlin's own
averaged over rings about the axis, correlated with itself); the quietest tenth's share behind
the player (room x < 0); and the bell's share of our radiated power (each source's band power,
summed as if incoherent).

    uv run python scripts/woodwind/clarinet_directivity.py [--notes N] [--out PATH]

Writes reports/woodwind/clarinet/directivity/so2b.json (SO2's run, without B2 and B2pw, is so2.json)
and prints the tables.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))

OUT = ROOT / "reports" / "woodwind" / "clarinet" / "directivity"
DYNS = {"pp": 0.0, "ff": 0.85}  # clarinet_player.Note: 0 pp, 0.85 ff
NOTE_S = 1.2
WIN = (0.40, 1.15)  # s of the take analysed (after the tongued start)
RINGS = 32
BANDS = (250.0, 10_100.0)
VARIANTS = ("line", "o1", "o2", "ls2", "ls4", "bell", "bellA2", "bellB2", "B2", "B2pw")


def legendre(mu: np.ndarray, lmax: int) -> np.ndarray:
    p = [np.ones_like(mu), mu]
    for l in range(1, lmax):  # noqa: E741
        p.append(((2 * l + 1) * mu * p[l] - l * p[l - 1]) / (l + 1))
    return np.stack(p[: lmax + 1])


def take(midi: int, vel: float, spec_d: dict):
    import tutti_engines

    from tutti.woodwind import clarinet_player as cp

    perf = cp.controls([cp.Note(midi, 0.05, NOTE_S, vel=vel)], seed=midi)
    ctl = perf.ctl
    n = ctl.mouth_pa.size
    area = np.ascontiguousarray(ctl.hole_area_m2, dtype=float).ravel()
    holes, bell, *_ = tutti_engines.single_reed_run(
        json.dumps(spec_d["model"]),
        np.ascontiguousarray(ctl.mouth_pa, dtype=float),
        np.ascontiguousarray(np.broadcast_to(np.asarray(ctl.tongue, float), (n,))),
        area,
    )
    return holes.reshape(n, spec_d["model"]["tube"]["nh"]), bell


def patterns(holes, bell, src, mu, wl):
    """Each variant's signal on the rings (variant, ring, time) over the analysis window."""
    from tutti.woodwind import directions as dr

    dt = src["dt"]
    n = bell.size
    i0, i1 = int(WIN[0] / dt), int(WIN[1] / dt)
    t = np.arange(n) * dt
    ti = t[i0:i1] - src["align_s"]
    flows = [holes[:, k] for k in range(holes.shape[1])] + [bell]
    line = np.zeros((mu.size, i1 - i0))
    for fk, tau in zip(flows, src["tau_s"], strict=True):
        dk = np.gradient(fk, dt)
        for g, m in enumerate(mu):
            line[g] += np.interp(ti + tau * m, t, dk, left=0.0)
    line *= src["scale"]
    ch = dr.channels(src, holes, bell)[:, i0:i1]
    p = legendre(mu, 4)  # (5, rings)
    a = np.stack([(2 * l + 1) / 2 * (wl * p[l]) @ line for l in range(5)])  # noqa: E741
    w_, x_, c_ = ch[0], ch[1], ch[6] / dr.ORDER2_R
    o1 = w_[None] + x_[None] * mu[:, None]
    o2 = o1 + c_[None] * p[2][:, None]
    ls2 = p[:3].T @ a[:3]
    ls4 = p.T @ a
    checks = {
        "a1_vs_x": float(np.linalg.norm(a[1] - x_) / np.linalg.norm(a[1])),
        "a2_vs_c": float(np.linalg.norm(a[2] - c_) / np.linalg.norm(a[2])),
        "a0_vs_w_db": float(20 * np.log10(np.std(a[0]) / np.std(w_))),
    }
    return np.stack([line, o1, o2, ls2, ls4]), checks


BELL_WALL_M = 4e-3  # provisional: model knowledge, a wooden clarinet bell's wall
BELL_CUT_R_M = 9e-3  # the cut: a plane wave (the bore 7.5 mm, the flare from ~0.53 m)


def third_octaves() -> np.ndarray:
    c = 1000 * 2.0 ** (np.arange(-12, 11) / 3)
    return c[(c >= BANDS[0] * 0.99) & (c <= BANDS[1])]


def bell_pattern(centers: np.ndarray) -> dict:
    """Our bell's far-field pattern by the BEM, per band at fc 2^(-1/9, 0, 1/9), normalized: D =
    far / a0 x |a0| / rms (a0 the mean over the sphere, rms its power's): unit mean power, the
    order-0 part's phase the monopole's. Cached by ``tutti.brass.bell``."""
    from tutti.brass import bell as bl
    from tutti.woodwind import clarinet as cl

    b = cl.tune(verbose=False).bore()
    x = np.linspace(b.length_m - 0.30, b.length_m, 121)
    r = b.radius(x)
    z = x - b.length_m
    flare = r > 7.6e-3
    zc = float(np.interp(BELL_CUT_R_M, r[flare], z[flare]))
    body = bl.Body(tuple(z.tolist()), tuple(r.tolist()), zc, wall_m=BELL_WALL_M)
    f = np.concatenate([fc * 2.0 ** (np.array([-1, 0, 1]) / 9) for fc in centers])
    out = bl.responses(body, f, workers=1)
    th = np.radians(out["theta_deg"])
    far = out["far"].reshape(len(centers), 3, -1)
    a0 = 0.5 * np.trapezoid(far * np.sin(th), th, axis=-1)
    pw = 0.5 * np.trapezoid(np.abs(far) ** 2 * np.sin(th), th, axis=-1)
    d = far / a0[..., None] * (np.abs(a0) / np.sqrt(pw))[..., None]
    return {"theta": th, "d": d, "f": f.reshape(len(centers), 3)}


def _order2(s: np.ndarray, mu: np.ndarray, wl: np.ndarray) -> np.ndarray:
    """A pattern on the rings (ring, bin) cut at order 2 (Legendre projections by quadrature)."""
    p = legendre(mu, 2)
    a = np.stack([(2 * l + 1) / 2 * (wl * p[l]) @ s for l in range(3)])  # noqa: E741
    return p.T @ a


def freq_patterns(holes, bell, src, mu, wl, centers, bp):
    """Band powers on the rings (variant, ring, band) for ``line_f``, ``bell``, ``bellA2`` and
    ``bellB2``, and each source group's band power (holes, bell)."""
    dt = src["dt"]
    n = bell.size
    i0, i1 = int(WIN[0] / dt), int(WIN[1] / dt)
    t = np.arange(n) * dt
    ti = t[i0:i1] - src["align_s"]
    win = np.hanning(i1 - i0)
    f = np.fft.rfftfreq(i1 - i0, dt)
    flows = [holes[:, k] for k in range(holes.shape[1])] + [bell]
    specs = (
        np.stack(
            [np.fft.rfft(win * np.interp(ti, t, np.gradient(fk, dt), left=0.0)) for fk in flows]
        )
        * src["scale"]
    )
    tau = np.asarray(src["tau_s"])
    th = np.arccos(mu)
    out = np.zeros((4, mu.size, len(centers)))
    tau_h = float(np.mean(tau[:-1]))  # the holes' middle
    groups = np.zeros((2, len(centers)))
    for b, fc in enumerate(centers):
        sel = np.flatnonzero((f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6)))
        if not sel.size:
            continue
        w = 2 * np.pi * f[sel]
        ph = np.exp(
            1j * w[None, None, :] * tau[:, None, None] * mu[None, :, None]
        )  # src, ring, bin
        each = specs[:, None, sel] * ph
        holes_part = each[:-1].sum(axis=0)
        line = holes_part + each[-1]
        # the bell's pattern: the nearest of the band's three BEM frequencies, per bin
        k = np.argmin(np.abs(np.log(f[sel][:, None] / bp["f"][b][None, :])), axis=1)
        dd = np.stack(
            [
                np.interp(th, bp["theta"], bp["d"][b, j].real)
                + 1j * np.interp(th, bp["theta"], bp["d"][b, j].imag)
                for j in range(3)
            ]
        )
        dbin = dd[k].T  # ring, bin
        withbell = holes_part + each[-1] * dbin
        out[0, :, b] = (np.abs(line) ** 2).sum(axis=-1)
        out[1, :, b] = (np.abs(withbell) ** 2).sum(axis=-1)
        out[2, :, b] = (np.abs(_order2(withbell, mu, wl)) ** 2).sum(axis=-1)
        bell_c = each[-1] * dbin * np.exp(-1j * w[None, :] * tau[-1] * mu[:, None])
        holes_c = holes_part * np.exp(-1j * w[None, :] * tau_h * mu[:, None])
        out[3, :, b] = (np.abs(_order2(bell_c, mu, wl)) ** 2).sum(axis=-1) + (
            np.abs(_order2(holes_c, mu, wl)) ** 2
        ).sum(axis=-1)
        groups[0, b] = (np.abs(specs[:-1, sel]) ** 2).sum()
        groups[1, b] = (np.abs(specs[-1, sel]) ** 2).sum()
    return out, groups


def built_patterns(ch2, rooms, src, mu, centers, radiated):
    """Band powers on the rings (2, ring, band): ``B2`` (the two room sources' far field) and
    ``B2pw`` (their powers added); and per band (2, band) the two sources heard where today's
    sound is (1 m abeam of the bore's middle, a free field: each at its distance r and toward
    its direction, delayed (r - 1) / c and weighted 1 / r) and today's sound there
    (``radiated``). ``ch2``: ``directions.room_channels`` (2, 9, n)."""
    from tutti.woodwind import directions as dr

    dt = src["dt"]
    n = ch2.shape[-1]
    i0, i1 = int(WIN[0] / dt), int(WIN[1] / dt)
    win = np.hanning(i1 - i0)
    f = np.fft.rfftfreq(i1 - i0, dt)
    p2 = 1.5 * mu * mu - 0.5
    c_air = src["x_m"][-1] / src["tau_s"][-1]
    out = np.zeros((2, mu.size, len(centers)))
    here = np.zeros((2, len(centers)))
    today = np.fft.rfft(win * radiated[i0:i1])
    assert n > i1
    for b, fc in enumerate(centers):
        sel = np.flatnonzero((f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6)))
        if not sel.size:
            continue
        w = 2 * np.pi * f[sel]
        total = np.zeros((mu.size, sel.size), complex)
        heard = np.zeros(sel.size, complex)
        for k, name in enumerate(dr.ROOM_SOURCES):
            spec_ = np.fft.rfft(win * ch2[k][[0, 1, 6], i0:i1], axis=-1)[:, sel]
            wk, xk, ck = spec_[0], spec_[1], spec_[2] / dr.ORDER2_R
            pat = wk[None] + xk[None] * mu[:, None] + ck[None] * p2[:, None]
            tau = rooms[name]["centre_m"] / c_air
            total += pat * np.exp(1j * w[None, :] * tau * mu[:, None])
            out[1, :, b] += (np.abs(pat) ** 2).sum(axis=-1)
            x = rooms[name]["centre_m"]
            r = math.hypot(1.0, x)
            m = -x / r
            heard += (
                (wk + xk * m + ck * (1.5 * m * m - 0.5)) * np.exp(-1j * w * (r - 1) / c_air) / r
            )
        out[0, :, b] = (np.abs(total) ** 2).sum(axis=-1)
        here[0, b] = (np.abs(heard) ** 2).sum()
        here[1, b] = (np.abs(today[sel]) ** 2).sum()
    return out, here


def band_power(sig: np.ndarray, dt: float, centers: np.ndarray) -> np.ndarray:
    """(..., time) -> (..., bands): the windowed spectrum's power per third octave."""
    n = sig.shape[-1]
    spec = np.fft.rfft(sig * np.hanning(n), axis=-1)
    f = np.fft.rfftfreq(n, dt)
    pw = np.abs(spec) ** 2
    out = []
    for fc in centers:
        sel = (f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6))
        out.append(pw[..., sel].sum(axis=-1))
    return np.stack(out, axis=-1)


ABEAM_MU = 0.1  # "abeam": the directions within ~6 deg of square to the bell's axis


def stats(pw: np.ndarray, axis_room: np.ndarray, dirs: np.ndarray) -> dict:
    i = int(np.argmax(pw))
    mean = float(pw.mean())
    ring = np.abs(dirs @ axis_room) < ABEAM_MU
    order = np.argsort(pw)
    quiet = order[: max(1, pw.size // 10)]
    q = pw[quiet].mean()
    return {
        "quiet_tenth_behind_share": float(np.mean(dirs[quiet, 0] < 0)),
        "loudest_from_bell_deg": float(
            math.degrees(math.acos(np.clip(dirs[i] @ axis_room, -1, 1)))
        ),
        "loudest_dir": [float(v) for v in dirs[i]],
        "max_over_mean_db": float(10 * np.log10(pw.max() / mean)),
        "quiet_tenth_under_mean_db": float(10 * np.log10(mean / q)),
        "abeam_over_mean_db": float(10 * np.log10(pw[ring].mean() / mean)),
    }


def ring_average(pw: np.ndarray, mu_dirs: np.ndarray, nbins: int = 24) -> np.ndarray:
    """A pattern averaged over rings about the axis (its part symmetric about it)."""
    edges = np.linspace(-1, 1, nbins + 1)
    k = np.clip(np.digitize(mu_dirs, edges) - 1, 0, nbins - 1)
    means = np.array([pw[k == b].mean() for b in range(nbins)])
    return means[k]


def main() -> None:
    import violin_directivity as vd

    from tutti.strings import directivity_kinds as dk
    from tutti.woodwind import clarinet as cl
    from tutti.woodwind import spec

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--notes", type=int, default=0, help="every n-th note only (0: all)")
    ap.add_argument("--out", type=Path, default=OUT / "so2b.json")
    ap.add_argument("--report", action="store_true", help="print the tables of --out and stop")
    a = ap.parse_args()
    if a.report:
        result = json.loads(a.out.read_text(encoding="utf-8"))
        report(result)
        summary(result)
        return

    from tutti.woodwind import directions as dr

    spec_d = json.loads(spec.frozen_text("clarinet"))
    src = spec_d["radiation"]
    rooms = spec_d["rooms"]
    dt = src["dt"]
    mu, wl = np.polynomial.legendre.leggauss(RINGS)
    kind = dk.WIND_KINDS["clarinet"]
    axis_room = kind.hold()[:, 0]
    dirs = vd.sphere(2000)
    mu_dirs = dirs @ axis_room
    theta = np.arccos(np.clip(dirs[:, 2], -1, 1))
    phi = np.arctan2(dirs[:, 1], dirs[:, 0])
    ylm = vd._ylm_matrix(theta, phi)
    notes = list(cl.NOTES)[:: a.notes] if a.notes else list(cl.NOTES)
    bp = bell_pattern(third_octaves())

    result = {
        "hold": kind.hold_source,
        "notes": [int(m) for m in notes],
        "window_s": WIN,
        "variants": VARIANTS,
        "dyn": {},
    }
    for dyn, vel in DYNS.items():
        tub = vd.tub_load(f"ThirdOctaves/{kind.tub}_modern_et_{dyn}.mat")
        centers_all = np.asarray(tub.bands.center_frequencies, dtype=float)
        jb = [j for j, fc in enumerate(centers_all) if BANDS[0] <= fc <= BANDS[1]]
        centers = centers_all[jb]
        assert np.allclose(centers, third_octaves(), rtol=1e-6)
        acc = np.zeros((len(VARIANTS), RINGS, len(centers)))
        line_f = np.zeros((RINGS, len(centers)))
        groups = np.zeros((2, len(centers)))
        abeam_acc = np.zeros((2, len(centers)))
        checks, levels = [], []
        for m in notes:
            holes, bell = take(int(m), vel, spec_d)
            sig, ck = patterns(holes, bell, src, mu, wl)
            pw = band_power(sig, dt, centers)  # (variant, ring, band)
            acc[:5] += pw
            fp, gr = freq_patterns(holes, bell, src, mu, wl, centers, bp)
            line_f += fp[0]
            acc[5:8] += fp[1:]
            bp2, ab = built_patterns(
                dr.room_channels(rooms, holes, bell),
                rooms,
                src,
                mu,
                centers,
                dr.abeam(src, holes, bell),
            )
            acc[8:] += bp2
            abeam_acc += ab
            groups += gr
            checks.append({"midi": int(m), **ck})
            levels.append(float(10 * np.log10(np.mean(sig[1] ** 2) + 1e-30)))
            print(f"{dyn} {m}: a2 vs c {ck['a2_vs_c']:.3f}", flush=True)
        rows = []
        for b, fc in enumerate(centers):
            p_tub = np.abs(ylm @ tub.pnm[:, jb[b]]) ** 2
            sym = ring_average(p_tub, mu_dirs)
            row = {
                "hz": float(fc),
                "bell_share": float(groups[1, b] / groups[:, b].sum()),
                "abeam_two_vs_today_db": float(10 * np.log10(abeam_acc[0, b] / abeam_acc[1, b])),
                "line_f_vs_line_db": float(
                    np.max(np.abs(10 * np.log10(line_f[:, b] / acc[0, :, b])))
                ),
                "tub": stats(p_tub, axis_room, dirs),
                "ceiling_r": float(np.corrcoef(10 * np.log10(sym), 10 * np.log10(p_tub))[0, 1]),
            }
            for v, name in enumerate(VARIANTS):
                # mu ascending from leggauss; held past the outermost rings
                pv = np.interp(mu_dirs, mu, acc[v, :, b])
                st = stats(pv, axis_room, dirs)
                st["r"] = float(np.corrcoef(10 * np.log10(pv), 10 * np.log10(p_tub))[0, 1])
                st["r_sym"] = float(np.corrcoef(10 * np.log10(pv), 10 * np.log10(sym))[0, 1])
                row[name] = st
            rows.append(row)
        result["dyn"][dyn] = {"bands": rows, "checks": checks, "levels_db": levels}

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {a.out}")
    report(result)


def report(result: dict) -> None:
    for dyn, d in result["dyn"].items():
        print(
            f"\n{dyn}: loudest from the bell (deg) | max over mean (dB) | quiet tenth under mean"
            " (dB) | r with TU Berlin (r with its symmetric part); ceiling r"
        )
        hdr = f"{'Hz':>6} | {'TUB':>16} | " + " | ".join(f"{v:>22}" for v in VARIANTS) + " | ceil"
        print(hdr)
        for r in d["bands"]:
            t = r["tub"]
            s = (
                f"{r['hz']:6.0f} | {t['loudest_from_bell_deg']:4.0f} {t['max_over_mean_db']:5.1f} "
                f"{t['quiet_tenth_under_mean_db']:5.1f} | "
            )
            for v in result["variants"]:
                x = r[v]
                s += (
                    f"{x['loudest_from_bell_deg']:4.0f} {x['max_over_mean_db']:4.1f} "
                    f"{x['quiet_tenth_under_mean_db']:4.1f} {x['r']:+.2f}({x['r_sym']:+.2f}) | "
                )
            print(
                s + f"{r['ceiling_r']:.2f} | bell {r['bell_share']:.2f} | "
                f"TUB quiet behind {t['quiet_tenth_behind_share']:.2f}"
                + (
                    f" | abeam two vs today {r['abeam_two_vs_today_db']:+.1f} dB"
                    if "abeam_two_vs_today_db" in r
                    else ""
                )
            )


SHOWN = ("line", "o1", "o2", "ls2", "bell", "bellA2", "bellB2", "B2", "B2pw")


def summary(result: dict) -> None:
    """The compact table (markdown): per band TU Berlin's spread and each pattern's spread and
    correlation; then the mean over the bands below and from 2.5 kHz."""
    shown = [v for v in SHOWN if v in result["variants"]]
    for dyn, d in result["dyn"].items():
        print(f"\n{dyn}: max over mean / quiet tenth under mean (dB), r with TU Berlin")
        print("| Hz | TU Berlin | " + " | ".join(shown) + " | ceiling r | bell share | behind |")
        print("|---" * (len(shown) + 5) + "|")
        for r in d["bands"]:
            t = r["tub"]
            cells = [f"{t['max_over_mean_db']:.1f} / {t['quiet_tenth_under_mean_db']:.1f}"]
            for v in shown:
                x = r[v]
                cells.append(
                    f"{x['max_over_mean_db']:.1f} / {x['quiet_tenth_under_mean_db']:.1f}, "
                    f"{x['r']:+.2f}"
                )
            cells += [
                f"{r['ceiling_r']:.2f}",
                f"{r['bell_share']:.2f}",
                f"{t['quiet_tenth_behind_share']:.2f}",
            ]
            print(f"| {r['hz']:.0f} | " + " | ".join(cells) + " |")
        for name, lo, hi in (("250 Hz-2 kHz", 0, 2100), ("2.5-8 kHz", 2400, 8100)):
            rows = [r for r in d["bands"] if lo <= r["hz"] <= hi]
            parts = [
                "TUB {:.1f} / {:.1f}".format(
                    np.mean([r["tub"]["max_over_mean_db"] for r in rows]),
                    np.mean([r["tub"]["quiet_tenth_under_mean_db"] for r in rows]),
                )
            ]
            for v in shown:
                parts.append(
                    "{} {:.1f} / {:.1f} r {:+.2f}".format(
                        v,
                        np.mean([r[v]["max_over_mean_db"] for r in rows]),
                        np.mean([r[v]["quiet_tenth_under_mean_db"] for r in rows]),
                        np.mean([r[v]["r"] for r in rows]),
                    )
                )
            parts.append("ceiling r {:.2f}".format(np.mean([r["ceiling_r"] for r in rows])))
            if all("abeam_two_vs_today_db" in r for r in rows):
                ab = [r["abeam_two_vs_today_db"] for r in rows]
                parts.append(
                    f"abeam two vs today {np.mean(ab):+.1f} dB ({min(ab):+.1f}..{max(ab):+.1f})"
                )
            if all("abeam_over_mean_db" in r["tub"] for r in rows):
                parts.append(
                    "abeam over the mean: "
                    + ", ".join(
                        "{} {:+.1f}".format(
                            v,
                            np.mean(
                                [
                                    (r["tub"] if v == "TUB" else r[v])["abeam_over_mean_db"]
                                    for r in rows
                                ]
                            ),
                        )
                        for v in ("TUB", *shown)
                    )
                )
            print(f"mean {name}: " + "; ".join(parts))


if __name__ == "__main__":
    main()
