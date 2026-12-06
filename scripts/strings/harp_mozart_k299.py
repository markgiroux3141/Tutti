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
it lets it die, as harpists place; without it the finger landed on the swinging string and every
bounce clicked, reports/strings/harp/damp/README.md). The player places as late as the gap
allows (the old note rings as long as it can) and only as long as the string needs to settle
under the finger for a clean landing (``finger.settle_time``), by these rules (provisional: model
knowledge, harp technique):
- the old note rings at least ``RING_MIN_FRAC`` of the gap;
- the gentlest placing that settles the string in time (``Gesture.place_firm`` 1, the fit to
  RWC's damps), with the full pull, else the quick pull (``finger.QUICK``: a ~54 ms contact,
  Chadefaux et al. 2012 Table II's shortest, at the grip that keeps the release energy), else
  firmer (x2 at a time, up to the skin's whole loss);
- a repeat too fast for that, from string ``FLICK_LOWEST`` up (beat 12's G5 sixteenth, 125 ms;
  the edition's grace G5, 96 ms; trills), is a soft flick through the ringing string
  (``finger.flick_gesture``, ``finger.SOFT_PAD``, at the pull's loudness; the user, 2026-12-06:
  "use it in places where a note would need to be played too quick for damping in the higher
  register"); below it, a handover: the next finger is placed ``HANDOVER_RING_S`` after the
  last one lets go (harpists alternate fingers on fast repeated notes), so the old note barely
  rings;
- at least ``PLACE_MIN_S`` of placing; the placed finger's pull starts from the string (its
  ``gap_m`` the landing's tolerance, ``finger.LAND_TOL_M``: the placing was its approach).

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
RING_MIN_FRAC = 0.5
HANDOVER_RING_S = 0.015
FLICK_LOWEST = 14
"""The lowest string a soft flick replays (too quick to damp, or every replay with ``--repluck
flick``); below it, placed. design:
probed (scratch flick_scan.py: strings 00-14 flick within 0.3-2.1 dB and 2.3 ms at every arrival
phase, 0.25-1 s after a pluck; from string 17 down, once the swing at the finger passes ~0.5 mm,
9-15 dB and releases 28 ms late; the user, 2026-12-06: "it can only be for higher notes")."""
PLACE_MIN_S = 0.02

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


def plan_repeat(
    m, gap_s: float, prev: hf.Window, gestures: list, window, tol_m: float = hf.LAND_TOL_M
) -> tuple | None:
    """The placing for a string played again ``gap_s`` after its last release (``prev``: that
    release, from rest): (the gesture with its placing, the tier), or None. ``gestures``: the full
    and the quick pull; ``window``: a gesture's window from rest (s)."""
    lam = -m.sigma + 1j * m.omega_d
    z0 = prev.q - 1j * (prev.v + m.sigma * prev.q) / m.omega_d
    firms, f = [], 1.0
    while True:
        firms.append(f)
        if f >= hf.max_firm(m):
            break
        f = min(2.0 * f, hf.max_firm(m))
    for tier, ring_min in (("ring", RING_MIN_FRAC * gap_s), ("handover", HANDOVER_RING_S)):
        z = z0 * np.exp(lam * ring_min)  # the earliest the placing may start
        q, v = z.real, (lam * z).real
        for firm in firms:
            for gest in gestures:
                avail = gap_s - ring_min - window(gest)
                if avail < PLACE_MIN_S:
                    continue
                gf = dataclasses.replace(gest, place_firm=firm)
                t_set = hf.settle_time(m, q, v, gf, max_s=avail, tol_m=tol_m)
                if t_set is not None:
                    return dataclasses.replace(gf, place_s=max(t_set, PLACE_MIN_S)), tier
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("passage", choices=sorted(PASSAGES))
    ap.add_argument("--tempo", type=float, default=120.0)
    ap.add_argument("--dyn", default="mf", choices=sorted(hf.DYNAMICS))
    ap.add_argument(
        "--bars", type=int, nargs=2, help="bars A to B's downbeat (a sub-range, for timing runs)"
    )
    ap.add_argument("--name")
    ap.add_argument("--plan", action="store_true", help="print the placing plan, don't render")
    ap.add_argument(
        "--repluck",
        default="place",
        choices=("place", "flick"),
        help="a ringing string played again: placed first (the rules above), or from string"
        " FLICK_LOWEST up a soft flick through it (finger.flick_gesture with finger.SOFT_PAD, at"
        " the pull's loudness)",
    )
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
    soft = dataclasses.replace(hf.Pad(), **hf.SOFT_PAD)

    def pad_of(gest: hf.Gesture) -> hf.Pad:
        return soft if gest.flick else hf.Pad()

    def solo(lab: str, gest: hf.Gesture) -> hf.Window:
        if (lab, gest) not in windows:
            windows[lab, gest] = hf.play(modes[lab], gest, pad_of(gest), fs_out=FS)
        return windows[lab, gest]

    def window(lab: str, gest: hf.Gesture) -> float:
        return solo(lab, gest).seconds

    quick: dict = {}
    flicks: dict = {}
    chosen, plan, merged = [], [], []
    last: dict = {}  # string -> (its previous note's time, s from the passage's start; gesture)
    for beat, p, hand in ns:
        lab = by_pitch[p]
        t = beat * spb
        gest, tier, ring = g, "", None
        if lab in last and a.repluck == "flick" and int(lab) <= FLICK_LOWEST:
            if lab not in flicks:
                flicks[lab] = hf.flick_gesture(modes[lab], g, soft)
            gest, tier = flicks[lab], "flick"
            ring = t - last[lab][0] - window(lab, gest)
        elif lab in last:
            t_prev, g_prev = last[lab]
            gap = t - t_prev
            if lab not in quick:
                quick[lab] = hf.quick_gesture(modes[lab], g)
            prev = solo(lab, dataclasses.replace(g_prev, place_s=0.0))
            # a placed finger pulls from the string: its approach was the placing
            tol = max(hf.LAND_TOL_M, hf.LAND_TOL_FRAC * solo(lab, g).release["displacement_m"])
            placed = [dataclasses.replace(x, gap_m=tol) for x in (g, quick[lab])]
            got = plan_repeat(modes[lab], gap, prev, placed, lambda x, lab=lab: window(lab, x), tol)
            if (got is None or got[1] == "handover") and int(lab) <= FLICK_LOWEST:
                # too quick to damp, high enough to flick: a soft flick through the ringing string
                if lab not in flicks:
                    flicks[lab] = hf.flick_gesture(modes[lab], g, soft)
                got = (flicks[lab], "flick")
            if got is None:  # no finger could: the ringing string stands for the note
                merged.append(
                    {
                        "beat": round(beat, 3),
                        "midi": p,
                        "string": lab,
                        "gap_ms": round(gap * 1e3, 1),
                    }
                )
                continue
            gest, tier = got
            ring = gap - window(lab, gest)
        last[lab] = (t, gest)
        chosen.append((t, lab, gest))
        plan.append(
            {
                "t_s": round(t, 4),
                "midi": p,
                "string": lab,
                "hand": hand,
                "place_ms": round(gest.place_s * 1e3, 1),
                "place_firm": round(gest.place_firm, 2),
                "ring_ms": round(ring * 1e3, 1) if ring is not None else None,
                "tier": tier,
                "stick_ms": round(gest.stick_s * 1e3),
                "grip_n": round(gest.grip_n, 2),
                "flick_m_s": round(gest.land_speed_m_s, 3) if gest.flick else None,
            }
        )
    lead = LEAD_S + max(window(lab, gest) for _, lab, gest in chosen)
    events = [
        hc.FingerAt(lead + t - window(lab, gest), lab, gest, pad_of(gest))
        for t, lab, gest in chosen
    ]
    for x in plan:
        x["t_s"] = round(x["t_s"] + lead, 4)
    if merged:
        print(f"merged into the ringing string (too fast to replay): {merged}")
    if a.plan:
        for x in plan:
            if x["tier"]:
                print(
                    f"  {x['t_s']:7.3f} s string {x['string']:>2s} ring {x['ring_ms']:6.1f} ms"
                    f" place {x['place_ms']:5.1f} ms x{x['place_firm']:<5g} {x['tier']:8s}"
                    f" stick {x['stick_ms']} ms"
                )
        return
    seconds = max(x["t_s"] for x in plan) + TAIL_S
    name = a.name or (
        f"k299_{a.passage}"
        + (f"_bars{bars[0]}-{bars[1]}" if a.bars else "")
        + ("_flick" if a.repluck == "flick" else "")
    )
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
                "repluck": a.repluck,
                "ring_min_frac": RING_MIN_FRAC,
                "handover_ring_s": HANDOVER_RING_S,
                "place_min_s": PLACE_MIN_S,
                "place_z_frac": hf.Pad().place_z_frac,
                "place_ramp_s": hf.Gesture().place_ramp_s,
                "land_tol_m": hf.LAND_TOL_M,
                "land_tol_frac": hf.LAND_TOL_FRAC,
                "flick_lowest": FLICK_LOWEST,
                "quick": hf.QUICK,
            },
            "notes": plan,
            "merged": merged,
        },
    )
    (OUT / f"{name}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    print(OUT / rec["file"])


if __name__ == "__main__":
    main()
