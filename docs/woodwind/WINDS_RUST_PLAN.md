# The clarinet and the oboe in Rust

Started 2026-12-15 on the branch `winds-rust` off main dec0a05, in the main folder (the French horn
is being built beside it in `../Tutti-horn`: heavy runs throttled, `CARGO_BUILD_JOBS=4`). The
user's brief: "integrate the clarinet and oboe into the rust app the way we did with the strings.
This way, we can render some passages in the abbey roads room to see what it sounds like."

The pattern is the strings' (docs/strings/STRINGS_RUST_PLAN.md): the instrument as frozen data,
the player in Rust checked against its Python reference, the score lowered to the player's
request in `tutti-session`, `tutti render --channels` for a room. "Fits stay in Python, results are
frozen as data"; every Rust part keeps its Python reference and a test that they agree
(CLAUDE.md).

## Sessions (tick as done)

One piece a session, in this order; each starts from the handoff prompt its predecessor leaves
(or the one written for SO1). The second-order pieces (SO) are in
[docs/rooms/SECOND_ORDER_PLAN.md](../rooms/SECOND_ORDER_PLAN.md). Difficulty as judged 2026-12-15
(a suggested model: the user's call).

- [x] **WR0** the plan (2026-12-15).
- [x] **WR1** the clarinet as frozen data, its take and first-order channels in Rust
  (2026-12-15, a57f4bb).
- [x] **SO1** the room takes nine channels (2026-12-15; SECOND_ORDER_PLAN.md "SO1's outcome").
- [x] **SO2** the clarinet (and the oboe's method) at second order, checked against TU Berlin
  (this plan's WR2; 2026-12-15: built, the check fails, options with numbers for the user). Moderate; harder only if the check fails and the bell's beaming must be
  modelled (then sourced options first, the user's call). Opus; a failed check is a candidate for
  a Fable handoff.
- [x] **SO2b** the clarinet as two sources, the bell with its BEM pattern (option B, the user's call
  2026-12-15; SECOND_ORDER_PLAN.md "SO2b"), and the oboe's check by the same method (2026-12-15:
  built as estimated, both checked; SECOND_ORDER_PLAN.md "SO2b's outcome").
- [x] **SO3** the strings at second order: the per-mode leans extended and refitted, Rust,
  re-frozen specs (2026-12-15: built, all four fitted, the check mixed; SECOND_ORDER_PLAN.md
  "SO3's outcome").
- [x] **SO4** the Serenade at nine channels, A / B for the ear (2026-12-15: nine adopted by ear;
  SECOND_ORDER_PLAN.md "SO4's outcome").
- [x] **WR3** ([WR3_HANDOFF.md](WR3_HANDOFF.md)) the clarinet's player in Rust, bit for bit
  (2026-12-15, one session: "Status" below).
- [x] **WR4** ([WR4_HANDOFF.md](WR4_HANDOFF.md)) the clarinet in the session and the app
  (2026-12-15, one session: "Status" below).
- [x] **WR5** ([WR5_HANDOFF.md](WR5_HANDOFF.md)) the clarinet in the room, the first listening
  set (2026-12-15, one session: "Status" below).
- [ ] **WR6** ([WR6_HANDOFF.md](WR6_HANDOFF.md)) the oboe's player into the package. Moderate (4 500 lines of scripts to read, K. 314
  sample for sample). Opus.
- [ ] **WR7** the oboe as data and its player in Rust. Moderate-hard (the deep reed's arrays, the
  live lip, round-off gates). Opus, or Fable for the reed's freeze.
- [ ] **WR8** the oboe in the session and the room. Moderate. Opus.

## Status

- **WR0 (this plan): done.** The audit below.
- **WR1: done (2026-12-15, a57f4bb).** `python -m tutti.woodwind.spec --freeze clarinet` writes
  `config/woodwind/clarinet/instrument.json` (the loop's model from `reed_rust.single_model`, the
  radiating points from `tutti.woodwind.directions.sources`); `crates/tutti-woodwind`'s `spec`
  (`WindSpec`, `play`) and `radiate` (`abeam`, `axial`), the binding `tutti_engines.winds_run`,
  `tutti.woodwind.spec.simulate`. `tests/woodwind/test_winds_rust.py` (4 tests, ~16 s): the frozen
  file is fresh; the frozen clarinet's take equals `clarinet.simulate` to the bit (the radiated
  sound, the mouthpiece, the reed) on a phrase with a slur across the break, staccato, an accent, a
  breath start and a taper; `directions.abeam` equals `reed_rust._radiate` to the bit; the channels
  are their Python reference to the bit (W the sound abeam, X the axial dipole, Y and Z nought).
  A 3.2 s line costs 1.4 s of engine and 0.65 s of player in Python today.
- **SO1: done (2026-12-15).** The room takes 9-channel sources (`directivity.Order2`,
  `scene.seated` turning Q); nothing audible changed (four channels to the bit); the Serenade's
  rooms x 2.2 (basic) and ~x 2.15 on the detailed room's tail, measured under load
  (SECOND_ORDER_PLAN.md "SO1's outcome").
- **SO2 / WR2: the kernel done, the check failed (2026-12-15).** Nine channels from the clarinet's
  sources, Rust to the bit (`directions.order2`, `radiate::order2`: fixed taps, not running
  integrals, which lost the term to round-off); TU Berlin's hold as `directivity_kinds.WindKind`.
  Against TU Berlin's clarinet (`scripts/woodwind/clarinet_directivity.py`): ours stands ~1 dB
  over its mean where theirs stands 8-12 dB (a monopole bell can't beam); our own bell by the
  trumpet's BEM brings 2.5-8 kHz to within ~3 dB (r 0.42-0.58, ceiling 0.48-0.67); below 2 kHz
  it's the player's body. Options A-D in SECOND_ORDER_PLAN.md "SO2's outcome": **the user's
  call before WR5 puts the clarinet in a room.** The user chose **B** (2026-12-15): SO2b.
- **SO2b: done (2026-12-15).** A wind in a room is two sources: the holes about their mean place
  (W their order-0 projection, X, the order-2 part) and the bell at its mouth through its own BEM
  pattern as three frozen FIRs (`config/woodwind/clarinet/instrument.json` `rooms`), Rust to the
  bit; `winds_run` gives 18 channels, `ensemble.sources` seats them apart along the bore, turned
  together. Against TU Berlin at 2.5-8 kHz: the clarinet 7.0-7.2 / 11.6-11.7 dB, r 0.42-0.54 (the
  estimate's numbers), the oboe (its deep-reed take, all 54 notes whole) 6.1 / 8.2-8.5 dB, r
  0.38-0.44 (today's line r 0.17-0.21); abeam the bell's beaming takes 7.5-9 dB off today's
  sound there, as TU Berlin's abeam sits 2.6-4.7 dB under their mean (ours 3.9-5.7). What is
  left is the player's body (option C, the user's call). The listening take is unchanged.
- **SO3: done (2026-12-15).** The strings' leans per mode carry five order-2 numbers
  (`body.leans2`, Python reference and Rust to the bit, the specs re-frozen); a take with
  directions gives nine channels (`--order 1`: today's four exactly); toward the top the sound is
  today's. Fitted per octave to TU Berlin's partial swings and D (the violin's D its own
  order-1's): the single partials' swings come 1-2 dB nearer the players', D falls up to 9 %, and
  the band patterns' r against TU Berlin's moves -0.12..+0.11 (ceilings 0.33-0.56: the body,
  option C). Nine cost 10-24 % over four. The trade is for the ear: SO4.
- **SO4: done, nine adopted by ear (2026-12-15).** The Serenade's recording at four and at nine
  channels a player, one performance (reports/rooms/serenade/second_order/, its README): nine
  take ~3 dB off the pair's 250 Hz octave (mostly the viola), the width unmoved, the room x 1.9.
  The viola's and the cello's Serenade takes moved with f9b7cc0 (the bowing work), so o1 is not
  the heard recording; the A / B is fair (the listening takes the same to the sample).
  Every room render is nine channels a player now; the Serenade's recordings made again at nine
  (the first-order ones in reports/rooms/serenade/first_order/).
- **WR3: done (2026-12-15).** The clarinet's player in Rust, to the bit:
  - **The shared generator**: numpy's generator moved from `tutti-strings` into a new crate
    `crates/tutti-numpy` (`random`, `ziggurat`), with the numpy / scipy / Python arithmetic the
    players share (`np`: the pairwise sum, `interp`, `linspace`, `clip`, `median`, `sosfilt`,
    `lfilter` with `zi`, ndimage's `maximum_filter1d` / `uniform_filter1d`, Python's rounding);
    the strings re-export them, so every path stays. It is in the engines' hash
    (`tutti-py/build.rs`, `tutti/core/engines.py`, the maturin cache keys) and in the session's
    `TUTTI_TAKE_HASH`: **that hash moved once, so the strings' cached pieces re-render once**
    (the sound is the same: the strings' agreement tests pass, 402 of them). The strings'
    planner test has three failures that are there before WR3 too (the tracked tree stashed:
    the same three): `test_the_planners_agree_on_every_piece[viola]` / `[cello]` raise in
    Python (`fingering.schedule_notes`: a `sul` mark's string not in `player.STRING_NAMES`),
    `test_the_service_times_a_score_as_python_times_its_piece` differs on two Bach pieces by
    0.3 s. Not WR3's; left for a strings session.
  - **The player as data**: `python -m tutti.woodwind.player_spec --freeze clarinet` writes
    `config/woodwind/clarinet/player.json` (beside `instrument.json`, as the strings keep
    `player.json`): the keywork and the chart, `air`'s sizes and the breath noise's
    Butterworth as sections, the players' law (`PLAYERS_KPA`, each note's level curve made
    non-decreasing), the attack and the release, the soft landing's bilinear filter and its
    `lfilter_zi`, the player's constants, `PLAIN` and `UNPRACTISED`, and the breath starts'
    leads over the chart's 33 notes at the score's dynamics (pp, p, mf, 0.4, f, ff:
    `player_spec.LEAD_VELS`; measured by `breath_lead`, ~16 min once).
  - **The port**: `crates/tutti-woodwind/src/player/` in its reference's layers: `air`
    (`air.perform`, the keys' tracks with the fingers ordered at a crossing as an option of the
    same loop, so `pressed_tracks` stays level with it by construction), `clarinet`
    (`clarinet.perform` as the player calls it: the law, the overshoot, the release, the soft
    landing), `dynamics` (`curve`'s fp, `apply`), `line` (`clarinet_player`: every mark, the
    trills written out, the crossing, `controls`), `lead` (the table, else the note played on
    demand by the frozen instrument and measured as `breath_lead` measures it: scipy 1.18's
    `uniform_filter1d` keeps a running sum and divides each output). The binding
    `tutti_engines.winds_controls`, `tutti.woodwind.player_spec.controls`.
  - **Checked** (`tests/woodwind/test_clarinet_player_rust.py`, 18 tests, ~100 s): the frozen
    player is fresh; three lines (every mark; slurs up and down across the break, a 20-semitone
    leap down, up and down between the clarion's vents, a trill between them, breath starts one
    with a hairpin, a taper; a note's own sizes and the player's own attacks) on seeds 1, 2, 7
    with `PLAIN`, two with `UNPRACTISED`, one with every crossing size moved, the plain
    `clarinet.perform` case: mouth, tongue and areas to the bit; a lead the table lacks played
    on demand equals Python's (and is refused without the instrument); the filters are
    scipy's; **the take end to end**: the Rust controls on the Rust engine = the Python controls
    on `clarinet.simulate`, to the bit.
  - Cost: 1.2 s for a 5.6 s line (Python 2.8 s; the whole-take pass per gesture kept as Python's,
    not optimised: WR4 can, once the bit-for-bit gate is relaxed for the clarinet).
  - Not ported (not the player's yet: WR4 decides): the K. 622 script's grace notes, portato,
    swells' law and `MARKS`; `clarinet_human.HUMAN`; `clarinet.perform`'s other options
    (`ideal`, `start_midi`, the "level" / "linear" laws, `gestures="measured"`,
    `releases="breath"`), which no player calls.
  - **An edit to `clarinet_player.py`, `clarinet.perform` / its helpers, `air.perform`,
    `loudness`'s players' law or `fingers.py` needs the Rust player brought level and
    `player.json` re-frozen** (the freshness test fails first where a size moved).
- **WR4: done (2026-12-15).** The clarinet in the composer's session and app, Rust end to end:
  - **The family seam** (`tutti-session`'s `library.rs`): an instrument is `Kind::Strings` or
    `Kind::Wind` by its manifest's family; the clarinet reads `config/woodwind/clarinet/`
    (`player.json` at once, `instrument.json` on first use). The strings' path is untouched:
    `take.rs`, `dsp.rs`, `tutti-strings` and `tutti-numpy` not edited, so `TUTTI_TAKE_HASH` and
    every cached strings piece are where they were. A wind's pieces have their own key,
    `TUTTI_WIND_HASH` (`build.rs`: `wind.rs`, `dsp.rs`, `tutti-woodwind`, `tutti-numpy`). A
    wind's style is `config/styles/woodwind/clarinet.json` (`library::default_style`: an
    instrument's own style where there is one, else the family's default); its only planner is
    the timing (`tutti-plan`'s `service::plan_timed`, the strings' `plan_part` refactored around
    the same `timed`, their plans the same).
  - **The lowering** (`crates/tutti-session/src/lower_wind.rs`, `LOWERED`, `LOWERED_MARKS`; the
    rest named "not lowered yet"): a part to `{"line": [player::Note], "habits": "plain", "seed",
    "tail_s"}`. The planners' seconds; slurs to `slurred`; the written dynamics, hairpins and
    level points to the clarinet's velocities (the style's `levels`, `loudness.PLAYERS_KPA`'s
    scale) and inside a note to `shape`; staccato `stacc`, staccatissimo `stmo`, tenuto `ten`,
    accent and marcato `acc`, sfz / sf / fz / rfz `sfz`, fp / sfp `fp`, a trill `tr` / `trN` to
    the key's note; dots under a slur and portato the tongued slur `leg`. Two woodwind terms in
    the score's vocabulary (`tutti-score`'s `vocab.rs`, the user's call): `tongue`
    (`tongued` / `breath` / `leg` / `flz`; the style's lexicon reads "flz.", "flatt.", "flutter",
    "ord.") and `release` (`tongue` / `taper`). **The user's calls (2026-12-15):** an unmarked
    note is the player's fitted `nonleg` as in K. 622 (the style's `unmarked`; not on a slurred,
    trilled, graced or joined note, nor one with a length mark); grace notes on the beat,
    `grace_s` 0.07 s each (K. 622's `GRACE_S`, at most half the note), slurred into their note.
    A chord plays its top note, reported; a note outside the chart is not played and named
    (`Take.skipped`, "outside its chart"). Unplayed and reported: fermata, glissando, the
    ornaments, `\breathe`, arpeggio, espressivo, `\flageolet`, stopped. Not the session's (not
    ported): K. 622's swells' law (C-006: a hairpin here is the session's level curve), its
    trills' own timing, `clarinet_human.HUMAN`. `config/woodwind/clarinet/manifest.json`
    (`scripts/scores/wind_manifests.py`) says the same to the score's checks.
  - **The take** (`crates/tutti-session/src/wind.rs`): `player::controls` (the frozen player,
    the lead table, the instrument for a lead the table lacks), `spec::play`, 96 -> 48 kHz and
    -20 LUFS by the strings' `dsp.rs`. Cut at rests as the strings' takes (the measured ring).
    `--ring-out` holds nothing for a wind: the breath has stopped at the line's end and the
    tube rings down inside the take's 1.2 s tail.
  - **`tutti`**: `render` / `request` / `view` on a clarinet part; `render --channels` writes the
    18 channels (the holes' nine, the bell's nine: SO2b) at 48 kHz, Pa at 1 m, and refuses
    `--order 1`; `play` takes a wind's line (`--native` writes the engine's samples). The app
    lists the clarinet, renders it with directions off, and shows a wind the timing planner
    alone (its other knobs are the strings'); the rehearsal refuses a wind (it tries bow starts).
  - **Checked** (`scripts/woodwind/clarinet_session_check.py`; `tests/woodwind/
    test_clarinet_session.py`, 3 tests, ~25 s): on `data/scores/sketches/clarinet_marks.ly`
    (13 bars, every mark the lowering reads, 32 notes) the session's line played by the session
    is `clarinet_player.controls` + `clarinet.simulate` **to the bit** before the resampler; the
    take as heard (3 pieces, the resampler and the meter scipy's and pyloudnorm's) to -142 dB re
    the peak; the manifest current. The lowering's rules: 7 tests in `lower_wind`
    (`cargo test -p tutti-session`, 42 pass). The strings' sound check
    (`scripts/strings/composer_check.py`) on the violin's phrase and the cello's rests: the
    session against the frozen instrument -148.9 dB, as before (the module's route -41 dB from
    1.05 s on the violin: numpy's body step, as recorded in COMPOSER_APP.md).
  - Cost: the sketch's 34 s take renders in about 12 s (its three pieces side by side).
  - Unheard: nothing audible moved (the clarinet's sound is the Python path's to the bit, the
    strings' to the bit), so there is no listening set for WR4; the first is WR5's.
- **WR5: done (2026-12-15).** The clarinet in the scoring stage, the first listening set
  (reports/rooms/clarinet/README.md; docs/rooms/ROOM_PLAN.md "Levels"):
  - **The gain**: `scripts/rooms/wind_levels.py` plays `data/scores/sketches/wind_level_scales.ly`
    (two octaves at ff, concert F3-F5: written G3-G5, the chalumeau, the throat, the clarion)
    through the session's 18 channels, and writes the winds' entries alone to
    config/rooms/source_levels.json (the strings' untouched): 96.4 dB re 1 pW, Weinzierl 2018's
    ff average 102, **gain + 5.59 dB**. `levels.WINDS`, `FF_LW_DB` / `PP_LW_DB` carry the
    clarinet. **The two sources' power with their interference** (`levels.sources_power_db`:
    the far field of sources of nine channels at their places along x, the cross spectra by
    Welch against the sphere's mean of the phased functions; a test in
    tests/rooms/test_second_order.py: + 3 dB for two in one place, 1 + sinc kd for two omnis,
    the sign of a moved source, a brute-force far field to 1e-3 dB): on the scale 0.01 dB from
    the plain sum of their powers. The pp scale: 88.8 dB with the gain against the players' 69,
    our range 13 dB against 33 (the strings' 15-17 against 23-35): a check, not corrected.
  - **The seat** (the user's pick): in the quartet's arc (`quartet.py`'s, the Serenade's) on the
    middle line between violin II and the viola, 0.5 m behind it, facing the pair, the bore's
    middle 0.95 m up (provisional); TU Berlin's hold.
  - **The passages** (the user's pick): the clarinet alone on an invented phrase
    (`data/scores/sketches/clarinet_room.ly`) and the quartet sketch with a clarinet line
    (`quintet_room.ly`, the strings' notes the quartet's), at the mid pair in the detailed room
    (`scripts/rooms/clarinet_room.py`): `clarinet_alone_mid_detailed.wav`,
    `quintet_mid_detailed.wav`, the dry takes beside them, the screen in `screen.json`.
    **Awaits the ear.**
  - **Screened**: every clarinet note in tune within 50 c (the quintet's within 16 c), no break
    or regime fault; D3 27 c flat, the throat's G4 13-16 c sharp. The audit's "range" flags are
    staccato releases inside the written length and slurs' last notes read as they die.
    **Found**: a pp breath start on concert A4 (written B4) stays breath for 2.55 s (the
    clarion's slow start, C-016): the phrase's ending moved to the throat's G4 (0.18 s).
  - **Found: the balance.** With the gain at ff and our compressed range, the clarinet's mp in
    the clarion is about the players' ff: in the quintet's chorale at mp the clarinet's power is
    96.8 dB against the strings' 77-83 (14-20 dB over each), at f 102-103 against 78-89. Part
    real (Weinzierl's clarinettists' ff 11 dB over a violinist's), part ours (our soft end
    20 dB over theirs). Not corrected: if the ear hears it, the clarinet's soft end (its breath
    law) or the score's dynamics, the user's call.
  - Cost: a clarinet take 12-17 s; the quintet's strings 3-10 min each on a shared machine; the
    detailed room ~2 min a recording.
- **After WR5 (2026-12-16), the user on the set:** the clarinet loud and its notes uneven. The
  lower vent is 4.0 mm now (reports/woodwind/clarinet/vent/README.md), both specs re-frozen, the
  gain measured again; and the player's evening (`clarinet_player.evened`, `Habits.even` /
  `even_min_s`; its table `player.json`'s `player.evening`, the Rust player's `line::evened`,
  tests/woodwind/test_clarinet_player_rust.py `test_the_evening_to_the_bit`), on since
  2026-12-16 (the user: "B sounds better"; reports/woodwind/clarinet/evening/).
- **K. 622's Adagio, bars 1-24, in the room (2026-12-16; reports/rooms/k622_adagio/README.md,
  awaits the ear):** the clarinet with the strings, one player a part, from Mutopia's orchestral
  parts (data/scores/mozart/k622/, `scripts/scores/mozart_k622_adagio.py`, the winds of the
  tutti left out) and `scripts/rooms/k622_adagio.py`. Found and fixed: a `	empo` on a rest was
  lost in the session's timing (`tutti-plan` `nominal_times`). Found, open: the clarion's pitch at
  p (Bb5 33 c flat, F5 13 c sharp: no player lips it) and the balance (the clarinet ~8 dB over a
  player's p against the strings; `_cl-8db` the comparison mix). Both point at the clarinet's
  embouchure as a live control.
- Next: WR6 ([WR6_HANDOFF.md](WR6_HANDOFF.md)).

## What the two have today (the audit, 2026-12-15)

### The time loops are already Rust

- **The clarinet**: `clarinet.simulate` -> `reed_rust.simulate_single` -> `tutti_engines.
  single_reed_run` (`crates/tutti-woodwind/src/reeds.rs` `run_single`), the default engine
  since 2026-12-02 (`reed_rust.ENGINE`), within 1e-9 of `air.simulate`
  (`tests/woodwind/test_reed_rust.py`). Python builds the model (`reed_rust._tube` plus the
  reed's constants) from `clarinet.tune()`'s geometry each take, and radiates the holes' and
  the bell's flows to a listener 1 m abeam (`reed_rust._radiate`).
- **The oboe** (the deep reed since O-182): `shell.rs`'s `Shell` (the reduced shell blades with
  the lip's pad; `Live`: the lip's height and the pad's place as inputs per step) stepped on
  `shell.rs`'s `Bassoon` tube, through `tutti/woodwind/depth/shell_rust.py`. The reed's arrays
  are built in Python (`reed_shell.py`, ARPACK's reduction), the tube by
  `shell_rust._tube`. Round-off per step against the Python reference, not bit for bit.
- **They share the tube**: `reeds::Tube` (the bore's cells with wall loss, the holes' masses
  and losses, the bell) is the clarinet's and the deep reed's, built by the same expressions
  (`reed_rust._tube`, `shell_rust._tube`). The deep reed's tube adds the chimneys' branches
  (`Bassoon`); its flow law is the double reed's.

### The instruments are built per take, in Python

- The clarinet: `clarinet.tune()` (one fitted value, the mouthpiece's deficit, cached by the
  sources' hash) -> `Geometry.bore()` -> the tube's grid; module constants (`air.*`,
  `clarinet.REED`, `EMBOUCHURE`, `REED_ROLL`) set by `air_reed()`.
- The oboe: the tube `dn-e1` (`reports/woodwind/oboe/deep_reed/tubes/`), the reed's build for
  the live lip (`oboe_shell_live`), the notes' maps `n7` and the practised arrivals
  (`note/gesture/practice_dn-e1.json`).
- Nothing changes in a take but the controls, so each is frozen once: the strings' SR4.

### The players

- **The clarinet's is a module**: `clarinet_player.controls(line, habits, seed)` (the marks,
  the practised crossing) over `clarinet.perform` (the breath law `loudness.
  clarinet_players_gamma`, the attack's overshoot, the releases, the soft landing
  `fingers.land_softly`) over `air.perform` (the keys' tracks with numpy's draws, the breath's
  noise through a 2 kHz Butterworth). numpy arrays throughout, scipy's filters (`butter`,
  `bilinear`, `lfilter`, `sosfilt`) with fixed designs: the coefficients can be frozen. One
  piece plays the instrument at run time: `breath_lead` (a breath-started note's lead, measured
  by playing the note on three seeds and cached per note and velocity).
- **The K. 622 script adds** what the module doesn't have yet: grace notes, portato, its
  trills, the score's hairpins as `Note.shape`, the swells' law (C-006), and `MARKS` (dots to
  `stacc`, unmarked to `nonleg`). The human wander (`clarinet_human.HUMAN`) is a script.
- **The oboe's is scripts**: `oboe_shell_live` -> `_phrase` -> `_gesture` -> `_k314` (about
  4 500 lines with the maps' and the tuner's code), reading its tables from
  `reports/woodwind/oboe/deep_reed/`. CLAUDE.md: "a script player ... (into the package and
  Rust: the user's call)"; this plan is that call.

### The session is strings-only

(The audit before WR4; since WR4 the session plays the clarinet too: "Status", WR4.)

`tutti-session` holds a `PlayerProfile` and an `InstrumentSpec` from `tutti-strings` per
instrument, lowers a part to the strings' `Request`, plays `tutti_strings::take`. The planners
(`tutti-plan`) are the bowed strings' (fingering, bowing, vibrato) and timing; only timing is a
wind's. The cache key `TUTTI_TAKE_HASH` hashes `tutti-strings`, `take.rs` and `dsp.rs`: the
winds get their own key, so the strings' cached pieces don't move.

### The room

`tutti/rooms/ensemble.py` runs `tutti render --channels` per part and seats it by
`directivity_kinds.Kind.hold()`; the winds' sound power rows are in `levels.WEINZIERL_2018`
(clarinet 110 / 53 dB, oboe 101 / 80 at ff / pp), no gain yet. **TU Berlin's measured clarinet
and oboe directivities** (third octaves, pp and ff, the modern instruments) are in the strings'
zip (`cache/sources/bowed_strings/viola/data_tub_directivities/2_Directivities.zip`): the winds'
directions get the check the strings' got.

## The architecture

- **The engine as data.** `python -m tutti.woodwind.spec --freeze <instrument>` writes
  `config/woodwind/<instrument>/instrument.json`: the model the Rust loop runs (the tube and the
  reed exactly as the Python route builds them today), the radiating points (each hole's and the
  bell's place on the axis), and the sizes the player needs (the keywork, the chart, the
  filters' coefficients, the breath laws' tables). A test holds the frozen file against a fresh
  freeze (stale fails) and the Rust take against `clarinet.simulate`.
- **The sound toward every side from the tube's own sources.** The engine already gives each
  open hole's and the bell's flow; today they are summed for one listener abeam. The channels
  W, X, Y, Z (the strings' convention: toward u the sound is W + u . (X, Y, Z)) come from them:
  W the sound abeam (today's sound, to the bit), the dipole along the axis each source's
  first-order projection over the sphere (a ramp kernel over its travel time to the middle,
  exact at low frequencies, vanishing where one dipole can't hold the holes' pattern). New
  physics, so a Python reference and a check against TU Berlin's clarinet and oboe.
- **The player in Rust, bit for bit with Python as the porting gate** (the strings' rule:
  relaxed to statistical agreement once ported). numpy's generator is ported exactly, in the
  shared crate `tutti-numpy` since WR3 (moved from `tutti-strings`; the strings' take hash
  moved once).
- **One seam in the session**: an instrument is a strings one or a wind one; the lowering, the
  take and the cache key go by family. The strings' path stays as it is.

## Milestones

- **WR1. The clarinet as data, its take in Rust.** The freeze, `tutti-woodwind`'s `spec` (the
  frozen model, read and checked) and `radiate` (the abeam sum, numpy's `gradient` and `interp`
  followed to the bit; the directions), a binding `winds_run`; tests: a fresh freeze equals the
  frozen file, the frozen spec's take equals `clarinet.simulate` on the same controls (the
  radiated sound to the bit), the directions against their Python reference.
- **WR2. The clarinet's directions checked** against TU Berlin's clarinet (pp, ff; the hold as
  their documentation gives it), per third octave, before any room hears them.
- **WR3. The clarinet's player in Rust**: `air.perform`, `clarinet.perform` (laws, attacks,
  releases, soft landing), `clarinet_player.controls` with every mark and the crossing; the
  shared generator; `breath_lead` from a frozen table where the score's levels are known, else
  played on demand. Bit for bit on test lines covering each mark and each crossing kind.
- **WR4. The clarinet in the session**: the family seam; the lowering (a part's notes, slurs,
  dynamics and hairpins, articulations to the player's marks, trills); the manifest (what is
  built, what is ignored); `tutti render` and the app list it. Checked: a sketch rendered by the
  session equals `clarinet_player.controls` + `clarinet.simulate` on the same line.
- **WR5. The clarinet in the room**: its gain to Weinzierl's ff, how it is held, a passage with
  the strings or alone at the mid pair. The first listening set.
- **WR6. The oboe's player into the package**: the scripts' player parts as
  `tutti/woodwind/oboe_player.py` with its tables as data in `config/woodwind/oboe/`; K. 314's
  takes sample for sample as today's.
- **WR7. The oboe as data and its player in Rust**: the reed's arrays and the tube frozen,
  `Shell` + `Bassoon` from the spec; the player ported; agreement to the loop's round-off (the
  deep reed is not bit for bit with its own reference).
- **WR8. The oboe in the session and the room.**

## Decisions (defaults taken, the user's to change)

1. **Order: the clarinet end to end first (WR1-WR5), then the oboe.** The clarinet's player is
   already a module; the oboe's must first become one (WR6). The room hears a wind sooner.
2. **Bit for bit as the porting gate** (as the strings), relaxed once ported. The deep reed can't
   meet it (its own reference is round-off apart): its gate is the loop's tolerance.
3. **Directions from the tube's sources, at second order** (the user, 2026-12-15, for the winds
   and the strings both: docs/rooms/SECOND_ORDER_PLAN.md). WR1 built first order (W, X); TU
   Berlin's clarinet and oboe stand 9-11 dB over their mean in their loudest direction at
   2-4 kHz, past first order's 4.8 dB ceiling. If the check (SO2) fails, the fallback is the bell
   and the holes as separate room sources, or the bell's own beaming: sourced options first.
4. **The generator moves to a shared crate** when WR3 needs it (one re-render of the strings'
   cached pieces), rather than a second copy.
