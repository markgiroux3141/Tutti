"""The horn's notes: the lips' tension per note, the slide on played pitch, first listening files
(docs/brass/HORN_PLAN.md "The lips and the notes").

    uv run python scripts/brass/horn_notes.py table [--hand out]   # every note x tensions x breaths
    uv run python scripts/brass/horn_notes.py slide                # the slide from the open notes
    uv run python scripts/brass/horn_notes.py listen               # the first listening set

-> reports/brass/horn/notes/ (table_<hand>.json, slide.json, listen/)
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

from tutti.brass import horn  # noqa: E402
from tutti.brass import horn_lab as lab  # noqa: E402
from tutti.brass import lip_soft as ls  # noqa: E402

OUT = ROOT / "reports" / "brass" / "horn" / "notes"
RYS = tuple(round(0.95 + 0.025 * k, 3) for k in range(17))  # the opening's resonance / the note
BREATHS = (0.6, 1.0, 1.7)  # soft, mf and loud: x the players' mf pressure (lab.breath_mf_pa)
HANDS = lab.HANDS
# The stopped horn is blown about twice as hard as the open one (Ebihara & Yoshikawa 2011,
# Table 1: two players' mouth pressures on F3 and F4, open and stopped).
BREATH_X = {"stopped": 2.0}
OWN_CHART = ("stopped",)  # hands whose notes lie on other resonances: a chart of their own
_COMBOS = ((), (2,), (1,), (1, 2), (2, 3), (1, 3), (1, 2, 3))


def chart_file(hand_name: str) -> Path:
    """A hand's own chart on the horn of the lips in use (the chart follows the slide, and
    each lip has its slide; the first lip's file has no lip in its name)."""
    return OUT / f"chart_{hand_name}{lab.lip_tag()}.json"


def fingers_of(hand_name: str) -> dict | None:
    """The hand's own chart (concert MIDI -> the valves down), None for the horn's: the
    stopped hand's always, and any hand's on the double horn once it is picked
    (``horn_chart.py``: the horn's chart is the B flat side's alone)."""
    if hand_name not in OWN_CHART:
        double = hand_name in lab.DOUBLE.get(lab.LIP_NAME, ())
        if not double or not chart_file(hand_name).exists():
            return None
    d = json.loads(chart_file(hand_name).read_text(encoding="utf-8"))
    return {int(m): tuple(v["valves"]) for m, v in d["notes"].items()}


def resonances_of(geo: horn.Geometry, rad) -> dict[tuple, list[tuple[float, float, int]]]:
    """Per fingering of the horn (the B flat side's seven; on the double horn the F side's
    too) its resonances with the bell of ``rad``: (Hz, MOhm, the resonance's number).
    ``lab.ready(geo, rad)`` first. The second resonance is the first over 1.1 x the
    fingering's nominal fundamental: the pedal lies at 0.65-0.75 x it, the second at 1.5-2 x
    (with the F side's valves down it is under 60 Hz, where the first chart began)."""
    from scipy import signal

    f = np.arange(40.0, 1000.0, 0.25)
    combos = _COMBOS + (horn.F_COMBOS if geo.f_loops_m is not None else ())
    out = {}
    for combo in combos:
        down = _COMBOS.index(tuple(k for k in combo if k < horn.THUMB))
        base = horn.hz(horn.midi_of("F1" if horn.THUMB in combo else "A#1")) * 2 ** (-down / 12)
        lv = 20 * np.log10(lab.impedance(horn.valve_vector(combo, geo.n_valves), f, geo, rad))
        k, _ = signal.find_peaks(lv, prominence=1.0, distance=int(20 / 0.25))
        k = [i for i in k if f[i] > 1.1 * base]
        out[combo] = [(float(f[i]), float(10 ** (lv[i] / 20) * 1e-6), n + 2)
                      for n, i in enumerate(k)]  # fmt: skip
    return out


def chart(hand_name: str, slide_m: float, workers: int) -> None:
    """A hand's own chart from its impedance: per note the valve combination with a resonance
    nearest the note (the fewer valves of two within 5 c), from the second resonance up."""
    geo = lab.geo_for(hand_name, slide_m)
    rad = lab.rad_for(geo, HANDS[hand_name])
    lab.ready(geo, rad, workers=workers)
    peaks = resonances_of(geo, rad)
    for combo, pk in peaks.items():
        print(f"  {horn.keys_of(combo)}: {[round(x) for x, _z, _n in pk]}", flush=True)
    notes = {}
    for m in horn.NOTES:
        cands = sorted(
            (abs(horn.cents(fr, horn.hz(m))), len(combo), combo, fr, z, n)
            for combo, pk in peaks.items()
            for fr, z, n in pk
        )
        best = min((c for c in cands if c[0] < cands[0][0] + 5.0), key=lambda c: (c[1], c[0]))
        notes[m] = {
            "valves": list(best[2]),
            "resonance_hz": round(best[3], 1),
            "partial": best[5],
            "cents": round(horn.cents(best[3], horn.hz(m)), 1),
            "mohm": round(best[4], 1),
        }
        print(f"  {horn.name_of(m):4s}: {notes[m]}", flush=True)
    save(chart_file(hand_name).stem, {"slide_m": slide_m, "notes": notes})


def _cell(args):
    hand_name, slide_m, m, ry = args
    geo = lab.geo_for(hand_name, slide_m)
    rad = lab.rad_for(geo, HANDS[hand_name])
    bx = BREATH_X.get(hand_name, 1.0)
    fingers = fingers_of(hand_name)
    rows = [
        lab.held(
            m,
            ry,
            bx * b * lab.breath_mf_pa(m),
            seconds=1.0,
            geo=geo,
            rad=rad,
            bands=False,
            fingers=fingers,
        )  # fmt: skip
        for b in BREATHS
    ]
    return m, ry, rows


def pick(cells: list) -> dict:
    """``lip_soft.table``'s rule: the tension steady at the soft and the mf breath and closest
    to pitch at mf, its neighbours on the grid steady too (``secure``). Where no tension is
    steady at the soft breath (the horn's top: the soft note carries its lower octave), the
    rule is the mf breath's alone and the note says so (``soft_steady`` false)."""

    def holds(x) -> bool:
        return bool(ls.steady(x)) and abs(x["cents"]) < 60.0

    mf = [holds(r[1]) for _ry, r in cells]
    soft = [mf[k] and bool(ls.steady(r[0])) for k, (_ry, r) in enumerate(cells)]
    ok = soft if any(soft) else mf
    best = None
    for k, (ry, r) in enumerate(cells):
        if not ok[k]:
            continue
        secure = 0 < k < len(cells) - 1 and ok[k - 1] and ok[k + 1]
        cost = abs(r[1]["cents"]) + 0.5 * abs(r[0]["cents"]) + (0.0 if secure else 30.0)
        if best is None or cost < best[0]:
            best = (cost, ry, r, secure)
    if best is None:
        return {"ratio": None}
    _c, ry, r, secure = best
    return {
        "ratio": ry,
        "cents": r[1]["cents"],
        "cents_soft": r[0]["cents"],
        "cents_loud": r[2].get("cents"),
        "loud_steady": bool(ls.steady(r[2])),
        "soft_steady": any(soft),
        "secure": secure,
        "rad_db": [x.get("rad_db") for x in r],
    }


def table(hand_name: str, slide_m: float, workers: int, notes=horn.NOTES) -> dict:
    geo = lab.geo_for(hand_name, slide_m)
    lab.ready(geo, lab.rad_for(geo, HANDS[hand_name]), workers=workers)  # the bell, once
    jobs = [(hand_name, slide_m, m, ry) for m in notes for ry in RYS]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_cell, jobs, chunksize=2))
    out = {}
    for m in notes:
        cells = [(ry, r) for mm, ry, r in rows if mm == m]
        out[m] = pick(cells)
        out[m]["cells"] = [
            {"ratio": ry, "rows": [{k: v for k, v in x.items() if k != "out"} for x in r]}
            for ry, r in cells
        ]
        v = {k: w for k, w in out[m].items() if k != "cells"}
        print(f"  {horn.name_of(m):4s} (written {horn.name_of(m + 7):4s}): {v}", flush=True)
    return out


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def table_file(hand_name: str) -> Path:
    """A hand's tension table for the lips in use (the first lip's has no lip in its name)."""
    return OUT / f"table_{hand_name}{lab.lip_tag()}.json"


def ratios_of(hand_name: str) -> tuple[dict[int, float], float]:
    d = json.loads(table_file(hand_name).read_text(encoding="utf-8"))
    r = {int(m): v["ratio"] for m, v in d["notes"].items() if v["ratio"] is not None}
    return r, float(d["slide_m"])


def tongued(names, each_s: float, gap_s: float = 0.08, vel: float = 0.5, t0: float = 0.05):
    out, t = [], t0
    for n in names:
        out.append((horn.midi_of(n), t, each_s - gap_s, vel))
        t += each_s
    return out


def slurred(names, each_s: float, vel: float = 0.5, t0: float = 0.05, overlap_s: float = 0.03):
    out, t = [], t0
    for k, n in enumerate(names):
        last = k == len(names) - 1
        out.append((horn.midi_of(n), t, each_s + (0.0 if last else overlap_s), vel))
        t += each_s
    return out


# Invented phrases (concert pitch), each isolating one thing to hear.
_CALL = ("F3", "A#3", "D4", "F4", "D4", "A#3", "F3")
PHRASES = {
    # the open horn's own notes, tongued: is each a horn's note?
    "open_notes": tongued(("A#2", "F3", "A#3", "D4", "F4", "A#4"), 1.1),
    # a scale through the valves, tongued, and the octave under it
    "scale": tongued(
        (
            "A#3",
            "C4",
            "D4",
            "D#4",
            "F4",
            "G4",
            "A4",
            "A#4",
            "A4",
            "G4",
            "F4",
            "D#4",
            "D4",
            "C4",
            "A#3",
        ),
        0.42,
    ),  # fmt: skip
    "low_scale": tongued(
        (
            "A#2",
            "C3",
            "D3",
            "D#3",
            "F3",
            "G3",
            "A3",
            "A#3",
            "A3",
            "G3",
            "F3",
            "D#3",
            "D3",
            "C3",
            "A#2",
        ),
        0.45,
    ),  # fmt: skip
    # a call over the open notes, tongued, then three long notes louder
    "call": tongued(_CALL, 0.5, gap_s=0.05)
    + tongued(("F3", "A#3", "F4"), 0.9, t0=0.05 + 7 * 0.5 + 0.3, vel=0.7),
    # the same call slurred: the lips' move between partials
    "slur": slurred(_CALL, 0.55),
    # three dynamics on one note, in two registers
    "dynamics_a3": [
        (horn.midi_of("A#3"), 0.05, 1.3, 0.15),
        (horn.midi_of("A#3"), 1.6, 1.3, 0.5),
        (horn.midi_of("A#3"), 3.15, 1.3, 0.9),
    ],  # fmt: skip
    "dynamics_f4": [
        (horn.midi_of("F4"), 0.05, 1.3, 0.15),
        (horn.midi_of("F4"), 1.6, 1.3, 0.5),
        (horn.midi_of("F4"), 3.15, 1.3, 0.9),
    ],  # fmt: skip
}


def write(take: str, y96: np.ndarray, sub: str = "listen", out: Path | None = None) -> dict:
    """The take at 48 kHz and -20 LUFS, dry and in the plate (``<take>_plate.wav``), in this
    script's ``sub`` folder or in ``out``."""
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
    out = OUT / sub if out is None else out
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


def _listen_job(args):
    hand_name, phrase, nl = args
    ratios, slide_m = ratios_of(hand_name)
    geo = lab.geo_for(hand_name, slide_m)
    rad = lab.rad_for(geo, HANDS[hand_name])
    sim = lab.line(
        PHRASES[phrase], ratios, nl=nl, geo=geo, rad=rad, fingers=fingers_of(hand_name),
        breath_x=BREATH_X.get(hand_name, 1.0),
    )  # fmt: skip
    info = write(f"{phrase}_hand_{hand_name}", sim["radiated"])
    # each note's pitch and steadiness over its middle (the screen before the ear)
    rows = []
    for m, t, d, _v in PHRASES[phrase]:
        r = lab.measure(sim, m, t + 0.35 * d, t + 0.9 * d, bands=False)
        rows.append({"note": horn.name_of(m), "speaks": r.get("speaks"), "cents": r.get("cents"),
                     "cyc_sd_db": r.get("cyc_sd_db"), "alt_db": r.get("alt_db")})  # fmt: skip
    info["notes"] = rows
    return info


def listen(hands, phrases, nl: float, workers: int) -> None:
    for h in hands:  # each hand's bell, once, before the pool
        ratios, slide_m = ratios_of(h)
        geo = lab.geo_for(h, slide_m)
        lab.ready(geo, lab.rad_for(geo, HANDS[h]), workers=workers)
    jobs = [(h, p, nl) for h in hands for p in phrases]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        infos = list(ex.map(_listen_job, jobs))
    for info in infos:
        bad = [r for r in info["notes"] if not r["speaks"] or abs(r["cents"]) > 40
               or r["cyc_sd_db"] > 0.5 or r["alt_db"] > 0.5]  # fmt: skip
        print(f"{info['take']}: {info['seconds']} s, {len(info['notes'])} notes, "
              f"{len(bad)} flagged {bad}", flush=True)  # fmt: skip
    save("listen", infos)


CENTS_PER_M_PULL = 1200 / np.log(2) * 2.0 / 2.95  # a U slide on 2.95 m of tube: 1.17 c a mm


def band_middles(hand_name: str) -> dict[int, float]:
    """Per note, the played pitch (cents) at the middle of the band of tensions that holds
    the note at mf: where a player's lips sit when the horn is in tune."""
    d = json.loads(table_file(hand_name).read_text(encoding="utf-8"))
    out = {}
    for m, row in d["notes"].items():
        ok = [c["rows"][1]["cents"] for c in row["cells"]
              if ls.steady(c["rows"][1]) and abs(c["rows"][1]["cents"]) < 60.0]  # fmt: skip
        if ok:
            out[int(m)] = float(ok[len(ok) // 2])
    return out


def slide(hand_name: str) -> None:
    """The main slide a player would set: the pull that puts the band middles of the notes on
    resonances 4, 6 and 8 (the B flats and Fs a horn is tuned on, every valve combination) in
    tune in the mean. The 5th resonance's notes stay flat, as on any horn."""
    d = json.loads(table_file(hand_name).read_text(encoding="utf-8"))
    mid = band_middles(hand_name)
    c = np.array([v for m, v in mid.items() if horn.CHART[m][1] in (4, 6, 8)])
    pull = float(d["slide_m"]) + float(c.mean()) / CENTS_PER_M_PULL
    by = {}
    for m, v in mid.items():
        by.setdefault(horn.CHART[m][1], []).append(v)
    res = {
        "hand": hand_name,
        "table_slide_m": d["slide_m"],
        "notes": int(c.size),
        "cents_mean": round(float(c.mean()), 1),
        "cents_sd": round(float(c.std()), 1),
        "slide_m": round(float(pull), 4),
        "by_resonance": {n: round(float(np.mean(v)), 1) for n, v in sorted(by.items())},
    }
    print(res)
    save(f"slide_{hand_name}", res)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("table", "slide", "chart", "listen"))
    ap.add_argument("--hands", default="out")
    ap.add_argument("--phrases", default=",".join(PHRASES))
    ap.add_argument("--nl", type=float, default=1.0)
    ap.add_argument("--hand", choices=tuple(HANDS), default="normal")
    ap.add_argument("--slide", type=float, help="the main slide's pull, m (the lips' own)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--notes", default="")
    ap.add_argument("--lip", choices=sorted(lab.LIPS), help="the lips (horn_lab.LIPS)")
    a = ap.parse_args()
    lab.use_lip(a.lip)  # before any pool: the workers read it at import
    if a.slide is None:
        a.slide = lab.GEO.slide_m
    notes = tuple(horn.midi_of(n) for n in a.notes.split(",")) if a.notes else horn.NOTES
    if a.step == "table":
        tab = table(a.hand, a.slide, a.workers, notes)
        save(table_file(a.hand).stem,
             {"slide_m": a.slide, "rys": RYS, "breaths": BREATHS, "notes": tab})  # fmt: skip
        c = np.array([v["cents"] for v in tab.values() if v["ratio"] is not None])
        print(f"speaking {c.size} of {len(tab)}; cents mean {c.mean():+.1f}, sd {c.std():.1f}")
    elif a.step == "slide":
        slide(a.hand)
    elif a.step == "chart":
        chart(a.hand, a.slide, a.workers)
    else:
        listen(a.hands.split(","), a.phrases.split(","), a.nl, a.workers)


if __name__ == "__main__":
    main()
