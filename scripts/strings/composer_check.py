"""The composer's Rust-only take against today's Python path (docs/orchestration/COMPOSER_APP.md
C1): what the session lowers and renders (``crates/tutti-session``, the ``tutti`` command line)
held against the path the listening scripts use (score text, ``tutti.score.fill``,
``tutti.score.plan.part``, the player's arguments made by ``tutti.strings.violin.score``'s own
rules, the instrument's Python wrapper over the Rust player and engine, scipy's resampler,
pyloudnorm).

    uv run --no-sync python scripts/strings/composer_check.py SCORE.ly [--part P]
        [--attack-degree D] [--landing-degree D] [--seed N] [--vibrato STYLE]
        [--request-only] [--notes]

The Python side reads the filled and planned part and says each note in the violin's flags
(``.``, ``mart``, ``spicc``, ``z``, ``trem:8``, ``tr:B4``, ``sul:G``, ``sord`` ...), then makes
the player's arguments with the reference's functions (``score.MARK_KINDS``, ``pizz_spans``,
``mark_spans``, ``hgliss_spans``, ``muted_spans``; the tremolo's and the trill's rates as
``score.schedule`` computes them). The level's curve is ``score.dynamic_curve``'s per note (the
tenuto, the swell, the accent), read from the score's level points over each note's own span.
A vibrato style's notes (``--vibrato elman_1919``) are the planner's numbers as
``vibrato_rules.plan``'s tuples (the Rust planner is held against ``vibrato_rules`` by
tests/strings/test_strings_rust_plan.py). What a note shapes inside itself (``vib_shape``,
``vib_rate_shape``, ``bow_place_shape``, ``bow_press_shape``, ``trem_rate_shape``) is read from
the planned note here as ``lower.rs`` reads it and given to the player as its own inputs
(``perform(vibrato_shapes=...)``; the Python player is held against the Rust one by
tests/strings/test_strings_rust_player.py).

Four checks, each printed:

1. the take's request: the session's lowering against the Python side's
   (``player_spec.request``), value for value; and the mute's and the wood's passages;
2. the engine's sound: the session playing its own lowering (request, level curve, mute and
   wood) against the Python side's arguments through ``<instrument>.perform`` and
   ``spec.simulate`` on the frozen instrument (the same Rust engine through the binding), and
   that against the instrument module's own route (numpy's body step), resampled by scipy;
3. the take as heard: 48 kHz at -20 LUFS against scipy + pyloudnorm;
4. per note: the level and the pitch of every note against the module's route. A take the
   session cuts into pieces is another performance after the first cut (each piece draws the
   player's variation again), so there the samples differ by design and the plain notes are
   what is held: the levels, the pitch up to the cut, the pitch after it inside the player's
   own scatter. Notes with an articulation of their own (plucked, bounced, shaken, trilled,
   chords) are listed, not held: their sound varies draw to draw.

``--request-only`` stops after 1 (no engine run). The whole check costs about four takes of
the phrase (each about 0.7-0.9 x its length; a take with a mute or the wood over some of it
runs twice). Nothing is written but WAVs and JSON in a temporary folder.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np

from tutti.score import REPO
from tutti.score import fill as score_fill
from tutti.score import plan as rplan

STYLE = REPO / "config" / "styles" / "strings" / "default.json"
LEAD_S, TAIL_S, KEY_OVERLAP_S, LUFS = 0.3, 1.2, 0.01, -20.0
# crates/tutti-session/src/lower.rs LEVEL_EDGE_Q, take.rs WEAR_XFADE_S
LEVEL_EDGE_Q, WEAR_XFADE_S = 2e-3, 0.03
# lower.rs SHAPE_INPUTS: the shape terms and the player's input each goes to
SHAPE_INPUTS = (("vib_shape", "vibrato_shapes"), ("vib_rate_shape", "vibrato_rate_shapes"),
                ("bow_place_shape", "bow_place_shapes"), ("bow_press_shape", "bow_press_shapes"),
                ("trem_rate_shape", "tremolo_rate_shapes"))  # fmt: skip
PLUCKED = ("pizz", "lh_pizz", "snap", "battuto")
PITCHES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
STROKE_FLAG = {"staccato": ".", "portato": ".", "martele": "mart", "spiccato": "spicc",
               "ricochet": "ric", "pizz": "z", "lh_pizz": "+", "snap": "snap", "battuto": "clb",
               "tratto": "clt"}  # fmt: skip
CONTACT_FLAG = {"ponticello": "pont", "tasto": "tasto", "flautando": "flaut"}


def tutti(*args: str | Path) -> str:
    """The session's command line, built if it is not."""
    out = subprocess.run(
        ["cargo", "run", "-q", "--release", "-p", "tutti-session", "--bin", "tutti", "--",
         *map(str, args)],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8", check=False,
    )  # fmt: skip
    if out.returncode:
        raise SystemExit(f"tutti {' '.join(map(str, args))}:\n{out.stderr.strip()}")
    return out.stdout


def name_of(midi: int) -> str:
    return f"{PITCHES[midi % 12]}{midi // 12 - 1}"


def flags_of(n: dict) -> str:
    """A filled note as the violin's flags (``tutti.score.flags``' vocabulary)."""
    f = {k: r["value"] for k, r in n["fields"].items()}
    out = []
    stroke = f.get("stroke")
    if stroke in STROKE_FLAG:
        out.append(STROKE_FLAG[stroke])
    if "accent" in n["marks"]:
        out.append(">")
    if "tenuto" in n["marks"]:
        out.append("t")
    if f.get("harmonic") in ("natural", "artificial"):
        out.append("harm" if f["harmonic"] == "natural" else "aharm")
    if f.get("contact") in CONTACT_FLAG:
        out.append(CONTACT_FLAG[f["contact"]])
    if f.get("trem") == "measured":
        out.append(f"trem:{f['trem_per_beat']}")
    elif f.get("trem") == "unmeasured":
        out.append("trem")
    for flag, key, rate in (("tr", "trill_aux", "trill_per_beat"),
                            ("ftrem", "ftrem", "ftrem_per_beat")):  # fmt: skip
        if key in f:
            out.append(f"{flag}:{name_of(int(f[key]))}" + (f":{f[rate]}" if rate in f else ""))
    if "hgliss" in f:
        out.append(f"hgliss:{name_of(int(f['hgliss']))}")
    string = n["fields"].get("string")
    # a string of the score's or an edit's, or the vibrato planner's stop of an open pitch
    if string and string["from"].get("planner") != "fingering":
        out.append(f"sul:{string['value']}")
    if f.get("mute") == "on":
        out.append("sord")
    return " ".join(out)


def level_segs(part: dict, notes: list, style: dict) -> list[dict]:
    """The level through each note while it sounds (``score.dynamic_curve``'s per note, the
    score's level points over the note's own span), as ``lower::Seg``: the note's start and end,
    (seconds, level) points, a tenuto's lift, an accent's bump, a swell's top."""
    xs = [p["at"] for p in part["levels"]]
    vs = [p["value"] for p in part["levels"]]
    whole = {k: r["value"] for k, r in part.get("whole_part", {}).items()}
    swell_vel, swell_min_s = whole.get("swell_vel", 0.0), whole.get("swell_min_s", 0.9)
    segs = []
    for a, b, q0, q1, level, marks in notes:
        q_end = q1 - LEVEL_EDGE_Q
        pts = [[a, level]]
        if q_end > q0:
            # the points in the note's own seconds, as the lowering holds them
            pts += [[a + (x - q0) / (q1 - q0) * (b - a), v]
                    for x, v in zip(xs, vs, strict=True) if q0 < x < q_end]  # fmt: skip
            pts.append([b, float(np.interp(q_end, xs, vs))])
        segs.append({
            "a": a, "b": b, "pts": pts,
            "lift": style["tenuto_vel"]["value"] if "tenuto" in marks else 0.0,
            "accent": ([style["accent_vel"]["value"], style["accent_s"]["value"]]
                       if "accent" in marks else None),
            "swell": swell_vel if b - a >= swell_min_s else 0.0,
        })  # fmt: skip
    return segs


def dynamic_samples(segs: list[dict], n: int, fs: float) -> np.ndarray:
    """``lower::Dynamic::samples`` with its own arithmetic: a level per sample while each note
    sounds, 0 between. (``np.interp`` means the same but rounds differently in the last bit; a
    bowed string grows that to -100 dB, the wood's rough friction to a different waveform.)"""
    out = np.zeros(n)
    for s in segs:
        a, b = s["a"], s["b"]
        i0, i1 = int(a * fs), min(int(b * fs), n)
        if i1 <= i0:
            continue
        px = np.array([q[0] for q in s["pts"]], dtype=float)
        pv = np.array([q[1] for q in s["pts"]], dtype=float)
        t = np.arange(i0, i1) / fs
        if len(px) == 1:
            v = np.full(t.size, pv[0])
        else:
            k = np.clip(np.searchsorted(px, t, side="right") - 1, 0, len(px) - 2)
            t0, v0, t1, v1 = px[k], pv[k], px[k + 1], pv[k + 1]
            rising = t1 > t0
            u = np.clip((t - t0) / np.where(rising, t1 - t0, 1.0), 0.0, 1.0)
            v = np.where(rising, v0 + (v1 - v0) * u, np.where(t >= t1, v1, v0))
        v = v + s["lift"]
        if s["swell"] != 0.0:
            v = v + s["swell"] * np.sin(np.pi * ((t - a) / (b - a)))
        if s["accent"] is not None:  # louder at its start, dying away
            vel, tau = s["accent"]
            v = v + vel * np.exp(-(t - a) / tau)
        out[i0:i1] = np.minimum(v, 1.0)
    return out


def near(a, b, tol: float, path="") -> list[str]:
    """Where two JSON values differ by more than ``tol`` (numbers) or at all (the rest)."""
    if isinstance(a, dict) and isinstance(b, dict) and set(a) == set(b):
        return [d for k in sorted(a) for d in near(a[k], b[k], tol, f"{path}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b, strict=True))
                for d in near(x, y, tol, f"{path}[{i}]")]  # fmt: skip
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return [] if abs(float(a) - float(b)) <= tol else [f"{path}: {a!r} against {b!r}"]
    return [] if a == b else [f"{path}: {a!r} against {b!r}"]


def python_take(score: Path, part: str, instrument: str, a) -> dict:
    """The Python side's take: the key events, the player's arguments, the level's curve and
    the mute's and the wood's passages."""
    from tutti.strings.violin import score as vscore
    from tutti.woodwind.air import Event

    work = Path(a.work)
    style = json.loads(STYLE.read_text(encoding="utf-8"))
    filled = score_fill(
        score, part, STYLE, REPO / "config" / "strings" / instrument / "manifest.json",
        rplan.profile(instrument),
    )  # fmt: skip
    fpath = work / "filled.json"
    fpath.write_text(json.dumps(filled), encoding="utf-8", newline="\n")
    planned = rplan.part(
        fpath, instrument, STYLE, gestures="default", gestures_degree=a.attack_degree,
        landing_degree=a.landing_degree, seed=a.seed, bowing="player", vibrato=a.vibrato,
    )  # fmt: skip
    ev, strokes, bow_dirs, chords, notes, spans, plain = [], [], [], [], [], [], []
    vib_notes, shapes = [], {}
    ns, times = planned["part"]["notes"], planned["times_s"]
    # the vibrato style's level (each planned swing's reason holds it): what a note the style
    # leaves still vibrates at when it carries a shape of its own
    style_level = next((n["fields"]["vib_cents"]["from"]["terms"]["level_c"] for n in ns
                        if "level_c" in n["fields"].get("vib_cents", {}).get("from", {})
                        .get("terms", {})), None)  # fmt: skip
    for i, (n, (t0, t1)) in enumerate(zip(ns, times, strict=True)):
        f = n["fields"]
        level = float(f["level"]["value"])
        lift = style["tenuto_vel"]["value"] if "tenuto" in n["marks"] else 0.0
        vel = min(level + lift, 1.0)
        joined = i + 1 < len(times) and abs(times[i + 1][0] - t1) < 1e-9
        a0, b0 = t0 + LEAD_S, t1 + LEAD_S
        ms = sorted(n["chord"]) if len(n.get("chord") or []) > 1 else [int(n["midi"])]
        for m in ms:  # a chord: every note, the lowest first
            ev += [Event(a0, m, True, vel),
                   Event(b0 + (KEY_OVERLAP_S if joined else 0.0), m, False, vel)]  # fmt: skip
        if len(ms) > 1:
            chords.append((a0, b0, tuple(ms)))
        divide = "divide" in f and f["divide"]["value"] is not False
        if n["slurred"] and strokes and not divide:
            strokes[-1] = (strokes[-1][0], b0)
        else:
            strokes.append((a0, b0))
            if "bow" in f:
                bow_dirs.append((a0, -1 if f["bow"]["value"] == "up" else 1))
        flags = flags_of(n)
        notes.append((a0, b0, int(n["midi"]), n["bar"], 0.0, len(strokes), flags))
        q0 = float(Fraction(n["onset"]))
        spans.append((a0, b0, q0, q0 + float(Fraction(n["beats"])), level, n["marks"]))
        plain.append(set(flags.split()) <= {"t", ">"} and len(ms) == 1)
        if "vib_hz" in f and "vib_cents" in f:  # a style's: (onset, rate, half swing, rise, end)
            cents = f["vib_cents"]["value"]
            # a shape on a note the style's rules leave still: the style's level, shaped
            ruled = "planner" in f["vib_cents"]["from"] and f.get("vib", {}).get("value") != "non"
            if cents == 0.0 and "vib_shape" in f and ruled and style_level is not None:
                cents = style_level
            vib_notes.append((a0, f["vib_hz"]["value"], cents, 0.0, b0))
        # what the note shapes inside itself (SHARE:X points over the note's own span), as the
        # player's inputs; the bow's shapes need a bow on the string, a tremolo's a bowed tremolo
        stroke = f.get("stroke", {}).get("value", "detache")
        for key, name in SHAPE_INPUTS:
            if key not in f:
                continue
            if key.startswith("bow_") and stroke in PLUCKED:
                continue
            if key == "trem_rate_shape" and (stroke in PLUCKED or "trem" not in f):
                continue
            pts = [(float(Fraction(u)), float(Fraction(x)))
                   for u, x in (w.split(":") for w in f[key]["value"].split())]  # fmt: skip
            shapes.setdefault(name, []).append((a0, b0, pts))
    ev.sort(key=lambda e: (e.t_s, e.on))
    seconds = times[-1][1] + LEAD_S + TAIL_S

    # the player's arguments by the reference's rules (score.schedule and violin_meditation.play)
    arts, tremolo, trills = [], [], []
    for (t0, t1, _m, *_r, flags), n in zip(notes, ns, strict=True):
        for name, kind in vscore.MARK_KINDS:
            if vscore.mark(flags, name) is not None:
                arts.append((t0, t1, kind))
        sul = vscore.mark(flags, "sul")
        if sul:
            arts.append((t0, t1, f"sul_{sul[0]}"))
        per_beat = float(Fraction(n["beats"])) / max(t1 - t0, 1e-9)  # beats a second here
        tm = vscore.mark(flags, "trem")
        if tm is not None:
            rate = n["fields"].get("trem_hz", {}).get("value") if not tm else None
            tremolo.append((t0, t1, float(tm[0]) * per_beat if tm else rate))
        start = n["fields"].get("trill_start", {}).get("value", "main")
        for name in ("tr", "ftrem"):
            tr = vscore.mark(flags, name)
            if tr is not None:
                rate = float(tr[1]) * per_beat if len(tr) > 1 else None
                trills.append((t0, t1, vscore.midi(tr[0]), rate, start))
    pizz, lh_pizz = vscore.pizz_spans(notes)
    kw = {
        "strokes": strokes,
        "gestures": rplan.gestures_of(planned, offset_s=LEAD_S),
        "starts": rplan.starts_of(planned, offset_s=LEAD_S),
        "landings": rplan.landings_of(planned, offset_s=LEAD_S),
        "bow_dirs": bow_dirs,
        "articulations": arts,
        "tremolo": tremolo,
        "trills": trills,
        "chords": chords,
        "pizz": pizz,
        "lh_pizz": lh_pizz,
        "battuto": vscore.mark_spans(notes, "clb"),
        "snap": vscore.mark_spans(notes, "snap"),
        "tratto": vscore.mark_spans(notes, "clt"),
        "hgliss": vscore.hgliss_spans(notes),
        "vibrato_notes": vib_notes if len(vib_notes) == len(ns) else [],
        **shapes,
    }
    kw = {k: v for k, v in kw.items() if v}
    profile = json.loads(rplan.profile(instrument).read_text(encoding="utf-8"))
    fs = float(profile["fs"])
    segs = level_segs(planned["part"], spans, style)
    n_curve = int(round(seconds * fs)) + 2
    curve = dynamic_samples(segs, n_curve, fs)

    def moves() -> bool:
        for a0, b0, *_ in spans:
            seg = curve[int(a0 * fs) : int(b0 * fs)]
            if seg.size and np.ptp(seg) > 1e-12:
                return True
        return False

    def worn(name: str) -> list:
        return [[x, min(y, seconds)] for x, y in vscore.muted_spans(notes, name)]

    return {
        "events": ev,
        "seconds": seconds,
        "kw": kw,
        "dynamic": curve if moves() else None,
        "segs": segs,
        "n_curve": n_curve,
        "wear": {"mute": worn("sord"), "tratto": worn("clt")},
        "plain": plain,
        "fs": fs,
    }


def differ(a, b, path="") -> list[str]:
    """Where two JSON values differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: only in {'the session' if k in a else 'Python'}")
            else:
                out += differ(a[k], b[k], f"{path}.{k}")
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path}: {len(a)} against {len(b)}"]
        return [d for i, (x, y) in enumerate(zip(a, b, strict=True))
                for d in differ(x, y, f"{path}[{i}]")]  # fmt: skip
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return [] if float(a) == float(b) else [f"{path}: {a!r} against {b!r}"]
    return [] if a == b else [f"{path}: {a!r} against {b!r}"]


def db(x: np.ndarray, ref: np.ndarray) -> float:
    return float(10 * np.log10((np.mean(x**2) + 1e-300) / (np.mean(ref**2) + 1e-300)))


def compare(name: str, a: np.ndarray, b: np.ndarray) -> bool:
    n = min(len(a), len(b))
    d = a[:n] - b[:n]
    ok = len(a) == len(b) and db(d, b[:n]) < -90
    # where the two part: the first 50 ms whose difference is over -90 dB re the whole signal
    apart = ""
    if not ok and n:
        w = 2400
        m = n // w
        e = np.mean(d[: m * w].reshape(m, w) ** 2, axis=1) if m else np.zeros(0)
        over = np.flatnonzero(e > np.mean(b[:n] ** 2) * 1e-9)
        if over.size:
            apart = f", apart from {over[0] * w / 48_000:.2f} s on"
    print(f"  {name}: {len(a)} against {len(b)} samples, the difference {db(d, b[:n]):+.1f} dB "
          f"re the signal, at most {np.max(np.abs(d)):.3g} (peak {np.max(np.abs(b)):.3g})"
          f"  {'ok' if ok else 'DIFFERS' + apart}")  # fmt: skip
    return ok


def spliced(run, wear: dict, seconds: float, fs: float) -> np.ndarray:
    """The take with the mute and the wood over their passages: run each way and spliced at the
    rests' middles (``violin_meditation._splice_muted``'s raised cosine). ``run(mute, tratto)``
    is the whole take worn that way."""
    n = int(round(seconds * fs))
    t = np.arange(n) / fs
    h = 0.5 * WEAR_XFADE_S

    def share(spans: list) -> np.ndarray | None:
        if not spans:
            return None
        w = np.zeros(n)
        for a, b in spans:
            on = np.clip((t - (a - h)) / WEAR_XFADE_S, 0.0, 1.0) if a > 0 else np.ones(n)
            off = np.clip(((b + h) - t) / WEAR_XFADE_S, 0.0, 1.0) if b < n / fs else np.ones(n)
            w = np.maximum(w, np.minimum(on, off))
        return 0.5 - 0.5 * np.cos(np.pi * w)

    wm, wt = share(wear["mute"]), share(wear["tratto"])

    def ways(w):
        return [False] if w is None else [True] if np.all(w >= 1.0) else [False, True]

    out = None
    for m in ways(wm):
        for tr in ways(wt):
            x = np.asarray(run(m, tr), dtype=float)
            g = np.ones(len(x))
            for w, on in ((wm, m), (wt, tr)):
                if w is not None:
                    w = np.pad(w, (0, max(0, len(x) - n)), mode="edge")[: len(x)]
                    g = g * (w if on else 1.0 - w)
            out = g * x if out is None else out + g * x
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("score", type=Path)
    ap.add_argument("--part")
    ap.add_argument("--attack-degree", type=float, default=0.0)
    ap.add_argument("--landing-degree", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--vibrato", help="a vibrato style (elman_1919 ...); default: the player's")
    ap.add_argument("--request-only", action="store_true", help="no audio (no engine run)")
    ap.add_argument("--notes", action="store_true", help="print check 4 note by note")
    a = ap.parse_args()
    score = a.score.resolve()
    parts = json.loads(tutti("parts", score))
    part = a.part or parts[0]["id"]
    instrument = next(p["instrument"] for p in parts if p["id"] == part)
    knobs = json.dumps({"seed": a.seed, "attack_degree": a.attack_degree,
                        "landing_degree": a.landing_degree,
                        **({"vibrato": a.vibrato} if a.vibrato else {})})  # fmt: skip
    ok = True
    with tempfile.TemporaryDirectory() as work:
        a.work = work
        from tutti.strings import player_spec as ps

        py = python_take(score, part, instrument, a)
        want = ps.request(py["events"], py["seconds"], seed=a.seed, natural=True, vibrato=True,
                          **py["kw"])  # fmt: skip
        take_text = tutti("request", score, "--part", part, "--knobs", knobs, "--take")
        got = json.loads(take_text)
        diffs = differ(got["request"], want)
        terms = ", ".join(f"{len(v)} {k}" for k, v in want.items()
                          if isinstance(v, list) and k not in ("events", "strokes"))  # fmt: skip
        verdict = "the same" if not diffs else "DIFFERS"
        print(f"1. the request ({len(want['events'])} key events, {len(want['strokes'])} strokes"
              f"{', ' + terms if terms else ''}): {verdict}")  # fmt: skip
        for d in diffs[:12]:
            print("   ", d)
        ok &= not diffs
        wear = got.get("wear") or {"mute": [], "tratto": []}
        wd = differ(wear, py["wear"])
        curve = (got["dynamic"] is not None, py["dynamic"] is not None)
        print(f"   the level's curve: {'moves inside notes' if curve[1] else 'flat in every note'}"
              f"{'' if curve[0] == curve[1] else '  DIFFERS (the session: ' + str(curve[0]) + ')'}"
              f"; the mute over {len(py['wear']['mute'])} passage(s), the wood over "
              f"{len(py['wear']['tratto'])}: {'the same' if not wd else 'DIFFERS'}")  # fmt: skip
        for d in wd[:6]:
            print("   ", d)
        ok &= not wd and curve[0] == curve[1]
        if curve[0] and curve[1]:
            # the session's own segments against this side's, then the session's are the ones
            # sampled: both sides' controls the same to the bit (the points' last bits differ
            # by how each side adds a note's quarters)
            sd = near(got["dynamic"]["segs"], py["segs"], 1e-9)
            print(f"   the level's points through {len(py['segs'])} notes: "
                  f"{'the same to 1e-9' if not sd else 'DIFFER'}")  # fmt: skip
            for d in sd[:6]:
                print("   ", d)
            ok &= not sd
            py["dynamic"] = dynamic_samples(got["dynamic"]["segs"], py["n_curve"], py["fs"])
        if a.request_only:
            sys.exit(0 if ok else 1)

        import pyloudnorm as pyln
        import soundfile as sf
        from scipy.signal import resample_poly

        from tutti.strings import spec

        m = ps.instrument_module(instrument)
        curve_kw = {} if py["dynamic"] is None else {"dynamic": py["dynamic"]}
        ctl = m.perform(py["events"], py["seconds"], seed=a.seed, **py["kw"], **curve_kw)
        fs_sim = round(py["fs"])
        mute_kg = float(m.MUTE_KG)
        module = spliced(lambda mu, tr: m.simulate(ctl, mute_kg=mute_kg if mu else 0.0,
                                                   tratto=tr)["radiated"],
                         py["wear"], py["seconds"], fs_sim)  # fmt: skip
        frozen = spliced(lambda mu, tr: spec.simulate(instrument, ctl,
                                                      mute_kg=mute_kg if mu else 0.0,
                                                      tratto=tr)["radiated"],
                         py["wear"], py["seconds"], fs_sim)  # fmt: skip
        module48 = resample_poly(module, 48_000, fs_sim)
        frozen48 = resample_poly(frozen, 48_000, fs_sim)

        req = Path(work) / "take.json"
        req.write_text(take_text, encoding="utf-8", newline="\n")
        raw = Path(work) / "raw.wav"
        tutti("play", req, "--instrument", instrument, "-o", raw, "--raw")
        ours_raw = sf.read(raw, dtype="float64")[0]
        print("2. the engine's sound, 48 kHz before the loudness:")
        ok &= compare("the session against the frozen instrument (spec.simulate)", ours_raw,
                      frozen48)  # fmt: skip
        compare("the frozen instrument against the module's route (numpy's body step)",
                frozen48, module48)  # fmt: skip

        meter = pyln.Meter(48_000)
        heard = pyln.normalize.loudness(module48, meter.integrated_loudness(module48), LUFS)
        take = Path(work) / "take.wav"
        told = tutti("render", score, "--part", part, "--knobs", knobs, "-o", take).strip()
        for line in told.splitlines():
            print("  ", line)
        found = re.search(r"in (\d+) pieces?", told)
        pieces = int(found.group(1)) if found else 1
        firsts = [int(x) for x in re.findall(r"notes (\d+)\.\.", told)]
        ours = sf.read(take, dtype="float64")[0]
        print("3. the take as heard, 48 kHz at -20 LUFS:")
        compare("the session against the module's route, scipy and pyloudnorm", ours, heard)
        frozen_heard = pyln.normalize.loudness(frozen48, meter.integrated_loudness(frozen48), LUFS)
        same = compare("the session against the frozen instrument, scipy and pyloudnorm", ours,
                       frozen_heard)  # fmt: skip
        if pieces == 1:
            ok &= same
        else:
            # a take cut into pieces (the session's render.rs: each piece a take of its own,
            # so an edit re-renders only its piece) is another performance after the first
            # cut: the player's draws start again in each piece. Held per note below.
            print(f"   the take is {pieces} pieces joined: not the same samples as one take, "
                  "by design; judged per note (4)")  # fmt: skip
        print(f"   loudness: the session's take {meter.integrated_loudness(ours):.3f} LUFS")
        # the module's route differs by its body step's round-off (numpy's against Rust's),
        # which grows over a take: held per note instead (STRINGS_RUST_PLAN.md decision 7)
        from tutti.woodwind.air import yin_track

        # one row a note (a chord's keys share an onset: its top note stands for it)
        on, ends = {}, {}
        for e in py["events"]:
            if e.on:
                on[e.t_s] = max(e.midi, on.get(e.t_s, 0))
        t_on = sorted(on)
        for t0 in t_on:
            # its own key going up (joined notes' keys overlap: the next key up is the note
            # before's)
            ends[t0] = min(e.t_s for e in py["events"]
                           if not e.on and e.midi == on[t0] and e.t_s > t0)  # fmt: skip
        second = sorted(firsts)[1] if len(firsts) > 1 else len(t_on)
        rows = []
        for k, t0 in enumerate(t_on):
            i0, i1 = int((t0 + 0.05) * 48_000), int(ends[t0] * 48_000)
            if i1 - i0 < 2_400:
                continue
            f = 440.0 * 2 ** ((on[t0] - 69) / 12)
            med = []
            for y in (ours, heard):
                _t, f0, _r = yin_track(y[i0:i1], 48_000, fmin=0.7 * f, fmax=1.4 * f,
                                       frame_s=max(0.02, 3 / f))  # fmt: skip
                med.append(float(np.nanmedian(f0)))
            rows.append((k, t0, on[t0], db(ours[i0:i1], heard[i0:i1]),
                         1200 * np.log2(med[0] / med[1]), py["plain"][k], k < second))  # fmt: skip
        held = [r for r in rows if r[5]]
        lv = np.asarray([r[3] for r in held])
        cents = np.asarray([r[4] for r in held])
        first = np.asarray([r[6] for r in held])
        print(f"4. per note, the session against the module's route: {len(held)} plain notes, "
              f"the level within {np.max(np.abs(lv)):.2f} dB (median {np.median(np.abs(lv)):.2f})"
              f", the pitch within {np.nanmax(np.abs(cents)):.2f} c "
              f"(median {np.nanmedian(np.abs(cents)):.2f})")  # fmt: skip
        other = [r for r in rows if not r[5]]
        if other:
            print(f"   {len(other)} notes with an articulation of their own, not held: the level "
                  f"within {max(abs(r[3]) for r in other):.2f} dB")  # fmt: skip
        if a.notes:
            for _k, t0, midi, x, c, is_plain, _f in rows:
                print(f"   {t0 - LEAD_S:6.2f} s  midi {midi}: {x:+.2f} dB, {c:+.2f} c"
                      f"{'' if is_plain else '  (articulated)'}")  # fmt: skip
        # the first piece is the whole take's own start (its level within 1 dB); a later piece
        # is another performance, and another seed moves a note's level as much (design: 3 dB;
        # violin_articulations.ly, 25 notes: after a cut within 1.65 dB, median 0.50; the whole
        # take at seed 2 against seed 1 within 3.36 dB, median 0.36)
        ok &= bool(np.max(np.abs(lv[first]), initial=0.0) < 1.0)
        ok &= bool(np.max(np.abs(lv[~first]), initial=0.0) < 3.0)
        if first.any():
            ok &= bool(np.nanmax(np.abs(cents[first])) < 3.0)
        if not first.all():
            # the player's intonation is one draw a note from the take's seed (player.json's
            # INTONATION_CENTS, an sd): a piece draws from the start again
            sd = float(json.loads(
                (REPO / "config" / "strings" / instrument / "player.json")
                .read_text(encoding="utf-8"))["constants"]["INTONATION_CENTS"])  # fmt: skip
            late = float(np.nanmax(np.abs(cents[~first])))
            print(f"   up to the first cut ({int(first.sum())} notes) the pitch within "
                  f"{np.nanmax(np.abs(cents[first])) if first.any() else 0.0:.2f} c; after it "
                  f"({int((~first).sum())} notes) within {late:.2f} c: each piece draws the "
                  f"player's intonation again (sd {sd} c a note, so two draws differ by "
                  f"{sd * 2**0.5:.1f} c sd)")  # fmt: skip
            ok &= late < 4 * sd * 2**0.5
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
