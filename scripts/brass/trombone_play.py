"""The trombone's player heard (TROMBONE_PLAN.md "The player"): invented phrases, each isolating
one thing the player does, played by ``tutti.brass.trombone_player`` on the steepened bore and
heard 45 degrees off the bell's axis (the user's point, 2026-12-17).

    uv run python scripts/brass/trombone_play.py listen [--phrases a,b] [--workers 4] [--plain]
    uv run python scripts/brass/trombone_play.py legato [--workers 4]

``listen`` -> reports/brass/trombone/player/listen/<phrase>.wav (and _plate.wav; 48 kHz,
-20 LUFS) and screen.json: each note's pitch over its middle (a pedal's checked by the
mouthpiece pressure's period), the slide-legato joins measured as Lisboa et al. (SMC 2023)
measured trombonists': the transition's duration (from the first note's decay to the second's
attack's end on the RMS curve) and the energy index (the RMS's area over the straight line's
between the two: 1 is a join without a dip). Theirs, a bass trombone's slide between first
and fifth position in orchestral legato: 98 ms, and on the valve 60 ms (39 % shorter), the
energy index 10.6 % higher on the valve.

``practise`` -> reports/brass/trombone/player/slurs.json: each lip slur between two partials
(first position's, and second's at the top) at p, mf, f, its reach past the note (up) or under
it (down) swept on two-note slurs with nothing random; the table keeps, per pair and dynamic,
the middle of the longest run of reaches that land (the new note within 25 c over its middle),
which the player reads (``trombone_player.practised``).

``legato`` -> reports/brass/trombone/player/legato.json: the soft tongue's ease over a slide
move swept, every join of the legato phrases measured (the ease that meets the players').

``joins`` -> reports/brass/trombone/player/joins_<fit>.json: the top's joins of
docs/fable/trombone_ends/ (e1c_slot.py, e1d_stop.py, e1e_slurs.py, e1f_down.py: tongued,
slurred and soft-tongued, up and down) at pp, p, mp, mf, two 0.6 s notes, played by the
player with nothing random and with its random part (``--seeds`` draws), on the steepened
bore; a join lands when the second note's period (the mouthpiece pressure's autocorrelation,
0.18-0.54 s into it) is within ``JOIN_LAND_C`` of the note. ``<fit>``: the player's fit
(``trombone_player.FIT``).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import trombone as tb  # noqa: E402
from tutti.brass import trombone_lab as lab  # noqa: E402
from tutti.brass import trombone_player as P  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "trombone" / "player"

V = {"pp": 0.0, "p": 0.2, "mp": 0.35, "mf": 0.5, "f": 0.75, "ff": 1.0}


def line(spec, t0: float = 0.15) -> list[LineNote]:
    """(name, beats, dynamic, how[, art]) at 1 beat = ``spec``'s first item's seconds: how
    "t" tongued, "s" slurred from the note before, "g" a glissando into it; a "-" name is a
    rest."""
    beat_s, notes = spec
    out, t = [], t0
    for item in notes:
        name, beats, dyn, how = item[:4]
        art = item[4] if len(item) > 4 else ""
        d = beats * beat_s
        if name != "-":
            if how == "g":
                art = (art + " gliss").strip()
            out.append(LineNote(tb.midi_of(name), t, d, how in ("s", "g"), V[dyn], art=art))
        t += d
    return out


def _run(names, dyn, how="s", beats=1.0):
    return [(n, beats, dyn, "t" if k == 0 else how) for k, n in enumerate(names)]


SCALE = ("A#2", "C3", "D3", "D#3", "F3", "G3", "A3", "A#3", "A3", "G3", "F3", "D#3", "D3", "C3",
         "A#2")  # fmt: skip
PHRASES = {
    # B flat major slurred up and down: the slide moving under a soft tongue, natural slurs
    # where the partial changes against the slide's way
    "legato_scale": (0.45, _run(SCALE, "mf")[:-1] + [("A#2", 2, "mf", "s")]),
    # a lyrical line, slurred
    "legato_melody": (
        0.5,
        [
            ("F3", 1, "mp", "t"),
            ("A3", 1, "mp", "s"),
            ("C4", 2, "mp", "s"),
            ("A#3", 1, "mp", "s"),
            ("A3", 1, "mp", "s"),
            ("G3", 1, "mp", "s"),
            ("F3", 1, "mp", "s"),
            ("E3", 1, "mp", "s"),
            ("F3", 1, "mp", "s"),
            ("C4", 3, "mp", "s"),
        ],
    ),  # fmt: skip
    # legato between first and fifth position on one partial: Lisboa's transitions
    "far_legato": (
        0.5,
        _run(("F3", "C#3", "F3", "A#3", "F#3", "A#3", "F3", "C#3"), "mf")[:-1]
        + [("C#3", 2, "mf", "s")],
    ),
    # lip slurs in first position: the lips alone, mf then p
    "lip_slurs": (
        0.4,
        _run(("F3", "A#3", "D4", "F4", "D4", "A#3", "F3"), "mf")
        + [("-", 1, "mf", "t")]
        + _run(("F3", "A#3", "D4", "F4", "D4", "A#3", "F3"), "p"),
    ),  # fmt: skip
    # the scale tongued: the slide in the gaps
    "detached": (0.4, _run(SCALE, "mf", "t")[:-1] + [("A#2", 2, "mf", "t")]),
    # far moves, tongued: first to seventh and back
    "far_moves": (
        0.35,
        [
            ("A#2", 1, "mf", "t"),
            ("E2", 1, "mf", "t"),
            ("A#2", 1, "mf", "t"),
            ("B2", 1, "mf", "t"),
            ("F3", 1, "mf", "t"),
            ("B2", 1, "mf", "t"),
            ("A#2", 3, "mf", "t"),
        ],
    ),  # fmt: skip
    # glissandi: B flat 2 down to E2, F3 down to C3 and back
    "gliss": (
        0.5,
        [
            ("A#2", 2, "mf", "t"),
            ("E2", 3, "mf", "g"),
            ("-", 1, "mf", "t"),
            ("F3", 2, "mf", "t"),
            ("C3", 2, "mf", "g"),
            ("F3", 3, "mf", "g"),
        ],
    ),
    # the pedals from B flat 2, tongued, then back up
    "pedals": (
        0.6,
        [
            ("A#2", 2, "mf", "t"),
            ("A#1", 2, "mf", "t"),
            ("A1", 2, "mf", "t"),
            ("G#1", 2, "mf", "t"),
            ("A#1", 2, "f", "t"),
            ("A#2", 3, "mf", "t"),
        ],
    ),
    # the top: first position's upper partials tongued at f, down slurred
    "top": (
        0.45,
        [
            ("A#3", 1, "f", "t"),
            ("D4", 1, "f", "t"),
            ("F4", 1, "f", "t"),
            ("A#4", 1, "f", "t"),
            ("C5", 1, "f", "t"),
            ("D5", 1, "f", "t"),
            ("F5", 2, "f", "t"),
            ("D5", 1, "f", "s"),
            ("A#4", 1, "f", "s"),
            ("F4", 1, "f", "s"),
            ("D4", 1, "f", "s"),
            ("A#3", 2, "f", "s"),
        ],
    ),
    # the soft top: G4 to C5 at p
    "soft_top": (
        0.6,
        [
            ("F4", 1, "p", "t"),
            ("G4", 1, "p", "t"),
            ("A4", 1, "p", "t"),
            ("A#4", 1, "p", "t"),
            ("C5", 2, "p", "t"),
            ("A#4", 1, "p", "s"),
            ("A4", 1, "p", "s"),
            ("G4", 1, "p", "s"),
            ("F4", 2, "p", "s"),
        ],
    ),
    # dynamics: F3 swelled pp to ff and back, then the scale's top at p and at f
    "dynamics": (
        0.5,
        [("F3", 8, "pp", "t", ""), ("-", 1, "mf", "t")]
        + _run(("F3", "G3", "A3", "A#3"), "p", "t")
        + [("-", 1, "mf", "t")]
        + _run(("F3", "G3", "A3", "A#3"), "f", "t"),
    ),  # fmt: skip
}
SHAPES = {"dynamics": {0: ((0.0, 0.0), (0.5, 33.0), (1.0, 0.0))}}  # note index -> shape


def phrase(name: str) -> list[LineNote]:
    ln = line(PHRASES[name])
    for k, shape in SHAPES.get(name, {}).items():
        ln[k] = replace(ln[k], shape=shape)
    return ln


def acf_cents(p, f_note: float, t0: float, t1: float) -> float | None:
    """The mouthpiece pressure's period by autocorrelation (lags of 0.4-2.2 x the note's
    period) over t0..t1 s, in cents re the note (``trombone_ends.acf_cents``)."""
    x = np.asarray(p, float)[int(t0 * FS_SIM) : int(t1 * FS_SIM)]
    x = x - x.mean()
    if x.size < 4000 or not np.any(x):
        return None
    n = 1 << (2 * x.size - 1).bit_length()
    acf = np.fft.irfft(np.abs(np.fft.rfft(x, n)) ** 2, n)[: x.size]
    lo = int(FS_SIM / (2.5 * f_note))
    hi = min(int(FS_SIM / (0.45 * f_note)), acf.size - 2)
    k = lo + int(np.argmax(acf[lo:hi]))
    a, b, c = acf[k - 1], acf[k], acf[k + 1]
    d = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return round(1200 * math.log2(FS_SIM / (k + d) / f_note), 1)


def screen(out: dict, notes: list[LineNote]) -> list[dict]:
    """Each note's pitch over its middle (30 % to 90 %; a glissando's last 12 %)."""
    rows = []
    share = P.Habits.gliss_from_share
    for k, nt in enumerate(notes):
        leaves = k + 1 < len(notes) and "gliss" in notes[k + 1].art
        a = 0.05 if "gliss" in nt.art else 0.3
        b = 0.9 * share if leaves else 0.9
        if leaves and "gliss" not in nt.art:
            a = 0.3 * share
        t0, t1 = nt.onset_s + a * nt.dur_s, nt.onset_s + b * nt.dur_s
        r = lab.measure(out, nt.midi, t0, t1, bands=False)
        row = {"note": tb.name_of(nt.midi), "t": round(nt.onset_s, 2), "speaks": r.get("speaks"),
               "cents": r.get("cents"), "lw_db": r.get("rad_db")}  # fmt: skip
        if nt.midi in lab.PEDALS:
            row["acf_cents"] = acf_cents(out["mouthpiece"], hz(nt.midi), t0, max(t1, t0 + 0.1))
        rows.append(row)
    return rows


def rms_curve(y: np.ndarray, win_s: float = 0.01, hop_s: float = 0.001):
    w, hop = int(win_s * FS_SIM), int(hop_s * FS_SIM)
    c = np.concatenate([[0.0], np.cumsum(np.asarray(y, float) ** 2)])
    i = np.arange(0, y.size - w, hop)
    return (i + w / 2) / FS_SIM, np.sqrt((c[i + w] - c[i]) / w)


def joins(y: np.ndarray, notes: list[LineNote], played: list[LineNote]) -> list[dict]:
    """Lisboa's two measures at each slurred join of the line as written whose slide moves:
    the transition's duration (ms) and the energy index."""
    t, r = rms_curve(y)
    fol = P.follow()
    out = []
    for k in range(1, len(notes)):
        nt, last = notes[k], notes[k - 1]
        if not nt.slurred or nt.midi == last.midi:
            continue
        moves = abs(fol.ext_m(nt.midi) - fol.ext_m(last.midi)) >= P.Habits.slide_legato_min_m
        tc = nt.onset_s
        m = (t > tc - 0.25) & (t < tc - 0.1)
        n2 = (t > tc + 0.1) & (t < tc + 0.25)
        if not m.any() or not n2.any():
            continue
        lv0, lv1 = float(np.median(r[m])), float(np.median(r[n2]))
        w = (t > tc - 0.08) & (t < tc + 0.1)
        iw = np.flatnonzero(w)
        imin = iw[int(np.argmin(r[iw]))]
        ib = imin
        while ib > 0 and r[ib] < 0.9 * lv0 and t[ib] > tc - 0.2:
            ib -= 1
        ie = imin
        while ie < r.size - 1 and r[ie] < 0.9 * lv1 and t[ie] < tc + 0.2:
            ie += 1
        if ie <= ib + 1:
            continue
        seg = r[ib : ie + 1]
        line_ = np.linspace(r[ib], r[ie], seg.size)
        ei = float(np.sum(np.minimum(seg, line_)) / np.sum(line_))
        out.append({"from": tb.name_of(last.midi), "to": tb.name_of(nt.midi), "slide": moves,
                    "how": "leg" if "leg" in played[k].art else "slur",
                    "dur_ms": round(1e3 * (t[ie] - t[ib]), 1), "ei": round(ei, 3),
                    "dip_db": round(20 * math.log10(max(r[imin], 1e-12) / min(lv0, lv1)), 1),
                    })  # fmt: skip
    return out


def write(take: str, y96: np.ndarray, sub: str) -> dict:
    import soundfile as sf
    from scipy import signal

    from tutti.core import common

    x = signal.resample_poly(np.asarray(y96, float), 1, 2)
    x = signal.sosfilt(signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), x)
    fade = int(0.02 * common.FS)
    x[-fade:] *= np.linspace(1, 0, fade)
    files = {"": x}
    h = common.plate_response()
    if h.size:
        wet = signal.fftconvolve(x, h)[: x.size + int(2.5 * common.FS)]
        files["_plate"] = np.pad(x, (0, wet.size - x.size)) + common.PLATE_WET * wet * np.sqrt(
            np.sum(x * x) / max(np.sum(wet * wet), 1e-30)
        )
    out = OUT / sub
    out.mkdir(parents=True, exist_ok=True)
    info = {"take": take, "seconds": round(x.size / common.FS, 2)}
    for suffix, y in files.items():
        y = y * common.loudness_gain(y)
        peak = float(np.max(np.abs(y)))
        if peak > 0.99:
            y = y * (0.99 / peak)
            info[f"lowered{suffix}_db"] = round(20 * np.log10(0.99 / peak), 1)
        sf.write(out / f"{take}{suffix}.wav", y.astype(np.float32), common.FS, subtype="FLOAT")
    return info


def habits(plain: bool, ease: float | None = None) -> P.Habits:
    h = P.PLAIN if plain else P.Habits()
    return h if ease is None else replace(h, leg_ease=ease)


def _job(args) -> dict:
    name, plain, ease, sub, save = args
    notes = phrase(name)
    h = habits(plain, ease)
    out = P.play(notes, h, seed=1)
    info = {"take": name}
    if save:
        info = write(name, out["radiated"], sub)
    info["notes"] = screen(out, notes)
    with P.playing():
        from tutti.brass import trumpet_player as tp

        played = tp.timed(P.legato_line(notes, h), h, 1)
    info["joins"] = joins(out["radiated"], notes, played)
    info["ease"] = h.leg_ease
    return info


def report(infos: list[dict]) -> int:
    off = 0
    for info in infos:
        bad = []
        for r in info["notes"]:
            c = r.get("acf_cents") if r.get("acf_cents") is not None else r["cents"]
            if not r["speaks"] or c is None or abs(c) > 25:
                bad.append(r)
        off += len(bad)
        cs = [round(r["acf_cents"] if r.get("acf_cents") is not None else r["cents"])
              if r["cents"] is not None else None for r in info["notes"]]  # fmt: skip
        print(f"{info['take']:15s} notes {len(info['notes']):2d}, off {len(bad)}  cents {cs}",
              flush=True)  # fmt: skip
        js = [j for j in info["joins"] if j["slide"]]
        if js:
            dur = np.median([j["dur_ms"] for j in js])
            ei = np.median([j["ei"] for j in js])
            dip = np.median([j["dip_db"] for j in js])
            print(f"{'':15s} slide joins {len(js)}: dur {dur:.0f} ms (Lisboa 98), EI {ei:.2f},"
                  f" dip {dip:.1f} dB")  # fmt: skip
    return off


def step_listen(names: list[str], workers: int, plain: bool, sub: str | None = None) -> None:
    """``sub``: the folder under player/ (default listen/, listen_plain/ with ``plain``)."""
    lab.ready(lab.GEO, None)
    sub = sub or ("listen_plain" if plain else "listen")
    with ProcessPoolExecutor(workers) as ex:
        infos = list(ex.map(_job, [(n, plain, None, sub, True) for n in names]))
    off = report(infos)
    (OUT / sub).mkdir(parents=True, exist_ok=True)
    (OUT / sub / "screen.json").write_text(
        json.dumps({"lip": lab.LIP_NAME, "point": lab.POINT, "takes": infos}, indent=1),
        encoding="utf-8", newline="\n",
    )  # fmt: skip
    print(f"notes off (> 25 c or silent): {off}")


EASES = (0.4, 0.6, 0.8, 0.9)


def step_legato(workers: int) -> None:
    lab.ready(lab.GEO, None)
    jobs = [
        (n, True, e, "", False)
        for e in EASES
        for n in ("legato_scale", "legato_melody", "far_legato")
    ]
    with ProcessPoolExecutor(workers) as ex:
        infos = list(ex.map(_job, jobs))
    rows = []
    for e in EASES:
        js = [j for i in infos if i["ease"] == e for j in i["joins"] if j["slide"]]
        off = sum(1 for i in infos if i["ease"] == e for r in i["notes"]
                  if not r["speaks"] or r["cents"] is None or abs(r["cents"]) > 25)  # fmt: skip
        row = {"ease": e, "joins": len(js), "notes_off": off,
               "dur_ms": float(np.median([j["dur_ms"] for j in js])),
               "ei": float(np.median([j["ei"] for j in js])),
               "dip_db": float(np.median([j["dip_db"] for j in js]))}  # fmt: skip
        rows.append(row)
        print(row, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "legato.json").write_text(json.dumps({"rows": rows, "takes": infos}, indent=1),
                                     encoding="utf-8", newline="\n")  # fmt: skip


PRACTISE_PAIRS = (("A#2", "F3"), ("F3", "A#3"), ("A#3", "D4"), ("D4", "F4"), ("F4", "A#4"),
                  ("A#4", "C5"), ("C5", "D5"), ("E4", "G4"), ("G4", "A4"))  # fmt: skip
PRACTISE_VELS = (0.2, 0.5, 0.8)
REACH_UP = (0.0, 40.0, 80.0, 150.0, 250.0, 350.0)
REACH_DOWN = (0.0, 25.0, 50.0, 100.0, 150.0, 200.0)


def _practise(args) -> dict:
    a, b, vel, c = args
    p0, p1 = P.follow().partial(tb.midi_of(a)), P.follow().partial(tb.midi_of(b))
    up = tb.midi_of(b) > tb.midi_of(a)
    pairs = ((p0, p1, c),)
    h = replace(P.PLAIN, slur_practised=False,
                **({"slur_up_pairs": pairs} if up else {"slur_down_pairs": pairs}))  # fmt: skip
    notes = [LineNote(tb.midi_of(a), 0.15, 0.6, False, vel),
             LineNote(tb.midi_of(b), 0.75, 0.8, True, vel)]  # fmt: skip
    out = P.play(notes, h, seed=1)
    rows = screen(out, notes)
    ok = all(r["speaks"] and r["cents"] is not None and abs(r["cents"]) <= 25 for r in rows)
    return {"from": a, "to": b, "p": [p0, p1], "up": up, "vel": vel, "cents": c, "lands": ok,
            "heard": [r["cents"] for r in rows]}  # fmt: skip


def _middle(cs: list[float], ok: list[bool]) -> float | None:
    best, run = [], []
    for c, o in zip(cs, ok, strict=True):
        run = [*run, c] if o else []
        if len(run) > len(best):
            best = run
    if not best:
        return None
    return float(best[(len(best) - 1) // 2]) if len(best) % 2 else 0.5 * (
        best[len(best) // 2 - 1] + best[len(best) // 2])  # fmt: skip


def step_practise(workers: int) -> None:
    lab.ready(lab.GEO, None)
    jobs = []
    for a, b in PRACTISE_PAIRS:
        for x, y in ((a, b), (b, a)):
            up = tb.midi_of(y) > tb.midi_of(x)
            for vel in PRACTISE_VELS:
                for c in REACH_UP if up else REACH_DOWN:
                    jobs.append((x, y, vel, c))
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_practise, jobs))
    table: dict[str, dict] = {"up": {}, "down": {}}
    for a, b in PRACTISE_PAIRS:
        for x, y in ((a, b), (b, a)):
            sel = [r for r in rows if r["from"] == x and r["to"] == y]
            key = "up" if sel[0]["up"] else "down"
            vels, cents = [], []
            for vel in PRACTISE_VELS:
                rs = sorted((r for r in sel if r["vel"] == vel), key=lambda r: r["cents"])
                mid = _middle([r["cents"] for r in rs], [r["lands"] for r in rs])
                print(f"{x:3s}->{y:3s} vel {vel}: lands at "
                      f"{[r['cents'] for r in rs if r['lands']]} -> {mid}", flush=True)  # fmt: skip
                if mid is not None:
                    vels.append(vel)
                    cents.append(mid)
            if vels:
                table[key][f"{sel[0]['p'][0]}-{sel[0]['p'][1]}"] = {"vels": vels, "cents": cents,
                                                                  "notes": [x, y]}  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "slurs.json").write_text(
        json.dumps({"source": "scripts/brass/trombone_play.py practise (design: found by playing)",
                    "table": table, "rows": rows}, indent=1),
        encoding="utf-8", newline="\n",
    )  # fmt: skip


# The top's joins (from, to, how: "t" tongued, "s" slurred, "leg" soft-tongued): the union of
# docs/fable/trombone_ends/e1c_slot.py, e1d_stop.py, e1e_slurs.py and e1f_down.py's
JOINS = (
    ("F4", "G4", "t"), ("G4", "A#4", "t"), ("E4", "G4", "t"), ("G4", "A4", "t"), ("F4", "A4", "t"),
    ("D4", "F4", "s"), ("E4", "G4", "s"), ("G4", "A4", "s"), ("F4", "G4", "s"),
    ("A4", "G4", "s"), ("G4", "F4", "s"), ("A#4", "G#4", "s"), ("G4", "E4", "s"),
    ("D4", "F4", "leg"), ("E4", "G4", "leg"), ("G4", "A4", "leg"), ("F4", "G4", "leg"),
    ("A4", "G4", "leg"), ("G4", "F4", "leg"),
)  # fmt: skip
JOIN_DYNS = ("pp", "p", "mp", "mf")
JOIN_LAND_C = 30.0  # e1c_slot.py's


def _join(args) -> dict:
    a, b, how, dyn, seed = args
    v = V[dyn]
    art = "leg" if how == "leg" else ""
    notes = [LineNote(tb.midi_of(a), 0.15, 0.6, False, v),
             LineNote(tb.midi_of(b), 0.75, 0.6, how == "s", v, art=art)]  # fmt: skip
    h = P.PLAIN if seed == 0 else P.Habits()
    out = P.play(notes, h, seed=max(seed, 1), point="power")
    x = np.asarray(out["mouthpiece"], float)
    c0 = acf_cents(x, hz(notes[0].midi), 0.33, 0.66)
    c1 = acf_cents(x, hz(notes[1].midi), 0.75 + 0.18, 0.75 + 0.54)
    return {"from": a, "to": b, "how": how, "dyn": dyn, "seed": seed, "first": c0, "cents": c1,
            "lands": c1 is not None and abs(c1) <= JOIN_LAND_C}  # fmt: skip


def step_joins(workers: int, seeds: int) -> None:
    lab.ready(lab.GEO, "power")
    jobs = [(a, b, how, d, s) for a, b, how in JOINS for d in JOIN_DYNS for s in range(seeds + 1)]
    print(f"{len(jobs)} takes, fit {P.FIT or 'today'}", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_join, jobs, chunksize=1))
    for a, b, how in JOINS:
        got = []
        for d in JOIN_DYNS:
            rs = [r for r in rows if (r["from"], r["to"], r["how"], r["dyn"]) == (a, b, how, d)]
            rs = sorted(rs, key=lambda r: r["seed"])
            cs = ("-" if r["cents"] is None else f"{r['cents']:+.0f}" for r in rs)
            got.append(f"{d}:" + ",".join(cs))
        print(f"{a:>3s} -> {b:<3s} {how:3s}  " + "  ".join(got), flush=True)
    for s_ in range(seeds + 1):
        n = sum(1 for r in rows if r["seed"] == s_ and r["lands"])
        tot = sum(1 for r in rows if r["seed"] == s_)
        print(f"{'nothing random' if s_ == 0 else f'seed {s_}'}: {n} of {tot} land")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"joins_{P.FIT or 'today'}.json").write_text(
        json.dumps({"fit": P.FIT, "rows": rows}, indent=1), encoding="utf-8", newline="\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("listen", "legato", "practise", "joins"))
    ap.add_argument("--seeds", type=int, default=3, help="joins: draws with the random part")
    ap.add_argument("--phrases", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--plain", action="store_true", help="nothing random (listen_plain/)")
    ap.add_argument("--out", default=None, help="listen: the folder under player/")
    a = ap.parse_args()
    if a.step == "listen":
        names = a.phrases.split(",") if a.phrases else list(PHRASES)
        step_listen(names, a.workers, a.plain, a.out)
    elif a.step == "practise":
        step_practise(a.workers)
    elif a.step == "joins":
        step_joins(a.workers, a.seeds)
    else:
        step_legato(a.workers)


if __name__ == "__main__":
    main()
