"""The bass's radiation refit (docs/strings/BASS_PLAN.md "The radiation refit"): the body's own
radiating areas, fitted so the instrument needs no EQ curve.

The user (2026-12-10): the listening takes went through two EQs, the three real basses' shared
curve (``fable_bass_stutter.shared_curve``) and an octave trim onto the Philharmonia bassist's
balance (``fable_bass_attack.ODE_TRIM_DB``); "we shouldn't be using an eq curve to mask the sound
of the instrument". So the body is refitted to what those curves stood for.

The data (``fable_bass_split.rows_for``): per real bass (the Philharmonia bassist's mf single notes,
Iowa 2001, Iowa 2012), per held note and harmonic, D = the recording's harmonic level - the model's
bridge force's (dB). A body is a function of frequency: D = level(note) + R(f) (+ the recording's
own room and microphone, which differ per bass: the consensus of the three is fitted, as session 2).
R(f) is the model's radiativity, each harmonic read as the sixth-octave mean of |R|^2 around it
(the split's bins: a statistical mode's exact peak is one draw's accident).

The model's freedom is physical only: the radiating areas (the pressure per unit force is linear in
them; changing them changes nothing the string feels, so the bowed tone and the tuning stay). The
variants:

- ``today``: the default law, nothing fitted (the reference row);
- ``law``: session 2's law refitted on this data (air, plate, stat, knee, slope: P119 and P237
  share T1's factor, as the default's "plain" take A);
- ``areas``: the four signature modes' areas each free (A0, T1, P119, P237: GBA08's peaks, whose
  areas are a rule, ``bass.AREA_PER_KG``; the fable's step 3), with the statistical law;
- ``areas+sign``: as ``areas`` with P119's sign flipped (provisional in ``bass._sig``);
- the EQ bound: a free curve per sixth octave (what the EQ did), for scale.

Each scored on notes left out (every third note of each bass), each left-out note's level free.

``check``: the variants on the forces the split used (the tone set's mf notes, the default bowing).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/bass_radiation_refit.py check
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "bass" / "radiation"
REFS = ("phil", "iowa01", "iowa12")
SIG = ("A0", "T1", "P119", "P237")
FMAX_HZ = 5000.0


def basis(unit: int, edges: np.ndarray, moved: dict | None = None):
    """(modes, per bin the matrix M_bin = mean over the bin's frequencies of b b^H, as the
    pressure's power |sum a_i b_i|^2 = a^T Re(M) a): the radiativity's power per sixth octave is a
    quadratic form in the areas."""
    import dataclasses

    import bass_tone as bt

    from tutti.strings.bass import bass as db

    old, old_body = db.BODY_UNIT, db.BODY
    db.BODY_UNIT = unit
    if moved:  # signature modes moved: {"A0": Hz, ...}, each mode's mass and Q kept
        db.BODY = dataclasses.replace(old_body, signature=tuple(
            dataclasses.replace(m, f_hz=moved.get(m.name, m.f_hz)) for m in old_body.signature))  # fmt: skip
    try:
        f = np.geomspace(edges[0], edges[-1], 12000)
        modes, b = bt.radiativity_basis(f)
    finally:
        db.BODY_UNIT, db.BODY = old, old_body
    return modes, f, b


class Model:
    """The areas from a parameter vector, and the binned radiativity (dB)."""

    def __init__(self, unit: int, edges: np.ndarray, kind: str, moved: dict | None = None):
        from tutti.strings.bass import bass as db

        self.edges = edges
        self.modes, f, b = basis(unit, edges, moved)
        self.kind = kind
        self.base = np.array([m.area_m2 for m in self.modes])
        self.fm = np.array([m.f_hz for m in self.modes])
        self.sig = {m.name: i for i, m in enumerate(self.modes) if m.name in SIG}
        self.bins = [
            np.flatnonzero((f >= a) & (f < c)) for a, c in zip(edges[:-1], edges[1:], strict=True)
        ]
        self.b = b
        self.law0 = db.RADIATION
        self.rel0 = dict(db.SIGNATURE_REL)

    # x: log factors on A0, T1, P119, P237 (``law``: A0, T1 = P119 = P237), log stat, log knee, slope
    def areas(self, x: np.ndarray, flip_p119: bool = False, cancel: bool = False) -> np.ndarray:
        """``cancel``: A0's area from the cavity's cancellation (``bass.A0_CANCELS``: the modes'
        static volume compliances sum to zero, so below A0 the f-holes' air cancels the walls)."""
        a = np.empty_like(self.base)
        stat = math.exp(x[4]) / np.sqrt(1.0 + (self.fm / math.exp(x[5])) ** (2 * x[6]))
        a[:] = self.base * stat
        facs = (x[0], x[1], x[1], x[1]) if self.kind == "law" else x[:4]
        for name, v in zip(SIG, facs, strict=True):
            i = self.sig[name]
            a[i] = self.base[i] * math.exp(v) * (-1.0 if (flip_p119 and name == "P119") else 1.0)
        if cancel:
            i0 = self.sig["A0"]
            k = np.array([m.mass_kg * (2 * math.pi * m.f_hz) ** 2 for m in self.modes])
            walls = float(np.sum(np.delete(a / k, i0)))
            a[i0] = -walls * k[i0]
        return a

    def today(self) -> np.ndarray:
        from tutti.strings.bass import bass as db

        return np.array(db.radiating_areas(self.modes, self.law0))

    def rad_db(self, a: np.ndarray) -> np.ndarray:
        p = np.abs(a @ self.b) ** 2
        return np.array([10 * np.log10(p[i].mean() + 1e-300) for i in self.bins])

    @staticmethod
    def x_today(law) -> np.ndarray:
        from tutti.strings.bass import bass as db

        rel = db.SIGNATURE_REL
        return np.array([
            math.log(law.air), math.log(law.plate), math.log(law.plate * rel.get("P119", 1.0)),
            math.log(law.plate * rel.get("P237", 1.0)), math.log(law.stat), math.log(law.knee_hz),
            law.slope,
        ])  # fmt: skip


LO = np.array([math.log(0.01)] * 4 + [math.log(0.01), math.log(200.0), -3.0])
HI = np.array([math.log(100.0)] * 4 + [math.log(100.0), math.log(20000.0), 3.0])


def split_forces() -> dict:
    """The split's forces: the newest tone set in the cache (the default bowing, mf, Helmholtz
    notes). Its key moved since only with the engine's off-by-default bounce and hand."""
    import bass_tone as bt
    import fable_bass_split as sp

    from tutti.strings.violin import engine as en

    path = max(bt.CACHE.glob("tone_notes_*.json"), key=lambda p: p.stat().st_mtime)
    have = json.loads(path.read_text(encoding="utf-8"))
    f = np.fft.rfftfreq(bt.NPER, 1 / en.FS_SIM)
    out = {}
    for r in have.values():
        if r["dyn"] != "mf" or r["motion"] != "helmholtz":
            continue
        f0 = 440 * 2 ** ((r["midi"] - 69) / 12) * 2 ** (r["held_cents"] / 1200)
        out[(r["string"], r["midi"])] = sp._psd_harmonics(
            f, np.asarray(r["bridge_psd"], dtype=float), f0
        )
    print("forces from", path.name)
    return out


def apply_picks() -> None:
    """The user's bowed-tone picks (``ode11_7``, docs/fable/BASS_TONE_FABLE.md round 11) set at run
    time as ``fable_bass_phrase.play`` sets them for that take (not yet the bass's defaults):
    round 3's grip with no extra force at the bow change, the first note off at 4 m/s^2 on every
    string, the tick (grain x 5 at 4-16 kHz growing as the sliding speed squared), the hair's
    waves at Q 2. The bow's inertia is ``simulate_picks``'."""
    import dataclasses

    import fable_bass_phrase as fph

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import player as pl

    if getattr(db, "_picks_on", False):
        return
    db.PROFILE = {
        **db.PROFILE, "CHANGE_ACCEL": 7.6, "LEGATO_BITE": 1.0, "CROSS_SPEED": 0.5,
        "ATTACK_ACCEL": ((0.2, 4.0), (0.5, 4.0), (0.7, 4.0)), "ATTACK_STRING": None,
        "ROSIN_NOISE": 5.0 * pl.ROSIN_NOISE, "ROSIN_BAND_HZ": (4000.0, 16000.0),
        "ROSIN_POINTS": pl.ROSIN_POINTS,
    }  # fmt: skip
    base = db.bow_model

    def bow_model(kind=db.BOW, speed_m_s=None):
        bm = base(kind, speed_m_s)
        if bm is None:
            return bm
        return dataclasses.replace(
            bm, hair_waves=fph.hair_waves({"q": 2.0}, bm.hair_k_n_m),
            rosin_slip_v_m_s=1.0, rosin_slip_exp=2.0,
        )  # fmt: skip

    db.bow_model = bow_model
    db._picks_on = True


def simulate_picks(ctl) -> dict:
    import fable_bass_phrase as fph

    return fph.simulate(ctl, None, None, None, 1, {"m": 0.6, "k": 300.0})


def _picks_note(args: tuple[int, int, int]) -> dict:
    """``bass_tone._render_one`` at mf under the picks: the bridge force's harmonics over the held
    part, the motion, the held pitch."""
    import bass_tone as bt
    import fable_bass_split as sp
    from scipy import signal

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    apply_picks()
    s, midi, unit = args
    db.BODY_UNIT = unit  # the body's draw (the string feels its modes' masses)
    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, bt.VEL["mf"]), Event(bt.SECONDS - 0.3, midi, False)]
    ctl, _ = db.perform_plan(ev, bt.SECONDS, seed=1000 + midi + 100 * s, natural=True,
                             vibrato=False, only_string=s)  # fmt: skip
    out = simulate_picks(ctl)
    a, b = int(bt.SEG_S[0] * fs), int(bt.SEG_S[1] * fs)
    f, pf = signal.welch(out["bridge_n"][a:b], fs, nperseg=bt.NPER)
    f0 = 440 * 2 ** ((midi - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    dv = out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b])
    st = db.slip_starts(dv, vb)
    held = 1200 * np.log2(fs / float(np.median(np.diff(st))) / f0) if st.size > 3 else float("nan")
    f0h = f0 * 2 ** ((held if np.isfinite(held) else 0.0) / 1200)
    return {"string": s, "midi": midi, "motion": db.classify_motion(dv, f0, vb),
            "held_cents": float(held), "harm": sp._psd_harmonics(f, pf, f0h).tolist()}  # fmt: skip


def picks_forces(workers: int, unit: int = 1) -> dict:
    """The tone set's mf notes under the picks, cached by the source (``bass_tone.source_key``)."""
    from concurrent.futures import ProcessPoolExecutor

    import bass_tone as bt

    path = bt.CACHE / f"tone_picks_{bt.source_key()}{'' if unit == 1 else f'_draw{unit}'}.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    refs = bt.ref_bands()
    jobs = sorted({(s, m) for r in ("iowa01", "iowa12") for s, m in refs[r]["mf"] if m >= 28})
    todo = [j for j in jobs if f"{j[0]}:{j[1]}" not in have]
    print(f"{len(jobs)} notes, {len(todo)} to render", flush=True)
    if todo:
        with ProcessPoolExecutor(min(workers, len(todo))) as ex:
            for k, r in enumerate(ex.map(_picks_note, [(*j, unit) for j in todo])):
                have[f"{r['string']}:{r['midi']}"] = r
                if k % 10 == 0:
                    print(
                        k,
                        r["string"],
                        r["midi"],
                        r["motion"],
                        f"{r['held_cents']:+.0f} c",
                        flush=True,
                    )
        path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
    ok = {(r["string"], r["midi"]): np.array(r["harm"]) for r in have.values()
          if r["motion"] == "helmholtz"}  # fmt: skip
    print(f"{len(ok)} of {len(have)} notes in Helmholtz motion")
    return ok


def data(forces: dict | None = None):
    """Per reference: rows (note, harmonic, f, D dB) up to FMAX_HZ and the train mask."""
    import fable_bass_split as sp

    forces = split_forces() if forces is None else forces
    out = {}
    for ref in REFS:
        rows, keys = sp.rows_for(ref, forces)
        rows = rows[rows[:, 2] < FMAX_HZ]
        out[ref] = (rows, len(keys), (rows[:, 0].astype(int) % 3) != 0)
    return out


def _resid(rad_bin_db: np.ndarray, edges: np.ndarray, rows, n_notes: int, train: np.ndarray,
           score: np.ndarray):  # fmt: skip
    """D - R(f) with each note's level removed (its mean over the train rows, or over its own
    rows for a left-out note), on ``score``'s rows."""
    b = np.clip(np.searchsorted(edges, rows[:, 2]) - 1, 0, rad_bin_db.size - 1)
    r = rows[:, 3] - rad_bin_db[b]
    note = rows[:, 0].astype(int)
    out = r.copy()
    for k in range(n_notes):
        sel = note == k
        if sel.any():
            out[sel] -= r[sel].mean()
    return out[score]


def score(model: Model, a: np.ndarray, d: dict) -> dict:
    rad = model.rad_db(a)
    return {
        ref: float(np.sqrt(np.mean(_resid(rad, model.edges, rows, n, tr, ~tr) ** 2)))
        for ref, (rows, n, tr) in d.items()
    }


def fit(model: Model, d: dict, flip: bool = False, x0: np.ndarray | None = None,
        cancel: bool = False, falling: bool = False) -> np.ndarray:  # fmt: skip
    """The consensus: every bass's train rows, each bass weighted by its row count's inverse.
    ``falling``: the statistical areas may only fall above the knee (slope >= 0: a plate mode's
    cells cancel more as they shrink, ``body.Radiation``), the knee from 500 Hz."""
    x0 = Model.x_today(model.law0) if x0 is None else x0
    w = {ref: 1.0 / math.sqrt(rows[tr].shape[0]) for ref, (rows, _, tr) in d.items()}

    def res(x):
        rad = model.rad_db(model.areas(x, flip, cancel))
        return np.concatenate(
            [w[r] * _resid(rad, model.edges, rows, n, tr, tr) for r, (rows, n, tr) in d.items()]
        )

    lo, hi = LO.copy(), HI.copy()
    if falling == "coincidence":
        # below the plates' coincidence a plate mode radiates from its edge and corner strips: the
        # radiation efficiency rises as (f / fc)^0.5 to (f / fc)^2 in power (Maidanik 1962; the
        # area as its square root: f^0.25 to f^1), level above. provisional: model knowledge (a
        # spruce top 4-5 mm, E 10 / 0.8 GPa along / across the grain, 450 kg/m^3: fc ~3 / ~11 kHz)
        lo[5], hi[5], lo[6], hi[6] = math.log(2000.0), math.log(12000.0), -1.0, 0.0
    elif falling:
        lo[5], lo[6] = math.log(500.0), 0.0
    x0 = np.clip(x0, lo + 1e-6, hi - 1e-6)
    if model.kind == "law":
        x0 = x0.copy()
        x0[2] = x0[3] = x0[1]
    sol = optimize.least_squares(res, x0, bounds=(lo, hi), x_scale=1.0, diff_step=1e-3)
    return sol.x


# the variants each draw is fitted under: (P119's sign flipped, A0 from the cancellation, the
# statistical areas only falling above the knee)
VARIANTS = {
    "flip": (True, False, False),
    "cancel": (False, True, False),
    "cancel+flip": (True, True, False),
    "cancel+flip+falling": (True, True, True),
    "cancel+falling": (False, True, True),
    "cancel+flip+coincidence": (True, True, "coincidence"),
    "flip+coincidence": (True, False, "coincidence"),
}


def eq_bound(edges: np.ndarray, d: dict, rad_db: np.ndarray) -> dict:
    """A free curve per bin over today's radiativity (the EQ's own freedom): left-out rms."""
    import fable_bass_split as sp

    out = {}
    for ref, (rows, n, tr) in d.items():
        b = np.clip(np.searchsorted(edges, rows[:, 2]) - 1, 0, rad_db.size - 1)
        r = rows[:, 3] - rad_db[b]
        rr = np.column_stack([rows[:, 0], rows[:, 1], rows[:, 2], r])
        # the split's own fit (a level per note, a tilt, a curve per bin, a ridge), left-out notes
        out[ref] = sp.fit(rr, n, "body", tr)[1]
    return out


def by_bin(model: Model, a: np.ndarray, d: dict) -> np.ndarray:
    """The consensus residual per bin (each bass's rows' mean in the bin, notes' levels removed,
    then the basses' mean; NaN where no bass has a harmonic)."""
    rad = model.rad_db(a)
    nb = rad.size
    per = []
    for rows, n, _ in d.values():
        r = _resid(rad, model.edges, rows, n, np.ones(len(rows), bool), np.ones(len(rows), bool))
        b = np.clip(np.searchsorted(model.edges, rows[:, 2]) - 1, 0, nb - 1)
        per.append([r[b == i].mean() if np.any(b == i) else np.nan for i in range(nb)])
    return np.nanmean(np.array(per), axis=0)


def _draw_job(item) -> dict:
    unit, moved, variants, picks = item
    import fable_bass_split as sp

    d = data(
        picks_forces(1, picks if isinstance(picks, int) and picks > 1 else 1) if picks else None
    )
    m = Model(unit, sp.EDGES, "areas", moved)
    out = {"unit": unit, "moved": moved}
    for name in variants:
        flip, cancel, falling = VARIANTS[name]
        x = fit(m, d, flip=flip, cancel=cancel, falling=falling)
        a = m.areas(x, flip, cancel)
        sc = score(m, a, d)
        out[name] = {"rms": sc, "mean": float(np.mean(list(sc.values()))), "x": x.tolist(),
                     "bins": by_bin(m, a, d).tolist(), "areas_sig": [float(a[m.sig[s]]) for s in SIG]}  # fmt: skip
    return out


def sweep(items: list, workers: int, name: str) -> list:
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(min(workers, len(items))) as ex:
        res = list(ex.map(_draw_job, items))
    for r in res:
        names = [k for k in VARIANTS if k in r]
        print(f"draw {r['unit']:2} {json.dumps(r['moved']) if r['moved'] else '':26} "
              + " ".join(f"{k} {r[k]['mean']:5.2f}" for k in names))  # fmt: skip
        for k in names:
            x = np.array(r[k]["x"])
            print(f"      {k:20} " + " ".join(f"{n} {a:+.3f}" for n, a in zip(SIG, r[k]["areas_sig"], strict=True))
                  + f" m^2 | stat x{math.exp(x[4]):.3g} knee {math.exp(x[5]):.0f} slope {x[6]:+.2f}")  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return res


# GBA08 Fig. 8 (p. 7): bridge force (hammer) to sound pressure in Berwald Hall, first row (~7 m),
# third octaves, dB relative; "Hall / Pad" and "Hall / Floor". Digitized from the PDF's vector
# drawing (PyMuPDF), +-0.5 dB (cache/sources/bowed_strings/double_bass/
# guettler_buen_askenfelt_2008_double_bass_stage_floor_in_depth.pdf). The bass is their large
# five-string, the model's own body (GBA08 Fig. 7)
GBA08_FIG8_HZ = (40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500)
GBA08_FIG8_PAD = (-25.8, -7.8, 5.5, 5.7, 7.2, 4.3, 1.2, 7.1, 1.5, 3.2, 9.9, 10.7)
GBA08_FIG8_FLOOR = (-23.5, -10.7, 4.1, 6.4, 8.7, 4.4, -1.7, 5.3, 0.7, 3.3, 4.8, 11.5)
# Brown 2004 (thesis), Figs. 6.1 and 6.5, the round-backed bass Prb: radiated sound (8 microphones
# at 1 m, anechoic, averaged) minus the bridge's acceleration, one shaker drive (force unmeasured,
# so it cancels): sound per unit bridge acceleration, dB relative, third octaves. Read off the
# embedded raster, +-2-3 dB (cache/sources/bowed_strings/double_bass/
# brown_2004_acoustical_studies_flat_round_backed_double_bass.pdf)
BROWN_HZ = (125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150)
BROWN_P_PER_A = (-24, -17, -25, -29, -26, -28, -29, -38, -33, -30, -35, -42, -47, -45, -41)


def anchors(cands: dict) -> dict:
    """Each candidate body against the two measured anchors: GBA08 Fig. 8 (its third-octave
    radiativity, the bands' mean of |R|^2, each re its mean over 63-500 Hz; the pad's and the floor's
    mean) and Brown's sound per bridge acceleration (|R| / |j w Y| per third octave, re its mean
    over 125 Hz-1 kHz). rms dB, and the bands off by 4 dB or more."""
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    def third(fn, centres):
        out = []
        for c in centres:
            f = np.geomspace(c * 2 ** (-1 / 6), c * 2 ** (1 / 6), 400)
            out.append(10 * np.log10(np.mean(fn(f)) + 1e-300))
        return np.array(out)

    g = 0.5 * (np.array(GBA08_FIG8_PAD) + np.array(GBA08_FIG8_FLOOR))
    gk = np.array(GBA08_FIG8_HZ) >= 63
    br = np.array(BROWN_P_PER_A, dtype=float)
    bk = np.array(BROWN_HZ) <= 1000
    keep = (db.BODY_UNIT, db.RADIATION, dict(db.SIGNATURE_REL), db.A0_CANCELS)
    res = {}
    try:
        for name, cand in cands.items():
            db.BODY_UNIT, db.RADIATION, db.SIGNATURE_REL, db.A0_CANCELS = keep
            if cand is not None:
                install(cand["unit"], cand["x"], cand["variant"])
            b = db.body()
            r = third(lambda f: np.abs(bd.radiativity(b, f)) ** 2, GBA08_FIG8_HZ)
            dg = (r - r[gk].mean()) - (g - g[gk].mean())
            pa = third(lambda f: np.abs(bd.radiativity(b, f)) ** 2
                       / np.abs(2j * np.pi * f * bd.admittance(b, f)) ** 2, BROWN_HZ)  # fmt: skip
            dbr = (pa - pa[bk].mean()) - (br - br[bk].mean())
            res[name] = {"gba08": dg.tolist(), "brown": dbr.tolist()}
            print(f"{name:34} GBA08 Fig. 8 {np.sqrt(np.mean(dg[gk] ** 2)):4.1f} dB (63-500 Hz); 40 / 50 Hz"
                  f" {dg[0]:+5.1f} {dg[1]:+5.1f} | Brown p/a {np.sqrt(np.mean(dbr ** 2)):4.1f} dB: "
                  + " ".join(f"{h}:{v:+.0f}" for h, v in zip(BROWN_HZ, dbr, strict=True) if abs(v) >= 4))  # fmt: skip
    finally:
        db.BODY_UNIT, db.RADIATION, db.SIGNATURE_REL, db.A0_CANCELS = keep
    return res


def level_matched(unit: int, x, variant: str, forces: dict, forces_today: dict) -> np.ndarray:
    """``x`` with every area scaled by one factor so the tone set's radiated power (each note's
    bridge-force harmonics through the binned radiativity, summed over the mf notes) is today's.
    The shape fit leaves each note's level free, so it cannot see the areas' common scale: the
    bass is kept as loud as it was (beside the violin and the cello). ``forces``: the tone set on
    the new draw, ``forces_today`` on today's."""
    import fable_bass_split as sp

    flip, cancel, _ = VARIANTS[variant]
    today = Model(1, sp.EDGES, "areas")
    new = Model(unit, sp.EDGES, "areas")

    def power(m: Model, a: np.ndarray, forces: dict) -> float:
        rad = 10 ** (m.rad_db(a) / 10)
        tot = 0.0
        for (_, midi), hp in forces.items():
            f = (np.arange(hp.size) + 1) * 440 * 2 ** ((midi - 69) / 12)
            b = np.clip(np.searchsorted(sp.EDGES, f) - 1, 0, rad.size - 1)
            tot += float(np.sum(hp * rad[b]))
        return tot

    ratio = power(today, today.today(), forces_today) / power(
        new, new.areas(np.asarray(x), flip, cancel), forces
    )
    out = np.asarray(x, dtype=float).copy()
    out[[0, 1, 2, 3, 4]] += 0.5 * math.log(ratio)
    return out


def install(unit: int, x, variant: str) -> None:
    """A fitted candidate made the bass's body at run time: the draw, the law, the signature
    modes' factors (``bass.SIGNATURE_REL``, P119's sign in it), A0 from the cancellation."""
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    flip, cancel, _ = VARIANTS[variant]
    x = np.asarray(x, dtype=float)
    db.BODY_UNIT = unit
    db.RADIATION = bd.Radiation(
        math.exp(x[0]), math.exp(x[1]), math.exp(x[4]), math.exp(x[5]), float(x[6]),
        f"bass_radiation_refit.py: draw {unit}, {variant}",
    )  # fmt: skip
    db.SIGNATURE_REL = {"P119": (-1.0 if flip else 1.0) * math.exp(x[2] - x[1]),
                        "P237": math.exp(x[3] - x[1])}  # fmt: skip
    db.A0_CANCELS = cancel


def octaves(x: np.ndarray, fs: float) -> np.ndarray:
    """``fable_bass_attack.trim``'s measure: the octave bands 0.5-8 kHz re the level under 355 Hz."""
    from scipy import signal

    fr, p = signal.welch(x, fs, nperseg=1 << 14)
    low = p[(fr >= 45) & (fr < 355)].sum()
    return np.array([10 * np.log10(p[(fr >= c / 2**0.5) & (fr < c * 2**0.5)].sum() / low)
                     for c in (500.0, 1000.0, 2000.0, 4000.0, 8000.0)])  # fmt: skip


def thirds(x: np.ndarray, fs: float) -> np.ndarray:
    from scipy import signal

    fr, p = signal.welch(x, fs, nperseg=1 << 15)
    c = 1000 * 2.0 ** (np.arange(-14, 11) / 3)  # 40 Hz .. 10 kHz
    d = np.array(
        [
            10 * np.log10(p[(fr >= f / 2 ** (1 / 6)) & (fr < f * 2 ** (1 / 6))].sum() + 1e-30)
            for f in c
        ]
    )
    return c, d - d.mean()


def _ode_job(item) -> tuple:
    """``ode11_7`` (the approved take's settings, ``fable_bass_attack`` set ``ode11``) on a
    candidate body, no EQ: the samples at the common rate."""
    import fable_bass_phrase as fph

    name, cand = item
    if cand is not None:
        install(cand["unit"], cand["x"], cand["variant"])
    job = {
        **fph.PICK8, "strokes": fph.Ode.SLURS, "vels": fph.Ode.VELS, "vibrato": True,
        "damp_open": 0.4, "hand": {"m": 0.6, "k": 300.0}, "hair_waves": {"q": 2.0},
        "profile": {**fph.GRIP["profile"], "LEGATO_BITE": 1.0,
                    "ATTACK_ACCEL": ((0.2, 4.0), (0.5, 4.0), (0.7, 4.0)), "ATTACK_STRING": None},
        "piece": "ode", "keep_audio": True,
    }  # fmt: skip
    r = fph.play(job)
    return name, r["wav"]


HIS_NOTES = (38, 40, 42, 43, 45, 43, 42, 40, 38)  # the Ode's pitches, D2-A2, up and down


def his_notes() -> None:
    """The Philharmonia bassist's own mf single notes at the Ode's pitches (D2-A2), whole (attack to
    release), one after another, written at -20 LUFS beside the Ode. His legato phrase lies lower
    (A1-G#2): its notes put their weight in the 2nd and 3rd harmonics (110-310 Hz), where ears and
    speakers are keen, while at D2-A2 real basses and ours put ~90 % of a note in the fundamental.
    Loudness-matched, the lower phrase sounds louder; these notes are the like-for-like reference."""
    from scipy.signal import resample_poly

    from tutti.core import common
    from tutti.strings.bass import reference as br
    from tutti.strings.violin import reference as vref

    whole = {}
    for length in ("15", "1"):  # 1.5 s notes first, 1 s where the 1.5 s mf is missing (A2)
        for p in sorted(br.PHIL.glob(f"double-bass_*_{length}_mezzo-forte_arco-normal.mp3")):
            m = vref.midi_of(p.stem.split("_")[1].replace("s", "#"))
            if m in HIS_NOTES and m not in whole:
                x, fs = br._load(p)
                a, b = max(br._runs(x, fs, -40.0, 0.3), key=lambda r: r[1] - r[0])
                seg = x[max(0, a - int(0.02 * fs)) : min(x.size, b + int(0.3 * fs))]
                n = int(0.05 * fs)
                seg = seg * np.r_[np.ones(seg.size - n), np.linspace(1, 0, n)]
                whole[m] = resample_poly(seg, int(common.FS), int(fs))
    missing = [m for m in HIS_NOTES if m not in whole]
    if missing:
        raise SystemExit(f"no mf file for {missing}")
    gap = np.zeros(int(0.1 * common.FS))
    x = np.concatenate([np.r_[whole[m], gap] for m in HIS_NOTES])
    common.finish("listen", "his_notes_at_the_odes_pitches", x, root=OUT)
    for extra in ("_plate.wav", ".png"):
        (OUT / "listen" / f"his_notes_at_the_odes_pitches{extra}").unlink(missing_ok=True)
    print("written", len(HIS_NOTES), "notes,", round(x.size / common.FS, 1), "s")


def ode(cands: dict, workers: int) -> None:
    """The Ode as approved, on each candidate body with no EQ, written at -20 LUFS (no plate) to
    reports/strings/bass/radiation/listen/, and measured against the approved take (through its
    two EQs) and the bassist's phrase (his octave balance, the trim's measure)."""
    from concurrent.futures import ProcessPoolExecutor

    import soundfile as sf

    from tutti.core import common

    fab = ROOT / "reports" / "strings" / "bass" / "fable"
    appr, fa = sf.read(fab / "ode11_7_no_extra_force_hair_absorbs_more.wav")
    his, fh = sf.read(fab / "phrase_ref.wav")
    appr = appr if appr.ndim == 1 else appr.mean(1)
    his = his if his.ndim == 1 else his.mean(1)
    items = [("raw_no_eq", None), *cands.items()]
    with ProcessPoolExecutor(min(workers, len(items))) as ex:
        res = dict(ex.map(_ode_job, items))
    lis = OUT / "listen"
    lis.mkdir(parents=True, exist_ok=True)
    oh, oa = octaves(his, fh), octaves(appr, fa)
    c, ta = thirds(appr, fa)
    print("octave bands 0.5 / 1 / 2 / 4 / 8 kHz re < 355 Hz, minus the bassist's phrase (dB);"
          " third-octave shape 40 Hz-10 kHz off the approved take (rms dB)")  # fmt: skip
    print(f"{'approved (two EQs)':34} " + " ".join(f"{v:+5.1f}" for v in oa - oh))
    rows = {"approved": (oa - oh).tolist()}
    for name, wav in res.items():
        o = octaves(wav, float(common.FS))
        _, t = thirds(wav, float(common.FS))
        print(f"{name:34} " + " ".join(f"{v:+5.1f}" for v in o - oh)
              + f" | off approved {np.sqrt(np.mean((t - ta) ** 2)):4.1f} dB: "
              + " ".join(f"{f:.0f}:{d:+.0f}" for f, d in zip(c, t - ta, strict=True) if abs(d) >= 3))  # fmt: skip
        rows[name] = {"octaves_re_his": (o - oh).tolist(), "thirds_off_approved": (t - ta).tolist()}
        common.finish("listen", f"ode_{name}", wav, root=OUT)
        (lis / f"ode_{name}_plate.wav").unlink(missing_ok=True)
    (OUT / "ode_check.json").write_text(
        json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def check(units: list[int]) -> None:
    import fable_bass_split as sp

    edges = sp.EDGES
    d = data()
    print("rows per bass:", {r: v[0].shape[0] for r, v in d.items()})
    rows_out = []
    for unit in units:
        res = {}
        for kind in ("law", "areas"):
            m = Model(unit, edges, kind)
            if kind == "law" and unit == units[0]:
                res["today"] = (score(m, m.today(), d), Model.x_today(m.law0))
                res["eq bound"] = (eq_bound(edges, d, m.rad_db(m.today())), None)
            x = fit(m, d)
            res[kind] = (score(m, m.areas(x), d), x)
            if kind == "areas":
                xf = fit(m, d, flip=True)
                res["areas+sign"] = (score(m, m.areas(xf, True), d), xf)
        for name, (sc, x) in res.items():
            mean = float(np.mean(list(sc.values())))
            pars = "" if x is None else (
                " ".join(f"{n} x{math.exp(v):.3g}" for n, v in zip(SIG, x[:4], strict=True))
                + f" stat x{math.exp(x[4]):.3g} knee {math.exp(x[5]):.0f} Hz slope {x[6]:+.2f}"
            )  # fmt: skip
            print(f"draw {unit:2} {name:11} " + " ".join(f"{sc[r]:5.2f}" for r in REFS)
                  + f" | {mean:5.2f} | {pars}")  # fmt: skip
            rows_out.append({"unit": unit, "variant": name, "left_out_rms_db": sc, "mean": mean,
                             "x": None if x is None else x.tolist()})  # fmt: skip
        m = Model(unit, edges, "areas")
        xf = res["areas+sign"][1]
        b0, b1 = by_bin(m, m.today(), d), by_bin(m, m.areas(xf, True), d)
        print("   Hz  | today's residual | areas+sign's (consensus, dB)")
        for fc, u, v in zip(sp.CENTRES, b0, b1, strict=True):
            if np.isfinite(u):
                print(f" {fc:6.0f} | {u:+6.1f} | {v:+6.1f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check.json").write_text(
        json.dumps(rows_out, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("check", "draws", "move", "ode", "his_notes"))
    ap.add_argument("--from", dest="src", default="draws_picks", help="a sweep's json (ode)")
    ap.add_argument("--pick", nargs="*", default=[], help="unit:variant ... (ode)")
    ap.add_argument("--units", type=int, nargs="*", default=[1])
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--variants", nargs="*", default=list(VARIANTS))
    ap.add_argument("--picks", action="store_true", help="the forces under the user's picks")
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    tag = "_picks" if a.picks else ""
    if a.what == "check":
        check(a.units)
    elif a.what == "his_notes":
        his_notes()
    elif a.what == "ode":
        sw = {r["unit"]: r for r in json.loads((OUT / f"{a.src}.json").read_text(encoding="utf-8"))}
        cands = {}
        for p in a.pick:
            u, v = p.split(":")
            cands[f"draw{u}_{v.replace('+', '_')}"] = {
                "unit": int(u),
                "variant": v,
                "x": sw[int(u)][v]["x"],
            }
        ode(cands, a.workers)
    elif a.what == "draws":
        sweep([(u, None, a.variants, a.picks) for u in a.units], a.workers, a.name or f"draws{tag}")
    elif a.what == "move":
        # GBA08's five-string (A0 63, T1 94 Hz) toward A82's / B04's ordinary basses (A0 65-67,
        # T1 110-115 Hz): the frequencies only, each mode's mass and Q kept
        grid = [{"A0": a0, "T1": t1} for a0 in (63.0, 66.0, 70.0) for t1 in (94.0, 104.0, 112.0)]
        sweep(
            [(a.units[0], g, a.variants, a.picks) for g in grid], a.workers, a.name or f"move{tag}"
        )


if __name__ == "__main__":
    main()
