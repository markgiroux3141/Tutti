"""The wolf (docs/strings/CELLO_PLAN.md "CE3"): an acceptance test, not a feature. Nothing in the
model is written for it: it has to come from the strings' coupling to the body's 175 Hz mode (ZW14).

``notes``: held notes D#3-G#3 (155-208 Hz, around the mode) on the C, G and D strings at mf and f
(the player's map, no wander or vibrato, 2.2 s), and for each the wolf's marks over 0.6-2.0 s:
- the envelope's beating: the radiated level's 10 ms envelope, its 5-95 % spread (dB) and the
  share of its variance at 2-20 Hz (a wolf's beats; a steady note has neither);
- the bow's motion: Helmholtz (one slip a period) or not, the share of periods with a second slip
  (the double slips of the wolf's alternation: Raman 1916, Woodhouse 1993);
- the sounding pitch's wobble (the bridge force's period by zero crossings, its rms in cents).
A wolf, as on real cellos (ZW18; M16): strongest at the mode's pitch on the lower strings, weaker
on the D, weaker at f (more force subdues it), absent a semitone or two away.

``glide``: a slow glissando E3 -> G#3 on the G string (a finger sliding 4 semitones over 4 s at mf):
the beating's spread per 50 ms window against the pitch, for the plot.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/cello_wolf.py notes|glide [--workers 12]

-> reports/strings/cello/wolf/{notes,glide}.json, .png, and the notes' WAVs (-20 LUFS) for the ear;
with ``CELLO_ELIMINATOR=off`` in the environment the bare body (no eliminator), in wolf/bare/
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
BARE = os.environ.get("CELLO_ELIMINATOR", "") == "off"
OUT = ROOT / "reports" / "strings" / "cello" / "wolf" / ("bare" if BARE else "")
MIDIS = range(51, 57)  # D#3 .. G#3
STRINGS = (0, 1, 2)
VELS = {"mf": 0.5, "f": 0.7}
SEG = (0.6, 2.0)


def marks(
    p: np.ndarray, bridge: np.ndarray, dv: np.ndarray, vb: float, f0: float, fs: float
) -> dict:
    hop = int(0.01 * fs)
    e = np.sqrt(np.convolve(p * p, np.ones(hop) / hop, "same"))[::hop]
    db = 20 * np.log10(np.maximum(e, 1e-12))
    spread = float(np.percentile(db, 95) - np.percentile(db, 5))
    x = db - db.mean()
    spec = np.abs(np.fft.rfft(x * np.hanning(x.size))) ** 2
    fr = np.fft.rfftfreq(x.size, 0.01)
    beat = float(spec[(fr >= 2) & (fr <= 20)].sum() / max(spec[fr > 0.3].sum(), 1e-30))
    beat_hz = float(fr[(fr >= 2) & (fr <= 20)][np.argmax(spec[(fr >= 2) & (fr <= 20)])])
    from tutti.strings.violin import cello as ce

    period = fs / f0
    st = ce.slip_starts(dv, vb)
    iv = np.diff(st) / period
    per = st.size / (dv.size / period)

    regime = ce.classify_motion(dv, f0, vb, fs)
    helm = regime == "helmholtz"
    double = float(np.mean(iv < 0.75)) if iv.size else 0.0
    sos = signal.butter(2, [0.85 * f0, 1.18 * f0], "bandpass", fs=fs, output="sos")
    y = signal.sosfiltfilt(sos, bridge)
    z = np.flatnonzero((y[:-1] < 0) & (y[1:] >= 0))
    per_s = np.diff(z) / fs
    cents = 1200 * np.log2((1 / per_s) / f0) if per_s.size > 3 else np.array([np.nan])
    return {
        "env_spread_db": round(spread, 2),
        "beat_share": round(beat, 3),
        "beat_hz": round(beat_hz, 2),
        "helmholtz": helm,
        "regime": regime,
        "slips_per_period": round(float(per), 3),
        "double_slip_share": round(double, 3),
        "pitch_wobble_cents": round(float(np.nanstd(cents)), 2),
    }


def _bare(ce) -> None:
    if BARE and ce.ELIMINATOR is not None:
        ce.ELIMINATOR = None
        ce.BODY = ce._spec(ce.WOLF_TRIM, None)


def _note(args: tuple[int, int, str]) -> dict:
    s, midi, dyn = args
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _bare(ce)
    fs = en.FS_SIM
    ev = [Event(0.05, midi, True, VELS[dyn]), Event(2.1, midi, False)]
    ctl, plan = ce.perform_plan(ev, 2.3, seed=5, natural=False, vibrato=False, only_string=s)
    out = ce.simulate(ctl)
    a, b = int(SEG[0] * fs), int(SEG[1] * fs)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    f0 = 440 * 2 ** ((midi - 69) / 12)
    m = marks(
        out["radiated"][a:b],
        out["bridge_n"][a:b],
        out["slip"][a:b, s] * np.sign(ctl.bow_v_m_s[a:b]),
        vb,
        f0,
        fs,
    )
    p = plan.notes[0][2]
    if (s, midi) in ((1, 53), (1, 55), (2, 53)):
        from tutti.core import common

        common.finish(
            OUT.name,
            f"held_{'CGDA'[s]}_{midi}_{dyn}",
            ce.to_wav(out["radiated"], common.FS),
            root=OUT.parent,
        )
    return {"string": "CGDA"[s], "midi": midi, "dyn": dyn, "offset": p.offset, **m}


def notes(workers: int) -> None:
    jobs = [(s, m, d) for s in STRINGS for m in MIDIS for d in VELS]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_note, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "notes.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print("string midi dyn | spread dB, beat share, beat Hz, helmholtz, double slips, wobble c")
    for r in res:
        print(
            r["string"],
            r["midi"],
            r["dyn"],
            "|",
            r["env_spread_db"],
            r["beat_share"],
            r["beat_hz"],
            r["helmholtz"],
            r["double_slip_share"],
            r["pitch_wobble_cents"],
        )
    _plot_notes(res)


def _plot_notes(res: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    for s in "CGD":
        for d, ls in (("mf", "-"), ("f", "--")):
            rr = [r for r in res if r["string"] == s and r["dyn"] == d]
            hz = [440 * 2 ** ((r["midi"] - 69) / 12) for r in rr]
            axs[0].plot(hz, [r["env_spread_db"] for r in rr], ls, marker="o", label=f"{s} {d}")
            axs[1].plot(hz, [r["pitch_wobble_cents"] for r in rr], ls, marker="o", label=f"{s} {d}")
    for ax, t in zip(axs, ("envelope spread 5-95 % (dB)", "pitch wobble (cents rms)"), strict=True):
        ax.axvline(175.1, color="k", lw=0.8, ls=":")
        ax.set_xlabel("note (Hz); dotted: the body mode, 175.1 Hz")
        ax.set_title(t)
        ax.grid(alpha=0.3)
    axs[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "notes.png", dpi=110)
    plt.close(fig)


def glide(_workers: int) -> None:
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import engine as en
    from tutti.woodwind.air import Event

    _bare(ce)
    fs = en.FS_SIM
    ev = [Event(0.05, 52, True, 0.5), Event(5.0, 52, False)]
    ctl, _ = ce.perform_plan(ev, 5.2, seed=5, natural=False, vibrato=False, only_string=1)
    # the finger slides E3 -> G#3 over 0.8-4.8 s (4 semitones), on the G string
    t = np.arange(ctl.bow_v_m_s.size) / fs
    semis = 4 * np.clip((t - 0.8) / 4.0, 0, 1)
    k = int(np.argmax(ctl.finger_press[int(0.7 * fs)]))
    x0 = ctl.finger_x_m[int(0.7 * fs), k]
    ctl.finger_x_m[:, k] = np.where(t > 0.7, x0 * 2 ** (-semis / 12), ctl.finger_x_m[:, k])
    out = ce.simulate(ctl)
    from tutti.core import common

    common.finish(
        OUT.name, "glide_G_E3_Gs3", ce.to_wav(out["radiated"], common.FS), root=OUT.parent
    )
    hop = int(0.01 * fs)
    p = out["radiated"]
    e = np.sqrt(np.convolve(p * p, np.ones(hop) / hop, "same"))[::hop]
    db = 20 * np.log10(np.maximum(e, 1e-12))
    rows = []
    for w0 in np.arange(0.8, 4.8, 0.1):
        i0, i1 = int(w0 / 0.01), int((w0 + 0.25) / 0.01)
        hz = 164.81 * 2 ** (semis[int((w0 + 0.125) * fs)] / 12)
        rows.append(
            {
                "t_s": round(float(w0), 2),
                "hz": round(float(hz), 1),
                "spread_db": round(
                    float(np.percentile(db[i0:i1], 95) - np.percentile(db[i0:i1], 5)), 2
                ),
            }
        )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "glide.json").write_text(
        json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for r in rows:
        print(r)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("notes", "glide"))
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    {"notes": notes, "glide": glide}[a.what](a.workers)


if __name__ == "__main__":
    main()
