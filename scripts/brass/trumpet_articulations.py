"""The trumpet's articulations against the Philharmonia trumpeter's
(docs/brass/TRUMPET_PLAN.md "Articulations"; `real instrument samples/Philharmonia trumpet/`, its
README: one player, one fairly dry room, exercises that each demonstrate one articulation).

The same measures on his files and on our renders of invented exercises (never his notes: the
recording is a reference, not a template):

- notes found from the sound alone: a level dip of ``DIP_DB`` or more (a 4 ms level every 1 ms)
  or a pitch change starts a note;
- per note: its spacing to the next (``ioi_ms``), how long it sounds within 12 dB of its own held
  level (``sound_ms``, and as a share of the spacing), the dip before the next note (``dip_db``),
  the attack's rise from -20 to -6 dB re the held level (``rise_ms``), the fall from -3 to -15 dB
  at its end (``fall_ms``), the attack's peak over the held level (``accent_db``), the 2-8 kHz
  band re the whole at the attack re the held note (``flash_db``);
- flutter: the level's modulation inside a note, its rate (12-50 Hz) and depth;
- trills, tremolo: the pitch's alternation, its rate, interval and the time before it starts;
- double / triple tonguing: the notes' level and rise by their place in the group (t, k);
- swells (the crescendo and cresc-decresc notes): the level's range and where it peaks.

    uv run python scripts/brass/trumpet_articulations.py refs
    uv run python scripts/brass/trumpet_articulations.py run [ART ...] [--listen]
    uv run python scripts/brass/trumpet_articulations.py table

-> reports/brass/trumpet/articulations/refs.json, ours.json, listen/*.wav (-20 LUFS)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.performance import align  # noqa: E402

PHIL = ROOT / "real instrument samples" / "Philharmonia trumpet" / "trumpet"
OUT = ROOT / "reports" / "brass" / "trumpet" / "articulations"
ARTS = ("staccato", "staccatissimo", "tenuto", "nonlegato", "tongued-slur", "double-tonguing",
        "triple-tonguing", "fluttertonguing", "tremolo", "minor-trill", "glissando")  # fmt: skip
DIP_DB = 4.0
FLOOR_DB = 30.0  # under the take's loud level by this much: silence


def level(x: np.ndarray, fs: float, win_s: float = 0.004, hop_s: float = 0.001):
    w, hop = max(int(win_s * fs), 1), int(round(hop_s * fs))
    p = np.convolve(np.asarray(x, float) ** 2, np.ones(w) / w, "same")[::hop]
    return 10 * np.log10(np.maximum(p, 1e-16))


def band_level(x: np.ndarray, fs: float, lo: float, hi: float) -> np.ndarray:
    sos = signal.butter(4, (lo, min(hi, 0.45 * fs)), "bandpass", fs=fs, output="sos")
    return level(signal.sosfilt(sos, x), fs)


def _cross(seg: np.ndarray, lv: float, rising: bool) -> float | None:
    k = np.flatnonzero(seg >= lv if rising else seg <= lv)
    if not k.size:
        return None
    i = int(k[0])
    if i == 0 or seg[i] == seg[i - 1]:
        return float(i)
    return i - 1 + (lv - seg[i - 1]) / (seg[i] - seg[i - 1])


def notes_of(x: np.ndarray, fs: float, min_ms: float = 35.0) -> list[dict]:
    """The notes of a take, from the sound alone (times in ms; see the module's docstring)."""
    lv = level(x, fs)
    sm = signal.savgol_filter(lv, 9, 2)
    top = float(np.percentile(lv, 95))
    on = sm > top - FLOOR_DB
    trk = align.pitch_track(x, fs, fmin=140.0, fmax=1600.0, hop_s=0.005)
    pit = np.interp(np.arange(lv.size) * 1e-3, trk.t_s, np.nan_to_num(trk.midi, nan=0.0))
    # boundaries: silence edges, level dips, pitch changes
    cuts = set(np.flatnonzero(np.diff(on.astype(int)) != 0).tolist()) | {0, lv.size - 1}
    mins, _ = signal.find_peaks(-sm, prominence=DIP_DB, distance=int(min_ms))
    cuts |= {int(k) for k in mins if on[k]}
    step = np.abs(pit[20:] - pit[:-20])  # a pitch change over 20 ms
    pk, _ = signal.find_peaks(step, height=0.7, distance=int(min_ms))
    for k in pk:
        k = int(k) + 10
        if on[k] and pit[k - 15] > 1 and pit[min(k + 15, pit.size - 1)] > 1 \
                and not any(abs(k - c) < 30 for c in cuts):  # fmt: skip
            cuts.add(k)
    cuts = sorted(cuts)
    hi = band_level(x, fs, 2000.0, 8000.0) - lv
    out = []
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        if b - a < min_ms or np.mean(on[a:b]) < 0.5:
            continue
        seg = sm[a:b]
        held = float(np.median(np.sort(seg)[seg.size // 2 :]))
        i0 = _cross(seg - held, -12.0, True)
        k1 = np.flatnonzero(seg >= held - 12.0)
        if i0 is None or not k1.size:
            continue
        mid = slice(a + int(0.3 * (b - a)), a + int(0.8 * (b - a)))
        pm = pit[mid]
        pm = pm[pm > 1]
        row = {"t_ms": a + i0, "end_ms": float(a + k1[-1]), "held_db": held,
               "sound_ms": float(k1[-1] - i0),
               "midi": float(np.median(pm)) if pm.size else float("nan"),
               "a": a, "b": b}  # fmt: skip
        pre = sm[max(a - 15, 0) : a + 15].min()
        row["dip_before_db"] = held - float(pre)
        i20, i6 = _cross(seg - held, -20.0, True), _cross(seg - held, -6.0, True)
        row["rise_ms"] = float(i6 - i20) if held - pre >= 12.0 and i20 is not None \
            and i6 is not None and i6 >= i20 else float("nan")  # fmt: skip
        tail = sm[a + int(k1[-1]) - min(int(k1[-1]), 60) : min(b + 40, sm.size)] - held
        j3 = np.flatnonzero(tail >= -3.0)
        f15 = _cross(tail[j3[-1] :], -15.0, False) if j3.size else None
        row["fall_ms"] = float(f15) if f15 is not None else float("nan")
        n_att = min(60, b - a)
        row["accent_db"] = float(sm[a : a + n_att].max() - held)
        row["flash_db"] = float(hi[a : a + n_att].max() - np.median(hi[mid])) \
            if mid.stop > mid.start else float("nan")  # fmt: skip
        out.append(row)
    for k, r in enumerate(out):
        nxt = out[k + 1] if k + 1 < len(out) else None
        joined = nxt is not None and nxt["a"] - r["b"] < 400
        r["ioi_ms"] = float(nxt["t_ms"] - r["t_ms"]) if joined else float("nan")
        r["share"] = r["sound_ms"] / r["ioi_ms"] if joined else float("nan")
        r["dip_db"] = nxt["dip_before_db"] if joined else float("nan")
    return out


def med(rows: list[dict], key: str) -> float | None:
    v = [r[key] for r in rows if np.isfinite(r.get(key, float("nan")))]
    return round(float(np.median(v)), 2) if v else None


def iqr(rows: list[dict], key: str) -> list[float] | None:
    v = [r[key] for r in rows if np.isfinite(r.get(key, float("nan")))]
    return [round(float(np.percentile(v, q)), 2) for q in (25, 75)] if v else None


NOTE_KEYS = ("ioi_ms", "sound_ms", "share", "dip_db", "rise_ms", "fall_ms", "accent_db",
             "flash_db")  # fmt: skip


def summary(rows: list[dict]) -> dict:
    s = {"notes": len(rows)}
    for k in NOTE_KEYS:
        s[k] = med(rows, k)
        s[k + "_iqr"] = iqr(rows, k)
    return s


def groups(rows: list[dict], n: int) -> dict:
    """Fast tongued notes in groups of ``n`` (double: t k; triple: t t k or t k t): the notes'
    held level and rise by place in the group, re the group's first, over runs of even spacing
    (a run starts after a spacing over 1.6 x the median)."""
    ioi = np.array([r["ioi_ms"] for r in rows])
    m = np.nanmedian(ioi)
    place, k = [], 0
    for r in rows:
        place.append(k % n)
        k = 0 if not np.isfinite(r["ioi_ms"]) or r["ioi_ms"] > 1.6 * m else k + 1
    out = {"rate_hz": round(1e3 / float(m), 2)}
    for j in range(n):
        sel = [r for r, p in zip(rows, place, strict=True) if p == j]
        first = [r for r, p in zip(rows, place, strict=True) if p == 0]
        out[f"place{j}"] = {
            "held_db_re_first": round(float(np.median([r["held_db"] for r in sel])
                                            - np.median([r["held_db"] for r in first])), 2),
            "sound_ms": med(sel, "sound_ms"), "dip_db": med(sel, "dip_before_db"),
            "accent_db": med(sel, "accent_db"), "n": len(sel)}  # fmt: skip
    return out


def flutter(x: np.ndarray, fs: float, rows: list[dict]) -> dict:
    """The level's modulation inside the notes: the strongest line in 12-50 Hz of each note's
    level (its middle, the slow trend out), its rate and depth (dB peak to peak of that line)."""
    lv = level(x, fs, win_s=0.008)
    # the sounding stretches from a level slow enough not to follow the roll (the notes found
    # from dips split on the roll itself)
    slow = signal.savgol_filter(level(x, fs, win_s=0.1), 101, 2)
    on = np.concatenate(([0], (slow > np.percentile(slow, 95) - 12.0).astype(int), [0]))
    edges = np.flatnonzero(np.diff(on))
    rates, depths, prom, swing = [], [], [], []
    for a, b in zip(edges[::2] + 60, edges[1::2] - 60, strict=True):
        if b - a < 150:
            continue
        seg = lv[a:b]
        seg = seg - signal.savgol_filter(seg, min(151, (seg.size // 2) * 2 - 1), 2)
        swing.append(float(np.percentile(seg, 95) - np.percentile(seg, 5)))
        sp = np.abs(np.fft.rfft(seg * np.hanning(seg.size), 4096))
        fr = np.fft.rfftfreq(4096, 1e-3)
        band = (fr >= 12) & (fr <= 50)
        j = np.flatnonzero(band)[np.argmax(sp[band])]
        rates.append(float(fr[j]))
        depths.append(float(4 * sp[j] / np.sum(np.hanning(seg.size))))  # a sine's peak to peak
        prom.append(float(sp[j] / np.median(sp[(fr > 8) & (fr < 80)])))
    if not rates:
        return {}
    return {"rate_hz": round(float(np.median(rates)), 1),
            "rate_iqr": [round(float(np.percentile(rates, q)), 1) for q in (25, 75)],
            "depth_db": round(float(np.median(depths)), 2),
            "swing_db": round(float(np.median(swing)), 2),
            "prominence": round(float(np.median(prom)), 1), "notes": len(rates)}  # fmt: skip


def trill(x: np.ndarray, fs: float) -> dict:
    """A note with a trill or tremolo: the pitch's alternation (2.5 ms frames), its rate, the two
    pitches (the 15th / 85th percentile of the alternating stretch), the time before it starts
    and the level's dip at each change."""
    trk = align.pitch_track(x, fs, fmin=140.0, fmax=1600.0, hop_s=0.0025)
    p = trk.midi.copy()
    ok = np.isfinite(p)
    if ok.sum() < 40:
        return {}
    t = trk.t_s[ok]
    p = signal.medfilt(p[ok], 9)  # a change holds 20 ms (the attack's stray frames are not one)
    lo, hi = np.percentile(p, 15), np.percentile(p, 85)
    if hi - lo < 0.5:
        return {"interval": round(float(hi - lo), 2)}
    mid = 0.5 * (lo + hi)
    up = p > mid
    ch = np.flatnonzero(np.diff(up.astype(int)) != 0)
    if ch.size < 4:
        return {"interval": round(float(hi - lo), 2), "changes": int(ch.size)}
    gaps = np.diff(t[ch])
    lv = level(x, fs)
    dips = []
    for c in ch[1:-1]:
        i = int(t[c] * 1e3)
        dips.append(float(np.median(lv[max(i - 60, 0) : i + 60]) - lv[max(i - 8, 0) : i + 8].min()))
    return {"interval": round(float(hi - lo), 2), "lower": round(float(lo), 2),
            "rate_hz": round(float(0.5 / np.median(gaps)), 2),  # a full cycle is two changes
            "rate_first_hz": round(float(0.5 / np.median(gaps[:4])), 2),
            "rate_last_hz": round(float(0.5 / np.median(gaps[-4:])), 2),
            "starts_ms": round(float((t[ch[0]] - t[0]) * 1e3)),
            "changes": int(ch.size), "upper_share": round(float(np.mean(up[ch[0] : ch[-1]])), 2),
            "dip_db": round(float(np.median(dips)), 1) if dips else None}  # fmt: skip


def glide(x: np.ndarray, fs: float) -> dict:
    """A glissando: the pitch's largest steady move (2.5 ms frames): from, to, how long, and the
    level through it re the notes either side."""
    trk = align.pitch_track(x, fs, fmin=140.0, fmax=1600.0, hop_s=0.0025)
    ok = np.isfinite(trk.midi)
    if ok.sum() < 40:
        return {}
    t, p = trk.t_s[ok], signal.medfilt(trk.midi[ok], 9)
    lo, hi = np.percentile(p, 5), np.percentile(p, 95)
    a = np.flatnonzero(np.abs(p - p[:40].mean()) > 0.5)
    if not a.size:
        return {"interval": round(float(hi - lo), 2)}
    start, end_p = a[0], p[-40:].mean()
    b = np.flatnonzero(np.abs(p[start:] - end_p) < 0.5)
    stop = start + (b[0] if b.size else p.size - start - 1)
    lv = level(x, fs)
    i0, i1 = int(t[start] * 1e3), int(t[stop] * 1e3)
    ref_ = float(np.median(lv[max(i0 - 300, 0) : i0]))
    return {"from": round(float(p[:40].mean()), 2), "to": round(float(end_p), 2),
            "glide_ms": round(float((t[stop] - t[start]) * 1e3)),
            "level_db": round(float(np.median(lv[i0 : max(i1, i0 + 1)]) - ref_), 1),
            "before_ms": round(float((t[start] - t[0]) * 1e3))}  # fmt: skip


def swell(x: np.ndarray, fs: float) -> dict:
    """A held note with a level shape: its range (the 20 ms level's 5th to 95th percentile over
    the sounding part), where it peaks (share of the note), the level at the start and end re the
    peak, and the 2-8 kHz band's change from the quietest to the loudest fifth."""
    lv = level(x, fs, win_s=0.02)
    on = np.flatnonzero(lv > lv.max() - 40)
    a, b = int(on[0]) + 30, int(on[-1]) - 30
    seg = signal.savgol_filter(lv[a:b], 51, 2)
    hi = band_level(x, fs, 2000.0, 8000.0)[a:b] - lv[a:b]
    order = np.argsort(seg)
    n5 = max(seg.size // 5, 1)
    return {"seconds": round((b - a) * 1e-3, 2),
            "range_db": round(float(np.percentile(seg, 95) - np.percentile(seg, 5)), 1),
            "peak_at": round(float(np.argmax(seg) / seg.size), 2),
            "start_db": round(float(seg[:50].mean() - seg.max()), 1),
            "end_db": round(float(seg[-50:].mean() - seg.max()), 1),
            "bright_db": round(
                float(np.median(hi[order[-n5:]]) - np.median(hi[order[:n5]])), 1)}  # fmt: skip


def measure(x: np.ndarray, fs: float, art: str) -> dict:
    if art in ("minor-trill", "tremolo", "trill"):
        return {"trill": trill(x, fs)}
    if art == "glissando":
        return {"glide": glide(x, fs)}
    if art in ("crescendo", "cresc-decresc"):
        return {"swell": swell(x, fs)}
    rows = notes_of(x, fs)
    res = {"summary": summary(rows)}
    if art == "double-tonguing":
        res["groups"] = groups(rows, 2)
    elif art == "triple-tonguing":
        res["groups"] = groups(rows, 3)
    elif art == "fluttertonguing":
        res["flutter"] = flutter(x, fs, rows)
    return res


def _ref(path_art):
    import soundfile as sf

    path, art = path_art
    x, fs = sf.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return Path(path).stem, art, measure(x, fs, art)


def pool(vals: list[dict]) -> dict:
    """The median over files of each number (lists: element by element)."""
    out = {}
    for k in vals[0]:
        v = [d[k] for d in vals if d.get(k) is not None]
        if not v:
            out[k] = None
        elif isinstance(v[0], dict):
            out[k] = pool(v)
        elif isinstance(v[0], list):
            out[k] = [round(float(np.median([q[i] for q in v])), 2) for i in range(len(v[0]))]
        else:
            out[k] = round(float(np.median(v)), 2)
    return out


def step_refs(workers: int) -> None:
    jobs = []
    for art in ARTS:
        jobs += [(str(f), art) for f in sorted(PHIL.glob(f"*_phrase_*_{art}.mp3"))]
    for art in ("crescendo", "cresc-decresc"):
        jobs += [(str(f), art) for f in sorted(PHIL.glob(f"*_{art}_normal.mp3"))]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_ref, jobs, chunksize=1))
    res: dict = {}
    for stem, art, m in got:
        res.setdefault(art, {})[re.sub(r"^trumpet_", "", stem)] = m
    out = {}
    for art, files in res.items():
        full = [m for m in files.values() if all(v for v in m.values())]
        out[art] = {"files": files, "pooled": pool(full) if full else {}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "refs.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    show(out, "Philharmonia")


def show(res: dict, who: str) -> None:
    print(f"== {who}")
    for art, d in res.items():
        p = d.get("pooled") or {}
        if "summary" in p:
            s = p["summary"]
            print(f"{art:16s} {len(d['files'])} files: spacing {s['ioi_ms']} ms, sounds "
                  f"{s['sound_ms']} ms ({s['share']}), dip {s['dip_db']} dB, rise {s['rise_ms']} "
                  f"ms, fall {s['fall_ms']} ms, accent {s['accent_db']} dB, flash "
                  f"{s['flash_db']} dB")  # fmt: skip
        for k in ("groups", "flutter", "trill", "glide", "swell"):
            if k in p:
                print(f"{art:16s} {len(d['files'])} files, {k}: {json.dumps(p[k])}")
        if not p:
            print(f"{art:16s} {len(d['files'])} files: nothing measured")


# --- our exercises --------------------------------------------------------------------------

# Invented lines (concert pitch), one per articulation: a figure of steps and small leaps around a
# note at about his exercises' pace, every note carrying the mark. Not his notes.
FIGURE = (0, 2, 4, 5, 4, 2, 0, -3, 0, 5, 7, 5)
BASES = (58, 65, 70)  # Bb3, F4, Bb4
MARK = {"staccato": "stacc", "staccatissimo": "stmo", "tenuto": "ten", "nonlegato": "nonleg",
        "tongued-slur": "leg", "normal": "", "accent": "acc", "marcato": "marc",
        "sforzando": "sfz", "forte-piano": "fp", "fluttertonguing": "flz nonleg"}  # fmt: skip
SPACING = {
    "staccato": 0.41,
    "staccatissimo": 0.46,
    "tenuto": 0.46,
    "nonlegato": 0.42,
    "tongued-slur": 0.44,
    "fluttertonguing": 0.49,
}  # his median spacings, s
OURS = ("normal", "staccato", "staccatissimo", "tenuto", "nonlegato", "tongued-slur",
        "double-tonguing", "triple-tonguing", "fluttertonguing", "minor-trill", "tremolo",
        "crescendo", "cresc-decresc", "accent", "marcato", "sforzando", "forte-piano",
        "vibrato")  # fmt: skip


def exercise(art: str, base: int, dyn: str = "mf"):
    """The line for an articulation around ``base`` (trumpet_player.LineNote's)."""
    from tutti.brass import trumpet_lab as lab
    from tutti.brass import trumpet_player as tp

    v = lab.DYNAMICS[dyn]
    if art in ("double-tonguing", "triple-tonguing"):
        n, sp = (4, 0.095) if art.startswith("double") else (3, 0.089)  # his rates
        out, t = [], 0.3
        for deg in (0, 2, 4, 5, 4, 2, 0, 0):
            for _ in range(n):
                out.append(tp.LineNote(base + deg, t, sp, False, v))
                t += sp
        out[-1].dur_s = 0.5
        return out
    if art in ("minor-trill", "tremolo"):
        iv = 1 if art == "minor-trill" else 4
        rate = tp.TRILL_HZ if art == "minor-trill" else 5.0  # his tremolos: 5 cycles a second
        return tp.trill(tp.LineNote(base, 0.3, 1.4, False, lab.DYNAMICS["f"]), iv, rate)
    span = lab.level_dba(base, 1.0) - lab.level_dba(base, 0.0)  # the note's pp to ff (GC's)
    if art == "crescendo":  # one breath from pp to ff
        return [tp.LineNote(base, 0.3, 4.0, False, 0.0, 0.0, "", ((0.0, 0.0), (1.0, span)))]
    if art == "cresc-decresc":
        return [tp.LineNote(base, 0.3, 5.0, False, 0.0, 0.0, "",
                            ((0.0, 0.0), (0.45, span), (1.0, 0.0)))]  # fmt: skip
    if art == "vibrato":  # four long notes, the first without for the comparison
        return [tp.LineNote(base + d, 0.3 + 1.7 * k, 1.7, False, v, 0.0, "vib" if k else "")
                for k, d in enumerate((0, 0, 4, 2))]  # fmt: skip
    sp = SPACING.get(art, 0.42)
    notes = [tp.LineNote(base + d, 0.3 + k * sp, sp, False, v, 0.0, MARK[art])
             for k, d in enumerate(FIGURE)]  # fmt: skip
    notes[-1].dur_s = 0.8
    return notes


def _ours(args):
    art, base, over, seed = args
    from dataclasses import replace

    from tutti.brass import lips
    from tutti.brass import trumpet_lab as lab
    from tutti.brass import trumpet_player as tp
    from tutti.brass import trumpet_tension as tension
    from tutti.woodwind import study

    ln = exercise(art, base)
    hab = replace(tp.EXACT, **over)
    ctl = tp.controls(ln, tension.chart(), tp.seconds_of(ln), hab, seed)
    horn, net = lab.net_for()
    y = study.to48(lips.simulate(horn, ctl, lab.LIP, net, nl=1.0, radiation=lab.RAD)["radiated"])
    if not np.all(np.isfinite(y)):
        return art, base, None, None, None
    shares = {"stacc": hab.stacc_share, "stmo": hab.stmo_share, "nonleg": hab.nonleg_share,
              "marc": hab.marc_share}  # fmt: skip

    def sounds(n) -> float:  # a short mark's note is judged over the part that sounds
        return n.dur_s * min([shares[k] for k in n.art.split() if k in shares], default=1.0)

    if art in ("double-tonguing", "triple-tonguing"):
        # a fast note is silent for a third of its spacing, which note_health's share of frames
        # on pitch reads as off: judge the frames that have a pitch (three or more, their median)
        trk = align.pitch_track(y, 48_000, fmin=140.0, fmax=1500.0, hop_s=0.005)
        lost = 0
        for n in ln:
            pm = trk.midi[(trk.t_s >= n.onset_s) & (trk.t_s < n.onset_s + n.dur_s)]
            pm = pm[np.isfinite(pm)]
            lost += bool(pm.size < 3 or abs(float(np.median(pm)) - n.midi) > 0.5)
        return art, base, measure(y, 48_000.0, art), {"notes": len(ln), "off_pitch": lost}, y
    if art in ("minor-trill", "tremolo"):
        # an alternation is mostly the move to it: it counts where its pitch is reached at all
        # (within 35 c, inside it or the 20 ms after)
        trk = align.pitch_track(y, 48_000, fmin=140.0, fmax=1600.0, hop_s=0.0025)
        lost = 0
        for n in ln[1:-1]:
            pm = trk.midi[(trk.t_s >= n.onset_s) & (trk.t_s <= n.onset_s + n.dur_s + 0.02)]
            lost += not bool(np.any(np.abs(pm - n.midi) < 0.35))
        return art, base, measure(y, 48_000.0, art), {"notes": len(ln) - 2, "off_pitch": lost}, y
    health = tension.note_health(y, 48_000, [(n.onset_s, n.midi, sounds(n)) for n in ln])
    lost = sum(h["on_pitch"] < tension.ON_PITCH for h, n in zip(health, ln, strict=True)
               if sounds(n) >= 0.08)  # fmt: skip
    return art, base, measure(y, 48_000.0, art), {"notes": len(ln), "off_pitch": lost}, y


def step_run(arts: list[str], over: dict, tag: str, workers: int, listen: bool) -> None:
    from tutti.core import common

    jobs = [(a, b, over, 1) for a in arts for b in BASES]
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_ours, jobs, chunksize=1))
    path = OUT / f"ours{tag}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for art in arts:
        files = {}
        for a, b, m, health, y in got:
            if a != art:
                continue
            if m is None:
                files[str(b)] = {"diverged": True}
                continue
            files[str(b)] = {**m, "health": health}
            if listen:
                common.finish("articulations/listen", f"{art}_{b}{tag}", y, root=OUT.parent)
        kept = [{k: v for k, v in m.items() if k != "health"} for m in files.values()
                if "diverged" not in m]  # fmt: skip
        full = [m for m in kept if all(m.values())]
        res[art] = {"files": files, "pooled": pool(full) if full else {},
                    "off_pitch": sum(m.get("health", {}).get("off_pitch", 0)
                                     for m in files.values())}  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    show({a: res[a] for a in arts}, f"ours{tag}")
    for a in arts:
        if res[a]["off_pitch"]:
            print(f"  {a}: {res[a]['off_pitch']} notes off pitch")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("refs", "run", "table"))
    ap.add_argument("arts", nargs="*")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--listen", action="store_true")
    ap.add_argument("--set", nargs="*", default=[], metavar="HABIT=VALUE",
                    help="run: trumpet_player.Habits overrides")  # fmt: skip
    ap.add_argument("--tag", default="", help="run: a suffix for the result and the wavs")
    a = ap.parse_args()
    if a.step == "refs":
        step_refs(a.workers)
    elif a.step == "table":
        show(json.loads((OUT / "refs.json").read_text(encoding="utf-8")), "Philharmonia")
        for path in sorted(OUT.glob("ours*.json")):
            show(json.loads(path.read_text(encoding="utf-8")), path.stem)
    else:
        over = {}
        for kv in a.set:
            k, v = kv.split("=")
            over[k] = None if v == "None" else float(v)
        step_run(a.arts or list(OURS), over, a.tag, a.workers, a.listen)


if __name__ == "__main__":
    main()
