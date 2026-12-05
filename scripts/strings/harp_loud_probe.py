"""The loud window (``tutti/strings/harp/loud.py``) on whole notes, against the references: each
string at p and f rendered with the window (the coupled harp, the listening microphone, as
``harp_reference_render.py``), analysed by ``analysis.analyse`` as the atlas analyses the
references, and compared with TU Berlin (ff / pp, microphone 2) and RWC (F / P): partials 1-3's
levels per time slice re 0-50 ms, and the glide.

Renders: cache/harp/loud/<tag>/{label}_{dyn}.npy (resumable). Out:
reports/strings/harp/loud/probe_<tag>.json.

    python scripts/strings/harp_loud_probe.py --c-d 1.5 [--tag cd1.5] [strings...]
        (~45 s a note on an idle machine)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import analysis as an  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import loud as hl  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_atlas as at  # noqa: E402
import harp_reference_render as rr  # noqa: E402
import harp_reference_reverse as rv  # noqa: E402

CACHE = REPO / "cache" / "harp" / "loud"
OUT = REPO / "reports" / "strings" / "harp" / "loud"
FS = 48_000.0
STRINGS = ("3", "10", "17", "25", "31", "40")
REAL = {"f": (("tub_front", "ff"), ("rwc", "F")), "p": (("tub_front", "pp"), ("rwc", "P"))}


def render(label: str, dyn: str, loud: hl.Loud | None) -> np.ndarray:
    sec = rr.seconds_for(label)
    perf = hc.perform([hc.FingerAt(rr.PRE_S, label, hf.DYNAMICS[dyn])], sec + rr.PRE_S, loud=loud)
    y = hc.sound(perf).astype(np.float32)
    r = perf.rings[0][2] if perf.rings else None
    return y, r


def features(x: np.ndarray, label: str) -> dict:
    s = next(e for e in at.STRINGS if e["label"] == label)
    note = an.analyse(x.astype(float), FS, s["f_hz"])
    return summary(at.trim(note.to_dict()))


def summary(note: dict) -> dict:
    out = {"glide_cents": note.get("glide_cents")}
    for p in note["partials"]:
        if p["n"] <= 3 and p["slices_db"][0] is not None:
            s0 = p["slices_db"][0]
            out[str(p["n"])] = [None if v is None else round(v - s0, 1) for v in p["slices_db"]]
            if p["n"] == 1:
                out["onset_db_1"] = p["onset_db"]
    return out


def real(label: str, dyn: str) -> dict:
    res = {}
    for src, d in REAL[dyn]:
        for e in rv.load(src):
            if e["dyn"] == d and e["string"] == label:
                res[f"{src} {d}"] = summary(e["note"])
    for e in rv.load("model"):
        if e["dyn"] == dyn and e["string"] == label:
            res["model (linear)"] = summary(e["note"])
    return res


def registers(tag: str) -> dict:
    """Per register, the medians over its strings: partial 1's slices and the glide, for the loud
    window, the linear model and the references (from probe_<tag>.json)."""
    d = json.loads((OUT / f"probe_{tag}.json").read_text(encoding="utf-8"))["notes"]
    out = {}
    for dyn in ("p", "f"):
        keys = ["loud", "model (linear)"] + [f"{s} {x}" for s, x in REAL[dyn]]
        for reg, *_ in rv.REGISTERS:
            row = {}
            for k in keys:
                sl, gl = [], []
                for name, e in d.items():
                    lab, dy = name.split()
                    if dy != dyn or rv.register_of(rv.LABELS.index(lab)) != reg or k not in e:
                        continue
                    if e[k].get("1"):
                        sl.append([np.nan if v is None else v for v in e[k]["1"]])
                    if e[k].get("glide_cents") is not None:
                        gl.append(e[k]["glide_cents"])
                med = np.nanmedian(np.array(sl, dtype=float), axis=0) if len(sl) >= 2 else None
                row[k] = {
                    "slices_1": None if med is None else [round(float(v), 1) for v in med],
                    "glide_cents": round(float(np.median(gl)), 1) if len(gl) >= 2 else None,
                    "n": len(sl),
                }
            out[f"{reg} {dyn}"] = row
    (OUT / f"registers_{tag}.json").write_text(
        json.dumps(out, indent=1), encoding="utf-8", newline="\n"
    )
    for name, row in out.items():
        print(name)
        for k, v in row.items():
            s = v["slices_1"]
            print(
                f"   {k:16s} p1 {None if s is None else s[1:6]}  glide {v['glide_cents']}"
                f"  (n {v['n']})"
            )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("strings", nargs="*")
    ap.add_argument("--registers", action="store_true", help="summarize probe_<tag>.json only")
    ap.add_argument("--c-d", type=float, default=hl.Loud().c_d)
    ap.add_argument("--no-tension", action="store_true")
    ap.add_argument("--tag", default=None)
    a = ap.parse_args()
    loud = hl.Loud(c_d=a.c_d, tension_modulation=not a.no_tension)
    tag = a.tag or f"cd{a.c_d:g}" + ("_notm" if a.no_tension else "")
    if a.registers:
        registers(tag)
        return
    cache = CACHE / tag
    cache.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"loud": loud.__dict__, "notes": {}}
    for label in a.strings or STRINGS:
        for dyn in ("p", "f"):
            p = cache / f"{label}_{dyn}.npy"
            info = {}
            if p.is_file():
                y = np.load(p)
            else:
                t0 = time.time()
                y, r = render(label, dyn, loud)
                np.save(p, y)
                info = {
                    "window_s": r.seconds,
                    "drag_share_0": float(r.drag_share[0]),
                    "glide_at_release_cents": float(1200 * np.log2(1 + r.tension_rise[0] / 2)),
                    "wall_s": round(time.time() - t0, 1),
                }
            f = features(y, label)
            res["notes"][f"{label} {dyn}"] = {"loud": f, "window": info, **real(label, dyn)}
            print(f"string {label} {dyn} {info}")
            rows = {"loud": f, **real(label, dyn)}
            for k, v in rows.items():
                g = v.get("glide_cents")
                print(
                    f"   {k:16s} p1 {v.get('1', [None] * 6)[1:6]}  glide "
                    f"{'-' if g is None else f'{g:+.1f}'}"
                )
    (OUT / f"probe_{tag}.json").write_text(
        json.dumps(res, indent=1), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
