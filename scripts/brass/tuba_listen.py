"""The tuba's T4 (docs/brass/TUBA_PLAN.md "T4"): the listening point.

    uv run python scripts/brass/tuba_listen.py points --table tuba_slide   # every note x point

``points``: every note of a T3 table played once at mf at its pick (the table's slide and lip),
the flow out of the bell's cut heard at each of the bell's points (``tuba_radiation.POINTS``: on
the axis at 1 m, Iowa's 1.52 m on the axis, 45 / 90 / 135 deg off it at 1 m, the sound power as
one signal), each against TinySOL's and Iowa's tubist at mf, read by ``tuba_lab.tone`` on every
file alike (the players' held part, ours over the note's second half): the first eight
harmonics' rms (each re its strongest), the 1.5-4 / 4-8 kHz bands re the whole, the fundamental
under the strongest. Iowa's microphone stood 5 feet (1.52 m) from a bell pointing up, at an angle
its page does not give; TinySOL's setup is not published with the set.

-> reports/brass/tuba2/t4/points_<table>.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import tuba_notes as tn  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_radiation as tr  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t4"
POINTS = ("axis_1m", "iowa", "off_45", "side_90", "front_135", "power")
N_H = 8
_PL: dict = {}


def _table(name: str) -> dict:
    return json.loads((tn.OUT / f"table_{name}.json").read_text(encoding="utf-8"))


def _prepared(slide_m: float):
    tube, horn, rad = tn.played(slide_m)
    for p in POINTS:
        tr.prepare(horn, replace(rad, point=p))
    return tube, horn, rad


def _read(x: np.ndarray, fs: float, midi: int) -> dict | None:
    """A file's tone at its own pitch (``pitch_hz``; None if it and the comb disagree)."""
    chk = lab.pitch_check(x, fs, midi)
    if not chk.get("agree"):
        return None
    f0 = hz(midi) * 2 ** (chk["yin_c"] / 1200)
    t = lab.tone(x, fs, f0)
    return {"h_db": [round(float(v), 1) for v in t.harmonics_db[:N_H]],
            "bands_db": [round(float(v), 1) for v in t.bands_db],
            "h1_under_db": round(lab.h1_under_db(t), 1)}  # fmt: skip


def players() -> dict:
    """TinySOL's and Iowa's mf notes read alike, by note name."""
    if not _PL:
        io = lab.iowa("mf")
        for m in tuba.NOTES:
            row = {}
            ts = lab.tinysol(m, "mf")
            if ts is not None:
                row["tinysol"] = _read(*ts, m)
            if m in io:
                row["iowa"] = _read(*io[m], m)
            _PL[tuba.name_of(m)] = {k: v for k, v in row.items() if v}
    return _PL


def _note(args):
    table_name, name = args
    d = _table(table_name)
    row = d["notes"][name]
    slide_m = float(d.get("slide_m", 0.0))
    tube, horn, rad = _prepared(slide_m)
    m = tuba.midi_of(name)
    r = lab.held(m, row["ratio"], lab.breath_mf_pa(m), seconds=tn.SECONDS, geo=tube,
                 lip=tn.LIPS[d["lip"]], radiation=rad, keep=True)  # fmt: skip
    sim = r.pop("out")
    f0 = hz(m) * 2 ** (r["cents"] / 1200)
    a = int(0.5 * tn.SECONDS * FS_SIM)
    out = {"ratio": row["ratio"], "cents": r["cents"]}
    for p in POINTS:
        y = tr.heard(horn, sim, replace(rad, point=p))[a:]
        t = lab.tone(y, FS_SIM, f0)
        out[p] = {"h_db": [round(float(v), 1) for v in t.harmonics_db[:N_H]],
                  "bands_db": [round(float(v), 1) for v in t.bands_db],
                  "h1_under_db": round(lab.h1_under_db(t), 1)}  # fmt: skip
    return name, out


def _rms(a, b) -> float:
    return float(np.sqrt(np.mean((np.array(a) - np.array(b)) ** 2)))


def points(table_name: str, workers: int) -> dict:
    d = _table(table_name)
    names = [n for n, r in d["notes"].items() if r.get("ratio") is not None]
    _prepared(float(d.get("slide_m", 0.0)))  # every point's load fitted once before the pool
    pl = players()
    with ProcessPoolExecutor(workers) as ex:
        ours = dict(ex.map(_note, [(table_name, n) for n in names]))
    regs = {"low": ("D#1", "B1"), "mid": ("C2", "B2"), "top": ("C3", "D4")}

    def reg(n):
        m = tuba.midi_of(n)
        return next(k for k, (lo, hi) in regs.items()
                    if tuba.midi_of(lo) <= m <= tuba.midi_of(hi))  # fmt: skip

    summary = {}
    for who in ("tinysol", "iowa"):
        for p in POINTS:
            per = {k: {"h_rms": [], "b15_4k": [], "b4_8k": [], "h1": []} for k in regs}
            for n in names:
                ref = pl.get(n, {}).get(who)
                if not ref:
                    continue
                o = ours[n][p]
                g = per[reg(n)]
                g["h_rms"].append(_rms(o["h_db"], ref["h_db"]))
                g["b15_4k"].append(o["bands_db"][1] - ref["bands_db"][1])
                g["b4_8k"].append(o["bands_db"][2] - ref["bands_db"][2])
                g["h1"].append(ref["h1_under_db"] - o["h1_under_db"])  # + ours stronger
            summary.setdefault(who, {})[p] = {
                k: {"notes": len(v["h_rms"]),
                    **{f"{q}_median": round(float(np.median(v[q])), 1) for q in v if v[q]}}
                for k, v in per.items()
            }  # fmt: skip
    for who, s in summary.items():
        print(f"\n{who} (ours - theirs: harmonics 1-8 rms; bands 1.5-4 / 4-8 kHz; h1 + = stronger)")
        for p, g in s.items():
            cells = "  ".join(
                f"{k}: {v.get('h_rms_median', '-')} / {v.get('b15_4k_median', '-')} / "
                f"{v.get('b4_8k_median', '-')} / {v.get('h1_median', '-')}"
                for k, v in g.items()
            )
            print(f"  {p:10s} {cells}")
    res = {"table": table_name, "slide_m": d.get("slide_m", 0.0), "summary": summary,
           "players": pl, "ours": ours}  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"points_{table_name}.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path}")
    return res


# --- the first listening set ----------------------------------------------------------------------


def breath_pa(midi: int, vel: float) -> float:
    """The breath for a key velocity: ``tuba_lab.breath_mf_pa`` (provisional) at 0.5, half of it
    at 0, twice at 1 (``horn_lab.breath_pa``'s design)."""
    return lab.breath_mf_pa(midi) * 0.5 * 4.0 ** min(max(vel, 0.0), 1.0)


def line(notes, table_name: str, nl: float = 1.0, seed: int = 1) -> tuple:
    """``horn_lab.line`` for the tuba: (concert midi, start s, length s, velocity) played by
    ``brass.perform``'s player (pistons, the lips' glide at a slur, the tongue) inside
    ``tuba.engine`` with ``breath_pa``, each note's tension the table's pick. Returns (the
    simulation's outputs, the horn, its radiation)."""
    from tutti.brass import brass, lips

    d = _table(table_name)
    ratios = {r["midi"]: r["ratio"] for r in d["notes"].values() if r.get("ratio") is not None}
    tube, horn, rad = tn.played(float(d.get("slide_m", 0.0)))
    events = []
    for m, t, dur, v in notes:
        events += [brass.Event(t, m, True, v), brass.Event(t + dur, m, False)]
    seconds = max(t + dur for _m, t, dur, _v in notes) + 0.8

    def chart_note(m: int):
        v = lab.valves_of(m)
        return None if v is None or m not in ratios else (v, ratios[m] * hz(m))

    chart = brass.Chart(tuba.N_VALVES, chart_note, "tuba")
    with tuba.engine(breath_pa=breath_pa):
        ctl = brass.perform(chart, events, seconds, seed=seed)
        sim = lips.simulate(horn, ctl, tn.LIPS[d["lip"]], None, nl=nl, radiation=rad)
    return sim, horn, rad


def tongued(names, each_s: float, gap_s: float = 0.08, vel: float = 0.5, t0: float = 0.1):
    out, t = [], t0
    for n in names:
        out.append((tuba.midi_of(n), t, each_s - gap_s, vel))
        t += each_s
    return out


def slurred(names, each_s: float, vel: float = 0.5, t0: float = 0.1, overlap_s: float = 0.03):
    out, t = [], t0
    for k, n in enumerate(names):
        last = k == len(names) - 1
        out.append((tuba.midi_of(n), t, each_s + (0.0 if last else overlap_s), vel))
        t += each_s
    return out


# Invented phrases (concert pitch, the B flat tuba), each isolating one thing, all at mf.
_CALL = ("A#1", "F2", "A#2", "D3", "F3", "D3", "A#2", "F2")
PHRASES = {
    # a B flat scale through the valves over two octaves, tongued, up and back
    "scale": tongued(("A#1", "C2", "D2", "D#2", "F2", "G2", "A2", "A#2", "C3", "D3", "D#3", "F3",
                      "G3", "A3", "A#3", "F3", "D3", "A#2", "F2", "D2", "A#1"), 0.5),
    # the bottom held: the low notes' weight and their fundamental
    "low_line": tongued(("F2", "C2", "A#1", "G1", "F1"), 1.6, gap_s=0.15),
    # a call over the open notes, tongued, then the bottom of it long
    "call": tongued(_CALL, 0.42, gap_s=0.06) + tongued(("A#1",), 2.0, t0=0.1 + 8 * 0.42 + 0.2),
    # the same call slurred: the lips' move between partials
    "slur": slurred(_CALL, 0.5),
}  # fmt: skip
LISTEN_POINTS = ("power", "side_90")  # the sound power (the horn's) and a microphone beside it


def _listen_job(args):
    import horn_notes as hn

    table_name, phrase, nl = args
    notes = PHRASES[phrase]
    sim, horn, rad = line(notes, table_name, nl)
    infos = []
    for p in LISTEN_POINTS if phrase == "scale" else LISTEN_POINTS[:1]:
        rp = replace(rad, point=p)
        tr.prepare(horn, rp)
        y = tr.heard(horn, sim, rp)
        info = hn.write(f"{phrase}_{p}", y, out=OUT / "listen")
        infos.append(info)
    rows = []
    for m, t, dur, _v in notes:
        r = lab.measure(sim, m, t + 0.35 * dur, t + 0.9 * dur, bands=False)
        rows.append({"note": tuba.name_of(m), "speaks": r.get("speaks"), "cents": r.get("cents"),
                     "cyc_sd_db": r.get("cyc_sd_db"), "alt_db": r.get("alt_db")})  # fmt: skip
    return {"phrase": phrase, "files": infos, "notes": rows}


def reference(table_name: str) -> None:
    """TinySOL's tubist's own mf notes laid out as each phrase (each note its own file's held
    part, cut to the phrase's length with 20 ms fades): ``reference/<phrase>_tinysol.wav``."""
    import horn_notes as hn

    from tutti.core import common

    fs_out = 96000.0
    for phrase, notes in PHRASES.items():
        end = max(t + d for _m, t, d, _v in notes) + 0.8
        y = np.zeros(int(end * fs_out))
        for m, t, d, _v in notes:
            r = lab.tinysol(m, "mf")
            if r is None:
                continue
            x, fs = r
            from scipy import signal

            x = signal.resample_poly(x, int(fs_out), int(fs))
            k = min(x.size, int(d * fs_out))
            seg = x[:k].copy()
            fade = int(0.02 * fs_out)
            seg[:fade] *= np.linspace(0, 1, fade)
            seg[-fade:] *= np.linspace(1, 0, fade)
            a = int(t * fs_out)
            y[a : a + k] += seg
        hn.write(f"{phrase}_tinysol", y, out=OUT / "reference")
    print(f"-> {OUT / 'reference'} ({common.FS} Hz)")


def listen(table_name: str, nl: float, workers: int) -> None:
    d = _table(table_name)
    _prepared(float(d.get("slide_m", 0.0)))
    jobs = [(table_name, p, nl) for p in PHRASES]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        infos = list(ex.map(_listen_job, jobs))
    for info in infos:
        bad = [r for r in info["notes"] if not r["speaks"] or abs(r["cents"]) > 25
               or r["cyc_sd_db"] > 0.5 or r["alt_db"] > 0.5]  # fmt: skip
        print(f"{info['phrase']}: {len(info['notes'])} notes, {len(bad)} flagged {bad}")
    path = OUT / "listen" / "listen.json"
    path.write_text(json.dumps({"table": table_name, "nl": nl, "takes": infos}, indent=1),
                    encoding="utf-8", newline="\n")  # fmt: skip
    print(f"-> {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("points", "listen", "reference"))
    ap.add_argument("--table", default="tuba_slide")
    ap.add_argument("--nl", type=float, default=1.0, help="the bore's steepening (listen)")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.cmd == "points":
        points(a.table, a.workers)
    elif a.cmd == "listen":
        listen(a.table, a.nl, a.workers)
    else:
        reference(a.table)


if __name__ == "__main__":
    main()
