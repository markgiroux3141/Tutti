# CLAUDE.md

Tutti: orchestral instruments simulated from their physics, played by modelled players. Read
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the layout and [docs/README.md](docs/README.md)
for the plans. Each instrument's plan has a "Status" section; read it before working on that
instrument.

The instruments came from VST Experiments
(`D:\Claude Code Projects\VST Experiments`, github.com/markgiroux3141/VST-Experiments) at
afe9c421, on 2026-12-04, without history: [docs/port/PORT_MANIFEST.md](docs/port/PORT_MANIFEST.md).
That repo keeps the circuits, the mic / preamp chains and the binaural head. They are ported
here later, by snapshot (docs/port/ORCHESTRA_REPO_PLAN.md OS2-OS3). Gear is built there and
imported; the instruments are maintained only here. The room engine came over on 2026-12-14
(`tutti/rooms/`, `crates/roomsim/`; docs/rooms/ROOM_PLAN.md).

## Where things stand (2026-12-04)

- **Clarinet** (`tutti/woodwind/clarinet.py`): the designed Y250 (four switched register vents)
  with Dalmont's embouchure, the lay's roll and players' pressures, the holes sealing softly
  (`fingers.py`: no finger clicks); K. 622 508 of 508 in tune. Open: the squeak's player fix,
  the breath taper by ear (docs/woodwind/CLARINET_DEPTH_PLAN.md); the tongued attacks' click
  (WOODWIND_PLAN.md "The fingers' clicks").
  **Written B4's vent, settled 2026-12-16 (the user's ear on the room's set: "a lot of the notes
  seem really inconsistent volume wise"):** the lower vent (hole 24) is b 1.05 x chimney 4.0 mm
  (2.5 mm left A4 / A#4 8-13 dB under their neighbours; 6.0 mm lost the Rondo's repeated F5 an
  octave down), its tuning and `clarinet_loudness.json` fitted on it, both specs re-frozen; K. 622
  805 of 805 in tune on its 15 takes (reports/woodwind/clarinet/vent/README.md). **The player's
  evening** (the user's idea: a player hears a note louder or softer than its neighbours and plays
  it the other way; `clarinet_player.evened`, `Habits.even` / `even_min_s`, the table
  `config/woodwind/clarinet_evening.json` from `scripts/woodwind/clarinet_evening.py`, frozen in
  `player.json`, Python and Rust to the bit): held notes from p to f within 1 dB of their
  neighbours' line (as played up to 3.8); short tongued notes kept as written (more breath slows
  A4's start). **On since 2026-12-16 (the user on reports/woodwind/clarinet/evening/listen/: "B sounds
  better"); `UNEVEN` is the player before it, which the marks' and the crossing's studies play.**
  **K. 622's Adagio, bars 1-24, with the strings in the room** (2026-12-16,
  reports/rooms/k622_adagio/, awaits the ear; Mutopia's orchestral parts in data/scores/mozart/k622/,
  `scripts/scores/mozart_k622_adagio.py`, `scripts/rooms/k622_adagio.py`): the clarion at p is out of
  tune (Bb5 33 c flat; its pitch follows the breath, no player lips it) and the clarinet ~8 dB too
  loud against the strings (its soft end); a `	empo` on a rest was lost in the session (fixed,
  `tutti-plan` `nominal_times`).
  **Next (the user, 2026-12-16): the range and the clarion's pitch, cheapest first**
  (docs/woodwind/CLARINET_RANGE_HANDOFF.md, with a paste-ready prompt): ours pp-ff 13 dB against
  Weinzierl's players' 33, the gap at the soft end; a pp start backed off 2-4 % settles 5-10 dB
  softer in tune (`scripts/woodwind/clarinet_soft_probe.py`). Step 1 start-then-settle (player only),
  step 2 the lip as a live control (engine, Python and Rust; tunes the clarion), the shell reed only
  with the user.
  **Step 1, the soft end, is the rule since 2026-12-16 (the user: "this sounds good and should be the
  new pp-ff range"; CLARINET_DEPTH_PLAN.md "The range", reports/woodwind/clarinet/soft_end/):**
  `Habits.soft_db` 8 in `PLAIN` (0 in `UNEVEN`, `UNPRACTISED`): a note under the law's pp starts at pp's breath and settles to its share
  (`config/woodwind/clarinet_settle.json` from `clarinet_soft_probe.py sweep` / `settle-table`: each
  note 3.5-11 dB under pp once started, its floor); a slur across the break rises to pp's breath
  first; Python and Rust to the bit, the table frozen in `player.json`. pp to ff 14.5 -> 20.6 dB
  (Weinzierl 33), every slur lands, K. 622's Adagio in the room 2.4 dB softer at p
  (reports/rooms/k622_adagio/soft/). A velocity under 0 means under pp. Step 2's sources:
  docs/woodwind/CLARINET_LIP_SOURCES.md; its handoff (the clarion's tuning, a paste-ready prompt):
  docs/woodwind/CLARINET_LIP_HANDOFF.md.
  **Step 2, the lip as a live control, the rule since 2026-12-16 (the user on the set and the
  Adagio: "everything sounds really good", "the lip should definitely be switched on as default";
  CLARINET_DEPTH_PLAN.md "The lip", reports/woodwind/clarinet/lip/README.md):** a lip track per sample
  in both loops (`air.Controls.lip_pa`, `reeds.rs` `run_single`; Gazengel 2025's lip as a static
  pressure on the reed; None is today's to the bit), a practised lip per note and dynamic
  (`config/woodwind/clarinet_lip.json` from `scripts/woodwind/clarinet_lip_map.py`, with its own
  settle and evening), the player `Habits.lip` (1 in `PLAIN`, 0 in `UNEVEN`, `UNPRACTISED`), Python
  and Rust to the bit, frozen in `player.json`. The clarion in tune at every
  dynamic (Bb5 at p -34 -> 0 c); K. 622's Adagio 21 notes over 15 c -> 0
  (reports/rooms/k622_adagio/lip/); the lipped evening in two passes (off the line at p 0.44 dB rms,
  pp 1.07; without the lip 0.36 / 1.23); the loud end is not the lip's. K. 622's 45 takes are not
  yet re-rendered with it. **The clarinet is put down for now (2026-12-16): what is left is
  docs/woodwind/CLARINET_BACKLOG.md.** Listening: reports/woodwind/clarinet/lip/listen/ (`_today` / `_lip`).
  **The strings tuned by the bow there (2026-12-16, the user heard them out of tune):** the violin
  never was (bowed open strings 8-12 c flat; `violin.TUNE_BY_BOW`, `config/strings/violin/tuning.json`,
  `scripts/strings/violin_tuning.py`), the bass's E re-tuned; the other instruments' scalings read
  `violin.nominal_tensions_n`, so their specs are unchanged. The Adagio's violins -9 / -12 c -> -1 / -3 c;
  the heard recording in reports/rooms/k622_adagio/before_tuning/. Only the offset: each note's own
  placement error stays (the user: realistic, not over-tuned). The user on it: "that sounds good".
  **The player: the practised crossing and the fitted marks are the rule since 2026-12-14
  (CLARINET_DEEP_REED_PLAN.md C-013 to C-018; the instrument untouched; the user on the listening sets:
  "the listen files sound good", then on K. 622 with them: "ya, this sounds good, let's make these the
  rule").** The clarinet has a player module, `tutti/woodwind/clarinet_player.py` (a line of `Note`s with
  marks by name: `ten`, `leg`, `nonleg`, `stacc`, `stmo`, `acc`, `sfz`, `fp`, `flz`, `tr`, `breath`,
  `taper`; `Habits` carries every size with its source; `PLAIN` is the player, the crossing on;
  **`UNPRACTISED` is the player without the crossing, which the crossing's studies compare against so
  stored results reproduce**; with no marks and no slur into another register a line is
  `clarinet.perform`'s sample for sample). **K. 622 plays it** (`clarinet_mozart_k622.MARKS`, on: a dot is
  the fitted staccato 55 %, an unmarked note the fitted non legato, a 29 ms gap with fast notes keeping
  80 %, a slur into another register the crossing; the script keeps its own trills, grace notes and
  portato; off only for the studies' "before" takes): all 45 takes re-rendered, 2 415 of 2 415 notes in
  tune, no audit fault; the takes without the tongue (`clarinet_k622_gentle.py`, the crossing its default)
  501 of 501, holes 24 to 7. **The no-tongue Adagio is kept by the user's ask in
  reports/woodwind/mozart_k622/adagio_no_tongue/** (as first heard and with the crossing); the other
  first-heard no-tongue takes in .../gentle/first_heard/; the `_before` / `_today` comparison files are
  left in place. Staccato, staccatissimo, non legato, the tongued slur, trills and the flutter's rate are fitted
  to the Philharmonia clarinettist (`scripts/woodwind/clarinet_articulations.py`); accents, sfz and fp are
  design; the flutter is half as deep as his. **The break's hole and the squeak are the player's fingers
  and tongue, not the vents** (`scripts/woodwind/clarinet_break.py`): the crossing (at a slur
  into another register the fingers start together, the register key last down going up and first up
  going down by 20 ms, the right hand lifting first / landing last between the clarion's vents, the breath
  pushed 15 %, and at a leap down of 9 semitones or more the tongue brushes the reed). Up across the break
  the holes fall 89 to 51 of 105 slurs and the median's lowest point -18.6 to -11.9 dB (URMP's
  clarinettists' shallow quarter); **slurs down across the break landed 442 of 900 without it (80 of 300
  at mf: the low note stays on the upper one's twelfth) and 898 with it**; a trill between the clarion's
  vents keeps its fitted share (the keys' times make up for the hand's order); K. 622 in tune both ways, its holes 24
  to 7 without the tongue and 12 to 5 as printed. Not the player's: G4 to written B4 (the vent: 4.0 mm since 2026-12-16),
  and the clarion's slow tongued start (a stronger attack falsified, C-016). Listening:
  reports/woodwind/clarinet/break/listen/ (`_today` / `_rule`), .../articulations/listen/ and
  reports/woodwind/mozart_k622/marks/listen/ (`_before` / `_marks`). The finger tracks at a crossing are `air.perform`'s rebuilt draw for draw in the player
  (`pressed_tracks`): `air.py` is not edited, and must stay level with it.
  **The player in Rust (WR3, 2026-12-15, branch `winds-rust`; docs/woodwind/WINDS_RUST_PLAN.md):**
  `crates/tutti-woodwind/src/player/` gives `clarinet_player.controls`' controls to the bit from the
  frozen `config/woodwind/clarinet/player.json` (`python -m tutti.woodwind.player_spec --freeze
  clarinet`; tests/woodwind/test_clarinet_player_rust.py, the take end to end included). **An edit to
  `clarinet_player.py`, `clarinet.perform`, `air.perform`, the players' law or `fingers.py` needs
  the Rust player brought level and `player.json` re-frozen.** numpy's generator and arithmetic are the
  shared crate `crates/tutti-numpy` (the strings re-export them; in both hashes).
  **The clarinet in the composer's session and app (WR4, 2026-12-15, `winds-rust`):** `tutti
  render` / the app play a clarinet part Rust end to end (`crates/tutti-session/src/lower_wind.rs`
  the lowering to the player's marks, `wind.rs` the take, its own cache key `TUTTI_WIND_HASH`; the
  style `config/styles/woodwind/clarinet.json`; `--channels` 18). The user's calls: an unmarked
  note is `nonleg` (the style's `unmarked`), grace notes on the beat slurred in, the woodwinds'
  own score terms `tongue` / `release`. The session's line is `clarinet_player.controls` +
  `clarinet.simulate` to the bit (`scripts/woodwind/clarinet_session_check.py`,
  `tests/woodwind/test_clarinet_session.py`); the strings' takes and keys untouched.
  **The clarinet in the room (WR5, 2026-12-15, `winds-rust`; WINDS_RUST_PLAN.md "Status"):** its
  gain + 5.39 dB (5.59 on the 2.5 mm vent) to Weinzierl's ff (`scripts/rooms/wind_levels.py`; the holes' and the bell's
  interference `levels.sources_power_db`, 0.01 dB on the scale), seated in the quartet's arc behind
  violin II / viola; the first listening set (alone, and a quintet on the quartet sketch, the mid
  pair, the detailed room) in reports/rooms/clarinet/ **awaits the ear**. Found: our clarinet's mp
  in the clarion sits near the players' ff (range 13 dB against their 33), 14-20 dB over each
  string at mp in the quintet (not corrected: the user's call); a pp breath start on written B4
  stays breath 2.5 s. Next WR6, the oboe's player into the package (docs/woodwind/WR6_HANDOFF.md).
  **The deep reed's pathway, closed by ear (2026-12-14, branch `clarinet-deep-reed`,
  docs/woodwind/CLARINET_DEEP_REED_PLAN.md, ledger C-001 on; today's clarinet stays until the user says a
  new one sounds better):** step 0 done, no reed built. The bench (`scripts/woodwind/clarinet_tonguing.py`,
  reports/woodwind/clarinet/deep_reed/step0/): chalumeau and throat attacks are a player's in periods
  (11-13; the Philharmonia clarinettist 8-15), **the clarion's are 4-5 times a player's** (B4-C6 63-110 ms
  against 14-29), so staccato there fails from 6-8 a second (below it holds to 8); the level's range
  already meets Iowa's in every register. The user on the listening set (step0/listen/): "This is sounding
  pretty good" (no file named). Then K. 622 without the tongue (`scripts/woodwind/clarinet_k622_gentle.py`,
  reports/woodwind/mozart_k622/gentle/, C-005: breath starts, every note joined): all in tune, but slurs
  across the break open a hole of 14-31 dB for 30-105 ms (as printed too); the user: "everything sounds
  really good". The K. 622 script's swells now read the clarinet's own law (C-006, every take re-rendered,
  unheard). A player's wander (`scripts/woodwind/clarinet_human.py`, C-008 / C-009): real clarinettists' held
  notes move 0.3-0.4 dB and under a cent with no vibrato, onsets 7 % of the spacing. The user: the level's
  wander at the players' size "is good", twice it "too chaotic", the timing "too off beat": halved
  (`clarinet_human.HUMAN`; that set in mozart_k622/human/ awaits the ear); no lip input wanted (today's
  engine has one embouchure a take). What is left, the articulations included: the plan's "What is left".
  **The deep reed is closed for the clarinet (C-010 to C-012; the user, 2026-12-14: "it's worse. It's
  buzzy sounding. The original is much better. I think we don't need deep reed for this instrument"). The
  quick test that was heard:** a shell reed as one half of
  the double reed's pair (the lay is the mirror plane, no engine change; `scripts/woodwind/clarinet_reed_shell.py`,
  `clarinet_shell_play.py`, `clarinet_shell_k622.py`) on today's tube and player, fitted to Dalmont 2003's
  flow, one embouchure for all notes, the breath carried over by level: the same pitch and range, loud
  attacks twice as fast, soft ones and breath starts slower, the break's hole unchanged (not the reed's),
  the ff 10-12 dB too bright above 4 kHz; K. 622 on both reeds in reports/woodwind/mozart_k622/shell/. Not
  tried: a lip and breath per note. The break's hole and the clarion's slow start are therefore the tube's
  or the player's, not the reed's. The breath's noise is a close recording's (C-007); far away it is the room's to model (absolute
  level kept, a noise floor, the instrument as a source with directions). No reed is built before the ear.
- **Oboe**: **since 2026-12-14 the oboe is the deep reed with its per-note player** (the user on K. 314:
  "it's now better than the original oboe ... replace the original oboe"; LEDGER O-182): one shell reed
  with a damped lip pad on the tube `dn-e1`, per note a practised line of lip force and breath, practised
  arrivals; `scripts/woodwind/oboe_shell_phrase.py` (the player), `oboe_shell_k314.py` (K. 314, the takes in
  reports/woodwind/mozart_k314/), the data in reports/woodwind/oboe/deep_reed/ (`tubes/`,
  `note/<note>/n7.json`, `note/gesture/practice_dn-e1.json`). Range A#3-D6, ~40 x real time on one core, a
  script player on the bassoon's run-time reed (into the package and Rust: the user's call); see "The deep
  reed on the oboe" below. **The earlier oboe** (`oboe_design.main_oboe()`, `config/woodwind/oboe.json`;
  the deep reed's oboe uses its tube design, chart and fingers, the earlier studies play it; "today's oboe"
  in the deep reed's story below means this one): the designed oboe with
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
  **The deep reed on the oboe (2026-12-13/14, O-157 to O-182, the oboe since O-182;
  docs/woodwind/OBOE_DEEP_REED_PLAN.md, reports/woodwind/oboe/deep_reed/README.md):** the bassoon's shell
  reed at the oboe's scale (`scripts/woodwind/oboe_shell_*.py`). A first pass (robust pad place, refitted
  tube, phrase player, K. 314) was heard as worse than today's oboe ("a synthesizer"): falsified, and too
  much was stacked unheard. Restarted on the user's test, one note: D4 with a light long lip contact (pad
  2-10 mm at 3.5e4 Pa s/m) and 0.05 cm³ of air at the reed's top passed the ear ("better than the old
  oboe"; the softest note beat: a point at its band's edge). The same reed plays all 27 notes; the tube
  refitted to it keeping the second resonances sharp (`dn-b2`); D4-A4 each with a practised lip force /
  breath line, played joined, slurred and tongued, heard: "All of these sound better than todays oboe in
  tone, danamics, and general behavior around attack, slur,etc." Then the whole range: every note A#3-C6
  has a line (8-14 dB) on `dn-e1`, the heard tube with only its tone holes moved (**the bore and the bell
  are the tone: a refit that moved them made D4 8 dB brighter at 1.8-2 kHz; tune with the holes**,
  `oboe_shell_phrase.py retune --free holes`); 49 takes land 393 of 403 notes (the first register 214 of
  216), tone 7.9 dB from the Iowa oboist against today's 8.9: deep_reed/note/phrase/range1/ (the user after
  it: "that sounds good, let's continue", naming no file). The user allows a reed per range or per note, even
  the tube, if slurs between notes stay real; so far only the embouchure is per note. Always 8 substeps there
  (4 ring up at the start). **The player's gestures and the loud end (2026-12-14, O-178 to O-180,
  `scripts/woodwind/oboe_shell_gesture.py`: an arrival counted over draws):** a note's point at its band's
  true middle (tongued low notes 120 of 120), a slur from the octave above lands at the band's top and glides
  down, other leaps down take a per-note practised arrival (`note/gesture/practice_dn-e1.json`, read by the
  phrase player), a tongued leap has the fingers 20 ms ahead of the tongue, C6 from below a brush of the
  tongue, the half-hole notes half the accent; the maps reach looser lips and 10 kPa (`n7`: a line a median
  15.4 dB, the levels files 12.9 dB; Iowa 14.4). **Leaps down into A#3-G#4 stop at about 9 in 10 (slurred
  88 %, tongued 92 %): a low note's playing point also has silence as a stable state; about 2 300 takes of
  gestures did not get past it, so do not search more of them (the lever left is the band's width, or a
  player that hears the miss).** K. 314's three passages on this
  player (O-181, `scripts/woodwind/oboe_shell_k314.py`: the earlier takes' notes, swells and dynamics, a vibrato
  sized per note, D6 by a fingering with the first finger lifted; no held note lost in six takes, tongued low
  16ths start 20-35 c flat) were heard: "this is sounding really good, it's now better than the original
  oboe", and it replaced it (O-182; the earlier oboe's K. 314 takes deleted). The third octave is not there
  (a pilot: C#6 22 whole notes of 70 cells, D#6 0, E6 6, F6 1). No verdict of its own:
  deep_reed/note/phrase/range3/ (427 of 447 notes). Open:
  those leaps and the octave blip on arrivals, D5's start from silence, the loud ends 10-15 c flat and F#4
  13-18 c sharp, a tick on descending slurs, the top above 7.5 kHz (double_reed/OPEN.md A13).
- **Flute** (`flute.main_flute()`, `config/woodwind/flute.json`): the PF-661's jet, the drive
  search's candidate, the measured player (Sarabande / Bourrée). Open: the top's soft octave
  leaps, C6-D6 hiss, note endings (docs/woodwind/FLUTE_PLAN.md).
- **Trumpet** (`tutti/brass/trumpet*.py`, `config/brass/trumpet.json`): the wider door lip, bell
  BEM, player, upward slurs, the third slide (docs/brass/TRUMPET_PLAN.md). **2026-12-13:**
  the lips follow the breath (the config's "dynamics", `scripts/brass/trumpet_dynamics.py`: every
  note in tune at GC's pp to ff, 24.7 dB against his 24.8; the intonation's draws sized in pitch);
  marks on a note (`trumpet_player.MARKS`: staccato to tenuto, accents, flutter, vibrato, trills,
  fast tonguing, shapes), fitted to the Philharmonia trumpeter
  (`scripts/brass/trumpet_articulations.py`, TRUMPET_PLAN.md "Articulations"; the user: the fast
  tongue's short stop, "accents sound good"); lyrical lines soft-tongued (`LYRICAL`: a tongued
  note played as a slur with a dip of the air, `legato40`, the user: "the smoothest";
  docs/brass/TRUMPET_LEGATO_PLAN.md). Past the measured range (`scripts/brass/trumpet_extremes.py`,
  TRUMPET_PLAN.md "Past ff and under pp"): ppp is pp - 4 dB (the user: the soft steps are slow
  to sound but usable); the loud steps "start sounding fake like a sawtooth", so the loud end is
  **bounded at a player's** (`trumpet_lab.LOUD_*`: ff + 3 dB and at most GC's loudest note,
  112.1 dB(A); fff asks 6 dB and is held there). The two ends' physics
  (`scripts/brass/trumpet_ends.py`, TRUMPET_PLAN.md "The two ends' physics"): the lips don't
  saturate at ff (Stevenson 2009, Bromage 2007: `Lip.stiff_m` stays off); the mouthpiece throat's
  loss is real and missing, bends the level's curve toward GC's but doesn't darken the tone
  (not adopted: an engine change and a refit, the user's call); the loud start spikes ~3 dB
  over a player's for 10 ms (open); the soft starts are a player's. Three player rules found
  by real phrases: at a note's softest breath the draws shrink (`floor_*`), the lips' draws are
  bounded at 2 sd (`lip_draw_max_cents`), no marked note under 0.10 s (`short_min_s`). Real
  phrases from Mutopia's sources (`scripts/brass/trumpet_classics.py`, `data/scores/trumpet/`:
  Gounod's Ave Maria twice, Bist du bei mir, the Danse napolitaine, La Réjouissance at ff) in
  reports/brass/trumpet/classics/ and the bounded f / ff / fff in reports/brass/trumpet/ends/listen/:
  the user (2026-12-13): "the bound is fine, and everything sounds good", but the pieces are
  "very exact and clinical": a real player's drift (the imperfections in every parameter).
  **The player drifts, at half the measured amounts** (`Habits.drift` 0.5 with the phrasing
  `trumpet_classics.FEEL` 0.5; the user, 2026-12-13, on 0 / 0.5 / 1 / 1.5: "half works,
  anything more than that is too much drift"; TRUMPET_PLAN.md "A player's drift",
  `trumpet_player.DRIFT`, `timed`, `LineNote.own`, `scripts/brass/trumpet_drift.py`): rule +
  drift of a set degree + a note's own value on every gesture, the onsets (at degree 1: 6 %
  of the spacing, 30 ms at most), each note's level and a slow wander, the attack's
  strength, a slow pitch wander, sized from URMP's 22 trumpet parts where measured and design
  otherwise; held to 2 dB under pp (`drift_soft_room_db`: softer, a short pp note dropped an
  octave). Degree 0 is bit for bit the player before the drift: `trumpet_player.EXACT` /
  `LYRICAL_EXACT`, which **every study of a rule or of the instrument plays** (so stored
  results reproduce); performances play `Habits()` / `LYRICAL`. At half no note is lost on
  the five phrases or on URMP's three pieces (860 notes; the onsets' noise 2.7-4.8 % against
  the trumpeters' 5.8-8.6, the level's contour 0.4-0.6 dB against 1.1-1.7: the ear's degree
  is under the recordings' measure). The takes: reports/brass/trumpet/classics/ and
  reports/brass/trumpet_pieces/ `<piece>.wav` (the comparison takes are deleted). Open
  there: the attack's rise still spreads 17-18 % (players 32-35 %); not built: the tone's
  drift (an engine change), fatigue, cracked notes, the slur's timing.
  The user (2026-12-13): "it's sounding better", and the soft
  dynamic "more realistic and fuller than the loud dynamic which sounds a bit thinner and more
  synthesized". **The trumpet is heard 45 deg off the bell's axis** (2026-12-13, the user:
  "45 degrees sounds much better for all dynamics, let's adopt it"; `trumpet_lab.RAD`,
  `radiation.POINTS["off_45"]`; `scripts/brass/trumpet_loud.py`, TRUMPET_PLAN.md "The loud
  tone", reports/brass/trumpet/loud/): on the axis, from B♭4 up, the ff had 14 / 20 dB more
  at 4-8 / 8-16 kHz than Iowa's ff and the Philharmonia's fortissimo; the BEM's own pattern at
  45 deg puts the top notes on both recordings at every dynamic (rms miss 8-11 -> 1.9-3 dB).
  Only what the listener is sent changed: the load is one for every point, so the playing is
  sample for sample the same, and **the fits and the levels stay on the axis**
  (`trumpet_lab.RAD_AXIS`: `blow`, `lip_soft`; the fit scripts' `FT_POINT`: no cache moved).
  A study measures at its source's point and writes its listening files from
  `trumpet_lab.heard` (`trumpet_ends.py` and `trumpet_extremes.py` had written theirs on the
  axis at 1 m: the loud steps heard as "a sawtooth" were heard there). Re-rendered at the
  point: classics/, ends/listen/, trumpet_pieces `<piece>.wav`; the
  articulations', legato's and extremes' listening sets are still the axis' takes. The cost:
  the low notes at f and ff are now further from the recordings (E3-F4 at ff 8.1 dB rms from
  Iowa's, 5.0 on the axis: their loud brassiness is short, open). Iowa's ff rises 4.7 dB an
  octave over the range, ours (GC's) 8, so a balanced ff (`trumpet_loud.balance_db`: + 3 dB at
  E3 to - 3 at B♭5, design; at 45 deg 5.3 / 1.8 dB from Iowa's ff at the two ends) was
  heard and **not adopted** (the user: "I can't tell much difference"). The user: an off-axis
  listening point "might be an idea for the string instruments as well", for another session.
  Open: the low notes' loud brassiness, a weak second oscillation on D5-B♭5 at ff (lines
  between the harmonics, -17 to -28 dB re the whole on the axis against players' -35), the
  low notes' fundamental.
  Also open: trills over two or three valves, the pp of the top notes (the floor), the
  throat's loss (the user's call), glissando and mutes. **Every gap is listed in
  TRUMPET_PLAN.md "Status"** (2026-12-14, the user: "I'll pick up the remaining work later").
  On main since 2026-12-14 (759bbd9, merged f03a173; the `trumpet` worktree removed).
  **The tone picked up again 2026-12-17 (branch `trumpet-tone`; the user: the second
  oscillation "might be what I meant" by synthesized, "as well as any other tone issues";
  TRUMPET_PLAN.md "The noise between the harmonics", reports/brass/trumpet/second/README.md):**
  the "second oscillation" was numerical noise on every note: the lips' contact (its damping,
  the closed channel's force) switched on whole samples, a pseudo-random kick twice a cycle,
  largest on the loud top notes. `lips.Lip.contact_timed` (Python and Rust) times it inside
  the step: between the harmonics at ff on D5 / F5 / B flat 5 at the
  listening point -32 / -29 / -26 -> -47 / -47 / -46 dB (players -30 to -38), the harmonics
  unmoved, **no refit** (every note pp to ff in tune and on its level on today's fits). The
  player's breath noise was the clarinet's size and buried: `Habits.breath_noise` 0.006 with
  `breath_noise_loud` 1.0 past 1.5 x 7 Pa/Hz x f puts ours within 2.3 dB of Iowa's and the
  Philharmonia's between the harmonics at pp, mf, ff (design: fitted). **Both adopted by ear
  (the user on reports/brass/trumpet/second/listen/, `_before` / `_after` / `_after_breath`,
  kept: "after breath sounds better, let's adopt it"):** `trumpet_lab.LIP` is `LIP_WIDE` (the
  lip as it was) with the contact timed, the breath law is `trumpet_player.Habits`' default;
  the heard takes reproduce to the sample. **The horn, the trombone and the tuba are not
  moved** (their lips are built from `trumpet_lab.LIP_WIDE`, `horn_player.Habits` pins the
  breath noise as it was): they play the same loop and likely carry the same noise, theirs to
  check, each with its own ear. classics/ and trumpet_pieces/ `<piece>` were re-rendered
  2026-12-18 on the merged trumpet (the takes heard before in each folder's `before_tone/`;
  no note lost; the pieces' pitch spread 8.6-10.3 c, URMP's 8.7-9.7, once the light low lips'
  draws were sized in pitch, `trumpet_lab.draw_x`); the older listening sets are the trumpet
  before 2026-12-17; a
  study's stored numbers from before reproduce on `LIP_WIDE` with
  `Habits(breath_noise=None, breath_noise_loud=0.0)`. The joins' excess between the harmonics
  and the soft low notes' doubling (gaps 4, 5), measured again on it: unchanged, not the
  contact's noise. **The low notes' loud tone and fundamental (gaps 1 and 3; 2026-12-18,
  TRUMPET_PLAN.md "The low notes' source", `scripts/brass/trumpet_low.py`,
  reports/brass/trumpet/low/README.md):** one fault, made in the mouthpiece (on E3-F4 the cup's
  pressure has a trough a quarter of the cycle wide, its harmonics fall fast; the fundamental
  11-26 dB over Iowa's, the loud 2-8 kHz 2-22 dB short). Of 27 trial lips the levers are the
  mass and the width: half the mass with the opening as wide as the rim (16.5 mm, the horn's
  low register's lesson), at today's loudness and pitch, gives 2-4 kHz + 3 to + 17 dB and 4-8
  kHz + 9 to + 15 at ff and 3-5 dB less fundamental, at 0.5-0.67 of today's breath, which is
  under the measured trumpeter's (F&T's GC); with the mouthpiece throat's loss (K 0.66) the ff
  breath is 0.74-0.93 of today's and the tone holds, the mf breath stays low. **Heard
  (reports/brass/trumpet/low/listen/, kept): "wide_light sounds better"; the low register
  refitted on it by the note** (TRUMPET_PLAN.md "The low register's embouchure";
  `trumpet_lab.embouchure_of` / `lip_for`: up to concert F4 16.5 mm and the mass law x 0.5,
  from B flat 4 the lip's own, steps between; a line across the join plays both values per
  sample through `horn_embouchure.simulate`: **every script plays through
  `trumpet_player.controls(..., moves=)` + `trumpet_player.simulate(horn, ctl, moves, ...)`**;
  the fit before kept as `*_narrow.json`, `trumpet_low.py --fit narrow`). Every note pp-ff
  within 0.5 dB of GC's, none off pitch; against the players on E3-F4 the fundamental 3-3.5 dB
  less, 2-8 kHz 6.5-10 dB nearer, but 8-16 kHz at pp / mf 9-10 dB over (new); the soft end
  needed a search under the grid (`trumpet_dynamics.py` `SOFT_*`) to keep ppp; the player's
  pitch draws on the light lips take `trumpet_lab.draw_x` (0.51-0.94, the config's "draw_x":
  the one-width fit's slope over today's), so the low notes spread as before (9 c).
  The throat's loss judged not to help (brighter at ff at equal level, nothing at mf): not
  done. **Adopted by ear on the phrase set reports/brass/trumpet/low/join/listen/ (`_narrow` /
  `_wide`, kept; the user, 2026-12-18: "let's adopt wide").** What may carry to the horn,
  trombone and tuba (only if their own measures and ear ask): docs/brass/BRASS_PLAN.md "From
  the trumpet's tone pass". Merged to main 2026-12-18 (5e44308, not pushed; the branch removed).
- **Tuba**: fitted to the BE994's impedance; the one-mode lip's faults are open
  (WOODWIND_PLAN.md "The tuba", docs/brass/BRASS_PLAN.md). The next pass is the horn's
  process on it (the door lip, the bell by boundary elements, dynamics, a player):
  docs/brass/TUBA_PLAYBOOK.md (2026-12-16, stages T0-T9 and a paste-ready prompt).
  **Rebuilt by it (2026-12-16/17, the branch `tuba`, merged to main 2026-12-17, the worktree
  removed; its listening and log files copied to the main folder's reports/brass/tuba2/; the
  record docs/brass/TUBA_PLAN.md; a first version: the low register's fundamental is open).** The user: the BE994 again, TinySOL's bass tuba as the second
  player (`real instrument samples/TinySOL tuba/`). T0 done: the tube frozen as data
  (`config/brass/tuba_bore.json`: the first tuba's cache keys all miss on today's code, its fits
  reproduce to 0.005 c), `tutti/brass/tuba_lab.py` (the door lip through `lips.simulate` inside
  `tuba.engine()`: the piston stroke is read at call time; its own pitch reader and tone measure:
  the trumpet's and the horn's readers misread a tuba's weak fundamental), the first tuba's
  faults split between the tube and the lips (reports/brass/tuba2/t0/). T1 done: no provisional
  mouthpiece dimension moves the top resonances more than 5 c (the backbore's exit 19 c), kept.
  T2 (`tutti/brass/tuba_radiation.py`, `scripts/brass/tuba_bell.py`, reports/brass/tuba2/t2/): the
  bell cut at r = 80 mm (two cuts agree within 1.8 c), solved to 8.5 kHz only (a tuba radiates
  -54 dB above 5.7 kHz; `horn_bell`'s 12 kHz band would take ~11 GB a worker); with it as the end
  the 12 resonances are 20.5 c rms (the 1D end's 12.4: the bore's fit absorbed the 1D bell's
  error), the heights above 300 Hz +5 -> +2.8 dB. The user chose the refit: the bore's 1D part
  refitted with the solved bell as its end, the bell held (`tutti/brass/tuba_bore.py`,
  `scripts/brass/tuba_refit.py`, `config/brass/tuba_bore_bem.json`): 12.35 c rms, the loops
  re-tuned; T2 done. T3, the lips (`scripts/brass/tuba_notes.py`, `tuba_lips.py`,
  reports/brass/tuba2/t3/): the horn's wide low lip holds 36 of 36 notes; a sweep around it picked
  the lip "tuba" (cup-wide 33 mm, outward resonance x 0.8, channel 2 mm, mass x 0.35; design):
  the flat 5th / 8th partials reach their pitch. The bottom's fundamental depends on where it is
  heard by up to 8 dB (on the axis C2, C sharp 2 in the players' band; F sharp 1-G sharp 1 5-7 dB too
  strong; the sound power 3-4 dB further out): the listening point is T4's question. On the main
  slide pushed in 6.3 mm every note holds at mf, -0.3 +- 6.3 c (T3 passes). **T4 hit the
  playbook's first stop point (2026-12-16):** from B flat 2 up the top at mf is 15-30 dB brighter
  above 1.5 kHz than TinySOL's tubist (Iowa agrees in direction; its top is hiss), at every
  breath and every lip tried; made at the lips (shut ~6 % of every cycle at every level); the
  trumpet's fix (a soft contact) brightens it on the tuba. Handoff with a paste-ready prompt:
  docs/fable/HANDOFF_TUBA_TOP.md. **Answered (docs/fable/TUBA_TOP_FABLE.md, 2110910): mostly
  the level** (`tuba_lab.breath_mf_pa` plays a tubist's ff, 110-120 dB of sound power; TU
  Berlin's calibrated anechoic tubist added, `reports/brass/tuba2/fable/tuberlin.json`), **the
  rest the lip's mass falling as 1 / f** (a floor at 3.0 kg/m^2) **and T3's contact spring
  period-doubling** (`contact_k` 0, `q_closed` 1). The candidate (`scripts/brass/fable_tuba_lip.py`,
  held notes, no engine change, slide -30.5 mm, dynamics by sound power): 36 of 36 at pp / mf /
  ff, the mf band within 2-6 dB of TinySOL's (B flat 3 14 dB bright). Heard
  (reports/brass/tuba2/fable/listen/, kept): "they sound pretty good to me"; not adopted. Next,
  TUBA_PLAN.md "The answer to stop point 1": dynamics by sound power, the lip in a `tuba_*`
  module (the mass floor in a moving line: the horn's embouchure input or a floor in the loop,
  the user's call), the slide and table refitted, six notes off by fingering. The first
  listening set (reports/brass/tuba2/t4/listen/) is at the provisional breath, an ff: unheard.
  **T5-T7 (2026-12-16/17, TUBA_PLAN.md "T5-T6" and "T7"):** Fable's lip in
  `tutti/brass/tuba_horn.py` (the mass floor per sample through the horn's embouchure input, no
  engine change); the BE994's compensating valves (`Tube.comp_loops_m`, `scripts/brass/tuba_comp.py`);
  the chart chosen by playing (`scripts/brass/tuba_chart.py`, `config/brass/tuba_chart.json`,
  B0-F4: a tubist's fingerings at the bottom, B2 2 4, C3 4, G3 1 3 4; the slide stays); the
  dynamics (`scripts/brass/tuba_dynamics.py`, `config/brass/tuba_play.json`): every note held
  pp-ff in tune, 2.3-3.2 c rms, 37 of 43 reach the tubists' levels (B0-C sharp 1 6 dB short of ff,
  D sharp 4-F4 not soft), loudest 121.5 dB (Weinzierl 122). The player
  (`tutti/brass/tuba_player.py`, the horn's on the tuba's tables; `scripts/brass/tuba_phrases.py`,
  practised lip slurs `scripts/brass/tuba_slurs.py`, `config/brass/tuba_slurs.json`): slurs down
  and wide slurs land. **Stop point 2 (2026-12-17): a sounding partial holds while the lips rise
  345-855 c past it** (`scripts/brass/tuba_hold.py`; Fable's mass floor 1.5 x wider than T3's), so
  D3-F3 and B flat 3-C4 cannot be lip-slurred at p / mf; no player lever (arrival, ease, slur
  length, opening, breath) gets past it. Handoff with a paste-ready prompt:
  docs/fable/HANDOFF_TUBA_SLURS.md (the user's call). No listening set of the player yet.
  **Answered (docs/fable/TUBA_SLURS_FABLE.md, 2026-12-17):** the lip is not
  the fault (two broad resonances as on players; the tube's 5th resonance rings 106 ms and the
  lips feed whatever still rings); the player lacked a release. The candidate, a wrapper
  (`scripts/brass/fable_tuba_release.py`): on a slur up the lips go 1100 c over the old note
  for 35-50 ms, then relax to the new note's own tension (Logie's horn players: a collapse of
  the opening and a restart; sizes design: optimized). The screen 145 / 142 / 141 -> 156 of
  156, 150 of 150, 149 of 150, at the cost of a dip of 10-35 dB.
  **Adopted by ear** (the user on `reports/brass/tuba2/fable_slurs/listen/`, kept: some slurs
  flutter, "I think this is ok if these were edge cases"): `tuba_player.Release`, `RELEASE`
  (Fable's as left: `FABLE_RELEASE`). **The tongued notes up** (TUBA_PLAN.md "The tongued C4"):
  the release on them at every dynamic where the note has room over its tension (a gate of 60 c
  over velocity 0.6: the arpeggio's D3 at f went a partial up with it), the soft ones whose slot
  has a narrow floor (`Follow.floor` under 100 c) arriving 60 c over their tension while the
  breath builds (the horn's slur arrival made a tongued note's; the tongued C4 after B flat 3
  stayed on the 8th partial one take in two); all design: optimized on the screen's lines.
  Left: D4 after C4 tongued at p, C4 at pp. The phrase set `reports/brass/tuba2/t7/listen/`
  (`_player`; TinySOL's tubist on the same notes in `t7/reference/`) **awaits the ear**.
  **T8 hit stop point 1 (2026-12-17, TUBA_PLAN.md "T8", `scripts/brass/tuba_low.py`):** the
  fundamental of F sharp 1-D2 on valves is 6-15 dB over TU Berlin's calibrated tubist in sound
  power (Iowa's recordings carry 9-14 dB less fundamental than sound power: TU Berlin is the
  measure), made between the cup and the air on valved tubes the BE994's measurement never
  covered; the lip's mass by the note (`tuba_horn.mass_track(mass_x=)`, `tuba_player.mass_x_track`,
  `tuba_dynamics.py`'s `config/brass/tuba_mass.json`, absent: inert) moves it 3-6 dB only.
  Handoff with a paste-ready prompt: docs/fable/HANDOFF_TUBA_LOW.md (the user's call). The
  pedal B flat 0 plays on today's lip (no reference; not in the player).
- **Violin** (`tutti/strings/violin/`): judged complete enough; a last pass later
  (docs/strings/VIOLIN_HANDOFF.md). Session 25 (2026-12-09) carried over the cello's articulations
  and refitted each to the Philharmonia violinist: col legno battuto (the real bow, the body's
  vertical answer at McLennan's 150 kN/m), tratto (with the stick's grain), snap pizzicato (a
  fingerboard contact), the harmonic glissando, the notated glissando's own time, and
  `mvib` from violinists. Open: the battuto ring decays fast and clicks, the snap rings bright
  (VIOLIN_PLAN.md "Articulations, the cello's pass carried over").
  Tchaikovsky's concerto (2026-12-09, `scripts/strings/violin_tchaikovsky.py`, the solo part
  converted from Mutopia by `scripts/scores/ly_relative.py`): the Canzonetta, the finale's bagpipe
  episode, the first theme (reports/strings/violin/tchaikovsky/); dots too short for the
  staccato's stop are played détaché (by ear), the timing rules read rests, the timing's random
  part is a switch (VIOLIN_PLAN.md "Tchaikovsky's concerto").
  Ensembles (`scripts/strings/violin_ensemble.py`, docs/strings/STRING_SECTION_PLAN.md): first
  takes (Telemann's 4 parts, the Air's violin I at 1 / 4 / 8, Winter's sections) await the ear;
  a take is ~13-16x real time, render only on an idle machine.
  **The four bowed strings in Rust (docs/strings/STRINGS_RUST_PLAN.md SR1-SR7; on main since
  2026-12-12, the branch `strings-rust` merged with `composer`):** the engine as components with the instruments as
  data (`crates/tutti-strings`; the frozen specs `config/strings/*/instrument.json`, re-frozen
  by `python -m tutti.strings.spec --freeze`), the player (`PLAYER = "rust"`, `player.json`;
  an edit to `player.py` or an instrument's wrapper needs the Rust player brought level and
  `player_spec.PORTED_SHA256` updated), the score format (`crates/tutti-score`,
  docs/orchestration/SCORE_FORMAT.md) and the planners with reasons and pins
  (`crates/tutti-plan`: timing, bowing, gestures, vibrato, fingering), each against its Python
  reference. Each bow start and each finger's landing is a gesture (`attack_x`, `landing_x`:
  the rule, a drift of a set degree, a per-note override; docs/strings/GESTURES_PLAN.md).
  Next SR8: a Rust-only render (the lowering to the player's `Request`), the composer app's
  first step.
  **The stopping finger is a body on all four bowed strings (2026-12-11, adopted by ear;
  docs/strings/FINGER_PLAN.md, reports/strings/gestures/finger/pad/README.md):**
  `FINGER_MODEL = "pad"` (`tutti/strings/violin/pad.py`; Rust `crates/tutti-strings/src/pad.rs`,
  in each instrument's spec): a fingertip under the player's force, its pulp, the board under it,
  the grip seating into the instrument's fitted `FINGER`; the strings stretch when pressed on the
  violin and the viola (off on the steel-strung cello and bass: bowed loud they went far sharp,
  open). The bass's extension gate and keys stay clamps beside the fingertips; takes with torsion,
  col legno battuto or snap pizzicato still play the clamp (`FINGER_MODEL` "press": the landing's
  knock would sound there, unheard). A slow finger now muffles, glides and then stops the note; at
  the player's 8 ms it sounds as before. A finger landing on a sounding string seats it where
  it lies; held there, its lift plucked the string below (the user: "very noticable", the
  cello's 1.5 dB under the last note), so the held string returns to its line in 20 ms
  (`pad.PAD_RETURN_S`, design; the tail back at the old finger's level, A / B in
  reports/strings/gestures/landing/lift/; the user: "that works"). The player reads joined notes from
  keys that overlap (the score route's 10 ms): a key up exactly as the next goes down lifts a
  falling note's finger 0.23 s late (two listening scripts did; the lowering must not). A
  landing takes 100 ms at most (`player.FINGER_CLOSE_MAX_S`, the user's ear: slower "falls
  apart"); the landing's time per note is a gesture (`landing_x`:
  the planner's drift, a design spread, and a per-note override; Python and Rust players;
  reports/strings/gestures/landing/ awaits the ear). Costs ~1.5-2.3 x the time per take. Open:
  the pad under battuto and snap, the player giving forces itself (F3).
  **The composer app (built 2026-12-12 in four rounds, merged to main 2026-12-12;
  docs/orchestration/COMPOSER_APP.md "What is built"):** place notes, shape
  the phrase, render, listen. `target/release/tutti-app` then http://127.0.0.1:8377/ (HTML in
  `crates/tutti-app/web/`, no build step, over a std-only local server). The music is
  `crates/tutti-session` (the command line `tutti`): the session with undo, the view with every
  field's provenance, the edit operations, the lowering to the player's `Request` (SR8: the
  notes, the level, slurs, `attack_x`, `landing_x`; `lower::LOWERED` names what a take carries,
  the window marks the rest "not lowered yet"), the take in Rust alone (resampler and -20 LUFS
  ported), and takes cut at rests of 0.5 s into pieces cached by content, so an edit re-renders
  only its piece. Checked on the violin against today's Python path
  (`scripts/strings/composer_check.py`: the request the same, the sound to -152 dB). Neither
  crate is in
  `tutti_engines`' hash. The second round (2026-12-12, COMPOSER_APP.md "The second round"; the
  user's answers: quality before an edit's cost at a cut, seeds differing from Python's are
  fine, dynamics are a line with points): the level is a curve of points in the lane (`\edits`
  lines, `{"op":"level"}`) that the player follows inside notes (`lower::Dynamic`); the lowering
  carries the articulations, strokes, plucks, the wood, contact, tremolo, trills, chords,
  harmonics, string pins, bow directions and the mute (mute and tratto are whole-take settings:
  mixed passages are played each way and spliced); a cut stands only where the piece's measured
  ring has died (`render::ring_s`). A fill bug fixed on the way (a written dynamic after a level edit played at
  the edit's level). The third round: a note's own vibrato shape (`vib_shape`: `SHARE:X`
  points, the depth against the player's own through the note; the user's ask: start still and
  swell into the vibrato, or the other way; per note, not a lane: a lane was built and taken
  out), set on the note's card (presets and a small graph); a vibrato style's notes go to the
  player as `vibrato_notes`. **The fourth round (2026-12-12, COMPOSER_APP.md "The fourth
  round"): the shape is the player's own input** (`perform(vibrato_shapes=)`, Python and Rust
  bit for bit, `PORTED_SHA256` moved; the blend of two performances, "a post effect hack", is
  deleted), and in the same batch, the user's pick, four more shapes inside a note:
  `vib_rate_shape` (x 0.75-1.35), `bow_place_shape` (-1 sul ponticello to 1 sul tasto),
  `bow_press_shape` (-1 flautando to 1 pressed, the flautando's mirror: design),
  `trem_rate_shape` (x 0.3-1.1); `player/shapes.rs`, `vocab::SHAPES`, the card's "Inside the
  note". With no shape every take is bit for bit what it was; no shape is the player's own
  (`"0:1"` is the depth without the hand's own way in). None of the four new shapes is heard
  yet (`violin_shapes.ly`). A note the player has no place for is named under the take
  (`Take.skipped`; the player unchanged, the user's choice). The take's glue is one module
  (`tutti_strings::take`, the binding's and the session's). An open string has
  no vibrato and that stays (the user); the note's card has a string row (every string that
  reaches the note, the `string` pin), and the session refuses a string that can't reach its
  note (the player played nothing there). **The sound is checked** (2026-12-12,
  COMPOSER_APP.md "The sound checks"): the session's take is the frozen instrument's to -152 dB
  on the five violin sketches and on a plain phrase of the viola, the cello and the bass; three
  faults were in the check itself (`np.interp`'s last bits against the session's arithmetic,
  which a bowed string grows to -40 dB and col legno tratto to another waveform; only notes
  after a rest were judged). A cut piece is another performance: its notes' levels within
  1.7 dB of the whole take's, as another seed moves them. The fourth round's checks: the
  shapes' sketches and the articulation sketches of the viola, the cello and the bass, the
  session's take the frozen instrument's to -152 dB on each. **A take's finger model is the
  whole take's** (`scripts/strings/composer_hgliss.py`): a battuto or a snap anywhere makes
  every finger of the piece the clamp, and a harmonic's light touch is 7 dB louder on the pad;
  that, with each take's own draws on a fragile note, was the harmonic glissando's 12 dB after
  a cut (nothing is carried from earlier notes). The choice is open call 10;
  reports/strings/composer/hgliss/ awaits the ear. Not lowered yet: the fingering planner's
  places and slides, `\glissando`, staccatissimo, fermata, ornaments, the tempo drawn. Open
  calls: COMPOSER_APP.md "Open calls".
- **Voice**: parked by the user (docs/voice/VOICE_PLAN.md).
- **Harp** (`tutti/strings/harp/`, `config/strings/harp/`): the concert pedal harp (a Camac
  replica): coupled strings and body, BEM radiation, a contact-simulated fingertip, the loud
  window; K. 299's entry played with placing and the soft flick
  (`scripts/strings/harp_mozart_k299.py`). The player is parked by the user:
  docs/strings/HARP_PLAYER_PLAN.md (next: fingers and hands, hand damping, pedal changes);
  the tone's open calls in docs/strings/HARP_PLAN.md.
  **The player's drift, the harp in Rust, in the session and the room (2026-12-16, branch
  `harp`; docs/strings/HARP_RUST_PLAN.md "Status"):** the player is `tutti/strings/harp/player.py`
  (`Habits.drift`: onsets, levels, the gestures, sized from Chadefaux's harpists; the drift
  ladder at 0 / 0.5 / 1 in reports/strings/harp/pieces/; **degree 1 is the player's** by the
  user's ear on the room takes, 2026-12-16: "drift 1 sounds better"); the engine and the player in Rust (`crates/tutti-harp`, the bindings
  `tutti_engines.harp_*`, tests/strings/test_harp_rust.py: pieces to round-off, whole takes
  statistically); the frozen data in config/strings/harp/frozen/ (11 MB, kept in git) and
  config/strings/harp/player.json (`python -m tutti.strings.harp.spec --freeze --directions
  --player`). In the session as a `strings` instrument whose player is `harp`
  (`lower_harp.rs`, `harp.rs`, `TUTTI_HARP_HASH`, the style `strings.harp`: levels in dB re mf,
  one pedal setting a part, chords together or rolled; the knob `drift_degree`); nine channels
  from the BEM box (`spec.leans`); its level on Weinzierl's loudest ff note
  (`scripts/rooms/harp_levels.py`); K. 299's entry in the room (`scripts/rooms/k299_entry.py`,
  reports/rooms/k299_entry/, heard). Open: our pp 15-22 dB under a harpist's softest, C1 24 dB
  under G1 at ff (the box at 32.7 Hz).
  **Pedal changes and the Méditation (2026-12-16/17, merged to main; the user on both: "this all
  sounds good to me"):** a pedal moves mid-take (`coupled.PedalAt`, Rust `perform.rs`: the modes
  rebuilt, the letter's strings carried across the disc's grip by `disc_map`, instant and rigid:
  design), the player keeps it 20 ms clear of its letter's fingers, the session plans the changes
  (`lower_harp.rs` `pedal_plan`: one setting where one gives every note, else the fewest pedals
  moved); reports/strings/harp/pedals/. Massenet's Méditation, bars 1-21, solo violin, harp and
  one player a string part in the room (data/scores/massenet/thais/meditation.ly from Fazzi's
  typeset by `scripts/scores/finale_glyphs.py`; `scripts/rooms/meditation.py`,
  reports/rooms/meditation/; 8 pedal changes). The harp's take there 33 x real time, not looked
  into. The fingers and thumb (F0-F1) are parked as a patch (reports/strings/harp/fingers/).
- **Cello** (`tutti/strings/violin/cello.py`, `config/strings/cello/`; merged
  2026-12-09, the `cello` worktree removed): the violin's engine and player through `cello.playing()` (no
  refactor); Mansour's strings, a body from the sources' peaks (the wolf at 175.1 Hz, F3), tuned
  by the bow, radiation fitted to Iowa (5.4 dB rms), W18's bow kept at a distance from the bridge,
  URMP's vibrato, pizzicato fitted to Iowa. The user: the cello "scratchy and bright"; the slip
  counter was blind to it, so the texture is screened against Iowa (`scripts/strings/cello_texture.py`:
  energy between the harmonics, Iowa's under ~1 %). The loud forces were past the thermal bow's
  window (x 0.65 now, the loud bow nearer the bridge: ff 9 -> 0.65 %). Session 5: W03's friction
  law overheated (Galluzzo 2004); its slope carried to 0.1 ("g04", the cello's only), pp's bow at
  72 mm x 0.7 force, W18's place wander: pp 1.27 -> 0.47 %, Helmholtz ff 79 -> 97 %. Session 6:
  the eliminator on (the user's ear; the wolf 0 of 36), the attack's acceleration matched to the
  force (the attacks' octave in Iowa's range); the force following the stop (stopped notes sat at
  the window's top: flattened, flipping), the rosin x 0.25 (all by ear). The engine in Rust
  (`crates/tutti-strings`, `cello.ENGINE = "rust"`, 13x; all four on Rust since STRINGS_RUST_PLAN.md SR5).
  An outside opinion (docs/fable/CELLO_TONE_FABLE.md): the body
  search dropped; the wolf 13 dB and the bridge top 3-4 x off their sources; held notes'
  roughness is the balance (the user confirmed); the Bach's scratch was the bowing. Session 7:
  the cellist's bowing is the default (the bow not slowed at crossings, 72 mm, W18's lean at mf,
  x 1.3 force; the user: "a million times better"), more lean at pp / ff (the tone set's
  Helmholtz 90 / 96 / 97 %). Steer by the pitch held after the start, not the time to Helmholtz
  (it ranked the ear backwards three times). Then physics instead of the approved EQ curve: the
  body fitted to Wofford 2018's two measured cellos, the bowed bridge force checked against his
  measured piezos (right); Iowa is bright at 1.5-3 kHz against the Philharmonia cello and URMP
  (which agree), so the radiation's top is fitted to Philharmonia, Iowa and URMP held out; the open
  C's slow start fixed by Guettler's Z0 / f0 (`cello.ATTACK_STRING`). The user: "a lot better",
  a little muffled: a hole in the body's random high-mode draw at 2 kHz, now draw 10
  (`BODY_UNIT`). The user on draw 10 (2026-12-08): "I think that's it. sounds amazing", a
  stopping point. Next when resumed: the pizzicato (reports/strings/cello/pizz/listen/, unheard;
  the plucks dark above 2.5 kHz), pp's open C, merging (the user's call).
  **Articulations (session 8, 2026-12-08; docs/strings/CELLO_ARTICULATIONS_HANDOFF.md, CELLO_PLAN.md
  "Articulations ..." to "Vibrato").** Done:
  - `philharmonia` takes the instrument (the violin's numbers bit for bit);
  - the baseline;
  - the Philharmonia cellist's references;
  - step 2 fitted in `cello.PROFILE`: tremolo rate and force, `TRILL_RATE` 14, the staccato's stop
    0.15 s with `REST_TURN_ATTACK` (2 -> 14 of 14 notes);
  - martelé is still the violin's (it multiple-slips: known);
  - the open strings ring after a staccato stop (the hair damps nothing: the user's call).

  The tremolo: heard as scratchy, then on a second listen "totally fine": the fitted default
  stays (the turn's force dip `TREMOLO_TURN_DIP` kept as an option, off).

  Vibrato: URMP's cellists' rules (`scripts/strings/cello_vibrato_rules.py`, style "urmp_cellists"),
  the hand held 0.25 s then blooming (`player.VIBRATO_HOLD_S`), on by default, A / B in
  .../vibrato/ab/.

  Steps 3-6 (CELLO_PLAN.md "Double stops ..." to "Pizzicato's refit"):
  - double stops, voices pure to the open string;
  - sul tasto 0.11 m, sul ponticello 6 mm;
  - harmonics speak (the measure's window was the fault);
  - the mute: 2 g at 2.8 kHz, Q 6, fitted through the body by R / (1 + Y Z);
  - the cello's bow at 80 g, spiccato landing at 0.26 m or more (the landing force A / B for the ear);
  - left-hand pizzicato works; the pluck's colour is kept (its 6-8 kHz top needs a fingertip click).

  **Session 9 (2026-12-08; docs/strings/CELLO_ARTICULATIONS_HANDOFF_2.md, CELLO_PLAN.md "The ring"):**
  the free string's long ring was the stop: its absorption fell as omega^2 below ~1.4 kHz, so stopped
  notes' low partials rang 3-7 x too long (`scripts/strings/cello_ring.py`, per partial). The new stop
  (`cello.FINGER` k 5e4 N/m, r 100 kg/s; its pitch shift per note, `stop_correction_m`) puts stopped
  plucks on Iowa's decay; the user: "stop9 sounds proper" (default). Open strings untouched (Iowa
  agrees with them); staccato's tail is the resting bow's. Its costs (C#4 sul C at pp, the scale's
  G-string octaves) are paid by a lean on stopped notes (`cello.STOP_LEAN_*`): x 1.3 everywhere was
  "a bit scratchy" on the scale, so a ramp, x 1.15 low to 1.3 from 5 to 12 semitones up (heard and
  adopted, ring/lean/); the stop's loss ratio as the lean was tried and failed (CELLO_PLAN.md). Iowa's C#4
  sounds unlike ours: no systematic gap (vs Philharmonia within 2-4 dB on h2-h6 over 12 pp notes; Iowa
  +13-21 dB at h5-h6 vs Philharmonia), single notes differ by body. Lesson: a study that switches a module setting in a
  process pool must set it on every job (the first A / B played B on A's stop).
  Then (CELLO_PLAN.md "The fingertip's snap" to "Part 1's remaining marks"):
  - B, the snap: `Pluck.snap` in Python and Rust; 0.93 puts the pizz's 6-8 kHz top on the
    Philharmonia cellist's; A / B in articulations/pizz/ab/, the default 1 until heard.
  - D, col legno: tratto wood mixed with 0.8 of the rosin (`cello.tratto_friction`), fitted to his
    files. Battuto (2026-12-08/09, CELLO_PLAN.md "The bow strikes" to "The body's boom") is the real
    bow striking: the 80 g FE beam (G12 replicated, `struck_bow.py`, `engine.StruckBow`; in Rust since SR3)
    on the string's vertical polarization. The body answers a push down per mode (`Body.bv` / `cv`:
    A0's breathing x 3, the rest solved to Paupy 2025's measured top, the bridge's bounce 2.5 kHz),
    the boom and touch heard and chosen (`CONTACT_SOFTNESS` 0.07). Mars's opening ostinato
    (`cello_holst_mars.py`, from memory) heard "pretty good". Open: the wound strings' rasp (the
    windings ruled out; the wood's grain fits, scratch only), the touch's click.
  - C, ricochet: the 4 a second take was unplayable for a free bounce (now 8); the hair's middle
    0.30 m against the violin's 0.45 m in ricochet/ab/. Sautillé is the spiccato's landing.
  - E: vibrato marks `mvib` / `nvib` (URMP's 90th percentile; his marked files contradict their
    labels), the mute mid-piece (`sord`, rests `"r"`, rendered both ways and spliced), `gliss` (the
    fingering repair now plans the cello's strings), pizz tremolo and glissando, bariolage.
  The user's calls: snap 0.93, the ricochet's hair, the strike's Rust port, a thermal wood term for
  tratto, a press past 1 for a sliding stop (the pizz glissando dies in the slide), snap pizz.
  docs/strings/CELLO_PLAN.md "The body and its radiation".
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
  the onset stays inverse everywhere. H5 not started (nothing holds the pp); the slit's viscous film was
  tried too (B-113: at real viscosity the onset still jumps; B-172: no lag below ~x1000 air's; B-173: a magic
  x1000 squeeze played keeps the onset inverse but darkens the source 10-13 dB above 2 kHz, unheard).
  Combinations (2026-12-09/10, B-174-B-177): no vocal tract reorders the thresholds; test tubes with the
  note's peak first, a strong amplitude governor at the openings, a passive absorber bank at 2-6 f1 (holds
  the note, but strips the mids): the onset still jumps every time. Bisected to ~10 Pa (B-178, 2026-12-10) the
  onset is direct where the octave's peak sits >= 7 dB under the note's (test tubes) and jumps from -4 dB up;
  no bassoon geometry gets there (B-179, the bend included), players play pp in tune (B-180). The pp's tone
  (B-181-B-185): a leaky seal holds the pp's note and level but not its tone; the top is the jet's area edge
  (a low-pass of the area removes most of it, as a lag that detunes); the pumped flow cancels part of it;
  contact softness, a 27 x 31 mesh and a lopsided blade don't round the edge. A real oboe reed's frames
  (X-204) open twisted and lopsided. A twisted pair (`reed_shell.unequal_pair`, B-187) cancels in the slit. The excess vs TinySOL is
  mostly 4-24 kHz (B-186; band files in reports/woodwind/bassoon/soft_seal/listen/bands/ await the ear).
  Open (OPEN A11): what rounds the edge without a lag. The top's hunt (2026-12-10, B-188-B-194, the user's
  order: the top's physical source first, then every note and attack behaving, a roll-off only as a hack): one
  slope from ~1.4 kHz, worst above 4 kHz (+10..+42 dB over TinySOL); the vowel right by ear ("oooo" / "ahhhh");
  a human's sound power as dark as the front microphones; not the slit's viscous drag, the shut time or the
  measured wall loss. Paused for the user: double_reed/NEXT_STEPS.md "2026-12-10" (a fable handoff on what
  limits the top above 4 kHz, a labelled roll-off).
  **The lip that follows the reed (2026-12-10/11, B-195-B-204, the user's idea;
  reports/woodwind/bassoon/lip_follow/README.md, `scripts/woodwind/bassoon_lip_follow.py`, a wrapper, no
  default changed):** the deep reed's lip was a lossless spring glued to the blade; Gazengel 2007's measured
  lip damping as a viscous pad on the blades makes the reed two-rate (V8's verdict overturned). The hunt's ff
  notes were all at Grothe's loose artificial-mouth lip forces (the bare reed's 4-8 kHz excess is 4-13 dB
  smaller at a firm lip). With the damped lip 3 mm behind the tip and the embouchure retrimmed, C2 E2 G2 C3 D3
  play in tune with 4-8 kHz within +8 dB of TinySOL's ff (from +12..+26), and five of five tongued pp notes
  hold; soft-to-medium notes, one run each (lip_follow/listen/). The user (2026-12-11): "definitely the best
  result yet"; the order: more notes sounding, then the ff's mids (1-2 kHz 8-14 dB low on C3, G2, D3):
  docs/woodwind/BASSOON_LIP_HANDOFF.md. The lip's inertia and a lip that lets go are not levers.
  **The second session (2026-12-11, B-205-B-214, the README's "The second session"; one run a point, unheard,
  nothing a default):** every note B♭1-C#4 plays a whole note with the damped lip (0.7-0.9 of the note's pp
  lip force, 3-4 kPa). The lip's force and the damping are not tuning trims; the pitch follows the tube's
  peak (the pull changes by a median 4 c between tubes), so the tube is refitted to the damped lip
  (`scripts/woodwind/bassoon_lip_tune.py`, tubes in lip_follow/tubes/): inside the replica's bounds `lip-r1`
  12 of 20; with Petersen's measured holes freed `lip-s2` (design: optimized) 23 of 28 within 15 c, pp in
  tune, but 6-10 dB darker at 4-8 kHz. The loud end is more breath under a looser lip: D3 meets the ff
  target on the tuned tube, C3 and G2 are 2-3 dB off on one band; pp to loud 8-12 dB (TinySOL 17.3). A#1
  stays 23-30 c flat (the bore's length). Listening: lip_follow/listen_range/ awaits the ear (is the medium
  note a bassoon, `lip-s2`'s loud note against the tuned tube's, the pp). The user's escalation order if
  notes won't behave: a faster engine, then any geometry that still sounds like the samples, per-note reeds
  with interpolation only as a last resort (double_reed/DECISIONS.md). Open (OPEN A12 "After the second
  session"): which freed hole costs the top, D4 up, slurs and phrases (a runtime lip force), the pad in the
  reed itself, reed scraping untried.
  **The loop in Rust (2026-12-11, B-215, the user's call):** `crates/tutti-woodwind/src/shell.rs` through
  `tutti/woodwind/depth/shell_rust.py` steps the reduced reed with the pad and the tube, ~15 x faster (a
  1.5 s point 1.3-1.8 s in batches of 8; a new lip force adds a 12.5 s reed build); `bassoon_lip_follow.py
  --engine rust` is the default, the Python loop the reference (`tests/woodwind/test_shell_rust.py`: round-off
  per step, not bit for bit). **A tongued run is one draw:** round-off decides the start (in the reference
  too), so one stored point in five lands in more than one state; `bassoon_lip_follow.py steady` draws a
  point several times (the listening set's points: 40 of 41 steady), `agree` holds Rust against the stored
  Python rows (79 of 100 steady, all 79 Python's). Next (NEXT_STEPS "after the Rust port", the user's pick):
  the ear, the lip x breath map per note with draws (the dynamics in tune), the loosened tube's lost top,
  the lip's force at run time.
  **The map (2026-12-11, B-216 to B-220, the user: "go ahead with 2 and 3"; the README's "The third
  session", `scripts/woodwind/bassoon_lip_map.py`; three draws a point, unheard, nothing a default):** the
  loosened tube's lost top was the measured holes' shortened chimneys, alone; refitted with them held
  (`bassoon_lip_tune.py --hold-chimneys measured`: `lip-t2`, 17 of 20 at one embouchure a note, 4-8 kHz back)
  and the bell 30 mm shorter for A#1 (`--tier bell`, `bassoon_tuned`'s optional `bell_dl_m`: **`lip-u1`, the
  tube to go on with**). On it every note B♭1-C#4 has an in-tune line from soft to loud over lip force and
  breath: a median 10.4 dB (4.8-17.7; TinySOL 17.3), one law for all notes (breath kPa = 8.4 - 5.8 x the
  lip's share of the note's pp force; the lip sets the level, from C3 up lip and breath both move the pitch
  ~46 c per 0.1 / ~48 c per kPa). The soft end is a pp; the loud end is 7 dB short and 4-8 dB dark of an ff.
  The lip's place is the third dial (a pilot on A#1-B2): the pad 1.5-3 mm further back is louder, in tune and
  as bright as an ff on 8 of 14 notes, but less steady. The describer's "in-between" is not a bassoon fault
  (TinySOL's h1 is 14-23 dB under h2 on F#3-A3). Listening: lip_follow/listen_line/ awaits the ear.
  **The place's dial and the lip at run time (2026-12-11/12, B-221 to B-224, the user: "commit and go ahead
  with 1 and 2"; the README's "The fourth session"; unheard, nothing a default):** the pad's place at 3 to
  7.5 mm on every note, three draws a point (`bassoon_lip_map.py place`): the loud end a median 5.4 dB
  louder in tune with an ff's bands, the range soft to loud a median 9.5 -> 15.8 dB (8.3-21.2; TinySOL
  17.3), 16 of 28 loud ends at 7.5 mm (the grid's end), the in-tune points' steady share 96 % at 3 mm to
  79-89 % further back. One reed build with the lip's height and the pad's place as inputs per step
  (`scripts/woodwind/bassoon_lip_live.py` `LiveReed`, `shell.rs` `Live`, tests in `test_shell_rust.py`)
  plays the other builds' notes (82 of 84 points, a median 0.3 c apart; approximate under 2.5 N; a live
  note costs 4.4 x a built one). On it a swell inside one note holds the note and returns the way it went
  (a median 10.0 dB; 15.7 dB with the place moved inside the note; a straight line in lip force and breath
  is not playable, the path goes through the map's own points), a breath correction from the pitch heard
  brings C3 up within a few cents, and four slurred phrases land every note on its pitch. G3's and G#3's
  loud end is path-dependent (30-90 c flat when slid there). The shorter bell lifts 1.4-2 kHz a median
  4 dB (B-224). Listening: lip_follow/live/listen/ awaits the ear. Next (the user, 2026-12-12:
  docs/woodwind/BASSOON_PHRASE_PLAYER_HANDOFF.md): the ear, a phrase player on the live reed (its cost and the
  loud end's corner first), then vibrato and a player's random fluctuations sized per note from the map's
  slopes (the instrument is sensitive: from C3 up a 2 % breath waver is 4-9 c).
  **The phrase player, the vibrato and the random part (2026-12-12, B-225 to B-237, that handoff's steps
  0-2; the README's "The fifth session", `scripts/woodwind/bassoon_lip_player.py`,
  `scripts/woodwind/bassoon_wobble.py`; unheard, nothing a default, no engine change):** a practised path per
  note (a table over the dynamic in `lip_follow/player/paths_lip-u1.json`: 26 of 28 notes within 15 c
  throughout, a median 15.5 dB; the low notes' pitch lever inside a note is the pad's place); a player that
  reads it, tongued and slurred notes with a dynamic, every note placed (started where it starts cleanly,
  then moved; long notes clean starts only): twelve invented phrases x three draws, 104 notes, one off (D2);
  Bach10's chorale part as written 36 of 36. Real bassoonists measured: a vibrato of 4.1 Hz, 8 c peak to
  trough, from 0.6 s, mostly pitch, and straight notes' unsteadiness per band. The budget per note and
  dynamic measured by ramps (from C3 up a third of the way to losing the note is 3-5 % of the breath or
  0.1 N of lip; the map alone was too sparse). The lip carries the vibrato in the model; below C3 its size
  is practised per note (the reed answers a 4 Hz lip 0.4-5.9 x the register's). The random part: the breath
  and the lip sized to the players' pitch unsteadiness, and (the user's idea) the note's dynamic wandering
  along its in-tune path for the level's (slow band 0.29 -> 0.97 of the players'). With draws no note is
  lost to the vibrato or the random part where its plain control holds (82 of 84 cells). Lessons: a start
  is a draw and depends on the take's later gesture; judge a fluctuation's loss only after the note has
  started; never edit the player script while a multi-stage batch runs (validate on a copy). Open: the low
  notes' slow, patchy starts; G3's two branches, D2's 6 dB; the level's fast shimmer; the player is a
  script. Listening: lip_follow/player/listen/ awaits the ear. **Next (the user, 2026-12-12): the attacks,
  aimed at a measured human player's and no further (docs/woodwind/BASSOON_ATTACK_HANDOFF.md).**
  Since 2026-12-08 the whole double-reed story is in docs/woodwind/double_reed/ (see Conventions).
  Merged to main 2026-12-09 (the `bassoon` branch; `bassoon-passive` and `bassoon-tuning` on 2026-12-10).
  The full range Bb1-D5 is built (A3 up flat).
  The practising player and the reed walk find the pp's level but never its tone. The ff fizz above
  1.4 kHz is note-specific: D3 is +11..+21 dB over the players with every reed build. The passive
  path (2026-12-09, branch `bassoon-passive`, reports/woodwind/bassoon/passive/): no passive variant
  (chimneys, wall) brings the ff within 3 dB. D3's excess is made in the path, but "note-specific" was
  partly our one abeam listener on an unfolded line (±10 dB per band; in sound power every note has the
  fizz). The players fall 4-30 dB above ~1.4 kHz and ours doesn't, even at the mouthpiece. Overnight
  (B-155 to B-161): the variants played closed loop on 23 notes, still no (the chimneys -5.5 dB at 2-4
  kHz only); through our path the players need a source 8-11 dB darker above 1.4 kHz, yet an artificially
  blown one (Ishibashi 1985) isn't darker than ours: a human source unlike an artificial mouth, or the
  path. The deep reed was not reproducible run to run (ARPACK's random start, fixed in `shell_reed.py`).
  Next: docs/woodwind/BASSOON_SOURCE_EDGE_HANDOFF.md (the chimneys' A / B, Grothe's mouthpiece data,
  Brown's IOA papers: the user's calls). The tuning (2026-12-09, branch `bassoon-tuning`,
  reports/woodwind/bassoon/tuning/): the deep reed with chimneys at ff, the tube fitted to played pitch and the
  embouchure trimmed, B♭1-C#4 26 / 28 in tune, 2 close, on the substepped reed (D4-D5 open: the bore; LEDGER
  B-170), moving fingers and slurs, behind
  `main_bassoon(tuned=True)` (off) until the user's ear. The deep reed's audible crackle was its contact
  unresolved at 96 kHz: `ShellReed.substeps` 2 is the default since (LEDGER B-169, the user's call); the pp
  re-checked on it is unchanged (B-171: the crackle was not the pp's problem).
- **Viola** (`tutti/strings/viola/`, `config/strings/viola/`; merged 2026-12-10): on Rust since
  docs/strings/STRINGS_RUST_PLAN.md SR5 (the user's call, 2026-12-10; "no Rust" before), the violin's engine (`viola.ENGINE = "rust"`) through `viola.playing()`;
  never edit `tutti/strings/violin/*.py` for it. Maestre 2013's measured body, radiation fitted to
  TinySOL with per-mode area factors (the tone heard "sounds good"). VA6 pizzicato, VA7 every
  articulation against the Philharmonia violist (staccato's attack from rest chosen by ear).
  `viola.PROFILE` starts from `cello.PROFILE`: an unset key is silently the cello's. Re-tune
  (`viola_tuning.py`) after any change to the bow. Listening sets await the ear; next VA8, the
  ensemble (docs/strings/VIOLA_PLAN.md "Status").
- **Double bass** (`tutti/strings/bass/`, `config/strings/bass/`; merged 2026-12-10, session 1
  2026-12-09, docs/strings/BASS_PLAN.md): the violin's engine and the cello's player through
  `bass.playing()`, its own package so the violin's and cello's caches stay put. Spirocore strings
  (stiffness fitted to Iowa's plucks, losses from Iowa's octave-band decays), GBA08's body (2.0 dB
  rms on its mobility), the radiation fitted to Iowa 2001 / 2012 and the Philharmonia bassist. The
  open E's losses and the flat 18 mm hair are design (it double slips at Iowa's loss). A two-point
  loss can make sigma0 negative (the free string grows): `bass.grids` refuses it. Four strings; the
  C extension, the mute and the test pieces are next.
  **The bowed tone (an outside opinion, 11 rounds by ear, 2026-12-09/10;
  docs/fable/BASS_TONE_FABLE.md, reports/strings/bass/fable/README.md).** Nothing in it is a
  default yet: every setting is patched at run time by `scripts/strings/fable_bass_*.py`. The
  user's picks: the rosin's own grip, the bow's sound as a tick made by sliding, the hair carrying
  waves (Q 2), the bow with inertia (`engine.Hand`, 0.6 kg in a hand of 300 N/m), no extra force
  at the bow change, the left hand stopping an open string the bow has left, slurs, dynamics and
  vibrato: `ode11_7` "we should adopt it" (2026-12-10). In the engine, Python and Rust, off unless asked for:
  `engine.Bounce` (the second polarization under the bow), `engine.Hand`. Open: the low strings'
  start (ours settles in ~15 periods of several slips a period, the bassist's from the first; no
  bow gesture, damping or friction law fixes it: rounds 8-9), F#2 6 dB over its neighbours.
  **Articulations, the first pass (2026-12-10; BASS_PLAN.md "Articulations, step 1-2" to "Gaps
  heard by the user"):** every articulation fitted against the Philharmonia bassist
  (`scripts/strings/bass_articulations.py`; listening in reports/strings/bass/articulations/listen/).
  The low strings' slow start limits the short strokes (per-string starts accepted). The user's
  gaps, parked for their ideas: natural harmonics, spiccato sounds plucked, pizz too dark, no
  fingerboard slap in the snap; battuto dies too fast (the bass's own 136 g struck bow adopted).
  Double stops needed a fix in `player.damp_open` (chords). The C extension built (`bass.EXTENSION`,
  on since heard: a 1.3355 m E string, a gate and keys as contacts; C1 speaks in 0.2-0.85 s, his
  0.1). Open: our ordinary vibrato twice his swing; battuto sounds gentle at any force (parked
  until Holst's Mars).
- **The bowed strings' directivity** (2026-12-14, merged to main, the worktree removed;
  docs/strings/VIOLIN_DIRECTIVITY_PLAN.md, docs/strings/DIRECTIVITY_HANDOFF.md):
  - What it is: a lean per body mode, so the sound differs from the front, the sides and behind.
    Four channels W X Y Z, or nine at second order (SO3, `body.leans2`; **nine in every room
    render since SO4**, `tutti render --order 1` the four); toward the top it is today's sound
    exactly.
  - Fits: the violin's to Weinreich / Bissinger; the viola's, cello's and bass's to TU Berlin's
    played D (`tutti/strings/directivity_kinds.py`).
  - Takes keep their bridge force (`scripts/strings/violin_directivity_take.py`); four violins
    in `violin_directivity_section.py`.
  - In Rust as four output rows of the body's step, behind the take's `directions` switch.
  - The ear: the violin's spaced pair "sounds good"; the other sets "pretty good" (subtle, but
    useful for each instrument's own sound in a room). Second order is judged on a section in
    a room.
  - **On for a room's render, off while composing** (2026-12-14, the user: "switched on during
    the room render ... While you're actually composing in the app, I think directivity should
    be off just to save compute"; the instruments' directions to be set in the app's room
    window, not built): `tutti_session::render::render(.., directions)` is false from the
    composer app and true from `tutti render --channels WXYZ.wav` (48 kHz, Pa at 1 m;
    `tutti_strings::take::play_toward`). The sound toward the top is bit for bit the same
    either way, so a piece keeps one cache key: composed without its channels, it is played
    once more for them when a room asks. The Python route's `directions=False` is unchanged.
- **The bowed strings' bowing** (a study 2026-12-14, then adopted by ear and built 2026-12-14/15,
  Python and Rust; docs/strings/BOWING_RANGE_PLAN.md "Adopted"; scripts `scripts/strings/bow_*.py`,
  data and listening files in reports/strings/bowing/; on main since 2026-12-15, the branch
  `strings-bowing`):
  - **The soft steps are in every instrument's map** (the user: "the soft variants are good, we
    should slot all of them in, even if the lowest are just used for interesting effects"; the
    softest notes' pitch drift of 15-30 c "is fine ... if it becomes a problem we can revisit"):
    `player.DYNAMICS_SOFT` (each instrument's `PROFILE`), steps as factors on pp's bowing (a
    slower, lighter bow toward and over the fingerboard's end): ppp at velocity 0.12 and a
    softest step, pppp, at 0.05 (the style's levels), 11-15 dB under pp. A start from rest under
    pp leans (`SOFT_LEAN_EASE_S`). Inside pp to ff every take is bit for bit what it was.
  - **fff on the viola and the cello** (`DYNAMICS_LOUD`, + 3.5 and + 1.9 dB over ff; "fff+ is too
    much": not built); the violin's and the bass's fff are the map carried on, as before. More
    force only adds roughness.
  - A tilted bow (`Controls.bow_contact`) is no lever in the model; the bow's inertia on the
    cello (`engine.Hand`) nothing systematic.
  - **A start's weight, `start_x`** (a note's field beside `attack_x`; `perform(starts=)`,
    `Request.starts`, the vocabulary, the manifests, the lowering): the start-from-rest force
    over the note's. It replaces the string's own start and the soft lean, and frees the note's
    `attack_x` from `ATTACK_X_RANGE`. The lean per string adds to it on the lower strings.
  - **The rehearsal is a pass the composer asks for, never always on** (the user: "I do like
    rehearsal", but "a thing we turn on conditionally in the composer app when we need to clean
    up a passage"): `tutti rehearse`, the window's "rehearse starts"
    (`crates/tutti-session/src/rehearse.rs`, `config/strings/rehearse.json`). Each start from
    rest is tried with the player's own and 4-5 gestures in whole takes of its piece, the
    string's slips are read, and the cleanest is written on the note as `start_x` and
    `attack_x` (one undo step), so it is paid once. Test phrases
    (`data/scores/sketches/{cello,bass}_starts.ly`): the bass's starts 190 -> 102 ms of
    slipping (median; worst 2362 -> 244), the cello's worst 174 -> 90 with the median unmoved
    (a start depends on the note before: the take with every kept gesture is played once more
    and measured). Unheard in the window. **The cheaper way is a plan, nothing built:
    docs/strings/START_FORK_PLAN.md** (the engine's state copied at each start, each gesture
    tried there; steps F0-F4, F0 cheap checks with no engine change). Its weak point: a
    thermal bow's kernel is the table's row at the whole take's median bow speed, which a
    pinned start moves (the cello: one pinned note in nine changed the row;
    `scripts/strings/bow_pin_reach.py`). Whether to build it is the user's call.
  - Each batch re-imports its script: never edit a `bow_*.py` a running batch uses. The
    study's scripts still rewrite the controls after `perform` (they reproduce its stored
    results); `bow_range_listen.py map` plays the adopted map.
- **The room** (2026-12-14; on main since the same day, merged from the branches `room` and
  `room-speed`, not pushed; the worktree `Tutti-room` removed, its listening files and the
  speed study's data copied to the main folder; docs/rooms/ROOM_PLAN.md):
  - The engine is VST Experiments' (`tutti/rooms/`, `crates/roomsim/` with its Python module
    `roomsim`): image sources with directions, a diffuse tail of shared plane waves, edge
    diffraction, a wave solver (off). The same scene was bit for bit in both repositories
    at the port; since 2026-12-14 the diffuse tail runs in Rust, so it is VST Experiments'
    to round-off (the user: "I don't really care about bit for bit agreement"), and to the
    bit again with `field.ENGINE = "numpy"`.
  - A clean recording (`tutti/rooms/scene.py`): sources placed and turned, ideal first-order
    microphones placed and aimed, prints in pascals. A source with a direction is its four
    channels as an omni and three dipoles in one place (`directivity.Dipole`); turning a player
    turns the signals (`scene.seated`, `scene.facing`, `directivity_kinds.Kind.hold`).
  - The room: `config/rooms/scoring_stage.yaml`, Abbey Road Studio One's box (28.2 x 16.1 x
    12.2 m), its walls solved from the published ~2.2 s; measured in the engine 2.1-2.2 s at
    500 Hz-2 kHz (`tutti/rooms/measures.py`).
  - **The instruments were not on one scale** (the cello's take 10-17 dB over the violins' and
    the viola's): each has one gain to a player's sound power at ff, Weinzierl et al. 2018's
    measured players (JASA 144(3), Table I; the PDF in cache/rooms/sources/; every
    instrument's row in `tutti/rooms/levels.py` `WEINZIERL_2018`;
    `config/rooms/source_levels.json`, `scripts/rooms/strings_levels.py`: violin + 9.4 dB,
    viola + 19.2, cello + 1.5, bass + 5.2). Run the script again after anything that changes
    an instrument's output. **Our pp to ff is 15-17 dB where the players' is 23-35** (anchored
    at ff, our pp is 6-20 dB too loud): each instrument's own question, not corrected. The
    clarinet's since WR5 (`scripts/rooms/wind_levels.py`, + 5.4 dB on the 4.0 mm vent, its range 13 against 33);
    the other winds have no gain yet (their rows are there).
  - The first test: a quartet (`scripts/rooms/quartet.py`, data/scores/sketches/
    quartet_room.ly) -> reports/rooms/quartet/ (README: the files, the numbers). **Awaits the
    ear.**
  - **The big room's field** (`tutti/rooms/field.py`; **adopted by ear, all four switches:
    `tutti.rooms.ensemble.FIELD` is the room a recording is made in**, the user on the
    Serenade: "I like the 4 improvements that the 'detailed' renders use"; `Scene.field`
    itself still defaults to None;
    ROOM_PLAN.md "The big room's field"): four switches on a shoebox, `Field(exact_orders,
    scatter, directions, wide)`: reflections of few bounces exact whenever they arrive, walls
    that scatter (a ray tracer carries what the images don't: each reflection keeps its
    mirrored share), a tail with directions at each microphone, nine octave bands (63 Hz to
    16 kHz). With every switch off the engine is the basic engine, to the bit. Checked: the
    rays' count is the image lattice's in a mirror box (0.03 dB); the scoring stage with its
    walls scattering decays in 2.3 s at 500 Hz-2 kHz (mirrors alone 3.0-3.3 s, published
    ~2.2). The scattering per band is provisional. The quartet a step at a time
    (`quartet.py --ladder` -> reports/rooms/quartet/field/) has no verdict of its own.
    **Made faster (2026-12-14, merged to main from the branch `room-speed`;
    docs/rooms/ROOM_SPEED_HANDOFF.md "The outcome", reports/rooms/speed/README.md):** the
    takes side by side (`ensemble.takes`, `$TUTTI_JOBS`; a take's pieces in threads,
    `tutti_session::render::render_by`): 497 -> 163 s, sample for sample; the field's rays
    and its tail at the microphones in Rust (`crates/roomsim/src/field.rs`, `tail.rs`;
    `field.ENGINE`, "numpy" the reference): the rays to the bit (numpy's draws passed in,
    its order of sums kept), the tail to round-off; the Serenade's detailed room 233 s
    (the handoff's table: about 40 min), every time on a shared machine. The response
    cache's key moved. The old against the new recording (reports/rooms/speed/listen/),
    the user (2026-12-14): "they sound the same, everything is all good". **Then, at the
    user's word, two more (reports/rooms/speed/README.md "The second round"):** the basic
    room's diffuse tail by the same kernel (`roomsim.diffuse_tail`; the numpy loops the
    reference, round-off apart; the Serenade's basic room 161 s shared -> 31.5 s idle),
    and **a take that goes into a room rings out** (`tutti render --ring-out`,
    `lower::Opts::ring_out`, asked by `ensemble.takes`; off while composing): every take
    was cut 1.2 s after its last note, the Serenade's cello 24 dB under its last chord (a
    step at 43.42 s in every recording). The request is not touched: the engine runs on
    with the player held as the request left them (`tutti_session::take::held`) until
    the sound is 60 dB down (14 s at most, design), then 50 ms of fade; the take is the
    old take to the sample up to its old end. **Never lengthen the request for a ring:
    its `seconds` moves the player's draws (another performance).** The Serenade
    regenerated with it (58.7 s; the cello rings 13.3 s), the files heard before kept in
    reports/rooms/serenade/cut_ending/ and steady/cut_ending/: **the new ending awaits the
    ear.** Idle times: takes 107 s, the detailed room 127 s (its tail at the microphones
    112 s, bound by memory: 32-bit or cache-blocked transforms are the lever left, the
    user's call), the six recordings from nothing 339 s. Not built: the field in a
    floor-plan room.
  - **The pair a recording is made with** (`ensemble.PAIR_*`, the user: "the mid room setup
    should be the default"): two omnis 1 m apart, 3.5 m from the players' middle, 3 m up,
    where the direct sound against the room measures halfway between a close pair at 2.2 m
    ("a little too close to the strings") and omnis at 9 m ("a little too far away").
  - **Nine channels a player in a room (SO4, 2026-12-15, adopted by ear: "nine sounds better,
    let's adopt it"):** `ensemble.takes(order=2)` the default (a kept file of the other order is
    played again), `serenade.py` too; the A / B in reports/rooms/serenade/second_order/ (its
    README: nine take ~3 dB off the pair's 250 Hz, mostly the viola; the violins' top more
    through the room; the room x 1.9). The Serenade's recordings made again at nine; the
    first-order ones in reports/rooms/serenade/first_order/ with their takes. **The viola's and
    the cello's Serenade takes moved with f9b7cc0** (the bowing work): only first_order/takes/
    holds the viola and cello heard before.
  - Players in a room share `tutti/rooms/ensemble.py` (a score's parts as takes with
    directions, seats, pairs; `scripts/rooms/takes_screen.py` lists a written note that does
    not sound). **Tchaikovsky's Serenade for Strings, Op. 48, I, bars 1-15, one player a
    part** (`scripts/rooms/serenade.py`, data/scores/tchaikovsky/serenade_strings/opening.ly,
    transcribed from a typeset the user saved; reports/rooms/serenade/): the user
    (2026-12-14, on the room as the engine came): "the serenade sounds pretty amazing"; the
    one ask: the violins' and violas' attacks less abrupt, "swell into these powerful notes a
    little more gradually" (the cellos and the bass fine). On the dry listening set
    (`scripts/strings/attack_swell_listen.py`, reports/strings/gestures/swell/): **"I do
    like 6"** (each note's level from mp up to f over 0.24 s, the accents off), the piece's
    first note keeping its accent, and "when the theme returns the second time, this part
    should be softer and smoother as well". The Serenade is played by generated edits
    (`scripts/rooms/serenade_edits.py` writes the score's sidecar `opening.edits.ly`, which
    a score reads beside it; the score stays as printed). On the recording with the return
    softer the user took that back ("keep to the original dynamics"; the softer bars are
    later: f at bar 22, mf at 28, pp by 35) and asked for the swell quicker on quicker
    notes, the level breathing ("if each held note is exactly at one dynamic, we should try
    varying that, have the music breath a little more dynamically"), and a pair between
    the main and the far. **On that third recording: "everything sounds good, and I like
    the 4 improvements that the 'detailed' renders use, and I think the mid room setup
    should be the default"**: the recording is `serenade_mid_detailed.wav`
    (`serenade_<pair>_<room>.wav`: `ortf` / `mid` / `far`, `detailed` / `basic` the room as
    the engine came; `steady/` the same without the breath). **Keep every Serenade render
    (the user: "I want to keep those"); never delete a heard listening file without
    asking.** The user on the recordings: "ridiculously good ... I don't think I would be
    able to tell that this wasn't a real orchestra" (five solo players at f / ff; sections
    and pp unheard). Open: "maybe we'll tack on another couple bars" (the score softens from
    bar 22), the breath's bar 8 (the run into the return sits low). Every size of the swell
    and the breath is design; neither is a rule of the player yet (the user's call;
    docs/strings/GESTURES_PLAN.md).
  - A worktree's `cache` and `real instrument samples` are junctions into the main folder:
    remove them (`cmd /c rmdir`) before removing the worktree.
- **French horn** (`tutti/brass/horn*.py`, `config/brass/horn_bore.json`; started 2026-12-14 on
  the branch `french-horn`, merged to main 2026-12-16, the worktree removed; **the listening
  takes of the instrument as merged are `reports/brass/horn/listen/`** (README; the other
  listening folders named below kept only their screens); docs/brass/HORN_PLAN.md, read its
  "Status"): the B flat side of a double horn first, a replica of the one fully measured horn
  (Benoit & Chick 2006: a Paxman 40's bore with its impedance without and with a hand). The
  trumpet's engine, nothing of the trumpet's edited.
  - **The bore**: the published bore is 3.5 % short for its own measured impedance (+68 c); with
    a measured horn mouthpiece as tabulated (`horn.EBNER`, Emmerich 1999 in Wachter 2008) and
    74 mm more tube at the slide, resonances 2-10 are 4.7 c rms from the measured ones. A funnel
    mouthpiece without a real one's long throat cost the top register (the bare horn then held
    E2-D4 only).
  - **The hand** (`horn_hand.py`: the area it blocks along the bell's axis, a rigid ring inside
    the bell's boundary-element solution; a state is its own solution, 11-15 min, cached by the
    blocked area): **normal** on the mean of five measured hands' shifts (within 7 c per
    resonance), **heavy** 13 c rms from a measured player's on the same horn, **stopped** (a
    10 cm seal, a 2 % leak) on Wachter's pattern, with its own chart from its impedance.
  - **The notes** (`scripts/brass/horn_notes.py`): the trumpet's lips at horn players' pressures;
    with the normal hand 35 of 38 notes in tune at mf (E2-D5, mean -0.5 c), tone within a few dB
    of Iowa's mf by band at the listening point (the sound power as one signal: 135 deg in
    front was as dark as Iowa's pp).
  - **The first listening set was heard** (reports/brass/horn/notes/listen/,
    `<phrase>_hand_<out|normal|stopped>.wav`; the Philharmonia hornist beside it in
    .../notes/reference/). The user (2026-12-14): "this is sounding good ... It's promising
    so far"; no hand "is out of tune but I think this is expected"; the normal hand "sounds
    good"; the stopped horn "really does sound bright and muted, but this sounds a little saw
    tooth and artificial", maybe from how even the tone is, "but if you feel some physics here
    is missing, investigate"; the slur "might get fixed when we create a proper player for the
    horn". Those files are heard: kept.
  - **The dynamics: the lips follow the breath** (2026-12-15, `scripts/brass/horn_dynamics.py`
    -> `config/brass/horn.json`, per hand; the trumpet's method): every note E2-F5 has a path
    from soft to loud (38 of 38; D#5-F5 hold only from more breath than the mf law gives). The
    level is sound power; the velocity is pp 0, mf 0.5, ff 1 (mf the model at two players'
    measured mf pressure, pp and ff half of measured players' 27 dB each way, ff no louder
    than their loudest note). As played pp 84.8 dB, mf 97.4, ff 109.2, the loudest note 114.2;
    measured players (Weinzierl 2018) 85, 112, 114: nothing was fitted to those. A cell on
    the steepened bore costs ~24 s on the horn (17 x the linear bore's): the path is 75 min a
    hand on 7 cores, estimate before starting one.
  - **The player** (`tutti/brass/horn_player.py`, `scripts/brass/horn_phrases.py`): the
    trumpet's player given the horn's dynamics for a call (`playing(hand)`, `Follow`; nothing
    of the trumpet's edited), with the horn's own slurs and its random part kept inside the
    horn's slots (all design, set on the 14 lip slurs between open partials at p, mf, f:
    **168 of 168 land with nothing random, 335 of 336 with it; the trumpet's player 147**):
    **down across partials the lips go 100 c under the lower note's tension, stay 20 ms,
    settle** (the first set's slurred call hung on the upper partial); **up, the lips arrive
    where the note has room** (`reach_cents`: past a note whose partial below is close, C5
    from B flat 4; under a note played at its slot's top, D4 from F3; each note's room is in
    the config, `horn_dynamics.room_of`); **the lips' random part** (`in_slot`) never goes
    to the top of a note's slot, stays off a slurred note until it has landed, and is sized
    in pitch (the stopped horn's pitch follows the lips 2-10 x more: a D4 went 56 c flat).
    `glides` rebuilds the trumpet player's rules for which notes the lips glide into: **it
    must stay level with `trumpet_player.controls`** (a test holds it against the player's
    own ramps). `PLAIN` is the player with nothing random (studies); every note held at
    pp-ff through it: the level within 0.3 dB of its target, pitch 8-9 c rms, mf-ff clean.
  - **The second listening set awaits the ear** (`reports/brass/horn/player/listen/`, HORN_PLAN.md
    "The second listening set": the normal hand's phrases through the player; the stopped
    horn even against the player and with the leak's loss, `_leak`). They are the first
    lips' takes (the trumpet's lip): not to be written over.
  - **The stopped tone, investigated** (HORN_PLAN.md "The stopped horn's tone"): its top is
    the steepened wave's upper harmonics let through by the leak, which is the measured
    mechanism (Ebihara & Yoshikawa 2013: harmonics past 10 kHz from nonlinear propagation).
    One piece was missing: the leak's own viscous loss (`tutti/brass/horn_leak.py`,
    `Hand.gap_m`; a 0.5 mm gap takes the 2.7 kHz formant down 4-7 dB to where their
    measured stopped note has it, the playing unchanged). A switch until heard.
  - **The horn's lips are its own since 2026-12-15** (`horn_lab.LIP_DEFAULT` "horn",
    `config/brass/horn_horn.json`, `horn_slurs_horn.json`; HORN_PLAN.md "The horn's lips",
    `scripts/brass/horn_lips.py`). The user on `reports/brass/horn/lips/listen/` (heard:
    kept): "the trumpet one sounds a little thinner, and the other one sounds a little
    rounder and fuller. I like the non trumpet one in it's general sound", then: "the stopped
    goes flat as the scale ascends, and that's about it actualy. The other ones are pretty
    well behaved. If we can fix the stopped version a bit, that should be fine, and we can
    adopt that lip". The lip: the channel 3.5 mm for the trumpet's 2 (design: optimized on a
    sweep of every lip value; no hornist's lip measurement found), its own slide (15.4 mm).
    **Lips go by name** (`horn_lab.LIPS`, `--lip NAME` or `$TUTTI_HORN_LIP`): the trumpet's
    lip, the horn's first, is `--lip trumpet`; its files have no lip in their names
    (`horn.json`, `player/listen/`: unheard as a set, never written over: a take with the
    horn's lips carries `_lips_horn`), and every study of it asks for it by name. With the
    horn's lip: the soft upper-middle register is clear (unsteady notes at pp / p 7 / 10 ->
    2 / 0), no note off pitch at any dynamic with either hand, slurs 168 of 168 and 335 of
    336. What it took: **an edge margin on the path** (`horn_dynamics.py path --guard
    0.025`: a row keeps 0.025 of tension from its slot's edges where the pitch allows, the
    pass repeated until every row knows both sides; F sharp 2 cracked 0.02 under an edge),
    **practised lip slurs** (the lip holds a partial to 1.5 x its frequency, the trumpet's
    1.3: per pair of partials and dynamic a breath dip and an arrival found by
    `horn_phrases.py practise | table`), **a floor under the player's random part**
    (`Follow.floor`), and **the stopped horn's fingerings chosen by playing**
    (`scripts/brass/horn_chart.py`). **Its cost: a weak second oscillation when loud** (side
    lines on the neighbouring partial; the sound between the harmonics 6-8 dB over the
    trumpet's lip and over Iowa's hornist with the normal hand); the stopped horn magnifies
    it (6 notes at f and 6 at ff unsteady, the loud end 2.8 dB lower). No Rust port was
    needed. If the loud stopped horn is heard as a fault, a 3 mm lip (`t30`) is next.
  - **The stopped line** (2026-12-15, HORN_PLAN.md "The stopped line"; the set
    `reports/brass/horn/lips/stopped/listen/`, `_before` the take heard against `_fixed`:
    unheard, and replaced for the ear by the F side's set below). Stopped, these lips play 25-90 c under a resonance, so a note is in
    tune where a resonance lies 35-75 c over it. The fix: the chart's pick scores what the
    path will play (the margin kept; `horn_chart.place_cents`: F4 to 2-3, four more notes),
    and the slot's edge is looked for finely where the margin costs pitch (`path --refine`,
    the stopped hand only; an edge counts half a grid step inside the first failing cell).
    The call's F4 -31 -> +3 c, B flat 3 -16 -> -13, the check's pitch 12 -> 10 c rms, no
    note off. **Not fixed: the stopped D4, 22-33 c flat with either lip** (single notes to
    -52 c with the player's random part), D sharp 4 and G sharp 3 13-26 c: the B flat side
    has no stopped resonance where they need one (the F side, next). A changed stopped
    fingering needs that note's cells set aside (`dynamics/cells_<hand>_horn.json` is keyed
    by note, not by fingering). The normal hand's path is not refitted: its heard takes
    reproduce to the sample.
  - **The F side, for the stopped horn** (2026-12-15, the user: "ya, we can the f side
    now"; HORN_PLAN.md "The F side"). The double horn is four more valves in the same tube
    (`horn.Geometry.f_loops_m`, `horn.F_LOOPS_M`: the thumb's loop and each valve's extra F
    loop; "F12" = `horn.f_side((1, 2))`; provisional: model knowledge, the loops design:
    optimized as a maker cuts the slides); the bell and its solutions are the B flat side's.
    Against Dell 2010's measured Yamaha 668 the interval between the two sides is 17 c rms
    off about a 13 c offset (its F slide's setting). **The horn's lips play it, the stopped
    hand first and the normal hand since 2026-12-16** (`horn_lab.DOUBLE`, `geo_for`; a
    hand's config carries `f_loops_m` and the player builds that horn): a valve left up
    changes the tube by a part in 1e4, so the trumpet's lip's fits stay on the three-valve
    horn and reproduce. The stopped chart is chosen by
    playing on both sides (`horn_chart.py play | pick`, 23 545 linear trials, 51 min; then
    `loud`: a note whose path misses a breath has its four best fingerings tried on the
    steepened bore at f and ff: B4, D5, E5; **the B flat side's chart had F sharp 4, D5 and
    D sharp 5 ending at mf unnoticed**). 17 of 38 stopped notes are on the F side (D4 F1,
    D sharp 4 F2, G sharp 3 F1). Stopped, every note held: **pitch 4.8 / 2.9 / 4.1 / 7.7 /
    8.8 c rms from pp to ff (10-11 before), one note over 20 c at one dynamic (17 before),
    none off; D4 -4, -7, -12, -18, -19 c (-22 to -33)**; the call's D4 as played -8 / -17 c
    (-29 / -39), the melody's worst D4 -30 (-52). What is left when loud is the lips' second
    oscillation (tensions over the path unsteady: D4, E4, G sharp 4, C sharp 5 15-25 c flat
    at f / ff). The set `reports/brass/horn/fside/listen/` (`<phrase>_stopped_bflat`, a copy
    of the stopped line's `_fixed`, against `_stopped_fside`) **was heard: "f side sounds
    good, let's do this 75 min refitting now"** (those 24 files are kept).
    The B flat side's stopped fit is kept as `*_bflat.json` (and
    `dynamics/config_horn_bflat_stopped.json`). A stopped refit from nothing on the double
    horn: grid 26 min, path 48 min, check 11 min (a steepened note 40 s for 24).
  - **The normal hand on the double horn** (2026-12-16, overnight; HORN_PLAN.md "The normal
    hand on the double horn"; `horn_lab.DOUBLE` "horn": stopped and normal). The chart chosen
    by playing on both sides (`notes/chart_normal_horn.json`: 11 notes move, B3 F2, C sharp 4
    F23, D sharp 5 F1; the open horn's flat fifth resonance is no longer played), the path
    refitted (grid 25 min, path 111 min, check 13 min). Every note held: **pitch 4.5 / 3.7 /
    3.5 / 4.6 / 6.5 c rms from pp to ff over 43 notes (10.4-14.0 on the B flat side), none
    off, C4 and D4 in tune (13-32 c flat before)**; over 20 c only D sharp 5 at pp (+25) and
    A2 at ff (-21); sound power pp 83.5, mf 96.6, ff 108.6 dB, the loudest note 114.2. The
    lip slurs re-practised on it (10 open pairs, none on the fifth partial): 120 of 120 with
    nothing random, 240 of 240 with it. **Two player rules found by the first render**
    (`horn_player.Habits`, both on; off they reproduce the takes before 2026-12-16):
    `slur_by_tube` (a slur between two fingerings is judged on the new note's tube: the
    melody's C4 went a partial up on the practised table's row for a lip slur) and
    `lips_floor_played` (the random part's floor is taken at the breath as played: a tongued
    B flat 4 at p fell a partial). The stopped takes with them are within 2 c of the heard
    ones. **The set `reports/brass/horn/fside/normal/listen/` was heard** (48 files, kept:
    ten phrases `_normal_bflat` against `_normal_double`, four `under_e2*_normal_double`;
    the user, 2026-12-16: "double and wide sound good, let's adopt": the double horn is the
    horn for both hands).
    The B flat side's normal fit is kept as `*_bflat.json`. Not done: slurs between the
    sides as their own gesture (the rule above only keeps the table off them).
  - **The notes under E2** (2026-12-16; HORN_PLAN.md "The notes under E2"). **B1 to E flat 2
    always played: they had been read an octave high** (`lip_soft.line_hz` looks from 80 Hz
    up, the trumpet's floor, so a fundamental under it was read on its second harmonic).
    **`horn_lab.measure` is the horn's reading** (under E2 the line near the note is the
    pitch where it is within 15 dB of the cup's strongest; from E2 up it is `lip_soft.measure`
    itself, so stored fits reproduce): every horn script measures through it. On the F side
    (B1 F13, C2 F23, C sharp 2 F12, D2 F1, D sharp 2 F2: **a semitone shorter than a
    hornist's fingerings**, where the second resonance is on the note) all five have a path
    from pp to ff within 1 c, checked by the autocorrelation's period; their breath is the
    law extended a twelfth down (provisional). **The low register's tone is not a
    hornist's, and it is the whole horn under about 160 Hz, not the new notes**: against
    Iowa's and the Philharmonia's hornists (who agree within 4 dB there) ours has 7-16 dB
    too much in every harmonic under 160 Hz (`notes/tone_scan_*.json`). The bell's transfer
    is right (B1's fundamental leaves 23 dB under its fifth harmonic); **the pressure in our
    mouthpiece is close to a sine** (5-7 dB a harmonic, the lips shut 8 % of the cycle).
    **The lever is the flow the lips pass, not how long they stay shut** (three pilots,
    `notes/low_lip_pilot*.json`: 14 dials; the shut share stays 7-10 %). **Two trial lips by
    name** (both the horn's lip with
    the opening 17.5 mm wide, the mouthpiece's rim, for 10 mm, and half the mass; design:
    optimized on the pilots, no hornist's lip measurement found): `--lip low`
    (`horn_low.json`, B1-F2 on a hornist's own fingerings: playable, flat when loud, pitch
    11 / 4 / 10 / 17 / 24 c rms, only 1-3 dB less fundamental) and **`--lip wide`**
    (`horn_wide.json`, B1-B2 on its own played chart, the horn's lip's but for F2 and
    G sharp 2: **pitch 0.7 / 0.6 / 1.7 / 2.8 / 7.4 c rms from pp to ff, none off; sound
    power pp 81.5, mf 95.0, ff 107.8 dB, on the rest of the horn's scale (the horn's lip's
    low notes: mf 80-85); the fundamental at mf 8-19 dB under the strongest harmonic,
    Iowa's 12-19, the horn's lip 1-11**; B1 to C sharp 2 end at 2-2.5 x the mf breath, the
    ten harmonics as a whole nearer Iowa's by under 1 dB). **The three-way set
    `reports/brass/horn/lowlip/listen/` was heard** (28 files, kept: `under_e2*` as
    `_lips_horn` / `_lips_low` / `_lips_wide`, `low_loud` `_lips_horn` / `_lips_wide`):
    "double and wide sound good, let's adopt". The low lip stays a trial by name.
  - **The low register's embouchure, adopted by ear** (2026-12-16; HORN_PLAN.md "The low
    register's embouchure"). With the horn's lips and the normal hand the lips' width and
    mass law go by the note (`horn_lab.embouchure_of`, `lip_for`, `EMBOUCHURES`): **B1 to B2
    the wide lip's (17.5 mm, mass x 0.5), C3 to D sharp 3 in four even steps (16 / 14.5 / 13 /
    11.5 mm, x 0.6-0.9; design), E3 and up the lip's own 10 mm**; the stopped hand keeps one
    width. By the note and not by the lips' tension, so both heard fits are played as heard:
    B1-B2 are the wide lip's chart, cells and path moved into the horn's lips' files (the
    heard `lowlip/listen/` takes reproduce to the sample), E3 and up the one-width fit's rows
    value for value; only C3 to D sharp 3 were fitted (grid 5 min, path 14 min). A config row
    carries its `"embouchure": [width_m, mu_hz]`. **A line that crosses the join is played
    with the two values per sample**: an option of the Rust brass loop
    (`BrassInputs.embouchure`, `brass_run(..., embouchure=)`; without it the loop is what it
    was, the trumpet bit for bit), its Python side and reference
    `tutti/brass/horn_embouchure.py` (`lips._run_python` copied, `lips.py` not edited;
    `tests/brass/test_horn_embouchure.py`); the player moves the embouchure with the lips'
    glide into a note, or sets it over 20 ms before a note's breath (`horn_player.embouchure`).
    Every note held: pitch 4.5 / 3.7 / 3.6 / 4.5 / 6.3 c rms from pp to ff over 43 notes,
    none off; sound power pp 86.4, mf 99.6, ff 111.3 dB (players 85, 112); the low notes at
    mf 89-100 dB where they were 80-92, falling evenly into E3. **The low end's excess over
    the two hornists' under 160 Hz: 9-16 dB -> 2-7 dB.** The one-width fit is kept as
    `*_narrow.json` beside each file. **Two slur rules came with it** (`horn_player.Habits`,
    both on; off they reproduce the takes before): `slur_down_under` (a slur down by the
    valves onto a lower-numbered partial takes the lips under the note: slurred descents
    from F sharp 3 or G3 into F3 hung 330-400 c over, and on down, on the one-width fit too;
    57 of 57 land, 30 before) and `slur_table_near_cents` (the practised table only where
    the old note is within 100 c of the new tube's partial: F2 to F3 was played by the row
    for a fifth). With them 201 of 204 slurred notes land on 34 pairs at p, mf, f; left: F3
    to C4 at p and mf, D4 to A4 at p (above the low register, older than it). **The set
    `reports/brass/horn/lowlip/join/listen/` was heard** (32 files, kept: phrases across the
    join, `_before` the one-width fit against `_adopted`, both with the new slur rules; the
    user, 2026-12-16: "this sounds pretty good. Let's commit this"). The study's scripts:
    `scripts/brass/horn_join/`.
  - Open: the stopped D4 loud (the lips' second oscillation), the low end still 2-7 dB over
    the hornists' under 160 Hz (the narrowing lips give it back by D sharp 3), slurs by the
    valves up over two partials when soft (F3 to C4, D4 to A4), the normal hand's D sharp 5
    13-25 c sharp, E5 and F5 unsteady at p, C2 17 c sharp and unsteady at ff, B1 to C sharp 2
    ending at 2-2.5 x the mf breath, the low notes' fingerings a semitone shorter than a
    hornist's and their breath an extrapolation, the low register's embouchure not tried
    stopped,
    the stopped C3 10-16 c flat at p and mf on its F side fingering, the Habits are a
    trumpeter's, the stopped tone above 5 kHz has no reference, mutes, a hand moving inside
    a note.
  - **Solve a lossy-leak bell on 3 workers at most** (8 took 32 GB and stalled the machine).
  - **Never edit `horn_bell.py` while a bell is being solved or a pool is playing** (its syntax
    tree keys every bell solution).
- **Trombone** (`tutti/brass/trombone*.py`; built 2026-12-17 on the branch `trombone`, merged to
  main the same night; docs/brass/TROMBONE_PLAN.md, read its "Status"): a tenor in B flat from measured
  pieces (Smyth & Scott's slide and tubes via Willemsen 2021, Hélie 2013's bell; the mouthpiece
  provisional). **The slide is stretched cells** (`trombone_slide.py`: a fixed number of cells
  over the slide's air, their masses and volumes tabulated by extension on a 1 cm grid and
  interpolated per sample; an option of the Rust loop, `brass_run(slide=)`, without it the loop
  is what it was): Python and Rust to 1e-9, resonances within 0.22 c of an exact transfer
  matrix at every extension. **The engine's wall loss has no dispersion** (the boundary layer's:
  a bore plays 15-45 c sharp of its drawing; every brass instrument). The bell by the horn's BEM
  (no hand), the lip the horn's at trombonists' measured 13 mm width (Boutin 2015: the cup's
  h2 and the lips' closed share match), every note E2-C5 in tune at mf at the position found by
  playing. The first set was heard (the user, 2026-12-17: **"45 degrees sounds better, and the
  sound is pretty close to a trombone"**: `trombone_lab.POINT` "off_45"). The dynamics' set
  (`.../first/listen_dynamics_steep/`: every note from TU Berlin's trombonist's pp to his ff in
  tune on the steepened bore, `nl` 1; his ff spectra 16 -> 6.7 dB rms) unheard. **2026-12-17,
  the gaps** (TROMBONE_PLAN.md T8-T11, TB3): Braden's measured 88H (his thesis, the user's copy
  in cache/brass/sources/trombone/; `scripts/brass/trombone_braden.py`): **the 5th resonance's
  +34-40 c is the trombone's** (kept), resonance 2 ~43 c sharp (open). **The pedals** B flat 1 to
  G sharp 1 play on their own lip (`LIPS["pedal"]`, 25 mm, the mass rising with the breath;
  checked by the period's autocorrelation: an "in tune" pedal was its octave below), 85-88 to
  102-104 dB (his ff 103, **pp 13-17 dB over his**); G1-E1 speak only softly (a tenor's, Myers).
  **The top**: above F4 a lighter lip mass (x (f / F4)^-1.32, design), G4-C5's softest 0-5 dB
  over his pp, D5-F5 have paths (mf held 3 dB under his ff). **The player**
  (`tutti/brass/trombone_player.py`: the trumpet's player through the horn's adapter, with the
  slide and the embouchure as tracks; `scripts/brass/trombone_play.py`): the slide's
  minimum-jerk moves sized to Ekdahl 2001 and Lisboa 2023, soft-tongued slide legato (joins
  79-84 ms, energy index 0.61-0.65 against Lisboa's trombonists' 98 ms and 0.59), natural slurs,
  practised lip slurs, glissando, the slots' floors bounding the downward gestures, the slide
  missed and put right by ear, the trumpet player's drift; **its set awaits the ear**
  (`reports/brass/trombone/player/listen/`). **TB3**: a moving take's steepening follows the
  slide's cell lengths (Python and Rust). Stuck (a Fable handoff,
  docs/fable/HANDOFF_TROMBONE_ENDS.md): a tongued G4 after F4 at p-mf falls a partial (bistable
  top), the pedals' pp, resonance 2.
  **Fable's answer (docs/fable/TROMBONE_ENDS_FABLE.md), three steps (TROMBONE_PLAN.md T12):**
  - **The top's margin.** Each top row sits inside a window read through the player
    (`trombone_dynamics.py window`, `path --window`; `Follow` reads the seeded `floor_c` /
    `room_c`). 61 of 65 rows placed.
    - The joins with nothing random go from 47 to 71 of 76.
    - Five still miss, and the listening set's two misses stay with the random part.
    - Handoff (one for all three gaps): docs/fable/HANDOFF_TROMBONE_GAPS.md (A the joins, the slur's reach keyed by
      partials; B the soft D5-F5).
    - The fit has a name: `$TUTTI_TROMBONE_FIT` "" is the placed fit, "floor" the one before.
    - **The set `player/listen_margin/` was heard** (the user, 2026-12-17: "I like the
      listen_margin, these sound good to me"). The placed fit stays the default. The fit
      before and `player/listen/` are kept until Fable's answer; removing them is the user's
      call.
  - **The pedals' soft end passes.** pp is on TU Berlin's trombonist's, the loud end unchanged.
  - **The measured 88H as a second bore** (`trombone.GEO_88H`, checked only) fails on
    resonance 8 (27 c under). The same handoff's gap C. A refit on it is about 4 h and
    the user's call.
  **The gaps' answer (docs/fable/TROMBONE_GAPS_FABLE.md, checks in docs/fable/trombone_gaps/;
  nothing adopted, each step the user's call; TROMBONE_PLAN.md "Status"):** C, keep today's bore
  (the 88H's miss is Braden's drawing's own, his models miss it too); B, the soft D5-F5 rows sit in
  a period-doubling band (0.36-0.48 x the mf breath), a fit-only fix; A, one join gesture (R5,
  design) with the lips' draw bound at 30 c lands 76 of 76 joins in every draw, but dips deeper
  (energy index 0.46 against Lisboa's 0.59): for the ear before anything is fitted to it.
  **Steps 1-2 on the user's word (2026-12-17 night, TROMBONE_PLAN.md T13):** gap B fixed. The
  fit rejects split cells; D5-F5's soft rows come from a lip ladder (`steep --scan`); a path
  that crosses a band snaps to a path point (`target_tu` keeps TU Berlin's). One player rule:
  `Follow.breath_pa` plays a level inside a band at the nearer path point. The soft top through
  the player 46 -> 5 of 168 notes off (`trombone_softtop_check.py`). The fit before is
  `$TUTTI_TROMBONE_FIT=margin`. **R5 adopted by ear** (the user on `player/joins_listen/`: "let's
  go with r5"; T14): the joins between partials among D4-A4 to mf are one gesture
  (`Habits.joins_r5`), the lips' draws 30 c inside the slot on the placed rows; the 76 joins
  76 / 76 / 76 / 76, the player's phrases 110 of 110 (`player/listen_r5/`, for the record). Before
  it: `Habits(joins_r5=False, lip_draw_room_placed_cents=10)` on the fit `margin`.
- **Planned, nothing built:**
  the English horn (docs/woodwind/ENGLISH_HORN_PLAN.md), the orchestration suite,
  scores, conducting (docs/orchestration/).

## Commands

```sh
uv sync                                   # Python env + the Rust engines and roomsim (maturin; needs cargo)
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
- Write patch scripts with the Write tool, not Bash heredocs (the shell collapses `\\`, in a
  quoted heredoc too), never `python -c "..."` with backticks, and always `encoding="utf-8"` in
  `read_text` / `write_text`.
- Never edit `crates/` while a Rust batch runs: every job started after the edit raises
  `StaleBuild` (`check_build()`). Rebuild with `uv sync --extra digitize` (a bare `uv sync`
  removes the digitizers).
- Never run `ruff --fix` / `ruff format` on a `$VAR` file list set after a step that can fail.
  Empty means the whole repo.
- **The woodwinds' instrument freeze is the other way round:** `python -m tutti.woodwind.spec --freeze`
  and `tests/woodwind/test_winds_rust.py` unpinned (frozen unpinned, it reads stale under the pin).
- **The strings' agreement tests and both freezes need `OPENBLAS_NUM_THREADS=1`**
  (`tests/strings/test_strings_rust_spec.py`, `test_strings_rust_player.py`; `spec --freeze`,
  `player_spec --freeze`): the cello's and the bass's tensions and the struck bow's modes come out
  of solves whose last bits move with the thread count. Without the pin 29 cases fail as "stale".
- **The harp's agreement tests need `OPENBLAS_NUM_THREADS=2`** (`tests/strings/test_harp_rust.py`,
  as its frozen body was made, and as the harp's compared renders are): on one thread or all of
  them the Python reference's body modes differ above 2.5 kHz and four cases fail at ~1e-5.
- Pin BLAS to one thread (`OPENBLAS_NUM_THREADS=1`) when another job saturates the cores. Not for
  `tests/woodwind/test_shell_rust.py`: its tolerance is round-off (1e-9) and two cases miss it by 10 %
  on one thread (the Python reference's sums change).
