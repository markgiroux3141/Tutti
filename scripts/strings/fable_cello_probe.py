"""Probes for docs/fable/CELLO_TONE_FABLE.md: the cello with its body's level set to the sources',
at runtime (no default changed, nothing written under config/). One variant per run, one thread.

    PYTHONPATH=. OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe \
        scripts/strings/fable_cello_probe.py VARIANT tone|notes|window|all

Variants (``VARIANTS``):
- ``v0``: the defaults (session 6's).
- ``v1``: the low modes' level at ZW14's: the wolf mode's mass raised until the coupled peak at
  the bridge's top is ZW14 Table II's -25.0 dB re 1 m/(s N) (held by a player, the Q's own
  source), its neighbours P200 / P209 / B1+ kept at half its peak, A0's mass kept (its absolute
  level, which the bowing bound found, is ZW14 Fig. 6's ~-40 dB); the eliminator off.
- ``v2``: ``v1`` with the bridge's top at 4.5 g (the mass line 1 / (w m) of |Y| above the bridge's
  resonance: ZW14 Fig. 6 ~-40 dB at 4 kHz, M16 Fig. 2.13a 0.01 s/kg at 4 kHz and 0.004 at 7 kHz:
  4-5.7 g; the model's 16 g is the violin's 1.5 g scaled by the bridges' masses).
- ``v2w``: ``v2`` played at Wofford's measured place and forces (the bow at 72 mm, ``BOW_PLACE``
  1; the per-string force as Z0 ** 0.25 of the A's so the four are within W18's 1.6-1.9 N spread).

Steps:
- ``tone``: Iowa's held mf notes (53) as cello_tone.py renders them; the bridge force's spectrum,
  the motion; then the radiation law refitted to Iowa's mf LTAS in memory (CE4's fit, mf only).
- ``notes``: nine held mf notes (natural player, seed 7, 3 s) with that law, kept as 48 kHz
  arrays; the ear measures (fable_cello_ear.measure) against Iowa's same notes.
- ``window``: a steady bow at 72 mm on the open C, the open D and A2 on the C over a ladder of
  forces: the motion and the share between the harmonics (where the window's bottom is).

-> cache/strings/cello/fable/<variant>_*.json, .npy
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import optimize, signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
CACHE = ROOT / "cache" / "strings" / "cello" / "fable"

VARIANTS = {
    "v0": {},
    "v1": {"peak_db": -25.0, "eliminator": None},
    "v2": {"peak_db": -25.0, "eliminator": None, "bridge_kg": 0.0045},
    "v2w": {
        "peak_db": -25.0,
        "eliminator": None,
        "bridge_kg": 0.0045,
        "place": 1.0,
        "z_power": (0.25, 0.25),
    },
    "v0w": {"place": 1.0, "z_power": (0.25, 0.25)},
}
NOTES9 = ((0, 36), (0, 45), (1, 43), (1, 52), (2, 50), (2, 57), (2, 59), (3, 57), (3, 64))


def _peak_db(ce, bd) -> tuple[float, float]:
    spec = ce._spec(ce.WOLF_TRIM, None)
    f = np.linspace(150.0, 215.0, 1301)
    y = np.abs(bd.admittance(bd.state_space(spec, bd.unit_modes(spec, ce.BODY_UNIT)), f))
    i = int(np.argmax(y))
    return float(f[i]), 20 * math.log10(float(y[i]))


def apply(name: str) -> dict:
    """Set the variant on the cello's module (this process only). Returns what was set."""
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce

    v = VARIANTS[name]
    info = {"variant": name}
    if not v:
        info["peak"] = _peak_db(ce, bd)
        return info
    if "bridge_kg" in v:
        ce.BRIDGE_KG = v["bridge_kg"]
    if "peak_db" in v:
        a0_kg = ce._peak_mass(97.0, 18.0, ce.A0_PEAK)
        base_kg, base_a0 = ce.WOLF_KG, ce.A0_PEAK
        for _ in range(8):
            ce.A0_PEAK = base_a0 * ce.WOLF_KG / base_kg  # A0's mass kept
            ce.WOLF_TRIM = 1.0
            ce.WOLF_TRIM = ce._wolf_trim()
            _f, pk = _peak_db(ce, bd)
            ce.WOLF_KG *= 10 ** ((pk - v["peak_db"]) / 20)
        ce.A0_PEAK = base_a0 * ce.WOLF_KG / base_kg
        ce.WOLF_TRIM = 1.0
        ce.WOLF_TRIM = ce._wolf_trim()
        assert abs(ce._peak_mass(97.0, 18.0, ce.A0_PEAK) - a0_kg) < 1e-6
    elif "bridge_kg" in v:
        ce.WOLF_TRIM = 1.0
        ce.WOLF_TRIM = ce._wolf_trim()
    if "eliminator" in v:
        ce.ELIMINATOR = v["eliminator"]
    ce.BODY = ce._spec(ce.WOLF_TRIM, ce.ELIMINATOR)
    ce.TUNE_BY_BOW = False  # tuning.json is the default body's; the in-situ tuning follows the body
    if "place" in v:
        import cello_texture_ab as ab

        ab.configure(1.0, 0.25, v["place"])
    if "z_power" in v:
        ce.FORCE_Z_POWER = v["z_power"]
    info.update(
        wolf_kg=round(ce.WOLF_KG, 4),
        wolf_trim=ce.WOLF_TRIM,
        a0_peak=round(ce.A0_PEAK, 4),
        bridge_kg=ce.BRIDGE_KG,
        peak=_peak_db(ce, bd),
        eliminator=ce.ELIMINATOR is not None,
    )
    law = CACHE / f"{name}_law.json"
    if law.exists():
        r = json.loads(law.read_text(encoding="utf-8"))
        ce.RADIATION = bd.Radiation(
            r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], "fable probe"
        )
    return info


def tone(name: str) -> dict:
    """The mf tone set's bridge forces and the radiation law refitted to Iowa's mf LTAS."""
    import cello_tone as ct

    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en

    path = CACHE / f"{name}_tone.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    held = cr.held_notes("mf")
    t0 = time.time()
    for s, m in sorted(held):
        key = f"mf:{s}:{m}"
        if key not in have:
            r = ct._render_one(("mf", s, m))
            r.pop("radiated_psd")
            have[key] = r
    if time.time() - t0 > 1:
        path.write_text(json.dumps(have), encoding="utf-8", newline="\n")
        print(f"rendered in {time.time() - t0:.0f} s")
    f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
    modes, basis = ct.radiativity_basis(f)
    notes = [r for r in have.values() if (r["string"], r["midi"]) in held]
    real_b = {}
    for k, x in held.items():
        fi, pi = signal.welch(x - x.mean(), ct.FS_REF, nperseg=min(1 << 13, x.size))
        real_b[k] = ct._bands(fi, pi)
    real = ct._shape(sum(real_b[(r["string"], r["midi"])] for r in notes))

    # the levels are matched, so only the groups' ratios are determined: the plate's held at 1
    lo = np.array([math.log(1e-3), math.log(1e-3), math.log(300.0), -3.0])
    hi = np.array([math.log(1e3), math.log(1e3), math.log(12_000.0), 3.0])

    def full(x4):
        return np.array([x4[0], 0.0, x4[1], x4[2], x4[3]])

    def resid(x4):
        rad2 = np.abs(ct.areas(modes, ct.law_of(full(x4))) @ basis) ** 2
        dd = (ct._shape(ct._model_bands(notes, f, rad2)) - real)[ct.FIT]
        return dd - dd.mean()

    r0 = resid(np.array([0.0, 0.0, math.log(1e9), 0.0]))
    best = None
    for x0 in (
        [0.0, 0.0, math.log(3000.0), 1.0],
        [0.0, 3.0, math.log(1100.0), -1.5],
        [0.0, 0.0, math.log(1100.0), -0.5],
    ):
        sol = optimize.least_squares(resid, np.array(x0), bounds=(lo, hi))
        if best is None or sol.cost < best.cost:
            best = sol
    best.x = full(best.x)
    law = ct.law_of(best.x)
    # the law in force (cello.RADIATION, fitted on the default body) on this body's forces
    rad2 = np.abs(ct.areas(modes, ce.RADIATION) @ basis) ** 2
    dd = (ct._shape(ct._model_bands(notes, f, rad2)) - real)[ct.FIT]
    motions = [r["motion"] for r in notes]
    out = {
        "notes": len(notes),
        "helmholtz": motions.count("helmholtz"),
        "motions": {k: motions.count(k) for k in sorted(set(motions))},
        "law": {
            "air": law.air,
            "plate": law.plate,
            "stat": law.stat,
            "knee_hz": law.knee_hz,
            "slope": law.slope,
        },
        "rms_db_unfitted": round(float(np.std(r0)), 2),
        "rms_db_law_in_force": round(float(np.std(dd)), 2),
        "rms_db_refitted": round(float(np.std(best.fun)), 2),
        "stat_over_plate_db": round(20 * math.log10(law.stat / law.plate), 1),
        "air_over_plate_db": round(20 * math.log10(law.air / law.plate), 1),
        "force_n_by_string": [
            round(float(np.median([r["force_n"] for r in notes if r["string"] == s])), 2)
            for s in range(4)
        ],
    }
    (CACHE / f"{name}_law.json").write_text(json.dumps(out["law"]), encoding="utf-8", newline="\n")
    ce.RADIATION = bd.Radiation(law.air, law.plate, law.stat, law.knee_hz, law.slope, "fable probe")
    return out


def notes(name: str) -> dict:
    import fable_cello_ear as ear

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr
    from tutti.woodwind.air import Event

    held = cr.held_notes("mf")
    res = {}
    for s, m in NOTES9:
        key = f"{'CGDA'[s]}{m}"
        path = CACHE / f"{name}_{key}.npy"
        if path.exists():
            x = np.load(path)
        else:
            ev = [Event(0.05, m, True, 0.5), Event(2.6, m, False)]
            ctl, _ = ce.perform_plan(ev, 3.0, seed=7, natural=True, vibrato=False, only_string=s)
            x = ce.to_wav(ce.simulate(ctl)["radiated"], 48000).astype(np.float32)
            np.save(path, x)
        f0 = 440 * 2 ** ((m - 69) / 12)
        res[key] = {
            "model": ear.measure(x, 48000.0, f0),
            "iowa": ear.measure(held[(s, m)], 44100.0, f0),
        }
    return res


def summary(res: dict) -> dict:
    """Medians over the notes, and each note's band balance against Iowa's (rms over the bands
    60 Hz-8 kHz of the level differences, each note's mean difference removed)."""
    keys = sorted({k for v in res.values() for k in v["model"] if k not in ("f0_hz", "seconds")})
    out = {
        k: [
            round(float(np.nanmedian([v[w].get(k, np.nan) for v in res.values()])), 3)
            for w in ("iowa", "model")
        ]
        for k in keys
    }
    bal = {}
    for note, v in res.items():
        d = np.array(
            [
                v["model"].get(f"lev_{lo}", np.nan) - v["iowa"].get(f"lev_{lo}", np.nan)
                for lo in (60, 200, 500, 1000, 2000, 4000)
            ]
        )
        d = d[np.isfinite(d)]
        bal[note] = round(float(np.sqrt(np.mean(d**2))), 1)
    out["balance_rms_db_by_note"] = bal
    out["balance_rms_db_median"] = float(np.median(list(bal.values())))
    return out


def window(name: str) -> list:
    """A steady bow at 72 mm over a ladder of forces (the map's mf speed)."""
    import fable_cello_ear as ear

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    path = CACHE / f"{name}_window.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    fs = en.FS_SIM
    a, b = int(0.9 * fs), int(2.1 * fs)
    rows = []
    for s, m in ((0, 36), (2, 50), (0, 45), (1, 43)):
        f0 = 440 * 2 ** ((m - 69) / 12)
        for force in (0.3, 0.6, 1.0, 1.8, 2.7, 4.0, 6.0):
            ev = [Event(0.05, m, True, 0.5), Event(2.2, m, False)]
            ctl, _ = ce.perform_plan(ev, 2.4, seed=7, natural=False, vibrato=False, only_string=s)
            ctl.bow_force_n = ctl.bow_force_n * (force / float(np.median(ctl.bow_force_n[a:b, s])))
            ctl.bow_x_m = ctl.bow_x_m * (0.072 / float(np.median(ctl.bow_x_m[a:b])))
            out = ce.simulate(ctl)
            vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
            motion = ce.classify_motion(
                out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs
            )
            ms = ear.measure(ce.to_wav(out["radiated"][a:b], 48000), 48000.0, f0)
            rows.append({
                "string": s, "midi": m, "force_n": force, "speed_m_s": round(vb, 3),
                "motion": motion, "off_pct": round(ms["off_pct"], 3),
                "cents": round(1200 * math.log2(ms["f0_hz"] / f0), 1),
            })  # fmt: skip
            print(rows[-1], flush=True)
    path.write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    return rows


def thermal(name: str) -> list:
    """The window's top against the thermal contact (docs/fable/CELLO_TONE_FABLE.md "The window's
    top"): the open D under a steady bow at 72 mm (beta 0.104), a ladder of forces, at 0.28 m/s
    (the map's mf) and at Galluzzo 2004's 0.05 m/s, for the friction law ("g04", "w03") and the
    kernel's contact force (``cello.THERMAL_FORCE_N``: 1.7 N the default, the whole bow's force on
    each contact point; 0.425 N a point's own quarter; 0.034 N one hair's of ~50 in contact,
    provisional: model knowledge). Galluzzo's measured limits on a cello D (a rosined rod, 0.05
    m/s): Helmholtz between 0.00086 / beta^2 and 0.13 / beta N, i.e. 0.08-1.25 N here, and by
    Schelleng's scaling with the speed 0.44-7.0 N at 0.28 m/s."""
    import fable_cello_ear as ear

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    path = CACHE / f"{name}_thermal.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    done = {(r["law"], r["contact_n"], r["speed"], r["force_n"]) for r in rows}
    fs = en.FS_SIM
    a, b = int(0.9 * fs), int(2.1 * fs)
    s, m = 2, 50
    f0 = 440 * 2 ** ((m - 69) / 12)
    base_law, base_n = ce.THERMAL_LAW, ce.THERMAL_FORCE_N
    cases = [("g04", 1.7, 0.05), ("g04", 1.7, 0.28), ("w03", 1.7, 0.28), ("g04", 0.425, 0.28),
             ("w03", 0.425, 0.28), ("g04", 0.034, 0.28), ("w03", 0.034, 0.28), ("w03", 0.034, 0.05),
             # the friction's swing: S08's levels on W03's shape (0.8 -> 0.4), and the Bach's
             # crossing speed
             ("w03_s08", 1.7, 0.28), ("w03_s08", 1.7, 0.05), ("g04", 1.7, 0.15),
             ("w03_s08", 1.7, 0.15)]  # fmt: skip
    for law, contact, speed in cases:
        ladder = (
            (0.05, 0.1, 0.2, 0.4, 0.8, 1.25, 2.0, 3.0)
            if speed < 0.1
            else (0.3, 0.6, 1.0, 1.8, 2.7, 4.0, 6.0, 9.0)
        )
        for force in ladder:
            if (law, contact, speed, force) in done:
                continue
            ce.THERMAL_LAW, ce.THERMAL_FORCE_N = law, contact
            ev = [Event(0.05, m, True, 0.5), Event(2.2, m, False)]
            ctl, _ = ce.perform_plan(ev, 2.4, seed=7, natural=False, vibrato=False, only_string=s)
            ctl.bow_force_n = ctl.bow_force_n * (force / float(np.median(ctl.bow_force_n[a:b, s])))
            ctl.bow_x_m = ctl.bow_x_m * (0.072 / float(np.median(ctl.bow_x_m[a:b])))
            ctl.bow_v_m_s = ctl.bow_v_m_s * (speed / float(np.median(np.abs(ctl.bow_v_m_s[a:b]))))
            out = ce.simulate(ctl)
            vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
            motion = ce.classify_motion(
                out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]), f0, vb, fs
            )
            ms = ear.measure(ce.to_wav(out["radiated"][a:b], 48000), 48000.0, f0)
            temp = out.get("temperature_k")
            hot = None if temp is None else temp[a:b, s]
            rows.append({
                "law": law, "contact_n": contact, "speed": speed, "force_n": force,
                "motion": motion, "off_pct": round(ms["off_pct"], 3),
                "cents": round(1200 * math.log2(ms["f0_hz"] / f0), 1),
                "lev_1000": round(ms.get("lev_1000", 0), 1),
                "lev_2000": round(ms.get("lev_2000", 0), 1),
                "lev_4000": round(ms.get("lev_4000", 0), 1),
                "temp_k_p95": None if hot is None else round(float(np.percentile(hot, 95)), 1),
                "temp_k_mean": None if hot is None else round(float(np.mean(hot)), 1),
            })  # fmt: skip
            print(rows[-1], flush=True)
            path.write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    ce.THERMAL_LAW, ce.THERMAL_FORCE_N = base_law, base_n
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=sorted(VARIANTS))
    ap.add_argument("what", choices=("tone", "notes", "window", "all", "info", "thermal"))
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    print(json.dumps(apply(a.variant)))
    if a.what in ("tone", "all"):
        t = tone(a.variant)
        print(json.dumps(t, indent=1))
    if a.what in ("notes", "all"):
        t0 = time.time()
        res = notes(a.variant)
        s = summary(res)
        (CACHE / f"{a.variant}_notes.json").write_text(
            json.dumps({"notes": res, "summary": s}, indent=1), encoding="utf-8", newline="\n"
        )
        print(f"notes in {time.time() - t0:.0f} s")
        print(json.dumps(s, indent=1))
    if a.what in ("window", "all"):
        window(a.variant)
    if a.what == "thermal":
        thermal(a.variant)


if __name__ == "__main__":
    main()
