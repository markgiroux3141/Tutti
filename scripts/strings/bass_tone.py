"""The bass's tone against three real basses (docs/strings/BASS_PLAN.md "Tone";
``scripts/strings/cello_tone.py`` for the bass).

``render``: the model plays every held note either Iowa bass has at a dynamic (pp 0.2, mf 0.5, ff
0.8; on Iowa's string; seed per note; natural, no vibrato), 2.6 s, keeping the bridge force's
spectrum over 1.0-2.2 s and the bow's motion there. Cached in cache/strings/bass/ by the source.

``fit``: the radiation law fitted so the model's long-term spectrum over the notes (each note's
bridge force through the body's radiativity, third octaves) matches the CONSENSUS of the three
references (Iowa 2001, Iowa 2012, the Philharmonia bassist: the mean of their shapes in dB, each
over the model notes at its own pitches), shape only, mf counted twice (the cello's lesson: one
recording can be the outlier). Each note is normalized to its own power first (its timbre, as the
ear hears it): session 1 summed raw powers, so the notes' level scatter (+-10 dB either way) steered
the shape, and the fit left E1-E2's harmonics +16-24 dB hot at 630 Hz against all three basses
(``bass_phil_copy.py``; the user: "nasal"). ``--units`` fits every body draw and reports each;
the first listed is written. Writes config/strings/bass/radiation.json.

``compare``: per dynamic and reference, the LTAS difference (rms dB), Helmholtz share, level, the
fundamental re the strongest harmonic (A82: E1's ~20 dB under h2).

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/bass_tone.py render|fit|compare
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import optimize, signal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "bass" / "tone"
CACHE = ROOT / "cache" / "strings" / "bass"
VEL = {"pp": 0.2, "mf": 0.5, "ff": 0.8}
FS_REF = 44100.0
BANDS_HZ = 1000 * 2.0 ** (np.arange(-15, 13) / 3)  # 31.5 Hz .. 16 kHz
FIT = (BANDS_HZ > 35) & (BANDS_HZ < 10_000)
NPER = 1 << 15
SECONDS = 2.6
SEG_S = (1.0, 2.2)
REFS = ("iowa01", "iowa12", "phil")


def source_key(radiation: bool = False) -> str:
    h = hashlib.sha256()
    paths = []
    for d in ("violin", "bass"):
        paths += sorted((ROOT / "tutti" / "strings" / d).glob("*.py"))
    for p in [*paths, ROOT / "tutti" / "strings" / "spec.py"]:  # the spec's route (SR5) too
        h.update(ast.dump(ast.parse(p.read_text(encoding="utf-8"))).encode())
    from tutti.core import engines

    h.update(engines.source_hash().encode())
    for name in ("tuning.json", "stiffness.json", "body.json") + (("radiation.json",) if radiation else ()):
        t = ROOT / "config" / "strings" / "bass" / name
        if t.exists():
            h.update(t.read_bytes())
    return h.hexdigest()[:12]


def _render_one(args: tuple[str, int, int]) -> dict:
    dyn, s, midi = args
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, VEL[dyn]), Event(SECONDS - 0.3, midi, False)]
    seed = 1000 + midi + 100 * s
    ctl, plan = db.perform_plan(ev, SECONDS, seed=seed, natural=True, vibrato=False, only_string=s)
    out = db.simulate(ctl)
    a, b = int(SEG_S[0] * fs), int(SEG_S[1] * fs)
    f, pf = signal.welch(out["bridge_n"][a:b], fs, nperseg=NPER)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    dv = out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b])
    st = db.slip_starts(dv, vb)
    held = 1200 * np.log2(fs / float(np.median(np.diff(st))) / f0) if st.size > 3 else float("nan")
    p = plan.notes[0][2]
    return {
        "dyn": dyn, "string": s, "midi": midi,
        "place": [p.string, p.finger, p.offset, p.position],
        "motion": db.classify_motion(dv, f0, vb),
        "held_cents": float(held),
        "force_n": float(np.median(ctl.bow_force_n[a:b, s])),
        "speed_m_s": vb,
        "x_m": float(np.median(ctl.bow_x_m[a:b])),
        "bridge_psd": pf.astype(np.float32).tolist(),
        "rms_pa": float(np.sqrt(np.mean(out["radiated"][a:b] ** 2))),
    }  # fmt: skip


def ref_bands() -> dict:
    """ref -> dyn -> {(string, midi): band power}."""
    from tutti.strings.bass import reference as br

    path = CACHE / "ref_bands.json"
    if path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))
        return {r: {dy: {tuple(map(int, k.split(":"))): np.array(v) for k, v in dd.items()}
                     for dy, dd in rd.items()} for r, rd in d.items()}  # fmt: skip
    res = {}
    for r in REFS:
        res[r] = {}
        for dy in VEL:
            per = {}
            for k, x in br.held_notes(r, dy).items():
                f, p = signal.welch(x, FS_REF, nperseg=min(1 << 14, x.size))
                per[k] = _bands(f, p)
            res[r][dy] = per
            print(r, dy, len(per), flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({r: {dy: {f"{k[0]}:{k[1]}": v.tolist() for k, v in dd.items()}
                                     for dy, dd in rd.items()} for r, rd in res.items()}),
                    encoding="utf-8")  # fmt: skip
    return res


def render(workers: int) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"tone_notes_{source_key()}.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    refs = ref_bands()
    jobs = sorted({(d, s, m) for r in ("iowa01", "iowa12") for d in VEL for s, m in refs[r][d]
                   if m >= 28})  # fmt: skip
    todo = [j for j in jobs if f"{j[0]}:{j[1]}:{j[2]}" not in have]
    print(f"{len(jobs)} notes, {len(todo)} to render", flush=True)
    if todo:
        with ProcessPoolExecutor(workers) as ex:
            for k, r in enumerate(ex.map(_render_one, todo)):
                have[f"{r['dyn']}:{r['string']}:{r['midi']}"] = r
                if k % 20 == 0:
                    print(k, r["dyn"], r["string"], r["midi"], r["motion"], flush=True)
        path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
    return have


def _bands(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    out = np.zeros(BANDS_HZ.size)
    for i, c in enumerate(BANDS_HZ):
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out[i] = p[m].sum()
    return out


def radiativity_basis(f: np.ndarray):
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    modes = bd.unit_modes(db.BODY, db.BODY_UNIT)
    ones = [bd.Mode(m.name, m.f_hz, m.q, m.mass_kg, 1.0) for m in modes]
    body = bd.state_space(db.BODY, ones)
    ev, vec = np.linalg.eig(body.a)
    right = np.linalg.solve(vec, body.b)
    s = 2j * math.pi * f
    resp = 1.0 / (s[:, None] - ev[None, :]) * right[None, :]
    basis = np.zeros((len(modes), f.size), dtype=complex)
    for i in range(len(modes)):
        cp = bd.RHO_AIR / (4 * math.pi) * body.a[2 * i + 1]
        basis[i] = resp @ (cp @ vec)
    return modes, basis


def areas(modes, law) -> np.ndarray:
    """``bass.radiating_areas`` (A0's from the cavity's cancellation when ``bass.A0_CANCELS``)."""
    from tutti.strings.bass import bass as db

    return np.array(db.radiating_areas(modes, law))


# air, plate (T1), stat, knee, slope, then P119's and P237's areas over T1's (``bass.SIGNATURE_REL``)
REL = ("P119", "P237")
X0 = np.array([0.0, 0.0, 0.0, math.log(2000.0), 1.0, 0.0, 0.0])
LO = np.array([math.log(0.02), math.log(0.02), math.log(0.02), math.log(200.0), -3.0,
               math.log(0.01), math.log(0.01)])  # fmt: skip
HI = np.array([math.log(50.0), math.log(50.0), math.log(50.0), math.log(12_000.0), 3.0,
               math.log(10.0), math.log(10.0)])  # fmt: skip


def set_rel(x) -> dict:
    from tutti.strings.bass import bass as db

    db.SIGNATURE_REL = {n: float(math.exp(v)) for n, v in zip(REL, x[5:7], strict=True)}
    return db.SIGNATURE_REL


def law_of(x, source: str = ""):
    from tutti.strings.violin import body as bd

    return bd.Radiation(*(float(math.exp(v)) for v in x[:4]), float(x[4]), source)


def _shape(b: np.ndarray) -> np.ndarray:
    d = 10 * np.log10(np.maximum(b, 1e-30))
    return d - d[FIT].mean()


def _matched(have: dict, refs: dict, ref: str, dyn: str):
    """The model's notes matched to a reference's (by string and pitch; the Philharmonia
    bassist's string is unknown: the model's note at that pitch on the lowest string it has)."""
    model = {(r["string"], r["midi"]): r for r in have.values() if r["dyn"] == dyn}
    pairs = []
    for (s, m), b in refs[ref][dyn].items():
        if s >= 0 and (s, m) in model:
            pairs.append((model[(s, m)], b))
        elif s < 0:
            cand = sorted(k for k in model if k[1] == m)
            if cand:
                pairs.append((model[cand[0]], b))
    return pairs


# The registers the fit balances (each counts the same, however many notes it has): two thirds of
# the held notes are above E2, so an equal weight per note tuned the body for the G string's high
# notes and left the low register (what the user heard as nasal and thin) to them.
REGISTERS = ((0, 40), (41, 52), (53, 200))
# ``--plain``: one weight per note and one factor for the signature modes (``REL`` held at 1): the law
# the session-2 default came from (take A); the full fit (register weights, P119 / P237 apart) with
# ``bass.A0_CANCELS`` gave take B (reports/strings/bass/phil_copy/).
PLAIN = False


def _weights(midis) -> np.ndarray:
    midis = np.asarray(midis)
    w = np.zeros(midis.size)
    for lo, hi in REGISTERS:
        sel = (midis >= lo) & (midis <= hi)
        if sel.any():
            w[sel] = 1.0 / sel.sum()
    return w


def _below_f0(midi: int) -> np.ndarray:
    """The bands wholly under a note's fundamental: a recording's energy there is not the note's
    (the open strings ringing in sympathy, the room, the stand), the model's is ~nothing, so a
    shape fit chased it with the body's low radiators (session 2: A0 x 0.06)."""
    f0 = 440 * 2 ** ((midi - 69) / 12)
    return BANDS_HZ * 2 ** (1 / 6) < 0.9 * f0


def _norm(b: np.ndarray, midi: int | None = None) -> np.ndarray:
    """A note's bands over its own power in the fitted range: its timbre, not its level; the
    bands under its fundamental dropped when ``midi`` is given."""
    b = np.where(_below_f0(midi), 0.0, b) if midi is not None else b
    return b / max(float(b[FIT].sum()), 1e-30)


def _model_bands(notes, f, rad2) -> np.ndarray:
    return sum(_norm(_bands(f, np.asarray(r["bridge_psd"]) * rad2)) for r in notes)


def fit(workers: int, units: list[int] | None = None) -> dict:
    from tutti.strings.bass import bass as db

    units = units or [db.BODY_UNIT]
    have = render(workers)
    res = {u: _fit_unit(have, u) for u in units}
    for u, (law, r0, r1, rel) in res.items():
        print(f"unit {u}: rms (consensus) before {r0:.2f} after {r1:.2f}", law, "rel", rel)
    law, _, _, rel = res[units[0]]
    db.SIGNATURE_REL = rel
    if db.A0_CANCELS:  # A0's area is derived, not fitted: record the factor it comes to
        from tutti.strings.violin import body as bd

        modes = bd.unit_modes(db.BODY, units[0])
        i0 = next(i for i, m in enumerate(modes) if m.name == "A0")
        air = float(areas(modes, law)[i0] / modes[i0].area_m2)
        law = bd.Radiation(air, law.plate, law.stat, law.knee_hz, law.slope,
                           law.source + "; A0's area from the cavity's cancellation (bass.A0_CANCELS)")  # fmt: skip
    rec = {"air": law.air, "plate": law.plate, "stat": law.stat, "knee_hz": law.knee_hz,
           "slope": law.slope, "signature_rel": rel, "unit": units[0], "source": law.source}  # fmt: skip
    p = ROOT / "config" / "strings" / "bass" / "radiation.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(rec, indent=1))
    return rec


def _fit_unit(have: dict, unit: int):
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en

    refs = ref_bands()
    f = np.fft.rfftfreq(NPER, 1 / en.FS_SIM)
    old, db.BODY_UNIT = db.BODY_UNIT, unit
    try:
        modes, basis = radiativity_basis(f)
    finally:
        db.BODY_UNIT = old
    sets = {(r, d): _matched(have, refs, r, d) for r in REFS for d in VEL}
    wts = {k: np.ones(len(v)) if PLAIN else _weights([m["midi"] for m, _ in v]) for k, v in sets.items() if v}
    real = {k: _shape(sum(w * _norm(b, m["midi"]) for (m, b), w in zip(v, wts[k], strict=True)))
            for k, v in sets.items() if v}  # fmt: skip
    weight = {"pp": 1.0, "mf": 2.0, "ff": 1.0}
    # each set's bridge PSDs as a matrix, the bands as a 0 / 1 matrix: one product an evaluation
    band = np.stack([(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6)) for c in BANDS_HZ]).T.astype(float)
    psd = {k: np.array([m["bridge_psd"] for m, _ in v], dtype=float) for k, v in sets.items() if v}
    keep = {k: np.array([~_below_f0(m["midi"]) for m, _ in v], dtype=float) for k, v in sets.items() if v}

    def model_shape(k, rad2):
        b = (psd[k] * rad2[None, :]) @ band * keep[k]
        b /= np.maximum(b[:, FIT].sum(axis=1, keepdims=True), 1e-30)
        return _shape((b * wts[k][:, None]).sum(axis=0))

    def resid(x):
        set_rel(x)
        rad2 = np.abs(areas(modes, law_of(x)) @ basis) ** 2
        out = []
        for d in VEL:
            # the consensus: each reference's difference, averaged over the references
            dd = np.mean([(model_shape((r, d), rad2) - real[(r, d)])[FIT]
                          for r in REFS if (r, d) in real], axis=0)  # fmt: skip
            out.append(math.sqrt(weight[d]) * (dd - dd.mean()))
        return np.concatenate(out)

    x_none = np.array([0.0, 0.0, 0.0, math.log(1e9), 0.0, 0.0, 0.0])
    r0 = resid(x_none)
    lo, hi = LO.copy(), HI.copy()
    if PLAIN:  # the signature modes share one factor
        lo[5:], hi[5:] = -1e-9, 1e-9
    sol = optimize.least_squares(resid, np.clip(X0, lo, hi), bounds=(lo, hi))
    src = ("fitted to three real basses' consensus (Iowa 2001, Iowa 2012, the Philharmonia "
           "bassist; held notes pp / mf / ff) by scripts/strings/bass_tone.py fit: the model notes' "
           "bridge forces through the body's radiativity, each note normalized to its own power, "
           "the third-octave shape 35 Hz-10 kHz, mf x 2")  # fmt: skip
    law = law_of(sol.x, src)
    rel = dict(set_rel(sol.x))
    return law, float(np.sqrt(np.mean(r0**2))), float(np.sqrt(np.mean(sol.fun**2))), rel


def compare(workers: int, law=None) -> dict:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en

    have = render(workers)
    refs = ref_bands()
    f = np.fft.rfftfreq(NPER, 1 / en.FS_SIM)
    modes, basis = radiativity_basis(f)
    rad2 = np.abs(areas(modes, db.RADIATION if law is None else law) @ basis) ** 2
    res = {"bands_hz": BANDS_HZ.round(1).tolist(), "by": {}}
    for d in VEL:
        notes = [r for r in have.values() if r["dyn"] == d]
        motions = [r["motion"] for r in notes]
        held = [abs(r["held_cents"]) for r in notes if np.isfinite(r["held_cents"])]
        fund = []
        for r in notes:
            f0 = 440 * 2 ** ((r["midi"] - 69) / 12)
            pr = np.asarray(r["bridge_psd"]) * rad2
            hs = [pr[np.abs(f - h * f0) <= max(0.03 * h * f0, 3.0)].max() for h in range(1, 9)]
            fund.append((r["string"], r["midi"], round(float(10 * np.log10(hs[0] / max(hs))), 1)))
        row = {"notes": len(notes), "helmholtz": motions.count("helmholtz"),
               "motions": {k: motions.count(k) for k in set(motions)},
               "held_cents_median_abs": round(float(np.median(held)), 1) if held else None,
               "level_pa": round(float(np.mean([r["rms_pa"] for r in notes])), 4),
               "fundamental_re_strongest_db": fund, "refs": {}}  # fmt: skip
        for r in REFS:
            pairs = _matched(have, refs, r, d)
            if not pairs:
                continue
            mdl = _shape(_model_bands([m for m, _ in pairs], f, rad2))
            real = _shape(sum(_norm(b) for _, b in pairs))
            dd = (mdl - real)[FIT]
            row["refs"][r] = {"notes": len(pairs), "rms_db": round(float(np.std(dd)), 2),
                              "model_db": mdl.round(1).tolist(), "ref_db": real.round(1).tolist()}  # fmt: skip
        res["by"][d] = row
        print(d, len(notes), "helmholtz", row["helmholtz"], row["motions"], "held |c|",
              row["held_cents_median_abs"], "level", row["level_pa"],
              {r: v["rms_db"] for r, v in row["refs"].items()})  # fmt: skip
    # the references among themselves (how far apart real basses are)
    for d in VEL:
        sh = {}
        for r in REFS:
            pairs = _matched(have, refs, r, d)
            if pairs:
                sh[r] = _shape(sum(_norm(b) for _, b in pairs))
        names = list(sh)
        print(d, "refs apart:", {f"{a}-{b}": round(float(np.std((sh[a] - sh[b])[FIT])), 2)
                                 for i, a in enumerate(names) for b in names[i + 1:]})  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "compare.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    _plot(res, OUT / "compare.png")
    return res


def _plot(res: dict, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(1, 3, figsize=(16, 4.8), sharey=True)
    bands = np.array(res["bands_hz"])
    for ax, (d, row) in zip(axs, res["by"].items(), strict=False):
        for i, (r, v) in enumerate(row["refs"].items()):
            ax.semilogx(bands, v["ref_db"], "-o", ms=2, color=f"C{i}", label=f"{r} ({v['rms_db']} dB)")
            ax.semilogx(bands, v["model_db"], ":", color=f"C{i}")
        ax.set_title(f"{d}: model dotted, Helmholtz {row['helmholtz']} / {row['notes']}")
        ax.set_xlim(30, 14000)
        ax.set_ylim(-50, 20)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("render", "fit", "compare", "refs"))
    ap.add_argument("--workers", type=int, default=int(os.environ.get("BASS_WORKERS", "14")))
    ap.add_argument("--units", type=int, nargs="*", default=None,
                    help="body draws to fit (each reported; the first is written)")
    ap.add_argument("--plain", action="store_true", help="one weight a note, one signature factor")
    a = ap.parse_args()
    if a.what == "refs":
        ref_bands()
        return
    if a.what == "fit":
        global PLAIN
        PLAIN = a.plain
        fit(a.workers, a.units)
        return
    {"render": render, "compare": compare}[a.what](a.workers)


if __name__ == "__main__":
    main()
