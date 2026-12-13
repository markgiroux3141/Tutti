"""A phrase player on the live reed, with vibrato and a player's fluctuations sized from the
instrument's own sensitivity (docs/woodwind/BASSOON_PHRASE_PLAYER_HANDOFF.md; LEDGER B-225 on).
A check script: no instrument default is changed.

- **The path** (``chain``): a note's embouchure from soft to loud as knots of (lip force, breath,
  the pad's place), every knot a played, in-tune, steady point of the map: the standard pad's
  line (bassoon_lip_live.law), then one point per place further back, each the nearest louder
  one, to the note's loud end with the place free (B-221). The dynamic 0..1 is the share of the
  path's dB.
- **The practised path** (``practise``, kept in player/paths_<tube>.json): the path played as a
  swell, its top dropped while it lands in another state, its pitch corrected by ear (the breath
  where the breath moves the pitch, else the pad's place) and the result stored as a table over
  the dynamic. A player learns this once; a take reads the table.
- **The player** (``phrase``): notes with a dynamic each, tongued or slurred, rests, on the
  practised paths; the dynamic is a level common to all notes (``LEVELS``), so a scale is even
  where the notes' ranges overlap.
- **The budget** (``budget``): per note and dynamic the map's local slopes (cents and dB per kPa
  of breath, per newton of lip, per mm of place) and the distance in each dial to the nearest
  point that is not the same note. Every fluctuation's size is read from it.
- **Vibrato and the random part** (``vibrato_of``, ``random_of``): rules on the budget, never the
  oboe's numbers.

    uv run python scripts/woodwind/bassoon_lip_player.py chain [--notes G3]
    uv run python scripts/woodwind/bassoon_lip_player.py corner            # 0.3: G3, G#3, F#3
    uv run python scripts/woodwind/bassoon_lip_player.py practise [--rounds 2] [--draws 3]
    uv run python scripts/woodwind/bassoon_lip_player.py budget
    uv run python scripts/woodwind/bassoon_lip_player.py phrase [--names ...] [--draws 3]
    uv run python scripts/woodwind/bassoon_lip_player.py chorale [--kinds tongued legato]
    uv run python scripts/woodwind/bassoon_lip_player.py pulse             # which dials carry it
    uv run python scripts/woodwind/bassoon_lip_player.py verify            # the rules' sizes
    uv run python scripts/woodwind/bassoon_lip_player.py robust            # no note flips
    uv run python scripts/woodwind/bassoon_lip_player.py listen-render
    uv run python scripts/woodwind/bassoon_lip_player.py listen

Writes reports/woodwind/bassoon/lip_follow/player/.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_lip_follow as lf  # noqa: E402
import bassoon_lip_live as ll  # noqa: E402
import bassoon_lip_map as lm  # noqa: E402
import bassoon_wobble as wb  # noqa: E402

OUT = lf.OUT / "player"
TUBE = ll.TUBE
PAD = ll.PAD
PAD0_MM = 3.0  # the standard pad's front edge (B-203)
# the map's places (B-221): the pad is never asked in front of the standard 3 mm (the first
# practice run trimmed sharp soft ends forward to 1.5-2.5 mm: nine low notes nearly died there,
# their swells 31-57 dB wide and 20-40 c flat on the way up)
PLACE_LIM_MM = (3.0, 7.5)
STEP_DB = 0.5  # a chain's knot is at least this much louder than the last
IN_TUNE_C = 15.0
# the ear's trims (bassoon_lip_live's, B-223): the breath where it moves the pitch 30 c per kPa
# or more, within 0.75 kPa; else the pad's place, within TRIM_MAX_MM (design: two of the map's
# place steps)
TRIM_MIN_SLOPE = ll.TRIM_MIN_SLOPE
TRIM_MAX_KPA = ll.TRIM_MAX_KPA
TRIM_MAX_MM = 1.5
PLACE_SLOPE_C_MM = 12.0  # where a note has no pairs: the map's median (B-221: 6-11 c per 0.75 mm)
OTHER_STATE_C = 30.0  # a path's top this far off (or off the note) is another state (B-223)
N_BINS = 10
TONGUE_GAP_S = 0.06  # bassoon_perform's: a tongued note's stop before it (provisional: model
# knowledge)
RELEASE_S = 0.04  # the breath's fall at a phrase's end (provisional: model knowledge)
REST_MIN_S = 0.09  # a gap between notes at least this long is a rest (a new attack)


# ---- the map ----------------------------------------------------------------------------------

_G: dict = {}


def gathered() -> dict:
    if not _G:
        _G.update(lm.gathered(lm.load(TUBE)))
    return _G


_FILES: dict = {}


def _json(name: str) -> dict:
    if name not in _FILES:
        _FILES[name] = json.loads((lm.OUT / name).read_text(encoding="utf-8"))
    return _FILES[name]


def chain(note: str) -> list[dict]:
    """The note's path from soft to loud (the module's doc): knots of level (the map's, dB), lip
    force (N), breath (Pa), the pad's front edge (mm) and the map's pitch there (cents)."""
    lw = ll.law(note, _json(ll.LINES)["lines"])
    v = _json(ll.PLACES)["lines"][note]
    std = {(round(q["force_n"], 2), round(q["pm_pa"])): q for q in v["pads"].get(PAD, [])}
    knots = [{"level_db": lv, "lip_n": f, "breath_pa": pm, "place_mm": PAD0_MM,
              "cents": std.get((round(f, 2), round(pm)), {}).get("cents")}
             for lv, f, pm in lw["knots"]]  # fmt: skip
    hi = v["dial"][-1] if v.get("dial") else None
    if not hi or hi["pad"] == PAD or hi["level_db"] < knots[-1]["level_db"] + 1.0:
        return knots
    top = lm.pad_mm(hi["pad"])

    def knot(q: dict, pad: str) -> dict:
        return {"level_db": q["level_db"], "lip_n": q["force_n"], "breath_pa": q["pm_pa"],
                "place_mm": lm.pad_mm(pad), "cents": q["cents"]}  # fmt: skip

    for pad in lm.PLACE_PADS[1:]:
        if lm.pad_mm(pad) > top + 1e-9:
            break
        last = knots[-1]
        cand = [q for q in v["pads"].get(pad, []) if q["level_db"] > last["level_db"] + STEP_DB]
        if not cand:
            continue
        q = min(cand, key=lambda q: ((q["force_n"] - last["lip_n"]) / 0.5) ** 2
                + ((q["pm_pa"] - last["breath_pa"]) / 1e3) ** 2
                + (q["cents"] / 10.0) ** 2)  # fmt: skip
        knots.append(knot(q, pad))
    # along the last place's own line to the loud end
    pad = next(p for p in lm.PLACE_PADS if abs(lm.pad_mm(p) - knots[-1]["place_mm"]) < 1e-9)
    for q in sorted(v["pads"].get(pad, []), key=lambda q: q["level_db"]):
        last = knots[-1]
        if q["level_db"] >= last["level_db"] + ll.KNOT_DB and q["force_n"] <= last["lip_n"] + 1e-9:
            knots.append(knot(q, pad))
    if hi["level_db"] > knots[-1]["level_db"] + STEP_DB and abs(top - knots[-1]["place_mm"]) < 1e-9:
        knots.append(knot(hi, hi["pad"]))
    return knots


def straight(note: str) -> list[dict]:
    """B-223's dial path as knots: the standard pad's line, then straight to the loud end."""
    lw = ll.law(note, _json(ll.LINES)["lines"])
    knots = [{"level_db": lv, "lip_n": f, "breath_pa": pm, "place_mm": PAD0_MM, "cents": None}
             for lv, f, pm in lw["knots"]]  # fmt: skip
    dl = ll.dial(note, _json(ll.PLACES)["lines"])
    if dl:
        knots.append({"level_db": dl["level_db"], "lip_n": dl["force_n"], "breath_pa": dl["pm_pa"],
                      "place_mm": dl["pad_mm"], "cents": None})  # fmt: skip
    return knots


def on_path(knots: list[dict], d) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(lip N, breath Pa, place mm) at dynamics ``d`` (0..1: the share of the knots' dB)."""
    lv = np.array([k["level_db"] for k in knots])
    x = (lv - lv[0]) / max(lv[-1] - lv[0], 1e-9)
    d = np.clip(np.asarray(d, float), 0.0, 1.0)
    return (np.interp(d, x, [k["lip_n"] for k in knots]),
            np.interp(d, x, [k["breath_pa"] for k in knots]),
            np.interp(d, x, [k["place_mm"] for k in knots]))  # fmt: skip


# ---- the slopes and the distances (the budget) ------------------------------------------------


def _is_note(q: dict) -> bool:
    return bool(q["whole"] == q["n"] and q.get("steady") and abs(q.get("cents", 99.0)) <= 50.0)


def _pad_of(mm: float) -> str:
    return min(lm.PLACE_PADS, key=lambda p: abs(lm.pad_mm(p) - mm))


def local(note: str, lip_n: float, breath_pa: float, place_mm: float) -> dict:
    """The map around a path point, at the nearest place: the slopes of pitch (cents) and level
    (dB) against the breath (per kPa) and the lip (per N), a plane through the neighbouring
    points that are the note (within 0.6 N and 1.25 kPa, weighted by nearness); against the
    place (per mm) from pairs of the same lip and breath one place apart; and the distance in
    each dial to the nearest point that is not the same whole note in every draw (None: none
    in the map that way, with ``edge_*`` the last note seen: the distance is at least that)."""
    g = gathered()
    pad = _pad_of(place_mm)
    pts = lm.note_points(g, note, pad)
    out: dict = {"pad": pad, "n": 0}
    near = [q for q in pts if _is_note(q) and abs(q["force_n"] - lip_n) <= 0.6
            and abs(q["pm_pa"] - breath_pa) <= 1250.0]  # fmt: skip
    if len(near) >= 3:
        a = np.array([[1.0, q["force_n"] - lip_n, (q["pm_pa"] - breath_pa) / 1e3] for q in near])
        w = np.exp(-0.5 * ((a[:, 1] / 0.4) ** 2 + (a[:, 2] / 0.8) ** 2))
        sv = np.linalg.svd(a[:, 1:] * w[:, None], compute_uv=False)
        if sv[-1] > 0.05 * sv[0]:
            for key in ("cents", "level_db"):
                y = np.array([q[key] for q in near])
                co = np.linalg.lstsq(a * w[:, None], y * w, rcond=None)[0]
                unit = "c" if key == "cents" else "db"
                out[f"{unit}_per_n"], out[f"{unit}_per_kpa"] = float(co[1]), float(co[2])
            out["n"] = len(near)
    if not out["n"]:  # one row or one column of the map: the dial that has neighbours
        row = sorted((q for q in near if abs(q["force_n"] - lip_n) < 0.06),
                     key=lambda q: q["pm_pa"])  # fmt: skip
        if len(row) >= 2:
            x = np.array([q["pm_pa"] for q in row]) / 1e3
            out["c_per_kpa"] = float(np.polyfit(x, [q["cents"] for q in row], 1)[0])
            out["db_per_kpa"] = float(np.polyfit(x, [q["level_db"] for q in row], 1)[0])
            out["n"] = len(row)
    # the place: the same lip and breath one place back or forward
    k = lm.PLACE_PADS.index(pad)
    sl_c, sl_db, wts = [], [], []
    for a_, b_ in ((k - 1, k), (k, k + 1)):
        if a_ < 0 or b_ >= len(lm.PLACE_PADS):
            continue
        pa = {(round(q["force_n"], 2), round(q["pm_pa"], -1)): q
              for q in lm.note_points(g, note, lm.PLACE_PADS[a_]) if _is_note(q)}  # fmt: skip
        dmm = lm.pad_mm(lm.PLACE_PADS[b_]) - lm.pad_mm(lm.PLACE_PADS[a_])
        for q in lm.note_points(g, note, lm.PLACE_PADS[b_]):
            p = pa.get((round(q["force_n"], 2), round(q["pm_pa"], -1)))
            if p and _is_note(q):
                sl_c.append((q["cents"] - p["cents"]) / dmm)
                sl_db.append((q["level_db"] - p["level_db"]) / dmm)
                far = ((q["force_n"] - lip_n) / 0.6) ** 2 + ((q["pm_pa"] - breath_pa) / 1200.0) ** 2
                wts.append(math.exp(-0.5 * far))
    if sl_c and sum(wts) > 1e-6:
        out["c_per_mm"] = float(np.average(sl_c, weights=wts))
        out["db_per_mm"] = float(np.average(sl_db, weights=wts))
        out["n_place"] = len(sl_c)
    # the distances: along the breath at the nearest lip force, along the lip at the nearest breath
    if pts:
        f_near = min({round(q["force_n"], 2) for q in pts}, key=lambda f: abs(f - lip_n))
        row = sorted((q for q in pts if abs(q["force_n"] - f_near) < 0.006),
                     key=lambda q: q["pm_pa"])  # fmt: skip
        out.update(_reach(row, "pm_pa", breath_pa, 1e-3, "kpa"))
        col = sorted((q for q in pts if abs(q["pm_pa"] - breath_pa) <= 260.0),
                     key=lambda q: q["force_n"])  # fmt: skip
        out.update(_reach(col, "force_n", lip_n, 1.0, "n"))
    return out


def _reach(row: list[dict], key: str, x0: float, scale: float, unit: str) -> dict:
    """Along one dial from x0: the distance down and up to the nearest point that is not the
    note (``down_<unit>``, ``up_<unit>``; None where every point that way is the note, with
    ``edge_down_<unit>`` / ``edge_up_<unit>`` the furthest note seen)."""
    out = {}
    for side, sgn in (("down", -1.0), ("up", 1.0)):
        way = sorted((q for q in row if sgn * (q[key] - x0) > 1e-9),
                     key=lambda q: sgn * (q[key] - x0))  # fmt: skip
        bad = next((q for q in way if not _is_note(q)), None)
        good = [q for q in way if _is_note(q)]
        if bad is not None:
            good = [q for q in good if sgn * (q[key] - bad[key]) < 0]
        out[f"{side}_{unit}"] = None if bad is None else abs(bad[key] - x0) * scale
        out[f"edge_{side}_{unit}"] = abs(good[-1][key] - x0) * scale if good else 0.0
    return out


# ---- a take -----------------------------------------------------------------------------------


def _lip_lim() -> tuple[float, float]:
    """The lip forces the live reed has a height for (bassoon_lip_live.press_table)."""
    ll.press_of(ll.F_REF_N)
    return float(ll._TABLE["f"][0]), float(ll._TABLE["f"][-1])


def _interp(pts, t: np.ndarray) -> np.ndarray:
    a = np.asarray(pts, float)
    return np.interp(t, a[:, 0], a[:, 1])


def _oscillator(t: np.ndarray, rate_hz: float, rate_sd: float, seed: int) -> np.ndarray:
    """sin of a player's vibrato phase: each cycle's period drawn around 1 / rate (relative sd
    ``rate_sd``), the phase linear inside a cycle (tutti.woodwind.vibrato.oscillator's shape)."""
    from tutti.core.common import rng

    g = rng(seed, "bassoon player vibrato")
    start = g.uniform(0, 1)  # drawn first: the same oscillator whatever the take's length
    periods, total = [], 0.0
    while total < t[-1] + 1.0:
        p = (1.0 / rate_hz) * max(0.5, 1.0 + rate_sd * g.standard_normal())
        periods.append(p)
        total += p
    edges = np.concatenate([[0.0], np.cumsum(periods)]) - start * periods[0]
    return np.sin(2 * np.pi * np.interp(t, edges, np.arange(edges.size)))


NOISE_FS = 200.0  # the random part's own rate (its top band ends at 25 Hz)


def _band_noise(n: int, fs: float, seed: int, name: str) -> list[np.ndarray]:
    """A muscle's own motion as three independent noises of unit rms, one per band of the
    measure (bassoon_wobble.BANDS: 0.5-3.5, 3.5-8 and 8-25 Hz), so that each band's size can be
    set to what the players' straight notes show in it. Scaled on a minute of each noise, so a
    short take is not made exactly unit."""
    from scipy import signal

    from tutti.core.common import rng

    g = rng(seed, f"bassoon player {name}")
    m = int(max(n / fs, 60.0) * NOISE_FS) + int(4 * NOISE_FS)
    out = []
    for lo, hi in wb.BANDS.values():
        sos = signal.butter(2, (lo, hi), "bandpass", fs=NOISE_FS, output="sos")
        y = signal.sosfilt(sos, g.standard_normal(m))[int(4 * NOISE_FS) :]
        y = y / max(float(np.std(y)), 1e-30)
        out.append(np.interp(np.arange(n) / fs, np.arange(y.size) / NOISE_FS, y))
    return out


def render(job: dict) -> dict:
    """A take from its plan: ``fingers`` [(note, t s)] (the first: the fingering at the start),
    ``breath`` [(t, Pa)], ``lip`` [(t, N)], ``place`` [(t, mm)], ``tongue`` [(t, 0..1)], linear
    between the points; ``vib``: {rate_hz, rate_sd, seed, amps: [(t, breath's share, lip N,
    place mm)]}: the oscillator times each dial's amplitude track (linear between the points);
    ``rand``: {seed, amps: [(t, the breath's share in the slow / vibrato / fast band, the lip's
    N in the three bands)], wander: [(t, the dynamic's rms in the slow and the vibrato band,
    the path's tangent there: the breath's share, the lip's N and the place's mm per unit of
    the dynamic)]}; ``draw``: the breath x (1 + draw x NUDGE). Returns
    bassoon_lip_live.perform's record."""
    import bassoon_b3 as b3
    import bassoon_perform as bp
    from scipy import signal

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind import bassoon_tuned as btd
    from tutti.woodwind.air import FS_SIM, Controls

    tube = job.get("tube", TUBE)
    spec = json.loads((lf.OUT / "tubes" / f"{tube}.json").read_text(encoding="utf-8"))["spec"]
    body = btd.body_from_spec(spec)
    dur_s = float(job["dur_s"])
    n = int(dur_s * FS_SIM)
    t = np.arange(n) / FS_SIM
    seed = int(job.get("seed", 1))
    nts = [bp.Note(nm, ts) for nm, ts in job["fingers"]]
    area = bp.hole_areas(body, nts, n, spec, seed)
    pm = _interp(job["breath"], t)
    force = _interp(job["lip"], t)
    pad_t = _interp(job["place"], t)
    tongue = _interp(job["tongue"], t)
    vib = job.get("vib")
    if vib:
        osc = _oscillator(t, vib["rate_hz"], vib.get("rate_sd", 0.0), int(vib.get("seed", seed)))
        amps = np.asarray(vib["amps"], float)
        pm = pm * (1.0 + np.interp(t, amps[:, 0], amps[:, 1]) * osc)
        force = force + np.interp(t, amps[:, 0], amps[:, 2]) * osc
        pad_t = pad_t + np.interp(t, amps[:, 0], amps[:, 3]) * osc
    rnd = job.get("rand")
    if rnd:
        amps = np.asarray(rnd["amps"], float)
        for k, name in enumerate(("breath", "lip")):
            bands = _band_noise(n, FS_SIM, int(rnd.get("seed", seed)), name)
            x = sum(np.interp(t, amps[:, 0], amps[:, 1 + 3 * k + j]) * bands[j] for j in range(3))
            if name == "breath":
                pm = pm * (1.0 + x)
            else:
                force = force + x
        if rnd.get("wander"):
            wd = np.asarray(rnd["wander"], float)
            bands = _band_noise(n, FS_SIM, int(rnd.get("seed", seed)), "dynamic")
            w = sum(np.interp(t, wd[:, 0], wd[:, 1 + j]) * bands[j] for j in range(2))
            pm = pm * (1.0 + w * np.interp(t, wd[:, 0], wd[:, 3]))
            force = force + w * np.interp(t, wd[:, 0], wd[:, 4])
            pad_t = pad_t + w * np.interp(t, wd[:, 0], wd[:, 5])
    pm = np.maximum(pm, 0.0) * (1 + int(job.get("draw", 0)) * lf.NUDGE)
    pad_t = np.clip(pad_t, 1.0, 9.0)
    force = np.clip(force, *_lip_lim())  # a fluctuation never leaves the builds' forces
    press = ll.press_of(force)
    reed = ll.reference(job.get("variant", PAD), max(float(press.max()), 0.0), ll.TAPER_MM,
                        (float(pad_t.min()), float(pad_t.max())))  # fmt: skip
    engine = job.get("engine", lf.ENGINE)
    lf.ENGINE = engine
    reed.reset()
    reed.settle(float(press[0]), float(pad_t[0]))
    reed.set_tracks(press, pad_t)
    channel = body.reed_channel_m3()
    pump = br.RHO * br.C * br.C * abs(reed.vol_compliance_m3_pa)
    veq = br.GROTHE_VEQ_M3 if body.veq_m3 is None else body.veq_m3
    lump = max(veq - channel - pump, 0.0)
    flow = dataclasses.replace(br.embouchure(ll.F_REF_N), s0_m2=reed.flow_area_rest,
                               volume_m3=lump)  # fmt: skip
    ctl = Controls(pm, tongue, hole_area_m2=area)
    bore = body.bore(reed=True)
    t0 = time.perf_counter()
    if engine == "rust":
        from tutti.woodwind.depth import shell_rust

        out = shell_rust.simulate(bore, ctl, flow, reed, chimneys=True, log_every=lf.LOG_EVERY)
    else:
        import bassoon_shell_play as sp

        sp._DEEP["reed"] = reed
        out = br.simulate(bore, ctl, flow, chimneys=True)
    el = time.perf_counter() - t0
    dec = b3.DEC
    return {
        "name": job["name"], "tube": tube, "dur_s": dur_s, "engine": engine, "elapsed_s": el,
        "notes": [(nm, t0_) for nm, t0_, _ in job["notes"]], "refactors": reed.refactors,
        "radiated": signal.decimate(out["radiated"], 2, ftype="fir").astype(np.float32),
        "fs_rad": FS_SIM / 2,
        "mouthpiece": signal.decimate(out["mouthpiece"], dec, ftype="fir").astype(np.float32),
        "area": (out["reed"][::dec] / reed.flow_area_rest).astype(np.float32),
        "fs_trace": FS_SIM / dec,
        "f_lip": np.asarray(reed.log["f_lip"], np.float32), "fs_log": FS_SIM / lf.LOG_EVERY,
        "breath_pa": pm[::dec].astype(np.float32), "force_n": force[::dec].astype(np.float32),
        "pad_mm": pad_t[::dec].astype(np.float32),
    }  # fmt: skip


LATE_S = 0.9  # a held note has started (the low notes' placing ends by 0.8 s)


def rejudge(out: str) -> int:
    """Stored rows without ``off_late`` get it from their takes' signals."""
    path = OUT / f"{out}.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    done = 0
    for r in rows:
        take = OUT / "takes" / f"{r['name']}.npz"
        if all("off_late" in q for q in r["notes"]) or not take.exists():
            continue
        z = np.load(take)
        tr = ll.track({k: z[k] for k in ("mouthpiece", "fs_trace", "radiated", "fs_rad")})
        for q in r["notes"]:
            c = 1200 * np.log2(tr["f0"] / ll._hz(q["note"]))
            late = (tr["t"] >= q["t0"] + LATE_S) & (tr["t"] < q["t1"] - 0.03)
            off = ~(np.isfinite(c) & (np.abs(c) <= 50))
            q["off_late"] = float(np.mean(off[late])) if late.any() else None
        done += 1
    path.write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8", newline="\n")
    return done


def judge(r: dict, job: dict) -> dict:
    """A take's frames against its notes: per note its pitch's median and worst (cents, over the
    frames from 0.12 s after its start), the share within 15 c and off the note (past 50 c or no
    pitch), its level, how long it took to speak (the first frame within 30 c and 10 dB of the
    note's body); with ``dyn`` [(t, d)] the pitch and level by the dynamic (N_BINS bins, the way
    up and the way down apart)."""
    tr = ll.track(r)
    t, f0, lv = tr["t"], tr["f0"], tr["level_db"]
    out: dict = {"notes": []}
    for nm, t0, t1 in job["notes"]:
        m = (t >= t0 + 0.12) & (t < t1 - 0.03)
        if not m.any():
            m = (t >= t0 + 0.05) & (t < t1)
        c = 1200 * np.log2(f0 / ll._hz(nm))
        ok = np.isfinite(c)
        on = m & ok & (np.abs(c) <= 50)
        late = (t >= t0 + LATE_S) & (t < t1 - 0.03)
        body = float(np.median(lv[on])) if on.any() else None
        speak = None
        if body is not None:
            k = np.flatnonzero((t >= t0) & (t < t1) & ok & (np.abs(c) <= 30) & (lv >= body - 10))
            speak = float(t[k[0]] - t0) if k.size else None
        out["notes"].append({
            "note": nm, "t0": t0, "t1": t1, "frames": int(m.sum()),
            "cents_median": float(np.median(c[on])) if on.any() else None,
            "cents_lo": float(c[on].min()) if on.any() else None,
            "cents_hi": float(c[on].max()) if on.any() else None,
            "in_tune_share": float(np.mean((ok & (np.abs(c) <= IN_TUNE_C))[m])) if m.any() else 0.0,
            "off_share": float(np.mean(~(ok & (np.abs(c) <= 50))[m])) if m.any() else 1.0,
            "off_late": float(np.mean(~(ok & (np.abs(c) <= 50))[late])) if late.any() else None,
            "level_db": body, "speak_s": speak,
        })  # fmt: skip
    if job.get("dyn"):
        td = np.asarray(job["dyn"], float)
        d = np.interp(t, td[:, 0], td[:, 1])
        sgn = np.sign(np.gradient(d))
        c = 1200 * np.log2(f0 / ll._hz(job["notes"][0][0]))
        good = np.isfinite(c) & (np.abs(c) <= 50) & (t >= 0.25)
        bins = np.linspace(0.0, 1.0, N_BINS + 1)
        prof = []
        for a, b in zip(bins[:-1], bins[1:], strict=True):
            sel = (d >= a - 1e-9) & (d <= b + 1e-9)
            row = [float(0.5 * (a + b))]
            for way in (sgn >= 0, sgn <= 0):
                mm = sel & way & good
                row += [float(np.median(c[mm])) if mm.any() else None,
                        float(np.median(lv[mm])) if mm.any() else None]  # fmt: skip
            row.append(float(np.mean((sel & (t >= 0.25) & ~good)[sel & (t >= 0.25)]))
                       if (sel & (t >= 0.25)).any() else 1.0)  # fmt: skip
            prof.append(row)  # d, cents up, level up, cents down, level down, off share
        out["profile"] = prof
    return out


def _take(job: dict) -> dict:
    r = render(job)
    res = judge(r, job)
    if job.get("wob"):
        res["wobble"] = sway(r, job)
    if job.get("reach"):
        res["reach"] = {**job["reach"], **reach_read(r, job)}
    path = OUT / "takes"
    path.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path / f"{r['name']}.npz", radiated=r["radiated"], fs_rad=r["fs_rad"],
                        mouthpiece=r["mouthpiece"], area=r["area"], fs_trace=r["fs_trace"],
                        breath_pa=r["breath_pa"], force_n=r["force_n"],
                        pad_mm=r["pad_mm"])  # fmt: skip
    drop = ("breath", "lip", "place", "tongue", "dyn", "vib", "rand")
    keep = {k: v for k, v in job.items() if k not in drop}
    return {**keep, "elapsed_s": r["elapsed_s"], "refactors": r["refactors"], **res}


def sway(r: dict, job: dict) -> dict:
    """A held take's motion over ``job["wob"]`` = (t0, t1): bassoon_wobble's measure of the
    radiated sound (the one the recordings got). With a vibrato of a steady rate also the
    complex amplitudes at that rate of the pitch (c), the level and the 1-4 kHz band (dB) and of
    the three dials (kPa, N, mm), over a whole number of cycles: ``resp`` and ``drive`` as
    [real, imaginary], so a dial's gain is resp / drive."""
    note = job["notes"][0][0]
    tr = wb.tracks(np.asarray(r["radiated"], float), float(r["fs_rad"]), ll._hz(note))
    if not tr:
        return {}
    t0, t1 = job["wob"]
    out = dict(wb.wobble(tr, t0, t1) or {})
    vib = job.get("vib")
    if vib and not vib.get("rate_sd"):
        rate = float(vib["rate_hz"])
        t1c = t0 + math.floor((t1 - t0) * rate) / rate

        def at_rate(t: np.ndarray, v: np.ndarray) -> list[float]:
            m = (t >= t0) & (t < t1c)
            tt, vv = t[m], np.asarray(v, float)[m]
            vv = vv - np.polyval(np.polyfit(tt, vv, 1), tt)
            z = 2 * np.mean(vv * np.exp(-2j * np.pi * rate * tt))
            return [float(z.real), float(z.imag)]

        ts = np.arange(r["breath_pa"].size) / float(r["fs_trace"])
        out["drive"] = {"breath": at_rate(ts, r["breath_pa"] / 1e3),
                        "lip": at_rate(ts, r["force_n"]),
                        "place": at_rate(ts, r["pad_mm"])}  # fmt: skip
        out["resp"] = {"c": at_rate(tr["t"], tr["cents"]), "db": at_rate(tr["t"], tr["level_db"]),
                       "up": at_rate(tr["t"], tr["up_db"])}  # fmt: skip
    return out


def run(jobs_: list[dict], jobs: int, out: str, show=None) -> list[dict]:
    """Takes in a pool, their rows merged into player/<out>.json by name."""
    path = OUT / f"{out}.json"
    rows = {r["name"]: r for r in (json.loads(path.read_text(encoding="utf-8"))
                                   if path.exists() else [])}  # fmt: skip
    ll.press_table()
    t0 = time.perf_counter()
    new = []
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for r in ex.map(_take, jobs_):
            rows[r["name"]] = r
            new.append(r)
            print(f"[{time.perf_counter() - t0:5.0f} s] {r['name']}: "
                  + (show(r) if show else brief(r)), flush=True)  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(list(rows.values()), indent=1, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    return new


def _c(v) -> str:
    return " --" if v is None else f"{v:+4.0f}"


def brief(r: dict) -> str:
    if "profile" in r:
        p = r["profile"]
        lv = [x for row in p for x in (row[2], row[4]) if x is not None]
        return (f"range {max(lv) - min(lv):4.1f} dB; cents by dynamic (up/down): "
                + " ".join(f"{_c(row[1])}/{_c(row[3])}" for row in p)
                + f"; off {max(row[5] for row in p):.2f}")  # fmt: skip
    return "; ".join(f"{n['note']} {_c(n['cents_median'])} ({_c(n['cents_lo'])}.."
                     f"{_c(n['cents_hi'])}) in {n['in_tune_share']:.2f} off {n['off_share']:.2f}"
                     for n in r["notes"])  # fmt: skip


# ---- plans --------------------------------------------------------------------------------------


def _start_tongue(t0: float) -> list[tuple[float, float]]:
    """The tongue on the reed until a note's start, off TONGUE_DELAY_S after it."""
    from tutti.woodwind import double_reed as dr

    return [(t0 + dr.TONGUE_DELAY_S, 1.0), (t0 + dr.TONGUE_DELAY_S + dr.TONGUE_MOVE_S, 0.0)]


def swell_plan(note: str, knots: list[dict], trim: list | None = None, name: str | None = None,
               draw: int = 0, hold_s: float = ll.HOLD_S, move_s: float = ll.MOVE_S,
               d_lo: float = 0.0, d_hi: float = 1.0) -> dict:  # fmt: skip
    """A swell along a path: tongued at d_lo, held, to d_hi, held, back, held (B-223's times).
    ``trim``: [(d, breath's correction Pa, place's correction mm)], linear in d."""
    import bassoon_b3 as b3

    times = np.cumsum([0.0, hold_s, move_s, hold_s, move_s, hold_s])
    ts = np.arange(0.0, times[-1] + 1e-9, 0.01)
    d = np.interp(ts, times, [d_lo, d_lo, d_hi, d_hi, d_lo, d_lo])
    lip, pm, mm = on_path(knots, d)
    if trim:
        tr = np.asarray(trim, float)
        pm = pm + np.interp(d, tr[:, 0], tr[:, 1])
        mm = mm + np.interp(d, tr[:, 0], tr[:, 2])
    mm = np.clip(mm, *PLACE_LIM_MM)
    dur = float(times[-1])
    return {
        "name": name or f"swell_{note}" + (f"_d{draw}" if draw else ""), "tube": TUBE,
        "dur_s": dur, "fingers": [(note, 0.0)], "notes": [(note, 0.0, dur)], "draw": draw,
        "breath": [(0.0, 0.0), (b3.RISE_S, float(pm[0]))] + [
            (float(a), float(b)) for a, b in zip(ts, pm, strict=True) if a > b3.RISE_S],
        "lip": list(zip(ts.tolist(), lip.tolist(), strict=True)),
        "place": list(zip(ts.tolist(), mm.tolist(), strict=True)),
        "tongue": [(0.0, 1.0)] + _start_tongue(0.0),
        "dyn": list(zip(ts.tolist(), d.tolist(), strict=True)),
        "spans": [{"note": note, "t0": float(a), "t1": float(b), "share0": float(x),
                   "share1": float(y), "cont": k > 0}
                  for k, (a, b, x, y) in enumerate(zip(
                      times[:-1], times[1:], [d_lo, d_lo, d_hi, d_hi, d_lo],
                      [d_lo, d_hi, d_hi, d_lo, d_lo], strict=True))],
    }  # fmt: skip


def hold_plan(
    note: str,
    pl,
    share: float,
    dur_s: float,
    name: str,
    draw: int = 0,
    release: bool = False,
    attack: tuple[float, float] | None = None,
) -> dict:
    """One tongued note held at its own dynamic ``share`` on the practised path, placed
    (``Player.placed``; ``attack`` (0, 0): tongued there directly)."""
    import bassoon_b3 as b3

    ts = np.append(np.arange(0.0, min(0.8, dur_s) - 1e-9, 0.01), dur_s)
    f, pm, mm = pl.at(note, pl.placed(note, np.full(ts.size, float(share)), ts, attack, dur_s))
    end = [(dur_s - RELEASE_S, float(pm[-1])), (dur_s, 0.0)] if release else []
    return {
        "name": name, "tube": TUBE, "dur_s": dur_s + (0.15 if release else 0.0),
        "fingers": [(note, 0.0)], "notes": [(note, 0.0, dur_s)], "draw": draw,
        "breath": [(0.0, 0.0), (b3.RISE_S, float(np.interp(b3.RISE_S, ts, pm)))] + [
            (float(a), float(b)) for a, b in zip(ts, pm, strict=True)
            if b3.RISE_S < a < dur_s - (RELEASE_S if release else -1.0)] + end,
        "lip": list(zip(ts.tolist(), f.tolist(), strict=True)),
        "place": list(zip(ts.tolist(), mm.tolist(), strict=True)),
        "tongue": [(0.0, 1.0)] + _start_tongue(0.0),
        "spans": [{"note": note, "t0": 0.0, "t1": dur_s, "share0": share, "share1": share,
                   "cont": False}],
    }  # fmt: skip


def slide_plan(note: str, knots: list[dict], d0: float, name: str) -> dict:
    """The corner's test: tongued at d0, held 0.5 s, slid to the path's top over 1.5 s, held
    0.8 s."""
    import bassoon_b3 as b3

    times = [0.0, 0.5, 2.0, 2.8]
    ts = np.arange(0.0, times[-1] + 1e-9, 0.01)
    d = np.interp(ts, times, [d0, d0, 1.0, 1.0])
    lip, pm, mm = on_path(knots, d)
    return {
        "name": name, "tube": TUBE, "dur_s": times[-1], "fingers": [(note, 0.0)],
        "notes": [(note, 2.0, 2.8)],
        "breath": [(0.0, 0.0), (b3.RISE_S, float(pm[0]))] + [
            (float(a), float(b)) for a, b in zip(ts, pm, strict=True) if a > b3.RISE_S],
        "lip": list(zip(ts.tolist(), lip.tolist(), strict=True)),
        "place": list(zip(ts.tolist(), mm.tolist(), strict=True)),
        "tongue": [(0.0, 1.0)] + _start_tongue(0.0),
    }  # fmt: skip


# ---- step 0.3: the loud end's corner ----------------------------------------------------------


def corner(notes: list[str], draws: int, jobs: int) -> None:
    """G3, G#3, F#3 (B-223): the loud end reached by sliding, straight (B-223's dial) against the
    chain through the middle places' in-tune points, and tongued there; the held top against
    the map's tongued point."""
    jobs_ = []
    want = {}
    for n in notes:
        for kind, knots in (("straight", straight(n)), ("chain", chain(n))):
            lv = [k["level_db"] for k in knots]
            std = max(i for i, k in enumerate(knots) if abs(k["place_mm"] - PAD0_MM) < 1e-9)
            d0 = (lv[std] - lv[0]) / (lv[-1] - lv[0])
            want[(n, kind)] = knots[-1]
            for k in range(draws):
                job = slide_plan(n, knots, d0, f"corner_{n}_{kind}_d{k}")
                job["draw"] = k
                jobs_.append(job)
            if kind == "chain":
                for k in range(draws):
                    job = slide_plan(n, knots, 1.0, f"corner_{n}_tongued_d{k}")
                    job["draw"] = k
                    jobs_.append(job)
    print(f"{len(jobs_)} takes", flush=True)
    rows = run(jobs_, jobs, "corner")
    print(
        "\nnote, way | the map's top: place mm, lip N, kPa, dB, cents | each draw's held top: "
        "cents, dB (off share)"
    )
    for n in notes:
        for kind in ("straight", "chain", "tongued"):
            k = want[(n, "straight" if kind == "straight" else "chain")]
            got = [r for r in rows if r["name"].startswith(f"corner_{n}_{kind}_d")]
            cells = "  ".join(f"{_c(r['notes'][0]['cents_median'])} "
                              f"{(r['notes'][0]['level_db'] or float('nan')):+6.1f} "
                              f"({r['notes'][0]['off_share']:.2f})" for r in got)  # fmt: skip
            print(
                f"{n:4} {kind:8} | {k['place_mm']:.2f} {k['lip_n']:.2f} "
                f"{k['breath_pa'] / 1e3:.2f} {k['level_db']:+6.1f} {_c(k['cents'])} | {cells}"
            )


# ---- step 1.1: the practised path ---------------------------------------------------------------


def paths_file() -> Path:
    return OUT / f"paths_{TUBE}.json"


def load_paths() -> dict:
    p = paths_file()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"notes": {}}


def save_paths(doc: dict) -> None:
    doc["provenance"] = (
        "design: optimized (bassoon_lip_player.py practise: each note's path through the map's "
        f"in-tune points on {TUBE}, map/{ll.LINES} and map/{ll.PLACES}, played as a swell on the "
        "live reed; a top that landed in another state dropped; the pitch corrected by ear over "
        "the dynamic, the breath where it moves the pitch 30 c/kPa or more, else the pad's "
        "place; the table is the practised take's own level and pitch). Not a measurement of a "
        "player."
    )
    OUT.mkdir(parents=True, exist_ok=True)
    paths_file().write_text(json.dumps(doc, indent=1, default=float), encoding="utf-8",
                            newline="\n")  # fmt: skip


def place_slope(note: str, knots: list[dict]) -> float:
    """The pitch against the pad's place on a note (cents per mm): the median over its path's
    knots of the map's pairs, PLACE_SLOPE_C_MM where it has none."""
    v = [local(note, k["lip_n"], k["breath_pa"], k["place_mm"]).get("c_per_mm") for k in knots]
    v = [x for x in v if x is not None and x > 2.0]
    return float(np.median(v)) if v else PLACE_SLOPE_C_MM


def _prof_mean(rows: list[dict], way: str = "up") -> np.ndarray:
    """Takes' profiles as one: per bin (d, cents, level dB, off share), the medians over the
    draws on the way up (a tongued or slurred note arrives at its dynamic from below; "down":
    the way back; "both"); a bin with nothing that way takes the other."""
    cols = {"up": ((1, 2),), "down": ((3, 4),), "both": ((1, 2), (3, 4))}[way]
    out = []
    for i in range(N_BINS):
        c = [r["profile"][i][k] for r in rows for k, _ in cols if r["profile"][i][k] is not None]
        lv = [r["profile"][i][k] for r in rows for _, k in cols if r["profile"][i][k] is not None]
        if not c:
            c = [x for r in rows for x in (r["profile"][i][1], r["profile"][i][3])
                 if x is not None]  # fmt: skip
            lv = [x for r in rows for x in (r["profile"][i][2], r["profile"][i][4])
                  if x is not None]  # fmt: skip
        off = max(r["profile"][i][5] for r in rows)
        out.append([rows[0]["profile"][i][0], np.median(c) if c else np.nan,
                    np.median(lv) if lv else np.nan, off])  # fmt: skip
    return np.array(out, float)


def practise(notes: list[str], rounds: int, draws: int, jobs: int, fresh: bool,
             keep_top: bool = False) -> None:  # fmt: skip
    """The practised paths (the module's doc), per note: (1) the chain played as a swell; while
    its top bins are off the note or more than OTHER_STATE_C out, the last knot is dropped and
    the swell played again; (2) ``rounds`` passes of the ear; (3) ``draws`` draws of the result,
    whose medians are the stored table. A trim that loses the note in a bin (more than 5 % of
    its frames off where there were none) is taken back there and on its neighbours, and those
    bins are left alone afterwards."""
    doc = load_paths()
    if fresh:
        doc["notes"] = {n: v for n, v in doc["notes"].items() if n not in notes}
    g = gathered()
    state = {}
    for n in notes:
        knots = chain(n)
        state[n] = {"knots": knots, "trim": [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0)], "dropped": 0,
                    "frozen": set(),
                    "breath_slope": ll.breath_slope(g, n),
                    "place_slope": place_slope(n, knots)}  # fmt: skip
    todo = [n for n in notes if n not in doc["notes"]]

    def play(ns: list[str], tag: str, ds: range = range(1)) -> dict[str, list[dict]]:
        jobs_ = [swell_plan(n, state[n]["knots"], state[n]["trim"], f"prac_{n}_{tag}_d{k}", k)
                 for n in ns for k in ds]  # fmt: skip
        rows = []
        path = OUT / "practice.json"
        if tag.startswith("top") and (keep_top or not fresh) and path.exists():
            # the untrimmed chain's swell is the same take every time: an earlier run's is kept
            old = {r["name"]: r for r in json.loads(path.read_text(encoding="utf-8"))}
            rows = [old[j["name"]] for j in jobs_ if j["name"] in old]
            jobs_ = [j for j in jobs_ if j["name"] not in old]
        if jobs_:
            rows += run(jobs_, jobs, "practice")
        return {n: [r for r in rows if r["name"].startswith(f"prac_{n}_{tag}_d")] for n in ns}

    # (1) the top
    pending, k = list(todo), 0
    last: dict[str, list[dict]] = {}
    while pending:
        got = play(pending, f"top{k}")
        again = []
        for n in pending:
            last[n] = got[n]
            p = _prof_mean(got[n])
            top = p[-2:]  # the loudest two bins
            bad = (top[:, 3] > 0.2).any() or not np.isfinite(top[:, 1]).all() or (
                np.abs(top[:, 1]) > OTHER_STATE_C).any()  # fmt: skip
            if bad and len(state[n]["knots"]) > 2:
                gone = state[n]["knots"].pop()
                state[n]["dropped"] += 1
                print(f"  {n}: the top is another state (cents {top[:, 1].round(0)}, off "
                      f"{top[:, 3].round(2)}): the knot at {gone['place_mm']} mm, "
                      f"{gone['lip_n']} N dropped", flush=True)  # fmt: skip
                again.append(n)
        pending, k = again, k + 1
        if k > 6:
            break
    # (2) the ear
    for rd in range(rounds):
        before = {}
        for n in todo:
            st = state[n]
            p = _prof_mean(last[n])
            old = np.asarray(st["trim"], float)
            before[n] = (old, p[:, 3].copy())
            new = []
            for i, (d, c, _lv, _off) in enumerate(p):
                was_b = float(np.interp(d, old[:, 0], old[:, 1]))
                was_p = float(np.interp(d, old[:, 0], old[:, 2]))
                if not np.isfinite(c) or i in st["frozen"]:
                    new.append((float(d), was_b, was_p))
                elif st["breath_slope"] >= TRIM_MIN_SLOPE:
                    b = was_b - 1e3 * c / st["breath_slope"]
                    new.append((float(d), float(np.clip(b, -1e3 * TRIM_MAX_KPA,
                                                        1e3 * TRIM_MAX_KPA)), was_p))  # fmt: skip
                else:
                    q = was_p - c / st["place_slope"]
                    new.append((float(d), was_b, float(np.clip(q, -TRIM_MAX_MM, TRIM_MAX_MM))))
            st["trim"] = [(0.0, *new[0][1:])] + new + [(1.0, *new[-1][1:])]
        last = play(todo, f"ear{rd + 1}")
        back = []
        for n in todo:
            st = state[n]
            off = _prof_mean(last[n])[:, 3]
            old, off_was = before[n]
            lost = [i for i in range(N_BINS) if off[i] > 0.05 and off_was[i] <= 0.05]
            if not lost:
                continue
            cur = [list(x) for x in st["trim"]]  # the edge at 0, the bins, the edge at 1
            for i in lost:
                for j in (i - 1, i, i + 1):
                    if 0 <= j < N_BINS:
                        d = cur[j + 1][0]
                        cur[j + 1][1] = float(np.interp(d, old[:, 0], old[:, 1]))
                        cur[j + 1][2] = float(np.interp(d, old[:, 0], old[:, 2]))
                        st["frozen"].add(j)
            cur[0][1:], cur[-1][1:] = cur[1][1:], cur[-2][1:]
            st["trim"] = [tuple(x) for x in cur]
            back.append(n)
            print(f"  {n}: the trim lost the note at bins {lost}: taken back there", flush=True)
        if back:
            last.update(play(back, f"ear{rd + 1}b"))
    # (3) the draws, and the table
    if todo:
        more = play(todo, "final", range(1, draws)) if draws > 1 else {n: [] for n in todo}
    for n in todo:
        st = state[n]
        rows = last[n] + more[n]
        p = _prof_mean(rows)
        down = _prof_mean(rows, "down")
        each = [_prof_mean([r]) for r in rows]
        lip, pm, mm = on_path(st["knots"], p[:, 0])
        tr = np.asarray(st["trim"], float)
        table = [{"d": float(d), "level_db": float(lv), "cents": float(c), "off": float(off),
                  "lip_n": float(a), "breath_pa": float(b + np.interp(d, tr[:, 0], tr[:, 1])),
                  "place_mm": float(np.clip(m_ + np.interp(d, tr[:, 0], tr[:, 2]),
                                            *PLACE_LIM_MM)),
                  "cents_down": float(down[i, 1]),
                  "cents_draws": [float(e[i, 1]) for e in each]}
                 for i, ((d, c, lv, off), a, b, m_)
                 in enumerate(zip(p, lip, pm, mm, strict=True))]  # fmt: skip
        doc["notes"][n] = {"knots": st["knots"], "trim": st["trim"], "dropped": st["dropped"],
                           "frozen": sorted(st["frozen"]),
                           "breath_slope_c_kpa": st["breath_slope"],
                           "place_slope_c_mm": st["place_slope"],
                           "trim_dial": "breath" if st["breath_slope"] >= TRIM_MIN_SLOPE
                           else "place", "draws": len(rows), "table": table}  # fmt: skip
        save_paths(doc)
    show_paths(notes)


def show_paths(notes: list[str]) -> None:
    doc = load_paths()
    print(
        "\nnote | knots, top place mm, dropped | trim dial | range dB | worst bin c (median of "
        "draws) | worst bin in any draw | bins off the note | soft dB, loud dB | the way down "
        "against the way up, the largest c"
    )
    rng_, worst = [], []
    for n in notes:
        v = doc["notes"].get(n)
        if not v:
            continue
        tb = v["table"]
        lv = [r["level_db"] for r in tb]
        c = [r["cents"] for r in tb if math.isfinite(r["cents"])]
        cd = [x for r in tb for x in r["cents_draws"] if math.isfinite(x)]
        w = max(c, key=abs) if c else float("nan")
        wd = max(cd, key=abs) if cd else float("nan")
        rng_.append(max(lv) - min(lv))
        worst.append(abs(wd))
        hy = [r.get("cents_down", math.nan) - r["cents"] for r in tb]
        hy = [x for x in hy if math.isfinite(x)]
        print(
            f"{n:4} | {len(v['knots'])} {v['knots'][-1]['place_mm']:.2f} {v['dropped']} | "
            f"{v['trim_dial']:6} | {max(lv) - min(lv):5.1f} | {w:+5.0f} | {wd:+5.0f} | "
            f"{sum(r['off'] > 0.05 for r in tb)} | {lv[0]:+6.1f} {max(lv):+6.1f} | "
            f"{max(hy, key=abs, default=float('nan')):+5.0f}"
        )
    if rng_:
        print(
            f"{len(rng_)} notes: the range a median {np.median(rng_):.1f} dB "
            f"({min(rng_):.1f}-{max(rng_):.1f}); every bin of every draw within 15 c on "
            f"{sum(w <= 15 for w in worst)}, within 10 c on {sum(w <= 10 for w in worst)}"
        )


# ---- where a note can be started --------------------------------------------------------------

START_SHARES = (0.05, 0.25, 0.45, 0.65, 0.85, 0.95)
START_S = 0.8
SPEAK_S = 0.15  # a start is in time when the note is there this soon (design)


def good_start(r: dict, slow: bool = False) -> bool:
    """A clean start: the note within 20 c, speaking within SPEAK_S, 10 % of the frames after
    0.12 s off at most. ``slow``: the right note, slowly (30 % off at most: it speaks within
    about 0.3 s)."""
    q = r["notes"][0]
    if q["cents_median"] is None or abs(q["cents_median"]) > 20.0 or q["speak_s"] is None:
        return False
    if slow:
        return bool(q["off_share"] <= 0.3)
    return bool(q["off_share"] <= 0.1 and q["speak_s"] <= SPEAK_S)


def _runs_of(ok: list[bool]) -> list[tuple[int, int]]:
    """Every run of True as (first, one past the last)."""
    out, i = [], 0
    while i < len(ok):
        j = i
        while j < len(ok) and ok[j]:
            j += 1
        if j > i:
            out.append((i, j))
        i = max(j, i + 1)
    return out


def _spans(ok: list[bool]) -> list[list[float]]:
    """Runs of the tested dynamics as ranges of the own dynamic (a run at an end reaches it)."""
    return [[0.0 if a == 0 else START_SHARES[a], 1.0 if b == len(ok) else START_SHARES[b - 1]]
            for a, b in _runs_of(ok)]  # fmt: skip


def _run_of(ok: list[bool]) -> tuple[int, int]:
    return max(_runs_of(ok), key=lambda r: r[1] - r[0], default=(0, 0))


def starts(notes: list[str], draws: int, jobs: int) -> None:
    """Each note tongued directly (not placed) at six own dynamics on its practised path,
    ``draws`` draws of START_S: a start is good when the take is the note (10 % of its frames
    after 0.12 s off at most, the median within 20 c) and speaks within SPEAK_S. The note's
    start ranges are the runs of dynamics good in every draw (a note with none: the runs that
    are the right note in every draw, slowly); kept in the paths file."""
    doc = load_paths()
    pl = Player(doc)
    jobs_ = [
        hold_plan(n, pl, sh, START_S, f"start_{n}_{round(100 * sh):02d}_d{k}", k, False, (0.0, 0.0))
        for n in notes
        if n in pl.notes
        for sh in START_SHARES
        for k in range(draws)
    ]
    path = OUT / "starts.json"
    rows = ({r["name"]: r for r in json.loads(path.read_text(encoding="utf-8"))}
            if path.exists() else {})  # fmt: skip
    jobs_ = [j for j in jobs_ if j["name"] not in rows]
    print(f"{len(jobs_)} takes to play", flush=True)
    if jobs_:
        rows.update({r["name"]: r for r in run(jobs_, jobs, "starts")})
    print("\nnote | per dynamic " + " ".join(f"{sh:.2f}" for sh in START_SHARES)
          + ": clean / right-note starts of the draws | the start range (its tier) | the "
          "usable range")  # fmt: skip
    whole = 0
    for n in notes:
        if n not in pl.notes:
            continue
        takes = [[rows[f"start_{n}_{round(100 * sh):02d}_d{k}"] for k in range(draws)]
                 for sh in START_SHARES]  # fmt: skip
        good = [sum(good_start(r) for r in rs) for rs in takes]
        slow = [sum(good_start(r, slow=True) for r in rs) for rs in takes]
        # the range: where every draw starts clean; a note with no such dynamic: where every
        # draw is the right note, slowly
        flags, tier = [g == draws for g in good], "clean"
        if not any(flags):
            flags, tier = [g == draws for g in slow], "slow"
        runs = _spans(flags)
        if not runs:  # no dynamic right in every draw: the one right in the most
            tier = "none"
            runs = [[START_SHARES[int(np.argmax(np.array(slow) + 0.1 * np.array(good)))]] * 2]
        lo, hi = max(runs, key=lambda r: r[1] - r[0])
        whole += lo == 0.0 and hi == 1.0
        doc["notes"][n]["start"] = {"lo": lo, "hi": hi, "runs": runs, "good": good, "slow": slow,
                                    "slow_runs": _spans([g == draws for g in slow]),
                                    "tier": tier, "draws": draws,
                                    "shares": list(START_SHARES)}  # fmt: skip
        u = pl.usable(n)
        print(f"{n:4} | " + "  ".join(f"{g}/{w}" for g, w in zip(good, slow, strict=True))
              + " | " + ", ".join(f"{a:.2f}-{b:.2f}" for a, b in runs)
              + f" ({tier}) | {u[0]:.2f}-{u[1]:.2f}")  # fmt: skip
    save_paths(doc)
    print(f"{whole} notes can be started anywhere on their path")


# ---- the player -------------------------------------------------------------------------------


# A phrase's dynamic on a note: 0 = that share of the note's own range (even effort, the notes'
# levels as uneven as their ranges: their soft ends span 16 dB at one listener), 1 = the level
# common to all notes (even level, some notes at the end of their range). Design: half way,
# until the ear says (the listening set has a scale at 0, 0.5 and 1).
BALANCE = 0.5
# a placed attack (Player.placed): design, the slowest of three tried on the loud scale (hold /
# move 0.03 / 0.06 and 0.06 / 0.15 s leave a slurred G3 33 c and 27 c sharp, on its other
# branch; 0.10 / 0.25 s lands every slurred note, B-230). Under C3 the times grow with the
# note's period (13 and 33 periods): at 0.10 / 0.25 s F2's loud note is off in 3 of 3 draws and
# E2's in 1 of 3, at 0.16 / 0.40 s and slower all seven low notes tried land in 3 of 3.
ATTACK_HOLD_S, ATTACK_MOVE_S = 0.10, 0.25
ATTACK_REF = "C3"
# a note starts at the nearest dynamic where every draw starts clean, unless one where every
# draw is the right note, slowly, is this much nearer in the note's own dynamic (design: with
# clean starts only, short low notes spend their length coming up from the soft end: C2 16 c
# flat and 20 dB down in slurred fifths; with slow ones allowed everywhere, a loud tongued C3
# does not speak in 3 of 3 draws: B-230)
START_SLOW_COST = 0.2
# a slow start is a short note's: a note that lasts this many attacks (hold + move) or more
# takes the clean start and travels (design: held low notes started slowly were the octave or
# off the note for a second in 7 of 18 takes of three cells, B-235)
START_LONG = 2.0


class Player:
    """The practised paths as a player: a note's embouchure at a level."""

    def __init__(self, doc: dict | None = None, balance: float = BALANCE):
        self.doc = doc or load_paths()
        self.balance = balance
        self.notes = self.doc["notes"]
        soft = [self.level(n, self.usable(n)[0]) for n in self.notes]
        loud = [self.level(n, self.usable(n)[1]) for n in self.notes]
        # a dynamic 0..1 is a level common to all notes: from the median of the notes' soft ends
        # to the median of their loud ends (design: the scale most notes can play end to end)
        self.levels = (float(np.median(soft)), float(np.median(loud)))

    def table(self, note: str) -> np.ndarray:
        """(d, level dB made monotone, lip N, breath Pa, place mm) per bin."""
        tb = self.notes[note]["table"]
        lv = np.array([r["level_db"] for r in tb], float)
        ok = np.isfinite(lv)  # a bin with no frame on the note takes its neighbours' level
        lv = np.interp(np.arange(lv.size), np.flatnonzero(ok), lv[ok])
        lv = np.maximum.accumulate(lv)
        lv = lv + 1e-6 * np.arange(lv.size)
        return np.column_stack([[r["d"] for r in tb], lv, [r["lip_n"] for r in tb],
                                [r["breath_pa"] for r in tb],
                                [r["place_mm"] for r in tb]])  # fmt: skip

    def share(self, note: str, dyn) -> np.ndarray:
        """The note's own dynamic (the share of its path) for a phrase's dynamic 0..1:
        ``balance`` of the way from that share of the note's own range to the share that gives
        the common level."""
        tb = self.table(note)
        d = np.clip(np.asarray(dyn, float), 0, 1)
        level = self.levels[0] + d * (self.levels[1] - self.levels[0])
        return (1 - self.balance) * d + self.balance * np.interp(level, tb[:, 1], tb[:, 0])

    def at(self, note: str, share) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(lip N, breath Pa, place mm) at the note's own dynamic, kept inside the stretch the
        practice left in tune (``usable``)."""
        tb = self.table(note)
        s = np.clip(np.asarray(share, float), *self.usable(note))
        return (np.interp(s, tb[:, 0], tb[:, 2]), np.interp(s, tb[:, 0], tb[:, 3]),
                np.interp(s, tb[:, 0], tb[:, 4]))  # fmt: skip

    def start_range(self, note: str) -> tuple[float, float]:
        """The own dynamics a note can be started at (``starts``: tongued there directly it is
        the note, in tune and speaking in time, in every draw); before that test, up to where
        the path leaves the standard pad."""
        v = self.notes[note]
        if "start" in v:
            return float(v["start"]["lo"]), float(v["start"]["hi"])
        ks = v["knots"]
        lv = [k["level_db"] for k in ks]
        std = max(i for i, k in enumerate(ks) if abs(k["place_mm"] - PAD0_MM) < 1e-9)
        return 0.0, float((lv[std] - lv[0]) / max(lv[-1] - lv[0], 1e-9))

    def attack_of(self, note: str) -> tuple[float, float]:
        """A placed attack's hold and move (s): ATTACK_*_S, longer in step with the period
        under ATTACK_REF."""
        k = max(1.0, ll._hz(ATTACK_REF) / ll._hz(note))
        return ATTACK_HOLD_S * k, ATTACK_MOVE_S * k

    def start_runs(self, note: str) -> list[tuple[float, float]]:
        """Every range of own dynamics the note starts in (``starts``)."""
        runs = self.notes[note].get("start", {}).get("runs")
        return [tuple(r) for r in runs] if runs else [self.start_range(note)]

    def placed(self, note: str, share, t_in, attack: tuple[float, float] | None = None,
               dur_s: float | None = None):  # fmt: skip
        """A note's own dynamic over the time since its start, as a player places it: a note
        wanted outside its start ranges starts at their nearest end, holds it ATTACK_HOLD_S
        and moves along the practised path over ATTACK_MOVE_S (a loud note opens up, a soft one
        comes down). ``attack``: (hold, move) in s; (0, 0): not placed. ``dur_s``: the note's
        length; a note of START_LONG attacks or more starts clean only."""
        hold, move = attack or self.attack_of(note)
        s = np.asarray(share, float)
        if move <= 0:
            return s
        ramp = np.clip((np.asarray(t_in, float) - hold) / move, 0.0, 1.0)
        slow = self.notes[note].get("start", {}).get("slow_runs") or []
        if dur_s is not None and dur_s >= START_LONG * (hold + move):
            slow = []
        runs = [(lo, hi, 0.0) for lo, hi in self.start_runs(note)]
        runs += [(lo, hi, START_SLOW_COST) for lo, hi in slow]
        near = np.stack([np.clip(s, lo, hi) for lo, hi, _ in runs])
        cost = np.abs(near - s) + np.array([c for *_, c in runs])[:, None]
        s0 = np.take_along_axis(near, np.argmin(cost, axis=0)[None], axis=0)[0]
        return s0 + (s - s0) * ramp

    def usable(self, note: str) -> tuple[float, float]:
        """The note's own dynamics a player uses: the widest run of the table's bins whose
        practised pitch is within IN_TUNE_C and that sound (a soft end the ear could not bring
        in tune without losing the note is given up: C#4's softest tenth)."""
        tb = self.notes[note]["table"]
        ok = [math.isfinite(r["cents"]) and abs(r["cents"]) <= IN_TUNE_C
              and math.isfinite(r["level_db"]) and r["level_db"] > -60.0 for r in tb]  # fmt: skip
        best, i = (0, 0), 0
        while i < len(ok):
            j = i
            while j < len(ok) and ok[j]:
                j += 1
            if j - i > best[1] - best[0]:
                best = (i, j)
            i = max(j, i + 1)
        if best[1] <= best[0]:
            return 0.0, 1.0
        lo = 0.0 if best[0] == 0 else tb[best[0]]["d"]
        hi = 1.0 if best[1] == len(tb) else tb[best[1] - 1]["d"]
        return float(lo), float(hi)

    def level(self, note: str, share: float) -> float:
        tb = self.table(note)
        return float(np.interp(share, tb[:, 0], tb[:, 1]))


@dataclasses.dataclass
class Tone:
    """A note of a phrase: its name, start and end (s), the dynamic at its start and end
    (0..1, common to all notes), and whether it is tongued (the first note and any note after
    a rest are)."""

    note: str
    t0: float
    t1: float
    d0: float = 0.5
    d1: float | None = None
    tongued: bool = False
    own: bool = False  # the dynamic is the note's own share of its path, not the common level


def phrase_plan(name: str, tones: list[Tone], pl: Player, draw: int = 0,
                attack: tuple[float, float] | None = None) -> dict:  # fmt: skip
    """A phrase on the practised paths. Slurred: the fingers start at the note, the embouchure
    moves over the legato's breath time. Tongued: the tongue is on the reed for TONGUE_GAP_S
    before the note, the fingers move in the gap's middle, the embouchure in the gap. After a
    rest (REST_MIN_S or more): the breath falls over RELEASE_S, the embouchure and the fingers
    move in the silence, the tongue lets go as the breath comes back (bassoon_b3's rise).
    Every note is placed (``Player.placed``; ``attack``: its hold and move, s)."""
    import bassoon_b3 as b3

    from tutti.woodwind import air
    from tutti.woodwind import double_reed as dr

    ramp = air.LEGATO_BREATH_S
    breath, lip, place, tongue, fingers, notes, spans = [], [], [], [(0.0, 1.0)], [], [], []
    mv = dr.TONGUE_MOVE_S
    for k, tn in enumerate(tones):
        d1 = tn.d0 if tn.d1 is None else tn.d1
        ts = np.arange(tn.t0, tn.t1 - 1e-9, 0.01)
        ts = np.append(ts, tn.t1)
        dd = np.interp(ts, [tn.t0, tn.t1], [tn.d0, d1])
        sh = np.clip(dd, 0, 1) if tn.own else pl.share(tn.note, dd)
        sh = pl.placed(tn.note, sh, ts - tn.t0, attack, tn.t1 - tn.t0)
        f, pm, mm = pl.at(tn.note, sh)
        prev = tones[k - 1] if k else None
        rest = prev is None or tn.t0 - prev.t1 >= REST_MIN_S
        if rest:
            t_emb = tn.t0 - 0.02 if prev is None else max(prev.t1 + 0.01, tn.t0 - 0.05)
            if prev is not None:
                t_rel = prev.t1 - RELEASE_S
                held = float(np.interp(t_rel, [p[0] for p in breath], [p[1] for p in breath]))
                breath = [p for p in breath if p[0] < t_rel] + [(t_rel, held), (prev.t1, 0.0)]
                tongue += [(prev.t1 + 0.005, 0.0), (prev.t1 + 0.005 + mv, 1.0)]
                fingers.append((tn.note, max(prev.t1 + 0.01, tn.t0 - 0.06)))
                lip.append((t_emb, float(f[0])))
                place.append((t_emb, float(mm[0])))
            else:
                fingers.append((tn.note, 0.0))
            breath += [(tn.t0, 0.0), (tn.t0 + b3.RISE_S, float(np.interp(tn.t0 + b3.RISE_S, ts,
                                                                          pm)))]  # fmt: skip
            tongue += _start_tongue(tn.t0)
            first = tn.t0 + b3.RISE_S
        elif tn.tongued:
            g0 = tn.t0 - TONGUE_GAP_S
            tongue += [(g0, 0.0), (g0 + mv, 1.0), (tn.t0, 1.0), (tn.t0 + mv, 0.0)]
            fingers.append((tn.note, tn.t0 - 0.5 * TONGUE_GAP_S))
            for trk, v in ((breath, pm), (lip, f), (place, mm)):
                trk[:] = [p for p in trk if p[0] <= g0]
                trk += [(g0, trk[-1][1]), (g0 + ramp, float(v[0]))]
            first = tn.t0
        else:
            fingers.append((tn.note, tn.t0))
            for trk, v in ((breath, pm), (lip, f), (place, mm)):
                trk += [(tn.t0, trk[-1][1]), (tn.t0 + ramp, float(np.interp(tn.t0 + ramp, ts, v)))]
            first = tn.t0 + ramp
        for a, vb, vl, vp in zip(ts, pm, f, mm, strict=True):
            if a > first + 1e-9:
                breath.append((float(a), float(vb)))
                lip.append((float(a), float(vl)))
                place.append((float(a), float(vp)))
            elif rest and a <= tn.t0 + 1e-9 and not lip:
                lip.append((float(a), float(vl)))
                place.append((float(a), float(vp)))
        nxt = tones[k + 1] if k + 1 < len(tones) else None
        stop = nxt is not None and nxt.tongued and nxt.t0 - tn.t1 < REST_MIN_S
        # judged while it sounds: to the tongue's stop before a tongued note
        notes.append((tn.note, tn.t0, tn.t1 - TONGUE_GAP_S if stop else tn.t1))
        spans.append({"note": tn.note, "t0": tn.t0, "t1": tn.t1,
                      "share0": float(sh[0]), "share1": float(sh[-1]), "cont": False,
                      "slurred_in": bool(not rest and not tn.tongued)})  # fmt: skip
    end = tones[-1].t1
    breath = [p for p in breath if p[0] <= end - RELEASE_S] + [
        (end - RELEASE_S, breath[-1][1]), (end, 0.0)]  # fmt: skip
    if not lip or lip[0][0] > 0:
        lip.insert(0, (0.0, lip[0][1]))
        place.insert(0, (0.0, place[0][1]))
    if breath[0][0] > 0:
        breath.insert(0, (0.0, 0.0))
    for trk in (breath, lip, place, tongue):
        trk.sort(key=lambda p: p[0])
    return {"name": name + (f"_d{draw}" if draw else ""), "tube": TUBE, "dur_s": end + 0.15,
            "fingers": fingers, "notes": notes, "spans": spans, "draw": draw,
            "breath": breath, "lip": lip, "place": place, "tongue": tongue}  # fmt: skip


def tones_of(seq: list, t0: float = 0.0) -> list[Tone]:
    """[(note or None for a rest, seconds, dynamic or (d0, d1), "t" tongued / "s" slurred)] as
    Tones laid end to end."""
    out, t = [], t0
    for item in seq:
        nm, dur, dyn, how = (*item, "s")[:4] if len(item) == 3 else item
        if nm is not None:
            d0, d1 = dyn if isinstance(dyn, (tuple, list)) else (dyn, None)
            out.append(Tone(nm, t, t + dur, d0, d1, how == "t"))
        t += dur
    return out


# invented phrases, each isolating one thing (handoff step 1.3)
def _scale(d: float, how: str) -> list:
    ns = ["C3", "D3", "E3", "F3", "G3", "A3", "G3", "F3", "E3", "D3", "C3"]
    return [(n, 0.4, d, how) for n in ns]


PHRASES: dict[str, list] = {
    "scale_tongued_soft": _scale(0.15, "t"),
    "scale_tongued_medium": _scale(0.5, "t"),
    "scale_tongued_loud": _scale(0.85, "t"),
    "scale_slurred_loud": _scale(0.85, "s"),
    "scale_low_tongued_medium": [
        (n, 0.45, 0.5, "t") for n in ["C2", "D2", "E2", "F2", "G2", "F2", "E2", "D2", "C2"]
    ],
    "fifths_slurred": [
        ("C2", 0.6, 0.5),
        ("G2", 0.6, 0.5),
        ("C2", 0.6, 0.5),
        ("G2", 0.6, 0.5),
        ("D3", 0.6, 0.5),
        ("G2", 0.6, 0.5),
        ("D3", 0.6, 0.5),
        ("A3", 0.6, 0.5),
        ("D3", 0.6, 0.5),
    ],
    "octaves_slurred": [
        ("C2", 0.7, 0.5),
        ("C3", 0.7, 0.5),
        ("C2", 0.7, 0.5),
        ("F2", 0.7, 0.5),
        ("F3", 0.7, 0.5),
        ("F2", 0.7, 0.5),
        ("A2", 0.7, 0.5),
        ("A3", 0.7, 0.5),
        ("A2", 0.7, 0.5),
    ],
    "repeated_tongued": [("G2", 0.3, 0.5, "t")] * 6 + [("D3", 0.3, 0.5, "t")] * 6,
    "swell_in_slur": [
        ("D3", 1.2, (0.15, 0.5)),
        ("E3", 1.2, (0.5, 0.85)),
        ("F3", 1.2, (0.85, 0.5)),
        ("E3", 1.2, (0.5, 0.2)),
        ("D3", 1.4, (0.2, 0.1)),
    ],
    "soft_entry_low": [
        ("C2", 1.6, 0.1, "t"),
        (None, 0.4, 0, "t"),
        ("A#1", 1.6, 0.1, "t"),
        (None, 0.4, 0, "t"),
        ("E2", 1.6, 0.1, "t"),
    ],
}


def run_phrases(names: list[str], draws: int, jobs: int, draw0: int = 0, out: str = "phrases",
                attack: tuple[float, float] | None = None, tag: str = "",
                balance: float | None = None) -> list[dict]:  # fmt: skip
    pl = Player() if balance is None else Player(balance=balance)
    jobs_ = [phrase_plan(f"phrase_{nm}{tag}", tones_of(PHRASES[nm], 0.05), pl, draw=k,
                         attack=attack)
             for nm in names for k in range(draw0, draw0 + draws)]  # fmt: skip
    print(f"{len(jobs_)} takes; the common dynamic: {pl.levels[0]:+.1f} dB (0) to "
          f"{pl.levels[1]:+.1f} dB (1)", flush=True)  # fmt: skip
    rows = run(jobs_, jobs, out)
    report(rows)
    return rows


def report(rows: list[dict]) -> None:
    """Per phrase over its draws: every note the note in every draw; the cents and starts."""
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r["name"].rsplit("_d", 1)[0] if "_d" in r["name"][-4:] else r["name"],
                      []).append(r)  # fmt: skip
    print(
        "\nphrase | draws | notes | notes off their pitch in any draw | median |cents| | worst "
        "note median c | notes whose median is past 15 c | slowest start s | level spread dB"
    )
    for nm, rs in by.items():
        k = len(rs[0]["notes"])
        off = sum(any(r["notes"][i]["off_share"] > 0.25 or r["notes"][i]["cents_median"] is None
                      for r in rs) for i in range(k))  # fmt: skip
        cs = [r["notes"][i]["cents_median"] for r in rs for i in range(k)
              if r["notes"][i]["cents_median"] is not None]  # fmt: skip
        sp = [r["notes"][i]["speak_s"] for r in rs for i in range(k)
              if r["notes"][i]["speak_s"] is not None]  # fmt: skip
        lv = [r["notes"][i]["level_db"] for r in rs for i in range(k)
              if r["notes"][i]["level_db"] is not None]  # fmt: skip
        out15 = sum(any(r["notes"][i]["cents_median"] is not None
                        and abs(r["notes"][i]["cents_median"]) > 15 for r in rs)
                    for i in range(k))  # fmt: skip
        print(
            f"{nm:34} | {len(rs)} | {k:2d} | {off:2d} | {np.median(np.abs(cs)):4.1f} | "
            f"{max(cs, key=abs):+5.0f} | {out15:2d} | {max(sp) if sp else float('nan'):.2f} | "
            f"{max(lv) - min(lv) if lv else float('nan'):4.1f}"
        )


# ---- the budget -------------------------------------------------------------------------------

SHARE = 1.0 / 3.0  # a fluctuation uses at most this share of the distance to a non-note (design)
DYNS = (("soft", 0.1), ("medium", 0.5), ("loud", 0.9))


UNIT = {"breath": "kpa", "lip": "n", "place": "mm"}
REACH_T = (1.0, 2.5)  # a ramp inside a held note: from, to (s)
# the ramp's end from the practised point: the breath's share, the lip N, the place mm (design:
# past the map's distances to a non-note)
REACH_SPAN = {"breath": 0.35, "lip": 1.0, "place": 1.5}
REACH_FIT = {"breath": 0.15, "lip": 0.25, "place": 0.4}  # the slope's window: kPa, N, mm (design)
REACH_LOST_S = 0.05  # the note is lost when it has not been the note for this long (design)
REACH_LOST_DB = 12.0  # not the note: this far under its level before the ramp (design)


def reach_plan(note: str, pl: Player, share: float, dial: str, sgn: float, name: str) -> dict:
    """A note held at its own dynamic, then one dial ramped away from the practised point over
    REACH_T (the breath by a share of itself, the lip in N, the place in mm; inside the builds'
    forces and the place's limits)."""
    dur = REACH_T[1] + 0.1
    job = hold_plan(note, pl, share, dur, name)
    ts = np.arange(0.0, dur + 1e-9, 0.01)
    ramp = sgn * np.clip((ts - REACH_T[0]) / (REACH_T[1] - REACH_T[0]), 0.0, 1.0)
    base = _interp(job[dial], ts)
    if dial == "breath":
        v = base * (1.0 + REACH_SPAN[dial] * ramp)
    elif dial == "lip":
        v = np.clip(base + REACH_SPAN[dial] * ramp, *_lip_lim())
    else:
        v = np.clip(base + REACH_SPAN[dial] * ramp, *PLACE_LIM_MM)
    job[dial] = list(zip(ts.tolist(), v.tolist(), strict=True))
    job["reach"] = {"dial": dial, "sgn": sgn, "share": share}
    return job


def reach_read(r: dict, job: dict) -> dict:
    """A ramp read: the note before the ramp (``cents0``, None: no note there), how far the
    dial had gone when the note was lost (``lost``; None: never; not the note: no pitch, past
    50 c of the note, OTHER_STATE_C from where it was, or REACH_LOST_DB under its level, for
    REACH_LOST_S), the furthest the note was seen (``edge``), and ``curve``: [the dial's offset,
    cents, level dB, 1-4 kHz dB], each from its value before the ramp, every 10 ms until the
    note is lost (bassoon_wobble's tracks of the radiated sound). Offsets in kPa, N, mm."""
    note, dial = job["notes"][0][0], job["reach"]["dial"]
    tr = ll.track(r, hop_s=0.01)
    t, lv = tr["t"], tr["level_db"]
    c = 1200 * np.log2(tr["f0"] / ll._hz(note))
    ts = np.arange(r["breath_pa"].size) / float(r["fs_trace"])
    xs = {"breath": r["breath_pa"] / 1e3, "lip": r["force_n"], "place": r["pad_mm"]}[dial]
    x = np.interp(t, ts, np.asarray(xs, float))
    ok = np.isfinite(c) & (np.abs(c) <= 50)
    pre = (t >= REACH_T[0] - 0.3) & (t < REACH_T[0])
    if (pre & ok).sum() < 0.8 * pre.sum():
        return {"cents0": None, "lost": None, "edge": 0.0, "curve": []}
    c0, l0, x0 = float(np.median(c[pre & ok])), float(np.median(lv[pre])), float(np.median(x[pre]))
    bad = ~ok | (np.abs(c - c0) > OTHER_STATE_C) | (lv < l0 - REACH_LOST_DB)
    need, run_, lost = int(round(REACH_LOST_S / 0.01)), 0, None
    idx = np.flatnonzero(t >= REACH_T[0])
    for i in idx:
        run_ = run_ + 1 if bad[i] else 0
        if run_ >= need:
            lost = int(i - need + 1)
            break
    last = lost - 1 if lost is not None else int(idx[-1])
    cause = None
    if lost is not None:  # how: silence, a drop in level, a jump (20 c inside 50 ms) or a drift
        back = c[max(lost - 5, 0)]
        if not np.isfinite(c[lost]):
            cause = "no pitch"
        elif lv[lost] < l0 - REACH_LOST_DB:
            cause = "level"
        else:
            cause = "jump" if abs(c[lost] - back) > 20.0 else "drift"
    out = {"cents0": c0, "level0": l0, "x0": x0, "edge": float(abs(x[last] - x0)),
           "lost": None if lost is None else float(abs(x[lost] - x0)), "cause": cause,
           "curve": []}  # fmt: skip
    w = wb.tracks(np.asarray(r["radiated"], float), float(r["fs_rad"]),
                  ll._hz(note) * 2 ** (c0 / 1200), refine=False)  # fmt: skip
    if w:
        m0 = (w["t"] >= REACH_T[0] - 0.3) & (w["t"] < REACH_T[0])
        m = (w["t"] >= REACH_T[0] - 0.3) & (w["t"] <= t[last])
        xo = np.interp(w["t"], ts, np.asarray(xs, float)) - x0
        cols = [w[k] - float(np.median(w[k][m0])) for k in ("cents", "level_db", "up_db")]
        out["curve"] = [[float(xo[i]), *(float(v[i]) for v in cols)]
                        for i in np.flatnonzero(m)[::2]]  # fmt: skip
    return out


def _reach_brief(r: dict) -> str:
    q = r.get("reach") or {}
    if q.get("cents0") is None:
        return "no note before the ramp"
    return (f"{q['cents0']:+4.0f} c | " + ("never lost" if q["lost"] is None
                                           else f"lost ({q['cause']}) at {q['lost']:.2f}")
            + f", the note seen to {q['edge']:.2f} {UNIT[q['dial']]}")  # fmt: skip


def reach(notes: list[str], jobs: int) -> None:
    """Step 2.2's measurement: every note at soft / medium / loud, each dial ramped down and
    up from the practised point (player/reach.json)."""
    pl = Player()
    lo_f, hi_f = _lip_lim()
    jobs_ = []
    for n in notes:
        if n not in pl.notes:
            continue
        for label, sh in DYNS:
            f, _, mm = (float(x) for x in pl.at(n, sh))
            for dial in UNIT:
                for side, sg in (("down", -1.0), ("up", 1.0)):
                    left = {"breath": 1.0, "lip": (f - lo_f) if sg < 0 else (hi_f - f),
                            "place": (mm - PLACE_LIM_MM[0]) if sg < 0
                            else (PLACE_LIM_MM[1] - mm)}[dial]  # fmt: skip
                    if left < (0.2 if dial == "place" else 0.1):
                        continue  # at the dial's end: no room that way
                    name = f"reach_{n}_{label}_{dial}_{side}"
                    jobs_.append(reach_plan(n, pl, sh, dial, sg, name))
    print(f"{len(jobs_)} takes of {REACH_T[1] + 0.1:.1f} s", flush=True)
    run(jobs_, jobs, "reach", show=_reach_brief)
    _REACH.clear()
    budget(notes)


_REACH: dict = {}


def reach_rows() -> dict:
    if not _REACH and (OUT / "reach.json").exists():
        for r in json.loads((OUT / "reach.json").read_text(encoding="utf-8")):
            if r.get("reach"):
                _REACH[r["name"]] = r["reach"]
    return _REACH


def measured(note: str, label: str) -> dict | None:
    """A cell's budget from its ramps: per dial the slopes of the pitch, the level and the
    1-4 kHz band (a line through both ramps' points within REACH_FIT of the practised point
    and 0.7 of the way to losing the note), where the note is lost each way (``down_*``,
    ``up_*``; None: never, ``edge_*`` the furthest seen) and ``room_*``: SHARE of the nearer
    of the two (0 where a dial is at its end or the cell has no note before the ramp)."""
    rows = reach_rows()
    if not any(k.startswith(f"reach_{note}_{label}_") for k in rows):
        return None
    out: dict = {}
    for dial, unit in UNIT.items():
        pts, far = [], []
        for side in ("down", "up"):
            q = rows.get(f"reach_{note}_{label}_{dial}_{side}")
            if q is None or q.get("cents0") is None:
                far.append(0.0)
                out[f"{side}_{unit}"], out[f"edge_{side}_{unit}"] = None, 0.0
                continue
            d = q["lost"] if q["lost"] is not None else q["edge"]
            far.append(d)
            out[f"{side}_{unit}"], out[f"edge_{side}_{unit}"] = q["lost"], q["edge"]
            lim = min(REACH_FIT[dial], 0.7 * d)
            pts += [p for p in q["curve"] if abs(p[0]) <= lim]
        out[f"room_{unit}"] = SHARE * min(far)
        a = np.array(pts, float)
        if len(pts) >= 6 and np.ptp(a[:, 0]) > 0.02 * REACH_FIT[dial]:
            for j, key in ((1, "c"), (2, "db"), (3, "up")):
                out[f"{key}_per_{unit}"] = float(np.polyfit(a[:, 0], a[:, j], 1)[0])
    return out


SLOPES = tuple(f"{k}_per_{u}" for u in UNIT.values() for k in ("c", "db", "up"))


def budget_at(pl: Player, note: str, share: float) -> dict:
    """The budget at a note's own dynamic: the practised embouchure there and, between the
    three measured dynamics (``measured``, linear in the note's own dynamic for the slopes, the
    smaller neighbour's for the rooms): the slopes per dial, ``room_*`` and ``per10c_*`` (the
    swing that moves the pitch 10 c). Without ramps: the map's (``budget_map_at``)."""
    ms = [measured(note, label) for label, _ in DYNS]
    if not all(ms):
        return budget_map_at(pl, note, share)
    f, pm, mm = (float(x) for x in pl.at(note, share))
    out = {"note": note, "share": share, "lip_n": f, "breath_pa": pm, "place_mm": mm,
           "source": "ramps"}  # fmt: skip
    xs = [sh for _, sh in DYNS]
    j = int(np.clip(np.searchsorted(xs, share) - 1, 0, len(xs) - 2))
    for key in SLOPES:
        v = [m.get(key) for m in ms]
        if share <= xs[0] or share >= xs[-1] or v[j] is None or v[j + 1] is None:
            k = int(np.argmin([abs(share - x) for x in xs]))
            out[key] = v[k]
        else:
            out[key] = float(np.interp(share, xs[j : j + 2], v[j : j + 2]))
    for unit in UNIT.values():
        k = int(np.argmin([abs(share - x) for x in xs]))
        if share <= xs[0] or share >= xs[-1] or abs(share - xs[k]) < 1e-6:
            out[f"room_{unit}"] = ms[k][f"room_{unit}"]
        else:
            out[f"room_{unit}"] = min(ms[j][f"room_{unit}"], ms[j + 1][f"room_{unit}"])
        s = out.get(f"c_per_{unit}")
        out[f"per10c_{unit}"] = 10.0 / abs(s) if s and abs(s) > 0.5 else None
    return out


def budget_map_at(pl: Player, note: str, share: float) -> dict:
    """The budget from the map alone: the practised embouchure, the map's slopes and distances
    (``local``), and from them per dial: ``room_*`` (SHARE of the nearer distance to a non-note;
    where the map has no non-note that way, SHARE of the furthest note seen) and ``per10c_*``.
    The map is too sparse around most practised points (B-232): the ramps replace it."""
    f, pm, mm = (float(x) for x in pl.at(note, share))
    lo = local(note, f, pm, mm)
    out = {"note": note, "share": share, "lip_n": f, "breath_pa": pm, "place_mm": mm, **lo}

    def room(unit: str) -> float | None:
        v = []
        for side in ("down", "up"):
            d = lo.get(f"{side}_{unit}")
            v.append(d if d is not None else lo.get(f"edge_{side}_{unit}"))
        v = [x for x in v if x is not None]
        return SHARE * min(v) if v else None

    out["room_kpa"], out["room_n"] = room("kpa"), room("n")
    for unit in ("kpa", "n", "mm"):
        s = lo.get(f"c_per_{unit}")
        out[f"per10c_{unit}"] = 10.0 / abs(s) if s and abs(s) > 0.5 else None
    return out


def budget(notes: list[str], save: bool = True) -> dict:
    """The budget's table per note at soft / medium / loud (player/budget.json), and the map's
    slopes against the ramps' where the map has them."""
    pl = Player()
    doc = {}
    print(
        "note dyn | lip N, kPa, mm | cents per kPa, N, mm | dB per kPa, N, mm | 1-4 kHz dB per "
        "kPa, N, mm | the note lost at: breath down/up kPa, lip down/up N, place down/up mm "
        "(>: never, seen to) | room (a third): kPa (share of the breath), N, mm | the swing for "
        "10 c: kPa, N, mm"
    )

    def s(v, f="{:+6.1f}"):
        return " " * (len(f.format(0.0)) - 1) + "-" if v is None else f.format(v)

    def far(b: dict, side: str, unit: str) -> str:
        v, e = b.get(f"{side}_{unit}"), b.get(f"edge_{side}_{unit}")
        return f"{v:5.2f}" if v is not None else (f">{e:4.2f}" if e else "    -")

    pairs: dict[str, list[tuple[float, float]]] = {}
    for n in notes:
        if n not in pl.notes:
            continue
        for label, sh in DYNS:
            b = budget_at(pl, n, sh)
            m = measured(n, label)
            if m:
                b.update({k: v for k, v in m.items() if k.startswith(("down_", "up_", "edge_"))})
                old = budget_map_at(pl, n, sh)
                for key in SLOPES:
                    if old.get(key) is not None and b.get(key) is not None:
                        pairs.setdefault(key, []).append((old[key], b[key]))
            doc[f"{n}:{label}"] = b
            rk = b["room_kpa"]
            print(
                f"{n:4} {label:6} | {b['lip_n']:4.2f} {b['breath_pa'] / 1e3:4.2f} "
                f"{b['place_mm']:4.2f} | "
                + " | ".join(" ".join(s(b.get(f"{k}_per_{u}")) for u in UNIT.values())
                             for k in ("c", "db", "up"))
                + " | " + " ".join(f"{far(b, 'down', u)}/{far(b, 'up', u)}" for u in UNIT.values())
                + f" | {s(rk, '{:5.2f}')} "
                f"({s(None if rk is None else 100 * rk * 1e3 / b['breath_pa'], '{:4.1f}')} %) "
                f"{s(b['room_n'], '{:5.2f}')} {s(b.get('room_mm'), '{:5.2f}')} | "
                + " ".join(s(b[f"per10c_{u}"], "{:5.2f}") for u in UNIT.values())
            )  # fmt: skip
    if pairs:
        print("\nthe map's slope against the ramps' (cells where the map has one): slope | cells "
              "| the same sign | median of the ramps' over the map's (quartiles)")  # fmt: skip
        for key, v in pairs.items():
            a_ = np.array([q for q in v if abs(q[0]) > 1e-6], float)
            if not len(a_):
                continue
            rat = a_[:, 1] / a_[:, 0]
            print(f"  {key:10} | {len(a_):2d} | {int(np.sum(rat > 0)):2d} | {np.median(rat):+5.2f} "
                  f"({np.percentile(rat, 25):+5.2f}..{np.percentile(rat, 75):+5.2f})")  # fmt: skip
    if save:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "budget.json").write_text(json.dumps(doc, indent=1, default=float),
                                         encoding="utf-8", newline="\n")  # fmt: skip
    return doc


# ---- the players' numbers (bassoon_wobble.py sets, player/real.json; LEDGER B-229) ------------

# Vibrato: the 88 notes of 1.5 s or more that carry one (Iowa 46 of 117, PHENICX 32 of 72,
# Bach10 7 of 19; none of RWC's 112 or TinySOL's 126): medians (quartiles).
VIB_RATE_HZ = 4.1  # 4.08 (3.97-4.25)
VIB_C_PT = {"soft": 8.9, "medium": 7.8, "loud": 6.8}  # Iowa's pp / mf / ff; all sets 8.3 (7.0-10.4)
VIB_DB_PT = 0.7  # 0.71 (0.40-1.21); no steady phase against the pitch
VIB_DB_RANGE = (0.40, 1.21)  # the level's quartiles
VIB_UP_PT, VIB_UP_RANGE = 1.5, (0.8, 2.6)  # the 1-4 kHz band's swing and its quartiles
VIB_ONSET_S = 0.63  # (0.40-0.85): where the vibrato's envelope passes half its height
VIB_MIN_NOTE_S = 1.5  # the measure's shortest note: shorter ones are played straight
VIB_RISE_S = 0.5  # provisional: model knowledge (two cycles from nothing to full)
VIB_RATE_SD = 0.05  # provisional: model knowledge (a cycle's length, relative)
# Straight notes: TinySOL by dynamic (42 notes each, none with vibrato), the pitch's rms (cents)
# and the level's (dB) in the measure's bands 0.5-3.5 / 3.5-8 / 8-25 Hz. RWC is 0.6 x as
# unsteady, the passages (Bach10, PHENICX, URMP) 1.5-3 x.
RAND_C = {"soft": (1.33, 0.87, 0.44), "medium": (0.96, 0.51, 0.29), "loud": (0.60, 0.33, 0.22)}
RAND_DB = {"soft": (0.30, 0.13, 0.05), "medium": (0.14, 0.05, 0.02), "loud": (0.06, 0.02, 0.02)}
RAND_SIGMAS = 2.5  # the random part's 2.5 sigma stays inside the budget's room (design)


def _by_share(table: dict, share: float):
    """A value given at soft / medium / loud, linear in the note's own dynamic between them."""
    xs = [sh for _, sh in DYNS]
    ys = np.array([np.atleast_1d(table[label]) for label, _ in DYNS], float)
    v = np.array([np.interp(share, xs, ys[:, j]) for j in range(ys.shape[1])])
    return float(v[0]) if v.size == 1 else v


def fluct_file() -> Path:
    return OUT / f"fluct_{TUBE}.json"


def load_fluct() -> dict:
    p = fluct_file()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_fluct(fl: dict) -> None:
    fl["provenance"] = (
        "design: optimized (bassoon_lip_player.py pulse / verify / robust on the live reed, "
        f"{TUBE}): 'factors' are the dials' measured answers at 1.5, 4.1 and 14 Hz over the map's "
        "static slopes, 'band_gain' the random part's correction from its verified size, "
        "'shrink' the share of a note's budget left after a take lost the note, 'vib_answer' "
        "a note's own pitch answer at the vibrato's rate over its register's (the swing held "
        "takes got over what the rule said). Not a measurement of a player."
    )
    fluct_file().write_text(json.dumps(fl, indent=1, default=float), encoding="utf-8",
                            newline="\n")  # fmt: skip


def register(note: str) -> str:
    """The factors' two registers: under C3 the breath hardly moves the pitch (B-232)."""
    return "low" if wb.midi_of(note) < wb.midi_of("C3") else "high"


VIB_OWN = 0.5  # a plain note that swings this share of the vibrato's swing by itself is not
# practised (design)
VIB_EAR = 0.10  # the ear's correction of a note's vibrato stops within this share of the
# swing asked (design: under a cent)


def answer_of(fl: dict, note: str, share: float) -> float:
    """The note's own pitch answer at the vibrato's rate over its register's factor: 1 unless
    the vibrato was practised there (``robust``: the swing got over the swing the rule said)."""
    an = fl.get("vib_answer") or {}
    return float(_by_share({label: an.get(f"{note}:{label}", 1.0) for label, _ in DYNS}, share))


def gains_at(b: dict, fl: dict, band: str) -> dict[str, tuple[complex, complex, complex]]:
    """The budget's slopes as the dials answer in a band: per dial the pitch (c), the level and
    the 1-4 kHz band (dB) per kPa, N or mm (the static slopes times the factors measured in
    the note's register; the pitch at the vibrato's rate also times the note's own answer)."""
    f = ((fl.get("factors") or {}).get(register(b["note"])) or {}).get(band, {})
    own = {"c": answer_of(fl, b["note"], b["share"]) if band == "vib" else 1.0}
    return {dial: tuple((b.get(f"{k}_per_{unit}") or 0.0) * own.get(k, 1.0)
                        * complex(*f.get(f"{k}_{dial}", (1.0, 0.0))) for k in ("c", "db", "up"))
            for dial, unit in UNIT.items()}  # fmt: skip


def slopes_at(b: dict, fl: dict, band: str) -> tuple[complex, complex, complex, complex]:
    """The pitch and the level per kPa of breath, then per N of lip, in a band."""
    g = gains_at(b, fl, band)
    return g["breath"][0], g["breath"][1], g["lip"][0], g["lip"][1]


def shrink_of(fl: dict, note: str, share: float) -> float:
    sk = fl.get("shrink") or {}
    return float(_by_share({label: sk.get(f"{note}:{label}", 1.0) for label, _ in DYNS}, share))


# The vibrato's dials, in order (B-233: pulsed alone at 4.1 Hz and sized to the players' pitch
# swing, the lip gives their level swing on the most cells and fits its room on all; the breath
# gives a third of their level; the place has no room). The next dial adds what the first
# cannot reach in its room.
VIB_CARRIER = ("lip", "breath")
VIB_ROOM = 0.7  # the vibrato's share of a dial's room; the rest is the random part's (design)
VIB_MIN_SHARE = 0.2  # a dial whose whole room moves the pitch less than this share of the
# swing carries none (design: it would swing the level without the pitch)


def vibrato_of(b: dict, fl: dict, k: float = 1.0) -> tuple[float, float, float, dict]:
    """The vibrato at a budget point: the breath's, the lip's and the place's peak swings (kPa,
    N, mm; a negative one moves against the first carrier). The first of VIB_CARRIER is sized
    to the players' pitch swing (VIB_C_PT) inside VIB_ROOM of ``k`` times its room; the next
    adds what is missing, with the pitch. Also what the slopes say it gives (peak to trough:
    cents, level dB, 1-4 kHz dB)."""
    tc = 0.5 * _by_share(VIB_C_PT, b["share"])
    g = gains_at(b, fl, "vib")
    amp = dict.fromkeys(UNIT, 0.0)
    resp = np.zeros(3, complex)
    for dial in VIB_CARRIER:
        gc = g[dial][0]
        room = VIB_ROOM * k * (b.get(f"room_{UNIT[dial]}") or 0.0)
        need = tc - abs(resp[0])
        if need <= 1e-3 * tc or abs(gc) * room < VIB_MIN_SHARE * tc:
            continue
        sgn = -1.0 if abs(resp[0]) > 0 and (gc * np.conj(resp[0])).real < 0 else 1.0
        amp[dial] = sgn * min(need / abs(gc), room)
        resp = resp + amp[dial] * np.array(g[dial])
    return (amp["breath"], amp["lip"], amp["place"],
            {"c_pt": 2 * float(abs(resp[0])), "db_pt": 2 * float(abs(resp[1])),
             "up_pt": 2 * float(abs(resp[2]))})  # fmt: skip


RAND_MIN_C = 5.0  # a dial that moves the pitch less than this per kPa or N carries no random
# part (design: it would need more than 0.2 of a unit for a cent)


def random_of(b: dict, fl: dict, used: tuple[float, float] = (0.0, 0.0),
              k: float = 1.0) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """The random part at a budget point: per band the breath's and the lip's rms (kPa, N), two
    independent sources that each give half the variance of the players' straight notes' pitch
    in the band (RAND_C; one alone where the other hardly moves the pitch), then scaled down so
    that RAND_SIGMAS of each dial's total stays inside what the vibrato (``used``: its peaks)
    left of ``k`` times the room. The level follows from the slopes (the players' RAND_DB is
    the check, not a target: the dials move the pitch more than the level, B-232)."""
    tcs = _by_share(RAND_C, b["share"])
    gains = fl.get("band_gain") or {}
    out = np.zeros((2, 3))
    for j, band in enumerate(wb.BANDS):
        cb, _, cl, _ = (abs(x) for x in slopes_at(b, fl, band))
        on = [c >= RAND_MIN_C for c in (cb, cl)]
        for d, c in enumerate((cb, cl)):
            if on[d]:
                out[d, j] = float(gains.get(band, 1.0)) * tcs[j] / (c * math.sqrt(sum(on)))
    for d, room in enumerate((b.get("room_kpa") or 0.0, b.get("room_n") or 0.0)):
        sig = float(np.sqrt(np.sum(out[d] ** 2)))
        left = max(k * room - abs(used[d]), 0.0)
        if sig > 0 and RAND_SIGMAS * sig > left:
            out[d] *= left / (RAND_SIGMAS * sig)
    return out[0], out[1]


WANDER_MAX = 0.05  # the dynamic's wander, rms, as a share of the note's range at most (design)
WANDER_H = 0.02  # the path's tangent is taken over this much of the dynamic to each side
WANDER_SEEN = 0.3  # verify-level corrects the wander on a cell only where it added this
# share of the players' level or more
WANDER_C = 0.33  # the wander's own pitch, by the slopes, stays under this share of the band's
# pitch unsteadiness (design: a twentieth more in quadrature)


def wander_of(pl, b: dict, fl: dict, rb: np.ndarray, rl: np.ndarray,
              k: float = 1.0) -> tuple[np.ndarray, tuple[float, float, float]]:  # fmt: skip
    """The dynamic's own wander at a budget point: the level's unsteadiness the players'
    straight notes show (RAND_DB) that the breath's and the lip's independent noises (``rb``,
    ``rl``: their rms per band) leave over, as a random walk of the note's own dynamic along
    its practised path, where the level moves and the pitch nearly stays (the breath and the
    lip moving against each other on the pitch: a player's ear holding the note while the
    support wanders). Per band the dynamic's rms (a share of the note's range; none in the
    fast band, where the level does not answer a dial: B-233), sized through the budget's
    slopes along the path's tangent; its own pitch by those slopes under WANDER_C of the
    band's, RAND_SIGMAS of it inside the usable range's nearer end, WANDER_MAX at most. Also
    the tangent (the breath's share, the lip's N, the place's mm per unit of the dynamic)."""
    note, sh = b["note"], float(b["share"])
    lo, hi = pl.usable(note)
    a, c = max(sh - WANDER_H, lo), min(sh + WANDER_H, hi)
    out = np.zeros(3)
    if c - a <= 1e-6:
        return out, (0.0, 0.0, 0.0)
    fa, pa, ma = (float(x) for x in pl.at(note, a))
    fc, pc, mc = (float(x) for x in pl.at(note, c))
    dial = {"breath": (pc - pa) / (c - a) / 1e3, "lip": (fc - fa) / (c - a),
            "place": (mc - ma) / (c - a)}  # fmt: skip
    tan = (dial["breath"] * 1e3 / b["breath_pa"], dial["lip"], dial["place"])
    tcs, tls = _by_share(RAND_C, sh), _by_share(RAND_DB, sh)
    gains = (fl.get("level_gain") or {}).get(register(note)) or {}
    for j, band in enumerate(wb.BANDS):
        if band == "fast":
            continue
        g = gains_at(b, fl, band)
        cents = abs(sum(g[d][0] * v for d, v in dial.items()))
        level = abs(sum(g[d][1] * v for d, v in dial.items()))
        if level <= 0:
            continue
        got2 = (rb[j] * abs(g["breath"][1])) ** 2 + (rl[j] * abs(g["lip"][1])) ** 2
        out[j] = float(gains.get(band, 1.0)) * math.sqrt(max(tls[j] ** 2 - got2, 0.0)) / level
        if cents > 0:
            out[j] = min(out[j], WANDER_C * tcs[j] / cents)
    sig = float(np.sqrt(np.sum(out**2)))
    left = min(WANDER_MAX, k * max(min(sh - lo, hi - sh), 0.0) / RAND_SIGMAS)
    if sig > left:
        out *= left / sig
    return out, tan


_BUDGETS: dict = {}


def _budget(pl: Player, note: str, share: float) -> dict:
    key = (note, round(float(share), 2))
    if key not in _BUDGETS:
        _BUDGETS[key] = budget_at(pl, note, key[1])
    return _BUDGETS[key]


def add_fluct(job: dict, pl: Player, fl: dict, vib: bool = True, rand: bool = True,
              seed: int = 1, wander: bool = False) -> dict:  # fmt: skip
    """A plan with the player's vibrato and / or random part, every size read from the budget
    at the embouchure there (``vibrato_of``, ``random_of``). The vibrato: on notes of
    VIB_MIN_NOTE_S or more, rising over VIB_RISE_S around VIB_ONSET_S after the note's start,
    to the note's end. The random part: on every note, from its start; ``wander``: with
    the dynamic's own wander (``wander_of``)."""
    job = dict(job)
    notes: list[list[dict]] = []
    for sp in job["spans"]:
        if sp.get("cont") and notes:
            notes[-1].append(sp)
        else:
            notes.append([sp])
    va: list[tuple] = [(0.0, 0.0, 0.0, 0.0)]
    ra: list[tuple] = []
    wa: list[tuple] = []
    said = []
    for spans in notes:
        n, t0, t1 = spans[0]["note"], spans[0]["t0"], spans[-1]["t1"]
        has_vib = vib and t1 - t0 >= VIB_MIN_NOTE_S
        t_a, t_b = t0 + VIB_ONSET_S - 0.5 * VIB_RISE_S, t0 + VIB_ONSET_S + 0.5 * VIB_RISE_S
        ts: set[float] = set()
        for sp in spans:
            m = max(2, int(math.ceil((sp["t1"] - sp["t0"]) / 0.25)) + 1)
            ts.update(np.linspace(sp["t0"], sp["t1"], m).tolist())
        if has_vib:
            ts.update((t_a, t_b, t1 - 0.08))
        edges = [s["t0"] for s in spans] + [spans[-1]["t1"]]
        shares = [s["share0"] for s in spans] + [spans[-1]["share1"]]
        gives = []
        for tt in sorted(ts):
            b = _budget(pl, n, float(np.interp(tt, edges, shares)))
            k = shrink_of(fl, n, b["share"])
            ab, al, am, g = vibrato_of(b, fl, k) if has_vib else (0.0, 0.0, 0.0, {})
            if has_vib:
                env = float(np.clip((tt - t_a) / VIB_RISE_S, 0.0, 1.0))
                env *= float(np.clip((t1 - tt) / 0.08, 0.0, 1.0))
                va.append((tt, env * ab * 1e3 / b["breath_pa"], env * al, env * am))
                gives.append((g["c_pt"], g["db_pt"], g["up_pt"], ab, al, am))
            if rand:
                rb, rl = random_of(b, fl, (ab, al), k)
                ra.append((tt, *(rb * 1e3 / b["breath_pa"]).tolist(), *rl.tolist()))
                if wander:
                    ws, tan = wander_of(pl, b, fl, rb, rl, k)
                    wa.append((tt, float(ws[0]), float(ws[1]), *tan))
        if has_vib:
            va += [(t0 - 1e-4, 0.0, 0.0, 0.0), (t1 + 1e-4, 0.0, 0.0, 0.0)]
            said.append((n, *(round(float(x), 3) for x in np.median(gives, axis=0))))
    if vib:
        job["vib"] = {"rate_hz": VIB_RATE_HZ, "rate_sd": VIB_RATE_SD, "seed": seed,
                      "amps": sorted(va)}  # fmt: skip
    if rand and ra:
        job["rand"] = {"seed": seed, "amps": sorted(ra)}
        if wa:
            job["rand"]["wander"] = sorted(wa)
    # per note with a vibrato: what the rule said (c, dB, 1-4 kHz dB peak to trough) and the
    # dials' peak swings (kPa, N, mm), medians over the note
    job["fluct"] = {"vib": vib, "rand": rand, "wander": bool(wander and rand), "seed": seed,
                    "vibrato": said}  # fmt: skip
    return job


# ---- step 2.3: which dials carry it -----------------------------------------------------------

PULSE_NOTES = ("C2", "G2", "D3", "G3", "A#3", "C4")
PULSE_RATES = {"slow": 1.5, "vib": VIB_RATE_HZ, "fast": 14.0}
# the probes: small against the budget (design); the breath's as a share of the breath
PROBE = {"breath": 0.015, "lip": 0.04, "place": 0.15}
FLOOR = {"c": 8.0, "db": 0.3, "up": 1.0}  # a static slope under this is not divided by


def pulse(notes: list[str], jobs: int) -> None:
    """Each dial pulsed alone on held notes, at 1.5, 4.1 and 14 Hz (the place at 4.1 Hz): the
    dial's complex gain on the pitch, the level and the 1-4 kHz band against the map's static
    slope; the medians of gain over slope are kept as ``factors`` (player/fluct_<tube>.json)."""
    pl = Player()
    jobs_, cells = [], {}
    for n in notes:
        for label, sh in DYNS:
            b = budget_at(pl, n, sh)
            cells[(n, label)] = b
            for dial in ("plain", "breath", "lip", "place"):
                for band, rate in PULSE_RATES.items():
                    if dial in ("plain", "place") and band != "vib":
                        continue
                    dur = 4.8 if band == "slow" else 3.3
                    job = hold_plan(n, pl, sh, dur, f"pulse_{n}_{label}_{dial}_{band}")
                    job["wob"] = (1.1, dur - 0.05)
                    if dial != "plain":
                        a = [0.0, 0.0, 0.0]
                        room = {"breath": (b["room_kpa"] or 0) * 1e3 / b["breath_pa"],
                                "lip": b["room_n"] or 0,
                                "place": b.get("room_mm") or 0}[dial]  # fmt: skip
                        i = ("breath", "lip", "place").index(dial)
                        a[i] = min(PROBE[dial], room) if room > 0 else PROBE[dial]
                        job["vib"] = {"rate_hz": rate, "rate_sd": 0.0, "seed": 1,
                                      "amps": [(0.0, 0, 0, 0), (0.5, 0, 0, 0), (0.9, *a),
                                               (dur, *a)]}  # fmt: skip
                    jobs_.append(job)
    path = OUT / "pulse.json"
    rows = ({r["name"]: r for r in json.loads(path.read_text(encoding="utf-8"))}
            if path.exists() else {})  # fmt: skip
    jobs_ = [j for j in jobs_ if j["name"] not in rows]
    print(f"{len(jobs_)} takes to play", flush=True)
    if jobs_:
        rows.update({r["name"]: r for r in run(jobs_, jobs, "pulse", show=_sway_brief)})
    ratios: dict = {reg: {b: {} for b in PULSE_RATES} for reg in ("low", "high")}
    alone: dict[str, list[tuple]] = {}
    at_vib: dict = {}
    print(
        "\nnote dyn dial band | holds | gain: cents per unit (phase deg), dB per unit (phase), "
        "1-4 kHz dB per unit | the ramps' static: cents, dB, 1-4 kHz dB per unit | gain / "
        "static: cents, dB, 1-4 kHz"
    )
    unit = {"breath": "kpa", "lip": "n", "place": "mm"}
    for (n, label), b in cells.items():
        for dial in ("breath", "lip", "place"):
            for band in PULSE_RATES:
                r = rows.get(f"pulse_{n}_{label}_{dial}_{band}")
                w = (r or {}).get("wobble") or {}
                if "resp" not in w:
                    continue
                d = complex(*w["drive"][dial])
                g = {k: complex(*w["resp"][k]) / d for k in ("c", "db", "up")}
                st = {k: b.get(f"{k}_per_{unit[dial]}") for k in ("c", "db", "up")}
                rat = {}
                for k in ("c", "db", "up"):
                    if st[k] is not None and abs(st[k]) >= FLOOR[k]:
                        rat[k] = g[k] / st[k]
                        if r["notes"][0]["off_share"] <= 0.02:
                            ratios[register(n)][band].setdefault(f"{k}_{dial}", []).append(rat[k])
                if band == "vib":
                    at_vib.setdefault((n, label), {})[dial] = g
                if band == "vib" and abs(g["c"]) > 1e-9:
                    alone.setdefault(dial, []).append(
                        (n, label, abs(g["db"] / g["c"]), abs(g["up"] / g["c"]),
                         0.5 * _by_share(VIB_C_PT, b["share"]) / abs(g["c"]),
                         b.get(f"room_{unit[dial]}") or 0.0))  # fmt: skip

                def cx(z: complex) -> str:
                    return f"{abs(z):7.1f} ({math.degrees(np.angle(z)):+4.0f})"

                def rt(k: str, rat=rat) -> str:
                    return f"{rat[k].real:+5.2f}{rat[k].imag:+5.2f}i" if k in rat else "     -     "

                print(
                    f"{n:4} {label:6} {dial:6} {band:4} | {r['notes'][0]['off_share']:.2f} | "
                    f"{cx(g['c'])} {cx(g['db'])} {cx(g['up'])} | "
                    f"{st['c'] if st['c'] is not None else float('nan'):+7.1f} "
                    f"{st['db'] if st['db'] is not None else float('nan'):+6.2f} "
                    f"{st['up'] if st['up'] is not None else float('nan'):+6.2f} | "
                    f"{rt('c')} {rt('db')} {rt('up')}"
                )
    print(
        "\na dial alone as the vibrato (at 4.1 Hz, sized to the players' pitch swing): dial | "
        "cells | level swing dB p-t, median (quartiles; players 0.71, 0.40-1.21) | 1-4 kHz dB "
        "p-t (players 1.5, 0.8-2.6) | cells with the level in the players' quartiles | with the "
        "1-4 kHz band | cells whose swing fits the room"
    )

    def line(name: str, lv: np.ndarray, up: np.ndarray, fits: int) -> None:
        print(
            f"  {name:22} | {len(lv):2d} | {np.median(lv):.2f} ({np.percentile(lv, 25):.2f}-"
            f"{np.percentile(lv, 75):.2f}) | {np.median(up):.2f} ({np.percentile(up, 25):.2f}-"
            f"{np.percentile(up, 75):.2f}) | "
            f"{int(np.sum((lv >= VIB_DB_RANGE[0]) & (lv <= VIB_DB_RANGE[1])))} | "
            f"{int(np.sum((up >= VIB_UP_RANGE[0]) & (up <= VIB_UP_RANGE[1])))} | {fits}"
        )

    for dial, v in alone.items():
        pt = 2 * np.array([0.5 * _by_share(VIB_C_PT, cells[(q[0], q[1])]["share"]) for q in v])
        line(dial, pt * np.array([q[2] for q in v]), pt * np.array([q[3] for q in v]),
             sum(q[4] <= q[5] for q in v))  # fmt: skip
    # the breath and the lip together, each half the pitch swing: with the pitch (the breath
    # rises as the lip tightens) and the lip 0.7 / the breath 0.3
    for name, wl in (("lip + breath, halves", 0.5), ("lip 0.7 + breath 0.3", 0.7)):
        lv, up, fits = [], [], 0
        for key, gs in at_vib.items():
            if "breath" not in gs or "lip" not in gs:
                continue
            bb = cells[key]
            tc = 0.5 * _by_share(VIB_C_PT, bb["share"])
            gb, gl = gs["breath"], gs["lip"]
            if abs(gb["c"]) < 1e-9 or abs(gl["c"]) < 1e-9:
                continue
            al = wl * tc / abs(gl["c"])
            ab = (1 - wl) * tc / abs(gb["c"]) * (1.0 if (gb["c"] * np.conj(gl["c"])).real >= 0
                                                 else -1.0)  # fmt: skip
            c = abs(gb["c"] * ab + gl["c"] * al)
            lv.append(2 * abs(gb["db"] * ab + gl["db"] * al) * tc / c)
            up.append(2 * abs(gb["up"] * ab + gl["up"] * al) * tc / c)
            fits += al <= (bb.get("room_n") or 0) and abs(ab) <= (bb.get("room_kpa") or 0)
        if lv:
            line(name, np.array(lv), np.array(up), fits)
    fl = load_fluct()
    fl["factors"] = {}
    print("\nfactors (the median of gain over static slope): register | band | name | n | real, "
          "imaginary")  # fmt: skip
    for reg, bands in ratios.items():
        fl["factors"][reg] = {}
        for band, d in bands.items():
            fl["factors"][reg][band] = {}
            for name, v in sorted(d.items()):
                z = complex(float(np.median([x.real for x in v])),
                            float(np.median([x.imag for x in v])))  # fmt: skip
                fl["factors"][reg][band][name] = [z.real, z.imag]
                q1, q3 = np.percentile(np.abs(v), 25), np.percentile(np.abs(v), 75)
                print(
                    f"  {reg:4} | {band:4} | {name:9} | {len(v):2d} | {z.real:+5.2f} "
                    f"{z.imag:+5.2f} | spread (quartiles of the size) {q1:.2f}-{q3:.2f}"
                )
    save_fluct(fl)


def _sway_brief(r: dict) -> str:
    w = r.get("wobble") or {}
    q = r["notes"][0]
    return (f"{_c(q['cents_median'])} c off {q['off_share']:.2f} | vibrato "
            f"{w.get('extent_c', float('nan')):5.1f} c p-t at {w.get('rate_hz', float('nan')):.1f} "
            f"Hz, level {w.get('level_extent_db', float('nan')):.2f} dB p-t | rms c "
            f"{w.get('slow_c', float('nan')):.2f} {w.get('vib_c', float('nan')):.2f} "
            f"{w.get('fast_c', float('nan')):.2f} | rms dB "
            f"{w.get('level_slow_db', float('nan')):.2f} {w.get('level_vib_db', float('nan')):.2f} "
            f"{w.get('level_fast_db', float('nan')):.2f}")  # fmt: skip


HOLD_S = 3.2  # a held test note: the vibrato full from 0.9 s, measured over 1.0-3.1 s
# kind: (the vibrato, the random part on the breath and the lip, the dynamic's wander)
KINDS = {"plain": (False, False, False), "vib": (True, False, False),
         "rand": (False, True, False), "vibrand": (True, True, False),
         "randlevel": (False, True, True), "vibrandlevel": (True, True, True)}  # fmt: skip
ROBUST_RAND = "vibrandlevel"  # the robustness draws' random kind: everything on


def held_jobs(pl: Player, fl: dict, cells: list[tuple[str, str, float]], kinds: dict[str, int],
              tag: str) -> list[dict]:  # fmt: skip
    """Held notes of HOLD_S per (note, dynamic) cell and kind, ``kinds``: draws per kind; a
    draw is the breath's nudge and the oscillator's and the noises' seed."""
    out = []
    for n, label, sh in cells:
        for kind, draws in kinds.items():
            for k in range(draws):
                job = hold_plan(n, pl, sh, HOLD_S, f"{tag}_{n}_{label}_{kind}_d{k}", draw=k)
                job["wob"] = (1.0, HOLD_S - 0.1)
                if kind != "plain":
                    v, r, w = KINDS[kind]
                    job = add_fluct(job, pl, fl, v, r, seed=k + 1, wander=w)
                out.append(job)
    return out


def verify(notes: list[str], jobs: int) -> None:
    """The rules' sizes against the players' on the pulse notes: the vibrato alone and the
    random part alone on held notes; the random part's bands corrected once (``band_gain``:
    per band the median over the cells of the players' pitch rms over ours, kept within
    0.5-2)."""
    pl, fl = Player(), load_fluct()
    fl.pop("band_gain", None)
    cells = [(n, label, sh) for n in notes for label, sh in DYNS]
    rows = run(held_jobs(pl, fl, cells, {"plain": 1, "vib": 1, "rand": 1}, "verify"), jobs,
               "verify", show=_sway_brief)  # fmt: skip
    by = {r["name"]: r for r in rows}
    print(
        "\nnote dyn | plain: rms c slow/vib/fast | vibrato: got c p-t (the rule said, the "
        "players), level dB p-t (players 0.7), rate | random: rms c slow/vib/fast (players) | "
        "rms dB slow/vib/fast (players)"
    )
    gains: dict[str, list[float]] = {b: [] for b in wb.BANDS}
    levels: dict[str, list[float]] = {b: [] for b in wb.BANDS}
    for n, label, sh in cells:
        w = {k: (by.get(f"verify_{n}_{label}_{k}_d0") or {}).get("wobble") or {}
             for k in ("plain", "vib", "rand")}  # fmt: skip
        said = (by.get(f"verify_{n}_{label}_vib_d0") or {}).get("fluct", {}).get("vibrato")
        tc, tl = _by_share(RAND_C, sh), _by_share(RAND_DB, sh)

        def g(d: dict, key: str) -> float:
            return d.get(key, float("nan"))

        print(
            f"{n:4} {label:6} | {g(w['plain'], 'slow_c'):.2f} {g(w['plain'], 'vib_c'):.2f} "
            f"{g(w['plain'], 'fast_c'):.2f} | {g(w['vib'], 'extent_c'):5.1f} "
            f"({said[0][1] if said else float('nan'):4.1f}, {_by_share(VIB_C_PT, sh):.1f}) "
            f"{g(w['vib'], 'level_extent_db'):.2f} {g(w['vib'], 'rate_hz'):.1f} | "
            + " ".join(f"{g(w['rand'], k):.2f}" for k in ("slow_c", "vib_c", "fast_c"))
            + " (" + " ".join(f"{x:.2f}" for x in tc) + ") | "
            + " ".join(f"{g(w['rand'], f'level_{k}_db'):.2f}" for k in wb.BANDS)
            + " (" + " ".join(f"{x:.2f}" for x in tl) + ")"
        )  # fmt: skip
        for j, band in enumerate(wb.BANDS):
            gc, gl = g(w["rand"], f"{band}_c"), g(w["rand"], f"level_{band}_db")
            if gc > 0 and math.isfinite(gc):
                gains[band].append(tc[j] / gc)
                if gl > 0 and math.isfinite(gl):
                    levels[band].append(gl / tl[j])
    fl["band_gain"] = {b: float(np.clip(np.median(v), 0.5, 2.0)) if v else 1.0
                       for b, v in gains.items()}  # fmt: skip
    print(
        "band gains (the players' pitch rms over ours):",
        {b: round(v, 2) for b, v in fl["band_gain"].items()},
    )
    print(
        "the level's rms over the players', per band (median):",
        {b: round(float(np.median(v)), 2) if v else None for b, v in levels.items()},
    )
    save_fluct(fl)


def verify_level(notes: list[str], jobs: int, check: bool = False,
                 refine: bool = False) -> None:  # fmt: skip
    """The dynamic's wander on the pulse notes: the random part with it, held, against the
    stored takes without it (``verify``) and the players'. The wander's bands are corrected
    once (``level_gain``: per register and band the median, over the cells where the wander
    added a level that can be measured (WANDER_SEEN of the players'), of the level's rms still
    missing over what the wander added, kept within 0.33-3); ``check``: the stored correction
    is kept and the takes are played with it; ``refine``: played with the stored correction,
    which is then multiplied by what is still missing (the slow band's noise reaches into
    the vibrato band's measure, so the bands are not corrected apart in one step)."""
    pl, fl = Player(), load_fluct()
    if not (check or refine):
        fl.pop("level_gain", None)
    old = fl.get("level_gain") or {}
    cells = [(n, label, sh) for n in notes for label, sh in DYNS]
    rows = run(held_jobs(pl, fl, cells, {"randlevel": 1}, "verify"), jobs, "verify",
               show=_sway_brief)  # fmt: skip
    by = {r["name"]: r for r in json.loads((OUT / "verify.json").read_text(encoding="utf-8"))}
    by.update({r["name"]: r for r in rows})
    print(
        "\nnote dyn | rms c slow/vib/fast: without the wander, with it (players) | rms dB "
        "slow/vib/fast: without, with (players)"
    )
    gains: dict[tuple[str, str], list[float]] = {}
    lev: dict[str, list[float]] = {b: [] for b in wb.BANDS}
    cen: dict[str, list[float]] = {b: [] for b in wb.BANDS}
    for n, label, sh in cells:
        w0 = (by.get(f"verify_{n}_{label}_rand_d0") or {}).get("wobble") or {}
        w1 = (by.get(f"verify_{n}_{label}_randlevel_d0") or {}).get("wobble") or {}
        tc, tl = _by_share(RAND_C, sh), _by_share(RAND_DB, sh)
        nan = float("nan")
        print(
            f"{n:4} {label:6} | " + " ".join(f"{w0.get(f'{b}_c', nan):.2f}" for b in wb.BANDS)
            + ", " + " ".join(f"{w1.get(f'{b}_c', nan):.2f}" for b in wb.BANDS)
            + " (" + " ".join(f"{x:.2f}" for x in tc) + ") | "
            + " ".join(f"{w0.get(f'level_{b}_db', nan):.2f}" for b in wb.BANDS) + ", "
            + " ".join(f"{w1.get(f'level_{b}_db', nan):.2f}" for b in wb.BANDS)
            + " (" + " ".join(f"{x:.2f}" for x in tl) + ")"
        )  # fmt: skip
        for j, band in enumerate(wb.BANDS):
            l0, l1 = w0.get(f"level_{band}_db"), w1.get(f"level_{band}_db")
            c1 = w1.get(f"{band}_c")
            if l1:
                lev[band].append(l1 / tl[j])
            if c1:
                cen[band].append(c1 / tc[j])
            if (band != "fast" and l0 is not None and l1 and tl[j] ** 2 > l0**2
                    and l1**2 - l0**2 >= (WANDER_SEEN * tl[j]) ** 2):  # fmt: skip
                gains.setdefault((register(n), band), []).append(
                    math.sqrt((tl[j] ** 2 - l0**2) / (l1**2 - l0**2)))  # fmt: skip
    print("the level's rms over the players', per band (median):",
          {b: round(float(np.median(v)), 2) if v else None for b, v in lev.items()})  # fmt: skip
    print("the pitch's rms over the players', per band (median):",
          {b: round(float(np.median(v)), 2) if v else None for b, v in cen.items()})  # fmt: skip
    if not check:
        fl["level_gain"] = {}
        for (reg, band), v in sorted(gains.items()):
            was = float((old.get(reg) or {}).get(band, 1.0))
            fl["level_gain"].setdefault(reg, {})[band] = float(
                np.clip(was * np.median(v), 0.33, 3.0))  # fmt: skip
            print(f"the wander's correction, {reg} {band}: "
                  f"{fl['level_gain'][reg][band]:.2f} ({len(v)} cells)")  # fmt: skip
        save_fluct(fl)


def holds(r: dict) -> bool:
    """The held take keeps its note once it has started: from LATE_S on 2 % of its frames or
    fewer off the pitch. (The frames before are the start's: a draw of its own on the low
    notes, with or without a fluctuation; ``slow_start`` counts those.)"""
    q = r["notes"][0]
    return bool(q["cents_median"] is not None and q.get("off_late") is not None
                and q["off_late"] <= 0.02)  # fmt: skip


def slow_start(r: dict) -> bool:
    """The take holds its note but more than 2 % of its frames, all before LATE_S, are off."""
    return bool(holds(r) and r["notes"][0]["off_share"] > 0.02)


def _answer(rows: list[dict]) -> float | None:
    """The vibrato's swing held takes got over the swing the rule said (median over draws)."""
    q = []
    for r in rows:
        got = (r.get("wobble") or {}).get("extent_c")
        said = ((r.get("fluct") or {}).get("vibrato") or [[None, 0.0]])[0][1]
        if got and said and said >= 1.0:
            q.append(got / said)
    return float(np.median(q)) if q else None


def robust(notes: list[str], draws: int, jobs: int, rounds: int = 2,
           resume: bool = False) -> None:  # fmt: skip
    """Step 2.5: every note at soft / medium / loud, held plain (the control), with the vibrato
    and with the vibrato and the whole random part (ROBUST_RAND), ``draws`` draws each. A cell
    that loses the note with a fluctuation while its plain take holds has its budget halved
    (``shrink``); a cell whose vibrato comes out more than VIB_EAR from the swing the rule said
    has its own answer kept (``vib_answer``: the vibrato practised by ear). Both are played
    again, up to ``rounds`` times. ``resume``: the first round plays only the takes that are
    not stored."""
    pl, fl = Player(), load_fluct()
    fl.setdefault("shrink", {})
    fl.setdefault("vib_answer", {})
    kinds = {"plain": 1, "vib": draws, ROBUST_RAND: draws}
    again = {"vib": draws, ROBUST_RAND: draws}
    todo = [((n, label, sh), True) for n in notes if n in pl.notes for label, sh in DYNS]
    path = OUT / "robust.json"
    for rd in range(rounds + 1):
        print(f"round {rd}: {len(todo)} cells", flush=True)
        _BUDGETS.clear()
        jobs_ = held_jobs(pl, fl, [c for c, whole in todo if whole], kinds, "robust")
        jobs_ += held_jobs(pl, fl, [c for c, whole in todo if not whole], again, "robust")
        if rd == 0 and resume and path.exists():
            have = {r["name"] for r in json.loads(path.read_text(encoding="utf-8"))}
            jobs_ = [j for j in jobs_ if j["name"] not in have]
            print(f"  the stored takes are kept: {len(jobs_)} to play", flush=True)
        if jobs_:
            run(jobs_, jobs, "robust", show=_sway_brief)
        rejudge("robust")
        rows = {r["name"]: r for r in json.loads(path.read_text(encoding="utf-8"))}
        nxt, words = [], []
        for (n, label, sh), _ in todo:
            plain = rows.get(f"robust_{n}_{label}_plain_d0")
            v = [rows[f"robust_{n}_{label}_vib_d{k}"] for k in range(draws)]
            vr = [rows[f"robust_{n}_{label}_{ROBUST_RAND}_d{k}"] for k in range(draws)]
            if not (plain and holds(plain)):
                continue
            if not all(holds(r) for r in v + vr):
                nxt.append(((n, label, sh), ("shrink", 0.5)))
                words.append(f"  {n} {label}: a note lost, its budget x 0.5")
                continue
            own = (plain.get("wobble") or {}).get("extent_c") or 0.0
            if own >= VIB_OWN * _by_share(VIB_C_PT, sh):
                continue  # the note beats by itself: its vibrato is not practised against that
            ratio = _answer(v)
            if ratio is not None and abs(ratio - 1.0) > VIB_EAR:
                nxt.append(((n, label, sh), ("vib_answer", ratio)))
                words.append(f"  {n} {label}: the vibrato got {ratio:.2f} of what the rule said")
        if not nxt or rd == rounds:
            if nxt:
                print("left as they are:\n" + "\n".join(words))
            break
        print("\n".join(words), flush=True)
        for (n, label, _), change in nxt:
            key = f"{n}:{label}"
            fl[change[0]][key] = float(np.clip(fl[change[0]].get(key, 1.0) * change[1],
                                               0.125, 8.0))  # fmt: skip
        save_fluct(fl)
        todo = [(c, False) for c, _ in nxt]
    save_fluct(fl)
    robust_report(notes, draws)


def robust_report(notes: list[str], draws: int) -> None:
    rejudge("robust")
    rows = {r["name"]: r for r in json.loads((OUT / "robust.json").read_text(encoding="utf-8"))}
    fl = load_fluct()
    print(
        "\nnote dyn | plain holds, cents | vibrato: draws that hold, cents, got c p-t (players), "
        "level dB p-t, rate Hz | vibrato + the whole random part: draws that hold, cents "
        "low..high, c p-t | "
        "budget left, the note's own answer at the vibrato's rate | slow starts: plain, "
        "vibrato, vibrato + random"
    )
    tot = {"cells": 0, "plain": 0, "vib": 0, "vibrand": 0}
    slow = {"plain": [0, 0], "vib": [0, 0], "vibrand": [0, 0]}  # takes, of them slow to start
    rc, rdb = [], []  # the slow band's pitch and level rms with everything on, over the players'
    ext, lev = [], []
    for n in notes:
        for label, sh in DYNS:
            p = rows.get(f"robust_{n}_{label}_plain_d0")
            if not p:
                continue
            v = [rows[f"robust_{n}_{label}_vib_d{k}"] for k in range(draws)]
            vr = [rows[f"robust_{n}_{label}_{ROBUST_RAND}_d{k}"] for k in range(draws)]

            def med(rs: list[dict], key: str) -> float:
                x = [(r.get("wobble") or {}).get(key) for r in rs]
                x = [y for y in x if y is not None]
                return float(np.median(x)) if x else float("nan")

            for kind, rs in (("plain", [p]), ("vib", v), ("vibrand", vr)):
                slow[kind][0] += len(rs)
                slow[kind][1] += sum(slow_start(r) for r in rs)
            tot["cells"] += 1
            tot["plain"] += holds(p)
            tot["vib"] += all(holds(r) for r in v)
            tot["vibrand"] += all(holds(r) for r in vr)
            if all(holds(r) for r in vr):
                rc.append(med(vr, "slow_c") / _by_share(RAND_C, sh)[0])
                rdb.append(med(vr, "level_slow_db") / _by_share(RAND_DB, sh)[0])
            if all(holds(r) for r in v):
                ext.append(med(v, "extent_c") / _by_share(VIB_C_PT, sh))
                lev.append(med(v, "level_extent_db"))
            own = med([p], "extent_c") >= VIB_OWN * _by_share(VIB_C_PT, sh)
            beat = " (beats by itself)" if own else ""
            lo = min((r["notes"][0]["cents_lo"] for r in vr if r["notes"][0]["cents_lo"]
                      is not None), default=float("nan"))  # fmt: skip
            hi = max((r["notes"][0]["cents_hi"] for r in vr if r["notes"][0]["cents_hi"]
                      is not None), default=float("nan"))  # fmt: skip
            print(
                f"{n:4} {label:6} | {'yes' if holds(p) else 'NO '} "
                f"{_c(p['notes'][0]['cents_median'])} | {sum(holds(r) for r in v)}/{draws} "
                f"{_c(np.median([r['notes'][0]['cents_median'] or np.nan for r in v]))} "
                f"{med(v, 'extent_c'):5.1f} ({_by_share(VIB_C_PT, sh):.1f}) "
                f"{med(v, 'level_extent_db'):.2f} {med(v, 'rate_hz'):.1f} | "
                f"{sum(holds(r) for r in vr)}/{draws} {lo:+4.0f}..{hi:+4.0f} "
                f"{med(vr, 'extent_c'):5.1f} | "
                f"{(fl.get('shrink') or {}).get(f'{n}:{label}', 1.0):.2f} "
                f"{(fl.get('vib_answer') or {}).get(f'{n}:{label}', 1.0):.2f}{beat} | "
                f"{int(slow_start(p))} {sum(slow_start(r) for r in v)} "
                f"{sum(slow_start(r) for r in vr)}"
            )
    if tot["cells"]:
        print(
            f"\n{tot['cells']} cells: plain holds {tot['plain']}; every vibrato draw holds "
            f"{tot['vib']}; every draw with the vibrato and the whole random part holds "
            f"{tot['vibrand']}. Where the "
            f"vibrato holds its pitch swing is a median {np.nanmedian(ext):.2f} of the "
            f"players' (quartiles {np.nanpercentile(ext, 25):.2f}-"
            f"{np.nanpercentile(ext, 75):.2f}), its level swing {np.nanmedian(lev):.2f} dB p-t "
            f"(players 0.7). With everything on, the slow band's rms over the players': the "
            f"pitch a median {np.nanmedian(rc):.2f}, the level {np.nanmedian(rdb):.2f}. "
            f"Takes that hold but start slowly (frames off before {LATE_S} s): "
            + ", ".join(f"{k} {b} of {a}" for k, (a, b) in slow.items())
            + "."
        )


# ---- step 1.4: a chorale ------------------------------------------------------------------------

CHORALE = "01-AchGottundHerr"  # Bach10: the bassoon's part G2-C4, 36 notes, 94 to the minute


def chorale_tones(how: str = "t", dyn: float = 0.5, stem: str = CHORALE,
                  t_lead: float = 0.05) -> list[Tone]:  # fmt: skip
    """The chorale's lowest part from the dataset's MIDI score, as written (the score's times,
    not the recorded player's). ``how``: "t" every note tongued; "s" slurred, a repeated pitch
    tongued."""
    import mido

    mid = mido.MidiFile(str(wb.SAMPLES / "Bach10 bassoon" / f"{stem}.mid"))
    tempo = next(m.tempo for tr in mid.tracks for m in tr if m.type == "set_tempo")
    parts = []
    for tr in mid.tracks:
        t, on, notes = 0, {}, []
        for m in tr:
            t += m.time
            if m.type == "note_on" and m.velocity > 0:
                on[m.note] = t
            elif m.type in ("note_off", "note_on") and m.note in on:
                notes.append((on.pop(m.note), t, m.note))
        if notes:
            parts.append(notes)
    low = min(parts, key=lambda q: sum(x[2] for x in q) / len(q))
    sec = [(mido.tick2second(a, mid.ticks_per_beat, tempo),
            mido.tick2second(b, mid.ticks_per_beat, tempo), wb.name_of(m))
           for a, b, m in sorted(low)]  # fmt: skip
    t_first = sec[0][0]
    out = []
    for k, (a, b, nm) in enumerate(sec):
        tongued = how == "t" or (k > 0 and sec[k - 1][2] == nm)
        out.append(Tone(nm, a - t_first + t_lead, b - t_first + t_lead, dyn, None, tongued))
    return out


def chorale(kinds: list[str], draws: int, jobs: int) -> None:
    pl, fl = Player(), load_fluct()
    jobs_ = []
    for kind in kinds:  # tongued, legato, tongued_rand
        how = "s" if kind.startswith("legato") else "t"
        for k in range(draws):
            job = phrase_plan(f"chorale_{kind}", chorale_tones(how), pl, draw=k)
            if kind.endswith(("_rand", "_randlevel")):
                job = add_fluct(job, pl, fl, vib=True, rand=True, seed=k + 1,
                                wander=kind.endswith("_randlevel"))  # fmt: skip
            jobs_.append(job)
    print(f"{len(jobs_)} takes of {jobs_[0]['dur_s']:.1f} s", flush=True)
    report(run(jobs_, jobs, "chorale"))


# ---- step 2.6: the listening set ----------------------------------------------------------------

LISTEN_SWELLS = ("E2", "A2", "D3", "G3", "A#3")
LISTEN_LONG_S = 1.0  # a phrase's notes this long are screened one by one
PHRASES_LONG = {
    "long_tones": [("D3", 2.6, 0.5, "t"), (None, 0.4, 0, "t"), ("G2", 2.6, 0.25, "t"),
                   (None, 0.4, 0, "t"), ("A3", 2.6, 0.6, "t")],
    "melody_slow": [("D3", 0.6, 0.4), ("F3", 0.6, 0.5), ("A3", 1.9, (0.5, 0.7)), ("G3", 0.6, 0.6),
                    ("F3", 0.6, 0.5), ("E3", 2.1, (0.5, 0.3)), (None, 0.35, 0, "t"),
                    ("C3", 0.6, 0.4, "t"), ("D3", 0.6, 0.45), ("B2", 0.6, 0.4),
                    ("C3", 2.4, (0.45, 0.15))],
}  # fmt: skip
PHRASES.update(PHRASES_LONG)


def listen_jobs() -> list[dict]:
    pl, fl = Player(), load_fluct()
    out = []
    for kind, (v, r, w) in KINDS.items():
        if kind in ("rand", "randlevel"):
            continue
        for n in LISTEN_SWELLS:
            tb = pl.notes[n]
            job = swell_plan(n, tb["knots"], tb["trim"], f"listen_swell_{n}_{kind}")
            out.append(add_fluct(job, pl, fl, v, r, wander=w) if kind != "plain" else job)
        for nm in ("long_tones", "melody_slow", "fifths_slurred", "scale_tongued_medium"):
            job = phrase_plan(f"listen_{nm}_{kind}", tones_of(PHRASES[nm], 0.05), pl)
            if kind == "vib" and nm in ("fifths_slurred", "scale_tongued_medium"):
                continue  # no note long enough for a vibrato: the same as plain
            out.append(add_fluct(job, pl, fl, v, r, wander=w) if kind != "plain" else job)
    for bal in (0.0, 1.0):  # the scale's dynamic as even effort / even level (BALANCE is half way)
        out.append(phrase_plan(f"listen_scale_tongued_medium_balance{bal:g}",
                               tones_of(PHRASES["scale_tongued_medium"], 0.05),
                               Player(balance=bal)))  # fmt: skip
    return out


def listen(names: list[str], sub: str = "listen") -> None:
    """Rows' takes as files at -20 LUFS in player/<sub>/, each line of README.txt the take's
    numbers and the describer's screen: of a single note's take the whole, of a phrase every
    note of ``LISTEN_LONG_S`` or more. A phrase's other draws (``_d1`` ..) are left out."""
    import bassoon_b3 as b3
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain
    from tutti.woodwind import describe as ds

    rows = [r for nm in names if (OUT / f"{nm}.json").exists()
            for r in json.loads((OUT / f"{nm}.json").read_text(encoding="utf-8"))]  # fmt: skip
    (OUT / sub).mkdir(parents=True, exist_ok=True)
    lines = [
        "The phrase player on the live reed (bassoon_lip_player.py; LEDGER B-225 on). Every "
        "file at -20 LUFS over its whole length, so the dynamics inside a file are as played.",
        "",
        "..._plain: the practised path alone (the control).  ..._vib: with the vibrato (4.1 Hz, "
        "the players' 7-9 cents peak to trough, from 0.63 s into notes of 1.5 s or more, on the "
        "lip, sized per note from the budget).  ..._vibrand: the vibrato and the player's random "
        "part (the breath and the lip, sized to real straight notes' unsteadiness of pitch).  "
        "..._vibrandlevel: the same with the dynamic's own wander (a slow random walk along the "
        "note's in-tune path from soft to loud, sized to real straight notes' unsteadiness of "
        "level).",
        "listen_scale_tongued_medium_balance0 / _balance1: the plain scale with each note at "
        "the same share of its own range (0) or at one common level (1); _plain is half way.",
        "listen_swell_<note>: one tongued note, soft 0.7 s, to loud over 2.5 s, 0.7 s, back.",
        "listen_long_tones: three tongued long notes (D3 medium, G2 soft, A3 medium loud).",
        "listen_melody_slow: a slurred line with three long notes.  listen_fifths_slurred, "
        "listen_scale_tongued_medium: no note long enough for a vibrato.",
        "chorale_tongued / chorale_legato / chorale_tongued_rand / chorale_tongued_randlevel: "
        "Bach10's 'Ach Gott und Herr', the bassoon's part as written, every note tongued / "
        "slurred but for repeated pitches / tongued with the random part / tongued with the "
        "random part and the dynamic's wander.",
        "Each line: per note the pitch's median (lowest..highest) in cents, the share of frames "
        "in tune and off the note; then the describer's screen: of a single note's file the "
        f"whole, of a phrase every note of {LISTEN_LONG_S:g} s or more. Its 'below' "
        "on the low notes is its word for every low bassoon note here; on a wide swell it "
        "times only the loud part and may call the crescendo a slow start.",
        "",
    ]
    done = 0
    for r in rows:
        if names and not (r["name"].startswith(("listen_", "chorale_"))):
            continue
        if r.get("draw"):
            continue
        path = OUT / "takes" / f"{r['name']}.npz"
        if not path.exists():
            continue
        z = np.load(path)
        x = np.asarray(z["radiated"], float)
        assert abs(float(z["fs_rad"]) - FS) < 1e-6
        full, x = x, x[int(0.04 * FS) :]
        sf.write(OUT / sub / f"{r['name']}.wav", (x * loudness_gain(x)).astype(np.float32), FS)
        line = f"{r['name']}.wav | {brief(r)}"
        single = len(r["notes"]) == 1
        for n in r["notes"]:
            if not single and n["t1"] - n["t0"] < LISTEN_LONG_S:
                continue
            seg = x if single else full[int(n["t0"] * FS) : int(n["t1"] * FS)]
            try:
                said = ds.sentence(ds.describe(seg, FS, b3.midi(n["note"])))
            except Exception as exc:  # noqa: BLE001 (a silent clip has nothing to describe)
                said = f"- ({type(exc).__name__})"
            line += f" | {said}" if single else f" | {n['note']} at {n['t0']:.1f} s: {said}"
        lines.append(line)
        done += 1
    (OUT / sub / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                          newline="\n")  # fmt: skip
    print(f"{done} files in {OUT / sub}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["chain", "corner", "practise", "starts", "paths", "budget",
                                    "phrase", "reach",
                                    "pulse", "verify", "verify-level", "robust",
                                    "robust-report", "chorale",
                                    "listen-render", "listen"])  # fmt: skip
    ap.add_argument("--kinds", nargs="+", default=["tongued", "legato"])
    ap.add_argument("--notes", nargs="+", default=None)
    ap.add_argument("--names", nargs="+", default=None)
    ap.add_argument("--draws", type=int, default=3)
    ap.add_argument("--draw0", type=int, default=0)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--fresh", action="store_true", help="practise: learn these notes again")
    ap.add_argument("--resume", action="store_true",
                    help="robust: the first round plays only what is not stored")  # fmt: skip
    ap.add_argument("--check", action="store_true",
                    help="verify-level: keep the stored correction")  # fmt: skip
    ap.add_argument("--refine", action="store_true",
                    help="verify-level: multiply the stored correction")  # fmt: skip
    ap.add_argument("--keep-top", action="store_true",
                    help="practise --fresh: keep the untrimmed chain's takes")  # fmt: skip
    ap.add_argument("--out", default="phrases")
    ap.add_argument("--attack", nargs=2, type=float, default=None, metavar=("HOLD_S", "MOVE_S"))
    ap.add_argument("--tag", default="", help="phrase: appended to the takes' names")
    ap.add_argument("--balance", type=float, default=None)
    ap.add_argument("--jobs", type=int, default=14)
    a = ap.parse_args()
    notes = a.notes or list(lm.ALL_NOTES)
    if a.cmd == "chain":
        print("note | knots: place mm, lip N, kPa, dB, cents")
        for n in notes:
            ks = chain(n)
            print(f"{n:4} | " + "  ".join(
                f"{k['place_mm']:.2f} {k['lip_n']:.2f} {k['breath_pa'] / 1e3:.2f} "
                f"{k['level_db']:+.1f} {_c(k['cents'])}" for k in ks))  # fmt: skip
    elif a.cmd == "corner":
        corner(a.notes or ["F#3", "G3", "G#3"], a.draws, a.jobs)
    elif a.cmd == "practise":
        practise(notes, a.rounds, a.draws, a.jobs, a.fresh, a.keep_top)
    elif a.cmd == "starts":
        starts(notes, a.draws, a.jobs)
    elif a.cmd == "paths":
        show_paths(notes)
    elif a.cmd == "budget":
        budget(notes)
    elif a.cmd == "reach":
        reach(notes, a.jobs)
    elif a.cmd == "phrase":
        run_phrases(
            a.names or list(PHRASES),
            a.draws,
            a.jobs,
            a.draw0,
            a.out,
            tuple(a.attack) if a.attack else None,
            a.tag,
            a.balance,
        )
    elif a.cmd == "pulse":
        pulse(a.notes or list(PULSE_NOTES), a.jobs)
    elif a.cmd == "verify":
        verify(a.notes or list(PULSE_NOTES), a.jobs)
    elif a.cmd == "verify-level":
        verify_level(a.notes or list(PULSE_NOTES), a.jobs, a.check, a.refine)
    elif a.cmd == "robust":
        robust(notes, a.draws, a.jobs, resume=a.resume)
    elif a.cmd == "robust-report":
        robust_report(notes, a.draws)
    elif a.cmd == "chorale":
        chorale(a.kinds, a.draws, a.jobs)
    elif a.cmd == "listen-render":
        js = listen_jobs()
        print(f"{len(js)} takes", flush=True)
        run(js, a.jobs, "listen")
    elif a.cmd == "listen":
        listen(["listen", "chorale"])


if __name__ == "__main__":
    main()
