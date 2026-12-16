"""Mozart, Clarinet Concerto, K. 622, II. Adagio, bars 1-24, in the scoring stage: the solo
clarinet and the strings, one player a part (data/scores/mozart/k622/adagio_1-24.ly, written by
scripts/scores/mozart_k622_adagio.py; the flutes, bassoons and horns of the tutti left out).

    uv run python scripts/rooms/k622_adagio.py            # takes (kept), screen, recording
    uv run python scripts/rooms/k622_adagio.py --fresh    # play the parts again

-> reports/rooms/k622_adagio/: `adagio_mid_detailed.wav` (the mid pair in the detailed room, the
user's defaults, -20 LUFS), `adagio_cl_dry.wav` (the clarinet's take dry), `takes/`,
`render.json` (seats, levels), `screen.json` (the clarinet note by note), `levels.json` (each
player's sound power by section).

The seats: the strings where the Serenade's sit (scripts/rooms/serenade.py: the quartet's arc,
the bass behind the cello); the soloist standing in front, on the conductor's left (the
listener's left, in front of the first violins), facing the pair (design: a concerto's usual
place). The bore's middle at 1.3 m (provisional: model knowledge: a standing player's mouth
~1.55 m, the instrument held ~40 degrees below level, its middle ~0.25 m lower). The levels are
each instrument's (config/rooms/source_levels.json: a player's ff); nothing is balanced by hand,
but for the comparison `--cl-db -8` (`adagio_mid_detailed_cl-8db.wav`): the clarinet 8 dB down,
its excess over the violins at p against Weinzierl et al. 2018's players (levels.json), a stand-in
for the soft end our clarinet lacks, not a fix.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time

import numpy as np

from tutti.core.common import REPO
from tutti.rooms import ensemble as en
from tutti.rooms import levels
from tutti.rooms import scene as sc
from tutti.strings import directivity_kinds as dk

SCORE = REPO / "data" / "scores" / "mozart" / "k622" / "adagio_1-24.ly"
OUT = REPO / "reports" / "rooms" / "k622_adagio"
ROOM = "scoring_stage"
ISM_S = 0.15  # as the quartet's, the Serenade's and the clarinet's

PARTS = {
    "cl": ("clarinet", 6),
    "vn1": ("violin", 1),
    "vn2": ("violin", 2),
    "va": ("viola", 3),
    "vc": ("cello", 4),
    "cb": ("bass", 5),
}
MIDDLE_M = np.array([9.0, 8.05])
SEATS = {
    "vn1": en.arc(MIDDLE_M, 1.5, 246.0, 1.1),
    "vn2": en.arc(MIDDLE_M, 1.5, 202.0, 1.1),
    "va": en.arc(MIDDLE_M, 1.5, 158.0, 1.1),
    "vc": en.arc(MIDDLE_M, 1.5, 114.0, 0.6),
    "cb": en.arc(MIDDLE_M, 2.8, 124.0, 0.9),
    # design: 0.6 m in front of the players' middle, 0.75 m to the listener's left, facing +x
    "cl": en.Seat((9.6, 7.3, 1.3), 0.0),
}
# the passage's sections (s into the score at its tempi: bars 1-8, 9-16, 17-24), for the levels
TEMPO = {1: 50, 7: 48, 8: 47, 9: 50, 16: 48, 17: 50, 23: 47, 24: 44}


def bar_times() -> list[float]:
    t, out, q = 0.0, [], 50
    for bar in range(1, 26):
        out.append(t)
        q = TEMPO.get(bar, q)
        t += 3 * 60.0 / q
    return out


def section_levels(placed: dict[str, np.ndarray], first: float) -> dict:
    """Each player's sound power (dB re 1 pW, with its gain) over each section where it plays."""
    bars = bar_times()
    sections = {"solo, bars 1-8": (1, 9), "tutti, bars 9-16": (9, 17), "solo, bars 17-24": (17, 24)}
    out: dict = {}
    for name, (b0, b1) in sections.items():
        row = {}
        for part, ch in placed.items():
            a, b = (int(round((bars[k - 1] - first) * en.FS)) for k in (b0, b1))
            seg = levels.gain(PARTS[part][0]) * ch[:, a:b]
            if np.max(np.abs(seg)) == 0:
                continue
            if len(seg) == 18:
                along = list(dk.kind(PARTS[part][0]).places().values())
                lw = levels.sources_power_db(seg, along, en.FS)
            else:
                lw = levels.sound_power_db(seg)
            if lw > 40:  # playing here, not resting under the others
                row[part] = round(float(lw), 1)
        out[name] = row
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fresh", action="store_true", help="play the parts again")
    ap.add_argument(
        "--cl-db",
        type=float,
        default=0.0,
        help="the clarinet's level in the mix moved by this (a comparison only: the clarinet's "
        "own level is its gain's)",
    )
    ap.add_argument(
        "--tag",
        default="",
        help="write into this subfolder (its own takes/, the strings' copied from today's takes/ "
        "when it has none, so only the clarinet is played; the recordings beside it untouched)",
    )
    ap.add_argument(
        "--score",
        default="",
        help="another score beside adagio_1-24.ly (its own sidecar), e.g. adagio_1-24_alive.ly "
        "(scripts/rooms/k622_adagio_alive.py); with it, --tag, and no takes copied",
    )
    args = ap.parse_args()
    t0 = time.time()

    def log(line: str) -> None:
        print(f"[{time.time() - t0:6.0f} s] {line}", flush=True)

    import clarinet_room as cr  # the clarinet's screen (scripts/rooms/)

    out = OUT / args.tag if args.tag else OUT
    out.mkdir(parents=True, exist_ok=True)
    folder = out / "takes"
    if args.tag and not args.score and not folder.exists():
        folder.mkdir()
        for f in (OUT / "takes").iterdir():
            if f.is_file() and not f.name.startswith("cl"):
                shutil.copy2(f, folder / f.name)
        log(f"the strings' takes copied from {OUT / 'takes'}")
    score = SCORE.with_name(args.score) if args.score else SCORE
    placed = en.takes(score, PARTS, folder, args.fresh, log)
    shutil.copyfile(folder / "cl.wav", out / "adagio_cl_dry.wav")
    screen = cr.screen(score, "cl", folder / "cl.wav")
    s = screen["summary"]
    log(
        f"the clarinet's {s['notes']} notes, {s.get('notes_faulted')} faulted, "
        f"{screen['notes_out_of_tune_15c']} over 15 c"
    )
    starts = json.loads((folder / "starts.json").read_text(encoding="utf-8"))
    lv = section_levels(placed, min(starts.values()))
    log(f"levels: {lv}")
    name, tag = "adagio_mid_detailed", ""
    if args.cl_db:
        placed["cl"] = placed["cl"] * 10 ** (args.cl_db / 20)
        tag = f"_cl{args.cl_db:+g}db"
        name += tag
    mid = [MIDDLE_M[0] + en.PAIR_FROM_M, MIDDLE_M[1], en.PAIR_UP_M]
    scene = sc.Scene(
        "k622_adagio",
        {"preset": ROOM},
        en.sources(placed, PARTS, SEATS),
        en.pair("mid", mid, 180.0, en.PAIR_APART_M, 0.0, "omni"),
        ism_s=ISM_S,
        field=en.FIELD,
    )
    seats = {p: {"place_m": list(a.place_m), "faces_deg": a.faces_deg} for p, a in SEATS.items()}
    summary = {"seats": seats}
    summary["render"] = sc.render(
        scene, out, mixes={name: ["mid_L", "mid_R"]}, summary_file=False, log=log
    )
    (out / f"render{tag}.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (out / "screen.json").write_text(
        json.dumps(screen, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (out / "levels.json").write_text(
        json.dumps(lv, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    log("done")


if __name__ == "__main__":
    main()
