"""The horn's input impedance against the measured one, without and with the hand
(docs/brass/HORN_PLAN.md HN0, HN1).

The model: ``horn.PROFILE`` (the measured Paxman 40 B flat tubing) as the loop's own network
(``radiation.horn_response``: the cells, the wall losses), ended by the bell's boundary-element
solution (``horn_bell.responses``), bare or with a ``horn_bell.Hand``. The measurements:

- Benoit & Chick 2006, Fig. 4: that same horn, measured without and with a player's hand;
- their Fig. 3: an Alexander 103's open B flat side, no hand and two players' hands;
- Dell et al. 2010, Fig. 5: a Yamaha 668's open B flat side, no hand and a cast hand; Fig. 4:
  its open F side likewise (the F side's check, ``fside``).

    uv run python scripts/brass/horn_impedance.py bare          # the bore and the bell alone
    uv run python scripts/brass/horn_impedance.py fit           # the slide's pull
    uv run python scripts/brass/horn_impedance.py valves --tip 0   # the valve loops
    uv run python scripts/brass/horn_impedance.py fside --tip 0    # the F side's loops
    uv run python scripts/brass/horn_impedance.py hands         # the hand: a sweep of positions
    uv run python scripts/brass/horn_impedance.py hand --tip 0.15 --cup 0.3 [--plug]

-> reports/brass/horn/impedance/<step>.json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scipy import signal  # noqa: E402
from scipy.interpolate import CubicSpline  # noqa: E402

from tutti.brass import horn, radiation  # noqa: E402
from tutti.brass import horn_bell as hb  # noqa: E402
from tutti.brass import horn_radiation as hr  # noqa: E402

OUT = ROOT / "reports" / "brass" / "horn" / "impedance"
DATA = ROOT / "data" / "datasheets"
F_BEM = np.arange(10.0, 1500.1, 10.0)  # the bell's solution, splined between
F = np.arange(30.0, 1300.0, 0.25)
MEASURED = {
    "paxman_bare": "benoit_chick_2006_fig4_paxman40_open_bflat_measured_no_hand.csv",
    "paxman_hand": "benoit_chick_2006_fig4_paxman40_open_bflat_measured_hand.csv",
    "alexander_bare": "benoit_chick_2006_fig3_alexander103_open_bflat_no_hand.csv",
    "alexander_hand_a": "benoit_chick_2006_fig3_alexander103_open_bflat_hand_player_a.csv",
    "alexander_hand_b": "benoit_chick_2006_fig3_alexander103_open_bflat_hand_player_b.csv",
    "yamaha_bare": "dell_2010_fig5_open_bb_nohand.csv",
    "yamaha_hand": "dell_2010_fig5_open_bb_hand.csv",
    "yamaha_f_bare": "dell_2010_fig4_open_f_nohand.csv",
    "yamaha_f_hand": "dell_2010_fig4_open_f_hand.csv",
}


def measured(name: str) -> tuple[np.ndarray, np.ndarray]:
    """(f Hz, |Z| MPa s / m^3) of a digitized curve, sorted, one value per frequency."""
    f, z = [], []
    with (DATA / MEASURED[name]).open(encoding="utf-8") as fh:
        for row in csv.reader(line for line in fh if not line.startswith("#")):
            try:
                f.append(float(row[0]))
                z.append(float(row[1]))
            except ValueError:
                continue
    f, z = np.array(f), np.array(z)
    o = np.argsort(f, kind="stable")
    f, z = f[o], z[o]
    fu = np.unique(f)
    return fu, np.array([z[f == v].mean() for v in fu])


def peaks(f: np.ndarray, z: np.ndarray, lo: float = 90.0, hi: float = 1250.0,
          prom_db: float = 1.0) -> list[tuple[float, float]]:  # fmt: skip
    """The curve's peaks (Hz, |Z| in its units) between lo and hi: local maxima of the level
    on a 0.25 Hz grid, at least ``prom_db`` prominent and 30 Hz apart."""
    g = np.arange(max(lo, f[0]), min(hi, f[-1]), 0.25)
    lv = 20 * np.log10(np.interp(g, f, z))
    if f.size < 4000:  # a digitized curve: smooth its dashes' joins (a 6 Hz window)
        lv = signal.savgol_filter(lv, 25, 2)
    k, _ = signal.find_peaks(lv, prominence=prom_db, distance=int(30 / 0.25))
    return [(float(g[i]), float(10 ** (lv[i] / 20))) for i in k]


def model(hand: hb.Hand | None, geo: horn.Geometry | None = None, valves=None,
          f: np.ndarray | None = None) -> np.ndarray:  # fmt: skip
    """|Z| (MPa s / m^3) of the horn on ``f`` (default ``F``) with ``hand`` in the bell."""
    geo = geo or horn.Geometry()
    f = F if f is None else f
    h = geo.horn(valved=valves is not None)
    rad = hr.HornRadiation(profile=geo.profile(), hand=hand)
    r = hr.bell_responses(rad.body_obj(), hand, F_BEM)
    f_b, y, _m, hc, net = hr.end_admittance(rad, h, r)
    re, im = CubicSpline(f_b, y.real), CubicSpline(f_b, y.imag)
    v = np.zeros(len(h.valves)) if valves is None else np.asarray(valves, float)
    z, _ = radiation.horn_response(hc, v, f, net, lambda ff: re(ff) + 1j * im(ff))
    return np.abs(z) * 1e-6


PUBLISHED = horn.Geometry(slide_m=0.0, mouthpiece=None)  # the figure's bore as it is drawn
F_FIT = np.arange(90.0, 660.0, 0.125)
FIT_THROAT_R_M = 2.25e-3  # Paxman's cups' 4.5 mm bore (horn.py's source)


def nine(geo: horn.Geometry) -> tuple[np.ndarray, np.ndarray]:
    """The bare horn's resonances 2-10 against the Paxman's measured ones: (cents, dB)."""
    meas = peaks(*measured("paxman_bare"), lo=60.0)[:9]
    pm = peaks(F_FIT, model(None, geo, f=F_FIT), lo=95.0)
    k0 = int(np.argmin([abs(fp - 118.0) for fp, _ in pm]))
    pm = pm[k0 : k0 + 9]
    if len(pm) < 9:
        return np.full(9, 240.0), np.full(9, 30.0)
    c = np.array([horn.cents(a[0], b[0]) for a, b in zip(pm, meas, strict=True)])
    d = np.array([20 * np.log10(a[1] / b[1]) for a, b in zip(pm, meas, strict=True)])
    return c, d


FUNNEL = horn.Geometry(slide_m=0.034, mouthpiece=horn.Mouthpiece(0.032, FIT_THROAT_R_M))


def step_fit() -> None:
    """The tube's extra length (as the main slide's pull) fitted to the measured bare
    resonances 2-10 with the measured mouthpiece: the pull whose mean miss is nearest zero.
    Alongside: the bore as published, and the first try (a funnel mouthpiece with a maker's
    throat, its depth and the slide fitted: 8 c counted as 1.5 dB)."""
    scan = {}
    for pull in np.arange(0.030, 0.0441, 0.001):
        c, d = nine(horn.Geometry(slide_m=float(pull)))
        scan[round(float(pull), 3)] = float(c.mean())
        print(
            f"  pull {pull * 1e3:5.1f} mm: cents mean {c.mean():+5.1f} rms "
            f"{np.sqrt((c**2).mean()):5.1f}  dB rms {np.sqrt((d**2).mean()):4.2f}",
            flush=True,
        )
    best = min(scan, key=lambda k: abs(scan[k]))
    res = {"scan_cents_mean": scan}
    for tag, geo in (
        ("published", PUBLISHED),
        ("funnel", FUNNEL),
        ("fitted", horn.Geometry(slide_m=best)),
        ("horn.py", horn.Geometry()),
    ):
        c, d = nine(geo)
        res[tag] = {"slide_m": geo.slide_m,
                    "cup_m": None if geo.mouthpiece is None else geo.mouthpiece.cup_m,
                    "cents": c.round(1).tolist(), "db": d.round(1).tolist(),
                    "cents_mean": round(float(c.mean()), 1),
                    "cents_rms": round(float(np.sqrt((c**2).mean())), 1),
                    "db_rms": round(float(np.sqrt((d**2).mean())), 1)}  # fmt: skip
        print(tag, res[tag])
    save("fit", res)


def compare(pm: list, pr: list, n: int = 20) -> list[dict]:
    """The model's peaks against the measured ones, matched in order from the second resonance
    (the nearest measured peak within 6 %)."""
    rows = []
    for fm, zm in pm[:n]:
        near = [(fr, zr) for fr, zr in pr if abs(fr / fm - 1) < 0.06]
        if not near:
            rows.append({"f_hz": round(fm, 1), "z": round(zm, 1), "measured_hz": None})
            continue
        fr, zr = min(near, key=lambda q: abs(q[0] - fm))
        rows.append({"f_hz": round(fm, 1), "z": round(zm, 1), "measured_hz": round(fr, 1),
                     "measured_z": round(zr, 1), "cents": round(horn.cents(fm, fr), 1),
                     "db": round(20 * np.log10(zm / zr), 1)})  # fmt: skip
    return rows


def show(title: str, rows: list[dict]) -> dict:
    print(title)
    for r in rows:
        if r["measured_hz"] is None:
            print(f"  {r['f_hz']:7.1f} Hz {r['z']:5.1f} M   (no measured peak)")
        else:
            print(f"  {r['f_hz']:7.1f} Hz {r['z']:5.1f} M   measured {r['measured_hz']:7.1f} "
                  f"{r['measured_z']:5.1f}   {r['cents']:+6.1f} c {r['db']:+5.1f} dB")  # fmt: skip
    c = np.array([r["cents"] for r in rows if r["measured_hz"]])
    d = np.array([r["db"] for r in rows if r["measured_hz"]])
    summ = {
        "matched": int(c.size),
        "of": len(rows),
        "cents_mean": round(float(c.mean()), 1),
        "cents_rms_about_mean": round(float(c.std()), 1),
        "db_mean": round(float(d.mean()), 1),
        "db_rms": round(float(np.sqrt((d**2).mean())), 1),
    }
    print(f"  -> {summ}")
    return summ


def shifts(p_bare: list, p_hand: list) -> list[tuple[float, float, float]]:
    """Per bare peak: (Hz, the hand's shift in cents, its change of height in dB)."""
    out = []
    for fb, zb in p_bare:
        near = [(f, z) for f, z in p_hand if -0.07 < f / fb - 1 < 0.02]
        if near:
            f, z = min(near, key=lambda q: abs(q[0] - fb))
            out.append((round(fb, 1), round(horn.cents(f, fb), 1), round(20 * np.log10(z / zb), 1)))
    return out


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip


def step_bare() -> None:
    z = model(None)
    pm = peaks(F, z)
    res = {"model_peaks": pm}
    for name in ("paxman_bare", "alexander_bare", "yamaha_bare"):
        rows = compare(pm, peaks(*measured(name)))
        res[name] = {"rows": rows, "summary": show(f"bare horn, model against {name}", rows)}
    save("bare", res)


TUNE_PARTIALS = (3, 4, 5, 6, 8)  # the resonances a valve's interval is judged on


def resonances(geo: horn.Geometry, valves, hand: hb.Hand | None) -> dict[int, float]:
    """Resonance number -> Hz of the valved horn (numbered from the pedal as 1 by the open
    B flat series' places, each within a quarter tone of n x a mean spacing)."""
    pm = peaks(F_FIT, model(hand, geo, valves=valves, f=F_FIT), lo=95.0)
    down = float(np.dot(valves, horn.INTERVALS))
    base = horn.hz(horn.midi_of("A#1")) * 2 ** (-down / 12)
    out = {}
    for fp, _ in pm:
        n = int(round(fp / base))
        if n >= 2 and abs(horn.cents(fp, n * base)) < 80:
            out.setdefault(n, fp)
    return out


def step_valves(hand: hb.Hand | None) -> None:
    """Each loop's length, as a maker cuts its slide: with that valve alone the resonances
    ``TUNE_PARTIALS`` sit its interval under the open horn's (their mean, in cents)."""
    geo = horn.Geometry()
    open_res = resonances(geo, np.zeros(3), hand)
    loops = list(geo.loops_m)
    res = {"open_hz": open_res, "valves": []}
    for k in range(3):
        v = np.zeros(3)
        v[k] = 1.0
        if k == 2:  # the third slide is set with the second valve down (2-3 in tune: players'
            v[1] = 1.0  # practice; alone it would leave 2-3 10-20 c sharp)
        down = float(np.dot(v, horn.INTERVALS))

        def miss(length: float, k=k, v=v, down=down) -> float:
            g = horn.with_loops(geo, [length if j == k else loops[j] for j in range(3)])
            got = resonances(g, v, hand)
            c = [horn.cents(got[n], open_res[n]) + 100.0 * down
                 for n in TUNE_PARTIALS if n in got and n in open_res]  # fmt: skip
            return float(np.mean(c))

        a = loops[k]
        ca = miss(a)
        for _ in range(4):  # a longer loop is flatter: -1731 c per unit of length ratio
            total = 2.80 * 2 ** (down / 12)
            b = a + ca / 1731.0 * total
            cb = miss(b)
            print(
                f"  valve {k + 1}: loop {a * 1e3:7.2f} mm {ca:+6.2f} c -> "
                f"{b * 1e3:7.2f} mm {cb:+6.2f} c",
                flush=True,
            )
            a, ca = b, cb
            if abs(ca) < 0.3:
                break
        loops[k] = a
        res["valves"].append({"valve": k + 1, "loop_m": a, "miss_c": ca})
    res["loops_m"] = loops
    geo = horn.with_loops(geo, loops)
    # every combination's resonances against the tempered series (the open horn's own offsets
    # taken off: what the valves add)
    res["combos"] = {}
    for combo in horn._COMBOS[1:]:
        v = np.zeros(3)
        for j in combo:
            v[j - 1] = 1.0
        got = resonances(geo, v, hand)
        down = horn._COMBOS.index(combo)
        c = {n: round(horn.cents(got[n], open_res[n]) + 100.0 * down, 1)
             for n in (2, 3, 4, 5, 6, 8, 9, 10, 12) if n in got and n in open_res}  # fmt: skip
        res["combos"]["-".join(map(str, combo))] = c
        print(f"  valves {combo}: cents re the open horn's resonance less {down} semitones: {c}")
    save("valves", res)


F_TUNE = (4, 5, 6, 8, 10)  # the F side's resonances a valve's interval is judged on
SHARED = ((4, 3), (8, 6), (12, 9))  # (the F side's resonance, the B flat side's): one note


def numbered(geo: horn.Geometry, valves, hand: hb.Hand | None, base_hz: float,
             f: np.ndarray | None = None) -> dict[int, float]:  # fmt: skip
    """Resonance number -> Hz with ``valves`` down, numbered on the series of ``base_hz``
    (each within 80 c of its place)."""
    f = F_FIT if f is None else f
    out = {}
    for fp, _ in peaks(f, model(hand, geo, valves=valves, f=f), lo=75.0):
        n = int(round(fp / base_hz))
        if n >= 2 and abs(horn.cents(fp, n * base_hz)) < 80:
            out.setdefault(n, fp)
    return out


def step_fside(hand: hb.Hand | None) -> None:
    """The F side's loops (``horn.F_LOOPS_M``), as a maker cuts the slides: the thumb's so the
    open F side's resonances 4, 8, 12 are the open B flat side's 3, 6, 9 (``SHARED``); each
    valve's extra loop so the F side with that valve is its interval under the open F side
    on ``F_TUNE`` (the third with the second down, as on the B flat side). Then every F
    fingering against the tempered series, and the open F side against a measured one's
    (Dell 2010's Yamaha 668: another horn, so the two sides' interval is what is compared)."""
    from dataclasses import replace

    geo = replace(horn.Geometry(), f_loops_m=horn.F_LOOPS_M)
    n_v = geo.n_valves
    bb_hz, f_hz = horn.hz(horn.midi_of("A#1")), horn.hz(horn.midi_of("F1"))
    bb = numbered(geo, np.zeros(n_v), hand, bb_hz)
    loops = list(geo.f_loops_m)
    res = {"open_bflat_hz": bb, "loops": []}

    def tune(k: int, miss, total: float) -> None:
        a = loops[k]
        ca = miss(a)
        for _ in range(5):  # a longer loop is flatter: -1731 c per unit of length ratio
            b = a + ca / 1731.0 * total
            cb = miss(b)
            print(f"  F loop {k + 4}: {a * 1e3:7.2f} mm {ca:+6.2f} c -> {b * 1e3:7.2f} mm "
                  f"{cb:+6.2f} c", flush=True)  # fmt: skip
            a, ca = b, cb
            if abs(ca) < 0.3:
                break
        loops[k] = a
        res["loops"].append({"valve": k + 4, "loop_m": a, "miss_c": ca})

    def with_f(k: int, length: float) -> horn.Geometry:
        return replace(geo, f_loops_m=tuple(length if j == k else loops[j] for j in range(4)))

    def thumb_miss(length: float) -> float:
        got = numbered(with_f(0, length), horn.valve_vector(horn.f_side(), n_v), hand, f_hz)
        return float(np.mean([horn.cents(got[a], bb[b]) for a, b in SHARED
                              if a in got and b in bb]))  # fmt: skip

    tune(0, thumb_miss, 3.73)
    open_f = numbered(with_f(0, loops[0]), horn.valve_vector(horn.f_side(), n_v), hand, f_hz)
    res["open_f_hz"] = open_f
    for k in range(3):
        keys = (k + 1,) if k < 2 else (2, 3)  # the third is set with the second down
        down = float(sum(horn.INTERVALS[j - 1] for j in keys))
        v = horn.valve_vector(horn.f_side(keys), n_v)

        def miss(length: float, k=k, v=v, down=down) -> float:
            got = numbered(with_f(k + 1, length), v, hand, f_hz * 2 ** (-down / 12))
            return float(np.mean([horn.cents(got[n], open_f[n]) + 100.0 * down
                                  for n in F_TUNE if n in got and n in open_f]))  # fmt: skip

        tune(k + 1, miss, 3.73 * 2 ** (down / 12))
    res["f_loops_m"] = loops
    geo = replace(geo, f_loops_m=tuple(loops))
    print(f"F_LOOPS_M = {tuple(round(x, 4) for x in loops)}")
    res["combos"] = {}
    for down, combo in enumerate(horn.F_COMBOS):
        got = numbered(geo, horn.valve_vector(combo, n_v), hand, f_hz * 2 ** (-down / 12))
        c = {n: round(horn.cents(got[n], open_f[n]) + 100.0 * down, 1)
             for n in (3, 4, 5, 6, 8, 9, 10, 12) if n in got and n in open_f}  # fmt: skip
        res["combos"][horn.keys_of(combo)] = c
        print(f"  {horn.keys_of(combo)}: cents re the open F side's resonance less {down} "
              f"semitones: {c}")  # fmt: skip
    # The measured double horn: each side's resonances, and the interval between the sides on
    # the notes they share and by number (the model's bare bell against its bare bell).
    v_f = horn.valve_vector(horn.f_side(), n_v)
    pm_f = peaks(F, model(None, geo, valves=v_f), lo=60.0)
    pm_b = peaks(F, model(None, geo, valves=np.zeros(n_v)), lo=60.0)
    ym_f, ym_b = (
        peaks(*measured("yamaha_f_bare"), lo=60.0),
        peaks(*measured("yamaha_bare"), lo=60.0),
    )
    rows = compare(pm_f, ym_f)
    res["yamaha_f_bare"] = {
        "rows": rows,
        "summary": show("the open F side, model against yamaha_f_bare", rows),
    }
    rows = compare(pm_b, ym_b)
    res["yamaha_bare"] = {
        "rows": rows,
        "summary": show("the open B flat side (7 valves), against yamaha_bare", rows),
    }

    def series(pm: list, base: float) -> dict[int, float]:
        out = {}
        for fp, _ in pm:
            n = int(round(fp / base))
            if n >= 2 and abs(horn.cents(fp, n * base)) < 90:
                out.setdefault(n, fp)
        return out

    mf, mb = series(pm_f, f_hz), series(pm_b, bb_hz)
    yf, yb = series(ym_f, f_hz), series(ym_b, bb_hz)
    res["shared"] = []
    print("the two sides on the notes they share (the F side's resonance over the B flat's):")
    for a in range(4, 17, 4):
        b = 3 * a // 4
        if all((a in mf, b in mb, a in yf, b in yb)):
            row = {"f": a, "bflat": b, "model_c": round(horn.cents(mf[a], mb[b]), 1),
                   "yamaha_c": round(horn.cents(yf[a], yb[b]), 1)}  # fmt: skip
            res["shared"].append(row)
            print(f"  F {a} / B flat {b}: model {row['model_c']:+.1f} c, the Yamaha "
                  f"{row['yamaha_c']:+.1f} c")  # fmt: skip
    res["by_number"] = []
    print("the F side's resonance n under the B flat side's n (a fourth is 500 c):")
    for n in range(2, 13):
        if all((n in mf, n in mb, n in yf, n in yb)):
            row = {"n": n, "model_c": round(horn.cents(mb[n], mf[n]), 1),
                   "yamaha_c": round(horn.cents(yb[n], yf[n]), 1)}  # fmt: skip
            res["by_number"].append(row)
            print(f"  {n:2d}: model {row['model_c']:6.1f} c, the Yamaha {row['yamaha_c']:6.1f} c")
    d = np.array([r["model_c"] - r["yamaha_c"] for r in res["by_number"]])
    res["by_number_rms_c"] = round(float(np.sqrt((d**2).mean())), 1)
    print(f"  -> model less the Yamaha: mean {d.mean():+.1f} c, rms {res['by_number_rms_c']} c "
          f"over {d.size} resonances")  # fmt: skip
    # the hand on the F side: the normal hand's shifts against the cast hand's
    from tutti.brass import horn_lab as lab

    sh_m = shifts(pm_f, peaks(F, model(lab.HAND, geo, valves=v_f), lo=60.0))
    sh_y = shifts(ym_f, peaks(*measured("yamaha_f_hand"), lo=60.0))
    res["hand_shift_model"], res["hand_shift_yamaha"] = sh_m, sh_y
    print("the hand's shift on the open F side, per resonance (Hz: cents):")
    print("  model, the normal hand: " + " ".join(f"{f:.0f}:{c:+.0f}" for f, c, _d in sh_m[:14]))
    print("  the Yamaha, a cast hand: " + " ".join(f"{f:.0f}:{c:+.0f}" for f, c, _d in sh_y[:14]))
    save("fside", res)


def hand_report(tag: str, hand: hb.Hand, z_bare: np.ndarray) -> dict:
    z = model(hand)
    pm = peaks(F, z)
    sh = shifts(peaks(F, z_bare), pm)
    print(f"{tag}: the hand's shift per resonance (Hz: cents, dB)")
    print("   " + "  ".join(f"{f:.0f}:{c:+.0f},{d:+.1f}" for f, c, d in sh))
    print(f"   peaks over 600 Hz: {[(round(f), round(v, 1)) for f, v in pm if f > 600]}")
    return {"hand": {k: v for k, v in hand.__dict__.items() if k != "section"},
            "peaks": pm, "shifts": sh}  # fmt: skip


def in_order(pm: list, target: list, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Two peak lists matched in order from the second resonance (each list's peak nearest
    118 Hz) over ``n`` resonances: (cents, dB) of ``pm`` against ``target``."""
    k0 = int(np.argmin([abs(f - 118.0) for f, _ in pm]))
    k1 = int(np.argmin([abs(f - 118.0) for f, _ in target]))
    pairs = list(zip(pm[k0 : k0 + n], target[k1 : k1 + n], strict=False))
    c = np.array([horn.cents(a[0], b[0]) for a, b in pairs])
    d = np.array([20 * np.log10(a[1] / b[1]) for a, b in pairs])
    return c, d


def step_handfit(a) -> None:
    """The hand's shape fitted to the Paxman with its own player's hand (Benoit & Chick's
    Fig. 4): the fingertips' depth, how far the palm closes, where its seal begins and how
    long it is, on the frequencies and heights of resonances 2-14 (8 c counts as 1.5 dB)."""
    from scipy.optimize import minimize

    target = peaks(*measured("paxman_hand"), lo=60.0)
    lo = np.array([0.14, 0.0, 0.02, 0.03])
    hi = np.array([0.215, 1.0, 0.13, 0.13])
    log = []

    def hand_of(u) -> hb.Hand:
        v = np.clip(u, 0.0, 1.0) * (hi - lo) + lo
        return hb.Hand(tip_m=float(v[0]), cup=float(v[1]), leak=a.leak,
                       seal_from_m=float(v[2]), seal_m=float(v[3]))  # fmt: skip

    def cost(u) -> float:
        hand = hand_of(u)
        c, d = in_order(peaks(F, model(hand)), target, 13)
        j = float(np.mean((c / 8.0) ** 2) + np.mean((d / 1.5) ** 2))
        j += 10.0 * float(np.sum(np.clip(u - 1.0, 0.0, None) ** 2 + np.clip(-u, 0.0, None) ** 2))
        row = {"tip_m": hand.tip_m, "cup": hand.cup, "seal_from_m": hand.seal_from_m,
               "seal_m": hand.seal_m, "cents": c.round(1).tolist(), "db": d.round(1).tolist(),
               "cost": j}  # fmt: skip
        log.append(row)
        print(
            f"  tip {hand.tip_m * 1e3:5.1f} cup {hand.cup:.3f} seal {hand.seal_from_m * 1e3:5.1f}"
            f"+{hand.seal_m * 1e3:5.1f} mm: cents rms {np.sqrt((c**2).mean()):5.1f} "
            f"({' '.join(f'{v:+.0f}' for v in c)}) dB rms {np.sqrt((d**2).mean()):4.2f} "
            f"cost {j:.2f}",
            flush=True,
        )
        save(f"handfit_{a.tag}", {"leak": a.leak, "evals": log})
        return j

    x0 = (np.array([a.tip, a.cup, a.seal_from, a.seal]) - lo) / (hi - lo)
    simplex = x0 + np.vstack([np.zeros(4), 0.15 * np.eye(4)])
    minimize(cost, x0, method="Nelder-Mead",
             options={"maxfev": a.evals, "xatol": 0.01, "fatol": 0.02,
                      "initial_simplex": simplex})  # fmt: skip
    best = min(log, key=lambda r: r["cost"])
    print("best:", best)
    save(f"handfit_{a.tag}", {"leak": a.leak, "best": best, "evals": log})


def measured_shifts() -> dict:
    out = {}
    for bare, hand in (
        ("paxman_bare", "paxman_hand"),
        ("alexander_bare", "alexander_hand_a"),
        ("alexander_bare", "alexander_hand_b"),
        ("yamaha_bare", "yamaha_hand"),
    ):
        ph = peaks(*measured(hand))
        sh = shifts(peaks(*measured(bare)), ph)
        out[hand] = {"shifts": sh, "peaks": ph}
        print(f"measured {hand}: the hand's shift per resonance (Hz: cents, dB)")
        print("   " + "  ".join(f"{f:.0f}:{c:+.0f},{d:+.1f}" for f, c, d in sh))
        print(f"   peaks over 600 Hz: {[(round(f), round(v, 1)) for f, v in ph if f > 600]}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "step",
        choices=("bare", "fit", "valves", "fside", "hands", "hand", "handfit", "measured"),
    )
    ap.add_argument("--tip", type=float, default=0.15)
    ap.add_argument("--cup", type=float, default=0.0)
    ap.add_argument("--plug", action="store_true")
    ap.add_argument("--tips", default="0.12,0.15,0.18")
    ap.add_argument("--cups", default="0,0.3,0.6")
    ap.add_argument("--leak", type=float, default=0.02)
    ap.add_argument("--tag", default="sweep")
    ap.add_argument("--seal-from", type=float, default=0.060)
    ap.add_argument("--seal", type=float, default=0.050)
    ap.add_argument("--coarse", action="store_true", help="the bell every 20 Hz to 1 kHz (fast)")
    ap.add_argument("--evals", type=int, default=60)
    a = ap.parse_args()
    if a.coarse:
        global F_BEM, F
        F_BEM = np.arange(20.0, 1000.1, 20.0)
        F = np.arange(30.0, 960.0, 0.25)
    if a.step == "handfit":
        step_handfit(a)
    elif a.step == "bare":
        step_bare()
    elif a.step == "fit":
        step_fit()
    elif a.step == "valves":
        step_valves(None if a.tip <= 0 else hb.Hand(tip_m=a.tip, cup=a.cup, plug=a.plug))
    elif a.step == "fside":
        step_fside(None if a.tip <= 0 else hb.Hand(tip_m=a.tip, cup=a.cup, plug=a.plug))
    elif a.step == "measured":
        save("measured", measured_shifts())
    elif a.step == "hand":
        hand = hb.Hand(tip_m=a.tip, cup=a.cup, leak=a.leak, plug=a.plug)
        res = hand_report(f"tip {a.tip} cup {a.cup} leak {a.leak} plug {a.plug}", hand, model(None))
        print("   peaks:", [(round(f, 1), round(v, 1)) for f, v in res["peaks"]])
        rows = compare(res["peaks"], peaks(*measured("paxman_hand")))
        res["paxman_hand"] = show("with this hand, model against paxman_hand", rows)
        save(f"hand_tip{a.tip}_cup{a.cup}_leak{a.leak}{'_plug' if a.plug else ''}", res)
    else:
        zb = model(None)
        res = {"measured": measured_shifts(), "model": []}
        target = peaks(*measured("paxman_hand"), lo=60.0)
        for tip in (float(v) for v in a.tips.split(",")):
            for cup in (float(v) for v in a.cups.split(",")):
                hand = hb.Hand(tip_m=tip, cup=cup, leak=a.leak, plug=a.plug,
                               seal_from_m=a.seal_from, seal_m=a.seal)  # fmt: skip
                row = hand_report(
                    f"tip {tip} cup {cup} leak {a.leak} seal {a.seal_from}+{a.seal}", hand, zb
                )
                c, d = in_order(row["peaks"], target, 13)
                row["paxman_hand"] = {"cents": c.round(1).tolist(), "db": d.round(1).tolist()}
                print(
                    f"   against the Paxman with its player's hand, resonances 2-14: cents "
                    f"{' '.join(f'{v:+.0f}' for v in c)} (mean {c.mean():+.1f}, rms "
                    f"{np.sqrt((c**2).mean()):.1f}); dB {' '.join(f'{v:+.1f}' for v in d)} (rms "
                    f"{np.sqrt((d**2).mean()):.1f})",
                    flush=True,
                )
                res["model"].append(row)
        save(f"hands_{a.tag}", res)


if __name__ == "__main__":
    main()
