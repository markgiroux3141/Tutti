"""VA4: the viola's tone against the real violas (docs/strings/VIOLA_PLAN.md VA4; the cello's
``cello_tone.py`` / ``cello_reference_check.py`` methods).

``refs``: the references against each other before anything is fitted (the cello's lesson: Iowa's
cello was the bright outlier). For each dynamic, the notes (by pitch) that Iowa 1996, Iowa 2012, the
Philharmonia violist and TinySOL all hold; each note's middle half as a third-octave spectrum,
normalized to its own power (shape, not level), summed over the notes, in dB re its mean over 70
Hz-11 kHz. The consensus is the mean of the four in dB; each reference's distance from the others'
mean (it held out) says which is the outlier. URMP's violists (the stems, whole; a room) beside
them.

``render``: the model holds a fixed set of notes (``NOTES``: offsets 0 2 4 7 9 12 on each string) at
pp / mf / ff (velocities 0.2 / 0.5 / 0.8), on that string (``only_string``), natural, no vibrato,
2.3 s, seed per note; keeps the bridge force's and the radiated sound's spectra over 0.8-1.9 s, the
motion and the level. Cached in cache/strings/viola/ by the viola package's and the violin's
sources.

``fit``: the radiation law (``body.Radiation``) so the model's summed shape (each note's bridge
force through the body's radiativity, normalized as the references') matches a target reference's
(``--to``, default the consensus), the three dynamics together (mf x 2); writes
config/strings/viola/radiation.json.

``compare``: the model (the law in force) against every reference per dynamic: rms dB over the
bands, and the Helmholtz share and held pitch of the notes.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/viola_tone.py
    refs|render|fit|compare
        [--workers 8] [--to consensus|iowa96|iowa12|phil|tinysol]
-> reports/strings/viola/tone/{refs,fit,compare}.json, .png
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import optimize, signal

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = ROOT / "reports" / "strings" / "viola" / "tone"
CACHE = ROOT / "cache" / "strings" / "viola"
VEL = {"pp": 0.2, "mf": 0.5, "ff": 0.8}
REFS = ("iowa96", "iowa12", "phil", "tinysol")
FS_REF = {"iowa96": 44100.0, "iowa12": 96000.0, "phil": 44100.0, "tinysol": 44100.0}
BANDS_HZ = 1000 * 2.0 ** (np.arange(-15, 13) / 3)  # 31.5 Hz .. 16 kHz
# from the 125 Hz band (the viola's lowest note, C3, is 131 Hz): below it the references hold only
# their rooms' rumble (13 dB over a model with nothing there)
FIT = (BANDS_HZ > 110) & (BANDS_HZ < 11_000)
NPER = 1 << 14
SEG_S = (0.8, 1.9)
OFFSETS = (0, 2, 4, 7, 9, 12)
NOTES = [(s, m + o) for s, m in enumerate((48, 55, 62, 69)) for o in OFFSETS]


def _bands(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    out = np.zeros(BANDS_HZ.size)
    for i, c in enumerate(BANDS_HZ):
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out[i] = p[m].sum()
    return out


def _norm(b: np.ndarray) -> np.ndarray:
    return b / max(b[FIT].sum(), 1e-30)


def _shape(b: np.ndarray) -> np.ndarray:
    d = 10 * np.log10(np.maximum(b, 1e-30))
    return d - d[FIT].mean()


def ref_bands(ref: str, dyn: str) -> dict[int, np.ndarray]:
    """midi -> the note's normalized band power (the mean over the strings that hold it)."""
    from tutti.strings.viola import reference as vr

    d = "mf" if (ref == "phil" and dyn == "mf") else dyn
    per: dict[int, list[np.ndarray]] = {}
    for (_s, m), x in vr.held_notes(ref, d).items():
        f, p = signal.welch(x - x.mean(), FS_REF[ref], nperseg=min(1 << 13, x.size))
        per.setdefault(m, []).append(_norm(_bands(f, p)))
    return {m: np.mean(v, axis=0) for m, v in per.items()}


def urmp_bands() -> np.ndarray:
    import soundfile as sf

    from tutti.strings.viola import reference as vr

    tot = np.zeros(BANDS_HZ.size)
    for wav, _notes in vr.urmp_stems():
        x, fs = sf.read(wav)
        x = x if x.ndim == 1 else x.mean(axis=1)
        f, p = signal.welch(x - x.mean(), fs, nperseg=1 << 13)
        tot += _norm(_bands(f, p))
    return tot


def cmd_refs() -> dict:
    res = {"bands_hz": BANDS_HZ.round(1).tolist(), "by_dynamic": {}}
    for dyn in VEL:
        bands = {r: ref_bands(r, dyn) for r in REFS}
        common = set.intersection(*(set(b) for b in bands.values()))
        shapes = {r: _shape(sum(bands[r][m] for m in common)) for r in REFS}
        cons = np.mean([shapes[r] for r in REFS], axis=0)
        row = {"notes": sorted(common), "consensus_db": cons.round(2).tolist()}
        print(f"{dyn}: {len(common)} common notes")
        for r in REFS:
            others = np.mean([shapes[q] for q in REFS if q != r], axis=0)
            d = (shapes[r] - others)[FIT]
            hi = (BANDS_HZ[FIT] >= 1500) & (BANDS_HZ[FIT] <= 3200)
            row[r] = {"db": shapes[r].round(2).tolist(), "rms_vs_others_db": round(float(np.std(d)), 2),
                      "mean_1500_3200_vs_others_db": round(float(np.mean(d[hi] - d.mean())), 2)}  # fmt: skip
            print(
                f"  {r:8s} vs the others: rms {np.std(d):.2f} dB, 1.5-3.2 kHz {np.mean(d[hi] - d.mean()):+.1f} dB"
            )
        res["by_dynamic"][dyn] = row
    u = _shape(urmp_bands())
    res["urmp_db"] = u.round(2).tolist()
    cons_all = np.mean([np.array(res["by_dynamic"][d]["consensus_db"]) for d in VEL], axis=0)
    print(
        f"URMP (all dynamics, a room) vs the consensus's mean: rms {np.std((u - cons_all)[FIT]):.2f} dB"
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "refs.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    _plot_refs(res)
    return res


def _plot_refs(res: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    for a, dyn in zip(ax, VEL, strict=True):
        row = res["by_dynamic"][dyn]
        for r in REFS:
            a.semilogx(
                BANDS_HZ[FIT],
                np.array(row[r]["db"])[FIT],
                label=f"{r} ({row[r]['rms_vs_others_db']} dB)",
            )
        a.semilogx(BANDS_HZ[FIT], np.array(row["consensus_db"])[FIT], "k", lw=2, label="consensus")
        a.semilogx(BANDS_HZ[FIT], np.array(res["urmp_db"])[FIT], "k:", label="URMP (all)")
        a.set_title(f"{dyn}: {len(row['notes'])} common notes")
        a.grid(alpha=0.3)
        a.set_xlabel("Hz")
    ax[0].set_ylabel("dB re mean 125 Hz-11 kHz")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "refs.png", dpi=110)


# ---------------------------------------------------------------- the model
def _code(src: str) -> str:
    """The syntax tree without docstrings (prose edits keep the cache; comments never count)."""
    tree = ast.parse(src)
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(node, ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree)


def _key() -> str:
    h = hashlib.sha256()
    for d in ("violin", "viola"):
        for p in sorted((ROOT / "tutti" / "strings" / d).glob("*.py")):
            h.update(_code(p.read_text(encoding="utf-8")).encode())
    from tutti.strings.viola import viola as va

    if va.ENGINE != "python":  # the loop's own sources (crates/, as cello_tone's key)
        from tutti.core import engines

        h.update(engines.source_hash().encode())
        spec = (ROOT / "tutti" / "strings" / "spec.py").read_text(encoding="utf-8")
        h.update(_code(spec).encode())  # the spec's route (SR5)
    for name in ("tuning.json", "stiffness.json", "losses.json", "body.json"):
        p = ROOT / "config" / "strings" / "viola" / name
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            h.update(repr(d.get("tension_factor", d)).encode())
    return h.hexdigest()[:12]


def _render_one(args: tuple[str, int, int]) -> dict:
    dyn, s, midi = args
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, VEL[dyn]), Event(2.0, midi, False)]
    seed = 1000 + midi + 100 * s
    ctl, plan = va.perform_plan(ev, 2.3, seed=seed, natural=True, vibrato=False, only_string=s)
    out = va.simulate(ctl)
    a, b = int(SEG_S[0] * fs), int(SEG_S[1] * fs)
    f, pf = signal.welch(out["bridge_n"][a:b], fs, nperseg=NPER)
    _f, pr = signal.welch(out["radiated"][a:b], fs, nperseg=NPER)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    st = va.slip_starts(out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), vb)
    # the period over the run (a median of whole-sample intervals steps by 8 c on the A)
    held_c = (
        1200 * math.log2(fs * (st.size - 1) / float(st[-1] - st[0]) / f0)
        if st.size > 4
        else float("nan")
    )
    p = plan.notes[0][2]
    return {
        "dyn": dyn, "string": s, "midi": midi, "place": [p.string, p.finger, p.offset, p.position],
        "motion": va.classify_motion(out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs),
        "held_cents": held_c,
        "force_n": float(np.median(ctl.bow_force_n[a:b, s])), "speed_m_s": vb,
        "x_m": float(np.median(ctl.bow_x_m[a:b])),
        "bridge_psd": pf.astype(np.float32).tolist(), "radiated_psd": pr.astype(np.float32).tolist(),
        "rms_pa": float(np.sqrt(np.mean(out["radiated"][a:b] ** 2))),
    }  # fmt: skip


def render(workers: int) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"tone_notes_{_key()}.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    jobs = [(d, s, m) for d in VEL for s, m in NOTES]
    todo = [j for j in jobs if f"{j[0]}:{j[1]}:{j[2]}" not in have]
    print(f"{len(jobs)} notes, {len(todo)} to render", flush=True)
    if todo:
        with ProcessPoolExecutor(workers) as ex:
            for k, r in enumerate(ex.map(_render_one, todo)):
                have[f"{r['dyn']}:{r['string']}:{r['midi']}"] = r
                if k % 6 == 0:
                    print(
                        k,
                        r["dyn"],
                        r["string"],
                        r["midi"],
                        r["motion"],
                        round(r["held_cents"], 1),
                        flush=True,
                    )
                    path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
        path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
    return have


def radiativity_basis(f: np.ndarray):
    """Per mode the radiativity of a unit area (Pa/N at 1 m) on ``f``: driven directly at the
    bridge (``body.direct_state_space``), p = rho A x'' / (4 pi r)."""
    from tutti.strings.viola import body_fit as vbf
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import body as bd

    modes = vbf.modes(vbf.load(), va.BODY_UNIT)
    w = 2 * math.pi * f[:, None]
    fm = 2 * math.pi * np.array([m.f_hz for m in modes])[None, :]
    q = np.array([m.q for m in modes])[None, :]
    mass = np.array([m.mass_kg for m in modes])[None, :]
    acc = -w * w / (mass * (fm * fm - w * w + 1j * w * fm / q))
    return (bd.RHO_AIR / (4 * math.pi) * acc).T  # (modes, f)


def areas(law) -> np.ndarray:
    from tutti.strings.viola import viola as va

    return np.array([m.area_m2 for m in va.radiating_modes(None, law)])


# air, plate, stat, knee (log), slope, the cancellation's corner below A0 (log; ``viola.CANCEL_HZ``)
X0 = np.array([0.0, 0.0, 0.0, math.log(3000.0), 1.0, math.log(200.0)])
# bounds (physical): the B1 modes keep at least a quarter of the violin's areas (unbounded the
# evenness term silenced them, x 0.05), A0's at most 5 x, the cancellation's corner at or under A0
# (247 Hz: it is the Helmholtz mode's)
LO = np.array(
    [math.log(0.05), math.log(0.25), math.log(0.05), math.log(300.0), -3.0, math.log(60.0)]
)
HI = np.array(
    [math.log(5.0), math.log(20.0), math.log(20.0), math.log(12_000.0), 3.0, math.log(247.0)]
)


def law_of(x: np.ndarray, source: str = ""):
    from tutti.strings.violin import body as bd

    return bd.Radiation(*(float(math.exp(v)) for v in x[:4]), float(x[4]), source)


def _model_shape(notes: list[dict], f: np.ndarray, rad2: np.ndarray) -> np.ndarray:
    tot = np.zeros(BANDS_HZ.size)
    for r in notes:
        tot += _norm(_bands(f, np.asarray(r["bridge_psd"]) * rad2))
    return _shape(tot)


def _targets(to: str) -> dict[str, list[tuple[set[int], np.ndarray]]]:
    """dyn -> per reference (the four for the consensus, or one) the notes it holds of the model's (by
    pitch) and its shape on them. The model is compared on the same notes (``_model_on``): until
    2026-12-10 it summed all its 72 against each reference's subset, and TinySOL's missing E3 (whose
    fundamental fills the 157 Hz band) read as the model 10-13 dB over it there."""
    out = {}
    midis = sorted({m for _s, m in NOTES})
    for dyn in VEL:
        out[dyn] = []
        for r in REFS if to == "consensus" else (to,):
            b = ref_bands(r, dyn)
            have = {m for m in midis if m in b}
            out[dyn].append((have, _shape(sum(b[m] for m in sorted(have)))))
    return out


def _model_on(notes: list[dict], midis: set[int], f: np.ndarray, rad2: np.ndarray) -> np.ndarray:
    return _model_shape([r for r in notes if r["midi"] in midis], f, rad2)


def _target_mean(t: list[tuple[set[int], np.ndarray]]) -> np.ndarray:
    return np.mean([shape for _m, shape in t], axis=0)


def _resid_db(
    notes: list[dict], t: list[tuple[set[int], np.ndarray]], f: np.ndarray, rad2: np.ndarray
) -> np.ndarray:
    """The model's shape less the target's in the fitted bands (mean removed), on matched notes, the
    mean over the references."""
    out = []
    for midis, shape in t:
        dd = (_model_on(notes, midis, f, rad2) - shape)[FIT]
        out.append(dd - dd.mean())
    return np.mean(out, axis=0)


# The references recorded at a fixed gain (the Philharmonia's files are normalized): their notes' levels
# along each string are the evenness target (``_even_targets``)
EVEN_REFS = ("iowa96", "iowa12", "tinysol")


def _even_targets() -> dict[str, dict[tuple[int, int], float]]:
    """dyn -> (string, midi) -> the note's level re its string's median over the model's notes, dB,
    the mean over ``EVEN_REFS`` that hold it (each re its own median)."""
    from tutti.strings.viola import reference as vr

    out = {}
    for dyn in VEL:
        acc: dict[tuple[int, int], list[float]] = {}
        for r in EVEN_REFS:
            held = vr.held_notes(r, dyn)
            for s in range(4):
                keys = [(s, m) for s2, m in NOTES if s2 == s and (s, m) in held]
                if len(keys) < 3:
                    continue
                lv = {k: 10 * math.log10(float(np.mean(held[k] ** 2)) + 1e-30) for k in keys}
                med = float(np.median(list(lv.values())))
                for k, v in lv.items():
                    acc.setdefault(k, []).append(v - med)
        out[dyn] = {k: float(np.mean(v)) for k, v in acc.items()}
    return out


def _even_resid(notes: list[dict], target: dict, f: np.ndarray, rad2: np.ndarray) -> np.ndarray:
    """Each note's level re its string's median less the references' (``_even_targets``), dB."""
    out = []
    for s in range(4):
        rows = [r for r in notes if r["string"] == s]
        lv = {
            r["midi"]: 10 * math.log10(float(np.sum(np.asarray(r["bridge_psd"]) * rad2)))
            for r in rows
        }
        med = float(np.median(list(lv.values())))
        out += [lv[m] - med - target[(s, m)] for m in lv if (s, m) in target]
    return np.array(out)


# per-mode factors (``--modes``): each fitted mode's area within these, held to its draw by a prior
MODE_SCALE_RANGE = (0.1, 3.0)


def cmd_fit(workers: int, to: str, even: float = 0.0, fine: float = 0.0, unit: int | None = None,
            write: bool = True, modes: float = 0.0) -> dict:  # fmt: skip
    import viola_peaks as vp

    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en

    if unit is not None:
        va.BODY_UNIT = unit
    have = render(workers)
    f = np.fft.rfftfreq(NPER, 1 / en.FS_SIM)
    basis = radiativity_basis(f)
    real = _targets(to)
    by = {d: [r for r in have.values() if r["dyn"] == d] for d in VEL}
    weight = {"pp": 1.0, "mf": 2.0, "ff": 1.0}
    ev = _even_targets()
    prep = vp.setup(have, f)
    # the modes with a factor of their own: the fitted ones (not the signature modes, which have
    # the law's own; not the tail, a statistical draw)
    ms = va.radiating_modes(None, law_of(X0), {})
    sig = set(va.signature(ms).values())
    own = (
        [i for i, m in enumerate(ms) if m.name.startswith("f") and i not in sig]
        if modes > 0
        else []
    )
    names = [ms[i].name for i in own]

    def rad2_of(x):
        a = np.array([m.area_m2 for m in va.radiating_modes(None, law_of(x[:6]), {})])
        a[own] *= np.exp(x[6:])
        return np.abs(a @ basis) ** 2 * va.cancel_power(f, math.exp(x[5]))

    def resid(x):
        rad2 = rad2_of(x)
        out = []
        for d in VEL:
            out.append(math.sqrt(weight[d]) * _resid_db(by[d], real[d], f, rad2))
            if even > 0:
                out.append(math.sqrt(even * weight[d]) * _even_resid(by[d], ev[d], f, rad2))
        if fine > 0:
            b = vp.bin_devs(prep, have, rad2)
            b = b[np.isfinite(b)]
            out.append(math.sqrt(fine) * (b - b.mean()))
        if own:
            # the prior: a factor's dB on the radiated level, weighted
            out.append(math.sqrt(modes) * 20 / math.log(10) * x[6:])
        return np.concatenate(out)

    def report(x, tag):
        rad2 = rad2_of(x)
        sh = np.concatenate([_resid_db(by[d], real[d], f, rad2) for d in VEL])
        evr = np.concatenate([_even_resid(by[d], ev[d], f, rad2) for d in VEL])
        b = vp.bin_devs(prep, have, rad2)
        b = b[np.isfinite(b)] - np.nanmean(b)
        scores = {'shape_db': float(np.sqrt(np.mean(sh**2))), 'even_db': float(np.sqrt(np.mean(evr**2))),
                  'fine_db': float(np.sqrt(np.mean(b**2))), 'fine_max_db': float(b.max())}  # fmt: skip
        print(
            f"{tag}: shape rms {scores['shape_db']:.2f} dB, evenness rms {scores['even_db']:.2f} dB, "
            f"harmonics (1/12 oct) rms {scores['fine_db']:.2f} dB, worst bin +{scores['fine_max_db']:.1f}"
        )
        return scores

    x_id = np.concatenate([[0.0, 0.0, 0.0, math.log(1e9), 0.0, math.log(1e-6)], np.zeros(len(own))])
    r0 = resid(x_id)
    lo_m, hi_m = (math.log(v) for v in MODE_SCALE_RANGE)
    x0 = np.concatenate([X0, np.zeros(len(own))])
    lo = np.concatenate([LO, np.full(len(own), lo_m)])
    hi = np.concatenate([HI, np.full(len(own), hi_m)])
    sol = optimize.least_squares(resid, x0, bounds=(lo, hi))
    scores = report(sol.x, f"fit (unit {va.BODY_UNIT}, even {even}, fine {fine})")
    src = (f"fitted by scripts/strings/viola_tone.py fit --to {to}: {sum(len(v) for v in by.values())} "
           "held notes' bridge forces through the body's radiativity, the third-octave shape 125 Hz-11 kHz "
           "(each note normalized), pp / mf / ff (mf x 2)"
           + (f"; with the notes' levels along each string against the fixed-gain references' (weight {even})"
              if even > 0 else "")
           + (f"; with every harmonic against the references' median in 1/12 octaves (weight {fine})"
              if fine > 0 else "")
           + (f"; each fitted mode's area a factor in {MODE_SCALE_RANGE}, held to its draw (weight {modes})"
              if own else ""))  # fmt: skip
    law = law_of(sol.x[:6], src)
    rec = {"air": law.air, "plate": law.plate, "stat": law.stat, "knee_hz": law.knee_hz, "slope": law.slope,
           "hp_hz": float(math.exp(sol.x[5])),
           "mode_scale": {n: float(math.exp(v)) for n, v in zip(names, sol.x[6:], strict=True)},
           "even": even, "fine": fine, "modes": modes, "scores": scores, "unit": va.BODY_UNIT, "to": to, "source": src}  # fmt: skip
    if write:
        va.RADIATION_JSON.parent.mkdir(parents=True, exist_ok=True)
        va.RADIATION_JSON.write_text(
            json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
    print(json.dumps(rec, indent=1))
    print(
        "rms dB",
        round(float(np.sqrt(np.mean(r0**2))), 2),
        "->",
        round(float(np.sqrt(np.mean(sol.fun**2))), 2),
    )
    return rec


def cmd_compare(workers: int) -> dict:
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en

    have = render(workers)
    f = np.fft.rfftfreq(NPER, 1 / en.FS_SIM)
    rad2 = np.abs(areas(va.RADIATION) @ radiativity_basis(f)) ** 2 * va.cancel_power(f)
    res = {"law": va.RADIATION.source, "bands_hz": BANDS_HZ.round(1).tolist(), "by_dynamic": {}}
    for d in VEL:
        notes = [r for r in have.values() if r["dyn"] == d]
        m = _model_shape(notes, f, rad2)
        row = {"model_db": m.round(2).tolist(), "helmholtz": sum(r["motion"] == "helmholtz" for r in notes),
               "notes": len(notes),
               "held_cents_median_abs": round(float(np.nanmedian(np.abs([r["held_cents"] for r in notes]))), 1),
               "level_db_spl_median": round(float(np.median([20 * np.log10(r["rms_pa"] / 2e-5) for r in notes])), 1)}  # fmt: skip
        for r in ("consensus", *REFS):
            t = _targets(r)[d]
            dd = _resid_db(notes, t, f, rad2)
            row[r] = {
                "rms_db": round(float(np.sqrt(np.mean(dd**2))), 2),
                "db": _target_mean(t).round(2).tolist(),
            }
        res["by_dynamic"][d] = row
        print(d, f"Helmholtz {row['helmholtz']}/{row['notes']}, |held| {row['held_cents_median_abs']} c, "
              f"level {row['level_db_spl_median']} dB SPL;",
              ", ".join(f"{r} {row[r]['rms_db']}" for r in ("consensus", *REFS)))  # fmt: skip
        bad = [(r["string"], r["midi"], r["motion"]) for r in notes if r["motion"] != "helmholtz"]
        if bad:
            print("   not Helmholtz:", bad)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "compare.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    _plot_compare(res)
    return res


def _plot_compare(res: dict) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    for a, dyn in zip(ax, VEL, strict=True):
        row = res["by_dynamic"][dyn]
        for r in REFS:
            a.semilogx(BANDS_HZ[FIT], np.array(row[r]["db"])[FIT], lw=0.8, label=f"{r}")
        a.semilogx(
            BANDS_HZ[FIT], np.array(row["consensus"]["db"])[FIT], "k", lw=1.5, label="consensus"
        )
        a.semilogx(BANDS_HZ[FIT], np.array(row["model_db"])[FIT], "r", lw=2,
                   label=f"model ({row['consensus']['rms_db']} dB)")  # fmt: skip
        a.set_title(dyn)
        a.grid(alpha=0.3)
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "compare.png", dpi=110)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("refs", "render", "fit", "compare"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--to", default="consensus")
    ap.add_argument(
        "--even", type=float, default=0.0, help="weight of the notes' evenness in the fit"
    )
    ap.add_argument(
        "--fine", type=float, default=0.0, help="weight of the harmonics in 1/12 octaves"
    )
    ap.add_argument(
        "--unit", type=int, default=None, help="the body's draw (default viola.BODY_UNIT)"
    )
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument(
        "--modes", type=float, default=0.0, help="per-mode factors' prior weight (0: none)"
    )
    a = ap.parse_args()
    if a.cmd == "refs":
        cmd_refs()
    elif a.cmd == "render":
        render(a.workers)
    elif a.cmd == "fit":
        cmd_fit(a.workers, a.to, a.even, a.fine, a.unit, not a.no_write, a.modes)
    else:
        cmd_compare(a.workers)


if __name__ == "__main__":
    main()
