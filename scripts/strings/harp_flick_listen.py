"""The flick on a ringing string, as listening takes (the user's request, 2026-12-06: "pluck it
once, and then every second or so, have a finger move at a certain velocity and in the middle of
its path, the flesh part meets the string and plucks it again", a guitarist's free stroke).

Per string: one mf pluck (the usual gesture), then four more a second apart, played
- ``flick<v>``: a flick at v m/s (``finger.Gesture.flick``: the bone from 3 mm off the string's
  rest at a steady speed, pushing 1 mm past the rest line, then curling over a 10 ms turn; the
  speeds give about p, mf and f from rest: provisional, model knowledge, not yet sourced to
  measured harpists' finger speeds), nothing placed: the string still rings when the finger
  meets it;
- ``soft`` / ``softer``: the 0.25 m/s flick's loudness with softer fingers (``SOFT``);
- ``placed``: the score's rule (``harp_mozart_k299.plan_repeat``: placed until it settles, then
  the full pull), for the A/B.

Per repluck, the JSON has the note's level (2 ms frames, the loudest in the 60 ms from its
release) re the first note's, and the most above 4 kHz in the 40 ms before the release re the
note's own attack above 4 kHz (the touch's sound).

    python scripts/strings/harp_flick_listen.py LABEL [--take flick0.3 ...]
        -> reports/strings/harp/flick/<label>_<take>.wav, flick_<label>.json
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import argparse  # noqa: E402
import dataclasses  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from scipy.signal import butter, sosfiltfilt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_mozart_k299 as k299  # noqa: E402
import harp_string_listen as h1  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "flick"
FS = 48_000.0
FIRST_S = 0.5  # the first release
EVERY_S = 1.0
N_AGAIN = 4
SECONDS = FIRST_S + N_AGAIN * EVERY_S + 2.0
FLICK_GAP_M = 3.0e-3
FLICK_TURN_S = 0.01
FLICK_DEPTH_M = 1.0e-3
TAKES = ("flick0.15", "flick0.25", "flick0.4", "placed", "soft", "softer")
SOFT = {
    # softer fingers (the user, 2026-12-06: the flick "sounds a bit like a fingernail"): a lighter
    # skin surface and the flesh's give at the touch (``Pad.contact_k_n_m``), each flicked at the
    # speed that matches the firm finger's 0.25 m/s release energy. provisional: model knowledge
    # (W&H 2012's 0.2 g is the skin's apparent mass sideways; a thin string struck into the pulp
    # moves less flesh, and the fingertip is softest at the lightest touch)
    "soft": {"skin_mass_kg": 2.0e-5, "contact_k_n_m": 1000.0},
    "softer": {"skin_mass_kg": 2.0e-5, "contact_k_n_m": 300.0},
}


def flick(v: float) -> hf.Gesture:
    return dataclasses.replace(
        hf.DYNAMICS["mf"],
        flick=True,
        land_speed_m_s=v,
        gap_m=FLICK_GAP_M,
        turn_s=FLICK_TURN_S,
        flick_depth_m=FLICK_DEPTH_M,
    )


def matched_speed(m, pad: hf.Pad, v_ref: float = 0.25) -> float:
    """The flick speed at which ``pad`` releases the firm finger's energy at ``v_ref``."""
    e0 = hf.play(m, flick(v_ref)).release["energy_j"]
    lo, hi = 0.05, 3.0
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        try:
            e = hf.play(m, flick(mid), pad, max_s=0.5).release["energy_j"]
        except RuntimeError:
            e = 0.0
        lo, hi = (lo, mid) if e > e0 else (mid, hi)
    return 0.5 * (lo + hi)


def measure(y: np.ndarray, releases: list[float]) -> list[dict]:
    fr = int(0.002 * FS)
    lv = 10 * np.log10(
        np.array([np.mean(y[i : i + fr] ** 2) for i in range(0, y.size - fr, fr)]) + 1e-30
    )
    yh = sosfiltfilt(butter(4, 4000, "high", fs=FS, output="sos"), y)
    hv = 10 * np.log10(
        np.array([np.mean(yh[i : i + fr] ** 2) for i in range(0, y.size - fr, fr)]) + 1e-30
    )

    def at(t0: float, t1: float, a: np.ndarray) -> float:
        return float(a[int(t0 * FS) // fr : int(t1 * FS) // fr].max())

    first = at(releases[0], releases[0] + 0.06, lv)
    rows = []
    for t in releases:
        att_hf = at(t, t + 0.015, hv)
        rows.append(
            {
                "release_s": round(t, 4),
                "level_re_first_db": round(at(t, t + 0.06, lv) - first, 1),
                "touch_hf_re_attack_db": round(at(t - 0.04, t - 0.002, hv) - att_hf, 1),
            }
        )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--take", nargs="*", default=list(TAKES), choices=TAKES)
    a = ap.parse_args()
    lab = a.label
    m = hc._string_modes(hc.HARP_TUNING, lab)
    g = hf.DYNAMICS["mf"]
    w_first = hf.play(m, g, fs_out=FS)
    log_path = OUT / f"flick_{lab}.json"
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {}
    for take in a.take:
        events = [hc.FingerAt(FIRST_S - w_first.seconds, lab, g)]
        pad = hf.Pad()
        if take in SOFT:
            pad = dataclasses.replace(pad, **SOFT[take])
            v_soft = matched_speed(m, pad)
        prev, gest_prev = FIRST_S, g
        for k in range(1, N_AGAIN + 1):
            t = FIRST_S + k * EVERY_S
            if take == "placed":
                tol = max(hf.LAND_TOL_M, hf.LAND_TOL_FRAC * w_first.release["displacement_m"])
                placed = [dataclasses.replace(x, gap_m=tol) for x in (g, hf.quick_gesture(m, g))]
                got = k299.plan_repeat(
                    m,
                    t - prev,
                    hf.play(m, dataclasses.replace(gest_prev, place_s=0.0), fs_out=FS),
                    placed,
                    lambda x: hf.play(m, x, fs_out=FS).seconds,
                    tol,
                )
                if got is None:
                    raise SystemExit(f"string {lab}: no placing settles it in {t - prev:.2f} s")
                gest = got[0]
            elif take in SOFT:
                gest = flick(v_soft)
            else:
                gest = flick(float(take[5:]))
            # the window from rest (a ringing string may meet the flick a little early or late)
            w_rest = hf.play(m, gest, pad, fs_out=FS)
            events.append(hc.FingerAt(t - w_rest.seconds, lab, gest, pad))
            prev, gest_prev = t, gest
        perf = hc.perform(events, SECONDS, fs=FS)
        y = hc.sound(perf)
        releases = [ts + w.seconds for ts, _, w in perf.windows]
        rows = measure(y, releases)
        h1.OUT = OUT
        name = f"{lab}_{take}"
        meta = {"string": lab, "take": take, "notes": rows}
        if take in SOFT:
            meta |= {"pad": SOFT[take], "speed_m_s": round(v_soft, 3)}
        rec = h1.write(name, h1.matched(y), meta)
        log[name] = rec
        print(name, [(r["level_re_first_db"], r["touch_hf_re_attack_db"]) for r in rows[1:]])
    OUT.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(log, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
