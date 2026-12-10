"""The real double basses to compare with (docs/strings/BASS_PLAN.md "References"). Three, as the
cello's lesson asks (CELLO_PLAN.md: Iowa's cello was the bright outlier against two others):

- **iowa01** the University of Iowa MIS bass, pre-2012 set (web:
  https://theremin.music.uiowa.edu/MISdoublebass.html): a Wurlitzer upright bass, Alison Mann,
  2001, anechoic, a Neumann KM 84 at 5 feet, 16 bit / 44.1 kHz mono; arco and pizz at pp / mf / ff,
  each string's notes chromatically (``Bass.arco.<dyn>.sul<S>.<from><to>.aiff``).
- **iowa12** the 2012 set (web: https://theremin.music.uiowa.edu/MISDoubleBass2012.html): an Anton
  Krutz bass (2004), Mike White, anechoic, an Earthworks QTC40 at 5 feet, 24 bit / 44.1 kHz;
  arco and pizz at pp / mf / ff, the C extension's C1-Eb1 too (``Bass.arco.sul<S>.<dyn>.<from><to>
  .mono.aif``).
- **phil** the Philharmonia Orchestra's bassist (``philharmonia``: mp3, a close, dry-ish room; the
  ``arco-normal`` notes at pp-ff, 0.25-1.5 s, and the articulations).

Downloaded 2026-12-09 (the URL lists beside the 2012 files) to the untracked ``real instrument
samples/Iowa MIS double bass[ pizz| 2012]/`` and ``Philharmonia strings/double bass/``.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from tutti.core import reference as wr
from tutti.strings.violin import reference as vref

SAMPLES = wr.SAMPLES
if not (SAMPLES / "Iowa MIS double bass").exists():  # a worktree reaches the main checkout's
    SAMPLES = SAMPLES.parents[1] / "Tutti Physics Based Instruments" / "real instrument samples"
IOWA01 = SAMPLES / "Iowa MIS double bass"
IOWA01_PIZZ = SAMPLES / "Iowa MIS double bass pizz"
IOWA12 = SAMPLES / "Iowa MIS double bass 2012"
PHIL = SAMPLES / "Philharmonia strings" / "double bass"
STRINGS = ("E", "A", "D", "G")  # the C extension's notes are on the E ("sulC" in iowa12)
DYNAMICS = ("pp", "mf", "ff")
REFS = ("iowa01", "iowa12", "phil")
CACHE = Path(__file__).resolve().parents[3] / "cache" / "strings" / "bass" / "refs"


def _cached(kind: str):
    """Keep a reader's notes on disk (the files and this module's cut are fixed; delete the folder
    after changing the cut)."""

    def wrap(fn):
        def inner(ref: str, dyn: str, *a, **kw):
            path = CACHE / f"{kind}_{ref}_{dyn}.npz"
            if path.exists() and not a and not kw:
                with np.load(path) as z:
                    return {tuple(int(v) for v in k.split("_")): z[k] for k in z.files}
            out = fn(ref, dyn, *a, **kw)
            if not a and not kw:
                CACHE.mkdir(parents=True, exist_ok=True)
                np.savez(path, **{f"{k[0]}_{k[1]}": v for k, v in out.items()})
            return out

        return inner

    return wrap


def _range(key: str) -> range:
    parts = re.findall(r"[A-G][b#]?\d", key)
    return range(vref.midi_of(parts[0]), vref.midi_of(parts[-1]) + 1)


def files(ref: str, dyn: str, kind: str = "arco") -> list[tuple[Path, int, range]]:
    """(path, string index, the notes in it) for one reference and dynamic."""
    out = []
    if ref == "iowa01":
        root = IOWA01 if kind == "arco" else IOWA01_PIZZ
        for p in sorted(root.glob(f"Bass.{kind}.{dyn}.sul*.aiff")):
            s, rng = p.name.split(".")[3][3:], p.name.split(".")[4]
            out.append((p, STRINGS.index(s), _range(rng)))
    elif ref == "iowa12":
        for p in sorted(IOWA12.glob(f"Bass.{kind}.sul*.{dyn}.*.mono.aif")):
            s, rng = p.name.split(".")[2][3:], p.name.split(".")[4]
            out.append((p, 0 if s == "C" else STRINGS.index(s), _range(rng)))
    else:
        raise ValueError(ref)
    return out


def _runs(x: np.ndarray, fs: float, below_db: float = -35.0, min_s: float = 0.3):
    hop = int(0.01 * fs)
    env = np.sqrt(np.convolve(x * x, np.ones(hop) / hop, "same"))[::hop]
    on = 20 * np.log10(np.maximum(env, 1e-12) / env.max()) > below_db
    runs, start = [], None
    for i, v in enumerate(np.append(on, False)):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if (i - start) * 0.01 > min_s:
                runs.append((start * hop, i * hop))
            start = None
    return runs


def _load(p: Path) -> tuple[np.ndarray, float]:
    import soundfile as sf

    x, fs = sf.read(p)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return x - x.mean(), float(fs)


@_cached("held")
def held_notes(ref: str, dyn: str, verify_cents: float = 50.0) -> dict[tuple[int, int], np.ndarray]:
    """(string index, midi) -> the middle half of each held note (44.1 kHz), for the notes the
    run finder cut at the right pitch. The Iowa files hold a string's notes chromatically; a run's
    pitch picks its note (a run that falls between notes is dropped), so a split or a missing note
    doesn't shift the rest."""
    if ref == "phil":
        return _phil_held(dyn)
    out = {}
    for p, s, rng in files(ref, dyn):
        x, fs = _load(p)
        for a, b in _runs(x, fs):
            q = (b - a) // 4
            seg = x[a + q : b - q]
            m = _pitch_midi(seg, fs, rng)
            if m is None or (s, m) in out:
                continue
            t = wr.tone(seg, fs, wr.hz(m))
            if abs(1200 * np.log2(t.f0_hz / wr.hz(m))) < verify_cents:
                out[(s, m)] = seg
    return out


def _pitch_midi(seg: np.ndarray, fs: float, rng: range) -> int | None:
    from tutti.woodwind.air import yin_track

    _t, f, _ = yin_track(seg[: int(0.6 * fs)], fs, fmin=wr.hz(rng[0]) * 0.8,
                         fmax=wr.hz(rng[-1]) * 1.25)  # fmt: skip
    f = f[np.isfinite(f)]
    if f.size < 5:
        return None
    m = 69 + 12 * np.log2(np.median(f) / 440.0)
    mi = int(round(m))
    return mi if mi in rng and abs(m - mi) < 0.4 else None


PHIL_DYN = {"pp": ("pianissimo",), "mf": ("mezzo-forte",), "ff": ("fortissimo",)}


def _phil_held(dyn: str) -> dict[tuple[int, int], np.ndarray]:
    """The Philharmonia bassist's 1-1.5 s arco-normal notes at a dynamic (string unknown: -1),
    the middle half of the note's sounding part."""
    out = {}
    for p in sorted(PHIL.glob("double-bass_*_arco-normal.mp3")):
        parts = p.stem.split("_")
        note, length, d = parts[1], parts[2], parts[3]
        if d not in PHIL_DYN[dyn] or length not in ("1", "15"):
            continue
        m = vref.midi_of(note.replace("s", "#"))
        if (-1, m) in out and length == "1":
            continue
        x, fs = _load(p)
        runs = _runs(x, fs, -30.0, 0.3)
        if not runs:
            continue
        a, b = max(runs, key=lambda r: r[1] - r[0])
        q = (b - a) // 4
        out[(-1, m)] = x[a + q : b - q]
    return out


@_cached("pizz")
def pizz_notes(ref: str, dyn: str) -> dict[tuple[int, int], np.ndarray]:
    """(string index, midi) -> one pluck from its onset to the next (or the file's end)."""
    from tutti.woodwind.air import yin_track

    out = {}
    for p, s, rng in files(ref, dyn, "pizz"):
        x, fs = _load(p)
        ons = vref.onsets(x, fs)
        for k, a in enumerate(ons):
            b = ons[k + 1] if k + 1 < len(ons) else x.size
            seg = x[a:b]
            lo = int(0.05 * fs)
            _t, f, _ = yin_track(seg[lo : lo + int(0.6 * fs)], fs, fmin=wr.hz(rng[0]) * 0.8,
                                 fmax=wr.hz(rng[-1]) * 1.25)  # fmt: skip
            f = f[np.isfinite(f)]
            if f.size < 5:
                continue
            m = 69 + 12 * np.log2(np.median(f) / 440.0)
            mi = int(round(m))
            if mi in rng and abs(m - mi) < 0.6 and (s, mi) not in out:
                out[(s, mi)] = seg
    return out
