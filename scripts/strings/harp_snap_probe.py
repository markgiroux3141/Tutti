"""The attack's snap (reports/strings/harp/tone2/README.md, "After listening"): the fingertip-end
variants of harp_tone_probe.py against TU Berlin (ff for f, pp for p; anechoic, mic 2). Each is
aligned on its arrival (the first sample above 10 % of its largest |x| over the next 60 ms; the
model's searched from its release, the real one's from 10 ms before ``analysis.onset_s``), after
a high-pass at 0.7 f0, then

- pulse: the largest |x| over the first 2 ms re the largest over 20-50 ms (dB): the first pulse;
- snap band: the 1-5 kHz energy over 0-3 ms re 20-50 ms (dB): the onset's overshoot there;
- hf 20-50: the energy above 4 kHz re the whole band over 20-50 ms (dB): the sustain's brightness
  (TU Berlin's pp is at its noise floor there);
- the release's kinetic share (``finger.play``; Chadefaux's measured < 0.375).

    python scripts/strings/harp_snap_probe.py 17:f 25:f ...   -> tone2/probes/snap.json
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_reference_atlas as at  # noqa: E402
import harp_reference_listen as rl  # noqa: E402
import harp_reference_render as rr  # noqa: E402
import harp_tone_probe as tp  # noqa: E402

from tutti.strings.harp import analysis as an  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402

FS = 48_000.0
MS = 48
NAMES = ("model", "tip_2mm", "tip_1mm", "tip_0")


def prep(x: np.ndarray, f0: float) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    x = x if x.ndim == 1 else x.mean(axis=0)
    sos = signal.butter(4, max(0.7 * f0, 15.0), "highpass", fs=FS, output="sos")
    return signal.sosfiltfilt(sos, x)


def arrival(x: np.ndarray, lo: int) -> int:
    seg = np.abs(x[lo : lo + 60 * MS])
    return lo + int(np.argmax(seg > 0.1 * seg.max()))


def measures(x: np.ndarray, i: int) -> dict:
    def w(a: float, b: float) -> slice:
        return slice(i + int(a * MS), i + int(b * MS))

    xb = signal.sosfiltfilt(signal.butter(4, [1000, 5000], "bandpass", fs=FS, output="sos"), x)
    xh = signal.sosfiltfilt(signal.butter(4, 4000, "highpass", fs=FS, output="sos"), x)
    return {
        "pulse_db": 20 * np.log10(np.abs(x[w(0, 2)]).max() / np.abs(x[w(20, 50)]).max()),
        "snap_band_db": 10 * np.log10(np.mean(xb[w(0, 3)] ** 2) / np.mean(xb[w(20, 50)] ** 2)),
        "hf_20_50_db": 10 * np.log10(np.mean(xh[w(20, 50)] ** 2) / np.mean(x[w(20, 50)] ** 2)),
    }


def main() -> None:
    out = {}
    print(f"{'note':12s}{'source':10s}{'pulse':>8s}{'snap':>8s}{'hf 20-50':>10s}  kinetic share")
    for spec in sys.argv[1:]:
        label, dyn = spec.split(":")
        s = next(e for e in at.STRINGS if e["label"] == label)
        m = hc._string_modes(hc.HARP_TUNING, label)
        q0 = np.zeros((2, m.n.size))
        rows = {}
        for name in NAMES:
            p = tp.path(name, label, dyn, 3.0)
            if not p.is_file():
                continue
            v = tp.VARIANTS[name]
            w = hf.play(m, tp.gesture_for(v, dyn), tp.pad_for(v, dyn), q0, q0.copy(), fs_out=FS)
            x = prep(np.load(p), s["f_hz"])
            r = measures(x, arrival(x, hc.sample_at(rr.PRE_S + w.seconds, FS)))
            r["kinetic_share"] = w.release["kinetic_share"]
            rows[name] = r
        tu = "ff" if dyn == "f" else "pp"
        y = rl.tub(label, tu)
        if y is not None:
            x = prep(y, s["f_hz"])
            i0 = int(an.onset_s(x, FS, 20.0) * FS)
            rows[f"TU {tu}"] = measures(x, arrival(x, max(0, i0 - 10 * MS)))
        for name, r in rows.items():
            ks = f"{r['kinetic_share']:.2f}" if "kinetic_share" in r else ""
            print(
                f"{label + ' ' + s['name'] + ' ' + dyn:12s}{name:10s}{r['pulse_db']:8.1f}"
                f"{r['snap_band_db']:8.1f}{r['hf_20_50_db']:10.1f}  {ks}"
            )
        out[f"{label} {dyn}"] = {
            k: {kk: round(float(vv), 2) for kk, vv in r.items()} for k, r in rows.items()
        }
    tp.OUT.mkdir(parents=True, exist_ok=True)
    doc = {"variants": {n: tp.VARIANTS[n].what for n in NAMES}, "notes": out}
    (tp.OUT / "snap.json").write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
