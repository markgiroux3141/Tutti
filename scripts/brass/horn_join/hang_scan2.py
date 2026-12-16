"""The low register's slurs (a b a, 0.6 s a note, the even player, the adopted fit) with the
slur down by the valves onto a lower-numbered partial played with the lips under the note
("under", hang_scan.py), and three ways for a slur up between tubes whose old note is not near
the new tube's partial of its own number (F2 -> F3: the table's row for a fifth plays an octave):

  table  as built: the practised row of the two notes' numbers
  rules  the rules' arrival from that partial
  leap   the rules' arrival as for a leap (from one partial further down)

    python hang_scan2.py -> reports/brass/horn/lowlip/hang_scan2.json
"""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))
VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}
PAIRS = [
    ("B1", "F#2"), ("C2", "G2"), ("D2", "A2"), ("E2", "A2"), ("E2", "B2"), ("F2", "A#2"),
    ("F2", "C3"), ("F2", "F3"), ("G2", "C3"), ("G2", "D3"), ("A2", "D3"), ("A2", "E3"),
    ("A#2", "C3"), ("A#2", "F3"), ("A#2", "A#3"), ("B2", "C3"), ("B2", "E3"), ("C3", "D#3"),
    ("C3", "E3"), ("C3", "F3"), ("C3", "G3"), ("D3", "G3"), ("D#3", "E3"), ("D#3", "A#3"),
    ("E3", "A3"), ("F3", "C4"), ("G3", "D4"), ("A3", "E4"), ("C4", "G4"), ("D4", "A4"),
    ("F#3", "B3"), ("G#3", "C#4"), ("B3", "F#4"), ("E4", "B4"),
]  # fmt: skip
NEAR_C = 100.0


def off_cents(follow, last_midi, midi):
    """(the new tube's partial nearest the old note, the old note re that partial, cents)."""
    from tutti.brass.brass import hz

    p1 = follow.partial(midi)
    real = p1 * hz(last_midi) / hz(midi)
    near = round(real)
    return near, 1200 * math.log2(real / near)


def job(args):
    variant, a, b, dyn = args
    import horn_phrases as ph

    from tutti.brass import horn
    from tutti.brass import horn_player as hp
    from tutti.brass.horn_player import LineNote

    ma, mb = horn.midi_of(a), horn.midi_of(b)
    line = [LineNote(m, 0.1 + 0.6 * k, 0.6, k > 0, VELS[dyn]) for k, m in enumerate((ma, mb, ma))]
    old_from = hp.slur_from

    def slur_from(follow, last, note, h):
        p0, p1 = follow.partial(last.midi), follow.partial(note.midi)
        got = old_from(follow, last, note, h)
        same = list(follow.row(last.midi)["valves"]) == list(follow.row(note.midi)["valves"])
        if same or p0 is None or p1 is None:
            return got
        if note.midi < last.midi:
            if variant != "now" and p0 > p1 and got[0] == p1:
                return p0, False
            return got
        if variant in ("rules", "leap") and got == (p0, True) and p0 != p1:
            near, c = off_cents(follow, last.midi, note.midi)
            if abs(c) > NEAR_C:
                return (near if variant == "rules" else near - 1), False
        return got

    hp.slur_from = slur_from
    try:
        sim = hp.play(line, "normal", hp.PLAIN, 1)
    finally:
        hp.slur_from = old_from
    y = np.asarray(sim["mouthpiece"])
    played = hp.tp.timed(line, hp.PLAIN, 1)
    rows = [ph.landing(y, n.midi, n.onset_s, n.onset_s + n.dur_s) for n in played[1:]]
    return {"variant": variant, "a": a, "b": b, "dyn": dyn,
            "up": [rows[0]["lands_s"], rows[0]["cents"]],
            "down": [rows[1]["lands_s"], rows[1]["cents"]]}  # fmt: skip


if __name__ == "__main__":
    from tutti.brass import horn
    from tutti.brass import horn_player as hp

    hp.lab.ready(hp.geo_of("normal"), hp.rad_of("normal"), workers=4)
    info = {}
    with hp.playing("normal") as f:
        for a, b in PAIRS:
            ma, mb = horn.midi_of(a), horn.midi_of(b)
            near, c = off_cents(f, ma, mb)
            same = list(f.row(ma)["valves"]) == list(f.row(mb)["valves"])
            info[(a, b)] = (f.partial(ma), f.partial(mb), near, round(c), same,
                            f.row(ma)["valves"], f.row(mb)["valves"])  # fmt: skip
    cond = [k for k, v in info.items() if not v[4] and v[2] == v[0] != v[1] and abs(v[3]) > NEAR_C]
    print("pairs whose up slur the variants change:", cond, flush=True)
    jobs = [(v, a, b, d) for v in ("now", "table") for a, b in PAIRS for d in VELS]
    jobs += [(v, a, b, d) for v in ("rules", "leap") for a, b in cond for d in VELS]
    with ProcessPoolExecutor(14) as ex:
        got = list(ex.map(job, jobs, chunksize=1))
    (ROOT / "reports/brass/horn/lowlip/hang_scan2.json").write_text(
        json.dumps({"info": {f"{a}-{b}": v for (a, b), v in info.items()}, "rows": got},
                   indent=1, default=float), encoding="utf-8", newline="\n")  # fmt: skip
    for v in ("now", "table", "rules", "leap"):
        mine = [r for r in got if r["variant"] == v]
        for way in ("up", "down"):
            ok = sum(1 for r in mine if r[way][0] is not None)
            print(f"== {v} {way}: {ok} of {len(mine)} land")
        for r in mine:
            i = info[(r["a"], r["b"])]
            flag = "" if r["up"][0] is not None and r["down"][0] is not None else "  <--"
            tube = " same tube" if i[4] else ""
            print(f"   {r['a']:>3s}-{r['b']:<3s} {r['dyn']:2s} p {i[0]}->{i[1]} near {i[2]} "
                  f"({i[3]:+d} c){tube} up {r['up']} down {r['down']}{flag}")  # fmt: skip
