"""Each bowed string's level for the room: its scale at ff measured, its gain written.

Plays data/scores/sketches/level_scales.ly (a two-octave scale up and down at ff, one part
per instrument) through the Rust session with the take's channels, measures the sound power
over the music (tutti.rooms.levels.sound_power_db) and writes the gain that puts it on the
players' ff (levels.FF_LW_DB: Weinzierl et al. 2018) to config/rooms/source_levels.json.
The same scale at pp is measured too and written beside the players' pp: a check of the
instrument's dynamic range, which the gain leaves as it is.

    uv run python scripts/rooms/strings_levels.py

Run it again after anything that changes an instrument's output (its radiation, its body, its
player's forces).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf

from tutti.core.common import FS, REPO
from tutti.rooms import levels

SCORE = REPO / "data" / "scores" / "sketches" / "level_scales.ly"
TUTTI = REPO / "target" / "release" / "tutti.exe"
LEAD_S = 0.3  # the session's lead-in before the first note (tutti-session lower::LEAD_S)
MUSIC_S = 16.0  # 8 bars of 4/4 at 120


def power_db(score: Path, name: str, tmp: Path) -> float:
    """The sound power of a part's scale, dB re 1 pW."""
    wav, wxyz = tmp / f"{name}.wav", tmp / f"{name}_wxyz.wav"
    cmd = [str(TUTTI), "render", str(score), "--part", name, "-o", str(wav)]
    done = subprocess.run([*cmd, "--channels", str(wxyz)], capture_output=True, text=True, cwd=REPO)
    if done.returncode != 0:
        raise SystemExit(f"{name}: {done.stderr.strip()}")
    print(done.stdout.strip().splitlines()[0], flush=True)
    x, fs = sf.read(wxyz, dtype="float64")
    assert fs == FS
    return levels.sound_power_db(x[int(LEAD_S * fs) : int((LEAD_S + MUSIC_S) * fs)].T)


def main() -> None:
    out = {"players": levels.SOURCE, "score": SCORE.relative_to(REPO).as_posix()}
    out["measure"] = (
        "sound power over the scale's 16 s, dB re 1 pW; gain_db = the players' ff_av - ours at "
        "ff; pp_db is ours at pp with the gain, beside the players' pp_av (a check: not corrected)"
    )
    out["instruments"] = {}
    text = SCORE.read_text(encoding="utf-8")
    assert text.count("\\ff ") == len(levels.STRINGS)
    with tempfile.TemporaryDirectory() as tmp:
        soft = Path(tmp) / "level_scales_pp.ly"
        soft.write_text(text.replace("\\ff ", "\\pp "), encoding="utf-8", newline="\n")
        for name in levels.STRINGS:
            ff, pp = levels.FF_LW_DB[name], levels.PP_LW_DB[name]
            lw = power_db(SCORE, name, Path(tmp))
            lw_pp = power_db(soft, name, Path(tmp))
            gain = ff - lw
            out["instruments"][name] = {
                "measured_lw_db": round(lw, 2),
                "target_lw_db": ff,
                "gain_db": round(gain, 2),
                "pp_db": round(lw_pp + gain, 2),
                "players_pp_db": pp,
                "range_db": round(lw - lw_pp, 2),
                "players_range_db": ff - pp,
            }
            print(
                f"{name}: ff {lw:.1f} dB, the players' {ff:.0f}: {gain:+.1f} dB; "
                f"pp then {lw_pp + gain:.1f}, the players' {pp:.0f} "
                f"(range {lw - lw_pp:.1f} dB, theirs {ff - pp:.0f})",
                flush=True,
            )
    levels.LEVELS.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
