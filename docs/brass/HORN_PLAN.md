# The horn

The orchestral ("French") horn, built from 2026-12-14 on the branch `french-horn` (the worktree
`Tutti-horn`). The plan it follows is [TROMBONE_HORN_PLAN.md](TROMBONE_HORN_PLAN.md) (HN0-HN7);
this file is what is built, what it was checked against, and what is open. The method is the
trumpet's ([TRUMPET_PLAN.md](TRUMPET_PLAN.md)): a measured bore, the bell's radiation by
boundary elements, the door lip, a tension per note, the breath from players' pressures, and
the ear.

## Status

*(2026-12-14. The first listening set, `reports/brass/horn/notes/listen/`, was heard. The
user: "this is sounding good ... It's promising so far"; no hand "is out of tune but I think
this is expected"; the normal hand "sounds good"; the stopped horn "really does sound bright
and muted, but this sounds a little saw tooth and artificial, but this might just be due to
how consistent the tone is, maybe when some variation is added, this will sound more
realistic. But if you feel some physics here is missing, investigate"; the slur "is something
we should figure out but might get fixed when we create a proper player for the horn". Those
21 files are heard: kept, nothing written over them.)*

| Step | State |
|---|---|
| The bore, against its measured impedance (HN0) | done: a measured mouthpiece, 4.7 c rms on resonances 2-10 |
| The valves | loops tuned on the impedance |
| The hand in the bell (HN1) | built: the normal hand on five measured hands' mean (7 c), a heavy hand 13 c rms from a measured player's, the stopped horn on a thesis's pattern |
| The lips, the tension per note, the breath | the trumpet's lips at horn players' pressures: 35 of 38 notes in tune at mf with the normal hand (E2-D5); the stopped horn on its own chart, 38 of 38 |
| The listening point | the sound power: mf notes within a few dB of Iowa's mf by band |
| The dynamics | the lips follow the breath, normal and stopped hands: every note E2-F5 from pp to ff, the levels measured players' (pp 84.8 dB of sound power, ff 109.2, the loudest note 114.2; theirs 85, 112, 114) |
| The player | the trumpet's player given the horn's tables, with the horn's slurs (down: the lips under the note; up: an arrival per note) and its random part kept inside the horn's slots: the lip slurs land 168 of 168 with nothing random, 335 of 336 with it |
| The stopped tone | investigated: its top is the measured mechanism; the leak's own loss was missing and is built, a switch until heard |
| The horn's own lips | **the horn's lips since 2026-12-15** (`horn_lab.LIP_DEFAULT` "horn", `config/brass/horn_horn.json`; the user's ear: "a little rounder and fuller", adopted once the stopped line no longer went flat as it rose): the soft register clear (unsteady notes at pp / p: 7 / 10 -> 2 / 0), no note off pitch at any dynamic with either hand, slurs 168 of 168 and 335 of 336; a weak second oscillation when loud, which the stopped horn shows (6 notes at f and 6 at ff unsteady). The trumpet's lip is kept by name (`--lip trumpet`) |
| A real phrase, a player fitted to hornists | not started: the phrases are invented, the habits a trumpeter's |
| The F side (the thumb valve) | **built, and both hands of the horn's lips play it** (2026-12-15 / 16, "The F side", "The normal hand on the double horn"): four more valves in the same tube, the loops tuned as a maker cuts the slides, the interval between the sides 17 c rms from a measured double horn's; each hand's chart chosen by playing on both sides. Stopped (17 of 38 notes on the F side; the user: "f side sounds good"): pitch 4.8 / 2.9 / 4.1 / 7.7 / 8.8 c rms from pp to ff (10-11 on the B flat side alone). Normal (11 notes move, the open horn's flat fifth resonance no longer played): 4.7 / 4.0 / 3.7 / 4.9 / 6.9 c rms (10.4-14.0), C4 and D4 in tune (13-32 c flat), lip slurs 120 of 120 and 240 of 240. **The normal hand's set `fside/normal/listen/` was heard (2026-12-16: "double and wide sound good, let's adopt"): the double horn is the horn for both hands** |
| The notes under E2 | **B1 to E flat 2 play** (2026-12-16, "The notes under E2"): they had been read an octave high by a pitch measure with an 80 Hz floor. On the F side, the normal hand: a path from pp to ff, within 1 c at every dynamic; their fingerings a semitone shorter than a hornist's, their breath an extrapolation. **The whole horn under about 160 Hz had 7-16 dB more low end than two hornists'**: made at the lips (the pressure in the mouthpiece close to a sine), not in the bell. Two trial lips by name: the opening as wide as the rim with half the mass, on a hornist's own fingerings (`--lip low`: playable, flat when loud, 1-3 dB less fundamental) and on the horn's own (`--lip wide`, B1 to B2: in tune from pp to ff, as loud as the rest of the horn, the fundamental 4-12 dB down to within 3 dB of Iowa's hornist's on seven notes of thirteen). The three-way set `lowlip/listen/` was heard: the wide lip is adopted (the next row) |
| The low register's embouchure | **adopted by ear, 2026-12-16** ("The low register's embouchure"; the user on `lowlip/listen/`: "double and wide sound good, let's adopt"): with the horn's lips and the normal hand the lips' width and mass go by the note, the wide lip's (17.5 mm, half the mass) from B1 to B2, in four even steps from C3 to D sharp 3, the lip's own 10 mm from E3 up. B1 to B2 are the wide lip's fit as heard (its takes reproduce to the sample), E3 and up the one-width fit's value for value; a line that crosses the join is played with the two values per sample (an option of the Rust brass loop, the trumpet's playing bit for bit without it). The low end's excess over two hornists' under 160 Hz: 9-16 dB -> 2-7 dB |
| Mutes, a hand moving inside a note | not started |

*(2026-12-15: the second listening set is `reports/brass/horn/player/listen/`, "The second
listening set" below: the first lips' takes, it awaits the ear. The lips' set,
`reports/brass/horn/lips/listen/`, was heard and the horn's own lips adopted: "The horn's
lips" and "The stopped line" below. The stopped line after its fix,
`reports/brass/horn/lips/stopped/listen/` (`_before` the take heard, `_fixed`), awaits the
ear.)*

*(2026-12-15, later: the user, asked whether the stopped D4 wanted the F side: "ya, we can
the f side now". Built, "The F side" below. **Its listening set,
`reports/brass/horn/fside/listen/`, awaits the ear**: per phrase `_stopped_bflat` (the
stopped line's `_fixed` take, copied) against `_stopped_fside`.)*

*(2026-12-15 / 16: that set was heard, "f side sounds good, let's do this 75 min refitting
now": those 24 files are kept. The normal hand was refitted on the double horn overnight and
the notes under E2 found to play ("The normal hand on the double horn", "The notes under
E2"). **Its listening set, `reports/brass/horn/fside/normal/listen/`, awaits the ear**: per
phrase `_normal_bflat` (the heard take, or a take made on the B flat fit before the refit)
against `_normal_double`, and four phrases down to B1, `under_e2*_normal_double`.
**And the low register's set, `reports/brass/horn/lowlip/listen/`**: the same low phrases
with the horn's lip against two trial lips (`_lips_horn`, `_lips_low`, `_lips_wide`; "The
notes under E2").)*

*(2026-12-16, later: both sets were heard, **"double and wide sound good, let's adopt"**:
those 48 and 28 files are kept. The double horn with the normal hand was already the horn;
the wide lip is adopted as the low register's embouchure ("The low register's embouchure").
Its listening set, `reports/brass/horn/lowlip/join/listen/`: phrases that cross the join
between the low register's lips and the horn's own, `_before` (the one-width fit) against
`_adopted`. **Heard the same day: "this sounds pretty good. Let's commit this"**: those 32
files are kept, and the horn was committed on the branch `french-horn`.)*

*(2026-12-16, at the merge into main: the user asked to bring over "a subset of our wav files.
Only ones that represent the current instrument", and to remove the worktree. **The listening
folders named in this file no longer hold their WAVs** (their screens, `listen.json`, are
kept). What was kept is `reports/brass/horn/listen/` (58 files, its README says where each
came from): each take played again on the merged code and found to be the same samples; the
stopped horn's heard takes predated the player's 12-16 rules, so today's takes are kept
there.)*

**Open, in the order they matter for the ear:**

1. **The stopped D4, after the F side** ("The F side"): on the F side's first valve it is
   4, 7 and 12 c flat at pp, p and mf (22-33 c on the B flat side) and 18-19 c at f and ff;
   with the player's random part one of the melody's three reads -30 c (it was -52). What
   holds it at f and ff is no longer a missing resonance but item 2: the tensions over the
   path are unsteady there. D sharp 4 and G sharp 3 are in tune to mf. The user on
   `fside/listen/`: "f side sounds good"; nothing more was asked of the stopped D4 (F 2-3,
   43 c over D4, is the fingering not tried on the steepened bore).
2. **The horn's lips' cost** ("The horn's lips"): a weak second oscillation when loud (the
   sound between the harmonics 6-8 dB over the trumpet's lip and over Iowa's hornist with the
   normal hand; stopped, 6 notes at f and 6 at ff count as unsteady and the loud end is
   2.8 dB under the trumpet's lip's). If the loud stopped horn is heard as a fault: a lip
   between the two (3 mm, `t30`, fitted on the linear grid only) is the next thing to try.
   On the double horn it is what is left of the stopped horn's intonation: at f and ff the
   notes more than 15 c flat (D4, E4, G sharp 4, C sharp 5, A4 at ff) sit under unsteady
   tensions, 7 notes at f and 5 at ff count as unsteady.
3. **The normal hand on the double horn, after its refit and the low register's
   embouchure** ("The normal hand on the double horn", "The notes under E2", "The low
   register's embouchure"; both heard and adopted, the join's set `lowlip/join/listen/`
   heard: "this sounds pretty good"). The fifth resonance's flat notes are gone (C4 and D4 in tune, B3 and
   C sharp 4 4-15 c flat). Left: D sharp 5 13-25 c sharp at every dynamic; E5 and F5 in
   tune now but unsteady at p with D sharp 5 (C sharp 5 and D5 at pp); C2 17 c sharp and
   unsteady at ff; B1 to C sharp 2 end at 2-2.5 x the mf breath (B1's ff is 96 dB). **The
   notes under E2 are played a semitone-shorter fingering than a hornist's** (B1 on F13 for
   F123): on a hornist's own the lips play 20-60 c flat, following a second resonance that
   is 77 c under the nominal note on the measured horn too; a player's lips do not follow
   it. Their breath and level are an extrapolation with no measured low notes behind them.
   **The low register's tone**: the excess under 160 Hz over two hornists' is 2-7 dB with
   the low register's embouchure (9-16 with one width); the narrowing lips give the
   fundamental back by D sharp 3 and E3 (2 and 1 dB under the strongest harmonic at mf, the
   Philharmonia's 12 and 10): where the steps end and how the lip narrows is design. The
   embouchure by the note is a model's device (a player's aperture follows the note
   continuously, and no measurement of it was found); it is not tried with the stopped
   hand.
4. **The stopped horn's tone**: bright and muted as it should be, "a little saw tooth and
   artificial" to the user. Two things to hear in the second set: the player's random part
   against the even player (the user's own reading), and the leak with its loss against the
   rigid one. Nothing on disk says how strong a real stopped tone is above 5 kHz.
5. The habits are a trumpeter's (the size of the lips' random part, the tongue, the timing);
   the slurs' rules are design, set on 14 pairs of open partials at 0.5 s a note: faster
   slurs and the stopped horn's slurs are not counted. The horn's lip's slurs are practised
   per pair (design: practised) on the same pairs at the same speed. Slurs by the valves
   were first counted on 2026-12-16 ("The slurs across the join": 34 pairs a fourth to an
   octave apart, 201 of 204 notes): **a slur by the valves up over two partials misses when
   soft** (F3 to C4 at p and mf, D4 to A4 at p: the note sounds 200-270 c under for its
   whole length).
6. The stopped horn's A4 and B flat 4 hold only from 1.6 x its mf breath and are 31-39 c off
   (no stopped resonance lies near them) with the trumpet's lip. With the horn's lip and its
   played fingerings they hold from pp, 20-31 c sharp at pp and p on the B flat side; on the
   F side (F2, F 1-2-3) they are within 3 c from pp to mf.
7. The F side's own gaps ("The F side"): the double horn is a model (no measured double
   horn's slides), the thumb and the valves are pistons that move at once, a slur's rules
   read each note's resonance number on its own side (a slur between the sides is played as
   a slur by the valves), the stopped horn's slurs are not counted, the stopped C3 is 10-16 c
   flat at p and mf on its F side fingering (it was in tune on the B flat side's). The
   stopped horn has no notes under E2 (`horn_lab.LOW`: the normal hand alone), and the hand
   out and the trumpet's lip stay on the three-valve horn.
8. The breath law is two players' on two notes; the valves are pistons; no mutes, no hand
   moving inside a note.

## The instrument

**The B flat side of a double horn first.** The only fully measured horn bore found is the open
B flat tubing of a Paxman model 40 B flat / F alto horn with its mouthpiece (Benoit & Chick,
"Computer simulation of the acoustic impedance of modern orchestral horns", ParCo 2005, NIC
Series 33, 2006, Fig. 1: the tubing by pulse reflectometry, the mouthpiece and the bell by
mechanical measurement), and the same paper has that horn's measured input impedance without
and with a player's hand (Fig. 4). So the replica is that tube: `config/brass/horn_bore.json`
(digitized from the figure's vector paths, cleaned by `scripts/brass/horn_bore.py`; 110 points,
2.735 m, a 12.1 mm cylinder, a 309 mm bell). A modern player plays the B flat side from about
written G#4 up and much of the rest. The F side is this tube with about 1 m more cylinder
through a thumb valve ("The F side": built as valves in this tube, played by the stopped
hand).

`tutti/brass/horn.py` is the instrument (bore, mouthpiece, slide, valves, chart; keys are
concert MIDI, parts are written in F a fifth above the sound: `WRITTEN_SHIFT` 7).
`tutti/brass/horn_hand.py` is the hand, `horn_bell.py` the bell's boundary-element solution
with the hand in it, `horn_radiation.py` the bell as the loop's load and the listening
points, `horn_lab.py` the bench (the horn as played, the three hands, a held note, a line).
Nothing of the trumpet's is edited (its caches are keyed on its files' bytes).

**Never edit `horn_bell.py` while a bell is being solved or a pool is playing**: its syntax
tree keys every bell solution (11-15 min each at the playing band). The hand's model
(`horn_hand.py`) and the radiation can change freely: a hand's solution is keyed by the area
it blocks, the bare bell by its body.

## The bore against its measured impedance (HN0)

`scripts/brass/horn_impedance.py bare | fit` -> `reports/brass/horn/impedance/` (`bare.png`).

The model is the loop's own network of cells with wall losses, ended by the bell's
boundary-element solution (`horn_bell.responses`; no fitted load in between).

**The published bore is too short for its own measured impedance.** As drawn, its resonances
2-10 are 49-100 c above the measured ones (mean +68 c), and the paper's own one-dimensional
prediction from that bore is 19-74 c above them too (their Fig. 4; they put it down to the
1-D model's bell, but the boundary-element bell is no flatter). The air is 20 C in the model.
What the figure cannot say:

| What | Value | Source |
|---|---|---|
| The mouthpiece | Hermann Ebner's, as tabulated: a funnel 30 mm deep (3.0 cm^3), a 4.65-4.73 mm throat 20 mm long, a backbore to 6.3 mm, 67.4 mm in all (`horn.EBNER`) | measured: Emmerich 1999 (mdw Wien), in Wachter 2008 Abb. 52; the figure draws its own with ten points at 1 mm a pixel (a 1.35 cm^3 bowl, a 5.7 mm throat) |
| More tube at the tuning slide | 74 mm (a 37 mm pull, `horn.SLIDE_MEASURED_M`) | design: optimized on the measured impedance (the pull whose mean miss is zero) |

| | cents, resonances 2-10 | mean | rms | heights |
|---|---|---|---|---|
| The published bore | +55 +60 +49 +66 +68 +64 +69 +83 +100 | +68 | 70 | 3.0 dB rms |
| A funnel with a maker's 4.5 mm throat, its depth (32 mm) and the slide fitted (the first try) | -4 -3 -11 +2 -4 -7 -1 +13 +15 | 0 | 8 | 1.7 dB rms |
| **The measured mouthpiece, the slide fitted** | 0 +5 -6 +7 0 -6 -5 +5 +2 | 0 | 4.7 | +0.8 to +3.2 dB |

**A real mouthpiece's long throat was what the first try lacked.** The funnel went straight
from the cup into a 35 mm backbore; the 9th and 10th resonances stayed 13-15 c sharp, and with
a hand in the bell every resonance from 600 Hz up was 20 c sharper still against the measured
horn with its player's hand. The Ebner's bore, with nothing of it fitted, removes the first
and half of the second.

Open there:

- the model's peaks are 1-3 dB over the measured ones (mean +1.9 dB) and the measured minima
  3-4 dB over the model's: a loss the model lacks, or the measurement's floor;
- above the bell's cutoff the bare horn's weak resonances (661, 722, 780 Hz) are 17-26 c
  under the measured ones (671, 732, 787 Hz).

**The slide as played** (`horn.SLIDE_PLAYED_M`, 30.5 mm; `horn_notes.py slide`): the pull
that puts the notes on resonances 4, 6 and 8 in tune with the normal hand in the bell, played
at mf at the middle of each note's band of lip tensions. The measured horn (room temperature)
plays 8 c flat. The 5th resonance's notes (B3-D4) stay 25-35 c flat at the band's middle, as
the 5th partial is on any horn (a just third is 14 c narrow, and this horn's 5th is low).

## The valves

Provisional: the figure is the open tubing and says nothing of them. Three valves in the
cylinder, each a 30 mm windway with a loop at the bore's radius (`brass.py`'s pistons; a
horn's are rotary: another law for the ports while the valve turns, open). The loops are cut
as a maker cuts the slides (`horn_impedance.py valves --tip 0`): the first and the second
alone put resonances 3-8 a whole tone and a semitone under the open horn's, the third is set
with the second down (2-3 in tune, players' practice).

| Valves | Loop | Resonances 3-10 against the tempered interval |
|---|---|---|
| 2 | 206.1 mm | -9 to +3 c |
| 1 | 389.6 mm | -7 to +3 c |
| 1-2 | | +4 to +13 c |
| 2-3 | 605.1 mm (the third) | -4 to +7 c |
| 1-3 | | +9 to +22 c |
| 1-2-3 | | +32 to +42 c |

A double horn plays 1-3 and 1-2-3 on its F side; the normal hand is still on the B flat
side alone ("The F side"), so its chart uses them (the lips pull them in, as a single B flat
horn's player does).

## The hand (HN1)

**The mechanism** (`tutti/brass/horn_hand.py`, solved in `horn_bell.py`). The hand lies in
the bell's flare, past the point where the 1D horn hands over to the boundary-element
solution (the bore 40 mm across, 218 mm inside the rim), so it is part of the bell's
three-dimensional solution, not a lumped element. `Hand` is the area the hand blocks along
the bell's axis, taken off the bell's section as a rigid ring on the inner wall: its
**axisymmetric equivalent**. Below the throat's first cross mode (1.7 kHz at 60 mm across:
every resonance that tunes the horn) the wave is plane across the section and only that area
along the axis matters, whichever side the hand lies on. What places it: `tip_m` (the
fingertips' depth inside the rim), `cup` (0 the hand flat along the wall, blocking its own
section; 1 the palm turned across the throat), the stretch the palm closes (`seal_from_m`
behind the fingertips, `seal_m` long, a plateau with 15 mm edges) and `leak` (what a sealing
palm still lets by). The hand's own section along its length (`HAND_SECTION`) and the palm's
face (`palm_m2`, 75 cm^2: a palm can only close the bell where the bell is no wider than the
hand) are provisional, model knowledge: no paper gives a hand's dimensions in the bell (Dell
2010 cast three hands, Watts 2009 stuffed a glove, no sizes). Each hand state is its own bell
solution (about 1 min for the impedance to 1 kHz, 11 for the playing band, cached by the
blocked area), so a hand is one state a take for now; a hand moving inside a note
(interpolated solutions) is not built.

**What the measured hands do, and ours** (the hand's shift of each open resonance, cents;
`horn_impedance.py measured`, and Watts's Table 1 by his Hz):

| Resonance (B flat side) | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|
| Yamaha 668, a cast hand (Dell 2010) | -4 | -12 | -16 | -19 | -22 | -21 | -16 | -25 | -25 | -26 |
| Conn 8D, a glove (Watts 2009) | -9 | -21 | -23 | -34 | -33 | -22 | -29 | -23 | -47 | -52 |
| Alexander 103, player B (Benoit & Chick) | -4 | -17 | -13 | -28 | -16 | -17 | -11 | -22 | -7 | -9 |
| Alexander 103, player A | -26 | -39 | -42 | -50 | -54 | -52 | -42 | -52 | -30 | -38 |
| Paxman 40, its player | -22 | -35 | -44 | -48 | -38 | -56 | -62 | -47 | -55 | (-103) |
| The five's mean | -13 | -25 | -28 | -36 | -33 | -34 | -32 | -34 | -33 | |
| **The normal hand** (`horn_lab.HAND`) | -15 | -22 | -35 | -36 | -31 | -32 | -31 | -33 | -35 | -39 |

**The three hands** (`horn_lab.HANDS`):

- **Normal**: the fingertips 20 cm inside the rim, the palm 80 % across the throat over 6 cm
  from 7.6 cm behind the fingertips. Design: the shape whose shifts are the five measured
  hands' mean, within 7 c on every resonance. With it the resonances above the bare bell's
  cutoff grow 1-3 dB (measured: 1.5-4.7 dB), the top notes come into tune and the horn
  holds two more of them (see "The lips and the notes").
- **Heavy**: the nearest found to the Paxman's own player's hand (tip 19.1 cm, cup 0.90,
  seal 6.6 + 7.0 cm; a search of ten shapes, `horn_impedance.py handfit`, stopped early):
  the horn's resonances 2-15 with it are 13 c rms from the measured ones (+8 +12 -2 +12 -2
  +3 +10 +3 +7 +19 +17 +14 +23 +18 c at the measured slide), the heights 1.8 dB rms.
- **Stopped**: the fingertips 21 cm in (as far as the bell's model reaches), the palm sealing
  the throat over 10 cm but for a leak of 2 %. Each resonance falls 20-37 Hz, to 0.8-2
  semitones above the open resonance under it (Wachter 2008's measured stopped horn: each
  falls 22-40 Hz, his Table 85; on the B flat side the stopped note is "about 3/4 tone"
  sharp). A leak of 1-4 % and a seal of 5-10 cm give the same within 20 c from the 4th
  resonance up; the resonances at 450-640 Hz grow to 64 MOhm.

**What was found on the way:**

- A hand lying flat along the wall, or lightly cupped, moves the resonances 0 to -30 c: less
  than any measured hand but the lightest. The measured -20 to -60 c needs the palm closing
  most of the throat: the real normal hand leaves a small passage.
- A closure tapering to a point (the first shape, a sin^2 window) with a 5 % leak is not a
  stopped horn (-38 to -90 c: a very heavy normal hand); the stopped horn needs the sealed
  stretch (the leak's length is what stops: Wachter).
- Depth, closure and the seal's place trade against each other on the low resonances; a
  shallower, firmer hand acts more on the high ones.

Open there:

- **The Paxman's own player's hand acts more above 600 Hz than any shape tried**: his
  resonances 11-15 are 14-23 c under the heavy hand's while 2-10 agree within 12 c, and
  where the bare horn's ripple peaks sit at 671 / 732 / 787 Hz his hand's are at 632 / 692 /
  748 (about -100 c; ours -39). A one-sided hand's long side channel may be what the ring
  lacks; the fit was stopped at ten shapes.
- The ring against a body on the axis (`plug`: the equivalent's error bar) is not run yet.
- The stopped horn is checked against one thesis's pattern on another horn's F side, not
  against a stopped B flat side's measured impedance (Wachter's own B flat curves are raster
  plots, not digitized).

## The lips and the notes

`scripts/brass/horn_notes.py table | slide | chart | listen` -> `reports/brass/horn/notes/`.

**The lips are the trumpet's** (`trumpet_lab.LIP`, the wider door lip; every value's source
there), provisional for the horn. **The breath is horn players'**: Ebihara & Yoshikawa 2011's
two players' mouth pressures at mf (F3 2.4 / 1.6 kPa, F4 3.6 / 2.9 kPa; their means with a
power law between, `horn_lab.breath_mf_pa`; provisional outside F3-F4), about twice as much
stopped (the same table). A key velocity is 0.5 to 2 x the mf pressure (design).

**The tension per note** (the trumpet's method: every note x 17 lip tensions x three breaths,
0.6 / 1 / 1.7 x mf, a held second each; the tension steady at the soft and the mf breath and
closest to pitch; `table_<hand>.json`, 7.5 min a hand on 7 cores):

| Hand | Notes that hold | In tune (mf) | The top |
|---|---|---|---|
| Out | 33 of 38, E2-C5 | mean +11.6 c, sd 10.8 (the horn is tuned with the hand in) | C#5 up: none |
| Normal | 35 of 38, E2-D5 | mean -0.5 c, sd 8.4 | D#5-F5: none |
| Stopped (its own chart) | 38 of 38 | mean -4.2 c, sd 15.3 | A4, A#4 50 c flat (no stopped resonance near) |

- **The mouthpiece is what opened the top**: with the first try's funnel the bare horn held
  E2-D4 only (24 notes; above, period doubling or silence); with the measured mouthpiece it
  holds to C5 without a hand. The hand adds C#5 and D5 and puts the top in tune (without it
  F#4-C5 are 11-29 c sharp).
- **The soft top**: from D#4 up no tension is steady at the soft breath (0.6 x mf): the note
  alternates 1-2 dB between periods (its lower octave sounding under it). Those notes take
  the mf breath's rule alone (`soft_steady` false in the table). Open.
- **The stopped horn's chart** (`horn_notes.py chart --hand stopped`, `chart_stopped.json`):
  per note the valve combination with a stopped resonance nearest it. The open stopped B flat
  horn plays C#3, G3 (+35 c), C4 (+27), E4, G4, a flat B flat: a horn about a whole tone
  higher at the 4th-6th resonances, less above (+124 c at the 10th).

## The listening point

A 31 cm bell beams its highs along its axis, behind the player: 135 degrees off the axis (a
microphone in front) the first notes at mf were as dark as Iowa's pp (1.5-4 kHz 23 dB under
Iowa's mf). Iowa's page does not say where its microphone stood. A dry file's point is
therefore the **sound power as one signal** (`horn_radiation.POINTS["power"]`: the far
field's rms over the sphere; design): what a hall carries of a horn, whose direct sound goes
away from the audience. In a room the horn will be a source with its directions (the room
engine's part).

At that point the open notes at mf, against Iowa's horn (the 1.5-4 kHz band re the whole, dB;
the scratch check behind `horn_notes.py listen`, not yet a script of its own):

| | D4 | F4 | B flat 4 |
|---|---|---|---|
| Ours, no hand | -34 | -28 | -26 |
| Ours, the normal hand | -39 | -31 | -32 |
| Iowa mf | -29 | -28 | -27 |
| Iowa pp | -43 | -43 | -33 |
| Iowa ff | -14 | -12 | -14 |

The first eight harmonics follow Iowa's mf within 2-8 dB on these notes. The hand darkens
the band 3-6 dB. Not checked: Paetynen & Lokki 2010's power slopes (above 800 Hz the horn's
power falls 21 dB an octave at p, 13 at f, 9 at ff), the loud end (Iowa's ff is 15-17 dB
brighter in this band than its mf), the Philharmonia hornist.

## The first listening set

`reports/brass/horn/notes/listen/` (`horn_notes.py listen --hands out,normal,stopped`; every
file at -20 LUFS, dry, and `_plate` in the project's plate): `<phrase>_hand_<hand>.wav`, the
same seven invented phrases with no hand, the normal hand and stopped.

| Phrase | What it isolates |
|---|---|
| `open_notes` | the open horn's notes B flat 2 to B flat 4, tongued, mf |
| `scale`, `low_scale` | a B flat scale through the valves, tongued, in two octaves |
| `call` | a call over the open notes, tongued, then three long notes louder |
| `slur` | the same call slurred: **a known fault, 1-2 notes of 7 do not land** |
| `dynamics_a3`, `dynamics_f4` | one note soft, mf, loud |

The screen (each note's pitch and steadiness over its middle): no hand and the normal hand
clean on every tongued phrase (no hand: F4 41-45 c sharp when loud); stopped: A4 and A#4
50 c flat, three low notes 0.35-0.6 dB unsteady, the loud A#3 61 c sharp.

`reports/brass/horn/notes/reference/`: the Philharmonia hornist's own notes laid out as
`open_notes` at mezzo-forte and fortissimo (their room, their microphone).

The user's verdict is in "Status".

## The stopped horn's tone

The user on the stopped files: bright and muted is right, but "a little saw tooth and
artificial", perhaps from how even the tone is; "if you feel some physics here is missing,
investigate". What was found (scratch studies; the numbers are a held stopped F4 at the
stopped mf breath):

- **Where the top comes from.** With the bore linear the stopped note's harmonics above 4 kHz
  are 35-60 dB under its strongest; with the bore's steepening they are 8-20 dB under it as far
  as 12 kHz. In the mouthpiece the harmonics above the tenth lie on a floor about 50 dB down.
  The sealed bell passes that floor far better than the low harmonics: from the mouthpiece to
  the listening point the stopped horn favours the top by 35-45 dB (the normal hand: about
  15 dB). So the stopped top is the steepened wave's weak upper harmonics, let through by a
  leak that holds back everything under them.
- **That mechanism is the measured one.** Ebihara & Yoshikawa, "Nonlinear effects contributing
  to hand-stopping tones in a horn", JASA 133 (5), 2013, 3094-3106 (the abstract; the paper is
  paywalled): the stopped tone's "metallic" quality comes from harmonics reaching past 10 kHz,
  made by nonlinear propagation along the bore; wall vibration was tested and excluded. Their
  2011 report's measured stopped F sharp 4 (Fig. 9, to 5 kHz): a formant at the 9th harmonic
  (3.3 kHz) at least 4.4 dB under the low harmonics, the neighbours 10-20 dB under it; ours
  on F4: the 7th-8th harmonics (2.4-2.8 kHz) 2-3 dB under the strongest, their neighbours
  8-18 dB down. Within what they plot the shape agrees; **our formant is level with the
  fundamental where theirs is at least 4 dB under it**, and nothing on disk says how strong a
  real stopped tone is from 5 to 12 kHz.
- **The leak's own loss** (`tutti/brass/horn_leak.py`, `Hand.gap_m`). The hand in the mesh is
  rigid and its leak a smooth round hole on the axis, whose length resonances pass sound
  25-30 dB better than between them. A hand's leak is gaps a fraction of a millimetre wide,
  where the air's viscosity and heat conduction take a share of every pass. The sealed
  stretch's wall now can carry the boundary layers' admittance (Cremer's; Morse & Ingard
  1968, sec. 6.4), scaled by the gaps' wall per unit of passage against the hole's (the hole's
  radius over the gap's width). The energy balance closes (power in against radiated plus
  lost: 0.97-1.02). Per unit of flow into the bell the leak's resonances fall 3 / 6 / 9 dB at
  2.7 kHz for gaps of 1 / 0.5 / 0.25 mm (4 / 7 / 11 dB at 5.5 kHz, 3 / 6 / 10 at 8.1 kHz);
  the transfer between them hardly moves. A leak of 2 % of the bell's section there, as a slit
  round the hand's edge, is about 0.5 mm wide (design).
- **The stopped notes through a 0.5 mm leak** (the full-band bell; held F3, C4, F4, B flat 4
  at the stopped mf breath): the horn's resonances, the played pitch and the mouthpiece
  pressure do not move (the playing is the same), the whole is 1-1.7 dB softer, and the
  formant near 2.7 kHz falls 4-7 dB: from 2-3 dB under the fundamental to 7 on F3, from level
  with it to 5 dB under on B flat 4 (the measured stopped F sharp 4: at least 4.4 dB under).
  The band at 5.4-6.6 kHz falls 6-7 dB; above 7 kHz 2-3 dB. So one piece of physics was
  missing, and it is the smaller part: the top above 7 kHz is the steepened wave's and stays.
  The loss is a switch (`Hand.gap_m`, 0 on `HAND_STOPPED`) until the ear has compared the two
  (`reports/brass/horn/player/listen/`, the `_leak` files).
- **Not missing:** the hand's flesh (its impedance is water's: a rigid wall for sound in air).
- **The user's own reading, the evenness,** is tested by the player's random part on the
  stopped phrases (below).

## The dynamics: the lips follow the breath

`scripts/brass/horn_dynamics.py grid path report write [--hand normal]` ->
`reports/brass/horn/dynamics/`, `config/brass/horn.json` (the trumpet's method,
TRUMPET_PLAN.md "The dynamic range").

One tension per note holds a note only near mf. Per hand and note, 21 tensions x 13 breaths
(0.25 to 4 x the players' mf pressure) on the linear bore give where the note is steady and in
tune; a path through them (in tune, a margin from unsteady cells, no leaps of the lips) is then
run on the steepened bore, with its neighbours, for the pitch's zero and the sound power. A
cell on the steepened bore costs about 24 s on the horn (17 x the linear bore's: the horn's
nonlinear stretch is long), so the path's first pass is 75 min on 7 cores and the secant gets
one round (`--rounds`).

**The normal hand: every note E2-F5 has a path** (38 of 38; one tension per note held 35, and
none of D sharp 5 to F5). The top three hold only from more breath than the mf law gives them
(E5 from 1.25 x: the law is two players' pressures on F3 and F4, extended). The paths reach
from 54-111 dB of sound power at the softest breath to 105-124 dB at the loudest.

**The levels are players'.** The level is the sound power (the listening point's level + 10
log10(4 pi d^2)). At the players' mf pressure the notes radiate 83 dB (E2) to 107 dB (D5).
Measured players (Weinzierl et al. 2018, Table I: single notes over the horn's range, "as soft
as possible" and "as loud as possible") average 85 and 112 dB, their softest note 71 and
their loudest 114. Iowa's hornist plays mf halfway between his pp and ff in dB (a median 4.8
of 9.6 dB over C4-F5; his files keep their levels between dynamics). So the velocity is pp 0,
mf 0.5, ff 1, even in dB: mf the model's level at the players' mf pressure, pp and ff half
the players' 27 dB under and over it (design: the halves) where the path reaches, ff no louder
than their loudest note. **As played: pp a mean 84.5 dB (softest 69.7), mf 97.3, ff 109.0
(loudest 114.0); the players' 85 (71) and 112 (114).** Nothing was fitted to those levels: the
breath is two players' pressures, the lips the trumpet's.

**The stopped hand** (its own chart, twice the breath; the path on five breaths, 0.4 to 2.5 x
its mf, no secant round: 38 of 38 notes): mf a mean 92.7 dB, 5 dB under the open horn's at
twice the pressure; as played pp 81.3, ff 105.0 (loudest 111.9), a median range of 26 dB.
A4 and B flat 4, which have no stopped resonance near them, hold only from 1.6 x and are
31-39 c off; G sharp 4 36 c; C sharp 3 to E3 and D4 25-30 c at one end. Not checked against
a player: Ebihara & Yoshikawa's stopped notes radiate about a tenth of the open ones'
amplitude at their microphone (Fig. 7), whose place the report does not give.

In the low register the lips are up to 220 c firmer at the softest breath and 130 c looser at
the loudest than at mf; from D sharp 4 up they mostly move under 100 c. Open: **the 5th resonance's notes are flat**
(B3 20 c, C4 and C sharp 4 25-39 c, D4 23 c; the pitch answers the tension there by 0.15 c a
cent, so the lips cannot bring them up; a hornist plays concert C4 and under on the F side,
which is not built); F2, F sharp 2, B2, C3 and C sharp 5 are 20-26 c off at one end of their
range; F5 33 c.

**The flat notes on the 6th partial** (a scratch grid on the linear bore, 21 tensions x 5
breaths; not adopted). Hornists' charts give the B flat side's D4 with the first and second
valves and C sharp 4 with the second and third: the 6th partial of a longer horn in place of
the flat 5th (provisional: model knowledge of the standard double-horn chart). In the model
that works: D4 with 1-2 has its pitch's zero inside the slot (0 c at a tension of 1.125,
where the open 5th partial is -18 c at the slot's top), C sharp 4 with 2-3 is -1 to -6 c at
the top of its slot (the 5th partial: -21), C4 with 1-3 crosses zero in the slot's middle
(with the first valve: -21 c at the top); B3 with all three is 6-34 c sharp. But on the 6th
partial the three join the soft register's period doubling (below): at 0.4 and 0.63 x the mf
breath no tension is steady, where the 5th partial's notes are. So the chart stays until the
lips' question is settled; with lips that clear the soft register these fingerings are the
next step for the three notes' pitch.

**Each note's room** (`"room"` per breath in the config, `horn_dynamics.room_of`): how far
the path's tension lies under the top of the note's slot on the linear grid, over which the
horn sounds the next partial (read to the grid's 43 c). The low register has 70-300 c; A3 and
B flat 3 20-45; **the 5th resonance's notes 19 c at every breath** (the path pushes the lips
up for a few cents of pitch: 0.15 c a cent), D sharp 4 under 20, C sharp 5 under 25. The
player's slurs read it (below). A path that kept a margin was tried and dropped: two cells
under the slot's top costs those notes another 6 c of pitch, and the same cost applied
evenly moved 19 notes' tensions.

## The player

`tutti/brass/horn_player.py`; `scripts/brass/horn_phrases.py slurs | check | listen` ->
`reports/brass/horn/player/`.

**The trumpet's player plays the horn.** `trumpet_player` turns a line of notes (`LineNote`:
slurs, marks, shapes, a dynamic) into the breath, the tongue, the lips and the valves, and
reads its instrument from `trumpet_lab`: the breath for a level, the lips following the
breath, the softest steady breath, the pitch's slope. `horn_player.playing(hand)` gives it the
horn's instead (`Follow`, from `config/brass/horn.json`) for the length of a call, as the
viola and the cello are given to the violin's player. Nothing of the trumpet's is edited. A
hand is a take's (`hand`: each has its notes, tensions and levels in the config).
`Habits` are the trumpet player's (none is fitted to a hornist yet) with the horn's own;
`PLAIN` is the player with nothing random, for studies.

**The slur down across partials** (`Habits.slur_under_cents` 100, `slur_under_hold_s` 20 ms;
the first set's fault). The horn's partials lie a third to a tone apart where it plays, and
the lips' resonance for the lower note is still inside the upper partial's window: gliding
straight to the lower note's tension the horn stays on the upper partial (F4 to D4 hung 216 c
over D4 for the whole note, D4 to B flat 3 270 c, at glide times of 20, 60 and 120 ms). The
lips going 100 c under the lower note's tension by the glide's end, staying 20 ms and settling
over 40 ms land all three descending slurs of the call within 50 ms; 200 and 350 c land them
with a deeper sag; easing the breath alone needs 70 %. It is the mirror of the trumpet
player's reach past the note on an upward slur (60 c; the horn's own is below). Design:
no measurement of a hornist's lips in a slur was found (players speak of dropping the jaw into
the lower note). No more than half the way to the partial below (the 10th to 12th partials
are 182-151 c apart); not on a slur by the valves alone (the same partial), nor in a trill.
`glides` rebuilds from the trumpet player's rules which notes its lips glide into;
`tests/brass/test_horn_player.py` holds it against the ramps the player writes: **it must
stay level with `trumpet_player.controls`**.

**The slur up** (`Habits.slur_reach`, `horn_player.reach_cents`). The trumpet player reaches
60 c past every note on a slur up. The 14 lip slurs between the open partials (2nd to 10th,
steps and leaps, each up twice, at p, mf and f, nothing random) played with one reach for all:

| The lips arrive | Slurs up that miss, of 84 |
|---|---|
| 80 or 40 c under the note | 4: B flat 4 to C5 at mf and f (stays on B flat 4) |
| at the note | 6: B flat 4 to C5 at mf, f; F3 to D4 at p (lands on F4) |
| 20 c past it | 4: B flat 4 to C5 at mf; F3 to D4 at p |
| 40 c past it | 4: F3 to D4 at p, mf, f |
| 60 c past it (the trumpet's) | 5: F3 to D4 at p, mf, f |

Two notes want opposite things, and the other twelve slurs land at any of them:

- **C5 from B flat 4** (the 8th to the 9th partial, a tone apart). The partial below still
  holds the lips at C5's own tension (1.28 x B flat 4's frequency) and lets go by 1.31 x. So
  the lips arrive 35 c over 1.30 x the partial below the note (`slur_hold_ratio`,
  `slur_clear_cents`: design, from that pair): 25-90 c past the notes from the 8th partial
  up where they have the room (C5 55-59 c at mf and f), nothing for the notes under them.
- **D4 from F3** (the 3rd to the 5th partial). It lands on the 6th, F4, whose resonance F3's
  second harmonic is already driving, unless the lips arrive under D4: D4 is played 19 c
  under its slot's top. So the lips arrive 40 c under the slot's top or lower
  (`slur_room_cents`), 80 c on a leap over a partial (`slur_leap_room_cents`; at p the leap
  still missed from 22 c under the note), read from each note's room in the config, and no
  more than 80 c under the note. Where both rules bind, halfway.

**The lips' random part inside the slots** (`Habits.lips_in_slot`, `horn_player.in_slot`).
The trumpet player's intonation is random in the lips' tension: a draw per note (50 c sd,
100 c at most), a wander, a slow drift. The horn's slots are narrower than the trumpet's.
Of the slurs that land with nothing random, those lost with it were notes drawn 57-60 c
under their own tension (C5 from B flat 4, F4 from D4: back where the partial below holds,
before the new one had spoken) or 73-82 c over it (D4 and B flat 3 from above, whose slots
have 19-30 c of room). A longer or deeper stay under the note on the way down did not help
(holds of 20, 50, 80 ms and 150 c: the same two of 36 lost at p). So (design) the random part
never takes the lips nearer than 10 c to the top of the note's slot, and on a slurred note it
stays off for 60 ms after the glide and comes in over 150 ms: the note is found at its own
tension, as the trumpet player's is, with the time a horn's slur takes to land (30-65 ms).
**And it is sized in pitch** (`lip_draw_slope`): the draws were set in tension against
players' pitch on the trumpet, whose pitch answers the tension by about 0.18 c a cent. The
horn with the normal hand answers by 0.12-0.31 (a median 0.16), the stopped horn by 0.20-2.0
(a median 0.37: its weak resonances hold the lips less), where the same draws put a D4 56 c
flat and an F4 41 c in the stopped melody. A note takes 0.18 over its own slope at mf of the
random part, never more than all of it.
The player is the trumpet's twice over (the take, and the same take with the lips still),
so nothing of it is edited; with nothing random a take is the same to the bit.

**The lip slurs, counted** (`horn_phrases.py slurs` -> `player/slurs_normal.json`: the 14
pairs of open partials, each up and down twice, at p, mf, f; a note lands when it stays
within 40 c of its pitch to its end):

| | Up, of 84 | Down, of 84 | Lands in (median) |
|---|---|---|---|
| The trumpet's player on the horn | 79 | 68 | 30-60 ms |
| The horn's player, nothing random (`PLAIN`) | 84 | 84 | 30-65 ms, the longest at p |
| The horn's player (`Habits()`, two seeds) | 167 of 168 | 168 of 168 | the same |

The one miss: C5 from B flat 4 at mf on one seed (it stays on B flat 4). Not counted here:
slurs by the valves, slurs on the stopped horn, slurs faster than these (0.5 s a note).

**Every note at every dynamic** (`horn_phrases.py check`: each note held 1.2 s at pp, p, mf,
f, ff through the player with nothing random; the normal hand):

| | Level re its target | Pitch | Off pitch | Unsteady |
|---|---|---|---|---|
| pp | +0.2 dB (worst +2.0) | 9.1 c rms (worst -28) | F5 | 6: D sharp 4 to G4, B flat 4 |
| p | +0.2 (+0.6) | 9.1 (-31) | none | 10: F sharp 4 to C sharp 5, D sharp 5, F5 |
| mf | +0.2 (+0.3) | 8.8 (+33) | none | none |
| f | +0.2 (+0.3) | 7.9 (-27) | none | F5 |
| ff | +0.2 (+0.3) | 8.4 (-32) | none | none |

pp to ff a median 26.9 dB; the sound power pp 84.8 dB, mf 97.4, ff 109.2 in the mean, the
loudest note 114.2 (measured players: 85, 112, 114). The worst pitches are the 5th
resonance's notes and F5.

**The soft upper-middle register doubles its period** (open; the first session's "soft
top"). From D sharp 4 to C5, at 0.5-0.63 x the mf breath, the note settles into a stable
alternation of 0.9-1.9 dB between periods at every tension (its lower octave sounding under
it, some 20-26 dB down; not a start's transient: the same after 3 s). Softer (0.32-0.4 x) and
from 0.8 x up it is clean, so a path crosses the stretch and a note at p sits in it. The
lips decide it (a scratch sweep on F4, B flat 4 and C5 at 0.5 and 0.63 x, 11 tensions each,
the linear bore): of 13 variants of the trumpet's lip three clear all six cells, the lips'
mass x 0.7 (3 dB louder), the area law's smoothing x 0.5 (2 dB louder), and **the swing
mode's Q x 1.6** (1.7 to 2.7; the level within 0.6 dB). So the horn needs lips of its own,
and the soft register is the criterion that says which. Not adopted: a lip moves every
tension, level and the tone that was heard, so it is a refit with an A / B for the ear.

## The second listening set

`reports/brass/horn/player/listen/` (`horn_phrases.py listen`; each take dry and `_plate`,
at -20 LUFS; the screen's numbers in `player/listen.json`). **It awaits the ear.** The first
set (`notes/listen/`) is untouched. Names: `<phrase>_hand_<hand>_<player>[_leak]`; `player`
is the horn's player, `even` the same with nothing random.

**The normal hand, through the player** (8 phrases, invented):

| File | What it is for | The screen |
|---|---|---|
| `slur_call_hand_normal_player` | the first set's slurred call (two of seven notes hung there) | 7 of 7 land, pitch -6 c in the mean |
| `call_hand_normal_player` | the same call tongued | clean |
| `melody_hand_normal_player` | a slow melody at mf: slurred pairs, a leap to a long F4, a fall through the partials | 15 notes, none unsteady; C4 and D4 26-32 c flat (the 5th resonance) |
| `fanfare_hand_normal_player` | loud, tongued: staccato, accents, a held top note | pitches within 29 c; the short notes' starts move 0.8-1.3 dB between periods for their first 0.1 s |
| `swell_f3_`, `swell_f4_hand_normal_player` | one note from soft to loud and back: the lips following the breath | in tune through the swell (+9 to +11 c) |
| `terraced_a3_`, `terraced_f4_hand_normal_player` | one note at pp, p, mf, f, ff | within 8 c; **F4 at pp alternates 1.2 dB between periods** (the soft register's fault, there to be heard) |

**The stopped horn, for the user's two questions** (the call, the melody, a swell on F4;
four takes each):

- `..._stopped_even` against `..._stopped_player`: is the "saw tooth and artificial" the
  evenness? The player's pitch spreads 14-15 c over a take against the even player's 12-13
  (the stopped horn's own intonation is most of both: D4 28 c flat, F4 18, D sharp 4 15), its
  level wanders, its starts differ.
- `..._leak` against the same name without: the leak with its viscous loss (a 0.5 mm gap)
  against the rigid one. The playing is the same to the sample; by band, against the whole,
  on the call and the melody the leak takes 1.3-1.5 dB from 2-4 kHz, 0.8 from 4-8 kHz and
  1.6 from 8-16 kHz, and the bands under 2 kHz gain 1.2-2.2 dB (on the swell under 1 dB
  from each band above 2 kHz; the files are loudness-matched).
- One note stands out: the stopped melody's second D4, 45 c flat with the player (28 c of
  it the stopped horn's own D4).

## The horn's lips

`scripts/brass/horn_lips.py iowa | soft | show | cells | grids | phase | tone | legato` ->
`reports/brass/horn/lips/` (2026-12-15, the user: "let's do the lips now. if you need to port
anything to rust for speed, do that as well, but I'll leave that decision for you").

In short: a lip with a longer channel (3.5 mm for the trumpet's 2) clears the soft
upper-middle register and holds every note with one tension. It needed its own slide, an
edge margin on the path, practised lip slurs, a floor under the player's random part, and
for the stopped horn fingerings chosen by playing. Its cost is a weak second oscillation
when loud, which the stopped horn shows. The two lips are side by side in
`reports/brass/horn/lips/listen/`. **Heard, and adopted (2026-12-15):** the user liked the
horn's lip's sound and found only the stopped line at fault ("the stopped goes flat as the
scale ascends, and that's about it ... If we can fix the stopped version a bit, that should
be fine, and we can adopt that lip"); "The stopped line" below is that fix, and
`horn_lab.LIP_DEFAULT` is "horn".

**The target is a player's.** With the trumpet's lip the soft upper-middle register settles
into an alternation of 1-2 dB between periods ("The player" above). Iowa's hornist does not:
the same measure on his held notes (`iowa`: the cycles cut on the sound itself) reads a median
0.003-0.005 dB and at most 0.02 dB on C4-F5 at pp and mf (18 notes each), 0.17 dB at most on
E3-F5 at ff (26 notes). A steady note is under 0.3 dB (`lip_soft.STEADY_ALT_DB`).

**The sweep** (`soft`: a lip variant x D sharp 4, F4, G4, A4, B flat 4, C5, D5 x 0.4 / 0.5 /
0.63 / 0.8 of the mf breath x 17 tensions from 0.95 to 1.35 of the note, a held second each on
the linear bore; 476 notes a variant, 42 s on 14 workers). A cell (a note at a breath) has "a
path" where two neighbouring tensions are steady and within 25 c; the share is of the
tensions in tune that are steady. One value at a time around the trumpet's lip, each inside
what was measured on players where a measurement exists (`VARIANTS`, the sources beside them):

| Lip | Cells with a path, of 28 | Steady share | Level re the trumpet's lip |
|---|---|---|---|
| the trumpet's (`trumpet_lab.LIP`) | 13 | 41 % | |
| the outward resonance's Q 1.5 / 2.0 / 2.4 (measured: 1.5-2.4) / 2.7 / 3.0 | 12 / 17 / 20 / 24 / 27 | 32 / 53 / 66 / 74 / 84 % | -0.7 to +1.1 dB |
| the outward resonance's place x 0.8 / 0.9 / 1.1 | 17 / 17 / 7 | 48 / 48 / 20 % | +3.5 / +1.9 / -2.5 |
| the inward resonance's Q 3 / 5 (measured: 2-5) | 13 / 13 | 36 / 51 % | -1.5 / +0.5 |
| the mass x 0.7 / 0.85 / 1.2 / 1.4 | 21 / 15 / 11 / 8 | 70 / 51 / 28 / 22 % | +3.0 to -4.3 |
| the opening's eye, h_s 0.375 / 0.5 / 1.0 / 1.5 mm | 21 / 17 / 14 / 10 | 66 / 52 / 29 / 26 % | +2.2 to -4.1 |
| the channel's width 8 / 12 mm | 14 / 14 | 29 / 42 % | -1.3 / +1.0 |
| the swing's opening 0.8 / 1.2, the lever 0.25 / 0.75 | 15 / 14, 13 / 16 | 48 / 30, 41 / 40 % | within 2.6 |
| the contact's stiffness x 3 / x 30 (the trumpet's: x 10) | 16 / 11 | 52 / 33 % | 0 |
| **the contact's Q 0.5 / 2 / 3 / 5** (the trumpet's: 1) | 10 / 23 / 27 / 27 | 28 / 72 / 84 / 92 % | +0.5 |
| the swing's swept flow x 0.5 / x 1.5 | 18 / 9 | 54 / 27 % | +0.9 / -0.9 |
| **the lip channel's length 1.5 / 2.5 / 3 / 3.5 / 4 mm** (the trumpet's: 2) | 10 / 20 / 27 / 28 / 27 | 24 / 68 / 89 / 98 / 97 % | +0.4 |
| 3 mm with the contact's Q 2, or the outward Q 2.0, or the contact x 3 | 28 / 27 / 27 | 96 / 95 / 92 % | |

- No value inside the measured ranges of the two resonances clears the register: the
  outward resonance's Q at the top of its measured range (2.4) leaves 8 of 28 cells without
  a path.
- Two values do: **the contact's loss** (Q 3 or more where the trumpet's lip has 1) and **the
  lip channel's length** (`thick_m`: the lips' thickness along the flow, over which the cup's
  pressure pushes on their facing sides; from 3 mm, monotone from 1.5 to 3.5).
- **The channel's length is the horn's lip, 3.5 mm** (`horn_lab.LIPS["horn"]`; design:
  optimized, the shortest of the five with a path in every cell). Why it and not the
  contact: a lip's collision is lossier than its free motion in the sources the trumpet's
  lip was built from (Adachi & Sato 1996: Q 0.5 in contact), so a contact of Q 3 goes away
  from them; the trumpet's 2 mm is Adachi & Sato's trumpet value and no horn value was
  found; and the longer channel moves the lips' own (inward) resonance up, toward where it
  was measured on trombonists (1.18-1.49 x the note, Newton, Campbell & Gilbert 2008 as
  `trumpet_lab` quotes it; the soft cells' in-tune tensions: 1.13 x at 2 mm, 1.19 at 3.5).
  No measurement of a hornist's lips' resonances, mass or thickness was found (searched
  2026-12-15).

**Over the whole range** (`grids`, from each lip's dynamics grid on the linear bore: every
note x 21 tensions x 13 breaths; "a place": two neighbouring tensions steady and within 40 c):

| | The trumpet's lip | 3 mm, the first lip's slide | 3.5 mm, the first lip's slide | **3.5 mm, its own slide** |
|---|---|---|---|---|
| Notes with a place at every breath from 0.5 to 2 x mf | 24 of 38 | 34 | 34 | **35** (not D sharp 5, E5, F5) |
| The soft register's cells (10 notes x 4 breaths) | 18 of 40 | 40 | 40 | **40** |
| Band middles on resonances 4, 6, 8 at mf | -4.1 c | -14.5 | -17.7 | **+0.2** |
| The 5th resonance's notes, the highest steady pitch at mf (B3, C4, C sharp 4, D4) | -8, -21, -21, -13 c | -17, -35, -36, -23 | -23, -41, -38, -31 | **-6, -22, -21, -9** |
| The tension at mf (median) | 1.125 | 1.175 | 1.200 | **1.153** |
| The level at mf | | +0.3 dB | +0.8 | **+1.8** |

- **These lips play the horn 14 c flatter, so the slide is theirs**: by the first lip's rule
  (the notes on resonances 4, 6 and 8 in tune at the middle of their bands) the pull is
  15.4 mm, where the trumpet's lip had 30.5 (`horn_lab.SLIDE_M`; the measured horn: 37). With
  it the 5th resonance's notes are as flat as before, no flatter.
- **One tension per note now holds every note** (`horn_notes.py table --lip horn`: 38 of 38,
  mean -0.2 c, sd 10.1; the trumpet's lip 35 of 38, none of D sharp 5 to F5).

**The path's edge margin** (`horn_dynamics.py path --guard 0.025`; with the horn's lip only,
0 leaves the trumpet's lip's stored path as it was). The first fit of these lips cracked
F sharp 2 at mf in the player (+481 c): the tension nearest the pitch (1.285 of the note) was
0.02 under its slot's edge (1.295 steady, 1.305 a partial up), and the player's glide into the
note crossed it. So a row's tension is the one that costs least in pitch plus a cost times the
share of the margin (0.025 in tension, 43 c: design) missing to a known edge of the slot:
`GUARD_C` (10 c, design), and `GUARD_JUMP_C` (20 c, design) at an edge past which the note is
another partial's (the stopped A3 at mf sat on the last steady cell under one, 10 c nearer
its pitch, and went a partial up in the player). Cells are played 0.025 either side of a row
where the edge is not known, and again until every row's own tension knows both sides (one
pass was not enough: a cell played to find an edge can turn out steady and nearer pitch, the
row moves onto it, and nothing is known past it); a row within 40 c of its note is never
moved out of that. With the normal hand 185 of 480 rows moved, by a median 36 c of tension;
the pitch along the path at mf is a mean -0.1 c (rms 10.6), -4.0 at a quarter of the mf
breath, -9.4 at four times. As played pp is a mean 85.3 dB (softest 70.8), mf 98.2, ff 109.9
(loudest 114.0), a median 27.0 dB a note (the trumpet's lip: 84.8, 97.4, 109.2, 114.2;
measured players 85 (71), 112, 114). The low notes' loudest rows (F2-A2 at 4 x mf) are
36-40 c flat and F5's 33-38 c sharp from mf up: there the slot is narrower than two margins.

**Lip slurs are practised** (`horn_player.slurs`, `config/brass/horn_slurs_horn.json`;
`horn_phrases.py scan | practise | table`). These lips hold a sounding partial further than
the trumpet's lip: slurred up, the upper note starts only when the lips' own resonance is
1.45-1.56 x the lower note's frequency (the trumpet's lip 1.30, `slur_hold_ratio`), so the
player's rules land 146 of the 168 slurs (the trumpet's lip 168) and 289 of 336 with the random
part: D4 to F4, B flat 4 to C5 and C5 to D5 stay on the lower note, B flat 3 from D4 and C5
from D5 at p stay up. Scans on the linear bore (each slur x arrivals from 80 c under to 280 c
past the note x the breath's dip):

- **The breath's dip is the lever going up between neighbouring partials.** With the air
  eased to 0.4 of its pressure across the slur (`slur_ease` 0.6) D4 to F4 lands from arrivals
  of 80 c past the note at p, 0 at mf; with no dip it needs 240-280 c or more. A slower slur
  (80 ms) does not help.
- The leap F3 to D4 is the other way: at p it lands only from 80 c under the note, and a
  deep dip loses it.
- Down, 50 c under the lower note's tension lands most; B flat 3 from D4 and D4 from F4 want
  150 c, C5 and B flat 4 from above 50 c at most.

One rule does not hold all of that, so each slur between open partials has a practised
arrival, as a player's has (design: practised, as the oboe's arrivals are): per hand,
direction and pair of partials, at p, mf and f, the breath's dip (the least of 0.3, 0.6, 0
with the widest run of arrivals that land) and the arrival in that run's middle, stored as
the lips' resonance over the note's frequency (so a refit of a note's own tension does not
move it). Every one of the 28 slurs has a window at every dynamic; the narrowest are F3 to D4
at p (80 c under only) and D5 to C5 at mf (0-50 c under). With a valve change in the slur
the partials are the notes' own, so every slur whose two notes are on those partials reads
the table; a pair not in it, a lip with no table (the trumpet's) and a hand with none (the
stopped horn) play the rules. **On the steepened bore, with the fitted dynamics: 168 of 168
with nothing random, 335 of 336 with the random part (two draws; B flat 2 to F3 at f once),
the trumpet's lip's own count.**

How deep a hornist's join is (`horn_lips.py legato` -> `lips/legato_ref.json`): on the
Philharmonia hornist's phrases marked legato the level dips a median 16.5 dB between notes
(quartiles 13.5-20.7; 28 joins), 6 dB under for a median 50 ms; marked nonlegato 32.8 dB
(52 joins), 97 ms. The label does not say whether he slurs or tongues softly, and the measure
(3 ms windows) reads a few dB deep on low notes; a dip of 0.3-0.6 of the breath (3-8 dB of
pressure) is inside it either way.

**The stopped horn's fingerings are chosen by playing** (`scripts/brass/horn_chart.py
play | pick --hand stopped --lip horn` -> `reports/brass/horn/notes/chart_stopped_horn.json`,
its trials in `chart_played_stopped_horn.json`; the first rule's chart for these lips is kept
as `chart_stopped_horn_nearest.json`). The stopped chart took, per note, the fingering whose
resonance is nearest (`horn_notes.py chart`). Played, a stopped note sits about 30 c under
that with either lip (the middles of the notes' bands: -29.5 c with the trumpet's lip, -30.9 c
with the horn's: the first set's flat stopped D4 and F4). The trumpet's lip has room above
(a median 56 c) and the horn's less (37 c), and a stopped note that far under its place does
not hold steady when loud: the first fit of these lips had a stopped range of 13.2 dB (the
trumpet's lip 26.1). So for these lips every valve combination with a resonance from 20 c
under to 80 c over the note (and the nearest) is played on 17 tensions x 5 breaths (0.4 to
2.5 x mf, the linear bore), and the note takes the fingering with a place (two neighbouring
steady tensions within 25 c) at most breaths, then the one nearest pitch, then the fewest
valves (design: optimized, by playing; hornists too finger stopped notes by what sounds).
22 of 38 notes take another fingering than the nearest resonance's (D3-F3: the nearest
had a place at none of the five breaths, the played one at all five, in tune). On the linear
grid 36 of 38 notes then have a place at every breath from 0.5 to 2 x mf (not A2, B2; the
trumpet's lip on its chart 31), the bands' middles are -4.9 c and the room a median 72 c.
(That first pick is kept as `chart_stopped_horn_first_pick.json`; the chart in use is the
second pick's, "The stopped line" below: a place is now where the path would play the note,
its margin kept, and the window reaches 125 c over the note.)

**These lips' cost: a weak second oscillation when loud.** A lip that holds a partial further
also lets the neighbouring partial sound faintly beside the note: side lines 40-50 Hz from
each harmonic (the spacing of the horn's resonances), about 45 dB under the note in the cup.
The sound between the first five harmonics (further than 8 % of the note from each; held
notes, F sharp 4 and C5 at 1.6 and 2.5 x the mf breath, the steepened bore):

| | Between the harmonics, re the whole |
|---|---|
| Iowa's hornist, C4-F5 (18 notes; the recording's own noise is in it) | mf -38.4 dB (median), ff -35.9 |
| The trumpet's lip, the normal hand | -34 to -44 dB |
| The horn's lip, the normal hand | -28 to -30 dB |
| The trumpet's lip, stopped | -25 to -33 dB |
| The horn's lip, stopped | -14 to -20 dB |

- With the normal hand it is 6-8 dB over the trumpet's lip and over the hornist, and the
  cycles' level is as steady as before (0.03-0.10 dB).
- **Stopped, it shows.** The stopped horn's sound is its high harmonics (the band 2-4 kHz is
  2-3 dB under the whole), and the steepening multiplies a side line with the harmonic's
  number: over the whole band to 16 kHz the sound between the harmonics is 7-9 dB under the
  whole (the trumpet's lip 18-21), the cycles' level moves 0.5-0.9 dB at 1.6 x the mf
  breath (0.2-0.4 dB at 1.25 and 2 x, under 0.2 at mf and at 2.5 x), and a stopped note
  there counts as unsteady. On the linear bore it is not
  there (26-30 dB under). It is the fault the trumpet has open at ff ("a weak second
  oscillation", TRUMPET_PLAN.md), larger.
- So the stopped path looks wider once at a breath with no steady tension
  (`horn_dynamics.HOLE_STEPS`: to 0.05 under and 0.0375 over the grid's tension), and takes
  what it finds.

**Every note through the player** (`horn_phrases.py check --hand H --lip L`: each note held
at pp, p, mf, f, ff by the player with nothing random; `player/check_<hand>[_horn].json`):

| | Normal hand, the trumpet's lip | Normal hand, **the horn's lip** | Stopped, the trumpet's lip | Stopped, **the horn's lip** |
|---|---|---|---|---|
| Notes off pitch (over 40 c) or silent, pp / p / mf / f / ff | 1 / 0 / 0 / 0 / 0 (F5) | **0 / 0 / 0 / 0 / 0** | 0 / 0 / 0 / 0 / 1 (A2) | 0 / 0 / 0 / 0 / 0 |
| Notes unsteady, pp / p / mf / f / ff | 7 / 10 / 0 / 1 / 0 | **2 / 0 / 0 / 0 / 0** (D5, D sharp 5) | 0 / 0 / 0 / 3 / 0 | 0 / 0 / 1 / **8 / 5** |
| Pitch, c rms, pp to ff | 20.7, 9.1, 8.8, 7.9, 8.4 | 10.9, 10.4, 10.6, 11.5, 14.0 | 11.8, 12.1, 11.6, 9.5, 12.6 | 12.1, 11.2, 12.9, 12.7, 11.9 |
| pp to ff, the median note | 26.9 dB | 26.6 | 26.4 | 24.9 |
| Sound power pp, mf, ff (the loudest note) | 84.8, 97.4, 109.2 (114.2) | 85.6, 98.4, 110.0 (114.2) | 81.5, 93.0, 105.6 (112.2) | 79.8, 90.9, 102.9 (110.0) |
| The 5th resonance's B3, C4, C sharp 4, D4 at mf | -13, -25, -25, -17 c | -11, -26, -26, -18 c | | |

- **The soft upper-middle register is clear**: the trumpet's lip's 7 unsteady notes at pp and
  10 at p (from D sharp 4 up) are none; what is left is D5 and D sharp 5 at pp, the top
  notes that hold only from more breath than the players' law gives them.
- The pitch is 2-5 c rms wider with the normal hand: the edge margin's price.
- The 5th resonance's notes are as flat as they were.
- **The stopped horn is worse loud**: 8 notes at f and 5 at ff count as unsteady (the second
  oscillation above), its loud end is 2.7 dB under the trumpet's lip's, and five notes' paths
  stop short of 2.5 x the mf breath (G2 and A2 at 1.6 x; F sharp 4, D5 and D sharp 5 at mf).

**The player's random part has a floor too** (`Follow.floor`, the config's `floor` per row,
written with a path that has the edge margin; `horn_dynamics.floor_of`). The random part was
kept under the top of a note's slot only. With these lips a tongued C5 at p lies 18-37 c of
tension over the partial below, a draw can be 100 c, and the first take of the soft tongued
line played C5 and the next B flat 4 a partial low. The random part now stays
`lip_draw_room_cents` (10 c) over the slot's bottom as well. The trumpet's lip's config has
no floors: its player is sample for sample what it was.

**The tone against Iowa's hornist** (`horn_lips.py tone --lips trumpet horn`: each lip's
notes through its player at pp, mf, ff less his on the same notes; band shares 50-1500 /
1500-4000 / 4000-8000 / 8000-16000 Hz, the mean over the notes):

| | pp (17-18 notes) | mf (26) | ff (30) |
|---|---|---|---|
| The trumpet's lip | 0.0, -8.9, -3.9, -8.3 dB (rms 8.4) | 0.0, -7.8, -0.6, -4.7 (6.7) | 0.0, -2.5, +0.7, +2.8 (8.0) |
| The horn's lip | 0.0, -10.0, +0.6, -3.9 (6.5) | 0.0, -10.3, +1.2, -3.0 (6.7) | +0.1, -5.5, -4.4, -4.4 (7.4) |

The horn's lip is 1-3 dB darker at 1.5-4 kHz at every dynamic, 2-5 dB brighter above 4 kHz
at pp and mf and 5-7 dB darker there at ff; over notes and bands it is as near him as the trumpet's lip (nearer at pp and ff).
Both are short of his 1.5-4 kHz at pp and mf (the listening point's open question, not the
lips').

**Which way the lips strike** (`horn_lips.py phase`: the phase of the lips' opening against
the cup's pressure at the note's frequency, on the open partials 2-10 at the tension in
tune). The trumpet's lip leads by 1-16 degrees (a valve the breath blows open, played over its
resonance); the horn's lip lags by 0-15 degrees at half the mf breath and at mf (-15 to +2:
the cup's pressure opens it, played under its resonance). Yoshikawa measured that sign on
horn players' lips (JASA 97, 1995); the paper could not be fetched, so no claim is made
from it here.

**The listening set, the two lips side by side** (`horn_phrases.py listen --lip L --hands H
--phrases ... --out lips/listen` -> `reports/brass/horn/lips/listen/`, the screen in
`lips/listen.json`; each take dry and `_plate`, -20 LUFS, the horn's player with its random
part, seed 1). A pair is `<phrase>_hand_<hand>_player_lips_trumpet` against `..._lips_horn`.
**Heard (2026-12-15; these files are kept).** The user: "the trumpet one sounds a little
thinner, and the other one sounds a little rounder and fuller. I like the non trumpet one in
it's general sound, but obviously the trumpet seems a little more well behaved." No file was
named, and the default was not asked to change: the horn's lip is the one liked for its
sound, its behaviour is what is open.

| Phrase | What to hear | The trumpet's lip (screen) | The horn's lip (screen) |
|---|---|---|---|
| `soft_top_hand_normal` | long tongued notes F4 to C5 and back at p: the register the lips were made for | 6 of 8 notes alternate 1.1-1.4 dB between periods | none flagged |
| `soft_top_slur_hand_normal` | the same line slurred | 5 of 8 alternate | none flagged |
| `terraced_f4_hand_normal` | F4 at pp, p, mf, f, ff | the pp step alternates 1.2 dB | the pp step steady |
| `swell_f4_hand_normal` | F4 from soft to loud and back | none flagged | none flagged |
| `melody_hand_normal` | the slow melody at mf | none flagged | none flagged |
| `slur_call_hand_normal` | lip slurs over the open partials | none flagged | none flagged (the practised slurs) |
| `fanfare_hand_normal` | loud, tongued: is the loud tone rougher (the second oscillation)? | 6 short notes' first 0.1 s spread 0.6-1.0 dB between cycles | the same 6, 0.7-2.0 dB (the two F3s most) |
| `melody_hand_stopped` | the stopped melody | D4 45 c flat | F4 49 c and D4 51 c flat |
| `call_hand_stopped` | the stopped call, tongued | none flagged | the first F3 alternates 0.6 dB |
| `swell_f4_hand_stopped` | a stopped F4 from soft to loud: the loud end's flicker | none flagged | none flagged |

(On both lips the p step of `terraced_f4` reads a cycle spread of 0.7 dB with no alternation:
the level settling inside the screen's window.)

**The stopped line** (2026-12-15; `reports/brass/horn/lips/stopped/listen/`, the screen in
`lips/stopped/listen.json`). The user on the lips' set: "the stopped goes flat as the scale
ascends, and that's about it actualy. The other ones are pretty well behaved. If we can fix
the stopped version a bit, that should be fine, and we can adopt that lip". In the heard
takes the stopped call read F3 +11, B flat 3 -16, D4 -31, F4 -31 c, the melody's F4 -48.

- **The cause.** Stopped, these lips play 25-90 c under a resonance (the trumpet's lip
  nearer it), and over the slot's top the next partial sounds. A note is in tune with its
  margin kept where a resonance lies 35-75 c over it (F3 on the first valve, 55 c over: in
  tune at every breath). The first pick counted a slot's last steady tension as a place, so
  it chose resonances on the note (F4: the first valve, 10 c over), and the path's margin
  then took the note 15-40 c flat.
- **The pick scores what the path will play** (`horn_chart.place_cents`: the tension
  `horn_dynamics.guarded` takes on the trial's cells, `GUARD` 0.025; the window to 125 c over
  the note, where the trials showed resonances past about 85 c play sharp). Five notes
  change: **F4 to 2-3** (55 c over), D4 to 1-3, G sharp 2 to 1-3, B flat 2 to 1, F5 to 1-2;
  29 of 38 notes have a place within 25 c at all five breaths. Only those notes' grids and
  paths were played again (their cells are keyed by note, not by fingering: the old ones are
  set aside as `dynamics/*_stopped_horn_chart1.json`).
- **The slot's edge, looked for finely** (`horn_dynamics.py path --refine`,
  `refine_wants`): the path knew an edge to the grid's step (0.025 of tension, 43 c), so a
  row kept its margin to a "last steady cell" up to a step under the real edge. Where the
  margin leaves a row more than 5 c off pitch, cells are now run between the last steady
  one and the first that fails, down to a quarter step; the edge then counts half a step
  inside the first failing cell (`EDGE_BACK`: with the edge at the finely found last steady
  cell, the stopped A2 at ff sat 0.006 under a jump and sounded the next partial). 41 of 185
  rows moved; B flat 3 at mf 12 -> 7 c flat, D sharp 4 27 -> 23. A path fitted this way
  writes each row's room and floor from those edges. The normal hand's path is not refitted
  (its takes are the heard ones, and reproduce to the sample with these changes in).
- **A fault found on the way**: `horn_dynamics.py` had two constants named `JUMP_C` (the
  path's cost per cent of tension moved between breaths, 0.5; and how far off another
  partial sounds, 100), so the first was 100 while the horn's lip was fitted. The second is
  `OTHER_C` now. On the stored grids the path's starting tensions differ on 7 of 480 rows
  (normal) and 9 of 189 (stopped) with the horn's lip, on none with the trumpet's; the rows
  themselves are read from the steepened cells, so the stored paths stand.

| Stopped, the horn's lip | The first pick (heard) | Now |
|---|---|---|
| The call, as played: F3, B flat 3, D4, F4, D4, B flat 3, F3 | +11, -16, -31, **-31**, -39, -15, -3 c | +11, -13, -29, **+3**, -39, -11, -3 c |
| The melody's F4, D sharp 4, the lowest D4 | -48, -33, -51 c | -11, -28, -52 c |
| Every note held (the check): pitch, c rms, pp to ff | 12.1, 11.2, 12.9, 12.7, 11.9 | 10.9, 10.1, 10.2, 10.4, 10.5 |
| Notes off pitch / unsteady at f / at ff | 0 / 8 / 5 (one more at mf) | 0 / 6 / 6 |
| F4 held, pp to ff | -14, -20, -38, -26, 0 c | +12, 0, 0, -4, -3 c |
| B flat 3 held | -5, -6, -12, -12, -8 c | -5, -6, -7, -9, -8 c |
| D4 held | -26, -30, -33, -28, -16 c | -22, -27, -33, -29, -17 c |
| pp to ff, the median note; sound power pp, mf, ff (loudest) | 24.9 dB; 79.8, 90.9, 102.9 (110.0) | 24.9 dB; 79.9, 91.0, 102.8 (111.8) |

**What it does not fix: D4.** Its two fingerings (the first valve, 1-3) have their
resonance 2-5 c over the note, and the slot ends 20-24 c under the note at pp to mf; with
the margin D4 is 22-33 c flat, as with the trumpet's lip (22-28 c), and the player's random
part (9 c sd of pitch on a stopped note) takes one of the melody's to -52 c. The next
resonances are 99 and 113 c over (they play 32-54 c sharp). D sharp 4 (13-23 c flat) and
G sharp 3 (18-26 c) are the same case. It is the B flat side's own gap; the F side would
give seven more fingerings a note. The files: `<phrase>_stopped_before` (a copy of the take
heard) against `<phrase>_stopped_fixed` for the call, the melody and the swell on F4;
`slur_call`, `terraced_f4` and `fanfare` only `_fixed` (the last two are bounded by their
peaks at -21 and -23.7 LUFS; the pairs are at -20). The screen: the call's first F3
alternates 0.6 dB (as heard), the melody's low D4 -52 c, the loud F4 steps flicker
0.55-0.63 dB and the fanfare's short loud notes 0.5-1.3 dB (the second oscillation).

**Lips by name.** A lip has its own tensions, levels, slide and (for a hand with its own
chart) fingerings, so every file carries the lip's name but the first lip's
(`horn_lab.LIPS`, `SLIDE_M`, `lip_tag`; `--lip NAME` on `horn_notes.py`, `horn_dynamics.py`,
`horn_phrases.py`, or `$TUTTI_HORN_LIP`; `config/brass/horn.json` is the trumpet's lip's,
`horn_horn.json` the horn's). **`horn_lab.LIP_DEFAULT` is "horn" since 2026-12-15** (the
user's ear, above): a script with no `--lip` plays the horn's own lips, and a study of the
first lips asks for them by name (`--lip trumpet`; their files have no lip in their names,
and a take with the horn's lips carries `_lips_horn` wherever it is written, so
`player/listen/`, the first lips' set, is not written over). The leak's lossy bell has not
been played with the horn's lips: if `--bells leak` starts a bell's solution there, it is on
3 workers at most. The horn's lip's files, in the order they are made (`--lip horn`, or
nothing):

| Step | Command | Writes |
|---|---|---|
| The stopped fingerings | `horn_chart.py play`, then `pick --hand stopped` | `notes/chart_stopped_horn.json` |
| The linear grids | `horn_dynamics.py grid --hand normal`, `--hand stopped` | `dynamics/grid_<hand>_horn.json` |
| The paths | `horn_dynamics.py path write --hand normal --guard 0.025`; stopped: the same with `--refine --xs 0.4 0.63 1.0 1.6 2.5 --rounds 0` | `dynamics/path_<hand>_horn.json`, `config/brass/horn_horn.json` |
| The slurs | `horn_phrases.py practise`, then `table` (2 016 two-note lines on the linear bore, under half an hour) | `player/slur_practice_normal_horn.json`, `config/brass/horn_slurs_horn.json` |
| The checks | `horn_phrases.py slurs`, `check --hand normal`, `check --hand stopped` | `player/slurs_normal_horn.json`, `player/check_<hand>_horn.json` |

(The slurs were practised before the edge margin moved the path; the table stores each
arrival as the lips' resonance over the note's frequency, and the slur study was replayed on
the final path.) Times on 14 cores: a path from nothing about 75 min a hand (every cell on
the steepened bore), a rewrite from stored cells 2 min, the slur study 12 min, a check
8-10 min.

**No port to Rust was needed.** A held second costs 0.94 s on the linear bore and 10.5 s on
the steepened one, all of it inside the Rust loop already (the Python around it 0.1 s); the
steepening is six flux evaluations a step over 932 nodes. Making that faster means changing
arithmetic the trumpet's stored results depend on to the bit: not done.

## The F side

*(2026-12-15, after the stopped line. The user, asked whether the stopped D4 wanted the F side:
"ya, we can the f side now".)*

A double horn is two horns on one bell: the thumb valve sends the air through a longer set of
slides, a fourth lower (F), and a hornist plays stopped notes on that side. It is built as
valves in the tube the horn already has, so the bell and every one of its solutions are the B
flat side's (`horn.Geometry.f_loops_m`, `horn.F_LOOPS_M`; the bell's body is the main bore
only).

**The model** (provisional, model knowledge: the measured Paxman 40's other side is an F alto,
and no double horn's bore with its slides is published). Four more valves in the cylinder
after the three: the thumb's loop, and behind each valve an extra loop that is down with it on
the F side (a compensating horn's layout; in a uniform cylinder it is the same tube as a full
double's separate F slides). A fingering "F12" is the valves 1 and 2, the thumb, and those two
valves' extra loops (`horn.f_side`, `horn.F_COMBOS`, `horn.keys_of`). The engine is unchanged:
`brass.py` takes any number of valves.

**The loops, as a maker cuts the slides** (design: optimized, `scripts/brass/horn_impedance.py
fside` -> `reports/brass/horn/impedance/fside.json`; the hand out, as the valves were tuned):

| Loop | Length | Tuned on | Resonances 3-12 against the tempered interval |
|---|---|---|---|
| The thumb's | 998.7 mm | the open F side's 4th, 8th, 12th on the open B flat side's 3rd, 6th, 9th (the notes the sides share: a player tunes one side to the other on them): +2.5, -1.2, -1.6 c | |
| Valve 2's extra | 89.4 mm | a semitone under the open F side | F2: -12 to +5 c |
| Valve 1's extra | 146.8 mm | a whole tone | F1: -13 to +9 c |
| Valve 3's extra | 219.2 mm | with the second, a major third | F23: -26 to +13 c |
| | | | F12: -12 to +17 c, F13: -12 to +31 c, F123: +6 to +51 c (sharp, as on any valved brass) |

**Against a measured double horn** (Dell 2010's Yamaha 668: the open F and open B flat sides'
impedances, no hand; `data/datasheets/dell_2010_fig4_*.csv`, `fig5_*.csv`). The two horns
differ as horns (our open B flat side against the Yamaha's: +13 c in the mean, 26 c rms about
it), so the check is the interval between the sides, resonance by resonance:

| The F side's resonance under the B flat side's of the same number | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ours, cents | 569 | 494 | 509 | 489 | 510 | 513 | 506 | 495 | 497 | 518 | 521 |
| The Yamaha 668 | 606 | 527 | 530 | 506 | 516 | 518 | 512 | 516 | 513 | 522 | 494 |

Ours is 13 c narrower in the mean and 17 c rms about that. The offset is how that Yamaha's F
slide stood: its shared notes (F side 4 / 8 / 12 against B flat side 3 / 6 / 9) are 27, 21 and
22 c apart, where ours are tuned together. The normal hand lowers the open F side's
resonances 13 to 29 c (the Yamaha's cast hand 7 to 17 c; on the B flat side ours is on five
measured hands' mean).

**Where it is played** (`horn_lab.DOUBLE`, `horn_lab.geo_for`): the stopped horn with the
horn's own lips, alone (since 2026-12-16 the normal hand too: "The normal hand on the double
horn"). A valve left up still changes the tube by a part in 1e4 (its sealed
ports), so the normal hand, the hand out and every result of the trumpet's lip stay on the
three-valve horn they were fitted on and reproduce to the sample; a hand's config says which
horn its dynamics were fitted on (`f_loops_m` in `config/brass/horn_horn.json`'s hand), and
the player builds that one (`horn_player.geo_of`). The double horn's network is a third
larger (1 338 nodes for 1 009): a steepened note costs 40 s for 24 (measured: 570 in
27 min on 14 workers).

**A resonance's number** (`horn_notes.resonances_of`): the chart counted the first peak over
60 Hz as the second resonance; with the F side's valves down the second lies under 60 Hz
(F123: 55.5 Hz). The second is now the first peak over 1.1 x the fingering's nominal
fundamental (the pedal lies at 0.65-0.75 x it), from 40 Hz; the B flat side's numbers are
unchanged.

**The stopped chart on both sides** (`scripts/brass/horn_chart.py play | pick`,
`reports/brass/horn/notes/chart_played_stopped_horn.json`, `chart_stopped_horn.json`). Every
fingering of both sides with a resonance within -20 to +125 c of a note was played on the
linear bore (23 545 trial notes, 51 min), and the pick is the stopped line's rule: the place
the path would play, within 25 c at the most breaths, the nearest pitch, the fewer keys (the
thumb is a key; a valve's extra loop is not). 37 of 38 notes have a place at every breath (29
on the B flat side alone); 20 notes change fingering. D4 takes F1 (its resonance 24 c over the
note: no B flat fingering has one between 5 and 99 c), D sharp 4 F2, G sharp 3 F1, A4 F2,
B flat 4 F 1-2-3.

**The loud breaths, on the steepened bore** (`horn_chart.py loud`). The trials are linear;
loud, the steepened bore shows the lips' second oscillation, and a picked fingering can have
no steady tension there. The path then ends at mf and the note's ff is its mf: B4, D5 and E5
on the first pick, **and F sharp 4, D5 and D sharp 5 on the B flat side's chart, which had
gone unnoticed** (their ff targets equal their mf's in the config as it was; G2, G sharp 2
and A2 ended at f). For a note whose fitted path misses a breath, the four best fingerings of the
pick's order are played on the steepened bore at 1.6 and 2.5 x the mf breath, and the pick
takes the first with a place at both: B4 1-2-3 (F1 had none), D5 F 1-2 (1-2: one), E5 2 (F0:
one). Every note's path now reaches its loud end but G2's (93 dB at f, 14.8 dB of range, as
before); the next smallest range is 17.3 dB.

The chart: E2 1, F2 0, **F#2 F12**, G2 123, **G#2 F123**, **A2 F13**, B flat 2 1, B2 2,
**C3 F1**, C#3 123, **D3 F0**, D#3 23, E3 12, F3 1, F#3 2, G3 0, **G#3 F1**, **A3 F2**,
**B flat 3 F123**, B3 2, C4 0, **C#4 F12**, **D4 F1**, **D#4 F2**, **E4 F0**, F4 23, F#4 12,
**G4 F12**, **G#4 F1**, **A4 F2**, **B flat 4 F123**, B4 123, C5 13, C#5 23, **D5 F12**,
D#5 1, E5 2, F5 12 (17 on the F side).

**The refit and the check** (`horn_dynamics.py grid`, `path write --guard 0.025 --refine`,
`horn_phrases.py check`; the stopped hand, the horn's lips, the double horn; from nothing:
the grid 26 min, the path 48 min for 1 041 steepened notes, the check 11 min). Every note
held through the player with nothing random:

| Stopped, the horn's lips | The B flat side alone | **The double horn** |
|---|---|---|
| Pitch, c rms, pp to ff | 10.9, 10.1, 10.2, 10.4, 10.5 | **4.8, 2.9, 4.1, 7.7, 8.8** |
| Notes more than 20 c off, pp to ff | 4, 4, 3, 4, 2 | **0, 0, 0, 0, 1** (G sharp 4 at ff, -24.5 c) |
| Notes off pitch (over 40 c) / unsteady at f / at ff | 0 / 6 / 6 | 0 / 7 / 5 |
| D4 held, pp to ff | -22, -27, -33, -29, -17 c | **-4, -7, -12, -18, -19 c** |
| D sharp 4 | -13, -18, -23, -14, -3 | 0, 0, 0, -11, -6 |
| G sharp 3 | -18, -22, -26, -23, -15 | +12, +3, 0, 0, -2 |
| F sharp 2 | -30, -25, -17, -12, -7 | -10, -2, 0, 0, 0 |
| A4 | +28, +20, +10, +1, -13 | 0, -1, 0, -3, -20 |
| B flat 4 | +31, +24, +16, +7, +1 | +2, 0, 0, -7, -5 |
| pp to ff, the median note (the smallest); sound power pp, mf, ff (the loudest note) | 24.9 dB (11.2; five notes under 14 dB); 79.9, 91.0, 102.8 (111.8) | 25.1 dB (14.7, G2; the next 17.3); 79.6, 90.9, 104.0 (112.3) |
| The call as played (the player's random part): F3, B flat 3, D4, F4, D4, B flat 3, F3 | +11, -13, -29, +3, -39, -11, -3 c | +11, -6, **-8**, +3, **-17**, -7, -4 c |
| The slurred call | +10, -7, -35, +2, -33, -14, -5 | +10, -2, -14, +2, -11, -8, -5 |
| The melody's three D4, its D sharp 4, its F4 | -28, -52, -35; -28; -11 | -7, -30, -14; -7; -12 |
| The fanfare's three D4 (loud, short) | -37, -38, -30 | -20, -20, -19 |

**What it does not fix.** D4 at f and ff is 18-19 c flat and the notes between D4 and C sharp
5 that are more than 15 c flat when loud (E4 at f, G sharp 4, C sharp 5, A4 at ff) all sit
under tensions that are unsteady on the steepened bore: the horn's lips' second oscillation
(Open item 2), not a missing resonance. The player's random part still takes a single D4 to
-30 c (the even player: -12). New costs: the stopped C3 on F1 is 4, 10 and 16 c flat at pp, p
and mf (in tune on the B flat side's second valve, which the linear trials read 2-24 c flat
with no place at ff, and F1 6-14 c), F sharp 4 and B4 are 14-15 c sharp at pp, G2 is 19 c
flat at ff. The
fanfare's B flat 4 reads -18 c with the random part (-8 even).

**The listening set: `reports/brass/horn/fside/listen/`** (24 files; the screen in
`fside/listen.json`; the takes as rendered, the even player's too, in `fside/work/`). **Heard
(2026-12-15): "f side sounds good"; the files are kept.** Per phrase `<phrase>_stopped_bflat` against `<phrase>_stopped_fside`, dry and
`_plate`, each pair at one loudness (-20 LUFS; `terraced_f4` at -21.2 and `fanfare` at
-23.7, bounded by their peaks, the louder of a pair lowered 0.1-0.3 dB to the other). The
`_bflat` files are copies of the stopped line's `_fixed` takes (`lips/stopped/listen/`,
unheard), so this set replaces that one for the ear.

| Phrase | What to hear |
|---|---|
| `call`, `slur_call` | the line F3, B flat 3, D4, F4 and back: D4 was the flat step (-29 to -39 c; now -8 to -17) |
| `melody` | D4 three times, D sharp 4, F4 at mf: the second D4 -52 -> -30 c, D sharp 4 -28 -> -7 |
| `fanfare` | loud and short: D4 -37 -> -20 c; its short loud notes flicker 0.6-1.6 dB between periods in both (the lips' second oscillation) |
| `swell_f4`, `terraced_f4` | the control: F4 keeps its B flat fingering (2-3), the two takes should sound alike |

The screen flags nothing new: the call's first F3 alternates 0.8 dB (0.6 before), one
B flat 3 of the melody and two steps of `terraced_f4` read a cycle spread of 0.5-0.6 dB with
no alternation.

**The files.** The B flat side's stopped fit is kept beside the new one as `*_bflat.json`
(`notes/chart_played_stopped_horn_bflat.json`, `chart_stopped_horn_bflat.json`,
`dynamics/grid_|cells_|path_stopped_horn_bflat.json`, `player/check_stopped_horn_bflat.json`),
and the config as it was as `dynamics/config_horn_bflat_stopped.json` (the stopped line's
takes were played from it). The normal hand's section of `config/brass/horn_horn.json` is
untouched, and `horn.json` (the trumpet's lip) whole.

**Not done.** The normal hand on the double horn (the 5th resonance's flat notes B3-D4 and
everything under E2 are the F side's on a real horn: a refit of the heard takes, the user's
call); slurs between the sides (the rules read a note's resonance number on its own side; the
thumb and the valves move as pistons, at once); the stopped horn's slurs are not counted;
D4 on F 2-3 on the steepened bore. *(The normal hand: done, the next section.)*

## The normal hand on the double horn

*(2026-12-15 / 16. The user on `fside/listen/`: "f side sounds good, let's do this 75 min
refitting now". The 75 minutes were the single horn's path: on the double horn the grid took
25 min and the path 111 min.)*

The normal hand with the horn's own lips now plays the double horn (`horn_lab.DOUBLE`
`{"horn": ("stopped", "normal")}`); the hand out, and every hand of the trumpet's lip, stay on
the three-valve horn. The B flat side's fit is kept beside the new one as `*_bflat.json`
(`dynamics/grid_|cells_|path_normal_horn_bflat.json`, `dynamics/config_horn_bflat.json`,
`config_horn_slurs_bflat.json`, `player/check_|slurs_|slur_practice_normal_horn_bflat.json`),
and the heard takes in `lips/listen/` were played from it: they are not written over.

**The chart, chosen by playing** (`horn_chart.py play | pick --hand normal`,
`notes/chart_played_normal_horn.json`: 27 710 trial notes on the linear bore, every fingering
of both sides with a resonance within -20 to +125 c of a note). The stopped horn's rule, and
one more: **a hornist keeps the fingering they know** (`horn_chart.KEEP_C`, design: the
horn's B flat chart's fingering stays where it has a place at as many breaths as the best and
plays within 5 c of it). 27 notes keep their fingering; 11 move:

| Note | Was (the horn's B flat chart) | Now (its resonance re the note) | The place the path would play, pp to ff, on the linear trials |
|---|---|---|---|
| F2 | 13 (-31 c) | **23** (+67 c) | -22, -14, 0, 0, -1 c -> 0 at every breath |
| F sharp 2, G2 | 23, 12 (the resonance more than 20 c under the note: not tried) | **12** (+78 c), **1** (+82 c) | 0 at every breath (held on the B flat fit: F sharp 2 -18 c at pp, -28 at ff; G2 -18 at ff) |
| G sharp 2 | 1 (-18 c) | **2** (+92 c) | -13, -8, 0, -4, -1 -> 0 |
| B3 | 12 (the fifth resonance, -3 c) | **F2** (+9 c) | -14 to -10 -> -5 to -2 |
| C4 | 1 (the fifth resonance, more than 20 c under) | **13** (the sixth, +17 c) | 0 at every breath (held on the B flat fit: -24 to -32 c) |
| C sharp 4 | 2 (the fifth, -20 c) | **F23** (+14 c) | -31 to -26, no place within 25 c -> -4 to -1 |
| D4 | 0 (the fifth, -10 c) | **12** (the sixth, +15 c) | -20 to -13 -> 0 |
| D sharp 5 | 1 (+26 c) | **F1** (+30 c) | the only fingering with a place at pp; 14-17 c sharp at every breath (1: none at pp, then +8 to +19) |
| E5 | 2 (+34 c) | **23** (+5 c) | none at pp and p, then +23 to +26 -> none at pp, then 0 |
| F5 | 0 (+37 c) | **12** (+15 c) | none at pp, then +27 to +38, outside 25 c -> none at pp, then +2 to +8 |

A second resonance lies about a semitone under its fingering's nominal note on both sides, so
F2 to G sharp 2 take the fingering a semitone shorter, as the notes under E2 do ("The notes
under E2").

No normal-hand note is on the fifth resonance any more, so the lip slurs to and from it
(4-5, 5-6, 3-5, 5-8) are no longer lip slurs: `horn_phrases.slur_pairs(hand)` keeps the 10
pairs whose two notes the chart plays open.

**The refit** (`horn_dynamics.py grid`, `path write --guard 0.025`; the grid 25 min for
38 x 273 linear notes, the path 111 min for 2 465 steepened notes on 14 workers; no row of
the path is without a steady tension, so the `loud` step had nothing to do). Every note held
through the player with nothing random (`horn_phrases.py check`, 13 min):

| The normal hand, the horn's lips | The B flat side alone | **The double horn** (the same 38 notes) |
|---|---|---|
| Pitch, c rms, pp to ff | 10.9, 10.4, 10.6, 11.5, 14.0 | **4.7, 4.0, 3.7, 4.9, 6.9** |
| Notes more than 20 c off, pp to ff | 4, 4, 5, 5, 7 | **1, 0, 0, 0, 1** (D sharp 5 at pp +25 c, A2 at ff -21 c) |
| Notes more than 10 c off | 11, 8, 7, 8, 13 | 1, 1, 1, 4, 7 |
| Notes off pitch (over 40 c) | 0 | 0 |
| Unsteady notes | pp: D5, D#5 | pp: C#5, D5; **p: D#5, E5, F5**; ff: B flat 2 |
| C4 held, pp to ff | -24, -26, -26, -31, -32 c | **0, 0, 0, 0, 0** |
| C sharp 4 | -22, -22, -26, -26, -26 | -3, -4, -9, -12, -15 |
| D4 | -13, -13, -18, -19, -16 | **0, 0, 0, 0, 0** |
| B3 | -9, -8, -11, -11, -19 | -4, -5, -10, -10, -11 |
| F2 / F sharp 2 at ff | -16 / -28 | +2 / +1 |
| E5 | +27, +28, +29, +29, +25 | -7, -2, 0, 0, 0 |
| F5 | +26, +31, +33, +34, +37 | +4, +4, +4, +7, +7 |
| D sharp 5 | +19, +15, +23, +23, +20 | +25, +19, +18, +19, +13 |
| pp to ff, the median note (the smallest) | | 26.8 dB (13.7, F5; E5 17.3; the next 20.7) |

**What it costs, and what it does not fix.** D sharp 5 stays 13-25 c sharp (no fingering of
either side has a better place at every breath). E5 and F5 at p, with D sharp 5, now count as
unsteady (they were steady at p on the open horn and the first valve, 25-31 c sharp): the ear
on `top_line` says which is worse. A2 and B flat 2 are 21 and 12 c flat at ff as before (the
path's tension is held under an unsteady edge). C sharp 4 is 9-15 c flat from mf up, D sharp 4
4-8 c (it was in tune: the same fingering, the path's margin).

**The lip slurs** (`horn_phrases.py slurs`, the 10 open pairs at p, mf, f, up and down). With
the B flat fit's practised table (its arrivals are kept as the lips' resonance over the
note's frequency, so they carry over) 118 of 120 land with nothing random and 238 of 240 with
it: B flat 2 up to F3 at f went a partial past. Practised again on this fit (`practise`,
1 440 slurs on the linear bore, 6 min; the old takes in
`player/slur_practice_normal_horn_bflat.json`, the first screen in
`player/slurs_normal_horn_oldtable.json`): **120 of 120 and 240 of 240**, landing in a median
30-50 ms (the trumpet's player on the same slurs: 94 of 120).

**Two player rules found by the phrases** (the first render of the set,
`fside/normal/work_first/`, unheard: the melody's last slurred C4 and the D4 after it sounded
a partial up, +218 c, and one tongued B flat 4 of `soft_top` a partial down, -205 c; both
`Habits`, on by default, off for a take made before 2026-12-16):

- **A slur between two fingerings is judged on the new note's tube**
  (`horn_player.slur_from`, `Habits.slur_by_tube`). The rules and the practised table read a
  slur by its two notes' resonance numbers, which is the lips' move only on one tube. On this
  chart B flat 3 (open, the 4th) to C4 (1-3, the 6th) is a whole tone, and the table's 4-6
  row (B flat 3 to F4) took the lips 74 c over C4's tension, whose slot has 39 c of room.
  Now the lips come from the new tube's partial nearest the old note's pitch: where that is
  the new note's own the valves alone make the slur; where it is another than the old note's
  number the rules play it from there, and the table (practised on one tube) is not used.
- **The random part stays over the slot's floor at the breath as played**
  (`Habits.lips_floor_played`). The bound was read at the note's written dynamic; that
  B flat 4 at p, its level drawn 0.5 dB down, had 45 c of floor for the 53 the bound was read
  at, and a tongued note's lips arrive from 20-30 c under its tension: it started 74 c under
  and stayed on the partial below. The bound now follows the breath's track and counts how far
  under the note's tension the lips already are.

With them the melody and `soft_top` screen clean. The stopped hand's six heard phrases played
with the two rules (`fside/work_rules/`, a check, unheard; `fside/work.json` against
`fside/work_rules.json`): every note within 2 c of the heard take's, two notes' steadiness
moved (the call's second D4 0.47 -> 0.19 dB of cycle spread, one short F4 of the fanfare
0.82 -> 0.97), `swell_f4` the same sample for sample. The heard stopped files stay as they
are; they reproduce with both rules off.

**The listening set: `reports/brass/horn/fside/normal/listen/`** (48 files; the screen in
`fside/normal/listen.json`; the takes as rendered in `fside/normal/work/`, the B flat fit's
three new phrases in `work_bflat/`). **It awaits the ear.** Per phrase `<phrase>_normal_bflat`
against `<phrase>_normal_double`, dry and `_plate`, each pair at one loudness (-20 LUFS;
`low_loud` at -23.1 and `fanfare` at -20.9, bounded by their peaks, the louder of a pair
lowered 0.5-2 dB to the other). The `_bflat` files of seven phrases are copies of the heard
`lips/listen/` takes.

| Phrase | What to hear (the notes' pitch as played, B flat fit -> double horn) |
|---|---|
| `fifth_line` (new) | B flat 3 up to E flat 4 and back by semitones: C4 -31 / -35 -> -4 / -7 c, C sharp 4 -25 / -34 -> -4 / -16, D4 -23 / -20 -> -4 / -2 |
| `low_loud` (new) | B flat 2 down to F2 at ff: G sharp 2 -21 -> +4 c, F sharp 2 -32 -> -2, F2 -23 -> -6; A2 -20 and the last B flat 2 -29 in both |
| `top_line` (new) | B flat 4 up to F5 at f: E5 +26 -> -3 c, F5 +35 -> +7, D sharp 5 +30 / +22 -> +23 / +17 |
| `slur_call`, `melody` | D4 -19 -> -3 c in the call; the melody's D4s -16, -31, -21 -> +1, -12, -3, its C4s -27, -33, -31 -> 0, -5, -5 |
| `fanfare` | loud and short: D4 -21 -> -4 c; the short loud notes flicker between periods in both (the lips' second oscillation) |
| `soft_top`, `soft_top_slur` | G4 +6 / +8 -> -1 / +2 c; otherwise the control |
| `swell_f4`, `terraced_f4` | the control: F4 keeps its fingering, the takes should sound alike |
| `under_e2`, `_soft`, `_loud`, `_slur` (no B flat side take) | E2 down to B1 and back: every note within 6 c but the returning D2 (-8 to -15 c with the player's random part) |

The screen flags the fanfare's short notes (as on the B flat fit), one step of `terraced_f4`
(a cycle spread of 0.7 dB, as before) and the first B flat 2 of `low_loud` (1.0 dB; 0.6
before: B flat 2 at ff counts as unsteady on this fit).

## The notes under E2

*(2026-12-15 / 16. The user, told that B1 to E flat 2 did not speak: "I think it's still worth
doing ... let's try to get those lower notes sounding", with a night's computing.)*

**They were never missing: the pitch was misread.** `lip_soft.line_hz` reads a held note's
pitch from the strongest line of the cup's pressure from 80 Hz up, which is right for the
trumpet (its lowest note is E3). A horn note under E2 has its fundamental under 80 Hz (B1
61.7 Hz to E flat 2 77.8 Hz), so it was read on its second harmonic: every trial of B1 to
E flat 2 came back 1 200 c sharp and unsteady, and was first reported to the user as "the
notes sound the octave above". The waveforms say otherwise (the cup's strongest line is the
fundamental; the period is the note's).

**The horn's own reading** (`horn_lab.measure`, `low_line_hz`; from E2 up it is
`lip_soft.measure` itself, so every stored fit reproduces): under E2 the line is looked for
near the note first (0.75 to 1.4 x it) and is the pitch where it is within 15 dB of the cup's
strongest line (design: a fundamental further down is an upper regime's subharmonic);
otherwise the strongest line is read, as before. `tests/brass/test_horn_player.py` holds it on
made tones (a strong second harmonic, the octave above, the fifth above). The trials read an
octave high are kept in `notes/chart_played_normal_horn_folded.json`.

**The chart** (`horn_chart.py play | pick`; under E2 the trial's window reaches -130 c,
`LOW_WINDOW_C`, so each note's own F side fingering is tried; 1 190 trial notes):

| Note | A hornist's fingering: its second resonance, the place the lips find (pp to ff, c) | **The pick**: its second resonance, the place |
|---|---|---|
| B1 | F123: -93 c; -52, -40, -21, -3, -18 | **F13**: -7 c; 0 at every breath |
| C2 | F13: -107 c; none, -55, -38, -23, -30 | **F23**: -4 c; 0 |
| C sharp 2 | F23: -104 c; none, -58, -40, -36, -14 | **F12**: +11 c; 0 |
| D2 | F12: -89 c; -59, -54, -33, -19, -33 | **F1**: +14 c; 0 |
| E flat 2 | F1: -86 c; -57, -52, -34, -27, -35 | **F2**: +27 c; 0 |

A fingering's second resonance lies about a semitone under its nominal note (the open F
side's is 83.5 Hz, 77 c under F2, in the model **and on Dell 2010's measured Yamaha 668**:
0.0 c apart). A hornist plays the nominal note on it all the same, the lips far over the
resonance with the note's harmonics on the fourth, sixth and eighth; ours follow the
resonance and play 20-60 c flat there, so each note takes the fingering a semitone shorter,
whose second resonance is on the note. **The low notes' fingerings are therefore not a
hornist's** (a model fault of the lips, not of the tube; open). Where two fingerings tie, a
note under E2 takes the nearer resonance, not the fewer keys (`ranked(close=)`: C sharp 2 on
F1, 114 c over the note, holds 0.975-1.05 x at mf where F12 holds 1.025-1.325 x).

**The fit** (`horn_dynamics.py grid | path write --notes 35 36 37 38 39`: 3.5 min and
14 min, 325 steepened notes). All five have a path from 0.25 to 4 x the mf breath, on pitch
at every one of the 13 breaths on the steepened bore; held through the player:

| | B1 | C2 | C sharp 2 | D2 | E flat 2 |
|---|---|---|---|---|---|
| Pitch, pp to ff, c | +1, +1, +1, +1, +1 | 0, 0, 0, 0, 0 | +1, +1, 0, +1, +1 | +1, +1, +1, +1, +1 | 0, +1, +1, +1, +1 |
| Sound power, pp / mf / ff, dB | 67.1 / 80.5 / 93.9 | 68.2 / 81.5 / 95.1 | 69.3 / 82.7 / 96.2 | 70.2 / 83.6 / 97.1 | 71.7 / 85.2 / 98.7 |

An independent reading on the sound at the listening point (the autocorrelation's period, at
pp, mf and ff of each note on the steepened bore): the note's own period within 1 c, with the
autocorrelation at half that period negative or zero (-0.84 to +0.04): not the octave. The
radiated fundamental is the strongest harmonic at pp and 7-13 dB under the fourth or fifth
at ff, as a low brass note's is.

**What is provisional.** The breath: the law is two players' on F3 and F4, extended a
twelfth down (B1's mf 0.97 kPa); the levels follow from it (mf 80-85 dB of sound power, pp
67-72: no measured hornist's low notes on disk; Weinzierl 2018's softest pp is 71 dB). The
velocity's range is the other notes' (13.5 dB each side of mf).

**Against Iowa's hornist: too much fundamental** (`reports/brass/horn/notes/
low_notes_iowa.json`; ours held through the even player at the listening point, Iowa's B1 to
F2 at mf, B1 and C2 at ff; each note's first ten harmonics re its strongest):

| The first / second / third harmonic re the strongest, dB | B1 | C2 | C sharp 2 | D2 | E flat 2 | E2 | F2 |
|---|---|---|---|---|---|---|---|
| Ours, mf | -2 / -3 / -1 | -4 / -2 / -2 | -6 / -1 / 0 | -7 / -3 / -2 | -6 / -2 / -2 | -2 / -4 / -6 | -5 / -4 / -2 |
| Iowa's hornist, mf | -16 / -11 / -8 | -19 / -13 / -8 | -19 / -11 / -7 | -16 / -9 / -4 | -18 / -9 / -4 | -17 / -9 / -2 | -16 / -9 / -2 |
| Ours, ff | -7 / -5 / -1 | -9 / -4 / -1 | -11 / -4 / 0 | -11 / -5 / -2 | -11 / -4 / -2 | -6 / -1 / 0 | -10 / -7 / -3 |
| Iowa's, ff | -19 / -13 / -9 | -19 / -13 / -8 | | | | | |

His low notes peak on the fifth to seventh harmonic with the fundamental 16-19 dB under;
ours carry 10-14 dB more fundamental and 6-9 dB more second harmonic (4.1-6.8 dB rms over
the ten). **E2 and F2, which the horn had before, are the same**: it is the low register's
tone, not the new notes'. Part is the place (ours is the sound power, his a microphone at
5 feet, where the upper harmonics beam); the rest goes with the fingering: on a fingering
whose second resonance is on the note the fundamental is fully supported, on a hornist's own
it is 85-105 c off its resonance. (Iowa's hornist plays these notes 22-51 c flat, B1 +5.)

**A low-register embouchure: two pilots** (the linear bore, a hornist's own fingerings;
`reports/brass/horn/notes/low_lip_pilot.json`, `low_lip_pilot2.json`; the lip's values
scaled one or two at a time, tensions 1.0-1.5 x the note, five breaths):

| The lip | B1 on F123, D2 on F12, E2 on F2: the steady tension nearest pitch, pp to ff (c) | The fundamental there |
|---|---|---|
| The horn's | B1 -52, -37, -13, -3, -11; D2 -59, -48, -26, -11, -27; E2 -48, -38, -20, -13, -18 | 0 to -5 dB (D2 to -11) |
| The opening 15 / 17.5 mm wide (10; the rim is 17.5) | at 17.5: B1 -35, -12, -2, -3, 0; D2 -45, -24, -11, +3, -12; E2 -35, -18, -5, -16, -10 | 0 to -10 |
| Half the mass | B1 -4, +4, +1, -4, 0; D2 -18, -5, -2, -9, -4; E2 -11, -7, +2, -7, +1 | 0 to -9 |
| **17.5 mm and half the mass** | B1 +1, -3, +6, -6, none; D2 0, +2, +2, -2, -4; E2 -2, -1, -3, -1, -3 | **-1 to -12** |
| 17.5 mm and the swing 1.5 x as long | B1 +2, +1, -2, -2, +4; D2 -11, +4, 0, +2, -5; E2 -3, +1, -4, +4, -2 | 0 to -8 |
| Twice the mass; Q halved or doubled; the channel 5 / 7 mm | further off, or no steady tension | |

(The first pilot's "mu x 2 / x 4" and "opening x 2" changed nothing: this lip's mass is
`mu_hz` and its rest opening the cap, the dials of the second pilot.) So the lips can play
these notes where a hornist does, with less fundamental, if they are wider and lighter in the
low register: plausible (a hornist opens the aperture and drops the jaw for low notes; the
mass law, 1 / f, was fitted on a trumpet's range and doubles from E3 to B1), unsourced (no
hornist's lip measurement was found: provisional).

**The trial low lip, fitted** (2026-12-16; `--lip low`, `horn_lab.LIPS["low"]`: the horn's
lip 17.5 mm wide with half the mass, design: optimized on the second pilot, provisional; the
normal hand, B1 to F2 on a hornist's own F side fingerings, `notes/chart_normal_low.json`,
`config/brass/horn_low.json`; grid, path with the 0.025 margin, check and four takes 27 min).
Nothing reads it unless asked by name.

| | B1 | C2 | C sharp 2 | D2 | E flat 2 | E2 | F2 |
|---|---|---|---|---|---|---|---|
| The fingering (the second resonance re the note, c) | F123 | F13 | F23 | F12 | F1 | F2 | F0 (-57 to -107 over the seven) |
| The path ends at, x the mf breath (the horn's lip: 4) | 2.0 | 2.0 | 2.5 | 2.5 | 3.2 | 2.0 | 4 |
| The path's worst pitch, c | 8 | 21 | 33 | 27 | 37 | 26 | 29 |
| The fundamental re the strongest harmonic, mf / ff, dB | -5 / -8 | -6 / -10 | -8 / -12 | -7 / -14 | -7 / -12 | -5 / -12 | -7 / -10 |

Held through the even player: pitch 11.4, 3.6, 10.3, 17.0, 24.2 c rms from pp to ff (the worst
-21, -6, -17, -26, -32: flat when loud), none off, C sharp 2 unsteady at ff; soft to loud a
median 26.9 dB; sound power pp 74.6, mf 88.1, ff 100.0 dB in the mean. In the four phrases
(`reports/brass/horn/lowlip/work.json`): -22 to +2 c tongued at mf, -18 to +5 at p, -34 to +2
at f, -25 to -1 slurred (the horn's lip on the short fingerings: within 6 c but for the
returning D2, -8 to -15). **So a hornist's fingerings are playable with a wider, lighter lip,
flat when loud as Iowa's hornist is there (22-51 c), but the tone's gap is not closed**: the
fundamental is 1-3 dB lower than the horn's lip's at mf and 1-6 dB at ff, against the 10-14
dB to the hornists (4.0-6.1 dB rms over the ten harmonics; the horn's lip 4.1-6.8;
`notes/low_notes_iowa_low.json`). The second pilot's "-1 to -12 dB" on the linear bore did not
carry to the fitted path.

Its takes are in the low register's listening set, below ("The wide lip on the horn's own
fingerings").

**The extra low end follows the frequency, not the note** (`notes/tone_scan_iowa_<dyn>.json`,
`tone_scan_phil_<dyn>.json`; B1 to F4 held through the even player with the horn's lip, each
tone's harmonics re its own power in 300-1500 Hz, ours less a player's, pooled by the
harmonic's frequency in third octaves; medians, dB):

| The harmonic's frequency, Hz | 50-63 | 63-79 | 79-100 | 100-126 | 126-159 | 159-200 | 200-252 | 252-317 | 317-400 | 400-504 |
|---|---|---|---|---|---|---|---|---|---|---|
| Ours - Iowa's hornist, mf | +16 | +14 | +10 | +9 | +10 | +6 | +4 | +1 | 0 | -1 |
| Ours - the Philharmonia hornist, mf | +16 | +14 | +16 | +13 | +9 | +2 | +2 | +7 | -3 | -2 |
| the same, fundamentals only | +16 | +14 | +16 | +16 | +7 | +3 | -1 | +4 | -4 | |
| the same, second and third harmonics only | | | | +9 | +11 | +2 | +3 | +8 | -4 | -2 |
| Ours - the Philharmonia hornist, ff | | +12 | +13 | +14 | +7 | +1 | +3 | +8 | -2 | -2 |
| The Philharmonia hornist - Iowa's, mf | 0 | 0 | -4 | -2 | 0 | +4 | +1 | -4 | +3 | 0 |

Two players on two recording chains (Iowa's anechoic chamber, the Philharmonia's studio)
agree within 4 dB under 250 Hz, and ours is 7-16 dB over both under 160 Hz: for the
fundamentals of B1 to D sharp 3 and for the low notes' second harmonics alike (C3 to D sharp
3's fundamentals +7, the low notes' second harmonics in the same band +11). It is the whole
horn under about 160 Hz, not the five new notes. (From 800 Hz up the two players differ from
each other by as much as ours from either.)

**It is made at the lips, not in the bell** (the same notes at mf: each harmonic in the
mouthpiece and at the listening point). The bell's transfer as played is a high-pass, as it
should be: B1's fundamental at 62 Hz leaves 23 dB weaker than its fifth harmonic at 308 Hz,
D2's 28 dB, E2's 18, A2's 18, D3's 19. Two hornists' radiated fundamental is 16-25 dB under
the strongest harmonic (their fifth to seventh), so through this transfer **the fundamental
inside a real horn is 1-11 dB over the fifth harmonic on B1, D2 and E2; ours is 20-22 dB
over it**: the pressure in our
mouthpiece falls 5-7 dB a harmonic on every note from B1 to B flat 3 (0, -6, -12, -17, -22
on B1), close to a sine, with the lips shut 8 % of the cycle and open to 2.0-2.6 mm. A low
brass note is the case where the harmonics sit on stronger resonances than the fundamental
does, so what is missing is the lips' own flow being pulse-like there (shut for a good part
of the cycle), not anything of the tube's.

**Which of the lip's dials does it: the third pilot** (`notes/low_lip_pilot3.json`; the horn's
lip with one or two values set, on the chart's own fingerings for B1, D2, E2 and A2, the
linear bore, 33 tensions x 3 breaths, 5 544 cells; per variant the steady tension
nearest pitch, all within 10 c unless said):

| The lip | The radiated fundamental re the strongest harmonic at the mf breath, B1 / D2 / E2 / A2, dB | At 2.5 x the mf breath | The level at mf re the horn's lip |
|---|---|---|---|
| The horn's | -3 / -8 / -3 / -1 | -8 / -13 / -8 / -4 | |
| The area law sharper near closure (`smooth_m` 0.75 -> 0.19 mm) | -5 / -11 / -6 / -5 | -10 / -15 / -10 / -8 | +3 to +5 dB |
| the same, 0.05 mm; the area w h (`area_exp` 1) | -6 / -12 / -6 / -8; -7 / -12 / -7 / -8 | -10 / -16 / -10 / -11; -11 / -16 / -11 / -12 | +3 to +8 |
| The lips pressed together at rest, 0.3 / 0.6 mm | -2 / -8 / -4 / -2; 0 / -2 / 0 / 0 (E2, A2 30 c flat) | as the horn's | -1 to -7 |
| The opening's Q 8 (4); the swing's Q 3.4 (1.7); the lever 1 (0.5) | -5 / -10 / -5 / -3; -5 / -10 / -8 / -2; -3 / -8 / -4 / -1 | within 3 dB of the horn's | 0 to +2 |
| **17.5 mm wide, half the mass** (the "low" lip's values) | **-13 / -17 / -12 / -9** | none / -21 / -16 / -14 | +6 to +10 |
| the same with `smooth_m` 0.19 mm | -14 / -20 / -14 / -14 | none / -23 (26 c sharp) / -19 / -16 | +10 to +14 |
| Two hornists (Iowa's, the Philharmonia's) | -16 to -25 | -19 (Iowa's ff, B1 and C2) | |

**The share of the cycle the lips are shut is not the lever**: it stays 7-10 % in every
variant in tune (pressed lips reach 13-14 % and give more fundamental, not less). What takes
the fundamental down is the flow the lips pass: an opening as wide as the rim with half the
mass moves 6-10 dB more sound at the same breath and puts the fundamental 9-17 dB under the
strongest harmonic at mf, most of the way to the hornists'. On these fingerings, where the
second resonance is near the note, it does so by more than on a hornist's own (-5 to -8 dB as
fitted above). A wide aperture for the low register is what hornists describe; no measurement
of a hornist's lip opening was found (provisional: model knowledge).

**The wide lip on the horn's own fingerings, fitted** (`--lip wide`, `horn_lab.LIPS["wide"]`:
the "low" lip's values, 17.5 mm wide with half the mass, on its own played chart;
`config/brass/horn_wide.json`, the normal hand, B1 to B2; nothing reads it unless asked by
name). The chart by `horn_chart.py`'s own trials and order on those 13 notes
(`notes/chart_played_normal_wide.json`, 3 400 linear cells; `chart_normal_wide.json`): the
horn's lip's fingerings but for F2 (1-3 for 2-3) and G sharp 2 (1 for 2): this lip plays
nearer its resonance. C2 is set by hand to F23, the horn's lip's own (the
resonance 4 c under the note, a place at four of five breaths) over the pick's F12, which is
C sharp 2's fingering 111 c over the note. Grid 8 min, path 34 min (793 steepened cells),
check 4 min.

| | The horn's lip, B1 to B2 | The wide lip | Hornists |
|---|---|---|---|
| Pitch held, pp / p / mf / f / ff, c rms | B1 to E flat 2 within 1 c; A2 21 c and B flat 2 12 c flat at ff | 0.7 / 0.6 / 1.7 / 2.8 / 7.4 (the worst +17 at ff); none off; C2 unsteady at ff | |
| The path's reach, x the mf breath | 4 | B1 2.0, C2 and C sharp 2 2.5, D2 and E flat 2 3.2, the rest 4 | |
| Soft to loud, dB | 27 | 27 (B1 20.6, C2 25.1, C sharp 2 24.6) | 23-35 |
| Sound power, pp / mf / ff, dB | B1 to E flat 2: 67-72 / 80-85 / 94-99 | 81.5 / 95.0 / 107.8 in the mean (B1 75.5 / 89.0 / 96.2), the loudest 113.7 | the whole horn 85 / - / 112, the loudest 114 (Weinzierl 2018) |
| The fundamental re the strongest harmonic at mf, B1 to B2, dB | -2 -4 -6 -7 -6 -2 -5 -8 -11 -10 -1 -2 -6 | -11 -12 -16 -16 -16 -10 -8 -18 -19 -10 -10 -10 -14 | Iowa's: -16 -19 -19 -16 -18 -17 -16 -15 -17 -17 -16 -15 -12 |
| the same at ff, B1 and C2 | -7, -9 | -14, -17 | Iowa's: -19, -19 |
| The first ten harmonics from Iowa's at mf, dB rms, B1 to B2 | 6.4 6.5 5.9 4.6 5.2 5.8 4.1 3.3 4.0 3.9 6.1 5.1 3.6 (mean 5.0) | 4.5 4.0 3.7 4.1 4.4 3.4 6.1 4.4 4.5 5.8 2.9 3.5 5.0 (mean 4.3) | |

In the phrases (the player with its random part): every note under E2 within 9 c at p, mf and
f, tongued and slurred, but for the returning D2 (-9 to -14 c, as with the horn's lip); the
B flat side's lowest notes at ff within 12 c but F2 (-20; the horn's lip: A2 -20, the last
B flat 2 -29). One note flagged in five phrases (G sharp 2 at ff, 0.5 dB between periods).
**So with a wider, lighter lip the low register is in tune from pp to ff, as loud as the
rest of the horn, and its fundamental is within 3 dB of Iowa's hornist's on seven of the
thirteen notes** (B1, C2, E2, F2 and G sharp 2 to B flat 2 stay 5-8 dB over). The cost seen so far: B1 to C sharp 2 do not reach
the loudest breaths (B1's ff is 96 dB), and the ten harmonics as a whole are nearer Iowa's
by under 1 dB in the mean (worse on F2, F sharp 2, G2, G sharp 2 and B2).

**The low register's listening set** (heard 2026-12-16: "double and wide sound good, let's
adopt"; the files are kept; `reports/brass/horn/lowlip/listen/`, 28
files, the screen `lowlip/listen.json`; each phrase's files at one loudness, dry and
`_plate`): `under_e2`, `under_e2_soft`, `under_e2_loud`, `under_e2_slur` (E2 down to B1 and
back) three ways, `_lips_horn` (the horn's lip: copies of the takes in
`fside/normal/listen/`), `_lips_low` (the wide lip on a hornist's fingerings) and
`_lips_wide` (the wide lip on the horn's own); `low_loud` (A sharp 2 down to F2 at ff)
`_lips_horn` against `_lips_wide`.

**What adopting it meant** (as written before the ear; done in "The low register's
embouchure"). A lip for the low register only: either the notes under some note played with
the wide lip (a slur across the join then changes lips inside a phrase), or one lip whose
width and mass follow the note (10 mm at the middle register, the rim's 17.5 mm at the
bottom), which needs the chart, the path and the slurs fitted again over the notes it changes
(B1 to about D sharp 3, where the excess ends). Nothing above D sharp 3 would move.

**With the five notes the normal hand has 43** (B1 to F5; `horn_lab.LOW`,
`lab.notes_for`): pitch 4.5, 3.7, 3.5, 4.6, 6.5 c rms from pp to ff, no note off, sound power
pp 83.5 dB in the mean, mf 96.6, ff 108.6, the loudest note 114.2.

## The low register's embouchure

*(2026-12-16. The user on `fside/normal/listen/` and on the three-way `lowlip/listen/`:
**"double and wide sound good, let's adopt"**. Those 48 and 28 files are heard: kept. The
double horn with the normal hand was already the horn; the wide lip is adopted here.)*

**What is adopted.** With the horn's own lips and the normal hand, the lips' width and mass
go with the note (`horn_lab.embouchure_of`, `lip_for`; `EMBOUCHURES`: per lip the hands that
have it):

| Notes | The lips' width | Their mass, x the lip's own law | |
|---|---|---|---|
| B1 to B2 | 17.5 mm (the mouthpiece's rim) | 0.5 | the "wide" trial lip, its fit as it was heard |
| C3, C sharp 3, D3, D sharp 3 | 16, 14.5, 13, 11.5 mm | 0.6, 0.7, 0.8, 0.9 | even steps a semitone, fitted here |
| E3 to F5 | 10 mm | 1 | the horn's lip: nothing moved |

Design: the low end that the wide lip answers is in excess of two hornists' up to about
D sharp 3 (160 Hz), and the steps keep the level and the tone from jumping at a join (the wide
B2 at mf is 8 dB over the one-width C3). Provisional: no measurement of a hornist's lip
opening was found; a wider aperture for the low register is what players describe. The
stopped horn keeps one width (its fit, heard and adopted, starts at E2: not touched; the low
register's embouchure with the stopped hand is not tried).

**Why by the note and not one lip law on the lips' tension.** A width that followed the
lips' own frequency would have moved inside every note with the dynamic and with the player's
slur gestures (the lips go 100 c under a note on a slur down), so neither the wide lip's fit
of B1 to B2 nor the heard fit from E3 up would have been played as heard. By the note, both
are: a take inside one register is played with one lip, as before.

**The engine: an embouchure that moves inside a take.** `lips.simulate` plays a take with
one lip, so a line that crosses the join needs the two values per sample. The Rust brass loop
takes them as an option (`brass::BrassInputs.embouchure`, `brass_run(..., embouchure=)`: the
lips' width and mass law per step; without it the loop computes what it did, and the
trumpet's tests pass unchanged). `tutti/brass/horn_embouchure.py` is its Python side:
`simulate` (the trumpet's `lips.simulate` with the two tracks) and the reference loop, which
is `lips._run_python` copied with the two values read per step (`lips.py` is the trumpet's
and is not edited). `tests/brass/test_horn_embouchure.py`: the copy is the trumpet's loop
bit for bit at constant tracks (three lips), Rust with constant tracks is Rust without bit
for bit, and Rust agrees with the reference to 1e-9 on moving tracks (linear and steepened
bore). What it leaves out: a width that changes sweeps no flow of its own (a slur's 7.5 mm
over 30 ms or more is 100 times slower than the opening's own motion).

**The player** (`horn_player.embouchure`, `Follow.embouchure`, `play`). Each note's
embouchure is the one its path was fitted with, written in the config's row
(`"embouchure": [width_m, mu_hz]`, by `horn_dynamics.py write`). A line whose notes share
one is played with that one lip through `lips.simulate`, as every take before. Where two
notes differ, the embouchure moves with the lips' glide into the note (the slur's or the
legato tongue's own time, `glides`); after a rest or a hard tongue it is set over 20 ms ending
where the note's breath starts (`EMBOUCHURE_SET_S`, design). A lip given to `play` by a study
is played as it is.

**The fit.** B1 to B2: the wide lip's chart, grid, steepened cells and path moved into the
horn's lips' files as they were (`chart_normal_horn.json`, `dynamics/*_normal_horn.json`);
the config's rows for them are the wide lip's rows, value for value. C3 to D sharp 3: each
note's fingerings tried by playing with its own embouchure (1 530 linear cells; the picks are
the horn's own, 1-3, 2-3, 1-2, 1), then the grid (4.8 min) and the path with the 0.025 margin
(262 steepened cells, 13.7 min). E3 and up: the config's rows and the check's rows are the
one-width fit's, value for value. The one-width fit is kept beside each file as
`*_narrow.json` (`dynamics/config_horn_narrow.json`, `config_horn_slurs_narrow.json`,
`notes/chart*_normal_horn_narrow.json`, `dynamics/{grid,cells,path}_normal_horn_narrow.json`,
`player/{check,slurs,slur_practice}_normal_horn_narrow.json`).

Every note held through the even player (`player/check_normal_horn.json`, 43 notes):

| | One width (before) | Adopted |
|---|---|---|
| Pitch, pp / p / mf / f / ff, c rms, all 43 notes | 4.5 / 3.7 / 3.5 / 4.6 / 6.5 | 4.5 / 3.7 / 3.6 / 4.5 / 6.3; none off |
| the same, B1 to D sharp 3 | 0.7 / 0.5 / 0.5 / 3.3 / 7.3 (A2 -21 at ff) | 0.6 / 0.5 / 1.5 / 2.8 / 7.0 (C2 +17 at ff) |
| Unsteady | pp C sharp 5, D5; p D sharp 5, E5, F5 | the same, and C2 at ff |
| Sound power, pp / mf / ff, dB, the mean of 43 | 83.5 / 96.6 / 108.6 | 86.4 / 99.6 / 111.3 (players: 85 / - / 112); the loudest 114.2 |
| Sound power at mf, B1 C2 ... B2 | 80 81 83 84 85 85 88 89 90 92 88 90 92 | 89 90 91 92 93 95 94 97 99 97 98 100 100 |
| the same, C3 C sharp 3 D3 D sharp 3, then E3 F3 | 92 92 94 94, 95 95 | 100 97 98 96, 95 95 |
| Pitch at ff, C3 to D sharp 3, c | -1 -11 -6 -12 | -2 -4 -3 -10 |

The level now falls evenly from B2 through the steps into E3 (the one-width horn dipped 3-7
dB under E3 from C3 down). B1 to C sharp 2 still end at 2-2.5 x the mf breath (B1's ff is
96 dB), as the wide lip's fit did.

**The heard low takes reproduce.** `under_e2`, `under_e2_slur` and `low_loud` played on the
adopted fit are the wide lip's takes of `lowlip/listen/` sample for sample (lines inside
B1 to B2: one lip, the wide lip's rows).

**The low end against the two hornists** (`notes/tone_scan_adopted_mf.json`; held notes at
mf, ours less the player's by the harmonic's frequency, the median over the notes with a
harmonic in the band, dB; in brackets the one-width horn):

| Band, Hz | Against Iowa's | Against the Philharmonia's |
|---|---|---|
| 50-63 | +6.3 (16.0) | +6.1 (15.8) |
| 63-79 | +4.8 (13.8) | +4.9 (13.9) |
| 79-100 | +3.5 (10.3) | +7.2 (15.8) |
| 100-126 | +3.3 (9.2) | +7.0 (13.2) |
| 126-159 | +4.3 (10.3) | +2.2 (8.8) |
| 159-200 | +4.2 (6.2) | +0.5 (2.4) |
| 200-252 | +1.4 (4.2) | +0.6 (1.7) |

The excess under 160 Hz is 2-7 dB where it was 9-16: most of it gone, not all. The fundamental
against the strongest harmonic at mf, B1 to B2: -11 -12 -16 -16 -16 -10 -8 -18 -19 -10 -10
-10 -14 dB (Iowa's -16 -19 -19 -16 -18 -17 -16 -15 -17 -17 -16 -15 -12), as the wide lip's
fit; on the steps C3 to D sharp 3: -10 -5 -7 -2 (the Philharmonia's -14 -8 -11 -12), and
E3 -1 against -10: the narrowing lips give the low end back by D sharp 3, sooner than the
hornist does.

### The slurs across the join

Slurs in and out of the low register were screened through the even player
(`lowlip/join_slurs.json`: 24 pairs a fourth to an octave apart, a b a at 0.6 s a note, at p,
mf, f; then 34 pairs up to E4-B4 and slurred lines, `lowlip/hang_scan*.json`,
`lowlip/slur_rules.json`). Slurs across the join were practised again where the table has
them (the open horn's 2nd to 3rd and 2nd to 4th, whose low note changed lips:
`horn_phrases.py practise --pairs 2-3,2-4`). Two faults of the player's rules for a slur
between two fingerings came out, one of them older than the embouchure:

- **Slurred descents hung from F3 down, on the one-width fit too.** F sharp 3 (2-3, the 4th
  resonance) or G3 to F3 (open, the 3rd) was judged "the valves alone" (`slur_by_tube`: the
  open horn's partial nearest F sharp 3 is F3's own), the lips stayed between the open horn's
  3rd and 4th resonances, 330-400 c over F3, and the notes slurred on down from it (E3,
  D sharp 3, D3) hung with it. With the lips taken under the note as on a lip slur down
  (`Habits.slur_down_under`, on): 57 of 57 slurred notes of nine descents at three dynamics
  land, 30 without.
- **A slur up between tubes played by the table's row for another interval.** F2 (1-3, the
  2nd) to F3 (open, the 3rd) is an octave and was played by the practised row for the open
  horn's 2nd to 3rd, a fifth; D sharp 3 to B flat 3 by the row for a fourth. On the one-width
  fit they landed; on the adopted fit F2 to F3 hung 331 c over at f and D sharp 3 to B flat 3
  259-318 c over at p and f. The table is now used only where the old note is within 100 c of
  the new tube's partial of its own number (`Habits.slur_table_near_cents`); further off the
  rules play the slur from that partial: 18 of 18 on the six such pairs (15 by the table).
  The embouchure's timing inside the slur is not the lever: moved with the glide (as built)
  18 of 18 slurs up land in the short form, at the glide's start 15, after it 13.

With both rules as built (`lowlip/slur_rules.json`): the 34 pairs a b a 201 of 204 slurred
notes within 40 c (198 before the rules), slurred lines 75 of 75 (48), the same lines tongued
75 of 75. The landing counter still flags slurs down onto B1 to A2 whose pitch is within 5 c
(it flickers on the lowest notes: not a miss). **The three left are above the low register
and older than it**: F3 to C4 at p and mf (253-268 c under: a slur by the valves up over two
partials) and D4 to A4 at p (204 c under). Both rules are design, set on these screens; off
(`slur_down_under=False`, `slur_table_near_cents=math.inf`) the player is the one that
played every take before 2026-12-16's embouchure. The heard low takes (`under_e2`,
`under_e2_slur`, `low_loud`) are the same samples with the rules on.

### The join's listening set

**Heard, 2026-12-16: "this sounds pretty good. Let's commit this"** (no file named; the 32
files are kept; the scripts behind this section are in `scripts/brass/horn_join/`).
`reports/brass/horn/lowlip/join/listen/` (32 files, the screen
`lowlip/join/listen.json`; the player with its random part, seed 1; each phrase's files at
one loudness, dry and `_plate`). Per phrase `_before` (one width for every note, the fit
before the adoption) against `_adopted`, both with the slur rules above, so the pair differs
by the embouchure alone:

| Phrase | What it is |
|---|---|
| `join_steps`, `_soft`, `_loud` | every semitone G sharp 2 to G3 and back, tongued, at mf, p, f |
| `join_steps_slur` | the same slurred, mf |
| `join_scale`, `join_scale_slur` | the B flat scale F2 to B flat 3 and back, tongued and slurred |
| `join_arp_slur` | lip slurs across the join: B flat 2 F3 B flat 3 F3 B flat 2, then F2 C3 F3 C3 F2 |
| `low_line` | an invented low line, slurred pairs and long notes, mf |

The screen: every note of the 16 takes speaks and is within 19 c (the worst: A2 on the way
back in `join_steps`, 13 / 16 / 19 c sharp at p / mf / f where the one-width fit has it
2 / 6 / 9; held through the even player it is within 1 c to f, and on the way up within
2 c: the same draw of the player's random part moves the wide lips' pitch about twice as
far). Flagged for unsteadiness, adopted: the first G sharp 2
of `join_steps` at mf and f (0.5-0.6 dB between periods), A2 at f, and in `join_scale` the
short B flat 2s: their first 90 ms alternate from period to period (11 dB for three periods
on the way down; 7 dB with one width), then the note is steady. Before: the same two short
B flat 2s (0.9 dB). The slurred phrases and `low_line`: nothing flagged either way. With the
old slur rules both fits' `join_steps_slur` and `join_scale_slur` had F3 and the three or
four notes after it 300-400 c high; those takes are not in the set.

## Sources

Papers in the git-ignored `cache/woodwind/sources/horn/`; digitized curves in
`data/datasheets/` (`benoit_chick_2006_*`, `dell_2010_*`, with their provenance files; the
digitizing scripts in `scripts/brass/horn_digitize/`).

- Benoit & Chick 2006 (above): the bore, the Paxman's and an Alexander 103's impedances
  without and with hands.
- Dell, James, Davidson & Wolfe, "The effect of hand and mute on the impedance spectra of
  the horn", ISMA 2010: a Yamaha 668 without and with cast hands, its open F side and open
  B flat side (the F side's check).
- Watts, "Spectral analysis of the French horn and the hand-in-bell effect", UIUC Physics
  498 POM, 2009: a Conn 8D's resonances without and with a glove hand (Tables 1-2).
- Wachter, "Stopfen bei Hoernern", diploma thesis, IWK Vienna, 2008: the stopped horn's
  resonances (Table 85), a stopping mute's dimensions.
- Ebihara & Yoshikawa, IPSJ SIG Tech. Rep. 2011-MUS-89: the stopped horn's model (a 6 cm
  disc 16.5 cm inside the bell), players' blowing pressures (Table 1).
- Recordings: Iowa MIS horn (1997, anechoic), the Philharmonia's french horn set (from the
  mirror github.com/skratchdot/philharmonia-samples: the official zips returned 403), URMP's
  horn parts.
