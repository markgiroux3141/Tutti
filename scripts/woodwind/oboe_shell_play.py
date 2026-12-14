# ruff: noqa: E501  (the tables' prints)
"""The oboe's deep reed on the oboe's tube (docs/woodwind/OBOE_DEEP_REED_PLAN.md): the bassoon's
shell reed with the lip's pad (LEDGER B-195 on), carried over.

- the blades: ``oboe_reed_shell``'s, fitted to Almeida 2007's measured reed (d1.json);
- the embouchure: two lips, one on each blade at the same place (an oboist's lips are alike on
  both blades), each a cylinder over a cushion (``reed_shell.Lip``), pressed until its force at
  rest is ``force_n`` (per lip);
- the lip's tissue: ``bassoon_lip_follow.TissueReed``'s viscous pad on both blades (Gazengel et
  al. 2007's lip damping per area, 1.4e5 Pa s/m, as on the bassoon), named as there:
  ``pad<a>-<b>_c<Pa s/m>`` (mm from the tip), ``bare``;
- the tube: the main oboe's (``oboe_design.main_oboe``: bore, holes, fingerings), the flow law
  ``double_reed``'s (Bernoulli at the slit, the staple's recovery), the loop
  ``tutti.woodwind.depth.shell_rust`` (Rust).

Nothing in the instrument changes: the lumped reed stays the oboe's.

    uv run python scripts/woodwind/oboe_shell_play.py press            # lip force -> rest slit
    uv run python scripts/woodwind/oboe_shell_play.py one A4 --force 0.6 --breath 4 \
        --variant pad1.5-5.5_c1.4e5 [--lip 5] [--dur 1.0] [--wav]
    uv run python scripts/woodwind/oboe_shell_play.py grid --notes A4 D4 --forces 0.4 0.6 \
        --breaths 3 4 5 --variants bare pad1.5-5.5_c1.4e5 [--out grid1] [--jobs 8] [--draws 1]

Writes reports/woodwind/oboe/deep_reed/ (press.json, <out>.json, <out>/<note>/*.wav at -20
LUFS); built reeds in cache/woodwind/oboe_shell_reed/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pickle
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

import bassoon_lip_follow as lf  # noqa: E402  (TissueReed: the pad)
import oboe_reed_shell as ors  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, audit, describe  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402
from tutti.woodwind.depth import shell_rust  # noqa: E402
from tutti.woodwind.depth.reed_shell import Lip  # noqa: E402
from tutti.woodwind.depth.shell_reed import ShellReed  # noqa: E402

OUT = ors.OUT
CACHE = ROOT / "cache/woodwind/oboe_shell_reed"
FS = air.FS_SIM
GRID = (27, 15)
SCRAPE = "short"
# The lip: a cylinder across the blade over a cushion. Its radius (a lip rolled over the teeth)
# is provisional: model knowledge; the cushion is Gazengel et al. 2007 Table 1's medium lip
# (55 um/N) over a contact ~7 mm x 4 mm: 1 / (55e-6 x 28e-6) = 6.5e8 Pa/m, rounded.
LIP_R_M = 5e-3
LIP_K_PA_M = 5e8
LIP_X_MM = 5.0  # the lips' line from the tip (provisional: model knowledge; a dial)
ETA = 0.05  # the wet cane's loss factor (provisional: model knowledge, tan delta 0.02-0.06)
# The reed's steps per tube step. At 2 (the bassoon's, LEDGER B-169) the reed held shut by the
# tongue rings up with the pad at 5-9 mm (the mouthpiece to MPa before the note: a blast that
# kick-started the map's points); 4 and 8 agree, and held notes are the same at 2 and 4 (O-165).
SUBSTEPS = 4
K_CONTACT = 1e6  # the bassoon's converged contact (bassoon_shell_onset.SEAM)
# Modes above this follow without inertia. The blade's 17.6 kHz mode runs away in the loop (the
# flow answers one tube step late, 66 deg at that frequency: every point "lost", 8-16 kHz, the slit
# 3-200 x its rest); 12 and 14 kHz agree to the cent and the level, 9 kHz drops the 11.2 / 11.8 kHz
# pair and moves the pitch up to 19 c; substeps 2 / 4 / 8 agree within 1.5 c (O-159).
QS_HZ = 1.4e4
TONGUE_N = 1.0  # the tongue's force on the tip row at tongue = 1 (the build's scale)
# The tongue's touch (x TONGUE_N). provisional: model knowledge (a light touch); it shuts the slit
# from 2 N per lip up (0.4 N leaves 0.14 mm^2 of 1.59 at 1.6 N). A 1 N step at t = 0 kicked the
# reed (the radiated start 400 x the note's level, runaways on the one-way lip) and started notes
# a gentle start leaves silent (O-164).
TONGUE_TOUCH = 0.4
TONGUE_ON_S = 0.008  # the tongue is laid on the reed over this, before the breath
BREATH_AT_S = 0.010  # the breath starts here
PAD = (
    "pad1.5-5.5_c1.4e5"  # the bassoon's pad (3-11 mm, 8 mm long) at the oboe's scale: a first guess
)
BREATH_ON_S = 0.02
TONGUE_AT_S = 0.035  # the tongue lets go (the breath is up at BREATH_AT_S + BREATH_ON_S)
ACCENT_S = 0.06  # an accent: the breath behind the tongue comes down to the note's over this
TONGUE_MOVE_S = 0.004
BODY_S = 0.4  # the sustain is judged from here
NUDGE = 1e-13  # a draw: the breath x (1 + k NUDGE) (LEDGER B-215)
GROW_DB = 1.5  # a whole note's level holds this well between the sustain's halves


def fitted() -> dict:
    rows = json.loads((OUT / "d1.json").read_text(encoding="utf-8"))["rows"]
    return next(
        r for r in rows if r["scrape"] == SCRAPE and r["grid"] == list(GRID) and not r["kw"]
    )


def the_blade():
    r = fitted()
    return ors.blade(r["e_long_gpa"] * 1e9, r["a_tip_mm"] * 1e-3, SCRAPE)


def blade_key() -> str:
    r = fitted()
    head = [r["e_long_gpa"], r["a_tip_mm"], SCRAPE, list(GRID), ors.SCRAPES[SCRAPE], ors.LENGTH_M,
            ors.TIP_W_M, ors.TIE_W_M, ors.CANE_E_RATIO, ors.CANE_RHO, ors.EDGE_SHARE,
            ob.CHANNEL_MM, ob.CHANNEL_MM2]  # fmt: skip
    return hashlib.sha256(
        json.dumps(head).encode() + (ROOT / "tutti/woodwind/depth/reed_shell.py").read_bytes()
    ).hexdigest()[:16]


def lips_at(x_l_m: float, z: float, k_lip: float = LIP_K_PA_M) -> list:
    return [(Lip(x_l_m, LIP_R_M, k_lip, 1), z), (Lip(x_l_m, LIP_R_M, k_lip, -1), z)]


def set_force(pair, x_l_m: float, force_n: float, k_lip: float = LIP_K_PA_M) -> tuple[float, dict]:
    """The lips' height whose force at rest (no breath) is ``force_n`` on each blade: (z, the
    rest state). A bracket on the press's depth, then the false position with bisection's guard."""
    f0 = np.zeros(pair.sym.ndof)
    z0 = pair.sym.lip_touch(Lip(x_l_m, LIP_R_M, k_lip, 1))

    def at(depth, st=None):
        s = pair.solve(f0, lips_at(x_l_m, z0 - depth, k_lip), st)
        return s, s["lip_n"][0] - force_n

    lo, r_lo, s_lo = 0.0, -force_n, None
    hi = 20e-6
    s_hi, r_hi = at(hi)
    while r_hi < 0:
        lo, r_lo, s_lo = hi, r_hi, s_hi
        hi *= 2
        if hi > 2e-3:
            raise ValueError(f"no lip height gives {force_n} N at {x_l_m * 1e3} mm")
        s_hi, r_hi = at(hi, s_lo)
    s = s_hi
    for k in range(60):
        mid = hi - r_hi * (hi - lo) / (r_hi - r_lo) if k % 3 else 0.5 * (lo + hi)
        s, r = at(mid, s_lo if s_lo is not None else None)
        if abs(r) < 1e-5 * max(force_n, 1e-3):
            return z0 - mid, s
        if r < 0:
            lo, r_lo, s_lo = mid, r, s
        else:
            hi, r_hi = mid, r
    return z0 - mid, s


def build(
    force_n: float, lip_mm: float = LIP_X_MM, var: dict | None = None
) -> tuple[ShellReed, dict]:
    """The reed under two lips at ``lip_mm`` from the tip, each pressing ``force_n`` at rest:
    (the reed, the blade's Gauss points for the pad). Cached."""
    var = var or {}
    k_lip = var.get("k_lip", LIP_K_PA_M)
    head = [round(force_n, 4), round(lip_mm, 4), sorted(var.items()), LIP_R_M, k_lip, ETA,
            SUBSTEPS, K_CONTACT, QS_HZ, TONGUE_N, blade_key()]  # fmt: skip
    key = hashlib.sha256(
        json.dumps(head).encode() + (ROOT / "tutti/woodwind/depth/shell_reed.py").read_bytes()
    ).hexdigest()[:16]
    path = CACHE / f"{key}.pkl"
    gpath = CACHE / f"gauss_{blade_key()}.npz"
    if path.exists() and gpath.exists():
        with path.open("rb") as fh:
            sr = pickle.load(fh)  # noqa: S301 (our own cache)
        with np.load(gpath) as z:
            return sr, {k: z[k] for k in z.files}
    pair = ors.pair(the_blade(), GRID)
    z, st = set_force(pair, lip_mm * 1e-3, force_n, k_lip)
    s = pair.sym
    tip = np.zeros(s.nv, bool)
    tip[s.tip_row] = True
    if np.any(st["act"] & ~tip):
        raise ValueError(f"the blades touch behind the tip at rest ({force_n} N at {lip_mm} mm)")
    sr = ShellReed(pair, lips_at(lip_mm * 1e-3, z, k_lip), 1.0 / FS, eta=var.get("eta", ETA),
                   substeps=var.get("substeps", SUBSTEPS),
                   k_contact_n_m=var.get("k_contact", K_CONTACT),
                   quasi_static_hz=var.get("qs_hz", QS_HZ),
                   tongue_n=var.get("tongue_n", TONGUE_N))  # fmt: skip
    g, bl = s._w_gp, s.blade
    gp = {"idx": g["idx"], "n": g["n"], "wt": g["wt"], "x": g["x"], "y": g["y"],
          "z_out": g["z_out"], "thick": bl.thickness(g["x"], g["y"]),
          "rho": np.array(bl.rho), "length": np.array(bl.length_m)}  # fmt: skip
    CACHE.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        pickle.dump(sr, fh)
    if not gpath.exists():
        np.savez(gpath, **gp)
    return sr, gp


def press(places_mm: list[float]) -> None:
    """Static: the lips pressed in at each place; force per lip against the rest slit."""
    pair = ors.pair(the_blade(), GRID)
    s = pair.sym
    f0 = np.zeros(s.ndof)
    bare = s.slit_area(f0)
    tip = np.zeros(s.nv, bool)
    tip[s.tip_row] = True
    rows = []
    print(f"bare slit {bare * 1e6:.2f} mm^2, the tip's height {2e3 * s.blade.a_tip_m:.3f} mm")
    for x_mm in places_mm:
        z0 = s.lip_touch(Lip(x_mm * 1e-3, LIP_R_M, LIP_K_PA_M, 1))
        st = None
        print(f"lips at {x_mm} mm: press um | force N per lip | slit mm^2 (share) | height mm | "
              "contact mm^2 | touching (tip, behind)")  # fmt: skip
        for depth in np.arange(20e-6, 600e-6, 20e-6):
            st = pair.solve(f0, lips_at(x_mm * 1e-3, z0 - depth), st)
            a = st["slit_area_m2"]
            row = {"x_mm": x_mm, "press_um": depth * 1e6, "force_n": st["lip_n"][0],
                   "slit_mm2": a * 1e6, "h_mm": st["h_m"] * 1e3,
                   "contact_mm2": st["lip_area_m2"][0] * 1e6,
                   "touch_tip": int(np.sum(st["act"] & tip)),
                   "touch_behind": int(np.sum(st["act"] & ~tip))}  # fmt: skip
            rows.append(row)
            print(f"   {row['press_um']:5.0f} | {row['force_n']:6.3f} | {row['slit_mm2']:5.2f} "
                  f"({a / bare:.2f}) | {row['h_mm']:.3f} | {row['contact_mm2']:5.1f} | "
                  f"{row['touch_tip']}, {row['touch_behind']}")  # fmt: skip
            if a < 0.05 * bare:
                break
    (OUT / "press.json").write_text(json.dumps({"bare_mm2": bare * 1e6, "rows": rows}, indent=1),
                                    encoding="utf-8", newline="\n")  # fmt: skip


# --- playing -------------------------------------------------------------------------------


def controls(geo, midi: int, dur_s: float, pm_pa: float, tongued: bool = True,
             touch: float = TONGUE_TOUCH, rise_s: float = BREATH_ON_S,
             move_s: float = TONGUE_MOVE_S, accent: float = 0.0):  # fmt: skip
    """The note's fingering held; the tongue laid on the reed over TONGUE_ON_S (``tongued``; a
    breath start: never there), the breath raised from BREATH_AT_S over ``rise_s`` and held, the
    tongue off from TONGUE_AT_S (or once the breath is up, if that is later)."""
    ev = [air.Event(0.0, midi, True, 2 / 3), air.Event(dur_s, midi, False)]
    ctl = od.perform(geo, ev, dur_s, ideal=True)
    n = ctl.mouth_pa.size
    t = np.arange(n) / FS
    ctl.mouth_pa = pm_pa * 0.5 * (1 - np.cos(math.pi * np.clip((t - BREATH_AT_S) / rise_s, 0, 1)))
    if tongued:
        on = 0.5 * (1 - np.cos(math.pi * np.clip(t / TONGUE_ON_S, 0, 1)))
        t_off = max(TONGUE_AT_S, BREATH_AT_S + rise_s + 0.005)
        off = 0.5 * (1 + np.cos(math.pi * np.clip((t - t_off) / move_s, 0, 1)))
        ctl.tongue = touch * on * off
        if accent:  # the breath behind the tongue higher by this share, let down after the release
            ctl.mouth_pa = ctl.mouth_pa * (
                1 + accent * 0.5 * (1 + np.cos(math.pi * np.clip((t - t_off) / ACCENT_S, 0, 1)))
            )
    else:
        ctl.tongue = np.zeros(n)
    return ctl


def flow_reed(sr, lump_m3: float = 0.0) -> br.BassoonReed:
    """The loop's flow law: ``double_reed``'s (the staple's recovery), the slit's area the
    shell's own (no smoothing), no lump unless asked (the blades' give is the shell's pumping)."""
    return br.BassoonReed(s0_m2=sr.flow_area_rest, smooth_s=0.0,
                          inv_sc2=dr.C_P / (dr.S_C_M2 * dr.S_C_M2), volume_m3=lump_m3)  # fmt: skip


def geo_of(tube: str | None = None):
    """The oboe: the main one, or its tube refitted to the deep reed (``tubes/<tube>.json``:
    the design's 50 variables, written by ``oboe_shell_tune.py``)."""
    geo = od.main_oboe()
    if not tube:
        return geo
    d = json.loads((OUT / "tubes" / f"{tube}.json").read_text(encoding="utf-8"))
    geo = od.from_vector(np.asarray(d["u"], float), geo)
    # the tube's own fingerings for notes beyond the chart ("fingerings": {note: controls}; D6 on
    # the deep reed speaks with the first finger lifted, LEDGER O-181)
    own = {ob.midi_of(n): tuple(c) for n, c in d.get("fingerings", {}).items()}
    if own:
        from dataclasses import replace

        keep = tuple((m, c) for m, c in geo.extra if m not in own)
        geo = replace(geo, extra=keep + tuple(sorted(own.items())))
    return geo


def play(note: str, force_n: float, pm_pa: float, variant: str = PAD, lip_mm: float = LIP_X_MM,
         dur_s: float = 1.0, tongued: bool = True, lump_m3: float = 0.0, var: dict | None = None,
         tube: str | None = None, touch: float = TONGUE_TOUCH, rise_s: float = BREATH_ON_S,
         move_s: float = TONGUE_MOVE_S, accent: float = 0.0) -> dict:  # fmt: skip
    geo = geo_of(tube)
    m = ob.midi_of(note)
    sr, gp = build(force_n, lip_mm, var)
    sr.reset()
    t = lf.TissueReed(sr, lf.parse(variant), gp)
    ctl = controls(geo, m, dur_s, pm_pa, tongued, touch, rise_s, move_s, accent)
    out = shell_rust.simulate(geo.bore(), ctl, flow_reed(sr, lump_m3), t)
    out["rest_area_m2"] = sr.area_rest
    return out


BANDS = ((0, 500), (500, 1000), (1000, 1500), (1500, 2000), (2000, 3000), (3000, 4000),
         (4000, 8000), (8000, 16000))  # fmt: skip
BAND_NAMES = tuple(f"{a / 1e3:g}-{b / 1e3:g}k" for a, b in BANDS)


def band_db(x: np.ndarray, fs: float) -> list[float]:
    """Each band's share of the power above 50 Hz (dB)."""
    p = np.abs(np.fft.rfft(np.hanning(x.size) * x)) ** 2
    f = np.fft.rfftfreq(x.size, 1 / fs)
    tot = float(p[f > 50].sum()) + 1e-30
    return [round(10 * math.log10(float(p[(f >= a) & (f < b) & (f > 50)].sum()) / tot + 1e-30), 1)
            for a, b in BANDS]  # fmt: skip


def to48(x: np.ndarray) -> np.ndarray:
    from scipy import signal

    return signal.resample_poly(x, common.FS, FS)


def judge(out: dict, note: str, pm_pa: float, dur_s: float) -> dict:
    """The sustain (BODY_S to the end): the frames' labels (``audit.track``), the pitch, the
    level, the bands, the reed's shut share and mean opening, the describer's sentence."""
    m = ob.midi_of(note)
    rad = to48(np.asarray(out["radiated"], float))
    fs = common.FS
    mp = np.asarray(out["mouthpiece"], float)[int(BODY_S * FS) :]
    s = np.asarray(out["reed"], float)[int(BODY_S * FS) :]
    body = rad[int(BODY_S * fs) :]
    half = body.size // 2
    row = {"mp_rms_over_pm": float(np.std(mp) / max(pm_pa, 1.0)),
           "level_db": float(20 * math.log10(np.std(body) + 1e-12)),
           # the sustain's second half over its first: a note still growing (near its threshold
           # the growth takes seconds) or dying is not a steady point
           "grow_db": float(20 * math.log10((np.std(body[half:]) + 1e-12) / (np.std(body[:half]) + 1e-12))),
           "shut": float(np.mean(s < 0.02 * out["rest_area_m2"])),
           "open_mean": float(np.mean(s) / out["rest_area_m2"])}  # fmt: skip
    if row["mp_rms_over_pm"] < 0.02:
        return row | {"state": "silent", "whole": False}
    tr = audit.track(rad, fs, m, BODY_S, dur_s - 0.02)
    labels = list(tr.label)
    share = labels.count("note") / max(len(labels), 1)
    cents = tr.cents[np.isfinite(tr.cents)]
    top = max(set(labels), key=labels.count) if labels else "none"
    row |= {"state": top, "whole": share > 0.95 and abs(row["grow_db"]) < GROW_DB,
            "note_share": round(share, 3),
            "cents": float(np.median(cents)) if cents.size else None,
            "bands_db": band_db(rad[int(BODY_S * fs) :], fs)}  # fmt: skip
    try:
        row["screen"] = describe.sentence(describe.describe(rad, fs, m, 0.0, dur_s - 0.02))
    except Exception as exc:  # noqa: BLE001 (the screen is a reading, not the result)
        row["screen"] = repr(exc)
    return row


def one(args: tuple) -> dict:
    note, force_n, pm_pa, variant, lip_mm, dur_s, draw, wav_dir, opts = args
    row = {"note": note, "force_n": force_n, "pm_pa": pm_pa, "variant": variant, "lip_mm": lip_mm,
           "dur_s": dur_s, "draw": draw, "tube": opts.get("tube"),
           "start": ("tongue" if opts.get("tongued", True) else "breath",
                     opts.get("touch", TONGUE_TOUCH), opts.get("rise_s", BREATH_ON_S),
                     opts.get("move_s", TONGUE_MOVE_S), opts.get("accent", 0.0))}  # fmt: skip
    t0 = time.perf_counter()
    try:
        out = play(note, force_n, pm_pa * (1 + draw * NUDGE), variant, lip_mm, dur_s,
                   opts.get("tongued", True), opts.get("lump_m3", 0.0), opts.get("var"),
                   opts.get("tube"), opts.get("touch", TONGUE_TOUCH),
                   opts.get("rise_s", BREATH_ON_S), opts.get("move_s", TONGUE_MOVE_S),
                   opts.get("accent", 0.0))  # fmt: skip
    except Exception as exc:  # noqa: BLE001 (a reed that can't be built: a row, not a dead batch)
        return row | {"error": repr(exc)}
    row |= judge(out, note, pm_pa, dur_s)
    row["rest_mm2"] = out["rest_area_m2"] * 1e6
    row["elapsed_s"] = time.perf_counter() - t0
    if wav_dir:
        import soundfile as sf

        x = to48(np.asarray(out["radiated"], float))
        x = x[int(0.02 * common.FS) :]
        if np.std(x) > 0:
            x = x * common.loudness_gain(x)
        d = Path(wav_dir) / note.replace("#", "s")
        d.mkdir(parents=True, exist_ok=True)
        name = f"{variant}_L{lip_mm:g}_F{force_n:g}_{pm_pa / 1e3:g}kPa.wav"
        sf.write(d / name, x.astype(np.float32), common.FS)
        row["wav"] = str((d / name).relative_to(ROOT))
    return row


def show(rows: list[dict]) -> None:
    print("note  variant              lip mm  F N   kPa | rest mm2 | state    whole  cents | level dB | "
          "shut  open | " + " ".join(f"{b:>6s}" for b in BAND_NAMES) + " | screen")  # fmt: skip
    for r in rows:
        head = f"{r['note']:4s} {r['variant']:20s} {r['lip_mm']:5.1f} {r['force_n']:5.2f} {r['pm_pa'] / 1e3:5.2f}"
        if "error" in r:
            print(head, "|", r["error"][:90])
            continue
        c = r.get("cents")
        bands = " ".join(f"{v:6.1f}" for v in r.get("bands_db", []))
        print(f"{head} | {r['rest_mm2']:5.2f}    | {r['state']:8s} {str(r['whole']):5s} "
              f"{'' if c is None else f'{c:+6.0f}':>6s} | {r['level_db']:7.1f}  | {r['shut']:.2f}  "
              f"{r['open_mean']:.2f} | {bands} | {r.get('screen', '')}")  # fmt: skip


def run_grid(jobs_: list[tuple], jobs: int, out: str) -> list[dict]:
    t0 = time.perf_counter()
    if jobs <= 1:
        rows = [one(j) for j in jobs_]
    else:
        with ProcessPoolExecutor(jobs) as ex:
            rows = list(ex.map(one, jobs_))
    path = OUT / f"{out}.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    path.write_text(json.dumps({"rows": old + rows}, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(rows)} runs, {time.perf_counter() - t0:.0f} s -> {path.relative_to(ROOT)}")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("press", "one", "grid"))
    ap.add_argument("note", nargs="?")
    ap.add_argument("--notes", nargs="+", default=["A4"])
    ap.add_argument("--force", type=float, default=0.5)
    ap.add_argument("--forces", nargs="+", type=float, default=[0.5])
    ap.add_argument("--breath", type=float, default=4.0, help="kPa")
    ap.add_argument("--breaths", nargs="+", type=float, default=[4.0])
    ap.add_argument("--variant", default=PAD)
    ap.add_argument("--variants", nargs="+", default=[PAD])
    ap.add_argument("--lip", type=float, default=LIP_X_MM)
    ap.add_argument("--lips", nargs="+", type=float, default=None)
    ap.add_argument("--places", nargs="+", type=float, default=[3.0, 5.0, 7.0])
    ap.add_argument("--dur", type=float, default=1.0)
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", default="grid")
    ap.add_argument("--wav", action="store_true")
    ap.add_argument("--no-tongue", action="store_true")
    ap.add_argument("--lump", type=float, default=0.0, help="cm^3 at the first node")
    ap.add_argument("--tube", default=None, help="a refitted tube (deep_reed/tubes/<name>.json)")
    ap.add_argument("--touch", type=float, default=TONGUE_TOUCH, help="the tongue's force, N")
    ap.add_argument("--rise", type=float, default=BREATH_ON_S, help="the breath's rise, s")
    ap.add_argument("--move", type=float, default=TONGUE_MOVE_S, help="the tongue's release, s")
    ap.add_argument(
        "--accent", type=float, default=0.0, help="the breath behind the tongue, + share"
    )
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    opts = {"tongued": not a.no_tongue, "lump_m3": a.lump * 1e-6, "tube": a.tube,
            "touch": a.touch, "rise_s": a.rise, "move_s": a.move, "accent": a.accent}  # fmt: skip
    wav = str(OUT / a.out) if a.wav else None
    if a.cmd == "press":
        press(a.places)
    elif a.cmd == "one":
        show([one((a.note, a.force, a.breath * 1e3, a.variant, a.lip, a.dur, 0, wav, opts))])
    else:
        lips = a.lips or [a.lip]
        jobs_ = [(n, f, p * 1e3, v, lm, a.dur, k, wav, opts)
                 for n in a.notes for lm in lips for v in a.variants for f in a.forces
                 for p in a.breaths for k in range(a.draws)]  # fmt: skip
        show(run_grid(jobs_, a.jobs, a.out))


if __name__ == "__main__":
    main()
