"""Play a transcribed score with placeholder tones, to check its notes by ear (and as MIDI).

Step 5 of digitizing a printed score (docs/orchestration/SCORE_DIGITIZING.md). A wrong note in a
transcription is easier to hear than to see: this renders the parts with simple, distinct
synthetic timbres (not the instruments) at the score's tempo, so a listener can follow along in
the PDF. It also writes a standard MIDI file (one track per part) for a notation program or DAW.

    # everything, as WAV and MIDI
    python scripts/scores/ly_audio.py SCORE.ly --out OUT/danse_arabe
    # bars 30-44, the violins loud and the rest quietly underneath
    python scripts/scores/ly_audio.py SCORE.ly --bars 30-44 --parts vnI vnII --context --out OUT/x

Timbres by part-name prefix (TIMBRES): flutes near-sine, double reeds bright, clarinets odd
harmonics, bassoons and low strings saw-like, violins and violas saw with vibrato, percussion
(``tamb``, ``perc``) noise bursts. Staccato plays half length, slurred notes full, others 90 %;
grace notes take 60 ms before their beat; ``trem:N`` repeats the note in N-th notes; printed
dynamics set the level (DYN). The WAV is loudness-matched to -20 LUFS (the project's rule).
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import mido
import numpy as np
import pyloudnorm
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.performance.score import Movement, Note, lilypond_movements  # noqa: E402

FS = 48000
# placeholder levels per printed dynamic (amplitude), for hearing the shape, not a calibration
DYN = {"ppppp": 0.1, "pppp": 0.13, "ppp": 0.17, "pp": 0.22, "p": 0.3, "mp": 0.4, "mf": 0.52,
       "f": 0.66, "ff": 0.8, "fff": 0.9, "fp": 0.66, "sf": 0.8, "sfz": 0.8, "fz": 0.8}  # fmt: skip
# harmonic amplitudes (1st, 2nd, ...), vibrato depth (semitones), General MIDI program
TIMBRES = {
    "picc": ([1, 0.1], 0.1, 72),
    "fl": ([1, 0.2, 0.05], 0.1, 73),
    "ob": ([0.6, 1, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2], 0.08, 68),
    "ca": ([0.8, 1, 0.7, 0.5, 0.4, 0.3, 0.2], 0.08, 69),
    "bcl": ([1, 0.05, 0.5, 0.05, 0.3, 0.05, 0.2], 0.0, 71),
    "cl": ([1, 0.05, 0.6, 0.05, 0.35, 0.05, 0.2], 0.0, 71),
    "fg": ([1, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.15], 0.0, 70),
    "vn": ([1 / k for k in range(1, 12)], 0.15, 40),
    "va": ([1 / k for k in range(1, 12)], 0.15, 41),
    "vc": ([1 / k for k in range(1, 12)], 0.12, 42),
    "cb": ([1 / k for k in range(1, 10)], 0.08, 43),
}
PERC = ("tamb", "perc", "tri", "cym", "bd", "sd")


def prefix(part: str, table: dict | tuple) -> str | None:
    for k in sorted(table, key=len, reverse=True):
        if part.lower().startswith(k):
            return k
    return None


def seconds_per_quarter(mv: Movement, override: float | None) -> float:
    if override:
        return 60 / override
    if mv.tempo and mv.tempo[1]:
        unit, bpm, _ = mv.tempo
        return 60 / bpm / float(unit)
    return 0.5


def tone(
    midi: int, dur_s: float, amp: float, harm: list[float], vib: float, seed: int
) -> np.ndarray:
    n = max(1, int(dur_s * FS))
    t = np.arange(n) / FS
    f0 = 440 * 2 ** ((midi - 69) / 12)
    rng = np.random.default_rng(seed)
    if vib:
        ph0 = rng.uniform(0, 2 * np.pi)
        f = f0 * 2 ** (vib / 12 * np.sin(2 * np.pi * 5.5 * t + ph0) * np.minimum(1, t / 0.3))
        phase = 2 * np.pi * np.cumsum(f) / FS
    else:
        phase = 2 * np.pi * f0 * t
    y = sum(a * np.sin(k * phase) for k, a in enumerate(harm, 1) if k * f0 < FS / 2 - 1000)
    y = y / sum(harm)
    att, rel = min(0.02, dur_s / 4), min(0.05, dur_s / 3)
    env = np.minimum(1, t / att) * np.minimum(1, (dur_s - t) / rel).clip(0)
    return amp * y * env


def hit(dur_s: float, amp: float, seed: int) -> np.ndarray:
    n = max(1, int(min(dur_s, 0.12) * FS))
    t = np.arange(n) / FS
    noise = np.random.default_rng(seed).standard_normal(n)
    noise = np.diff(noise, prepend=0)  # brighter
    return amp * 0.5 * noise * np.exp(-t / 0.03)


def window(
    notes: list[Note], t0_q: Fraction, t1_q: Fraction | None
) -> list[tuple[int, Note, float]]:
    """(index, note, level) for the notes sounding in [t0_q, t1_q) (quarters): a note held in
    from before starts at t0_q, one held past t1_q stops there, and the dynamics printed before
    t0_q still set the level."""
    level = DYN["mf"]
    out = []
    for i, n in enumerate(notes):
        for m in n.marks:
            if m.startswith("dyn:") and m[4:] in DYN:
                level = DYN[m[4:]]
        if n.onset + n.beats < t0_q or (n.beats and n.onset + n.beats == t0_q):
            continue
        if t1_q is not None and n.onset >= t1_q:
            continue
        if n.onset < t0_q:  # held in from before the range
            n = replace(n, onset=t0_q, beats=n.onset + n.beats - t0_q)
        if t1_q is not None and n.onset + n.beats > t1_q:
            n = replace(n, beats=t1_q - n.onset)
        out.append((i, n, level))
    return out


def play_part(
    pname: str,
    notes: list[Note],
    spq: float,
    t0_q: Fraction,
    gain: float,
    t1_q: Fraction | None = None,
) -> list[tuple[int, np.ndarray]]:
    """(start sample, audio) for each note of a part sounding in [t0_q, t1_q) (``window``)."""
    perc = pname.lower().startswith(PERC)
    harm, vib, _ = TIMBRES.get(prefix(pname, TIMBRES) or "", ([1, 0.3, 0.1], 0.0, 0))
    out = []
    for i, n, level in window(notes, t0_q, t1_q):
        start_s = float(n.onset - t0_q) * spq
        if n.beats == 0:  # a grace note: just before its beat
            start_s -= 0.06
            dur_s = 0.055
        else:
            dur_s = float(n.beats) * spq
            legato = i + 1 < len(notes) and notes[i + 1].slurred
            if "staccato" in n.marks or "staccatissimo" in n.marks:
                dur_s *= 0.5
            elif not legato:
                dur_s *= 0.92
        trem = next((int(m[5:]) for m in n.marks if m.startswith("trem:")), 0)
        strokes = [(start_s, dur_s)]
        if trem and n.beats:
            step = 4 / trem * spq
            k = max(1, round(float(n.beats) * spq / step))
            strokes = [(start_s + i * step, step * 0.9) for i in range(k)]
        amp = level * gain * (1.3 if "accent" in n.marks else 1.0)
        pitches = n.chord or (n.midi,)
        for s, d in strokes:
            if s < 0:
                continue
            seed = n.index * 7 + int(s * 1000)
            if perc:
                out.append((int(s * FS), hit(d, amp, seed)))
            else:
                for p in pitches:
                    out.append(
                        (int(s * FS), tone(p, d, amp / len(pitches) ** 0.5, harm, vib, seed))
                    )
    return out


def write_midi(
    parts: dict[str, list[Note]],
    spq: float,
    t0_q: Fraction,
    path: Path,
    t1_q: Fraction | None = None,
) -> None:
    tpq = 480
    mf = mido.MidiFile(ticks_per_beat=tpq)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("set_tempo", tempo=int(spq * 1e6)))
    mf.tracks.append(meta)
    for ch, (pname, notes) in enumerate(parts.items()):
        tr = mido.MidiTrack()
        tr.append(mido.MetaMessage("track_name", name=pname))
        perc = pname.lower().startswith(PERC)
        chan = 9 if perc else ch % 16 if ch % 16 != 9 else 15
        prog = TIMBRES.get(prefix(pname, TIMBRES) or "", ([], 0, 0))[2]
        if not perc:
            tr.append(mido.Message("program_change", channel=chan, program=prog))
        evs = []
        for _, n, level in window(notes, t0_q, t1_q):
            on = int((n.onset - t0_q) * tpq)
            off = on + max(1, int(n.beats * tpq * (Fraction(1, 2) if "staccato" in n.marks else 1)))
            if n.beats == 0:
                on, off = on - tpq // 8, on
            if on < 0:
                continue
            vel = int(min(127, 20 + level * 120))
            for p in n.chord or (n.midi,):
                p = 54 if perc else p  # tambourine on GM percussion
                evs += [(on, 1, p, vel), (off, 0, p, 0)]
        evs.sort(key=lambda e: (e[0], e[1]))
        last = 0
        for t, kind, p, vel in evs:
            msg = "note_on" if kind else "note_off"
            tr.append(mido.Message(msg, channel=chan, note=p, velocity=vel, time=t - last))
            last = t
        mf.tracks.append(tr)
    mf.save(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("score", type=Path)
    ap.add_argument("--out", type=Path, required=True, help="path stem: writes .wav and .mid")
    ap.add_argument("--parts", nargs="*", help="these parts (default all)")
    ap.add_argument("--context", action="store_true", help="the other parts quietly (-14 dB)")
    ap.add_argument("--bars", help="a bar range, e.g. 30-44")
    ap.add_argument("--bpm-quarter", type=float, help="override the tempo (quarters a minute)")
    a = ap.parse_args()

    movements = lilypond_movements(a.score.read_text(encoding="utf-8"))
    first = next(iter(movements.values()))
    spq = seconds_per_quarter(first, a.bpm_quarter)
    b0, b1 = (1, 10**6)
    if a.bars:
        x, _, y = a.bars.partition("-")
        b0, b1 = int(x), int(y or x)
    t0_q = first.partial + (b0 - 1) * first.bar_beats if b0 > 1 else Fraction(0)
    t1_q = first.partial + b1 * first.bar_beats if a.bars else None

    chosen = set(a.parts or movements)
    unknown = chosen - set(movements)
    if unknown:
        raise SystemExit(f"no such part(s): {sorted(unknown)}; parts: {list(movements)}")
    parts: dict[str, list[Note]] = {}
    gains: dict[str, float] = {}
    for pname, mv in movements.items():
        if pname not in chosen and not a.context:
            continue
        parts[pname] = mv.unfold()
        gains[pname] = 1.0 if pname in chosen else 10 ** (-14 / 20)

    pieces = []
    for pname, notes in parts.items():
        pieces += play_part(pname, notes, spq, t0_q, gains[pname], t1_q)
    end = max((s + len(y) for s, y in pieces), default=FS) + FS // 2
    mix = np.zeros(end)
    for s, y in pieces:
        mix[s : s + len(y)] += y
    meter = pyloudnorm.Meter(FS)
    loud = meter.integrated_loudness(mix)
    if np.isfinite(loud):
        mix = pyloudnorm.normalize.loudness(mix, loud, -20.0)
    peak = np.abs(mix).max()
    if peak > 0.99:
        mix *= 0.99 / peak
    a.out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(a.out.with_suffix(".wav"), mix.astype(np.float32), FS, subtype="PCM_16")
    chosen_parts = {k: v for k, v in parts.items() if k in chosen}
    write_midi(chosen_parts, spq, t0_q, a.out.with_suffix(".mid"), t1_q)
    print(f"{len(parts)} parts, {end / FS:.1f} s -> {a.out.with_suffix('.wav')} (+ .mid)")


if __name__ == "__main__":
    main()
