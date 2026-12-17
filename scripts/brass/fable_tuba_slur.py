"""A lip slur as a gesture of the embouchure (docs/fable/TUBA_SLURS_FABLE.md): two notes, the
second slurred from the first, played with the lips' opening closed for a moment while the
lips retune, on the tuba as it stands (no engine change: the Rust loop's embouchure input
carries the opening's width per sample, as it carries the lip's mass).

The controls are ``tuba_player.controls`` for the two notes with the second *tongued* and
then the tongue and the breath's attack taken out (so the valves and each note's own lips and
breath are the player's), and on that the gesture, about the second note's onset t0:

    lip_s      the lips go from the old note's tension to the new one's over this (a ramp
               centred on t0 + lip_at_s)
    reach_c    ... arriving this far over the new note's own tension, staying dwell_s, back
               over settle_s
    release_c  (in place of reach_c) the lips first rise this far over the OLD note's own
               tension (over lip_s), stay dwell_s, and come to the new note's own over settle_s
    push       the breath x (1 + push) as the lips settle, back to the note's own over 60 ms
    pinch      the opening's width falls to ``pinch`` x its own over fall_s, stays hold_s,
               returns over rise_s (the fall ends at t0 + pinch_at_s)
    ease       the breath x this through the pinch (1: unchanged)

    .venv/Scripts/python.exe scripts/brass/fable_tuba_slur.py SET [--workers 10] [--nl 0]

-> reports/brass/tuba2/fable_slurs/slur_<SET>.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import horn_embouchure, tuba  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable_slurs"
NOTE_S = 0.7
T0 = 0.1 + NOTE_S
VELS = {"pp": 0.0, "p": 0.2, "mf": 0.5, "f": 0.75, "ff": 1.0}
LAND_C = 40.0
BASE = {"lip_s": 0.02, "lip_at_s": 0.0, "reach_c": 0.0, "dwell_s": 0.0, "settle_s": 0.04,
        "release_c": None, "push": 0.0, "pinch": 1.0,
        "fall_s": 0.01, "hold_s": 0.03, "rise_s": 0.01, "pinch_at_s": 0.0, "ease": 1.0}  # fmt: skip


def held_controls(name: str, vel: float, seconds: float):
    """The player's controls for one held note (PLAIN)."""
    return tp.controls([LineNote(tuba.midi_of(name), 0.1, seconds - 0.2, False, vel)], seconds,
                       tp.PLAIN, 1)  # fmt: skip


def ramp(t, a, b):
    """0 before a, 1 after b, a raised cosine between."""
    x = np.clip((t - a) / max(b - a, 1e-9), 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * x)


def gesture(a: str, b: str, vel: float, g: dict):
    """(controls, the width's track) for ``a`` slurred into ``b`` at T0 with the gesture ``g``."""
    g = {**BASE, **g}
    seconds = 0.1 + 2 * NOTE_S + 0.3
    ca, cb = held_controls(a, vel, seconds), held_controls(b, vel, seconds)
    # the valves: the player's own slur between the two (its pistons' timing)
    line = [LineNote(tuba.midi_of(a), 0.1, NOTE_S, False, vel),
            LineNote(tuba.midi_of(b), T0, NOTE_S, True, vel)]  # fmt: skip
    ctl = tp.controls(line, seconds, tp.PLAIN, 1)
    n = ctl.lip_hz.size
    t = np.arange(n) / FS_SIM
    k = int(0.5 * FS_SIM)  # each note's own held values
    la, lb = float(ca.lip_hz[k]), float(cb.lip_hz[k])
    pa, pb = float(ca.mouth_pa[k]), float(cb.mouth_pa[k])
    mid = T0 + g["lip_at_s"]
    s = ramp(t, mid - 0.5 * g["lip_s"], mid + 0.5 * g["lip_s"])
    end = mid + 0.5 * g["lip_s"]
    t_back = end + g["dwell_s"]
    if g["release_c"] is None:
        back = 1.0 - ramp(t, t_back, t_back + g["settle_s"])
        lip = la * (lb / la) ** s * 2 ** (g["reach_c"] * s * back / 1200)
        breath = pa + (pb - pa) * s
    else:
        s2 = ramp(t, t_back, t_back + g["settle_s"])
        up = la * 2 ** (g["release_c"] / 1200)
        lip = la * (up / la) ** s * (lb / up) ** s2
        breath = pa + (pb - pa) * s2
    if g["push"]:
        bump = ramp(t, t_back, t_back + g["settle_s"]) * (
            1.0 - ramp(t, t_back + g["settle_s"], t_back + g["settle_s"] + 0.06)
        )
        breath = breath * (1.0 + g["push"] * bump)
    # the first note's attack and the last note's release are the player's
    on = ca.mouth_pa / pa
    off = ctl.mouth_pa / np.maximum(np.where(t < T0, pa, pb), 1e-9)
    env = np.where(t < 0.5, on[:n], np.minimum(1.0, off))
    t1 = T0 + g["pinch_at_s"]
    dip = ramp(t, t1 - g["fall_s"], t1) * (1.0 - ramp(t, t1 + g["hold_s"],
                                                      t1 + g["hold_s"] + g["rise_s"]))  # fmt: skip
    width = th.LIP.width_m * (1.0 - (1.0 - g["pinch"]) * dip)
    ctl.lip_hz = lip
    ctl.mouth_pa = breath * env * (1.0 - (1.0 - g["ease"]) * dip)
    ctl.tongue = ca.tongue[:n] * (t < 0.5)
    return ctl, np.maximum(width, 1e-6)


def simulate(ctl, width, nl: float = 0.0) -> dict:
    tt, horn, rad = tp.played()
    with tuba.engine():
        return horn_embouchure.simulate(horn, ctl, th.LIP, width, th.mass_track(ctl.lip_hz),
                                        nl=nl, radiation=rad)  # fmt: skip


def envelope_db(y: np.ndarray, t0: float, t1: float, win: float = 0.02) -> np.ndarray:
    """rms in dB (re 1) of ``y`` in ``win`` windows every 5 ms from t0 to t1."""
    out = []
    for a_s in np.arange(t0, t1, 0.005):
        x = y[int(a_s * FS_SIM) : int((a_s + win) * FS_SIM)]
        out.append(20 * np.log10(max(float(np.std(x)), 1e-9)))
    return np.array(out)


def judge(out: dict, a: str, b: str) -> dict:
    """The second note's landing (``tuba_phrases.landing``, the screen's own reader: pitch
    within 40 c of the note and staying), where the pitch sits over the note's last 0.2 s
    (``tuba_lab.pitch_hz``), and the dip of the radiated sound through the slur (dB under the
    lesser of the two notes' held levels, 20 ms windows)."""
    from tuba_phrases import landing

    y = np.asarray(out["mouthpiece"])
    mb = tuba.midi_of(b)
    r = landing(y, mb, T0, T0 + NOTE_S)
    x = y[int((T0 + NOTE_S - 0.25) * FS_SIM) : int((T0 + NOTE_S - 0.05) * FS_SIM)]
    try:
        ends = round(float(1200 * np.log2(lab.pitch_hz(x, FS_SIM) / hz(mb))), 1)
    except ValueError:
        ends = None
    rad = np.asarray(out["radiated"])
    env = envelope_db(rad, T0 - 0.25, T0 + NOTE_S - 0.05)
    before = float(np.median(env[:20]))
    after = float(np.median(env[-30:]))
    low = float(env[30 : 30 + 60].min())  # T0 - 0.1 to T0 + 0.2
    return {"lands_s": r["lands_s"], "ends_c": ends,
            "dip_db": round(min(before, after) - low, 1),
            "step_db": round(after - before, 1)}  # fmt: skip


def _job(args):
    a, b, dyn, g, nl = args
    ctl, width = gesture(a, b, VELS[dyn], g)
    out = simulate(ctl, width, nl)
    return {"a": a, "b": b, "dyn": dyn, "g": g, "nl": nl, **judge(out, a, b)}


def grid(**axes) -> list[dict]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in itertools.product(*axes.values())]


SETS = {
    # the lips alone, as the player glides them today, and the pinch's first screen
    "first": grid(
        pinch=(1.0, 0.3, 0.1, 0.03), hold_s=(0.02, 0.04, 0.07), reach_c=(0.0, 150.0)
    ),  # fmt: skip
    # the lips past the old partial's window for a moment, then back to the new note's own
    "over": grid(
        reach_c=(300.0, 450.0, 600.0, 800.0), dwell_s=(0.02, 0.05, 0.08), settle_s=(0.03, 0.08)
    ),  # fmt: skip
    # the release: the lips over the old note's own tension until it lets go, then the new
    "release": grid(
        release_c=(800.0, 950.0, 1100.0, 1250.0),
        dwell_s=(0.02, 0.035, 0.05),
        settle_s=(0.02, 0.05),
        push=(0.0, 0.3),
    ),  # fmt: skip
    # ... at the soft end: a longer dwell, a larger push
    "soft": grid(
        release_c=(950.0, 1100.0, 1250.0),
        dwell_s=(0.035, 0.05, 0.07),
        settle_s=(0.05, 0.08),
        push=(0.3, 0.6, 1.0),
    ),  # fmt: skip
}
FOUR = (("D3", "F3"), ("A#3", "C4"), ("A#2", "D3"), ("F3", "A#3"))
SEVEN = (*FOUR, ("C4", "D4"), ("A#1", "F2"), ("F2", "A#2"))
PAIRS = {"first": FOUR[:3], "over": FOUR, "release": SEVEN, "soft": SEVEN}
DYNS = {"first": ("p", "mf"), "over": ("p", "mf"), "release": ("p", "mf", "f"), "soft": ("pp", "p")}


def summary(got: list[dict]) -> None:
    """Per gesture: how many of its takes land, the slowest and the median landing, the
    deepest dip; then per slur and dynamic its fastest gesture."""
    by: dict = {}
    for r in got:
        by.setdefault(json.dumps(r["g"], sort_keys=True), []).append(r)
    rows = []
    for k, rs in by.items():
        lands = [r["lands_s"] for r in rs if r["lands_s"] is not None and r["ends_c"] is not None
                 and abs(r["ends_c"]) < LAND_C]  # fmt: skip
        rows.append((len(lands), -max(lands, default=9), k, lands, max(r["dip_db"] for r in rs)))
    rows.sort(reverse=True)
    print(f"gestures by how many of {len(next(iter(by.values())))} takes land:")
    for n, worst, k, lands, dip in rows[:25]:
        g = " ".join(f"{a}={b}" for a, b in json.loads(k).items())
        med = float(np.median(lands)) if lands else float("nan")
        print(
            f"  {n:3d}  slowest {-worst:5.2f} s  median {med:5.2f} s  deepest dip {dip:5.1f} dB"
            f"  {g}"
        )
    print("per slur and dynamic: how many gestures land, the fastest")
    seen: dict = {}
    for r in got:
        seen.setdefault((r["a"], r["b"], r["dyn"]), []).append(r)
    for (a, b, d), rs in seen.items():
        ok = [r for r in rs if r["lands_s"] is not None and r["ends_c"] is not None
              and abs(r["ends_c"]) < LAND_C]  # fmt: skip
        best = min(ok, key=lambda r: r["lands_s"]) if ok else None
        txt = (
            "none"
            if best is None
            else (
                f"{best['lands_s']:.2f} s, dip {best['dip_db']:.0f} dB, "
                + " ".join(f"{x}={y}" for x, y in best["g"].items())
            )
        )
        print(f"  {a:>3s}-{b:<3s} {d:2s}: {len(ok):3d} of {len(rs)}  {txt}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("set", choices=sorted(SETS))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--nl", type=float, default=0.0)
    ap.add_argument("--quiet", action="store_true", help="per gesture, not per take")
    a = ap.parse_args()
    jobs = [(x, y, d, g, a.nl) for x, y in PAIRS[a.set] for d in DYNS[a.set] for g in SETS[a.set]]
    print(f"{len(jobs)} slurs (nl {a.nl})", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        got = list(ex.map(_job, jobs, chunksize=2))
    OUT.mkdir(parents=True, exist_ok=True)
    name = f"slur_{a.set}" + ("" if a.nl == 0 else "_nl")
    (OUT / f"{name}.json").write_text(json.dumps(got, indent=0), encoding="utf-8", newline="\n")
    if a.quiet:
        summary(got)
        return
    for r in got:
        g = " ".join(f"{k}={v}" for k, v in r["g"].items())
        print(
            f"{r['a']:>3s}-{r['b']:<3s} {r['dyn']:2s} {g:44s} lands {r['lands_s']!s:>6} "
            f"ends {r['ends_c']!s:>7} c  dip {r['dip_db']:5.1f} dB",
            flush=True,
        )


if __name__ == "__main__":
    main()
