# Bassoon: the attacks, to a human player's and no further (handoff, 2026-12-12)

For a later session on the bassoon. It continues LEDGER B-225 to B-237
([double_reed/LEDGER.md](double_reed/LEDGER.md)); the study is
[reports/woodwind/bassoon/lip_follow/README.md](../../reports/woodwind/bassoon/lip_follow/README.md) ("The
fifth session"); the open items are [double_reed/OPEN.md](double_reed/OPEN.md) A12 ("After the fifth
session").

## The user's order

2026-12-12, during the fifth session, on the model's slow low attacks: "do you think we could remedy our
slow attacks with this instrument and get them sounding a bit more like a real players? This will be
important for certain articulations like staccato". Then: "if there are things that are difficult on a real
bassoon, we wouldn't want to over optimize to the point of making this artificial, but we shold aim for
human performance. Let's write this in to a doc for future work on this instrument."

So: **the target is a human bassoonist's attack, measured, per note and dynamic.** Where a real bassoon is
slow or unreliable (soft attacks in the bottom octave are, by repute: provisional: model knowledge, to be
measured in step 1), ours may be as slow and as unreliable, not better. A start faster or surer than the
players' is a fault of its own.

## Heard: a burst of noise at the start (the user, 2026-12-12)

"When a note starts it almost sounds like a burst of white noise, is this the breath or something?" Which
files were heard is not recorded: ask.

**A reading from the record, not measured on those files:**

- It is not breath: the model's air is noiseless (B-234).
- Between the tongue's release and the note locking (13-33 periods on a low note) the reed shuts at
  irregular times. Each shutting is a sharp edge in the flow, and our source is too bright above 4 kHz
  (OPEN A1 and A11, B-188 to B-194). Edges without a steady period have no pitch: a hiss. Once the motion is
  periodic the same energy is the harmonic top.
- B-188 fits it, on an earlier reed (the leaky seal, before the damped lip): the first 120 ms above 2 kHz
  sat 9-12 dB over the sustain on the poor pp notes (C3, G2, D3; TinySOL's +2..+6), and 3-4 dB on C2 and E2
  (TinySOL's the same).
- A real attack has noise too (the tongue's release, the breath), short and under the tone (provisional:
  model knowledge; step 1 measures it).

So the burst and the slow start may be one fault (the time to lock) heard through another (the top). The
first check costs no simulation: step 1's "the burst".

## What exists (in the model, check scripts only, no default changed)

- The phrase player on the live reed: `scripts/woodwind/bassoon_lip_player.py` (`Player`, `phrase_plan`,
  `hold_plan`, `starts`, `placed`), the practised paths `lip_follow/player/paths_lip-u1.json`, tube
  `lip-u1`, notes B♭1-C#4. The measure of real players: `scripts/woodwind/bassoon_wobble.py`.
- **How a note starts today.** After a rest the breath rises from zero over 30 ms (`bassoon_b3.RISE_S`) and
  the tongue lets go 25 ms in (`double_reed.TONGUE_DELAY_S`, over 4 ms). Inside a phrase the breath stays
  up and the tongue is on the reed for 0.06 s (`TONGUE_GAP_S`, provisional). The embouchure at the start is
  a point of the note's own sustained path: **the placed attack** (`Player.placed`): the nearest dynamic
  where every draw of a direct tongued start was clean (`starts`: 504 takes; within 20 c, speaking within
  0.15 s), held 0.10 s, moved to the asked dynamic in 0.25 s (both x the period's ratio to C3's below C3: to
  0.79 s on A#1). A note shorter than two such attacks may take a nearer start that is only "the right note
  in every draw" (`START_SLOW_COST`, `START_LONG`).

## What is known (B-226, B-230, B-232, B-235)

- **From C3 up starts are good**: 10 notes start clean at every dynamic (C#3-C4 but E3, G3); tongued notes
  speak within 0.11 s in the chorale.
- **Below C3 they are slow and patchy**: a clean start exists only on patches of each note's range; A#1 and
  B1 have none (0.2-0.45 s to speak). A soft low entry: the first note 0.7 s to speak, A#1 in tune on 52-64 %
  of its frames. The model needs 13-33 periods to settle a low note (a period is 17 ms at A#1).
- **A start is a draw.** Round-off decides close calls (B-215), and the take's later gesture changes the
  draw (the live reed's build takes the take's largest press: B-232). Low notes land in the octave in some
  draws (A2 soft: 2 of 6 with the short-note start; A#2 loud: 4 of 4 without the random part, 0 of 3 with
  it). Once started, a note is steady in every draw (B-226).
- **G3 above 0.45 of its range** starts on its other branch (47 c sharp).
- **The model's air is noiseless**: a plain held note has 0.00 c of unsteadiness (B-234); nothing seeds the
  oscillation but the tongue's release.
- Untried: tongued repeats faster than every 0.3 s, accents, staccato as such.

## Candidate causes, none tested yet

1. The start is confined to the sustained path: a point chosen to hold a note in tune, not to speak.
2. The pressure behind the tongue: 30 ms of rise, the tongue off at 25 ms; a player builds the pressure
   first.
3. No breath noise in the flow: a real reed's oscillation is seeded continuously.
4. The pad's damping (Gazengel's lip): it holds the soft notes; its cost on the build-up is unmeasured.
5. The tongue's own motion: its speed, where it touches, how it damps the reed as it leaves.
6. The low register itself (the reed catches the octave first on these fingerings): partly real.
7. For the burst's loudness, not the time to speak: the source's top above 4 kHz (OPEN A1, A11). The damped
   lip at a firm force brought the sustain's 4-8 kHz within +8 dB of TinySOL's ff (B-195 to B-204); what
   the start's embouchure does to the burst is unmeasured.

## The steps

### 1. The target (measure first)

Real attacks from the recordings on disk (`real instrument samples/`: Philharmonia bassoon has 257 notes,
mostly under 1.5 s, with short and staccato ones; TinySOL, Iowa MIS, RWC; Bach10's, PHENICX's and URMP's
passages), with one measure for them and for ours: per note and dynamic the time to speak (to within 30 c
and 10 dB of the note's body, as `judge` reads ours), the pitch's path in the first 0.3 s, the share of
attacks that catch another note first, how the first 50 ms sound (the tongue's noise). By register and
dynamic, with quartiles. **This table is the target, including its slow and its failed attacks.** Check
the measure on synthetic attacks of known length first (the four-period window smooths low notes: B-229's
self-test).

**The burst** (first, analysis of files on disk, no simulation): on the files the user heard and on the
players' attacks of the same notes and dynamics, the stretch before the note speaks: its length, its level
re the note's body, the partials' share of each band (how much of it is pitched), and its bands above 2 kHz
and above 4 kHz re the sustain's (both are B-188's measures, `scripts/woodwind/bassoon_seal_sustain.py`). It
says whether the burst is the unlocked reed (long,
unpitched, top-heavy against the players') or something else (a click at the simulation's start: OPEN A5).
These numbers join the table: every lever below is judged on the burst as well as on the time to speak.

### 2. Cheap levers on the plan (no engine change)

- The breath built behind the tongue (a longer rise before the release, the release later), on first notes
  and after rests.
- **An attack embouchure of its own**: per note a search over lip force, breath and the pad's place (the
  map's rows show where each note lives: `lip_follow/map/lip-u1.json`) for the point that speaks soonest and
  cleanly in every draw, then the move to the sustained point. A breath accent and a looser lip at the start
  are what players describe (provisional: model knowledge; find a source). Stored per note as the paths
  are, design: optimized.
- The tongue's timing (`TONGUE_GAP_S`, the delay, the move's 4 ms).

Each judged on whole short notes with draws (five or more: a start is a draw), against step 1's table,
with today's placed attack as the control.

### 3. Engine levers (Python first, then Rust with tests; `shell_reed.py` and `reed_shell.py` are not edited)

- **Breath noise in the reed's flow**, at a sourced level (turbulence at the slit; the fast shimmer of the
  level, which no dial gives, is the cross-check: B-233, B-234). It should shorten the build-up and make a
  start less of a lottery.
- The tongue as a contact on the blade (its place and damping), if step 2's timing is not enough.
- The pad's damping against the build-up: a measurement, not a change (the damping is Gazengel's).
- Breath noise may shorten the burst as well (a seeded start locks sooner), and it adds the players' own
  short noise under the tone: both are read on step 1's burst numbers, not assumed.
- The top above 4 kHz is OPEN A1's and A11's question, not this handoff's. If the burst stays after the start is as
  quick as the players', a labelled roll-off above 4 kHz is the user's allowed hack (NEXT_STEPS
  "2026-12-10"), on the whole note, not the attack alone.

### 4. Articulations

Staccato (the note's end is the tongue stopping the reed: it works in the phrases), tongued repeats faster
than 0.3 s, accents, a soft low entry; each against the Philharmonia bassoonist's files of that kind, then
a short piece that lives below C3.

## Stopping rule

Stop improving a note's attack when it is inside the players' quartiles for its register and dynamic. Do
not chase what the players do not do: if their soft bottom-octave attacks take 0.2 s or fail in some takes,
that is the target. Report the notes that end up better than the players as well as those worse.

## Rates (measured this session, Rust, 14 jobs)

A 0.8 s start: 504 takes in about 20 minutes. A 3.2 s held note: 8-10 s of wall a take in a batch. A live
note costs about 30 s per 1.5 s on one core. One process per rows file; do not edit the script while a
multi-stage batch runs (validate an edit on a copy).

## Paste-ready prompt

```
Work on the bassoon's attacks. Read docs/woodwind/BASSOON_ATTACK_HANDOFF.md first, then
docs/woodwind/double_reed/ (README, OPEN A12 "After the fifth session", FAMILIES 9 and 12, LEDGER B-225 to
B-237) and reports/woodwind/bassoon/lip_follow/README.md "The fifth session". If I have given a verdict on
lip_follow/player/listen/, record it and let it steer.

The target is a human bassoonist's attack, measured on the recordings on disk, per register and dynamic,
with its slow and failed attacks: where a real bassoon is slow or unreliable ours may be too, not better.
Step 1: measure the real attacks (time to speak, the pitch's first 0.3 s, attacks that catch another note)
with one measure for them and for ours; first of all the burst of noise I heard at the start of our notes
(ask me which files), measured on files on disk against the players'. Step 2: the cheap levers (the breath built behind the tongue, an
attack embouchure of its own per note, the tongue's timing), each with draws against today's placed attack
as the control. Step 3 only if needed: breath noise in the reed's flow at a sourced level, the tongue as a
contact; Python first, then Rust with tests. Step 4: staccato, fast tongued repeats, accents, a soft low
entry, against the Philharmonia bassoonist's files.

Stop on a note when it is inside the players' quartiles. Estimate each batch's time first, change no
defaults, don't edit shell_reed.py or reed_shell.py, write every result into docs/woodwind/double_reed/
(LEDGER from B-238), finish with a listening set at -20 LUFS screened with the describer. Commit only if I
ask.
```
