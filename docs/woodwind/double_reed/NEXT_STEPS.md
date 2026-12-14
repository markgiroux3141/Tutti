# Next steps (bassoon first, then the oboe)

Written 2026-12-09 from the whole record ([LEDGER](LEDGER.md), [FAMILIES](FAMILIES.md), [OPEN](OPEN.md)), at
the user's request: "what should our next steps be?" It is a recommendation, not a decision. The user picks.
The reasoning is laid out so a later session can disagree with it.

**The user's detour, 2026-12-09:** the reed work pauses while the bassoon is tuned at ff (tone out of scope) on
the deep reed with the closed chimneys, the version the user heard and chose (B-162): [BASSOON_TUNING_HANDOFF.md](../BASSOON_TUNING_HANDOFF.md). The
reed work resumes on the tuned instrument from [BASSOON_SOURCE_EDGE_HANDOFF.md](../BASSOON_SOURCE_EDGE_HANDOFF.md)
once the user has found papers. **The tuning is done to C#4 (B-163 to B-167):** B♭1-C#4 27 / 28 pass at ff, D4-D5 open,
behind `main_bassoon(tuned=True)` until the user's ear; the reed work's next step is that handoff. **The crackle
was numerical (B-169), fixed by the reed's substeps**; on the fixed reed the tuning holds B♭1-C#4 26 / 28 pass, 2
close (B-170). Every deep-reed result before B-169 carries the crackle; the pp re-checked on the substepped reed is
unchanged (B-171: pp re ff -6.5 dB, the onset inverse), so the pp's open items stand as written.

## 2026-12-14, after the adoption (O-182): the deep reed is the oboe

The user heard K. 314 on the per-note player ("it's now better than the original oboe") and had it replace
the original; `reeds-carryover` is merged to main. A recommendation for what follows (the user picks):

1. **The clarinet, the same way** (the user: "I'd like to do something similar with the clarinet to improve
   it"): [OBOE_DEEP_REED_PLAN.md](../OBOE_DEEP_REED_PLAN.md) "The clarinet, afterwards". One held note for
   the ear before anything is built on it.
2. **The oboe's player into the package, then Rust** (the user's call, as every port): it is scripts on the
   bassoon's run-time reed (`bassoon_lip_live.LiveReed`), its data under `reports/woodwind/oboe/deep_reed/`,
   ~40 x real time on one core.
3. **The oboe's faults, in the order the ear will meet them:** the tongued low 16ths' flat start (OPEN A13
   item 10), the leaps down into the low register (the section below, step 2), the third octave (item 11),
   the vibrato's level, the loud ends' pitch.

## 2026-12-14, the oboe's deep reed after the gestures and the loud end (O-178 to O-180): the ear, then the low notes' band

Done since the section below: its steps 2-4 (the break's faults as gestures, the tongued low notes, the
dynamic range). What they gave is in [README](README.md) and [OPEN](OPEN.md) A13; in one line: **the steps and
the octave slurs of the first register hold, the dynamic range is 12.9 dB, and leaps down into the low
register stop at about 90 % whatever the player does.**

0. **Done: the ear on K. 314** (O-181; heard and adopted, O-182; the takes are
   `reports/woodwind/mozart_k314/`). Open from it: the tongued low 16ths' flat start (a scoop of 20-35 c
   over ~90 ms), the vibrato's level share.
1. **The ear** on `reports/woodwind/oboe/deep_reed/note/phrase/range3/` (its README's order): the louder loud
   note (tone, pitch), the octave arrivals (a player's slur or a squeak?), the leap phrases.
2. **The leaps** (the user picks; a recommendation in this order):
   (a) widen the low notes' band at its cause, per note if need be (the user allows a reed or tube trim per
   note): what sets where silence stops being stable at the playing point. Cheap checks first: the arrival
   map (`oboe_shell_gesture.py arrive`) of one low note against the reed's volume, the pad's damping and
   length, the lips' place; the ear on D4 after any change of tone.
   (b) a player that hears the miss (the note not speaking within ~60 ms) and re-kicks with the breath or the
   tongue: a hole of about 0.1 s where it happens (today's rate: 1 leap in 8-12).
   (c) accept it for now and go on (leaps down of a fourth or more into A#3-G#4 are the only place it shows).
3. **A tuning pass over the dynamics** on the new lines (`retune --free holes` at each note's medium knot of
   `n7`; F#4 down 10-15 c; the loud end's flatness is the lip's, the same on every note: a line could lean
   toward more breath and a firmer lip there). Check D4's harmonics after.
4. **D5's start from silence**, G5 from C6, the octave blip (the glide's length per note).
5. Then as before: the tick on descending slurs, the top above 7.5 kHz (or the labelled roll-off, the
   user's call), vibrato and the player's random part, K. 314 only after the range passes the ear.

## 2026-12-13, the oboe's deep reed after the whole range in phrases (O-157 to O-177): the ear, then the break's faults

Where it stands: [README](README.md) "The oboe's deep reed"; what is open: [OPEN](OPEN.md) A13. The rule from
this session's retro (the user's memory "ear gate before stacking"): a listening file for the user before
anything is built on top; never trade tone for robustness unheard (the robust pad place was the synthesizer).

Done since: the ear passed five notes joined (`listen1/`); every note has a line on `dn-e1` (the heard tube,
holes moved only) and the range is played in 49 takes (O-176, O-177).

1. **The ear** on `reports/woodwind/oboe/deep_reed/note/phrase/range1/` (its README's order): the first
   register is the step to judge; the break and the second register are a first look.
2. **The break's faults, each a practised path** (cheap: a take is ~50 x real time; search the gesture, not
   the reed): the half-hole notes' start (the accent, the breath's rise, the lip at the start); the slur down an
   octave into E4 / D4 (the lip's and the breath's path through the change: a dip, a push, their timing against
   the fingers; the push alone cures G4 and A4); C6 from A5.
3. **Tongued low notes that die** (1 in 12 on A#3-C#4): the accent's size and length per note, draws to count.
4. **The dynamic range's missing 3-5 dB**: the pad's place as a third dial (a run-time input), the loud end
   first; then A#3 (the bell: with the ear on D4).
5. **The tick on descending slurs**: against the fingers' closing time and the soft seal.
6. **Then** the top above 7.5 kHz (or the labelled roll-off, the user's call), vibrato and the player's random
   part (the bassoon's are in `bassoon_wobble.py`), K. 314 again only after the range passes the ear.
7. The user's fallback if this fails (2026-12-13): a non-physical minimum-lever model. Offered: (1) the physical
   reed with labelled corrections, (2) a fitted, responding reed in the physical loop, (3) a full oscillator
   model (most likely to sound fake, as the behavioural reed did, O-127); recommended 2 before 3.

The stale line below ("The oboe: it has never had a deep reed") is superseded by this section.

## 2026-12-12 (later), after the phrase player, the vibrato and the random part (B-225 to B-237): the ear, then the attacks

The phrase-player handoff's steps 0-2 are done; the state is in [OPEN](OPEN.md) A12 ("After the fifth
session") and
[reports/woodwind/bassoon/lip_follow/README.md](../../../reports/woodwind/bassoon/lip_follow/README.md)
("The fifth session"). In one line: **a player on the live reed reads a practised path per note and
plays tongued and slurred phrases with dynamics in tune over draws (104 notes: one off; a Bach chorale's
part 36 of 36), with a vibrato measured from real bassoonists and a random part sized per note from a
measured budget, and no note is lost to either where the plain note holds. In the model, unheard, no
default changed.**

**The user (2026-12-12): the attacks next, in another session, aimed at human performance and not past it:
[BASSOON_ATTACK_HANDOFF.md](../BASSOON_ATTACK_HANDOFF.md) (a paste-ready prompt).**

A recommendation (the user picks):

1. **The ear on `lip_follow/player/listen/`** (README.txt lists each file with its numbers and screen):
   five swells and four phrases plain / `_vib` / `_vibrand` / `_vibrandlevel`, the chorale four ways,
   the scale at three balances. The questions: is the vibrato a bassoonist's, is the random part alive
   or unsteady, is the dynamic's wander wanted, which balance, do tongued notes and slurs sound played.
2. **The attacks** (the user's order; the handoff): real attacks measured first, then the breath behind
   the tongue, an attack embouchure per note, the tongue's timing; breath noise in the flow only if
   needed. About a session; a 0.8 s start is cheap (504 in ~20 minutes).
3. **G3 and D2** (OPEN item 3): a path for G3 that avoids its two-branch zone or a trim per direction;
   D2's range (the tube: its firm-lip points are sharp, B-218).
4. **The low register's 4 Hz answer** (OPEN item 4): pulse every low note (the six pulse notes stood for
   two registers), and look for the slow mode.
5. **Into `main_bassoon`**, once the ear has passed the listening set and the attacks: the pad in the
   reed itself, the player beside `bassoon_perform`, the cost (B-225's approximate schemes).
6. Standing: past 7.5 mm, D4 up, the bell as a tone dial.

## 2026-12-12, after the place's dial and the lip at run time (B-221 to B-224): the ear, then a phrase player

**Items 2 to 4 below were run on 2026-12-12 (B-225 to B-237): see the section above.**

The user's "commit and go ahead with 1 and 2" (items 2 and 3 of the section below) is done; the state is
in [OPEN](OPEN.md) A12 ("After the fourth session") and
[reports/woodwind/bassoon/lip_follow/README.md](../../../reports/woodwind/bassoon/lip_follow/README.md)
("The fourth session"). In one line: **with the lip's place as a dial every note's range soft to loud is
a median 15.8 dB of TinySOL's 17.3 and the loud end has an ff's bands; with the lip's height and the
pad's place as run-time inputs of one reed build, a crescendo, a slur and a phrase play inside one run,
in tune within 15 c on 24-26 of 28 notes. In the model, unheard, no default changed.**

**The user (2026-12-12) asked for a handoff of this recommendation and added vibrato and a player's random
fluctuations, sized to the instrument's sensitivity:
[BASSOON_PHRASE_PLAYER_HANDOFF.md](../BASSOON_PHRASE_PLAYER_HANDOFF.md) (steps 0-2, a paste-ready prompt).**

A recommendation (the user picks):

1. **The ear on `lip_follow/live/listen/`** (README.txt lists each clip with its numbers and screen):
   per note `swell_<note>` (the lip's force and breath, the standard pad) and `swell_<note>_dial` (the
   place moved to the loud end inside the note), and four slurred phrases. The questions: is the swell a
   bassoon's crescendo and does the dial's loud end sound like the ff; do the slurs join; which notes
   sound wrong (G3 and G#3's dial swells go 32-38 c flat at the top: expected).
2. **A phrase player on the live reed**: the per-note paths stored as a table, the player's ear as a
   loop on the pitch heard (the breath from C3 up, the lip below: B-218's levers), tongued and slurred
   notes with a dynamic per note, then a short piece of real bassoon writing. This is the gate to
   `main_bassoon`; it needs draws (every gesture so far is one) and the path-dependent corner fixed
   (item 3). About a session; the swells' rate is 230-250 s for 7 s of sound at 14 jobs.
3. **The loud end's corner** (B-223): the dial's path through the middle places' in-tune points instead
   of a straight move, with draws, on G3, G#3, F#3; and a steadier loud point per note where the far
   place's tongued draws mix (B-221). Small: the map's rows exist, a few hundred live takes.
4. **The live reed's cost and loose end** (B-222): fold the lip's 387 points into the basis (the 4.4 x),
   a second reference build under 2.5 N. An afternoon of engine work, Python then Rust, with the tests.
5. **Past 7.5 mm**: the static lip moved with the pad (a reed build per place), for the 16 notes whose
   loud end sits at the grid's end and the three short notes (B1, D2, B2). ~1,500 runs with builds.
6. **D4 up**, and the bell as a tone dial (B-224), when the above settle.

## 2026-12-11, after the map (B-216 to B-220): the loud end, then the lip at run time

**Items 2 and 3 below were run on 2026-12-11 / 12 (B-221 to B-224): see the section above.**

The user's "go ahead with 2 and 3" of the list below is done; the state is in [OPEN](OPEN.md) A12 ("After
the third session") and
[reports/woodwind/bassoon/lip_follow/README.md](../../../reports/woodwind/bassoon/lip_follow/README.md)
("The third session"). In one line: **on a tube that keeps the top (`lip-u1`) every note B♭1-C#4 has an
in-tune line from a pp to a loud note under one law for the lip and the breath, a median 10.4 dB of it
(TinySOL 17.3), every point three draws; the missing 7 dB and the ff's brightness are at the loud end, and
the lip placed further back supplies both on the notes tried. In the model, unheard, no default changed.**

A recommendation (the user picks):

1. **The ear on `lip_follow/listen_line/`** (README.txt lists each clip): per note 1 TinySOL pp, 2 ours
   soft, 3 medium, 4 loud, 5 TinySOL ff, 6 ours soft-medium-loud in a row at their played levels, and on
   A#1, C2, C#2, D2, D#2, F2, F#2, G#2 7 the loud note with the lip further back. The questions: is each a
   bassoon; is 6 a crescendo; is 7 the ff that 4 isn't.
2. **The loud end: the lip's place as a dial on every note** (OPEN A12 item 2). Per note the place at
   3 / 3.75 / 4.5 / 5.25 / 6 mm x ~4 lip forces x ~4 breaths x 3 draws: 28 notes ~6,700 runs with ~560
   reed builds, about 3-4 h at the map's measured rate (5,190 runs in ~2.5 h). Read off: the three-dial
   line per note, its range against 17.3 dB, the loud end's bands against TinySOL's ff, the share of
   steady points per place. If the place loses its steadiness everywhere, the damping per dynamic (B-212)
   and then the reed (scraping) are next, in the user's order.
3. **The lip at run time** (step 4 below, unchanged, now with two inputs: the force and the place). It
   turns the 392 tongued points into crescendos, slurs and phrases, and is the gate to the pad in the
   reed itself and `main_bassoon`.
4. **The short notes** (B1, D2, G3, G#3, A2) on the same map once the place is a dial; A2 wants its own
   peak moved (a refit weighted on it); then D4 up.

## 2026-12-11, after the Rust port (B-215): where to go for the notes and the dynamics

**Steps 2 and 3 below were run the same day (B-216 to B-220): see the section above.**

**Done:** the deep reed's loop with the pad and the tube in Rust (`bassoon_lip_follow.py --engine rust`, the
default; the Python loop is the reference). The same notes ~15 x faster: a 1.5 s point costs 1.3-1.8 s in
batches of 8 (20-25 s before), 8.4 s alone, +12.5 s when its lip force needs a new reed build. **And a fact the
speed exposed: a tongued run is one draw.** Round-off decides the start, so a point with two states lands in
either (one stored point in five; the reference does it too). `steady` draws a point several times; the
listening set's points pass (40 of 41).

A recommendation, in the order that decides most (the user picks):

1. **The ear on `lip_follow/listen_range/`**, unchanged and now known to be steady points. Its three
   questions (is the medium note a bassoon; is the loosened tube's loud note too dull; is the pp a pp) set
   which tube the rest is done on.
2. **The dynamics: map lip x breath per note, with draws** (step 4 below, now affordable). Per note ~6 lip
   forces x ~8 breaths x 3 draws on one tube: 28 notes ~4000 runs, about 2 h with the builds. Read off it,
   per note: the line where the pitch stays within 15 c from the softest steady note to the loudest (lip
   loosening as the breath rises), its range in dB and its bands against TinySOL's pp and ff. That is the
   embouchure law (the oboe's lip law, for the bassoon) and the honest number for the range (today 8-12 dB on
   three notes, one draw each; TinySOL 17.3). If the in-tune line stops short of the loud end on most notes,
   the levers after it are the pad's place and damping per dynamic (B-212) and then the reed (scraping).
3. **The notes: the loosened tube's lost top** (step 2 below): refits with the chimneys held / only the radii
   free, each replayed in ~1 min instead of ~10. Aim: `lip-s2`'s tuning with the tuned tube's tone. With it
   the stragglers on the same map: G#3, B3, C4, C#4 between grid points, C#2's two pitches, B1 and C2's narrow
   windows (with draws), then D4 up. A#1 needs the bore's length (a lever to add to `bassoon_tune.py`).
4. **The engine's next step: the lip's force at run time.** Today a force is a build, so nothing can change
   inside a note. A crescendo in tune, a slur and a phrase all need it; it is also what makes the map in 2
   continuous. A sketch (unbuilt, to validate against true builds at several forces): the lip as the one-way
   contact the engine already has (`uni`) with its rest height an input, the reduced basis enriched with the
   lip-load shape. Then the pad in the reed itself and the instrument (`main_bassoon`), which is when a
   default can change.
5. In reserve, the user's order: looser geometry, then scraping, then per-note reeds as the last resort.

## 2026-12-11, the second session: the damped lip over the range and its loud end (B-205 to B-214)

[BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md)'s steps 0-3 are done; the state is in [OPEN](OPEN.md) A12
("After the second session") and
[reports/woodwind/bassoon/lip_follow/README.md](../../../reports/woodwind/bassoon/lip_follow/README.md). In one
line: **the damped lip plays all 28 notes B♭1-C#4, 23 within 15 c on a tube refitted to it past the replica's
bounds, with a loud note that has the players' ff bands on D3 (within 2-3 dB on C3 and G2) and a pp in tune;
the refitted tube that tunes best is 6-10 dB darker at 4-8 kHz; in the model, one run a point, unheard.**

**The user's calls during it (2026-12-11):** the tube's refit to the damped lip ("yes, let's do that"); the
order if tuning at every dynamic stays hard: a faster engine, then loosened constraints ("we can deviate from
any aspect of the bassoons shape and geometry as long as it still sounds like the samples"), and only as a
last resort things impossible on a real instrument (a reed or parameters per note, interpolated while
playing); reed scraping (the blade's thickness by zone) as another dial ([DECISIONS.md](DECISIONS.md)).

Where to pick up, in order:

1. **The ear** on `lip_follow/listen_range/` (README.txt lists each clip's source and screen): per note
   1 TinySOL ff, 2 the damped lip's medium note on the loosened tube (`lip-s2`), 3 TinySOL pp; on C3, G2, D3
   also 4 the old ff, 5 the loud note on the tuned (C3: main's) tube, 6 the loud note on `lip-s2`, 7 the pp,
   8 (D3) the same lip without the pad, 9 the medium note on the in-bounds tube (`lip-r1`). The questions:
   is 2 a bassoon; is 6 too dull against 5 (the loosened tube's top); is 7 a pp.
2. **Separate the loosened tube's lost top** (B-214): refit with the chimneys' lengths held, then with only
   the measured holes' radii free (`bassoon_lip_tune.py`; a fit is minutes, a replay ~10 min), and compare
   4-8 kHz at the same embouchures. The aim: `lip-s2`'s tuning with the tuned tube's tone.
3. **The faster engine: done (B-215, ~15 x; see the section above).** As written before it: (the user's
   first escalation; a Rust port of the reduced reed step with the pad and
   the tube loop, the reed builds staying in Python): a run is ~4 min today. Before B-205's fixes the reed's
   step was 56 % of a run, the pad's log 37 %, the tube's own loop 6 %; the log is now an eighth of that, so
   the reed's step dominates (not re-profiled). The expected gain is an estimate, not a measurement. It makes
   the per-note lip-and-breath path (the dynamics in tune) and a scrape search affordable; after it each new
   lip force's reed build (minutes) is the limit. A port is the user's call per instrument.
4. **The lip-and-breath path per note** (the embouchure law, as the oboe's lip law): pp to loud in tune. The
   pitch moves 40-50 c per kPa from C3 up and 30-80 c per 0.1 of lip force, in opposite senses; the padded
   reed is blown shut one step above its loud note (a looser lip moves that ceiling).
5. **A#1** (the bore's length: `bassoon_tune.py` has no lever for it), B1 and C2's narrow windows (the octave
   0.5 kPa above): the bore, or the blade's thickness by zone (untried: FAMILIES 3).
6. The lip's shape (a graded pad, two lips) only if the ear finds C3's 2-4 kHz or G2's 1-1.4 kHz wrong.
7. Slurs, phrases, moving fingers, D4 up; the pad inside the instrument (today a wrapper script).

## 2026-12-11: the damped lip near the tip (B-195 to B-204), where to pick up

The user's idea of 2026-12-10 ("the lips will move as well to follow the reed, always touching it and damping it
throughout it's entire motion") was built as a viscous pad on the blades with Gazengel's measured lip damping
(`scripts/woodwind/bassoon_lip_follow.py`, a wrapper; no default changed). The state is in
[reports/woodwind/bassoon/lip_follow/README.md](../../../reports/woodwind/bassoon/lip_follow/README.md) and
[OPEN](OPEN.md) A12. In one line: **with the damped lip 3 mm behind the tip and a firmer embouchure, all five test
notes play in tune with their 4-8 kHz within +8 dB of TinySOL's ff (from +12..+26), and five of five tongued pp
notes hold; in the model, one run each, unheard.**

**The user's call (2026-12-11):** "this is extremely promising, definitely the best result yet", and the order: "If we could get more notes sounding and even try to figure out how to get the proper ff formant back, that would be amazing". The steps, the leads already in the
runs and a paste-ready prompt are in [BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md): the tool's gaps,
the damped lip over the range (B♭1-F3, then to C#4; the tube's stuck notes on the tuned tube), then the ff's
mids (the breath upward, a map over the pad's place, the damping, the lip's force and the breath on C3, G2,
D3; the lip's shape only if no point meets the target).

**The order proposed before that call** (2 and 3 are now the handoff's steps 1 and 2, the range first):

1. **Listen** to `lip_follow/listen/<note>/` (-20 LUFS; 1 the old ff, 2 a firm lip without damping, 3 / 4 / 5 the
   damped lip at 6 / 3 / 1.5 mm, 6 its pp, 7 / 8 TinySOL). The numbers say 4 and 6 are the nearest yet; the ear
   decides whether they are a bassoon or "missing the nasally mids" again (B-050's verdict on a damped-mass lip).
2. **If the ear says yes: an embouchure law per note** (the oboe's lip law is the model, O-141 to O-151): the
   dynamic as the lip's place, force and the breath together, fitted per note on level and bands at pp and ff
   against TinySOL, in tune. Start from B-203 / B-204's points. It needs the pad inside `ShellReed` (a new reed
   build: `shell_reed.py`'s bytes key 1117 cached builds, so batch that edit) or the wrapper kept as the player's
   reed. Then seeds, phrases, slurs, the notes above D3, the tuned instrument.
3. **The loud end first if the mids sound thin:** find a loud note whose 1-2 kHz formant is an ff's with the top
   still down (the pad further back with more damping, a 12 mm lip, unequal lips: B-118 to B-124 found unequal
   forces shape the 2 kHz resonance).
4. **A source for the pad** (the user may know one): a bassoonist's or oboist's lip impedance on the blade, the
   lip's contact length and place by dynamic. Gazengel 2007 is a clarinettist's lip on a mouthpiece.

**Run-time lessons** ([TOOLS](TOOLS.md) H): silent and near-threshold runs are ~3 x slower than sounding ones;
pick breaths that speak; never compare tops across embouchures or levels.

The proposals of 2026-12-10 below (the fable handoff on what limits the top above 4 kHz, the roll-off as a hack)
stand as written, but the damped lip should be heard before either.

## 2026-12-10, end of session: where to pick up (the user paused to think)

**The user's order** (2026-12-10): "try and hunt down a solution to this top end noise, now that we know this is
the problem, and after that see if we can find a way to make all of our notes behave well (including their
attacks). If we really can't find a solution a top rolloff could work as a hack until we do find a problem, but
it would be good to pin this down to a real physics source."

**What the top is now** (B-186 to B-191; the frame below, "two problems", predates it):
- one slope rising from ~1.4 kHz, worst above 4 kHz;
- +10..+42 dB over TinySOL on every note and dynamic;
- harmonic at ff (the jet's area edge, B-183);
- at the seal's pp, the leak's crackle on top.

The formants and vowel match by ear (B-191). The players' single microphones are not the cause (B-190).

**Spent on it, all negative:**

| family | rows |
|---|---|
| the contact and the shell | soft contact, finer mesh, a lopsided or twisted pair (B-183 to B-187) |
| the slit's flow | viscous drag (B-192) |
| the reed's motion | shut time and closings (B-193) |
| the tube | the measured wall loss (B-194); earlier the chimneys and the holes' jet loss (B-155 to B-159) |

**Why the cheap probes are spent.** The reed's opening matches the only measured one (Ishibashi 1985) wherever
he measured it: the closing and reopening speeds, and the spectrum to ~4 kHz on E2. No source measures a
bassoon above ~4 kHz inside the instrument, and our path (mouthpiece to radiated) is checked only to 1.4 kHz
(B-026). The excess sits exactly in the unmeasured range.

**Proposed, not chosen (the user's call):**
1. **A `docs/fable/` handoff** with a paste-ready prompt. The question: what physically limits a real reed's
   pulse, or the tube's radiation, above 4 kHz? Suspects not yet tried:
   - the jet's own formation (a free jet needs time and distance to form; our flow law is quasi-static);
   - the reed's ~25 mm internal channel as a waveguide (today a lumped volume, a low-frequency
     approximation);
   - the 1D tube's limit (higher modes in the bocal and the wide bore, which make the radiation
     non-planar);
   - the side lead from B-193: the 2-4 kHz excess at ff rising with the share of the period shut (C3 / D3).
2. **The user's fallback:** a gentle roll-off above ~4 kHz, labelled as a hack and off by default, for
   listening only. It lets the second goal start: every note and its attack behaving. That work is separate
   from the top and open now:
   - C3, D3 and G2's poor pp (attack spike, crackle, B-188);
   - octave and twelfth jumps;
   - the tuning's D4-D5 (B-170).

The recommendation given: do both, the handoff first, then the roll-off for listening and the notes' behaviour.

## The read: two problems, scored as one

1. **The tone: the fizz above 1.4 kHz.**
   - Every held pp is 8-14 dB over the players at 1.4-4 kHz, and so is the ff (+7.2 / +10.9 dB at 1.4-2 / 2-4 kHz).
     The mids are right (B-132, B-137).
   - A fault that appears equally at every dynamic looks more like the path from reed to listener than like the
     reed.
   - That path is checked against a measurement only up to 1.4 kHz ([ESTABLISHED](ESTABLISHED.md) B6).
2. **The range: the inverse onset.**
   - Our tube's 2nd-4th resonances reach threshold before the note's own, so any quasi-static reed jumps to hard
     beating (B-115).
   - Only a reed or lip response that lags between f1 and 2 f1 reorders that (B-122, B-126; lumped model only).

Since 2026-12-08 the searches (practice runs 3-4, the reed walk) have been scored on both at once. If the fizz is
partly passive, every reed change is being asked to fix something it can't.

**The reed walk's score includes the ff fizz bands.** So it will prefer reeds that darken the source to hide a
tube or radiation error: overfitting the reed to a wrong pipe.

## The steps, in order

### 0. Cheap, now

- **Get the ear on the waiting files:** run 1's `practice/listen/D3_*.wav`, `G2_*.wav` and walk1's best takes.
  No bassoon result has been heard since 2026-12-07, and the ear has overruled the scores three times
  ([TOOLS](TOOLS.md), lesson 1).
- ~~Pause walk2 until step 1 is settled~~ **Done 2026-12-09:** walk2 was stopped at gen 4, plateaued (B-145).
  It gave step 1 its test note: D3's ff fizz (+11..+21 dB at 1.4-2 kHz) survives every reed tried, while C2 / G3 sit
  near the players. Walk2's best takes join the ear's queue.

### 1. Settle the passive path above 1.4 kHz (hours; mostly no simulation)

This is the test that splits "the reed makes the fizz" from "the tube / radiation adds it" ([OPEN](OPEN.md) A1).

- **(a) Arithmetic on what exists.**
  - Save a mouthpiece-pressure spectrum of the deep reed at ff on Bb1 and F3. The fizz split does this per note
    (`scripts/woodwind/bassoon_fizz_split.py`, ~2 min); those are the notes the npz cover.
  - Apply the four transfers in the untracked
    [reed_to_room/](../../../reports/woodwind/bassoon/reed_to_room/) `{base,chim,wall,chim_wall}_{Bb1,F3}.npz`
    (`hsr`, 20 Hz-5 kHz).
  - Compare the radiated 1.4-2 / 2-4 / 4-5 kHz bands with the players' ff.
  - What the files already say: closing the chimneys cuts Bb1 by 9.2 dB at 2-4 kHz and F3 by 2.5 dB; the wall loss
    is ~-1.5 dB flat.
  - **Add D3 (the test note), C2 and G3 (controls)** to the transfers (B-145: the fizz is D3's, not every
    note's). Their transfers are ours only (no measurement), so they test the variants against each other and
    against the players' ff bands, not against Grothe.
- **(b) A reference above 1.4 kHz.**
  - Check whether Grothe & Amengual Garí 2019 has data past 1404 Hz. Our digitized curve stops there.
  - Compare our radiated Bb1 tilt above 1.4 kHz with DAGA 2021's human Bb1, which reaches 10 kHz (B-031).
- **(c) The radiation model.** Our end-fire lobes come from an unfolded line, not a folded bassoon whose holes
  radiate (TOOLS, D). Above ~1.5 kHz this is where the model can most plausibly be wrong. Check it against
  Grothe & Kob 2019's directivity, which was so far used only at F3 to 2.1 kHz (B-030).
- **(d) Only with the user:** hear the closed chimneys again, **on the deep reed at ff**. The 2026-12-06
  rejection ("no chim is better for sure") was on the lumped reed at mf, before the fizz was found.

**Done 2026-12-09 (a)-(c), on branch `bassoon-passive` (B-150 to B-154,
[passive/README.md](../../../reports/woodwind/bassoon/passive/README.md)); (d) waits for the user.**
- **The decision rule's answer: no.** No variant brings any note within ~3 dB at 1.4-4 kHz (D3 chim_wall
  +10.3 / +7.2). Runs 3-4 were not re-scored.
- **By (a)'s split, D3's excess appears between the mouthpiece and the room.** None of the four variants acts
  at 1.4-2 kHz.
- **(c) found the listener:** our one abeam point on an unfolded line swings multi-opening notes by up to
  ±10 dB per band. In sound power the fizz is on every note.
- **(b): no reference past ~1.5 kHz exists in our sources.** The players fall 4-30 dB above ~1.4 kHz on every
  note, and our mouthpiece doesn't: a common part that looks like the source.
- **The user's calls:**
  1. Ask Grothe for a bassoonist's mouthpiece spectrum above 1.4 kHz: he recorded one with the room sound
     (2019, DAGA 2021). It splits source from path directly.
  2. Score bands by the sound power, not one abeam point. This changes every spectral score: the practising
     player's ear and the walk's.
  3. (d) the closed chimneys heard on the deep reed at ff. Optionally first measured closed loop: B-151 was
     open loop.
  4. The cheap checks after step 1 (A9 nonlinear losses, step 3's `lip_loss` 3 lag), not run.

**Done overnight 2026-12-09 (B-155 to B-160, passive/README.md section 5):** call 3's measurement (the variants
closed loop, 23 notes: the chimneys -5.5 dB at 2-4 kHz only, the wall nothing; still no), A9 at ff (the holes'
jet loss exists and isn't the lever), the implied source (the players need our mouthpiece to 1.4 kHz and 8-11 dB
less above), the deep reed made reproducible (B-157), and Ishibashi's measured source (B-161: not darker than
ours above 1.4 kHz, so a human source or the path). Calls 1, 2 and 3's ear stand; the next session's handoff:
[BASSOON_SOURCE_EDGE_HANDOFF.md](../BASSOON_SOURCE_EDGE_HANDOFF.md).

**Decision rule:** if the passive corrections bring our ff within ~3 dB of the players at 1.4-4 kHz, re-score
runs 3-4's held pp states with the corrected transfer. The C3-D3 states already reach H0's level and fail only
on the bands, **so "0 / 34" may partly flip without touching the reed.** If they don't, the fizz is the source's,
and that is worth knowing plainly before more reed search.

### 2. Make the test bench match reality before judging reeds

- **The evidence:**
  - Our low impedance peaks are 2-4 x too sharp: Bb1's first Q is 31.7 in the engine against Grothe's measured
    8.5 (ESTABLISHED B4).
  - The measured wall loss is off because it costs 10 whole notes, and it lowers the first peak most, which makes
    the onset worse (hb §2).
- **Read that as a clue, not a nuisance:**
  - The real tube is *harder* to play pp on than ours, and humans do it. So the default tube props up a wrong reed.
  - "Replicate, then relax": judge reed candidates on the measured tube (Grothe's wall loss, plus the chimneys if
    step 1 supports them), not on the one the reed was tuned against.
- **Expect** fewer whole notes at first. That is the real problem showing, not a regression to undo.
- **Before anything is heard on the shell:** refit the channel and lump on the bench. The shell's tuning is off by
  +30-40 c / -70..-130 c because the lump was fitted to today's reed ([OPEN](OPEN.md) A6).

### 3. A physical source for the lag

- **Where it stands:**
  - Harmonic balance found that a short lag (0.25 ms, 24-27° at 2 f1, flat magnitude) meets all three onset
    conditions on C3-D3, in the lumped model (B-126).
  - The magic lag on the shell isn't clean (B-127).
  - No sourced lip as a body gives it (V8, B-069).
- **The one physical candidate in the record was never tested for it.** `ShellReed.lip_loss` 3 (Gazengel's
  near-critical lips) gives "flat with a growing lag" in small signal (B-133).
- **Test (seconds):** `scripts/woodwind/bassoon_hb_lipdump.py` with `lip_loss` 3, then
  `scripts/woodwind/bassoon_hb_kind.py ... file:<npz>` on C3, D3, E2, G2. Check conditions 1-3 ([FAMILIES](FAMILIES.md) 4).
- **If it passes:** put it on the shell on the step-2 bench, low notes first (A#1-E2 find nothing today).
- **If it fails:** the lag family has no physical source left in the record. Say so, and look outside it (the lip's
  tissue as a fractional or viscoelastic material, measured; the lips and tract together).

### 4. A human reference

- Every reed measurement we match is an artificial mouth, and Grothe's rig can't play pp either (ESTABLISHED C5).
  So "the human pp is outside what was replicated" rests on rigs.
- **Under way:** the expert emails drafted in [expert_emails/](../expert_emails/) ask Almeida and Grothe exactly
  this: does a human pp reed close, and has anyone measured one ([email_almeida.md](../expert_emails/email_almeida.md),
  [email_grothe.md](../expert_emails/email_grothe.md)). Their answers rank above any further reed search.
- **Alongside them:** a targeted literature search, one session. Look for pressure measured inside a human-played
  double reed at pp, high-speed video of a played reed, or lipped-reed compliance against frequency with human
  lips (REED_LAB_DESIGN 1.8's wishes). The user fetches walled papers.
- **If nothing exists, write it down**, and stop treating the rig's numbers as the limit of what this reed can do.

### 5. Then

- **The practising player per note on the step-2 bench**, holding states for 3 s, not a 0.15 s listen. Use fresh
  seeds: runs 3-4 reused seeds 1, 2.
- **H5:** the whole range and the swell.
- **The oboe:** it has never had a deep reed, and it has its own measured passive error (open-hole fingerings
  ~7 dB too resonant at 2-3 kHz, never fixed: ESTABLISHED B2, [OPEN](OPEN.md) A4). Do steps 1-3 there too.

## What to stop

- **More lip damping, mass or tissue passes as pp fixes.** There have been 15+ ([FAMILIES](FAMILIES.md) 1). The
  exception is step 3's test, which asks for a lag, not damping. **Amended 2026-12-11:** this was written about
  lumped lips and per-mode losses. The lip's damping as a pad on the blade near the tip, with the embouchure
  retrimmed, is the one lip pass that moved the top (B-203); stop the *other* kinds, and stop lip *mass* (B-200).
- **Lumped variants as the next step.** The user asked for the deep reed ([DECISIONS](DECISIONS.md)).
- **Searches that recombine dimensions which each failed alone,** until the bench and the score are right.
- **"A reed that lives nearly shut" as a target.** It came from a flow-law artifact ([OPEN](OPEN.md) C1).
- **Quoting run 1's "human pp on D3 and G2" without its qualifier:** it passed on > 1 kHz energy only, and its D3
  damping is below the human range ([OPEN](OPEN.md) C20).

## The hypothesis behind this plan (held loosely)

- **The correct tone** = the passive path fixed above 1.4 kHz (chimneys, radiation, possibly the holes' external
  interaction), with today's reed, which the user heard as "full and gritty and real" and only too bright.
- **The full range** = the oboe's lesson (dynamics by the lips' opening; the practising player already finds the
  level on C3-D3), plus a frequency-dependent lip or reed response for the low register, where the higher
  resonances dominate.
- **The weakest link is step 3.** If no sourced lip gives that lag, the low notes' pp may need a human
  measurement (step 4) or a mechanism nobody has proposed yet.
- **Steps 0-2 are cheap,** and they say whether we have been fighting one problem or two.

---

## Paste-ready prompt

**Superseded 2026-12-09** by [BASSOON_PASSIVE_PATH_HANDOFF.md](../BASSOON_PASSIVE_PATH_HANDOFF.md), the same step
with D3 as the test note (B-145). Kept for the record.

```
Read docs/woodwind/double_reed/NEXT_STEPS.md (and README.md beside it), then carry out step 1: settle the
bassoon's passive path above 1.4 kHz. First (a): save the deep reed's ff mouthpiece spectrum on Bb1 and F3
(bassoon_fizz_split.py), apply the four transfers in reports/woodwind/bassoon/reed_to_room/*.npz and compare
the radiated 1.4-4 kHz bands with the players' ff; then (b) the references above 1.4 kHz (Grothe & Amengual
Gari 2019 past 1404 Hz, DAGA 2021's human Bb1) and (c) the radiation model against Grothe & Kob 2019. Report
with the decision rule's answer: does the passive correction bring our ff within ~3 dB of the players at
1.4-4 kHz, and if so, how many of runs 3-4's held pp states pass when re-scored? Estimate run times first,
change no defaults, and stop for my ear before (d).
```
