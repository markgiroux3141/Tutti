"""The viola's listening set (docs/strings/VIOLA_PLAN.md VA5): short invented phrases that isolate one
thing each, every one beside a real viola, all at -20 LUFS (``common.finish``), dry, seed 7.

Takes (the model): ``open_strings`` (C G D A, 2 s each, mf, no vibrato), ``held_pp_mf_ff`` (G3 on
the G and D4 on the D at pp / mf / ff, no vibrato), ``scale_c`` (C3-C5 and back, detache, 0.45 s),
``legato_vib`` (a slow slurred line on the C and G with the violists' vibrato), ``swell_g3`` (G3 pp
-> ff -> pp). The real violas beside them (``real_*``): Iowa 2012's open strings and held notes,
TinySOL's, the Philharmonia violist's long notes; each cut and loudness-matched the same way.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/viola_listen.py [--only NAME
    ...]
        [--workers 4] [--tag listen]
-> reports/strings/viola/<tag>/<take>.wav (+ _plate.wav, .png), summary.json, README.md
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = ROOT / "reports" / "strings" / "viola"
MF = 0.5
VEL = {"pp": 0.2, "mf": 0.5, "ff": 0.8}


def _seq(notes, start=0.2, gap=0.0, vel=MF, legato=False):
    """(midi, seconds[, vel]) in a row -> events (``cello_listen._seq``)."""
    from tutti.woodwind.air import Event

    ev, t = [], start
    for k, item in enumerate(notes):
        m, d = item[0], item[1]
        v = item[2] if len(item) > 2 else vel
        ev.append(Event(t, m, True, v))
        last = k == len(notes) - 1
        off = t + d + (0.005 if legato and not last else -gap)
        ev.append(Event(off, m, False))
        t += d
    ev.sort(key=lambda e: (e.t_s, e.on))
    return ev, t + 0.8


def takes() -> dict:
    out = {}
    out["open_strings"] = (
        *_seq([(m, 2.0) for m in (48, 55, 62, 69)], gap=0.25),
        {"vibrato": False},
    )
    held = [(55, 1.8, VEL[d]) for d in VEL] + [(62, 1.8, VEL[d]) for d in VEL]
    out["held_pp_mf_ff"] = (*_seq(held, gap=0.3), {"vibrato": False})
    up = [48, 50, 52, 53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72]
    out["scale_c"] = (*_seq([(m, 0.45) for m in up + up[-2::-1]], gap=0.05), {})
    line = [(55, 0.9), (57, 0.45), (59, 0.45), (60, 1.2), (64, 0.9), (62, 0.45), (60, 0.45),
            (59, 0.9), (57, 0.6), (52, 0.9), (48, 1.6)]  # fmt: skip
    out["legato_vib"] = (*_seq(line, legato=True), {})
    swell = [(55, 1.4, v) for v in (0.15, 0.35, 0.55, 0.75, 0.9, 0.55, 0.2)]
    out["swell_g3"] = (*_seq(swell, gap=0.08), {"vibrato": False})
    return out


def render(name: str, tag: str) -> dict:
    from tutti.core import common
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import engine as en

    ev, seconds, kw = takes()[name]
    vib = kw.pop("vibrato", True)
    ctl, plan = va.perform_plan(ev, seconds, seed=7, natural=True, vibrato=vib, **kw)
    out = va.simulate(ctl)
    fs = en.FS_SIM
    motion = []
    times = [nt[0] for nt in plan.notes] + [seconds]
    for k, (t, midi, p, _leg) in enumerate(plan.notes):
        t1 = min(times[k + 1], t + 1.5)
        f0 = 440 * 2 ** ((midi - 69) / 12)
        a, b = int((t + min(0.12, 0.4 * (t1 - t))) * fs), int(t1 * fs)
        if b - a < int(0.05 * fs):
            continue
        vb = float(np.median(np.abs(ctl.bow_v_m_s[a:b])))
        dv = out["slip"][a:b, p.string] * np.sign(ctl.bow_v_m_s[a:b])
        motion.append(va.classify_motion(dv, f0, vb, fs))
    x = va.to_wav(out["radiated"], common.FS)
    s_ = common.finish(tag, name, x, root=OUT)
    # the bridge's force kept, to radiate the same take through other laws (``reradiate``)
    FORCES.mkdir(parents=True, exist_ok=True)
    np.save(FORCES / f"{tag}_{name}.npy", out["bridge_n"].astype(np.float64))
    return {**s_, "take": name,
            "notes": [(round(t, 3), m, [p.string, p.finger, p.offset, p.position]) for t, m, p, _ in plan.notes],
            "motion": motion,
            "spl_db_rms_1m": round(float(20 * np.log10(np.sqrt(np.mean(out["radiated"] ** 2)) / 2e-5)), 1)}  # fmt: skip


FORCES = ROOT / "cache" / "strings" / "viola" / "listen_forces"


def radiate(force: np.ndarray, law_json: Path) -> np.ndarray:
    """The pressure at 1 m from the bridge's horizontal force through a radiation law (the body's
    radiativity, ``body.radiativity``, and the cancellation below A0): the engine's ``radiated``
    offline, linear in the force (the bow drives the horizontal only)."""
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import engine as en

    r = json.loads(law_json.read_text(encoding="utf-8"))
    law = bd.Radiation(r["air"], r["plate"], r["stat"], r["knee_hz"], r["slope"], r["source"])
    n = 1 << int(np.ceil(np.log2(force.size + en.FS_SIM)))
    f = np.fft.rfftfreq(n, 1 / en.FS_SIM)
    h = bd.radiativity(va.body(None, law), f)
    y = np.fft.irfft(np.fft.rfft(force, n) * h, n)[: force.size]
    if r.get("hp_hz"):
        # the engine's causal filter (``viola.simulate``), not its magnitude alone
        from scipy import signal

        sos = signal.butter(2, r["hp_hz"], "highpass", fs=en.FS_SIM, output="sos")
        y = signal.sosfilt(sos, y)
    return y


def reradiate(names: list[str], tag: str, laws: list[Path]) -> list[dict]:
    """Every take radiated through each law: <take>__<law's file stem>.wav, loudness-matched."""
    from tutti.core import common
    from tutti.strings.viola import viola as va

    res = []
    for name in names:
        force = np.load(FORCES / f"{tag}_{name}.npy")
        for lj in laws:
            y = va.to_wav(radiate(force, lj), common.FS)
            res.append(common.finish(tag, f"{name}__{lj.stem}", y, root=OUT))
    return res


def real(tag: str) -> list[dict]:
    """The real violas beside the takes, each a run of held notes as recorded (no cut inside a
    note), loudness-matched."""
    from scipy import signal

    from tutti.core import common
    from tutti.strings.viola import reference as vr

    res = []

    def put(take: str, segs: list[tuple[np.ndarray, float]], gap_s: float = 0.25) -> None:
        parts = []
        for x, fs in segs:
            y = signal.resample_poly(x, common.FS, int(fs)) if fs != common.FS else x
            y = y / max(np.sqrt(np.mean(y * y)), 1e-12)
            parts += [y, np.zeros(int(gap_s * common.FS))]
        res.append(common.finish(tag, take, np.concatenate(parts), root=OUT))

    def whole(ref: str, dyn: str, key: tuple[int, int]):
        """A held note's whole run (onset to release) from an Iowa file."""
        for p, s, rng in vr.files(ref, dyn):
            if s != key[0] or key[1] not in rng:
                continue
            x, fs = vr._load(p)
            for a, b in vr._runs(x, fs):
                q = (b - a) // 4
                if vr._pitch_midi(x[a + q : b - q], fs, rng) == key[1]:
                    return x[max(a - int(0.05 * fs), 0) : b], fs
        return None

    opens = [whole("iowa12", "mf", (s, m)) for s, m in enumerate((48, 55, 62, 69))]
    put("real_open_strings_iowa12", [o for o in opens if o is not None])
    held = [whole("iowa12", d, (1, 55)) for d in VEL] + [whole("iowa12", d, (2, 62)) for d in VEL]
    put("real_held_pp_mf_ff_iowa12", [h for h in held if h is not None])
    # TinySOL's open strings at mf (whole files)
    import soundfile as sf

    ts = []
    for name in ("C3-mf-4c", "G3-mf-3c", "D4-mf-2c", "A4-mf-1c"):
        p = next(iter(vr.TINYSOL.glob(f"Va-ord-{name}-N*.wav")), None)
        if p is not None:
            x, fs = sf.read(p)
            ts.append(((x if x.ndim == 1 else x.mean(axis=1)), float(fs)))
    put("real_open_strings_tinysol", ts)
    # the Philharmonia violist's long (1.5 s) notes G3, C4, D4, as recorded, the loudest he has of
    # each up to forte
    ph = []
    for note in ("G3", "C4", "D4"):
        for d in ("forte", "mezzo-piano", "piano", "pianissimo"):
            p = vr.PHIL / f"viola_{note}_15_{d}_arco-normal.mp3"
            if p.exists():
                ph.append(vr._load(p))
                break
    put("real_held_phil", ph)
    return res


README = """# The viola, first listening set ({tag})

Every file is at -20 LUFS, dry (and `_plate` with the plate reverb). Real violas are the `real_*`
files.

**The body's radiation (2026-12-10, second set).** The first set's ring (the open G's 11th harmonic at
2156 Hz the note's loudest, 38 dB over the Philharmonia violist's) was single modes' drawn areas, which a
third-octave fit can't see. Now: the body fit's unpinned poles (Q 300-500) dropped, and each fitted mode's
area carries a factor fitted to the real violas' harmonics in 1/12 octaves (with their tone and their
notes' evenness), held to its draw. Against each real viola alone 4.2-5.1 dB rms (the real violas
against each other's median: 4.0-5.6).

- `open_strings` beside `real_open_strings_iowa12` and `real_open_strings_tinysol`: the C, G, D, A open, mf,
  2 s each, no vibrato. Listen for: the tone of each string (the C's depth, the A's edge), scratch,
  the start.
- `held_pp_mf_ff` beside `real_held_pp_mf_ff_iowa12`: G3 then D4, each pp / mf / ff. Listen for: the dynamic
  range and how the colour changes with it.
- `swell_g3`: G3 from pp to ff and back (no real file: Iowa's dynamics above are the reference).
- `scale_c`: C3-C5 and back, detache, with vibrato. Listen for: stopped notes against open ones, the shifts.
- `legato_vib` beside `real_held_phil`: a slow slurred line with the violists' vibrato (URMP: 5.5 Hz,
  +-14.7 cents). Listen for: the vibrato's speed and width, the slurs.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tag", default="listen")
    ap.add_argument("--no-real", action="store_true")
    ap.add_argument("--real-only", action="store_true")
    ap.add_argument(
        "--laws", nargs="*", default=[], help="radiation jsons to radiate each take through"
    )
    ap.add_argument("--laws-only", action="store_true", help="re-radiate the kept forces only")
    a = ap.parse_args()
    names = [] if a.real_only else (a.only or list(takes()))
    res = []
    if not a.laws_only:
        with ProcessPoolExecutor(a.workers) as ex:
            res = list(ex.map(render, names, [a.tag] * len(names)))
    if a.laws:
        res += reradiate(names, a.tag, [Path(x) for x in a.laws])
    if not a.no_real and not a.laws_only:
        res += real(a.tag)
    path = OUT / a.tag / "summary.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update({r["take"]: r for r in res})
    path.write_text(json.dumps(old, indent=1) + "\n", encoding="utf-8", newline="\n")
    (OUT / a.tag / "README.md").write_text(README.format(tag=a.tag), encoding="utf-8", newline="\n")
    for r in res:
        print(r["take"], r.get("motion"), r.get("spl_db_rms_1m"))


if __name__ == "__main__":
    main()
