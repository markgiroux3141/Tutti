"""The clarinet in the scoring stage, WR5's first listening set (docs/woodwind/WR5_HANDOFF.md).

Two recordings at the mid pair in the detailed room (`ensemble.PAIR_*`, `ensemble.FIELD`, the
user's defaults from the Serenade), each at -20 LUFS:

- `clarinet_alone_mid_detailed.wav`: the clarinet alone on an invented phrase
  (data/scores/sketches/clarinet_room.ly), seated where it sits in the quintet;
- `quintet_mid_detailed.wav`: the quartet sketch with a clarinet line added
  (data/scores/sketches/quintet_room.ly, the strings' notes the quartet's).

Beside them the dry takes as the session writes them (-20 LUFS, the sound abeam of the bore
at 1 m): `clarinet_alone_dry.wav`, `quintet_cl_dry.wav`. Each clarinet take is screened first
(`tutti.woodwind.audit` on the dry take, note by note against the lowered line) into
`screen.json`. The clarinet is two room sources (the holes' nine channels and the bell's,
docs/rooms/SECOND_ORDER_PLAN.md SO2b) at its player's level (config/rooms/source_levels.json,
scripts/rooms/wind_levels.py).

    uv run python scripts/rooms/clarinet_room.py            # takes (kept), screen, recordings
    uv run python scripts/rooms/clarinet_room.py --fresh    # play the parts again

-> reports/rooms/clarinet/ (README.md: the files and their numbers).

The seats are the quartet's (scripts/rooms/quartet.py, the Serenade's middle and arc) and the
clarinet's is the user's pick (2026-12-15): on the arc's middle between the second violin and
the viola, 0.5 m behind the arc, facing the pair; the hold is TU Berlin's
(`directivity_kinds.WindKind.hold`: the bell at their Mic 6). The bore's middle at 0.95 m
(provisional: model knowledge, a seated clarinettist's mouth ~1.15 m and the instrument held
~40 degrees below level, its middle ~0.2 m lower).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time

import numpy as np
import soundfile as sf

from tutti.core.common import REPO
from tutti.rooms import ensemble as en
from tutti.rooms import scene as sc
from tutti.woodwind import audit

SKETCHES = REPO / "data" / "scores" / "sketches"
OUT = REPO / "reports" / "rooms" / "clarinet"
ROOM = "scoring_stage"
ISM_S = 0.15  # as the quartet's and the Serenade's

# the parts: (the instrument, the take's seed); the strings' as the quartet's
PARTS = {
    "vn1": ("violin", 1),
    "vn2": ("violin", 2),
    "va": ("viola", 3),
    "vc": ("cello", 4),
    "cl": ("clarinet", 6),
}
PIECES = {
    "clarinet_alone": (SKETCHES / "clarinet_room.ly", ("cl",)),
    "quintet": (SKETCHES / "quintet_room.ly", tuple(PARTS)),
}

# design: the quartet's seats (scripts/rooms/quartet.py: its middle and arc, the Serenade's);
# the clarinet as the module's docstring says.
MIDDLE_M = np.array([9.0, 8.05])
ARC_M = 1.5
CL_BACK_M, CL_HEIGHT_M = 0.5, 0.95
SEATS = {
    "vn1": en.arc(MIDDLE_M, ARC_M, 246.0, 1.1),
    "vn2": en.arc(MIDDLE_M, ARC_M, 202.0, 1.1),
    "va": en.arc(MIDDLE_M, ARC_M, 158.0, 1.1),
    "vc": en.arc(MIDDLE_M, ARC_M, 114.0, 0.6),
    "cl": en.arc(MIDDLE_M, ARC_M + CL_BACK_M, 180.0, CL_HEIGHT_M),
}


def mics() -> list[sc.Mic]:
    """The mid pair (the recording's: `ensemble.PAIR_*` from the players' middle)."""
    mid = [MIDDLE_M[0] + en.PAIR_FROM_M, MIDDLE_M[1], en.PAIR_UP_M]
    return en.pair("mid", mid, 180.0, en.PAIR_APART_M, 0.0, "omni")


def screen(score, part: str, take) -> dict:
    """The dry take read note by note against the lowered line (`tutti request`)."""
    req = subprocess.run(
        [str(en.TUTTI), "request", str(score), "--part", part],
        capture_output=True,
        text=True,
        cwd=REPO,
        check=True,
    )
    line = json.loads(req.stdout)["line"]
    notes = [(n["midi"], n["onset_s"], n["onset_s"] + n["dur_s"]) for n in line]
    x, fs = sf.read(take, dtype="float64")
    x = x.mean(axis=1) if x.ndim > 1 else x
    rows = audit.audit(x, fs, notes)
    faulted = [
        {"midi": int(m), "onset_s": round(t0, 2), "faults": audit.faults(r)}
        for (m, t0, _), r in zip(notes, rows, strict=True)
        if audit.faults(r)
    ]
    cents = [r["cents_median"] for r in rows if r.get("cents_median") is not None]
    return {
        "summary": audit.summary(rows),
        "cents_median_abs_max": round(float(np.max(np.abs(cents))), 1) if cents else None,
        "notes_out_of_tune_15c": sum(abs(c) > 15 for c in cents),
        "faulted": faulted,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fresh", action="store_true", help="play the parts again")
    args = ap.parse_args()
    t0 = time.time()

    def log(line: str) -> None:
        print(f"[{time.time() - t0:6.0f} s] {line}", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    seats = {p: {"place_m": list(a.place_m), "faces_deg": a.faces_deg} for p, a in SEATS.items()}
    summary: dict = {"seats": seats, "pieces": {}}
    screens: dict = {}
    for piece, (score, parts) in PIECES.items():
        here = {p: PARTS[p] for p in parts}
        folder = OUT / "takes" / piece
        placed = en.takes(score, here, folder, args.fresh, log)
        dry = OUT / f"{piece}_dry.wav" if piece == "clarinet_alone" else OUT / f"{piece}_cl_dry.wav"
        shutil.copyfile(folder / "cl.wav", dry)
        screens[piece] = screen(score, "cl", folder / "cl.wav")
        s = screens[piece]["summary"]
        log(
            f"{piece}: the clarinet's {s['notes']} notes, {s.get('notes_faulted')} faulted, "
            f"{screens[piece]['notes_out_of_tune_15c']} over 15 c"
        )
        name = f"{piece}_mid_detailed"
        s = sc.Scene(
            f"clarinet_{piece}",
            {"preset": ROOM},
            en.sources(placed, here, SEATS),
            mics(),
            ism_s=ISM_S,
            field=en.FIELD,
        )
        summary["pieces"][piece] = sc.render(
            s, OUT, mixes={name: ["mid_L", "mid_R"]}, summary_file=False, log=log
        )
        (OUT / "render.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        (OUT / "screen.json").write_text(
            json.dumps(screens, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    log("done")


if __name__ == "__main__":
    main()
