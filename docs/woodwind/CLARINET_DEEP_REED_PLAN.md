# The clarinet, by the method that replaced the oboe (2026-12-14)

The user (2026-12-14): "We're improving the clarinet by the method that just replaced the oboe (the deep
reed with a per-note practised player)." What is to improve, in the user's words: "the clarinet's response
(I think the current one has a little difficulty with fast attacks), its tone, and its dynamic range, plus
articulations generally. Today's clarinet stays the clarinet until I say a new one sounds better." And: "if
there are directives to improve the instrument and you feel the instrument already meets the requirements,
let me know, and provide listening files as proof."

The brief is [CLARINET_DEEP_REED_HANDOFF.md](CLARINET_DEEP_REED_HANDOFF.md); the method and its lessons are
[OBOE_DEEP_REED_PLAN.md](OBOE_DEEP_REED_PLAN.md) and [double_reed/](double_reed/README.md) (LEDGER O-157 to
O-182, B-195 to B-237). Branch `clarinet-deep-reed`. **Read "Status" first.** The ledger of every experiment
is at the end (C-001 on).

## The rules for this work (the user's)

- Nothing is stacked unheard: a new sound source gets a held-note A / B for the user before anything is built
  on it, and after each step. The oboe's first pass failed that way.
- Every result is counted over several draws (seeds), never one run.
- Every value carries a source (a paper, `web:`, `design:`, `provisional:`).
- Listening files are loudness-matched (-20 LUFS) and screened before the user hears them; an unscreened file
  is named as such.
- The cache-keyed engine files are not edited (`air.py`, `clarinet.py`, `reed_shell.py`, `shell_reed.py`,
  `crates/`), and the oboe's and bassoon's behaviour does not change: the clarinet's variant goes beside
  them, and the existing tests are shown to pass (`tests/woodwind/test_shell_rust.py`, `test_oboe_deep.py`,
  `test_clarinet.py`, `test_clarinet_depth.py`).
- The user's calls, with numbers brought when one comes up: a Rust port, a reed or tube per note or per range,
  replacing today's clarinet, and whether the squeak's player fix, written B4's vent and the breath taper are
  in scope.
- Human performance is the target; better than a player is a fault too.

## The order of work

0. **The baseline and the symptom** (today's clarinet, no new code in the package): the handoff's table
   re-measured; invented phrases that isolate fast tongued attacks, screened; a short listening set, worst
   cases first, for the user to say which files carry the difficulty they hear.
1. **One note by ear, the gate:** a clarinet reed as a shell (one blade on the mouthpiece's curved lay, one
   damped lower lip, the teeth above) on today's tube; one chalumeau and one clarion note held soft / medium /
   loud beside today's clarinet and a recorded player, plus the step 0 phrase that showed the symptom worst.
   If the user does not hear it as better, it stops there.
2. The map with draws per note (lip force x breath, the pad's place the third dial), a line soft to loud.
3. The tube refitted with the tone holes only.
4. The run-time lip and the phrase player (the break first), the step 0 phrases, then K. 622.

## Status

**2026-12-14, after the deep reed closed: the break and the articulations (the user: "ok, we can do the
break and articulations"). The instrument is unchanged; the player's practised crossing and fitted marks
are the rule since the user heard them (C-018).**

- **Adopted (C-018). The user on K. 622 with the marks and the crossing (2026-12-14): "ya, this sounds
  good, let's make these the rule. I would still like to keep the non tongued mozart 2nd movement files
  somewhere though, because those sounded good as well".** The crossing is the player's default
  (`clarinet_player.PLAIN`; `UNPRACTISED` is the player without it, the studies' reference); the K. 622
  script plays the fitted staccato, the fitted non legato and the crossing (`clarinet_mozart_k622.MARKS`,
  on); the no-tongue player's default is the crossing. Every K. 622 take is re-rendered: the 45 printed
  takes 2 415 of 2 415 notes in tune with no audit fault, the nine no-tongue takes 501 of 501 (holes 7),
  the eight wander takes all in tune. **Kept: `reports/woodwind/mozart_k622/adagio_no_tongue/`** (the
  Adagio's bars 1-8 without the tongue, as first heard and with the crossing, dry and plate), and the
  other first-heard no-tongue takes in `.../gentle/first_heard/`. The `_before` / `_today` comparison
  files stay where they were.
- **The user on both listening sets (2026-12-14): "the listen files sound good, do any of these
  articulations apply to our mozart clips? If so we should regenerate so I can hear them".** Done (C-017):
  `reports/woodwind/mozart_k622/marks/listen/`, the six printed passages each `_before` and `_marks` (the
  practised crossing, the fitted staccato on the dots, the fitted non legato on unmarked notes); every note
  in tune both ways, the holes at slurs 12 to 5. Heard: see above.

- **The clarinet has a player module**, `tutti/woodwind/clarinet_player.py` (C-015): a line of notes with
  marks by name (`ten`, `leg`, `nonleg`, `stacc`, `stmo`, `acc`, `sfz`, `fp`, `flz`, `tr`, `breath`,
  `taper`, slurs, a dynamic inside a note, a note's own value for any size) gives the engine's controls. A
  line with no marks and no slur into another register is `clarinet.perform`'s sample for sample (any
  line with no marks is, played by `UNPRACTISED`); no engine file was edited
  (`tests/woodwind/test_clarinet_player.py`). Staccato, staccatissimo, non legato, the tongued slur, the
  trill and the flutter's rate are fitted to the Philharmonia clarinettist; accents, sfz and fp are design
  (no recording on disk); the flutter is half as deep as his. Listening:
  `reports/woodwind/clarinet/articulations/listen/` (10 files, its README).
- **The break (C-013, C-014): both faults are the player's fingers and tongue, not the vents.** The
  practised crossing (the player's default since C-018; off in `clarinet_player.UNPRACTISED`): at a slur
  into another register the fingers start together, the register key is the last control down going up and the first up
  going down (20 ms), between the clarion's vents the right hand lifts first / lands last (15 ms), the
  breath is pushed 15 % through the join, and at a leap down across the break of 9 semitones or more the
  tongue brushes the reed. Up across the break: holes 89 of 105 slurs to 51, the median's lowest point
  -18.6 dB to -11.9 dB (URMP's clarinettists: -7.7 dB at their shallowest tenth, -14.5 at the quarter).
  **Slurs down across the break landed 442 of 900 without it (80 of 300 at mf) and 898 of 900 with it.** K. 622:
  every note in tune with and without (501 of 501, 984 of 984), holes 24 to 7 without the tongue and 12 to
  5 as printed. Listening: `reports/woodwind/clarinet/break/listen/` (8 phrases, each `_today` / `_rule`).
- **The user's calls now:** (1) written B4's vent (`lvre`): G4 to B4 is the one slur the player cannot
  fix (under -12 dB for 164-225 ms on the slur bench; in K. 622's bar 138 without the tongue 63-71 ms on
  one seed of three); (2) the clarion's slow tongued start: a stronger attack does not fix it (C-016),
  what is left is the instrument's (the reed's damping, the vents, a tuned mouth); (3) the wander's second
  set (C-009, re-rendered with the crossing) still awaits the ear.

**Earlier on 2026-12-14: step 0 is done and heard; the K. 622 takes without the tongue were heard ("everything sounds
really good"); the player's wander was heard (the level's "is good", twice it "too chaotic", the timing
"too off beat": halved, C-009, that set awaits the ear). Nothing in the package has changed; no reed has
been built into the package. What is left for the instrument is listed under "What is left" below.
**The quick test of the deep reed (C-010 to C-012, the user's ask) was heard and falsified:
`reports/woodwind/mozart_k622/shell/` (three K. 622 passages, each on today's reed and on a shell reed, the
same take). The user (2026-12-14): "nope.. it's worse. It's buzzy sounding. The original is much better. I
think we don't need deep reed for this instrument." The deep reed's pathway is closed for the clarinet;
steps 1-4 are not to be built. Today's clarinet is the clarinet.** Committed: the handoff only (45e9651). Uncommitted: this plan, the scripts, the results.

- **The quick test (2026-12-14, C-010 to C-012):** a clarinet reed as a shell (one half of the double reed's
  pair, the lay as the mirror plane: no engine change) on today's tube under today's player, fitted to
  Dalmont 2003's measured flow, one embouchure for every note, each note's breath carried over by level. Same
  pitch (1-3 c from today's, no retuning) and dynamic range (within 1-3 dB); tongued attacks about twice as
  fast at f from C5 up but 1.2-2.4 times slower at mf; breath starts 1.3-2 times slower; the hole at the
  break unchanged (it is not the reed's); the tone as far from Iowa at mf (8.8 / 9.0 dB) and further at ff
  (8.6 / 10.7: 10-12 dB over the player above 4 kHz). K. 622: every note in tune on both, one 50 ms dropout
  on the shell reed (the theme's B4), two breath entries in the theme about 200 ms late. Heard: worse,
  "buzzy" (the screen's read of the buzz: the ff 10-12 dB over the player above 4 kHz).

- **The user on the listening set (2026-12-14): "This is sounding pretty good."** No file was named as having
  the difficulty. The ask that followed: Mozart passages, "a quick one from the clarinet concerto played
  lyrically, and the slow intro to the second movement to show soft legato. Try to connect and start the notes
  very gently without tonguing."
- **Those takes (C-005):** `reports/woodwind/mozart_k622/gentle/` (three passages, each without the tongue and
  as printed). Every note in tune on three seeds, no audit fault; the breath starts land on the beat. The
  joins are clean (a median 2 dB dip) except **slurs across the break and wide leaps down in the clarion: a
  hole of 14-31 dB for 30-105 ms**, in the as-printed takes too. It is the clarion's slow start again.

- **The reading** is done, except LEDGER B-201 to B-237 in full (titles read; to be read with
  `TissueReed` / `LiveReed`'s code before step 1).
- **The listening set** is `reports/woodwind/clarinet/deep_reed/step0/listen/` (19 files, its `README.txt`
  carries the screen's read of each; C-004). The question to the user: which files have the difficulty with
  fast attacks that they hear?
- **What the screen found (C-003):** the old "our attacks are faster than players'" was a chalumeau-only
  measure. In the chalumeau and the throat the attack matches the Philharmonia clarinettist's in periods of
  the note (11-13 against his 8-15). **In the clarion it is 4-5 times a player's** (written B4-C6: 46-59
  periods, 63-110 ms, against his 14-29 ms), so staccato repeats there fail a third of the time at 6 a
  second, two thirds at 8 and always at 12, where the chalumeau and the throat hold to 8; written B4 tongued
  is late at every rate (the known lower vent; its fix is the user's call). Full-length tongued notes hold to
  12 a second in every register.
- **Where today's clarinet already meets the player (C-002), the user's ask for proof:** the level's range
  pp to ff is the Iowa clarinettist's in every register (chalumeau 15.5 dB against 15.1, throat 15.3 / 12.3,
  clarion 13.6 / 12.2), and the tone's brightening from pp to ff in 1.5-4 kHz is his (+18.5 dB against
  +19.1). Files 17-19 are the proof. Short of him: nothing above 8 kHz at mf and ff (8-12 dB under), a pp
  about 7 dB too bright at 4-8 kHz, and the low chalumeau's softest note 2-7 dB louder than his.
- **The user's calls that came up:** is written B4's vent in scope (it is the worst single note of the
  bench, and a tube matter, not a reed's); does the ear agree the dynamic range is met.
- **The user on the no-tongue takes (2026-12-14): "So far everything sounds really good."** Then: fix the
  swells' law and re-render (done, C-006: 45 takes, 2 581 of 2 581 notes in tune); the breath is "very
  noticeable", how will it be modelled far away in a room (C-007: our noise between the harmonics is the Iowa
  recording's at mf and 4-5 dB over it at pp; the answer is the room's, with absolute levels and a noise
  floor); what varies now, and takes where "the breath, lip pressure, timing, wandered by human realistic
  values" since a long note is "dead constant" (C-008).
- **The wander takes (C-008):** `reports/woodwind/mozart_k622/human/` (the Adagio at degree 0, 1 twice, 2;
  the quick passage at 1 and 2; the theme at 1). Real clarinettists' held notes move 0.3-0.4 dB and under a
  cent, none with a vibrato; onsets scatter about 7 % of the spacing. The breath and the timing wander by
  those sizes; **the lip cannot**: today's engine has one embouchure a take (a moving lip is an engine input:
  the user's call, or the deep reed's).
- **The user on the wander (2026-12-14):** "the human level is good, double human level is too chaotic. The
  timing is a little too off ... tighten this up a bit while keeping the other drift values"; and "It doesn't
  sound like we need the lip input" (none is built). C-009: the timing at half the measure.
- **Next, only after the ear:** step 1, the shell reed on the curved lay, one chalumeau and one clarion
  note. The clarion's slow start (tongued, and at a slur across the break) is the first thing the new reed
  has to show against today's.

## What is left

Written 2026-12-14 for the user's question: "Is there anything else we had planned for this instrument? Any
work left to do for its different articulations?"

**Faults measured in this work, today's clarinet:**
- The clarion speaks slowly when tongued: attacks 4-5 times a player's (C-003), so staccato there fails
  from 6-8 notes a second. Not the reed's (C-012) and not the tongued attack's strength (C-016): the
  instrument's (the reed's damping, the vents, a tuned mouth), the user's call.
- The slur across the break (a hole of 14-31 dB for 30-105 ms, C-005) and the wide leap down that stays on
  its twelfth: **diagnosed as the player's and answered by the practised crossing** (C-013, C-014),
  heard and the rule since C-018. Left of it: G4 to written B4 (the vent).
- Written B4 is late at every tonguing rate (the designed lower vent; `lvre` is the candidate, the user's
  call).
- The tone's top: 8-12 dB under Iowa above 8 kHz at mf and ff; the pp 7 dB too bright at 4-8 kHz; the low
  chalumeau's softest note 2-7 dB louder than the player's (C-002).
- The top is flat at p (single notes: A5 -16 c, C6 -34 c).
- The phrase bench's E4 squeak (its player fix is the user's call, CLARINET_DEPTH_PLAN.md).

**The articulations: what exists and what does not.**
- Played and screened: slurs, tongued notes (85 % of the spacing), portato (a 37 ms tongue, Pamies-Vila
  2018), staccato (45 % until C-018, the fitted 55 % since), trills and grace notes (the K. 622 script), dynamics inside notes (hairpins, messa
  di voce), the breath's release (taper), and since today the breath's start, the breath's pulse on a repeated
  note and a player's wander.
- **Since C-015 the marks are a player module** (`tutti/woodwind/clarinet_player.py`, `MARKS`): staccato,
  staccatissimo, non legato, the tongued slur, tenuto, accent, sforzando, forte-piano, flutter-tongue,
  trills, the breath's start and taper, by name on a note. Fitted to the Philharmonia clarinettist where he
  has files; accents, sfz and fp are design. Heard ("the listen files sound good"), the rule since C-018.
- Still in scripts: the K. 622 script's own trills, grace notes and portato (its dots, unmarked notes and
  crossings are the player's since C-018), the no-tongue player's phrase starts and repeated-note pulse
  (`clarinet_k622_gentle.py`), the wander (`clarinet_human.py`).
- A trill across the break (written A4 with B4 or C5) spends 41-44 % of its cycle on the upper note for
  the fitted 52 % (39-49 % without the crossing: the upper register is slow to speak); its dips are
  shallower with the crossing (-13 to -18 dB for -17 to -28). Not corrected.
- Short of the recorded player: the flutter's depth (half his; a quarter in the low chalumeau), clarion
  staccato notes (late and short: the slow clarion start).
- Not built: double tonguing; the glissando and the pitch bend (they need the lip the engine does not have,
  or half-holed fingers); vibrato (none of 467 recorded notes has it: not needed for this repertoire); slap
  tongue, subtone, multiphonics.
- The range stops at written C6: no altissimo (a vocal-tract resonance was the candidate,
  WOODWIND_PLAN.md).
- The tongued attacks' click (WOODWIND_PLAN.md "The fingers' clicks") and the breath taper by ear
  (CLARINET_DEPTH_PLAN.md) are still open from before.

**The deep reed is closed for this instrument (the user, 2026-12-14, on C-012's takes: "worse",
"buzzy", "we don't need deep reed for this instrument").** Do not rebuild it unknowingly: the quick test
(C-010 to C-012) had the same pitch and range as today's, a buzz at the top, slower soft starts, and the
break's hole unchanged. What it did not try: a lip and breath practised per note. What it showed about the
open faults: the break's hole and the clarion's slow start are not the reed's, so they are the tube's (the
vents) or the player's (the register key's timing). Step 0's verdict had already changed the case: the dynamic
range is already a player's, the chalumeau's attacks are a player's, and the user hears the instrument as
"really good". What a new reed could still buy is the clarion's start, the pp's tone and the lip (pitch
bends, the glissando). The cheaper first step is to find out whether the clarion's slow start is the reed's
at all (the same notes on the tube with the vent's size and place moved, and the register key's timing): if
it is the vent's, the deep reed is not the fix.

## The ledger

Rows as in the double-reed record: hypothesis, method, result, verdict, why, "retry only if", links.

### C-001 The recorded players' tongued notes (2026-12-14)

- **Question:** what does a clarinettist's tongued note measure, in each register and at speed?
- **Method:** `scripts/woodwind/clarinet_tonguing.py players`. One measure for recordings and renders: the
  upper envelope (running maximum of |x| over two periods of the take's lowest note, then its mean), note
  bounds at the envelope's minima, the rise from 5 to 95 %, the fall between notes, the top band's click.
  The Philharmonia clarinettist's phrase files (staccato, staccatissimo, non legato, about 3 notes a
  second; studio, mp3) and 0.25 s single notes at four dynamics; URMP's clarinet parts (annotated onsets, a
  room).
- **Result:** staccato at mf, the rise is 8-15 periods of the note in every register: written E3 71 ms
  (10.4 periods), A3 57, B3 43, E4 46, F#4 35, B4 29 (12.8), C#5 17 (8.2), F#5 21, G5 14 (9.8), C#6 15.
  Staccatissimo 6-15 periods. The level from note to note varies 0.4-1.3 dB (sd). The fall between notes
  is -26 dB at the bottom to -53 dB at the top. Single notes from silence: forte 60 / 48 / 38 ms
  (chalumeau / throat / clarion), fortissimo 44 / 30 / 25, piano 98 / 72 / 74, pianissimo 109 / 95 / 106.
  URMP's tongued notes at 7-9 a second (66 notes): rise 45 ms, above half level 69 of 137 ms, falling
  -24 dB between; the fastest tongued spacings 0.10-0.12 s.
- **Verdict:** the reference for step 0 and for the gate. A player's attack scales with the note's period.
- **Limits:** the phrase files stop at about 3 notes a second; fast tonguing is URMP's only, in a room.
- **Links:** `reports/woodwind/clarinet/deep_reed/step0/players.json`.

### C-002 Today's clarinet re-measured (2026-12-14)

- **Question:** where does today's clarinet stand against the handoff's table, before anything is built?
- **Method:** `clarinet_tonguing.py baseline`: Pàmies-Vilà 2018's melody (`clarinet_depth.pv`), the notes'
  audit over five dynamics, the tone against Iowa (`clarinet_depth.tone`), the tone's change with the
  dynamic in four bands on 23 notes, the phrase bench (`reed_phrases.py --inst clarinet`).
- **Result:**
  - The melody (chalumeau): portato to steady in 19-22 ms (players 33-48), staccato 24-43 (players 29-38),
    the reed's closing time 81-100 ms (players 53); every note speaks, no audit fault.
  - The audit: 1 note of 165 faulted (written B4 at pp breaks). Mouth pressures pp 2.37 to ff 4.6 kPa.
  - The level: mf - pp 10.7 dB (Iowa 11.2), ff - mf 4.6 (Iowa 2.1). pp to ff by register, ours / Iowa:
    chalumeau 15.5 / 15.1, throat 15.3 / 12.3, clarion 13.6 / 12.2. Iowa's low chalumeau has a softer pp
    (mf - pp 13-18 dB on written F#3-C4 against our 10.8).
  - The tone against Iowa: 5.5 dB (bands) at mf, 6.9 at ff. From pp to ff: 1.5-4 kHz +18.5 dB (Iowa +19.1);
    4-8 kHz +8.6 (Iowa +14.9: our pp is about 7 dB too bright there); 8-16 kHz -7.5 (Iowa +5.4: ours is
    8-12 dB under Iowa above 8 kHz at mf and ff).
  - The phrase bench: 440 ok, 15 late, 1 wrong (446 / 9 / 1 when last run; E4's squeak is still there,
    written B4 re-tongued takes 51-56 ms).
- **Verdict:** the level's range and the main band's change with the dynamic already meet the player. The
  gaps are the top above 8 kHz, the pp's 4-8 kHz, the low chalumeau's softest note, and ff - mf larger than
  Iowa's.
- **Links:** `step0/baseline.json`, `step0/pv/`, `step0/notes_audit/`, `step0/tone/`,
  `reports/woodwind/phrases/clarinet/measures_step0.json`.

### C-003 The tonguing bench: repeated notes and runs at speed (2026-12-14)

- **Hypothesis (the user's):** today's clarinet "has a little difficulty with fast attacks". By the old
  numbers its attacks were faster than players'.
- **Method:** `clarinet_tonguing.py run`, then `table`. Nine notes over the three registers and four runs
  (low scale, through the break, clarion scale, an arpeggio over all three), at 4, 6, 8, 10 and 12 notes a
  second, three articulations (tongued 85 % of the spacing, portato with a 37 ms tongue, staccato 45 %),
  three dynamics, seeds 1-3: 1 755 takes, 22 950 notes. Each note after a take's first is judged on the
  mouthpiece signal and the radiated envelope: late over 50 ms to its pitch, weak 6 dB under the same note
  at 4 a second, lost 20 dB under (the two thresholds are design).
- **Result:** 17 191 ok, 657 late, 0 wrong, 2 875 weak, 472 lost.
  - The attack in periods, staccato at 4 a second, mf: E3 85 ms (12.5 periods), G3 63 (10.9), C4 49 (11.5),
    G4 33 (11.6), A#4 31 (12.9): a player's. **B4 110 ms (49), D5 89 (46), G5 67 (47), C6 63 (59): 4-5
    times a player's.** From key to half level 48-74 ms in the clarion against 14-27 below it.
  - Staccato repeats not ok, all dynamics and seeds, B4 left out, at 4 / 6 / 8 / 10 / 12 a second: the
    clarion 0 / 33 / 67 / 89 / 100 % (of 135-459 notes a rate); the chalumeau 0 / 3 / 11 / 51 / 81 %; the
    throat 0 / 0 / 0 / 19 / 71 %. Portato in the clarion: 113 of 459 at 12 a second, else ok.
  - Written B4 tongued is late at every rate (rise 198 ms at 4 a second).
  - Tongued runs lose 1-3 notes of 48 a rate, all on B4, C5, D5, E5.
  - Full-length tongued repeats off B4 are ok at every rate (3 of 459 off in the clarion at 12).
  - Whether a player's staccato holds its level at 8-12 a second is not measured (the Philharmonia files
    stop at 3 a second): "weak" is against our own note at 4 a second. The comparison with a player is the
    attack's time.
    Its tongued notes at 12 a second fall only -8 dB between (URMP's fall -24 dB in a room): maybe a smear.
  - Clicks are small (1-10 dB in the top band).
- **Verdict:** the difficulty is real and it is the clarion's: its notes start 4-5 times slower than a
  player's, so short notes there never reach their level. The earlier "faster than players'" came from a
  melody that stays in the chalumeau. Whether this is what the user hears is the listening set's question.
- **Why (not established):** the clarion note has to grow on the tube's second resonance with the register
  vent open; nothing here separates the reed's part from the tube's. B4's part is the lower vent.
- **Retry only if:** the player, the vents or the reed change.
- **Links:** `step0/rows.json`, `step0/rows_table.md`, `step0/rows_takes.json`.

### C-004 The first listening set (2026-12-14, awaits the ear)

- **Method:** `clarinet_tonguing.py listen`: 13 bench takes worst first (seed 1, the dry radiated sound),
  three pairs of the Philharmonia clarinettist's staccato then ours on the same note and rate, three pairs
  of Iowa's held pp / mf / ff then ours. Every file at -20 LUFS (checked: -19.9 to -20.1, peaks under 0.9).
  Screened by the bench's measures; the describer does not apply (the notes are too short for it).
- **The files:** 01 D5 staccato, 02 the clarion scale staccato, 03 G5 staccato forte, 04 B4 tongued, 05 G5
  staccato piano, 06 E3 staccato, 07-09 tongued runs, 10-12 tongued repeats and the low scale that screen
  clean, 13 the throat's A#4 as the control, 14-16 the player then ours (G5, B4, E3), 17-19 the dynamics
  (G3, A4, G5).
- **Verdict:** the user's.
- **Links:** `step0/listen/README.txt`.

### C-005 K. 622 without the tongue: breath starts and joined notes (2026-12-14, heard: "everything sounds really good")

- **The ask (the user, after C-004):** Mozart passages on today's clarinet, a quick one played lyrically and
  the Adagio's opening for soft legato, the notes connected and started "very gently without tonguing".
- **Method:** `scripts/woodwind/clarinet_k622_gentle.py` (`probe`, `render`); the instrument untouched, the
  player in the script. The tongue stays off the reed. A phrase (the notes between written rests) is joined by
  the fingers alone, started by the breath (a 0.25 s rise, no overshoot, ahead of the beat by that note's
  measured time to half level) and ended by the breath (Pamies-Vila 2018's technique II). Where a rest is too
  short for that lead, a 0.10 s rise 10 or 20 % over the note's pressure. A repeated note is a 0.10 s dip of
  the breath to 0.93 of the note's softest pressure. All of these sizes are design. Passages: II 1-8,
  I 134-140, I 57-64; seeds 1-3; the as-printed takes beside them. Screened by the pitch check, the audit,
  each start's time and rise, each join's lowest point.
- **Result:**
  - The probe (seven notes over the registers, three seeds): a breath start at p reaches half level 310-590
    ms after the breath starts and rises in 50-205 ms; at mp 260-350 ms and 34-87 ms; every one spoke on its
    note. With 10 % over: 140-340 ms, the level 0.2-2.9 dB over. With 20 %: 120-190 ms, 2.2-5.2 dB over. At pp
    the breath alone takes over 0.6 s. The dip marks a repeated note by 6-9 dB in the clarion (8-15 dB below
    it) and the note is back 150 ms later.
  - The takes: in tune 25 of 25, 105 of 105 and 37 of 37 on each of three seeds; no audit fault. The plain
    breath starts put half level within 65 ms of the beat (one of 21 at 115 ms). The two "quick" starts of
    I 59-60 rise in 45-50 ms and overshoot 1-3 dB.
  - **The joins:** 155 a seed, the median's lowest point 2 dB under the note before. Eight holes a seed,
    the same joins every seed: up from the throat's G4 to B4, C5 and F5 (14-31 dB down for 27-105 ms), the
    Adagio's C6 to D5 (27-28 dB for 100 ms) and A5 to C5 (19-23 dB for 49-59 ms). The as-printed takes have
    the same holes where the part slurs.
- **Verdict:** the user's. By the screen, today's clarinet starts and joins notes by the breath alone
  without losing one; what it cannot do is slur into another register without a gap.
- **Why (not established):** as C-003: the new register's note takes 60-110 ms to grow.
- **Found on the way:** `clarinet_mozart_k622.with_dynamics` evaluates the breath law outside
  `clarinet.air_reed()` (the table read at the chalumeau's 4 kPa in place of the clarinet's 6 kPa): below mf
  a swell from p to mf asks 42 % more pressure on C5 where the clarinet's law asks 20 %. Every earlier K. 622
  take has it; this script reads the law inside `air_reed()`. Not changed.
- **Limits:** no measured clarinettist's breath attack is in hand; the pitch check and the audit don't see
  the holes; the flat top at p (single notes: A5 -16 c, C6 -34 c) is today's clarinet's.
- **Links:** `reports/woodwind/mozart_k622/gentle/README.md`, `screen.json`, `probe.json`, `leads.json`.

### C-006 The K. 622 script's swells on the clarinet's own law (2026-12-14, the user: "yes, we can fix that")

- **The fault:** `clarinet_mozart_k622.with_dynamics` called `dynamics.apply` outside `clarinet.air_reed()`,
  so the law read the chalumeau's 4 kPa where the clarinet's reed is 6 kPa. Below mf (the law's table) a
  swell from p to mf asked 42 % more pressure on C5 where the clarinet's law asks 20 %, and a diminuendo from
  p to velocity 0.06 fell 11 % where the law asks 3 % (under the note's softest breath).
- **Method:** the call moved inside `air_reed()`; every take re-rendered (`clarinet_mozart_k622.py`, the same
  with `--release breath` and with `--release breath --swells`; then the `gentle` set's as-printed takes).
- **Result:** 45 takes, 2 581 of 2 581 notes in tune, 0 of 45 with an audit fault (before: 1 181 of 1 181 on
  the 25 takes then stored). The `AB_*` files and the `*_before` pictures predate it.
- **Verdict:** fixed; the ear has not heard the new takes. The swells below mf are smaller than in the takes
  heard before.
- **Still there:** `reed_phrases.py`'s swell phrases call the law the same way (line 310). Not changed: its
  stored baseline (440 ok / 15 late / 1 wrong) is on that reading.
- **Links:** `reports/woodwind/mozart_k622/`, `logs/rerender_*.log`, `logs/check_before_fix.json`.

### C-007 The breath's noise against a recorded player's (2026-12-14)

- **The user:** "the breath is very noticeable ... eventually this instrument would be put into a virtual room
  ... and recorded far away, the sound of the clarinet would carry, but the breath would be much quieter, how
  would we model this?"
- **Method:** `clarinet_human.py breath`: the noise between the harmonics (the median density of the bins more
  than a quarter of f0 from every harmonic, times the band's width) re the note, on the Iowa clarinettist's 32
  notes at pp, mf, ff (anechoic) and on today's clarinet's same notes at 1 m.
- **Result (the four bands 0.5-16 kHz together, dB re the note):** Iowa pp -37.2, mf -40.1, ff -37.9; ours pp
  -33.5, p -36.9, mf -39.8, ff -40.1. By band ours is 4-5 dB over Iowa's at pp below 8 kHz, level with it at
  mf, and 3-12 dB under it above 8 kHz. Iowa's figure holds the recording's own noise. Our notes at 1 m: pp
  68-75 dB SPL, p 71-77.
- **Verdict:** the hiss is about a close anechoic recording's, a little loud at pp. What makes it stand out is
  the listening: a soft passage alone, dry, at 1 m, turned up to -20 LUFS.
- **For the room (not built; the room engine is another worktree's):** the noise and the note leave the
  instrument by the same holes, so distance alone does not part them. A hall does, by its own noise floor
  (the hiss at p is 35-40 dB SPL at 1 m and falls under a hall's background at a distance), by its shorter
  reverberation and the air's absorption above a few kHz, and by the high band's narrower radiation. So the
  room needs the instrument's absolute level kept (the engine's output is in Pa at 1 m; a file's -20 LUFS
  throws it away), a noise floor, and the instrument as a source with directions (the holes' and the bell's
  flows, as the strings' four channels), not one point at 1 m.
- **Links:** `reports/woodwind/clarinet/human/breath.json`, `reports/woodwind/mozart_k622/human/README.md`.

### C-008 A player's wander: the recordings, the model, the takes (2026-12-14, awaits the ear)

- **The user:** "what drift and variation is added right now (if any). It would be cool to hear a few takes
  where the breath, lip pressure, timing, wandered by human realistic values ... if there's a long sustained
  note, it's dead constant."
- **What varied before:** the fingers (each control's lateness up to 10 ms, 3 ms of jitter, 15 % on a move's
  speed) and the breath's turbulence (0.3 % under 2 kHz). A held note measured 0.00-0.01 dB and 0.01 c of
  movement.
- **The recordings (`clarinet_human.py players`; the measure is `bassoon_wobble.py`'s):** held notes, the
  medians of the rms per band after the trend: the Philharmonia clarinettist (191 notes of 1.5 s) 0.33 dB at
  0.5-3.5 Hz, 0.04 dB at 3.5-8 and at 8-25 Hz, 0.40 dB of trend; the pitch 0.66 / 0.19 / 0.31 c and 0.74 c of
  trend. Iowa (100 notes, anechoic, short stretches): trend 0.12 dB, 0.05 and 0.04 dB above 3.5 Hz. URMP's
  notes in pieces (176): 0.44 dB slow, 0.92 dB trend, 0.73 c slow. No vibrato on any of 467 notes. Timing on
  URMP's runs of even notes: one onset 5-9 % of the spacing (the median of six parts 7.4 %; an upper bound).
  The level from one repeated note to the next: 0.96 dB (step 0's 39 phrase files).
- **The model (`clarinet_human.Wander`, played by `clarinet_k622_gentle.controls(wander=)`):** the dynamic
  inside notes as noise in four bands, moved along the law's own level line and trimmed so that rendered
  single notes measure as the player's (0.34-0.36 dB slow, 0.05 and 0.03-0.04 dB above, 0.24 dB of trend);
  each note's level 0.96 dB; each onset 7.4 % of its spacing, 30 ms at most; a phrase start's timing, its rise
  and a repeated note's dip by a draw (design). Degree 0 is the take as before.
- **Two faults on the way:** one slope for the level at the note's own velocity made mf's wander 0.90 dB
  (below mf the same velocity is five times the level): the wander now moves along the bent line. And the
  wander at a phrase's start made the starts 100-300 ms late and one note silent (a breath start sits at the
  threshold: a decibel is 70 ms of its lead): it now sets in over the first 0.4 s, and a phrase's first note
  keeps its dynamic.
- **Result (the takes, `listen`):** seven takes, every note in tune, no audit fault, the starts within 94 ms
  of the beat (degree 1: within 89). The Adagio's held notes: slow band 0.41 dB at degree 0 (the written
  swells), 0.60-0.64 at degree 1, 0.83 at degree 2; trend 0.26 / 0.54-0.81 / 1.38 dB.
- **The lip:** not there. The engine takes the breath, the tongue and the holes over time and the reed's
  opening is a constant of the run, so the pitch moves only with the breath: 0.2-0.4 c against the players'
  0.7 c. A moving lip is an engine input (`air.py` and `reeds.rs`, both cache-keyed: the user's call) or the
  deep reed's, which has one.
- **Verdict:** the user's. By the measure, degree 1 is the players' size in the level and under them in the
  pitch.
- **Links:** `reports/woodwind/mozart_k622/human/README.md`, `reports/woodwind/clarinet/human/`.

### C-009 The wander heard; the timing halved (2026-12-14, the second set awaits the ear)

- **The user on C-008's takes:** "the human level is good, double human level is too chaotic. The timing is a
  little too off though, for example k622_I_b57-64_human1_seed1.wav it feels like the timing is too off beat,
  so I think we should tighten this up a bit while keeping the other drift values." And: "It doesn't sound
  like we need the lip input."
- **What the timing was:** an onset's draw 7.4 % of its spacing (URMP's measure, an upper bound), 30 ms at
  most (sd), cut at 2 sd; a phrase start's 30 ms. In the theme that take's notes moved 19.5 ms (sd) and up to
  60 ms (bar 57's E5 after the half note, bar 59's D5, bar 63's D5): a 32nd at quarter = 120.
- **Change:** `clarinet_human.HUMAN`: the onset 3.7 % of the spacing, 15 ms at most; a phrase start's 10 ms.
  The level's sizes unchanged. The wander on a phrase's first note now sets in from 0.3 s after its beat (on
  it from the beat, the theme's first G5 read 111 ms late against 31 without the wander). The double-size
  takes are deleted.
- **Result (eight takes):** every note in tune, no audit fault. The onsets move 4.9-15.6 ms (sd) and at most
  30 ms (the quick passage 10 ms); the `tighter` take (a quarter of the measure) 5.1 ms and at most 16 ms.
  The phrase starts are within 60 ms of the beat, as without the wander (the theme's first G5 +17 and +37
  ms). The Adagio's held notes as before (slow band 0.66-0.71 dB).
- **Verdict:** the level's wander at the players' size is adopted by ear for this player; the timing's new
  size and the lip's absence are the user's calls made; the second set is unheard.
- **Open:** the practised starts' own scatter (bar 59's F5 60 ms early on every take) is now the largest
  timing error; a start practised in its passage would remove it.
- **Links:** `reports/woodwind/mozart_k622/human/README.md`, `reports/woodwind/clarinet/human/listen.log`.

### C-010 A clarinet reed as a shell: the mirror trick and the fit to Dalmont (2026-12-14)

- **Question (the user):** "is there a quick way to test if the deep reed would add anything here? ... some
  targeted work to get us to a mozart passage where I can compare".
- **Hypothesis:** a single reed closing on a rigid lay is one half of `reed_shell.Pair`'s symmetric double
  reed (the mid-plane is the lay, the lip and its mirror image are the pair's two lips), so the shell engine
  and its Rust loop run a clarinet reed with subclasses in a script and no engine edit.
- **Change:** `scripts/woodwind/clarinet_reed_shell.py` (new): `LayBlade` (Avanzini & van Walstijn 2004
  Table I: 34 mm x 13 mm, 500 kg/m3, 5.6 GPa along the grain, the lay flat 9 mm then curving to 1.256 mm at
  the tip; the cross-grain modulus from Ukshini & Dirckx 2020's ratio), contact on the tip rail and the side
  rails (`band_contact`), `LayReed` (the side slits' area added to the tip's; weights and swept volume
  halved: one reed, not two). No file under `tutti/` or `crates/` was touched.
- **Method:** the static curve (opening and flow against the pressure difference) against Dalmont, Gilbert
  & Ollivier 2003 Fig. 8 (`data/datasheets/dalmont_2003_fig8.csv`), over lip place, thickness scale and
  the edges' thinning.
- **Result:** a uniform reed shuts in a straight line; thinner edges (`edge_share`) give the measured roll
  onto the rails. Fitted to the centre opening H alone (scale 1.1-1.2, edges 0.35-0.4) the flow fell twice
  too fast above 3 kPa and forte and the clarion were silent on the tube. Fitted to the flow U over
  0.5-6 kPa: lip 12 mm, scale 1.3, edges 0.6, flow coefficient 0.61, 7 cm3/s rms (Dalmont's peak 330). The
  reed with the lip: first mode about 2.2 kHz; pumped volume worth 6.4 mm of bore (Nederveen's 6-9 mm).
- **Verdict:** the trick works. Provisional: the lip force the fit lands on is 9.5 N (high for a player);
  the scale and the edge share are `design: fitted to Dalmont 2003's flow`.
- **Links:** `reports/woodwind/clarinet/deep_reed/shell/`.

### C-011 The shell reed on today's tube: the pad, the opening, levels, attacks, tone (2026-12-14)

- **Change:** `scripts/woodwind/clarinet_shell_play.py` (new): `simulate(geo, ctl)` as a drop-in for
  `clarinet.simulate` (today's bore, fingers, tongue, breath noise; `shell_rust.simulate` with
  `bassoon_lip_follow.TissueReed`), 4 substeps, the tongue's force ramped on over 8 ms (as a step it clicked
  5-25 dB over the note).
- **The pad (4 notes x 3 dynamics x 28 embouchures):** a viscous pad of Gazengel 2007's strength under the
  lip line (1.1e5-2.4e5 Pa s/m) pins the reed (its area response halved at 300-1000 Hz): every note silent.
  Chosen: the pad behind the lip line (12-20 mm) at 3e4 Pa s/m (`design: searched`).
- **The tip opening:** at Dalmont's 0.64 mm the chalumeau's p is silent; 0.5 mm (`design: searched`) brings
  it in. The flow coefficient is fitted at 0.64 mm and kept.
- **Levels (20 notes E3-C6 written x 21 breaths x both reeds, 2 draws on the shell reed; 1 260 notes):**
  pitch within 1-3 c of today's per note without retuning; the loud end 0.7-2.6 dB short at 5.8 kPa, the
  soft end equal or softer on 17 of 20; threshold 2.6-3.4 kPa against 2.4-2.6. Written B4 speaks held (to
  -12.9 dB) where today's does not inside 1 s.
- **Tongued attacks to 90 % (12 notes x mf, f x 3 draws, all sounding; breath carried over by level):** at
  f the shell reed is faster (C5 74 ms against 140, G5 55 / 108, C6 46 / 85; chalumeau 43-60 against
  58-81), at mf slower (C5 210 / 89, G5 132 / 70, C6 112 / 63; E3 90 / 62); B4 slower at both (216 / 103,
  382 / 204). A player's clarion: 14-29 ms (C-001).
- **Tone against Iowa (20 notes, mf and ff, `clarinet_shell_k622.py tone`):** distance mf 8.8 (today) /
  9.0 (shell), ff 8.6 / 10.7. At mf the shell reed is nearer in the chalumeau (1.5-4 kHz +1.8 dB against
  +7.4) and further in the clarion (-5.9 against +1.0). At ff it is +10 dB at 4-8 kHz and +12 dB at
  8-16 kHz over the player (today's +2 and -8 to -14).
- **Verdict:** plays the whole range with one embouchure at about 2-3 x real time. No measure moved clearly
  toward the player; the ff's top overshoots.
- **Links:** `reports/woodwind/clarinet/deep_reed/shell/` (`levels.json`, `attacks.json`, `tone.json`,
  `pad_search.json`, `h0_*.json`).

### C-012 K. 622 on both reeds, the same take (2026-12-14, heard: the shell reed is worse)

- **Change:** `scripts/woodwind/clarinet_shell_k622.py` (new): today's player's controls with each note's
  breath carried over by level (`to_shell`; B4's dynamics read from the next note up, today's B4 never
  speaking held); the three passages without the tongue (C-005's player) and as printed, on both reeds.
- **Breath starts:** from silence the shell reed needs 1.3-2 times today's lead (quick C5 335 ms against
  170; gentle C5 646 / 517) and over 8 draws the spread is 44-352 ms against today's 23-93. Its own leads
  practised (`practise`), then each start's lead moved by its lateness inside the passage over three passes
  (`rehearse`): the Adagio's starts within 49 ms, the quick passage's 9 ms; the theme's bar 59 F5 and bar 60
  C5 stay 231 and 204 ms late (the rest before them is shorter than the reed's time to speak).
- **Result (12 takes):** every note in tune on both reeds. Median abs cents today / shell: the Adagio
  12.2 / 4.2, the theme 6.9 / 2.7, the quick passage 2.8 / 8.4; notes beyond 15 c: 7 / 3, 0 / 7, 1 / 7. The
  audit: today's clean; the shell reed's theme has one B4 dropping out for 50-60 ms. The joins' holes are
  the same slurs on both (2, 1, 5 without the tongue), as deep, 10-50 ms longer on the shell reed. All
  files -20.0 LUFS. A take costs about 2.8 x real time (today's 1 x).
- **Verdict (the user, 2026-12-14):** "nope.. it's worse. It's buzzy sounding. The original is much
  better. I think we don't need deep reed for this instrument." Falsified by ear; the deep reed is closed for
  the clarinet. The screen had it level with today's; the buzz it did show is the top above 4 kHz (C-011).
- **Not tried:** a lip and breath per note (the oboe's gain came from it), a lip force nearer a player's.
  Not a reason to reopen: no measure pointed to a gain.
- **Links:** `reports/woodwind/mozart_k622/shell/README.md`.

### C-013 The break's hole: the fingers' order, not the vents (2026-12-14, heard: "the listen files sound good"; the rule since C-018)

- **Hypothesis:** the hole at a slur across the break (C-005) is the vents' (the tube's) or the player's
  (the register key's time against the fingers'). The reed is ruled out (C-012).
- **Method:** `scripts/woodwind/clarinet_break.py`. `players`: URMP's clarinet parts, every joined pair of
  notes (814), the join's lowest level re the note before. `run`: 22 slurred pairs (up and down across the
  break, between the clarion's two vents, inside a register), p / mf / f, five seeds, 330 slurs a variant,
  three rounds: (1) the fingers as they are, all at once, the register key 15 / 30 ms ahead or behind, the
  breath pushed 15 / 30 %; (2) the register key by a rule (last down going up, first up going down, 15-45
  ms), the fingers "tight" (no control's own 0-10 ms lateness), the right hand ahead or behind; (3) the same
  through the player (`clarinet_player`, C-015), with the right hand's rule between the vents. The finger
  tracks are `air.perform`'s rebuilt draw for draw beside it (`pressed_tracks`: sample-equal with nothing
  ordered); `air.py` is not edited.
- **The players:** up across the break 80 % of joins fall under -12 dB (tongued and slurred mixed), the
  median -19.9 dB, the shallowest tenth -7.7 dB, the quarter -14.5; inside a register 65 %, -14.5 dB.
- **Result** (holes under -12 dB | the median's lowest point | median ms under):
  - up across the break (105 slurs): today 89 | -18.6 dB | 59 ms; fingers at once 75 | -13.7 | 23; register
    key 30 ms early 89 | -26.0 | 80; 30 ms late 71 | -13.2 | 21; tight + the rule at 20 ms 65 | -13.2 | 26;
    with a 15 % push 44 | -11.3 | 0; **the practised crossing 51 | -11.9 | 0**. The push alone (30 %) 78.
  - down across the break (60): today 5 holes and only 50 land (C5 to E4 lands 5 of 15: the E4 squeak);
    tight + rule 0 holes, 60 land.
  - between the vents (75): today 30 | -6.2 dB; the register rule does nothing (the key does not move); the
    right hand lifting first going up and landing last going down, 15 ms: 16 | -4.2 (C6 to D5 -27 dB / 49
    ms to -15 / 12; A5 to C5 -19 / 46 to -11 / 0). At 30 ms as good but the new note 20 ms later.
  - inside a register: 0 holes in every variant.
  - K. 622 (`k622`, three seeds): in tune 501 of 501 (no tongue) and 984 of 984 (as printed) with and
    without; no audit fault; holes at joins 24 to 7 and 12 to 5.
- **Not moved:** G4 to written B4 (under -12 dB for 164-225 ms, B4's slow vent: the tube's, `lvre`), A#4 to
  B4 (-14 dB, 43 ms: the register key does not move there, so the player leaves it alone).
- **Verdict:** the user's ear (`reports/woodwind/clarinet/break/listen/`). By the screen the hole is mostly
  the fingers' order: the register key opening before the tube is fingered leaves the old note without its
  tube for 20-60 ms. With the rule ours is inside the players' shallow quarter, not cleaner than a player.
- **Sizes:** design (20 ms, 15 ms, 15 %, tight), sized on these slurs; no measured clarinettist's finger
  order is in hand.
- **Links:** `reports/woodwind/clarinet/break/README.md`, `players.json`, `rows.json`, `k622.json`,
  `listen.json`.

### C-014 The leap down that stays on its twelfth: the tongue's brush (2026-12-14, heard: "the listen files sound good"; the rule since C-018)

- **Found by the screen of C-013's listening phrases:** F5 slurred down to E4 landed a twelfth high on
  every seed, with the rule and without. The old "E4 squeak" (CLARINET_DEPTH_PLAN.md) is wider than known.
- **Method:** `clarinet_break.py leaps`: 30 slurs down across the break, 6-20 semitones, each from a held
  note and from a note just arrived at, p / mf / f, five seeds (900 a variant; the first grid on 9-13 of
  them). Landed: within 50 c of the note 0.5 s after the fingers.
- **Result:** today 442 of 900 land (p 268 of 300, mf 80, f 94). The fingers' order and push (C-013) 701
  (p 269, mf 201, f 231): every leap up to 8 semitones (209 of 210), 200 of 210 at 9, 220 of 270 at 10-11,
  72 of 210 from an octave. The register key 30 / 45 ms ahead: no better (nine leaps). The breath dipped
  30 % through the join: better at mf (54-69 of 90), not at f. **The tongue brushing the reed for 40 ms as
  the fingers move** (the engine's tongue at 0.1 / 0.2 / 0.3 of the depth that holds the reed shut), at
  every leap: 883 / 895 / 899 of 900; leaving 20 ms later is worse (800 / 867 / 896). Its cost: the join
  dips 13-14 dB for 5-11 ms (a tongued slur's). **The practised crossing (brush 0.3 from 9 semitones): 898
  of 900** (one F5 to D4, one D5 to F#4).
- **Why:** the low note's tube also sustains the upper note's regime once it is sounding (its twelfth), at
  mf and f; the brush stops the reed long enough for the low register to start.
- **Verdict:** the user's ear (file 02 of the break's listening set: today's take has four wrong notes).
  A light tongue at a wide slur down is taught to players (provisional: model knowledge).
- **Retry only if:** a measured player's wide slurs down show no dip at the join.
- **Links:** `reports/woodwind/clarinet/break/README.md`, `leaps.json`.

### C-015 The clarinet's player module and its marks (2026-12-14, heard: "the listen files sound good"; the rule since C-018)

- **Change:** `tutti/woodwind/clarinet_player.py` (new; in no cache key): `Note`, `Habits`, `MARKS`,
  `controls(line, habits, seed)`, the presets `PLAIN` and `CROSSING` (since C-018 the crossing is `PLAIN`'s own and `UNPRACTISED` is the
  player without it). It calls `clarinet.perform` for the
  keys and then shapes the breath, the tongue and (at crossings) the fingers. `tests/woodwind/
  test_clarinet_player.py` (11): a plain line is `clarinet.perform`'s sample for sample; each mark does
  what it says; the crossing habits touch only the crossings.
- **Method:** `scripts/woodwind/clarinet_articulations.py`. `refs`: the Philharmonia clarinettist's phrase
  files (one note re-tongued, mezzo-forte) by the bench's envelope measures; his flutter files' pulse; his
  27 trill files' rate, first note and upper share. `fit` / `show`: our line for the mark on the same note
  at his rate, 9 notes, three seeds, over a few sizes.
- **Result** (ours over his: time above half level; our gap minus his): staccato 0.35 / 0.45 / 0.55 of the
  note: x 0.49 / 0.72 / **0.93** (-8 dB); staccatissimo 30 / 45 / 60 / 80 ms: x 0.53 / 0.65 / 0.66 /
  **0.87**; non legato 0.75 / 0.85 / 0.92: x 0.80 / 0.94 / **1.04** (-0.1 dB); the tongued slur, depth 0.05
  for 40 ms: x 1.09, +0.4 dB (0.25 shut the reed: the engine's tongue is a spring 20 x the reed's). Trills:
  5.75 cycles a second, the main note 0.17 s first, 52 % on the upper note. Flutter: his 41.5 Hz, the level
  swinging 50 %; ours with the breath swinging 30 % each way 27-42 % from D4 up, 11-19 % in the low
  chalumeau; at 40 % a soft clarion note loses 10 dB. Accents (+0.15 velocity), sfz (+0.35), fp (to 0.10):
  design (Li et al. 2016 blow accents about 15 % over); no recording on disk.
- **Found on the way:** two notes of one pitch joined (a tongued slur) released the only key held (silence):
  the earlier note's release is dropped. A flutter that only dips the breath loses 8-9 dB and leaves a blip
  of plain tone at the note's end: the breath swings about the note's own, through the release.
- **The screen of the listening set** (three seeds): every note in tune (the worst 14 c), no audit fault
  but "aperiodic" on the low fluttered note; the same audit flags the player's own flutter files (energy
  between the harmonics -13 dB, ours -14).
- **Verdict:** the user's ear (`reports/woodwind/clarinet/articulations/listen/`).
- **Limits:** clarion short notes are late and short on some notes (sounding A4 x 0.70): C-003's slow
  start. One player, one dynamic (mezzo-forte) behind every fitted size.
- **Links:** `reports/woodwind/clarinet/articulations/README.md`, `refs.json`, `fit.json`, `show.json`,
  `flutter_fit.json`, `screen.json`.

### C-016 A stronger tongued attack for the clarion (2026-12-14, falsified)

- **Hypothesis:** the clarion's slow tongued start (C-003) shortens with more breath behind the tongue.
- **Method:** `clarinet_articulations.py attack`: staccato notes on the player's nine notes, the breath 35 /
  50 / 70 % over the note's own from written B4 up (today 20 %), held 30 or 60 ms; three seeds.
- **Result:** the clarion's rise stays 62-200 ms (sounding A4 176-201, B4 116-156, E5 88-179, F5 62-126)
  against the player's 14-29 ms, and the time above half level falls to x 0.76-0.84 of his.
- **Verdict:** falsified. The player's breath does not fix the clarion's start; with C-012 (not the reed's
  either) what is left is the instrument's: the reed's damping (it costs attack at mf, REEDS_FINDINGS), the
  vents, a tuned mouth. The user's call.
- **Retry only if:** the instrument changes.
- **Links:** `reports/woodwind/clarinet/articulations/attack.json`.

### C-017 K. 622 with the marks and the crossing (2026-12-14, heard: "this sounds good", C-018)

- **The ask (the user, on C-013 to C-015's listening sets):** "the listen files sound good, do any of
  these articulations apply to our mozart clips? If so we should regenerate so I can hear them".
- **What applies to the printed bars:** the practised crossing at slurs into another register (25 slurs
  over the six passages: 8 across the break, 17 between the clarion's vents; per passage in
  `screen.json`); the fitted staccato on the three printed dots (55 % for 45 %); the fitted non legato on
  unmarked notes. Not printed there: accents, sfz, fp, flutter, staccatissimo. Unchanged: the portato
  (already Pamies-Vila's 37 ms), the Adagio's trill (period practice; its 4.2-6.7 cycles a second bracket
  the recorded 5.75), slurs' last notes, dynamics, tempi. No slur there leaps down across the break by a
  sixth or more: the brush never plays.
- **Change:** the non legato is a gap in time: the fitted 92 % at the files' 0.366 s spacing leaves 29 ms,
  held at other lengths (`clarinet_player.nonleg_share`; design, after Pamies-Vila 2018's tongue contact
  that does not follow the tempo), a fast note keeping 80 % (`nonleg_min`, design: as a share a 16th
  would run into the next, and as a bare 29 ms gap the Rondo's 16ths came out 71 ms for 80 and fell under
  the pitch check). `clarinet_mozart_k622.MARKS` (off: the takes as they were) reads the dot and the
  unmarked note from the player; `scripts/woodwind/clarinet_k622_marks.py` renders each passage both
  ways, three seeds.
- **Result:** every note in tune both ways (984 of 984), no audit fault; holes at slurs 12 to 5 (I 57-64
  3 to 0, I 134-140 6 to 2, II 1-8 3 to 3 but 7-16 ms for about 100); 50 note lengths move (quarters and
  eighths longer: an Allegro quarter 88 % to 94 %, an Adagio quarter 92 % to 98 %; the Adagio's short
  unmarked notes a median 5 ms shorter).
- **Verdict:** heard and adopted (C-018).
- **Links:** `reports/woodwind/mozart_k622/marks/README.md`, `screen.json`.

### C-018 The crossing and the marks become the rule (2026-12-14, adopted by ear)

- **The verdict (the user, on C-017's `_before` / `_marks` takes):** "ya, this sounds good, let's make
  these the rule. I would still like to keep the non tongued mozart 2nd movement files somewhere though,
  because those sounded good as well".
- **Change, the player:** the crossing's habits are `Habits`' defaults (`break_tight`, `break_rule_s`
  0.02, `vent_hand_s` 0.015, `break_push` 0.15, `leap_dab` 0.3 from 9 semitones; design, sized in C-013
  and C-014), so `clarinet_player.PLAIN` is the practised player and `CROSSING` is gone.
  `UNPRACTISED` is the player without them: the reference `scripts/woodwind/clarinet_break.py` compares
  against ("player", "today"), so C-013's and C-014's stored rows reproduce. No engine file edited.
- **Change, K. 622:** `clarinet_mozart_k622.MARKS` is on (the fitted staccato, the fitted non legato) and
  `_render` plays the crossing at every slur into another register; off is kept only for the studies'
  "before" takes (`clarinet_k622_marks.py`, `clarinet_break.py`'s K. 622 check, the closed shell study).
  `clarinet_k622_gentle.controls` plays the crossing by default (`crossing=None`: the fingers as first
  heard).
- **Found on the way:** a trill whose two notes lie either side of the clarion's vents (written F5 or
  F#5 with G5) spent 74 % of its cycle on the upper note with the crossing for 56-58 % without (three
  seeds, two trills): the right hand lifting first and landing last lengthens the upper note by twice
  15 ms. `clarinet_player.trilled` now moves those keys by the hand's lead (the upper note's key down
  15 ms later, up 15 ms earlier): 56-58 % again, the rate 5.72-5.74 cycles a second as before. A trill
  across the break (written A4 with B4 or C5) is 41-44 % with the crossing and 39-49 % without, dips
  -13 to -18 dB for -17 to -28: left as it is. No trill in K. 622 or in a listening file straddles a
  register, so nothing heard changed.
- **Result, every K. 622 take re-rendered** (`reports/woodwind/mozart_k622/logs/adopt_*.log`):

  | Takes | Notes in tune | Audit faults | Holes at slurs |
  |---|---|---|---|
  | As printed: 15 takes (two seeds, three `_flat`) | 805 of 805 | 0 of 662 | |
  | The same with `--release breath` | 805 of 805 | 0 of 662 | |
  | The same with `--release breath --swells` | 805 of 805 | 0 of 662 | |
  | Without the tongue, three passages x three seeds | 501 of 501 | 0 | 7 (24 before the crossing) |
  | Without the tongue, as printed beside them, seed 1 | 167 of 167 | 0 | 2 |
  | With the wander (C-009's set), 8 takes | 328 of 328 | 0 | 6 of 288 joins |

  The pitch error's median is 5.7 c over the 2 415 notes (6.0 c in the committed check), its 95th
  percentile 14.1 c (17.0). The holes left without the tongue: the Adagio's C6 to D5 (2-11 ms under
  -12 dB) and A5 to C5 (13 ms, one seed), I 138's G4 to B4 (63 and 71 ms on seed 1: the vent's, `lvre`),
  I 139's G4 to C5 (11 ms).
- **Kept (the user's ask):** `reports/woodwind/mozart_k622/adagio_no_tongue/`: bars 1-8 of the Adagio
  without the tongue, `..._as_first_heard` (C-005's take) and `k622_II_b1-8_no_tongue` (with the
  crossing), each with its `_plate`. The other no-tongue takes as first heard are in
  `gentle/first_heard/`. The comparison files (`marks/listen/*_before`, `clarinet/break/listen/*_today`)
  are left in place, not deleted.
- **Tests:** `tests/woodwind/test_clarinet_player.py` 12 (the unpractised player is `clarinet.perform`
  sample for sample on slurs across the break; the player is too where no slur crosses; the trill's
  keys between the vents), `tests/woodwind/test_clarinet.py` 29: 41 pass.
- **Verdict:** adopted by the user's ear. Open after it: `lvre` for G4 to B4, the clarion's slow tongued
  start, the wander's second set.
