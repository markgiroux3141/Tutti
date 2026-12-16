"""Each wind's level for the room: its scale at ff measured, its gain written.

The strings' method (scripts/rooms/strings_levels.py) for a wind: plays
data/scores/sketches/wind_level_scales.ly (a two-octave scale up and down at ff) through the
Rust session with the take's 18 channels (the holes' nine about their centre, then the bell's
nine about its mouth: docs/rooms/SECOND_ORDER_PLAN.md SO2b), measures the sound power over the
music and writes the gain that puts it on the players' ff (levels.FF_LW_DB: Weinzierl et al.
2018) to config/rooms/source_levels.json. Only the winds' entries are written; the strings'
stay as they are. The same scale at pp is measured too and written beside the players' pp: a
check of the instrument's dynamic range, which the gain leaves as it is.

The two sources are coherent and 0.38 m apart along the bore, so the power is their far
field's over the sphere with the interference (`levels.sources_power_db`), the room's own
picture (each source placed at its centre, the distances put in by the room); the plain sum
of their powers is written beside it.

    uv run python scripts/rooms/wind_levels.py

Run it again after anything that changes a wind's output (its radiation, its reed, its
player's breath).
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf

from tutti.core.common import FS, REPO
from tutti.rooms import levels
from tutti.strings import directivity_kinds as dk

SCORE = REPO / "data" / "scores" / "sketches" / "wind_level_scales.ly"
TUTTI = REPO / "target" / "release" / "tutti.exe"
LEAD_S = 0.3  # the session's lead-in before the first note (tutti-session lower::LEAD_S)
MUSIC_S = 16.0  # 8 bars of 4/4 at 120


def power_db(score: Path, name: str, tmp: Path) -> tuple[float, float]:
    """The sound power of a part's scale, dB re 1 pW: with the two sources' interference, and
    the plain sum of their powers."""
    wav, ch = tmp / f"{name}.wav", tmp / f"{name}_ch.wav"
    cmd = [str(TUTTI), "render", str(score), "--part", name, "-o", str(wav)]
    done = subprocess.run([*cmd, "--channels", str(ch)], capture_output=True, text=True, cwd=REPO)
    if done.returncode != 0:
        raise SystemExit(f"{name}: {done.stderr.strip()}")
    print(done.stdout.strip().splitlines()[0], flush=True)
    x, fs = sf.read(ch, dtype="float64")
    assert fs == FS and x.shape[1] == 18, (fs, x.shape)
    x = x[int(LEAD_S * fs) : int((LEAD_S + MUSIC_S) * fs)].T
    along = list(dk.kind(name).places().values())
    return (
        levels.sources_power_db(x, along, fs),
        levels.sources_power_db(x, along, fs, coherent=False),
    )


def main() -> None:
    data = json.loads(levels.LEVELS.read_text(encoding="utf-8"))
    data["wind_score"] = SCORE.relative_to(REPO).as_posix()
    data["wind_measure"] = (
        "the winds: sound power over the scale's 16 s of both sources (the holes' and the "
        "bell's, SO2b) with their interference in the far field (tutti.rooms.levels."
        "sources_power_db); plain_sum_lw_db the sum of their powers"
    )
    text = SCORE.read_text(encoding="utf-8")
    assert text.count("\\ff ") == len(levels.WINDS)
    with tempfile.TemporaryDirectory() as tmp:
        soft = Path(tmp) / "wind_level_scales_pp.ly"
        soft.write_text(text.replace("\\ff ", "\\pp "), encoding="utf-8", newline="\n")
        for name in levels.WINDS:
            ff, pp = levels.FF_LW_DB[name], levels.PP_LW_DB[name]
            lw, lw_plain = power_db(SCORE, name, Path(tmp))
            lw_pp, _ = power_db(soft, name, Path(tmp))
            gain = ff - lw
            data["instruments"][name] = {
                "measured_lw_db": round(lw, 2),
                "plain_sum_lw_db": round(lw_plain, 2),
                "target_lw_db": ff,
                "gain_db": round(gain, 2),
                "pp_db": round(lw_pp + gain, 2),
                "players_pp_db": pp,
                "range_db": round(lw - lw_pp, 2),
                "players_range_db": ff - pp,
            }
            print(
                f"{name}: ff {lw:.1f} dB (plain sum {lw_plain:.1f}), the players' {ff:.0f}: "
                f"{gain:+.1f} dB; pp then {lw_pp + gain:.1f}, the players' {pp:.0f} "
                f"(range {lw - lw_pp:.1f} dB, theirs {ff - pp:.0f})",
                flush=True,
            )
    text = json.dumps(data, indent=2) + "\n"
    levels.LEVELS.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
