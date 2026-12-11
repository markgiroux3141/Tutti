"""The cello's tone against the Iowa MIS cello (docs/strings/CELLO_PLAN.md "CE4 radiation", "Tone").

``render``: the model plays each held note Iowa has at a dynamic (pp 0.2, mf 0.5, ff 0.8 on the
player's map; on Iowa's string, ``only_string``; seed per note; natural, no vibrato), 2.3 s, and
keeps the bridge force's spectrum over 0.8-1.9 s and the bow's motion there (S08's classification:
Helmholtz, multiple, ...). Cached in cache/strings/cello/ by the cello package's source.

``fit``: the radiation law (``body.Radiation``: A0's area, the other signature modes', the
statistical modes' level, knee and slope) fitted so the model's long-term spectrum over the notes
(each note's bridge force through the body's radiativity, summed in third octaves) matches
Iowa's, shape only (levels re their mean over the fit bands), the three dynamics together (mf
counted twice). The radiativity is linear in the areas, so the law is fitted without simulating
again. Writes config/strings/cello/radiation.json (``cello.RADIATION`` reads it).

``compare``: per dynamic, the third-octave LTAS of the model's radiated sound (with the law in
force) against Iowa's, the rms difference, the energy-referenced bands (re 400-1250 Hz) above
2.5 kHz, the share of notes in Helmholtz motion, and per note the fundamental's level re the
note's strongest harmonic (the low notes' weak fundamental, below A0).

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_tone.py render|fit|compare
        [--workers 12]

-> reports/strings/cello/tone/{fit,compare}.json, .png
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import optimize, signal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "cello" / "tone"
CACHE = ROOT / "cache" / "strings" / "cello"
VEL = {"pp": 0.2, "mf": 0.5, "ff": 0.8}
FS_REF = 44100.0
BANDS_HZ = 1000 * 2.0 ** (np.arange(-15, 13) / 3)  # 31.5 Hz .. 16 kHz
FIT = (BANDS_HZ > 70) & (BANDS_HZ < 11_000)
NPER = 1 << 14
SEG_S = (0.8, 1.9)
NAMES = ("air", "plate", "stat", "knee_hz", "slope")


def _key(radiation: bool = False) -> str:
    import ast

    # the package's syntax trees (formatting and comments don't re-render), the cello's configs
    h = hashlib.sha256()
    for p in sorted((ROOT / "tutti" / "strings" / "violin").glob("*.py")):
        h.update(ast.dump(ast.parse(p.read_text(encoding="utf-8"))).encode())
    from tutti.strings.violin import cello as ce

    if ce.ENGINE != "python":  # the loop's own sources (crates/, as the engines' build hashes them)
        from tutti.core import engines

        h.update(engines.source_hash().encode())
        spec = (ROOT / "tutti" / "strings" / "spec.py").read_text(encoding="utf-8")
        h.update(ast.dump(ast.parse(spec)).encode())  # the spec's route (SR5)
    # tuning.json: only its tension factors (the inputs; a --verify rewrites the measured cents)
    t = ROOT / "config" / "strings" / "cello" / "tuning.json"
    if t.exists():
        h.update(repr(json.loads(t.read_text(encoding="utf-8"))["tension_factor"]).encode())
    t = ROOT / "config" / "strings" / "cello" / "radiation.json"
    if radiation and t.exists():
        h.update(t.read_bytes())
    return h.hexdigest()[:12]


def _render_one(args: tuple[str, int, int]) -> dict:
    dyn, s, midi = args
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, VEL[dyn]), Event(2.0, midi, False)]
    seed = 1000 + midi + 100 * s
    ctl, plan = ce.perform_plan(ev, 2.3, seed=seed, natural=True, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    a, b = int(SEG_S[0] * fs), int(SEG_S[1] * fs)
    f, pf = signal.welch(out["bridge_n"][a:b], fs, nperseg=NPER)
    _f, pr = signal.welch(out["radiated"][a:b], fs, nperseg=NPER)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    p = plan.notes[0][2]
    return {
        "dyn": dyn,
        "string": s,
        "midi": midi,
        "place": [p.string, p.finger, p.offset, p.position],
        "motion": ce.classify_motion(out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs),
        "force_n": float(np.median(ctl.bow_force_n[a:b, s])),
        "speed_m_s": vb,
        "x_m": float(np.median(ctl.bow_x_m[a:b])),
        "bridge_psd": pf.astype(np.float32).tolist(),
        "radiated_psd": pr.astype(np.float32).tolist(),
        "rms_pa": float(np.sqrt(np.mean(out["radiated"][a:b] ** 2))),
    }


def iowa_notes() -> dict[str, list[tuple[int, int]]]:
    from tutti.strings.violin import cello_reference as cr

    return {d: sorted(cr.held_notes(d)) for d in VEL}


def render(workers: int, keyed: bool = False) -> dict:
    """``keyed`` False: the radiation's law left out of the key (the bridge force doesn't
    depend on it)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"tone_notes_{_key(radiation=keyed)}.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    jobs = [(d, s, m) for d, notes in iowa_notes().items() for s, m in notes]
    todo = [j for j in jobs if f"{j[0]}:{j[1]}:{j[2]}" not in have]
    print(f"{len(jobs)} notes, {len(todo)} to render")
    if todo:
        with ProcessPoolExecutor(workers) as ex:
            for k, r in enumerate(ex.map(_render_one, todo)):
                have[f"{r['dyn']}:{r['string']}:{r['midi']}"] = r
                if k % 10 == 0:
                    print(k, r["dyn"], r["string"], r["midi"], r["motion"], flush=True)
        path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
    return have


def _bands(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    out = np.zeros(BANDS_HZ.size)
    for i, c in enumerate(BANDS_HZ):
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out[i] = p[m].sum()
    return out


def iowa_bands() -> dict[str, np.ndarray]:
    """dyn -> the summed band power over its notes (linear), and per note."""
    from tutti.strings.violin import cello_reference as cr

    res = {}
    for d in VEL:
        per = {}
        for k, x in cr.held_notes(d).items():
            f, p = signal.welch(x - x.mean(), FS_REF, nperseg=min(1 << 13, x.size))
            per[k] = _bands(f, p)
        res[d] = per
    return res


def radiativity_basis(f: np.ndarray, unit: int | None = None):
    """Per mode, the radiativity of a unit-area mode (Pa/N at 1 m, complex) on ``f``: the body's
    pressure is linear in the areas, so a law's radiativity is ``areas @ basis``."""
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce

    unit = ce.BODY_UNIT if unit is None else unit
    modes = bd.unit_modes(ce.BODY, unit)
    ones = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, 1.0) for m in modes]
    body = bd.state_space(ce.BODY, ones)
    ev, vec = np.linalg.eig(body.a)
    right = np.linalg.solve(vec, body.b)
    s = 2j * math.pi * f
    resp = 1.0 / (s[:, None] - ev[None, :]) * right[None, :]  # (f, states)
    n = len(modes)
    basis = np.zeros((n, f.size), dtype=complex)
    for i in range(n):
        # cp for mode i alone: rho A / (4 pi r) times its acceleration row
        cp = bd.RHO_AIR / (4 * math.pi) * body.a[2 * i + 1]
        basis[i] = resp @ (cp @ vec)
    return modes, basis


def areas(modes, law) -> np.ndarray:
    from tutti.strings.violin import cello as ce

    names = {m.name for m in ce.BODY.signature}
    out = []
    for m in modes:
        if m.name == "A0":
            out.append(m.area_m2 * law.air)
        elif m.name in names:
            out.append(m.area_m2 * law.plate)
        else:
            out.append(m.area_m2 * law.stat_scale(m.f_hz))
    return np.array(out)


X0 = np.array([0.0, 0.0, 0.0, math.log(3000.0), 1.0])
# a negative slope: the statistical areas rising as f^|slope| up to the knee, then flat (a plate
# radiating more efficiently toward coincidence)
LO = np.array([math.log(0.05), math.log(0.05), math.log(0.05), math.log(300.0), -3.0])
HI = np.array([math.log(20.0), math.log(20.0), math.log(20.0), math.log(12_000.0), 3.0])


def law_of(x: np.ndarray, source: str = ""):
    from tutti.strings.violin import body as bd

    return bd.Radiation(*(float(math.exp(v)) for v in x[:4]), float(x[4]), source)


def _model_bands(notes: list[dict], f: np.ndarray, rad2: np.ndarray) -> np.ndarray:
    tot = np.zeros(BANDS_HZ.size)
    for r in notes:
        tot += _bands(f, np.asarray(r["bridge_psd"]) * rad2)
    return tot


def _shape(b: np.ndarray) -> np.ndarray:
    d = 10 * np.log10(np.maximum(b, 1e-30))
    return d - d[FIT].mean()


def fit(workers: int) -> dict:
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    have = render(workers, keyed=False)
    f = np.fft.rfftfreq(NPER, 1 / en.FS_SIM)
    modes, basis = radiativity_basis(f)
    iowa = iowa_bands()
    by = {
        d: [r for r in have.values() if r["dyn"] == d and (r["string"], r["midi"]) in iowa[d]]
        for d in VEL
    }
    real = {d: _shape(sum(iowa[d][(r["string"], r["midi"])] for r in by[d])) for d in VEL}
    weight = {"pp": 1.0, "mf": 2.0, "ff": 1.0}

    def resid(x):
        law = law_of(x)
        rad2 = np.abs(areas(modes, law) @ basis) ** 2
        out = []
        for d in VEL:
            dd = (_shape(_model_bands(by[d], f, rad2)) - real[d])[FIT]
            out.append(math.sqrt(weight[d]) * (dd - dd.mean()))
        return np.concatenate(out)

    r0 = resid(np.array([0.0, 0.0, 0.0, math.log(1e9), 0.0]))
    sol = optimize.least_squares(resid, X0, bounds=(LO, HI))
    src = (
        "fitted to the Iowa MIS cello (pp / mf / ff held notes, anechoic) by scripts/strings/"
        f"cello_tone.py fit: {sum(len(v) for v in by.values())} notes' bridge forces through the "
        "body's radiativity, the third-octave LTAS' shape 70 Hz-11 kHz, mf weighted x 2"
    )
    law = law_of(sol.x, src)
    rec = {
        "air": law.air,
        "plate": law.plate,
        "stat": law.stat,
        "knee_hz": law.knee_hz,
        "slope": law.slope,
        "unit": ce.BODY_UNIT,
        "source": src,
    }
    path = ROOT / "config" / "strings" / "cello" / "radiation.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")
    nb = int(np.sum(FIT))
    per = {}
    rad2 = np.abs(areas(modes, law) @ basis) ** 2
    rad2_0 = np.abs(areas(modes, law_of(np.array([0, 0, 0, math.log(1e9), 0.0]))) @ basis) ** 2
    for d in VEL:
        m1 = _shape(_model_bands(by[d], f, rad2))
        m0 = _shape(_model_bands(by[d], f, rad2_0))
        d1 = (m1 - real[d])[FIT]
        d0 = (m0 - real[d])[FIT]
        per[d] = {
            "notes": len(by[d]),
            "rms_db_before": round(float(np.std(d0)), 2),
            "rms_db_after": round(float(np.std(d1)), 2),
            "model_db": m1.round(2).tolist(),
            "model_before_db": m0.round(2).tolist(),
            "iowa_db": real[d].round(2).tolist(),
        }
    summary = {
        **rec,
        "rms_db_before": round(float(np.sqrt(np.mean(r0**2))), 2),
        "rms_db_after": round(float(np.sqrt(np.mean(sol.fun**2))), 2),
        "bands": nb,
        "bands_hz": BANDS_HZ.round(1).tolist(),
        "by_dynamic": per,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fit.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    _plot(summary, OUT / "fit.png", "the radiation fit (shape, re the mean over 70 Hz-11 kHz)")
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k not in ("by_dynamic", "bands_hz")}, indent=1
        )
    )
    for d, v in per.items():
        print(d, v["notes"], "rms", v["rms_db_before"], "->", v["rms_db_after"])
    return summary


def _plot(s: dict, path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    bands = np.array(s["bands_hz"])
    for ax, (d, v) in zip(axs, s["by_dynamic"].items(), strict=False):
        ax.semilogx(bands, v["iowa_db"], "k-o", ms=3, label="Iowa")
        if "model_before_db" in v:
            ax.semilogx(
                bands, v["model_before_db"], ":", color="0.5", label="model, provisional areas"
            )
        ax.semilogx(bands, v["model_db"], "-o", ms=3, color="C3", label="model")
        ax.set_title(f"{d}: {v['notes']} notes, rms {v.get('rms_db_after', v.get('rms_db'))} dB")
        ax.set_xlim(50, 14000)
        ax.set_ylim(-45, 20)
        ax.grid(alpha=0.3)
        ax.set_xlabel("Hz")
    axs[0].set_ylabel("dB (third octaves)")
    axs[0].legend(fontsize=8)
    fig.suptitle(f"Cello vs Iowa MIS: {title}")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def compare(workers: int) -> dict:
    """The notes' radiated sound against Iowa: each note's bridge force through the radiativity
    with the law in force now (``cello.RADIATION``; the body is linear, so this is the rendered
    sound's spectrum for that law without rendering again)."""
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en

    have = render(workers, keyed=False)
    f = np.fft.rfftfreq(NPER, 1 / en.FS_SIM)
    modes, basis = radiativity_basis(f)
    rad2 = np.abs(areas(modes, ce.RADIATION) @ basis) ** 2
    for r in have.values():
        r["radiated_psd"] = np.asarray(r["bridge_psd"]) * rad2
    iowa = iowa_bands()
    res = {"bands_hz": BANDS_HZ.round(1).tolist(), "by_dynamic": {}}
    for d in VEL:
        notes = [r for r in have.values() if r["dyn"] == d and (r["string"], r["midi"]) in iowa[d]]
        mdl = _shape(sum(_bands(f, np.asarray(r["radiated_psd"])) for r in notes))
        real = _shape(sum(iowa[d][(r["string"], r["midi"])] for r in notes))
        dd = (mdl - real)[FIT]
        motions = [r["motion"] for r in notes]
        fund = []
        for r in notes:
            f0 = 440 * 2 ** ((r["midi"] - 69) / 12)
            p = np.asarray(r["radiated_psd"])
            hs = [p[np.abs(f - h * f0) <= max(0.03 * h * f0, 6.0)].max() for h in range(1, 9)]
            fund.append((r["string"], r["midi"], round(float(10 * np.log10(hs[0] / max(hs))), 1)))
        res["by_dynamic"][d] = {
            "notes": len(notes),
            "rms_db": round(float(np.std(dd)), 2),
            "helmholtz_share": round(motions.count("helmholtz") / max(len(motions), 1), 3),
            "motions": {k: motions.count(k) for k in set(motions)},
            "mean_rms_pa": round(float(np.mean([r["rms_pa"] for r in notes])), 4),
            "fundamental_re_strongest_db": fund,
            "model_db": mdl.round(2).tolist(),
            "iowa_db": real.round(2).tolist(),
        }
        print(
            d,
            len(notes),
            "rms",
            res["by_dynamic"][d]["rms_db"],
            "helmholtz",
            res["by_dynamic"][d]["helmholtz_share"],
            res["by_dynamic"][d]["motions"],
            "level",
            res["by_dynamic"][d]["mean_rms_pa"],
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "compare.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    _plot(res, OUT / "compare.png", "radiated sound of the rendered notes")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("render", "fit", "compare"))
    ap.add_argument("--workers", type=int, default=int(os.environ.get("CELLO_WORKERS", "12")))
    a = ap.parse_args()
    {"render": render, "fit": fit, "compare": compare}[a.what](a.workers)


if __name__ == "__main__":
    main()
