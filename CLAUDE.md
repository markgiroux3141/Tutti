# CLAUDE.md

Tutti: orchestral instruments simulated from their physics, played by modelled players. Read
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the layout and [docs/README.md](docs/README.md)
for the plans. Each instrument's plan has a "Status" section; read it before working on that
instrument.

The instruments came from VST Experiments
(`D:\Claude Code Projects\VST Experiments`, github.com/markgiroux3141/VST-Experiments) at
afe9c421, on 2026-12-04, without history: [docs/port/PORT_MANIFEST.md](docs/port/PORT_MANIFEST.md).
That repo keeps the circuits, the room engine, the mic / preamp chains and the binaural head.
They are ported here later, by snapshot (docs/port/ORCHESTRA_REPO_PLAN.md OS2-OS3). Gear is
built there and imported; the instruments are maintained only here.

## Where things stand (2026-12-04)

- **Clarinet** (`tutti/woodwind/clarinet.py`): the designed Y250 (four switched register vents)
  with Dalmont's embouchure, the lay's roll and players' pressures, the holes sealing softly
  (`fingers.py`: no finger clicks); K. 622 508 of 508 in tune. Open: the squeak's player fix,
  written B4's vent, the breath taper by ear (docs/woodwind/CLARINET_DEPTH_PLAN.md); the tongued
  attacks' click (WOODWIND_PLAN.md "The fingers' clicks").
- **Oboe** (`oboe_design.main_oboe()`, `config/woodwind/oboe.json`): the designed oboe with
  per-note reed openings (Option 1). **Dynamics: the lip law** (2026-12-06, the user's priority, heard
  and made the default; `Oboe.lip_law`, docs/woodwind/OBOE_DYNAMICS_PLAN.md D1-D2): under mf the dynamic
  is the reed's opening under the lips (to 1.1 x each note's stop at pp) with their loading, at Ob1's
  breath; from mf the ff cell. Swells pp -> ff +5-14 dB (Iowa +10-18), most of it below vel 0.3; K. 314
  re-rendered on that range (reports/woodwind/mozart_k314/). The half-hole's perforation is Table IV's
  0.5 mm since 2026-12-06 (the design's 0.34 mm made short D5s squeak; D3). Open: A5's pp 29 c flat, the
  tongued pp attack's mf blip, the low notes' depth, held vel-0 pp dying on 9 notes. The user: "this
  sounds like an oboe", a bit bright: parked in docs/woodwind/OBOE_BRIGHTNESS_PLAN.md. Open: the low notes' kazoo. The body's inversion says the
  real reed closes over 0.2-0.4 ms where ours snaps shut, and that edge alone removed the kazoo
  by ear. No reed mechanism gives it: the snap is the flow law's fold against the staple; the
  pinched regime has the edge (E4 fully, A#3 12 dB down). The reed spike
  (reports/woodwind/reed_deep/): the flow doesn't taper, so the pinch is needed. The measured leak:
  no edge, not adopted. The settled embouchure (`Oboe.settle`, off;
  reports/woodwind/oboe/settle/README.md): robust states for 9 notes, none for B3-D#4; not adopted.
  The buzz is the source (an EQ to the players moves 10 dB from mf to ff; reports/woodwind/oboe/eq/),
  and the tube is right (Bb3 within 3 dB of five measured Howarths, reports/woodwind/oboe/low_body/).
  The shallow reed (R1) was heard and not usable. The hand of God (reports/woodwind/oboe/god/): our oboe
  with Iowa's reed opening, closed loop, sounds like Iowa, so the tube and the flow law are right and the
  reed's closing is the fault (it slams; the real one closes gently). The closing with real physics
  (reports/woodwind/oboe/closing/): kappa 1.5 with heavy lips per note is dark but fundamental-heavy (no 1-2 kHz
  formant) and fragile in phrases; not adopted. The behavioural reed (the god puppet made an instrument,
  reports/woodwind/oboe/behaviour/): K. 314 heard "fake and synthesized" (2026-12-06), falsified; the reed stays
  physical. It measured the real reed's response (flat ~0.05 mm^2/kPa to 1.7 kHz, a 15-35 deg lag, nearly shut),
  now the target: docs/woodwind/OBOE_REED_RESPONSE_PLAN.md (R1, R2 negative; overnight
  2026-12-07 every option falsified (bore peaks, airway, lag in K. 314) and R0's "nearly shut" shown to be
  Bernoulli's artifact; E4-A5's h1 excess unmoved in 981 runs; next is the user's call, "What is left").
- **Flute** (`flute.main_flute()`, `config/woodwind/flute.json`): the PF-661's jet, the drive
  search's candidate, the measured player (Sarabande / Bourrée). Open: the top's soft octave
  leaps, C6-D6 hiss, note endings (docs/woodwind/FLUTE_PLAN.md).
- **Trumpet** (`tutti/brass/trumpet*.py`, `config/brass/trumpet.json`): the wider door lip, bell
  BEM, player, upward slurs, the third slide (docs/brass/TRUMPET_PLAN.md).
- **Tuba**: fitted to the BE994's impedance; the one-mode lip's faults are open
  (WOODWIND_PLAN.md "The tuba", docs/brass/BRASS_PLAN.md).
- **Violin** (`tutti/strings/violin/`): judged complete enough; a last pass later
  (docs/strings/VIOLIN_HANDOFF.md).
  Ensembles (`scripts/strings/violin_ensemble.py`, docs/strings/STRING_SECTION_PLAN.md): first
  takes (Telemann's 4 parts, the Air's violin I at 1 / 4 / 8, Winter's sections) await the ear;
  a take is ~13-16x real time, render only on an idle machine.
- **Voice**: parked by the user (docs/voice/VOICE_PLAN.md).
- **Harp** (`tutti/strings/harp/`, `config/strings/harp/`): the concert pedal harp (a Camac
  replica): coupled strings and body, BEM radiation, a contact-simulated fingertip, the loud
  window; K. 299's entry played with placing and the soft flick
  (`scripts/strings/harp_mozart_k299.py`). The player is parked by the user:
  docs/strings/HARP_PLAYER_PLAN.md (next: fingers and hands, hand damping, pedal changes);
  the tone's open calls in docs/strings/HARP_PLAN.md.
- **Bassoon** (`tutti/woodwind/bassoon.py`, `bassoon_design.py`, `config/woodwind/bassoon.json`):
  B1, the passive tube. A provisional Heckel bore through Petersen 2021's anchors, 32 holes at
  Fig. 7's places, the key map from the measured impedances, fitted to Petersen's 20 fingerings
  (46 c rms; A2, A#2, D3, D#3, F3 stuck at 75-100 c, the user chose to go on). B2, the reed
  (`bassoon_reed.py`): Grothe's measured reed with stiffening blades and his lips, a gentle
  closing; on Shimizu's cone the right regimes in order, thresholds high, B♭1 sharp. B3, the reed
  on the tube (`scripts/woodwind/bassoon_b3.py`, reports/woodwind/bassoon/b3/): Grothe 2015's lips
  and flows digitized. Defaults: his paired lips and the reed's volume made up to his 1.9 cm³
  (44 / 60 whole notes Bb1-F3, his formants). The resonant closed chimneys were heard worse (kept
  off). pp (2026-12-07, reports/woodwind/bassoon/pp/): too loud and bright (our pp is brighter
  than a real ff). The tube's wall loss is fitted to Grothe Fig. 2.14 (`--wall grothe`, off: it
  costs 10 whole notes); the hand of God says the real pp is a non-beating reed; the brightness is
  made at the reed's shutting and reopening corners, which match the measured reed. Our onset is
  inverse (no quiet non-beating state); every reference we match is an artificial mouth. The pp and
  the darkness are one problem on both double reeds (ours slams shut, a real reed lives nearly
  shut): the user's "white whale". The reed lab's design (docs/fable/REED_LAB_DESIGN.md, 2026-12-07):
  a two-rate reed (Grothe's static law kept, 3 x stiffer for fast motion, ~0.5 ms; checks only, in
  `scripts/woodwind/bassoon_reed_dyn.py`) holds 20 / 20 pp notes at TinySOL's level and darkness;
  unsourced. Its candidate physics is the lip's mass holding the blade (Avanzini & van Walstijn's reed
  replicated with Gazengel's lips, `scripts/woodwind/reed_lip_bar.py`); as a damped mass on the tube the pp
  reed stops shutting but loses the mids (the user: "a bassoon that's missing the nasally mids"). Heard
  (`bassoon_reed_dyn_listen.py`, reed_lab/listen/): tuning and attacks first. Retuned by taking the volume
  lump off: 59 / 60 whole notes (today 44), pp to ff 14.8 dB (TinySOL 17.3); the attack is still 2 x
  today's. Heard again: today's reed is "full and gritty and real" but too bright, the two-rate reeds
  "struggling" (pinched, near threshold): not adopted. The real pp is today's reed with a cushion under it;
  the user's call: invent that force as magic first. A wall on today's reed with a tighter embouchure
  gives TinySOL's pp level and brightness on 11 / 20 notes; heard as "pretty close in tone" if its attack
  and pitch behave. Made to behave (still magic, check script only; reed_lab/README.md "The wall,
  behaving"): the click was the simulation's start (the reed starts open; a fault on today's reed too), the
  octaves need an embouchure and wall per note: pp 20 / 20 whole notes (today 15), mf 20 / 20; renders in
  reed_lab/listen/wall/ await the ear. A player's waver
  (`bassoon_reed.simulate(reed_track=)`) sounds more natural; kept for later. Sourced candidates for
  the wall spent (the inverse, Grothe's lipped curves, his leak, his hysteresis as friction: not the
  wall). **The deep reed** (the user, 2026-12-07: build the real reed, not another lumped variant;
  docs/woodwind/BASSOON_DEEP_REED_PLAN.md): the blade as a shell (`tutti/woodwind/depth/reed_shell.py`,
  reports/woodwind/bassoon/deep_reed/) fitted to Grothe's reed closes from the corners inward unprompted,
  gamma 1.43 (his 1.47). Both blades under his lip (`reed_shell.Pair`) reproduce his lip rig (Fig. 4.19,
  V3 passes). Overnight 2026-12-08: the missing stiffening under the lip is **the seam band** (the blades
  meeting the rail over a band, `Blade.seam_*`, unsourced geometry, provisional;
  `scripts/woodwind/bassoon_reed_seam.py`): V1, V3 pass, V4 within 12 %. On the tube
  (`depth/shell_reed.py`, `scripts/woodwind/bassoon_shell_play.py`, ~60-90 s a note; `quasi_static_hz`
  fixes the contacts' chatter) it matches Grothe's artificial mouth (V9) and no longer slams, but pp is
  still ~10 dB too near ff and too bright: its onset is inverse at every embouchure, like the rig's own
  softest. Lips with mass fail V8 (`bassoon_reed_player.py`); two lips, the seal, the lip's place don't
  help (`bassoon_shell_onset.py`). The user (2026-12-08): go beyond the artificial mouth, replicate
  what a human does, and fix the dynamic range (ours pp - ff 5-7 dB, TinySOL 17.3):
  docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md, reports/woodwind/bassoon/human/README.md. H0 the human
  target (pp -11..-17 dB re ff, 1-1.4 kHz +10..+17 pp -> ff, pp as dark as TinySOL's). H1-H4 negative
  (2026-12-08): the hysteresis, a breath / lip loop (latency x growth 1-20 e-folds), a vocal tract
  (`bassoon_human_loop.Tract`, Chen 2011's magnitudes), the reed's loss x 4, cane, Ewell's single reeds:
  the onset stays inverse everywhere. H5 not started (nothing holds the pp); the untried sourced lever
  is the slit's viscous film at pp openings (the deep-reed plan's idea 2): the user's call.
- **Planned, nothing built:** viola / cello / bass (docs/strings/BOWED_STRINGS_PLAN.md), the
  trombone and the French horn (docs/brass/TROMBONE_HORN_PLAN.md), the orchestration suite,
  scores, conducting (docs/orchestration/).

## Commands

```sh
uv sync                                   # Python env + the Rust engines (maturin; needs cargo)
uv run pytest tests/woodwind/test_clarinet.py      # targeted tests per change (the full suite re-fits)
uv run ruff check . && uv run ruff format --check .
cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check
uv run python scripts/woodwind/clarinet_mozart_k622.py --help   # scripts: scripts/<family>/
```

- `uv run` syncs first, so it rebuilds `tutti_engines` after a Rust edit (`crates/tutti-py`'s
  cache-keys). A stale build can't slip through: `tutti.core.engines.check_build()` compares
  `tutti_engines.SOURCE_HASH` with the tree.
- `uv sync` is exact: it removes extras you don't name (`--extra digitize` for the PDF
  digitizers).
- Windows file locks: stop any Python that imported `tutti_engines` before syncing.
- `CARGO_BUILD_JOBS=6` keeps the desktop responsive.

## Hard rules

- **Never present invented values as data.** Prefer a measurement, a paper or a maker's figure.
  Web sources and model knowledge are OK to keep moving, but every value carries a source: the
  paper, `web: <url>`, `design: optimized (...)`, or `provisional: model knowledge (...)`.
- **Replicate, then relax.** Use real sources where they exist. Fill gaps by sweeps or fits
  inside physical ranges, judged on several checks against real players, not one. The replica
  stays the reference.
- **Check against reality before calling a mechanism done.** Self-agreement isn't validation.
  The anchors are Iowa MIS, URMP, Philharmonia and the papers. Whole notes are judged, not
  attacks (flips, wobble, breaks inside notes).
- **Reproducibility.** Every result is reproducible from (code, settings, seed). All randomness
  goes through `tutti.core.common.rng(seed, name)`, per item.
- **Loudness lies.** Every listening comparison is loudness-matched (renders at -20 LUFS).
- **Players learn rules, not recordings.** Measured principles that apply to any piece; a
  recording is a reference, never a template.
- **Every engine ported to Rust keeps its Python reference** and a test that they agree.

## Conventions

- **Double reeds (oboe, bassoon): `docs/woodwind/double_reed/` is the record** (the user's "bible",
  2026-12-08). Read it before any reed work (FAMILIES, OPEN, NEXT_STEPS: nothing already falsified gets
  retried unknowingly); write every result into it (LEDGER row, family, OPEN, the README's state).
- SI units in code; put the unit in the name where it isn't obvious (`_s`, `_hz`, `_pa`, `_m`).
- Sketch outputs are 48 kHz (`core.common.FS`); engines run at their own rate (`FS_SIM`).
- Listening files are invented phrases that isolate the symptom; repertoire tests the whole.
  Test pieces serve the instrument (the Bb clarinet plays as written, never forced to act as an A).
- Screen renders with `tutti/woodwind/describe.py` / `audit.py` before the user listens; the ear is
  final.
- A fix heard as better becomes the default. Delete the worse renders; keep no opt-in for the old.
- Hard problems: cheap checks and Rust sweeps first, then a `docs/fable/` handoff with a
  paste-ready prompt.
- Ports of offline instruments to Rust are the user's call, one instrument at a time.

## Gotchas

- **Caches keyed on code.** `chalumeau.source_key` (the clarinet's, the trumpet's, the tuba's,
  the oboe's tunings), `tuba._code_key`, `bell`, `lip_soft`, `radiation` hash source bytes or
  syntax trees. Editing `air.py`, `brass.py`, `clarinet.py`, `oboe.py`, `double_reed.py`, ...
  re-fits on next use (minutes to ~40 min each). Batch such edits, and estimate a run's time
  from measured rates before calling it quick.
- **LF only** (`.gitattributes`): a CRLF checkout misses every byte-keyed cache.
- **Bit for bit needs the same stack:** Python 3.12 (`.python-version`) and numpy pinned in
  `uv.lock` (2.5.4, as VST Experiments). On 3.11 / numpy 2.4.6 renders and fits differ in the last
  float32 bit, and a fit cached there poisons later runs. Compare WAVs by samples
  (`soundfile.read`), never bytes: libsndfile's PEAK chunk has a timestamp.
- **`$VARIMU_OBOE`, `$VARIMU_FLUTE`, `$VARIMU_TRUMPET`, `$VARIMU_OBOE_CLOSURE`,
  `$VARIMU_OBOE_HOLE_VISCOUS`** keep their old names (the docs' commands use them).
- Write patch scripts with the Write tool, not Bash heredocs (the shell collapses `\\`), never
  `python -c "..."` with backticks, and always `encoding="utf-8"` in `read_text` / `write_text`.
- Never run `ruff --fix` / `ruff format` on a `$VAR` file list set after a step that can fail.
  Empty means the whole repo.
- Pin BLAS to one thread (`OPENBLAS_NUM_THREADS=1`) when another job saturates the cores.
