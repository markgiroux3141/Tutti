"""The bassoon's pp (docs/woodwind/BASSOON_PP_HANDOFF.md): the pp notes TinySOL has, Bb1-F3, played
by ``bassoon_b3.play`` (Bn1's pp breath, Grothe's paired lips, the reed's volume to his Veq) under
reed variants. Per variant: the whole notes, the reed pressure's rms re the breath (Grothe's softest
regimes ~1.1-1.2), the radiated level re the same instrument's ff of the same note (TinySOL: its pp
re its ff, -16.6 dB median), and the octave bands re the whole against TinySOL's pp (model -
TinySOL, dB).

    uv run python scripts/woodwind/bassoon_pp_probe.py base flow0.8
    uv run python scripts/woodwind/bassoon_pp_probe.py --run wall   # a b3 grid run's pp and ff

A variant is BassoonReed fields (``play``'s reed_kw) plus '_wall', the bore's wall loss (a key of
``bassoon_b3.WALLS``). A variant that changes the tube plays its own ff too; the others are
measured against main's ff.

2026-12-06 (reports/woodwind/bassoon/b3/README.md "pp"): base prms/pm 1.81, pp -6.3 dB re ff, 2 kHz
+19.1; flow0.8 1.61, -7.5, +14.7; q0.5 and sr2 no better; flow0.6 / 0.5 (outside Grothe's
0.8-1.2) soft (0.97 / 0.83, -13.9 / -15.2 dB) but 2 of 7 notes stay on their register.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b  # noqa: E402

NOTES = ["B1", "C2", "C#2", "D2", "D#2", "E2", "F2", "F#2", "G2", "C#3", "D3", "D#3", "E3", "F3"]
VARIANTS: dict[str, dict] = {
    "base": {},
    "flow0.8": {"flow_coef": 0.8},  # Grothe's global flow parameter, his lower bound
    "q0.5": {"q_scale": 0.5},  # Grothe: Qr "smaller by factor 2"
    "sr2": {"swept_length_m": 2 * 1.5 * 26e-6 / 14e-3},  # Grothe: Sr "greater by factor 2"
    "flow0.6": {"flow_coef": 0.6},  # sensitivity only, outside Grothe's range
    "flow0.5": {"flow_coef": 0.5},
    "wall": {"_wall": "grothe"},  # lead 1: the wall loss fitted to Grothe's Fig. 2.14
    "wall_flow0.8": {"_wall": "grothe", "flow_coef": 0.8},
    # lead 3: the lip's damping at pp. Dalmont, Gilbert & Kergomard 2000 (p. 26): a conical
    # instrument's onset is inverse, but "with a very tight embouchure a direct bifurcation can be
    # observed with a saxophone" (subtone, pianissimo). A human lip damps a reed to q_r = 1 / Q =
    # 1.54 at high lip pressure (Gazengel et al., cited by Karkar, Vergez & Cochelin 2012, web:
    # https://arxiv.org/abs/1202.2562, Sec. 4.2; the clarinet's reed); Grothe 2012's artificial
    # lip gives Q 5.5. The reed's Q at pp only.
    "lipQ2": {"q": 2.0},
    "lipQ1": {"q": 1.0},
    "lipQ0.65": {"q": 0.65},
    "wall_lipQ2": {"_wall": "grothe", "q": 2.0},
    "wall_lipQ1": {"_wall": "grothe", "q": 1.0},
    "wall_lipQ0.65": {"_wall": "grothe", "q": 0.65},
}


def work(args: tuple[str, str, dict]) -> tuple[str, str, dict, np.ndarray]:
    """One note. The reed's fields apply to pp only (the variants are pp embouchures); '_wall', the
    tube's, to every dynamic."""
    note, dyn, kw = args
    kw = dict(kw)
    wall = kw.pop("_wall", "engine")
    if dyn != "pp":
        kw = {}
    r = b.play(note, dyn, reed_kw=kw or None, wall=wall)
    return note, dyn, b.analyse(r), r["radiated"]


def _whole(a: dict) -> bool:
    return all(g == "note" for g in a["regimes"])


def measure(name: str, pp: dict, ff: dict, verbose: bool = False) -> dict:
    """pp / ff: note -> (analyse row, radiated at 48 kHz)."""
    whole, ratio, lvl, lvl_t, bands, closed = 0, [], [], [], [], []
    for note, (a, rad) in pp.items():
        x = b._sustain(rad, 48000, b.BODY_S)
        ok = _whole(a)
        d_ff = None
        if note in ff and _whole(ff[note][0]):
            xf = b._sustain(ff[note][1], 48000, b.BODY_S)
            d_ff = 20 * math.log10(np.std(x) / np.std(xf))
        bd = b.band_levels(x, 48000.0) - b.band_levels(*b.tinysol(note, "pp"))
        if verbose:
            c = "  -" if a["cents"] is None else f"{a['cents']:+4.0f}c"
            print(
                f"  {note:4} {'o' if ok else '.'} {c} prms/pm {a['pr_rms_pa'] / a['pm_pa']:.2f} "
                f"closed {a['closed']:.2f} re ff "
                + ("  -  " if d_ff is None else f"{d_ff:+5.1f}")
                + " | 1k/2k/4k "
                + " ".join(f"{bd[k]:+5.1f}" for k in (4, 5, 6))
            )
        if not ok:
            continue
        whole += 1
        ratio.append(a["pr_rms_pa"] / a["pm_pa"])
        closed.append(a["closed"])
        if d_ff is not None:
            lvl.append(d_ff)
            tf = b.tinysol(note, "ff")
            if tf is not None:
                lvl_t.append(20 * math.log10(np.std(b.tinysol(note, "pp")[0]) / np.std(tf[0])))
        bands.append(bd)
    med = lambda v: float(np.median(v)) if v else None  # noqa: E731
    out = {
        "whole": f"{whole}/{len(pp)}",
        "prms_over_pm": med(ratio),
        "closed": med(closed),
        "pp_re_ff_db": med(lvl),
        "tinysol_pp_re_ff_db": med(lvl_t),
        "bands_db": dict(zip(b.BANDS_HZ, np.median(bands, axis=0).round(1).tolist(), strict=True))
        if bands
        else None,
    }
    print(name, json.dumps(out), flush=True)
    return out


def probe(name: str, kw: dict, jobs: int = 12, verbose: bool = True) -> dict:
    notes = [n for n in NOTES if b.tinysol(n, "pp") is not None]
    own_ff = "_wall" in kw
    tasks = [(n, "pp", kw) for n in notes] + ([(n, "ff", kw) for n in notes] if own_ff else [])
    with ProcessPoolExecutor(jobs) as ex:
        res = list(ex.map(work, tasks))
    pp = {n: (a, rad) for n, d, a, rad in res if d == "pp"}
    if own_ff:
        ff = {n: (a, rad) for n, d, a, rad in res if d == "ff"}
    else:
        rows = json.loads((b.OUT / "main.json").read_text(encoding="utf-8"))["rows"]
        sig = np.load(b.OUT / "main_signals.npz")
        ff = {
            r["note"]: (r, sig[f"{r['note']}_ff_radiated"])
            for r in rows
            if r["dyn"] == "ff" and r["note"] in pp
        }
    return measure(name, pp, ff, verbose)


def from_run(run: str, verbose: bool = True) -> dict:
    """A b3 grid run's own pp and ff (``bassoon_b3.py play --name RUN``)."""
    rows = json.loads((b.OUT / f"{run}.json").read_text(encoding="utf-8"))["rows"]
    sig = np.load(b.OUT / f"{run}_signals.npz")
    notes = [n for n in NOTES if b.tinysol(n, "pp") is not None]
    by = {(r["note"], r["dyn"]): r for r in rows}
    pick = lambda d: {  # noqa: E731
        n: (by[(n, d)], sig[f"{n}_{d}_radiated"]) for n in notes if (n, d) in by
    }
    return measure(run, pick("pp"), pick("ff"), verbose)


def tilt(run: str) -> None:
    """pp's spectrum re ff: the octave bands re the whole, pp minus ff, of the reed pressure and the
    radiated (median over the notes whole at both), against TinySOL's radiated pp minus ff; and the
    reed pressure's centroid at pp and ff."""
    rows = json.loads((b.OUT / f"{run}.json").read_text(encoding="utf-8"))["rows"]
    by = {(r["note"], r["dyn"]): r for r in rows}
    sig = np.load(b.OUT / f"{run}_signals.npz")
    fs_t, fs_r = float(sig["fs_trace"]), float(sig["fs_radiated"])
    src, rad, ts, cen = [], [], [], {"pp": [], "ff": []}
    for note in b.bn.FIRST_REGISTER:
        if not all((note, d) in by and _whole(by[(note, d)]) for d in ("pp", "ff")):
            continue
        lv = {}
        for d in ("pp", "ff"):
            mp = b._sustain(sig[f"{note}_{d}_mouthpiece"].astype(float), fs_t, b.BODY_S)
            mp = mp - mp.mean()
            x = b._sustain(sig[f"{note}_{d}_radiated"].astype(float), fs_r, b.BODY_S)
            lv[d] = (b.band_levels(mp, fs_t), b.band_levels(x, fs_r))
            sp = np.abs(np.fft.rfft(mp * np.hanning(mp.size))) ** 2
            f = np.fft.rfftfreq(mp.size, 1 / fs_t)
            cen[d].append(float((f * sp).sum() / sp.sum()))
        src.append(lv["pp"][0] - lv["ff"][0])
        rad.append(lv["pp"][1] - lv["ff"][1])
        tp, tf = b.tinysol(note, "pp"), b.tinysol(note, "ff")
        if tp is not None and tf is not None:
            ts.append(b.band_levels(*tp) - b.band_levels(*tf))

    def med(a: list) -> str:
        return " ".join(f"{v:+5.1f}" for v in np.nanmedian(np.array(a), axis=0))

    print(f"{run} (n {len(src)}) bands {b.BANDS_HZ}")
    print(f"  reed pressure pp-ff : {med(src)}")
    print(f"  radiated pp-ff      : {med(rad)}")
    print(f"  TinySOL pp-ff (n {len(ts)}): {med(ts)}")
    c_pp, c_ff = np.median(cen["pp"]), np.median(cen["ff"])
    print(f"  reed-pressure centroid pp {c_pp:.0f} Hz, ff {c_ff:.0f} Hz")


def hf_measures(x: np.ndarray, fs: float, f0: float) -> dict:
    """How much high frequency a sustained note holds: the energy above 1 / 2 / 4 kHz re the
    whole (dB); the share of the energy above 2 kHz lying on the harmonics (within 3 % of f0;
    the rest is breath noise or unlocked components)."""
    x = x - x.mean()
    nfft = 1 << int(np.ceil(np.log2(x.size)) + 1)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft)) ** 2
    f = np.fft.rfftfreq(nfft, 1 / fs)
    m = f > 0.5 * f0
    tot = sp[m].sum()
    out = {f"above_{k}k_db": 10 * math.log10(sp[f > 1e3 * k].sum() / tot) for k in (1, 2, 4)}
    hd = np.abs(f / f0 - np.round(f / f0)) * f0
    on = hd <= 0.03 * f0
    hi = f > 2000
    out["harmonic_share_above_2k"] = float(sp[hi & on].sum() / sp[hi].sum())
    return out


def hf_report() -> None:
    """``hf_measures`` over Bb1-F3 at pp / mf / ff: TinySOL, Philharmonia (MP3, trusted to ~5 kHz)
    and main (the model). Medians over the notes each source has."""
    from bassoon_pp_god import refine_f0

    rows = {(r["note"], r["dyn"]): r for r in json.loads((b.OUT / "main.json").read_text())["rows"]}
    sig = np.load(b.OUT / "main_signals.npz")
    print("source       dyn  n  | >1k dB  >2k dB  >4k dB | harmonic share >2k")
    for src in ("tinysol", "philharmonia", "main"):
        for dyn in ("pp", "mf", "ff"):
            acc = []
            for note in b.bn.FIRST_REGISTER:
                if src == "main":
                    r = rows.get((note, dyn))
                    if r is None or not _whole(r):
                        continue
                    x, fs = b._sustain(sig[f"{note}_{dyn}_radiated"], 48000, b.BODY_S), 48000.0
                else:
                    got = (b.tinysol if src == "tinysol" else b.philharmonia)(note, dyn)
                    if got is None:
                        continue
                    x, fs = got
                x = x[: int(1.0 * fs)]  # 1 s of sustain each, as the model's
                f0 = refine_f0(x, fs, b.hz(b.midi(note)), span_c=80.0)
                acc.append(hf_measures(x, fs, f0))
            if not acc:
                continue
            med = {k: float(np.median([a[k] for a in acc])) for k in acc[0]}
            print(
                f"{src:12} {dyn:3} {len(acc):2}  | {med['above_1k_db']:+6.1f}  "
                f"{med['above_2k_db']:+6.1f}  {med['above_4k_db']:+6.1f} | "
                f"{med['harmonic_share_above_2k']:17.2f}"
            )


def corners(run: str = "main") -> None:
    """Where a run's high frequencies are made: the reed flow and mouthpiece pressure high-passed
    at 1 kHz, the share of that energy within +-0.3 ms of the reed's shutting and reopening
    instants (S < 0.01 S0), against the share of the time those windows cover."""
    from scipy import signal

    rows = {
        (r["note"], r["dyn"]): r for r in json.loads((b.OUT / f"{run}.json").read_text())["rows"]
    }
    sig = np.load(b.OUT / f"{run}_signals.npz")
    fs = float(sig["fs_trace"])
    sos = signal.butter(4, 1000, "highpass", fs=fs, output="sos")
    print("note dyn closed | >1 kHz energy near shut / reopen: flow  pressure | time share")
    for note in ("B1", "D2", "F2", "C#3", "F3"):
        for dyn in ("pp", "mf", "ff"):
            r = rows.get((note, dyn))
            if r is None or not _whole(r):
                continue
            s = b._sustain(sig[f"{note}_{dyn}_reed_s0"], fs, b.BODY_S)
            win = np.zeros(s.size, bool)
            w = int(0.3e-3 * fs)
            for e in np.flatnonzero(np.diff((s < 0.01).astype(int)) != 0):
                win[max(e - w, 0) : e + w + 1] = True
            sh = []
            for key in ("flow", "mouthpiece"):
                h = signal.sosfiltfilt(sos, b._sustain(sig[f"{note}_{dyn}_{key}"], fs, b.BODY_S))
                sh.append(float((h[win] ** 2).sum() / (h**2).sum()))
            print(
                f"{note:4} {dyn}  {r['closed']:.2f}  | {sh[0]:.2f} {sh[1]:.2f} | {win.mean():.2f}"
            )


if __name__ == "__main__":
    if "--corners" in sys.argv:
        corners()
        sys.exit()
    if "--hf" in sys.argv:
        hf_report()
        sys.exit()
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="*")
    ap.add_argument("--run", nargs="*", default=[], help="b3 grid runs to measure instead")
    ap.add_argument("--tilt", nargs="*", default=[], help="b3 grid runs: pp's spectrum re ff")
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args()
    for r in a.tilt:
        tilt(r)
    for r in a.run:
        from_run(r)
    for nm in a.variants or ([] if a.run or a.tilt else list(VARIANTS)):
        probe(nm, VARIANTS[nm], a.jobs)
