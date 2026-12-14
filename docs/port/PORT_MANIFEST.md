# Port manifest: from VST Experiments, 2026-12-04

The orchestral instruments moved here from
[VST Experiments](https://github.com/markgiroux3141/VST-Experiments) at commit
[`afe9c421`](https://github.com/markgiroux3141/VST-Experiments/tree/afe9c4210ec8b63ae3efa38cf3f68b1dde256db6)
("Merge the trumpet ... into main"). This was a fresh start, without git history (the user's
call): `git log` and `git blame` for anything before 2026-12-04 are in that repo, at the old
paths listed in [port_files.json](port_files.json).

This is milestone OS1 of [ORCHESTRA_REPO_PLAN.md](ORCHESTRA_REPO_PLAN.md), done with the user's
2026-12-04 decisions: instruments only for now (the room, the mic / preamp chains and the
binaural head come later, OS2-OS3), reorganized by family, the voice included (parked).

## How

`tools/port_from_varimu.py` did the import. Its docstring has the rules; its tables say what
went where. `port_files.json` lists every file (old path, new path, the old file's sha256, and
whether it was rewritten). `renders.txt` lists the renders copied.

| Area | Files | From |
|---|---|---|
| `tutti/` | 78 | `varimu/{woodwind,violin,voice,performance}/`, `varimu/invented/common.py`, `varimu/mics/bor.py` |
| `scripts/<family>/` | 162 | `scripts/` (by name and imports) |
| `tests/<family>/` | 52 | `tests/` |
| `crates/` | 3 engines | `crates/circuitsim/src/{woodwind,flute,brass}.rs`, bindings from its `python.rs` |
| `config/`, `data/` | 51 | `config/{woodwind,violin}/`, `data/scores/`, 14 datasheet files, the EMT 140 response |
| `docs/` | 50 | 28 plans and handoffs, `docs/fable/`, `docs/orchestration_mockups/` |
| `reports/` (tracked) | 2,185 | `reports/{woodwind,violin,voice}/`: plots, JSON, READMEs |

Module moves: `varimu.woodwind.X` became `tutti.woodwind.X`, except the brass modules (`bell`,
`brass`, `impedance`, `lip_*`, `lips`, `radiation`, `steepen`, `trumpet*`, `tuba`), which became
`tutti.brass.X`, and `reference`, which became `tutti.core.reference`. `varimu.violin` became
`tutti.strings.violin`, `varimu.invented.common` became `tutti.core.common`, `varimu.mics.bor`
became `tutti.acoustics.bor`, and `varimu.sim.fast` (its build check) became
`tutti.core.engines`. The circuitsim Python module became `tutti_engines`. Data folders
followed: brass in `config/brass/`, `reports/brass/` and `cache/brass/`; the violin in
`*/strings/violin/`.

## Changed by hand after the import

- `tutti/woodwind/chalumeau.py`: `source_key` finds names in `tutti/woodwind/` or `tutti/brass/`
  (the trumpet and tuba key on `air.py` and `brass.py`).
- `tutti/core/common.py`: `plate_response` reads `data/impulse_responses/` and caches in
  `cache/core/`.
- `tutti/acoustics/bor.py`: `C_AIR` defined inline (it came from `varimu.devices.capsule`).
- `tutti/core/engines.py`, `crates/*`: new. The engines are byte-identical to circuitsim's except
  for the rewritten doc comments, `SteepModel::check` made `pub`, and `brass.rs`'s `py` module,
  which moved into `tutti-py`.
- `scripts/brass/trumpet_{phrases,pieces}.py`: the missing-plate messages.
- Commands in docs and docstrings: `uv run --extra listen --extra fast ...` became
  `uv run ...` (there are no extras here; the engines are a plain dependency).
- Every text file normalized to LF.

## Checked

The same Python 3.12.8 and numpy 2.5.4 / scipy 1.18.1 as VST Experiments' environment (the lock
pins numpy; on Python 3.11 / numpy 2.4.6, results differ in the last float32 bit). Renders were
compared sample for sample. WAV files never compare byte for byte: libsndfile's PEAK chunk
carries a timestamp, and even VST Experiments doesn't reproduce its own files' bytes.

- Clarinet, K. 622 III bars 0-8, dry and plate: identical to VST Experiments' render, with the
  mouthpiece tuning re-fitted here from scratch (its cache key moved with `air.py`'s bytes; the
  fit reproduces 0.023684488408695258 m exactly).
- Flute, the Sarabande BWV 1013 (`flute_play.py --piece sarabande`), dry and plate: identical.

Lint: the import rewrite left 59 import blocks unsorted (fixed with `ruff --select I001`), and
~420 lines are now over 100 characters, mostly docstrings with the longer paths
(`docs/woodwind/...`). Those are left for an edit that re-keys the caches anyway.

## Left behind (in VST Experiments)

- `scripts/oboe_room.py`: the oboe through the room engine and a KM 84 chain. It needs the
  room (OS3).
- `tests/test_bor.py`: the BEM's check against the rigid sphere. It needs
  `varimu.mics.free_field`; come back for it with the mics. `tests/brass/test_bell.py` covers
  `bor` as the trumpet uses it.
- Everything not orchestral: circuits, tape, devices, synths, keyboards, drums, mics (the
  room engine came on 2026-12-14: "The room" below).
  Paths in the moved docs that point there (`varimu/rooms/...`, `crates/circuitsim/...`) still
  name VST Experiments' files. Markdown links to them became GitHub links at afe9c421.

Already broken in VST Experiments, ported as is: `scripts/woodwind/fable_flute_growth.py`
imports `tutti.woodwind.fable.jetx`, which was deleted upstream in 2792fbf4.

## The room (2026-12-14, ORCHESTRA_REPO_PLAN.md OS3's first half)

Copied from VST Experiments' working tree at afe9c421 by hand (not by the port tool), on the
branch `room`:

| Here | From | Changed |
|---|---|---|
| `tutti/rooms/{shoebox,polyroom,wave,diffraction,directivity,materials,presets,progress,gpu}.py` | `varimu/rooms/` | imports; comments' paths |
| `tutti/rooms/air.py` | `varimu/separation/room.py` | only what the rooms use (the bands, the materials, the air) |
| `tutti/rooms/entries.py` | `varimu/rooms/entries.py` | the closed-form tables kept; the capsules' BEM tables refused; `ideal_table` new |
| `crates/roomsim/` | `crates/roomsim/` | whole; `varimu.rooms` -> `tutti.rooms` in comments, `$VARIMU_GPU` -> `$TUTTI_GPU`, rustfmt, one clippy fix (`head.rs`, the same test) |
| `config/rooms/*.yaml` | `config/rooms/` | 15 presets as they were (`scoring_stage.yaml` is new) |
| `tests/rooms/test_rooms.py`, `test_room_progress.py` | `tests/test_rooms.py`, `tests/test_room_progress.py` | 35 of 49 tests (the rest need the scene files, the BEM tables or the head) |
| `docs/rooms/ROOM_LOOP_PLAN.md`, `ROOM_RUST_PORT.md` | `docs/` | a note under the title |

Checked: one scene (two sources; two omnis and a two-entry capsule) in a shoebox and in a
floor-plan room with a gable ceiling gives the same responses in both repositories, bit for
bit, on the numpy backend.

New here, not ported: `tutti/rooms/scene.py` (the clean recording; VST Experiments' scene
files with their mic chains stayed), `measures.py`, `levels.py`, `directivity.Dipole`, and
`field.py` (a big room's field in a shoebox: switches of `shoebox.responses(field=)`; with
none on, the ported engine to the bit, checked again on the same scene after it was added).
Left behind: `varimu/rooms/{scene,balance,binaural}.py`, `varimu/binaural/`, `varimu/mics/`
(the capsules' tables: `cache/mics/`), the app's Room view, `scripts/room_*.py`, `docs/{MIC_ROOM,STEREO,BINAURAL}_PLAN.md`. `roomsim`'s head solver came with the crate, unused.

## Untracked material copied (git-ignored here too)

- `real instrument samples/`: 30 folders, 3.8 GB (Iowa MIS, Philharmonia, URMP, TinySOL, UNSW,
  good-sounds, Commons, PHENICX, BYU, RWC / VCSL harps, Hillenbrand, the violin's Zenodo set,
  Elman 1919). Not copied: `DataDryad/` (12 GB, URMP's raw tarball; the parts in use are already
  extracted to `URMP_woodwinds/` and `URMP trumpet/`).
- `cache/`: `woodwind/` (incl. `sources/`, the papers), `brass/` (from `cache/woodwind/`'s
  trumpet, tuba and bell entries), `strings/violin/`, `voice/`, `sources/{harp,bowed_strings}/`,
  1.6 GB.
- Renders: the current takes of the classical pieces, 102 files, 1.2 GB (`renders.txt`):
  K. 622 (clarinet, plus the open `_taper` takes), K. 314 (oboe, rendered before Option 1's
  oboe), the Sarabande and Bourrée (flute), the Air, Jesu and Arioso (trumpet, whole and
  excerpts) and the Ode, and for the violin the Méditation with Elman's slides, the Air
  (`air_defaults`, `air_rules_white`), Vivaldi's Winter (tremolo, double stops, trills,
  portato) and the Bach Preludio.
- Added the same day: the oboe darkness study's 98 listening files
  (`reports/woodwind/oboe_darkness/listen/`, 20 MB), still owed the user's ear
  (docs/fable/OBOE_DARKNESS_FINDINGS.md).

## Caches keyed on code

Several fit caches hash their module's bytes or syntax tree, and the import changed every
import line. The first run here re-fits those (deterministic; it checks against the renders
above). See ARCHITECTURE.md "Data and caches".

## Breadcrumb back

VST Experiments' CLAUDE.md points here. For anything missing, compare `port_files.json` with
that repo at afe9c421, then `tools/port_from_varimu.py --src <checkout> --only <old path>`
(this overwrites the target; check the hand edits above first).
