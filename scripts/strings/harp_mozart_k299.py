"""Mozart's Concerto for Flute and Harp in C, K. 299, the harp part, as listening takes: the harp
heard in a piece for the first time (the user's choice of passage, 2026-12-06).

The score: the Mutopia Project's LilyPond edition (web:
https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1026, from Breitkopf & Haertel's complete
works, 1877-1883; public domain), the pitches and rhythms read from its own MIDI of the harp part
(``harpaallegro.mid``: right hand track 1, left hand track 2; bar numbers match the printed
part). In the ignored ``cache/strings/harp/sources/mozart_k299/`` (fetched with curl, 2026-12-06).

- ``entry``: the Allegro, bars 58-63 and the downbeat of 64. The harp's first solo: sixteenth runs
  up to C6 and the B / C alternation over broken eighths, then broken octaves falling from C6 to
  the G of bar 64. Every note is a natural, so one pedal setting plays it (all pedals natural,
  C major). Bar 64 goes on with an F natural and an F sharp in the same bar, a pedal change (HP5,
  not built), so the passage stops on its downbeat.

What the harp can't do yet, so this player doesn't:
- the player is mechanical (HP7's rules aren't built): every note at one dynamic (``mf``,
  provisional: the edition prints none at bar 58), on the beat grid, the edition's grace notes
  where its MIDI puts them;
- no hand damping (HP6): a note rings until its string is played again (or dies);
- one pedal setting for the passage, as static discs (``coupled.Tuning``).

The note sounds at the finger's release, so each gesture starts its window before the note. A
string played again while it rings is placed first (``finger.Gesture.place_s``: the finger set on
it stops it, as harpists place; without it the finger landed on the swinging string and every
bounce clicked, reports/strings/harp/damp/README.md), by these rules (provisional: model
knowledge, harp technique):
- the previous note rings at least ``RING_MIN_FRAC`` of the gap; the placing takes what is left
  of it after the gesture, ``PLACE_MIN_S`` to ``PLACE_MAX_S`` (the wound strings need ~100 ms:
  the skin's loss is small against their impedance);
- a repeat too fast for the full gesture (~184 ms) is played with a short pull (``FAST_STICK_S``,
  Chadefaux et al. 2012 Table II's shortest contact, 56 ms) at the grip that keeps the dynamic's
  release energy (the player aims at the same loudness; a faster pull at the same grip is louder);
- a repeat faster than any gesture (the edition's grace G5 96 ms after a G5) is left to the
  ringing string: listed as ``merged`` in the JSON.

The tempo is provisional (``--tempo``, default 120 beats a minute: model knowledge, an Allegro in
4/4; the edition's MIDI runs at 110).

    python scripts/strings/harp_mozart_k299.py PASSAGE [--tempo 120] [--dyn mf] [--bars A B]
        -> reports/strings/harp/pieces/k299_<passage>.wav, .png, .json (the render cached in
           cache/harp/pieces/)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import argparse  # noqa: E402
import dataclasses  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_string_listen as h1  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402

SRC = REPO / "cache" / "strings" / "harp" / "sources" / "mozart_k299" / "Mozart-Concerto-mids"
OUT = REPO / "reports" / "strings" / "harp" / "pieces"
CACHE = REPO / "cache" / "harp" / "pieces"
FS = 48_000.0
LEAD_S = 0.3  # silence before the first landing
TAIL_S = 3.0  # after the last note
RING_MIN_FRAC = 0.4
PLACE_MIN_S = 0.03
PLACE_MAX_S = 0.1
PLACE_RAMP_S = 0.04  # the placing's fade-in, at most half the placing
FAST_STICK_S = 0.06

NAT = hc.NATURAL
PASSAGES = {
    "entry": {
        "file": "harpaallegro.mid",
        "bars": (58, 64),
        "last_bar_until_beat": 0.5,  # bar 64: only its downbeat
        "pedals": {k: NAT for k in hc.PEDAL_LETTERS},
        "what": "Allegro, bars 58-63 and the downbeat of 64 (the harp's first solo)",
    },
}


def notes(spec: dict, bars: tuple[int, int]) -> list[tuple[float, int, str]]:
    """(beat from the passage's start, MIDI pitch, hand) for the passage's notes."""
    import mido

    m = mido.MidiFile(SRC / spec["file"])
    tpq = m.ticks_per_beat
    bar_ticks = 4 * tpq  # 4/4 throughout the Allegro
    a, b = bars
    out = []
    for hand, track in zip(("RH", "LH"), m.tracks[1:3], strict=True):
        tick = 0
        for ev in track:
            tick += ev.time
            if ev.type != "note_on" or ev.velocity == 0:
                continue
            bar = tick // bar_ticks + 1
            beat = (tick % bar_ticks) / tpq
            last = bar == b and beat < spec.get("last_bar_until_beat", 4.0)
            if a <= bar < b or last:
                out.append(((tick - (a - 1) * bar_ticks) / tpq, ev.note, hand))
    out.sort()
    t0 = out[0][0]
    return [(t - t0, p, h) for t, p, h in out]


def _slide(grip_n: float) -> float:
    """The slide that goes with a grip (``finger.DYNAMICS``' mapping: 0.4 mm at 2 N plus 0.133 mm
    a newton)."""
    return 0.4e-3 + 0.133e-3 * (grip_n - 2.0)


def fast_gesture(m, g: hf.Gesture) -> hf.Gesture:
    """``g`` with the short pull, its grip (and slide) bisected to keep ``g``'s release energy."""
    e0 = hf.play(m, g).release["energy_j"]
    lo, hi = 1.0, g.grip_n
    for _ in range(12):
        mid = 0.5 * (lo + hi)
        f = dataclasses.replace(g, stick_s=FAST_STICK_S, grip_n=mid, slide_m=_slide(mid))
        if hf.play(m, f).release["energy_j"] > e0:
            hi = mid
        else:
            lo = mid
    grip = 0.5 * (lo + hi)
    return dataclasses.replace(g, stick_s=FAST_STICK_S, grip_n=grip, slide_m=_slide(grip))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("passage", choices=sorted(PASSAGES))
    ap.add_argument("--tempo", type=float, default=120.0)
    ap.add_argument("--dyn", default="mf", choices=sorted(hf.DYNAMICS))
    ap.add_argument(
        "--bars", type=int, nargs=2, help="bars A to B's downbeat (a sub-range, for timing runs)"
    )
    ap.add_argument("--name")
    a = ap.parse_args()
    spec = PASSAGES[a.passage]
    bars = tuple(a.bars) if a.bars else spec["bars"]
    tuning = hc.HARP_TUNING.with_pedals(spec["pedals"])
    by_pitch = {tuning.midi(lab): lab for lab in hc.labels()}
    ns = notes(spec, bars)
    missing = sorted({p for _, p, _ in ns if p not in by_pitch})
    if missing:
        raise SystemExit(f"no string plays MIDI {missing} in this pedal setting")
    g = hf.DYNAMICS[a.dyn]
    spb = 60.0 / a.tempo
    modes = {lab: hc._string_modes(tuning, lab) for lab in {by_pitch[p] for _, p, _ in ns}}
    windows: dict = {}

    def window(lab: str, gest: hf.Gesture) -> float:
        if (lab, gest) not in windows:
            windows[lab, gest] = hf.play(modes[lab], gest, fs_out=FS).seconds
        return windows[lab, gest]

    fast: dict = {}
    chosen, plan, merged = [], [], []
    last: dict = {}  # string -> its previous note's time (beats -> s from the passage's start)
    for beat, p, hand in ns:
        lab = by_pitch[p]
        t = beat * spb
        gest = g
        if lab in last:
            gap = t - last[lab]
            room = gap * (1.0 - RING_MIN_FRAC)  # the window's time: placing and gesture
            if room - window(lab, g) < PLACE_MIN_S:
                if lab not in fast:
                    fast[lab] = fast_gesture(modes[lab], g)
                gest = fast[lab]
            # the gap may only allow the gesture: then the ringing string stands for the note
            if room - window(lab, gest) < PLACE_MIN_S:
                merged.append(
                    {
                        "beat": round(beat, 3),
                        "midi": p,
                        "string": lab,
                        "gap_ms": round(gap * 1e3, 1),
                    }
                )
                continue
            place = min(room - window(lab, gest), PLACE_MAX_S)
            gest = dataclasses.replace(
                gest, place_s=place, place_ramp_s=min(PLACE_RAMP_S, place / 2)
            )
        last[lab] = t
        chosen.append((t, lab, gest))
        plan.append(
            {
                "t_s": round(t, 4),
                "midi": p,
                "string": lab,
                "hand": hand,
                "place_ms": round(gest.place_s * 1e3, 1),
                "stick_ms": round(gest.stick_s * 1e3),
                "grip_n": round(gest.grip_n, 2),
            }
        )
    lead = LEAD_S + max(window(lab, gest) for _, lab, gest in chosen)
    events = [
        hc.FingerAt(lead + t - window(lab, gest), lab, gest, hf.Pad()) for t, lab, gest in chosen
    ]
    for x in plan:
        x["t_s"] = round(x["t_s"] + lead, 4)
    if merged:
        print(f"merged into the ringing string (too fast to replay): {merged}")
    seconds = max(x["t_s"] for x in plan) + TAIL_S
    name = a.name or f"k299_{a.passage}" + (f"_bars{bars[0]}-{bars[1]}" if a.bars else "")
    print(f"{name}: {len(plan)} notes on {len(modes)} strings, {seconds:.1f} s, tempo {a.tempo:g}")
    t0 = time.time()
    perf = hc.perform(events, seconds, fs=FS, tuning=tuning)
    t1 = time.time()
    y = hc.sound(perf)
    t2 = time.time()
    print(f"perform {t1 - t0:.0f} s, sound {t2 - t1:.0f} s ({(t2 - t0) / seconds:.1f} x real time)")
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(CACHE / f"{name}.npy", y.astype(np.float32))
    h1.OUT = OUT
    rec = h1.write(
        name,
        h1.matched(y),
        {
            "passage": spec["what"],
            "bars": list(bars),
            "tempo_bpm": a.tempo,
            "dyn": a.dyn,
            "pedals": spec["pedals"],
            "lufs": h1.LUFS,
            "render_s": round(t2 - t0, 1),
            "rules": {
                "ring_min_frac": RING_MIN_FRAC,
                "place_min_s": PLACE_MIN_S,
                "place_max_s": PLACE_MAX_S,
                "place_ramp_s": PLACE_RAMP_S,
                "fast_stick_s": FAST_STICK_S,
            },
            "notes": plan,
            "merged": merged,
        },
    )
    (OUT / f"{name}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    print(OUT / rec["file"])


if __name__ == "__main__":
    main()
