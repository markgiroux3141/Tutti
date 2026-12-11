"""SR7's planners in Rust (``crates/tutti-plan``) against Python's (``fingering.py``,
``bowing.py``), bit for bit: every Piece the scripts build (the flags Pieces of
``tests/performance/test_score_flags.py``) scheduled, then planned both ways on each of the four
instruments' hands. Without pins the plans must be the same place for place, direction for
direction, cut for cut.

Both plan each instrument with its own finger table (``fingering.finger_of`` reads the playing
instrument's since 2026-12-11; before, the cello was planned with the violin's).

Then the service over the score format: pins kept, planned fields with their reasons.
"""

from __future__ import annotations

import importlib.util
import json
from contextlib import contextmanager
from functools import cache
from pathlib import Path

import pytest

from tutti.score import fill as score_fill
from tutti.score import plan as rplan

REPO = Path(__file__).resolve().parents[2]
INSTRUMENTS = ("violin", "viola", "cello", "bass")
STYLE = REPO / "config" / "styles" / "strings" / "default.json"
DANSE = REPO / "data" / "scores" / "tchaikovsky" / "nutcracker" / "danse_arabe_vn_vc.ly"


@cache
def pieces() -> dict:
    path = REPO / "tests" / "performance" / "test_score_flags.py"
    spec = importlib.util.spec_from_file_location("score_flags_pieces", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.built()[0]


@contextmanager
def hand(instrument: str):
    """The instrument's player on ``player`` (its ``playing()``), as the scripts plan it."""
    if instrument == "violin":
        yield
        return
    if instrument == "cello":
        from tutti.strings.violin import cello as mod
    elif instrument == "viola":
        from tutti.strings.viola import viola as mod
    else:
        from tutti.strings.bass import bass as mod
    with mod.playing():
        yield


@pytest.mark.parametrize("instrument", INSTRUMENTS)
def test_the_planner_reads_the_instrument_s_own_finger_table(instrument):
    from tutti.strings.violin import fingering, player

    with hand(instrument):
        table = [fingering.finger_of(d, b) for b in range(1, 17) for d in range(1, 30)]
        assert table == [player.finger_of(d, b) for b in range(1, 17) for d in range(1, 30)]
        own = table
    violin = [player.finger_of(d, b) for b in range(1, 17) for d in range(1, 30)]
    # the cello's and the bass's hands differ from the violin's; the viola's is the violin's
    assert (own != violin) == (instrument in ("cello", "bass"))


def place(p) -> dict | None:
    if p is None:
        return None
    return {
        "string": int(p.string),
        "finger": int(p.finger),
        "offset": int(p.offset),
        "position": int(p.position),
    }


def fnote(n) -> dict:
    return {
        "midi": int(n.midi),
        "t0": float(n.t0),
        "t1": float(n.t1),
        "stroke": None if n.stroke is None else int(n.stroke),
        "only": None if n.only is None else int(n.only),
        "aux": None if n.aux is None else int(n.aux),
        "free": bool(n.free),
        "slide": n.slide,
    }


def snotes(sch) -> list[dict]:
    """``sch.notes`` with the level at each onset, as ``divide_slurs`` reads it."""
    vel_at: dict = {}
    for e in sch.events:
        if e.on:
            vel_at.setdefault(round(e.t_s, 6), e.vel)
    return [
        {
            "t0": float(a),
            "t1": float(b),
            "bar": int(bar),
            "beat": float(beat),
            "stroke": int(st),
            "vel": float(vel_at.get(round(a, 6), 0.5)),
        }
        for a, b, _m, bar, beat, st, _f in sch.notes
    ]


STYLES = (
    (None, "style"),
    ("cnsm_soloist", "style"),
    ("elman_1919", "style"),
    ("elman_1919", "all"),
)


# each instrument's vibrato styles (the scripts': Elman's at the user's depth for the violin, the
# URMP cellists' for the cello and the bass; the others to cover the rules' branches)
VIBRATO = {
    "violin": (("elman_1919", None), ("cnsm_soloist", None), ("elman_1919", 1.0)),
    "viola": (("urmp_cellists", None), ("cnsm_soloist", 0.8)),
    "cello": (("urmp_cellists", None), ("elman_1919", None)),
    "bass": (("urmp_cellists", None),),
}
# the open pitches -> the string below: the scripts' tables (``vibrato_rules``' violin and
# cello ones, ``violin_meditation.BASS_OPEN_MIDI_LOWER``) and the viola's from its strings (no
# script stops the viola's open pitches)
LOWER = {
    "violin": None,
    "viola": {55: ("C", 48), 62: ("G", 55), 69: ("D", 62)},
    "cello": "cello",
    "bass": {33: ("E", 28), 38: ("A", 33), 43: ("D", 38)},
}


def vibrato_requests(instrument, name, pc, sch, prof, expect, reqs) -> None:
    """Python's vibrato plan of a piece as ``violin_meditation.py`` runs it, and the request."""
    from tutti.strings.violin import vibrato_rules as vr

    starts = []
    for b0, _b1 in pc.phrases:
        k = next((j for j, nn in enumerate(sch.notes) if nn[3] >= b0), None)
        if k:
            starts.append(sch.notes[k][0])
    feats = vr.schedule_features(sch, starts or None)
    lower = LOWER[instrument]
    lower = vr.CELLO_OPEN_MIDI_LOWER if lower == "cello" else lower
    still = {round(a, 6) for a, _b, k in sch.vib_marks if k == "non"}
    stops = vr.stopped_open_notes(sch.notes, marked=sch.articulations, lower=lower)
    stops = [s for s in stops if round(s[0], 6) not in still]
    notes = [
        {"t0": n["t0"], "t1": n["t1"], "midi": int(n["midi"]), "velocity": n["velocity"]}
        for n in feats
    ]
    for n, s in zip(notes, sch.notes, strict=True):
        n["stroke"] = int(s[5])
    for style, depth in VIBRATO[instrument]:
        st = vr.style(style, depth)
        p = vr.plan(feats, st)
        marked = vr.apply_marks(p, sch.vib_marks, st.level_c, instrument)
        expect.append(
            (name, f"vibrato {style} {depth}", {"plan": p, "stops": stops, "marked": marked})
        )
        reqs.append(
            {
                "op": "vibrato",
                "profile": prof,
                "rules": [str(r) for r in rplan.VIBRATO_RULES],
                "style": style,
                "depth": depth,
                "notes": notes,
                "gaps": starts or None,
                "marks": [list(m) for m in sch.vib_marks],
                "articulations": [list(a) for a in sch.articulations],
            }
        )


def python_and_requests(instrument: str):
    """Python's plans of every piece and the same requests for Rust."""
    from tutti.strings.violin import bowing, fingering, score

    prof = str(rplan.profile(instrument))
    styles = str(rplan.FINGERING_STYLES)
    expect, reqs = [], []
    with hand(instrument):
        for name, pc in sorted(pieces().items()):
            sch = score.schedule(pc, (pc.score[0][0], pc.score[-1][0]))
            # the pieces' slurs fit the bow; a quarter of it as the limit makes the cuts too
            for need in (bowing.DIVIDE_NEED, 0.25):
                short, keys = bowing.divide_slurs(sch, need)
                want = {"strokes": [n[5] for n in short.notes], "cuts": keys}
                if keys:
                    want["spans"] = short.strokes
                expect.append((name, f"divide {need}", want))
                reqs.append({"op": "divide", "profile": prof, "notes": snotes(sch), "need": need})
            div, _keys = bowing.divide_slurs(sch)
            strokes, of_note = bowing.schedule_strokes(div)
            dirs = bowing.plan(strokes)
            expect.append(
                (
                    name,
                    "bowing",
                    {
                        "strokes": [
                            {
                                "t0": s.t0,
                                "t1": s.t1,
                                "downbeat": s.downbeat,
                                "rest_before": s.rest_before,
                                "inner_downbeat": s.inner_downbeat,
                            }
                            for s in strokes
                        ],
                        "of_note": of_note,
                        "dirs": dirs,
                    },
                )
            )
            reqs.append({"op": "bowing", "notes": snotes(div)})
            vibrato_requests(instrument, name, pc, sch, prof, expect, reqs)
            notes = fingering.schedule_notes(sch)
            jn = [fnote(n) for n in notes]
            for style, mode in STYLES:
                try:
                    _f, slides, places = fingering.for_schedule(sch, style, mode)
                    want = {"places": [place(p) for p in places], "slides": slides}
                except ValueError:
                    want = "err"
                    places = None
                expect.append((name, f"fingering {style} {mode}", want))
                reqs.append(
                    {
                        "op": "fingering",
                        "profile": prof,
                        "styles": styles,
                        "style": style,
                        "mode": mode,
                        "notes": jn,
                        "start": None,
                    }
                )
                if style == "cnsm_soloist" and places is not None:
                    st = fingering.style(style)
                    jp = [place(p) for p in places]
                    for k in range(1, len(notes)):
                        if notes[k].slide is True or k % 7 == 1:  # the ports, and a sample
                            pair = fingering.repair(notes, places, k, st)
                            want = None if pair is None else [place(pair[0]), place(pair[1])]
                            expect.append((name, f"repair {k}", want))
                            reqs.append(
                                {
                                    "op": "repair",
                                    "profile": prof,
                                    "styles": styles,
                                    "style": style,
                                    "notes": jn,
                                    "places": jp,
                                    "k": k,
                                }
                            )
            if notes and not any(n.free for n in notes[:1]):  # a hand before the phrase
                start = fingering.Place(3 if instrument != "bass" else 2, 1, 6, 5)
                try:
                    want = {
                        "places": [
                            place(p) for p in fingering.plan(notes, fingering.Style(), start)
                        ]
                    }
                except ValueError:
                    want = "err"
                expect.append((name, "fingering from a hand", want))
                reqs.append(
                    {
                        "op": "fingering",
                        "profile": prof,
                        "styles": styles,
                        "style": None,
                        "mode": "none",
                        "notes": jn,
                        "start": place(start),
                    }
                )
    return expect, reqs


def same(got, want) -> bool:
    if isinstance(want, dict) and isinstance(got, dict):
        return all(k in got and same(got[k], v) for k, v in want.items())
    if isinstance(want, list | tuple) and isinstance(got, list | tuple):
        return len(want) == len(got) and all(same(g, w) for g, w in zip(got, want, strict=True))
    if isinstance(want, bool) or isinstance(got, bool):
        return want == got
    if isinstance(want, int | float) and isinstance(got, int | float):
        return float(want) == float(got)  # exact: bit for bit
    return want == got


@pytest.mark.parametrize("instrument", INSTRUMENTS)
def test_the_planners_agree_on_every_piece(instrument):
    expect, reqs = python_and_requests(instrument)
    got = rplan.batch(reqs)
    assert len(got) == len(expect)
    bad = []
    for (name, what, want), g in zip(expect, got, strict=True):
        if want == "err":
            if "err" not in g:
                bad.append((name, what, "Python refused, Rust planned"))
            continue
        if "err" in g:
            bad.append((name, what, g["err"]))
            continue
        out = g["ok"]
        if what == "fingering from a hand":
            out = {"places": out["places"]}
        if not same(out, want):
            bad.append((name, what, json.dumps(out)[:300], json.dumps(want)[:300]))
    assert not bad, f"{len(bad)} of {len(expect)} differ; first: {bad[:3]}"
    assert len(expect) > 500


@pytest.fixture(scope="module")
def danse_vn(tmp_path_factory) -> Path:
    if not DANSE.exists():
        pytest.skip("the Danse arabe arrangement is not in this checkout")
    path = tmp_path_factory.mktemp("plan") / "vnI.json"
    filled = score_fill(
        DANSE,
        "vnI",
        STYLE,
        REPO / "config" / "strings" / "violin" / "manifest.json",
        rplan.profile("violin"),
    )
    path.write_text(json.dumps(filled), encoding="utf-8", newline="\n")
    return path


def test_the_service_plans_a_part_and_tells_why(danse_vn):
    out = rplan.part(danse_vn, "violin", STYLE, fingering="cnsm_soloist", bowing="plan")
    notes = out["part"]["notes"]
    assert len(out["times_s"]) == len(notes)
    assert out["timing"].startswith("nominal")
    planned = [
        n for n in notes if n["fields"].get("string", {}).get("from", {}).get("kind") == "planned"
    ]
    assert len(planned) > 0.8 * len([n for n in notes if not n.get("chord")])
    r = planned[0]["fields"]["string"]["from"]
    assert r["planner"] == "fingering" and r["rule"] == "cnsm_soloist" and r["why"]
    bows = [n["fields"]["bow"] for n in notes if "bow" in n["fields"]]
    assert bows and all(b["value"] in ("down", "up") for b in bows)
    assert all(b["from"]["kind"] in ("planned", "written", "edit") for b in bows)


def test_the_vibrato_planner_writes_each_note_s_rate_and_swing(danse_vn):
    from tutti.strings.violin import vibrato_rules as vr

    st = vr.style("elman_1919")
    out = rplan.part(danse_vn, "violin", STYLE, vibrato="elman_1919")
    notes = out["part"]["notes"]
    hz = [n["fields"]["vib_hz"] for n in notes]
    cents = [n["fields"]["vib_cents"] for n in notes]
    assert all(h["from"]["kind"] == "planned" and h["from"]["planner"] == "vibrato" for h in hz)
    # the part opens "dolente, molto vibrato": the lexicon marks every note molto (the rate x
    # ``MOLTO``'s); a note without the mark keeps the style's rate
    rate_x = vr.MOLTO["violin"][1]
    for n, h in zip(notes, hz, strict=True):
        molto = n["fields"].get("vib", {}).get("value") == "molto"
        assert h["value"] == (st.rate_hz * rate_x if molto else st.rate_hz)
    assert any(c["value"] > 0 for c in cents)
    why = cents[0]["from"]["why"]
    assert why.startswith("molto vibrato, as marked"), why
    assert "unmarked, elman_1919: level" in why or "unmarked, passagework" in why, why
    # a depth given wins over the file's
    deeper = rplan.part(danse_vn, "violin", STYLE, vibrato="elman_1919", vibrato_depth=1.0)
    ratio = [
        b["fields"]["vib_cents"]["value"] / a["value"]
        for a, b in zip(cents, deeper["part"]["notes"], strict=True)
        if a["value"] > 0
    ]
    # the file's default depth (0.69 of Elman's) against 1.0; molto lifts a swing to at least
    # the style's level, which the depth doesn't scale: the ratio is 1 / depth where the rule's
    # swing is above the level, less where it isn't
    rules = json.loads((REPO / "config/strings/violin/vibrato_rules.json").read_text("utf-8"))
    d0 = rules["default_depth"]["elman_1919"]
    assert ratio and all(1.0 - 1e-12 <= r <= 1.0 / d0 + 1e-9 for r in ratio)
    assert any(r > 1.0 + 1e-6 for r in ratio)


def test_the_style_says_the_player_decides(danse_vn):
    # the style's planners are "player" (today's defaults): nothing planned
    out = rplan.part(danse_vn, "violin", STYLE)
    assert not any(
        r["from"]["kind"] == "planned" for n in out["part"]["notes"] for r in n["fields"].values()
    )


def test_pins_are_kept_and_a_costly_one_is_told(danse_vn, tmp_path):
    filled = json.loads(danse_vn.read_text(encoding="utf-8"))
    free = rplan.part(danse_vn, "violin", STYLE, fingering="cnsm_soloist", bowing="plan")
    notes = free["part"]["notes"]
    # pin a note to a string the planner didn't choose (one that can play it), and a stroke's
    # bow the other way
    opens = {"G": 55, "D": 62, "A": 69, "E": 76}
    i, other = next(
        (k, s)
        for k, n in enumerate(notes)
        if not n.get("chord") and "string" in n["fields"]
        for s in "GDAE"
        if s != n["fields"]["string"]["value"] and n["midi"] > opens[s]
    )
    edit = {"kind": "edit", "origin": {"kind": "inline"}}
    filled["notes"][i]["fields"]["string"] = {"value": other, "from": edit}
    k = next(k for k, n in enumerate(notes) if "bow" in n["fields"])
    flip = "up" if notes[k]["fields"]["bow"]["value"] == "down" else "down"
    filled["notes"][k]["fields"]["bow"] = {"value": flip, "from": edit}
    path = tmp_path / "pinned.json"
    path.write_text(json.dumps(filled), encoding="utf-8", newline="\n")
    out = rplan.part(path, "violin", STYLE, fingering="cnsm_soloist", bowing="plan")
    got = out["part"]["notes"]
    assert got[i]["fields"]["string"] == {"value": other, "from": edit}
    assert got[k]["fields"]["bow"] == {"value": flip, "from": edit}
    told = [f for f in out["part"]["findings"] if f.get("address") == got[i]["address"]]
    assert any("cost the phrase" in f["message"] for f in told), told
