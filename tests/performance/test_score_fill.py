"""The score format's defaults step, printable projection and capability manifests
(docs/orchestration/SCORE_FORMAT.md "Fill", "Printable", "Capability manifests") on the bowed
strings: the manifests are current and valid, the Danse arabe arrangement fills with every note's
provenance and prints back to the same notes. Nothing is played."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from tutti import score as ts

REPO = Path(__file__).resolve().parents[2]
STYLE = REPO / "config/styles/strings/default.json"
DANSE = REPO / "data/scores/tchaikovsky/nutcracker/danse_arabe_vn_vc.ly"
INSTRUMENTS = ("violin", "viola", "cello", "bass")
HEADER = (
    "\\tutti {\n  part vnI violin section\n  part vnII violin section\n"
    "  part vcI cello section\n  part vcII cello section\n}\n"
)


def manifest_path(name: str) -> Path:
    return REPO / "config/strings" / name / "manifest.json"


@pytest.fixture(scope="module")
def danse(tmp_path_factory) -> Path:
    """The arrangement with a header naming its instruments (the file has none)."""
    p = tmp_path_factory.mktemp("danse") / "danse.ly"
    p.write_text(HEADER + DANSE.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    return p


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_the_manifests_are_valid_and_current(name):
    assert json.loads(ts.run("manifest", manifest_path(name))) == []
    spec = importlib.util.spec_from_file_location(
        "string_manifests", REPO / "scripts/scores/string_manifests.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    on_disk = json.loads(manifest_path(name).read_bytes())
    assert on_disk == json.loads(json.dumps(mod.manifest(name))), "rerun string_manifests.py"
    player = json.loads((REPO / "config/strings" / name / "player.json").read_bytes())
    assert [s["open_midi"] for s in on_disk["strings"]] == player["constants"]["OPEN_MIDI"]
    snap = "snap" in on_disk["terms"]["stroke"]["values"]
    assert snap == (name != "cello")  # the cello's model has no fingerboard to slap


@pytest.mark.parametrize(("part", "instrument"), [("vnI", "violin"), ("vcII", "cello")])
def test_the_arrangement_fills_with_provenance(danse, part, instrument):
    it = ts.fill(
        danse,
        part,
        STYLE,
        manifest_path(instrument),
        REPO / "config/strings" / instrument / "player.json",
        "test",
    )
    assert not [f for f in it["findings"] if f["level"] == "error"], it["findings"]
    assert it["kind"] == "section" and it["tempo"][0]["value"] == 72.0  # 8 = 144
    for n in it["notes"]:
        assert {"stroke", "level"} <= set(n["fields"]), n["address"]
        for r in n["fields"].values():
            assert r["from"]["kind"] in ("written", "default", "edit")
    # "con sord." over the first bar's rest: the mute from the first note on, the style's reading
    mute = it["notes"][0]["fields"]["mute"]
    assert mute["value"] == "on" and mute["from"]["rule"] == "lexicon"
    # \ppppp has no level in the style: reported, not invented (\pppp is the softest step the
    # strings play since 2026-12-14, docs/strings/BOWING_RANGE_PLAN.md)
    no_level = [f["message"] for f in it["findings"] if "has no level" in f["message"]]
    assert all("\\ppppp:" in m for m in no_level), no_level


def test_the_print_reads_as_the_score(danse, tmp_path):
    pr = ts.print_score(danse)
    assert pr["dropped"] == []
    p = tmp_path / "printed.ly"
    p.write_text(pr["text"], encoding="utf-8", newline="\n")
    for part in ts.parts(DANSE):
        a = ts.unfold(danse, part)["notes"]
        b = ts.unfold(p, part)["notes"]
        key = lambda n: (n["midi"], n["onset"], n["beats"], sorted(n["marks"]))  # noqa: E731
        assert [key(n) for n in a] == [key(n) for n in b], part


def test_the_arrangement_is_in_its_instruments_bounds(danse):
    found = ts.check(danse, *(manifest_path(i) for i in INSTRUMENTS))
    assert not [f for f in found if f["level"] == "error"], found
