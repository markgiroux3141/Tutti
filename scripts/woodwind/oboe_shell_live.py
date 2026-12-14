# ruff: noqa: E501  (the tables' prints)
"""The oboe's deep reed with the lips at run time (docs/woodwind/OBOE_DEEP_REED_PLAN.md): the
bassoon's ``LiveReed`` (scripts/woodwind/bassoon_lip_live.py, LEDGER B-222) on the oboe's blades.

``oboe_shell_play`` builds one reed per lip force, so nothing can change inside a note. Here one
build (``F_REF_N`` per lip) is the reference and the embouchure is inputs per sample: both lips'
height (a lip force is asked for through ``press_of``: the true builds' heights) and the pad's
place. A take is tracks over time:

- ``notes``: [(name, t_s)]: the fingers (the first from t = 0; ``oboe_design.perform``, ideal);
- ``breath``: [(t s, Pa)], ``lip``: [(t s, N per lip)], ``pad``: [(t s, front edge mm)] or None,
  ``tongue``: [(t s, 0 free .. 1 on the reed)]; raised-cosine between the points.

    uv run python scripts/woodwind/oboe_shell_live.py table     # the builds' lip heights
    uv run python scripts/woodwind/oboe_shell_live.py static    # one build pressed, against the others
    uv run python scripts/woodwind/oboe_shell_live.py check [--notes A4 D4]   # played: live against built

Writes reports/woodwind/oboe/deep_reed/live/.
"""

from __future__ import annotations

import argparse
import hashlib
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
import bassoon_lip_live as bl  # noqa: E402  (LiveReed)
import oboe_shell_play as osp  # noqa: E402
import oboe_shell_tune as ost  # noqa: E402  (the notes' home pad places)

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, audit  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402
from tutti.woodwind.depth import shell_rust  # noqa: E402

OUT = osp.OUT / "live"
FS = osp.FS
# the reference build's force per lip (N). design: optimized (the middle of the forces the oboe's
# map plays at, 1.6-3.2 N; `static` holds the other builds' rest slits against it)
F_REF_N = 2.4
FORCES = tuple(round(1.2 + 0.1 * k, 1) for k in range(23))  # 1.2 .. 3.4 N: the table's builds
PAD = "pad2-6_c1.4e5"
OVERLAP_S = 0.01  # a slur's fingers: the next key down this long before the last lifts
SETTLE_S = bl.SETTLE_S


# ---- the builds' lip heights ------------------------------------------------------------------


def _key(lip_mm: float) -> str:
    head = [osp.blade_key(), lip_mm, osp.LIP_R_M, osp.LIP_K_PA_M, list(FORCES)]
    return hashlib.sha256(json.dumps(head).encode()).hexdigest()[:16]


def _height(args: tuple) -> tuple[float, float, float]:
    force_n, lip_mm = args
    sr, _ = osp.build(force_n, lip_mm)
    return force_n, float(sr.lips[0][1]), float(sr.area_rest)


def press_table(lip_mm: float = osp.LIP_X_MM, jobs: int = 8) -> dict:
    """{force N: the true build's lip height (m) and rest slit (m^2)} over ``FORCES``."""
    path = OUT / f"press_table_L{lip_mm:g}.json"
    key = _key(lip_mm)
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if doc.get("key") != key:
        doc = {"key": key, "rows": {}}
    todo = [f for f in FORCES if f"{f:.2f}" not in doc["rows"]]
    if todo:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            for f, z, area in ex.map(_height, [(f, lip_mm) for f in todo]):
                doc["rows"][f"{f:.2f}"] = {"z_m": z, "area_m2": area}
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")
    return doc["rows"]


_TABLE: dict = {}


def press_of(force_n, lip_mm: float = osp.LIP_X_MM) -> np.ndarray:
    """The press (m) that stands for a force per lip (N): the reference build's lip height less
    the true build's at that force, linear between the builds."""
    if lip_mm not in _TABLE:
        rows = press_table(lip_mm)
        f = np.array(sorted(float(k) for k in rows))
        z = np.array([rows[f"{v:.2f}"]["z_m"] for v in f])
        _TABLE[lip_mm] = {"f": f, "z": z, "z_ref": rows[f"{F_REF_N:.2f}"]["z_m"]}
    tb = _TABLE[lip_mm]
    f = np.asarray(force_n, float)
    if np.any(f < tb["f"][0] - 1e-9) or np.any(f > tb["f"][-1] + 1e-9):
        raise ValueError(f"lip force outside the builds' {tb['f'][0]}-{tb['f'][-1]} N")
    return tb["z_ref"] - np.interp(f, tb["f"], tb["z"])


def reference(variant: str = PAD, press_max_m: float = 0.0, taper_mm: float = 0.0,
              span_mm: tuple[float, float] | None = None, lip_mm: float = osp.LIP_X_MM) -> bl.LiveReed:  # fmt: skip
    sr, gp = osp.build(F_REF_N, lip_mm)
    return bl.LiveReed(sr, lf.parse(variant) | {"log": True}, gp, press_max_m, taper_mm, span_mm)


def static(lip_mm: float = osp.LIP_X_MM) -> None:
    """The reference pressed to each force and settled, against the true build at that force."""
    press_table(lip_mm)
    print(f"the reference: the build at {F_REF_N} N per lip, lips at {lip_mm:g} mm")
    print(
        "force N | press um | slit mm2: true, pressed (x true) | lip N pressed (x true) | tip gaps' rms miss um (of rms um)"
    )
    rows = []
    for f in FORCES[::2]:
        true, _ = osp.build(f, lip_mm)
        press = float(press_of(f, lip_mm))
        t = reference(press_max_m=max(press, 0.0), lip_mm=lip_mm)
        t.reset()
        t.settle(press)
        r = t.reed
        gap = np.asarray(r.tip_w_now)
        area = float(2 * np.dot(r.tip_w, np.maximum(gap, 0.0)))
        miss = float(np.sqrt(np.mean((gap - true.tip_rest) ** 2)))
        row = {"force_n": f, "press_um": press * 1e6, "area_true_mm2": true.area_rest * 1e6,
               "area_mm2": area * 1e6, "lip_n": t.lip_n(), "gap_miss_um": miss * 1e6,
               "gap_rms_um": float(np.sqrt(np.mean(true.tip_rest**2))) * 1e6}  # fmt: skip
        rows.append(row)
        print(f"{f:5.2f} | {row['press_um']:+7.1f} | {row['area_true_mm2']:6.3f} {row['area_mm2']:6.3f} "
              f"({area / max(true.area_rest, 1e-12):5.3f}) | {row['lip_n']:5.2f} ({row['lip_n'] / f:5.3f}) | "
              f"{row['gap_miss_um']:5.2f} ({row['gap_rms_um']:6.1f})", flush=True)  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"static_L{lip_mm:g}.json").write_text(
        json.dumps({"f_ref_n": F_REF_N, "rows": rows}, indent=1), encoding="utf-8", newline="\n")  # fmt: skip


# ---- a take -------------------------------------------------------------------------------------


# The vibrato: the breath pulsed (tutti/woodwind/vibrato.py's rate, onset and ramp: Remley 1996,
# 5.4 Hz; the breath's +-12 % is that module's, there with the lips' share, which the deep reed's
# player does not have yet: what it gives in cents and dB is measured, O-169).
VIB_BREATH = 0.12
VIB_RATE_HZ = 5.4
VIB_RATE_SD = 0.03  # a note's rate around it (design: chosen; Remley's players 5-6 Hz)
VIB_MIN_NOTE_S = 0.4
VIB_ONSET, VIB_ONSET_S = 0.2, (0.06, 0.25)
VIB_RAMP, VIB_RAMP_S = 0.3, (0.10, 0.35)
VIB_RELEASE_S = 0.05


def path(pts, t: np.ndarray) -> np.ndarray:
    """Raised-cosine between the points [(t s, value)], held before the first and after the last."""
    a = np.array(pts, float)
    if a.shape[0] == 1:
        return np.full(t.size, a[0, 1])
    i = np.clip(np.searchsorted(a[:, 0], t, side="right") - 1, 0, a.shape[0] - 2)
    u = np.clip((t - a[i, 0]) / np.maximum(a[i + 1, 0] - a[i, 0], 1e-9), 0.0, 1.0)
    return a[i, 1] + (a[i + 1, 1] - a[i, 1]) * 0.5 * (1 - np.cos(math.pi * u))


def tongued_start(t0_s: float = 0.0, touch: float = osp.TONGUE_TOUCH) -> list[tuple[float, float]]:
    """The tongue laid on the reed, held until the breath is up, then off (``oboe_shell_play``'s
    start; the breath to match: ``breath_start``)."""
    return [(t0_s, 0.0), (t0_s + osp.TONGUE_ON_S, touch), (t0_s + osp.TONGUE_AT_S, touch),
            (t0_s + osp.TONGUE_AT_S + osp.TONGUE_MOVE_S, 0.0)]  # fmt: skip


def breath_start(
    pm_pa: float, t0_s: float = 0.0, rise_s: float = osp.BREATH_ON_S
) -> list[tuple[float, float]]:
    return [(t0_s, 0.0), (t0_s + osp.BREATH_AT_S, 0.0), (t0_s + osp.BREATH_AT_S + rise_s, pm_pa)]


def take(a: dict) -> dict:
    """One take. Keys: name, notes, dur_s, breath, lip, and optionally pad, tongue (default: a
    tongued start), variant, lip_mm, draw. Returns the radiated sound (48 kHz), the mouthpiece
    pressure and the slit (FS / 8), the lips' force (the log's rate) and the tracks."""
    geo = osp.geo_of(a.get("tube"))
    notes, dur = a["notes"], float(a["dur_s"])
    lip_mm = float(a.get("lip_mm", osp.LIP_X_MM))
    variant = a.get("variant", PAD)
    ev = []
    for k, (nm, ts) in enumerate(notes):
        m = ob.midi_of(nm)
        ev.append(air.Event(0.0 if k == 0 else float(ts), m, True, 2 / 3))
        ev.append(
            air.Event(float(notes[k + 1][1]) + OVERLAP_S if k + 1 < len(notes) else dur, m, False)
        )
    ev.sort(key=lambda e: (e.t_s, e.on))
    # the oboe's own fingers (their delays, their closing and opening times, the soft seal; a draw
    # is another seed). ``ideal`` fingers move in 0.3 ms: a click at every slur (heard, 2026-12-13)
    ideal = bool(a.get("ideal_fingers", False))
    ctl = od.perform(geo, ev, dur, seed=1 + int(a.get("draw", 0)), ideal=ideal)
    n = ctl.mouth_pa.size
    t = np.arange(n) / FS
    ctl.mouth_pa = path(a["breath"], t) * (1 + int(a.get("draw", 0)) * osp.NUDGE)
    if (
        not ideal
    ):  # the breath's noise, as the oboe's player's (double_reed.BREATH_NOISE under 2 kHz)
        from scipy import signal

        from tutti.woodwind import double_reed as dr

        g = common.rng(1 + int(a.get("draw", 0)), "oboe_shell_live:breath")
        nz = signal.sosfilt(signal.butter(2, 2000 / (FS / 2), output="sos"), g.standard_normal(n))
        ctl.mouth_pa = ctl.mouth_pa * (
            1 + dr.BREATH_NOISE * nz / max(float(np.sqrt(np.mean(nz**2))), 1e-30)
        )
    lip_vib = np.zeros(n)
    for kv, v in enumerate(a.get("vibrato") or ()):  # the breath pulsed on a long note
        # (t0, t1, rate): the breath's VIB_BREATH at an even rate; a dict: the note's own amounts
        # (breath: the pressure's relative amplitude, lip_n: the lip force's, in phase) and each
        # cycle's period drawn around 1 / rate_hz (rate_sd, relative: Remley 1996 Table 13)
        v = v if isinstance(v, dict) else {"t0": v[0], "t1": v[1], "rate_hz": v[2]}
        t0, t1, rate_hz = float(v["t0"]), float(v["t1"]), float(v["rate_hz"])
        vd = t1 - t0  # (not ``dur``: the take's length is returned)
        on = float(np.clip(VIB_ONSET * vd, *VIB_ONSET_S))
        ramp = float(np.clip(VIB_RAMP * vd, *VIB_RAMP_S))
        env = np.clip((t - t0 - on) / ramp, 0.0, 1.0) * np.clip((t1 - t) / VIB_RELEASE_S, 0.0, 1.0)
        phase = 2 * math.pi * rate_hz * (t - t0 - on)
        if v.get("rate_sd"):
            gv = common.rng(1 + int(a.get("draw", 0)), f"oboe_shell_live:vibrato:{kv}")
            periods = (
                np.maximum(
                    0.5, 1 + float(v["rate_sd"]) * gv.standard_normal(int(vd * rate_hz * 2) + 4)
                )
                / rate_hz
            )
            edges = t0 + on + np.concatenate([[0.0], np.cumsum(periods)])
            phase = 2 * math.pi * np.interp(t, edges, np.arange(edges.size))
        osc = env * np.sin(phase)
        ctl.mouth_pa = ctl.mouth_pa * (1 + float(v.get("breath", VIB_BREATH)) * osc)
        lip_vib += float(v.get("lip_n", 0.0)) * osc
    ctl.tongue = np.clip(path(a.get("tongue") or tongued_start(), t), 0.0, 1.0)
    force = path(a["lip"], t) + lip_vib
    press = press_of(force, lip_mm)
    pad = a.get("pad")
    pad_t = None if pad is None else path(pad, t)
    span = None if pad is None else (float(pad_t.min()), float(pad_t.max()))
    reed = reference(
        variant, max(float(press.max()), 0.0), bl.TAPER_MM if pad is not None else 0.0, span, lip_mm
    )
    reed.reset()
    reed.settle(float(press[0]), None if pad is None else float(pad_t[0]))
    reed.set_tracks(press, pad_t)
    t0 = time.perf_counter()
    out = shell_rust.simulate(geo.bore(), ctl, osp.flow_reed(reed), reed, log_every=lf.LOG_EVERY)
    dec = 8
    return {
        "name": a.get("name", ""), "notes": notes, "dur_s": dur, "variant": variant, "lip_mm": lip_mm,
        "elapsed_s": time.perf_counter() - t0, "refactors": reed.refactors,
        "radiated": osp.to48(np.asarray(out["radiated"], float)).astype(np.float32),
        "mouthpiece": np.asarray(out["mouthpiece"], float)[::dec].astype(np.float32),
        "slit_m2": np.asarray(out["reed"], float)[::dec].astype(np.float32), "fs_trace": FS / dec,
        "f_lip": np.asarray(reed.log["f_lip"], np.float32), "fs_log": FS / lf.LOG_EVERY,
        "breath_pa": ctl.mouth_pa[::dec].astype(np.float32), "force_n": force[::dec].astype(np.float32),
        "tongue": ctl.tongue[::dec].astype(np.float32),
        "pad_mm": None if pad_t is None else pad_t[::dec].astype(np.float32),
        "rest_area_m2": float(reed.area_rest),
    }  # fmt: skip


def frames(r: dict, win_s: float = 0.04, hop_s: float = 0.01) -> dict:
    """The take heard in frames: time, the pitch (Hz; nan where the frame has none), the level
    (dB), the label per note in turn (``audit.track``: note, octave, twelfth, squeak, ...)."""
    x = np.asarray(r["radiated"], float)
    fs = common.FS
    ts, f0, lab = [], [], []
    notes = r["notes"]
    for k, (nm, t0) in enumerate(notes):
        t1 = float(notes[k + 1][1]) if k + 1 < len(notes) else float(r["dur_s"])
        m = ob.midi_of(nm)
        tr = audit.track(x, fs, m, float(t0), t1 - 0.01)
        ts += list(tr.t)
        f0 += list(440.0 * 2 ** ((m - 69) / 12) * 2 ** (np.asarray(tr.cents) / 1200))
        lab += list(tr.label)
    ts_a = np.array(ts)
    w = int(win_s * fs)
    lv = [
        20
        * math.log10(
            float(np.std(x[max(int(tm * fs) - w // 2, 0) : int(tm * fs) + w // 2])) + 1e-12
        )
        for tm in ts_a
    ]
    return {"t": ts_a, "f0": np.array(f0), "level_db": np.array(lv), "label": lab}


def held(r: dict, t0_s: float, t1_s: float | None = None) -> dict:
    """A stretch of a take: its last note's cents and note share, the level and the bands."""
    fr = frames(r)
    t1 = float(r["dur_s"]) - 0.02 if t1_s is None else t1_s
    m = (fr["t"] >= t0_s) & (fr["t"] <= t1)
    nm = [n for n, ts in r["notes"] if ts <= t0_s + 1e-9][-1]
    hz = 440.0 * 2 ** ((ob.midi_of(nm) - 69) / 12)
    ok = m & np.isfinite(fr["f0"])
    labels = [lb for lb, k in zip(fr["label"], m, strict=True) if k]
    x = np.asarray(r["radiated"], float)[int(t0_s * common.FS) : int(t1 * common.FS)]
    return {"note": nm,
            "cents": float(np.median(1200 * np.log2(fr["f0"][ok] / hz))) if ok.any() else None,
            "note_share": labels.count("note") / max(len(labels), 1),
            "level_db": float(20 * math.log10(np.std(x) + 1e-12)),
            "bands_db": osp.band_db(x, common.FS)}  # fmt: skip


# ---- the played check: the live reed against the true builds ---------------------------------


def _check_job(args: tuple) -> dict:
    note, force_n, pm_pa, variant, dur_s = args
    built = osp.judge(osp.play(note, force_n, pm_pa, variant, dur_s=dur_s), note, pm_pa, dur_s)
    r = take({"notes": [(note, 0.0)], "dur_s": dur_s, "variant": variant,
              "breath": breath_start(pm_pa), "lip": [(0.0, force_n)]})  # fmt: skip
    live = held(r, osp.BODY_S)
    return {
        "note": note,
        "force_n": force_n,
        "pm_pa": pm_pa,
        "variant": variant,
        "built": built,
        "live": live,
    }


def check(notes: list[str], jobs: int, lines_name: str = "lines1") -> None:
    """Points of the map's in-tune lines played on the reference build pressed to their force,
    against the true builds."""
    lines = json.loads((osp.OUT / f"{lines_name}.json").read_text(encoding="utf-8"))
    jobs_ = []
    for note in notes:
        for emb, ln in lines.get(note, {}).items():
            variant, lip = emb.split("@")
            if float(lip) != osp.LIP_X_MM or not ln:
                continue
            for p in (ln[0], ln[len(ln) // 2], ln[-1]):
                jobs_.append((note, p["force_n"], p["pm_pa"], variant, 1.0))
    jobs_ = list(dict.fromkeys(jobs_))
    press_table()
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_check_job, jobs_))
    print(
        "note variant            F N  kPa | built: state cents level | live: share cents level | d cents, d level"
    )
    dc, dl, agree = [], [], 0
    for r in rows:
        b, lv = r["built"], r["live"]
        ok_b = b.get("state") == "note" and b.get("whole")
        ok_l = lv["note_share"] > 0.95
        agree += ok_b == ok_l
        both = ok_b and ok_l and lv["cents"] is not None
        if both:
            dc.append(lv["cents"] - b["cents"])
            dl.append(lv["level_db"] - b["level_db"])
        print(f"{r['note']:4s} {r['variant']:18s} {r['force_n']:4.1f} {r['pm_pa'] / 1e3:4.1f} | {b.get('state', ''):7s} "
              f"{b.get('cents') or 0:+6.1f} {b['level_db']:6.1f} | {lv['note_share']:.2f} {lv['cents'] or 0:+6.1f} {lv['level_db']:6.1f} | "
              + (f"{dc[-1]:+5.1f} {dl[-1]:+5.1f}" if both else "-"))  # fmt: skip
    if dc:
        print(f"{len(rows)} points: the same verdict on {agree}; both whole notes on {len(dc)}: |d cents| median "
              f"{float(np.median(np.abs(dc))):.1f}, worst {float(np.max(np.abs(dc))):.1f}; |d level| median "
              f"{float(np.median(np.abs(dl))):.2f} dB, worst {float(np.max(np.abs(dl))):.2f}")  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


# ---- the practised path: a note's embouchure over its dynamic ---------------------------------

# The tube refitted to the deep reed at each note's robust home (oboe_shell_tune.py --homes region,
# O-167): every note A#3-B5 within 15 c at home.
TUBE = "ds-c4"
# The map the paths are read from: clean tongued starts at 4 substeps, every note at its home pad
# place and one step either side (O-165 to O-167). Every knot is a note a tongue starts.
MAP = "full4_ds-c4"
# Maps of accented starts (the breath behind the tongue higher (+) or lower (-) by a share, let
# down over osp.ACCENT_S after the release), read with the map where they exist.
ACCENT_MAPS = ("acc0.5_ds-c4", "acc-0.4_ds-c4")
# C6 (and D6, 70-107 c sharp: no path) with the pad at 5-7 mm and the breath to 10 kPa (O-168)
TOP_MAPS = ("top_ds-c4",)
# The practice: every knot of every path played as a tongued note on the run-time reed with the
# pad on a track (its tapered edges: how a phrase plays it); a knot that does not hold is dropped
# and the paths rebuilt, until every knot has held (``practise``; live/practice_<tube>.json).
PRACTICE = "practice_ds-c4"
PRACTICE_S = 0.8
PRACTICE_SHARE = 0.9
CENTS = 15.0  # a knot is a whole note this near its pitch
KNOT_DB = 1.0  # successive knots are at least this far apart in level
STEP_MAX_DB = 8.0  # and at most this (a cliff between neighbours is not a dynamic)
# successive knots are neighbours in the map: one grid step in the lip's force, in the breath and
# in the pad's place at most, so the embouchure between them crosses one cell
FORCE_STEP_N = 0.2
PAD_STEP_MM = 1.0
# The range a path keeps, from its loud end. provisional: the Iowa oboist's pp to ff is 12-20 dB
# a note (reference.json); softer notes than a player's are dropped (the user: better than a
# player is a fault too).
RANGE_MAX_DB = 20.0
# A knot's robustness: how many of its 8 neighbours in lip force and breath (the same pad, the
# same start) are whole notes too. A path is built from the most robust points that still give
# RANGE_OK_DB (the edge of a note's region falls to the octave in a slur, O-166).
ROBUST_TRY = (4, 3, 2, 0)
RANGE_OK_DB = 10.0
# A note's path stays at one place of the pad (a player does not roll the reed in and out inside
# a note): its home's if that is within HOME_KEEP_DB of the widest place's, else the widest's.
# Only where no single place gives RANGE_OK_DB may the pad move along the path.
HOME_KEEP_DB = 3.0
PAD_MOVE_S = 0.08  # between slurred notes the pad's place moves over this (the lips roll slowly)
MOVE_S = 0.03  # the embouchure moves to the next note's over this, centred on the fingers
STOP_ON_S = osp.TONGUE_ON_S  # the tongue's return on a stop
TOUCH_S = 0.022  # a tongued note inside a phrase: the tongue on the reed this long before the note
# A tongued note starts on a knot (a mapped start, with its accent) and is moved to its dynamic:
PLACE_AT_S = 0.10  # the embouchure leaves the knot this long after the note's start
PLACE_S = 0.12  # and reaches the dynamic over this, along the path
PLACE_MIN_S = 0.3  # shorter notes, and stopped ones, stay on their knot
PAD_LEN = (
    "pad3-7_c1.4e5"  # a take whose pad moves: this pad's length and damping, placed by the track
)
_MAPS: dict = {}


def map_of(name: str = MAP) -> dict:
    """The map's whole, in-tune points per note: [{force_n, pm_pa, pad_mm, level_db, cents,
    accent, robust}], the accented starts' and the top's maps with it (a point under several
    starts: the plainest). ``robust`` counts a point's whole neighbours on its own file's grid."""
    if name not in _MAPS:
        by: dict = {}
        for nm in (name, *ACCENT_MAPS, *TOP_MAPS):
            f = osp.OUT / f"{nm}.json"
            if not f.exists():
                continue
            rows = [r for r in json.loads(f.read_text(encoding="utf-8"))["rows"] if "error" not in r
                    and abs(r["lip_mm"] - osp.LIP_X_MM) < 1e-9 and not r.get("draw", 0)]  # fmt: skip
            bi = {b: k for k, b in enumerate(sorted({r["pm_pa"] for r in rows}))}
            fi = {v: k for k, v in enumerate(sorted({r["force_n"] for r in rows}))}
            whole = {
                (r["note"], r["variant"], fi[r["force_n"]], bi[r["pm_pa"]])
                for r in rows
                if r.get("whole")
            }
            for r in rows:
                if not r.get("whole") or r.get("cents") is None or abs(r["cents"]) > CENTS:
                    continue
                acc = float(r["start"][4]) if len(r.get("start", ())) > 4 else 0.0
                i, j = fi[r["force_n"]], bi[r["pm_pa"]]
                rob = sum((r["note"], r["variant"], i + a, j + b) in whole
                          for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)  # fmt: skip
                key = (r["variant"], r["force_n"], r["pm_pa"])
                old = by.setdefault(r["note"], {}).get(key)
                if old is None or abs(acc) < abs(old["accent"]):
                    by[r["note"]][key] = {
                        "force_n": r["force_n"], "pm_pa": r["pm_pa"], "variant": r["variant"],
                        "pad_mm": float(lf.parse(r["variant"])["pad"][0]), "level_db": r["level_db"],
                        "cents": r["cents"], "accent": acc, "robust": rob}  # fmt: skip
        _MAPS[name] = {"notes": {n: list(d.values()) for n, d in by.items()}}
    return _MAPS[name]


def _knot_key(note: str, q: dict) -> str:
    return f"{note}|{q['pad_mm']:g}|{q['force_n']:g}|{q['pm_pa']:g}|{q['accent']:g}"


def practice() -> dict:
    f = OUT / f"{PRACTICE}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _breath_step(a_pa: float, b_pa: float) -> bool:
    """One step of the maps' breath grid (0.5 kPa to 5 kPa, 1 kPa above)."""
    return abs(a_pa - b_pa) <= (500.0 if max(a_pa, b_pa) <= 5000.0 else 1000.0) + 1e-6


def law(note: str, name: str = MAP) -> dict | None:
    """A note's practised path, soft to loud: a chain of the map's whole, in-tune points, each a
    neighbour of the last (FORCE_STEP_N, one breath step) and KNOT_DB to STEP_MAX_DB louder, at
    one place of the pad (see HOME_KEEP_DB), built from the most robust points that give
    RANGE_OK_DB. Of a place's chains: the widest (to RANGE_MAX_DB), then the loudest end, then the
    best in tune. Its soft end is cut to RANGE_MAX_DB."""
    mp = map_of(name)
    home = ost.HOME_PAD_MM.get(note)
    failed = {k for k, v in practice().items() if not v["ok"]} if name == MAP else set()
    best = None

    def rng(lw: dict) -> float:
        return lw["level_db"][-1] - lw["level_db"][0]

    for r_min in ROBUST_TRY:
        pts = sorted((q for q in mp["notes"].get(note, []) if q["robust"] >= r_min and _knot_key(note, q) not in failed),
                     key=lambda q: q["level_db"])  # fmt: skip
        cands = []
        for pad in sorted({q["pad_mm"] for q in pts}):
            lw = _chain(note, [q for q in pts if q["pad_mm"] == pad])
            if lw is not None:
                cands.append((rng(lw), pad == home, lw))
        pick = None
        if cands:
            top = max(c[0] for c in cands)
            at_home = [c for c in cands if c[1] and c[0] >= min(top, RANGE_MAX_DB) - HOME_KEEP_DB]
            pick = at_home[0] if at_home else max(cands, key=lambda c: c[0])
        if pick is None or pick[0] < RANGE_OK_DB:
            lw = _chain(note, pts)  # the pad moving along the path
            if lw is not None and (pick is None or rng(lw) > pick[0] + HOME_KEEP_DB):
                pick = (rng(lw), False, lw)
        if pick is None:
            continue
        pick[2]["robust_min"] = r_min
        if pick[0] >= RANGE_OK_DB:
            return pick[2]
        if best is None or pick[0] > best[0]:
            best = pick
    return None if best is None else best[2]


def _chain(note: str, pts: list[dict]) -> dict | None:
    if len(pts) < 2:
        return None
    n = len(pts)

    def edge(a: dict, b: dict) -> bool:
        return (KNOT_DB <= b["level_db"] - a["level_db"] <= STEP_MAX_DB
                and abs(a["force_n"] - b["force_n"]) <= FORCE_STEP_N + 1e-9
                and _breath_step(a["pm_pa"], b["pm_pa"])
                and abs(a["pad_mm"] - b["pad_mm"]) <= PAD_STEP_MM + 1e-9)  # fmt: skip

    best = None
    for s0 in range(n):
        cost = {s0: (0, abs(pts[s0]["cents"]), [s0])}  # node: (pad moves, cents summed, chain)
        for j in range(s0 + 1, n):
            for i, (mv, cs, ch) in list(cost.items()):
                if i < j and edge(pts[i], pts[j]):
                    c = (
                        mv + (pts[i]["pad_mm"] != pts[j]["pad_mm"]),
                        cs + abs(pts[j]["cents"]),
                        ch + [j],
                    )
                    if j not in cost or c[:2] < cost[j][:2]:
                        cost[j] = c
        for e, (mv, cs, ch) in cost.items():
            if e == s0:
                continue
            rng = pts[e]["level_db"] - pts[s0]["level_db"]
            score = (
                round(min(rng, RANGE_MAX_DB) * 2),
                round(pts[e]["level_db"] / 2),
                -mv,
                -cs / len(ch),
            )
            if best is None or score > best[0]:
                best = (score, ch)
    if best is None:
        return None
    ch = [pts[k] for k in best[1]]
    while len(ch) > 2 and ch[-1]["level_db"] - ch[1]["level_db"] >= RANGE_MAX_DB:
        ch = ch[1:]
    return {"note": note, "level_db": [q["level_db"] for q in ch], "force_n": [q["force_n"] for q in ch],
            "pm_pa": [q["pm_pa"] for q in ch], "pad_mm": [q["pad_mm"] for q in ch],
            "cents": [q["cents"] for q in ch], "accent": [q["accent"] for q in ch],
            "robust": [q["robust"] for q in ch]}  # fmt: skip


def at(lw: dict, dyn: float) -> tuple[float, float, float]:
    """The lip force (N), the breath (Pa) and the pad's place (mm) at a dynamic 0 (the path's soft
    end) .. 1 (its loud end), linear in the level between the knots."""
    lv = np.asarray(lw["level_db"])
    x = lv[0] + float(np.clip(dyn, 0.0, 1.0)) * (lv[-1] - lv[0])
    return (float(np.interp(x, lv, lw["force_n"])), float(np.interp(x, lv, lw["pm_pa"])),
            float(np.interp(x, lv, lw["pad_mm"])))  # fmt: skip


_SCALE: dict = {}


def level_scale(name: str = MAP) -> tuple[float, float]:
    """The player's dynamic 0..1 as a level (dB), the same for every note: the medians of the
    paths' soft and loud ends."""
    if name not in _SCALE:
        laws = [lw for lw in (law(ob.name_of(m), name) for m in ob.NOTES) if lw is not None]
        _SCALE[name] = (float(np.median([lw["level_db"][0] for lw in laws])),
                        float(np.median([lw["level_db"][-1] for lw in laws])))  # fmt: skip
    return _SCALE[name]


def frac(lw: dict, dyn) -> np.ndarray | float:
    """A dynamic on the common scale as the share of this note's path (clipped to its ends: a
    note cannot play softer or louder than its path)."""
    lo, hi = level_scale()
    lv = lw["level_db"]
    x = lo + np.clip(dyn, 0.0, 1.0) * (hi - lo)
    return np.clip((x - lv[0]) / (lv[-1] - lv[0]), 0.0, 1.0)


def knot(lw: dict, dyn: float) -> tuple[float, tuple[float, float, float], float]:
    """Where a tongued note at ``dyn`` starts: the path's knot nearest in level. Returns the
    knot's dynamic, its embouchure and its accent."""
    lv = np.asarray(lw["level_db"])
    k = int(np.argmin(np.abs(lv - (lv[0] + float(np.clip(dyn, 0.0, 1.0)) * (lv[-1] - lv[0])))))
    return (float((lv[k] - lv[0]) / (lv[-1] - lv[0])),
            (lw["force_n"][k], lw["pm_pa"][k], lw["pad_mm"][k]), lw["accent"][k])  # fmt: skip


def _practise_job(a: tuple) -> tuple[str, dict]:
    key, note, f, pm, x, acc, tube = a
    spec = {"name": key, "notes": [(note, 0.0)], "dur_s": PRACTICE_S, "tube": tube, "variant": PAD_LEN,
            "pad": [(0.0, x)], "lip": [(0.0, f)],
            "breath": breath_start(pm * (1 + acc)) + _accented(pm, acc, osp.TONGUE_AT_S)}  # fmt: skip
    r = take(spec)
    fr = frames(r)
    m = (fr["t"] >= 0.15) & (fr["t"] <= PRACTICE_S - 0.05)
    lab = [lb for lb, k in zip(fr["label"], m, strict=True) if k]
    ok_f = m & np.isfinite(fr["f0"])
    hz = 440.0 * 2 ** ((ob.midi_of(note) - 69) / 12)
    c = float(np.median(1200 * np.log2(fr["f0"][ok_f] / hz))) if ok_f.any() else None
    share = lab.count("note") / max(len(lab), 1)
    return key, {"ok": bool(share >= PRACTICE_SHARE and c is not None and abs(c) <= CENTS),
                 "share": share, "cents": c, "level_db": float(np.median(fr["level_db"][m]))}  # fmt: skip


def practise(jobs: int, tube: str = TUBE, rounds: int = 6) -> None:
    for k in range(rounds):
        done = practice()
        todo = []
        for m in ob.NOTES:
            note = ob.name_of(m)
            lw = law(note)
            if lw is None:
                continue
            for f, pm, x, acc in zip(
                lw["force_n"], lw["pm_pa"], lw["pad_mm"], lw["accent"], strict=True
            ):
                key = _knot_key(note, {"pad_mm": x, "force_n": f, "pm_pa": pm, "accent": acc})
                if key not in done:
                    todo.append((key, note, f, pm, x, acc, tube))
        if not todo:
            print(f"round {k}: every knot of every path has held")
            break
        with ProcessPoolExecutor(jobs) as ex:
            res = dict(ex.map(_practise_job, todo))
        done |= res
        (OUT / f"{PRACTICE}.json").write_text(
            json.dumps(done, indent=1), encoding="utf-8", newline="\n"
        )
        _SCALE.clear()
        bad = [
            f"{key} ({'-' if v['cents'] is None else format(v['cents'], '+.0f')} c, {v['share']:.2f})"
            for key, v in res.items()
            if not v["ok"]
        ]
        print(
            f"round {k}: {len(todo)} knots played, {len(todo) - len(bad)} held; dropped: {'; '.join(bad) or 'none'}",
            flush=True,
        )


def _pad_of(pad: list[tuple[float, float]]) -> tuple[str, list | None]:
    """A take's pad: fixed (that place's own build, no track) or moving (PAD_LEN on a track)."""
    places = {round(v, 6) for _, v in pad}
    if len(places) == 1:
        a = places.pop()
        return f"pad{a:g}-{a + 4:g}_c1.4e5", None
    return PAD_LEN, pad


# ---- takes on the paths -----------------------------------------------------------------------

SWELL_T = (
    0.0,
    0.5,
    1.0,
    1.4,
    3.0,
    3.4,
    5.0,
    5.5,
)  # s: start, down, hold soft, up, hold, down, hold
SWELL_DYN = (0.4, 0.4, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)


def _accented(p_pa: float, acc: float, t_rel_s: float) -> list[tuple[float, float]]:
    """The breath after an accented release: held to the release, down to the note's over ACCENT_S."""
    return [(t_rel_s, p_pa * (1 + acc)), (t_rel_s + osp.ACCENT_S, p_pa)] if acc else []


def swell_spec(note: str, tube: str = TUBE, draw: int = 0) -> dict | None:
    """A messa di voce along the note's path: started on the knot nearest the middle, down to the
    soft end, up to the loud end and back."""
    lw = law(note)
    if lw is None:
        return None
    d0, (_, p0, _), acc = knot(lw, SWELL_DYN[0])  # (a swell runs over the note's own path)
    dyns = (d0, d0) + SWELL_DYN[2:]
    ts = np.arange(0.0, SWELL_T[-1] + 1e-9, 0.05)
    dyn = np.interp(ts, SWELL_T, dyns)
    emb = [at(lw, d) for d in dyn]
    start = breath_start(p0 * (1 + acc)) + _accented(p0, acc, osp.TONGUE_AT_S)
    variant, pad = _pad_of([(float(t), e[2]) for t, e in zip(ts, emb, strict=True)])
    return {"name": f"swell_{note.replace('#', 's')}", "notes": [(note, 0.0)], "dur_s": SWELL_T[-1],
            "tube": tube, "variant": variant, "draw": draw, "pad": pad,
            "lip": [(float(t), e[0]) for t, e in zip(ts, emb, strict=True)],
            "breath": start + [(float(t), e[1]) for t, e in zip(ts, emb, strict=True) if t > start[-1][0] + 0.01],
            "items": [(note, SWELL_T[-1], None, "t")], "dyn_track": (SWELL_T, dyns)}  # fmt: skip


def phrase_spec(name: str, items: list[tuple], tube: str = TUBE, draw: int = 0,
                start: str = "tongue", rise_s: float = osp.BREATH_ON_S) -> dict | None:  # fmt: skip
    """A phrase on the paths. ``items``: [(note, seconds, dynamic 0..1, articulation)], the
    articulation "t" tongued, "s" slurred from the note before, "." tongued and stopped by the
    tongue half-way (staccato). A tongued note starts on its path's knot nearest its dynamic
    (a mapped start, with the knot's accent) and is moved to the dynamic along the path; short
    and stopped notes stay on the knot. The first note starts tongued (``start`` "breath": the
    breath alone, risen over ``rise_s``, no accent). The breath holds through the tongue's stops
    and lets go at the end. The pad's place moves where the notes' places differ."""
    laws = [law(nm) for nm, _, _, _ in items]
    if any(lw is None for lw in laws):
        return None
    touch = osp.TONGUE_TOUCH
    notes, lip, breath, pad, tongue = [], [], [], [], []
    t = 0.0
    last = None  # the embouchure the note before ends on
    stopped = False  # the tongue is on the reed from a staccato's stop
    for k, (nm, dur, d, art) in enumerate(items):
        lw = laws[k]
        d = float(frac(lw, d))  # the common scale's dynamic on this note's path
        tongued = k == 0 or art in "t."
        if tongued:
            dk, (f, p, x), acc = knot(lw, d)
            if k == 0 and start != "tongue":
                acc = 0.0
        else:
            dk, (f, p, x), acc = d, at(lw, d), 0.0
        if k == 0:
            notes.append((nm, 0.0))
            lip.append((0.0, f))
            pad.append((0.0, x))
            breath += breath_start(p * (1 + acc), 0.0, rise_s)
            tongue += tongued_start() if start == "tongue" else [(0.0, 0.0)]
            t_rel = osp.TONGUE_AT_S
        else:
            notes.append((nm, t))
            # a slur moves with the fingers; a tongued note's embouchure is set under the tongue
            ta, tb = (t - 0.02, t) if tongued else (t - MOVE_S / 2, t + MOVE_S / 2)
            lip += [(ta, last[0]), (tb, f)]
            breath += [(ta, last[1]), (tb, p * (1 + acc))]
            pad += (
                [(ta, last[2]), (tb, x)]
                if tongued
                else [(t - PAD_MOVE_S / 2, last[2]), (t + PAD_MOVE_S / 2, x)]
            )
            t_rel = t + 0.002
            if tongued:
                if not stopped:
                    tongue += [(t - TOUCH_S - STOP_ON_S, 0.0), (t - TOUCH_S, touch)]
                tongue += [(t_rel, touch), (t_rel + osp.TONGUE_MOVE_S, 0.0)]
            stopped = False
        breath += _accented(p, acc, t_rel)
        last = (f, p, x)
        if tongued and abs(dk - d) > 1e-6 and dur >= PLACE_MIN_S and art != ".":
            for u in np.linspace(0.0, 1.0, 7)[1:]:  # moved to its dynamic along the path
                last = at(lw, dk + u * (d - dk))
                tu = t + PLACE_AT_S + u * PLACE_S
                lip.append((tu, last[0]))
                breath.append((tu, last[1]))
                pad.append((tu, last[2]))
        if art == ".":
            ts = t + max(0.5 * dur, min(dur, 0.06))
            tongue += [(ts, 0.0), (ts + STOP_ON_S, touch)]
            stopped = True
        t += dur
    breath += [(t, last[1]), (t + 0.08, 0.0)]
    if stopped:
        tongue += [(t + 0.1, touch)]
    variant, pad_track = _pad_of(pad)
    return {"name": name, "notes": notes, "dur_s": t + 0.15, "tube": tube, "variant": variant,
            "draw": draw, "lip": lip, "breath": breath, "tongue": tongue, "pad": pad_track,
            "items": items}  # fmt: skip


def judge(r: dict, items: list[tuple]) -> list[dict]:
    """Per note of a take: the cents (median over its frames from 60 ms in, to its end or its
    stop), the share of its frames that are the note, its level."""
    fr = frames(r)
    rows = []
    t = 0.0
    for nm, dur, dyn, art in items:
        t1 = t + (max(0.5 * dur, min(dur, 0.06)) if art == "." else dur) - 0.02
        m = (fr["t"] >= t + 0.06) & (fr["t"] <= t1)
        lab = [lb for lb, k in zip(fr["label"], m, strict=True) if k]
        hz = 440.0 * 2 ** ((ob.midi_of(nm) - 69) / 12)
        ok = m & np.isfinite(fr["f0"])
        rows.append({"note": nm, "t_s": t, "dyn": dyn, "art": art,
                     "cents": float(np.median(1200 * np.log2(fr["f0"][ok] / hz))) if ok.any() else None,
                     "share": lab.count("note") / max(len(lab), 1),
                     "level_db": float(np.median(fr["level_db"][m])) if m.any() else None})  # fmt: skip
        t += dur
    return rows


def edges_db(x: np.ndarray, items: list[tuple], t0_s: float = 0.0) -> list[float]:
    """A click measure at each note change: the peak of the sound above 4 kHz within -20..+40 ms
    of the change over that band's rms inside the note that follows (dB). A steady oboe tone's own
    crest there is ~10-15 dB; a finger or tongue click stands above it."""
    from scipy import signal

    fs = common.FS
    y = signal.sosfilt(
        signal.butter(4, 4000 / (fs / 2), "high", output="sos"), np.asarray(x, float)
    )
    out, t = [], t0_s
    for k, (_, dur, _, _) in enumerate(items):
        if k:
            a, b = int((t - 0.02) * fs), int((t + 0.04) * fs)
            m0, m1 = int((t + min(0.1, 0.4 * dur)) * fs), int((t + 0.9 * dur) * fs)
            ref = float(np.sqrt(np.mean(y[m0:m1] ** 2))) + 1e-12
            out.append(float(20 * math.log10(float(np.max(np.abs(y[a:b]))) / ref + 1e-12)))
        t += dur
    return out


def today(items: list[tuple], seed: int = 1) -> np.ndarray:
    """The same phrase on today's oboe (the main oboe, the lumped reed, its own player): the
    dynamic as the velocity, a tongued note's key up 30 ms before it, a slur's fingers overlapping."""
    geo = od.main_oboe()
    ev, t = [], 0.1
    for k, (nm, dur, dyn, art) in enumerate(items):
        m = ob.midi_of(nm)
        nxt = items[k + 1][3] if k + 1 < len(items) else None
        off = t + dur + (OVERLAP_S if nxt == "s" else (-0.03 if nxt else 0.0))
        if art == ".":
            off = t + max(0.5 * dur, min(dur, 0.06))
        ev += [air.Event(t, m, True, 0.5 if dyn is None else float(dyn)), air.Event(off, m, False)]
        t += dur
    ev.sort(key=lambda e: (e.t_s, e.on))
    out = od.simulate(geo, od.perform(geo, ev, t + 0.3, seed))
    return osp.to48(np.asarray(out["radiated"], float))


PHRASES = {
    # name: [(note, seconds, dynamic, articulation)]
    "scale_slurred": [(n, 0.32, 0.55, "s") for n in ("D4", "E4", "F#4", "G4", "A4", "B4", "C#5", "D5")] + [("D5", 0.5, 0.55, "s")],
    "scale_tongued": [(n, 0.32, 0.55, "t") for n in ("D4", "E4", "F#4", "G4", "A4", "B4", "C#5", "D5")] + [("D5", 0.5, 0.55, "s")],
    "staccato": [("A4", 0.22, 0.6, "."), ("A4", 0.22, 0.6, "."), ("A4", 0.22, 0.6, "."), ("A4", 0.22, 0.6, "."),
                 ("D5", 0.22, 0.6, "."), ("D5", 0.22, 0.6, "."), ("F#4", 0.22, 0.6, "."), ("A4", 0.7, 0.6, "t")],
    "arpeggio": [("D4", 0.4, 0.55, "s"), ("A4", 0.4, 0.55, "s"), ("D5", 0.4, 0.55, "s"), ("F#5", 0.4, 0.55, "s"),
                 ("A5", 0.6, 0.55, "s"), ("F#5", 0.4, 0.55, "s"), ("D5", 0.4, 0.55, "s"), ("A4", 0.4, 0.55, "s"), ("D4", 0.8, 0.55, "s")],
    "low_notes": [("A#3", 0.8, 0.5, "t"), ("C4", 0.8, 0.5, "t"), ("D4", 0.8, 0.5, "t"), ("C4", 0.8, 0.5, "s"), ("A#3", 1.0, 0.5, "s")],
    "soft_phrase": [("G4", 0.5, 0.08, "s"), ("A4", 0.5, 0.08, "s"), ("B4", 0.5, 0.08, "s"), ("C5", 0.5, 0.08, "s"), ("B4", 0.5, 0.08, "s"), ("G4", 0.9, 0.08, "s")],
    "loud_phrase": [("G4", 0.5, 0.95, "s"), ("A4", 0.5, 0.95, "s"), ("B4", 0.5, 0.95, "s"), ("C5", 0.5, 0.95, "s"), ("B4", 0.5, 0.95, "s"), ("G4", 0.9, 0.95, "s")],
    "high_notes": [("E5", 0.5, 0.6, "t"), ("G5", 0.5, 0.6, "s"), ("A5", 0.5, 0.6, "s"), ("B5", 0.5, 0.6, "s"), ("A5", 0.5, 0.6, "s"), ("E5", 0.8, 0.6, "s")],
}  # fmt: skip
for _n in ("C4", "D4", "A4", "E5", "A5"):  # a note tongued at three dynamics, both instruments
    PHRASES[f"dyn_{_n}"] = [(_n, 1.2, 0.0, "t"), (_n, 1.2, 0.5, "t"), (_n, 1.2, 1.0, "t")]
for _m in ob.NOTES:  # every note tongued at five dynamics along its path (the paths' check)
    PHRASES[f"dyn5_{ob.name_of(_m)}"] = [
        (ob.name_of(_m), 0.8, d, "t") for d in (0.0, 0.25, 0.5, 0.75, 1.0)
    ]
for _n in ("D4", "A4", "E5"):  # one note, three starts: the tongue, the breath alone fast and slow
    PHRASES[f"start_{_n}"] = [(_n, 1.2, 0.5, "t")]
STARTS = (("_tongue", {"start": "tongue"}), ("_breath40", {"start": "breath", "rise_s": 0.04}),
          ("_breath150", {"start": "breath", "rise_s": 0.15}))  # fmt: skip
SWELL_NOTES = ("C4", "D4", "A4", "E5", "A5")


def _listen_job(args: tuple) -> dict:
    kind, name, tube, draw, sub, opts = args
    import soundfile as sf

    from tutti.woodwind import describe

    d = OUT / sub
    d.mkdir(parents=True, exist_ok=True)
    if kind == "today":
        x = today(PHRASES[name])
        ed = edges_db(x, PHRASES[name], 0.1)
        x = x * common.loudness_gain(x)
        sf.write(d / f"{name}_today.wav", x.astype(np.float32), common.FS)
        return {"kind": kind, "name": name, "wav": f"{name}_today.wav", "edges_db": ed}
    if kind == "swell":
        spec = swell_spec(opts["note"], tube, draw)
    else:
        spec = phrase_spec(
            name,
            PHRASES[name],
            tube,
            draw,
            opts.get("start", "tongue"),
            opts.get("rise_s", osp.BREATH_ON_S),
        )
    if spec is None:
        return {"kind": kind, "name": name, "error": "a note has no path"}
    r = take(spec)
    x = np.asarray(r["radiated"], float)
    row = {
        "kind": kind,
        "name": spec["name"],
        "draw": draw,
        "elapsed_s": r["elapsed_s"],
        "variant": spec["variant"],
        "pad_moves": spec["pad"] is not None,
    }
    if kind == "swell":
        fr = frames(r)
        ok = np.isfinite(fr["f0"]) & (fr["t"] > 0.2)
        hz = 440.0 * 2 ** ((ob.midi_of(opts["note"]) - 69) / 12)
        c = 1200 * np.log2(fr["f0"][ok] / hz)
        lab = [lb for lb, t in zip(fr["label"], fr["t"], strict=True) if t > 0.2]
        lv = fr["level_db"][fr["t"] > 0.2]
        row |= {"share": lab.count("note") / max(len(lab), 1), "cents_median": float(np.median(c)) if c.size else None,
                "cents_lo": float(np.percentile(c, 5)) if c.size else None, "cents_hi": float(np.percentile(c, 95)) if c.size else None,
                "range_db": float(np.percentile(lv, 97) - np.percentile(lv, 3))}  # fmt: skip
    else:
        row["notes"] = judge(r, spec["items"])
        row["edges_db"] = edges_db(x, spec["items"])
    try:
        m0 = ob.midi_of(spec["notes"][0][0])
        row["screen"] = describe.sentence(
            describe.describe(
                x,
                common.FS,
                m0,
                0.0,
                min(spec["notes"][1][1] if len(spec["notes"]) > 1 else r["dur_s"], r["dur_s"])
                - 0.02,
            )
        )
    except Exception as exc:  # noqa: BLE001 (the screen is a reading)
        row["screen"] = repr(exc)
    peak = float(np.max(np.abs(x[: int(0.06 * common.FS)]))) / (
        float(np.std(x[int(0.2 * common.FS) :])) + 1e-12
    )
    row["start_peak_re_rms"] = peak
    x = x * common.loudness_gain(x)
    wav = f"{spec['name']}{'' if not draw else f'_d{draw}'}{opts.get('tag', '')}.wav"
    sf.write(d / wav, x.astype(np.float32), common.FS)
    row["wav"] = wav
    return row


def _edges(r: dict) -> str:
    ed = r.get("edges_db") or []
    return (
        f"; note changes' click measure median {np.median(ed):.0f} dB, worst {max(ed):.0f} dB"
        if ed
        else ""
    )


def listen(
    sub: str,
    names: list[str],
    swells: list[str],
    draws: int,
    jobs: int,
    tube: str = TUBE,
    with_today: bool = True,
) -> None:
    jobs_ = []
    for nm in swells:
        for k in range(draws):
            jobs_.append(("swell", f"swell_{nm}", tube, k, sub, {"note": nm}))
    for nm in names:
        if nm.startswith("start_"):
            jobs_ += [("phrase", nm, tube, 0, sub, {"tag": tag} | o) for tag, o in STARTS]
            continue
        for k in range(draws):
            jobs_.append(("phrase", nm, tube, k, sub, {}))
        if with_today:
            jobs_.append(("today", nm, tube, 0, sub, {}))
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_listen_job, jobs_))
    out = [
        f"The oboe's deep reed on the tube {tube} (oboe_shell_live.py listen); every file at -20 LUFS.",
        "",
    ]
    for r in rows:
        if "error" in r:
            out.append(f"{r['name']}: {r['error']}")
        elif r["kind"] == "today":
            out.append(
                f"{r['wav']}: the same phrase on today's oboe (the lumped reed, its own player){_edges(r)}"
            )
        elif r["kind"] == "swell":
            out.append(f"{r['wav']}: {'the pad moving' if r['pad_moves'] else r['variant']}; whole-note share {r['share']:.2f}, cents median {r['cents_median']:+.0f} "
                       f"(5-95 %: {r['cents_lo']:+.0f}..{r['cents_hi']:+.0f}), range {r['range_db']:.1f} dB, start peak {r['start_peak_re_rms']:.1f} x rms; {r['screen']}")  # fmt: skip
        else:
            per = " ".join(
                f"{n['note']}{n['art']}:{'-' if n['cents'] is None else format(n['cents'], '+.0f')}c/{n['share']:.2f}"
                for n in r["notes"]
            )
            bad = sum(
                1
                for n in r["notes"]
                if n["cents"] is None or abs(n["cents"]) > 15 or n["share"] < 0.8
            )
            out.append(
                f"{r['wav']}: {len(r['notes']) - bad} of {len(r['notes'])} notes on pitch (15 c, 0.8 of the frames), start peak {r['start_peak_re_rms']:.1f} x rms; {per}{_edges(r)}; {r['elapsed_s']:.0f} s"
            )
    text = "\n".join(out) + "\n"
    print(text)
    (OUT / sub / "README.txt").write_text(text, encoding="utf-8", newline="\n")
    (OUT / sub / "rows.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("table", "static", "check", "paths", "practise", "listen"))
    ap.add_argument("--names", nargs="*", default=[n for n in PHRASES if not n.startswith("dyn5_")])
    ap.add_argument("--swells", nargs="*", default=list(SWELL_NOTES))
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--out", default="listen")
    ap.add_argument("--tube", default=TUBE)
    ap.add_argument("--no-today", action="store_true")
    ap.add_argument("--notes", nargs="+", default=["D4", "A4", "E5"])
    ap.add_argument("--lip", type=float, default=osp.LIP_X_MM)
    ap.add_argument(
        "--lines", default="lines_ds-b3", help="check: the lines whose points are played"
    )
    ap.add_argument("--map", default=MAP, help="paths: the map the paths are read from")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "table":
        for f, row in sorted(press_table(a.lip, a.jobs).items(), key=lambda kv: float(kv[0])):
            print(
                f"{f} N: lip height {row['z_m'] * 1e6:8.1f} um, rest slit {row['area_m2'] * 1e6:.3f} mm2"
            )
    elif a.cmd == "static":
        static(a.lip)
    elif a.cmd == "paths":
        rngs: list = []
        for m in ob.NOTES:
            lw = law(ob.name_of(m), a.map)
            if lw is None:
                print(f"{ob.name_of(m):4s} no path")
                rngs.append(None)
                continue
            knots = " ".join(f"{x:g}mm/{f:.1f}N/{p / 1e3:.1f}k{'' if not ac else format(ac, '+g')}({c:+.0f}c,{lv:.0f})" for x, f, p, ac, c, lv in
                             zip(lw["pad_mm"], lw["force_n"], lw["pm_pa"], lw["accent"], lw["cents"], lw["level_db"], strict=True))  # fmt: skip
            rngs.append(lw["level_db"][-1] - lw["level_db"][0])
            print(f"{ob.name_of(m):4s} {rngs[-1]:5.1f} dB, robust >= {lw['robust_min']} | {knots}")
        got = [r for r in rngs if r is not None]
        print(
            f"{len(got)} of {len(rngs)} notes have a path; the range's median {np.median(got):.1f} dB ({min(got):.1f}-{max(got):.1f})"
        )
    elif a.cmd == "practise":
        practise(a.jobs, a.tube)
    elif a.cmd == "listen":
        listen(a.out, a.names, a.swells, a.draws, a.jobs, a.tube, not a.no_today)
    else:
        check(a.notes, a.jobs, a.lines)


if __name__ == "__main__":
    main()
