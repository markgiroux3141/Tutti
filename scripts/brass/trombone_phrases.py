"""The trombone's first listening set (TROMBONE_PLAN.md T6): invented phrases, each isolating one
thing to hear, played on the moving slide.

    uv run python scripts/brass/trombone_phrases.py listen [--phrases a,b] [--workers 4]
    uv run python scripts/brass/trombone_phrases.py reference

Each note is played at its position and lip tension from ``trombone_notes.py positions`` (found by
playing: mf in tune). The phrase's controls are a lab's, not a player's (the player is a later
stage): tongued notes as ``brass.perform`` tongues them (its breath, tongue and lips' timings),
the slide moving between two tongued notes from the first note's tongue stop, a lip slur as
``brass.perform``'s (the lips retune over ``LIP_SLUR_S``), and a glissando as the slide and the
lips moving together through the note.

-> reports/brass/trombone/first/listen/ (<phrase>_<axis|45>.wav and _plate.wav; 48 kHz, -20 LUFS:
   on the bell's axis at 1.5 m, Iowa's point, and 45 degrees off it, the trumpet's)
   reports/brass/trombone/first/reference/ (Philharmonia's trombonist's notes, -20 LUFS)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import brass  # noqa: E402
from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_slide as ts  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.woodwind.air import _Track  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trombone" / "first"
NOTES = ROOT / "reports" / "brass" / "trombone" / "notes"

# The slide's move between two notes: a raised cosine of 60 ms plus 100 ms over half a metre
# (provisional: model knowledge, a trombonist's quick slide; no measured slide motion found yet).
SLIDE_MOVE_S = 0.06
SLIDE_MOVE_PER_M_S = 0.20
# A lip slur: the horn player's rules (horn_player.Habits, every amount's source there; design
# on the horn, not refitted on the trombone). Down: the lips this far under the lower note's
# tension by the slur's end, held, then settling. Up: the lips arrive over what the partial
# below still holds (``slur_hold_ratio`` x the partial below, ``slur_clear_cents`` over it),
# at most ``SLUR_UP_MAX_CENTS`` over the note (the trumpet player's overshoot), then settling.
SLUR_UNDER_CENTS = 100.0
SLUR_UNDER_HOLD_S = 0.02
SLUR_HOLD_RATIO = 1.30
SLUR_CLEAR_CENTS = 35.0
SLUR_UP_MAX_CENTS = 60.0
# Pairs of partials the rules above miss (design: a probe of the reach on two-note slurs at
# vel 0.2 / 0.5 / 0.8, scratch, TROMBONE_PLAN.md "The first listening set"): up from the 5th
# to the 6th the lips hang on the 5th at every reach to 200 c and land from 300; down from the
# 5th to the 4th they hang at 100 c (150 at p and mf) and land from 200; down from the
# 6th to the 5th at p they need 200 c. The rest landed at the rules' values. A practised table
# per pair and dynamic is the player's (as the horn's, horn_phrases.py practise).
SLUR_UP_PAIR_CENTS = {(5, 6): 300.0}
SLUR_DOWN_PAIR_CENTS = {(6, 5): 200.0, (5, 4): 200.0}
SLUR_SETTLE_S = 0.04  # trumpet_player.Habits.slur_settle_s
# A note's breath from its velocity: x the mf breath from 0.6 (vel 0) to 1.7 (vel 1), the soft,
# mf and loud breaths the notes were placed at (trombone_notes.BREATHS; vel 0.5 = mf).
SOFT_X, LOUD_X = 0.6, 1.7


PARTIAL: dict[int, int] = {m: v[1] for m, v in lab.CHART.items()}
FIRST_SERIES = {v[1]: m for m, v in lab.CHART.items() if v[0] == 1}  # partial -> first's note


def midi_of(name: str) -> int:
    return tb.midi_of(name.split("@")[0])


def partial_of(name: str) -> int:
    """The chart's partial, or a position's own ("D4@4": D4 in fourth, the 6th partial)."""
    if "@" not in name:
        return PARTIAL[midi_of(name)]
    pos = int(name.split("@")[1])
    m_first = midi_of(name) + pos - 1
    return next(p for p, m in FIRST_SERIES.items() if m == m_first)


def place(name: str, ext_lip: dict) -> tuple[float, float]:
    """(extension, lip ratio): the chart's, or for "NOTE@POS" the mean extension of the chart's
    notes in that position and the first position's ratio of its partial."""
    if "@" not in name:
        return ext_lip[midi_of(name)]
    pos = int(name.split("@")[1])
    es = [ext_lip[m][0] for m, v in lab.CHART.items() if v[0] == pos and m in ext_lip]
    return float(np.mean(es)), ext_lip[FIRST_SERIES[partial_of(name)]][1]


def placed() -> dict[int, tuple[float, float]]:
    """midi -> (extension m, lip ratio) from the positions found by playing."""
    tag = "" if lab.LIP_NAME == lab.LIP_DEFAULT else f"_lips_{lab.LIP_NAME}"
    d = json.loads((NOTES / f"positions{tag}.json").read_text(encoding="utf-8"))["notes"]
    return {int(m): (float(v["ext_m"]), float(v["ratio"])) for m, v in d.items()}


def breath_x(vel: float) -> float:
    return SOFT_X * (LOUD_X / SOFT_X) ** vel


# The dynamics' paths (trombone_dynamics.py path): per note the breath and the lips' tension by
# velocity, pp and ff TU Berlin's trombonist's levels. Off for the first set (``--path``).
PATH: dict[int, list[dict]] = {}


def use_path(nl: bool = False) -> None:
    sfx = "_nl" if nl else ""
    f = ROOT / "reports" / "brass" / "trombone" / "dynamics" / f"path{sfx}.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    PATH.clear()
    PATH.update({tb.midi_of(n): v["path"] for n, v in d.items() if v.get("ok")})


def on_path(m: int, vel: float) -> tuple[float, float] | None:
    """(breath x the mf law, lip ratio) at a velocity on the note's path, None off it."""
    if m not in PATH:
        return None
    rows = PATH[m]
    vs = [r["vel"] for r in rows]
    bx = float(np.exp(np.interp(vel, vs, [math.log(r["breath_x"]) for r in rows])))
    return bx, float(np.interp(vel, vs, [r["ratio"] for r in rows]))


# a phrase: notes (name, start s, length s, vel, how), how "tongue", "slur" (lips only, no
# tongue: the slide must not move) or "gliss" (the slide and the lips move through the note
# from the previous note's place)
def tongued(names, each_s, gap_s=0.06, vel=0.5, t0=0.1):
    out, t = [], t0
    for n in names:
        out.append((n, t, each_s - gap_s, vel, "tongue"))
        t += each_s
    return out


def slurred(names, each_s, vel=0.5, t0=0.1):
    out, t = [], t0
    for k, n in enumerate(names):
        out.append((n, t, each_s, vel, "tongue" if k == 0 else "slur"))
        t += each_s
    return out


PHRASES = {
    # the open series in first position, tongued: is each a trombone's note?
    "series": tongued(("A#2", "F3", "A#3", "D4", "F4", "A#4"), 1.0),
    # B flat major up and down an octave, tongued: the slide moving between every note
    "scale": tongued(
        (
            "A#2",
            "C3",
            "D3",
            "D#3",
            "F3",
            "G3",
            "A3",
            "A#3",
            "A3",
            "G3",
            "F3",
            "D#3",
            "D3",
            "C3",
            "A#2",
        ),
        0.42,
    ),  # fmt: skip
    # the low register's long notes, the slide out to seventh
    "low": tongued(("A#2", "A2", "G2", "F2", "E2"), 1.2, gap_s=0.12),
    # lip slurs in first position and in fourth: the lips alone
    "lip_slurs": slurred(("F3", "A#3", "D4", "F4", "D4", "A#3", "F3"), 0.4)
    + [
        (n, 3.0 + 0.4 * k, 0.4, 0.5, "tongue" if k == 0 else "slur")
        for k, n in enumerate(("D3", "G3@4", "B3", "D4@4", "B3", "G3@4", "D3"))
    ],  # fmt: skip
    # glissandi: B flat 2 down to E2 (first to seventh) and F3 down to C3 (first to sixth)
    "gliss": [
        ("A#2", 0.1, 0.6, 0.5, "tongue"),
        ("E2", 0.7, 1.6, 0.5, "gliss"),
        ("F3", 3.0, 0.6, 0.5, "tongue"),
        ("C3", 3.6, 1.2, 0.5, "gliss"),
        ("F3", 4.8, 1.0, 0.5, "gliss"),
    ],  # fmt: skip
    # a lyrical line, tongued legato (short gaps), the slide moving in each gap
    "melody": tongued(("F3", "A3", "C4", "A#3", "A3", "G3", "F3", "E3", "F3"), 0.55, gap_s=0.04)
    + [("C4", 5.1, 1.2, 0.5, "tongue")],
    # the top: first position's upper partials, tongued
    "top": tongued(("A#3", "D4", "F4", "A#4", "C5", "A#4", "F4"), 0.7),
}
# the dynamics' set (``--path``): each note pp, mf, ff, tongued, long
PHRASES_DYN = {
    f"dyn_{n.replace('#', 's')}": [
        (n, 0.1 + 1.6 * k, 1.3, v, "tongue") for k, v in enumerate((0.0, 0.5, 1.0))
    ]
    for n in ("E2", "A#2", "F3", "A#3", "D4", "F4", "A#4")
}
PHRASES_DYN["dyn_line"] = (
    tongued(("A#2", "D3", "F3", "A#3"), 0.6, vel=0.0)
    + tongued(("A#2", "D3", "F3", "A#3"), 0.6, vel=0.5, t0=2.6)
    + tongued(("A#2", "D3", "F3", "A#3"), 0.6, vel=1.0, t0=5.1)
)


def controls(notes, ext_lip) -> tuple[brass.Controls, np.ndarray]:
    """The breath, tongue, lips and slide for a phrase (see the module's docstring)."""
    end = max(t + d for _n, t, d, _v, _h in notes)
    n = int(round((end + 0.8) * FS_SIM))
    first = midi_of(notes[0][0])
    e_first, r_first = place(notes[0][0], ext_lip)
    lips_t = _Track(n, r_first * hz(first))
    breath = _Track(n, 0.0)
    tongue = _Track(n, 1.0)
    slide = _Track(n, e_first)
    sounding_until = -1.0
    prev = None
    for k, (name, t, dur, vel, how) in enumerate(notes):
        m = midi_of(name)
        e, ratio = place(name, ext_lip)
        level = breath_x(vel) * lab.breath_mf_pa(m)
        got = on_path(m, vel) if "@" not in name else None
        if got is not None:
            level, ratio = got[0] * lab.breath_mf_pa(m), got[1]
        f_lip = ratio * hz(m)
        nxt = notes[k + 1] if k + 1 < len(notes) else None
        if how == "tongue":
            if prev is not None:
                # the slide moves from the previous note's tongue stop
                e_prev = place(prev[0], ext_lip)[0]
                t_move = prev[1] + prev[2]
                dur_move = SLIDE_MOVE_S + SLIDE_MOVE_PER_M_S * abs(e - e_prev)
                slide.ramp(t_move, dur_move, e)
            else:
                slide.a[:] = e
            lips_t.ramp(t, 3e-4, f_lip)
            on = brass.BREATH_ON_S if t > sounding_until else brass.LEGATO_BREATH_S
            breath.ramp(t, on, level)
            tongue.ramp(t + brass.TONGUE_DELAY_S, brass.TONGUE_MOVE_S, 0.0)
        elif how == "slur":
            m_prev = midi_of(prev[0])
            p0, p1 = partial_of(prev[0]), partial_of(name)
            if m < m_prev:
                reach = -SLUR_DOWN_PAIR_CENTS.get((p0, p1), SLUR_UNDER_CENTS)
                hold = SLUR_UNDER_HOLD_S
            elif (p0, p1) in SLUR_UP_PAIR_CENTS:
                reach, hold = SLUR_UP_PAIR_CENTS[(p0, p1)], 0.0
            else:
                lo = 1200 * math.log2(SLUR_HOLD_RATIO * (p1 - 1) / (p1 * ratio)) + SLUR_CLEAR_CENTS
                reach = min(max(lo, 0.0), SLUR_UP_MAX_CENTS)
                hold = 0.0
            lips_t.ramp(t, brass.LIP_SLUR_S, f_lip * 2 ** (reach / 1200))
            lips_t.ramp(t + brass.LIP_SLUR_S + hold, SLUR_SETTLE_S, f_lip)
            breath.ramp(t, brass.LEGATO_BREATH_S, level)
        elif how == "gliss":
            # the slide and the lips together, the lips' frequency log-linear, through the note
            # (the last 15 % held on the new note)
            e_prev = place(prev[0], ext_lip)[0]
            go = 0.85 * dur
            i0, i1 = int(round(t * FS_SIM)), int(round((t + go) * FS_SIM))
            s = np.linspace(0, 1, i1 - i0)
            f0 = lips_t.a[i0]
            slide.a[i0:i1] = e_prev + (e - e_prev) * s
            slide.a[i1:] = e
            lips_t.a[i0:i1] = f0 * (f_lip / f0) ** s
            lips_t.a[i1:] = f_lip
            breath.ramp(t, brass.LEGATO_BREATH_S, level)
        else:
            raise ValueError(how)
        joined = nxt is not None and nxt[4] in ("slur", "gliss")
        if not joined:
            t_end = t + dur
            tongue.ramp(t_end, brass.TONGUE_MOVE_S, 1.0)
            if nxt is None or nxt[1] > t_end + brass.BREATH_HOLD_S:
                breath.ramp(t_end + brass.BREATH_HOLD_S, brass.BREATH_OFF_S, 0.0)
            sounding_until = t_end + brass.BREATH_HOLD_S + brass.BREATH_OFF_S
        prev = (name, t, dur, vel, how)
    ctl = brass.Controls(breath.a, tongue.a, lips_t.a, np.zeros((n, 0)))
    return ctl, np.clip(slide.a, 0.0, ts.EXT_MAX_M)


def write(take: str, y96: np.ndarray, sub: str) -> dict:
    import soundfile as sf
    from scipy import signal

    from tutti.core import common

    x = signal.resample_poly(np.asarray(y96, float), 1, 2)
    x = signal.sosfilt(signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), x)
    fade = int(0.02 * common.FS)
    x[-fade:] *= np.linspace(1, 0, fade)
    files = {"": x}
    h = common.plate_response()
    if h.size:
        wet = signal.fftconvolve(x, h)[: x.size + int(2.5 * common.FS)]
        files["_plate"] = np.pad(x, (0, wet.size - x.size)) + common.PLATE_WET * wet * np.sqrt(
            np.sum(x * x) / max(np.sum(wet * wet), 1e-30)
        )
    out = OUT / sub
    out.mkdir(parents=True, exist_ok=True)
    info = {"take": take, "seconds": round(x.size / common.FS, 2)}
    for suffix, y in files.items():
        y = y * common.loudness_gain(y)
        peak = float(np.max(np.abs(y)))
        if peak > 0.99:
            y = y * (0.99 / peak)
            info[f"lowered{suffix}_db"] = round(20 * np.log10(0.99 / peak), 1)
        sf.write(out / f"{take}{suffix}.wav", y.astype(np.float32), common.FS, subtype="FLOAT")
    return info


def screen(out: dict, notes) -> list[dict]:
    """Each note's pitch over its middle (``lab.measure`` from 30 % to 90 % of the note)."""
    rows = []
    for name, t, dur, _v, how in notes:
        m = midi_of(name)
        a, b = (0.88, 1.0) if how == "gliss" else (0.3, 0.9)  # a glissando where it lands
        r = lab.measure(out, m, t + a * dur, t + b * dur, bands=False)
        rows.append({"note": name, "how": how, "speaks": r.get("speaks"),
                     "cents": r.get("cents"), "cyc_sd_db": r.get("cyc_sd_db")})  # fmt: skip
    return rows


POINT_TAG = {"iowa": "_axis", "off_45": "_45"}


def _job(args) -> dict:
    name, point, path, nl = args
    if path:
        use_path(nl > 0)
    notes = {**PHRASES, **PHRASES_DYN}[name]
    ctl, ext = controls(notes, placed())
    prep = lab.ready(lab.GEO, point)
    out = ts.simulate(prep, ctl, lab.LIP, ext, nl=nl)
    sub = subfolder(path, nl)
    info = write(name + POINT_TAG.get(point, "_" + point), out["radiated"], sub)
    info["notes"] = screen(out, notes)
    return info


def subfolder(path: bool, nl: float) -> str:
    return ("listen_dynamics" if path else "listen") + ("_steep" if nl else "")


def step_listen(names: list[str], points: list[str], workers: int, path: bool = False,
                nl: float = 0.0) -> None:  # fmt: skip
    for pt in points:
        lab.ready(lab.GEO, pt)
    with ProcessPoolExecutor(workers) as ex:
        infos = list(ex.map(_job, [(n, pt, path, nl) for pt in points for n in names]))
    off = 0
    for info in infos:
        bad = [r for r in info["notes"]
               if not r["speaks"] or r["cents"] is None or abs(r["cents"]) > 25]  # fmt: skip
        off += len(bad)
        cs = [r["cents"] for r in info["notes"] if r["cents"] is not None]
        print(f"{info['take']:14s} {info['seconds']:5.1f} s  notes {len(info['notes'])}, "
              f"off {len(bad)}  cents {[round(c) for c in cs]}", flush=True)  # fmt: skip
    sub = subfolder(path, nl)
    (OUT / sub).mkdir(parents=True, exist_ok=True)
    (OUT / sub / "screen.json").write_text(
        json.dumps({"lip": lab.LIP_NAME, "takes": infos}, indent=1), encoding="utf-8",
        newline="\n",
    )  # fmt: skip
    print(f"notes off (> 25 c or silent): {off}")


# Philharmonia's trombonist (real instrument samples/Philharmonia trombone/): mf, normal, 1 s
REFERENCE = ("A#2", "F3", "A#3", "D4", "F4", "A#4", "E2", "C3")


def step_reference() -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.core import common

    src = ROOT / "real instrument samples" / "Philharmonia trombone" / "trombone"
    out = OUT / "reference"
    out.mkdir(parents=True, exist_ok=True)
    for name in REFERENCE:
        stem = name.replace("#", "s")
        cands = sorted(src.glob(f"trombone_{stem}_1_mezzo-forte_normal.mp3"))
        cands = cands or sorted(src.glob(f"trombone_{stem}_*_mezzo-forte_normal.mp3"))
        if not cands:
            print(f"  {name}: none")
            continue
        x, fs = sf.read(cands[0], always_2d=True)
        x = x.mean(axis=1)
        if fs != common.FS:
            g = math.gcd(fs, common.FS)
            x = signal.resample_poly(x, common.FS // g, fs // g)
        x = x * common.loudness_gain(x)
        sf.write(out / f"philharmonia_{stem}_mf.wav", x.astype(np.float32), common.FS,
                 subtype="FLOAT")  # fmt: skip
        print(f"  {name}: {cands[0].name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("listen", "reference"))
    ap.add_argument("--phrases", default=None)
    ap.add_argument("--path", action="store_true", help="the dynamics' paths (listen_dynamics/)")
    ap.add_argument("--nl", type=float, default=0.0, help="the steepening (1: the horn's; _steep/)")
    ap.add_argument("--points", default="iowa,off_45", help="listening points (radiation.POINTS)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.step == "listen":
        names = a.phrases.split(",") if a.phrases else list(PHRASES_DYN if a.path else PHRASES)
        step_listen(names, a.points.split(","), a.workers, a.path, a.nl)
    else:
        step_reference()


if __name__ == "__main__":
    main()
