"""The bass's articulations (docs/strings/BASS_ARTICULATIONS_HANDOFF.md, BASS_PLAN.md
"Articulations"): the violinist's and the cellist's player and score marks on the bassist, judged
against the Philharmonia bassist's files (``philharmonia.samples(instrument="double-bass")``).

``reference``: his files measured -> ``reports/strings/bass/articulations/reference.json``: each
repeated-note phrase (détaché, legato, tenuto, portato, staccato, martelé, spiccato, au talon) by
``philharmonia.articulated`` (the notes' spacing, attack, fall, end level) and its notes' sounding
(``harmonicity``); tremolo by ``philharmonia.tremolo``; the trill by ``trill_track``; harmonics by
``harmonicity``; the colours (sul tasto, sul ponticello, con sordino, col legno tratto, molto / non
vibrato) note by note against his ordinary note nearest in pitch and dynamic (centroid, h1, floor,
third octaves); col legno battuto's and the pizzicato's notes' decay and centroid.

``baseline``: every articulation as the bass inherits it (the bass's defaults: the user's picks,
the cellist's player otherwise, the cello's hardware), each on a scale of our own, three notes a
string (E1 F#1 G#1 | A1 B1 C#2 | D2 E2 F#2 | G2 A2 B2: Simandl's first position), its strokes at his
phrases' spacing, through ``violin_meditation.play(instrument="bass")``; the same measures as his,
and per string the share of notes in Helmholtz motion and the time each note takes to settle (the
E and A strings' slow start, BASS_ARTICULATIONS_HANDOFF.md "What will go wrong": reported, not
tuned around). -> ``baseline/baseline.json``, ``baseline/listen/`` (-20 LUFS, dry).

``table``: the two side by side -> ``baseline/README_table.md``.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/bass_articulations.py \
        reference | baseline [--only NAME ...] [--workers 6] | table
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "bass" / "articulations"
INST = "double-bass"  # philharmonia's name
SEED = 7
MF = 0.5
# three notes a string in first position (Simandl's 1-2-4; A1, D2, G2 open)
SCALE = ["E1", "F#1", "G#1", "A1", "B1", "C#2", "D2", "E2", "F#2", "G2", "A2", "B2"]
STRING_OF = dict.fromkeys(SCALE[0:3], "E") | dict.fromkeys(SCALE[3:6], "A")
STRING_OF |= dict.fromkeys(SCALE[6:9], "D") | dict.fromkeys(SCALE[9:12], "G")
# his phrases' techniques (repeated notes, scales up from the named note)
STROKES = ("arco-detache", "arco-legato", "arco-tenuto", "arco-portato", "arco-staccato",
           "arco-martele", "arco-spiccato", "arco-au-talon")  # fmt: skip
STROKE_FIGS = ("ioi_s", "attack_s", "fall10_s", "end_db")
COLOURS = ("arco-sul-tasto", "arco-sul-ponticello", "con-sord", "arco-col-legno-tratto",
           "molto-vibrato", "non-vibrato")  # fmt: skip
DYN_ORDER = ("pianissimo", "piano", "mezzo-piano", "mezzo-forte", "forte", "fortissimo")
LENGTH_RANK = {"1": 0, "15": 1, "long": 2, "05": 3, "025": 4}
ENV_SPAN_S = 0.5  # the strokes' envelopes (his staccato ~0.5 s apart: ``reference``)


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _q(v, nd=3):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return [round(float(x), nd) for x in np.percentile(v, (25, 50, 75))] if v else None


# -- the bassist


def ordinary_notes() -> dict:
    """His ordinary (arco-normal) note per (midi, dynamic): the 1 s one first."""
    from tutti.strings.violin import philharmonia as ph

    best: dict = {}
    for s in ph.samples("arco-normal", instrument=INST):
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
        "floor_diff_db": round(a["floor_db"] - b["floor_db"], 2),
    }


def _decay(seg: np.ndarray, fs: float) -> dict:
    """A struck or plucked note's level: its peak, then the fall 0.05-0.25 s after it (dB/s)."""
    from tutti.strings.violin import philharmonia as ph

    t, db = ph.envelope_db(seg, fs, win_s=0.02, hop_s=0.002)
    if t.size < 10:
        return {}
    k = int(np.argmax(db))
    a, b = np.searchsorted(t, t[k] + 0.05), np.searchsorted(t, t[k] + 0.25)
    if b - a < 5:
        return {"peak_db": round(float(db[k]), 1)}
    slope = np.polyfit(t[a:b], db[a:b], 1)[0]
    return {"peak_db": round(float(db[k]), 1), "fall_db_s": round(float(slope), 1)}


def _notes_of(x, fs, f0):
    from tutti.strings.violin import philharmonia as ph

    return ph.phrase_notes(x, fs, f0 / 2 ** (13 / 12), f0 * 2 ** (25 / 12), min_s=0.1)


def reference() -> dict:
    from tutti.strings.violin import philharmonia as ph

    normal = ordinary_notes()
    res: dict = {"strokes": {}, "tremolo": [], "trill": [], "harmonics": [], "colours": {}}
    for tech in STROKES:
        rows = []
        for s in ph.samples(tech, instrument=INST):
            x, fs = ph.load(s)
            r = ph.articulated(x, fs, instrument=INST)
            # the notes by pitch (a slur's notes have no level rise to find them by)
            nts = _notes_of(x, fs, _f0(s.midi))
            starts = [t0 for t0, _t1, _m in nts]
            r["pitch_ioi_s"] = float(np.median(np.diff(starts))) if len(starts) > 2 else None
            r["pitch_notes"] = len(nts)
            if r.get("notes"):
                r["envelope_db"] = ph.stroke_envelope(x, fs, span_s=ENV_SPAN_S, instrument=INST)
                rows.append({"note": s.note, "dynamic": s.dynamic, **r})
        res["strokes"][tech] = {
            "phrases": len(rows),
            **{k: _q([r[k] for r in rows]) for k in (*STROKE_FIGS, "pitch_ioi_s")},
            "rows": rows,
        }
        print(tech, len(rows), {k: res["strokes"][tech][k] for k in (*STROKE_FIGS, "pitch_ioi_s")},
              flush=True)  # fmt: skip
    for s in ph.samples("arco-tremolo", instrument=INST):
        x, fs = ph.load(s)
        res["tremolo"].append({"note": s.note, "dynamic": s.dynamic, "rough": rough_share(x, fs),
                               **ph.tremolo(x, fs, instrument=INST)})  # fmt: skip
    for s in ph.samples("arco-major-trill", instrument=INST):
        x, fs = ph.load(s)
        f0 = _f0(s.midi)
        res["trill"].append({"note": s.note, "track": ph.trill_track(x, fs, f0),
                             "bands": ph.trill(x, fs, f0, f0 * 2 ** (2 / 12)),
                             "harm4": trill_rate(x, fs, f0, f0 * 2 ** (2 / 12))})  # fmt: skip
    for s in ph.samples("natural-harmonic", instrument=INST):
        x, fs = ph.load(s)
        for a, b, m in _notes_of(x, fs, _f0(s.midi)):
            seg = x[int(a * fs) : int(b * fs)]
            res["harmonics"].append({"file": s.note, "midi": m, "seconds": round(b - a, 2),
                                     **ph.harmonicity(seg, fs, _f0(m), instrument=INST)})  # fmt: skip
    for tech in COLOURS:
        rows = []
        for s in ph.samples(tech, instrument=INST):
            x, fs = ph.load(s)
            for a, b, m in _notes_of(x, fs, _f0(s.midi)):
                if b - a < 0.3:
                    continue
                seg = x[int(a * fs) : int(b * fs)]
                sp = ph.spectrum(seg, fs, _f0(m), instrument=INST)
                ref, rd = nearest_ordinary(normal, m, s.dynamic)
                if not sp or ref is None:
                    continue
                xo, fso = ph.load(ref)
                so = ph.spectrum(xo, fso, _f0(m), instrument=INST)
                if so:
                    to, tt = ph.thirds(xo, fso), ph.thirds(seg, fs)
                    rows.append({"file": f"{s.note} {s.dynamic}", "midi": m, **_vs(sp, so),
                                 "thirds_diff_db": {k: round(tt[k] - to[k], 2) for k in to},
                                 "ref": f"{ref.note} {ref.length} {rd}"})  # fmt: skip
        res["colours"][tech] = {
            "pairs": len(rows),
            **{
                k: _q([r[k] for r in rows])
                for k in ("centroid_ratio", "h1_diff_db", "floor_diff_db")
            },
            "rows": rows,
        }
        print(
            tech, res["colours"][tech]["pairs"], res["colours"][tech]["centroid_ratio"], flush=True
        )
    for tech, key in (("arco-col-legno-battuto", "battuto"), ("pizz-normal", "pizz")):
        rows = []
        for s in ph.samples(tech, instrument=INST):
            if s.length != "025":  # single notes (the pizzicato's phrases are measured by ear)
                continue
            x, fs = ph.load(s)
            sp = ph.spectrum(x, fs, _f0(s.midi), instrument=INST)
            rows.append({"note": s.note, "midi": s.midi, **_decay(x, fs),
                         "centroid_hz": sp.get("centroid_hz") if sp else None})  # fmt: skip
        res[key] = {
            "notes": len(rows),
            "fall_db_s": _q([r.get("fall_db_s") for r in rows], 1),
            "centroid_hz": _q([r["centroid_hz"] for r in rows], 0),
            "rows": rows,
        }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    return res


# -- the model


# stopped notes for the vibrato marks (none an open string's pitch), around his phrases' F1-G3
VIB_NOTES = ("F1", "A#1", "C#2", "F2", "A#2", "C#3", "F#2", "G#2")


def piece(notes, tempo=60.0, vel=MF):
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


def scale(flags="", ioi_s=0.5, slur=1, vel=MF, names=SCALE):
    """The scale a note a beat at ``ioi_s``, ``slur`` notes to a bow, the last held two beats."""
    n = len(names)
    return piece([(p, 1.0 if k < n - 1 else 2.0, k // slur, flags) for k, p in enumerate(names)],
                 60.0 / ioi_s, vel)  # fmt: skip


def his_ioi(tech: str, default: float = 0.5) -> float:
    """His phrase's spacing of notes, read by pitch (``reference``'s ``pitch_ioi_s``)."""
    path = OUT / "reference.json"
    if path.exists():
        q = json.loads(path.read_text(encoding="utf-8"))["strokes"].get(tech, {}).get("pitch_ioi_s")
        if q:
            return float(q[1])
    return default


def takes() -> dict:
    """name -> (the piece, what it checks, his technique or None, play's options)."""
    held = 1.0  # the colours' notes: a second each, a bow each
    return {
        "detache": (scale(ioi_s=his_ioi("arco-detache")), "a bow a note", "arco-detache", {}),
        "legato": (
            scale(ioi_s=his_ioi("arco-legato"), slur=3),
            "three to a bow",
            "arco-legato",
            {},
        ),
        "tenuto": (
            scale(ioi_s=his_ioi("arco-tenuto")),
            "a bow a note, held (as détaché)",
            "arco-tenuto",
            {},
        ),  # fmt: skip
        "portato": (
            scale(".", ioi_s=his_ioi("arco-portato"), slur=3),
            "dots under slurs (louré)",
            "arco-portato",
            {},
        ),  # fmt: skip
        "staccato": (
            scale(".", ioi_s=his_ioi("arco-staccato")),
            "staccato, a bow a note",
            "arco-staccato",
            {},
        ),  # fmt: skip
        "martele": (
            scale("mart", ioi_s=his_ioi("arco-martele")),
            "martelé (the violin's)",
            "arco-martele",
            {},
        ),  # fmt: skip
        "accent": (scale(">", ioi_s=his_ioi("arco-detache")), "accents, a bow a note", None, {}),
        "spiccato": (
            scale("spicc", ioi_s=his_ioi("arco-spiccato")),
            "spiccato (the cello's landing)",
            "arco-spiccato",
            {},
        ),  # fmt: skip
        "ricochet": (
            scale("ric", ioi_s=0.125, slur=4),
            "ricochet: four notes a throw, 8 a second (the cello's take; no file of his)",
            None,
            {},
        ),  # fmt: skip
        "tremolo": (
            piece([(p, 2.0, k, "trem") for k, p in enumerate(["A1", "D2", "F#2", "B2"])], 60.0),
            "bowed tremolo (the cellist's rate and force)",
            "arco-tremolo",
            {},
        ),  # fmt: skip
        **{
            f"tremolo_{dyn}": (
                piece(
                    [(p, 2.0, k, "trem") for k, p in enumerate(["A1", "D2", "F#2", "B2"])],
                    60.0,
                    vel,
                ),
                f"bowed tremolo at {dyn}",
                "arco-tremolo",
                {},
            )
            for dyn, vel in (("p", 0.25), ("mf", MF), ("f", 0.8))
        },  # fmt: skip
        "trill": (
            piece([(p, 2.0, k, "tr") for k, p in enumerate(["F1", "B1", "E2", "A2"])], 60.0, 0.4),
            "trills a tone up (TRILL_RATE 14)",
            "arco-major-trill",
            {},
        ),  # fmt: skip
        "harmonics": (
            piece(
                [(p, 2.0, k, "harm") for k, p in enumerate(["E2", "A2", "D3", "G3", "B2", "E3"])],
                60.0,
            ),
            "natural harmonics (octaves on each string; the fifths on E and A)",
            "natural-harmonic",
            {},
        ),  # fmt: skip
        "tasto": (scale("tasto", ioi_s=held), "sul tasto (TASTO_X_M 0.20 m)", "arco-sul-tasto", {}),
        "ponticello": (
            scale("pont", ioi_s=held),
            "sul ponticello (8 mm)",
            "arco-sul-ponticello",
            {},
        ),
        "mute": (scale(ioi_s=held), "con sordino (the cello's mute)", "con-sord", {"mute": True}),
        "ordinary_held": (scale(ioi_s=held), "the colours' ordinary notes", None, {}),
        "tratto": (
            scale("clt", ioi_s=held),
            "col legno tratto (the cello's wood)",
            "arco-col-legno-tratto",
            {},
        ),  # fmt: skip
        "battuto": (
            piece([(p, 1.0, k, "clb") for k, p in enumerate(["E1", "A1", "D2", "G2", "B2"])], 60.0),
            "col legno battuto (the cello's 80 g struck bow)",
            "arco-col-legno-battuto",
            {},
        ),  # fmt: skip
        "pizz": (
            piece([(p, 1.0, k, "z") for k, p in enumerate(SCALE)], 90.0),
            "pizzicato (fitted to Iowa on session 1's body)",
            "pizz-normal",
            {},
        ),  # fmt: skip
        "snap": (
            piece([(p, 1.0, k, "snap") for k, p in enumerate(["E1", "A1", "D2", "G2"])], 60.0, 0.8),
            "snap pizzicato (the violin's fingerboard contact)",
            "snap-pizz",
            {},
        ),  # fmt: skip
        "gliss": (
            piece(
                [
                    ("F1", 2.0, 0, "gliss"),
                    ("D2", 2.0, 0, ""),
                    ("D2", 2.0, 1, "gliss"),
                    ("A1", 2.0, 1, ""),
                    ("A1", 2.0, 2, "gliss"),
                    ("B1", 2.0, 2, ""),
                    ("D2", 2.0, 3, "gliss"),
                    ("A2", 2.0, 3, ""),
                    ("A2", 2.0, 4, "gliss"),
                    ("F2", 2.0, 4, ""),
                ],
                60.0,
            ),
            "glissando (his law: 0.081 + 0.079 s a semitone), 9, 5, 2, 7, 4 semitones up and down",
            "arco-glissando",
            {},
        ),  # fmt: skip
        **{
            name: (
                piece([(n, 1.0, k, flag) for k, n in enumerate(VIB_NOTES)], 60.0),
                f"{label}: stopped notes a second each, a bow each",
                tech,
                {},
            )
            for name, flag, label, tech in (
                ("vib_ordinary", "", "ordinary vibrato", "arco-normal"),
                ("molto", "mvib", "molto vibrato", "molto-vibrato"),
                ("non", "nvib", "non vibrato", "non-vibrato"),
            )
        },
        "double_stops": (
            piece(
                [
                    (n, 2.0, k, "")
                    for k, n in enumerate(["E1/A1", "A1/D2", "D2/G2", "G1/D2", "A1/E2", "E1/E2"])
                ],
                60.0,
            ),  # fmt: skip
            "held pairs: the open fourths, the fifths G1/D2 and A1/E2, the octave E1/E2",
            "arco-normal",
            {},
        ),
        "tremolo_pp": (
            piece(
                [(p, 2.0, k, "trem") for k, p in enumerate(["A1", "D2", "F#2", "B2"])], 60.0, 0.15
            ),
            "bowed tremolo at pp",
            "arco-tremolo",
            {},
        ),  # fmt: skip
        "trem_pont": (
            piece(
                [(p, 2.0, k, "trem pont") for k, p in enumerate(["A1", "D2", "F#2", "B2"])], 60.0
            ),
            "bowed tremolo sul ponticello",
            "arco-tremolo",
            {},
        ),  # fmt: skip
        "slides": (
            piece(
                [
                    ("A1", 2.0, 0, ""),
                    ("E2", 2.0, 0, "port"),
                    ("D2", 2.0, 1, ""),
                    ("A2", 2.0, 1, "port sul:D"),
                    ("F#2", 2.0, 2, ""),
                    ("B1", 2.0, 2, "port"),
                ],
                60.0,
            ),
            "expressive slides (portamento) within a bow, one sul D",
            "arco-normal",
            {},
        ),  # fmt: skip
        "sul_string": (
            piece(
                [(p, 1.0, k, "sul:D") for k, p in enumerate(["A2", "B2", "C3", "D3", "E3"])], 60.0
            ),
            "a string mark: the line on the D string (high positions)",
            "arco-normal",
            {},
        ),  # fmt: skip
        "pizz_trem": (
            piece(
                [(p, 2.0, k, "z trem") for k, p in enumerate(["E1", "A1", "D2", "G2"])], 60.0, 0.6
            ),
            "pizzicato tremolo (the cello's: two fingers in turn), two beats a note",
            "pizz-tremolo",
            {},
        ),  # fmt: skip
        "pizz_gliss": (
            piece(
                [
                    (n, 2.0, k, "z gliss" if k % 2 == 0 else "z")
                    for k, n in enumerate(["E1", "B1", "A1", "E2", "D2", "A2"])
                ],
                60.0,
                0.5,
            ),
            "pizzicato glissando (the cello's: plucked once, the finger sliding on)",
            "pizz-glissando",
            {},
        ),  # fmt: skip
    }


def _string_rows(notes: list) -> dict:
    """Per string: the notes, their share in Helmholtz motion, the median time to settle of those
    that settle (s), and how many never settle inside the note."""
    out = {}
    for s in "EADG":
        ns = [n for n in notes if n.get("string") == s and n["motion"] != "short"]
        if ns:
            st = np.array([n["settle_s"] for n in ns], dtype=float)
            ok = st[np.isfinite(st)]
            out[s] = {
                "notes": len(ns),
                "helmholtz": round(float(np.mean([n["motion"] == "helmholtz" for n in ns])), 2),
                "settle_s": round(float(np.median(ok)), 3) if ok.size else None,
                "unsettled": int(st.size - ok.size),
            }
    return out


def _measures(name: str, res: dict, ordinary: dict | None) -> dict:
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import philharmonia as ph

    fs = en.FS_SIM
    x = res["_out"]["radiated"]
    sch = res["_schedule"]
    spans = [(nt["t"], nt["end"], nt["midi"]) for nt in res["note_times"]]
    m: dict = {}
    if sch.tremolo:
        m["tremolo"] = []
        for a, b, _r in sch.tremolo:
            seg = x[int(a * fs) : int(b * fs)]
            r = ph.tremolo(seg, fs, instrument=INST)
            m["tremolo"].append({"rate_hz": r.get("rate_hz"), "swing_db": r.get("swing_db"),
                                 "rough": rough_share(seg, fs)})  # fmt: skip
    if sch.trills:
        m["trill"] = []
        for a, b, aux, _r, *_h in sch.trills:
            mm = next(mi for t, _e, mi in spans if abs(t - a) < 1e-6)
            seg = x[int(a * fs) : int(b * fs)]
            lo_m, hi_m = min(mm, aux), max(mm, aux)
            m["trill"].append({**ph.trill_track(seg, fs, _f0(lo_m)),
                               "harm4": trill_rate(seg, fs, _f0(lo_m), _f0(hi_m))})  # fmt: skip
    if name in ("detache", "legato", "tenuto", "portato", "staccato", "martele", "accent",
                "spiccato"):  # fmt: skip
        m["articulated"] = {k: v for k, v in ph.articulated(x, fs, instrument=INST).items()
                            if k in (*STROKE_FIGS, "notes")}  # fmt: skip
        starts = [t0 for t0, _t1, _m in _notes_of(x, fs, _f0(min(mi for _a, _b, mi in spans)))]
        m["articulated"]["pitch_ioi_s"] = (
            round(float(np.median(np.diff(starts))), 3) if len(starts) > 2 else None
        )
        m["articulated"]["pitch_notes"] = len(starts)
        his = _his_envelope(name)
        if his is not None:  # the whole stroke's shape (the cello's staccato fit)
            env = envelope_at(x, fs, [t0 for t0, _t1, _m in spans])
            m["envelope_db"] = [None if np.isnan(v) else round(float(v), 2) for v in env]
            m["envelope_err_db"] = envelope_err(env, his)
    if name == "harmonics":
        m["harmonicity"] = [
            {
                "midi": mm,
                **ph.harmonicity(x[int(a * fs) : int(b * fs)], fs, _f0(mm), instrument=INST),
            }
            for a, b, mm in spans
        ]
    if name in ("battuto", "pizz", "snap"):
        rows = []
        for a, b, mm in spans:
            seg = x[int(a * fs) : int(b * fs)]
            sp = ph.spectrum(seg, fs, _f0(mm), instrument=INST)
            rows.append({"midi": mm, **_decay(seg, fs),
                         "centroid_hz": sp.get("centroid_hz") if sp else None})  # fmt: skip
        m["notes"] = rows
        m["fall_db_s"] = _q([r.get("fall_db_s") for r in rows], 1)
        m["centroid_hz"] = _q([r["centroid_hz"] for r in rows], 0)
    if ordinary and name in ("tasto", "ponticello", "mute", "tratto"):
        rows = []
        for (a, b, mm), (oa, ob, om) in zip(spans, ordinary["spans"], strict=False):
            if mm != om:
                continue
            xs, xo = x[int(a * fs) : int(b * fs)], ordinary["x"][int(oa * fs) : int(ob * fs)]
            s = ph.spectrum(xs, fs, _f0(mm), instrument=INST)
            o = ph.spectrum(xo, fs, _f0(mm), instrument=INST)
            if s and o:
                ts, to = ph.thirds(xs, fs), ph.thirds(xo, fs)
                rows.append({"midi": mm, "string": STRING_OF.get(_name(mm)), **_vs(s, o),
                             "thirds_diff_db": {k: round(ts[k] - to[k], 2) for k in to}})  # fmt: skip
        m["vs_ordinary"] = {k: _q([r[k] for r in rows]) for k in ("centroid_ratio", "h1_diff_db",
                                                                  "floor_diff_db")}  # fmt: skip
        m["vs_ordinary_rows"] = rows
    return m


STROKE_OF = {"detache": "arco-detache", "legato": "arco-legato", "tenuto": "arco-tenuto",
             "portato": "arco-portato", "staccato": "arco-staccato", "martele": "arco-martele",
             "spiccato": "arco-spiccato"}  # fmt: skip
ENV_FIT_S = 0.34  # the envelope compared up to his staccato's next note (pitch spacing 0.33-0.38 s)


def _his_envelope(name: str) -> np.ndarray | None:
    """His median stroke envelope for a take (``reference.json``), or None."""
    tech = STROKE_OF.get(name)
    path = OUT / "reference.json"
    if tech is None or not path.exists():
        return None
    rows = json.loads(path.read_text(encoding="utf-8"))["strokes"].get(tech, {}).get("rows", [])
    envs = [np.array([np.nan if v is None else v for v in r["envelope_db"]], float)
            for r in rows if r.get("envelope_db")]  # fmt: skip
    if not envs:
        return None
    n = min(e.size for e in envs)
    return np.nanmedian(np.array([e[:n] for e in envs]), axis=0)


def envelope_at(x: np.ndarray, fs: float, starts: list[float]) -> np.ndarray:
    """``philharmonia.stroke_envelope`` with the onsets at the notes' scheduled starts (each the
    level's minimum within 20 ms before to 40 ms after it): a ringing stroke's next note rises
    less than the 10 dB the level detector needs (BASS_PLAN.md "The release")."""
    from tutti.strings.violin import philharmonia as ph

    t, db = ph.envelope_db(x, fs, win_s=ph.ANALYSIS[INST].art_s, hop_s=0.002)
    hop = t[1] - t[0]
    ons = []
    for t0 in starts:
        a, b = np.searchsorted(t, t0 - 0.02), np.searchsorted(t, t0 + 0.04)
        if b > a:
            ons.append(a + int(np.argmin(db[a:b])))
    rows = []
    for a, b in zip(ons[:-1], ons[1:], strict=False):
        g = np.full(int(ENV_SPAN_S / hop), np.nan)
        k = min(g.size, b - a)
        g[:k] = db[a : a + k] - db[a:b].max()
        rows.append(g)
    if not rows:
        return np.array([])
    with np.errstate(all="ignore"):
        m = np.nanmedian(np.array(rows), axis=0)
    return m[:: int(round(0.01 / hop))]  # stroke_envelope's 10 ms grid


def envelope_err(ours: np.ndarray, his: np.ndarray, fit_s: float = ENV_FIT_S) -> float | None:
    """The rms of ours - his over the first ``fit_s`` (both clipped at -30 dB, the cello's)."""
    n = min(ours.size, his.size)
    k = min(n, int(round(fit_s / ENV_SPAN_S * n)))
    d = np.clip(ours[:k], -30, 0) - np.clip(his[:k], -30, 0)
    d = d[np.isfinite(d)]
    return round(float(np.sqrt(np.mean(d**2))), 2) if d.size else None


def _name(m: int) -> str:
    return ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")[m % 12] + str(
        m // 12 - 1
    )


def _take(job: tuple) -> dict:
    name, ord_path = job
    import violin_meditation as vm

    from tutti.core import common
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en

    pc, what, his, opts = takes()[name]
    out_dir = OUT / "baseline" / "takes"
    row = {"name": name, "what": what, "his": his}
    try:
        res = vm.play(pc, (1, 99), name, out_dir, seed=SEED,
                      mute_kg=db.MUTE_KG if opts.get("mute") else 0.0, instrument="bass")  # fmt: skip
    except Exception as e:  # noqa: BLE001 - the baseline records what breaks
        row["error"] = f"{type(e).__name__}: {e}"
        row["traceback"] = traceback.format_exc(limit=8)
        return row
    timed = [n for n in res["notes"] if n["motion"] != "short"]
    row["helmholtz_share"] = round(res["helmholtz_share"], 3) if timed else None
    row["settled_90ms_share"] = round(res["settled_90ms_share"], 3) if timed else None
    if name not in ("battuto", "pizz", "snap"):  # bowed: the string's motion per string
        row["by_string"] = _string_rows(res["notes"])
    row["motions"] = [f"{n['midi']}{n.get('string', '')}:{n['motion']}" for n in res["notes"]]
    ordinary = None
    if ord_path and Path(ord_path).exists():
        z = np.load(ord_path, allow_pickle=True)
        ordinary = {"x": z["radiated"], "spans": [tuple(s) for s in z["spans"]]}
    row["measures"] = _measures(name, res, ordinary)
    if name == "ordinary_held":
        np.savez_compressed(
            OUT / "baseline" / "ordinary_spans.npz",
            radiated=res["_out"]["radiated"],
            spans=np.array([(n["t"], n["end"], n["midi"]) for n in res["note_times"]]),
        )
    x = db.to_wav(res["_out"]["radiated"], common.FS)
    common.finish("listen", f"model_{name}", x, root=OUT / "baseline")
    for extra in ("_plate.wav", ".png"):
        (OUT / "baseline" / "listen" / f"model_{name}{extra}").unlink(missing_ok=True)
    row["seconds"] = round(res["_out"]["radiated"].size / en.FS_SIM, 2)
    return row


def baseline(only: list[str] | None, workers: int) -> dict:
    (OUT / "baseline").mkdir(parents=True, exist_ok=True)
    ord_path = OUT / "baseline" / "ordinary_spans.npz"
    names = list(takes()) if not only else only
    rows = {}
    if "ordinary_held" in names or not ord_path.exists():
        rows["ordinary_held"] = _take(("ordinary_held", None))
        print("ordinary_held", rows["ordinary_held"].get("helmholtz_share"), flush=True)
    rest = [n for n in names if n != "ordinary_held"]
    # the struck bow runs in Python (slow): first, so it isn't the last to finish
    rest.sort(key=lambda n: n != "battuto")
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(_take, [(n, str(ord_path)) for n in rest]):
            rows[r["name"]] = r
            print(r["name"], r.get("error") or r.get("helmholtz_share"), r.get("by_string"),
                  flush=True)  # fmt: skip
    path = OUT / "baseline" / "baseline.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update(rows)
    path.write_text(json.dumps(old, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    return old


_PROFILE0: dict = {}


def _set_profile(db, settings: dict) -> None:
    """``settings`` over the bass's own PROFILE, every job from the module's defaults (a pool's
    worker keeps the last job's otherwise: the cello's lesson, CLAUDE.md "Session 9")."""
    if not _PROFILE0:
        _PROFILE0.update(db.PROFILE)
    db.PROFILE.clear()
    db.PROFILE.update(_PROFILE0)
    db.PROFILE.update(settings)


def _sweep_job(job: tuple) -> dict:
    """One take with ``settings`` over ``bass.PROFILE`` (player names) on ``seed``: its measures,
    nothing written but the row."""
    name, settings, seed = job
    import violin_meditation as vm

    from tutti.strings.bass import bass as db

    _set_profile(db, _bass_settings(db, settings))
    pc, _what, _his, opts = takes()[name]
    out_dir = OUT / "sweeps" / "takes"
    tag = "_".join(f"{k}{v}" for k, v in settings.items()) or "defaults"
    row = {"name": name, "settings": settings, "seed": seed}
    try:
        res = vm.play(pc, (1, 99), f"{name}_{tag}_s{seed}", out_dir, seed=seed,
                      mute_kg=db.MUTE_KG if opts.get("mute") else 0.0, instrument="bass")  # fmt: skip
    except Exception as e:  # noqa: BLE001
        row["error"] = f"{type(e).__name__}: {e}"
        return row
    row["helmholtz_share"] = round(res["helmholtz_share"], 3)
    row["by_string"] = _string_rows(res["notes"])
    ordinary = None
    path = OUT / "sweeps" / "takes" / f"ordinary_s{seed}.npz"
    if name in COLOUR_TAKES and path.exists():
        z = np.load(path, allow_pickle=True)
        ordinary = {"x": z["radiated"], "spans": [tuple(s) for s in z["spans"]]}
    row["measures"] = _measures(name, res, ordinary)
    for f in out_dir.glob(f"{name}_{tag}_s{seed}*"):
        f.unlink()
    return row


COLOUR_TAKES = ("tasto", "ponticello", "mute", "tratto")


def _ordinary_job(seed: int) -> int:
    """The colours' ordinary notes on today's defaults and ``seed`` (``sweeps/takes/``), each
    colour's sweep row compared with them note by note."""
    import violin_meditation as vm

    from tutti.strings.bass import bass as db

    _set_profile(db, _bass_settings(db, {}))
    pc, *_r = takes()["ordinary_held"]
    out_dir = OUT / "sweeps" / "takes"
    res = vm.play(pc, (1, 99), f"ordinary_s{seed}", out_dir, seed=seed, instrument="bass")
    np.savez_compressed(
        out_dir / f"ordinary_s{seed}.npz",
        radiated=res["_out"]["radiated"],
        spans=np.array([(n["t"], n["end"], n["midi"]) for n in res["note_times"]]),
    )
    for f in out_dir.glob(f"ordinary_s{seed}*"):
        if f.suffix != ".npz":
            f.unlink()
    return seed


def sweep(name: str, grid: list[dict], seeds: list[int], workers: int, tag: str) -> list:
    """``grid``'s settings x ``seeds`` on take ``name`` -> ``sweeps/{tag}.json`` (a colour against
    today's ordinary notes on the same seeds)."""
    jobs = [(name, g, sd) for g in grid for sd in seeds]
    with ProcessPoolExecutor(workers) as ex:
        if name in COLOUR_TAKES:
            list(ex.map(_ordinary_job, seeds))
        rows = list(ex.map(_sweep_job, jobs))
    (OUT / "sweeps").mkdir(parents=True, exist_ok=True)
    (OUT / "sweeps" / f"{tag}.json").write_text(
        json.dumps(rows, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    for g in grid:
        rs = [r for r in rows if r["settings"] == g and "error" not in r]
        hz = {s: round(float(np.mean([r["by_string"].get(s, {}).get("helmholtz", np.nan)
                                       for r in rs])), 2) for s in "EADG"}  # fmt: skip
        never = {
            s: int(sum(r["by_string"].get(s, {}).get("unsettled", 0) for r in rs)) for s in "EADG"
        }
        art = [r["measures"].get("articulated", {}) for r in rs]
        figs = {k: _q([a.get(k) for a in art]) for k in (*STROKE_FIGS, "pitch_ioi_s")}
        if name in COLOUR_TAKES:
            vs = [r["measures"].get("vs_ordinary_rows", []) for r in rs]
            vs = [v for rr in vs for v in rr]
            figs = {k: _q([v[k] for v in vs]) for k in ("centroid_ratio", "h1_diff_db",
                                                         "floor_diff_db")}  # fmt: skip
        print(g, "Helmholtz", hz, "never", never, figs, flush=True)
    return rows


def _fmt(q, nd=2) -> str:
    if not q:
        return "-"
    return f"{q[1]:.{nd}f} ({q[0]:.{nd}f}-{q[2]:.{nd}f})"


def table() -> str:
    """His figures against ours, one row per articulation (``baseline/README_table.md``)."""
    ref = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))
    base = json.loads((OUT / "baseline" / "baseline.json").read_text(encoding="utf-8"))
    lines = ["| take | his | ours | Helmholtz E / A / D / G | settle s E / A / D / G |",
             "|---|---|---|---|---|"]  # fmt: skip
    for name, r in base.items():
        if "error" in r:
            lines.append(f"| {name} | | **error**: {r['error'][:80]} | | |")
            continue
        ms, his, ours = r["measures"], "", ""
        tech = r.get("his")
        if "articulated" in ms and tech in ref["strokes"]:
            h = ref["strokes"][tech]
            a = ms["articulated"]
            his = (f"by pitch {_fmt(h['pitch_ioi_s'])} s apart, onsets {_fmt(h['ioi_s'])}, "
                   f"attack {_fmt(h['attack_s'], 3)}, "
                   f"fall10 {_fmt(h['fall10_s'], 3)}, end {_fmt(h['end_db'], 1)} dB")  # fmt: skip
            ours = (f"by pitch {a.get('pitch_ioi_s')} s apart, onsets {a.get('ioi_s')}, "
                    f"attack {a.get('attack_s')}, "
                    f"fall10 {a.get('fall10_s')}, end {a.get('end_db')} dB")  # fmt: skip
        elif "tremolo" in ms:
            his = ", ".join(f"{t['note']} {t.get('rate_hz')} Hz" for t in ref["tremolo"])
            ours = ", ".join(f"{t.get('rate_hz')} Hz" for t in ms["tremolo"])
        elif "trill" in ms:
            his = ", ".join(
                f"{t['note']} {t['harm4'].get('rate_hz')} notes/s" for t in ref["trill"]
            )
            ours = ", ".join(f"{t['harm4'].get('rate_hz')} notes/s" for t in ms["trill"])
        elif "harmonicity" in ms:
            his = f"speaks {_q([h.get('speaks') for h in ref['harmonics']], 2)}"
            ours = f"speaks {_q([h.get('speaks') for h in ms['harmonicity']], 2)}"
        elif "vs_ordinary" in ms and tech in ref["colours"]:
            h, o = ref["colours"][tech], ms["vs_ordinary"]
            his = f"centroid x {_fmt(h['centroid_ratio'])}, h1 {_fmt(h['h1_diff_db'], 1)} dB"
            ours = f"centroid x {_fmt(o['centroid_ratio'])}, h1 {_fmt(o['h1_diff_db'], 1)} dB"
        elif "fall_db_s" in ms:
            key = "battuto" if name == "battuto" else "pizz"
            h = ref.get(key, {})
            his = f"fall {_fmt(h.get('fall_db_s'), 0)} dB/s, centroid {_fmt(h.get('centroid_hz'), 0)} Hz"
            ours = f"fall {_fmt(ms['fall_db_s'], 0)} dB/s, centroid {_fmt(ms['centroid_hz'], 0)} Hz"
        bs = r.get("by_string", {})
        hz = " / ".join(str(bs[s]["helmholtz"]) if s in bs else "-" for s in "EADG")
        st = " / ".join(
            f"{bs[s]['settle_s']}"
            + (f" ({bs[s]['unsettled']} never)" if bs[s]["unsettled"] else "")
            if s in bs
            else "-"
            for s in "EADG"
        )
        lines.append(f"| {name} | {his} | {ours} | {hz} | {st} |")
    text = "\n".join(lines) + "\n"
    (OUT / "baseline" / "README_table.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("reference", "baseline", "table", "sweep", "listen"))
    ap.add_argument("--folder", default="listen", help="listen: the folder under listen/")
    ap.add_argument("--ours", nargs="*", default=[], help="listen: take:label (today's defaults)")
    ap.add_argument("--his", nargs="*", default=[], help="listen: technique:note:label")
    ap.add_argument("--take", default="martele")
    ap.add_argument("--grid", default="[{}]", help="a JSON list of PROFILE settings")
    ap.add_argument("--seeds", type=int, nargs="*", default=[1, 2, 3])
    ap.add_argument("--tag", default="sweep")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.mode == "reference":
        reference()
    elif a.mode == "baseline":
        baseline(a.only, a.workers)
    elif a.mode == "sweep":
        sweep(a.take, json.loads(a.grid), a.seeds, a.workers, a.tag)
    elif a.mode == "listen":
        for spec in a.his:
            tech, note, label = spec.split(":")
            his_file(tech, note, a.folder, label)
        jobs = []
        for spec in a.ours:  # take:label[:{"PROFILE": value, ...}]
            name, label, *sets = spec.split(":", 2)
            jobs.append((name, json.loads(sets[0]) if sets else {}, label, a.folder))
        with ProcessPoolExecutor(a.workers) as ex:
            for label in ex.map(_listen_job, jobs):
                print(label, flush=True)
    else:
        table()


# the bass module's own settings a take may set ("db.NAME": the bow's ribbon, hair, friction, the
# strings' losses, the pad), each job from the module's defaults
DB_KEYS = ("RIBBON_WIDTH_M", "RIBBON_POINTS", "HAIR_K_N_M", "HAIR_WAVES", "FRICTION", "BOW",
           "PLUCK", "STRING_T60_F1_S", "STRING_T60_F2_S", "VERTICAL_STIFFNESS_N_M", "VERTICAL_A0_RATIO",
           "BATTUTO_BOW_X_M", "BRIDGE_BOUNCE_HZ", "BATTUTO_HOLD_N", "BATTUTO_HOLD_S",
           "BATTUTO_BOARD")  # fmt: skip
_DB0: dict = {}


def _bass_settings(db, settings: dict) -> dict:
    """``settings``' "db.NAME" set on the bass module (from its defaults), the rest returned, with
    a rosin stream per contact point."""
    import math

    from tutti.strings.violin import engine as en

    if not _DB0:
        _DB0.update({k: getattr(db, k) for k in DB_KEYS})
    for k, v in _DB0.items():
        setattr(db, k, v)
    rest = {}
    for k, v in settings.items():
        if not k.startswith("db."):
            rest[k] = v
            continue
        attr = k[3:]
        if attr == "FRICTION":
            v = en.Friction(*v)
        elif attr == "PLUCK":
            v = en.Pluck(*v)
        elif attr == "HAIR_K_N_M" and v is None:
            v = math.inf
        setattr(db, attr, v)
    rest["ROSIN_POINTS"] = max(4, int(db.RIBBON_POINTS))
    return rest


def _listen_job(job: tuple) -> str:
    """One take for the ear: ``settings`` over ``bass.PROFILE``, seed 7, written at -20 LUFS."""
    name, settings, label, folder = job
    import violin_meditation as vm

    from tutti.core import common
    from tutti.strings.bass import bass as db

    _set_profile(db, _bass_settings(db, settings))
    pc, _what, _his, opts = takes()[name]
    tmp = OUT / "listen" / folder / "_takes"
    res = vm.play(pc, (1, 99), label, tmp, seed=SEED,
                  mute_kg=db.MUTE_KG if opts.get("mute") else 0.0, instrument="bass")  # fmt: skip
    common.finish(folder, label, db.to_wav(res["_out"]["radiated"], common.FS), root=OUT / "listen")
    for extra in ("_plate.wav", ".png"):
        (OUT / "listen" / folder / f"{label}{extra}").unlink(missing_ok=True)
    for f in tmp.glob(f"{label}*"):
        f.unlink()
    return label


def his_file(tech: str, note: str, folder: str, label: str) -> None:
    """His phrase (``tech`` on ``note``) at -20 LUFS beside ours."""
    from scipy.signal import resample_poly

    from tutti.core import common
    from tutti.strings.violin import philharmonia as ph

    s = next(s for s in ph.samples(tech, instrument=INST) if s.note == note)
    x, fs = ph.load(s)
    common.finish(folder, label, resample_poly(x, int(common.FS), int(fs)), root=OUT / "listen")
    for extra in ("_plate.wav", ".png"):
        (OUT / "listen" / folder / f"{label}{extra}").unlink(missing_ok=True)


def trill_rate(x, fs, f_lo, f_hi, hyst=0.5, win_s=0.06, hop_s=0.004) -> dict:
    """A low trill's notes a second (``philharmonia.trill_track`` misreads the bass's: F1-G1 are
    5.4 Hz apart, its YIN found notes 520 c apart): which note sounds frame by frame from the two
    notes' 4th harmonics (21 Hz apart at F1-G1, clear of each other's others; a major second is
    nearly 9 : 8, so the 8th-12th collide), +-1 % bands in 60 ms frames, a change counted once the
    log ratio passes ``hyst`` of the way from its median to the far note's 20th / 80th percentile.
    Checked on synthetic F1-G1 trills at 5 / 7 / 10 / 14 notes a second: read 5.0 / 7.0 / 10.0 /
    14.0. On his F1 trill the threshold matters (0.3: 11.8, 0.5: 9.2, 0.7: 6.6); his level's
    modulation peaks at 4.4-4.9 Hz, once a cycle (two notes): 8.8-9.8, so 0.5."""
    from scipy import signal

    f, t, z = signal.stft(x, fs, nperseg=int(win_s * fs), noverlap=int((win_s - hop_s) * fs),
                          nfft=1 << 14)  # fmt: skip
    p = np.abs(z) ** 2

    def band(fc):
        return p[(f > fc * 0.99) & (f < fc * 1.01)].sum(0)

    lo, hi = band(4 * f_lo), band(4 * f_hi)
    tot = p[(f > 60) & (f < 1000)].sum(0)
    on = tot > np.percentile(tot, 95) * 10 ** (-25 / 10)
    if on.sum() < 50:
        return {"rate_hz": None}
    r = signal.savgol_filter(np.log10((hi + 1e-20) / (lo + 1e-20)), 7, 2)
    v = r[on]
    mid = np.median(v)
    th_hi = mid + hyst * (np.percentile(v, 80) - mid)
    th_lo = mid - hyst * (mid - np.percentile(v, 20))
    state, zc = 0, []
    for i in np.flatnonzero(on):
        if state <= 0 and r[i] > th_hi:
            if state < 0:
                zc.append(t[i])
            state = 1
        elif state >= 0 and r[i] < th_lo:
            if state > 0:
                zc.append(t[i])
            state = -1
    if len(zc) < 4:
        return {"rate_hz": None, "changes": len(zc)}
    return {"rate_hz": round((len(zc) - 1) / (zc[-1] - zc[0]), 2), "changes": len(zc)}


def rough_share(x: np.ndarray, fs: float, lo_hz: float = 30.0, below: float = 0.95) -> float | None:
    """``cello_texture.periodicity`` for the bass (periods down to ``lo_hz``: A1 is 55 Hz, under
    the cello's 60): the share of 60 ms frames within 30 dB of the loudest whose best normalized
    autocorrelation is under ``below`` (the cello's screen: rough, not a clean period)."""
    step = max(1, int(fs // 16000))
    x, fs = x[::step], fs / step
    n, lo, hi = int(0.06 * fs), int(fs / 700), int(fs / lo_hz)
    starts = list(range(0, x.size - n - hi, n))
    if not starts:
        return None
    rms = np.array([np.sqrt(np.mean(x[i : i + n] ** 2)) for i in starts])
    vals = []
    for i, e in zip(starts, rms, strict=True):
        if e < rms.max() * 10 ** (-30 / 20):
            continue
        a = x[i : i + n]
        aa = a @ a
        best = 0.0
        for lag in range(lo, hi):
            b = x[i + lag : i + lag + n]
            best = max(best, float(a @ b / np.sqrt(aa * (b @ b) + 1e-30)))
        vals.append(best)
    return round(float(np.mean(np.array(vals) < below)), 3) if vals else None


if __name__ == "__main__":
    main()
