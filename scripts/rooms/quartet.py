"""A string quartet recorded in the scoring stage: the room's first test (docs/rooms/ROOM_PLAN.md).

The piece is an invented sketch (data/scores/sketches/quartet_room.ly). Each part is played by
the Rust session (`tutti render --channels`: the take's sound toward every side as W, X, Y, Z in
pascals at 1 m) and set to a player's level beside the others (tutti.rooms.levels), each player
is seated on an arc and turned to face its middle, and the room
(config/rooms/scoring_stage.yaml) carries every channel to the microphones: a clean recording,
ideal microphones with no circuit after them.

    uv run python scripts/rooms/quartet.py            # the takes (kept), then the recordings
    uv run python scripts/rooms/quartet.py --fresh    # play the parts again
    uv run python scripts/rooms/quartet.py --ladder   # the room's field a step at a time

-> reports/rooms/quartet/: each file at -20 LUFS, `render.json` (levels, gains), `room.json`
(the room measured as a hall is: its reverberation time against the published one).
`--ladder` -> reports/rooms/quartet/field/: the quartet through the main pair (`ortf_<step>`)
and the far pair (`far_<step>`), each step of `STEPS` on top of the one before, `ladder.json`.

- `quartet_ortf.wav`: two cardioids 17 cm apart, 110 degrees between them, 1.8 m in front of
  the quartet's middle and 2.4 m up (and `quartet_ortf__<part>.wav`: each player alone
  through them, at the same gain);
- `quartet_omnis.wav`: two omnis 0.6 m apart at the same place;
- `quartet_far_omnis.wav`: two omnis 2 m apart, 9 m from the quartet: the room;
- `quartet_ortf_every_side_alike.wav`: the first, with each instrument sending the sound it
  sends toward its top in every direction (a take before it had directions);
- `turned_toward.wav`, `turned_away.wav`: the first violin's own phrase through the cardioids,
  the player facing them and with its back to them (one gain for both).

The seating and the microphones' places are design (a quartet's usual arc: violin I, violin II,
viola, cello from the listener's left, the outer players 30 degrees off the pair's axis; a main
pair above and in front, inside the room's critical distance of 2.9 m).
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
import soundfile as sf

from tutti.core.common import FS, REPO
from tutti.rooms import ensemble as en
from tutti.rooms import measures as ms
from tutti.rooms import scene as sc
from tutti.rooms.field import WIDE_BANDS_HZ, Field

SCORE = REPO / "data" / "scores" / "sketches" / "quartet_room.ly"
OUT = REPO / "reports" / "rooms" / "quartet"
ROOM = "scoring_stage"
# the parts: (the instrument, the take's seed: the two violins are two players)
PARTS = {"vn1": ("violin", 1), "vn2": ("violin", 2), "va": ("viola", 3), "vc": ("cello", 4)}

# The quartet's middle in the room (x along its 28.2 m, y across its 16.1 m), the arc's radius,
# and each player's seat: the angle on the arc seen from the middle (0 = toward +x, where the
# microphones are) and the instrument's height over the floor; each faces the middle.
# design: a seated quartet (the arc ~3 m across; a violin at a seated player's shoulder ~1.1 m,
# a cello's bridge ~0.6 m: provisional: model knowledge).
MIDDLE_M = np.array([9.0, 8.05])
ARC_M = 1.5
SEATS = {
    "vn1": en.arc(MIDDLE_M, ARC_M, 246.0, 1.1),
    "vn2": en.arc(MIDDLE_M, ARC_M, 202.0, 1.1),
    "va": en.arc(MIDDLE_M, ARC_M, 158.0, 1.1),
    "vc": en.arc(MIDDLE_M, ARC_M, 114.0, 0.6),
}
# The main pair's place from the quartet's middle (toward +x) and its height; the far pair's.
PAIR_M, PAIR_Z_M = 1.8, 2.4
FAR_M, FAR_Z_M = 9.0, 3.5
# a shoebox's image sources reach this far in time: past every wall's first reflection at the
# main pair (the far end wall's arrives at ~115 ms)
ISM_S = 0.15
# The room's field a step at a time, each on top of the one before (tutti.rooms.field,
# docs/rooms/ROOM_PLAN.md "Ways to make it more real" 1-4): the files of `--ladder`.
STEPS = {
    "0_as_it_was": None,
    "1_late_reflections": Field(exact_orders=2),
    "2_walls_scatter": Field(exact_orders=2, scatter=True),
    "3_tail_by_direction": Field(exact_orders=2, scatter=True, directions=True),
    "4_nine_bands": Field(exact_orders=2, scatter=True, directions=True, wide=True),
}


def pair(name: str, back_m: float, z_m: float, apart_m: float, splay_deg: float, pattern: str):
    """Two microphones `back_m` in front of the quartet's middle looking at it (toward -x; the
    left one is at the lower y), `apart_m` apart, each turned `splay_deg` outward and aimed
    down at the players' height."""
    at = [MIDDLE_M[0] + back_m, MIDDLE_M[1], z_m]
    down = float(np.degrees(np.arctan2(z_m - 1.0, back_m)))
    return en.pair(name, at, 180.0, apart_m, splay_deg, pattern, down)


def sources(placed: dict, alike: bool = False, turned: dict | None = None) -> list[sc.Source]:
    """The players seated (`tutti.rooms.ensemble.sources`)."""
    return en.sources(placed, PARTS, SEATS, alike, turned)


def image(path) -> dict:
    """Where a recording of one player sits between the channels: the left channel's level
    over the right's, dB, and how late the right channel is in the file's loudest second (the
    cross-correlation's peak within 2 ms), ms. Left of the middle: both positive."""
    x, fs = sf.read(path)
    rms = 10 * np.log10(np.mean(x**2, 0) + 1e-30)
    e = np.r_[0.0, np.cumsum(np.sum(x**2, 1))]
    k = int(np.argmax(e[fs:] - e[:-fs]))
    seg, w = x[k : k + fs], int(0.002 * fs)
    lags = np.arange(-w, w + 1)
    cc = [np.sum(seg[w:-w, 0] * seg[w + g : len(seg) - w + g, 1]) for g in lags]
    late = float(lags[int(np.argmax(cc))] / fs * 1e3)
    return {"left_over_right_db": round(float(rms[0] - rms[1]), 2), "right_late_ms": round(late, 3)}


def room_check(log, field: Field | None = None, near: bool = False) -> dict:
    """The room measured as a hall is: an omni source at the quartet's middle, an omni
    microphone at the far pair's place (`near`: at the main pair's)."""
    here = [MIDDLE_M[0], MIDDLE_M[1], 1.1]
    there = [MIDDLE_M[0] + FAR_M, MIDDLE_M[1] + 1.0, FAR_Z_M]
    if near:
        there = [MIDDLE_M[0] + PAIR_M, MIDDLE_M[1], PAIR_Z_M]
    click = np.zeros(8)
    click[0] = 1.0
    s = sc.Scene("check", {"preset": ROOM}, [sc.Source("omni", here, click)],
                 [sc.Mic("omni", there)], ism_s=ISM_S, field=field)  # fmt: skip
    h, _ = sc.responses(s, log)
    m = ms.measures(h[0, 0], FS, field.bands_hz() if field is not None else ms.BANDS_HZ)
    room = s.built()
    m["eyring_s"] = [float(t) for t in room.rt60_s()]
    m["published"] = "about 2.2 s at mid frequencies, rising slightly below (Acoustics Today 2013)"
    v = float(np.prod(room.dims_m))
    # where the direct sound and the room's are equal for a source the same every way
    # (Kuttruff, Room Acoustics: r_c = 0.057 sqrt(V / T))
    m["critical_distance_m"] = float(0.057 * np.sqrt(v / m["eyring_s"][3]))
    return m


def octaves_db(x: np.ndarray) -> list[float]:
    """A file's level per octave, 63 Hz to 16 kHz, dB re its whole."""
    spec = np.abs(np.fft.rfft(x.sum(1) if x.ndim > 1 else x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / FS)
    whole = spec[(f > 40) & (f < 22000)].sum()
    return [
        round(float(10 * np.log10(spec[(f >= fc / 2**0.5) & (f < fc * 2**0.5)].sum() / whole)), 2)
        for fc in WIDE_BANDS_HZ
    ]


def ladder(placed: dict, log) -> None:
    """The quartet through the main pair and the far pair, the room's field a step at a time
    (`STEPS`): reports/rooms/quartet/field/, each file at -20 LUFS, `ladder.json`."""
    out = OUT / "field"
    mics = pair("ortf", PAIR_M, PAIR_Z_M, 0.17, 55.0, "cardioid")
    mics += pair("far", FAR_M, FAR_Z_M, 2.0, 0.0, "omni")
    summary = {}
    for name, f in STEPS.items():
        s = sc.Scene(f"field_{name}", {"preset": ROOM}, sources(placed), mics, ism_s=ISM_S, field=f)
        mixes = {f"ortf_{name}": ["ortf_L", "ortf_R"], f"far_{name}": ["far_L", "far_R"]}
        row = sc.render(s, out, mixes=mixes, summary_file=False, log=log)
        row["field"] = None if f is None else f.key()
        row["octaves_db"] = {k: octaves_db(sf.read(out / f"{k}.wav")[0]) for k in mixes}
        for where, near in (("far", False), ("pair", True)):
            m = room_check(log, f, near)
            row[f"room_{where}"] = {k: m[k] for k in ("bands_hz", "t30_s", "edt_s", "c80_db")}
        summary[name] = row
        (out / "ladder.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        for where in ("far", "pair"):
            m = row[f"room_{where}"]
            log(f"{name} at the {where} place: T30 " + " ".join(f"{v:.2f}" for v in m["t30_s"]))
            log(f"{name} at the {where} place: C80 " + " ".join(f"{v:+.1f}" for v in m["c80_db"]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fresh", action="store_true", help="play the parts again")
    ap.add_argument("--ladder", action="store_true", help="only the field's steps (field/)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    def log(line: str) -> None:
        print(f"[{time.time() - t0:6.0f} s] {line}", flush=True)

    placed = en.takes(SCORE, PARTS, OUT / "takes", args.fresh)
    if args.ladder:
        ladder(placed, log)
        print(f"{time.time() - t0:.0f} s")
        return
    main_pairs = (
        pair("ortf", PAIR_M, PAIR_Z_M, 0.17, 55.0, "cardioid")
        + pair("omnis", PAIR_M, PAIR_Z_M, 0.6, 0.0, "omni")
        + pair("far", FAR_M, FAR_Z_M, 2.0, 0.0, "omni")
    )
    mixes = {
        "quartet_ortf": ["ortf_L", "ortf_R"],
        "quartet_omnis": ["omnis_L", "omnis_R"],
        "quartet_far_omnis": ["far_L", "far_R"],
    }
    room = {"preset": ROOM}
    summary = {
        "seats": {
            p: {"place_m": list(s.place_m), "faces_deg": s.faces_deg} for p, s in SEATS.items()
        }
    }
    s = sc.Scene("quartet", room, sources(placed), main_pairs, ism_s=ISM_S)
    summary["quartet"] = sc.render(
        s, OUT, mixes=mixes, solo=["quartet_ortf"], summary_file=False, log=log
    )
    ortf = main_pairs[:2]
    s = sc.Scene("alike", room, sources(placed, alike=True), ortf, ism_s=ISM_S)
    mix = {"quartet_ortf_every_side_alike": ["ortf_L", "ortf_R"]}
    summary["alike"] = sc.render(s, OUT, mixes=mix, summary_file=False, log=log)
    # the first violin's own phrase (the piece's first two bars), toward the pair and away
    n = int(8.0 * FS)
    solo = {"vn1": placed["vn1"][:, :n]}
    to_pair = MIDDLE_M + [PAIR_M, 0.0] - np.array(SEATS["vn1"].place_m[:2])
    toward = float(np.degrees(np.arctan2(to_pair[1], to_pair[0]))) - SEATS["vn1"].faces_deg
    gain = None
    for name, turn in (("turned_toward", toward), ("turned_away", toward + 180.0)):
        s = sc.Scene(name, room, sources(solo, turned={"vn1": turn}), ortf, ism_s=ISM_S)
        # one gain for both: the turn's own level is what is heard
        summary[name] = sc.render(
            s, OUT, mixes={name: ["ortf_L", "ortf_R"]}, gain=gain, summary_file=False, log=log
        )
        gain = summary[name]["mixes"][name]["gain"]
    summary["image"] = {p: image(OUT / f"quartet_ortf__{p}.wav") for p in PARTS}
    for name in ("turned_toward", "turned_away"):
        summary["image"][name] = image(OUT / f"{name}.wav")
    (OUT / "render.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    check = room_check(log)
    (OUT / "room.json").write_text(json.dumps(check, indent=2) + "\n", encoding="utf-8")
    for k in ("bands_hz", "eyring_s", "t30_s", "edt_s", "c80_db"):
        print(f"{k:>10}:", *(f"{v:>7.2f}" for v in check[k]))
    print(f"critical distance {check['critical_distance_m']:.2f} m; {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
