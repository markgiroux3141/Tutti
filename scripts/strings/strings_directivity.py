"""The viola, the cello and the double bass heard from every side (DM6 of
docs/strings/VIOLIN_DIRECTIVITY_PLAN.md): the violin's method (``tutti.strings.violin.directivity``)
on each instrument's own body (``tutti.strings.directivity_kinds``), fitted to TU Berlin's played
instruments (Shabtai et al. 2017: order-4 spherical harmonics per third octave and per partial,
a player holding the instrument; the reader is ``violin_directivity.py``'s).

- ``holds``: each instrument's documented hold against the side its measured pattern leans to
  (the power pattern's first moment per third octave), the record behind ``Kind.hold``;
- ``fit INSTRUMENT``: rho_inf and the onset the violin's
  (``config/strings/violin/directivity.json``), the transition f_t scaled from the violin's 800 Hz
  by the bodies' lengths (``f_t_hz``), and the shared lean beta per octave 250 Hz-4 kHz (three
  third octaves' power each; single third octaves hold too few modes to converge) fitted by a
  damped fixed point so the mean over ``UNITS`` draws of D (the rms over the top's half-sphere over
  the back's, the instrument's frame) meets TU Berlin's own D (the geometric mean of its ff and
  pp, clamped inside a cardioid's sqrt 7), held from the first octave's lower edge down to 177 Hz
  and all-round below. **TU Berlin's D includes its player**
  (the violin's: 1.6-2.0 at 2-4 kHz against Bissinger's 17 violins' 1.47-1.61 without one), so the
  lean fitted here carries the player's shadow behind the instrument;
- ``save INSTRUMENT "<note>"``: the fit -> ``config/strings/<instrument>/directivity.json``;
- ``screen INSTRUMENT``: against TU Berlin per third octave, the D (ff, pp) and the pattern's
  correlation with ours (dB over 400 directions, the median over the units); per partial (its
  single notes, ff, uncentred), the ratio along the strings (+y) over out of the top (+z): its
  spread (p10-p90) and median per band, ours at the same frequencies. ``violin`` screens the violin
  the same way, the yardstick.

    PYTHONPATH=. uv run python scripts/strings/strings_directivity.py holds
    PYTHONPATH=. uv run python scripts/strings/strings_directivity.py fit cello
    PYTHONPATH=. uv run python scripts/strings/strings_directivity.py save cello "<note>"
    PYTHONPATH=. uv run python scripts/strings/strings_directivity.py screen cello

-> reports/strings/directivity/holds.json; reports/strings/<instrument>/directivity/ (fit.json,
   screen.json); config/strings/<instrument>/directivity.json
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))

FIT_LO_HZ, FIT_HI_HZ = 190.0, 5100.0  # TU Berlin's third octaves 198 Hz-5.04 kHz
BETA_MAX = 1.0  # a cardioid, either way (the violin's cap)
UNITS_EXTRA = tuple(range(1, 17))  # the default draw plus these
SPREAD_BANDS = ((300, 600), (600, 1000), (1000, 2000), (2000, 4000), (4000, 4950))


def out_dir(name: str) -> Path:
    return ROOT / "reports" / "strings" / name / "directivity"


def config(name: str) -> Path:
    return ROOT / "config" / "strings" / name / "directivity.json"


def j(x) -> str:
    return json.dumps(x, indent=1) + "\n"


def write(p: Path, x) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(j(x), encoding="utf-8", newline="\n")


# ---- TU Berlin ----------------------------------------------------------------------------------


def tub_bands(k, dyn: str, dirs_inst: np.ndarray):
    """(the third octaves' centres, |p|^2 at the instrument-frame directions per band (D, B))."""
    import violin_directivity as vd

    r = vd.tub_load(f"ThirdOctaves/{k.tub}_modern_et_{dyn}.mat")
    fc = np.asarray(r.bands.center_frequencies, dtype=float)
    u = dirs_inst @ k.hold().T
    y = vd._ylm_matrix(np.arccos(np.clip(u[:, 2], -1, 1)), np.arctan2(u[:, 1], u[:, 0]))
    return fc, np.abs(y @ np.asarray(r.pnm)) ** 2


def d_of_p2(p2: np.ndarray, dirs: np.ndarray) -> np.ndarray:
    """D from |p|^2 over directions (D, ...): the top half (z > 0) over the back's, rms."""
    top = dirs[:, 2] > 0
    return np.sqrt(p2[top].mean(axis=0) / p2[~top].mean(axis=0))


def holds() -> dict:
    """Each instrument's hold against its measured pattern's lean (the power's first moment)."""
    import violin_directivity as vd

    from tutti.strings import directivity_kinds as dk

    dirs = vd.sphere(2000)
    y = vd._ylm_matrix(np.arccos(dirs[:, 2]), np.arctan2(dirs[:, 1], dirs[:, 0]))
    out = {}
    for name, k in dk.KINDS.items():
        z = k.hold()[:, 2]
        r = vd.tub_load(f"ThirdOctaves/{k.tub}_modern_et_ff.mat")
        fc = np.asarray(r.bands.center_frequencies, dtype=float)
        rows = []
        for jb, f in enumerate(fc):
            if f < 190 or f > 8100:
                continue
            p2 = np.abs(y @ r.pnm[:, jb]) ** 2
            v = (p2[:, None] * dirs).sum(axis=0)
            v /= np.linalg.norm(v)
            rows.append(
                {
                    "hz": round(float(f)),
                    "lean_az_deg": round(math.degrees(math.atan2(v[1], v[0]))),
                    "lean_el_deg": round(90 - math.degrees(math.acos(v[2]))),
                    "deg_from_top_normal": round(math.degrees(math.acos(float(v @ z)))),
                }
            )
        mid = [r_["deg_from_top_normal"] for r_ in rows if 1000 <= r_["hz"] <= 4000]
        out[name] = {
            "hold_source": k.hold_source,
            "top_normal_room": [round(float(x), 3) for x in z],
            "scroll_room": [round(float(x), 3) for x in k.hold()[:, 1]],
            "deg_from_top_normal_1_4khz_median": float(np.median(mid)),
            "bands": rows,
        }
        print(f"{name:7s} the measured lean 1-4 kHz, deg from the top's normal: {mid}")
    write(ROOT / "reports" / "strings" / "directivity" / "holds.json", out)
    return out


# ---- the model ----------------------------------------------------------------------------------


@dataclasses.dataclass
class Unit:
    unit: int
    modes: list
    h: np.ndarray  # (F, modes): mode_responses on the bands' grids
    area: np.ndarray


def units_of(k, f: np.ndarray, units) -> list[Unit]:
    from tutti.strings.violin import directivity as dv

    out = []
    for u in units:
        modes = k.modes(u)
        build = k.build(u)
        h = dv.mode_responses(modes, f, build=None if k.name in ("violin", "viola") else build)
        out.append(Unit(u, modes, h, np.array([m.area_m2 for m in modes])))
    return out


def model_p2(k, un: Unit, law, dirs: np.ndarray) -> np.ndarray:
    """|p|^2 (F, D) of one draw under ``law`` at the directions (the instrument's frame)."""
    from tutti.strings.violin import directivity as dv

    b, _ = dv.leans(un.modes, un.unit, law, stream=k.stream)
    au = un.area[:, None] + b @ (dirs - dv.U0[None, :]).T
    return np.abs(un.h @ au) ** 2


def band_grid(fc: np.ndarray, n: int = 21) -> np.ndarray:
    return np.concatenate([np.geomspace(f * 2 ** (-1 / 6), f * 2 ** (1 / 6), n) for f in fc])


def law0(k):
    from tutti.strings import directivity_kinds as dk
    from tutti.strings.violin import directivity as dv

    vl = dv.law("violin")
    return dataclasses.replace(
        vl,
        f_t_hz=dk.f_t_hz(k, vl.f_t_hz),
        source=f"the violin's rho_inf {vl.rho_inf} and onset {vl.onset}; f_t the violin's "
        f"{vl.f_t_hz:g} Hz x 0.355 / {k.body_length_m} m",
    )


def octaves(p2: np.ndarray) -> np.ndarray:
    """Third octaves' |p|^2 (D, 3 x O) summed in threes: (D, O)."""
    return p2.reshape(p2.shape[0], -1, 3).sum(axis=2)


def model_d(k, units: list[Unit], law, dirs, nb: int, n: int = 21) -> np.ndarray:
    """The draws' mean D per octave (the third octaves' grids of ``n`` points each)."""
    ds = []
    for un in units:
        p2 = model_p2(k, un, law, dirs).reshape(nb, n, -1).mean(axis=1)  # (B, D)
        ds.append(d_of_p2(octaves(p2.T), dirs))
    return np.mean(ds, axis=0)


def fit(name: str) -> dict:
    import violin_directivity as vd

    from tutti.strings import directivity_kinds as dk
    from tutti.strings.violin import directivity as dv

    k = dk.kind(name)
    dirs = vd.sphere(160)
    fc, p2ff = tub_bands(k, "ff", dirs)
    _, p2pp = tub_bands(k, "pp", dirs)
    sel = (fc >= FIT_LO_HZ) & (fc <= FIT_HI_HZ)  # 15 third octaves: five octaves 250 Hz-4 kHz
    fc = fc[sel]
    oc = fc[1::3]
    d_ff = d_of_p2(octaves(p2ff[:, sel]), dirs)
    d_pp = d_of_p2(octaves(p2pp[:, sel]), dirs)
    target = np.sqrt(d_ff * d_pp)
    units = units_of(k, band_grid(fc), (k.default_unit(), *UNITS_EXTRA))
    base = law0(k)
    # a damped fixed point (neighbouring octaves share modes through beta's interpolation); a D
    # past a cardioid's (sqrt 7) has no first-order lean: inverted at the cardioid's
    d_max = 0.99 * math.sqrt(7.0)

    def bfd(d: np.ndarray) -> np.ndarray:
        return dv.beta_from_d(np.clip(d, 1 / d_max, d_max))

    beta = np.clip(bfd(target), -BETA_MAX, BETA_MAX)
    best = (math.inf, beta, None)
    # the lean from the fitted range's lower edge (the first octave's, held), all-round below
    edge_hz = float(oc[0] / math.sqrt(2))
    for it in range(12):
        lw = dataclasses.replace(
            base, beta_hz=(edge_hz, *oc.tolist()), beta=(float(beta[0]), *beta.tolist())
        )
        dm = model_d(k, units, lw, dirs, fc.size)
        err = float(np.sqrt(np.mean((20 * np.log10(dm / target)) ** 2)))
        print(f"{name} iteration {it}: D off by {err:.2f} dB rms", flush=True)
        if err < best[0]:
            best = (err, beta.copy(), dm)
        step = bfd(target) - bfd(dm)
        beta = np.clip(beta + 0.5 * step, -BETA_MAX, BETA_MAX)
    err, beta, dm = best
    res = {
        "instrument": name,
        "units": [u.unit for u in units],
        "law0": {"rho_inf": base.rho_inf, "f_t_hz": base.f_t_hz, "onset": base.onset},
        "length": {"m": k.body_length_m, "source": k.length_source},
        "hold": k.hold_source,
        "octaves_hz": oc.tolist(),
        "tub_d_ff": d_ff.tolist(),
        "tub_d_pp": d_pp.tolist(),
        "target_d": target.tolist(),
        "beta": beta.tolist(),
        "beta_hz_law": [edge_hz, *oc.tolist()],
        "beta_law": [float(beta[0]), *beta.tolist()],
        "model_d": dm.tolist(),
        "e_d_db": err,
    }
    write(out_dir(name) / "fit.json", res)
    for f, t, m, b in zip(oc, target, dm, beta, strict=True):
        print(f"  {f:6.0f} Hz  TU Berlin D {t:4.2f}  model {m:4.2f}  beta {b:+.2f}")
    print(f"D off by {err:.2f} dB rms")
    return res


def save(name: str, note: str) -> None:
    from tutti.strings.violin import directivity as dv

    res = json.loads((out_dir(name) / "fit.json").read_text(encoding="utf-8"))
    write(
        config(name),
        {
            "rho_inf": res["law0"]["rho_inf"],
            "f_t_hz": res["law0"]["f_t_hz"],
            "onset": res["law0"]["onset"],
            "beta_hz": res["beta_hz_law"],
            "beta": res["beta_law"],
            "window_oct": dv.LAW.window_oct,
            "source": note,
        },
    )
    print("->", config(name))


# ---- the screen -------------------------------------------------------------------------------


def single_ratios(k, dyn: str = "ff") -> np.ndarray:
    """TU Berlin's partials: (frequency, 20 log10 |p(+y)| / |p(+z)|), the instrument's frame."""
    import violin_directivity as vd

    r = vd.tub_load(f"SingleTones/non_centered/{k.tub}_modern_et_{dyn}.mat")
    fr = np.asarray(r.frequencies, dtype=float)
    pnm = np.asarray(r.pnm)
    u = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]) @ k.hold().T
    y = vd._ylm_matrix(np.arccos(np.clip(u[:, 2], -1, 1)), np.arctan2(u[:, 1], u[:, 0]))
    rows = []
    for n in range(fr.shape[0]):
        for h in range(fr.shape[1]):
            f = fr[n, h]
            c = pnm[:, h, n]
            if not np.isfinite(f) or f <= 0 or not np.all(np.isfinite(c)):
                continue
            p = np.abs(y @ c)
            if p.min() > 0:
                rows.append((f, 20 * np.log10(p[0] / p[1])))
    return np.array(rows)


def spread(rows: np.ndarray) -> dict:
    out = {}
    for lo, hi in SPREAD_BANDS:
        s = rows[(rows[:, 0] >= lo) & (rows[:, 0] < hi), 1]
        if s.size >= 8:
            p10, p50, p90 = np.percentile(s, [10, 50, 90])
            out[f"{lo}-{hi}"] = {
                "n": int(s.size),
                "spread_db": round(float(p90 - p10), 1),
                "median_db": round(float(p50), 1),
            }
    return out


def screen(name: str) -> dict:
    import violin_directivity as vd

    from tutti.strings import directivity_kinds as dk
    from tutti.strings.violin import directivity as dv

    k = dk.kind(name)
    lw = dv.law(name)
    dirs = vd.sphere(400)
    fc, p2ff = tub_bands(k, "ff", dirs)
    _, p2pp = tub_bands(k, "pp", dirs)
    sel = (fc >= FIT_LO_HZ) & (fc <= FIT_HI_HZ)
    fc, p2ff, p2pp = fc[sel], p2ff[:, sel], p2pp[:, sel]
    units = units_of(k, band_grid(fc), (k.default_unit(), *range(1, 9)))
    per_unit = [model_p2(k, un, lw, dirs).reshape(fc.size, 21, -1).mean(axis=1) for un in units]
    rows = []
    for jb, f in enumerate(fc):
        cors = [
            float(np.corrcoef(10 * np.log10(p[jb]), 10 * np.log10(p2ff[:, jb]))[0, 1])
            for p in per_unit
        ]
        dm = [float(d_of_p2(p[jb][:, None], dirs)[0]) for p in per_unit]
        rows.append(
            {
                "hz": round(float(f)),
                "tub_d_ff": round(float(d_of_p2(p2ff[:, jb : jb + 1], dirs)[0]), 2),
                "tub_d_pp": round(float(d_of_p2(p2pp[:, jb : jb + 1], dirs)[0]), 2),
                "model_d_mean": round(float(np.mean(dm)), 2),
                "pattern_r_median": round(float(np.median(cors)), 2),
            }
        )
    # the partials: TU Berlin's against ours at the same frequencies (per draw, the median spread)
    tub = single_ratios(k)
    f_s = tub[:, 0]
    mine = []
    for un in units_of(k, f_s, (k.default_unit(), *range(1, 9))):
        b, _ = dv.leans(un.modes, un.unit, lw, stream=k.stream)
        pp = un.h @ (un.area[:, None] + b @ (np.array([[0, 1.0, 0], [0, 0, 1.0]]) - dv.U0).T)
        mine.append(spread(np.stack([f_s, 20 * np.log10(np.abs(pp[:, 0]) / np.abs(pp[:, 1]))], 1)))
    model_spread = {
        band: {
            "spread_db": round(float(np.median([m[band]["spread_db"] for m in mine])), 1),
            "median_db": round(float(np.median([m[band]["median_db"] for m in mine])), 1),
        }
        for band in mine[0]
    }
    res = {
        "instrument": name,
        "law": lw.source,
        "f_t_hz": lw.f_t_hz,
        "third_octaves": rows,
        "partials_neck_over_top": {"tub_ff": spread(tub), "model_units_median": model_spread},
    }
    write(out_dir(name) / "screen.json", res)
    print(f"{name}: {lw.source}")
    for r in rows:
        print(
            f"  {r['hz']:5d} Hz  D TU Berlin ff {r['tub_d_ff']:4.2f} pp {r['tub_d_pp']:4.2f}  "
            f"model {r['model_d_mean']:4.2f}  pattern r {r['pattern_r_median']:+.2f}"
        )
    print("  partials, +y over +z (TU Berlin ff | model):")
    for band, v in spread(tub).items():
        m = model_spread.get(band, {})
        m_spread = m.get("spread_db", float("nan"))
        m_median = m.get("median_db", float("nan"))
        print(
            f"    {band:>9s} Hz  spread {v['spread_db']:5.1f} | {m_spread:5.1f}"
            f"  median {v['median_db']:+5.1f} | {m_median:+5.1f}  (n {v['n']})"
        )
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("holds")
    for c in ("fit", "screen"):
        a = sub.add_parser(c)
        a.add_argument("instrument", choices=("violin", "viola", "cello", "bass"))
    s = sub.add_parser("save")
    s.add_argument("instrument", choices=("viola", "cello", "bass"))
    s.add_argument("note")
    args = ap.parse_args()
    if args.cmd == "holds":
        holds()
    elif args.cmd == "fit":
        fit(args.instrument)
    elif args.cmd == "save":
        save(args.instrument, args.note)
    else:
        screen(args.instrument)


if __name__ == "__main__":
    main()
