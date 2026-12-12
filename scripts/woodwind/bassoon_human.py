"""The bassoon's human target (docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md, H0): levels and spectra
per note, pp / mf / ff, from every recorded set we have, and ours on the same measures. H1, the
diminuendo on the seam (``ramp``).

Sets (each set's own dynamic names; the summary over the first register, Bb1-F3, 20 notes; the
per-note values Bb1-B4 since 2026-12-08, for the practising player's upper notes; C5-D5 have no
harmonic under 500 Hz to measure the tilt against):

- TinySOL (Ircam SOL, 1996-99; one player): pp / mf / ff, one note per file, as recorded ('-N-N')
  else retuned ('-N-T..': a pitch shifter, level kept); the transposed ('R100') never.
- Iowa MIS (Max Wharton, Fox 601, anechoic, KM 84 at 1.5 m, with vibrato): pp / mf / ff chromatic
  runs, segmented here.
- RWC (No. 30 var. 1, Heckel): P / M / F chromatic runs Bb1-C5 with digital silence between notes.
- Philharmonia (MP3 64 kbit/s, trusted to ~5 kHz): piano / mezzo-forte (sparse) / fortissimo.

Measures, per note: the sustain's rms level (dB re the same set's ff of the same note), the band
tilt (``bassoon_reed_to_room.band_tilt``: the harmonics' power at 0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz re
theirs under 500 Hz) and its growth pp -> ff, the energy above 1 / 2 kHz re the whole
(``bassoon_pp_probe.hf_measures``). Whether a set's levels can be read as a range: each file's noise
floor (its quietest 50 ms) by dynamic; a set whose engineer raised the gain at pp shows a pp floor
above its ff floor by about that gain.

Ours: today's default (``reports/woodwind/bassoon/b3/main``: the radiated and the mouthpiece
pressure) and the seam on the tube (``deep_reed/play.json``, variant ``rig_qs``), the reed
pressure's own pp - ff beside the radiated.

    uv run python scripts/woodwind/bassoon_human.py target      # ~1 min; human/target.json
    uv run python scripts/woodwind/bassoon_human.py ramp        # ~15 min; human/h1_ramps.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_pp_probe as ppp  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/human"
REF = ROOT / "real instrument samples"
NOTES = tuple(bn.FIRST_REGISTER)  # the summary (H0's table)
# the per-note values: up to B4 (the tilt is re the harmonics under 500 Hz; C5-D5 have none)
ALL = tuple(n for n in bn.FULL_RANGE if b3.hz(b3.midi(n)) < 500.0)
DYNS = ("pp", "mf", "ff")
BANDS = ("0.5-1k", "1-1.4k", "1.4-2k", "2-4k")
HOP_S = 0.01


def _levels(x: np.ndarray, fs: float, hop_s: float = HOP_S) -> np.ndarray:
    hop = int(hop_s * fs)
    n = x.size // hop
    p = np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1)
    with np.errstate(divide="ignore"):
        return 10 * np.log10(p)


def floor_db(x: np.ndarray, fs: float) -> float:
    """The file's noise floor: its quietest 50 ms that isn't digital silence (dBFS)."""
    lv = _levels(x, fs, 0.05)
    lv = lv[np.isfinite(lv)]
    return float(lv.min()) if lv.size else float("nan")


def sustain(x: np.ndarray, fs: float) -> np.ndarray | None:
    """b3's rule: within 6 dB of the loud part's median, 0.1 s in from each end."""
    return b3._trim(x, fs)


def segments(x: np.ndarray, fs: float, n: int) -> list[tuple[int, int]] | None:
    """A chromatic run's notes: runs of 10 ms frames above a threshold (gaps under 80 ms bridged,
    runs under 0.25 s dropped). The threshold is searched from the loudest frame down until there
    are exactly ``n`` runs; None if no threshold gives n."""
    lv = _levels(x, fs)
    lv = np.where(np.isfinite(lv), lv, -300.0)
    top = lv.max()
    hop = int(HOP_S * fs)
    for drop in np.arange(10.0, 80.0, 1.0):
        on = lv > top - drop
        runs, i = [], 0
        while i < on.size:
            if on[i]:
                j = i
                while j < on.size and on[j]:
                    j += 1
                runs.append([i, j])
                i = j
            else:
                i += 1
        merged: list[list[int]] = []
        for r in runs:
            if merged and r[0] - merged[-1][1] < 8:
                merged[-1][1] = r[1]
            else:
                merged.append(r)
        merged = [r for r in merged if r[1] - r[0] >= 25]
        if len(merged) == n:
            return [(a * hop, b * hop) for a, b in merged]
    return None


def pitch_ok(x: np.ndarray, fs: float, nominal: float) -> bool:
    """The note is the nominal one, not a neighbour: the first ten harmonics' summed magnitude peaks
    within 60 c of nominal over +-250 c (catches a segmentation off by one)."""
    x = x - x.mean()
    nfft = 1 << int(math.ceil(math.log2(x.size)) + 2)
    sp = np.abs(np.fft.rfft(x * np.hanning(x.size), nfft))
    df = fs / nfft
    cs = np.arange(-250, 251, 5)
    sc = [sum(sp[int(round(k * nominal * 2 ** (c / 1200) / df))] for k in range(1, 11)) for c in cs]
    return abs(cs[int(np.argmax(sc))]) <= 60


def measures(x: np.ndarray, fs: float, note: str) -> dict | None:
    nominal = b3.hz(b3.midi(note))
    f0 = r2r.f0_of(x, fs, nominal)
    if f0 >= 500.0:  # no harmonic under 500 Hz to measure the tilt against (a sharp B4)
        return None
    hf = ppp.hf_measures(x, fs, f0)
    return {
        "level_db": 20 * math.log10(float(np.std(x)) + 1e-20),
        "tilt": r2r.band_tilt(x, fs, f0),
        "above_1k_db": hf["above_1k_db"],
        "above_2k_db": hf["above_2k_db"],
        "pitch_ok": pitch_ok(x, fs, nominal),
        "dur_s": x.size / fs,
    }


# ---- the sets -------------------------------------------------------------------------------


def _read(path: Path) -> tuple[np.ndarray, float]:
    import soundfile as sf

    x, fs = sf.read(path)
    return (x if x.ndim == 1 else x.mean(axis=1)), float(fs)


def tinysol() -> dict:
    d = REF / "TinySOL bassoon"
    out = {}
    for note in ALL:
        for dyn in DYNS:
            cands = sorted(d.glob(f"Bn-ord-{note}-{dyn}-N-*.wav"))
            cands = [p for p in cands if "R100" not in p.name]
            cands.sort(key=lambda p: (not p.name.endswith("-N-N.wav"), p.name))
            if not cands:
                continue
            x, fs = _read(cands[0])
            y = sustain(x, fs)
            if y is None:
                continue
            m = measures(y, fs, note)
            if m is None:
                continue
            m.update(file=cands[0].name, floor_db=floor_db(x, fs))
            out[(note, dyn)] = m
    return out


IOWA_FILES = {
    "pp": ("Bb1B1", "C2B2", "C3B3", "C4B4", "C5D5"),
    "mf": ("Bb1B1", "C2B2", "C3B3", "C4B4", "C5D5"),
    "ff": ("Bb1B1", "C2B2", "C3Bb3", "C4B4", "C5D5"),
}
IOWA_COUNT = {"Bb1B1": 2, "C2B2": 12, "C3B3": 12, "C3Bb3": 11, "C4B4": 12, "C5D5": 3}
IOWA_FIRST = {"Bb1B1": "A#1", "C2B2": "C2", "C3B3": "C3", "C3Bb3": "C3", "C4B4": "C4", "C5D5": "C5"}


def _note_name(m: int) -> str:
    return f"{b3.NAMES[m % 12]}{m // 12 - 1}"


def chromatic(x: np.ndarray, fs: float, first: str, count: int, src: str, dyn: str, out: dict,
              notes: dict) -> None:  # fmt: skip
    segs = segments(x, fs, count)
    fl = floor_db(x, fs)
    if segs is None:
        print(f"  {src} {dyn} {first}: no threshold gives {count} notes")
        return
    m0 = b3.midi(first)
    for k, (a, b) in enumerate(segs):
        note = _note_name(m0 + k)
        if note not in ALL:
            continue
        y = sustain(x[a:b], fs)
        if y is None:
            continue
        m = measures(y, fs, note)
        if m is None:
            continue
        m.update(floor_db=fl)
        out[(note, dyn)] = m
        notes.setdefault(dyn, []).append(note)


def iowa() -> dict:
    d = REF / "Iowa MIS bassoon"
    out: dict = {}
    seen: dict = {}
    for dyn, rngs in IOWA_FILES.items():
        for rng in rngs:
            x, fs = _read(d / f"Bassoon.{dyn}.{rng}.aiff")
            chromatic(x, fs, IOWA_FIRST[rng], IOWA_COUNT[rng], "Iowa", dyn, out, seen)
    return out


def rwc() -> dict:
    d = REF / "RWC bassoon/301"
    out: dict = {}
    seen: dict = {}
    for dyn, c in (("pp", "P"), ("mf", "M"), ("ff", "F")):
        x, fs = _read(d / f"301FGNO{c}.WAV")
        chromatic(x, fs, "A#1", 39, "RWC", dyn, out, seen)  # Bb1-C5
    return out


def philharmonia() -> dict:
    import soundfile as sf

    out = {}
    for note in ALL:
        nm = note.replace("#", "s")
        for dyn in DYNS:
            for length in ("15", "1", "05"):
                path = b3.PHIL / f"bassoon_{nm}_{length}_{b3.PHIL_DYN[dyn]}_normal.mp3"
                if path.exists():
                    break
            else:
                continue
            x, fs = sf.read(path)
            x = x if x.ndim == 1 else x.mean(axis=1)
            y = sustain(x, float(fs))
            if y is None or y.size < 0.2 * fs:
                continue
            m = measures(y, float(fs), note)
            if m is None:
                continue
            m.update(file=path.name, floor_db=floor_db(x, float(fs)))
            out[(note, dyn)] = m
    return out


# ---- ours -----------------------------------------------------------------------------------


def ours_default() -> dict:
    """Today's default reed (b3 'main'): the radiated sustain and the mouthpiece pressure (the reed
    pressure; its rms re ff is the range made inside the reed)."""
    rows = json.loads((b3.OUT / "main.json").read_text(encoding="utf-8"))["rows"]
    sig = np.load(b3.OUT / "main_signals.npz")
    fs_r = float(sig["fs_radiated"])
    out = {}
    for r in rows:
        if not all(g == "note" for g in r["regimes"]):
            continue
        k = f"{r['note']}_{r['dyn']}"
        x = b3._sustain(sig[f"{k}_radiated"], fs_r, b3.BODY_S)
        mp = np.asarray(sig[f"{k}_mouthpiece"], float)
        mp = mp[int(mp.size * b3.BODY_S / b3.DUR_S) :]
        m = measures(x, fs_r, r["note"])
        m["reed_db"] = 20 * math.log10(float(np.std(mp)) + 1e-20)
        out[(r["note"], r["dyn"])] = m
    return out


def ours_seam(variant: str = "rig_qs") -> dict:
    path = ROOT / "reports/woodwind/bassoon/deep_reed/play.json"
    rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    out = {}
    for r in rows:
        if r.get("variant") != variant or not r["whole"] or "tilt" not in r:
            continue
        out[(r["note"], r["dyn"])] = {
            "level_db": r["level_db"],
            "tilt": r["tilt"],
            "above_1k_db": r["above_1k_db"],
            "above_2k_db": r["above_2k_db"],
            "reed_db": 20 * math.log10(r["pr_rms_probe_pa"] + 1e-20),
            "pitch_ok": True,
        }
    return out


# ---- the table ------------------------------------------------------------------------------


def _stats(v: list[float]) -> dict | None:
    if not v:
        return None
    a = np.array(v, float)
    return {
        "median": float(np.median(a)),
        "q25": float(np.percentile(a, 25)),
        "q75": float(np.percentile(a, 75)),
        "min": float(a.min()),
        "max": float(a.max()),
        "n": int(a.size),
    }


def summarize(d: dict, ref_pp: dict | None = None) -> dict:
    """Per set: pp - ff and mf - ff levels, the bands' growth pp -> ff, the pp's tilt and energy
    above 1 / 2 kHz, notes with the right pitch at every dynamic compared (the first register)."""
    d = {k: v for k, v in d.items() if k[0] in NOTES}
    ok = {k: v for k, v in d.items() if v.get("pitch_ok", True)}
    res: dict = {}
    for lo in ("pp", "mf"):
        res[f"{lo}_re_ff_db"] = _stats(
            [
                ok[(n, lo)]["level_db"] - ok[(n, "ff")]["level_db"]
                for n in NOTES
                if (n, lo) in ok and (n, "ff") in ok
            ]  # fmt: skip
        )
        if any("reed_db" in v for v in ok.values()):
            res[f"reed_{lo}_re_ff_db"] = _stats(
                [
                    ok[(n, lo)]["reed_db"] - ok[(n, "ff")]["reed_db"]
                    for n in NOTES
                    if (n, lo) in ok and (n, "ff") in ok
                ]  # fmt: skip
            )
    for i, b in enumerate(BANDS):
        res[f"grow_{b}_db"] = _stats(
            [
                ok[(n, "ff")]["tilt"][i] - ok[(n, "pp")]["tilt"][i]
                for n in NOTES
                if (n, "pp") in ok and (n, "ff") in ok
            ]  # fmt: skip
        )
    for dyn in DYNS:
        res[f"{dyn}_tilt_db"] = [
            _stats([ok[(n, dyn)]["tilt"][i] for n in NOTES if (n, dyn) in ok])
            for i in range(len(BANDS))
        ]
        for k in ("above_1k_db", "above_2k_db"):
            res[f"{dyn}_{k}"] = _stats([ok[(n, dyn)][k] for n in NOTES if (n, dyn) in ok])
    if ref_pp is not None:  # pp brightness re a reference set's pp, note by note
        for dyn in DYNS:
            for k in ("above_1k_db", "above_2k_db"):
                res[f"{dyn}_{k}_re_tinysol"] = _stats(
                    [
                        ok[(n, dyn)][k] - ref_pp[(n, dyn)][k]
                        for n in NOTES
                        if (n, dyn) in ok and (n, dyn) in ref_pp
                    ]  # fmt: skip
                )
            res[f"{dyn}_tilt_1-1.4k_re_tinysol"] = _stats(
                [
                    ok[(n, dyn)]["tilt"][1] - ref_pp[(n, dyn)]["tilt"][1]
                    for n in NOTES
                    if (n, dyn) in ok and (n, dyn) in ref_pp
                ]  # fmt: skip
            )
    res["floors_db"] = {
        dyn: _stats([v["floor_db"] for (n, dd), v in d.items() if dd == dyn and "floor_db" in v])
        for dyn in DYNS
    }
    res["pitch_bad"] = sorted(f"{n} {dd}" for (n, dd), v in d.items() if not v.get("pitch_ok", 1))
    res["notes"] = {dyn: sum(1 for (n, dd) in ok if dd == dyn) for dyn in DYNS}
    return res


def _fmt(s: dict | None) -> str:
    if not s:
        return "-"
    return f"{s['median']:+.1f} [{s['q25']:+.1f}, {s['q75']:+.1f}] n{s['n']}"


def target(seam_variants: list[str], out_name: str = "target") -> None:
    sets = {
        "TinySOL": tinysol(),
        "Iowa": iowa(),
        "RWC": rwc(),
        "Philharmonia": philharmonia(),
    }
    ours = {"default": ours_default()}
    if seam_variants == ["rig_qs"]:
        ours["seam"] = ours_seam("rig_qs")  # the H0 table's name for it
    else:
        ours.update({v: ours_seam(v) for v in seam_variants})
    ts = sets["TinySOL"]
    summ = {k: summarize(v, ts) for k, v in {**sets, **ours}.items()}
    # across the human sets: the per-note values pooled
    pooled: dict = {}
    for name in sets:
        for k, v in sets[name].items():
            pooled[(f"{name}:{k[0]}", k[1])] = v
    keys = ("pp_re_ff_db", "mf_re_ff_db", "grow_1-1.4k_db", "grow_2-4k_db")
    print(
        "set           | pp re ff            | mf re ff            | 1-1.4k growth       "
        "| 2-4k growth"
    )
    for name, s in summ.items():
        print(f"{name:13} | " + " | ".join(f"{_fmt(s.get(k)):19}" for k in keys))
    print("\nbrightness re TinySOL (same note, same dynamic): >1k, >2k, 1-1.4k tilt")
    for name, s in summ.items():
        print(
            f"{name:13} | pp {_fmt(s.get('pp_above_1k_db_re_tinysol'))} "
            f"{_fmt(s.get('pp_above_2k_db_re_tinysol'))} {_fmt(s.get('pp_tilt_1-1.4k_re_tinysol'))}"
            f" | ff {_fmt(s.get('ff_above_1k_db_re_tinysol'))}"
        )
    print("\nnoise floors by dynamic (dBFS, the quietest 50 ms of each file)")
    for name in sets:
        f = summ[name]["floors_db"]
        print(f"{name:13} | " + " | ".join(f"{d} {_fmt(f[d])}" for d in DYNS))
        if summ[name]["pitch_bad"]:
            print(f"{'':13}   wrong pitch (dropped): {summ[name]['pitch_bad']}")
    print("\nours: the reed pressure's own range")
    for name in ours:
        s = summ[name]
        print(f"{name:13} | reed pp re ff {_fmt(s.get('reed_pp_re_ff_db'))}, "
              f"mf {_fmt(s.get('reed_mf_re_ff_db'))}")  # fmt: skip
    per_note = {
        name: {f"{n} {d}": v for (n, d), v in dd.items()} for name, dd in {**sets, **ours}.items()
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{out_name}.json").write_text(
        json.dumps({"summary": summ, "per_note": per_note}, indent=1, default=float),
        encoding="utf-8",
        newline="\n",
    )


# ---- H1: the diminuendo on the seam ---------------------------------------------------------

RAMP_HOLD_S = 0.6  # the tongued attack (b3.attack, its overshoot falls by ~0.3 s) and a hold
RAMP_TAIL_S = 0.4
WIN_S = 0.25


def _breath(t: np.ndarray, p0: float, p1: float, fall_s: float) -> np.ndarray:
    """The diminuendo's breath: b3's tongued attack at p0, held to RAMP_HOLD_S, then linear to p1
    over fall_s, then held."""
    mouth, _ = _ORIG_ATTACK(t, p0, "tongued")
    u = np.clip((t - RAMP_HOLD_S) / fall_s, 0.0, 1.0)
    return mouth * (1.0 - u * (1.0 - p1 / p0))


_ORIG_ATTACK = b3.attack


def ramp_one(args: tuple) -> dict:
    """One diminuendo on the seam reed (``bassoon_shell_onset.SEAM``: the converged seam, the rig's
    lip at 10.75 mm, the note's lip force at ``lip_dyn``, b3 'paired'), from b3's ``start_dyn``
    breath (Fuks's Bn1) down to ``end_frac`` of it over ``fall_s``. Per 0.25 s window: the breath,
    the regime and cents (the mouthpiece pressure), the radiated level, its brightness, the shut
    share and the opening's minimum (x today's S0, as the deep-reed reports), the reed pressure's
    rms at 35 mm re the breath."""
    note, lip_dyn, start_dyn, fall_s, end_frac = args
    import bassoon_reed_check as chk
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp
    from scipy import signal

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.air import FS_SIM, RHO, C

    m = b3.midi(note)
    p0 = b3.breath_pa(m, start_dyn)
    p1 = end_frac * p0
    lip_n = b3.lip_force_n(m, lip_dyn, "paired")
    dur = RAMP_HOLD_S + fall_s + RAMP_TAIL_S
    b3.attack = lambda t, pm, kind="tongued": (  # this worker's runs only
        _breath(t, p0, p1, fall_s),
        _ORIG_ATTACK(t, p0, "tongued")[1],
    )
    var = dict(so.SEAM)
    k_lip = var.pop("k_lip")
    sr = sp.build(lip_n, False, k_lip=k_lip, var=var)
    sr.reset()
    sp._DEEP["reed"] = sr
    channel = b3.main_bassoon().reed_channel_m3()
    pump = RHO * C * C * abs(sr.vol_compliance_m3_pa)
    lump = max(br.GROTHE_VEQ_M3 - channel - pump, 0.0)
    kw = {"s0_m2": sr.flow_area_rest, "volume_m3": lump}
    r = b3.play(note, start_dyn, lip_n=lip_n, dur_s=dur, full=True, reed_kw=kw, veq=False)
    today = br.embouchure(lip_n)
    s = np.asarray(r["reed_s0_full"], float) * sr.flow_area_rest / today.s0_m2
    mp = np.asarray(r["mouthpiece_full"], float)
    probe = np.asarray(r["probe_full"], float)
    rad = np.asarray(r["radiated"], float)
    fs_rad = FS_SIM / 2
    t_full = np.arange(mp.size) / FS_SIM
    mouth = _breath(t_full, p0, p1, fall_s)
    mpd = signal.decimate(mp, b3.DEC, ftype="fir")
    fs_d = FS_SIM / b3.DEC
    rows = []
    t = 0.5
    while t + WIN_S <= dur + 1e-9:
        i, j = int(t * FS_SIM), int((t + WIN_S) * FS_SIM)
        seg = mpd[int(t * fs_d) : int((t + WIN_S) * fs_d)]
        seg = seg - seg.mean()
        pm_w = float(mouth[i:j].mean())
        x = rad[int(t * fs_rad) : int((t + WIN_S) * fs_rad)]
        row = {"t_s": t + WIN_S / 2, "pm_pa": pm_w,
               "level_db": 20 * math.log10(float(np.std(x)) + 1e-20),
               "prms_over_pm": float(np.std(probe[i:j])) / pm_w,
               "closed": float(np.mean(s[i:j] < b3.CLOSED_REL)),
               "open_min": float(s[i:j].min()), "open_mean": float(s[i:j].mean())}  # fmt: skip
        if np.sqrt(np.mean(seg**2)) < max(0.02 * pm_w, 5.0):
            row.update(regime="silent", cents=None)
        else:
            f0, _ = chk.harmonic_f0(seg, fs_d, fmin=0.6 * b3.hz(m))
            c = 1200 * math.log2(f0 / b3.hz(m)) if math.isfinite(f0) else None
            row.update(regime=b3.regime(c if c is not None else math.nan), cents=c)
            if row["regime"] == "note":
                f0r = r2r.f0_of(x, fs_rad, b3.hz(m))
                row["tilt"] = r2r.band_tilt(x, fs_rad, f0r)
                row.update(ppp.hf_measures(x, fs_rad, f0r))
        rows.append(row)
        t += WIN_S
    return {"note": note, "lip_dyn": lip_dyn, "lip_n": lip_n, "start_dyn": start_dyn,
            "p0_pa": p0, "p1_pa": p1, "fall_s": fall_s, "rows": rows}  # fmt: skip


def quietest(run: dict) -> dict | None:
    """The quietest held state before the fold: over the windows from the fall's start, the run of
    'note' windows (|cents| < 60, the tuning's slack aside) until the first that isn't; its quietest
    window."""
    held, broke = [], False
    for w in run["rows"]:
        if w["t_s"] < RAMP_HOLD_S:
            continue
        if w["regime"] != "note":
            broke = True
            break
        held.append(w)
    if broke and held:  # the last 'note' window before the break is the note dying (its rms
        held = held[:-1]  # falls 1.5 -> 0.2 x pm inside it, H1 2026-12-08), not a held state
    if not held:
        return None
    q = min(held, key=lambda w: w["level_db"])
    return {**q, "fold_pa": held[-1]["pm_pa"], "start_level_db": held[0]["level_db"]}


def ramp(notes: list[str], lips: list[str], fall_s: float, end_frac: float, jobs: int,
         tag: str) -> None:  # fmt: skip
    import time
    from concurrent.futures import ProcessPoolExecutor

    tasks = [(n, lp, "mf", fall_s, end_frac) for lp in lips for n in notes]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        runs = list(ex.map(ramp_one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    path = OUT / "h1_ramps.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    d[tag] = runs
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
    ramp_report(tag)


def ramp_report(tag: str) -> None:
    runs = json.loads((OUT / "h1_ramps.json").read_text(encoding="utf-8"))[tag]
    play = json.loads((ROOT / "reports/woodwind/bassoon/deep_reed/play.json").read_text("utf-8"))
    seam = {(r["note"], r["dyn"]): r for r in play["rows"]
            if r.get("variant") == "rig_qs" and r["whole"]}  # fmt: skip
    ts = tinysol()
    print("note lip | start kPa | fold kPa | quietest: kPa  re seam ff  re seam pp | shut  min | "
          ">1k re TS pp  1-1.4k re TS pp | prms/pm")  # fmt: skip
    acc: dict = {}
    for run in runs:
        q = quietest(run)
        n = run["note"]
        ff = seam.get((n, "ff"), {}).get("level_db")
        pp = seam.get((n, "pp"), {}).get("level_db")
        if q is None:
            print(f"{n:4} {run['lip_dyn']:3} | no held note")
            continue
        tp = ts.get((n, "pp"))
        re_ff = q["level_db"] - ff if ff is not None else math.nan
        re_pp = q["level_db"] - pp if pp is not None else math.nan
        b1 = q["above_1k_db"] - tp["above_1k_db"] if tp and "above_1k_db" in q else math.nan
        bt = q["tilt"][1] - tp["tilt"][1] if tp and "tilt" in q else math.nan
        a = acc.setdefault(
            run["lip_dyn"], {"re_ff": [], "b1": [], "bt": [], "shut": [], "fold": []}
        )
        a["re_ff"].append(re_ff)
        a["b1"].append(b1)
        a["bt"].append(bt)
        a["shut"].append(q["closed"])
        a["fold"].append(q["fold_pa"] / run["p0_pa"])
        print(
            f"{n:4} {run['lip_dyn']:3} | {run['p0_pa'] / 1e3:5.2f}     | "
            f"{q['fold_pa'] / 1e3:5.2f}    "
            f"| {q['pm_pa'] / 1e3:5.2f}  {re_ff:+6.1f}      {re_pp:+6.1f}     | {q['closed']:.2f} "
            f"{q['open_min']:5.2f} | {b1:+6.1f}        {bt:+6.1f}          | "
            f"{q['prms_over_pm']:.2f}"
        )
    for lp, a in acc.items():
        med = {k: float(np.nanmedian(v)) for k, v in a.items()}
        print(f"lip {lp}: n {len(a['re_ff'])}, quietest re seam ff {med['re_ff']:+.1f} dB, "
              f">1k re TS pp {med['b1']:+.1f}, 1-1.4k re TS pp {med['bt']:+.1f}, "
              f"shut {med['shut']:.2f}, fold at {med['fold']:.2f} x the mf breath")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["target", "ramp", "ramp-report"])
    ap.add_argument("--seam", nargs="+", default=["rig_qs"],
                    help="the seam's variants in deep_reed/play.json")  # fmt: skip
    ap.add_argument("--name", default="target", help="the summary's file (target: H0's)")
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--lips", nargs="+", default=["mf", "pp"], help="the lip force's dynamic")
    ap.add_argument("--fall-s", type=float, default=4.0)
    ap.add_argument("--end-frac", type=float, default=0.25, help="the breath's end re mf")
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--tag", default="mf_fall4")
    a = ap.parse_args()
    if a.cmd == "target":
        target(a.seam, a.name)
    elif a.cmd == "ramp":
        ramp(a.notes, a.lips, a.fall_s, a.end_frac, a.jobs, a.tag)
    else:
        ramp_report(a.tag)


if __name__ == "__main__":
    main()
