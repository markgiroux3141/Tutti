"""The free string's ring, per partial (docs/strings/CELLO_ARTICULATIONS_HANDOFF_2.md A): each
harmonic's decay rate (dB/s, a line through its STFT track over the early decay) for the
Philharmonia cellist's pizzicato phrases, Iowa's single plucks and the model on the same notes; and
the model's predicted loss per partial split by where it goes: the string itself (the scheme's two-
term fit to Valette), the bridge (4 Z0 Re Y per round trip into the body) and the stop (a Kelvin-
Voigt end, 4 Z0 r / ((Z0 + r)^2 + (k / omega)^2) per round trip).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_ring.py
        [--set NAME=VALUE ...] [--finger k_n_m=... r_n_s_m=...] [--tag NAME] [--no-iowa]

-> reports/strings/cello/ring/<tag>.json (and a table by octave band, open / stopped).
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "ring"
OCTAVES = (63, 125, 250, 500, 1000, 2000, 4000)
N_HARM = 16
FIT_FROM_S = 0.04  # after the pluck's own transient
FIT_TO_S = 0.45
IOWA_NOTES = {0: (36, 38, 41, 45), 1: (43, 45, 48, 52), 2: (50, 52, 55, 59), 3: (57, 59, 62, 66)}


def _octave(f: float) -> int | None:
    for c in OCTAVES:
        if c / math.sqrt(2) <= f < c * math.sqrt(2):
            return c
    return None


def partial_rates(
    x: np.ndarray, fs: float, f0: float, a: float, b: float, n_harm: int = N_HARM
) -> list[dict]:
    """Each harmonic of the note plucked near ``a`` (heard until ``b``): its decay in dB/s from a
    least-squares line over FIT_FROM_S .. FIT_TO_S after the envelope's peak, the track kept while
    the harmonic stays 30 dB over the window's floor and within 45 dB of the strongest."""
    hop = int(0.005 * fs)
    win = int(max(8 / f0, 0.04) * fs)
    nfft = 1 << int(np.ceil(np.log2(win * 2)))
    i0 = max(int((a - 0.05) * fs), 0)
    i1 = min(int((a + 0.25) * fs), x.size)
    env = np.convolve(x[i0:i1] ** 2, np.ones(int(0.01 * fs)), "same")
    pk = i0 + int(np.argmax(env))
    t_end = min(pk / fs + FIT_TO_S, b - 0.5 * win / fs - 0.01)
    starts = np.arange(pk + int(FIT_FROM_S * fs) - win // 2, int(t_end * fs) - win // 2, hop)
    starts = starts[(starts >= 0) & (starts + win <= x.size)]
    if starts.size < 8:
        return []
    w = np.hanning(win)
    frames = np.stack([x[s : s + win] * w for s in starts])
    spec = np.abs(np.fft.rfft(frames, nfft, axis=1))
    f = np.fft.rfftfreq(nfft, 1 / fs)
    t = (starts + win / 2) / fs - pk / fs
    floor = np.median(spec, axis=1)
    tracks = []
    for n in range(1, n_harm + 1):
        sel = np.abs(f - n * f0) < 0.3 * f0
        if not sel.any() or n * f0 > fs / 2 - 1000:
            break
        tracks.append(spec[:, sel].max(axis=1))
    tracks = np.array(tracks)
    lev = 20 * np.log10(tracks + 1e-20)
    strongest = lev[:, 0].max()
    out = []
    for n, row in enumerate(lev, start=1):
        ok = (row > 20 * np.log10(floor + 1e-20) + 30) & (row > strongest - 45)
        # the fit runs over the leading stretch where the harmonic is clear
        k = int(np.argmin(ok)) if not ok.all() else ok.size
        if k < 8 or t[k - 1] < 0.12:
            continue
        slope, icpt = np.polyfit(t[:k], row[:k], 1)
        resid = float(np.sqrt(np.mean((row[:k] - (slope * t[:k] + icpt)) ** 2)))
        out.append(
            {
                "n": n,
                "hz": round(n * f0, 1),
                "rate_db_s": round(float(-slope), 2),
                "level_db": round(float(row[0] - strongest), 1),
                "span_s": round(float(t[k - 1]), 3),
                "resid_db": round(resid, 2),
            }
        )
    return out


# -- the model's predicted loss per partial


def predicted(string: int, f0: float, sets: list, finger: dict) -> list[dict]:
    """Per harmonic n of a note at f0 on ``string``: the string's own loss, the bridge's and the
    stop's, in dB/s of the partial's level."""
    from dataclasses import replace

    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import fd

    _apply(sets, finger)
    fg = replace(ce.FINGER, **finger) if finger else ce.FINGER
    g = ce.grids()[string]
    s = ce.STRINGS[string]
    t = ce.tensions_n()[string]
    z0 = math.sqrt(t * s.rho_l)
    c = math.sqrt(t / s.rho_l)
    kappa = math.sqrt(s.ei / s.rho_l)
    f_open = ce.OPEN_HZ[string]
    sig0, sig1 = fd.losses(
        f_open, ce.t60_s(s, t, f_open), ce.LOSS_F2_HZ, ce.t60_s(s, t, ce.LOSS_F2_HZ), c, kappa
    )
    del g
    fn = f0 * np.arange(1, N_HARM + 1)
    y = bd.admittance(ce.body(), fn)
    stopped = f0 > f_open * 1.01
    rows = []
    for n, f in enumerate(fn, start=1):
        w = 2 * math.pi * f
        xi = (-(c * c) + math.sqrt(c**4 + 4 * kappa**2 * w * w)) / (2 * kappa**2)
        sig = sig0 + sig1 * xi  # amplitude, 1/s
        string_db = 20 / math.log(10) * sig
        bridge = 4 * z0 * max(float(np.real(y[n - 1])), 0.0)
        bridge_db = 10 * math.log10(math.e) * bridge * f0
        fin = 0.0
        if stopped:
            xk = fg.k_n_m / w
            fin = 4 * z0 * fg.r_n_s_m / ((z0 + fg.r_n_s_m) ** 2 + xk * xk)
        finger_db = 10 * math.log10(math.e) * fin * f0
        rows.append(
            {
                "n": n,
                "hz": round(float(f), 1),
                "string_db_s": round(string_db, 2),
                "bridge_db_s": round(bridge_db, 2),
                "finger_db_s": round(finger_db, 2),
                "total_db_s": round(string_db + bridge_db + finger_db, 2),
                "bridge_per_refl": round(bridge, 5),
                "finger_per_refl": round(fin, 5),
            }
        )
    return rows


def _apply(sets: list, finger: dict) -> None:
    from tutti.strings.violin import cello as ce

    for kv in sets:
        k, v = kv.split("=", 1)
        ce.PROFILE[k] = ast.literal_eval(v)
    if finger:
        ce.set_finger(**finger)


# -- the references


def his() -> list[dict]:
    from cello_pizz_phil import his_notes

    from tutti.strings.violin import philharmonia as ph

    notes = his_notes()
    out = []
    for s in ph.samples("pizz-normal", instrument="cello"):
        x, fs = ph.load(s)
        for r in notes[s.dynamic]:
            m = r["midi"]
            a = r["onset_s"]
            f0 = 440 * 2 ** ((m - 69) / 12)
            pr = partial_rates(x, fs, f0, a, a + r["next_s"])
            out.append({"src": "phil", "dyn": s.dynamic, "midi": m, "partials": pr})
    return out


def iowa() -> list[dict]:
    from tutti.strings.violin import cello_reference as cr

    out = []
    for (s, m), x in cr.pizz_notes("mf").items():
        if m not in IOWA_NOTES[s]:
            continue
        f0 = 440 * 2 ** ((m - 69) / 12)
        pr = partial_rates(x, 44100.0, f0, 0.0, x.size / 44100.0)
        out.append({"src": "iowa", "string": s, "midi": m, "open": m == (36, 43, 50, 57)[s],
                    "partials": pr})  # fmt: skip
    return out


# -- the model


def _note_strings(ctl, rel: np.ndarray) -> list[tuple[int, int, bool]]:
    """(release sample, string, stopped) for each pluck the engine let go."""
    out = []
    for i, m in rel:
        s = int(ctl.pluck_string[i, m])
        on = (ctl.finger_string[i] == s) & (ctl.finger_press[i] > 0.5)
        out.append((int(i), s, bool(on.any())))
    return out


def _model_phrase(job: tuple) -> list[dict]:
    dyn, notes, sets, finger = job
    from cello_pizz_phil import DYN_VEL, SPACING_S

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _apply(sets, finger)
    t0 = 0.3
    ev = []
    for k, m in enumerate(notes):
        a = t0 + k * SPACING_S
        ev += [Event(a, m, True, DYN_VEL[dyn]), Event(a + SPACING_S * 0.95, m, False)]
    dur = t0 + len(notes) * SPACING_S + 0.5
    ctl = ce.perform(ev, dur, seed=7, pizz=[(0.0, dur + 1.0)])
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    x = np.asarray(out["radiated"], float)
    plucks = _note_strings(ctl, out["pluck_release"])
    rows = []
    for k, m in enumerate(notes):
        a = t0 + k * SPACING_S
        f0 = 440 * 2 ** ((m - 69) / 12)
        near = [p for p in plucks if abs(p[0] / fs - a) < 0.1]
        s, stopped = (near[0][1], near[0][2]) if near else (None, None)
        rows.append({"src": "model_phrase", "dyn": dyn, "midi": m, "string": s,
                     "open": None if stopped is None else not stopped,
                     "partials": partial_rates(x, fs, f0, a, a + SPACING_S)})  # fmt: skip
    return rows


def _model_single(job: tuple) -> dict:
    s, m, sets, finger = job
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _apply(sets, finger)
    t0, hold = 0.3, 1.5
    ev = [Event(t0, m, True, 0.5), Event(t0 + hold, m, False)]
    ctl = ce.perform(ev, t0 + hold + 0.1, seed=1, only_string=s, pizz=[(0.0, t0 + hold + 1.0)])
    out = ce.simulate(ctl)
    fs = en.FS_SIM
    x = np.asarray(out["radiated"], float)
    f0 = 440 * 2 ** ((m - 69) / 12)
    return {"src": "model_single", "string": s, "midi": m, "open": m == ce.OPEN_MIDI[s],
            "partials": partial_rates(x, fs, f0, t0, t0 + hold)}  # fmt: skip


# -- the summary


def by_band(notes: list[dict], key: str = "rate_db_s", open_: bool | None = None) -> dict:
    out: dict[int, list[float]] = {c: [] for c in OCTAVES}
    for r in notes:
        if open_ is not None and r.get("open") is not None and r["open"] != open_:
            continue
        for p in r["partials"]:
            c = _octave(p["hz"])
            if c is not None and key in p:
                out[c].append(p[key])
    return {c: (round(float(np.median(v)), 1), len(v)) for c, v in out.items() if v}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--finger", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--no-iowa", action="store_true")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    finger = {k: float(v) for k, v in (kv.split("=") for kv in a.finger)}
    ref = his()
    for r in ref:  # his open strings: the open notes' pitches (he may stop a G2, rarely)
        r["open"] = r["midi"] in (36, 43, 50, 57)
    io = [] if a.no_iowa else iowa()
    phrase_jobs = [
        (d, [r["midi"] for r in ref if r["dyn"] == d], a.set, finger)
        for d in ("piano", "fortissimo")
    ]
    single_jobs = [(s, m, a.set, finger) for s, ms in IOWA_NOTES.items() for m in ms]
    with ProcessPoolExecutor(a.workers) as ex:
        fut_p = [ex.submit(_model_phrase, j) for j in phrase_jobs]
        fut_s = [ex.submit(_model_single, j) for j in single_jobs]
        ours_p = [row for f in fut_p for row in f.result()]
        ours_s = [f.result() for f in fut_s]
    pred = []
    for r in ours_s:
        f0 = 440 * 2 ** ((r["midi"] - 69) / 12)
        pred.append({"string": r["string"], "midi": r["midi"], "open": r["open"],
                     "partials": predicted(r["string"], f0, a.set, finger)})  # fmt: skip
    table = {}
    for open_ in (True, False):
        lab = "open" if open_ else "stopped"
        table[lab] = {
            "phil": by_band(ref, open_=open_),
            "model_phrase": by_band(ours_p, open_=open_),
            "iowa": by_band(io, open_=open_),
            "model_single": by_band(ours_s, open_=open_),
            "pred_total": by_band(pred, "total_db_s", open_),
            "pred_string": by_band(pred, "string_db_s", open_),
            "pred_bridge": by_band(pred, "bridge_db_s", open_),
            "pred_finger": by_band(pred, "finger_db_s", open_),
        }
    for lab, rows in table.items():
        print(f"\n{lab}: median dB/s (count) by octave band")
        print(f"{'':14s}" + "".join(f"{c:>12d}" for c in OCTAVES))
        for name, d in rows.items():
            print(
                f"{name:14s}"
                + "".join(
                    f"{d[c][0]:>8.1f}({d[c][1]:>2d})" if c in d else f"{'':>12s}" for c in OCTAVES
                )
            )
    OUT.mkdir(parents=True, exist_ok=True)
    tab = {
        k: {n: {str(c): v for c, v in d.items()} for n, d in t.items()} for k, t in table.items()
    }
    res = {"set": a.set, "finger": finger, "table": tab, "phil": ref, "iowa": io}
    res.update(model_phrase=ours_p, model_single=ours_s, pred=pred)
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
