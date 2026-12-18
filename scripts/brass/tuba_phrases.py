"""The tuba's player on phrases (docs/brass/TUBA_PLAN.md "T7"): slurs screened, the listening set.

    slurs      pairs a b a slurred at 0.6 s a note (lip slurs between the open horn's partials,
               slurs by the valves a fourth to an octave), slurred and tongued lines, at p, mf,
               f, the even player (``tuba_player.PLAIN``): does each slurred note land;
               ``--player`` names another (``unreleased``: T7's, the player before the slur up
               as a release, whose takes are t7/slurs.json; ``player``: with its random part),
               ``--seeds 1,2,3`` and ``--dyns pp,ff`` other draws and dynamics
    listen     the listening set through the player (reports/brass/tuba2/t7/listen/, -20 LUFS,
               dry and in the plate), each take's notes screened beside it (listen.json)
    reference  TinySOL's tubist's own notes laid out as the phrases that are single notes

    .venv/Scripts/python.exe scripts/brass/tuba_phrases.py STEP [--workers 12]

The phrases are invented (concert pitch, the B flat tuba), each isolating one thing; the screen
reads pitch with ``tuba_lab.measure`` and a slur's landing with ``horn_phrases.f0_track`` (its
window widened to two of the note's periods).

-> reports/brass/tuba2/t7/<step>.json
"""

from __future__ import annotations

import argparse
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

import horn_notes as hn  # noqa: E402
import horn_phrases as ph  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t7"
LAND_C = ph.LAND_C
VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}
SHORT_MARKS = ph.SHORT_MARKS

# Lip slurs on the open horn (2nd to 10th partial: B flat 1, F2, B flat 2, D3, F3, B flat 3, C4,
# D4) and slurs by the valves a tubist plays, a fourth to an octave (the low register included).
PAIRS = [
    ("A#1", "F2"), ("F2", "A#2"), ("A#2", "D3"), ("D3", "F3"), ("F3", "A#3"), ("A#3", "C4"),
    ("C4", "D4"), ("A#1", "A#2"), ("F2", "D3"), ("A#2", "F3"), ("F3", "D4"),
    ("F1", "C2"), ("G1", "D2"), ("D#1", "A#1"), ("C2", "G2"), ("D2", "A2"), ("D#2", "A#2"),
    ("E2", "B2"), ("G2", "D3"), ("A2", "E3"), ("C3", "G3"), ("D3", "A3"), ("E3", "B3"),
    ("G3", "C4"), ("B0", "F#1"), ("C1", "G1"),
]  # fmt: skip
LINES = [
    ("A#2", "A2", "G2", "F2", "D#2", "D2", "C2", "A#1"),
    ("F2", "G2", "A2", "A#2", "C3", "D3", "D#3", "F3"),
    ("F3", "G3", "A3", "A#3", "C4", "D4"),
    ("D4", "C4", "A#3", "A3", "G3", "F3"),
    ("A#1", "A1", "G#1", "G1", "F#1", "F1", "E1", "D#1"),
    ("F1", "G1", "A1", "A#1", "C2", "D2"),
    ("D#1", "D1", "C#1", "C1", "B0"),
    ("A#1", "F2", "A#2", "D3", "F3", "A#3", "F3", "D3", "A#2", "F2", "A#1"),
]  # fmt: skip


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip


def landing(y: np.ndarray, midi: int, t0: float, t1: float) -> dict:
    """``horn_phrases.landing`` with the autocorrelation's window two of the note's periods
    (the horn's 30 ms is under a low tuba note's search range)."""
    step = 0.01
    win = max(0.03, 2.0 * 1.6 / hz(midi))
    tr = ph.f0_track(y, hz(midi), t0, t1 - win, step, win)
    c = 1200 * np.log2(tr / hz(midi))
    ok = np.isfinite(c) & (np.abs(c) < LAND_C)
    bad = np.flatnonzero(~ok)
    k = 0 if bad.size == 0 else int(bad[-1]) + 1
    if k >= len(c) - 5:
        far = c[np.isfinite(c)]
        return {"lands_s": None, "cents": round(float(np.median(far)), 1) if far.size else None}
    return {"lands_s": round(k * step, 3), "cents": round(float(np.median(c[k:])), 1)}


def _slur_job(args):
    names, dyn, slurred, step, who, seed = args
    habits = SCREEN_PLAYERS[who]
    line = [LineNote(tuba.midi_of(n), 0.1 + step * k, step - (0.0 if slurred else 0.06),
                     slurred and k > 0, ALL_VELS[dyn]) for k, n in enumerate(names)]  # fmt: skip
    if slurred:  # a slurred note's overlap is not part of its length (horn_player.line_of)
        line = [LineNote(n.midi, n.onset_s, step, n.slurred, n.vel) for n in line]
    sim = tp.play(line, habits, seed)
    y = np.asarray(sim["mouthpiece"])
    played = tp.tp.timed(line, habits, seed)
    rows = [landing(y, x.midi, x.onset_s, x.onset_s + x.dur_s) for x in played[1:]]
    return {"notes": list(names), "dyn": dyn, "slurred": slurred, "step_s": step,
            "player": who, "seed": seed,
            "lands_s": [r["lands_s"] for r in rows],
            "cents": [r["cents"] for r in rows]}  # fmt: skip


SCREEN_PLAYERS = {"even": tp.PLAIN, "unreleased": tp.UNRELEASED, "player": tp.Habits()}
ALL_VELS = {"pp": tp.DYNAMICS["pp"], **VELS, "ff": tp.DYNAMICS["ff"]}


def step_slurs(workers: int, who: str = "even", seeds=(1,), dyns=None) -> None:
    dyns = list(VELS) if dyns is None else list(dyns)
    have = set(tp.Follow().rows)
    pairs = [p for p in PAIRS if all(tuba.midi_of(n) in have for n in p)]
    lines = [n for n in LINES if all(tuba.midi_of(x) in have for x in n)]
    jobs = [((a, b, a), d, True, 0.6, who, s) for a, b in pairs for d in dyns for s in seeds]
    jobs += [(n, d, sl, 0.5, who, s) for sl in (True, False) for n in lines for d in dyns
             for s in seeds]  # fmt: skip
    print(f"{len(jobs)} takes (the player: {who}, seeds {list(seeds)}, {dyns})", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_slur_job, jobs, chunksize=1))
    tag = ("" if who == "unreleased" and list(seeds) == [1] and dyns == list(VELS)
           else f"_{who}_s{'-'.join(map(str, seeds))}_{'-'.join(dyns)}")  # fmt: skip
    save("slurs" + tag, got)
    for name, mine in (("pairs a b a, slurred", [r for r in got if r["step_s"] == 0.6]),
                       ("lines, slurred", [r for r in got if r["step_s"] == 0.5 and r["slurred"]]),
                       ("lines, tongued", [r for r in got if r["step_s"] == 0.5
                                           and not r["slurred"]])):  # fmt: skip
        n = sum(len(r["cents"]) for r in mine)
        ok = sum(1 for r in mine for c in r["cents"] if c is not None and abs(c) < LAND_C)
        print(f"== {name}: {ok} of {n} notes within {LAND_C:.0f} c", flush=True)
        for r in mine:
            if any(c is None or abs(c) >= LAND_C for c in r["cents"]):
                print(f"   {'-'.join(r['notes']):40s} {r['dyn']:2s} s{r['seed']} "
                      f"{[None if c is None else round(c) for c in r['cents']]} {r['lands_s']}",
                      flush=True)  # fmt: skip


# --- the listening set -----------------------------------------------------------------------


def phrase(rows, beat_s: float, vel: float = 0.5, t0: float = 0.1, gap_s: float = 0.0):
    """``horn_phrases.phrase`` on the tuba's names: (name or None, beats, marks) rows; "~" slurs
    the note from the one before, "<dB" a dynamic re the line's, the rest the player's marks."""
    out, t = [], t0
    for name, beats, marks in rows:
        d = beats * beat_s
        if name is not None:
            words = marks.split()
            db = sum(float(w[1:]) for w in words if w.startswith("<"))
            art = " ".join(w for w in words if w != "~" and not w.startswith("<"))
            out.append(LineNote(tuba.midi_of(name), t, d - gap_s, "~" in words, vel, db, art))
        t += d
    return out


def _swell(name: str) -> list[LineNote]:
    return [LineNote(tuba.midi_of(name), 0.1, 4.0, False, 0.5, 0.0, "",
                     ((0.0, -12.0), (0.5, 11.0), (1.0, -12.0)))]  # fmt: skip


def _terraced(name: str) -> list[LineNote]:
    return [LineNote(tuba.midi_of(name), 0.1 + 1.5 * k, 1.3, False, tp.DYNAMICS[d])
            for k, d in enumerate(("pp", "p", "mf", "f", "ff"))]  # fmt: skip


_SCALE = ("A#1", "C2", "D2", "D#2", "F2", "G2", "A2", "A#2", "C3", "D3", "D#3", "F3")
_CALL = ("A#1", "F2", "A#2", "D3", "F3", "A#3", "F3", "D3", "A#2", "F2", "A#1")
# an invented bass line, two-beat (a march's tuba: root and fifth on the beat, short)
_BASS = ("A#1", "F2", "A#1", None, "D#2", "A#1", "D#2", None,
         "F2", "C2", "F2", None, "A#1", "F2", "A#1", None)  # fmt: skip
_OOMPAH = tuple((n, 1, "stacc" if n else "") for n in _BASS)
# an invented melody in the tenor register (B flat major, 72 a minute): slurred steps, a leap,
# a long note, a fall back by the partials
_MELODY = (
    ("F2", 1, ""), ("A#2", 1, "~"), ("C3", 1, "~"), ("D3", 2, "~"), ("C3", 1, ""),
    ("A#2", 1, "~"), ("A2", 1, "~"), ("A#2", 1, "~"), ("F3", 2, ""), ("D#3", 1, "~"),
    ("D3", 1, "~"), ("C3", 1, "~"), ("A#2", 1, "~"), ("F2", 3, ""),
)  # fmt: skip
_LOW = ("F1", "E1", "D#1", "D1", "C#1", "C1", "B0", "C1", "D1", "F1")
_TOP = ("F3", "G3", "A3", "A#3", "C4", "D4", "D#4", "F4", "D#4", "D4", "C4", "A#3")


def _tongued(names, beat_s, vel=0.5, gap_s=0.06):
    return phrase([(n, 1, "") for n in names], beat_s, vel=vel, gap_s=gap_s)


def _slurred(names, beat_s, vel=0.5):
    return phrase([(n, 1, "~" if k else "") for k, n in enumerate(names)], beat_s, vel=vel)


def _there_and_back(names) -> tuple:
    return (*names, *reversed(names[:-1]))


PHRASES = {
    "scale": _tongued(_there_and_back(_SCALE), 0.45),
    "scale_slur": _slurred(_there_and_back(_SCALE), 0.45),
    "call": _tongued(_CALL, 0.45),
    "call_slur": _slurred(_CALL, 0.5),
    "oompah": phrase(_OOMPAH, 60 / 112),
    "melody": phrase(_MELODY, 60 / 72),
    "low": _tongued(_LOW, 0.9, gap_s=0.1),
    "low_slur": _slurred(_LOW, 0.9),
    "low_loud": _tongued(_LOW, 0.9, vel=tp.DYNAMICS["f"], gap_s=0.1),
    "top": _tongued(_TOP, 0.6, vel=tp.DYNAMICS["mf"]),
    "top_slur": _slurred(_TOP, 0.6),
    "soft": _tongued(
        ("A#1", "D2", "F2", "A#2", "D3", "F3", "D3", "A#2", "F2"), 0.8, vel=tp.DYNAMICS["p"]
    ),  # fmt: skip
    "swell_f2": _swell("F2"),
    "swell_a#2": _swell("A#2"),
    "terraced_f1": _terraced("F1"),
    "terraced_f2": _terraced("F2"),
    "terraced_f3": _terraced("F3"),
}
PLAYERS = {"player": tp.Habits(), "even": tp.PLAIN}


def screen(sim: dict, line: list[LineNote]) -> list[dict]:
    """Each note's pitch and steadiness over its middle (``horn_phrases.screen``'s windows)."""
    rows = []
    for n in line:
        if n.dur_s < 0.2:
            continue
        short = n.dur_s < 0.45 or bool(set(n.art.split()) & SHORT_MARKS)
        t0, t1 = ((n.onset_s + 0.05, n.onset_s + 0.2) if short
                  else (n.onset_s + 0.35 * n.dur_s, n.onset_s + 0.9 * n.dur_s))  # fmt: skip
        r = lab.measure(sim, n.midi, t0, t1, bands=False)
        rows.append({"note": tuba.name_of(n.midi), "t": round(n.onset_s, 2), "short": short,
                     "speaks": r.get("speaks"), "cents": r.get("cents"),
                     "comb_c": r.get("comb_c"), "cyc_sd_db": r.get("cyc_sd_db"),
                     "alt_db": r.get("alt_db")})  # fmt: skip
    return rows


def _listen_job(args):
    name, who, seed = args
    line, habits = PHRASES[name], PLAYERS[who]
    sim = tp.play(line, habits, seed)
    info = hn.write(f"{name}_{who}", tp.heard(sim, "power"), out=OUT / "listen")
    info["notes"] = screen(sim, tp.tp.timed(line, habits, seed))
    return info


def step_listen(workers: int, phrases, players, seed: int) -> None:
    jobs = [(p, w, seed) for p in phrases for w in players]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        infos = list(ex.map(_listen_job, jobs))
    for info in infos:
        bad = [r for r in info["notes"] if not r["speaks"] or abs(r["cents"]) > 25
               or (r["cyc_sd_db"] > 0.5 and not r["short"]) or r["alt_db"] > 0.5]  # fmt: skip
        print(f"{info['take']}: {info['seconds']} s, {len(info['notes'])} notes, "
              f"{len(bad)} flagged {[(r['note'], r['t'], r['cents']) for r in bad]}",
              flush=True)  # fmt: skip
    path = OUT / "listen" / "listen.json"
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        old = []
    new = {i["take"] for i in infos}
    path.write_text(json.dumps([i for i in old if i["take"] not in new] + infos, indent=1,
                               default=float), encoding="utf-8", newline="\n")  # fmt: skip


def step_reference() -> None:
    """TinySOL's tubist's own notes at the phrases' dynamics, each its file's held part cut to
    the note's length with 20 ms fades: ``reference/<phrase>_tinysol.wav`` (``scale``, ``low``,
    ``top``, ``soft``, the terraced notes)."""
    from scipy import signal

    fs_out = 96000.0
    for name in ("scale", "low", "top", "soft", "terraced_f1", "terraced_f2", "terraced_f3"):
        line = PHRASES[name]
        end = max(n.onset_s + n.dur_s for n in line) + 0.8
        y = np.zeros(int(end * fs_out))
        for n in line:
            # TinySOL's tuba: pp, mf, ff
            dyn = min(("pp", "mf", "ff"), key=lambda d: abs(tp.DYNAMICS[d] - n.vel))
            r = lab.tinysol(n.midi, dyn)
            if r is None:
                continue
            x, fs = r
            x = signal.resample_poly(x, int(fs_out), int(fs))
            k = min(x.size, int(n.dur_s * fs_out))
            seg = x[:k].copy()
            fade = int(0.02 * fs_out)
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
            a = int(n.onset_s * fs_out)
            y[a : a + k] += seg
        hn.write(f"{name}_tinysol", y, out=OUT / "reference")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("step", choices=("slurs", "listen", "reference"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--phrases", default=",".join(PHRASES))
    ap.add_argument("--players", default=",".join(PLAYERS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--player", default="even", choices=("even", "unreleased", "player"))
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--dyns", default=",".join(VELS))
    a = ap.parse_args()
    if a.step == "slurs":
        step_slurs(a.workers, a.player, [int(s) for s in a.seeds.split(",")], a.dyns.split(","))
    elif a.step == "listen":
        step_listen(a.workers, a.phrases.split(","), a.players.split(","), a.seed)
    else:
        step_reference()


if __name__ == "__main__":
    main()
