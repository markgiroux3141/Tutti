"""The viola's articulations (docs/strings/VIOLA_PLAN.md "VA7 articulations"): the
violinist's player and score marks, as the cello's pass fitted them
(scripts/strings/cello_articulations.py, this script's pattern), run on the violist
(``viola.playing()``, ``violin_meditation.play(instrument="viola")``) and fitted to the
Philharmonia violist's files.

The invented phrases are the cello's an octave up (the viola's strings are the cello's an octave
higher, so each note keeps its string); the reference pitches are the violist's own files'.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe \
        scripts/strings/viola_articulations.py MODE [--only KIND ...] [--kinds ...] [--workers 3]

MODE: ``baseline`` (every articulation as inherited, -> articulations/baseline/), ``reference`` (his
strokes, tremolos, trills -> reference.json), ``colour`` (his timbre techniques against his ordinary
notes -> colour.json), ``notes`` (the model on his notes, ``--set NAME=VALUE`` on
``viola.PROFILE``), ``listen`` (``--only KIND``: invented phrases beside his files, -20 LUFS,
seed 7), ``ab``.
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import json
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
# the viola's import registers its analysis settings (``philharmonia.ANALYSIS["viola"]``), here and
# in every pool worker (they re-import this module)
import tutti.strings.viola.viola  # noqa: E402, F401

OUT = ROOT / "reports" / "strings" / "viola" / "articulations"
SEED = 7
MF = 0.5
# the ordinary phrase: C major up and back over the C, G and D strings' first position (our own)
PHRASE = ["C4", "E4", "G4", "C5", "E5", "D5", "C5", "B4", "A4", "G4", "F4", "E4", "D4", "C4"]


def piece(notes, tempo=84.0, vel=MF):
    """A ``score.Piece`` from (pitch, beats, stroke, flags), 4 beats a bar."""
    from tutti.strings.violin import score

    bars, out, beat, bar = [], [], 0.0, 1
    for nt in notes:
        out.append(nt)
        beat += nt[1]
        if beat >= 4.0 - 1e-9:
            bars.append((bar, out))
            out, beat, bar = [], 0.0, bar + 1
    if out:
        bars.append((bar, out))
    return score.Piece(bars, [(1, 0, vel), (bar + 1, 0, vel)], tempo)


def phrase(flags: str = "", pairs: bool = True, vel: float = MF, beats: float = 1.0):
    n = len(PHRASE)
    return piece(
        [
            (p, beats if k < n - 1 else 2 * beats, (k // 2) if pairs else k, flags)
            for k, p in enumerate(PHRASE)
        ],
        vel=vel,
    )


# a lyrical line (the vibrato takes): long notes, eighths in passagework, an A3 held
LYRICAL = [
    ("D4", 2.0, 0),
    ("F#4", 1.0, 1),
    ("A4", 1.0, 2),
    ("D5", 3.0, 3),
    ("C#5", 0.5, 4),
    ("B4", 0.5, 4),
    ("A4", 2.0, 5),
    ("G4", 1.0, 6),
    ("F#4", 1.0, 7),
    ("A3", 0.5, 8),
    ("B3", 0.5, 8),
    ("C#4", 0.5, 8),
    ("D4", 0.5, 8),
    ("E4", 0.5, 9),
    ("F#4", 0.5, 9),
    ("G4", 0.5, 9),
    ("A4", 0.5, 9),
    ("D4", 4.0, 10),
]


def lyrical(flags: str = ""):
    return piece([(n, b, st, flags) for n, b, st in LYRICAL], 66.0, 0.5)


def each(names, beats, flags, vel=MF, tempo=84.0, slur=1):
    return piece([(p, beats, k // slur, flags) for k, p in enumerate(names)], tempo, vel)


def takes() -> dict:
    """name -> (the piece, what it checks, play's options)."""
    return {
        "ordinary": (phrase(), "the reference phrase, slurred in pairs", {}),
        "tremolo": (
            each(["G3", "D4", "A4", "E5"], 2.0, "trem", tempo=72),
            "bowed tremolo, unmeasured (his TREMOLO_RATE, the cello's TREMOLO_FORCE x 0.6)",
            {},
        ),
        "tremolo_pp": (
            each(["G3", "D4", "A4", "E5"], 2.0, "trem", vel=0.2, tempo=72),
            "bowed tremolo at pp",
            {},
        ),
        "trill": (
            each(["D4", "G4", "C5", "F5"], 2.0, "tr", vel=0.4, tempo=72),
            "trills a whole tone up (TRILL_RATE 12.55, his)",
            {},
        ),
        "trill_minor": (
            piece(
                [
                    ("E4", 2.0, 0, "tr:F4"),
                    ("A4", 2.0, 1, "tr:Bb4"),
                    ("B4", 2.0, 2, "tr:C5"),
                    ("E5", 2.0, 3, "tr:F5"),
                ],  # fmt: skip
                72.0,
                0.4,
            ),
            "trills a semitone up",
            {},
        ),
        "staccato": (phrase(".", pairs=False, beats=0.5), "staccato eighths, each its own bow", {}),
        "martele": (
            each(["D4", "D4", "A4", "A4", "D5", "D5", "A4", "D4"], 1.0, "mart", vel=0.7),
            "martelé quarters at f",
            {},
        ),
        "accent": (phrase(">", pairs=False), "accented quarters, each its own bow", {}),
        "portato": (
            each(PHRASE, 1.0, ".", slur=4),
            "dots under slurs of four (a louré, PORTATO_MIN_SPEED)",
            {},
        ),
        "double_stops": (
            each(["C3/G3", "G3/D4", "D4/A4", "C4/A4", "E4/C5", "F4/D5", "C4/E4", "D4/F4"], 2.0, ""),
            "held pairs: open fifths, sixths, thirds",
            {},
        ),
        "chords": (
            piece(
                [
                    ("G3/D4/B4", 2.0, 0, ""),
                    ("C3/G3/E4/C5", 2.0, 1, ""),
                    ("D4/A4/F#5", 2.0, 2, ""),
                    ("G3/D4/B4/G5", 4.0, 3, ""),
                ],  # fmt: skip
                72.0,
                0.7,
            ),
            "rolled three- and four-note chords at f",
            {},
        ),
        "harmonics": (
            each(["C4", "G4", "D5", "A5", "E6", "A6"], 2.0, "harm", tempo=72),
            "natural harmonics (the player's lowest partial that sounds the note)",
            {},
        ),
        "artificial": (
            each(["E6", "F#6", "A6", "C7"], 2.0, "aharm", tempo=72),
            "artificial harmonics (stopped two octaves under, touched a fourth above)",
            {},
        ),
        "ponticello": (phrase("pont"), "sul ponticello (PONT_X_M 5 mm, PONT_FORCE x 0.7)", {}),
        "tasto": (phrase("tasto"), "sul tasto (TASTO_X_M 55 mm)", {}),
        "flautando": (phrase("flaut"), "flautando (the tasto place, force x 0.5, speed x 1.5)", {}),
        "mute": (phrase(), "con sordino (the viola's mute: 4 g on a 1.3 kHz clip)", {"mute": True}),
        "spiccato": (
            phrase("spicc", pairs=False, beats=0.5),
            "spiccato eighths (~2.8 a second at 84 bpm)",
            {},
        ),
        "spiccato_fast": (
            each(PHRASE * 2, 0.5, "spicc", tempo=120),
            "spiccato eighths at 120 bpm (4 a second)",
            {},
        ),
        "ricochet": (
            each(
                ["D4", "E4", "F4", "G4", "A4", "G4", "F4", "E4"] * 2, 0.25, "ric", tempo=120, slur=4
            ),  # fmt: skip
            "ricochet: four notes a throw, 8 a second (120 bpm)",
            {},
        ),
        "pizz": (
            each(
                ["C3", "E3", "G3", "A3", "F3", "A3", "C4", "D4", "G3", "B3", "D4", "F4", "C4"],
                1.0,
                "z",
                tempo=100,
            ),  # fmt: skip
            "pizzicato, a walking line",
            {},
        ),
        "lh_pizz": (
            piece(
                [
                    ("A4", 1.0, 0, ""),
                    ("D4", 1.0, 1, "+"),
                    ("A4", 1.0, 2, ""),
                    ("G3", 1.0, 3, "+"),
                    ("D4", 1.0, 4, ""),
                    ("C3", 1.0, 5, "+"),
                    ("G3", 2.0, 6, ""),
                ],  # fmt: skip
                84.0,
            ),
            "left-hand pizzicato on open strings between bowed notes",
            {},
        ),
        "slides": (
            piece(
                [
                    ("C4", 2.0, 0, ""),
                    ("G4", 2.0, 0, "port"),
                    ("D4", 2.0, 1, ""),
                    ("A4", 2.0, 1, "port sul:D"),
                    ("F4", 2.0, 2, ""),
                    ("C5", 2.0, 2, "port"),
                ],  # fmt: skip
                72.0,
            ),
            "expressive slides (port), one with a string mark (sul:D)",
            {},
        ),
        "sul_string": (
            each(["G4", "A4", "B4", "C5", "D5"], 1.0, "sul:G"),
            "a string mark: the line on the G string (``player.STRING_NAMES``)",
            {},
        ),
    }


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _measures(name: str, res: dict, ordinary: dict | None) -> dict:
    """The articulation's own measures on the take (``res``: ``play``'s summary with ``_out``)."""
    import cello_texture as tx

    from tutti.strings.violin import engine as en
    from tutti.strings.violin import philharmonia as ph

    fs = en.FS_SIM
    x = res["_out"]["radiated"]
    sch = res["_schedule"]
    m: dict = {}
    per = tx.periodicity(x, fs)
    if per.size:
        m["rough_frames"] = round(float(np.mean(per < 0.95)), 3)
    spans = [(nt["t"], nt["end"], nt["midi"]) for nt in res["note_times"]]
    if sch.tremolo:
        rows = []
        for a, b, _r in sch.tremolo:
            mm = next(mi for t, _e, mi in spans if abs(t - a) < 1e-6)
            seg = x[int(a * fs) : int(b * fs)]
            r = ph.tremolo(seg, fs, instrument="viola")
            rows.append({"midi": mm, "rate_hz": r.get("rate_hz"), "swing_db": r.get("swing_db")})
        m["tremolo"] = rows
    if sch.trills:
        rows = []
        for a, b, aux, _r, *_h in sch.trills:
            mm = next(mi for t, _e, mi in spans if abs(t - a) < 1e-6)
            seg = x[int(a * fs) : int(b * fs)]
            r = ph.trill_track(seg, fs, _f0(min(mm, aux)))
            rows.append({"midi": mm, "aux": aux, **r})
        m["trill"] = rows
    kinds = {k for _a, _b, k in sch.articulations}
    if kinds & {"staccato", "martele", "accent", "spiccato"}:
        m["articulated"] = ph.articulated(x, fs, instrument="viola")
        m["envelope_db"] = ph.stroke_envelope(x, fs, span_s=ENV_SPAN_S, instrument="viola")
    if kinds & {"harmonic", "artificial"}:
        rows = []
        for a, b, mm in spans:
            seg = x[int(a * fs) : int(b * fs)]
            rows.append({"midi": mm, **ph.harmonicity(seg, fs, _f0(mm), instrument="viola")})
        m["harmonicity"] = rows
    if ordinary and (kinds & {"ponticello", "tasto", "flautando"} or name == "mute"):
        rows = []
        for (a, b, mm), (oa, ob, om) in zip(spans, ordinary["spans"], strict=False):
            if mm != om:
                continue
            s = ph.spectrum(x[int(a * fs) : int(b * fs)], fs, _f0(mm), instrument="viola")
            o = ph.spectrum(
                ordinary["x"][int(oa * fs) : int(ob * fs)], fs, _f0(mm), instrument="viola"
            )
            if s and o:
                rows.append(
                    {
                        "midi": mm,
                        "centroid_ratio": round(s["centroid_hz"] / o["centroid_hz"], 3),
                        "h1_diff_db": round(s["harm_db"][0] - o["harm_db"][0], 2),
                        "floor_diff_db": round(s["floor_db"] - o["floor_db"], 2),
                    }
                )
        if rows:
            m["vs_ordinary"] = {
                "notes": len(rows),
                **{
                    k: round(float(np.median([r[k] for r in rows])), 3)
                    for k in ("centroid_ratio", "h1_diff_db", "floor_diff_db")
                },
            }
    return m


def _take(job: tuple) -> dict:
    name, ord_path = job
    import fable_cello_listen as li
    import violin_meditation as vm

    from tutti.strings.viola import viola as ce
    from tutti.strings.violin import engine as en

    pc, what, opts = takes()[name]
    out_dir = OUT / "baseline" / "takes"
    row = {"name": name, "what": what}
    try:
        res = vm.play(
            pc,
            (1, 99),
            name,
            out_dir,
            seed=SEED,
            mute_kg=ce.MUTE_KG if opts.get("mute") else 0.0,
            instrument="viola",
        )
    except Exception as e:  # noqa: BLE001 - the baseline records what breaks
        row["error"] = f"{type(e).__name__}: {e}"
        row["traceback"] = traceback.format_exc(limit=6)
        return row
    timed = [n for n in res["notes"] if n["motion"] != "short"]
    row["notes"] = len(res["notes"])
    row["helmholtz_share"] = round(res["helmholtz_share"], 3) if timed else None
    row["motions"] = [f"{n['midi']}{n.get('string', '')}:{n['motion']}" for n in res["notes"]]
    row["settled_90ms_share"] = round(res["settled_90ms_share"], 3) if timed else None
    row["spl_db"] = res.get("spl_db")
    ordinary = None
    if name != "ordinary" and ord_path and Path(ord_path).exists():
        z = np.load(ord_path, allow_pickle=True)
        ordinary = {"x": z["radiated"], "spans": [tuple(s) for s in z["spans"]]}
    row["measures"] = _measures(name, res, ordinary)
    if name == "ordinary":
        np.savez_compressed(
            OUT / "baseline" / "ordinary_spans.npz",
            radiated=res["_out"]["radiated"],
            spans=np.array([(n["t"], n["end"], n["midi"]) for n in res["note_times"]]),
        )
    li.OUT = OUT / "baseline" / "listen"
    li.OUT.mkdir(parents=True, exist_ok=True)
    li.write(f"model_{name}", ce.to_wav(res["_out"]["radiated"], 48000).astype(float))
    row["seconds"] = round(res["_out"]["radiated"].size / en.FS_SIM, 2)
    return row


def baseline(only: list[str], workers: int) -> dict:
    import os

    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    (OUT / "baseline").mkdir(parents=True, exist_ok=True)
    ord_path = OUT / "baseline" / "ordinary_spans.npz"
    rows = {}
    if "ordinary" in only or not ord_path.exists():
        rows["ordinary"] = _take(("ordinary", None))
        print("ordinary", rows["ordinary"].get("helmholtz_share"), flush=True)
    rest = [n for n in only if n != "ordinary"]
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(_take, [(n, str(ord_path)) for n in rest]):
            rows[r["name"]] = r
            print(r["name"], r.get("error") or r.get("helmholtz_share"), flush=True)
    path = OUT / "baseline" / "baseline.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update(rows)
    path.write_text(json.dumps(old, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    return old


# -- the violist (the Philharmonia's, one player: ``philharmonia.samples(instrument="viola")``)

DYN_ORDER = ("pianissimo", "piano", "mezzo-piano", "mezzo-forte", "forte", "fortissimo")
LENGTH_RANK = {"1": 0, "15": 1, "long": 2, "05": 3, "025": 4}
# the phrases' repeated-note techniques (no martelé in the set: au talon, at the frog and ff, is the
# nearest stroke)
STROKE_FIGS = ("ioi_s", "attack_s", "fall10_s", "end_db")
STROKES = ("arco-staccato", "arco-spiccato", "arco-detache", "arco-legato", "arco-au-talon")


def ordinary_notes() -> dict:
    """The violist's ordinary (arco-normal) note per (midi, dynamic): the 1 s one first."""
    from tutti.strings.violin import philharmonia as ph

    best: dict = {}
    for s in ph.samples("arco-normal", instrument="viola"):
        r = LENGTH_RANK.get(s.length)
        if r is None:
            continue
        k = (s.midi, s.dynamic)
        if k not in best or r < best[k][0]:
            best[k] = (r, s)
    return {k: v[1] for k, v in best.items()}


def nearest_ordinary(normal: dict, midi: int, dyn: str):
    i = DYN_ORDER.index(dyn) if dyn in DYN_ORDER else 3
    for d in sorted(DYN_ORDER, key=lambda d: abs(DYN_ORDER.index(d) - i)):
        if (midi, d) in normal:
            return normal[(midi, d)], d
    return None, None


def _vs(a: dict, b: dict) -> dict:
    return {
        "centroid_ratio": round(a["centroid_hz"] / b["centroid_hz"], 3),
        "h1_diff_db": round(a["harm_db"][0] - b["harm_db"][0], 2),
        "harm_diff_db": [round(p - q, 2) for p, q in zip(a["harm_db"], b["harm_db"], strict=True)],
        "floor_diff_db": round(a["floor_db"] - b["floor_db"], 2),
    }


def _q(v, nd=3):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return [round(float(x), nd) for x in np.percentile(v, (25, 50, 75))] if v else None


def reference() -> dict:
    from tutti.strings.violin import philharmonia as ph

    normal = ordinary_notes()
    res: dict = {"tremolo": [], "tremolo_notes": [], "trill": [], "strokes": {}}
    # tremolo: each phrase whole, then note by note against the ordinary note at its pitch
    for s in ph.samples("arco-tremolo", instrument="viola"):
        x, fs = ph.load(s)
        f0 = _f0(s.midi)
        res["tremolo"].append(
            {"note": s.note, "dynamic": s.dynamic, **ph.tremolo(x, fs, instrument="viola")}
        )
        for a, b, m in ph.phrase_notes(x, fs, f0 / 2 ** (13 / 12), f0 * 2 ** (25 / 12)):
            if b - a < 0.3:
                continue
            seg = x[int(a * fs) : int(b * fs)]
            row = {"phrase": s.note, "dynamic": s.dynamic, "midi": m, "seconds": round(b - a, 2)}
            row.update(ph.tremolo(seg, fs, instrument="viola"))
            ref, ref_dyn = nearest_ordinary(normal, m, s.dynamic)
            sp = ph.spectrum(seg, fs, _f0(m), instrument="viola")
            if ref is not None and sp:
                xo, fso = ph.load(ref)
                so = ph.spectrum(xo, fso, _f0(m), instrument="viola")
                if so:
                    row.update(_vs(sp, so))
                    row["ref"] = f"{ref.note} {ref.length} {ref_dyn}"
            res["tremolo_notes"].append(row)
    tn = [r for r in res["tremolo_notes"] if "centroid_ratio" in r]
    res["tremolo_summary"] = {
        "phrase_rate_hz": {
            d: _q([r["rate_hz"] for r in res["tremolo"] if r["dynamic"] == d], 2)
            for d in sorted({r["dynamic"] for r in res["tremolo"]})
        },
        "note_rate_hz": _q([r["rate_hz"] for r in res["tremolo_notes"]], 2),
        "note_swing_db": _q([r["swing_db"][1] for r in res["tremolo_notes"] if "swing_db" in r], 2),
        "pairs": len(tn),
        "centroid_ratio": _q([r["centroid_ratio"] for r in tn]),
        "h1_diff_db": _q([r["h1_diff_db"] for r in tn], 2),
        "floor_diff_db": _q([r["floor_diff_db"] for r in tn], 2),
    }
    # trills: the notes from the track (``trill_track``), the bands' reading beside it
    for tech, semis in (("arco-major-trill", 2), ("arco-minor-trill", 1)):
        for s in ph.samples(tech, instrument="viola"):
            x, fs = ph.load(s)
            f0 = _f0(s.midi)
            row = {"kind": tech[5:10], "note": s.note, "length": s.length, "dynamic": s.dynamic}
            row["track"] = ph.trill_track(x, fs, f0)
            b = ph.trill(x, fs, f0, f0 * 2 ** (semis / 12))
            row["bands"] = {k: b.get(k) for k in ("rate_hz", "transition_s", "depth_db")}
            res["trill"].append(row)
    ok = [r for r in res["trill"] if np.isfinite(r["track"].get("rate_hz", np.nan))]
    res["trill_summary"] = {
        "read": len(ok),
        "of": len(res["trill"]),
        "rate_hz": _q([r["track"]["rate_hz"] for r in ok], 2),
        "transition_s": _q([r["track"]["transition_s"] for r in ok], 4),
        "by_kind": {
            k: _q([r["track"]["rate_hz"] for r in ok if r["kind"] == k], 2)
            for k in ("major", "minor")
        },
    }
    # repeated notes, each phrase as the violinist's (``articulated``, ``stroke_envelope``)
    for tech in STROKES:
        rows = []
        for s in ph.samples(tech, instrument="viola"):
            if s.length != "phrase":
                continue
            x, fs = ph.load(s)
            r = ph.articulated(x, fs, instrument="viola")
            if r.get("notes"):
                r["envelope_db"] = ph.stroke_envelope(x, fs, span_s=ENV_SPAN_S, instrument="viola")
                rows.append({"note": s.note, "dynamic": s.dynamic, **r})
        if rows:
            res["strokes"][tech] = {
                "phrases": len(rows),
                **{k: _q([r[k] for r in rows]) for k in STROKE_FIGS},
                "envelope_db": _median_env([r["envelope_db"] for r in rows]),
                "rows": rows,
            }
    return res


# -- the model on the violist's notes, measured as his (``notes``)

DYN_VEL = {"pianissimo": 0.2, "piano": 0.3, "mezzo-piano": 0.4, "mezzo-forte": 0.5, "forte": 0.7}
DYN_VEL["fortissimo"] = 0.9
# tremolo: pitches his tremolo phrases hold (``reference``'s notes, G3-D5 at ff, E5-F5 at mf)
TREMOLO_NOTES = [(m, "fortissimo") for m in (55, 58, 61, 69, 74)] + [
    (m, "mezzo-forte") for m in (64, 69, 76, 77)
]
TREMOLO_DYNS = ("mezzo-forte", "fortissimo")
TREMOLO_S = 1.5
# colour marks: held notes at his files' pitches and dynamic (his three C3 phrases, all mf), each
# beside an ordinary note there (``reports/strings/viola/articulations/colour.json``, his against
# his ordinary notes)
COLOUR_NOTES = {
    "tasto": ([48, 49, 51, 54, 58, 63, 64, 69, 72], "mezzo-forte", "arco-sul-tasto"),
    "ponticello": ([48, 54, 56, 59, 62, 64, 66, 69], "mezzo-forte", "arco-sul-ponticello"),
    "flautando": ([48, 49, 51, 54, 58, 63, 64, 69, 72], "mezzo-forte", None),
    # col legno tratto: his phrase's pitches (``viola.simulate(tratto=True)``)
    "tratto": ([54, 58, 60, 63, 64, 65, 69, 72], "mezzo-forte", "arco-col-legno-tratto"),
    # harmonics: his files sounding their named pitch (``colour.json``), a spread of them
    "harmonic": ([67, 72, 74, 76, 79, 81, 83, 88], "mezzo-forte", "natural-harmonic"),
    "artificial": ([72, 75, 79, 82, 84, 88, 93], "mezzo-forte", "artificial-harmonic"),
}
# trills: his trills (41 single 1 s notes at mf, the trill's lower note named; 38 read), a spread
# of them over the four strings, the interval by kind
TRILLS = [("C3", 2), ("G3", 2), ("C4", 2), ("E4", 2), ("G4", 2), ("D5", 2), ("F5", 2),
          ("C#3", 1), ("F#3", 1), ("B3", 1), ("A4", 1), ("E5", 1)]  # fmt: skip
TRILL_DYN = "mezzo-forte"
# repeated notes at his phrases' spacing (``reference`` medians), on his phrases' first notes
STROKE_IOI_S = {"staccato": 0.304, "detache": 0.919, "martele": 0.328, "spiccato": 0.225}
# martelé has no file of his: au talon (ff, at the frog, 0.33 s apart) is the nearest stroke
STROKE_DYN = {"staccato": "mezzo-forte", "detache": "mezzo-forte", "martele": "fortissimo",
              "spiccato": "mezzo-forte"}  # fmt: skip
STROKE_TECH = {"staccato": "arco-staccato", "detache": "arco-detache", "martele": "arco-au-talon",
               "spiccato": "arco-spiccato"}  # fmt: skip
STROKE_NOTES = ["C3", "F3", "G3", "C4", "D4", "G4", "D5", "E5"]
LEAD_S = 0.3
# the strokes' envelopes over the violist's spacing (his staccato 0.30 s apart, spiccato 0.225)
ENV_SPAN_S = 0.30


# the violist's techniques (his harmonics are two sets, natural and artificial; the cellist's one
# "arco-harmonic")
COLOUR_TECHS = ("arco-sul-tasto", "arco-sul-ponticello", "con-sord", "natural-harmonic",
                "artificial-harmonic", "molto-vibrato", "non-vibrato", "arco-au-talon",
                "arco-col-legno-tratto", "arco-spiccato", "arco-detache",
                "arco-legato")  # fmt: skip


def colour_reference() -> dict:
    """The violist's timbre techniques note by note against his ordinary notes (step 4's reference,
    -> ``colour.json``): each note's spectrum (``philharmonia.spectrum``) against his ordinary note
    nearest in pitch and dynamic (``nearest_ordinary``), the third-octave bands' difference
    (``philharmonia.thirds``); a harmonic's speaking (``philharmonia.harmonicity``) on the files
    sounding their named pitch (its first harmonic within 15 dB of the strongest)."""
    from tutti.strings.violin import philharmonia as ph

    normal = ordinary_notes()
    res = {}
    for tech in COLOUR_TECHS:
        rows = []
        for s in ph.samples(tech, instrument="viola"):
            x, fs = ph.load(s)
            f0 = _f0(s.midi)
            if s.length == "phrase":
                segs = ph.phrase_notes(x, fs, f0 / 2 ** (13 / 12), f0 * 2 ** (25 / 12), min_s=0.3)
            else:
                t, db = ph.envelope_db(x, fs)
                sl = ph.active(t, db, trim_s=0.05)
                segs = [(t[sl.start], t[sl.stop - 1], s.midi)]
            for a, b, m in segs:
                seg = x[int(a * fs) : int(b * fs)]
                sp = ph.spectrum(seg, fs, _f0(m), instrument="viola")
                if not sp:
                    continue
                h = sp["harm_db"]
                row = {"file": f"{s.note} {s.length} {s.dynamic}", "midi": m,
                       "seconds": round(b - a, 2)}  # fmt: skip
                if tech.endswith("harmonic"):
                    row["named_pitch"] = bool(h[0] > max(h) - 15)
                    row.update(ph.harmonicity(seg, fs, _f0(m), instrument="viola"))
                dyn = s.dynamic if s.dynamic != "cresc-decresc" else "mezzo-forte"
                ref, rd = nearest_ordinary(normal, m, dyn)
                if ref is not None:
                    xo, fso = ph.load(ref)
                    so = ph.spectrum(xo, fso, _f0(m), instrument="viola")
                    if so:
                        row.update(_vs(sp, so))
                        to, tt = ph.thirds(xo, fso), ph.thirds(seg, fs)
                        row["thirds_diff_db"] = {k: round(tt[k] - to[k], 2) for k in to}
                        row["ref"] = f"{ref.note} {ref.length} {rd}"
                rows.append(row)
        pr = [r for r in rows if "centroid_ratio" in r and r.get("named_pitch", True)]
        summ: dict = {"notes": len(rows), "pairs": len(pr)}
        if pr:
            summ.update({k: _q([r[k] for r in pr]) for k in ("centroid_ratio", "h1_diff_db",
                                                              "floor_diff_db")})  # fmt: skip
            bands = pr[0]["thirds_diff_db"].keys()
            summ["thirds_diff_db"] = {
                k: round(float(np.median([r["thirds_diff_db"][k] for r in pr])), 1) for k in bands
            }
        if tech.endswith("harmonic"):
            ok = [r for r in rows if r["named_pitch"]]
            summ["named"] = len(ok)
            summ["speaks"] = round(float(np.mean([r["speaks"] for r in ok])), 3) if ok else None
        res[tech] = {"summary": summ, "rows": rows}
        print(tech, json.dumps(summ), flush=True)
    (OUT / "colour.json").write_text(
        json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    return res


def _note_run(job: tuple) -> dict:
    kind, note, dyn, settings, seed = job
    import importlib

    import cello_texture as tx

    from tutti.strings.viola import viola as ce
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import philharmonia as ph
    from tutti.strings.violin import player, score
    from tutti.woodwind.air import Event

    importlib.reload(player)  # pool workers keep module state
    saved = dict(ce.PROFILE)
    saved_finger = ce.FINGER
    saved_tratto = (ce.TRATTO_WOOD, ce.TRATTO_HAIR)
    for kv in settings:  # NAME=VALUE: a viola.PROFILE entry or a player constant for the job
        k, v = kv.split("=")
        if k == "FINGER":  # the stop, (k N/m, r kg/s): viola.set_finger
            ce.set_finger(**dict(zip(("k_n_m", "r_n_s_m"), ast.literal_eval(v), strict=True)))
            continue
        if k in ("TRATTO_WOOD", "TRATTO_HAIR"):  # col legno tratto's friction
            setattr(ce, k, ast.literal_eval(v))
            continue
        ce.PROFILE[k] = ast.literal_eval(v)  # a number, or a tuple (a map)
    try:
        m = score.midi(note) if isinstance(note, str) else int(note)
        vel = DYN_VEL[dyn]
        fs = en.FS_SIM
        kw: dict = {}
        if kind in STROKE_IOI_S:
            ioi = STROKE_IOI_S[kind]
            starts = [LEAD_S + k * ioi for k in range(6)]
            events = []
            for a in starts:
                events += [Event(a, m, True, vel), Event(a + ioi + 0.01, m, False)]
            t1 = starts[-1] + ioi
            kw["strokes"] = [(a, a + ioi) for a in starts]
            if kind != "detache":
                kw["articulations"] = [(a, a + ioi, kind) for a in starts]
        else:
            dur = 1.0 if kind.startswith("trill") else TREMOLO_S
            t0, t1 = LEAD_S, LEAD_S + dur
            events = [Event(t0, m, True, vel), Event(t1, m, False)]
            if kind == "tremolo":
                kw["tremolo"] = [(t0, t1, None)]
            elif kind in COLOUR_NOTES and kind != "tratto":
                kw["articulations"] = [(t0, t1, kind)]
            elif kind.startswith("trill"):
                kw["trills"] = [(t0, t1, m + int(kind[-1]), None)]
        ctl, plan = ce.perform_plan(events, t1 + 0.5, seed=seed, **kw)
        out = ce.simulate(ctl, tratto=kind == "tratto")
        x = out["radiated"]
        p = plan.notes[0][2]
        res = {"kind": kind, "note": note, "midi": m, "dynamic": dyn, "seed": seed, "set": settings}
        res["string"] = "CGDA"[p.string]
        dv = out["slip"][:, p.string] * np.sign(ctl.bow_v_m_s + 1e-12)
        if kind in ("tremolo", "normal") or kind in COLOUR_NOTES:
            seg = x[int(LEAD_S * fs) : int((LEAD_S + TREMOLO_S) * fs)]
            res["spectrum"] = ph.spectrum(seg, fs, _f0(m), instrument="viola")
            per = tx.periodicity(seg, fs)
            res["rough_frames"] = round(float(np.mean(per < 0.95)), 3) if per.size else None
            if kind in ("harmonic", "artificial"):  # does it speak, at its named pitch?
                h = res["spectrum"]["harm_db"] if res["spectrum"] else None
                res["named_pitch"] = bool(h is not None and h[0] > max(h) - 15)
                res.update(ph.harmonicity(seg, fs, _f0(m), instrument="viola"))
        if kind == "tremolo":
            res.update(ph.tremolo(x, fs, instrument="viola"))
            import violin_articulations as va

            c = va.stroke_classes(
                dv, ctl.bow_v_m_s, _f0(m), int(LEAD_S * fs), int(t1 * fs), fs, ce.classify_motion
            )
            res["stroke_helmholtz_share"] = round(float(np.mean([k == "helmholtz" for k in c])), 3)
            res["strokes"] = len(c)
        elif kind.startswith("trill"):
            res.update(ph.trill_track(x, fs, _f0(m)))
        elif kind in STROKE_IOI_S:
            res.update(ph.articulated(x, fs, instrument="viola"))
            res["envelope_db"] = ph.stroke_envelope(x, fs, span_s=ENV_SPAN_S, instrument="viola")
            # each stroke's class over its middle (the bow above half its peak speed): the bow
            # rests between strokes, so the strokes are found by their starts, not reversals
            c = []
            for a0 in starts:
                i0, i1 = int(a0 * fs), int((a0 + STROKE_IOI_S[kind]) * fs)
                sp = np.abs(ctl.bow_v_m_s[i0:i1])
                if kind == "spiccato":  # off the string but for the contact: classify it
                    sp = sp * (ctl.bow_force_n[i0:i1, p.string] > 0)
                mid = np.flatnonzero(sp > 0.5 * sp.max()) + i0
                if mid.size >= int(0.01 * fs):
                    lo, hi = mid[0], mid[-1]
                    vb = float(np.median(np.abs(ctl.bow_v_m_s[lo:hi])))
                    c.append(ce.classify_motion(dv[lo:hi], _f0(m), vb, fs))
            res["stroke_classes"] = c
            if kind == "spiccato":  # the bow's contacts (violin_spiccato's figures)
                # the strokes' colour, as his phrase's against his ordinary note
                res["spectrum"] = ph.spectrum(
                    x[int(LEAD_S * fs) : int(t1 * fs)], fs, _f0(m), instrument="viola"
                )
                fn = ctl.bow_force_n[int(LEAD_S * fs) : int(t1 * fs), p.string]
                on = fn > 0
                res["contact_share"] = round(float(np.mean(on)), 3)
                res["peak_force_n"] = round(float(fn.max()), 3)
                res["contacts"] = int(np.sum(np.diff(on.astype(int)) == 1) + int(on[0]))
                runs = np.diff(np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])))[::2]
                med = float(np.median(runs)) / fs * 1e3 if runs.size else None
                res["contact_ms"] = round(med, 1) if med is not None else None
            res["stroke_helmholtz_share"] = round(float(np.mean([q == "helmholtz" for q in c])), 3)
        return res
    finally:
        ce.FINGER = saved_finger
        ce.TRATTO_WOOD, ce.TRATTO_HAIR = saved_tratto
        ce.PROFILE.clear()
        ce.PROFILE.update(saved)


def score_midi(name: str) -> int:
    from tutti.strings.violin import score

    return score.midi(name)


def notes(kinds, settings, seeds, workers, tag) -> dict:
    import os

    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    jobs = []
    if "tremolo" in kinds:
        for m, d in TREMOLO_NOTES:
            jobs += [("tremolo", m, d, settings, s) for s in seeds]
            jobs += [("normal", m, d, settings, s) for s in seeds]
    normals = set()
    for k, (ms, d, _tech) in COLOUR_NOTES.items():
        if k in kinds:
            jobs += [(k, m, d, settings, s) for m in ms for s in seeds]
            normals |= {(m, d) for m in ms}
    jobs += [("normal", m, d, settings, s) for m, d in sorted(normals) for s in seeds]
    if "trill" in kinds:
        jobs += [(f"trill{k}", n, TRILL_DYN, settings, s) for n, k in TRILLS for s in seeds]
    for k in STROKE_IOI_S:
        if k in kinds:
            jobs += [(k, n, STROKE_DYN[k], settings, s) for n in STROKE_NOTES for s in seeds]
    if "spiccato" in kinds:  # the ordinary notes its colour is judged against
        d = STROKE_DYN["spiccato"]
        have = {(j[1], j[2]) for j in jobs if j[0] == "normal"}
        jobs += [
            ("normal", score_midi(n), d, settings, s)
            for n in STROKE_NOTES
            if (score_midi(n), d) not in have
            for s in seeds
        ]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_note_run, jobs))
    ref = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))
    summary: dict = {"set": settings, "seeds": seeds}
    trem = [r for r in rows if r["kind"] == "tremolo"]
    if trem:
        norm = {(r["midi"], r["dynamic"], r["seed"]): r for r in rows if r["kind"] == "normal"}
        pairs = [
            _vs(r["spectrum"], norm[(r["midi"], r["dynamic"], r["seed"])]["spectrum"])
            for r in trem
            if r["spectrum"] and norm.get((r["midi"], r["dynamic"], r["seed"]), {}).get("spectrum")
        ]
        rs = ref["tremolo_summary"]
        summary["tremolo"] = {
            "rate_hz": {
                d: _q([r["rate_hz"] for r in trem if r["dynamic"] == d], 2) for d in TREMOLO_DYNS
            },
            "real_phrase_rate_hz": rs["phrase_rate_hz"],
            "swing_db": _q([r["swing_db"][1] for r in trem if "swing_db" in r], 2),
            "real_swing_db": _q([r["swing_db"][1] for r in ref["tremolo"]], 2),
            "centroid_ratio": _q([p["centroid_ratio"] for p in pairs]),
            "real_centroid_ratio": rs["centroid_ratio"],
            "h1_diff_db": _q([p["h1_diff_db"] for p in pairs], 2),
            "real_h1_diff_db": rs["h1_diff_db"],
            "floor_diff_db": _q([p["floor_diff_db"] for p in pairs], 2),
            "real_floor_diff_db": rs["floor_diff_db"],
            "stroke_helmholtz_share": _q([r["stroke_helmholtz_share"] for r in trem]),
            "rough_frames": _q([r["rough_frames"] for r in trem]),
            "normal_rough_frames": _q([r["rough_frames"] for r in rows if r["kind"] == "normal"]),
        }
    norm = {(r["midi"], r["dynamic"], r["seed"]): r for r in rows if r["kind"] == "normal"}
    colour = json.loads((OUT / "colour.json").read_text(encoding="utf-8"))
    for k, (_ms, _d, tech) in COLOUR_NOTES.items():
        cr = [r for r in rows if r["kind"] == k]
        if not cr:
            continue
        pairs = [
            _vs(r["spectrum"], norm[(r["midi"], r["dynamic"], r["seed"])]["spectrum"])
            for r in cr
            if r["spectrum"] and norm.get((r["midi"], r["dynamic"], r["seed"]), {}).get("spectrum")
        ]
        real = colour[tech]["summary"] if tech else {}
        figs = ("centroid_ratio", "h1_diff_db", "floor_diff_db")
        summary[k] = {q: _q([pp[q] for pp in pairs], 3) for q in figs}
        summary[k]["real"] = {q: real.get(q) for q in figs}
        summary[k]["rough_frames"] = _q([r["rough_frames"] for r in cr])
        if k in ("harmonic", "artificial"):
            summary[k]["named"] = f"{sum(r['named_pitch'] for r in cr)} of {len(cr)}"
            summary[k]["speaks"] = _q([r.get("speaks") for r in cr])
            summary[k]["real_speaks"] = real.get("speaks")
    tr = [r for r in rows if r["kind"].startswith("trill")]
    if tr:
        summary["trill"] = {
            "rate_hz": _q([r.get("rate_hz") for r in tr], 2),
            "real_rate_hz": ref["trill_summary"]["rate_hz"],
            "transition_s": _q([r.get("transition_s") for r in tr], 4),
            "real_transition_s": ref["trill_summary"]["transition_s"],
            "read": sum(np.isfinite(r.get("rate_hz", np.nan)) for r in tr),
            "of": len(tr),
        }
    for k, tech in STROKE_TECH.items():
        rs = [r for r in rows if r["kind"] == k and r.get("notes")]
        if not rs:
            continue
        real = ref["strokes"][tech]
        env = _median_env([r["envelope_db"] for r in rs])
        n = min(len(env), len(real["envelope_db"]))
        d = np.maximum(np.array(env[:n]), -30) - np.maximum(np.array(real["envelope_db"][:n]), -30)
        summary[k] = {
            **{q: _q([r[q] for r in rs]) for q in ("ioi_s", "attack_s", "fall10_s", "end_db")},
            "stroke_helmholtz_share": _q([r.get("stroke_helmholtz_share") for r in rs]),
            **(
                {
                    q: _q([r.get(q) for r in rs])
                    for q in ("contact_share", "peak_force_n", "contacts", "contact_ms")
                }
                if k == "spiccato"
                else {}
            ),
            "real": {q: real[q] for q in ("ioi_s", "attack_s", "fall10_s", "end_db")},
            "envelope_db": env,
            "real_envelope_db": real["envelope_db"],
            "envelope_err_db": round(float(np.sqrt(np.nanmean(d**2))), 2),
        }
        if k == "spiccato":
            norm = {(r["midi"], r["dynamic"], r["seed"]): r for r in rows if r["kind"] == "normal"}
            pairs = [
                _vs(r["spectrum"], norm[(r["midi"], r["dynamic"], r["seed"])]["spectrum"])
                for r in rows
                if r["kind"] == k
                and r.get("spectrum")
                and norm.get((r["midi"], r["dynamic"], r["seed"]), {}).get("spectrum")
            ]
            figs = ("centroid_ratio", "h1_diff_db", "floor_diff_db")
            colour = json.loads((OUT / "colour.json").read_text(encoding="utf-8"))
            real_c = colour.get(tech, {}).get("summary", {})
            summary[k]["vs_ordinary"] = {q: _q([pp[q] for pp in pairs]) for q in figs}
            summary[k]["real_vs_ordinary"] = {q: real_c.get(q) for q in figs}
    res = {"summary": summary, "rows": rows}
    d = OUT / "notes"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{tag}.json").write_text(
        json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    return res


def _median_env(envs: list) -> list:
    envs = [e for e in envs if e]
    if not envs:
        return []
    n = min(len(e) for e in envs)
    with np.errstate(all="ignore"):
        m = np.nanmedian(np.array([e[:n] for e in envs], dtype=float), axis=0)
    return [round(float(v), 2) for v in m]


# -- listening folders: invented phrases on the viola as fitted (``viola.PROFILE``) beside the
# cellist's own files, -20 LUFS, dry, seed 7 -> <kind>/listen/ (each with a README written by hand)


def listen_takes() -> dict:
    """kind -> ([(name, piece, what)], [(technique, note, dynamic) of his files])."""
    trem = ["G3", "D4", "A4", "E5", "D5", "A4", "D4", "G3"]
    stacc = PHRASE
    return {
        "tremolo": (
            [
                ("model_tremolo_ff", each(trem, 2.0, "trem", vel=0.9, tempo=72), "ff"),
                ("model_tremolo_mp", each(trem, 2.0, "trem", vel=0.4, tempo=72), "mp"),
                ("model_ordinary_ff", each(trem, 2.0, "", vel=0.9, tempo=72), "same, unbowed"),
            ],
            [
                ("arco-tremolo", n, d)
                for n, d in (
                    ("E5", "mezzo-forte"),
                    ("C4", "fortissimo"),
                    ("G3", "fortissimo"),
                    ("D5", "fortissimo"),
                )
            ],  # fmt: skip
        ),
        "trill": (
            [
                (
                    "model_trills",
                    piece(
                        [
                            ("F#3", 2.0, 0, "tr"),
                            ("D4", 2.0, 1, "tr"),
                            ("E4", 2.0, 2, "tr:F4"),
                            ("G4", 2.0, 3, "tr"),
                            ("A4", 2.0, 4, "tr:Bb4"),
                            ("G5", 2.0, 5, "tr"),
                            ("C4", 4.0, 6, ""),
                        ],  # fmt: skip
                        72.0,
                        0.4,
                    ),
                    "mp, whole and half tones",
                ),
            ],
            [
                ("arco-major-trill", "F#3", "mezzo-forte"),
                ("arco-major-trill", "C4", "mezzo-forte"),
                ("arco-minor-trill", "F4", "mezzo-forte"),
                ("arco-major-trill", "G4", "mezzo-forte"),
                ("arco-major-trill", "D#3", "mezzo-forte"),
            ],  # fmt: skip
        ),
        "staccato": (
            [
                (
                    "model_staccato",
                    piece([(p, 0.5, k, ".") for k, p in enumerate(stacc)], 99.0, MF),
                    "eighths at his spacing (0.30 s), each its own bow",
                ),
                (
                    "model_detache",
                    piece([(p, 1.0, k, "") for k, p in enumerate(stacc)], 65.0, MF),
                    "the same unmarked, 0.92 s apart (his détaché)",
                ),
            ],
            [("arco-staccato", n, "mezzo-forte") for n in ("C3", "G3", "D4", "G4")]
            + [("arco-detache", "C4", "mezzo-forte")],
        ),
        "martele": (
            [
                (
                    "model_martele",
                    each(
                        ["D4", "D4", "A4", "A4", "D5", "D5", "A4", "D4"],
                        1.0,
                        "mart",
                        vel=0.9,
                        tempo=56,
                    ),  # fmt: skip
                    "ff quarters, each its own bow",
                ),
            ],
            [("arco-au-talon", n, "fortissimo") for n in ("D4", "F3", "C3")],
        ),
        "accent": (
            [
                ("model_accent", phrase(">", pairs=False), "accented quarters, each its own bow"),
                ("model_plain", phrase("", pairs=False), "the same unmarked"),
            ],  # fmt: skip
            # no accent file of his: his détaché and his au talon (ff at the frog) beside it
            [("arco-detache", "C4", "mezzo-forte"), ("arco-au-talon", "D4", "fortissimo")],
        ),
        "colour": (
            [
                ("model_ordinary_p", phrase("", vel=0.3), "the phrase at p, ordinary"),
                ("model_tasto_p", phrase("tasto", vel=0.3), "sul tasto at p (TASTO_X_M 55 mm)"),
                ("model_flautando_p", phrase("flaut", vel=0.3), "flautando at p"),
                ("model_ordinary_ff", phrase("", vel=0.9), "the phrase at ff, ordinary"),
                ("model_ponticello_ff", phrase("pont", vel=0.9), "sul ponticello at ff"),
            ],
            [
                ("arco-sul-tasto", "C3", "mezzo-forte"),
                ("arco-sul-ponticello", "C3", "mezzo-forte"),
            ],  # fmt: skip
        ),
        "mute": (
            [
                ("model_open_f", phrase("", vel=0.7), "the phrase at f, no mute"),
                ("model_muted_f", phrase("", vel=0.7), "the same con sordino (MUTE_KG 4 g)"),
                ("model_open_p", phrase("", vel=0.3), "the phrase at p, no mute"),
                ("model_muted_p", phrase("", vel=0.3), "the same con sordino"),
            ],
            [("con-sord", "C3", "mezzo-forte")],
        ),
        "harmonics": (
            [
                (
                    "model_natural",
                    each(["C4", "G4", "D5", "A5", "G5", "E6", "A6"], 2.0, "harm", tempo=72),
                    "natural harmonics: the octaves on C, G, D, A, then G5 (the G's 4th partial),"
                    " E6, A6",
                ),
            ],
            [("natural-harmonic", n, "mezzo-forte") for n in ("C4", "G4", "D5", "A5", "E6")]
            + [("artificial-harmonic", n, "mezzo-forte") for n in ("C5", "G5")],
        ),
        "doublestops": (
            [
                (
                    "model_held_pairs",
                    each(
                        [
                            "C3/G3",
                            "G3/D4",
                            "D4/A4",
                            "E3/C4",
                            "B3/G4",
                            "A3/F4",
                            "F4/A4",
                            "G4/B4",
                            "D4/D5",
                        ],
                        2.0,
                        "",
                        tempo=72,
                    ),  # fmt: skip
                    "held pairs: open fifths, sixths, the wolf's F4, thirds, an octave",
                ),
                (
                    "model_sixths_thirds",
                    piece(
                        [
                            ("D4/B4", 1.0, 0, ""),
                            ("E4/C#5", 1.0, 0, ""),
                            ("F#4/D5", 1.0, 1, ""),
                            ("E4/C#5", 1.0, 1, ""),
                            ("D4/B4", 1.0, 2, ""),
                            ("C#4/A4", 1.0, 2, ""),
                            ("D4/B4", 2.0, 3, ""),
                            ("F#4/A4", 1.0, 4, ""),
                            ("G4/B4", 1.0, 4, ""),
                            ("F#4/A4", 1.0, 5, ""),
                            ("E4/G4", 1.0, 5, ""),
                            ("D4/F#4", 4.0, 6, ""),
                        ],
                        72.0,
                        0.5,
                    ),
                    "an invented phrase in sixths, then thirds, slurred in pairs (mf)",
                ),
                (
                    "model_chords",
                    piece(
                        [
                            ("G3/D4/B4", 2.0, 0, ""),
                            ("C3/G3/E4/C5", 2.0, 1, ""),
                            ("D4/A4/F#5", 2.0, 2, ""),
                            ("G3/D4/B4/G5", 4.0, 3, ""),
                        ],
                        72.0,
                        0.7,
                    ),
                    "rolled three- and four-note chords at f",
                ),
            ],
            [],
        ),
        "vibrato": (
            [
                (
                    "model_lyrical",
                    lyrical(),
                    "long notes, eighths in passagework, an A4 held (stopped on the D)",
                ),
            ],
            [],
        ),
        # bariolage (``sul:A`` on the open A, ``sul:D`` on the moving voice under it): sixteenths in
        # slurs of four, the bow rocking between the strings
        "bariolage": (
            [
                (
                    "model_bariolage",
                    piece(
                        [
                            (n, 0.25, k // 4, "sul:A" if n == "A4" else "sul:D")
                            for k, n in enumerate(
                                ["E4", "A4", "F4", "A4", "G4", "A4", "F4", "A4"] * 2
                                + ["D4", "A4", "E4", "A4", "F4", "A4", "E4", "A4"] * 2
                            )
                        ]
                        + [("A4", 2.0, 99, "sul:A")],
                        96.0,
                        0.5,
                    ),
                    "the open A against a line on the D string",
                ),
            ],
            [],
        ),
        # pizzicato tremolo (``z trem``: plucked again by two fingers in turn) and glissando (``z
        # gliss``: plucked once, the finger sliding on; CELLO_PLAN.md "Pizzicato tremolo and
        # glissando"); no cello recording of either
        "pizz_more": (
            [
                (
                    "model_pizz_tremolo",
                    each(["G3", "D4", "A4", "D4", "G3"], 2.0, "z trem", vel=0.6, tempo=72),
                    "pizzicato tremolo, two beats a note (9.3 plucks a second)",
                ),
                (
                    "model_pizz_gliss",
                    piece(
                        [
                            (n, 2.0, k, "z gliss" if k % 2 == 0 else "z")
                            for k, n in enumerate(["D4", "A4", "F4", "D5", "C5", "G4"])
                        ],
                        72.0,
                        0.6,
                    ),
                    "pizzicato glissando: each pair plucked once",
                ),
            ],
            # his pizzicato glissandos (ff); no pizz tremolo of his
            [("pizz-glissando", n, "fortissimo") for n in ("C3", "F#3", "A#3", "F4")],
        ),
        # the notated glissando (``gliss``: the next note reached by the expressive slide;
        # CELLO_PLAN.md "The notated glissando"): leaps of a third to an octave, two notes a bow
        "gliss": (
            [
                (
                    f"model_{tag}",
                    piece(
                        [
                            (n, 2.0, k // 2, flag if k % 2 == 0 else "")
                            for k, n in enumerate(
                                ["D4", "A4", "F4", "D5", "C5", "G4", "E4", "C4", "A3", "E4"]
                            )
                        ],
                        72.0,
                        0.5,
                    ),
                    what,
                )
                for tag, flag, what in (
                    ("gliss", "gliss", "each bow's two notes joined by a glissando"),
                    ("plain", "", "the same, no glissando"),
                )
            ],
            [("arco-glissando", n, "piano") for n in ("C3", "E4", "A4")],
        ),
        # the mute put on and taken off in the rests (``sord``; CELLO_PLAN.md "The mute mid-piece"):
        # the phrase's first half open, a bar's rest, con sordino, a bar's rest, open again
        "mute_midpiece": (
            [
                (
                    "model_mute_midpiece",
                    piece(
                        [(n, 1.0, k // 2, "") for k, n in enumerate(PHRASE[:8])]
                        + [("r", 4.0, 90, "")]
                        + [(n, 1.0, 100 + k // 2, "sord") for k, n in enumerate(PHRASE[:8])]
                        + [("r", 4.0, 190, "")]
                        + [(n, 1.0, 200 + k // 2, "") for k, n in enumerate(PHRASE[:8])],
                        84.0,
                        0.5,
                    ),
                    "open, con sord. after a bar's rest, senza sord. after another",
                ),
            ],
            [("con-sord", "C3", "mezzo-forte")],
        ),
        # the score's vibrato marks (``mvib`` / ``nvib``; CELLO_PLAN.md "Vibrato marks"): one note
        # plain, molto, non, then the lyrical phrase all molto and all non; his marked phrases
        "vibrato_marks": (
            [
                (
                    "model_marks_compare",
                    piece(
                        [
                            (n, 3.0, 3 * j + k, f)
                            for j, n in enumerate(("D5", "F4"))
                            for k, f in enumerate(("", "mvib", "nvib"))
                        ],
                        66.0,
                        0.5,
                    ),
                    "D5 then F4, each plain, molto vibrato, non vibrato",
                ),
                ("model_lyrical_molto", lyrical("mvib"), "the lyrical phrase, molto vibrato"),
                ("model_lyrical_non", lyrical("nvib"), "the lyrical phrase, non vibrato"),
            ],
            [("molto-vibrato", "C4", "mezzo-forte"), ("non-vibrato", "C4", "mezzo-piano")],
        ),
        "pizz": (
            [
                (
                    "model_walking_mf",
                    each(
                        [
                            "C3",
                            "E3",
                            "G3",
                            "A3",
                            "F3",
                            "A3",
                            "C4",
                            "D4",
                            "G3",
                            "B3",
                            "D4",
                            "F4",
                            "C4",
                        ],
                        1.0,
                        "z",
                        tempo=100,
                    ),  # fmt: skip
                    "pizzicato, a walking line at mf",
                ),
                (
                    "model_melody_p",
                    piece(
                        [
                            ("G3", 1.0, 0, "z"),
                            ("B3", 1.0, 1, "z"),
                            ("D4", 1.0, 2, "z"),
                            ("G4", 2.0, 3, "z"),
                            ("F#4", 1.0, 4, "z"),
                            ("E4", 1.0, 5, "z"),
                            ("D4", 2.0, 6, "z"),
                            ("A3", 1.0, 7, "z"),
                            ("D3", 3.0, 8, "z"),
                        ],
                        84.0,
                        0.3,
                    ),  # fmt: skip
                    "pizzicato, a slower melody at p",
                ),
                (
                    "model_left_hand",
                    piece(
                        [
                            ("A4", 1.0, 0, ""),
                            ("D4", 1.0, 1, "+"),
                            ("A4", 1.0, 2, ""),
                            ("G3", 1.0, 3, "+"),
                            ("D4", 1.0, 4, ""),
                            ("C3", 1.0, 5, "+"),
                            ("G3", 2.0, 6, ""),
                        ],
                        84.0,
                    ),  # fmt: skip
                    "left-hand pizzicato (+) on open strings between bowed notes",
                ),
            ],
            [("pizz-normal", "C3", "piano"), ("pizz-normal", "C3", "fortissimo")],
        ),
        "spiccato": (
            [
                (
                    "model_spiccato_repeated",
                    each(["D4"] * 4 + ["A4"] * 4 + ["G3"] * 4 + ["D4"] * 4, 0.5, "spicc", tempo=73),
                    "repeated eighths at his spacing (0.41 s), as his phrases",
                ),
                ("model_spiccato", phrase("spicc", pairs=False, beats=0.5), "the C-major line"),
                (
                    "model_sautille",
                    each(PHRASE * 2, 0.25, "spicc", tempo=96),
                    "sautille: sixteenths at 96 bpm (6.4 a second)",
                ),
            ],
            [("arco-spiccato", n, "mezzo-forte") for n in ("C3", "D4", "G4", "A5")],
        ),
        # ricochet at 8 a second (the violin's take's rate; Guettler & Askenfelt's ~10): at 4 a
        # second (sessions 8-9) the free bounce can't fly so long (the throw at its 3 N cap, 7
        # landings against 4 notes, notes without a contact). Neither set records a cello's.
        "ricochet": (
            [
                (
                    "model_ricochet",
                    each(
                        ["D4", "E4", "F4", "G4", "A4", "G4", "F4", "E4"] * 2,
                        0.25,
                        "ric",
                        tempo=120,
                        slur=4,
                    ),  # fmt: skip
                    "ricochet: four notes a throw, 8 a second",
                ),
                (
                    "model_ricochet_arpeggio",
                    each(
                        ["C3", "G3", "D4", "A4", "A4", "D4", "G3", "C3"] * 2,
                        0.25,
                        "ric",
                        tempo=120,
                        slur=4,
                    ),  # fmt: skip
                    "ricochet across the open strings, a throw each way",
                ),
            ],
            [("arco-spiccato", n, "mezzo-forte") for n in ("D4", "G4")],
        ),
        "portato": (
            [
                ("model_portato", each(PHRASE, 1.0, ".", slur=4), "dots under slurs of four"),
                ("model_legato", each(PHRASE, 1.0, "", slur=4), "the same, no dots"),
            ],  # fmt: skip
            # no portato file of his: his legato phrases beside it
            [("arco-legato", n, "mezzo-forte") for n in ("C3", "C4")],
        ),
    }


def _listen_take(job: tuple) -> dict:
    kind, name = job
    import fable_cello_listen as li
    import violin_meditation as vm

    from tutti.strings.viola import viola as ce

    takes_, _ = listen_takes()[kind]
    pc, what = next((p, w) for n, p, w in takes_ if n == name)
    mute_kg = ce.MUTE_KG if "_muted" in name else 0.0  # the mute's takes: "model_muted_*"
    res = vm.play(pc, (1, 99), name, OUT / kind / "takes", seed=SEED, mute_kg=mute_kg,
                  instrument="viola")  # fmt: skip
    li.OUT = OUT / kind / "listen"
    li.OUT.mkdir(parents=True, exist_ok=True)
    li.write(name, ce.to_wav(res["_out"]["radiated"], 48000).astype(float))
    timed = [n for n in res["notes"] if n["motion"] != "short"]
    return {
        "kind": kind,
        "name": name,
        "what": what,
        "helmholtz_share": round(res["helmholtz_share"], 3) if timed else None,
        "motions": [f"{n['midi']}{n.get('string', '')}:{n['motion']}" for n in res["notes"]],
    }


def _ab_take(job: tuple) -> dict:
    """One listening take of ``kind`` with ``settings`` (cello.PROFILE entries) -> <kind>/ab/."""
    kind, name, label, settings = job
    import fable_cello_listen as li
    import violin_meditation as vm

    from tutti.strings.viola import viola as ce

    saved = dict(ce.PROFILE)
    saved_vm = {}
    saved_finger = ce.FINGER
    saved_pluck = ce.PLUCK
    saved_losses = ce.LOSSES_JSON
    for kv in settings:  # NAME=VALUE: cello.PROFILE; vm.NAME=VALUE: violin_meditation's
        k, v = kv.split("=", 1)
        if k == "FINGER":  # the stop, (k N/m, r kg/s): viola.set_finger
            ce.set_finger(**dict(zip(("k_n_m", "r_n_s_m"), ast.literal_eval(v), strict=True)))
        elif k == "PLUCK_SNAP":  # the fingertip's snap (``engine.Pluck.snap``)
            ce.PLUCK = dataclasses.replace(ce.PLUCK, snap=float(v))
        elif k == "LOSSES_JSON":  # a candidate string loss file (``viola.t60_points``)
            ce.LOSSES_JSON = ROOT / v
        elif k.startswith("vm."):
            saved_vm[k[3:]] = getattr(vm, k[3:])
            setattr(vm, k[3:], ast.literal_eval(v))
        else:
            ce.PROFILE[k] = ast.literal_eval(v)
    try:
        takes_, _ = listen_takes()[kind]
        pc = next(p for n, p, _w in takes_ if n == name)
        res = vm.play(pc, (1, 99), f"{name}_{label}", OUT / kind / "takes", seed=SEED,
                      instrument="viola")  # fmt: skip
        li.OUT = OUT / kind / "ab"
        li.OUT.mkdir(parents=True, exist_ok=True)
        li.write(f"{name}_{label}", ce.to_wav(res["_out"]["radiated"], 48000).astype(float))
        return {"name": f"{name}_{label}", "set": settings}
    finally:
        ce.FINGER = saved_finger
        ce.PLUCK = saved_pluck
        ce.LOSSES_JSON = saved_losses
        ce.PROFILE.clear()
        ce.PROFILE.update(saved)
        for k, v in saved_vm.items():
            setattr(vm, k, v)


# A / B variants for the ear: kind -> {label: settings}. Settled ones are removed (the heard
# choice is the default: VIOLA_PLAN.md VA6 / VA7)
AB: dict[str, dict[str, list[str]]] = {
    # spiccato's hair place floor (VIOLA_PLAN.md VA7 group 4): 0.32 m (the default) or the cello's
    "spiccato": {
        "hair032": ["SPICC_HAIR_RANGE_M=(0.32, 0.45)"],
        "hair026": ["SPICC_HAIR_RANGE_M=(0.26, 0.45)"],
    },
}


def ab(kind: str, workers: int) -> None:
    takes_, _ = listen_takes()[kind]
    names = [n for n, _p, _w in takes_ if "ordinary" not in n]
    jobs = [(kind, n, lab, s) for lab, s in AB[kind].items() for n in names]
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(_ab_take, jobs):
            print(r, flush=True)


def listen(kinds: list[str], workers: int) -> None:
    import os

    import fable_cello_listen as li
    from scipy import signal

    from tutti.strings.violin import philharmonia as ph

    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    lt = listen_takes()
    jobs = [(k, n) for k in kinds for n, _p, _w in lt[k][0]]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_listen_take, jobs))
    for k in kinds:
        li.OUT = OUT / k / "listen"
        li.OUT.mkdir(parents=True, exist_ok=True)
        for tech, note, dyn in lt[k][1]:
            s = next(x for x in ph.samples(tech, dyn, instrument="viola") if x.note == note)
            x, fs = ph.load(s)
            x = signal.resample_poly(x, 48000, int(fs)) if int(fs) != 48000 else x
            li.write(f"real_{tech.removeprefix('arco-')}_{note}_{dyn}", np.asarray(x, float))
        mine = [r for r in rows if r["kind"] == k]
        (OUT / k / "listen" / "takes.json").write_text(
            json.dumps(mine, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        for r in mine:
            print(k, r["name"], r["helmholtz_share"], flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("baseline", "reference", "colour", "notes", "listen", "ab"))
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--kinds", nargs="*", default=["tremolo", "trill", "staccato", "detache"])
    ap.add_argument("--set", nargs="*", default=[], help="NAME=VALUE: cello.PROFILE / player")
    ap.add_argument("--seeds", type=int, nargs="*", default=[1])
    ap.add_argument("--tag", default="defaults")
    args = ap.parse_args()
    if args.mode == "baseline":
        baseline(args.only or list(takes()), args.workers)
    elif args.mode == "colour":
        colour_reference()
    elif args.mode == "ab":
        for k in args.only or list(AB):
            ab(k, args.workers)
    elif args.mode == "listen":
        listen(args.only or list(listen_takes()), args.workers)
    elif args.mode == "notes":
        res = notes(args.kinds, args.set, args.seeds, args.workers, args.tag)
        print(json.dumps(res["summary"], indent=1, default=str)[:6000])
    elif args.mode == "reference":
        res = reference()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "reference.json").write_text(
            json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
        )
        print(
            json.dumps(
                {k: v for k, v in res.items() if k.endswith("summary")}, indent=1, default=str
            )
        )
        for tech, v in res["strokes"].items():
            print(tech, {k: v[k] for k in ("phrases", "ioi_s", "attack_s", "fall10_s", "end_db")})


if __name__ == "__main__":
    main()
