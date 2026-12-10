"""VA6, the viola's pizzicato (docs/strings/VIOLA_PLAN.md "VA6 pizzicato"): the pluck against three
real violas, note by note, with one set of measures (the cello's: ``cello_pizz_phil.note_measure``,
``cello_pizz_click.measure``, ``cello_ring.partial_rates``).

- **phil**: the Philharmonia violist's 39 ``pizz-normal`` single notes (C3-C6, piano and
  fortissimo), his string unknown: ours on the player's own choice.
- **iowa96**, **iowa12**: both Iowa violas' plucks (pp / mf / ff), open and 2, 5, 9 semitones up
  each string (``viola_ring.NOTES``), ours on Iowa's string.

Per note: the pluck's colour (the first 100 ms from the envelope's peak in third octaves re the
250-1000 Hz bands), the click (6.3-8 kHz re 250-1000 Hz over 0-5 / 5-100 ms), the level 0.3 / 0.6 s
after the peak, each partial's decay rate (by octave band, open / stopped apart), and the pluck's
level: its 10 ms peak re the same player's bowed note at the same dynamic (his arco-normal; Iowa's
arco on the same string and note; ours rendered once per pitch and velocity and cached in
``bowed.json``: the pluck's knobs don't move it).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/viola_pizz.py
        [--set NAME=VALUE ...] [--pluck NAME=VALUE ...] [--refs phil iowa96 iowa12]
        [--workers 3] [--tag NAME]

``--set``: ``viola.PROFILE`` entries (``PIZZ_X_M``, ``PIZZ_FORCE``); ``--pluck``: ``viola.PLUCK``'s
fields (``slip_s``, ``width_m``, ``snap``); each set in every job of the pool.
-> reports/strings/viola/pizz/<tag>.json
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cello_pizz_click import measure as click_measure  # noqa: E402
from cello_pizz_phil import BANDS, note_measure  # noqa: E402
from cello_ring import OCTAVES, by_band, partial_rates  # noqa: E402

OUT = ROOT / "reports" / "strings" / "viola" / "pizz"
OPEN = (48, 55, 62, 69)
IOWA_NOTES = {s: tuple(m + o for o in (0, 2, 5, 9)) for s, m in enumerate(OPEN)}
VEL = {"pp": 0.2, "piano": 0.3, "mf": 0.5, "fortissimo": 0.9, "ff": 0.9}
T0, HOLD_S = 0.25, 1.0
# the bowed reference pitches: each string's open and a fifth up, on that string
BOWED = [(s, m + o) for s, m in enumerate(OPEN) for o in (0, 7)]
FS_REF = {"iowa96": 44100.0, "iowa12": 96000.0}


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _env_db(x: np.ndarray, fs: float) -> np.ndarray:
    h = max(int(0.01 * fs), 1)
    return 10 * np.log10(np.convolve(x * x, np.ones(h) / h, "same") + 1e-20)


def measure(x: np.ndarray, fs: float, a: float, b: float, f0: float) -> dict | None:
    """Every measure of the note plucked near ``a`` (heard until ``b``)."""
    r = note_measure(x, fs, a, b)
    if r is None:
        return None
    e = _env_db(x, fs)
    i0, i1 = max(int((a - 0.05) * fs), 0), min(int((a + 0.25) * fs), x.size)
    r["peak_db"] = round(float(e[i0:i1].max()), 2)
    c = click_measure(x, fs, a)
    if c:
        r["click_0_5_db"] = c["top_re_ref_0_5ms_db"]
        r["click_5_100_db"] = c["top_re_ref_5_100ms_db"]
    r["partials"] = partial_rates(x, fs, f0, a, b)
    return r


def _clean(v):
    if isinstance(v, float):
        return None if not math.isfinite(v) else v
    if isinstance(v, dict):
        return {k: _clean(w) for k, w in v.items()}
    if isinstance(v, list):
        return [_clean(w) for w in v]
    return v


# -------------------------------------------------------------- the references


def _rms_db(seg: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(np.asarray(seg, float) ** 2) + 1e-20))


def phil_notes() -> list[dict]:
    """His single plucks and, per dynamic, his bowed level (arco-normal, the same dynamic, the
    middle half of the 1-1.5 s notes, C3-C6)."""
    from tutti.strings.viola import reference as vr
    from tutti.strings.violin import philharmonia as ph

    rows = []
    for s in ph.samples("pizz-normal", instrument="viola"):
        x, fs = ph.load(s)
        x = x - x.mean()
        e = _env_db(x, fs)
        a = int(np.argmax(e)) / fs
        r = measure(x, fs, a, x.size / fs, _f0(s.midi))
        if r:
            rows.append({"src": "phil", "dyn": s.dynamic, "midi": s.midi, "string": None,
                         "open": None, **r})  # fmt: skip
    arco = {}
    for dyn, key in (("piano", "p"), ("fortissimo", "ff")):
        held = vr._phil_held(key)
        lv = [_rms_db(v) for (_s, m), v in held.items() if 48 <= m <= 84]
        arco[dyn] = float(np.median(lv)) if lv else None
    for r in rows:
        if arco.get(r["dyn"]) is not None:
            r["re_arco_db"] = round(r["peak_db"] - arco[r["dyn"]], 2)
    return rows


def iowa_notes(ref: str) -> list[dict]:
    """Iowa's plucks on the study's notes, each with its pluck's peak re the same note bowed on the
    same string at the same dynamic (the same session)."""
    from tutti.strings.viola import reference as vr

    fs = FS_REF[ref]
    rows = []
    for dyn in vr.DYNAMICS:
        held = vr.held_notes(ref, dyn)
        for (s, m), x in vr.pizz_notes(ref, dyn).items():
            if m not in IOWA_NOTES[s]:
                continue
            x = np.asarray(x, float)
            e = _env_db(x, fs)
            a = int(np.argmax(e[: int(0.3 * fs)])) / fs
            r = measure(x, fs, a, x.size / fs, _f0(m))
            if r is None:
                continue
            if (s, m) in held:
                r["re_arco_db"] = round(r["peak_db"] - _rms_db(held[(s, m)]), 2)
            rows.append({"src": ref, "dyn": dyn, "midi": m, "string": s, "open": m == OPEN[s], **r})
    return rows


# -------------------------------------------------------------- the model


def _setup(sets: list[str], pluck: list[str]) -> None:
    """The study's settings, in every job (a pool's worker keeps a module's state)."""
    from dataclasses import replace

    from tutti.strings.viola import viola as va

    for kv in sets:
        k, v = kv.split("=", 1)
        if k == "LOSSES_JSON":  # a candidate string loss file (``viola.t60_points`` reads it)
            va.LOSSES_JSON = Path(v)
            continue
        va.PROFILE[k] = ast.literal_eval(v)
    if pluck:
        va.PLUCK = replace(va.PLUCK, **{k: float(v) for k, v in (kv.split("=", 1) for kv in pluck)})


def _pluck_job(job: tuple) -> dict:
    src, dyn, string, midi, sets, pluck = job
    _setup(sets, pluck)
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    ev = [Event(T0, midi, True, VEL[dyn]), Event(T0 + HOLD_S, midi, False)]
    kw = {} if string is None else {"only_string": string}
    ctl = va.perform(ev, T0 + HOLD_S + 0.05, seed=7, pizz=[(0.0, T0 + HOLD_S + 1.0)], **kw)
    out = va.simulate(ctl)
    fs = en.FS_SIM
    x = np.asarray(out["radiated"], float)
    r = measure(x, fs, T0, T0 + HOLD_S, _f0(midi)) or {}
    s_used = int(np.max(ctl.pluck_string[:, 0])) if ctl.pluck_string is not None else string
    open_ = midi == OPEN[s_used] if s_used is not None and s_used >= 0 else None
    return {"src": src, "dyn": dyn, "midi": midi, "string": s_used, "open": open_, **r}


def _bowed_job(job: tuple) -> dict:
    string, midi, vel = job
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    t0, hold = 0.1, 1.2
    ev = [Event(t0, midi, True, vel), Event(t0 + hold, midi, False)]
    ctl = va.perform(ev, t0 + hold + 0.1, seed=7, only_string=string)
    out = va.simulate(ctl)
    fs = en.FS_SIM
    x = np.asarray(out["radiated"], float)
    held = x[int((t0 + 0.5) * fs) : int((t0 + 1.1) * fs)]
    return {"string": string, "midi": midi, "vel": vel, "rms_db": round(_rms_db(held), 2)}


def bowed_levels(workers: int) -> dict:
    """Our bowed level per (string, midi, velocity), rendered once (the pluck's knobs don't move
    it; delete ``bowed.json`` after a change to the bowed tone)."""
    path = OUT / "bowed.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    vels = sorted(set(VEL.values()))
    jobs = [(s, m, v) for s, m in BOWED for v in vels]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_bowed_job, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"rows": rows}
    path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    return res


def _our_arco_db(bowed: dict, vel: float) -> float:
    """Our bowed level at a velocity: the median over the reference pitches (as his arco's median
    over his notes)."""
    v = [r["rms_db"] for r in bowed["rows"] if abs(r["vel"] - vel) < 1e-9]
    return float(np.median(v))


def _our_arco_note_db(bowed: dict, string: int, midi: int, vel: float) -> float:
    """Our bowed level at a velocity on ``string``, interpolated over its two reference pitches."""
    rs = sorted(
        (r for r in bowed["rows"] if r["string"] == string and abs(r["vel"] - vel) < 1e-9),
        key=lambda r: r["midi"],
    )
    return float(np.interp(midi, [r["midi"] for r in rs], [r["rms_db"] for r in rs]))


# -------------------------------------------------------------- the comparison


def compare(ref: list[dict], ours: list[dict]) -> dict:
    """Ours minus the reference, note by note (matched on source, dynamic, midi), medians."""
    key = {(r["src"], r["dyn"], r["midi"], r["string"]): r for r in ref}
    pairs = [
        (key.get((o["src"], o["dyn"], o["midi"], o["string"] if o["src"] != "phil" else None)), o)
        for o in ours
    ]
    pairs = [(h, o) for h, o in pairs if h and o.get("bands_db")]
    if not pairs:
        return {}
    d = np.array([np.array(o["bands_db"]) - np.array(h["bands_db"]) for h, o in pairs])
    med = np.median(d, axis=0)
    hi = [i for i, c in enumerate(BANDS) if c >= 630]
    out = {
        "notes": len(pairs),
        "bands_diff_db": [round(float(v), 1) for v in med],
        "shape_rms_db": round(float(np.sqrt(np.mean(med[hi] ** 2))), 2),
        "top_diff_db": round(float(np.mean(med[[i for i, c in enumerate(BANDS) if c >= 2500]])), 1),
    }
    for k in ("at_0.3_db", "at_0.6_db", "click_0_5_db", "click_5_100_db", "re_arco_db"):
        v = [o[k] - h[k] for h, o in pairs if o.get(k) is not None and h.get(k) is not None]
        out[k.replace("_db", "_diff_db")] = round(float(np.median(v)), 1) if v else None
        refv = [h[k] for h, _o in pairs if h.get(k) is not None]
        out["ref_" + k] = round(float(np.median(refv)), 1) if refv else None
    return out


def decays(rows: list[dict]) -> dict:
    out = {}
    for lab, open_ in (("open", True), ("stopped", False), ("all", None)):
        out[lab] = {str(c): v for c, v in by_band(rows, open_=open_).items()}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--pluck", nargs="*", default=[])
    ap.add_argument("--refs", nargs="*", default=["phil", "iowa96", "iowa12"])
    ap.add_argument("--dyns", nargs="*", default=None, help="only these dynamics")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--tag", default="defaults")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ref_path = OUT / "refs.json"
    if ref_path.exists():
        refs = json.loads(ref_path.read_text(encoding="utf-8"))
    else:
        refs = {
            "phil": phil_notes(),
            "iowa96": iowa_notes("iowa96"),
            "iowa12": iowa_notes("iowa12"),
        }
        ref_path.write_text(
            json.dumps(_clean(refs), indent=1) + "\n", encoding="utf-8", newline="\n"
        )
    bowed = bowed_levels(a.workers)
    # one render per (dynamic, string, note): the two Iowas share their notes
    want: dict[tuple, list[str]] = {}
    for src in a.refs:
        for r in refs[src]:
            if a.dyns and r["dyn"] not in a.dyns:
                continue
            k = (r["dyn"], r["string"], r["midi"])
            if src not in want.setdefault(k, []):
                want[k].append(src)
    jobs = [(srcs[0], d, s, m, a.set, a.pluck) for (d, s, m), srcs in want.items()]
    print(f"{len(jobs)} plucks on {a.workers} workers", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        rendered = list(ex.map(_pluck_job, jobs))
    ours = []
    for (k, srcs), o in zip(want.items(), rendered, strict=True):
        for src in srcs:
            ours.append({**o, "src": src, "string": o["string"] if src == "phil" else k[1]})
    for o in ours:
        if "peak_db" not in o:
            continue
        vel = VEL[o["dyn"]]
        if o["src"] == "phil":
            o["re_arco_db"] = round(o["peak_db"] - _our_arco_db(bowed, vel), 2)
        elif o["string"] is not None:
            o["re_arco_db"] = round(
                o["peak_db"] - _our_arco_note_db(bowed, o["string"], o["midi"], vel), 2
            )
    res = {"set": a.set, "pluck": a.pluck, "bands_hz": list(BANDS), "octaves": list(OCTAVES)}
    for src in a.refs:
        mine = [o for o in ours if o["src"] == src]
        for dyn in sorted({o["dyn"] for o in mine}):
            c = compare(refs[src], [o for o in mine if o["dyn"] == dyn])
            res[f"{src}_{dyn}"] = c
            print(
                src,
                dyn,
                json.dumps({k: v for k, v in c.items() if k != "bands_diff_db"}),
                flush=True,
            )
        res[f"{src}_decay_ref"] = decays([r for r in refs[src] if not a.dyns or r["dyn"] in a.dyns])
        res[f"{src}_decay_ours"] = decays(mine)
        print(src, "decay dB/s by octave, ref / ours:", flush=True)
        for lab in ("open", "stopped", "all"):
            rr, oo = res[f"{src}_decay_ref"][lab], res[f"{src}_decay_ours"][lab]
            cells = []
            for c in OCTAVES:
                a_, b_ = rr.get(str(c), ["-"])[0], oo.get(str(c), ["-"])[0]
                cells.append(f" {c}:{a_}/{b_}")
            print(f"  {lab:8s}" + "".join(cells), flush=True)
    res["ours"] = ours
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(_clean(res), indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
