"""The bowed strings' bowing, studied on held notes (docs/strings/BOWING_RANGE_PLAN.md).

One held note on any of the four instruments, bowed as the instrument's player bows it at a
velocity, then with the bow's speed, force and place moved by factors and with a share of the hair
ribbon on the string (a tilted bow: ``engine.Controls.bow_contact``, the fingerboard-side hairs
carry the force), and read two ways:

- **the string's own motion**: the slips at the bow (one a period at the period's interval is
  Helmholtz motion), the bridge force's neighbouring periods (how alike), its share of power
  between the harmonics, its fundamental's share (an octave flip has little), its pitch;
- **the sound**: the level (dB re 20 uPa at 1 m), the share of power between the harmonics (the
  scratch the ear hears: Iowa's held cello notes under ~1 %), the share above 2 kHz.

The string's measures alone passed notes the ear rejected (slip counts: CELLO_PLAN.md
"Smoothness", BASS_TONE_FABLE.md round 3), so no verdict here rests on them alone; the sound's
measures are the gate and the ear is final.

    uv run python scripts/strings/bow_study.py soft --inst cello
    uv run python scripts/strings/bow_study.py loud --inst cello
    uv run python scripts/strings/bow_study.py scan --inst bass
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "bowing"
P_REF = 20e-6
FS_AN = 24_000  # the analysis rate (the measures stop at 6-8 kHz)
NPER = 1 << 14  # 1.46 Hz a bin at FS_AN


def module(inst: str):
    if inst == "violin":
        from tutti.strings.violin import violin as m
    elif inst == "viola":
        from tutti.strings.viola import viola as m
    elif inst == "cello":
        from tutti.strings.violin import cello as m
    elif inst == "bass":
        from tutti.strings.bass import bass as m
    else:
        raise ValueError(inst)
    return m


def open_midi(inst: str) -> tuple[int, ...]:
    if inst == "violin":
        return (55, 62, 69, 76)
    return tuple(module(inst).OPEN_MIDI)


@dataclass(frozen=True)
class Job:
    """A held note: the player's bow at ``vel``, then its speed, force and distance from the bridge
    times the factors and ``share`` of the ribbon on the string. ``glide_s`` > 0: the note starts as
    the player's and moves to the factors over that time from ``glide_from_s`` (a player reaching
    the softest or loudest sound from one that already speaks); 0: the factors from the start.
    ``patch``: the instrument module's constants for the job, ((name, value), ...)."""

    inst: str
    string: int
    midi: int
    vel: float
    speed_x: float = 1.0
    force_x: float = 1.0
    place_x: float = 1.0
    share: float = 1.0
    glide_s: float = 0.0
    glide_from_s: float = 0.7
    seed: int = 1
    seconds: float = 2.6
    natural: bool = True
    patch: tuple = ()
    tag: str = ""
    extra: dict = field(default_factory=dict, hash=False, compare=False)


def controls(job: Job):
    """The job's controls (the player's take with the factors applied) and the note's f0."""
    from tutti.woodwind.air import Event

    m = module(job.inst)
    ev = [Event(0.05, job.midi, True, job.vel), Event(job.seconds - 0.3, job.midi, False)]
    kw = {"seed": job.seed, "natural": job.natural, "vibrato": False, "only_string": job.string}
    ctl = m.perform(ev, job.seconds, **kw)
    n = ctl.bow_v_m_s.size
    fs = 96_000
    if job.glide_s > 0:
        a, b = int(job.glide_from_s * fs), int((job.glide_from_s + job.glide_s) * fs)
        w = np.zeros(n)
        w[a:b] = 0.5 - 0.5 * np.cos(np.pi * np.arange(b - a) / (b - a))
        w[b:] = 1.0
    else:
        w = np.ones(n)
    ctl.bow_v_m_s = ctl.bow_v_m_s * job.speed_x**w
    ctl.bow_force_n = ctl.bow_force_n * (job.force_x**w)[:, None]
    ctl.bow_x_m = ctl.bow_x_m * job.place_x**w
    if job.share < 1.0:
        ctl.bow_contact = 1.0 + (job.share - 1.0) * w
    return ctl, 440.0 * 2 ** ((job.midi - 69) / 12)


def simulate(job: Job, ctl):
    m = module(job.inst)
    saved = {k: getattr(m, k) for k, _ in job.patch}
    try:
        for k, v in job.patch:
            setattr(m, k, v)
        return m.simulate(ctl)
    finally:
        for k, v in saved.items():
            setattr(m, k, v)


def comb_f0(f: np.ndarray, p: np.ndarray, f0: float, span_c: float = 80.0) -> float:
    """The pitch within ``span_c`` cents of ``f0`` whose harmonics (to 3 kHz) hold most power."""
    df = f[1] - f[0]

    def energy(g: float) -> float:
        ks = np.arange(1, int(3000 / g) + 1)
        return float(p[np.clip(np.round(ks * g / df).astype(int), 0, f.size - 1)].sum())

    return max((f0 * 2 ** (c / 1200) for c in np.arange(-span_c, span_c + 0.5, 1.0)), key=energy)


def spectrum(x: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    y = signal.resample_poly(x, 1, int(round(fs / FS_AN)))
    return signal.welch(y, FS_AN, nperseg=min(NPER, y.size), noverlap=min(NPER, y.size) // 2)


def texture(f: np.ndarray, p: np.ndarray, f0: float) -> dict:
    """Shares of a power spectrum from 0.7 f0 to 6 kHz: between the harmonics (the mask +-max(3 %
    f0, 0.6 % k f0, 2.5 bins)), the fundamental's of the harmonics', the even harmonics' of the
    harmonics'; the pitch's offset in cents; the share above 2 kHz in dB."""
    g = comb_f0(f, p, f0)
    df = f[1] - f[0]
    band = (f > 0.7 * g) & (f < 6000)
    k = np.maximum(np.round(f / g), 1)
    width = np.maximum(np.maximum(0.03 * g, 0.006 * k * g), 2.5 * df)
    harm = np.abs(f - k * g) < width
    tot = float(p[band].sum()) + 1e-300
    ph = float(p[band & harm].sum()) + 1e-300
    wide = (f > 0.7 * g) & (f < 12000)
    return {
        "off": float(p[band & ~harm].sum() / tot),
        "h1": float(p[band & harm & (k == 1)].sum() / ph),
        "even": float(p[band & harm & (k % 2 == 0)].sum() / ph),
        "cents": float(1200 * math.log2(g / f0)),
        "hi_db": float(10 * np.log10(p[(f > 2000) & (f < 12000)].sum() / p[wide].sum() + 1e-300)),
    }


def slip_starts(dv: np.ndarray, v_bow: float) -> np.ndarray:
    """``cello.slip_starts``: a slip starts below -2 v_bow and ends back above -0.5 v_bow."""
    starts, slipping = [], bool(dv.size) and bool(dv[0] < -0.5 * v_bow)
    below = dv < -2.0 * v_bow
    above = dv > -0.5 * v_bow
    for i in np.flatnonzero(below | above):
        if below[i] and not slipping:
            starts.append(i)
            slipping = True
        elif above[i]:
            slipping = False
    return np.asarray(starts, dtype=int)


def motion(dv: np.ndarray, f0: float, v_bow: float, fs: float) -> tuple[str, float]:
    """(S08's class, slips a period), ``cello.classify_motion``'s rule."""
    period = fs / f0
    st = slip_starts(dv, v_bow)
    per = st.size / (dv.size / period)
    if st.size < 3:
        return "silent", per
    iv = np.diff(st) / period
    if abs(per - 1) < 0.07 and np.mean(np.abs(iv - 1) < 0.1) > 0.9:
        return "helmholtz", per
    return ("multiple" if per > 1.07 else "raucous"), per


def alike(x: np.ndarray, fs: float, f0: float) -> float:
    """The median correlation of neighbouring periods of ``x`` (the string's regularity)."""
    y = signal.resample_poly(x, 1, int(round(fs / FS_AN)))
    p = FS_AN / f0
    n = int(round(p))
    out = []
    for k in range(int(y.size / p) - 2):
        i, j = int(round(k * p)), int(round((k + 1) * p))
        a, b = y[i : i + n], y[j : j + n]
        a, b = a - a.mean(), b - b.mean()
        out.append(float(a @ b / math.sqrt((a @ a) * (b @ b) + 1e-300)))
    return float(np.median(out)) if out else 0.0


def measure(out: dict, ctl, s: int, f0: float, win: tuple[float, float], fs: float = 96_000.0):
    a, b = int(win[0] * fs), int(win[1] * fs)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
    sign = np.sign(ctl.bow_v_m_s[a:b])
    cls, per = motion(out["slip"][a:b, s] * sign, f0, vb, fs)
    fb, pb = spectrum(out["bridge_n"][a:b], fs)
    tb = texture(fb, pb, f0)
    fr, pr = spectrum(out["radiated"][a:b], fs)
    tr = texture(fr, pr, f0)
    g = f0 * 2 ** (tb["cents"] / 1200)
    rms = float(np.sqrt(np.mean(out["radiated"][a:b] ** 2)))
    return {
        "motion": cls,
        "slips": round(per, 3),
        "alike": round(alike(out["bridge_n"][a:b], fs, g), 4),
        "off_string": round(tb["off"], 5),
        "h1_string": round(tb["h1"], 4),
        "even_string": round(tb["even"], 4),
        "cents": round(tb["cents"], 1),
        "off_sound": round(tr["off"], 5),
        "hi_db": round(tr["hi_db"], 2),
        "level_db": round(20 * math.log10(rms / P_REF + 1e-300), 2),
        "bridge_db": round(20 * math.log10(float(np.std(out["bridge_n"][a:b])) + 1e-300), 2),
        "force_n": round(float(np.median(ctl.bow_force_n[a:b, s])), 4),
        "speed_m_s": round(vb, 4),
        "x_m": round(float(np.median(ctl.bow_x_m[a:b])), 4),
    }


def run(job: Job) -> dict:
    ctl, f0 = controls(job)
    out = simulate(job, ctl)
    win = (job.seconds - 1.4, job.seconds - 0.35)
    r = {k: v for k, v in asdict(job).items() if k != "extra"}
    r.update(measure(out, ctl, job.string, f0, win))
    return r


def run_all(jobs: list[Job], workers: int, path: Path | None = None) -> list[dict]:
    rows = []
    with ProcessPoolExecutor(workers) as ex:
        for k, r in enumerate(ex.map(run, jobs, chunksize=1)):
            rows.append(r)
            if k % 50 == 0:
                print(k, len(jobs), r["inst"], r["string"], r["midi"], r["motion"], flush=True)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rows), encoding="utf-8", newline="\n")
    return rows


def clean(r: dict, off_max: float = 0.02) -> bool:
    """A note that plays: Helmholtz motion at the bow, the sound's power between the harmonics
    under ``off_max``, the pitch within 25 c, the fundamental there (no octave flip)."""
    return (
        r["motion"] == "helmholtz"
        and r["off_sound"] < off_max
        and abs(r["cents"]) < 25
        and r["h1_string"] > 0.3
    )


# -- the notes each instrument is studied on: (string, semitones above the open string)
NOTES = {
    "violin": ((0, 0), (0, 5), (1, 3), (2, 0), (2, 7), (3, 5)),
    "viola": ((0, 0), (0, 5), (1, 3), (2, 0), (2, 7), (3, 5)),
    "cello": ((0, 0), (0, 5), (1, 3), (2, 0), (2, 7), (3, 5)),
    "bass": ((0, 0), (0, 3), (1, 2), (2, 0), (2, 5), (3, 4)),
}


def notes_of(inst: str) -> list[tuple[int, int]]:
    om = open_midi(inst)
    return [(s, om[s] + d) for s, d in NOTES[inst]]


SOFT_FORCES = (1.0, 0.7, 0.5, 0.35, 0.25, 0.17, 0.12, 0.08)


def soft(args) -> None:
    """The soft end: from the player's pp (vel 0.2), the bow slower and farther from the bridge,
    the force down a ladder, the whole ribbon and a tilted bow's half and quarter."""
    jobs = []
    forces = (1.0, 0.6, 0.35, 0.2, 0.12, 0.08) if args.lite else SOFT_FORCES
    for s, midi in notes_of(args.inst)[:: 2 if args.lite else 1]:
        for sx in (1.0, 0.7, 0.5, 0.35):
            for px in (1.0, 1.5, 2.2):
                for fx in forces:
                    for share in (1.0, 0.25) if args.lite else (1.0, 0.5, 0.25):
                        jobs.append(Job(args.inst, s, midi, 0.2, sx, fx, px, share, glide_s=0.5))
    run_all(jobs, args.workers, OUT / "soft" / f"{args.inst}.json")


def loud(args) -> None:
    """The loud end: from the player's ff (vel 0.85), the bow faster and nearer the bridge, the
    force up and down a ladder."""
    jobs = []
    for s, midi in notes_of(args.inst)[:: 2 if args.lite else 1]:
        for sx in (1.0, 1.4, 2.0):
            for px in (1.0, 0.75, 0.55):
                for fx in (0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0):
                    for share in (1.0, 0.5):
                        jobs.append(Job(args.inst, s, midi, 0.85, sx, fx, px, share, glide_s=0.4))
    run_all(jobs, args.workers, OUT / "loud" / f"{args.inst}.json")


def scan(args) -> None:
    """Every note of each string's first octave and a fifth, from rest, at the player's pp, mf and
    ff as they stand, three seeds: which notes do not play."""
    om = open_midi(args.inst)
    jobs = [
        Job(args.inst, s, om[s] + d, vel, seed=seed, seconds=2.3)
        for s in range(4)
        for d in range(0, 20)
        for vel in (0.2, 0.5, 0.8)
        for seed in (1, 2, 3)
    ]
    run_all(jobs, args.workers, OUT / "scan" / f"{args.inst}.json")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=("soft", "loud", "scan"))
    ap.add_argument("--inst", required=True, choices=("violin", "viola", "cello", "bass"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--lite", action="store_true", help="every other note, a coarser grid")
    args = ap.parse_args()
    {"soft": soft, "loud": loud, "scan": scan}[args.study](args)


if __name__ == "__main__":
    sys.exit(main())
