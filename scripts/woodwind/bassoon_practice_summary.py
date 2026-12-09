"""The practising player's sessions in one table (reports/woodwind/bassoon/hb/README.md section 9):
per session the held end judged on the radiated sound (level re our ff, > 1 kHz re TinySOL's, the
bands re < 500 Hz against the players' where measured), the describer's word for it, and the
embouchure held. A session passes when its held end is a note inside H0's level band and within
5 dB of TinySOL above 1 kHz (and, with the spectral ear, no band more than 3 dB outside the
players').

    uv run python scripts/woodwind/bassoon_practice_summary.py [--glob 'live_*_s[0-9].json']"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import soundfile as sf  # noqa: E402

from tutti.woodwind import describe as ds  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/practice"
LEVEL = {"pp": (-17.0, -11.0), "mf": (-6.0, -1.0), "ff": (-1.0, 3.0)}


def ff_tone(struct: str) -> None:
    """The ff references' tone (live_ff.json, one structure: '' today's, ' ll3' ...): the radiated
    bands re < 500 Hz (0.5-1, 1-1.4, 1.4-2, 2-4 kHz) minus the players' ff (TinySOL, Iowa), and the
    medians over the notes."""
    import bassoon_practice_live as pl
    import numpy as np

    refs = json.loads((OUT / "live_ff.json").read_text(encoding="utf-8"))
    per = json.loads((ROOT / "reports/woodwind/bassoon/human/target.json").read_text(
        encoding="utf-8"))["per_note"]  # fmt: skip
    rows = []
    for k, r in sorted(refs.items(), key=lambda kv: b3.midi(kv[0].split()[0])):
        n, rest = k.split(" ", 1)
        if rest != f"x10.75{struct}" or r.get("ear") != pl.EAR or r.get("ok") is False:
            continue
        bd = r["live"]["rad_bands_db"]
        ours = np.array(bd[1:]) - bd[0]
        diffs = [ours - np.array(per[s][f"{n} ff"]["tilt"]) for s in pl.REAL_SETS[:2]
                 if f"{n} ff" in per.get(s, {})]  # fmt: skip
        d = np.mean(diffs, axis=0)
        rows.append(d)
        print(f"{n:4s} ours {np.round(ours, 1)}  minus players' ff {np.round(d, 1)}")
    if rows:
        med = np.round(np.median(rows, axis=0), 1)
        print(f"median minus players' ff: {med} ({len(rows)} notes)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--glob", default="live_*_s[0-9].json")
    ap.add_argument("--ff", metavar="STRUCT", nargs="?", const="",
                    help="the ff references' tone instead (STRUCT: ' ll3' ...)")  # fmt: skip
    a = ap.parse_args()
    if a.ff is not None:
        ff_tone(a.ff)
        return
    n_pass, notes_pass, rows = 0, set(), sorted(OUT.glob(a.glob))
    for f in rows:
        rec = json.loads(f.read_text(encoding="utf-8"))
        note, dyn = rec["note"], rec.get("target", "pp")
        hj = rec.get("held_judged", {})
        lv = hj.get("re_ff_db")
        hf = next((v for k, v in hj.items() if k.startswith("above_1k_re_")), None)
        miss = hj.get("tilt_miss_db")
        wav = f.with_name(f.stem + "_held.wav")
        word = "?"
        if wav.exists():
            x, fs = sf.read(wav)
            word = ds.sentence(ds.describe(x, fs, b3.midi(note)))
        lo, hi = LEVEL[dyn]
        ok = (word.startswith("note") and lv is not None and lo - 0.5 <= lv <= hi + 0.5
              and hf is not None and abs(hf) <= 5 and (miss is None or max(miss) <= 3))  # fmt: skip
        n_pass += ok
        notes_pass |= {note} if ok else set()
        kept = [e for e in rec["log"] if e.get("kept") and not e.get("held")]
        best = min(kept, key=lambda e: e["score"])["params"] if kept else {}
        emb = " ".join(f"{k.split('_')[0]}{'' if k != 'press_up_um' else 'U'} {v:.3g}"
                       for k, v in best.items())  # fmt: skip
        fmt = lambda v: "-" if v is None else f"{v:+.1f}"  # noqa: E731
        print(f"{'PASS' if ok else '    '} {f.stem:28s} {fmt(lv):>6s} dB {fmt(hf):>6s} | "
              f"{word[:34]:34s} | miss {miss} | {emb}")  # fmt: skip
    print(f"{n_pass} / {len(rows)} sessions pass; notes: {sorted(notes_pass, key=b3.midi)}")


if __name__ == "__main__":
    main()
