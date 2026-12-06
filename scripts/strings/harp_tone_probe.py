"""The tone's authority probes and candidates (reports/strings/harp/tone/README.md): one note at a
time, a variant of the model (an in-memory change to the config, the finger or the output), read
by the reference analyser as ``harp_timbre.py`` reads the references, against the same string's
TU Berlin (anechoic, microphone 2), RWC and VCSL notes.

A variant is a name in ``VARIANTS``. Each render runs in its own process (the config is patched
in memory before the first build; the caches key on nothing else), with OPENBLAS_NUM_THREADS=2
like the reference renders, so a variant's render compares with every other.

    python scripts/strings/harp_tone_probe.py render VARIANT LABEL:DYN ... [--seconds S]
    python scripts/strings/harp_tone_probe.py measure OUT_NAME VARIANT,VARIANT,... LABEL:DYN ...

Renders: cache/harp/tone_probe/<variant>/<label>_<dyn>_<seconds>s.npy (resumable). Measures:
reports/strings/harp/tone2/probes/<OUT_NAME>.json, and a table on stdout (tone/ holds the last
pass).
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import dataclasses  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections.abc import Callable  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import analysis as an  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_atlas as at  # noqa: E402
import harp_reference_render as rr  # noqa: E402
import harp_reference_reverse as rv  # noqa: E402
import harp_timbre as tb  # noqa: E402

CACHE = REPO / "cache" / "harp" / "tone_probe"
OUT = REPO / "reports" / "strings" / "harp" / "tone2" / "probes"
FS = 48_000.0
REAL = {
    "f": (("tub_front", "ff"), ("rwc", "F"), ("vcsl", "f")),
    "mf": (("rwc", "M"), ("vcsl", "mf")),
    "p": (("tub_front", "pp"), ("rwc", "P"), ("vcsl", "mf")),
}


# --- the variants -------------------------------------------------------------------------------


def _strings(material: str | tuple, **scale: float) -> Callable[[], None]:
    """Scale config fields of every string of ``material`` (in memory)."""
    mats = (material,) if isinstance(material, str) else material

    def patch() -> None:
        for s in hs.load()["strings"]:
            if s["material"] in mats:
                for k, v in scale.items():
                    s[k] = s[k] * v

    return patch


def _set_strings(material: str, **value: float) -> Callable[[], None]:
    """Set config fields of every string of ``material`` (in memory)."""

    def patch() -> None:
        for s in hs.load()["strings"]:
            if s["material"] == material:
                s.update(value)

    return patch


def _labels(labels: tuple, **scale: float) -> Callable[[], None]:
    def patch() -> None:
        for s in hs.load()["strings"]:
            if s["label"] in labels:
                for k, v in scale.items():
                    s[k] = s[k] * v

    return patch


def _body(**scale: float) -> Callable[[], None]:
    def patch() -> None:
        fr = hs.load()["body"]["free"]
        for k, v in scale.items():
            fr[k] = fr[k] * v

    return patch


def _both(*patches: Callable[[], None]) -> Callable[[], None]:
    def patch() -> None:
        for p in patches:
            p()

    return patch


def _air_law(scale: Callable[[float], float]) -> Callable[[], None]:
    """Every string's air loss times ``scale(d_mm)`` against the model's law (W&LA 2019 Eq. 11
    as printed, times their empirical (d_mm + 0.2)), patched into ``strings.HarpString``."""
    import math

    def patch() -> None:
        def loss_factor(self, f_hz, n, air):
            f = np.asarray(f_hz, dtype=float)
            m = (self.diameter_m / 4.0) * np.sqrt(
                2.0 * math.pi * f / air["kinematic_viscosity_m2_s"]
            )
            d_mm = 1e3 * self.diameter_m
            eta_air = (
                (air["density_kg_m3"] / self.density_kg_m3)
                * (2.0 * math.sqrt(2.0) * m + 1.0)
                / (m * m)
                * (d_mm + 0.2)
                * scale(d_mm)
            )
            k = np.asarray(n, dtype=float) * math.pi / self.length_m
            lam = self.ei * k**2 / (self.tension_n + self.ei * k**2)
            return eta_air + lam * self.eta_e

        hs.HarpString.loss_factor = loss_factor

    return patch


def slide_for(grip_n: float) -> float:
    """The depth pass's mapping (finger.DYNAMICS): 0.4 mm at 2 N plus 0.133 mm a newton."""
    return 0.4e-3 + 0.133e-3 * (grip_n - 2.0)


@dataclass(frozen=True)
class Variant:
    what: str
    patch: Callable[[], None] | None = None
    axial: bool = True
    rad: str | None = None
    gesture: dict = field(default_factory=dict)  # dyn -> Gesture fields (or "*": every dyn)
    tip_mm: dict = field(default_factory=dict)  # dyn -> the fingertip's end (or "*")


VARIANTS = {
    "model": Variant(
        "the model as it is (2026-12-05 tone2: the axial force continuous through the release,"
        " the gut at 6 GPa, the end growing with the press, the low middle at 0.25; and the loud"
        " window's end without its click; 2026-12-06: the end p 1 / mf 1.5 / f 2 mm from string"
        " 28 down)"
    ),
    "pre_click": Variant(
        "the model at 807f6b7, before the loud window's end lost its click (rendered there, never"
        " here: cache/harp/tone_probe/pre_click)"
    ),
    "old": Variant(
        "the default before tone2 (9bec01e: the axial step at the release, the gut at Tab. 7.1's"
        " E, the 5 mm end, the low middle at 0.45); rendered in a worktree at 9bec01e, never here"
    ),
    # --- the wound strings' brightness
    "axial_off": Variant("the axial force left out (no phantoms, no 2f stretch)", axial=False),
    "wound_eta_x10": Variant(
        "the wound strings' eta_E x 10 (0.02: Woodhouse & Lynch-Aird 2019's polymers 0.02-0.04;"
        " the config's 2e-3 is a guess)",
        _strings("wound", eta_e=10.0),
    ),
    "wound_eta_x50": Variant("the wound strings' eta_E x 50 (0.1)", _strings("wound", eta_e=50.0)),
    "body_loss_x3": Variant("the body's extra loss x 3 (0.039 -> 0.117)", _body(extra_loss=3.0)),
    "rad_free": Variant("the free-field radiation patches instead of the box", rad="free"),
    "pos_0.25": Variant("plucked at 0.25 of L", gesture={"*": {"position": 0.25}}),
    "pos_0.49": Variant("plucked at 0.49 of L", gesture={"*": {"position": 0.49}}),
    # --- the comb's nulls (tone3: the exact positions null whole partials: 0.25 -> 4, 8; 0.43 -> 7;
    # 0.47 -> 2 nearly), each off its null inside the references' combs
    "pos_0.22": Variant("plucked at 0.22 of L", gesture={"*": {"position": 0.22}}),
    "pos_0.28": Variant("plucked at 0.28 of L", gesture={"*": {"position": 0.28}}),
    "pos_0.40": Variant("plucked at 0.40 of L", gesture={"*": {"position": 0.40}}),
    "pos_0.42": Variant("plucked at 0.42 of L", gesture={"*": {"position": 0.42}}),
    "pos_0.45": Variant("plucked at 0.45 of L", gesture={"*": {"position": 0.45}}),
    "pos25_rib2": Variant(
        "plucked at 0.25 with the rib x 2",
        _body(rib_stiffness_scale=2.0),
        gesture={"*": {"position": 0.25}},
    ),
    "pos25_loss3": Variant(
        "plucked at 0.25 with the body's extra loss x 3",
        _body(extra_loss=3.0),
        gesture={"*": {"position": 0.25}},
    ),
    "thick_1.3": Variant("the board's thickness x 1.3", _body(thickness_scale=1.3)),
    "rib_x2": Variant(
        "the rib's stiffness x 2 (HP2's ladder; ~8 dB on partial 1 at T1 / A0 in the reference"
        " analysis's authority probe)",
        _body(rib_stiffness_scale=2.0),
    ),
    "tip_10mm": Variant("the fingertip's end at 10 mm", tip_mm={"*": 10.0}),
    # --- the attack's snap (tone2, the user's 'little snap' at the release): the end's last drop
    "tip_2mm": Variant("the fingertip's end at 2 mm at every dynamic", tip_mm={"*": 2.0}),
    "tip_1mm": Variant("the fingertip's end at 1 mm at every dynamic", tip_mm={"*": 1.0}),
    "tip_0": Variant(
        "a sharp edge: the string leaves in one step (the depth pass's)", tip_mm={"*": 0.0}
    ),
    # --- the fingertip's end against Chadefaux on string 30
    "tip_grow": Variant(
        "the end grows with the press, the largest inside Chadefaux's string-30 window (kinetic"
        " share < 0.375): p 1.2 / mf 1.9 / f 4.3 mm (scratch tip_sweep.py)",
        tip_mm={"p": 1.2, "mf": 1.9, "f": 4.3},
    ),
    # --- the gut's stiffness
    "gut_E_x2": Variant("the gut's E x 2", _strings("gut", youngs_modulus_pa=2.0)),
    # --- the air law (step C's probe: Le Carrou 2009's sideways 0.15 /s on string 31 is the
    # string's own loss; the model's law gives 0.67 there, the classical form 0.14)
    "air_no_d02": Variant(
        "the air loss without W&LA's empirical (d_mm + 0.2): their Eq. 11 as printed, twice the"
        " classical Stokes form (every string; the thick ones move most)",
        _air_law(lambda d_mm: 1.0 / (d_mm + 0.2)),
    ),
    "air_stokes": Variant(
        "the air loss as the classical Stokes oscillating cylinder (Fletcher & Rossing): half of"
        " W&LA's Eq. 11, no (d_mm + 0.2); string 31's partial 1 0.14 /s against Le Carrou's"
        " sideways 0.15",
        _air_law(lambda d_mm: 0.5 / (d_mm + 0.2)),
    ),
    # --- the f pluck
    "f_grip_15": Variant(
        "f with a 15 N grip (Chadefaux 2012's 'up to 15 N'); the end held at 5 mm",
        gesture={"f": {"grip_n": 15.0, "slide_m": slide_for(15.0)}},
    ),
    "f_grip_12": Variant(
        "f with a 12 N grip; the end held at 5 mm",
        gesture={"f": {"grip_n": 12.0, "slide_m": slide_for(12.0)}},
    ),
    "f_grip_15_r6": Variant(
        "f with a 15 N grip and the end on the press line extended (4.5 -> 10 N: 4 -> 5 mm, so"
        " 5.9 mm at 15 N; an extrapolation, outside the decided points)",
        gesture={"f": {"grip_n": 15.0, "slide_m": slide_for(15.0)}},
        tip_mm={"f": 5.0 + (15.0 - 10.0) / 5.5},
    ),
}


def gesture_for(v: Variant, dyn: str) -> hf.Gesture:
    ch = {**v.gesture.get("*", {}), **v.gesture.get(dyn, {})}
    return dataclasses.replace(hf.DYNAMICS[dyn], **ch)


def pad_for(v: Variant, dyn: str) -> hf.Pad:
    mm = v.tip_mm.get(dyn, v.tip_mm.get("*"))
    return hf.Pad(tip_radius_m=None if mm is None else mm * 1e-3)


def path(name: str, label: str, dyn: str, seconds: float) -> Path:
    return CACHE / name / f"{label}_{dyn}_{seconds:g}s.npy"


def render(name: str, label: str, dyn: str, seconds: float) -> np.ndarray:
    v = VARIANTS[name]
    perf = hc.perform(
        [hc.FingerAt(rr.PRE_S, label, gesture_for(v, dyn), pad_for(v, dyn))],
        seconds + rr.PRE_S,
        axial=v.axial,
    )
    return hc.sound(perf, axial=v.axial, rad=v.rad).astype(np.float32)


# --- the measures -------------------------------------------------------------------------------


def tone(note: dict) -> dict:
    """The tone's numbers for one analysed note (``an.Note.to_dict``, trimmed)."""
    out = {
        "even_odd_db": tb.even_odd(note),
        "roll_off_db_oct": tb.roll_off(note),
        "beta": note.get("beta"),
        "B": note.get("b"),
    }
    for k, sl in enumerate(tb.SLICES):
        r = tb.note_shares(note, k)
        if r is not None:
            out[f"mid% {sl}"] = round(100 * r[3][1], 2)
            out[f"centroid {sl}"] = round(r[2])
    by = {p["n"]: p for p in note["partials"]}
    top = max((p["onset_db"] for p in note["partials"] if p["onset_db"] is not None), default=None)
    out["glide_cents"] = note.get("glide_cents")
    out["top onset dB"] = top  # dB re 1 (Pa for the model and TU Berlin; RWC / VCSL uncalibrated)
    for n in (1, 2, 3, 5):
        p = by.get(n)
        if p is not None and top is not None and p["onset_db"] is not None:
            out[f"p{n} re max dB"] = round(p["onset_db"] - top, 1)
            out[f"p{n} sigma"] = p["sigma"]
            out[f"p{n} sigma_early"] = p["sigma_early"]
            out[f"p{n} sigma_late"] = p["sigma_late"]
    return {
        k: (v if k == "B" else round(v, 3)) if isinstance(v, float) else v for k, v in out.items()
    }


def string_info(label: str) -> dict:
    return next(e for e in at.STRINGS if e["label"] == label)


def measure_model(name: str, label: str, dyn: str, seconds: float) -> dict | None:
    p = path(name, label, dyn, seconds)
    if not p.is_file():
        return None
    note = an.analyse(np.load(p).astype(float), FS, string_info(label)["f_hz"]).to_dict()
    return tone(at.trim(note))


def measure_real(label: str, dyn: str) -> dict:
    out = {}
    for src, d in REAL[dyn]:
        for e in rv.load(src):
            if e["dyn"] == d and e["string"] == label:
                out[f"{src} {d}"] = tone(e["note"])
    return out


COLS_BY_SET = {
    "stiff": (
        "B",
        "glide_cents",
        "top onset dB",
        "centroid 0-50 ms",
        "centroid 50-200 ms",
        "centroid 0.2-0.5 s",
        "roll_off_db_oct",
        "p1 sigma_early",
        "p5 sigma",
    ),
    "decay": (
        "p1 re max dB",
        "p2 re max dB",
        "p1 sigma",
        "p1 sigma_early",
        "p1 sigma_late",
        "p2 sigma",
        "centroid 0.5-1 s",
        "glide_cents",
    ),
}
COLS = (
    "mid% 0-50 ms",
    "mid% 50-200 ms",
    "centroid 0-50 ms",
    "centroid 50-200 ms",
    "even_odd_db",
    "roll_off_db_oct",
    "beta",
    "p1 re max dB",
    "p1 sigma",
    "p1 sigma_late",
)


def show(rows: dict, cols: tuple = COLS) -> None:
    print("   " + " " * 22 + "".join(f"{c[:13]:>14s}" for c in cols))
    for k, v in rows.items():
        if v is None:
            print(f"   {k}: (not rendered)")
            continue
        cells = []
        for c in cols:
            x = v.get(c)
            cells.append(f"{x:14.3g}" if isinstance(x, (int, float)) else f"{'-':>14s}")
        print(f"   {k[:22]:22s}" + "".join(cells))


def main() -> None:
    args = sys.argv[1:]
    seconds = 3.0
    cols = COLS
    if "--cols" in args:
        i = args.index("--cols")
        cols = COLS_BY_SET[args[i + 1]]
        del args[i : i + 2]
    if "--seconds" in args:
        i = args.index("--seconds")
        seconds = float(args[i + 1])
        del args[i : i + 2]
    cmd = args.pop(0)
    if cmd == "render":
        name = args.pop(0)
        if name in ("old", "pre_click"):
            raise SystemExit(f"'{name}' is not rendered from this tree (see its variant text)")
        v = VARIANTS[name]
        if v.patch is not None:
            v.patch()
        for spec in args:
            label, dyn = spec.split(":")
            p = path(name, label, dyn, seconds)
            if p.is_file():
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            np.save(p, render(name, label, dyn, seconds))
            print(f"{name} {label} {dyn}: {time.time() - t0:.0f} s", flush=True)
    elif cmd == "measure":
        out_name = args.pop(0)
        names = args.pop(0).split(",")
        res = {}
        for spec in args:
            label, dyn = spec.split(":")
            s = string_info(label)
            rows = {n: measure_model(n, label, dyn, seconds) for n in names}
            rows.update(measure_real(label, dyn))
            res[f"{label} {dyn}"] = rows
            print(f"\nstring {label} ({s['name']}, {s['f_hz']:.1f} Hz) {dyn}")
            show(rows, cols)
        OUT.mkdir(parents=True, exist_ok=True)
        doc = {
            "seconds": seconds,
            "variants": {n: VARIANTS[n].what for n in names},
            "notes": res,
        }
        (OUT / f"{out_name}.json").write_text(
            json.dumps(doc, indent=1, default=str),
            encoding="utf-8",
            newline="\n",
        )
    elif cmd == "listen":
        listen(args.pop(0), args.pop(0).split(","), args, seconds)
    else:
        raise SystemExit(__doc__)


LISTEN = REPO / "reports" / "strings" / "harp" / "tone3" / "listen"
LISTEN_REAL = {"f": ("ff", "F"), "mf": (None, "M"), "p": ("pp", "P")}


def listen(set_name: str, names: list, specs: list, seconds: float) -> None:
    """One file per note: the variants in order, then TU Berlin and RWC at the same dynamic,
    each excerpt matched to -28 LUFS on its own (``harp_string_listen``), 2.5 s each."""
    import harp_attacks as ha
    import harp_depth_listen as hd
    import harp_radiation_listen as h4
    import harp_reference_listen as rl
    import harp_string_listen as h1

    h1.OUT = LISTEN
    LISTEN.mkdir(parents=True, exist_ok=True)
    man_p = LISTEN / "manifest.json"
    man = json.loads(man_p.read_text(encoding="utf-8")) if man_p.is_file() else {"files": []}
    man["lufs"] = h1.LUFS
    for spec in specs:
        label, dyn = spec.split(":")
        s = string_info(label)
        tu, rwc = LISTEN_REAL[dyn]
        items = [
            (f"model {n}: {VARIANTS[n].what}", np.load(path(n, label, dyn, seconds))) for n in names
        ]
        items += [
            (f"TU Berlin {tu} (anechoic, mic 2)", rl.tub(label, tu) if tu else None),
            (f"RWC {rwc} (a room)", ha.rwc(label, rwc)),
        ]
        parts, order = [], []
        for what, y in items:
            if y is None:
                continue
            parts.append(h1.matched(h4.cut(np.asarray(y, dtype=float), 2.5)))
            order.append(what)
        x = np.concatenate([p for y in parts for p in (y, hd.gap())])
        rec = h1.write(
            f"{set_name}_string{label}_{s['name']}_{dyn}",
            x,
            {"set": set_name, "string": label, "note": s["name"], "dyn": dyn, "order": order},
        )
        man["files"] = [f for f in man["files"] if f.get("file") != rec.get("file")] + [rec]
        print(rec.get("file"), "|", " / ".join(order))
    man_p.write_text(json.dumps(man, indent=1, default=str), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
