# Architecture

How the repo is laid out, why, and how it grows. Started 2026-12-04, when the instruments moved
here from VST Experiments (docs/port/PORT_MANIFEST.md).

## The idea

An instrument here is three layers, each its own code:

1. **The instrument**: its physics, sourced and measured. A bore with its holes, a reed or a jet
   or lips, a string on a body. Inputs are physical controls per sample (mouth pressure, lip
   tension, bow force and speed, key and finger positions); the output is pressure at a
   listening point.
2. **The player**: turns notes and marks into those controls, with rules measured on real
   players (breath, tonguing, bow strokes, vibrato, timing, slides). Players never copy a
   recording; they apply principles learned from recordings.
3. **The performance**: a score read, interpreted instrument-neutrally (`tutti/performance/`),
   handed to a player. Later it adds the orchestration suite, conducting and the room
   (docs/orchestration/).

## Layout

```
tutti/                      Python: research and the reference implementations
  core/                     shared by every family
    common.py               FS (48 kHz sketches), notes, seeded rng, loudness-matched output + plate
    reference.py            reference recordings (Iowa MIS, ...) and the tone measure
    engines.py              the Rust engines' build check (tutti_engines.SOURCE_HASH)
  acoustics/bor.py          body-of-revolution BEM (the trumpet's bell)
  woodwind/                 air.py = the shared bore engine (single reed, holes, Event, yin)
    clarinet + clarinet_player (marks by name), chalumeau, double_reed + oboe + oboe_design,
    jet + flute*, players, audit,
    describe, loudness, dynamics, vibrato, feedback, tract; depth/ (the clarinet / oboe
    taken apart), fable/ (Fable's prototypes)
  brass/                    brass.py on air.py's bore; lips, bell, radiation, steepen, trumpet*, tuba
  strings/violin/           the violin (FD strings, bow, body, player, rules)
  voice/                    the singing voice (parked 2026-11-30)
  performance/              score reader, alignment, measured interpretation rules, MIDI
  rooms/                    the room: placed sources and microphones, image sources, the
                            diffuse tail, diffraction, the wave solver (docs/rooms/)
crates/                     Rust: the product, ported engine by engine
  tutti-woodwind/           reeds.rs (single + double reed loops), flute.rs (the jet),
                            shell.rs (the bassoon's deep reed on its tube: a study engine)
  tutti-brass/              brass.rs (lips + valves loop, steepening tube)
  tutti-strings/            the bowed strings as components (grid, body, bow, finger, pluck) and
                            engine.rs, their loop (docs/strings/STRINGS_RUST_PLAN.md)
  tutti-py/                 the one PyO3 binding: Python module `tutti_engines`
  roomsim/                  the room's GPU kernels (wgpu) with CPU references: rays, image
                            spectra, FDTD; its own Python module `roomsim`
scripts/<family>/           studies, fits, renders (flat per family; scripts import siblings)
tests/<family>/             pytest; pytest runs with --import-mode=importlib
config/<family>/            frozen instruments (oboe.json, flute.json, trumpet.json, ...)
config/strings/violin/      the violin's bodies, radiation, rules
data/scores/                MusicXML (OpenScore, MCTL; licences in its README)
data/datasheets/            curves digitized from papers, each with a provenance sidecar
data/impulse_responses/     the EMT 140 plate the _plate takes go through
docs/<family>/              plans and handoffs; docs/fable/ Fable's handoffs and findings
reports/<family>/           plots, JSON summaries, READMEs (tracked); renders (git-ignored)
cache/                      git-ignored: fits keyed on code, papers (cache/<family>/sources/)
real instrument samples/    git-ignored: third-party reference recordings
tools/                      repo maintenance (the port from VST Experiments)
```

### Families, and what may import what

- `core` and `acoustics` import no family. (One exception today: `core/reference.py` takes `hz`
  from `woodwind.air`. Move `hz` to `core.common` when `air.py` is next re-keyed anyway.)
- `woodwind` imports `core`, `voice` (the vocal tract, lazily) and `performance`.
- `brass` imports `woodwind.air` (the bore, its wall losses, `Event`) and `acoustics`.
- `strings.violin` imports `woodwind.air` (`Event`, `yin_track`) and `core.reference`.
- `performance` imports only `core`.

`woodwind.air` is the de facto shared engine. When a second family needs more of it, split its
general part (events, losses, pitch tracking) into `core` and leave the reed in `woodwind`. That
re-keys the caches, so do it together with another change that does too.

## Python first, then Rust

Each engine starts in Python as the reference. Once its sound settles (the user's ear), its
time loop is ported:

1. The loop goes into the family's crate as pure Rust (no PyO3), taking a model struct
   deserialized from JSON that the Python reference builds, and per-sample input arrays.
2. `tutti-py` gets a thin `#[pyfunction]` that parses the JSON, checks the array sizes, releases
   the GIL and returns numpy arrays.
3. The Python reference gains `engine="rust" | "python"`, "rust" the default once a test shows
   they agree (within 1e-9 relative, or bit for bit where the arithmetic order allows). The
   Python loop stays as the reference.

So far: the single reed, the double reed, the flute's jet and the brass loop (~16-27x faster
than Python). The fits (bores, embouchures, lip tensions) stay in Python and are saved as data.

The end state is the whole render in Rust: players and score reading ported after their
engines, the same agreement-test discipline. Rust-only consumers (a native app, a real-time
proxy) then link the family crates directly, never through `tutti-py`.

### Adding a crate

`crates/tutti-<family>/` with `edition.workspace`, serde from `workspace.dependencies`. Add it to
`tutti-py`'s dependencies, `crates/tutti-py/build.rs`'s `CRATES`, `pyproject.toml`'s cache-keys
there, and `tutti/core/engines.py`'s `ENGINE_CRATES`, all four, or the stale-build check misses it.

## Data and caches

- **Every value has a source** (CLAUDE.md, the hard rules), in the code next to it or in the
  frozen config.
- **Frozen instruments** are JSON in `config/<family>/`, written by a `--freeze` step and read by
  `main_*()` (e.g. `oboe_design.main_oboe()`, `flute.main_flute()`). A candidate is played from
  its own file through an environment variable (`$VARIMU_OBOE`, `$VARIMU_FLUTE`; old names, kept
  so the docs' commands work).
- **The oboe is played by scripts for now** (since 2026-12-14): the deep reed's per-note player,
  `scripts/woodwind/oboe_shell_phrase.py` (K. 314: `oboe_shell_k314.py`), with its tube, maps and
  practised arrivals in `reports/woodwind/oboe/deep_reed/`. `oboe_design.main_oboe()` is the earlier
  oboe, whose tube design, chart and fingers the player uses.
- **Caches** are keyed on the code that made them. Several hash source files' bytes or syntax
  trees (`chalumeau.source_key`, `tuba._code_key`, `bell`, `oboe_design`, `lip_soft`,
  `radiation`). Editing those files re-fits on next use (minutes to ~40 min each). Batch such
  edits, and keep text files LF (`.gitattributes`), or a CRLF checkout misses every fit.
- **Renders** are never committed. The plain take is at -20 LUFS (`core.common.LUFS_TARGET`),
  and `<take>_plate.wav` is the same take through the plate. Reports keep plots, JSON and a
  README listening guide.
