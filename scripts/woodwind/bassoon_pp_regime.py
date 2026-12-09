"""The pp regime (decision 13 (c)): does our bassoon have a non-beating branch, and where?

The hand of God (reports/woodwind/bassoon/pp/README.md) says a real pp is a reed that never shuts
(0.1-0.6 S0) where ours beats (closed 10-17 % at Bn1's pp breath). The theory (Dalmont, Gilbert &
Kergomard 2000) gives a cone an inverse onset: no small, non-beating oscillation at the threshold.
But on a falling breath the large branch shrinks toward its fold, and the old ramps (mean lips, no
lump) showed the reed shutting less and less there.

``ramp``: per note, main's pp reed (the paired pp lip, Grothe's volume), tongued at the note's mf
breath (Bn1), held 0.5 s, then the breath falls linearly to 0 over FALL_S. Per window: the regime,
the closed share, the reed pressure's rms / pm, the radiated level re main's ff of the note, and the
energy above 1 / 2 kHz re the whole (``bassoon_pp_probe.hf_measures``, the measure of the --hf
table). TinySOL's pp beside it.

``hold``: 1.0-1.5 x the ramp's lowest breath, reached by a fall from mf and by a tongued attack,
held. ``onset``: the ramp on four notes per VARIANTS (one reed / flow property changed), read one
window above extinction: does the swing shrink there (a direct onset) or stay (an inverse one)?
``rise``: no tongue, the breath rising slowly: where and how the oscillation is born.

    uv run python scripts/woodwind/bassoon_pp_regime.py ramp [--notes ...] [--jobs 14]
    uv run python scripts/woodwind/bassoon_pp_regime.py hold
    uv run python scripts/woodwind/bassoon_pp_regime.py onset [--variants ...]

Writes reports/woodwind/bassoon/pp_regime/{ramp_pp,hold_pp,onset}.json (README.md there).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_pp_probe as ppp  # noqa: E402
from bassoon_pp_god import refine_f0  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM, Controls  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/pp_regime"
HOLD_S = 0.5
FALL_S = 6.0
WIN_S = 0.2
FS_RAD = FS_SIM / 2


def ff_level_db(note: str) -> float | None:
    """Main's ff of the note, radiated rms (dB re 1 Pa) over its sustain (b3 main run)."""
    sig = np.load(b3.OUT / "main_signals.npz")
    key = f"{note}_ff_radiated"
    if key not in sig:
        return None
    x = b3._sustain(sig[key], 48000, b3.BODY_S)
    return 20 * math.log10(float(np.std(x)))


# The onset's probe: one reed property changed at a time (a diagnostic, not a model change).
# 'gamma': the opening's law S0 (1 - dp / pM)^gamma (Grothe Eq. 4.28 measured 3/2), the spring's
# small-signal stiffness kept (k = pM / (gamma S0), so f_hz holds); 'q_half': the lipped reed's
# damping doubled; 'no_lump': without Grothe's volume made up (decision 8 (b)).
VARIANTS = {
    "base": {},
    "gamma1": {"gamma": 1.0},
    "gamma2.5": {"gamma": 2.5},
    "q_half": {"q_scale": 0.5},
    "no_lump": {"volume_m3": 0.0},
    # the flow: double_reed's pressure recovery (Almeida et al. 2007's C_P 0.8, measured on the
    # oboe's staple; provisional here) past the channel's narrowest section (the tip, 15.4 mm^2,
    # bassoon.REED_STATIONS_MM); Grothe's flow parameter at his measured ends (Sec. 4.2.3)
    "recovery": {"inv_sc2": 0.8 / 15.36e-6**2},
    "flow0.8": {"flow_coef": 0.8},
    "flow1.2": {"flow_coef": 1.2},
    # near DGK's massless reed: the lipped resonance far over 2 f1, heavily damped, no pumping (its
    # volume kept as a lump, so Grothe's Veq holds)
    "quasistatic": {"f_hz": 4000.0, "q": 1.0, "swept_length_m": 0.0},
}


def _variant(reed: br.BassoonReed, name: str) -> br.BassoonReed:
    from dataclasses import replace

    kw = dict(VARIANTS[name])
    if "q_scale" in kw:
        kw["q"] = reed.q * kw.pop("q_scale")
    if kw.get("swept_length_m") == 0.0:
        kw["volume_m3"] = reed.volume_m3 + br.pump_volume_m3(reed)
    return replace(reed, **kw)


def ramp_note(args: tuple) -> dict:
    note, lip_dyn, *rest = args
    variant = rest[0] if rest else "base"
    import bassoon_reed_check as chk

    m = b3.midi(note)
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    p0 = b3.breath_pa(m, "mf")
    n = int((HOLD_S + FALL_S) * FS_SIM)
    t = np.arange(n) / FS_SIM
    mouth, tongue = b3.attack(t, p0, "tongued")
    mouth = mouth * np.clip(1 - (t - HOLD_S) / FALL_S, 0, 1)
    reed = br.with_grothe_veq(
        br.embouchure(b3.lip_force_n(m, lip_dyn, "paired")), body.reed_channel_m3()
    )
    reed = _variant(reed, variant)
    out = br.simulate(bore, Controls(mouth, tongue, area), reed)
    fs_t = FS_SIM / b3.DEC
    x = signal.decimate(out["mouthpiece"], b3.DEC, ftype="fir")
    s = signal.decimate(out["reed"] / reed.s0_m2, b3.DEC, ftype="fir")
    rad = signal.decimate(out["radiated"], 2, ftype="fir")
    pmd = mouth[:: b3.DEC][: x.size]
    w = int(WIN_S * fs_t)
    wr = int(WIN_S * FS_RAD)
    rows = []
    for i, k in enumerate(range(int(HOLD_S * fs_t), x.size - w + 1, w)):
        seg = x[k : k + w] - x[k : k + w].mean()
        p = float(pmd[k : k + w].mean())
        row = {"p_pa": p, "closed": float(np.mean(s[k : k + w] < b3.CLOSED_REL))}
        row["prms_over_pm"] = float(np.std(seg)) / max(p, 1.0)
        if np.std(seg) < max(0.02 * p, 5.0):
            row["regime"] = "silent"
        else:
            f0, _ = chk.harmonic_f0(seg, fs_t, fmin=0.6 * b3.hz(m))
            c = 1200 * math.log2(f0 / b3.hz(m)) if math.isfinite(f0) else math.nan
            row["regime"] = b3.regime(c)
            row["cents"] = c
            r0 = int(HOLD_S * FS_RAD) + i * wr
            xr = rad[r0 : r0 + wr]
            row["level_db"] = 20 * math.log10(float(np.std(xr)) + 1e-12)
            if row["regime"] == "note":
                f0r = refine_f0(xr, FS_RAD, f0, span_c=20.0)
                row.update(ppp.hf_measures(xr, FS_RAD, f0r))
        rows.append(row)
    return {"note": note, "lip_dyn": lip_dyn, "lip_n": b3.lip_force_n(m, lip_dyn, "paired"),
            "pp_breath_pa": b3.breath_pa(m, "pp"), "variant": variant, "rows": rows}  # fmt: skip


ONSET_NOTES = ("C2", "F2", "A#2", "D3")
RISE_S = 8.0
RISE_WIN_S = 0.1
RISE_NOTES = ("A#1", "C2", "F2", "A#2", "D3", "F3")


def rise_note(note: str) -> dict:
    """No tongue: the breath rises linearly from 0 to 1.5 x Bn1's mf over RISE_S (a small push, not
    a tongued kick, so the oscillation is born where the rest state loses stability). Per window:
    the mouth pressure, the mouthpiece's swing / pm, the closed share, the reed's least opening."""
    m = b3.midi(note)
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    top = 1.5 * b3.breath_pa(m, "mf")
    n = int(RISE_S * FS_SIM)
    mouth = top * np.arange(n) / n
    reed = br.with_grothe_veq(
        br.embouchure(b3.lip_force_n(m, "pp", "paired")), body.reed_channel_m3()
    )
    out = br.simulate(bore, Controls(mouth, np.zeros(n), area), reed)
    w = int(RISE_WIN_S * FS_SIM)
    rows = []
    for k in range(0, n - w + 1, w):
        x = out["mouthpiece"][k : k + w]
        s = out["reed"][k : k + w] / reed.s0_m2
        p = float(mouth[k : k + w].mean())
        rows.append({
            "p_pa": p,
            "prms_over_pm": float(np.std(x)) / max(p, 1.0),
            "closed": float(np.mean(s < b3.CLOSED_REL)),
            "s_min": float(s.min()),
        })  # fmt: skip
    return {"note": note, "rows": rows}


SEED_S = 4.0
SEED_RATIOS = (1.0, 1.05, 1.1, 1.15, 1.2, 1.3)


def seed_note(args: tuple[str, float]) -> dict:
    """Held at p_pa from rest, no tongue: the breath rises over 0.3 s and carries the reeds' breath
    turbulence (double_reed.BREATH_NOISE, below 2 kHz) to seed the oscillation, so a small branch,
    if there is one, is found without the ramp's delay. The last second read."""
    from tutti.core.common import rng
    from tutti.woodwind import double_reed as dr

    note, p_pa, *rest = args
    variant = rest[0] if rest else "base"
    m = b3.midi(note)
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    n = int(SEED_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    noise = signal.sosfilt(
        signal.butter(2, 2000 / (FS_SIM / 2), output="sos"),
        rng(1, f"pp seed {note}").standard_normal(n),
    )
    noise /= max(float(np.std(noise)), 1e-30)
    mouth = p_pa * np.clip(t / 0.3, 0, 1) * (1 + dr.BREATH_NOISE * noise)
    reed = br.with_grothe_veq(
        br.embouchure(b3.lip_force_n(m, "pp", "paired")), body.reed_channel_m3()
    )
    reed = _variant(reed, variant)
    out = br.simulate(bore, Controls(mouth, np.zeros(n), area), reed)
    k = int(1.0 * FS_SIM)
    x = out["mouthpiece"][-k:]
    s = out["reed"][-k:] / reed.s0_m2
    q = [float(np.std(a)) for a in np.array_split(x - x.mean(), 4)]
    return {
        "note": note,
        "variant": variant,
        "p_pa": p_pa,
        "prms_over_pm": float(np.std(x)) / p_pa,
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "s_min": float(s.min()),
        "s_max": float(s.max()),
        "growth_db": 20 * math.log10(q[-1] / max(q[0], 1e-12)),
    }


def seed(notes: list[str], jobs: int, variant: str) -> None:
    dgk = {r["note"]: r["threshold_kpa"] * 1e3 for r in json.loads(
        (OUT / "dgk.json").read_text(encoding="utf-8"))}  # fmt: skip
    tasks = [(n, dgk[n] * r, variant) for n in notes for r in SEED_RATIOS]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(seed_note, tasks))
    for r in rows:
        print(
            f"{r['note']:4s} {r['p_pa'] / 1e3:5.2f} kPa ({r['p_pa'] / dgk[r['note']]:.2f} x DGK)"
            f"  swing/pm {r['prms_over_pm']:6.3f}  closed {r['closed']:.3f}  "
            f"S/S0 {r['s_min']:+.2f}..{r['s_max']:.2f}  growth {r['growth_db']:+.1f} dB"
        )
    name = "seed.json" if variant == "base" else f"seed_{variant}.json"
    (OUT / name).write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


# The player's waver on the instrument (the user, 2026-12-07: "does the instability of a real human
# have anything to do with this?"). The crow's human takes' setting the user heard as most crow-like
# (bassoon_crow.py human, w3_tr10_turb10): feedback.fluctuation's muscles at 3 x their wander and
# 10 x their tremor on the breath, the lip force and the cushion, and 10 x the breath turbulence.
WAVER = (3.0, 10.0, 10.0)
HUMAN_HOLD_S = 3.0
HUMAN_READ_S = 2.0
HUMAN_LISTEN = ("G2", "C3", "F3")


def human_note(args: tuple[str, str, bool]) -> dict:
    """Tongued at Bn1's breath for ``dyn``, held HUMAN_HOLD_S, main's paired lip for ``dyn``, with
    or without WAVER. The last HUMAN_READ_S read: per 0.1 s window the closed share and the swing,
    and over it the level, the regime's share and the energy above 1 / 2 kHz."""
    import bassoon_reed_check as chk

    from tutti.core.common import rng
    from tutti.woodwind import double_reed as dr
    from tutti.woodwind import feedback as fb

    note, dyn, waver = args
    m = b3.midi(note)
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    n = int(HUMAN_HOLD_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    p0 = b3.breath_pa(m, dyn)
    mouth, tongue = b3.attack(t, p0, "tongued")
    lip0 = b3.lip_force_n(m, dyn, "paired")
    reed = br.with_grothe_veq(br.embouchure(lip0), body.reed_channel_m3())
    track = None
    if waver:
        sw, st, sturb = WAVER
        f = {
            k: fb.fluctuation(n, 1, f"bassoon {note} {k}", sw * fb.WANDER[k], st * fb.TREMOR[k])
            for k in fb.WANDER
        }
        turb = signal.sosfilt(
            signal.butter(2, 2000 / (FS_SIM / 2), output="sos"),
            rng(1, f"bassoon {note} turbulence").standard_normal(n),
        )
        turb /= max(float(np.std(turb)), 1e-30)
        mouth = mouth * np.clip(1 + f["breath"], 0.2, None) * (1 + sturb * dr.BREATH_NOISE * turb)
        ks = np.arange(0, n + fb.HOP, fb.HOP)
        ki = np.minimum(ks, n - 1)
        lips = np.clip(lip0 * (1 + f["bite"][ki]), 1.0, 6.0)  # Grothe's fit spans ~1-6 N
        grid = [br.embouchure(float(lf)) for lf in lips]
        cush = f["cushion"][ki]
        track = {
            "s0_m2": np.array([r.s0_m2 for r in grid]),
            "p_m_pa": np.array([r.p_m_pa for r in grid]),
            "f_hz": np.array([r.f_hz for r in grid]) * np.clip(1 - fb.CUSHION_HZ * cush, 0.5, 1.5),
            "q": np.array([r.q for r in grid]) / np.clip(1 + fb.CUSHION_DAMPING * cush, 0.3, 3.0),
        }
        track = {k: np.interp(np.arange(n), ks, v) for k, v in track.items()}
    out = br.simulate(bore, Controls(mouth, tongue, area), reed, reed_track=track)
    k0 = n - int(HUMAN_READ_S * FS_SIM)
    s0 = track["s0_m2"][k0:] if track else reed.s0_m2
    s = out["reed"][k0:] / s0
    x = out["mouthpiece"][k0:]
    pm = mouth[k0:]
    w = int(0.1 * FS_SIM)
    wins = [
        (float(np.mean(s[i : i + w] < b3.CLOSED_REL)),
         float(np.std(x[i : i + w] - x[i : i + w].mean())) / max(float(pm[i : i + w].mean()), 1.0))
        for i in range(0, s.size - w + 1, w)
    ]  # fmt: skip
    fs_t = FS_SIM / b3.DEC
    xd = signal.decimate(out["mouthpiece"], b3.DEC, ftype="fir")[-int(HUMAN_READ_S * fs_t) :]
    wt = int(0.2 * fs_t)
    regs = []
    for i in range(0, xd.size - wt + 1, wt):
        f0, _ = chk.harmonic_f0(xd[i : i + wt] - xd[i : i + wt].mean(), fs_t, fmin=0.6 * b3.hz(m))
        regs.append(b3.regime(1200 * math.log2(f0 / b3.hz(m)) if math.isfinite(f0) else math.nan))
    rad = signal.decimate(out["radiated"], 2, ftype="fir")
    xr = rad[-int(HUMAN_READ_S * FS_RAD) :]
    row = {
        "note": note,
        "dyn": dyn,
        "waver": waver,
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "open_windows": float(np.mean([c < 0.005 for c, _ in wins])),
        "swing_pm": float(np.mean([v for _, v in wins])),
        "note_share": float(np.mean([r == "note" for r in regs])),
        "level_db": 20 * math.log10(float(np.std(xr)) + 1e-12),
    }
    if row["note_share"] > 0.5:
        row.update(ppp.hf_measures(xr, FS_RAD, refine_f0(xr, FS_RAD, b3.hz(m), span_c=60.0)))
    if note in HUMAN_LISTEN:
        row["_audio"] = rad[int(0.05 * FS_RAD) :]
    return row


def human(notes: list[str], jobs: int) -> None:
    import soundfile as sf

    from tutti.core.common import FS

    tasks = [(n, d, wv) for n in notes for d in ("pp", "mf") for wv in (False, True)]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(human_note, tasks))
    dst = OUT / "listen"
    dst.mkdir(parents=True, exist_ok=True)
    for r in rows:
        y = r.pop("_audio", None)
        if y is not None:
            from tutti.core.common import loudness_gain

            y = signal.resample_poly(y, FS, int(FS_RAD)) if FS_RAD != FS else y
            tag = "human" if r["waver"] else "steady"
            sf.write(dst / f"{r['note']}_{r['dyn']}_{tag}.wav", (y * loudness_gain(y)), FS)
        ffl = ff_level_db(r["note"])
        r["re_ff_db"] = r["level_db"] - ffl if ffl is not None else None
        vals = " ".join(
            f"{k}={r[k]:.2f}"
            for k in ("closed", "open_windows", "swing_pm", "note_share", "re_ff_db")
            if isinstance(r.get(k), float)
        )
        hf = " ".join(f"{k}={r[k]:.1f}" for k in ("above_1k_db", "above_2k_db") if k in r)
        print(f"{r['note']:4s} {r['dyn']} {'human ' if r['waver'] else 'steady'} {vals} {hf}")
    (OUT / "human.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


def rise(notes: list[str], jobs: int) -> None:
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(rise_note, notes))
    for r in res:
        rows = r["rows"]
        on = next((i for i, x in enumerate(rows) if x["prms_over_pm"] > 0.01), None)
        print(r["note"])
        if on is None:
            print("  silent throughout")
            continue
        for x in rows[max(on - 2, 0) : on + 10]:
            print(
                f"  {x['p_pa'] / 1e3:5.2f} kPa  swing/pm {x['prms_over_pm']:6.3f}  "
                f"closed {x['closed']:.3f}  s_min {x['s_min']:+.3f}"
            )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rise.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def onset(notes: list[str], jobs: int, variants: list[str]) -> None:
    """The falling ramp per VARIANTS: the state one window above extinction (the last window can
    be the dying tail): a direct onset's swing shrinks toward 0 there, an inverse one's stays."""
    tasks = [(n, "pp", v) for v in variants for n in notes]
    path = OUT / "onset.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    keep = [s for s in old.get("summary", []) if s["variant"] not in variants]
    keep_runs = [r for r in old.get("runs", []) if r["variant"] not in variants]
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(ramp_note, tasks))
    summary = []
    for r in res:
        ffl = ff_level_db(r["note"])
        nr = [x for x in r["rows"] if x["regime"] == "note"]
        s = {"note": r["note"], "variant": r["variant"]}
        if len(nr) >= 2:
            x = nr[-2]
            s["fold_kpa"] = round(nr[-1]["p_pa"] / 1e3, 2)
            s["near_kpa"] = round(x["p_pa"] / 1e3, 2)
            s["closed"] = round(x["closed"], 3)
            s["prms_over_pm"] = round(x["prms_over_pm"], 2)
            s["re_ff_db"] = round(x["level_db"] - ffl, 1) if ffl is not None else None
            for k in ("above_1k_db", "above_2k_db"):
                s[k] = round(x[k], 1) if k in x else None
            s["min_closed"] = round(min(y["closed"] for y in nr[:-1]), 3)
        summary.append(s)
        print(json.dumps(s))
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"summary": keep + summary, "runs": keep_runs + res}, indent=1),
        encoding="utf-8",
        newline="\n",
    )


HOLD_FALL_S = 1.0
HOLD_FOR_S = 2.5
HOLD_READ_S = 1.0
HOLD_RATIOS = (1.0, 1.05, 1.1, 1.2, 1.35, 1.5)


def hold_note(args: tuple[str, float, str]) -> dict:
    """Held at p_hold: 'fall' tongued at the mf breath, falling to p_hold over HOLD_FALL_S (a
    decrescendo onto it); 'attack' tongued straight at p_hold. The last HOLD_READ_S is read."""
    note, p_hold, how = args
    import bassoon_reed_check as chk

    m = b3.midi(note)
    body = main_bassoon()
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    p0 = b3.breath_pa(m, "mf") if how == "fall" else p_hold
    n = int((HOLD_S + HOLD_FALL_S + HOLD_FOR_S) * FS_SIM)
    t = np.arange(n) / FS_SIM
    mouth, tongue = b3.attack(t, p0, "tongued")
    if how == "fall":
        u = np.clip((t - HOLD_S) / HOLD_FALL_S, 0, 1)
        mouth = mouth * (1 - u) + p_hold * u * (mouth / p0)
    reed = br.with_grothe_veq(
        br.embouchure(b3.lip_force_n(m, "pp", "paired")), body.reed_channel_m3()
    )
    out = br.simulate(bore, Controls(mouth, tongue, area), reed)
    fs_t = FS_SIM / b3.DEC
    k = int(HOLD_READ_S * fs_t)
    x = signal.decimate(out["mouthpiece"], b3.DEC, ftype="fir")[-k:]
    s = signal.decimate(out["reed"] / reed.s0_m2, b3.DEC, ftype="fir")[-k:]
    xr = signal.decimate(out["radiated"], 2, ftype="fir")[-int(HOLD_READ_S * FS_RAD) :]
    seg = x - x.mean()
    row = {"note": note, "p_pa": p_hold, "how": how, "closed": float(np.mean(s < b3.CLOSED_REL))}
    row["s_min"], row["s_max"] = float(s.min()), float(s.max())
    row["prms_over_pm"] = float(np.std(seg)) / p_hold
    if np.std(seg) < max(0.02 * p_hold, 5.0):
        row["regime"] = "silent"
        return row
    f0, _ = chk.harmonic_f0(seg, fs_t, fmin=0.6 * b3.hz(m))
    c = 1200 * math.log2(f0 / b3.hz(m)) if math.isfinite(f0) else math.nan
    row["regime"], row["cents"] = b3.regime(c), c
    row["level_db"] = 20 * math.log10(float(np.std(xr)) + 1e-12)
    # stability inside the read: the level's swing over 0.25 s quarters
    q = [float(np.std(a)) for a in np.array_split(xr, 4)]
    row["swing_db"] = 20 * math.log10(max(q) / max(min(q), 1e-12))
    if row["regime"] == "note":
        row.update(ppp.hf_measures(xr, FS_RAD, refine_f0(xr, FS_RAD, f0, span_c=20.0)))
    return row


def hold(notes: list[str], jobs: int) -> None:
    ramp_js = json.loads((OUT / "ramp_pp.json").read_text(encoding="utf-8"))
    low = {s["note"]: s["lowest_note_kpa"] * 1e3 for s in ramp_js["summary"]}
    tasks = [
        (n, low[n] * r, how)
        for n in notes
        if math.isfinite(low.get(n, math.nan))
        for r in HOLD_RATIOS
        for how in ("fall", "attack")
    ]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(hold_note, tasks))
    for r in rows:
        ffl = ff_level_db(r["note"])
        if "level_db" in r and ffl is not None:
            r["re_ff_db"] = r["level_db"] - ffl
        keys = ("closed", "s_min", "prms_over_pm", "cents", "re_ff_db", "swing_db")
        keys += ("above_1k_db", "above_2k_db")
        vals = " ".join(f"{k}={r[k]:.2f}" for k in keys if isinstance(r.get(k), float))
        print(f"{r['note']:4s} {r['how']:6s} {r['p_pa'] / 1e3:5.2f} kPa {r['regime']:8s} {vals}")
    (OUT / "hold_pp.json").write_text(
        json.dumps({"ratios": HOLD_RATIOS, "rows": rows}, indent=1), encoding="utf-8", newline="\n"
    )


def tinysol_pp(note: str) -> dict | None:
    got = b3.tinysol(note, "pp")
    ff = b3.tinysol(note, "ff")
    if got is None:
        return None
    x, fs = got
    x = x[: int(1.0 * fs)]
    out = ppp.hf_measures(x, fs, refine_f0(x, fs, b3.hz(b3.midi(note)), span_c=80.0))
    if ff is not None:
        out["pp_re_ff_db"] = 20 * math.log10(float(np.std(got[0])) / float(np.std(ff[0])))
    return out


def ramp(notes: list[str], jobs: int, lip_dyn: str) -> None:
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(ramp_note, [(n, lip_dyn) for n in notes]))
    OUT.mkdir(parents=True, exist_ok=True)
    summary = []
    for r in res:
        ffl = ff_level_db(r["note"])
        ts = tinysol_pp(r["note"])
        notes_rows = [x for x in r["rows"] if x["regime"] == "note"]
        for x in notes_rows:
            x["re_ff_db"] = x["level_db"] - ffl if ffl is not None else None
        nb = [x for x in notes_rows if x["closed"] < 0.005]
        at_pp = min(notes_rows, key=lambda x: abs(x["p_pa"] - r["pp_breath_pa"]), default=None)
        low = min((x["p_pa"] for x in notes_rows), default=math.nan)
        s = {
            "note": r["note"],
            "pp_breath_kpa": round(r["pp_breath_pa"] / 1e3, 2),
            "lowest_note_kpa": round(low / 1e3, 2),
            "non_beating_kpa": [round(nb[0]["p_pa"] / 1e3, 2), round(nb[-1]["p_pa"] / 1e3, 2)]
            if nb
            else None,
            "at_pp_breath": {
                k: round(at_pp[k], 2)
                for k in ("closed", "re_ff_db", "above_1k_db", "above_2k_db")
                if at_pp and at_pp.get(k) is not None
            },
            "non_beating_darkest": {
                k: round(min(nb, key=lambda x: x["above_1k_db"])[k], 2)
                for k in ("p_pa", "re_ff_db", "above_1k_db", "above_2k_db", "prms_over_pm")
            }
            if nb
            else None,
            "tinysol_pp": {k: round(v, 1) for k, v in ts.items()} if ts else None,
        }
        summary.append(s)
        print(json.dumps(s))
    (OUT / f"ramp_{lip_dyn}.json").write_text(
        json.dumps({"summary": summary, "runs": res}, indent=1), encoding="utf-8", newline="\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("ramp", "hold", "onset", "rise", "seed", "human"))
    ap.add_argument("--notes", nargs="*")
    ap.add_argument("--lip", default="pp", choices=("pp", "mf", "ff"))
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--variants", nargs="*", choices=list(VARIANTS))
    a = ap.parse_args()
    if a.what == "ramp":
        ramp(a.notes or list(bn.FIRST_REGISTER), a.jobs, a.lip)
    elif a.what == "hold":
        hold(a.notes or list(bn.FIRST_REGISTER), a.jobs)
    elif a.what == "rise":
        rise(a.notes or list(RISE_NOTES), a.jobs)
    elif a.what == "human":
        human(a.notes or list(bn.FIRST_REGISTER), a.jobs)
    elif a.what == "seed":
        seed(a.notes or list(RISE_NOTES[1:]), a.jobs, (a.variants or ["base"])[0])
    else:
        onset(a.notes or list(ONSET_NOTES), a.jobs, a.variants or list(VARIANTS))


if __name__ == "__main__":
    main()
