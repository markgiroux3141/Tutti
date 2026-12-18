# Docs

Plans carry their own "Status" sections, newest last; read the plan's status before its body.
Handoffs are briefs for the next session (or for Claude Fable in `fable/`). The findings files
are Fable's answers.

- [ARCHITECTURE.md](ARCHITECTURE.md): layout, families, the Python-to-Rust path.

## Woodwind

- [WOODWIND_PLAN.md](woodwind/WOODWIND_PLAN.md): the chalumeau, clarinet and oboe, played by
  their fingers; the reeds' engine, loudness, dynamics, the phrase bench, listening tools.
- [CLARINET_DEPTH_PLAN.md](woodwind/CLARINET_DEPTH_PLAN.md) (+
  [handoff](woodwind/CLARINET_DEPTH_HANDOFF.md)): the clarinet taken apart and put back
  together (D0-D8).
- [CLARINET_MEASUREMENTS_PLAN.md](woodwind/CLARINET_MEASUREMENTS_PLAN.md): measuring the user's
  own clarinet and mouth at home (CM0-CM17).
- [OBOE_DEPTH_PLAN.md](woodwind/OBOE_DEPTH_PLAN.md): the oboe by the same ladder; its handoffs
  `OBOE_*_HANDOFF.md` record each step (reed physics, radiation, source, lips, contact sweep);
  the open question, why real oboes are darker, is with Fable
  ([HANDOFF_OBOE_DARKNESS.md](fable/HANDOFF_OBOE_DARKNESS.md),
  [findings](fable/OBOE_DARKNESS_FINDINGS.md)).
- [OBOE_REED_RESPONSE_PLAN.md](woodwind/OBOE_REED_RESPONSE_PLAN.md): the real reed's measured response
  as the target (R0-R2, every option negative).
- [OBOE_DYNAMICS_PLAN.md](woodwind/OBOE_DYNAMICS_PLAN.md): the lip law (the dynamic as the reed's
  opening under the lips, the default), K. 314's phrasing on it, the half-hole at 0.5 mm (D0-D3).
- [OBOE_BRIGHTNESS_PLAN.md](woodwind/OBOE_BRIGHTNESS_PLAN.md): the one flaw left by ear, parked
  (a pinched mf first).
- [OBOE_DEEP_REED_PLAN.md](woodwind/OBOE_DEEP_REED_PLAN.md): the deep reed with a per-note player,
  the oboe since 2026-12-14 (the three plans above are the earlier oboe's); the clarinet's pathway
  by the same method.
- [CLARINET_DEEP_REED_PLAN.md](woodwind/CLARINET_DEEP_REED_PLAN.md) (+
  [handoff](woodwind/CLARINET_DEEP_REED_HANDOFF.md)): the clarinet by that method, branch
  `clarinet-deep-reed`; the deep reed closed by ear; then the break (a practised crossing) and the
  marks as a player module (`clarinet_player.py`), both awaiting the ear.
- [REED_MOUTH_DEEP_PLAN.md](woodwind/REED_MOUTH_DEEP_PLAN.md): a spike, the double reed and the
  mouth simulated in depth (cane shells, the flow through the closing gap, water, lips, mouth).
- [LISTENING_PLAYER_HANDOFF.md](woodwind/LISTENING_PLAYER_HANDOFF.md),
  [\_2](woodwind/LISTENING_PLAYER_HANDOFF_2.md): a player who listens and corrects.
- [DIFFERENTIABLE_TUNING_PLAN.md](woodwind/DIFFERENTIABLE_TUNING_PLAN.md): tuning on regimes
  (harmonic balance), not renders.
- [TONE_HOLE_PLAN.md](woodwind/TONE_HOLE_PLAN.md): each tone hole's own end corrections and
  series mass, and the open holes heard by each other (TH0-TH5, nothing built).
- [FLUTE_PLAN.md](woodwind/FLUTE_PLAN.md): the Pearl PF-661 and its jet, the measured player.
- [BASSOON_PLAN.md](woodwind/BASSOON_PLAN.md): a Heckel-system bassoon on the oboe's engine, with the
  oboe's lessons applied from the start (B0-B7; 2026-12-06: B1 the tube and B2 the reed built).
- [ENGLISH_HORN_PLAN.md](woodwind/ENGLISH_HORN_PLAN.md): the cor anglais from the designed oboe (the bocal,
  the bulb bell, the transposition); what recordings and physics exist (EH0-EH6, nothing built).

## Brass

- [TRUMPET_PLAN.md](brass/TRUMPET_PLAN.md) (+ [handoff](brass/TRUMPET_HANDOFF.md)): the
  trumpet's lips, bell BEM, player and slurs.
- [TRUMPET_LEGATO_PLAN.md](brass/TRUMPET_LEGATO_PLAN.md): the note changes' hole (the tongue's
  seal hides noisy valve changes); valves, fingers and the legato tongue (L0-L6, nothing run).
- [BRASS_PLAN.md](brass/BRASS_PLAN.md): what the brass still lacks (BR0-BR9); the tuba is in
  WOODWIND_PLAN.md's "The tuba".
- [TROMBONE_HORN_PLAN.md](brass/TROMBONE_HORN_PLAN.md): the trombone (the moving slide) and the
  French horn (the hand in the bell) from the trumpet (S0-S4, TB0-TB6, HN0-HN7; the trombone
  not built).
- [HORN_PLAN.md](brass/HORN_PLAN.md): the horn as built (a measured Paxman's double horn, the
  hand in the bell's boundary-element solution, its own lips and player, the low register's
  embouchure; the checks against measured impedances and players).
- [TUBA_PLAYBOOK.md](brass/TUBA_PLAYBOOK.md): the horn's process as stages for the tuba (T0-T9,
  the traps, where to stop and ask), with a paste-ready prompt; nothing built.

## Strings

- [VIOLIN_PLAN.md](strings/VIOLIN_PLAN.md) (+ [handoff](strings/VIOLIN_HANDOFF.md),
  [soft playing](strings/VIOLIN_SOFT_HANDOFF.md)).
- [VIOLIN_BODY_SPREAD_PLAN.md](strings/VIOLIN_BODY_SPREAD_PLAN.md): violin bodies drawn from a
  seed around the measured Stoppani, judged by ear (BS0-BS5, nothing built).
- [VIOLIN_DIRECTIVITY_PLAN.md](strings/VIOLIN_DIRECTIVITY_PLAN.md): the violin heard from every
  side: a direction per body mode, four channels from one take, checked against Weinreich and
  Bissinger (DM0-DM6, nothing built).
- [STRING_SECTION_PLAN.md](strings/STRING_SECTION_PLAN.md): violins in ensemble, several parts
  and sections (first takes rendered, awaiting the ear).
- [BOWED_STRINGS_PLAN.md](strings/BOWED_STRINGS_PLAN.md): viola, cello, bass.
- [STRINGS_DYNAMIC_RANGE_PLAN.md](strings/STRINGS_DYNAMIC_RANGE_PLAN.md): the bowed strings' pp to
  ff range (15-17 dB against players' 23-35): what the record says, why, and options (a
  brainstorm, 2026-12-14; nothing built).
- [BOWING_RANGE_PLAN.md](strings/BOWING_RANGE_PLAN.md): the study after it (2026-12-14): the soft
  end 11-15 dB under pp by a slower, lighter bow toward the fingerboard, the tilted bow (no lever
  in the model), the loud end, the cello's and the bass's starts (Guettler's band, the weighted
  start, a rehearsal pass that reads the string's slips), the bow's inertia. Heard and adopted
  (2026-12-14/15, Python and Rust): ppp and a softest step on all four, fff on the viola and
  the cello, a start's weight per note (`start_x`), and the rehearsal as a pass the composer
  asks for per passage (`tutti rehearse`, the window's "rehearse starts").
- [START_FORK_PLAN.md](strings/START_FORK_PLAN.md): the rehearsal inside one take (a plan,
  2026-12-15, nothing built): the engine's state copied at each start from rest, each gesture
  tried there, the best kept; what it rests on, the thermal kernel's row as its weak point,
  steps F0-F4.
- [STRINGS_RUST_PLAN.md](strings/STRINGS_RUST_PLAN.md): the four bowed strings in Rust, organised by
  component with the instruments as data (SR1-SR8); SR1-SR7, the finger as a body and the
  gestures merged into main 2026-12-12.
- [CELLO_PLAN.md](strings/CELLO_PLAN.md): the cello (CE1-CE6), begun 2026-12-06 in the worktree
  `../Tutti-cello`: strings, body, tuning, the player's profile, radiation fitted to Iowa.
- [HARP_PLAN.md](strings/HARP_PLAN.md): the concert pedal harp (built; merged into main
  2026-12-06).
- [HARP_PLAYER_PLAN.md](strings/HARP_PLAYER_PLAN.md): the harp's player, its playing rules'
  detail work (placing, the soft flick; next: fingers and hands, hand damping, pedal changes,
  expression, ornaments). Parked 2026-12-06.

## Percussion

- [TIMPANI_PLAN.md](percussion/TIMPANI_PLAN.md) (+ [handoff](percussion/TIMPANI_HANDOFF.md)): the timpani, a replica of Fleischer's large
  Kolberg drum (the head, the kettle's air, radiation, the felt mallet), its references and steps
  (TI0-TI8; 2026-12-17: the coupled modes within 19.8 c rms of his measured modes).

## Voice

- [VOICE_PLAN.md](voice/VOICE_PLAN.md): speech and singing (parked 2026-11-30).

## The room

- [ROOM_PLAN.md](rooms/ROOM_PLAN.md): the room the instruments are recorded in (placed
  sources with a direction, placed microphones, the scoring stage, each instrument's level,
  the first test: a quartet), and the ways to make it more real.
  [ROOM_LOOP_PLAN.md](rooms/ROOM_LOOP_PLAN.md): the engine's own record, copied from VST
  Experiments with it; [ROOM_RUST_PORT.md](rooms/ROOM_RUST_PORT.md): its Rust backlog note.
  [ROOM_SPEED_HANDOFF.md](rooms/ROOM_SPEED_HANDOFF.md): the recording made faster (the takes
  side by side, the field's rays and its tail in Rust), done 2026-12-14: its outcome is at the
  top, the times in reports/rooms/speed/README.md.
- [ORCHESTRA_SCALE_PLAN.md](rooms/ORCHESTRA_SCALE_PLAN.md): the room at an orchestra's scale
  (2026-12-16, a plan, nothing built): where the time and memory go for 60 players, what pays
  once, streaming prints, responses by seat, the tail on the GPU (RS0-RS9, the user's D1-D5).
- [SHOWCASE_VIDEO.md](rooms/SHOWCASE_VIDEO.md): the video posted with a piece (the room,
  the seats, the microphones, the waves, the levels, the recording as its sound): how to
  make one, what is measured and what is illustration, what a new piece needs.

## Orchestration

- [ORCHESTRATION_PLAN.md](orchestration/ORCHESTRATION_PLAN.md): scores that say how an
  instrument is played; [mockups](orchestration/mockups/index.html).
- [VIOLIN_COMPOSER.md](orchestration/VIOLIN_COMPOSER.md): the violin composer (places, double
  stops, slides, crossings, techniques per note); [mockups](orchestration/mockups/violin/index.html).
- [COMPOSER_SCOPE.md](orchestration/COMPOSER_SCOPE.md): the same composer for every family (scope only).
- [COMPOSER_APP.md](orchestration/COMPOSER_APP.md): the app to place notes, shape the phrase,
  render and listen: what is built (four rounds, 2026-12-12: `tutti-session`, `tutti-app`,
  the window, the shapes inside a note), what it was checked against, the steps, the decisions
  and the open calls.
  [COMPOSER_APP_HANDOFF.md](orchestration/COMPOSER_APP_HANDOFF.md): the prompt its first build
  session started from.
  [COMPOSER_PLAYER_HANDOFF.md](orchestration/COMPOSER_PLAYER_HANDOFF.md): the fourth round's
  page and prompt (a note's vibrato shape as the player's own input: done and merged).
- [SCORES_PLAN.md](orchestration/SCORES_PLAN.md): scores from MusicXML (`data/scores/`).
- [CONDUCTING_PLAN.md](orchestration/CONDUCTING_PLAN.md): conducting from the webcam.
- [DANSE_ARABE_STRINGS_HANDOFF.md](orchestration/DANSE_ARABE_STRINGS_HANDOFF.md): the Danse
  arabe, bars 1-41, for two violins and two cellos (the drone as cello double stops); arranged,
  not rendered.

## The port

- [port/PORT_MANIFEST.md](port/PORT_MANIFEST.md): what came from VST Experiments, what stayed,
  what was changed by hand.
- [port/ORCHESTRA_REPO_PLAN.md](port/ORCHESTRA_REPO_PLAN.md): the plan for this repo (OS0-OS9),
  including the later import of the room, the mic / preamp chains and the binaural head.

Paths in these docs written as `varimu/...` (that weren't instrument code) refer to
VST Experiments at afe9c421, where the circuits and mics still live (the room engine came
over on 2026-12-14: `varimu/rooms/...` is `tutti/rooms/...`).
