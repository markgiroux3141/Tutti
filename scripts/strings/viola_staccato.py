"""The staccato's sound, stroke by stroke (docs/strings/VIOLA_PLAN.md "VA7", the user 2026-12-10:
"a little scratchy and sloppy"): the Philharmonia violist's staccato phrases (mf, ~0.30 s apart)
against the model playing his phrases' notes at his spacing, each its own bow, every stroke judged
on its audio by the same measures:
- ``noise_att``: the share of the power between the harmonics over the stroke's first 60 ms (the
  attack's scratch), ``noise_body`` over 60-180 ms (the stroke's own tone), in dB;
- ``scoop_c``: the pitch over 15-60 ms against 80-180 ms (a slipping attack sags or flips);
- ``attack_s``: the onset to 3 dB under the stroke's peak; ``peak_sd_db``: the strokes' peak levels'
  spread within a phrase (an uneven, "sloppy" line);
- ``hi_att_db``: the attack's power above 2 kHz re its whole (the scratch's colour).
The windows are short (a 60 ms window smears the low notes' harmonics), the same for both: the model
is judged against him, not against zero.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/viola_staccato.py \
        [--set NAME=VALUE ...] [--tag NAME] [--workers 4] [--wav]

-> reports/strings/viola/articulations/staccato/study/<tag>.json (``--wav``: the model's strokes
   strung together, -20 LUFS, beside his phrases, in .../staccato/study/)
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import tutti.strings.viola.viola  # noqa: E402, F401  (registers philharmonia.ANALYSIS["viola"])

OUT = ROOT / "reports" / "strings" / "viola" / "articulations" / "staccato" / "study"
NOTES = ["C3", "F3", "G3", "C4", "D4", "G4", "D5", "E5"]  # his phrases' first notes
IOI_S = 0.304  # his staccato's spacing (reference.json)
STROKES = 6
VEL = 0.5  # mf
LEAD_S = 0.3
SEED = 1


def onsets(x: np.ndarray, fs: float, rise_db: float = 10.0, min_gap_s: float = 0.12) -> list[int]:
    """Stroke onsets in samples (``philharmonia.articulated``'s rule)."""
    from tutti.strings.violin import philharmonia as ph

    t, db = ph.envelope_db(x, fs, win_s=ph.ANALYSIS["viola"].art_s, hop_s=0.002)
    hop = t[1] - t[0]
    w = int(0.04 / hop)
    ons, i = [], w
    while i < db.size:
        lo = int(np.argmin(db[i - w : i])) + i - w
        if db[i] - db[lo] >= rise_db and db[i] > np.percentile(db, 99) - 30:
            ons.append(int(t[lo] * fs))
            i = lo + int(min_gap_s / hop)
            continue
        i += 1
    return ons


def _spec(seg: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    n = 1 << int(np.ceil(np.log2(max(seg.size, 2) * 8)))
    p = np.abs(np.fft.rfft(seg * np.hanning(seg.size), n)) ** 2
    return np.fft.rfftfreq(n, 1 / fs), p


def yin(
    seg: np.ndarray, fs: float, lo_hz: float = 120.0, hi_hz: float = 1400.0
) -> tuple[float, float]:
    """(the pitch, the aperiodicity) of a segment by YIN (de Cheveigne & Kawahara 2002) with its
    absolute threshold (the first dip under 0.2, else the least): 25 ms frames every 5 ms, the
    median period of the frames and their median aperiodicity (0 periodic .. 1 noise)."""
    w, tmax, tmin = int(0.025 * fs), int(fs / lo_hz) + 1, max(int(fs / hi_hz), 1)
    pers, apers = [], []
    for c in range(0, seg.size - w - tmax, int(0.005 * fs)):
        a = seg[c : c + w]
        d = np.array([np.sum((a - seg[c + k : c + k + w]) ** 2) for k in range(tmax + 1)])
        cm = np.cumsum(d)
        dn = np.ones_like(d)
        dn[1:] = d[1:] * np.arange(1, tmax + 1) / np.maximum(cm[1:], 1e-30)
        under = np.flatnonzero(dn[tmin:tmax] < 0.2)
        if under.size:
            k = tmin + int(under[0])
            while k + 1 < tmax and dn[k + 1] < dn[k]:
                k += 1
        else:
            k = tmin + int(np.argmin(dn[tmin:tmax]))
        y0, y1, y2 = dn[k - 1], dn[k], dn[min(k + 1, tmax)]
        den = y0 - 2 * y1 + y2
        kf = k + (0.5 * (y0 - y2) / den if den > 0 else 0.0)
        pers.append(kf / fs)
        apers.append(float(dn[k]))
    if not pers:
        return float("nan"), 1.0
    return 1.0 / float(np.median(pers)), float(np.median(apers))


def stroke_measures(x: np.ndarray, fs: float, on: int, nxt: int | None) -> dict | None:
    import cello_texture as tx

    from tutti.strings.violin import philharmonia as ph

    end = nxt if nxt is not None else on + int(IOI_S * fs)
    if end - on < int(0.2 * fs):
        return None
    body = x[on + int(0.06 * fs) : on + int(0.18 * fs)]
    att = x[on : on + int(0.06 * fs)]
    f0, ap_body = yin(body, fs)
    f_att, ap_att = yin(x[on + int(0.015 * fs) : on + int(0.075 * fs)], fs)
    if not np.isfinite(f0):
        return None
    nb, _ = tx.texture(*_spec(body, fs), f0)
    na, hi = tx.texture(*_spec(att, fs), f0)
    t, db = ph.envelope_db(x[on:end], fs, win_s=0.012, hop_s=0.002)
    k = int(np.argmax(db))
    attack = float(t[int(np.flatnonzero(db >= db[k] - 3)[0])])
    # the attack's pitch against the body's, folded into +-600 c (an octave read is not a scoop)
    scoop = 1200 * np.log2(f_att / f0) if np.isfinite(f_att) else float("nan")
    scoop = (scoop + 600) % 1200 - 600 if np.isfinite(scoop) else None
    return {
        "f0_hz": round(f0, 1),
        "noise_att_db": round(10 * np.log10(na + 1e-12), 2),
        "noise_body_db": round(10 * np.log10(nb + 1e-12), 2),
        "aper_att": round(ap_att, 3),
        "aper_body": round(ap_body, 3),
        "hi_att_db": round(hi, 2),
        "scoop_c": round(float(scoop), 1) if scoop is not None else None,
        "attack_s": round(attack, 3),
        "peak_db": round(float(db[k]), 2),
    }


def phrase_measures(x: np.ndarray, fs: float, first: int = 0) -> list[dict]:
    ons = [o for o in onsets(x, fs) if o >= first]
    rows = []
    for i, o in enumerate(ons):
        r = stroke_measures(x, fs, o, ons[i + 1] if i + 1 < len(ons) else None)
        if r:
            rows.append(r)
    if rows:  # a stroke's dying tail read as an onset: under the phrase's loudest by 15 dB
        top = max(r["peak_db"] for r in rows)
        rows = [r for r in rows if r["peak_db"] > top - 15]
    pk = [r["peak_db"] for r in rows]
    for r in rows:
        r["peak_sd_db"] = round(float(np.std(pk)), 2) if len(pk) > 2 else None
    return rows


def real() -> list[dict]:
    from tutti.strings.violin import philharmonia as ph

    rows = []
    for s in ph.samples("arco-staccato", "mezzo-forte", instrument="viola"):
        x, fs = ph.load(s)
        for r in phrase_measures(np.asarray(x, float), fs):
            rows.append({"note": s.note, **r})
    return rows


def _setup(settings: list[str]) -> None:
    from tutti.strings.viola import viola as va

    for kv in settings:
        k, v = kv.split("=", 1)
        va.PROFILE[k] = ast.literal_eval(v)


def _render(job: tuple) -> dict:
    note, settings = job
    import importlib

    from tutti.strings.violin import player

    importlib.reload(player)  # a pool's worker keeps module state
    from tutti.strings.viola import viola as va

    saved = dict(va.PROFILE)
    _setup(settings)
    try:
        from tutti.strings.violin import engine as en
        from tutti.strings.violin import score
        from tutti.woodwind.air import Event

        m = score.midi(note)
        starts = [LEAD_S + k * IOI_S for k in range(STROKES)]
        ev = []
        for a in starts:
            ev += [Event(a, m, True, VEL), Event(a + IOI_S + 0.01, m, False)]
        t1 = starts[-1] + IOI_S
        ctl, _plan = va.perform_plan(
            ev,
            t1 + 0.4,
            seed=SEED,
            strokes=[(a, a + IOI_S) for a in starts],
            articulations=[(a, a + IOI_S, "staccato") for a in starts],
        )
        out = va.simulate(ctl)
        x = np.asarray(out["radiated"], float)
        fs = en.FS_SIM
        rows = phrase_measures(x, fs, first=int((LEAD_S - 0.05) * fs))
        wav = va.to_wav(out["radiated"], 48000).astype(float)
        return {"note": note, "rows": [{"note": note, **r} for r in rows], "wav": wav}
    finally:
        va.PROFILE.clear()
        va.PROFILE.update(saved)


KEYS = (
    "noise_att_db",
    "noise_body_db",
    "aper_att",
    "aper_body",
    "hi_att_db",
    "scoop_c",
    "attack_s",
    "peak_sd_db",
)


def summary(rows: list[dict]) -> dict:
    out = {}
    for k in KEYS:
        v = [r[k] for r in rows if r.get(k) is not None]
        out[k] = [round(float(q), 3) for q in np.percentile(v, [25, 50, 75])] if v else None
    out["abs_scoop_c"] = round(
        float(np.median([abs(r["scoop_c"]) for r in rows if r.get("scoop_c") is not None])), 1
    )
    out["strokes"] = len(rows)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--wav", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ref_path = OUT / "real.json"
    if ref_path.exists():
        his = json.loads(ref_path.read_text(encoding="utf-8"))
    else:
        his = real()
        ref_path.write_text(json.dumps(his, indent=1) + "\n", encoding="utf-8", newline="\n")
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(_render, [(n, a.set) for n in NOTES]))
    ours = [r for x in res for r in x["rows"]]
    out = {"set": a.set, "his": summary(his), "ours": summary(ours), "rows": ours}
    print("his ", json.dumps(out["his"]))
    print("ours", json.dumps(out["ours"]))
    (OUT / f"{a.tag}.json").write_text(
        json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    if a.wav:
        import fable_cello_listen as li

        li.OUT = OUT
        gap = np.zeros(int(0.3 * 48000))
        li.write(f"model_staccato_{a.tag}", np.concatenate([np.r_[x["wav"], gap] for x in res]))


if __name__ == "__main__":
    main()
