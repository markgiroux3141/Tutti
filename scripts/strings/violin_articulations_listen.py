"""The violin's articulations for the ear (docs/strings/VIOLIN_PLAN.md "Articulations, the cello's
pass carried over"): invented phrases in the score's notation (``score``'s marks), rendered by
``violin_meditation.play`` (the violinist's rules: vibrato, timing as the takes), -20 LUFS, dry,
seed 7, each folder with its line in README.md. The cello's shared marks (vibrato marks, the mute
mid-piece, the notated glissando, pizzicato tremolo and glissando) and the violin's new ones (col
legno battuto ``clb`` and tratto ``clt``, snap pizzicato ``snap``, the harmonic glissando
``hgliss:PITCH``).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/violin_articulations_listen.py [--only NAME ...] [--workers 6]

-> reports/strings/violin/articulations/listen/<name>.wav, summary.json
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "violin" / "articulations" / "listen"
SEED = 7
# the ordinary line: D major up and back over the G, D and A strings' first position (our own)
LINE = ["D4", "F#4", "A4", "D5", "F#5", "E5", "D5", "C#5", "B4", "A4", "G4", "F#4", "E4", "D4"]


def piece(notes, tempo=84.0, vel=0.5):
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


def line(flags: str, vel: float = 0.5, beats: float = 1.0, names=LINE, tempo=84.0):
    n = len(names)
    return piece(
        [(p, beats if k < n - 1 else 2 * beats, k, flags) for k, p in enumerate(names)], tempo, vel
    )


def takes() -> dict:
    """name -> (piece, what to listen for)."""
    out = {}
    # -- the cello's shared marks, on the violin
    out["vibrato_marks"] = (
        piece(
            [
                ("A4", 4.0, 0, ""),
                ("r", 1.0, 1, ""),
                ("A4", 4.0, 2, "mvib"),
                ("r", 1.0, 3, ""),
                ("A4", 4.0, 4, "nvib"),
                ("r", 1.0, 5, ""),
                ("E5", 4.0, 6, ""),
                ("r", 1.0, 7, ""),
                ("E5", 4.0, 8, "mvib"),
                ("r", 1.0, 9, ""),
                ("E5", 4.0, 10, "nvib"),
            ],  # fmt: skip
            72.0,
        ),
        "A4 and E5 each plain, molto vibrato, non vibrato",
    )
    out["mute_midpiece"] = (
        piece(
            [(p, 1.0, k, "") for k, p in enumerate(LINE[:7])]
            + [("r", 4.0, 7, "")]
            + [(p, 1.0, 8 + k, "sord") for k, p in enumerate(LINE[7:])]
            + [("r", 4.0, 20, "")]
            + [(p, 1.0, 21 + k, "") for k, p in enumerate(LINE[:4])],
        ),
        "open, a bar's rest, con sordino, a bar's rest, open",
    )
    out["gliss"] = (
        piece(
            [
                ("A4", 2.0, 0, "gliss"),
                ("E5", 2.0, 1, "gliss"),
                ("A5", 2.0, 2, "gliss"),
                ("D5", 2.0, 3, "gliss"),
                ("A4", 4.0, 4, ""),
            ],  # fmt: skip
            72.0,
        ),
        "notated glissandos A4-E5-A5-D5-A4",
    )
    out["pizz_tremolo_gliss"] = (
        piece(
            [
                ("D5", 2.0, 0, "z trem"),
                ("A4", 2.0, 1, "z trem"),
                ("r", 1.0, 2, ""),
                ("A4", 2.0, 3, "z gliss"),
                ("E5", 2.0, 4, "z gliss"),
                ("A4", 3.0, 5, "z"),
            ],  # fmt: skip
            72.0,
            0.6,
        ),
        "pizzicato tremolo (D5, A4), then a pizzicato glissando A4-E5-A4",
    )
    # -- the violin's new marks
    out["battuto"] = (
        line("clb", 0.3, 0.5, tempo=100.0),
        "col legno battuto, the D major line in eighths at p (cf. col_legno/listen/)",
    )
    out["tratto"] = (
        piece(
            [(p, 1.0, k, "") for k, p in enumerate(LINE[:7])]
            + [("r", 1.0, 7, "")]
            + [(p, 1.0, 8 + k, "clt") for k, p in enumerate(LINE[7:])]
            + [("r", 1.0, 20, "")]
            + [(p, 1.0, 21 + k, "") for k, p in enumerate(LINE[:4])],
            vel=0.3,
        ),
        "ordinary, a rest, col legno tratto, a rest, ordinary (p)",
    )
    out["snap"] = (
        piece(
            [
                ("G3", 1.0, 0, "z"),
                ("G3", 1.0, 1, "snap"),
                ("D4", 1.0, 2, "z"),
                ("D4", 1.0, 3, "snap"),
                ("A4", 1.0, 4, "z"),
                ("A4", 1.0, 5, "snap"),
                ("E5", 1.0, 6, "z"),
                ("E5", 1.0, 7, "snap"),
                ("D4", 0.5, 8, "snap"),
                ("D4", 0.5, 9, "snap"),
                ("A4", 1.0, 10, "snap"),
                ("G3", 2.0, 11, "snap"),
            ],  # fmt: skip
            92.0,
            0.7,
        ),
        "ordinary pizzicato then snap on G3 D4 A4 E5, then a snap figure (f)",
    )
    out["harmonic_gliss"] = (
        piece(
            [
                ("G3", 4.0, 0, "hgliss:D5"),
                ("r", 1.0, 1, ""),
                ("D5", 4.0, 2, "hgliss:G3"),
                ("r", 1.0, 3, ""),
                ("A4", 2.0, 4, "hgliss:E6"),
                ("E6", 2.0, 5, "hgliss:A4"),
            ],  # fmt: skip
            60.0,
            0.6,
        ),
        "the touch gliding up the G string (G3 -> D5's place) and back, then on the A",
    )
    return out


def _take(name: str) -> dict:
    import fable_cello_listen as li
    import violin_meditation as vm

    from tutti.strings.violin import violin as vn

    pc, what = takes()[name]
    res = vm.play(pc, (1, 99), name, OUT / "takes", seed=SEED)
    li.OUT = OUT
    li.write(name, vn.to_wav(res["_out"]["radiated"], 48000).astype(float))
    return {
        "name": name,
        "what": what,
        "motions": [f"{n['midi']}{n.get('string', '')}:{n['motion']}" for n in res["notes"]],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    names = a.only or list(takes())
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(_take, names))
    for r in rows:
        print(r["name"], "|", r["what"])
    path = OUT / "summary.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update({r["name"]: r for r in rows})
    path.write_text(json.dumps(old, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = ["# The violin's articulations for the ear (-20 LUFS, dry, seed 7)", ""]
    lines += [f"- `{k}.wav`: {v['what']}" for k, v in sorted(old.items())]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
