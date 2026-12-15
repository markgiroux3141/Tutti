"""How a bowed note starts, read on the string's own motion (docs/strings/BOWING_RANGE_PLAN.md).

One note from rest on any of the four instruments. The player's start is kept or rewritten in the
controls (the bow's acceleration, the force held while the bow comes to speed and eased after, the
share of the ribbon on the string at the start and the time the rest of it takes to come down: a
tilted bow rolling flat), and the start is read as Guettler reads it (Acta Acustica 88, 2002,
Fig. 7): the slips at the bow from the first release, each interval in periods. A clean start
slips once a period from the first release; before that, intervals shorter than a period are
**multiple slips** (loose: too little force for the acceleration) and longer ones **prolonged
periods** (creaky: too much). The kind says which way a player would correct.

The sound's own measures stand beside it and are the gate (the string's alone passed notes the ear
rejected): the time to 3 dB under the held level, and the share of the first 120 ms's power on the
harmonics (``bass_attack_by_string.py``'s measure: the Philharmonia bassist's staccato E 0.69, A
0.87, D 0.94, G 0.96).

    uv run python scripts/strings/bow_starts.py screen --inst cello
    uv run python scripts/strings/bow_starts.py diagram --inst cello
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_study as bs  # noqa: E402

FS = 96_000
OUT = bs.OUT / "starts"


@dataclass(frozen=True)
class Start:
    """A note from rest. ``accel`` None: the player's start as it is. Else the start is
    rewritten: the bow's acceleration ``accel`` (m/s^2, even), the force ``force0_x`` times the
    note's until the bow is at speed and eased to the note's over ``ease_s``; ``share0`` of the
    ribbon on the string at the start, all of it ``roll_s`` after the bow moves off."""

    inst: str
    string: int
    midi: int
    vel: float
    seed: int = 1
    accel: float | None = None
    force0_x: float = 1.0
    ease_s: float = 0.12
    share0: float = 1.0
    roll_s: float = 0.1
    seconds: float = 1.8
    patch: tuple = ()
    tag: str = ""


def controls(job: Start):
    from tutti.woodwind.air import Event

    m = bs.module(job.inst)
    ev = [Event(0.05, job.midi, True, job.vel), Event(job.seconds - 0.3, job.midi, False)]
    ctl = m.perform(
        ev, job.seconds, seed=job.seed, natural=True, vibrato=False, only_string=job.string
    )
    v = np.abs(ctl.bow_v_m_s)
    hold = slice(int((job.seconds - 1.0) * FS), int((job.seconds - 0.4) * FS))
    v_hold = float(np.median(v[hold]))
    i_on = int(np.argmax(v > 1e-9))
    i_at = i_on + int(np.argmax(v[i_on:] >= 0.98 * v_hold))
    info = {"t_on": i_on / FS, "accel": v_hold / max((i_at - i_on) / FS, 1e-6), "v_hold": v_hold}
    if job.accel is not None:
        a = float(job.accel)
        i_sp = i_on + int(math.ceil(v_hold / a * FS))  # the bow at speed
        sign = np.sign(ctl.bow_v_m_s[i_at]) or 1.0
        t = (np.arange(v.size) - i_on) / FS
        ramp = np.clip(a * t, 0.0, None)
        new = ctl.bow_v_m_s.copy()
        j = max(i_sp, i_at)
        new[i_on:j] = sign * np.minimum(ramp[i_on:j], v_hold)
        ctl.bow_v_m_s = new
        g = np.ones(v.size)
        ne = max(int(job.ease_s * FS), 1)
        g[:i_sp] = job.force0_x
        e = np.arange(ne) / ne
        seg = job.force0_x + (1.0 - job.force0_x) * (0.5 - 0.5 * np.cos(np.pi * e))
        g[i_sp : i_sp + ne] = seg[: max(0, min(ne, v.size - i_sp))]
        ctl.bow_force_n = ctl.bow_force_n * g[:, None]
        info["accel"] = a
    if job.share0 < 1.0:
        c = np.ones(v.size)
        nr = max(int(job.roll_s * FS), 1)
        c[:i_on] = job.share0
        e = np.arange(nr) / nr
        seg = job.share0 + (1.0 - job.share0) * e
        c[i_on : i_on + nr] = seg[: max(0, min(nr, v.size - i_on))]
        ctl.bow_contact = c
    return ctl, 440.0 * 2 ** ((job.midi - 69) / 12), info


def read_start(out: dict, ctl, s: int, f0: float, t_on: float, seconds: float) -> dict:
    """The start's measures (the module's docstring)."""
    hold = slice(int((seconds - 1.1) * FS), int((seconds - 0.4) * FS))
    fb, pb = bs.spectrum(out["bridge_n"][hold], FS)
    g = bs.comb_f0(fb, pb, f0)
    period = FS / g
    vb = float(np.median(np.abs(ctl.bow_v_m_s[hold])))
    sign = np.sign(np.median(ctl.bow_v_m_s[hold])) or 1.0
    i_on = int(t_on * FS)
    end = int((seconds - 0.35) * FS)
    # the slips against the bow's speed at the time (a start's first slips come while the bow is
    # still slow: against the held speed they would not count), floored at 5 % of the held speed
    v_now = np.maximum(np.abs(ctl.bow_v_m_s[i_on:end]), 0.05 * vb)
    st = bs.slip_starts(out["slip"][i_on:end, s] * sign / v_now, 1.0) + i_on
    r: dict = {"f0": round(g, 3)}
    if st.size < 12:
        r.update({"kind": "silent", "pre_periods": None, "pre_ms": None, "stick_ms": None,
                  "short": 0, "long": 0})  # fmt: skip
    else:
        iv = np.diff(st) / period
        ok = np.abs(iv - 1.0) < 0.1
        run = 10
        k_h = None
        for k in range(iv.size - run + 1):
            if ok[k : k + run].all():
                k_h = k
                break
        if k_h is None:
            pre = iv
            r.update({"kind": "never", "pre_periods": None, "pre_ms": None})
        else:
            pre = iv[:k_h]
            pp = float((st[k_h] - st[0]) / period)
            r.update(
                {"pre_periods": round(pp, 2), "pre_ms": round(1000 * (st[k_h] - st[0]) / FS, 1)}
            )
        short, long_ = int(np.sum(pre < 0.9)), int(np.sum(pre > 1.1))
        if k_h is not None:
            r["kind"] = "clean" if pp <= 1.5 else ("multiple" if short >= long_ else "prolonged")
        r.update({"short": short, "long": long_,
                  "stick_ms": round(1000 * (st[0] - i_on) / FS, 1)})  # fmt: skip
    # the sound: the level per 10 ms, the time to 3 dB under the held level, the first 120 ms
    x = out["radiated"]
    w = int(0.02 * FS)
    hop = int(0.002 * FS)
    idx = np.arange(i_on, min(end, x.size - w), hop)
    lv = np.array([10 * math.log10(float(np.mean(x[i : i + w] ** 2)) + 1e-30) for i in idx])
    held = float(np.median(lv[(idx > hold.start) & (idx < hold.stop)]))
    up = np.flatnonzero(lv >= held - 3.0)
    on = np.flatnonzero(lv >= held - 20.0)
    r["speak_ms"] = round(1000 * (idx[up[0]] - i_on) / FS, 1) if up.size else None
    r["over_db"] = round(float(lv.max() - held), 2)
    if on.size:
        i0 = int(idx[on[0]])
        early = x[i0 : i0 + int(0.12 * FS)]
        spec = np.abs(np.fft.rfft(early * np.hanning(early.size), 8 * early.size)) ** 2
        ff = np.fft.rfftfreq(8 * early.size, 1 / FS)
        band = (ff > 0.7 * g) & (ff < 5000.0)
        near = np.abs(ff / g - np.round(ff / g)) < 0.15
        r["early_harm"] = round(float(spec[band & near].sum() / max(spec[band].sum(), 1e-30)), 3)
        r["sound_ms"] = round(1000 * (i0 - i_on) / FS, 1)
    else:
        r["early_harm"], r["sound_ms"] = None, None
    r.update(bs.measure(out, ctl, s, f0, (seconds - 1.1, seconds - 0.4)))
    return r


def simulate(job: Start, ctl):
    m = bs.module(job.inst)
    missing = object()
    saved = {k: getattr(m, k, missing) for k, _ in job.patch}
    try:
        for k, v in job.patch:
            setattr(m, k, v)
        return m.simulate(ctl)
    finally:
        for k, v in saved.items():
            if v is missing:
                delattr(m, k)
            else:
                setattr(m, k, v)


def run(job: Start) -> dict:
    ctl, f0, info = controls(job)
    out = simulate(job, ctl)
    r = {k: (repr(v) if k == "patch" else v) for k, v in asdict(job).items()}
    r.update({"accel_m_s2": round(info["accel"], 3)})
    r.update(read_start(out, ctl, job.string, f0, info["t_on"], job.seconds))
    return r


def run_all(jobs: list[Start], workers: int, path: Path | None = None) -> list[dict]:
    rows = []
    with ProcessPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(run, jobs, chunksize=1)):
            rows.append(r)
            if k % 100 == 0:
                print(k, len(jobs), r["inst"], r["string"], r["midi"], r["kind"], flush=True)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rows), encoding="utf-8", newline="\n")
    return rows


def screen(args) -> None:
    """The player's own starts: every note of each string's first octave, pp / mf / f, 4 seeds."""
    om = bs.open_midi(args.inst)
    jobs = [
        Start(args.inst, s, om[s] + d, vel, seed)
        for s in range(4)
        for d in range(0, 13)
        for vel in (0.2, 0.5, 0.7)
        for seed in (1, 2, 3, 4)
    ]
    run_all(jobs, args.workers, OUT / f"screen_{args.inst}.json")


DIAGRAM_NOTES = {"cello": ((0, 0), (0, 4), (1, 0), (2, 2), (3, 0)),
                 "bass": ((0, 0), (0, 3), (1, 0), (1, 2), (2, 0), (3, 2)),
                 "violin": ((0, 0), (1, 2), (3, 0)), "viola": ((0, 0), (1, 2), (3, 0))}  # fmt: skip


def diagram(args) -> None:
    """Guettler's diagram: the start's force against the bow's acceleration, flat and tilted."""
    om = bs.open_midi(args.inst)
    jobs = [
        Start(args.inst, s, om[s] + d, args.vel, seed, a, fx, 0.12, sh, 0.1, seconds=3.2)
        for s, d in DIAGRAM_NOTES[args.inst]
        for a in (0.18, 0.25, 0.35, 0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0, 8.0, 16.0)
        for fx in (0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0)
        for sh in (1.0, 0.25)
        for seed in (1,)
    ]
    run_all(jobs, args.workers, OUT / f"diagram_{args.inst}_v{args.vel}.json")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=("screen", "diagram"))
    ap.add_argument("--inst", required=True, choices=("violin", "viola", "cello", "bass"))
    ap.add_argument("--vel", type=float, default=0.5)
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()
    {"screen": screen, "diagram": diagram}[args.study](args)


if __name__ == "__main__":
    sys.exit(main())
