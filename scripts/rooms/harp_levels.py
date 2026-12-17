"""The harp's level for the room: its single notes at ff measured, its gain written
(docs/strings/HARP_RUST_PLAN.md HR5).

Weinzierl et al. 2018 (Table I, `levels.WEINZIERL_2018`) give the harp no average over its
notes, only its loudest note at ff (91 dB re 1 pW) and its softest at pp (54). So the method is
theirs on single notes: data/scores/sketches/harp_level_notes.ly (C and G from C1 to G7 at ff,
one every 2 s) played through the Rust session with the take's nine channels, each note's sound
power over the first second after its pluck (`NOTE_S`, design: a plucked note has no steady
part to measure; the paper's window for a decaying note is not stated), and the gain that puts
our loudest note on theirs written to config/rooms/source_levels.json. The same notes at pp
are measured too and the softest written beside theirs: a check of the dynamic range, which
the gain leaves as it is. Only the harp's entry is written.

    uv run python scripts/rooms/harp_levels.py

Run it again after anything that changes the harp's output (its body, its radiation, its
player's grips).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf

from tutti.core.common import FS, REPO
from tutti.rooms import levels

SCORE = REPO / "data" / "scores" / "sketches" / "harp_level_notes.ly"
TUTTI = REPO / "target" / "release" / "tutti.exe"
LEAD_S = 0.3  # the session's lead-in before the first note (tutti-session lower::LEAD_S)
STEP_S = 2.0  # a note every 2 s (2/4 at 60, the sketch's)
NOTE_S = 1.0  # each note measured over its first second (design)
NOTES = ("C1", "G1", "C2", "G2", "C3", "G3", "C4", "G4", "C5", "G5", "C6", "G6", "C7", "G7")


def note_powers(score: Path, tmp: Path, tag: str) -> list[float]:
    """Each note's sound power over its first `NOTE_S`, dB re 1 pW."""
    wav, ch = tmp / f"harp_{tag}.wav", tmp / f"harp_{tag}_ch.wav"
    cmd = [str(TUTTI), "render", str(score), "--part", "harp", "-o", str(wav)]
    done = subprocess.run([*cmd, "--channels", str(ch)], capture_output=True, text=True, cwd=REPO)
    if done.returncode != 0:
        raise SystemExit(f"harp {tag}: {done.stderr.strip()}")
    print(done.stdout.strip().splitlines()[0], flush=True)
    x, fs = sf.read(ch, dtype="float64")
    assert fs == FS and x.shape[1] == 9, (fs, x.shape)
    out = []
    for k in range(len(NOTES)):
        a = int(round((LEAD_S + k * STEP_S) * fs))
        out.append(levels.sound_power_db(x[a : a + int(NOTE_S * fs)].T))
    return out


def main() -> None:
    ff_max, pp_min = levels.WEINZIERL_2018["harp"][:2]
    data = json.loads(levels.LEVELS.read_text(encoding="utf-8"))
    text = SCORE.read_text(encoding="utf-8")
    assert text.count("\\ff") == 1
    with tempfile.TemporaryDirectory() as tmp:
        soft = Path(tmp) / "harp_level_notes_pp.ly"
        soft.write_text(text.replace("\\ff", "\\pp"), encoding="utf-8", newline="\n")
        ff = note_powers(SCORE, Path(tmp), "ff")
        pp = note_powers(soft, Path(tmp), "pp")
    gain = ff_max - max(ff)
    data["harp_score"] = SCORE.relative_to(REPO).as_posix()
    data["harp_measure"] = (
        "the harp: single notes C1-G7 (C and G) at ff and pp, each one's sound power over its "
        "first second (design); gain_db puts the loudest ff note on the players' ff_max "
        "(Weinzierl's harp row has no averages)"
    )
    data["instruments"]["harp"] = {
        "measured_ff_max_lw_db": round(max(ff), 2),
        "target_ff_max_lw_db": ff_max,
        "gain_db": round(gain, 2),
        "pp_min_db": round(min(pp) + gain, 2),
        "players_pp_min_db": pp_min,
        "notes": list(NOTES),
        "ff_db": [round(v + gain, 2) for v in ff],
        "pp_db": [round(v + gain, 2) for v in pp],
    }
    for n, a, b in zip(NOTES, ff, pp, strict=True):
        print(f"  {n}: ff {a + gain:5.1f} dB, pp {b + gain:5.1f} dB", flush=True)
    print(
        f"harp: loudest ff note {max(ff):.1f} dB, the players' {ff_max:.0f}: {gain:+.1f} dB; "
        f"softest pp then {min(pp) + gain:.1f}, the players' {pp_min:.0f}",
        flush=True,
    )
    levels.LEVELS.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
