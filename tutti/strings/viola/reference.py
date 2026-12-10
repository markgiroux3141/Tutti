"""The real violas to compare with (docs/strings/VIOLA_PLAN.md "References"). Several, as the
cello's lesson asks (CELLO_PLAN.md: Iowa's cello was the bright outlier against two others):

- **iowa96** the University of Iowa MIS viola, pre-2012 set (web:
  https://theremin.music.uiowa.edu/MISviola.html): Charletta Taylor, 1996-03-02, anechoic, a
  Neumann KM 84 at 5 feet, 16 bit / 44.1 kHz mono; arco and pizz at pp / mf / ff, each string's
  notes chromatically (``Viola.{arco,pizz}.sul<S>.<dyn>.<from><to>.aiff``).
- **iowa12** the 2012 set (web: https://theremin.music.uiowa.edu/MISViola2012.html): an Anton
  Krutz viola (2001), Manuel Tabora, 2012-05-11, anechoic, an Earthworks QTC40 at 5 feet; the mono
  16 bit / 44.1 kHz files, arco and pizz at pp / mf / ff
  (``Viola.{arco,pizz}.sul<S>.<dyn>.<from><to>.mono.aif``).
- **phil** the Philharmonia Orchestra's violist (``philharmonia``: mp3, a close, dry-ish room).
  His ``arco-normal`` notes are at pianissimo / piano / mezzo-piano / forte / fortissimo (no
  mezzo-forte): "mf" here is his mezzo-piano, "f" his forte.
- **tinysol** TinySOL (Zenodo 3685367, CC BY 4.0; IRCAM's Studio On Line, 1996-1999), viola
  ordinario at pp / mf / ff, the string in the file name (``Va-ord-<pitch>-<dyn>-<n>c-<misc>.wav``,
  1c = A ... 4c = C); the ``T`` (retuned) and ``R`` (transposed) files are skipped.

URMP's violists' phrases (``URMP_strings/Dataset/*/AuSep_*_va_*.wav``, with note and f0 annotations)
are read by the scripts that measure phrases, not here.

Downloaded 2026-12-10 (the URL lists in each Iowa folder's ``urls.txt``) to the untracked ``real
instrument samples/Iowa MIS viola[ pizz| 2012]/``, ``Philharmonia strings/viola/`` (from the Strings
zip), ``TinySOL viola/``.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from tutti.core import reference as wr
from tutti.strings.violin import reference as vref

SAMPLES = wr.SAMPLES
if not (SAMPLES / "Iowa MIS viola").exists():  # a worktree reaches the main checkout's samples
    SAMPLES = SAMPLES.parents[1] / "Tutti Physics Based Instruments" / "real instrument samples"
IOWA96 = SAMPLES / "Iowa MIS viola"
IOWA96_PIZZ = SAMPLES / "Iowa MIS viola pizz"
IOWA12 = SAMPLES / "Iowa MIS viola 2012"
PHIL = SAMPLES / "Philharmonia strings" / "viola"
TINYSOL = SAMPLES / "TinySOL viola" / "Strings" / "Viola" / "ordinario"
URMP = SAMPLES / "URMP_strings" / "Dataset"
STRINGS = ("C", "G", "D", "A")
DYNAMICS = ("pp", "mf", "ff")
REFS = ("iowa96", "iowa12", "phil", "tinysol")
CACHE = Path(__file__).resolve().parents[3] / "cache" / "strings" / "viola" / "refs"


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
    """(path, string index, the notes in it) for one Iowa reference and dynamic."""
    out = []
    if ref == "iowa96":
        root = IOWA96 if kind == "arco" else IOWA96_PIZZ
        pattern = f"Viola.{kind}.sul*.{dyn}.*.aiff"
    elif ref == "iowa12":
        root = IOWA12
        pattern = f"Viola.{kind}.sul*.{dyn}.*.mono.aif"
    else:
        raise ValueError(ref)
    for p in sorted(root.glob(pattern)):
        parts = p.name.split(".")
        out.append((p, STRINGS.index(parts[2][3:]), _range(parts[4])))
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
    """Any of the references (AIFF, WAV, the Philharmonia's mp3: libsndfile reads them all), as
    mono."""
    import soundfile as sf

    x, fs = sf.read(p)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if p.parent == IOWA12:
        # Iowa 2012's mono files hold 96 kHz audio under a 44.1 kHz header: read at 44.1 every note
        # sounded 0.459 x its name (A4 203 Hz, A#4 213, B4 226; 44.1 / 96 = 0.459), at 96 kHz on it
        # (checked over all four strings at ff and the plucks, 2026-12-10)
        fs = 96000
    return x - x.mean(), float(fs)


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


@_cached("held")
def held_notes(ref: str, dyn: str, verify_cents: float = 50.0) -> dict[tuple[int, int], np.ndarray]:
    """(string index, midi) -> the middle half of each held note, for the notes cut at the right
    pitch (the string -1 where the reference doesn't say). The Iowa files hold a string's notes
    chromatically; a run's pitch picks its note (a run between notes is dropped), so a split or a
    missing note doesn't shift the rest."""
    if ref == "phil":
        return _phil_held(dyn)
    if ref == "tinysol":
        return _tinysol_held(dyn)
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


PHIL_DYN = {"pp": "pianissimo", "p": "piano", "mf": "mezzo-piano", "f": "forte", "ff": "fortissimo"}


def _phil_held(dyn: str) -> dict[tuple[int, int], np.ndarray]:
    """The violist's 1-1.5 s arco-normal notes at a dynamic (string unknown: -1), the middle half of
    the note's sounding part."""
    out = {}
    for p in sorted(PHIL.glob("viola_*_arco-normal.mp3")):
        parts = p.stem.split("_")
        note, length, d = parts[1], parts[2], parts[3]
        if d != PHIL_DYN[dyn] or length not in ("1", "15"):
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


_TINYSOL = re.compile(r"Va-ord-([A-G]#?\d)-(pp|mf|ff)-(\d)c-(N|N_R100[ud]?)\.wav$")


def _tinysol_held(dyn: str) -> dict[tuple[int, int], np.ndarray]:
    """TinySOL's untouched (``N``) notes at a dynamic, by string (1c = A ... 4c = C)."""
    out = {}
    for p in sorted(TINYSOL.glob(f"Va-ord-*-{dyn}-*.wav")):
        g = _TINYSOL.search(p.name)
        if g is None or g.group(4) != "N":
            continue
        s = 4 - int(g.group(3))
        m = vref.midi_of(g.group(1))
        x, fs = _load(p)
        runs = _runs(x, fs, -30.0, 0.3)
        if not runs:
            continue
        a, b = max(runs, key=lambda r: r[1] - r[0])
        q = (b - a) // 4
        out[(s, m)] = x[a + q : b - q]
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


def urmp_stems() -> list[tuple[Path, Path]]:
    """(audio, notes) for each distinct violist take (URMP reuses a take in two arrangements of a
    piece: 24 / 25 Pirates, 26 / 27 King, 38 / 39 Jerusalem; the later copy is dropped)."""
    import hashlib

    seen, out = set(), []
    for wav in sorted(URMP.glob("*/AuSep_*_va_*.wav")):
        notes = wav.with_name(wav.name.replace("AuSep_", "Notes_").replace(".wav", ".txt"))
        # the audio's bytes, and the note list's (the Rondeau's take is in 35, 36 and 37 with
        # different audio bytes and the same notes)
        h = hashlib.md5(wav.read_bytes()).hexdigest()
        hn = hashlib.md5(notes.read_bytes()).hexdigest() if notes.exists() else h
        if h in seen or hn in seen:
            continue
        seen.update((h, hn))
        out.append((wav, notes))
    return out
