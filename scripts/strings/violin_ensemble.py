"""Violins in ensemble (docs/strings/STRING_SECTION_PLAN.md): several parts, each played by one
or more modelled violinists on one shared clock, then mixed dry.

One clock: the timing rules (``tutti.strings.violin.timing_rules``, the violin's default style)
run once on the parts' composite rhythm (every onset or end of any part, the top sounding
voice's pitch), with their random part off: the ensemble's shared intention, a tempo map from
score beats to seconds.
Every part's notes go through it. Each player then adds only their own onset scatter
(``PLAYER_ONSET_SD_S``) and plays with their own seed (``rng(seed, name)`` inside the player:
intonation, bow wander, vibrato's cycles), so no two players are alike. A section player makes no
expressive slides (``--slides none``: a soloist's, Elman's), and the bowing plan is the score's,
the same for every player.

Pieces (``PIECES``), the Mutopia Project's editions, fetched into the ignored
``cache/strings/section/sources/`` (each folder's ``piece-info.html`` has the licence):

- ``telemann201_adagio``: Telemann, Concerto in G for four violins, TWV 40:201, III Adagio (web:
  https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2117, CC BY-SA 4.0): 13 bars of a
  suspension chain in half and whole notes, four violins and nothing else. The edition's
  ``\\tempo 4 = 70`` (the typesetter's, provisional); no slurs, no dynamics.

    python scripts/strings/violin_ensemble.py take PIECE --part I --player 0 [--seed 1]
        [--body Stoppani]
    python scripts/strings/violin_ensemble.py mix PIECE [--players N] [--name NAME]
    python scripts/strings/violin_ensemble.py clock PIECE      (the shared clock, no render)
    python scripts/strings/violin_ensemble.py screen PIECE     (each take's analysis, before mixing)

-> reports/strings/section/<piece>/takes/<part>_p<player>{,_plate}.wav, .json;
   reports/strings/section/<piece>/<name>{,_plate}.wav, <name>.json (the mix)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "cache" / "strings"
OUT = ROOT / "reports" / "strings" / "section"
sys.path.insert(0, str(ROOT / "scripts" / "strings"))

# Each player's own onset scatter about the shared clock, s (one sd per note). Provisional: model
# knowledge of Rasch, "Synchronization in performed ensemble music", Acustica 43 (1979): onsets in
# small ensembles spread by some tens of ms (to verify against the paper or a multitrack recording).
PLAYER_ONSET_SD_S = 0.02
SECTION_SLIDES = "none"  # a section player: no expressive slides

PIECES = {
    "telemann201_adagio": {
        "title": "G. P. Telemann, Concerto in G for four violins, TWV 40:201, III Adagio",
        "source": "mutopiaproject.org id 2117 (CC BY-SA 4.0), its MIDI's pitches and rhythms",
        "midi": "section/sources/telemann_twv40_201/Concerto_a_4_G-mids/Concerto_a_4_G_score-2.mid",
        "parts": {"I": 1, "II": 2, "III": 3, "IV": 4},  # part -> MIDI track
        "beats_per_bar": 4.0,
        "tempo_bpm": 70.0,  # the edition's \tempo 4 = 70 (the typesetter's: provisional)
        "velocity": 0.4,  # provisional: mp throughout (the edition prints no dynamics)
        # provisional: the suspension chain's cadences (bar 4's A, bar 9's G, bar 13's E)
        "phrases": ((1, 4), (5, 9), (10, 13)),
        "keys": {0: 4},  # provisional: E minor (the movement's cadence; no harmony analysis)
        "baroque": True,  # the vibrato's Bach factor, as the Air
    },
    # Vivaldi's Winter, I, bars 1-11 (web: https://www.mutopiaproject.org/ftp/VivaldiA/O8/winter/,
    # CC BY-SA 3.0): the tutti's portato eighths entering part by part (the cello's bar 1 is below
    # the violin, left out; the viola's line on violins, part "va", mixed only where asked) and
    # the solo's trilled eighths from bar 4 (``violin_vivaldi.trills_piece``). Tempo and the
    # crescendo are ``violin_vivaldi``'s (a performance's, provisional); a steady clock (the
    # tutti's eighths are a pulse, and bar 11 isn't an ending: no final ritardando).
    "winter_opening": {
        "title": "A. Vivaldi, Winter, Op. 8 No. 4, I, bars 1-11 (solo, violins I / II, viola line)",
        "source": "mutopiaproject.org VivaldiA/O8/winter (CC BY-SA 3.0), its MIDI and winter1*.ly",
        "midi": "violin/sources/winter/mids/winter-score.mid",
        "parts": {"solo": "winter_solo", "I": 2, "II": 3, "va": 4},
        "solo_parts": ("solo",),
        "portato_pairs": True,
        "max_beat": 44.0,
        "beats_per_bar": 4.0,
        "tempo_bpm": 88.0,  # violin_vivaldi.TEMPO_BPM: Allegro non molto, provisional
        "velocity": 0.3,
        "dynamics": [(1, 0, 0.3), (4, 0, 0.3), (11, 4, 0.7)],  # violin_vivaldi's, provisional
        "phrases": ((1, 11),),
        "keys": {0: 5},  # F minor
        "clock": "plain",
        "trill_start": "upper",  # Baroque trills from the auxiliary, as violin_vivaldi
        "baroque": True,
    },
    # Bach's Air, violin I, as ``scripts/strings/violin_air.py`` plays it (its score with the
    # edition's slurs and bar 19's trill, its tempo, dynamic, phrases and key): one part, so the
    # shared clock is the rules on that part itself
    "air_violin1": {
        "title": "J. S. Bach, Air, BWV 1068, violin I",
        "source": "mutopiaproject.org id 242 (CC BY-SA 3.0), via scripts/strings/violin_air.py",
        "builder": "violin_air",
        "parts": {"I": None},
        "baroque": True,
    },
}

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def name_of(m: int) -> str:
    return NAMES[m % 12] + str(m // 12 - 1)


def part_notes(spec: dict, part: str) -> list[tuple[float, float, int]]:
    """(onset beats, length beats, MIDI note) of one part from the edition's MIDI (ties merged
    there), up to ``spec["max_beat"]``."""
    import mido

    m = mido.MidiFile(CACHE / spec["midi"])
    tpb = m.ticks_per_beat
    tr = m.tracks[spec["parts"][part]]
    t, on, out = 0, {}, []
    for msg in tr:
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = t
        elif msg.type in ("note_off", "note_on") and msg.note in on:
            a = on.pop(msg.note)
            out.append((a / tpb, (t - a) / tpb, msg.note))
    return [n for n in sorted(out) if n[0] < spec.get("max_beat", np.inf) - 1e-9]


def part_rows(spec: dict, part: str) -> list[tuple[float, float, str, int, str]]:
    r"""(onset beats, length beats, pitch, stroke, marks) per note of one part: a MIDI track (each
    note its own stroke, or ``portato_pairs``: two eighths to a bow with dots, as the edition's
    ``bes8-. \( bes\)-.``), or a built part (``"winter_solo"``)."""
    src = spec["parts"][part]
    if src == "winter_solo":
        import violin_vivaldi as vv

        bpb, rows = spec["beats_per_bar"], []
        for bar, content in vv.trills_piece(pairs=True).score:
            beat = (bar - 1) * bpb
            for name, beats, stroke, flags in content:
                rows.append((beat, beats, name, stroke, flags))
                beat += beats
        return rows
    pairs = spec.get("portato_pairs", False)
    return [
        (a, ln, name_of(m), k // 2 + 1 if pairs else k + 1, "." if pairs else "")
        for k, (a, ln, m) in enumerate(part_notes(spec, part))
    ]


def to_score(rows, bpb: float) -> list:
    """``score.Piece``'s format from rows (onset beats, beats, pitch, stroke, marks)."""
    by_bar: dict[int, list] = {}
    for a, length, name, stroke, flags in rows:
        by_bar.setdefault(int(a // bpb + 1e-9) + 1, []).append((name, length, stroke, flags))
    return sorted(by_bar.items())


def piece_of(spec: dict, score: list):
    import violin_meditation as vm

    from tutti.strings.violin import score as sc

    n_bars = max(b for b, _ in score)
    bpb = spec["beats_per_bar"]
    dyn = spec.get("dynamics") or [(1, 0, spec["velocity"]), (n_bars, bpb, spec["velocity"])]
    pc = sc.Piece(
        score,
        dyn,
        spec["tempo_bpm"],
        {},
        spec["phrases"],
        vm.RUBATO,
        vm.SWELL_VEL,
        vm.SWELL_MIN_S,
        {},
        bpb,
    )
    pc.trill_start = spec.get("trill_start", "main")
    return pc


def shared_clock(spec: dict, style: str = "elman_1919") -> tuple[np.ndarray, np.ndarray, dict]:
    """The ensemble's tempo map: (beats, seconds) at every onset or end of any part, from the
    timing rules on the composite rhythm (the top sounding voice), random part off; or, where
    ``spec["clock"]`` is "plain", the edition's tempo held."""
    from tutti.strings.violin import score as sc
    from tutti.strings.violin import timing_rules as tr

    parts = {
        p: [
            (a, ln, max(sc.midi(x) for x in nm.split("/")))
            for a, ln, nm, _s, _f in part_rows(spec, p)
        ]
        for p in spec["parts"]
    }
    grid = sorted({round(x, 6) for ns in parts.values() for a, ln, _ in ns for x in (a, a + ln)})
    if spec.get("clock") == "plain":
        beats = np.array(grid)
        return beats, beats * 60.0 / spec["tempo_bpm"], {"style": "plain"}
    comp = []
    for a, b in zip(grid[:-1], grid[1:], strict=True):
        sounding = [m for ns in parts.values() for s, ln, m in ns if s <= a + 1e-6 < s + ln]
        if sounding:  # a beat where every part rests is skipped by the composite (none here)
            comp.append((a, b - a, max(sounding)))
    bpb = spec["beats_per_bar"]
    rows = [(a, ln, name_of(m), k + 1, "") for k, (a, ln, m) in enumerate(comp)]
    pc = piece_of(spec, to_score(rows, bpb))
    st = tr.load_style(style)
    timed, info = tr.timing(pc, (1, 10_000), st, keys=spec["keys"], noise="none")
    on = [timed[(bar, i)][0] for bar, content in pc.score for i in range(len(content))]
    end = timed[(pc.score[-1][0], len(pc.score[-1][1]) - 1)][1]
    beats = np.array([a for a, _, _ in comp] + [comp[-1][0] + comp[-1][1]])
    secs = np.array(on + [end])
    return beats, secs, {"style": style, "amount": st.amount, "deviation": info["deviation"]}


def air_piece():
    """The Air's violin I as ``violin_air.main`` builds it (the rules' final ritardando in place
    of the bar-19 rall.)."""
    import violin_air as va
    import violin_meditation as vm

    from tutti.strings.violin import score as sc

    pc = sc.Piece(
        va.build_score(),
        [(1, 0, va.VELOCITY), (19, 4, va.VELOCITY)],
        va.TEMPO_BPM,
        {},
        va.PHRASES,
        vm.RUBATO,
        vm.SWELL_VEL,
        vm.SWELL_MIN_S,
        {"a": (1, 6), "b": (8, 19)},
    )
    return pc, va.KEYS


def built_timing(spec, part, player, seed, style: str = "elman_1919"):
    """A built single part (``spec["builder"]``): its score, and its timing = the rules on the
    part (random part off: the section's shared intention) + the player's onset scatter."""
    from tutti.strings.violin import timing_rules as tr
    from tutti.strings.violin.player import rng

    pc, keys = air_piece()
    st = tr.load_style(style)
    shared, info = tr.timing(pc, (1, 10_000), st, keys=keys, noise="none")
    order = [(bar, i) for bar, content in pc.score for i in range(len(content))]
    g = rng(seed, f"ensemble onset {part} {player}")
    jit = g.normal(0.0, PLAYER_ONSET_SD_S, len(order))
    timed = {}
    for k, key in enumerate(order):
        a, e = shared[key]
        nxt = k + 1 < len(order) and abs(shared[order[k + 1]][0] - e) < 1e-9
        timed[key] = (a + jit[k], (shared[order[k + 1]][0] + jit[k + 1]) if nxt else e + jit[k])
    clock = {"style": style, "amount": st.amount, "deviation": info["deviation"]}
    return pc, timed, clock


def player_timing(spec, part, player, seed, beats, secs) -> tuple[list, dict]:
    """A player's score and ``Piece.timing``: the shared clock + their own onset scatter."""
    from tutti.strings.violin.player import rng

    rows = part_rows(spec, part)
    g = rng(seed, f"ensemble onset {part} {player}")
    jit = g.normal(0.0, PLAYER_ONSET_SD_S, len(rows))
    on = np.interp([r[0] for r in rows], beats, secs) + jit
    timed, score = {}, to_score(rows, spec["beats_per_bar"])
    k = 0
    for bar, content in score:
        for i in range(len(content)):
            a, ln = rows[k][:2]
            nxt = k + 1 < len(rows) and abs(rows[k + 1][0] - (a + ln)) < 1e-6
            e = on[k + 1] if nxt else float(np.interp(a + ln, beats, secs)) + jit[k]
            timed[(bar, i)] = (float(on[k]), float(e))
            k += 1
    return score, timed


def take(args) -> None:
    import violin_meditation as vm

    from tutti.strings.violin import vibrato_rules as vr
    from tutti.strings.violin import violin as vn

    spec = PIECES[args.piece]
    if spec.get("builder"):
        pc, timed, clock = built_timing(spec, args.part, args.player, args.seed)
    else:
        beats, secs, clock = shared_clock(spec)
        score, timed = player_timing(spec, args.part, args.player, args.seed, beats, secs)
        pc = piece_of(spec, score)
    seed = args.seed * 1000 + list(spec["parts"]).index(args.part) * 100 + args.player
    vn.BODY_VIOLIN = args.body
    vm.UNIT = args.unit  # the player's own violin (a body draw), None the body's own
    vm.SLIDES, vm.SLIDE_MARKS, vm.FINGERING, vm.BOWING = SECTION_SLIDES, {}, None, True
    cfg = json.loads((ROOT / vr.RULES_FILE).read_bytes())
    depth = cfg["default_depth"]["elman_1919"]
    if spec.get("baroque"):
        depth *= cfg["excerpt_factor_cnsm"]["Bach"]
    vm.VIBRATO_RULES, vm.RULES_DEPTH = "elman_1919", depth
    pc.timing = timed
    bars = tuple(args.bars) if args.bars else (1, 10_000)
    first = min(a for (bar, _i), (a, _e) in timed.items() if bars[0] <= bar <= bars[1])
    out = OUT / args.piece / "takes"
    out.mkdir(parents=True, exist_ok=True)
    vm.play(
        pc,
        bars,
        f"{args.part}_p{args.player}{args.tag}",
        out,
        seed=seed,
        extra={
            "piece": spec["title"],
            "source": spec["source"],
            "part": args.part,
            "player": args.player,
            "player_seed": seed,
            "body": args.body,
            "unit": args.unit,
            "first_onset_s": first,  # on the shared clock; the take starts it at schedule's lead
            "lead_s": 0.4,
            "onset_sd_s": PLAYER_ONSET_SD_S,
            "clock": clock,
            "vibrato_depth": depth,
        },
    )


def mix(args) -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.core import common

    spec = PIECES[args.piece]
    d = OUT / args.piece
    takes = []
    for part in args.parts or spec["parts"]:
        for p in range(1 if part in spec.get("solo_parts", ()) else args.players):
            j = d / "takes" / f"{part}_p{p}.json"
            w = d / "takes" / f"{part}_p{p}.wav"
            if not (j.exists() and w.exists()):
                sys.exit(f"missing take {part} p{p}: render it first")
            meta = json.loads(j.read_text(encoding="utf-8"))
            x, fs = sf.read(w, dtype="float64")
            takes.append((part, p, meta["first_onset_s"] - meta["lead_s"], x))
    t0 = min(off for *_, off, _ in takes)
    n = max(int(round((off - t0) * fs)) + x.size for *_, off, x in takes)
    y = np.zeros(n)
    for _part, _p, off, x in takes:
        k = int(round((off - t0) * fs))
        y[k : k + x.size] += x  # the takes share one fixed level: pressures add
    name = args.name or f"mix_{args.players}"
    wet = common.plate_response()
    files = {"": y}
    if wet.size:
        w = signal.fftconvolve(y, wet)[: y.size + int(2.5 * fs)]  # as playback.finish
        files["_plate"] = np.pad(y, (0, w.size - y.size)) + common.PLATE_WET * w
    for suffix, z in list(files.items()):
        files[f"{suffix}_lufs20"] = z * common.loudness_gain(z)  # listening copies, -20 LUFS
    for suffix, z in files.items():
        sf.write(d / f"{name}{suffix}.wav", z.astype(np.float32), fs, subtype="FLOAT")
    peak = 20 * np.log10(max(np.max(np.abs(y)), 1e-12))
    summary = {
        "piece": spec["title"],
        "players_per_part": args.players,
        "takes": [f"{part}_p{p}" for part, p, *_ in takes],
        "peak_dbfs_dry": peak,
        "seconds": n / fs,
        "note": "dry sum at the fixed playback level (0 dBFS = 2 Pa at 1 m per take), no room",
    }
    (d / f"{name}.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))


def screen(args) -> None:
    """Each take's own analysis (``play``'s JSON) before it's mixed: the notes not in Helmholtz
    motion (a section hides a bad note, so look first), settling, level."""
    d = OUT / args.piece / "takes"
    rows = []
    for j in sorted(d.glob("*_p*.json")):
        m = json.loads(j.read_text(encoding="utf-8"))
        bad = [
            f"b{n['bar']}:{name_of(n['midi'])}={n['motion']}"
            for n in m["notes"]
            if n.get("motion") != "helmholtz"
        ]
        rows.append(
            {
                "take": j.stem,
                "notes": len(m["notes"]),
                "helmholtz": round(m["helmholtz_share"], 3),
                "settled_90ms": round(m["settled_90ms_share"], 3),
                "spl_db_rms": round(m["spl_db_rms"], 1),
                "peak_dbfs": round(m["peak_dbfs_dry"], 1),
                "not_helmholtz": bad,
            }
        )
        print(
            f"{j.stem:8s} {len(m['notes']):4d} notes  helmholtz {m['helmholtz_share']:.3f}  "
            f"settled<90ms {m['settled_90ms_share']:.3f}  {m['spl_db_rms']:.1f} dB SPL  "
            f"{' '.join(bad[:8])}{' ...' if len(bad) > 8 else ''}"
        )
    (OUT / args.piece / "screen.json").write_text(
        json.dumps(rows, indent=1) + "\n", encoding="utf-8"
    )


def clock(args) -> None:
    spec = PIECES[args.piece]
    beats, secs, info = shared_clock(spec)
    nominal = beats[-1] * 60 / spec["tempo_bpm"]
    print(f"{len(beats)} points, {secs[-1]:.2f} s (nominal {nominal:.2f})")
    for b, s in zip(beats, secs, strict=True):
        print(f"  beat {b:6.2f}  {s:7.3f} s")
    for part in spec["parts"]:
        score, timed = player_timing(spec, part, 0, 1, beats, secs)
        print(part, len(timed), "notes, first", min(a for a, _ in timed.values()))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("take")
    a.add_argument("piece", choices=sorted(PIECES))
    a.add_argument("--part", required=True)
    a.add_argument("--player", type=int, default=0)
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--body", default="Stoppani", choices=("Stoppani", "Klimke", "Levaggi"))
    a.add_argument("--unit", type=int, default=None, help="the body's draw (default its own)")
    a.add_argument("--bars", type=int, nargs=2, default=None, metavar=("FIRST", "LAST"))
    a.add_argument("--tag", default="", help="appended to the take's name")
    m = sub.add_parser("mix")
    m.add_argument("piece", choices=sorted(PIECES))
    m.add_argument("--players", type=int, default=1, help="players per part (solo parts: 1)")
    m.add_argument("--parts", nargs="*", default=None, help="the parts to mix (default all)")
    m.add_argument("--name", default=None)
    c = sub.add_parser("clock")
    c.add_argument("piece", choices=sorted(PIECES))
    s = sub.add_parser("screen")
    s.add_argument("piece", choices=sorted(PIECES))
    args = ap.parse_args()
    {"take": take, "mix": mix, "clock": clock, "screen": screen}[args.cmd](args)


if __name__ == "__main__":
    main()
