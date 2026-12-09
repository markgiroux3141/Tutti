"""The Philharmonia cellist's vibrato marks (CELLO_ARTICULATIONS_HANDOFF_2.md E; CELLO_PLAN.md
"Vibrato marks"): his ``molto-vibrato`` and ``non-vibrato`` notes against his ordinary
``arco-normal`` notes at mezzo-piano (the same pitch, the nearest length), each note's vibrato over
its active span (``align.pitch_track`` on its strongest harmonic under the band, ``align.vibrato``:
rate, extent as half the median swing, onset; and the detrended curve's sd), and its spectrum
(``philharmonia.spectrum``): the target a mark plays to.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_vibrato_marks.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.strings.violin import align
from tutti.strings.violin import philharmonia as ph

OUT = Path("reports/strings/cello/articulations/vibrato_marks")


def measure(s: ph.Sample) -> dict:
    x, fs = ph.load(s)
    t, db = ph.envelope_db(x, fs)
    sl = ph.active(t, db)
    if sl.stop - sl.start < 10:
        return {"note": s.note, "length": s.length, "vibrato": None}
    t0, t1 = float(t[sl.start]), float(t[sl.stop - 1])
    tt, c = align.pitch_track(x, fs, s.midi, 0.0, t0, t1)
    # align.vibrato's 160 ms trend needs a longer curve (a short span has none)
    long_enough = tt.size > 2 and tt[-1] - tt[0] > 0.4
    v = align.vibrato(tt, c) if long_enough else None
    sp = ph.spectrum(x, fs, 440.0 * 2 ** ((s.midi - 69) / 12), instrument="cello")
    # the swing's sd over the span, detrended (a curve without cycles still has a width)
    sd = None
    if long_enough:
        w = max(int(round(0.16 / (tt[1] - tt[0]))), 1)
        sd = float(np.std(c - np.convolve(c, np.ones(w) / w, "same")))
    return {
        "note": s.note,
        "midi": s.midi,
        "length": s.length,
        "span_s": round(t1 - t0, 2),
        "rate_hz": None if not v or v["rate_hz"] is None else round(v["rate_hz"], 2),
        "extent_cents": None if not v else round(v["extent_cents"], 1),
        "onset_s": None if not v else round(v["onset_s"], 2),
        "detrended_sd_cents": None if sd is None else round(sd, 1),
        "centroid_hz": sp.get("centroid_hz"),
        "h1_db": sp["harm_db"][0] if sp else None,
    }


def phrase_notes(s: ph.Sample, min_s: float = 0.5) -> list[dict]:
    """A phrase's held notes (YIN, ``violin_glide_flare.yin``, 60 ms windows; runs of one semitone
    at least ``min_s`` long, 0.1 s off each end), each note's vibrato re its own median pitch: the
    single notes are too short (0.2-0.5 s active, under 2.5 cycles)."""
    import violin_glide_flare as gf

    x, fs = ph.load(s)
    t, f = gf.yin(x, fs, fmin=55.0, fmax=900.0, hop_s=0.01, win_s=0.06)
    m = 69 + 12 * np.log2(np.where(np.isfinite(f), f, np.nan) / 440.0)
    lab = np.where(np.isfinite(m), np.round(m), -1).astype(int)
    rows, i = [], 0
    while i < lab.size:
        j = i
        while j + 1 < lab.size and lab[j + 1] == lab[i]:
            j += 1
        a, b = i + 10, j - 10
        if lab[i] > 0 and (t[j] - t[i]) >= min_s and b - a > 8:
            c = 100 * (m[a:b] - np.median(m[a:b]))
            v = align.vibrato(t[a:b], c)
            rows.append(
                {
                    "t0": round(float(t[i]), 2),
                    "midi": int(lab[i]),
                    "dur_s": round(float(t[j] - t[i]), 2),
                    "rate_hz": None if not v or v["rate_hz"] is None else round(v["rate_hz"], 2),
                    "extent_cents": None if not v else round(v["extent_cents"], 1),
                    "onset_s": None if not v else round(v["onset_s"], 2),
                    "sd_cents": round(float(np.std(c)), 1),
                }
            )
        i = j + 1
    return rows


def phrases() -> dict:
    """His three C2 phrases (forte): molto vibrato, non vibrato, and con sordino (his ordinary
    vibrato, the mute on: no ordinary phrase at forte)."""
    out = {}
    for tech in ("molto-vibrato", "non-vibrato", "con-sord"):
        s = next(
            x
            for x in ph.samples(tech, "forte", instrument="cello")
            if x.length == "phrase" and x.note == "C2"
        )
        rows = phrase_notes(s)
        out[tech] = {
            "notes": rows,
            **{k: _med(rows, k) for k in ("rate_hz", "extent_cents", "onset_s", "sd_cents")},
            "vibrated_share": round(
                float(
                    np.mean(
                        [r["extent_cents"] is not None and r["extent_cents"] >= 5 for r in rows]
                    )
                ),
                2,
            )
            if rows
            else None,
        }
        print(tech, {k: v for k, v in out[tech].items() if k != "notes"}, flush=True)
    return out


def _med(rows: list, k: str):
    v = [r[k] for r in rows if r.get(k) is not None]
    return {"median": round(float(np.median(v)), 2), "n": len(v)} if v else None


def main() -> None:
    out = {}
    normal = {
        (s.midi, s.length): s for s in ph.samples("arco-normal", "mezzo-piano", instrument="cello")
    }
    for tech in ("molto-vibrato", "non-vibrato"):
        rows = []
        for s in ph.samples(tech, instrument="cello"):
            r = measure(s)
            r["dynamic"] = s.dynamic
            # his ordinary note at the same pitch and dynamic, the nearest length
            o = normal.get((s.midi, s.length)) or next(
                (normal[k] for k in sorted(normal) if k[0] == s.midi), None
            )
            if o is not None and s.length != "phrase":
                r["ordinary"] = measure(o)
            rows.append(r)
            print(tech, r, flush=True)
        singles = [r for r in rows if r["length"] != "phrase"]
        ords = [r["ordinary"] for r in singles if r.get("ordinary")]
        out[tech] = {
            "notes": rows,
            "summary": {
                k: _med(singles, k)
                for k in ("rate_hz", "extent_cents", "onset_s", "detrended_sd_cents")
            },
            "ordinary_summary": {
                k: _med(ords, k) for k in ("rate_hz", "extent_cents", "detrended_sd_cents")
            },
            "centroid_ratio": _med(
                [
                    {"x": r["centroid_hz"] / r["ordinary"]["centroid_hz"]}
                    for r in singles
                    if r.get("ordinary") and r["centroid_hz"] and r["ordinary"]["centroid_hz"]
                ],
                "x",
            ),
        }
        print(tech, json.dumps(out[tech]["summary"]), json.dumps(out[tech]["ordinary_summary"]))
    out["phrases"] = phrases()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
