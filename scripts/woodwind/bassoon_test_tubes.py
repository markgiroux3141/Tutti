"""Test tubes: the deep reed on tubes built to make the pp easy, then a ladder to the bassoon (the
user, 2026-12-09: "a tailor made tube at the end of the reed that is engineered to be easy to make
the pp sound ... if we get a few different tubes working, we can try the actual bassoon shape").

hb section 2: a quasi-static reed starts the tallest impedance peak first, and on the bassoon (as on
Benade's measured Strasser) the octave's peak is taller than the note's, so the octave goes first
and the note escapes to beating. A tube whose first peak is the tallest removes that cause. Then:

- if the deep reed gives a quiet, graded, dark note there, the reed and its flow law can make a pp,
  and the ladder toward the bassoon measures how much octave suppression a human must supply;
- if it still jumps, the fault is in the reed and its flow (hb's condition 3), whatever a tract or a
  lip adds.

The tubes all start as the bassoon does (Grothe's reed channel, then the bocal's 1.91 mm input),
have no holes, and are cut so their first resonance is the note's (the same reed, lip and lump at
every step):

- ``t0``: a cylinder (odd peaks only: the 2nd resonance is the twelfth, lower than the first by
  loss);
- ``t25`` .. ``t100``: straight cones, the taper that fraction of the bassoon's mean (a line from
  the input fitted to main's profile);
- ``bn``: main's own profile, cut to length (the bassoon's shape, no holes).

Per tube: the first peaks and each one's quasi-static threshold (``bassoon_hb.mode_thresholds``, the
pp reed's law; and with the shell's tabulated response ``hb/shellD_rig.npz``), the lumped branch's
kind (``bassoon_hb.branch``), then the deep reed played (the onset rig of B-171 / B-173, the pp lip,
breath held) over a breath ladder.

    uv run python scripts/woodwind/bassoon_test_tubes.py tubes                  # the tubes, linear
    uv run python scripts/woodwind/bassoon_test_tubes.py play --jobs 15   # the deep reed on them
    uv run python scripts/woodwind/bassoon_test_tubes.py report

Writes reports/woodwind/bassoon/test_tubes/test_tubes.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/test_tubes"
SHELL_D = ROOT / "reports/woodwind/bassoon/hb/shellD_rig.npz"
NOTES = ["C3", "E2"]
SPECS = ["t0", "t25", "t50", "t75", "t100", "bn"]
PM_KPA = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.1, 2.5, 3.0]  # B-072's sweep


# ---- the tubes ----------------------------------------------------------------------------------


def mean_taper() -> float:
    """dr/dx of a line from main's input radius fitted to its profile (least squares)."""
    from tutti.woodwind.bassoon_design import main_bassoon

    b = main_bassoon()
    x, r = np.array(b.profile_x_m), np.array(b.profile_r_m)
    return float(np.sum(x * (r - r[0])) / np.sum(x * x))


def bore_of(spec: str, length_m: float):
    """The test tube ``spec`` cut to ``length_m`` past the bocal's input, the reed channel in
    front."""
    from tutti.woodwind import bassoon as bn
    from tutti.woodwind.air import Bore
    from tutti.woodwind.bassoon_design import main_bassoon

    b = main_bassoon()
    r_in = b.profile_r_m[0]
    if spec == "bn":
        x, r = np.array(b.profile_x_m), np.array(b.profile_r_m)
        keep = x < length_m
        px = [*x[keep].tolist(), length_m]
        pr = [*r[keep].tolist(), float(np.interp(length_m, x, r))]
    else:
        t = float(spec[1:]) / 100 * mean_taper()
        px, pr = [0.0, length_m], [r_in, r_in + t * length_m]
    px, pr, shift = bn.reed_front(px, pr)
    return Bore(length_m + shift, tuple(px), tuple(pr), (), (), ())


def _reed(note: str):
    import bassoon_b3 as b3

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.bassoon_design import main_bassoon

    lip = b3.lip_force_n(b3.midi(note), "pp", "paired")
    return br.with_grothe_veq(br.embouchure(lip), main_bassoon().reed_channel_m3())


def _z(bore, freqs, note: str) -> np.ndarray:
    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind import bore_impedance as bi

    reed = _reed(note)
    vol = reed.volume_m3 + br.pump_volume_m3(reed)
    return bi.input_impedance(bore, np.zeros((1, 0)), freqs, reed_volume_m3=vol)[0]


def length_for(spec: str, note: str) -> float:
    """The length whose first resonance (Im Y = 0 at the first |Z| peak) is the note's."""
    import bassoon_b3 as b3
    import bassoon_onset_dgk as dgk

    target = b3.hz(b3.midi(note))

    def f1(length):
        z = _z(bore_of(spec, length), dgk.FREQS, note)
        return dgk.f1_of(1 / z, z)

    # scanned up from short to the first crossing (a long tube's first peak can fall below the
    # grid's 40 Hz and f1_of then reads the next one), then bisected there
    lo, hi = 0.15, None
    for length in np.arange(0.15, 3.5, 0.05):
        if f1(length) <= target:
            hi = length
            break
        lo = length
    if hi is None:
        raise ValueError(f"{spec} {note}: no length up to 3.5 m reaches {target:.1f} Hz")
    for _ in range(24):
        mid = 0.5 * (lo + hi)
        if f1(mid) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def tube_of(spec: str, note: str, length_m: float):
    """``bassoon_hb.Tube`` for the test tube (as ``bassoon_hb.tube`` builds main's)."""
    import bassoon_hb as hb
    import bassoon_onset_dgk as dgk

    from tutti.woodwind.air import RHO, C

    bore = bore_of(spec, length_m)
    freqs = np.arange(hb.N_FFT // 2 + 1) * hb.FS_TWIN / hb.N_FFT
    fz = freqs.copy()
    fz[0] = 0.5 * freqs[1]
    z = _z(bore, fz, note)
    zd = _z(bore, dgk.FREQS, note)
    z0 = RHO * C / (math.pi * float(bore.radius(np.array([0.0]))[0]) ** 2)
    return hb.Tube(note, freqs, z, z0, dgk.f1_of(1 / zd, zd), _reed(note))


def linear_one(args: tuple) -> dict:
    spec, note = args
    import bassoon_hb as hb

    from tutti.woodwind import bore_impedance as bi

    t0 = time.perf_counter()
    length = length_for(spec, note)
    tb = tube_of(spec, note, length)
    band = (tb.freqs > 0.6 * tb.f1) & (tb.freqs < 8 * tb.f1)
    pk = bi.peaks(tb.z[band], tb.freqs[band], floor=0.05)[:5]
    law = hb.law_of("grothe", tb.reed)
    out = {
        "spec": spec,
        "note": note,
        "length_m": length,
        "f1_hz": tb.f1,
        "peaks": [(f, h / 1e6) for f, h in pk],
        "peak2_re_1_db": 20 * math.log10(pk[1][1] / pk[0][1]) if len(pk) > 1 else None,
        "modes_qs": hb.mode_thresholds(tb, law),
        "modes_shell": hb.mode_thresholds(tb, law, hb.response(f"file:{SHELL_D}")),
    }
    for name, d in (("qs", None), ("shell", hb.response(f"file:{SHELL_D}"))):
        try:
            out[f"branch_{name}"] = hb.summary(hb.branch(tb, law, d))
        except Exception as exc:  # noqa: BLE001 (a failed continuation is a result)
            out[f"branch_{name}"] = {"error": repr(exc)}
    out["elapsed_s"] = time.perf_counter() - t0
    return out


def _first(modes: list) -> str:
    if not modes:
        return "-"
    k = int(np.nanargmin([m[2] if math.isfinite(m[2]) else np.inf for m in modes]))
    return f"#{k + 1} {modes[k][0]:.0f} Hz"


def report_linear(rows: list[dict]) -> None:
    print("tube  note  L m    f1 Hz  |Z| peaks MOhm (f Hz)                         Z2/Z1 dB"
          "  first (qs)    first (shell)  kind qs / shell")  # fmt: skip
    for r in rows:
        pk = " ".join(f"{h:5.0f}({f:4.0f})" for f, h in r["peaks"][:4])
        k = [r[f"branch_{n}"].get("kind", "err") for n in ("qs", "shell")]
        print(f"{r['spec']:5} {r['note']:4} {r['length_m']:5.3f} {r['f1_hz']:6.1f}  {pk:44} "
              f"{r['peak2_re_1_db'] or 0:+6.1f}  {_first(r['modes_qs']):13} "
              f"{_first(r['modes_shell']):13}  {k[0]} / {k[1]}")  # fmt: skip


# ---- the deep reed on them ----------------------------------------------------------------------


class _Body:
    """main_bassoon's stand-in for ``bassoon_b3.play``: the test tube, no holes, main's reed
    channel."""

    def __init__(self, bore, channel_m3: float):
        self._bore, self._channel, self.holes = bore, channel_m3, []

    def bore(self, reed: bool = True):
        return self._bore

    def reed_channel_m3(self) -> float:
        return self._channel


def play_one(args: tuple) -> dict:
    spec, note, length_m, pm_pa = args
    import bassoon_b3 as b3
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon as bn
    from tutti.woodwind.bassoon_design import main_bassoon

    body = _Body(bore_of(spec, length_m), main_bassoon().reed_channel_m3())
    saved = (b3.main_bassoon, bn.hole_fractions, b3.breath_pa)
    b3.main_bassoon = lambda: body  # this run only (restored below: the worker is reused)
    bn.hole_fractions = lambda *_a, **_k: {}
    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p
    t0 = time.perf_counter()
    try:
        row = sp.one((note, "pp", False, tuple(dict(so.SEAM, tag=spec).items())))
    except Exception as exc:  # noqa: BLE001 (reported per task: a blow-up is a result)
        return {"spec": spec, "note": note, "pm_pa": pm_pa, "error": repr(exc)}
    finally:
        b3.main_bassoon, bn.hole_fractions, b3.breath_pa = saved
    keep = (
        "sounds", "whole", "regimes", "cents", "closed", "open_min", "open_mean", "prms_over_pm",
        "level_db", "pr_rms_probe_pa", "above_1k_db", "above_2k_db", "pressure_bands",
        "opening_bands",
    )  # fmt: skip
    out = {"spec": spec, "note": note, "pm_pa": pm_pa, "elapsed_s": time.perf_counter() - t0}
    out.update({k: row.get(k) for k in keep})
    return out


def _reg(r: dict) -> str:
    if "error" in r:
        return "ERROR"
    if r["whole"]:
        return "note"
    if not r["sounds"]:
        return "silent"
    return "/".join(dict.fromkeys(r["regimes"] or []))[:12]


def report_play(rows: list[dict]) -> None:
    def f(v, fmt):
        return format(v, fmt) if v is not None else " " * len(format(0.0, fmt))

    print("tube  note  pm kPa  regime        pr/pm open_min level  >1k   >2k")
    for r in sorted(rows, key=lambda r: (r["note"], SPECS.index(r["spec"]), r["pm_pa"])):
        if "error" in r:
            print(f"{r['spec']:5} {r['note']:4} {r['pm_pa'] / 1e3:5.2f}   ERROR {r['error'][:60]}")
            continue
        print(f"{r['spec']:5} {r['note']:4} {r['pm_pa'] / 1e3:5.2f}   {_reg(r):12} "
              f"{r['prms_over_pm'] or 0:6.2f} {r['open_min'] or 0:6.2f} {r['level_db']:6.1f} "
              f"{f(r['above_1k_db'], '6.1f')} {f(r['above_2k_db'], '6.1f')}")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["tubes", "play", "report"])
    ap.add_argument("--notes", nargs="+", default=NOTES)
    ap.add_argument("--specs", nargs="+", default=SPECS)
    ap.add_argument("--pm-kpa", type=float, nargs="+", default=PM_KPA)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--tag", default="play", help="the play's key in test_tubes.json")
    a = ap.parse_args()
    path = OUT / "test_tubes.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    t0 = time.perf_counter()
    if a.cmd == "tubes":
        tasks = [(s, n) for n in a.notes for s in a.specs]
        with ProcessPoolExecutor(max_workers=min(a.jobs, len(tasks))) as ex:
            rows = list(ex.map(linear_one, tasks))
        old = [r for r in d.get("tubes", []) if (r["spec"], r["note"]) not in set(tasks)]
        d["tubes"] = old + rows
        report_linear(rows)
    elif a.cmd == "play":
        lengths = {(r["spec"], r["note"]): r["length_m"] for r in d.get("tubes", [])}
        tasks = [(s, n, lengths[(s, n)], p * 1e3) for n in a.notes for s in a.specs
                 for p in a.pm_kpa]  # fmt: skip
        with ProcessPoolExecutor(max_workers=a.jobs) as ex:
            rows = list(ex.map(play_one, tasks))
        d[a.tag] = d.get(a.tag, []) + rows
        report_play(rows)
    else:
        report_linear(d.get("tubes", []))
        if a.tag in d:
            report_play(d[a.tag])
        return
    print(f"[{time.perf_counter() - t0:.0f} s]")
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
