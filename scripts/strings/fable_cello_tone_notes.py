"""The mf tone set note by note against Iowa (docs/fable/CELLO_TONE_FABLE.md "The ear and the
measure"): CE4 fits the *summed* long-term spectrum; here each note's octave-band balance (the
band's share of the note's 60 Hz-16 kHz energy), model minus Iowa, from a probe variant's cached
bridge forces (fable_cello_probe.py VARIANT tone) through its refitted radiation law.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/fable_cello_tone_notes.py v0 [v2 ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
EDGES = (60, 200, 500, 1000, 2000, 4000, 8000)


def shares(f: np.ndarray, p: np.ndarray) -> np.ndarray:
    tot = p[(f > 60) & (f < 16000)].sum()
    return np.array(
        [
            10 * np.log10(max(p[(f >= lo) & (f < hi)].sum(), 1e-30) / tot)
            for lo, hi in zip(EDGES[:-1], EDGES[1:], strict=True)
        ]
    )


def main() -> None:
    import cello_tone as ct
    import fable_cello_probe as pr

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import cello_reference as cr
    from tutti.strings.violin import engine as en

    name = sys.argv[1]
    pr.apply(name)
    have = json.loads((pr.CACHE / f"{name}_tone.json").read_text(encoding="utf-8"))
    held = cr.held_notes("mf")
    f = np.fft.rfftfreq(ct.NPER, 1 / en.FS_SIM)
    modes, basis = ct.radiativity_basis(f)
    rad2 = np.abs(ct.areas(modes, ce.RADIATION) @ basis) ** 2
    rows = []
    for r in have.values():
        k = (r["string"], r["midi"])
        if k not in held:
            continue
        x = held[k]
        fi, pi = signal.welch(x - x.mean(), ct.FS_REF, nperseg=min(1 << 13, x.size))
        d = shares(f, np.asarray(r["bridge_psd"]) * rad2) - shares(fi, pi)
        if r["midi"] < 53:  # the 60-200 band holds no partial of a note above ~E3's octave
            pass
        rows.append((r["string"], r["midi"], d))
    print(
        f"{name}: {len(rows)} mf notes; model minus Iowa per band (dB), bands "
        + ", ".join(f"{lo}-{hi}" for lo, hi in zip(EDGES[:-1], EDGES[1:], strict=True))
    )
    for s in range(4):
        sel = np.array([d for ss, _m, d in rows if ss == s])
        print(
            f"  {'CGDA'[s]} ({len(sel)}): median "
            + " ".join(f"{v:+6.1f}" for v in np.median(sel, axis=0))
        )
    allv = np.array([d for _s, _m, d in rows])
    print("  all: median " + " ".join(f"{v:+6.1f}" for v in np.median(allv, axis=0)))
    print("  all: rms    " + " ".join(f"{v:6.1f}" for v in np.sqrt(np.mean(allv**2, axis=0))))
    lowm = np.array([d for _s, m, d in rows if m <= 50])
    him = np.array([d for _s, m, d in rows if m >= 62])
    print(
        f"  notes up to D3 ({len(lowm)}): median "
        + " ".join(f"{v:+6.1f}" for v in np.median(lowm, axis=0))
    )
    print(
        f"  notes from D4 ({len(him)}): median "
        + " ".join(f"{v:+6.1f}" for v in np.median(him, axis=0))
    )
    per_note = np.sqrt(np.mean(allv[:, 1:6] ** 2, axis=1))
    print(
        f"  per note rms over 200 Hz-8 kHz: median {np.median(per_note):.1f} dB, "
        f"worst tenth {np.percentile(per_note, 90):.1f} dB"
    )


if __name__ == "__main__":
    main()
