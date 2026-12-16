"""The clarinet in the composer's session (docs/woodwind/WINDS_RUST_PLAN.md WR4): its capability
manifest is current and valid, and the session's line played by the session's Rust player and
engine is ``clarinet_player.controls`` + ``clarinet.simulate``'s sound to the bit
(``scripts/woodwind/clarinet_session_check.py`` on a few notes of the marks sketch). The whole
take as heard (the pieces, the resampler, -20 LUFS) is the script's second check, run by hand."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tutti import score as ts

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "config/woodwind/clarinet/manifest.json"
SKETCH = REPO / "data/scores/sketches/clarinet_marks.ly"
CHECK = REPO / "scripts/woodwind/clarinet_session_check.py"
TUTTI = REPO / "target" / "release" / ("tutti.exe" if sys.platform == "win32" else "tutti")


def test_the_manifest_is_valid_and_current():
    assert json.loads(ts.run("manifest", MANIFEST)) == []
    spec = importlib.util.spec_from_file_location(
        "wind_manifests", REPO / "scripts/scores/wind_manifests.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    on_disk = json.loads(MANIFEST.read_bytes())
    assert on_disk == json.loads(json.dumps(mod.manifest("clarinet"))), "rerun wind_manifests.py"
    assert on_disk["family"] == "woodwind"
    assert {"tongue", "release"} <= set(on_disk["terms"])


@pytest.mark.skipif(not TUTTI.exists(), reason="cargo build --release -p tutti-session first")
@pytest.mark.parametrize("notes", ["0..6", "18..24"])
def test_the_session_s_line_is_the_python_player_s_sound_to_the_bit(notes):
    r = subprocess.run(
        [sys.executable, str(CHECK), str(SKETCH), "--notes", notes, "--seed", "3"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "the same to the bit" in r.stdout
