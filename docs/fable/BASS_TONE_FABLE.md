# The bass's tone: an outside opinion

Claude Fable 5.2, 2026-12-09, answering `docs/fable/HANDOFF_BASS_TONE.md`. Worktree
`D:\Claude Code Projects\Tutti-bass`, branch `bass`. No default was changed; committed on `bass` at the user's word after round 11. Through round 4 nothing under `tutti/strings/` was edited; in round 5, at the user's
word, the bow's bounce went into the engine (`engine.Bounce`, Python and Rust, off unless asked
for: "Round 5" lists the files); in round 9, again at the user's word, the bow's inertia
(`engine.Hand`, the same files, off unless asked for). Study code is
in `scripts/strings/fable_bass_*.py`; audio (at -20 LUFS), figures, data and a README are in
`reports/strings/bass/fable/`. Every number below is reproducible from those scripts (the commands
are in that README).

**Rounds 2 to 11 below were written after the user listened; they overrule the answer where
they differ** (item 6 and step 7 are withdrawn; round 3 overrules round 2 on the bowing and the
rosin; round 5 overrules round 4 on the wide ribbon; round 6 overrules round 3's top end and
round 5's uneven grain).

## Round 11: the crunch at the bow change (2026-12-10)

The user on round 10: `ode10_6_slurred_dynamics_vibrato_hand_damps_open_strings` "sounded the
best. There is a bit of a crunch at the start of the notes, but when I listen to a real bass, I
hear a crunch there too." Is there a way to tame it a bit, without costing the attack ("which is
reasonable now") and without anything "magic and non physical"?

**In short.** The crunch is the bow change and nothing else: notes inside a slur are regular in
20-30 ms, notes on a new bow in 130 / 130 / 180 ms (three bands). Its level is already at or
under the bassist's own bow changes (round 7's measure of his legato phrase: +0.7 / +2.2 / +3.4 /
+3.8 dB over the held level in four bands; `ode10_6` +1.5 / +1.3 / +2.2 / +3.1). Of five things a
player can change at the turn, one tames it: the extra force the bow change is played with
(`LEGATO_BITE`, 1.5 in the pick). Without it the crunch is 30 ms shorter and 0.3-1 dB lower at
1-4 kHz on three seeds of three, and it costs what the user feared: on two of the three seeds the
tune's top A (a new bow landing on a new string) comes out 5-7 dB weak. Half of it (1.25) keeps
the notes on the one seed run. The crunch that is left is the settling of rounds 8-9, not a
bowing choice.

**The user's verdict (2026-12-10):** `ode11_7_no_extra_force_hair_absorbs_more` "seemed to get rid
of some of the crunch but kept the attack fast, we should adopt it". It is the pick: the bow
change's force x 1 with the hair's waves at Q 2. Checked on three more seeds before recording it
(`--set ode11_seeds`): the weak top A of x 1 at Q 5 does not come back at Q 2 (below), so the
hair's absorption is what lets the extra force go. My own opinion before the verdict (leave the
pick, or 1.25) is overruled by the ear and by that check.

### The variants (`fable_bass_attack.py ode --set ode11`; each one change on `ode10_6`)

Per bow change: the median note's time to a regular waveform (three bands), the same over the 19
notes on a new bow, the change's most over the held level (four bands), notes with even slips.

| take | what | regular from (ms) | new bows only | over held (dB) | even (of 30) |
|---|---|---|---|---|---|
| `ode10_6` (the pick) | the bow change's force x 1.5 | 110 / 120 / 155 | 130 / 130 / 180 | +1.5 / +1.3 / +2.2 / +3.1 | 27 |
| `ode11_1_no_extra_force_at_the_bow_change` | x 1 | 75 / 70 / 130 | 100 / 100 / 150 | +0.8 / +1.4 / +1.9 / +2.4 | 27 |
| `ode11_2_less_extra_force_at_the_bow_change` | x 1.25 | 100 / 105 / 140 | 120 / 120 / 160 | +0.8 / +1.2 / +1.7 / +2.5 | 29 |
| lighter through the turn | the force's dip at the turn 0.25 of the note's (0.5) | 115 / 120 / 145 | 140 / 140 / 190 | +1.7 / +1.3 / +2.7 / +3.6 | 28 |
| a slower turn | the turn over 60 ms (30) | 120 / 135 / 165 | 150 / 150 / 180 | +1.4 / +1.3 / +2.4 / +3.3 | 29 |
| `ode11_5_hair_absorbs_more` | the hair's waves Q 2 (5) | 110 / 115 / 160 | 130 / 140 / 160 | +1.7 / +1.3 / +1.8 / +3.1 | 30 |
| `ode11_6_bow_without_inertia` | a planned bow speed | 80 / 80 / 120 | 100 / 90 / 140 | +2.2 / +1.8 / +3.4 / +3.5 | 27 |
| `ode11_7_no_extra_force_hair_absorbs_more` | x 1 and Q 2 | 80 / 90 / 120 | 90 / 110 / 130 | +0.9 / +1.3 / +1.3 / +2.7 | 28 |

By chance or not (seeds 1 and 2, measured only): the pick's new bows 120 / 120 / 170 on both, the
burst +1.9 / +1.8 / +2.7 / +2.9 and +1.3 / +1.7 / +2.6 / +2.8; without the extra force 90 / 100 /
130 and 90 / 90 / 140, +1.5 / +1.7 / +1.8 / +2.3 and +1.3 / +1.8 / +1.5 / +2.4; even slips 29 and
27 either way. The cost: note 4 (A2, a new bow on the G string after F#2 on the D) is -11.4 and
-9.7 dB re the median note without the extra force, above -4.5 and -4.8 with it (the A2 sits at
-3 by the body). On the listening seed (7) the A2 is whole either way, so `ode11_1` sounds
better than it is.

**The pick on other seeds** (`ode11_7`'s setting, seeds 1, 2, 3, measured only): new bows regular
from 90 / 100 / 120, 100 / 90 / 130 and 100 / 80 / 130 ms (the listening seed 90 / 110 / 130;
`ode10_6` 120-130 / 120-130 / 170-180 on three seeds); the burst +1.4 / +1.7 / +1.4 / +2.5,
+1.2 / +1.9 / +1.6 / +2.7 and +2.0 / +1.7 / +1.0 / +1.9; even slips 29, 28, 26 of 30. The top
A2 is whole on all three (-3.0, -2.3, -2.1 dB re the median note; its place by the body is -3).
Seed 2's E2 (note 15) is 8.6 dB under, as it is with `ode10_6` on that seed (-8.1): not this
change's.

- **The bow without inertia** settles soonest but its burst is the largest; the user chose the
  inertia by ear (rounds 9 and 10).
- **The hair absorbing more** (Q 2) alone leaves the timing and is the only take with every
  note's slips even; its Q is unsourced, like round 8's 5 (design: by ear).
- **Not tried, a player's rule that would need `player.py`:** the extra force only where the new
  bow lands on a new string (the vulnerable note), none on the same string.
- What cannot be compared: the bassist's own bow changes on the "regular from" measure (his
  phrase was measured for the burst's level only).

## Round 10: the Ode played with feel (2026-12-09)

The user on round 9: "I like this one `notes9_3_heavy_bow_soft_hand_his_balance.wav`. Most of the
notes seem pretty in control. Can we try this technique for the Ode? Also ... add some feel to
this one to make it a bit more legato? Some softer and louder notes, and even vibrato if that's
wired up. I just want to get a sense of the musicality of the instrument."

**In short.** Seven takes of the Ode (`ode10_*`, `fable_bass_attack.py ode --set ode10`), all on
round 8's pick. The heavy bow in a soft hand (0.6 kg, 300 N/m) plays it, then slurs, a phrase's
dynamics and the player's vibrato are added one at a time. Everything asked for was already wired
in the bass's player (slurs with a bow plan, velocities on the dynamics map, M25's vibrato); the
study only had them switched off. Three things came out of it:

1. **The bow's inertia measures as a cost on the Ode**, the same take with and without it: the
   bow changes settle in 110 / 115 / 155 ms with it and 70 / 80 / 130 ms without (three bands),
   27 and 29 of 30 notes with even slips. The user's ear chose it on the five low notes; here
   `ode10_4` against `ode10_7` is the same comparison in a tune.
2. **An open string rings on under the next note.** The open G, left for the F#2 on the D string,
   sounds on only 10 dB under the F#2, a semitone away: a 5.5 Hz beat that reads as a wobble on
   that note (twice in the tune). A bassist stops it with the hand; the player has no such rule.
   `ode10_6` adds one in the study (a damping touch on the string the bow left): the G is 15-18 dB
   under during the F#2 and gone (-45 dB) by the next note.
3. **The notes are uneven by pitch before any dynamics**: at even velocities F#2 is +6 dB and A2
   -3 dB re the median note (G2 +3, E2 0, D2 -1). The phrase's dynamics (velocities 0.40 to 0.66)
   move the level by 5 dB, less than that spread, so the shape is partly hidden and the tune's
   top A is its softest pitch. Not checked against a real bass (they are uneven too; by how much
   is the question). The body's, not the bowing's.

### The takes

The tune as in round 9 (in D on the D and G strings, D2-A2, crotchet 0.55 s, the bow change's
force x 1.5, the first note off at 4 m/s^2). Per bow change the median note's time to a regular
waveform (under 250 Hz / 250 Hz - 1 kHz / 1 - 4 kHz), the worst quarter's, the notes whose slips
come a period apart. Round 9's `ode9_1` (the pick, a bow a note, a planned bow speed) measured
90 / 95 / 145, 120 / 110 / 175, 28.

| take | what | regular from (ms) | the worst quarter | even slips (of 30) |
|---|---|---|---|---|
| `ode10_1_heavy_bow_soft_hand` | a bow a note, every note mf, the bow 0.6 kg in a hand of 300 N/m | 115 / 130 / 185 | 158 / 160 / 210 | 24 |
| `ode10_2_slurred` | + slurs | 100 / 115 / 145 | 130 / 138 / 195 | 26 |
| `ode10_3_slurred_dynamics` | + the phrase's dynamics | 115 / 120 / 165 | 148 / 130 / 190 | 29 |
| `ode10_4_slurred_dynamics_vibrato` | + vibrato as wired (9.5 c each side) | 110 / 115 / 155 | 130 / 138 / 188 | 27 |
| `ode10_5_slurred_dynamics_wider_vibrato` | the vibrato 19 c each side | 100 / 120 / 160 | 145 / 140 / 200 | 29 |
| `ode10_6_slurred_dynamics_vibrato_hand_damps_open_strings` | take 4, the hand stopping the open string the bow left | 110 / 120 / 155 | 130 / 138 / 190 | 27 |
| `ode10_7_slurred_dynamics_vibrato_bow_without_inertia` | take 4 with round 8's planned bow speed | 70 / 80 / 130 | 100 / 100 / 148 | 29 |

- **The slurs** (`Ode.SLURS`; design: an ordinary bowing of the tune): two moving crotchets to a
  bow, a repeated pitch on a new bow, the dotted crotchet with its quaver. 20 bows for 30 notes.
  The player plans each bow's speed to fit its length (`player.BOW_PLAN`).
- **The dynamics** (`Ode.VELS`; design: by ear): each four-bar phrase rises to its top A and falls
  back, the second phrase louder, the cadences tapered; velocities 0.40-0.66 (the map's pp 0.2,
  mf 0.5, f 0.7). In the sound: 19 dB per unit of velocity, 5 dB over the range (the level of
  `ode10_3` minus `ode10_2`, note by note).
- **The vibrato** is the bass's own (`bass.VIBRATO_HZ` 5.17, `VIBRATO_CENTS` 9.5: M25's 40
  bassists) with the cellists' rules it inherits (the hand held 0.25 s, then blooming; none on an
  open string). In the sound (the pitch every 10 ms over each note's last 60 %): the stopped
  notes swing 10.9 c each side at 5-6 Hz, the open ones 3-4 c (the measure's floor). M25's
  abstract says "19 cents wide", which the bass takes as the whole swing; `ode10_5` reads it as
  each side (17.8 c measured). Which reading is right needs the paper, not the abstract.
- **The hand on the open string** (`fable_bass_phrase.damp_open`; provisional: model knowledge,
  no measurement): one more finger in the controls, on the open string the bow left for another
  string, beside the hand's place for the new note, pressed under the finger's clamp (its damping
  only), on over 30 ms from 30 ms after the crossing, off before that string's next note. Twice
  in the tune (G to F#2).

### For the user's call

1. The tune by ear, 1 to 5 in order: is there music in it, and which vibrato width.
2. `ode10_4` against `ode10_7`: the bow's inertia in a tune. It measures 40 ms later per bow
   change; if the ear still prefers it, it stays the pick.
3. `ode10_4` against `ode10_6`: the hand on the open string. If it is better, it is a rule for
   the player (the cello's and the violin's too: any open string left ringing a semitone or a
   tone from the next note), which needs the user's word to edit `player.py`.
4. F#2 standing 6 dB over the tune, A2 3 dB under: heard or not. If heard, it is the body's
   response at 90-110 Hz and its harmonics, a check against the bassist's single notes.

## Round 9: the bow's inertia, the Ode, and what the settling is (2026-12-09)

The user on round 8: the hair-absorbing take is the pick ("less distorted, we should go with it");
the 4th note settles worst; a passage in the middle of the range ("something like ode to joy");
"give the bow some sort of inertia that responds to the bass pushing back on it. My intuition is
that this would cause it to bite into it a bit more. After that, try any other ideas you have".

**In short.** The bow's inertia is in the engine (`engine.Hand`, Python and Rust, off unless asked
for). The string does push the bow about (its speed ripples 6-30 % inside a note) but the start
does not lock sooner with it, and mostly later. What the settling is, seen period by period: the
string starts in a soft motion with several slips a period and takes about 15 periods to gather
them into one; the bass of the tone is regular after 2-5 periods, 1-4 kHz last (300-600 ms on the
low notes; his 100 ms). One thing shortens it, and it is not a bow's: with the strings' own decay
at 500 Hz cut to 0.2-0.4 s the 1-4 kHz band is regular from 200 ms instead of 550, and the 4th
note (the open A, the user's worst) gains the most. In the middle of the range (the Ode) the
same bow settles in 90 / 95 / 145 ms a bow change: the trouble is the low strings'.

### The pick

`fable_bass_phrase.PICK8`: round 6's tick on the rosin's own grip, no second polarization, the
hair carrying waves (`engine.HairWaves`, the first mode's Q 5; `notes8_5`). The bass's defaults are
unchanged (the frame's rule); making it the bass's own is `bass.bow_model` passing `hair_waves`.

### The bow's inertia (`engine.Hand`)

The bow as a mass M held to the planned motion by the hand's spring K and damper R, the plan's
acceleration fed forward (off the string it follows the plan exactly); the friction on the
strings pushes back, one sample later:

    M v' = M v_plan' + K x + R (v_plan - v) - F,    x' = v_plan - v.

`engine.py` (the reference), `crates/tutti-strings/src/bowed.rs`, `engine_rust.py`;
`tests/strings/test_bowed_rust.py::test_the_bows_inertia` (the engines agree to rounding under the
point bow and the ribbon; a bow too heavy to move keeps the plan's speed). `engine.hand_speed`
gives the bow's own speed back from a run. Values: the bow ~0.14 kg (the plan's provisional
figure); the hand's share of the mass, its stiffness and damping swept (provisional: model
knowledge, a held tool's endpoint stiffness is of the order of 100-1000 N/m).

On the five notes (`sweep --set hand`; R critical unless said; "regular from" under 250 Hz /
250 Hz - 1 kHz, the pick's three seeds 100-140 / 160-290):

| M (kg), K (N/m) | the bow's speed ripples by (per note, % of the plan's) | regular from (ms) | to -3 dB under 250 Hz (ms; the pick 105) |
|---|---|---|---|
| 0.15, 300 | 16-30 | 190 / 360 | 170 |
| 0.3, 300 | 14-25 | 210 / 230 | 145 |
| 0.6, 300 | 11-20 | 130 / 140 | 200 |
| 1.5, 300 | 8-15 | 130 / 220 | 180 |
| 0.3, 100 | 28-48 | 280 / 280 | 320 |
| 0.3, 1000 | 6-12 | 100 / 280 | 130 |
| 0.3, 3000 | 3-7 | 100 / 210 | 125 |
| 0.15, 1000 | 8-16 | 110 / 230 | 120 |
| 0.3, 300, R 5 N s/m (a quarter of critical) | 24-77 | never | 225 |

So the estimate held (a ripple of 10-30 % of the bow's speed at these forces: the string moves the
bow, as it cannot move a violin's), and the hoped-for regulation did not: a soft hand is a late
start (its spring stretches before the string lets go), a stiff one is the planned bow. One cell
(0.6 kg, 300 N/m) is better in the mids on four notes and worse on E1; inside the seeds' spread.
For the ear: `notes9_1` to `9_3`.

### What the settling is (scratch check, the slips and the bridge force period by period)

In the first period the string slips for 25-50 % of the time in 2-4 episodes, the deepest slip
3.5-5 x the bow's speed; over about 15 periods the slipping share falls (to 0.17 with one contact
point and no grain: one slip a period; 0.3-0.4 in 8-11 short episodes with the ribbon's three
points and the tick) and the deepest slip rises to 8-12 x. The bridge force's neighbouring periods
are alike under 250 Hz from the 2nd-5th period, at 250 Hz - 1 kHz from the 9th-17th, at 1-4 kHz
from the 15th-20th or later. The contact's temperature is level by the 2nd-3rd period: it is not
the rosin warming up. The start's measure has the third band since (`start`: 1-4 kHz, 0.7; his
100 ms): the pick 520-560 ms over three seeds, per note 560 / 280 / 550 / 610 / 290: the 4th note
(the open A) the worst, as the user heard.

### Other ideas (`sweep --set ideas`; regular from, three bands; the pick's seeds 100-140 / 160-290 / 520-560)

| the idea | regular from (ms) |
|---|---|
| the bow from 1.6 x its place, in over 150 ms | 140 / 230 / 360 |
| the bow from 0.7 x its place, out over 150 ms | 90 / 310 / 500 |
| one row of hair first, the ribbon down over 100 ms (a tilted bow) | 150 / 250 / 410 |
| the speed over its mark (x 1.5 at 60 ms, back by 200) | 80 / 340 / 450 |
| the force dipping after the first slips (x 0.6 at 40 ms) | 90 / 470 / 590 |
| the force from x 0.5, up over 150 ms | 130 / 360 / 420 |
| the hair's waves at a quarter of the impedance (matched to the E string), Q 2 | 100 / 210 / 420 |
| **the strings' 500 Hz T60: E 0.2, A 0.4 s** (Iowa's plucks 0.5-0.73, 1.3) | **70 / 110 / 200** |

The last is the only one clear of the seeds: to -3 dB in 85 / 75 / 95 / 70 ms (the pick 105 / 90 /
110 / 90), per note 370 / 300 / 130 / 200 / 190 ms at 1-4 kHz, the first 0.2 s 11.9 dB from his
(13.8). So the settling time is the decay time of the stray waves the start leaves on the string.
It is a check, not a fix: the two-point loss law then gives the open E's fundamental a T60 of
0.25 s (a plucked E would die at once), the held notes' slips no longer come a period apart (0 of
5; the sound's periods still alike 0.87 at 1 kHz) and the bass band's noise is 2-5 dB up. A matched
absorber at the bow cannot do the same (at most half a wave's energy a pass, one pass a period:
T60 ~0.5 s; the hair at a quarter of its impedance is that, and moves the top band a little).

What it says about the real string: its plucks ring as long as ours, and its bowed start is
regular in a period. So a real start does not leave those stray waves in the first place: the
first release and recapture are right at once (Guettler's clean start), and ours never are, at any
force and acceleration (round 8's map). The fault is in how the model's string lets go and is
caught again in its first period, not in what damps it afterwards.

### The Ode (`fable_bass_phrase.Ode`, `fable_bass_attack.py ode`)

The tune in D on the D and G strings (D2-A2), a bow a note, crotchet 0.55 s, round 7's softer bow
changes (the force x 1.5 at the change), the first note off at 4 m/s^2. Per bow change the median
note's time to a regular waveform (three bands), the worst quarter's, and the change's most over
the held level:

| take | regular from (ms) | the worst quarter | over held (dB, four bands) | even slips (of 30) |
|---|---|---|---|---|
| round 8's pick | 90 / 95 / 145 | 120 / 110 / 175 | +0.7 / +1.5 / +3.2 / +3.5 | 28 |
| the bow 0.3 kg, 1000 N/m | 100 / 105 / 170 | 120 / 128 / 198 | +1.2 / +1.4 / +2.7 / +3.8 | 26 |
| the strings' 500 Hz T60 0.2 / 0.4 / 0.7 / 1.25 s | 90 / 80 / 150 | 110 / 108 / 168 | +0.7 / +1.5 / +3.6 / +3.8 | 21 |
| round 6's pick | 105 / 115 / 185 | 138 / 140 / 210 | +1.5 / +1.6 / +5.8 / +4.7 | 28 |

Round 8's pick is the best of the four, and the middle of the range settles 3-4 x sooner at
1-4 kHz than the low notes from rest (periods of 7-14 ms against 16-24: about the same 10-15
periods).

### For the user's call

1. The Ode by ear: is the middle of the range right, the low strings the trouble?
2. The bow's inertia by ear (`notes9_1` to `9_3`, `ode9_2`): it measures as no help; kept in the
   engine, off.
3. Next, if the start stays the target: the first period itself. The model's cello starts are
   called clean in its plan; the same measure on the cello's open C would say whether this engine
   has a clean start anywhere, and then which of the bass's values (the impedance, the losses,
   the bow's place and force, the rosin's law at 4 x the cello's force) loses it, walking from
   one to the other. A session of its own.
4. The pick as the bass's default (one line in `bass.bow_model`), when the user says.

## Round 8: the start is not a bowing technique in this model (2026-12-09)

The user on round 7: `notes7_6_faster_start_with_bite_his_balance` has the tone once the note
settles; the attack is still missing ("the ref just eases into that note so nicely. There has to
be a bowing technique ... maybe it's a more complex function than just speed and force"); perhaps
"a slower bow start with more pressure". Mid-round: "I'll relax physics and let you ... vary the
params of the bow mid note ... as a sanity check to see if we can get the sound right".

**In short.** Round 7's "faster start" was the same bow speed reached sooner (the acceleration
0.44 -> 4-8 m/s^2), nothing else. His start, read closer: the hair is heard about 50 ms before the
tone, then the tone is regular from its first period and at its level in 60-90 ms. Ours is
irregular for 4-8 periods whatever the bow does: the gestures (a landing bow, force and speed up
together, slow and heavy, a bite let go), the whole map of force against acceleration, and
everything that damps the string at the bow leave it at 60-90 ms under 250 Hz and 160-200 ms from
250 Hz to 1 kHz at best (his 20 and 60). Slow with more pressure is the worst corner (the top
17-23 dB over the held note, never regular at x 1.5 over the whole stroke). So the start is the
model's, not the player's. With the physics relaxed (`notes8_3`, `notes8_4`) the settled tone let
in with his rise measures as his start does; whether it sounds like his is the user's ear.

### His start, read closer (`fable_bass_attack.py`: `start`, scratch checks)

- **The tone is regular at once.** Neighbouring periods under 250 Hz correlate 0.86 at 10 ms from
  the first sound and 0.96 at 20 ms (the median of his five notes); 250 Hz - 1 kHz 0.8 from 60 ms.
  The measure: "regular from" is the last time (looked at every 10 ms to 0.4 s) the correlation is
  under 0.9 (under 250 Hz) or 0.8 (250 Hz - 1 kHz). His 20 / 60 ms.
- **The level** is 3 dB under the held note in 65 / 40 / 15 / 5 ms (the four bands, round 7): the
  top first, the bass last.
- **The hair is heard before the tone.** His files start about 50 ms before the tone (after the
  mp3's 20-25 ms of padding). In those 50 ms the 4-12 kHz band is 8 dB under its held level (E1
  -7.9, F#1 -10.5, G#1 -4.8, A1 -13.8, B1 -1.9), the 1-4 kHz band 23 dB under, the bass 35 dB
  under (nothing). The files' last 100 ms have the 4-12 kHz band 19 dB under (the median), so the
  50 ms are about 10 dB over the recording's floor: the hair sliding on the string before it
  catches. A bow set on the string and moved off makes no sound until its first slip; his is
  already sliding. (The files are trimmed there, so 50 ms is a floor on how long.)

### Inside our start (scratch check on the slips)

At 4 m/s^2 the string sticks for about 40 ms (dragged 3.3 mm: the stickier rosin's 1.4 x 7 N
against the E's 326 N over 0.11 m), then slips 20 times or more at 0.05-0.6 of a period before the
slips come a period apart. The same with no grain, the rosin's own grip, no second polarization
and one contact point: the irregular start is the plain model's.

### The gestures (`sweep --set gesture`, `fable_bass_phrase.gesture`)

The start written point by point in the controls (speed, force; a study's rewrite of the plan's
attack, no player code touched). The median of the five notes, round 6's pick:

| the start | regular from (ms: under 250 Hz / 250 Hz - 1 kHz) | to -3 dB under 250 Hz (ms) | the top's most over the held note (dB) |
|---|---|---|---|
| his | 20 / 60 | 65 | +6.7 |
| round 7's (4 m/s^2) | 180 / 230 | 115 | +1.4 |
| set on the string over 50 ms, off over 60 ms | 170 / 250 | 105 | +2.0 |
| a landing bow (already at speed), the force up over 20 ms | 140 / 300 | 125 | +3.2 |
| a landing bow, the force up over 80 ms | 250 / 350 | 275 | -1.4 |
| a landing bow touching at a quarter of the force, up over 40 ms | 150 / 230 | 180 | +1.6 |
| the force and the speed up together over 80 ms | 80 / 250 | 140 | +1.7 |
| off over 120 ms, the force x 2 held and eased | 170 / 300 | 130 | +16.6 |
| off over 120 ms, the force x 2 let go as the speed comes | 140 / 230 | 120 | +7.0 |
| off over 250 ms, the force x 2 (slow with more pressure) | 280 / 360 | 190 | +18.4 |
| off over 500 ms, the force x 3 | never / never | 225 | +23.0 |

None makes the hair's sound before the tone either: the tick's grain follows the sliding speed
squared (round 6), so a bow sliding at its own speed is 40 dB quieter per newton than a slip.

### Where the stroke sits (`--set window`, `--set light`)

The whole stroke slower, heavier and farther from the bridge (speed x 0.5-1, place x 1-1.6, force
x 1-2) is worse everywhere: at the force x 1.5 the notes take 230 / 300 ms and 1 of 5 keeps even
slips; at x 2, or at half the speed, they never lock (neighbouring periods alike 0.25-0.3, the
noise 15-30 dB over his). Lighter (x 0.85 to 0.4) locks sooner (60-90 / 100-150 ms) and then slips
twice a period (0 of 5 notes with even slips, the A string's 1-2 kHz harmonics 13-20 dB over his).
So today's force sits in a window under a factor of 2 wide (the plan's own probes found the same:
the open E 8-12 N), and a start has to pass through it.

### What in the model slows the lock (`--set model`, `--set damp`)

| the model (set on the string, off over 60 ms) | regular from (ms) |
|---|---|
| round 6's pick | 170 / 250 |
| no grain | 170 / 290 |
| the rosin's own grip (round 3's 1.4 off) | 90 / 220 |
| no second polarization | 160 / 240 |
| none of the three | 90 / 220 |
| own grip, no second polarization; then torsion (Zt 1-4 Z0, Q 8-17) | 90-120 / 240-250 |
| ... the hair x 0.5, x 2 | 120 / 250, 100 / 270 |
| ... the ribbon 24 mm, 36 mm | 90 / 210, 90 / 200 |
| ... the law "w03" | 110 / 190 (0 of 5 with even slips) |

The stickier rosin costs 80 ms; nothing else moves the floor.

### Guettler's diagram (`--set guettler`)

The start's force (x 0.5 to 2.5) against the time the bow takes to its speed (15 to 500 ms: 17 to
0.5 m/s^2), the rosin's own grip, no second polarization: 30 starts. The best cells: off over
250 ms at the force x 1 (80 / 180 ms), over 30 ms at x 0.75 (80 / 170), over 15 ms at x 0.5
(60 / 310). No cell is under 60 ms and 160 ms; the measured diagrams (Guettler 2002, Galluzzo 2004)
have a wedge of starts that lock within a period. Galluzzo found the same of his simulations (the
friction-curve and the thermal models both miss the measured wedge), so this is the known limit of
the bowed-string models, not a setting of ours.

### The hair's waves and the friction law (`--set hairwaves`, `--set friction`)

After the user's "is there any physics that we're not capturing": two more parts of the model, on
the cleanest bowed start (the rosin's own grip, no second polarization).

- **The hair carrying waves** (`engine.HairWaves`, built for the violin, off in the bass;
  `fable_bass_phrase.hair_waves`: the bass's hair, 16 kg/s a half against the E string's 3.7, where
  the violin's is ~100 x its strings'): the start is unmoved (regular from 90-120 / 160-210 ms at
  Q 20, 5, 2 and at a quarter of the impedance). The held note is a little cleaner: at Q 5 the
  noise at 1-2 kHz falls 1-3 dB and the A string's 2 kHz harmonics 2 dB (+9.8 -> +7.5 over his),
  at Q 2 4 dB and 3 dB; neighbouring periods alike at 1 kHz 0.90 -> 0.94 -> 0.96. With it the E
  string holds even slips no better at Iowa's own 2 kHz loss (2 of 5 notes, as without).
  `notes8_5`, `notes8_6` for the ear.
- **The friction law**: the plain friction curve (no contact temperature) never settles (0 of 5
  notes with even slips at the force x 0.7 to 2.5); the heat kernel's force from 1 to 16 N (the
  bass's is 4 N, the cello's 1.7 on the impedance) leaves the start at 90 / 190-210 ms.

So the list of what does not set the start: the gesture, force against acceleration, where the
stroke sits, the rosin's grip (80 ms only), the grain, the second polarization, torsion, the
hair's stiffness and its waves, the ribbon's width, the friction law and its heating, the string's
2 kHz loss.

### What is left (an opinion, nothing tested)

1. **The bow is a prescribed speed.** In the engine the bow moves as the plan says whatever the
   string does to it. On the violin the friction is ~0.3 N on a 60 g bow and an arm; on the bass
   E it is 5-10 N on a ~140 g bow: enough to slow the bow by a large share of its speed within a
   period. A bow with mass, pushed by a hand of finite stiffness, gives way each time the string
   holds and catches up each time it lets go; that is a passive regulation of exactly the first
   periods, and it exists only for heavy strings. It needs the bow's speed as a state in the
   engine (Python and Rust).
2. **The window is too narrow, and the start is its symptom.** Our E bows between about 6 and
   10 N at mf (double slips under, raucous over); a real bassist has room. Whatever narrows the
   window in the model also leaves no room for a start to pass through it. Not found: none of the
   list above widens it.
3. **What his bow was doing is unknown.** His speed, place and force at mf are not measured
   (ours are the cello's map scaled). The hair heard 50 ms before his tone says his bow was
   already sliding; the model makes no sound from a bow sliding at its own speed and does not
   lock sooner from it.
4. **The body's own start.** The sound's regularity includes the body's modes ringing up (Q 21
   at 100-250 Hz: ~0.1-0.3 s). At the bridge the string's force is regular (0.9) from about 40 ms
   on most notes, sooner than the sound; a body damped by the player holding it would shorten
   the rest. The smallest of the four.

### Physics relaxed (`fable_bass_attack.py takes8`)

- `splice`: the user's example, a rosin that changes mid-note: each note's first 0.3 s from the
  take on the plain rosin, the rest from the sticky one (slid by under a period to meet it).
  90 / 220 ms: the plain rosin's start, no nearer his.
- `magic_start`: the bow's own start hidden (the note let in 0.35 s after the bow moves) and the
  settled tone eased in with his rise per band (`MAGIC_RISE`, from his five notes' median traces);
  with or without 50 ms of noise before it at his levels (the two upper bands' held spectra, their
  phases scrambled). To -3 dB in 90 / 45 / 20 / 15 ms, regular from the first period, the first
  0.2 s 4.8 dB rms from his same notes' (the bowed takes 12.9-14.3).

### For the user's call

1. Is `notes8_3` / `notes8_4` his start? If yes, the target is a string locked from its first
   period, and the work is the model's transient, not the player: what makes a real string lock in
   a period where the simulated one takes 4-8 (candidates, none tried: the string's and the hair's
   state when the bow is set on it, the hair's longitudinal give, Galluzzo's remaining remedies).
   A `docs/fable/` handoff of its own.
2. Until then, the magic start as a stand-in for the listening takes (a render trick, said so
   where it is used), or the cleanest bowed start (`notes8_1`).
3. The rosin's own grip starts 80 ms sooner than round 3's stickier one; the stickier one was
   chosen for the phrase's control. Worth hearing again on the phrase with round 7's softer bow
   changes.
4. Does the hair before the tone matter (`8_4` against `8_3`)? If it does, the tick's grain law
   needs a term for a bow sliding at its own speed (the squared law makes none).

## Round 7: how the notes start, and the "distortion" (2026-12-09)

The user on round 6: `scale6_7_clean_tick_real_ribbon` "is starting to get the right sound. One
thing I would note is that the attack of these notes is kind of a mess. We should try to make the
notes start like the ref and see if we can get a controlled attack instead of ones that have the
attack sound like a scratch or a hit. Also ours sounds like it has almost a distortion to it and
still not as clean as the ref."

In short:

- **The hit was the bow change.** Round 6's scale ran the notes together; his are single notes
  from rest. Four of the scale's five starts were bow changes with the grip's bite (the force x 3
  at the change), and the top burst 17-23 dB over the held note there. In the phrase the worst
  quarter of our changes burst +14 dB at 4-12 kHz against his +4.5; a bite of 1.5 gives +5.1 and
  costs one more late note.
- **From rest our bow moved off too slowly**: 0.44 m/s^2 on the E string, 350 ms to the held
  level where his notes take 65. At 4-8 m/s^2 it is 85-115 ms with no hit.
- **The "distortion" has a measured candidate, not yet a cause**: from 1 to 4 kHz ours is 4-7 dB
  over his in the phrase, and in the scale it is the A string's notes (+10 dB of harmonics at
  1-2 kHz, +7 of noise) while the E string's are within 2 dB. Nothing in the bow moves it. In the
  model the A string's bridge force is 10-13 dB brighter than the E string's at 1-2 kHz; in his
  recording the two strings are alike. One of our two strings is wrong, or the curve is right for
  one only: open, for the next session.

### How his notes start

`fable_bass_attack.py onsets`: per band, the time from the note's first sound to 3 dB under its
held level, and the most the band passes the held level in the first 0.3 s. The median of his five
notes (60-250 / 250-1k / 1-4k / 4-12k Hz): 65 / 40 / 15 / 5 ms, and +3.6 / +2.7 / +9.1 / +6.7 dB.
His top comes first and a little bright, then the note under it in under three periods of the E.

`notes` (`fable_bass_phrase.piece_of`) plays the scale's five notes as he recorded them: each from
rest, at his files' timing. Round 6's pick on it: 350 / 205 / 205 / 150 ms, every note flagged
late. The reason is the acceleration: the mf attack's 1.5 m/s^2 times `ATTACK_STRING`'s factor for
the E, 0.29 (Guettler's Z0 / f0 kept at the D's margin; round 6 said this was not in the bass: it
is, and it is what slows the E), so the bow takes the full 0.4 s to reach its speed.

`sweep --set accel` (the same acceleration on every string, m/s^2; the median note):

| the start | to -3 dB (ms), four bands | over the held level (dB) | notes late |
|---|---|---|---|
| his | 65 / 40 / 15 / 5 | +3.6 / +2.7 / +9.1 / +6.7 | |
| today (0.44 on the E, 0.81 on the A) | 350 / 205 / 205 / 150 | -4.7 / +0.4 / +3.4 / +2.3 | 4 |
| 1 | 270 / 195 / 185 / 160 | | 4 |
| 2 | 155 / 150 / 130 / 110 | | 1 |
| 4 | 115 / 130 / 130 / 100 | +0.7 / +0.0 / +5.1 / +1.4 | 0 |
| 8 | 100 / 115 / 105 / 85 | +0.5 / +0.7 / +4.1 / +3.0 | 1 |
| 16 | 115 / 105 / 100 / 75 | | 0 |
| 8, the force x 1.5 at the start (`BITE`) | 85 / 115 / 95 / 80 | +0.8 / +3.9 / +7.5 / +10.2 | 1 |
| 4, the force x 0.6 | 165 / 195 / 190 / 210 | | 0 |

Past 4 m/s^2 the rise stops at about 100 ms (four periods of the E; his is under three), and his
top still leads ours by 70 ms: his bow makes sound before the string speaks, ours does not. The bite
gives the bright start (+7.5 / +10.2, his +9.1 / +6.7) but on E1 and F#1 the top's burst is +17 dB.
(G#1 reads "weak" on every bow here: his single files are each at their own level, so the notes'
levels cannot be compared; not a fault.)

### The bow change

`fable_bass_attack.py changes`: per note of the legato phrase, the most each band passes the
note's held level from 30 ms before the note's start to 150 ms after it. `sweep --set
phrase_change` (round 6's pick; the four bands):

| the change | the median note (dB) | the worst quarter (dB) | notes flagged (of 19) |
|---|---|---|---|
| his | +0.7 / +2.2 / +3.4 / +3.8 | +1.7 / +4.2 / +5.6 / +4.5 | |
| the grip (`LEGATO_BITE` 3) | +3.4 / +3.5 / +4.3 / +4.9 | +5.6 / +4.4 / +9.0 / +14.1 | 3 |
| bite 2 | +2.7 / +3.1 / +4.5 / +4.9 | +3.6 / +6.1 / +8.3 / +9.7 | 4 |
| bite 1.5 | +3.0 / +2.8 / +3.6 / +4.7 | +3.7 / +5.3 / +5.7 / +5.1 | 4 |
| bite 1 | +2.4 / +2.6 / +3.0 / +1.8 | +3.3 / +4.3 / +4.2 / +3.8 | 5 |

How fast the bow turns (4 or 15 m/s^2 for 7.6) and the grain (none, or capped) do not move the
burst: it is the force. Round 3 chose the bite of 3 because it settled the phrase's notes on the
slip count; on the audio 1.5 keeps all but one (note 6 is late) and takes the hit off.

### The "distortion"

What it is not: the mid harmonics. On these five notes his harmonics 3-12 differ from ours by
6-7 dB rms note by note, but with no shape over frequency: the three basses' curve leaves 6.9 dB,
his own fine curve (round 1's) 6.5. Two instruments.

What is measured (`sweep --set tone | astring | sul_e`; the held notes, ours less his, dB re the
note):

| | E string's notes: harmonics 1k / 2k, noise 1k / 2k | A string's notes (A1, B1) |
|---|---|---|
| round 6's pick, the faster start | +1.8 / +0.3, +4.2 / +2.6 | +10.0 / +10.8, +6.6 / +7.2 |
| A1 and B1 stopped on the E string | | +1.9 / +1.6, +1.7 / -1.1 |
| the A's 2 kHz T60 0.1 s (0.38) | | +7.7 / +7.9, +5.1 / +5.2 |
| torsion (Z_T 1-4 Z0, Q 8-17) | | +9.0 to +14.1 / +11.3 to +14.9 |
| the hair x 0.5 | | +12.4 / +12.9 |

- The bow does not set it: the force x 0.5-0.8, the place x 1.25-1.5, the speed x 0.8-1.25, the
  rosin's grip, the ribbon 24 or 36 mm each move the 1-2 kHz harmonics by 2 dB or less.
- It is in the string: the bridge force's 1 kHz band is -36.8 dB re the note on the E string's
  three notes and -26.4 / -23.2 on A1 / B1; at 2 kHz -49 to -54 against -37 / -36. In his recording
  the five notes are alike (1 kHz: -32.4, -38.3, -39.8 on the E string, -38.9, -35.0 on the A), and
  Iowa 01's are.
- Not the losses alone (the A string with the E's two T60 points: -2 dB at 1 kHz), not the
  stiffness alone (the E string with the A's EI: +4 dB on F#1 and G#1, nothing on E1).
- The curve cannot serve both: it lifts 1.2 kHz by 12.7 dB and 1.8 kHz by 8.0, which the E
  string's notes need and the A string's do not. Before the curve our A1 is +3.5 dB re his at
  1 kHz and our E1 -7.
- The phrase (all four strings) is over his by +2.0 / +4.1 / +7.0 / +7.1 / +3.6 dB in the octave
  bands at 0.5 / 1 / 2 / 4 / 8 kHz (`fable_bass_ear.py bands`), so the excess is not the A string's
  two notes only.

A sourced side result: Iowa's open plucks fall in two slopes at 2 kHz. The T60 of the first 10 dB is
E 0.06, A 0.14, D 0.20, G 0.33 s; `bass_band_decay.py`'s fit over 25 dB gave 0.31 / 0.38 / 0.21 /
0.54. So the E's "design" 0.05 s is what the pluck's first 10 dB says, and the A's and the G's
0.38 / 0.54 s read the slow tail. With the early values the A's notes fall 1 dB at 1 kHz and 3 dB
at 2 kHz: right in direction, a quarter of the gap.

For the ear: `notes7_4` / `7_5` put the whole scale on the E string; `notes7_6` and `phrase7_2` put
ours on his 0.5-8 kHz octave balance by an EQ (`fable_bass_attack.trim`: -0.5 / -3.3 / -8.3 /
-6.8 / -1.2 dB on the notes, -2.3 / -3.8 / -6.3 / -4.7 / -1.1 on the phrase). Those are tests of
what the distortion is, not fixes.

### For the user's call

1. The attack from rest: 4 m/s^2 (plain) or 8 with the bite; then `ATTACK_STRING`'s E factor
   (0.29) is replaced or dropped for mf, a default change.
2. The bow change's bite: 3 (round 3's) to 1.5.
3. If `notes7_4` or the balance takes are the cleaner sound: the next session is the strings (why
   the model's E and A differ by 10-13 dB at the bridge where his do not: the E's stiffness fit,
   whose plucks scatter 3 x in B, the losses' early slopes, the curve refitted after), not the bow.

## Round 6: clean, and the bow's sound as a tick (2026-12-09)

The user on round 5: the uneven grain "just has a gritty sand quality, not good" (so it is dropped:
it matched the ripple's measure and not the ear). `phrase5_5_wide_ribbon_bounce_strong` "is probably
the best, but it still sounds kind of flat and 2 dimensional compared to the reference. The ref is
very clean sounding and the bow sound has depth." The phrase is "still a little messy": render an
ascending scale of long notes from the lowest note; no plate versions.

In short:

- **His top end is two things, and ours mixed them.** Up to 2 kHz his sound is harmonics, the same
  every period. Above 4 kHz it is noise, new every period, and it comes as one short tick a period.
  Our grain (8 x, the engine's sliding law) was a hiss spread over the period that reached down to
  1 kHz: 9 dB too much noise at 1-2 kHz, the harmonics there broken up on the low notes.
- **A steeper sliding law fixes both.** The grain following the square of the sliding speed sounds
  in the main slip only. At 5 x the 4 kHz noise is his level, the 1-2 kHz harmonics are as clean as
  his, and no note is lost (`scale6_5`, `phrase6_1`). It is fitted, not sourced.
- **Three other candidates for "depth" were measured and are not it**: a room in his recording
  (it is dry), motion inside his held notes (ours moves as much), pitch wobble (the same).
- On held notes every measure I have now sits inside the spread of the three real basses, except
  the two below ("What is still different"). If the tick is not the depth, the next place to look
  is not the steady note.

### The scale

`fable_bass_phrase.Scale`: E1 F#1 G#1 A1 B1 on the E string, 2.2 s a note, a bow a note
(`--round 6`). Its reference is the bassist's own single notes of those pitches (his 1.5 s
mezzo-forte files set end to end, `scale_ref.wav`): the same notes, not the same take. The takes
go through the three basses' curve and are written without the plate.

### What "clean" is

`fable_bass_depth.py split`: each held note warped to a constant pitch, then per octave band (a)
the level between the harmonics (the noise, dB re the note, on a Hann window: a bare FFT read the
swell of his 1.5 s notes as 10 dB of noise), (b) how much of that noise comes once a period (depth)
and the share of the period holding half of it (duty), (c) how alike neighbouring periods are in
the whole band (their best correlation within 3/4 of a cycle: 1 is harmonics, 0.2-0.3 is noise).
Means over the five notes; Iowa's two basses have 3 and 2 of them.

| | noise at 1k / 2k / 4k / 8k (dB re the note) | alike at 1k / 2k / 4k / 8k | duty at 4k / 8k |
|---|---|---|---|
| the bassist | -43.7 / -49.4 / -49.8 / -53.1 | 0.88 / 0.55 / 0.28 / 0.18 | 0.10 / 0.09 |
| Iowa 01 | -45.0 / -51.9 / -54.2 / -54.6 | 0.91 / 0.70 / 0.26 / 0.15 | 0.07 / 0.09 |
| Iowa 12 | -42.9 / -52.5 / -56.2 / -56.8 | 0.83 / 0.51 / 0.15 / 0.11 | 0.10 / 0.08 |
| round 5's best (`scale6_2`: 36 mm, grain 8 x) | -35.0 / -40.4 / -45.0 / -55.4 | 0.62 / 0.32 / 0.23 / 0.22 | 0.22 / 0.07 |
| no grain (`scale6_4`) | -38.7 / -48.5 / -61.5 / -76.5 | 0.84 / 0.68 / 0.53 / 0.41 | 0.07 / 0.00 |
| the tick (`scale6_5`: grain 5 x, exponent 2) | -38.9 / -46.9 / -49.5 / -58.0 | 0.85 / 0.60 / 0.37 / 0.32 | 0.07 / 0.03 |
| the tick higher (`scale6_6`: 10 x, 5-16 kHz) | -38.5 / -46.4 / -46.5 / -53.0 | 0.86 / 0.65 / 0.39 / 0.32 | 0.07 / 0.05 |
| the tick, 18 mm (`scale6_7`: 5 x, 4-16 kHz) | -39.0 / -45.1 / -47.6 / -54.7 | 0.91 / 0.72 / 0.36 / 0.32 | 0.07 / 0.04 |

Read down the "alike" column at 1 kHz: the three real basses are 0.83-0.91, round 5's best is 0.62
(0.37 and 0.33 on E1 and F#1). That is the "not clean": the grain's hiss sat on the harmonics at
1-2 kHz. With no grain ours is as clean as his there (0.84) and the top is 12-23 dB short and too
regular (0.53 at 4 kHz: what is left is harmonics, where his is noise). Round 3's top end was
therefore right in level at 4-8 kHz and wrong in kind below.

### The tick

The engine grows the grain with the sliding speed as (|dv| / v0)^0.75 (a rough contact's noise,
Ben Abdelounis 2010). The ribbon's points make many small slips besides the main one, and at 0.75
they all hiss. `fable_bass_phrase.py`'s job keys `slip_exp` / `slip_cap` set the law for a study
(`BowModel.rosin_slip_exp`, `rosin_slip_cap`; no default changed). `fable_bass_depth.py sweep --set
tick | tick2` (the scale, 12 bows each):

- exponent 1.5, 2 or 3 at a matched level all give the same picture: the 1-2 kHz noise falls to the
  no-grain level (+4.6 to +5.0 dB re his at 1 kHz, +1 to +3 at 2 kHz) whatever the grain's level;
  the 4 and 8 kHz noise follow the level (exponent 2: -3.2 / -9.1 dB re his at 3 x, +0.3 / -5.0 at
  5 x, +3.9 / -1.7 at 8 x). The exponent is not pinned by this; 2 is the pick.
- the band moved up (5-16 kHz, 10 x) reaches his 8 kHz level (+0.1 dB) at +3.3 at 4 kHz.
- the real 18 mm ribbon takes the tick as well as the 36 mm one (cleaner at 1 kHz, 0.91; +4.3 dB of
  noise at 2 kHz, which it has without any grain: +3.8).
- the second polarization and the bounce change none of this (the same bow without them: within
  0.5 dB and 0.02 everywhere), as in round 5.
- no note is lost: the scale's flags are the same in all 24 bows (the open E late, below), the
  phrase's the same 3 of 19 as `phrase5_5` (C3 and the second F#1 late, C#2 weak).

`TICK` in `fable_bass_phrase.py` is `scale6_5`'s grain (5 x, 3-12 kHz, exponent 2; design: fitted
to the bassist's noise at 4 kHz on these five notes, one player, one dynamic). A steeper law is a
fit, not a finding about rosin: what it stands for is that a real ribbon's ~90 hairs do not
make the small extra slips our 3-6 points make, so their noise belongs to the main slip only.

### What is still different

- **The 1 kHz band's noise is +5 dB re his in every bow, grain or not** (and the harmonics there are
  +3 dB: the tilt the three basses' curve leaves). It is the string's own motion, not the grain.
  Iowa's two basses are within 1.5 dB of his.
- **His tick is longer than ours at 8 kHz** (duty 0.09 against 0.03-0.05) and less regular above
  4 kHz (alike 0.28 / 0.18 against 0.37 / 0.32): part of our top is still harmonics. The 4-8 kHz
  level's unevenness inside a note is his 1.8 dB against our 1.0-1.2 (round 5's ripple again;
  Iowa's basses 4-5 dB).
- **The open E speaks 180 ms later than his** in every scale take (it rises in 220 ms). (Round 7:
  the cello's fix, `ATTACK_STRING`, is already in the bass and is what slows it.)

### Looked for and not found

- **A room.** A 60 dB time fitted to the fall of his notes read 1.3-1.8 s at 4-12 kHz in every
  note, which would be a hall. It is the recorder's noise: per band (`fable_bass_depth.py tail`)
  his top falls 16-22 dB within 0.10-0.15 s of the bow's stop and then stays level; below 4 kHz
  the notes fall 20-30 dB in 0.3-0.4 s with the strings. The recording is dry, as Iowa's is.
- **Motion inside the note** (`fable_bass_depth.py move`): each harmonic's level over frames of 8
  periods, sd in dB, harmonics 1-4 / 5-12 / 13-30 / 31-60: his 0.29 / 0.90 / 1.81 / 3.56, ours
  0.15 / 0.88 / 2.13 / 3.86.
- **Pitch wobble**: the median note is 3.1 cents in his, 2.7 in ours (the mean of 7.3 quoted in the
  work was his F#1 alone, 23 cents).

### Listening

`reports/strings/bass/fable/README.md` "Round 6": `scale_ref`, `scale6_2` (round 5's best),
`scale6_5` (the tick), `scale6_6` (higher and more), `scale6_7` (the real ribbon), `scale6_4` (no
grain); then `phrase5_5` against `phrase6_1` and `phrase6_2`.

### Ideas not tried, for the user's call

1. If the tick is heard as cleaner: move it into the engine as the bass's law (a `PROFILE` value
   for `rosin_slip_exp`, the level and band; a default change, so the user's word first).
2. The open E's late start (round 7: a faster bow start).
3. The 1 kHz band (+3 dB of harmonics, +5 of noise): the three basses' curve leaves it; a body
   question, not a bow one.
4. If the steady note is now right and the phrase still sounds flat, the difference is between the
   notes (how his bow starts and leaves each one), which no measure of this round looks at.

## Round 5: the bounce built, the finer ribbon, the uneven grain (2026-12-09)

*The user's ear on this round (see "Round 6"): the uneven grain is "a gritty sand quality,
not good", so it is dropped; `phrase5_5_wide_ribbon_bounce_strong` was the best of the takes.*

The user on round 4: `phrase4_2_wide_ribbon_more_top` "sounds the best. Let's build the bounce, and
then try a finer ribbon to see if we can get the 36mm bows control in a bow with a plausible real
world width".

In short:

- **The bounce is built and it is right** (the violin bow rings at 13.2 / 13.8 Hz on the G / E
  string, Guettler's 13.0 / 13.7), **and it is not the stutter**: on a held note the hair's force
  stays within 0.5 % of the player's, the bow never leaves the string, and none of the stutter's
  measures move.
- **The finer ribbon gives the 36 mm ribbon's slip count in the real 18 mm**, so that count was the
  number of contact points, not the width. But on the audio the ribbons do not separate at all:
  round 4's "control" was in the slip counter. Today's 18 mm ribbon is as good by ear's measures.
- **What the reference has and we lacked is measurable**: the level of his 2-8 kHz band wanders
  twice as much as ours at 4-20 Hz, with no peak at the bounce's frequency. Making the top end's
  noise uneven along the hair gives exactly that (and the held note's shimmer). It is the round's
  candidate for the stutter, for the ear.

### The bounce (`engine.Bounce`)

The physics is Askenfelt & Guettler's (CASJ 3(6), 1998; Guettler's CISM lecture pp. 6-9, the
sources `player.py`'s spiccato already uses): the bow is a rigid stick turning about the frog, so
at the contact it is a mass J / r^2 on the hair's transverse spring T L / (r (L - r)). That spring
presses the bowed string's **vertical polarization** (the engine's optional twin grids), pushes
only, and its force is the friction's normal force:

    N = max(0, F + K (y + y_s - u) + R (y' - u')),    M y'' + D y' = F - N

u the string's vertical displacement under the bow, F the player's `bow_force_n`. One choice needs
saying: F is read as the force the player holds on a string at rest, so y is the stick's departure
from the place that holds it (the hair's own compression and the string's static yield y_s are
fed forward). Read the other way (F as the hand's push on a free stick) every force ramp the
player prescribes would ring the stick at full depth: the player's ramps were fitted as contact
forces. Everything the string and the stick's inertia do around that is kept: the bounce mode, the
string's vibration working against the hair, the hop.

- Files: `tutti/strings/violin/engine.py` (`Bounce`, `simulate(bounce=)`, the output `normal_n`),
  `tutti/strings/violin/engine_rust.py`, `crates/tutti-strings/src/bowed.rs`,
  `crates/tutti-py/src/lib.rs`. Off unless a `Bounce` is passed; nothing else changes (the violin's
  anchor, stick, pizzicato, engine and the bass's tests pass as before).
- Tests: `tests/strings/test_bowed_rust.py::test_the_bows_bounce` (Python and Rust agree under the
  point bow, the ribbon, and a bow thrown off the string), `tests/strings/test_violin_bounce.py`
  (both engines: a bow at rest holds the player's force to 0.5 %; the stick rings at the series
  formula's frequency and within 0.3 Hz of Guettler's).
- Against the source (`fable_bass_bounce.py mode`): Guettler's bow (J 0.0053 kg m^2, 60 N of hair
  over 0.65 m) at 0.35 m of hair is 43 g on 371 N/m, 14.75 Hz on a rigid string (his 14.7); in the
  engine on our violin's strings with the bow 36 mm from the bridge it rings at **13.16 Hz on the G
  and 13.75 on the E (his 13.0 and 13.7)**.

The bass bow's numbers (`fable_bass_bounce.py bass`; J 0.0109 kg m^2, 93 N of hair over 0.56 m, all
provisional as `bass.PROFILE` has them; the strings' static stiffness at 100 mm is 3300-3600 N/m):

| hair from the frog | mass at the contact | hair's stiffness | bounce on a rigid string / on the strings |
|---|---|---|---|
| 0.10 m | 1092 g | 1137 N/m | 5.1 / 4.5 Hz |
| 0.28 m (the middle) | 139 g | 667 N/m | 11.0 / 10.1 Hz |
| 0.46 m | 52 g | 1137 N/m | 23.6 / 20.5 Hz |

Provisional in the study (`fable_bass_bounce.bounce_of`): the place on the hair is held at the
middle (a stroke travels the hair: the engine holds one place); the Q is A & G's hand-held 17, of
which the hair's own loss is their steel axis' Q 40 (all of it given to the hair: an upper bound);
the second polarization's coupling at the bridge c 0.3 is the violin's study value (no measured
bass), swept to 1.

**The held E2** (`fable_bass_stutter.py sim --set bounce`, on round 4's pick):

| | the hair's force, of the player's | off the string | chunks | shimmer |
|---|---|---|---|---|
| his E2 in the phrase | | | -6.3 dB | 0.74 |
| round 4's pick, no bounce | 1 | | -9.8 | 0.27 |
| the second polarization alone (c 0.3) | 1 | | -11.6 | 0.23 |
| the bounce, c 0 / **0.3** / 1 | within 0.1 / **0.5** / 2.2 % rms | never | -11.9 / **-10.0** / -14.7 | 0.28 / **0.25** / 0.26 |
| near the frog / near the tip | 0.7 / 0.6 % | never | -9.7 / -12.7 | 0.28 / 0.25 |
| c 1, the hair 3 x / 10 x stiffer | 2.3 / 2.4 % | never | -11.5 / -11.0 | 0.26 / 0.25 |

The bow does not hop with the string. The reason is in the model's physics, not its numbers: the
bow drives the string along the hair; the string's motion against the hair (the vertical
polarization) is fed only through the bridge, whose motion is small against the string's, and the
hair's own spring detunes that polarization from the note that drives it. Ten times stiffer hair
changes nothing because stiffer hair also pins the string. (Not modelled, and the one further path
I can name: the friction's pull changes the hair's tension either side of the contact, which
changes the hair's press by about F_friction (L - 2 r) / (T L) of itself: zero at the hair's
middle, up to ~7 % near the frog or the tip, its sign turning with the bow's direction. Small, and
at the string's frequency.)

**The phrase** (`fable_bass_phrase.py sweep --set bounce`, round 4's pick without the top end's
noise, three seeds; faults of 19):

| | faults (seeds 7, 1, 2) | the hair's force, of the player's (1-99 %) | its ripple |
|---|---|---|---|
| no bounce (round 4) | 4, 5, 4 | | |
| the second polarization alone | 5, 5, 8 | | |
| the bounce (the middle, Q 17, c 0.3) | 4, 8, 8 | 0.94-1.07 | 10.6 Hz |
| c 1 | 3, 4, 9 | 0.92-1.08 | 10.6 Hz |
| a firm hand (Q 5) | 4, 5, 5 | 0.94-1.07 | 10.6 Hz |
| near the frog (0.12 m) / near the tip (0.44 m) | 4, 6, 6 / 4, 6, 8 | 0.94-1.08 / 0.92-1.10 | 5.1 / 18.4 Hz |

In a phrase the bounce does act: every change of the player's force rings the stick, a ripple of
about 6 % at the bounce mode (10.6 Hz at the hair's middle; the series formula says 10.1), and the
hair is off the string 0.05 % of the time (at the notes' joins). It does not help the notes settle
(4-9 faults against 4-5; within the seeds' scatter, if anything worse), and in the takes
(`phrase5_3`, `phrase5_5`) it leaves the top band's ripple where it was. So: built, sourced,
tested, and kept as an option; not adopted, not the stutter.

### What the stutter is, measured on his phrase

The level of each band inside each of his notes (the envelope, less its slow shape), as the size
of its ripple against the ripple's rate (16 notes of the phrase, his against round 4's pick):

| ripple at | 4 | 6 | 8 | 10 | 12 | 14 | 16 | 20 | 30 Hz |
|---|---|---|---|---|---|---|---|---|---|
| his, 2-8 kHz | 16 | 14 | 11 | 9 | 8 | 7 | 6 | 5 | 5 % |
| ours (`phrase4_2`), 2-8 kHz | 10 | 6.5 | 4.7 | 4.4 | 2.9 | 2.7 | 3.2 | 3.8 | 4.3 % |
| ours with the bounce (`phrase5_3`) | 8 | 6 | 5 | 5 | 4 | 5 | 4.5 | 3.7 | 3.3 % |
| **ours, the grain uneven 0.4 (`phrase5_6`)** | 18 | 20 | 14.5 | 12 | 11 | 10 | 9 | 7 | 3.6 % |
| ours, the grain uneven 0.7 (`phrase5_8`) | 24 | 27 | 22 | 19 | 17.5 | 15 | 11 | 9 | 4.7 % |

His top band wanders about twice as much as ours from 4 to 20 Hz, falling smoothly with the rate:
no peak at a bounce mode's 10-14 Hz (a stroke travelling the hair would smear one, but there is no
hump either). That is a slow, irregular wander of how much noise the sliding makes. The candidate:
the rosin is not even along the hair, so as the bow travels the friction noise's level wanders
(0.28 m/s puts 2-12 Hz at 2-14 cm of hair). In the model: the grain (`Controls.rosin`) times
1 + depth x a 2-12 Hz wander (`player._wander`, seeded), the same on every contact point. Round 2's
"patchy rosin" was a different thing (a slow wander of the friction itself, before the top end's
noise existed) and did not help; this one only makes the noise's level uneven.

The held E2 (`fable_bass_stutter.py sim --set grain`):

| | crest | width | chunks | shimmer | alt |
|---|---|---|---|---|---|
| his E2 in the phrase | 3.2 | 0.23 | -6.3 dB | 0.74 | +0.73 |
| his single E2s (mf) | 2.7-3.1 | 0.25-0.27 | -8.4, -9.0 | 0.34-0.60 | +0.51-0.82 |
| round 4's pick | 4.6 | 0.16 | -9.8 | 0.27 | +0.47 |
| the grain uneven 0.3, 2-12 Hz | 4.0 | 0.17 | -0.7 | 0.44 | +0.72 |
| the grain uneven 0.4, 2-12 Hz | 3.8 | 0.20 | +1.0 | 0.62 | +0.74 |
| the grain uneven 0.6, 2-12 Hz | 3.6 | 0.22 | +2.4 | 0.68 | +0.75 |
| the grain uneven 0.6, 4-30 Hz / per point | 3.8 / 4.0 | 0.19 / 0.17 | -1.0 / -6.0 | 0.49 / 0.32 | +0.23 / +0.37 |

Every one of the tick's measures moves to his (shimmer and "alt" land on his; the crest and width
most of the way), but they do not agree on one depth: "chunks" overshoots his by 5-7 dB at the
depths that give his shimmer (0.3-0.4), and the phrase's ripple at 0.4 is a little over his (20
against 14 % at 6 Hz). The measures' best guess is ~0.3; the takes are at 0.4 and 0.7 so the ear
can place it. The depth has no source (provisional: no measured rosin along a hair). The notes
flagged are unchanged (3 of 19 with and without it on the 36 mm ribbon).

### The finer ribbon

The ribbon's contact points sit two grid spacings apart at least, and the bass strings' spacing is
set by their loss, so it shrinks only as the square root of the step: 3.0-3.9 mm at 96 kHz (3
points in 18 mm), 2.1-2.7 mm at 192 kHz (4-5), 1.5-1.8 mm at 384 kHz (5-7). So the finer ribbon is
the engine run at 4 x its rate (`fable_bass_phrase.py`'s `oversample`: the controls brought up, the
outputs brought down; a study wrapper, the engine itself untouched). It costs little (nine
phrases in ~2 min), and each note's sustained sound comes out the same as at 96 kHz (level within
0.5 dB, odd share within 0.03); the attacks differ as they do between seeds (a note or two 50 ms
earlier or later).

The slip counter cannot be compared across rates (at 4 x it reads most E-string notes as slipping
several times a period where their audio is unchanged: the finer steps resolve the ribbon's points
slipping one by one). Within the 4 x rate it can (`sweep --set fine`, three seeds, faults of 19):

| at 4 x | faults | of which slips off |
|---|---|---|
| 18 mm on 3 points (today's ribbon) | 14, 17, 14 | 12, 12, 11 |
| **18 mm on 6 points (the finer ribbon)** | **12, 11, 14** | 9, 8, 10 |
| 36 mm on 6 points (round 4's pick) | 12, 12, 13 | 9, 8, 9 |

So to the question asked: yes, six points in the real 18 mm score what the 36 mm ribbon scores.
The count follows the number of points, not the width.

But the count is the slip counter's. On the audio alone (the notes flagged against his: late,
weak, rough, breaks; every round 4 sweep re-read, three seeds each):

| rate | ribbon | points | notes flagged (seeds 7, 1, 2) | mean |
|---|---|---|---|---|
| 96 kHz | 12 mm | 2 | 5, 5, 3 | 4.3 |
| 96 kHz | 18 mm (today's) | 3 | 3, 5, 5 | 4.3 |
| 96 kHz | 24 mm | 4 / 3 | 3, 5, 3 / 3, 5, 4 | 3.7 / 4.0 |
| 96 kHz | 30 mm | 4 / 5 | 4, 5, 3 / 3, 5, 5 | 4.0 / 4.3 |
| 96 kHz | 36 mm | 6 | 3, 4, 3 | 3.3 |
| 384 kHz | 18 mm | 3 | 3, 6, 4 | 4.3 |
| 384 kHz | 18 mm | 6 | 4, 4, 5 | 4.3 |
| 384 kHz | 36 mm | 6 | 4, 6, 6 | 5.3 |

**Round 4's finding is corrected here**: its "5, 9, 8 at 18 mm against 4, 5, 4 at 36 mm" counted a
note at fault when either its audio or its slips were off, and the ribbon's whole gain was in the
slips. On the audio no ribbon is better than another by more than the seeds differ. The flagged
notes are mostly the same three everywhere: C3 (100 ms late), the second F#1 (200+ ms late), C#2
(weak: the body). This is the lesson already in the memory (judge notes on the audio, not the
slips), and I broke it by adding the slips to the count.

For the ear the direct pair is `phrase5_1_real_ribbon_3_points` against
`phrase4_2_wide_ribbon_more_top` (the same but for the ribbon: 3 notes flagged each), with
`phrase5_2_real_ribbon_6_points` for the finer ribbon (6 flagged on this seed: three more notes
80-140 ms late). The wide ribbon does one audible thing: it takes ~2 dB off 2-8 kHz (a 36 mm
contact averages the string's short waves), which may be part of why it was preferred with the
top end at 8 x.

### Where this leaves the search

- The stutter: the uneven grain is the first thing that reaches his measures on both the held note
  and the phrase. For the ear: `phrase5_6` against `phrase4_2` and the reference.
- The notes that still don't settle are three, and none is the bow's contact: C3 and the second
  F#1 speak late in every variant of ribbon, rosin, bounce and rate (the left hand's timing on the
  slur to C3 is unexamined; the F#1 is a slurred crossing onto a string at rest), and C#2 is the
  body's 69 Hz hole (the radiation fit, steps 2-4 below).
- The wide ribbon is not needed by any audio measure; if the ear agrees on `5_1` against `4_2`,
  the bass keeps its real 18 mm and nothing is owed to a finer grid.
- The bounce stays in the engine as an option (it is what a spiccato or a ricochet on the string
  would need: the same stick and hair, there already as a precomputed pulse in `player.py`).

## Round 4: looking for control (2026-12-09)

The user on round 3: `top_3_sliding_noise_8x` has the closest top end; `phrase3_3_grip_top_end_sticky`
is the best phrase; its stutter is not yet the reference's ("does it have the bounce from 3d yet":
no); "it's still quite out of control, the notes have trouble settling".

Every lever below was run on the user's pick without the top end's noise (the grip, cold friction
1.4), three seeds each, scored on the audio against his notes (`fable_bass_phrase.py sweep --set
...`; faults of 19 per seed):

| | faults (seeds 7, 1, 2) |
|---|---|
| the pick, 18 mm ribbon on 3 contact points | 5, 9, 8 |
| **the strings' torsion** (off in the bass; the E's first torsional mode 294-465 Hz, Q 17: WSW10, BSW05; impedance 2 x Z0 provisional) | 10, 9, 10 |
| torsion: softer (1 x Z0) / stiffer (4 x) / Q 8 / the ratio's ends | 9-11 / 7-8 / 9-10 / 7-12 |
| the hair half as stiff / twice | 13, 14, 13 / 7, 9, 7 |
| more string loss at 2 kHz (A, D, G to 0.25 / 0.17 / 0.35 s) | 9, 9, 7 |
| force x 1.15 / speed x 0.85 | 8, 11, 8 / 10, 7, 10 |
| ribbon 12 mm | 10, 10, 8 |
| **ribbon 24 mm (4 points)** | 5, 6, 5 |
| ribbon 24 mm on 3 points / 30 mm on 4 / 30 mm on 5 | 3, 7, 8 / 5, 6, 6 / 5, 6, 7 |
| **ribbon 36 mm on 6 points** | **4, 5, 4** |
| a slurred crossing nearly stopping (0.2 x speed) / with a bite 2 x, 3 x | 5, 7, 6 / 7-8 / 7-10 |
| a new bow at every crossing | 4, 6, 7 |
| the body's low peaks moved in the simulation (A0 66, T1 112 Hz) / and P119 to 150 | 6, 5, 10 / 8, 8, 9 |

- **Torsion is ruled out** as the missing stabiliser: with the sourced values it is worse on every
  seed, as the cello found (CELLO_PLAN.md "The friction law").
- **The ribbon is the lever.** Wider and on more points, the phrase settles on every seed; softer
  hair and a narrower ribbon are the worst. That fits round 1's finding from the other side: the
  model's ribbon is 3 contact points, each carrying a third of the force, where a real ribbon has
  about 90 hairs. 36 mm is not a real bow's width (provisional: 16-20 mm); it stands in for the
  spread a real ribbon has. The honest build is more contact points inside the real width (points
  between the grid's nodes: an engine change, Python and Rust, the user's call). The violin and the
  cello share the 3-4 point ribbon.
- **Moving the body's low peaks under the string does not help control** (it puts the open G
  beside T1 instead). The second F#1's "late" in every take is partly my measure: his C#2 before it
  shares its harmonics, ours is 9 dB weak and our F#1 8 dB strong against his (the body's
  radiation), so half level comes late. The body still needs its fit for the tone and those levels.
- With the top end's noise on, my count no longer separates the ribbons (6, 6, 6; the noise also
  confuses the slip counter on the E string): round 4's takes are for the ear.

**The bounce.** Not in the model, and the nearest thing that is does little. The engine has an
unused option where the friction drives the bow stick's modes, which modulate the bow's force
(`engine.Stick`; a violin bow's modes 59, 157, 169 Hz, Q 30: Askenfelt & Guettler 1998; a bass
bow's are not measured). On the bass the notes sit among those modes, but on the held E2 it moves
nothing at any gain from 0.02 to 0.4 per newton (the tick's fluctuation -12 to -13.7 dB, spread
0.21-0.23, against -11.9 and 0.22 without it): the modes are narrow and the drive periodic. What
the user means, the hair pressed by the string's own up-and-down motion, needs the bowed string's
vertical polarization joined to the bow's force: an engine change in the violin's files, the
user's call. Worth noting first: with the user's pick the held E2's tick already fluctuates
inside the real basses' range (-11.9 dB; theirs -1 to -16), so what the ear still misses against
the reference may be the body's top (the curve stops at 4.2 kHz) more than a new mechanism.

Listening, round 4: `phrase4_1_wide_ribbon`, `phrase4_2_wide_ribbon_more_top`,
`phrase4_3_ribbon_24mm` beside `phrase3_3_grip_top_end_sticky` and `phrase_ref`.

## Round 3: the notes on the audio, the top end, the bow's hop (2026-12-09)

The user on round 2: the bassist's bowing is the best take, but "we still have weak sounding notes
that aren't sounding properly. 18/19 notes is definitely wrong"; the patchy and sticky rosin
didn't help (both dropped); is the stutter just our missing top end sounding at the string's
frequency, the bow perhaps hopping with the string; are the curves killing the top end?

**Round 2's "18 of 19" was wrong, as the user heard.** It counted the string's slips, which says
nothing of a note that slips once a period but late, quietly or under a body resonance. Judged on
the audio against his own recording, note by note (`fable_bass_ear.py`: level, time to speak, odd
harmonics' share, roughness), round 2's take has faults on 9-10 of 19 notes. Three separate causes:

1. **Notes speak late.** His notes reach half level within 0-60 ms of the onset. Round 2's gentle
   turns took 100-290 ms on 8 notes: the string's own attack is too slow for a 0.45 s note
   (0.44 m/s^2 on the E string).
2. **The low F#, F and A sound an octave up because of the body, not the bow.** At the bridge
   every note is a normal sawtooth (odd harmonics 0.65-0.81 of the power, a sawtooth's 0.75). In
   the radiated sound the two A1s and A#1 fall to 0.04-0.07 and F#1 / F1 to 0.26-0.33: their second
   harmonics (110, 117, 92, 87 Hz) sit on P119 and T1 (94 Hz), which over-radiate (the audit). His
   F#1 is 0.56. No bowing can fix these.
3. **C#2 is 6-10 dB weak in every take**: 69 Hz, between A0 and T1, where the three basses want
   +11 to +15 dB. The body again.

**The grip.** What makes notes speak on time is how bassists actually start one: a quick turn
(the violinist's 7.6 m/s^2 after all) with the force starting at 3 x the note's and eased off over
0.15 s (`LEGATO_BITE`), which is Guettler's rule read the other way (the acceleration a string
accepts grows with the force). With half speed through crossings and a new bow where a crossing
skips a string: faults on 5 notes (6-9 on four other seeds; today 11, round 2's bowing 9), late
notes 2 (today 6, round 2's 8). Not clean yet, and touchy: neighbours (bite 2.5, 3.5, 4, 5, faster
turns, a bow a note, a bite landing on a new string) give 5-10. What stays late in every variant:
C3 (slurred on the G string, 100 ms) and the second F#1 (a slurred crossing onto the E string,
170-300 ms). A stickier rosin (1.4) with the grip: 5-6, no clear gain.

**The curves are not killing the top end; it is missing at the source.** Octave bands of the
phrase against his: with or without the curve our 8 kHz octave is 10-12 dB under his and the
16 kHz one 18-24 dB under; 63 Hz to 4 kHz are within about 5 dB. In his recording the 8 kHz octave
is as strong as the 4 kHz one (+0.4 dB on the held E2; the real basses -7.6 to +3.3); ours falls
14.2 dB from one to the other. The model has no source there: the string's loss law (two points,
rising as f^2) gives the D string a T60 of about 13 ms at 8 kHz, one period of E2, and the grain's
band stops at 1 kHz.

**So the user's reading of the stutter is very likely right**: his top end is broadband friction
noise as strong as the 4 kHz band, and at 41-82 Hz the ear hears it once a period, as pulses. A
source that fits: noise made by the rosin's roughness passing under the string, so only while the
string slides and growing with the sliding speed (about 3 m/s in the slip: 0.3 mm of roughness is
10 kHz). The engine has that option, off (`BowModel.rosin_slip_v_m_s`, after Ben Abdelounis et
al. 2010). With the grain moved to 3-12 kHz at 4-8 x the violin's level the held E2's 8 kHz octave
comes to -3 to -7 dB under its 4 kHz one, inside the real range, the note stays Helmholtz and
keeps its tick. On the phrase at 4 x: the 8 kHz octave -1.2 dB against his, at a cost of 3 more
faulty notes (8). Level, band and exponent are provisional; the ear decides whether it is his top
end or hiss.

**The bow's hop.** In ordinary bowing the model has one polarization (along the bow) and the
bow's force is the player's, prescribed: the bow cannot hop with the string. The pieces exist (a
vertical polarization for plucks and the struck bow, a bouncing bow for spiccato) but are not
joined for a bowed note. The idea is physical: the low E moves about 6 mm side to side under the
bow, and any vertical share of that presses on the hair's stiffness. But a hop at the string's own
frequency repeats every period, so it would reshape the wave (the tick), not add a new sound; the
missing top end above is the larger and cheaper thing. Joining them is an engine change in the
violin's files (Python and Rust): the user's call, after the top end is heard.

**The body probe did not work as a shortcut.** Moving the low peaks to an ordinary bass's
(A0 66, T1 112, P119 to 150 Hz; A82, B04) and cutting the plates' areas, as an EQ on a finished
take, moves the octave fault from the F's to D2 (its second harmonic lands on the moved mode) and
fits his note levels worse than the curve alone (5.5 against 3.8 dB rms). The body needs the fit
(steps 2-4), not a swap.

Listening, round 3 (`reports/strings/bass/fable/`, the README's "Round 3"): `phrase3_1_grip`,
`phrase3_2_grip_top_end`, `phrase3_3_grip_top_end_sticky` beside `phrase_ref`;
`top_2_sliding_noise_4x`, `top_3_sliding_noise_8x` beside `stutter_1_today` and `E2_ref`.

What this changes in the plan: the body fit (steps 2-4) is now also the fix for three of the
phrase's wrong notes, so it comes first; then the attack (the grip, and a bite at a slurred
landing on the E string) judged with `fable_bass_ear.py` on several seeds, never on slips alone;
then the top end's level by ear.

## Round 2: the user's first listening, the phrase's octaves, the stutter (2026-12-09)

The user's verdicts on round 1:

- `noise_3` and `noise_4` are hard to tell apart. So moving the noise into bursts is not what the
  ear follows: **item 6's measure (the noise's duty over the period) is withdrawn**, and with it
  the ribbon build (step 7).
- `noise_2` (one contact point) is "weird and flangy": one point is out.
- Both body curves are better on the phrase; his still has "more of a scoop in the middle with a
  nicer top end ... and a rich bass". That is steps 2-4 (the radiation), still to do.
- His bow "sounds like it's slipping across on chunks rather than continuously, almost like a
  consistent evenly spaced stutter". Is the bass's rosin (soft, sticky, "taffy") the cause, and
  would it save the notes?
- The phrase "still is jumping an octave in places which makes it hard to judge".

### The phrase's octaves are the violinist's bowing on bass strings (`fable_bass_phrase.py`)

Judged on the string's own motion (slip-to-slip intervals in each note's last 60 %): at today's
defaults 11 of 19 notes settle. Every failure is the same kind, several slips a period (the octave
or twelfth up), and it starts at a bow change or a string crossing and never recovers inside a
0.4-0.6 s note. The first four notes (one string, one bow, from rest) are always right.

The cause is in the controls, not the string:

- **A bow change inside the phrase reverses the bow in 40 ms, about 8 m/s^2.** That is
  `player.CHANGE_ACCEL` 7.6 m/s^2, the CNSM violinist's measured median, used as a floor. The
  phrase's first note leaves rest at 0.7 m/s^2 on the A string, because the attack from rest is
  already scaled per string by Guettler's rule (`bass.ATTACK_STRING`: E x 0.29, A x 0.54). The
  floor undoes that at every later turn.
- **A crossing lands the bow at full speed (0.3 m/s) on a string at rest**, the force rising in
  about 20 ms, under one period of E1. The crossing's timing is the violin motion capture's.
- **Slurs run across strings that are not neighbours** (A to G over the D, G to E over two): the
  stroke planner slurs four notes whatever the strings.

What each lever does (notes settled of 19; seed 7):

| | settled |
|---|---|
| today | 11 |
| bow force x 1.2 / x 1.4 / x 1.7 | 14 / 15 / 13 |
| bow speed x 0.85 / x 0.7 | 15 / 16 |
| bow 15 % farther from the bridge | 13 |
| one contact point, two | 9, 9 (no help) |
| cold rosin friction 1.4 / 1.6 (today 1.2) | 14 / 15 |
| rosin softening over 0.7 x / 0.5 x the kelvin | 10 / 8 |
| sticky 1.6 and soft 0.5 together | 6 |
| the turn's floor off (each string's own attack) | 12 |
| + a new bow where a crossing skips a string | 17 |
| + the bow at half speed through a crossing | **18** (17, 17, 17 on seeds 1-3) |
| that + cold friction 1.4 / 1.6 / 2.0 | 17 / 17 / 6 |
| a bow a note (with the floor off) | 14 |

So: **the bassist's bowing fixes the notes; the rosin does not need to change for them.** A
stickier cold grip helps the violinist's bowing a little (11 -> 14-15) and adds nothing once the
bowing is right; a softer rosin (the friction giving way over fewer kelvin) makes it worse; very
sticky (2.0) wrecks it. The one note still failing in most runs is the second F1 on the E string
(0.41 s, a new bow after a leap from the D). Cost to listen for: the E string's own attack is slow
(0.44 m/s^2), so low notes after a turn start gently and may speak late.

All three rules are general (they apply to any piece), and none needs an edit to the violin's
files: `CHANGE_ACCEL` and `CROSS_SPEED` are profile values, and the stroke rule can be planned in
`bass.perform_plan` (plan once for the strings, cut the strokes, plan again: as the study does).
They change the bass's defaults, so they are the user's call after listening.

### The stutter is the tick's unevenness, and ours is perfectly even (`fable_bass_stutter.py`)

Measured on the whole top band (2-8 kHz, harmonics and noise together), not the noise alone:

| held E2 | half the band's power in this share of the period | the tick's fluctuation at 4-30 Hz, dB re the tick itself | period-to-period spread |
|---|---|---|---|
| his, in the phrase | 0.23 | -6.3 | 0.74 |
| his isolated E2s (4) | 0.19-0.28 | -7.6 to -12.5 | 0.21-0.60 |
| Iowa's two basses (5) | 0.17-0.25 | -1.0 to -16.2 | 0.25-1.05 |
| ours today | 0.12 | -19.7 | 0.16 |
| ours, session 3's matched (grain 3 x) | 0.33-0.39 | (the tick is buried) | 0.23-0.26 |

Every real bass has one tick a period whose strength wanders, in runs of several periods (the
period-to-period correlation is positive, +0.2 to +0.9). That fits the user's words: evenly
spaced, in chunks. Ours ticks identically every period, sharper than any real one, and session
3's grain did not roughen the tick, it covered it with a steady hiss. That is why round 1's pair
sounded alike: both had the hiss.

What moves it, on the held E2 (all stay Helmholtz):

| | the tick's fluctuation at 4-30 Hz | spread |
|---|---|---|
| today | -19.7 dB | 0.16 |
| cold friction 1.4 / 1.6 / 1.8 | -17.2 / -14.2 / -11.6 | 0.15 / 0.14 / 0.23 |
| softer (0.7 x the kelvin) | -18.7 | 0.22 |
| the grain at the violin's level (4 x today's) | -16.5 | 0.20 |
| **the friction wandering slowly along the hair, 5 / 10 / 20 % rms** | -15.3 / -12.3 / -7.0 | 0.18 / 0.21 / 0.36 |
| 20 % with cold friction 1.6 | -4.6 | 0.42 |
| the bow force wandering 10 % (today's tremor is 2 %) | -9.8 | 0.29 |

**On the taffy rosin:** it is half right. A stickier grip does move the tick toward the real
basses' unevenness (-19.7 to -11.6 dB at 1.8), but slowly, and past 1.6 it costs the notes. What
gets there directly is a rosin that is *uneven along the hair*: the friction wandering 10-20 % over
1-7 cm of hair (4-30 Hz at the bow's speed). A soft, tacky rosin on coarse black hair plausibly
coats in patches, so this may be what "taffy" is in the model's terms; that is an interpretation,
and both values are provisional (no bass rosin or hair is measured in any source on disk). The
cost: at 20 % the patchy rosin unsettles the phrase's short notes (18 -> 13 of 19; with friction
1.6 on top, 6). So the level, or how the bowing copes with it, is still to find; the ear on the
held note comes first.

### Listening, round 2

In `reports/strings/bass/fable/` (the README's "Round 2" has the tables):

- `phrase_ref`, `phrase2_1_today`, **`phrase2_2_bassists_bowing`** (takes 3 and 4 add the patchy
  and the sticky rosin; 5 is take 2 without the body curve).
- `E2_ref`, `stutter_1_today`, `stutter_2_sticky_rosin`, **`stutter_3_patchy_rosin`**,
  `stutter_4_patchy_sticky_rosin`, `stutter_5_arm_tremor`.

### What changes in the plan below

- Step 1 is done (the verdicts above). Steps 6 and 7 are replaced: steer the top end by the
  tick's unevenness (`fable_bass_stutter.measure`), not the noise's duty; no ribbon build.
- New, first, if take 2 sounds right: adopt the bassist's bowing (the three rules) as the bass's
  default, then re-check the tone set and the listening set (attacks on the E string).
- Then the body (steps 2-4): the scoop, the top and the bass the user still hears in his.
- The patchy rosin's level and the notes' stability with it, if the ear picks it.

## The answer

1. **The notch is not missing from our bow. It is a hole in his bass near 500 Hz, and the target
   was misread.** His E2 has one deep hole, at h6 (494 Hz): h12 is mild, h18 and h24 are not below
   their neighbours. The hole is there in all 14 of his isolated E2s from ppp to ff (a bow at 1 / 6
   at every dynamic is not how anyone plays), and 15 of his 23 mf notes have a hole at 440-560 Hz
   whichever harmonic lands there (h6 on F2, h4 on B2 and C3, h3 on F3). That is a function of
   frequency: a body mode or the microphone's place (Pätynen & Lokki 2010 print the bass's
   radiation at 500 Hz as a figure of eight). With his body's curve removed, 428 of his notes show
   no comb beyond chance. **Keep the thermal law, drop the bow-at-1 / 6 target and sweep 3's
   result for the friction curve** (the curve scored better on paper because a string notch was
   imitating a body hole on one note).

2. **Why the thermal law fills a node harmonic, for the record: it is the law's own physics, not
   an artefact.** A harmonic with a node under the bow cannot be driven through the string's
   resonance, but the friction force's component at that harmonic still pushes the bridge
   directly, as a lever: (1 - beta) x the friction force's harmonic. The simulation follows that to
   within 10 % in level and a few degrees in phase. Under the thermal law the friction force is
   high at release (a cold contact) and low through the slip and at capture (a hot one), so the
   force has a large step once a period and every harmonic of it, node or not, reaches the bridge.
   The friction curve's slip force is flat, so its node harmonics are 13 dB down. It scales with
   bow force (the dip is -4.7 dB at 0.4 x the force, -1.0 at 0.8 x, +1.4 at 1 x) and not with the
   heat disc's size (a disc 400 x smaller in force, W03 or g04: the dip stays within -1.4..+0.8 dB).
   There is no sourced change that keeps the hysteresis and removes the step, because the step is
   the hysteresis. None is needed.

3. **The harmonic shape is the body, and specifically its radiation.** Fitting what our harmonics
   miss as a function of frequency predicts left-out notes better than a function of harmonic
   number, on all three real basses (5.6 dB against 6.1-6.6 dB; a tilt alone 6.1-6.7). The
   missing curve is nearly the same for the Philharmonia bass and both Iowa basses (correlations
   +0.79 to +0.84), so what they share is our model's error, not his instrument: our body radiates
   **11 dB too much at 120 Hz, 8-18 dB too much at 214-269 Hz, and 11-15 dB too little at
   67-76 Hz.** The audit found the cause independently (item 5).

4. **Inverting his body from many notes is sound, and bounded.** 547 of his isolated notes give a
   body curve that predicts the phrase E2's god EQ with r +0.70 (+0.66 with every E2 file left
   out), and takes the error from 5.8 to 4.2 dB. The curve stops improving at about 4.6 dB on
   left-out notes however fine the bins: that floor is his own take-to-take scatter. So a physical
   body can reach about 4.5 dB against any one of his notes and no further; the "god" take's last
   decibels are that note's accidents. Use his curve as a listening reference and a hold-out,
   never as the model's body (it is his bass and his microphone in one). Fit the model to what the
   three basses share.

5. **The audit: no factor of 2 in a force, a tension or the admittance's axis. Three values in the
   radiation are wrong against their sources, and they explain item 3.**
   - **P119 and P237 radiate as if they were breathing modes.** Their areas come from a rule
     (area per kilogram, the cello's A0's), which gives P119 the largest area on the instrument.
     GBA08 prints the same bass's bridge-force-to-sound-pressure curve (Fig. 8), which the build
     does not use: against it the model is +11 dB at 125 Hz and +15 dB at 250 Hz (read by eye,
     +-2 dB: provisional until digitized). Brown 2004 names exactly these as "blind" modes: high
     mobility, low radiation, near 100, 175, 230-250 Hz.
   - **The low peak is in the wrong place for these basses, more than at the wrong level.** The
     recordings want +11 to +15 dB at 67-76 Hz. But against Fig. 8, its own bass, the model is
     only 3.4 dB short at 63 Hz and right at 80 Hz. So the air mode's level is roughly right for
     GBA08's bass; that bass is a large five-string (A0 63 Hz, T1 94 Hz) and the references are
     ordinary basses whose low peaks sit higher (A82, B04: A0 65-67, T1 110-115 Hz). The fitted
     law's small air term (0.057) is a second suspect, not the first.
   - **The bridge top (60 g, 550 Hz, Q 1) and the radiation law's rising areas are two
     compensations stacked.** The top was made heavy and dead in session 1 to tame a 630-1000 Hz
     hump that turned out to be the first fit's artefact (session 2's per-note normalisation fixed
     it). It leaves the admittance above 700 Hz a bare 60 g mass, and the law makes up for it with
     statistical areas rising 16 x from 140-300 Hz to 2.4-4.8 kHz, its knee at its 12 kHz bound.
     Neither is sourced. The cello's top is 8.9 g, 1093 Hz, Q 2.1.

6. **The scratch: what separates his noise from ours is when in the period it sounds, not how
   much there is.** His noise above 2 kHz comes in one burst a period, at the waveform's tick:
   half of it sits in 0.27 of the period at 2-4 kHz and 0.17 at 4-8 kHz. Both Iowa basses and his
   isolated notes do the same. Ours is spread over the period (0.30-0.41 and 0.32-0.34). No
   amount-of-noise measure separates them: by level, today's bass sits at the quiet end of the
   three real basses and session 3's matched take at the loud end. The cause in the model is the
   ribbon's 3 contact points creeping through half of the sticking phase; a one-point bow at
   today's settings pulses as his does (0.26 / 0.12). Two listening pairs test this by ear
   (below), and that test comes before any build.

7. **Three smaller findings that change what earlier sessions concluded.**
   - At today's defaults the rosin grain (0.25 x) does nothing audible: the noise measures are
     identical with the grain at 0. Today's noise is the ribbon's creep and the arm's tremor.
   - The handoff's probe rows "thermal, ribbon" and "thermal, one point" at 5 mm were the same
     run: a 5 mm ribbon is one contact point on the D string (the grid is 3.4 mm). "It is the law,
     not the ribbon" was still right (shown here with a real one-point run), but not by that row.
   - The fixed-comb NHR that set session 3's grain target counts pitch wobble as noise. Measured
     on a note warped to constant pitch, session 3's matched take is at or above his in every
     band; the 3 x grain was fitted to one bass with a biased measure.

## Listening first

In `reports/strings/bass/fable/` (its README has the table):

- **`noise_3_session3_god_as_is` against `noise_4_session3_god_noise_in_bursts`**: the same take,
  the same noise power in every band, the noise moved into his window. If 4 loses the chalkboard,
  item 6 holds.
- **`noise_1_session3_god` against `noise_2_today_1_point_grain_x3_god`**: the model making the
  pulsed noise itself (one contact point).
- **`E2_ref`, `E2_today_1_as_is`, `_2_three_basses_curve`, `_3_his_body_curve`** and the same on
  the phrase: how far a curve of frequency alone carries today's default toward him.

## The evidence

### The notch (`fable_bass_node.py`, `fable_bass_split.py dip`, `fable_bass_comb.py`)

E2 on the D string, the bow at exactly 1 / 6 of the speaking length, mf, the Rust engine; forces
period-folded on the slip's start.

| | bridge h6 | lever's h6 | h12 | lever's | h18 | lever's | h6 under h5 / h7 |
|---|---|---|---|---|---|---|---|
| thermal (g04), ribbon | 261 mN | 296 | 234 | 234 | 150 | 138 | -1.0 dB |
| friction curve, one point | 70 | 109 | 80 | 75 | 105 | 104 | -13 dB |

The lever is (1 - beta) x the friction force's own harmonic; the phases are +169, +4, -173
degrees, the lever's alternating sign. Under the thermal law the contact runs from about 14 K over
ambient at release to 50 K in the slip, the friction coefficient from 0.8-1.2 down to about 0.2,
and capture happens hot with no step back up (`node_mechanism.png`).

What does not move it (`node_contact.png`): the heat disc's reference force 4 N down to 0.01 N,
the kernel W03 or g04 (all stay Helmholtz, the dip -1.4..+0.8 dB). What does: the bow force
(h6 140 / 261 / 359 mN at 0.4 / 0.8 / 1.0 x).

His recordings:

- The phrase E2: h6 -43 dB against h5 / h7 at -26; h8 and h9 are also at -41 (not node harmonics
  of 1 / 6); h18 and h24 not below their neighbours.
- His 14 isolated E2s, ppp to ff, three lengths: the h6 hole in every one, -10.4 to -20.3 dB.
- His 23 mf notes: 15 have a hole at 440-560 Hz, median -8.4 dB, at whatever harmonic is there
  (F2 h6, B2 and C3 h4, F3 h3: -13 to -17 dB).
- The comb, with the body's curve taken out, over 428 notes: the deepest every-nth-harmonic dip's
  median is -4.3 dB against -4.1 dB for the same notes with their residuals shuffled; 4 % of notes
  pass the shuffled set's 5th percentile.

Limit, stated plainly: the comb test cannot tell the two laws apart. The model's own notes bowed
off the nodes show no comb under either law (the thermal law 12 of 12 Helmholtz, median -3.4 dB
against a null of -3.4; the curve held Helmholtz on 4 of 12). So the recordings neither ask for a
notch nor forbid one; what they do say is that the one hole that started this is at a frequency,
not at a harmonic number. Whether a real bass bowed exactly at a node fills the harmonic as much as
the thermal model does is not measured in any source on disk (provisional, model knowledge: bridge
forces measured on bowed strings show node harmonics reduced, not absent).

### String or body (`fable_bass_split.py`, `fable_bass_bodymap.py`)

The model's bridge forces come from the tone set's cache (mf); the recordings are the
Philharmonia's mf notes and Iowa's two basses. A body or a microphone is a function of frequency,
a string or a bow a function of harmonic number; a tilt can be either (f = h x f0), so both models
start from level and tilt per note. Every third note left out:

| left-out rms, dB | tilt only | + body(f), sixth octaves | + string(h) |
|---|---|---|---|
| Philharmonia | 6.13 | 5.55 | 6.09 |
| Iowa 2001 | 6.69 | 5.62 | 6.59 |
| Iowa 2012 | 6.67 | 5.59 | 6.54 |

The three basses' body(f), taken against the model's radiativity, agree with each other: r +0.80,
+0.79, +0.84; each alone is 5.6-7.0 dB rms from zero, their differences from each other 3.8-4.3.
Their mean, the part the model owes to any bass:

| Hz | 67 | 76 | 120 | 151 | 170 | 214 | 240 | 269 | 1208 | 1709 | 1918 | 3044 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dB | +11.0 | +14.9 | -11.0 | +6.3 | +7.2 | -8.4 | -17.6 | -10.2 | +13.2 | +8.4 | +7.5 | +11.1 |

His body from many notes: 547 files (0.5, 1, 1.5 s, every dynamic, 44 pitches, 15,426 harmonics),
a level and tilt per note and one curve of frequency. Left-out rms: 5.74 dB with level and tilt
only, 4.94 at 6 bins an octave, 4.65 at 24, 4.59 at 48. Against the phrase E2's god EQ: r +0.70,
5.8 -> 4.2 dB; with every E2 file left out r +0.66, -> 4.4 dB. The phrase E2's fine structure
correlates +0.5 to +0.8 with his isolated E2 at any dynamic, about +0.25 with D2 / D#2 / F#2 by
frequency and about 0 by harmonic number: the fine structure belongs to the note's frequencies on
that bass, on that day.

Through today's default E2, harmonics against his: 6.9 dB as is, 5.6 through the three basses'
curve, 5.3 through his.

### The scratch (`fable_bass_noise.py`, `fable_bass_pulse.py`)

The measure, validated on synthetic notes (a known noise under a wobbling pitch: the warped NHR
within about 1 dB of the truth; gated noise reads 0.09-0.2, steady noise 0.33-0.43):

1. Track the period, warp the note to constant pitch (the fixed-comb NHR reads vibrato and drift
   as noise).
2. Split harmonics from the rest; NHR per octave band.
3. Fold the noise's power, per band, on the period. **Duty**: the share of the period holding
   half the noise's power. **Depth** of the once-a-period variation, and whether the burst falls
   within +-0.08 of a period of the waveform's steepest tick.

Warped NHR, dB, at 250-500 Hz / 0.5-1 / 1-2 / 2-4 / 4-8 kHz:

| | | |
|---|---|---|
| his phrase E2 | -13 / -13 / -6 / -1 / +6 | |
| his isolated E2, mf, 1.5 s | -19 / -10 / -6 / -1 / +6 | |
| Iowa 2001, sul D | -32 / -18 / -17 / -9 / -3 | the quiet end |
| Iowa 2001, sul A; sul E | -24 / -12 / -9 / -4 / +4; -24 / -13 / -10 / -2 / +6 | |
| Iowa 2012 (two) | -20 / -18 / -16 / -4 / +3; -17 / -16 / -10 / -6 / +4 | |
| ours today | -29 / -19 / -15 / -10 / -3 | at Iowa 2001's sul D |
| ours, session 3 matched (grain 3 x) | -17 / -16 / -6 / +2 / +5 | at or above his |

The amount is inside the real range either way. The timing is not:

| duty at 2-4 / 4-8 kHz | |
|---|---|
| his phrase E2 | 0.27 / 0.17 |
| his isolated notes | 0.23-0.28 / 0.13-0.17 |
| Iowa 2001 | 0.25-0.30 / 0.12-0.16 |
| ours today | 0.30 / 0.32 |
| ours, session 3's god (thermal) | 0.41 / 0.33 |
| ours, the friction curve's takes | 0.34-0.38 / 0.29-0.31 |

Real depth at 4-8 kHz is 0.5-0.72, ours 0.02-0.14; the burst is at the tick in 7 of 10 real takes
(`noise_fold.png`). Measures that do not separate real from ours: the share at half-harmonics, the
noise's slope (about -6 dB an octave in both), its peaks, the 2.5-5.5 kHz share.

Where it comes from, in simulation (E2, mf):

- The ribbon's 3 contact points each carry a third of the force and let go one at a time: a point
  is creeping in 0.46-0.50 of the sticking phase. One point: 0.01-0.04, and the duty at today's
  settings is 0.26 / 0.12 with the burst just after the tick.
- The grain does not pulse it in any form tried: slipping-only grain, bands 50-6000 and
  1000-8000 Hz, levels 1-3 x: duty 0.31-0.38.
- Session 3's matched settings spread the noise even with one point (0.39 / 0.34): the bow 1.7 x
  farther from the bridge and the D's 2 kHz T60 at 0.6 s.
- A softer hair (x 0.1, x 0.01) multiple-slips.

Reading: a real ribbon touches the string with about 90 hairs, each carrying about 1 % of the
force, so one hair's early slip is a hundredth of the event and they average (about 13 dB quieter,
by 1 / sqrt(N), than 3 points). Three points carrying a third each is a coarse ribbon, and the
violin and the cello use the same one. This is an interpretation from the simulations, not a
sourced result.

### The audit (`fable_bass_audit.py`)

| value | in the build | against its source | verdict |
|---|---|---|---|
| GBA08 Fig. 7's axis | 10 log10, 0 dB = 1 s/kg | the PDF's axis label says exactly that | right; the mode masses follow |
| mf bow forces at 0.28 m/s, 111 mm | E 8.2, A 5.9, D 4.3, G 3.2 N | N beta / (Z v) = 0.82 on every string, the cello's own number; under g04's maxima (18 / 13 / 10 / 7 N) | consistent, no factor error |
| P119's and P237's areas | -0.372 and +0.130 m^2 after the law (A0 +0.087, T1 +0.131) | GBA08 Fig. 8: model +7.5 dB at 100, +11.1 at 125, +15.1 at 250 Hz; three recordings: -11 at 120, -17.6 at 240; Brown 2004's blind modes | **wrong: an area rule on modes that barely radiate** |
| the low peak (A0, T1) | A0 63 Hz, T1 94 Hz, air 0.057 | Fig. 8: model -3.4 dB at 63 Hz, -0.2 at 80 (and +11.0 at 40, +3.4 at 50); recordings +11..+15 dB at 67-76 Hz; A82, B04: A0 65-67, T1 110-115 Hz | **right for GBA08's five-string, misplaced for the references' basses** |
| 400-500 Hz | | Fig. 8: model -7.4 / -12.1 dB | too little: the region the bridge's hump and the plate modes share |
| bridge top | 60 g, 550 Hz, Q 1 | A82: clamped first mode 620-900 Hz, in place a hump at 520-580 Hz; no mass, no Q | **unsourced Q and mass; made to tame a fit artefact since fixed** |
| the law above 700 Hz | areas rms 0.008 m^2 (140-300 Hz) to 0.131 (2.4-4.8 kHz); knee 12 kHz (its bound), slope -0.91 | the admittance there is a 60 g mass: 2.56 / 1.34 / 0.66 mm/s/N at 1 / 2 / 4 kHz | **compensating for the bridge** |
| thermal disc | 4 N, 500 um (violin 0.5 N, 177 um; cello 1.7 N, 326 um) | scaled with the whole bow force, though each point carries a third | inconsistent, harmless (the sweep above) |
| ribbon | 18 mm, 3 points on every string | about 90 hairs touching | coarse (the scratch) |
| grain target | 3 x the violin's (session 3) | fitted to one bass with the fixed comb | the loud end of the real range, unpulsed |

Fig. 8's numbers were read off the page by eye for this audit and are marked provisional in the
script. Digitizing it is the first step below.

### Not done

- One contact point across the tone set (Helmholtz share, held pitch, the attacks): unchecked. It
  is a probe here, not a candidate.
- No fit of the radiation was run: the plan below is the acting session's, with the user's call
  on the options.
- `fable_bass_node.py grain` (the node harmonic against the grain's level) was written and not run.
- The study scripts pass `ruff format`; long print strings still exceed 100 columns (as the
  session's own bass scripts do).

## For the session that acts on this

In order. Each step says what it should show; stop and report if it doesn't.

1. **The user listens** to the three sets above. Their verdict on `noise_3` / `noise_4` decides
   whether step 5 exists.
2. **Digitize GBA08 Fig. 8** (bridge force to sound pressure, third octaves, the build's own bass)
   into `config/strings/bass/`. Should show: the audit's by-eye table within 2 dB.
3. **Refit the radiation with the signature modes' areas free** (A0, T1, P119, P237: four signed
   numbers) instead of the area-per-kilogram rule, to Fig. 8 and to the three basses' shared curve,
   scored on left-out notes. Should show: P119's and P237's areas falling by 3-6 x; the shared
   curve's -11 dB at 120 Hz and -17.6 at 240 gone; left-out rms on each bass moving from 6.1-6.7
   toward the 5.6 dB bound. The +11..+15 dB at 67-76 Hz will probably not go with the areas alone
   (Fig. 8 says the air mode's level is nearly right for this bass): it needs the user's call on
   whether the body stays GBA08's five-string (A0 63, T1 94 Hz) or moves to A82's / B04's
   ordinary bass (A0 65-67, T1 110-115 Hz), which is where the recordings' low peak points. Both
   change a default and invalidate renders: bring the numbers, the user decides.
4. **The bridge top and the law together.** Put the top back toward A82's in-place hump with a
   cello-like Q (provisional: no bass bridge mass or Q is sourced; say so in the code), refit, and
   check that the law's knee leaves its bound and the statistical areas stop rising 16 x. Should
   show: the same or better left-out rms with a flatter law. If the 630-1000 Hz hump returns with
   per-note normalisation on, the heavy top was right after all; keep it and note why.
5. **Re-run `bass_note_match.py` on the phrase E2 with the thermal law and the player's own bow
   place** (not 1 / 6, not x 1.7). Should show: the god EQ's rms falling from 6.9 toward 4.5 dB
   and no further. Do not chase below 4.5: that is his take-to-take scatter.
6. **Steer the noise by the new measures** (`fable_bass_noise.measures`: the warped NHR and the
   duty), added beside `cello_texture.py`'s screen. Targets from the three basses: NHR inside
   their range per band, duty 0.23-0.30 at 2-4 kHz and 0.12-0.17 at 4-8 kHz. The grain's level is
   refitted to that range, not to the Philharmonia alone.
7. **The ribbon, if step 1 says the timing is the fault: the user's call, because it is the
   violin's engine.** Options, cheapest first: (a) the bass on one contact point (a profile value;
   needs the tone set's Helmholtz and held-pitch check); (b) more points than the grid allows, by
   interpolating contact points between grid nodes (an engine change in Python and Rust, with the
   agreement test); (c) a per-point pre-sliding law. Should show: the creep share under 0.1 of the
   sticking phase and the duty in step 6's range with the ribbon's width kept. The cello and the
   violin share the ribbon and may share the fault (the user's "violin maybe scratchy too").
8. **Correct the record** in `docs/strings/BASS_PLAN.md`: the notch was his body's hole near
   500 Hz; sweep 3's curve result and the bow-at-1 / 6 matched settings are withdrawn; the grain
   does nothing at today's defaults; the 5 mm probe's two thermal rows were one run.
