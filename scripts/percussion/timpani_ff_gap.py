"""The ff gap, measured for the Fable handoff (docs/fable/HANDOFF_TIMPANI_FF.md).

The second listening set (reports/percussion/timpani/top/listen/) was heard 2026-12-18: "the
reference sounds like a very loud strike at ff and ours sounds like it's barely tapping it". Two
cheap measures of what the 3 s band energies (top/README.md) hid:

    shape   each file of top/listen/: the level's envelope re 0.3-1 s and the first 50 ms's bands
            re its own 0-700 Hz (how the strike's top moves from pp to ff)
    depth   the new contact's strokes (pp / mf / ff at the set's velocities): contact, peak force,
            the felt's compression, the head's depth under the mallet (the mallet's travel less
            the felt's compression), the patch, the force pulse's spectrum re its DC

-> reports/percussion/timpani/ff_gap/{shape,depth}.json. Run with main's .venv python and
PYTHONPATH set to the worktree.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import timpani_first as tf  # noqa: E402
import timpani_top as tt  # noqa: E402

from tutti.percussion import stroke as st  # noqa: E402

OUT = ROOT / "reports/percussion/timpani/ff_gap"
ENV = [(0, 0.01), (0.01, 0.03), (0.03, 0.1), (0.1, 0.3), (0.3, 1.0), (1.0, 2.0)]
TOP = [(700, 1500), (1500, 3000), (3000, 6000), (6000, 12000)]
HEAD_THICKNESS_M = 0.19e-3  # the replica's head (config/percussion/timpani_kolberg.json)


def _band_db(x, fs, lo, hi):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / fs)
    return float(10 * np.log10(np.sum(X[(f >= lo) & (f < hi)]) + 1e-30))


def _env_db(x, fs, t0, t1):
    return float(10 * np.log10(np.mean(x[int(t0 * fs) : int(t1 * fs)] ** 2) + 1e-30))


def shape():
    """The onset is the first sample over 1 % of the peak, less 2 ms (a room's direct sound for
    VCSL: its first 10 ms read low where the strike builds or the onset is late, check by eye)."""
    res = {}
    print("file | env re 0.3-1 s: 0-10 ms 10-30 30-100 100-300 300-1000 1-2 s | "
          "first 50 ms re < 700 Hz: 0.7-1.5 1.5-3 3-6 6-12 kHz")  # fmt: skip
    for p in sorted((tt.OUT / "listen").glob("*.wav")):
        x, fs = sf.read(p)
        x = x.mean(axis=1) if x.ndim > 1 else x
        pk = np.max(np.abs(x))
        on = int(np.argmax(np.abs(x) > 0.01 * pk))
        x = x[max(on - int(0.002 * fs), 0) :]
        e = [_env_db(x, fs, a, b) for a, b in ENV]
        seg = x[: int(0.05 * fs)]
        low = _band_db(seg, fs, 0, 700)
        top = [_band_db(seg, fs, lo, hi) - low for lo, hi in TOP]
        res[p.stem] = {"env_re_0p3_1s_db": [v - e[4] for v in e], "first50ms_top_db": top}
        print(f"{p.stem:26s} " + " ".join(f"{v - e[4]:6.1f}" for v in e) + " | "
              + " ".join(f"{v:6.1f}" for v in top))  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shape.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def depth():
    """mallet_acc is the deceleration (positive, as Rhaouti's Fig. 11)."""
    mal = tt.candidates()[tt.NEW]
    vel = json.loads((tt.OUT / "set.json").read_text(encoding="utf-8"))["velocities_m_s"]
    res = {}
    for tu in tf.TUNINGS:
        cfg, md = tf.setup(tu)
        ex = tf.stand_rates(md, tu)
        for dyn in ("pp", "mf", "ff"):
            v = vel[dyn]
            s = st.strike(md, v, mal=mal, seconds=0.05, extra_rate=ex)
            dt = s.t_force[1] - s.t_force[0]
            n = len(s.t_force)
            x = np.cumsum(v - np.cumsum(s.mallet_acc[:n]) * dt) * dt
            u = s.felt_u[:n]
            w = x - u
            Fs = np.abs(np.fft.rfft(s.force, 1 << 16)) * dt
            f = np.fft.rfftfreq(1 << 16, dt)
            pulse = {
                str(q): float(20 * np.log10(Fs[np.argmin(abs(f - q))] / Fs[0]))
                for q in (1000, 2000, 4000, 8000)
            }
            r = res[f"{tu}_{dyn}"] = {
                "v_m_s": v,
                "contact_ms": 1e3 * s.contact_s,
                "peak_force_n": s.peak_force_n,
                "felt_mm": 1e3 * float(np.max(u)),
                "head_depth_mm": 1e3 * float(np.max(w)),
                "head_depth_over_thickness": float(np.max(w) / HEAD_THICKNESS_M),
                "patch_mm": 1e3 * float(np.max(s.patch_m)),
                "pulse_re_dc_db": pulse,
            }
            print(
                f"{tu} {dyn} v {v:5.2f}: contact {r['contact_ms']:5.1f} ms, F "
                f"{r['peak_force_n']:5.1f} N, felt {r['felt_mm']:4.1f} mm, head "
                f"{r['head_depth_mm']:5.1f} mm ({r['head_depth_over_thickness']:4.1f} x h), patch "
                f"{r['patch_mm']:4.1f} mm, pulse re DC 1/2/4/8 kHz "
                + " ".join(f"{q:6.1f}" for q in pulse.values())
            )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "depth.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    {"shape": shape, "depth": depth}[sys.argv[1]]()
