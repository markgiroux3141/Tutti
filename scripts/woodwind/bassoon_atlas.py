"""The threshold-order atlas: over a human's whole space at once, can the note's own resonance go
unstable first? (The user, 2026-12-09: "can we be confident that ruling out things one by one means
that they couldn't work in some combination?")

A quiet, non-beating note at its threshold needs the note's resonance to reach its threshold first
(hb section 2; the test tubes, ``bassoon_test_tubes.py``). That is a linear question, so it can be
asked of every combination without playing: if no point of a space puts the note first, no
combination of that space can give the pp; if some do, they say what a human must set.

A1, the tract (``tract``): the reed loaded by the bore and the player's airway in series (Benade;
Fritz & Wolfe 2005): Z = Z_bore + Z_tract. H3 tried one rigid 170 mm cylinder at Chen 2011's
magnitudes; here Story's MRI tract (``tutti.woodwind.tract``: Story et al. 2018's adult male, its
[q1, q2] shape space over Table II's vowels and between them) with Fritz & Wolfe's glottis at
5 / 15 / 50 mm^2. The reed: quasi-static (``qs``) and the shell's tabulated response
(``hb/shellD_rig.npz``), main's pp reed's law, each note's pp lip.

Per note and tract: each resonance's own threshold (``bassoon_hb.mode_thresholds`` on 1 / Z); the
note's margin = the lowest other threshold - the note's (kPa; > 0: the note first).

    uv run python scripts/woodwind/bassoon_atlas.py tract --jobs 12

Writes reports/woodwind/bassoon/atlas/atlas.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/atlas"
SHELL_D = ROOT / "reports/woodwind/bassoon/hb/shellD_rig.npz"
Q1 = np.linspace(-5.5, 4.5, 11)  # Story 2018 Table II's vowels span q1 -5.1 .. 3.9
Q2 = np.linspace(-3.0, 2.5, 9)  # and q2 -2.7 .. 2.2
GLOTTIS_MM2 = [5.0, 15.0, 50.0]  # nearly shut (Mukai 1992, via H3), Fritz & Wolfe's expert, open
RESPONSES = ["qs", "shell"]


def tract_of(q1: float, q2: float, glottis_mm2: float):
    """Story's tract at [q1, q2] (as ``tract.from_story`` builds a vowel's), the glottis this
    open."""
    from tutti.voice import tract as vt
    from tutti.woodwind import tract as wt
    from tutti.woodwind.air import RHO

    a_cm2 = vt.area_cm2(vt.MALE, q1, q2)
    t = wt.from_story("ə")
    n = len(t.area_m2)
    x = (np.arange(n) + 0.5) / n * a_cm2.size
    a = np.interp(x, np.arange(a_cm2.size) + 0.5, a_cm2) * 1e-4
    return replace(t, area_m2=tuple(np.maximum(a, 0.05e-4).tolist()),
                   glottis_l=RHO * wt.GLOTTIS_LENGTH_M / (glottis_mm2 * 1e-6),
                   vowel=f"q{q1:+.1f},{q2:+.1f}")  # fmt: skip


def margins(tb, law, d) -> dict:
    """Each resonance's threshold; the note's (the one within 10 % of f1) against the rest."""
    import bassoon_hb as hb

    modes = hb.mode_thresholds(tb, law, d, n_modes=6)
    note = [m for m in modes if abs(m[0] / tb.f1 - 1) < 0.1 and math.isfinite(m[2])]
    rest = [m for m in modes if m not in note and math.isfinite(m[2])]
    if not note:
        return {"margin_kpa": None, "first": None}
    p1 = min(m[2] for m in note)
    lo = min(rest, key=lambda m: m[2]) if rest else None
    return {
        "margin_kpa": (lo[2] - p1) if lo else None,
        "note_kpa": p1,
        "rival_hz": lo[0] if lo else None,
        "rival_kpa": lo[2] if lo else None,
    }


def tract_one(note: str) -> list[dict]:
    import bassoon_hb as hb

    from tutti.woodwind import tract as wt

    tb0 = hb.tube(note)
    law = hb.law_of("grothe", tb0.reed)
    resp = {"qs": None, "shell": hb.response(f"file:{SHELL_D}")}
    fz = tb0.freqs.copy()
    fz[0] = 0.5 * fz[1]
    rows = []
    for name, d in resp.items():
        rows.append({"note": note, "resp": name, "tract": "none", "glottis_mm2": None,
                     **margins(tb0, law, d)})  # fmt: skip
    for g in GLOTTIS_MM2:
        for q1 in Q1:
            for q2 in Q2:
                t = tract_of(float(q1), float(q2), g)
                tb = replace(tb0, z=tb0.z + wt.impedance(t, fz))
                for name, d in resp.items():
                    rows.append({"note": note, "resp": name, "tract": t.vowel, "glottis_mm2": g,
                                 "q": [float(q1), float(q2)], **margins(tb, law, d)})  # fmt: skip
    return rows


IDEAL_NOTES = ["A#1", "E2", "G2", "D3", "F3"]  # H3 / H4's onset notes
IDEAL_R = [1.0, 3.0, 10.0, 20.0, 50.0]  # MPa s m^-3: a human's 2-6 (Chen 2011), the bore's ~100-250
IDEAL_AT = [1.0, 2.0]  # x f1
IDEAL_Q = [5.0, 10.0]


def ideal_z(freqs: np.ndarray, f_r: float, q: float, r_pa_s_m3: float) -> np.ndarray:
    """A hand-of-God mouth: one parallel resonance (passive), peak r (real) at f_r, quality q."""
    f = np.maximum(np.asarray(freqs, float), 1e-3)
    return r_pa_s_m3 / (1 + 1j * q * (f / f_r - f_r / f))


def ideal_one(args: tuple) -> list[dict]:
    """The idealized mouth on one note: the note's margin for each resonance, and where the note
    goes first, the branch's kind (``bassoon_hb.branch``)."""
    note, with_branch, r_list = args
    import bassoon_hb as hb

    tb0 = hb.tube(note)
    law = hb.law_of("grothe", tb0.reed)
    resp = {"qs": None, "shell": hb.response(f"file:{SHELL_D}")}
    rows = []
    cases = [(None, None, 0.0)] + [(at, q, r) for at in IDEAL_AT for q in IDEAL_Q for r in r_list]
    for at, q, r in cases:
        tb = (
            tb0
            if at is None
            else replace(tb0, z=tb0.z + ideal_z(tb0.freqs, at * tb0.f1, q, r * 1e6))
        )
        for name, d in resp.items():
            row = {
                "note": note,
                "resp": name,
                "at_f1": at,
                "q": q,
                "r_mpa": r,
                **margins(tb, law, d),
            }
            if with_branch and (row["margin_kpa"] or -1) > 0:
                try:
                    row["branch"] = hb.summary(hb.branch(tb, law, d))
                except Exception as exc:  # noqa: BLE001 (a failed continuation is a result)
                    row["branch"] = {"error": repr(exc)}
            rows.append(row)
    return rows


def report_ideal(rows: list[dict]) -> None:
    r_list = sorted({r["r_mpa"] for r in rows if r["at_f1"] is not None})
    print("note  resp   at   Q   | margin kPa at R = 0 / " + " / ".join(f"{r:g}" for r in r_list)
          + " MPa s m^-3 | the first R with the note first: branch kind")  # fmt: skip
    for note in dict.fromkeys(r["note"] for r in rows):
        for resp in ("qs", "shell"):
            bare = next(
                r for r in rows if r["note"] == note and r["resp"] == resp and r["at_f1"] is None
            )
            for at in IDEAL_AT:
                for q in IDEAL_Q:
                    rs = [r for r in rows if r["note"] == note and r["resp"] == resp
                          and r["at_f1"] == at and r["q"] == q]  # fmt: skip
                    rs.sort(key=lambda r: r["r_mpa"])
                    ms = [bare["margin_kpa"]] + [r["margin_kpa"] for r in rs]
                    first = next((r for r in rs if (r["margin_kpa"] or -1) > 0), None)
                    kind = ""
                    if first is not None:
                        b = first.get("branch", {})
                        kind = f"R {first['r_mpa']:g}: {b.get('kind', b.get('error', '?'))}"
                    print(f"{note:4}  {resp:5}  {at:g}f  {q:3g} | "
                          + " / ".join("  nan " if m is None else f"{m:+.3f}" for m in ms)
                          + f" | {kind}")  # fmt: skip


ABS_G = [1e-10, 3e-10, 1e-9, 3e-9, 1e-8, 3e-8, 1e-7]  # m^3 / (Pa s); 1 / the bore's peaks ~4-10e-9
ABS_KINDS = ["hp1.3", "hp1.5", "rc1.5", "rc2.5", "rc4", "bank1", "bank2", "bank4", "bw1.5", "n2"]
ABS_KINDS += ["n23"]


def absorber_y(freqs: np.ndarray, f1: float, kind: str, g0: float) -> np.ndarray:
    """A hand-of-God absorber across the tube's input (an admittance to the outside): 'hp<k>' a
    4th-order high-pass leak above k f1 (x^4 / (1 + x^4), real); 'n2' a resonant absorber (a
    series branch, Q 5) at 2 f1; 'n23' one at 2 f1 and one at 3 f1."""
    f = np.maximum(np.asarray(freqs, float), 1e-3)
    if kind.startswith("bw"):  # causal but NOT passive: Re < 0 near its corner (a source there)
        from scipy import signal

        b, a = signal.butter(4, 2 * np.pi * float(kind[2:]) * f1, "highpass", analog=True)
        return g0 * signal.freqs(b, a, worN=2 * np.pi * f)[1]
    if kind.startswith("rc"):  # passive, causal: a resistance in series with a volume, corner k f1
        s_tau = 1j * f / (float(kind[2:]) * f1)
        return g0 * s_tau / (1 + s_tau)
    if kind.startswith("bank"):  # passive, causal: series R-L-C absorbers at 2..6 f1, quality Q
        q = float(kind[4:])
        return sum(g0 / (1 + 1j * q * (f / (k * f1) - k * f1 / f)) for k in range(2, 7))
    if kind.startswith("hp"):
        x4 = (f / (float(kind[2:]) * f1)) ** 4
        return g0 * x4 / (1 + x4) + 0j
    out = np.zeros(f.size, complex)
    for k in {"n2": (2,), "n23": (2, 3)}[kind]:
        fr = k * f1
        out += g0 / (1 + 1j * 5.0 * (f / fr - fr / f))
    return out


def absorber_one(args: tuple) -> list[dict]:
    """Each absorber on one note: the margins, and where the note goes first the branch's kind."""
    note, with_branch = args
    import bassoon_hb as hb

    tb0 = hb.tube(note)
    law = hb.law_of("grothe", tb0.reed)
    resp = {"qs": None, "shell": hb.response(f"file:{SHELL_D}")}
    rows = []
    for kind in [None, *ABS_KINDS]:
        for g0 in [0.0] if kind is None else ABS_G:
            if kind is None:
                tb = tb0
            else:
                y = 1 / tb0.z + absorber_y(tb0.freqs, tb0.f1, kind, g0)
                tb = replace(tb0, z=1 / y)
            # the note's own peak, as the absorber leaves it
            k1 = int(np.searchsorted(tb.freqs, tb0.f1))
            j0, j1 = max(k1 - 200, 1), k1 + 200
            for name, d in resp.items():
                z1 = float(np.abs(tb.z[j0:j1]).max() / 1e6)
                row = {"note": note, "resp": name, "kind": kind, "g0": g0, "z1_mohm": z1}
                row.update(margins(tb, law, d))
                if with_branch and kind is not None and (row["margin_kpa"] or -1) > 0:
                    try:
                        row["branch"] = hb.summary(hb.branch(tb, law, d))
                    except Exception as exc:  # noqa: BLE001 (a failed continuation is a result)
                        row["branch"] = {"error": repr(exc)}
                rows.append(row)
    return rows


def report_absorber(rows: list[dict]) -> None:
    print("note  resp  kind   | margin kPa at G0 = 0 / " + " / ".join(f"{g:g}" for g in ABS_G)
          + " | first G0 with the note first: |Z1| MOhm, kind")  # fmt: skip
    for note in dict.fromkeys(r["note"] for r in rows):
        for resp in ("qs", "shell"):
            rs = [r for r in rows if r["note"] == note and r["resp"] == resp]
            bare = next(r for r in rs if r["kind"] is None)
            for kind in ABS_KINDS:
                ks = sorted((r for r in rs if r["kind"] == kind), key=lambda r: r["g0"])
                ms = [bare["margin_kpa"]] + [r["margin_kpa"] for r in ks]
                first = next((r for r in ks if (r["margin_kpa"] or -1) > 0), None)
                tail = ""
                if first is not None:
                    b = first.get("branch", {})
                    bk = b.get("kind", b.get("error", "-"))
                    z1, z0 = first["z1_mohm"], bare["z1_mohm"]
                    tail = f"{first['g0']:g}: {z1:.0f} (bare {z0:.0f}), {bk}"
                print(f"{note:4}  {resp:5} {kind:6} | "
                      + " / ".join("  nan " if m is None else f"{m:+.3f}" for m in ms)
                      + f" | {tail}")  # fmt: skip


def report(rows: list[dict]) -> None:
    print(
        "note  resp   bare margin kPa | tracts with the note first / all "
        "| best margin (tract, glottis)"
    )
    keys = dict.fromkeys((r["note"], r["resp"]) for r in rows)
    for note, resp in keys:
        rs = [r for r in rows if r["note"] == note and r["resp"] == resp]
        bare = next(r for r in rs if r["tract"] == "none")
        tr = [r for r in rs if r["tract"] != "none" and r["margin_kpa"] is not None]
        good = [r for r in tr if r["margin_kpa"] > 0]
        best = max(tr, key=lambda r: r["margin_kpa"]) if tr else None
        bm = bare["margin_kpa"]
        print(f"{note:4}  {resp:5}  {bm if bm is not None else float('nan'):+8.3f}        | "
              f"{len(good):4d} / {len(tr):4d}                    | "
              + (f"{best['margin_kpa']:+.3f} ({best['tract']}, {best['glottis_mm2']:.0f} mm2)"
                 if best else "-"))  # fmt: skip


def main() -> None:
    from tutti.woodwind import bassoon as bn

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["tract", "ideal", "absorber", "report"])
    ap.add_argument("--notes", nargs="+", default=None)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--no-branch", action="store_true", help="ideal: the margins only")
    ap.add_argument("--r-mpa", type=float, nargs="+", default=IDEAL_R, help="ideal: the peaks")
    ap.add_argument("--key", default="ideal", help="ideal: the key in atlas.json")
    a = ap.parse_args()
    path = OUT / "atlas.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if a.cmd == "report":
        if "tract" in d:
            report(d["tract"])
        if "ideal" in d:
            report_ideal(d["ideal"])
        if "absorber" in d:
            report_absorber(d["absorber"])
        return
    t0 = time.perf_counter()
    if a.cmd == "absorber":
        notes = a.notes or list(bn.FIRST_REGISTER)
        with ProcessPoolExecutor(max_workers=min(a.jobs, len(notes))) as ex:
            tasks = [(n, not a.no_branch) for n in notes]
            rows = [r for rs in ex.map(absorber_one, tasks) for r in rs]
        d["absorber"] = [r for r in d.get("absorber", []) if r["note"] not in notes] + rows
        report_absorber(rows)
        print(f"[{time.perf_counter() - t0:.0f} s]")
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
        return
    if a.cmd == "ideal":
        notes = a.notes or IDEAL_NOTES
        with ProcessPoolExecutor(max_workers=min(a.jobs, len(notes))) as ex:
            rows = [
                r
                for rs in ex.map(ideal_one, [(n, not a.no_branch, a.r_mpa) for n in notes])
                for r in rs
            ]
        d[a.key] = [r for r in d.get(a.key, []) if r["note"] not in notes] + rows
        report_ideal(rows)
        print(f"[{time.perf_counter() - t0:.0f} s]")
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
        return
    a.notes = a.notes or list(bn.FIRST_REGISTER)
    with ProcessPoolExecutor(max_workers=min(a.jobs, len(a.notes))) as ex:
        rows = [r for rs in ex.map(tract_one, a.notes) for r in rs]
    d["tract"] = [r for r in d.get("tract", []) if r["note"] not in a.notes] + rows
    report(rows)
    print(f"[{time.perf_counter() - t0:.0f} s]")
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
