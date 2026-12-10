# The bass's tone: the outside opinion's evidence

Fable 5.2, 2026-12-09. The answer is in `docs/fable/BASS_TONE_FABLE.md`; this folder holds what it
rests on. Every WAV is at -20 LUFS (`common.finish`), with a `_plate.wav` beside it (the room) and a
`.png` (its spectrogram). Nothing here is a default: every setting was patched at run time.

## Round 11 (after the user's tenth listening, 2026-12-10)

The user on round 10: `ode10_6_slurred_dynamics_vibrato_hand_damps_open_strings` "sounded the
best"; "a bit of a crunch at the start of the notes" (a real bass has one too): can it be tamed
without costing the attack or adding anything non-physical?

Each take is `ode10_6` with one thing changed at the bow change. The answer's "Round 11" has the
table (two more variants measured no gain and were not kept as audio) and the seed check.

| file | what | regular from, new bows only (ms; `ode10_6` 130 / 130 / 180) | the cost |
|---|---|---|---|
| `ode11_1_no_extra_force_at_the_bow_change` | the bow change's force x 1 (the pick's 1.5) | 100 / 100 / 150 | on 2 of 3 seeds the top A is 5-7 dB weak (not on this seed) |
| `ode11_2_less_extra_force_at_the_bow_change` | x 1.25 | 120 / 120 / 160 | none seen (one seed) |
| `ode11_5_hair_absorbs_more` | the hair's waves Q 2 (5) | 130 / 140 / 160 | none; every note's slips even |
| `ode11_6_bow_without_inertia` | a planned bow speed | 100 / 90 / 140 | the burst 1 dB larger |
| `ode11_7_no_extra_force_hair_absorbs_more` | x 1 and Q 2 | 90 / 110 / 130 | one D2 2 dB weak |

**The user (2026-12-10): `ode11_7_no_extra_force_hair_absorbs_more` "seemed to get rid of some
of the crunch but kept the attack fast, we should adopt it".** It is the pick. On three more
seeds it holds (new bows regular from 90-100 / 80-100 / 120-130 ms, the top A whole on all
three; the answer has the numbers).

Commands: `fable_bass_attack.py ode --set ode11` (writes the takes and `ode11_takes.json`),
`--set ode11_seeds` (the pick on seeds 1-3, measured; delete its `ode11_check_*` audio).

## Round 10 (after the user's ninth listening, 2026-12-09)

The user on round 9: `notes9_3_heavy_bow_soft_hand_his_balance` is liked ("most of the notes seem
pretty in control"); that technique on the Ode; then "some feel ... a bit more legato, some softer
and louder notes, and even vibrato"; "a sense of the musicality of the instrument".

All takes: the Ode (`fable_bass_phrase.Ode`: in D on the D and G strings, D2-A2, crotchet 0.55 s)
on round 8's pick (`PICK8`), the three basses' curve, the EQ test onto his balance, no plate. No
recording of his to compare. The answer's "Round 10" has the numbers.

| file | what | regular from per bow change (ms, three bands) | even slips (of 30) |
|---|---|---|---|
| `ode10_1_heavy_bow_soft_hand` | a bow a note, every note mf, the bow 0.6 kg in a hand of 300 N/m (`notes9_3`'s) | 115 / 130 / 185 | 24 |
| `ode10_2_slurred` | + slurs (two moving crotchets to a bow, a repeated pitch on a new bow) | 100 / 115 / 145 | 26 |
| `ode10_3_slurred_dynamics` | + each phrase rising to its top and falling back, the second louder (5 dB in all) | 115 / 120 / 165 | 29 |
| `ode10_4_slurred_dynamics_vibrato` | + the bass's vibrato as wired (5.17 Hz, 9.5 c each side) | 110 / 115 / 155 | 27 |
| `ode10_5_slurred_dynamics_wider_vibrato` | the vibrato 19 c each side (the source's "19 cents wide" read the other way) | 100 / 120 / 160 | 29 |
| `ode10_6_slurred_dynamics_vibrato_hand_damps_open_strings` | take 4, the left hand stopping the open G when the bow leaves it for F#2 | 110 / 120 / 155 | 27 |
| `ode10_7_slurred_dynamics_vibrato_bow_without_inertia` | take 4 with round 8's planned bow speed (no inertia) | 70 / 80 / 130 | 29 |

What to listen for: 1 to 5 in order for the music; 4 against 7 for the bow's inertia in a tune;
4 against 6 on the F#2 after each open G (notes 7 and 22: a 5.5 Hz beat with the ringing G in 4);
whether F#2 stands out of the line (it is 6 dB over the median note at even bowing, A2 3 dB
under).

Commands (from `scripts/strings/`): `fable_bass_attack.py ode --set ode10` (writes the takes and
`ode10_takes.json`).

## Round 9 (after the user's eighth listening, 2026-12-09)

The user on round 8: "I like the hair absorbs version ... sounds better and less distorted, we
should go with it"; the 4th note is the worst at settling; a passage in the middle of the range
("something like ode to joy"); "give the bow some sort of inertia that responds to the bass
pushing back on it ... after that, try any other ideas you have".

All takes: round 8's pick (`fable_bass_phrase.PICK8`: the rosin's own grip, the tick, the hair
carrying waves, Q 5), the three basses' curve, the EQ test onto his balance, no plate. The answer's
"Round 9" has the numbers.

**1. The Ode** (`fable_bass_attack.py ode`): the tune in D on the D and G strings (D2-A2), a bow
a note, crotchet 0.55 s. No recording of his to compare. Per bow change, the median note's time
to a regular waveform (under 250 Hz / 250 Hz - 1 kHz / 1 - 4 kHz):

| file | what | regular from (ms) | notes with even slips (of 30) |
|---|---|---|---|
| `ode9_1_round8_pick` | round 8's pick | 90 / 95 / 145 | 28 |
| `ode9_2_bow_with_inertia` | the bow 0.3 kg in a hand of 1000 N/m | 100 / 105 / 170 | 26 |
| `ode9_3_strings_lose_more` | the strings' 500 Hz T60 at 0.2 / 0.4 / 0.7 / 1.25 s (a check, below) | 90 / 80 / 150 | 21 |
| `ode9_4_round6_pick_for_comparison` | round 6's pick (the stickier rosin, the bounce, no hair waves) | 105 / 115 / 185 | 28 |

**2. The bow's inertia on the five notes** (`engine.Hand`; `sweep --set hand`):

| file | the bow | the bow's speed ripples by | regular from (ms; `notes8_5` 100-140 / 160-290 over three seeds) |
|---|---|---|---|
| `notes8_5_hair_absorbs_his_balance` | a planned speed (round 8's) | 0 | |
| `notes9_1_light_bow_soft_hand_his_balance` | 0.15 kg, the hand 300 N/m | 16-30 % | 190 / 360 |
| `notes9_2_bow_with_inertia_his_balance` | 0.3 kg, 1000 N/m | 6-12 % | 100 / 280 |
| `notes9_3_heavy_bow_soft_hand_his_balance` | 0.6 kg, 300 N/m | 11-20 % | 130 / 140 |

**3. A check with the physics relaxed** (`sweep --set ideas`):

| file | what | to the held level (ms; his 65 / 40 / 15 / 5) | regular from (ms; his 20 / 60 / 100) |
|---|---|---|---|
| `notes8_5_hair_absorbs_his_balance` | round 8's pick | 105 / 90 / 110 / 90 | 120 / 200 / 550 |
| `notes9_4_strings_lose_more_his_balance` | the E and A strings' 500 Hz T60 at 0.2 and 0.4 s (Iowa's plucks: 0.5-0.73 and 1.3) | 85 / 75 / 95 / 70 | 70 / 110 / 200 |

What to listen for: the Ode's bow changes against the low notes' starts; whether the bow's inertia
is the "bite" (`notes9_1` has the most of it); whether `notes9_4` starts cleaner, and what it costs
the held note (its slips come more than once a period, the bass band is noisier).

Commands (from `scripts/strings/`): `fable_bass_attack.py ode`, `fable_bass_attack.py sweep --set
hand | ideas`, `fable_bass_attack.py render --set hand --balance --pick "<label>=<file>"`.

## Round 8 (after the user's seventh listening, 2026-12-09)

The user on round 7: `notes7_6_faster_start_with_bite_his_balance` has the tone "when it gets
settled into a nice note"; "we're still missing that attack ... the ref just eases into that note so
nicely. There has to be a bowing technique ... maybe it's a more complex function than just speed
and force"; perhaps "a slower bow start with more pressure". Then, mid-round: "I'll relax physics
and let you ... vary the params of the bow mid note ... as a sanity check to see if we can get the
sound right".

No bowing in the model starts as he does (the answer's "Round 8": every gesture, the whole map of
force against acceleration, everything that damps the string at the bow). So the takes are the
sanity check: two bowed, two with the physics relaxed. All are round 6's pick through the three
basses' curve and round 7's EQ test onto his balance (`_his_balance`: the tone the user liked), no
plate.

| file | what it is | to the held level per band (ms; his 65 / 40 / 15 / 5) | the waveform regular from (ms, under 250 Hz / 250 Hz - 1 kHz; his 20 / 60) |
|---|---|---|---|
| `scale_ref` | his | 65 / 40 / 15 / 5 | 20 / 60 |
| `notes7_6_faster_start_with_bite_his_balance` | round 7's | | |
| `notes8_1_cleanest_bowed_start_his_balance` | the cleanest start a bow gets in the model: set on the string, off over 60 ms, the rosin's own grip (not the stickier one), no second polarization | 105 / 90 / 100 / 85 | 90 / 200 |
| `notes8_2_plain_rosin_start_then_sticky_his_balance` | the user's idea: each note's first 0.3 s on the plain rosin, the rest on the sticky one (two takes joined, the second slid under a period to meet the first) | 110 / 125 / 130 / 85 | 90 / 220 |
| `notes8_3_magic_start_his_balance` | physics relaxed: the bow's own start hidden (the note let in 0.35 s after the bow moves, once the string has locked) and the settled tone eased in with his measured rise per band | 90 / 45 / 20 / 15 | 0 / 0 |
| `notes8_4_magic_start_hair_first_his_balance` | as `8_3`, with 50 ms of the hair's noise before the tone at his levels (4-12 kHz 8 dB under the held note, 1-4 kHz 23 dB under) | 90 / 45 / 20 / 0 | 0 / 0 |

The user on these: `notes8_1` "is the best one that still sounds realistic"; and, of the hair's
wave absorption, "if [it] smooths the held tone, I'd like to hear it as well":

| file | what it is | the held note against `8_1` |
|---|---|---|
| `notes8_5_hair_absorbs_his_balance` | as `8_1`, the hair carrying waves along the bow (`engine.HairWaves`, the violin's option, off in the bass): the sticking bow no longer a rigid end for the string. The first mode's Q 5 | the noise at 1-2 kHz 1-3 dB down, the A string's 2 kHz harmonics 2 dB down, neighbouring periods alike at 1 kHz 0.94 (0.90; his 0.88) |
| `notes8_6_hair_absorbs_more_his_balance` | the same, Q 2 (more loss in the hair) | the noise 4 dB down, the A's 2 kHz harmonics 3 dB down, alike 0.96 |

The start is `8_1`'s in both (regular from 120 / 200 ms).

What to listen for: is `8_3` or `8_4` his "eases into the note"? If so the target is settled: a
string that is in its regular motion from its first period, the tone up in 60-90 ms, the top
first. Does the hair before the tone (`8_4`) matter? Is `8_1` or `8_2` any nearer than round 7's?

Commands (from `scripts/strings/`): `fable_bass_attack.py sweep --set gesture | window | light |
model | damp | guettler | hairwaves | friction`, `fable_bass_attack.py takes8` (after `sweep --set
model`), `fable_bass_attack.py render --set hairwaves --balance --pick "<label>=<file>"`.

## Round 7 (after the user's sixth listening, 2026-12-09)

The user on round 6: `scale6_7_clean_tick_real_ribbon` "is starting to get the right sound"; the
attacks are "kind of a mess" (a scratch or a hit): make the notes start like the reference; ours
has "almost a distortion to it and still not as clean as the ref".

All takes: round 6's pick (the real 18 mm ribbon, the stickier rosin, the tick), the three basses'
curve, no plate. The answer's "Round 7" has the numbers.

**1. The attack.** His five notes are single notes from rest; round 6's scale ran them together, a
bow change each, so four of its five "attacks" were bow changes with the force's bite of 3 (the
hit: the top 17-23 dB over the held note). `notes7_*` play them as he did: each from rest, at his
timing. From rest our bow moved off too slowly (0.44 m/s^2 on the E string: 350 ms to the held
level, his 65).

| file | the bow's start | to the held level (ms; his 65) | the top's burst at the start (dB over the held note; his +7) |
|---|---|---|---|
| `scale_ref` | his | 65 | +7 |
| `notes7_1_round6_bow_from_rest` | today's (0.44 m/s^2 on the E) | 350 | +2 |
| `notes7_2_faster_start` | 4 m/s^2 | 115 | +1 |
| `notes7_3_faster_start_with_bite` | 8 m/s^2, the force x 1.5 at the start, eased | 85 | +10 |

**2. The "distortion".** Two tests for the ear, neither a fix yet.

| file | what it tests |
|---|---|
| `notes7_4_faster_start_all_on_E_string` | as `7_2`, A1 and B1 stopped on the E string. Our A string's notes carry 10 dB more at 1-2 kHz than his; on the E string the same pitches are within 2 dB. Is the distortion in `7_2` on the last two notes, and gone here? |
| `notes7_5_faster_start_with_bite_all_on_E_string` | as `7_3`, all on the E string |
| `notes7_6_faster_start_with_bite_his_balance` | as `7_3` through an EQ that puts its 0.5-8 kHz octave bands on his (-0.5 / -3.3 / -8.3 / -6.8 / -1.2 dB at 0.5 / 1 / 2 / 4 / 8 kHz). An EQ test, not a model: is the distortion simply too much 1-4 kHz? |

**3. The phrase's bow changes.**

| file | the bow change | the top's burst at the worst quarter of the changes (his +4.5 dB) | notes flagged (of 19) |
|---|---|---|---|
| `phrase_ref` | his | +4.5 | |
| `phrase6_2_clean_tick_real_ribbon` | the force x 3 at the change (round 3's grip) | +14.1 | 3 |
| `phrase7_1_softer_bow_changes` | the force x 1.5 | +5.1 | 4 |
| `phrase7_2_softer_bow_changes_his_balance` | x 1.5, through the EQ test (-2.3 / -3.8 / -6.3 / -4.7 / -1.1 dB) | | |

Commands (from `scripts/strings/`): `fable_bass_attack.py onsets <files> | changes <files>`,
`fable_bass_attack.py sweep --set accel | tone | astring | sul_e | phrase_change`,
`fable_bass_attack.py render --set S --pick "<label>=<file>" [--balance]`.

## Round 6 (after the user's fifth listening, 2026-12-09)

The user on round 5: the uneven grain "just has a gritty sand quality, not good" (dropped);
`phrase5_5_wide_ribbon_bounce_strong` is the best, but "flat and 2 dimensional" against the
reference, which "is very clean sounding and the bow sound has depth"; the phrase is messy, so
render a scale of long notes from the lowest note; no plate versions.

**The scale**: E1 F#1 G#1 A1 B1 on the E string, 2.2 s a note, a bow a note, through the three
basses' curve, no plate. `scale_ref.wav` is the bassist's own single notes (his 1.5 s mezzo-forte
files set end to end): the same notes, not the same take.

What was found (the answer's "Round 6" has the numbers): his top end is two things. Up to 2 kHz it
is harmonics, the same every period (clean). Above 4 kHz it is noise that comes as one short tick a
period, when the string slips. Our top end noise (the grain, 8 x) was a hiss spread over the
period, and it reached down: it was 9 dB too loud at 1-2 kHz and broke up the harmonics there on
the low notes. Letting the grain follow the square of the sliding speed (the engine's law is its
0.75 power) keeps it to the main slip: the harmonics are as clean as his to 2 kHz and the top is
the tick.

Listen in this order:

| file | the bow | noise at 1 / 2 / 4 / 8 kHz, ours less his (dB) | periods alike at 1 / 2 kHz (his 0.88 / 0.55; 1 is clean) |
|---|---|---|---|
| `scale_ref` | his | | |
| `scale6_2_bounce_strong` | round 5's best (36 mm, the grain 8 x, the old law) | +8.7 / +9.0 / +4.8 / -2.3 | 0.62 / 0.32 |
| `scale6_5_clean_tick` | the same bow, the grain as the tick (5 x, 3-12 kHz) | +4.8 / +2.5 / +0.3 / -4.9 | 0.85 / 0.60 |
| `scale6_6_clean_tick_higher_and_more` | the tick higher and louder (10 x, 5-16 kHz) | +5.2 / +3.0 / +3.3 / +0.1 | 0.86 / 0.65 |
| `scale6_7_clean_tick_real_ribbon` | the real 18 mm ribbon, the tick (5 x, 4-16 kHz) | +4.7 / +4.3 / +2.2 / -1.6 | 0.91 / 0.72 |
| `scale6_4_no_top_noise` | no grain at all (the cleanest; is the top missed?) | +5.0 / +0.9 / -11.7 / -23.4 | 0.84 / 0.68 |

Then, if it matters: `scale6_1_round4_pick` (no second polarization), `scale6_3_second_polarization_alone`
(the polarizations coupled, no bounce) and `scale6_2` (with the bounce) measure alike in everything:
is there a difference to hear?

The same on the phrase: `phrase5_5_wide_ribbon_bounce_strong` (round 5's best), then
`phrase6_1_clean_tick` (the same bow, the tick), `phrase6_2_clean_tick_real_ribbon` (18 mm). The
same 3 notes of 19 are flagged in all three (C3 and the second F#1 late, C#2 weak).

Known in every scale take: the open E speaks 180 ms later than his (the first note, from rest).

Looked for and not found (each would have been a "depth"): a room in his recording (it is dry: his
top falls 16-22 dB within 0.15 s of the bow's stop, to the recorder's noise), more motion inside his
notes (each harmonic's level moves as much in ours), more pitch wobble (3.1 cents against our 2.7).

Commands (from `scripts/strings/`): `fable_bass_phrase.py render --round 6 | 6b`,
`fable_bass_depth.py split <files> | tail | move <files>`, `fable_bass_depth.py sweep --set tick |
tick2`, `fable_bass_depth.py render --set tick2 --pick "<label>=<file>"`.

## Round 5 (after the user's fourth listening, 2026-12-09)

The user on round 4: `phrase4_2_wide_ribbon_more_top` is the best; build the bounce, then try a
finer ribbon for the 36 mm bow's control in a real bow's width.

Both are built and neither is what the reference has (the answer's "Round 5" has the numbers); a
third thing, found on the way, is: the top end's noise uneven along the hair. Listen in this order.

**1. The stutter** (all: round 4's pick, the 36 mm ribbon, the top end 8 x, the three basses' curve):

| file | the top end's noise | 2-8 kHz level's ripple at 6 / 10 / 14 Hz (his 14 / 9 / 7 %) |
|---|---|---|
| `phrase_ref` | his | |
| `phrase4_2_wide_ribbon_more_top` | even (round 4's pick) | 6.5 / 4.4 / 2.7 % |
| `phrase5_6_wide_ribbon_uneven_grain` | uneven along the hair, depth 0.4 | 20 / 12 / 10 % |
| `phrase5_8_wide_ribbon_uneven_grain_more` | depth 0.7 | 27 / 19 / 15 % |
| `phrase5_3_wide_ribbon_bounce` | even, with the bow's bounce | 6.0 / 4.9 / 4.6 % |
| `phrase5_5_wide_ribbon_bounce_strong` | even, the bounce with the strings' two polarizations fully coupled at the bridge | 6.2 / 3.7 / 4.1 % |

Is `phrase5_6` nearer his stutter than `phrase4_2`; is 0.7 too much? Does the bounce (`5_3`, `5_5`)
change anything you can hear? By the measures it does not.

**2. The ribbon** (all: the grip, the stickier rosin, the top end 8 x, the curve):

| file | ribbon | notes flagged on the audio (of 19) |
|---|---|---|
| `phrase5_1_real_ribbon_3_points` | 18 mm, 3 contact points (today's bow) | 3 |
| `phrase5_2_real_ribbon_6_points` | 18 mm, 6 points (the finer ribbon) | 6 |
| `phrase4_2_wide_ribbon_more_top` | 36 mm, 6 points (round 4's pick) | 3 |
| `phrase5_7_real_ribbon_uneven_grain` | 18 mm, 3 points, the uneven grain 0.4 | 6 |
| `phrase5_4_real_ribbon_6_points_bounce` | 18 mm, 6 points, the bounce | 6 |

Do the notes sit better in `4_2` (36 mm) than in `5_1` (the real 18 mm)? If not, the wide ribbon is
not needed: round 4's "control" was in the slip counter, and on the audio the ribbons do not
separate (the answer, "The finer ribbon"). The 18 mm takes are ~2 dB brighter at 2-8 kHz.

Commands (from `scripts/strings/`): `fable_bass_bounce.py mode | bass` (the bounce against Guettler,
the bass bow's numbers), `fable_bass_stutter.py sim --set bounce | grain`, `fable_bass_phrase.py
sweep --set bounce | fine`, `fable_bass_phrase.py render --round 5 | 5b`.

## Round 4 (after the user's third listening, 2026-12-09)

The user on round 3: `top_3_sliding_noise_8x` has the closest top end, `phrase3_3_grip_top_end_sticky`
is the best phrase, its stutter not yet the reference's, and "it's still quite out of control, the
notes have trouble settling".

Looked for control over three seeds each (`fable_bass_phrase.py sweep --set torsion | bow | ribbon |
cross | body`). The one lever that held: a wider ribbon on more contact points.

| file (all: the grip, the stickier rosin, the sliding top end, the three basses' curve) | ribbon | top end | notes with a fault (of 19) |
|---|---|---|---|
| `phrase_ref` | his | | |
| `phrase3_3_grip_top_end_sticky` | 18 mm, 3 points (today's) | 4 x | 6 |
| `phrase4_3_ribbon_24mm` | 24 mm, 4 points | 4 x | 6 |
| `phrase4_1_wide_ribbon` | 36 mm, 6 points | 4 x | 6 (7, 6 on two other seeds) |
| `phrase4_2_wide_ribbon_more_top` | 36 mm, 6 points | 8 x (the level picked on the held note) | 9 (11) |

Without the top end's noise the ribbon's gain is plain (faults 5, 9, 8 at 18 mm; 5, 6, 5 at 24 mm;
4, 5, 4 at 36 mm, three seeds); with the noise on, the count no longer separates them (the noise
also unsettles the slip counter on the E string), so this one is for the ear: do the notes sit
better in `phrase4_1` than in `phrase3_3`? 36 mm is not a real bow's width: it stands in for a
real ribbon's ~90 hairs, of which the model has 3.

## Round 3 (after the user's second listening, 2026-12-09)

The user on round 2: the bassist's bowing is the best take but notes are still weak or not
sounding ("18/19 notes is definitely wrong"); the patchy and sticky rosin didn't help; is the
stutter just our missing top end, sounding at the string's frequency; are the curves killing the top?

Measured on the audio against his own recording (`fable_bass_ear.py`): the curves are not cutting
the top (our 8 kHz octave is 10-12 dB under his with or without them), and round 2's take had
faults on 9-10 of 19 notes, mostly notes speaking 100-290 ms later than his.

### The phrase (`fable_bass_phrase.py render --round 3`; all through the three basses' curve)

| file | what it is | notes with a fault (of 19) | 8 kHz octave against his |
|---|---|---|---|
| `phrase_ref` | his | | |
| `phrase2_2_bassists_bowing` | round 2's gentle turns | 9 | -12 dB |
| `phrase3_1_grip` | the grip: a quick bow change starting at 3 x the note's force, eased off; half speed through a crossing; a new bow where a crossing skips a string | 5 (6-9 on other seeds) | -9.5 dB |
| `phrase3_2_grip_top_end` | take 1 with friction noise made by sliding (3-12 kHz, none while the string sticks) | 8 (7-10) | -1.2 dB |
| `phrase3_3_grip_top_end_sticky` | take 2 with a stickier cold rosin (1.4) | 6 | |

A fault: the string's slips off a period, or the note more than 80 ms later than his, 6 dB weaker,
rough or breaking, on the audio. Not counted: the low F#, F and A reading an octave up, which is
the body (below), not the bow.

### The top end on the held E2 (`fable_bass_stutter.py sim --set top`; through the curve)

| file | what it is | 8 kHz octave re the 4 kHz octave |
|---|---|---|
| `E2_ref` | his | +0.4 dB (the real basses -7.6 to +3.3) |
| `stutter_1_today` | today | -14.2 |
| `top_2_sliding_noise_4x` | sliding noise, 1-12 kHz | -6.9 |
| `top_3_sliding_noise_8x` | sliding noise, 3-12 kHz, stronger | -3.2 |

The question for the ear: is this his "nicer top end with the bow stutter", or just hiss?

## Round 2 (after the user's first listening, 2026-12-09)

The user on round 1: `noise_3` and `noise_4` are hard to tell apart (so the burst timing of the noise
alone is not the scratch's character: withdrawn); `noise_2` (one contact point) is "weird and
flangy" (one point is out); both body curves are better on the phrase, his still has a deeper
scoop in the middle, a nicer top and a richer bass; the phrase's octave jumps make it hard to judge.

### The phrase's notes (`fable_bass_phrase.py render`)

All through the three basses' shared curve except take 5.

| file | what it is | notes settled (of 19) |
|---|---|---|
| `phrase_ref` | his phrase | |
| `phrase2_1_today` | today's defaults | 11 |
| `phrase2_2_bassists_bowing` | bow changes no faster than each string's own attack, a new bow where a crossing skips a string, the bow at half speed through a crossing | 18 (17 on three other seeds) |
| `phrase2_3_bowing_patchy_rosin` | take 2 with the patchy rosin below (20 %) | 13 |
| `phrase2_4_bowing_patchy_sticky_rosin` | take 3 with a stickier cold rosin (friction 1.6) | 6 |
| `phrase2_5_bassists_bowing_no_curve` | take 2 without the curve | 18 |

"Settled": in the note's last 60 % the string slips once a period (the string's own motion, not an
audio pitch tracker). Listen in take 2 for the two low notes after a leap from a high string
(F#1 at 4.6 s, F1 at 7.1 s): they start gently and may speak late.

### The stutter on the held E2 (`fable_bass_stutter.py`)

All through the three basses' shared curve; `E2_ref` is his.

| file | what it is | the tick's fluctuation in "chunks" (4-30 Hz, dB re the once-a-period tick) | period-to-period spread |
|---|---|---|---|
| `E2_ref` | his | -6.3 (his isolated E2s -7.6 to -12.5; Iowa -1 to -16) | 0.74 (0.21-0.60; Iowa 0.25-1.05) |
| `stutter_1_today` | today's bow and rosin | -19.7 | 0.16 |
| `stutter_2_sticky_rosin` | cold friction 1.6 (today 1.2) | -14.2 | 0.14 |
| `stutter_3_patchy_rosin` | the friction wandering 20 % rms along the hair (4-30 Hz: 1-7 cm of hair) | -7.0 | 0.36 |
| `stutter_4_patchy_sticky_rosin` | both | -4.6 | 0.42 |
| `stutter_5_arm_tremor` | the bow force wandering 10 % (today 2 %) instead | -9.8 | 0.29 |

The question for the ear: does 3, 4 or 5 have his "slipping across in chunks", and is 2 (sticky
alone) any nearer than 1? The sticky and patchy values are provisional (no bass rosin or hair is
measured in any source on disk).

## Round 1: listening, in this order (about ten minutes)

The references are the Philharmonia bassist: `E2_ref` is the held E2 inside his phrase (the note
session 3 matched), `phrase_ref` the phrase.

### 1. Is the scratch's fault its timing? (the answer's item 3)

| file | what it is | noise above 2 kHz |
|---|---|---|
| `noise_3_session3_god_as_is` | session 3's "god" take (thermal law, grain 3 x the violin's, his harmonics by EQ) | spread over the period: half of it in 0.42 / 0.34 of the period (2-4 / 4-8 kHz) |
| `noise_4_session3_god_noise_in_bursts` | the same take, its noise moved into his window (once a period, at the waveform's tick); each band's noise power unchanged | 0.21 / 0.21 (his 0.27 / 0.17) |

Same harmonics, same amount of noise, only when in the period it sounds. If `noise_4` loses the
"nails on a chalkboard" and `noise_3` has it, the scratch's character is the timing, and the
measure in the answer is the one to steer by. If they sound alike, the answer's item 3 is wrong
about what the ear hears and the measure should not be adopted.

### 2. Can the model make the pulsed noise itself?

| file | what it is | noise |
|---|---|---|
| `noise_1_session3_god` | session 3's "god" take again (the ribbon's 3 contact points, the bow x 1.7 farther from the bridge, the D's 2 kHz T60 0.6 s) | spread: 0.41 / 0.33 |
| `noise_2_today_1_point_grain_x3_god` | today's bow place and string, **one contact point**, grain 3 x, his harmonics by EQ | pulsed: 0.29 / 0.17, at the tick |

`noise_2` is a simulation, not an edit: the one-point bow's noise falls where his does. It is a
probe, not a candidate (one point across the tone set is unchecked).

### 3. How much of the "god EQ" is the body? (the answer's item 2)

| file | what it is | harmonics against his, rms |
|---|---|---|
| `E2_ref` | his E2 | |
| `E2_today_1_as_is` | today's defaults, nothing matched | 6.9 dB |
| `E2_today_2_three_basses_curve` | the same audio through the curve the three real basses share against our body (a function of frequency, sixth octaves; no note of his fitted) | 5.6 dB |
| `E2_today_3_his_body_curve` | the same audio through his body's curve, mapped from 547 of his isolated notes (not this phrase) | 5.3 dB |
| `phrase_ref`, `phrase_takeA_1_as_is`, `_2_three_basses_curve`, `_3_his_body_curve` | the same three on the phrase (take A of the session's renders) | |

Both curves are functions of frequency only, so a body and a microphone can make them and a bow
cannot. If take 2 or 3 moves the tone most of the way to the "god" take, the god tone is a
radiation problem (the answer's plan, step 1). Take 3 is his bass and his microphone; take 2 is
what any real bass has that ours lacks.

## Figures

- `node_mechanism.png`: E2 bowed at exactly 1 / 6. The friction force, the bridge force, the slip
  and the contact's temperature over one period, the thermal law against the friction curve. The
  bridge's harmonics 6, 12, 18 are (1 - beta) x the friction force's own.
- `node_contact.png`: the same dip against the heat disc's size (4 N to 0.01 N), the kernel (W03,
  g04) and the bow force.
- `split.png`: per reference (Philharmonia, Iowa 2001, Iowa 2012), what the model's harmonics miss:
  as a function of frequency and as a function of harmonic number, with the left-out notes' error.
- `bodymap.png`: his body's curve from 547 files at 6 / 24 / 48 bins an octave, and the phrase E2's
  god EQ over it.
- `noise_fold.png`: the noise's power over one period, 2-4 and 4-8 kHz, real notes against ours.

## Data

- `node_mechanism.json`, `node_contact.json` (`fable_bass_node.py mechanism | contact`)
- `split.json` (`fable_bass_split.py split`; `dip` prints the 440-560 Hz hole per note)
- `bodymap_notes.json` (the harmonics of every isolated note: a cache), `bodymap.json`
  (`fable_bass_bodymap.py map`; `eq` renders the E2 / phrase takes)
- `noise.json` (`fable_bass_noise.py`: the warped noise measures of 30-odd real and model notes)
- `pulse_grain.json`, `pulse_ribbon.json` (`fable_bass_pulse.py sim --set grain | ribbon`;
  `render --pick "..."` makes `noise_2`, `retime` makes `noise_3` / `noise_4`, `folds` the figure)
- `fable_bass_comb.py` (his notes' comb against a shuffled null; `control` the model's own notes)
  and `fable_bass_audit.py` print only.

All scripts: `OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/<name>.py ...` from
the worktree; the simulations use the Rust engine and a pool of 10 (1-6 minutes a set).
