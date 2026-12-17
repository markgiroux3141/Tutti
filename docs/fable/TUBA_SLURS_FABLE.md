# The tuba's lip slurs: why a partial holds, and a player's release

Written 2026-12-17 by Claude Fable 5.2, answering `docs/fable/HANDOFF_TUBA_SLURS.md`, in the tuba
worktree (branch `tuba`). `tuba.py`, `brass.py`, `lips.py`, `lip_soft.py`, `bell.py`,
`radiation.py`, `steepen.py`, `horn_bell.py`, `horn_embouchure.py`, every `trumpet_*` / `horn_*`
module, `tuba_horn.py` and `tuba_player.py` are untouched; the engine and the lip are not
changed. Everything new is in `scripts/brass/fable_tuba_*.py` and
`reports/brass/tuba2/fable_slurs/`. Committed on `tuba` at the user's word, unheard and not adopted. I have not listened to anything (I
can't): the listening set is for the user.

## The short version

- **The lip is not the fault, and I did not change it.** The door lip already has the two
  broad resonances measured on players, one under the note and one over it. Between them it
  feeds every partial about evenly, so a partial that is sounding keeps sounding until its own
  loop gain falls under 1: for D3 with the lips 550 c over its tension (linear analysis; 585 to
  645 c played). Measured in played pitch, the only unit that exists for players, our D3 lets
  go 40 c sharp where trombonists lip a note 50 to 150 c sharp before it jumps.
- **The tube remembers the old note longer than a slur lasts.** The open tuba's 5th resonance
  rings down with a time constant of 106 ms. At F3's own tension the lips feed the 5th partial
  as strongly as the 6th (2.31 against 2.29), so whatever is still ringing wins. That is why
  tongued notes failed too.
- **What was missing is in the player.** Films of horn players show an upward slur is a
  release and a restart: the lips' opening collapses, the sound dips, 80-100 ms between the
  steady notes (Logie et al. 2009, 2010). T7 looked for a smooth hand-over and counted a
  restart as a failure.
- **The candidate is that release** (`scripts/brass/fable_tuba_release.py`, a wrapper; no
  engine change, no lip change, `tuba_player.py` not edited): on a slur up the lips tighten
  1100 c over the old note for 35-50 ms (where they stop feeding it and the flow through the
  small opening damps it), then relax to the new note's own tension with a push of the breath
  when soft. Every size is design: optimized on this model.
- **The slur screen, steepened bore, the even player:**

  | | today (T7) | the release |
  |---|---|---|
  | pairs a b a, slurred | 145 of 156 | **156 of 156** |
  | lines, slurred | 142 of 150 | **150 of 150** |
  | lines, tongued | 141 of 150 | **149 of 150** |

  The seven lip slurs up between neighbouring open partials at pp, p, mf, f: 18 of 28 land
  today, **28 of 28** with the release, in a median 0.16 s (today's that land: 0.20 s).
  D3 to F3 and B flat 3 to C4 land at every dynamic. Slurs down are today's to the sample.
- **Its cost is a dip.** The sound falls a median 14.5 dB (10 to 35; deepest on B flat 3 to C4
  and C4 to D4) for a few tens of milliseconds where today's slurs dip 9 dB. Players' slurs
  dip too, one nearly to silence for 20-25 ms, but whether ours sounds like a lip slur or like
  a soft tongue is for the ear: `reports/brass/tuba2/fable_slurs/listen/`.
- **Held notes, the tone, the tuning and the level's range are untouched** by construction:
  the lip, the tube and the dynamics are the same, and a line with no slur up is played by
  `tuba_player.controls` itself. The hold on the handoff's four notes is therefore unchanged
  too: the candidate does not narrow it, it stops asking the slur to beat it.

## 1. What I found wrong in the handoff

1. **"Narrow the hold to a player's": no player's hold has been measured in the handoff's
   terms.** No paper measures, on a human, how far the lips' resonance moves before a note
   lets go; there is no tuba lip measurement at all (section 2). What has been measured is the
   *played pitch*: trombonists lip B flat 2 up "roughly half a semitone" (seven players, Boutin,
   Smith & Wolfe 2020) and F3 / B flat 3 up 8.1 % / 8.9 % (+135 / +148 c, four players, Boutin
   et al. 2015) before the note dies or jumps. Our D3, with the lips glided up, sounds
   +38 to +40 c sharp when it lets go, its cup pressure 12 dB down
   (`fable_slurs/hold_dials.json`, "as played"). In the one unit that exists on both sides the
   model's partial lets go **earlier** than a player's, not later. The 585-855 c is real, but
   it says the model's pitch follows the lips weakly (5 c per 100 c), not that it clings.
2. **"A one-mode lip": the door lip already has two.** The swing at 0.545 x the lips'
   frequency (Q 1.7, outward) and the opening at the lips' frequency (Q 4, inward) are the two
   resonances measured on players, one under the note and one over it (Newton, Campbell &
   Gilbert 2008: a trombonist's pedal B flat at 58 Hz between an outward resonance at 32 Hz and
   an inward one at 74 Hz; human outward Q 1.2-1.8). Ours on D3: 92 and 169 Hz around 147 Hz.
   The bracket is the hold (section 3), and it is about as wide as the measured one.
3. **The slur that was tried is not the slur players make.** T7 looked for a smooth hand-over:
   the lips arriving up to +480 c past the new note, no time spent there, 40-120 ms in all, and
   it counted a restart as a failure. High-speed films of horn players show an upward slur
   *is* a release and a restart (Logie et al. 2009, 2010; section 2): the lips' opening
   collapses for 5 to 15 cycles, the sound dips (one player nearly inaudible for 20-25 ms), and
   the two steady notes are 80-100 ms apart, twice a starting transient. +480 c past F3's
   tension is +667 c over D3's: just where the D3 lets go under a 1.5 s glide, with 40 ms to
   do it in.
4. **It is not only slurs, and not only the lips' continuity.** T7's tongued lines fail the
   same way with the tongue fully stopping the air (141 of 150; D3 to F3, B flat 3 to C4,
   E flat 3 to F3). The open tuba's 5th resonance has a Q of 49: left alone it rings down with
   a time constant of 106 ms (`fable_slurs/z_open.npy`; 4th 127 ms, 8th 55 ms), so after a
   60 ms stop the old note is still there 5 dB down, and at F3's own tension the lips feed the
   5th partial as strongly as the 6th (loop gains 2.31 and 2.29). **The tube remembers the old
   note longer than a slur lasts.** Whatever lets go of it has to take that energy out, or wait.
5. **The lip slurs that "landed" were slow.** B flat 2 to D3 took 0.30-0.46 s at mf and p,
   C4 to D4 0.20-0.43 s, F2 to B flat 2 0.30 s at p (`t7/slurs.json`): a third to most of a
   0.6 s note on the lower pitch first.
6. Confirmed as written: the hold's size (D3 +645 c in my rerun on the linear bore, the
   handoff's +585 with the steepening), that the mass floor widens it, that the opening's width and the
   breath do not change it (33 one-dial variants, section 3).

## 2. The sources: what players' lips do in a slur

Read by a literature pass of this session (figure read-offs and cents conversions are that
pass's and approximate; the PDFs are not in the repository). Opened and read unless marked.

**How far a note is lipped before it breaks.**
- Boutin, Fletcher, Smith & Wolfe 2015, JASA 137 (trombone: pressure, flow, lip motion and
  the impedances on both sides): four players; F3 from 12.1 % under to 8.1 % over its normal
  pitch, B flat 3 from 10.0 % under to 8.9 % over.
- Boutin, Smith & Wolfe 2020, JASA 147 (trombone lip mechanics, lipping up and down): seven
  players on B flat 2; "roughly half a semitone" up,
  "roughly a tone" down; the limits lie where the bore's impedance is about 15 % of its peak
  (phase -69 to +75 deg); players who push further "end up 'jumping' to the instrument's next
  register"; the lips' opening shrinks from flat to sharp (about 9 to 6 mm^2).
- Cullen, Gilbert & Campbell 2000, Acta Acustica 86 (artificial lips on a trombone at
  threshold; figure pages only): two lip resonances about 265 c apart (Q 9 and 14.5); as the
  embouchure tightens the note stays on mode 4 and jumps to mode 5 once the lower lip
  resonance is just past mode 4.
- Berjamin, Lombard, Vergez & Cottanceau, arXiv 1511.04247 (a one-mass lip on a trombone, its
  stiffness swept up and down): the registers change "not at the same thresholds" each way,
  coexisting stable regimes. Our hold is this, a known property of lip models.

**The lips themselves.**
- Newton, Campbell & Gilbert 2008, JASA 123 EL14: four trombonists' lips at their embouchures
  for B flat 1, B flat 2 and F3; one strong outward resonance under the note, a weaker inward one over it; outward Q 1.2-1.8
  (artificial lips 8-10); "the relative broadness of the resonances would make it easier for a
  human player to 'lip' a note".
- Velut, Vergez, Gilbert & Djahanbani 2017 (review table): human lip Q 0.5-2.
- No measurement of a tubist's lips was found, and none of any player's lips through a slur
  other than the films below.

**The slur itself.**
- Logie et al., DAGA 2009, and Logie, Chick, Stevenson & Campbell, CFA 2010 (horn players, high-speed video of the lips with the sound): slurs D3 to
  D4 and C3 to F3. 80-100 ms between the steady notes whatever the interval or the player,
  about twice a starting transient; the lips' open area collapses for 5-6 to about 15 cycles
  and the radiated sound dips. Upward the opening "decreases significantly before settling",
  one player nearly inaudible for 20-25 ms; downward the lips' frequency glides with little
  loss of amplitude, the resonances between ringing about 10 ms each. Players name the lips'
  tension, the blowing pressure, the jaw and the tongue as what they move.
- Iltis et al. 2015 (J. Clin. Mov. Disord. 2:15, MRI of six elite hornists), 2017 and 2022
  (abstracts only): the tongue narrows the mouth on every ascending slur, more for wider
  ones; fast lip trills (about 6 a second) are driven by the tongue or the jaw.
- The airway as an acoustic lever at a tuba's pitches is small: trombonists' first vocal-tract
  peak (200-325 Hz) is 10-30 times under the bore's peaks and is not tuned (Boutin 2015); it
  was not modelled here.

**What that asks of a model.** Lips with two broad resonances around the note (we have them),
and a player who, to slur up, lets the old note go and restarts on the new one in about
0.1 s, with a dip. The second is what was missing.

## 3. The diagnosis

**The lips feed any partial inside their bracket, nearly evenly.** The loop gain of each
partial of the open tuba (cup pressure -> lips -> flow -> cup; `lip_soft.modes` on the played
tube, `fable_tuba_linear.py`) for D3 at mf (lips 168.8 Hz, breath 702 Pa), as the lips rise:

| lips over D3's own | 4th | D3 (5th) | F3 (6th) | 7th | 8th | opening at rest |
|---|---|---|---|---|---|---|
| 0 c | 2.30 | 2.54 | 1.32 | | | 0.74 mm |
| +200 c (F3's own: +187) | 1.51 | 2.31 | 2.29 | | | |
| +300 c | | 2.08 | 2.38 | 1.20 | | 0.51 |
| +550 c | | 0.94 | 1.83 | 2.10 | | 0.38 |
| +800 c | | none | | 1.47 | 1.70 | 0.28 |
| +1100 c | | none | | | | 0.20 (only the 9th, 1.04) |

A gain over 1 grows from rest; a sounding partial keeps sounding while its own gain is over 1,
whatever its neighbours' are, because it is already at full size and they start from nothing.
So D3 holds to +550 c (the simulation: +585 to +645), and the handoff's table is this
bracket's upper edge on each note. Each partial's window is about 850 c wide, the lips' phase
running from -49 to +50 deg across it. At mf the breath is 2-4 times the least that sounds
(a quarter of it does not speak), so this is not a note played far over its threshold.

**One dial narrows it, and it is the lip's fit.** The hold on D3 / B flat 3 (linear bore, mf;
`fable_tuba_hold.py dials`, 33 variants):

| the lip | D3 holds to | B flat 3 holds to |
|---|---|---|
| as played | +645 c | +675 c |
| without the mass floor | +375 | +225 |
| swing at 0.68 x the lips (0.545) | +375 | +435 |
| swing at 0.8 x | +255 | +285 |
| swing at 0.9 x | +255 | +165 |
| swing at 0.45 x | +885 | +855 |
| the swing's Q 4 (1.7) | +825 | +795 |
| the opening's Q 8 or 16 (4) | D3 starts on a flat F3 | |
| half the breath | +555 | +405 |
| twice the breath | +585 | +585 |
| the lips 8 mm (33), the lever, the closure, contact | within 100 c | |

Only bringing the two resonances together narrows the hold, and F3's own tension is +187 c
over D3's, C4's +259 c over B flat 3's: even at 0.8 x the old note still holds past the new
one's tension. A lip that selected partials sharply enough for a smooth hand-over would have
resonances far closer and sharper than the ones measured on players (section 2), and would
undo the tone, the chart and the dynamics fitted on this lip (T5, TUBA_TOP_FABLE.md). I do not
recommend it; it is listed in section 7.

**Pinching the opening does not let go.** Closing the lips' width to 0.03-0.3 x for 20-70 ms
inside the slur (`fable_tuba_slur.py first`) never landed D3 to F3 or B flat 3 to C4: behind
nearly shut lips the tube rings on (106 ms), and the lips pick the old note up again.

**What does let go: the lips far over the old note.** At +1100 c over D3's own tension the
swing's resonance (174 Hz) is above the sounding partial (146.5 Hz). No partial has a growing
mode there at mf but the 9th, barely (1.04; at p none from +950 c), the opening at rest is
0.20 mm for 0.74, and the breath still flows through it: the lips have stopped feeding the
old note and the steady flow through the small opening damps it. After a few tens of
milliseconds the tube is nearly quiet, and lips relaxed to the new note's own tension start
it the way a tongued note starts from rest, where the 6th partial wins. This is Logie's
picture: the opening collapses, the sound dips, the new note restarts.

## 4. The candidate: the player lets the old note go

`scripts/brass/fable_tuba_release.py`: a wrapper around `tuba_player` (`controls`, `play`).
Nothing of the player, the lip, the tube or the engine is edited; with the release off
(`PLAYERS["today"]`) the controls are `tuba_player.controls`' to the sample, and a line
with no note that qualifies is played by `tuba_player.controls` itself.

**The gesture.** On a slur up from a sounding note:

1. the lips tighten to `release_c` over the **old** note's own tension within `lip_s`;
2. they stay there `dwell_s`, the breath still the old note's;
3. they relax to the **new** note's own tension over `settle_s`, the breath going to the new
   note's with them, `push` over it at the end and back within `push_s`.

The player's own slur (its arrival past the note, its dip of the breath, the practised table)
is replaced on those notes; slurs down, the valves' timing and everything else are the
player's. A note too short for the gesture (under 1.3 x its length) keeps the player's slur.

| size | pp | p | mf and up | source |
|---|---|---|---|---|
| `release_c` | 1100 c | 1100 | 1100 | design: optimized (`fable_tuba_slur.py release`, `soft`: 800-1250 c tried; at 1100 the old partial has no growing mode on D3, B flat 3 or B flat 1, the three looked at) |
| `lip_s` | 20 ms | 20 | 20 | design (half the player's slur, `slur_s` 40 ms) |
| `dwell_s` | 50 ms | 50 | 35 | design: optimized (the same screens: 20-70 ms) |
| `settle_s` | 80 ms | 80 | 50 | design: optimized (20, 50, 80 ms; the player's own settle is 40 ms) |
| `push` | 0.6 | 0.3 | 0 | design: optimized (`fable_tuba_push.py` -> `push.txt`: the least that lands the seven lip slurs; more lands sooner and leaves an accent of 5-10 dB) |
| `push_s` | 60 ms | 60 | - | design |

In all 105 to 150 ms, against the 80-100 ms between steady notes that Logie measured on horn
players; the sizes are fitted to this model's landings, not to a tubist (no measurement of
one exists). The dynamics between pp, p and mf are interpolated on the velocity.

**Where it is played** (`Release.which`; the candidate is "all" with tongued notes to mf):

- every slur up: lip slurs, and slurs by the valves (T7's G3 to C4, D2 to A2, E flat 2 to
  B flat 2 and the slurred scale's C3 and D3 were the same hold on the new tube);
- a tongued note up inside a line, from pp to mf: the lips go over the old note behind the
  tongue's stop and relax as it opens, the breath the tongue's own (no push). Louder, a
  tongued note lands by itself and the release sends it a partial high (D3 at f came out
  176-195 c sharp), so it is off above velocity 0.6. This part has no measurement behind it:
  it is the same lever applied where the same fault showed.

## 5. The checks

All with the even player (`tuba_player.PLAIN`, seed 1), the steepened bore (`nl` 1, what is
played) unless said, a landing read by T7's own reader (`tuba_phrases.landing`: the pitch
within 40 c of the note and staying).

**The hold on D3, B flat 3, B flat 2, F3: unchanged, on purpose.** The lip is the one T7
measured (+585 / +675 / +855 / +675 c), so there is nothing to re-measure. Section 3 says
what would narrow it and why I did not.

**Two-note lip slurs, up and down, pp to f** (`fable_tuba_release.py pairs` ->
`pairs_release.json`; landing in s, the pitch it settles at in cents; "-": never lands):

| slur up | | pp | p | mf | f |
|---|---|---|---|---|---|
| D3 - F3 | today | - | - | - | 0.10 |
| | release | 0.35 (0) | 0.19 (+1) | 0.17 (+1) | 0.15 (-1) |
| B flat 3 - C4 | today | - | - | - | 0.04 |
| | release | 0.27 (+4) | 0.19 (+8) | 0.12 (+7) | 0.08 (+3) |
| B flat 2 - D3 | today | - | 0.48 | 0.36 | 0.25 |
| | release | 0.25 | 0.17 | 0.21 | 0.19 |
| F3 - B flat 3 | today | 0.25 | 0.22 | 0.11 | 0.07 |
| | release | 0.16 | 0.16 | 0.12 | 0.07 |
| C4 - D4 | today | - | 0.47 | 0.20 | 0.08 |
| | release | 0.38 (-10) | 0.26 | 0.15 | 0.08 |
| B flat 1 - F2 | today | - | 0.31 | 0.11 | 0.11 |
| | release | 0.14 | 0.14 | 0.15 | 0.10 |
| F2 - B flat 2 | today | - | 0.26 | 0.19 | 0.19 |
| | release | 0.10 | 0.13 | 0.14 | 0.16 |

Up: 18 of 28 land today, 28 of 28 with the release (median 0.16 s, slowest 0.38 s; by
dynamic 0.25 / 0.17 / 0.15 / 0.10 s). The dip of the radiated sound (20 ms windows) is a
median 14.5 dB: 10-17 dB on the four slurs up to F3, 13-35 dB on the three above it; the new note's first
0.2 s rises at most 5.3 dB over its settled level (B flat 1 to F2 at pp; under 2 dB on 22 of
28). Down (the same 7 pairs, 4 dynamics): 28 of 28 both ways, the takes identical (median
0.08 s; F3 to D3 0.05-0.10 s). D3 to F3 at f lands 0.05 s later with the
release than without; nothing else is slower by more than 0.04 s.

**The slur screen** (`fable_tuba_release.py screen` -> `screen_release.json`, T7's 126 takes;
today's from `t7/slurs.json`):

| | today | the release | landing, median / 90th percentile |
|---|---|---|---|
| 26 pairs a b a slurred, p mf f | 145 of 156 | 156 of 156 | 0.10 / 0.25 s -> 0.10 / 0.18 s |
| 8 lines slurred | 142 of 150 | 150 of 150 | 0.06 / 0.17 -> 0.08 / 0.17 |
| 8 lines tongued | 141 of 150 | 149 of 150 | 0.02 / 0.11 -> 0.04 / 0.14 |

The one note left: in the tongued call at p, F3 coming **down** from B flat 3 lands on the 7th
partial (+231 c). T7 had it at p and mf; it is a tongued note down, which the release does not
touch.

On the linear bore the parts of the candidate separately (`screen_*_linear*.json`; today 146 /
143 / 144): lip slurs only 150 / 147 / 144; every slur up 156 / 150 / 144; with tongued notes
to mf 148 of 150 tongued; with tongued notes at f too 146 (two D3s a partial high at f).

**The tone, every note held in tune from pp to ff, the level's range: not re-run.** A held or
tongued-from-rest note's controls are `tuba_player.controls`' own (checked: a held note, a
slurred line down, a tongued line down, a tongued line up at f and notes after rests give
identical lips, breath and valves, with the even player and with `Habits()`), and the lip,
the tube and `tuba_play.json` are not touched. T5's and TUBA_TOP_FABLE.md's numbers stand as
they were.

## 6. The listening set

`reports/brass/tuba2/fable_slurs/listen/` (-20 LUFS, the sound power's signal as T7's set;
each take dry and `_plate`; `listen.json` has each note's landing). `_today` is today's
player, `_release` the candidate; the even player, slurred throughout, at `_p` and `_mf`:

| file | what | today | the release |
|---|---|---|---|
| `d3_f3_d3_*` | D3 F3 D3 F3 D3, 0.7 s a note (the handoff's first) | F3 never sounds (D3 holds, 280-290 c under) | F3 in 0.17-0.19 s |
| `bb2_d3_f3_bb3_*` | B flat 2 D3 F3 B flat 3 and back, 0.6 s (the handoff's second) | F3 never sounds; D3 after 0.30-0.46 s | every note, D3 0.25-0.30 s, F3 0.19-0.23 s |
| `bb3_c4_bb3_*` | B flat 3 C4 B flat 3 C4 B flat 3, 0.7 s | C4 never sounds | C4 in 0.12-0.19 s, 7 c sharp |
| `call_*` | the open horn's call B flat 1 to B flat 3 and back, 0.5 s | F3 missing | every note |
| `scale_*` | F2 G2 A2 B flat 2 C3 D3 E flat 3 F3 by the valves, 0.5 s | at p C3, D3, E flat 3 hang 270-290 c under; at mf C3 100 c under | every note |

What to listen for: whether the release's dip reads as a lip slur or as a soft tongue (the
ear may want it shallower: a smaller `release_c` or a shorter `dwell_s` lands later but dips
less); whether the soft takes' push leaves an accent; whether the notes that now take
0.2-0.3 s to land sound late.

## 7. What I looked at and did not take

- **A narrower bracket** (`swing_ratio` 0.8 for 0.545): the hold falls to +255 / +285 c on
  D3 / B flat 3, still past the next note's tension, and the lip's tone, chart and dynamics
  would all be refitted on a lip further from the measured ones. An engine-free change, but a
  new lip: the user's call, and I would not.
- **The lip without the mass floor**: +375 / +225 c, and it gives back what
  TUBA_TOP_FABLE.md won on the tone.
- **Pinching the opening** (the embouchure's width per sample, as `horn_embouchure` carries
  it): never lands the two slurs (section 3).
- **A longer arrival past the new note** (800 c over F3's own, held 50-80 ms): lands D3 to F3
  at mf in 0.17-0.19 s and B flat 3 to C4 in 0.11 s, but not at p (`slur_over.json`). The
  release is this idea measured from the old note instead of the new one, which is what makes
  one size work on every pair.
- **A lip that buzzes by itself** (a wave along the lips with two regions out of phase, as
  vocal-fold models have; Ayers' stroboscopy shows one): my guess is it would make the restart
  quicker. An engine change in Rust and Python; not built, not needed for this fault.
- **The airway** (the tongue narrows the mouth on every ascending slur in MRI): at a tuba's
  pitches its acoustic effect is 10-30 times under the bore's; not modelled.

## 8. Measured, not measured, uncertain

**Measured here:** the loop gains and the hold's dials (linear analysis and simulation on the
linear bore); the tube's ring times; the release on 7 lip slurs x 4 dynamics up and down, on
T7's whole screen and on the listening set, steepened bore, one seed, the even player.

**Not measured:**
- anything by ear;
- the release under the player's random part (`Habits()`, drift, the lips' scatter) and over
  several seeds: a start is a draw, and one take a case is thin;
- notes shorter than 1.3 x the gesture (0.14-0.20 s): they keep today's slur, which fails on
  the same pairs, so fast slurred runs across neighbouring partials are still open;
- trills (excluded), soft-tongued lines (`legato_ease`: the release takes them as slurs and
  writes over the soft tongue's dip of the air; unscreened), pp on the screen (the screen is
  p, mf, f; pp only on the seven pairs), ff;
- the radiated tone through the dip (a click or a chirp while the lips are high would show
  as a burst above the note; I read only the level in 20 ms windows).

**Uncertain:**
- **Whether a tubist's release looks like this.** The films are of horn players, show the
  opening and the sound, not the lips' tension, and give 80-100 ms where ours is 105-150 ms
  of gesture and 0.10-0.38 s to a settled pitch. "The lips go 1100 c over the old note" is
  this model's way to the measured collapse of the opening; a real player may get there with
  the jaw and the tongue instead. Every size is design: optimized, none is a measurement.
- **The tongued part** has no source at all, and is switched off above mf by a rule that is
  only a screen's result.
- **The model lips a note less far than players do** (40 c against 50-150 c before it lets
  go). I did not chase it; it says the lips' pull on the pitch is weak, which the dynamics'
  fit (the lips follow the breath) may be hiding.
- The slow landings that remain (0.25-0.38 s at pp on D3-F3, B flat 3-C4, C4-D4, B flat 2-D3)
  may be the same thing as the handoff's "slow to speak" soft notes, not the slur.

## 9. If the ear takes it

The work for the session that builds from this (nothing here is adopted):

1. The release into `tuba_player.controls` as habits (`Release`'s fields with these sources),
   replacing the up-slur branch (`reach_cents` and the practised table's up rows for the
   tuba), with a test that a line without a slur up is unchanged.
2. The screen over 3-5 seeds and with `Habits()`; pp and ff on the screen.
3. The dip against a tubist's own slurs: TinySOL has no slurs, so a recorded lip slur is
   needed before the sizes can be called fitted (Philharmonia's tuba legato files if the
   archive opens, or URMP's tuba parts' slurred steps).
4. Short notes: a release scaled to the note's length, or the fast slur left to the valves.
5. The tongued F3 down from B flat 3 (lands on the 7th partial): the down rule
   (`slur_under_cents`) is not applied to tongued notes.

## Files

- `scripts/brass/fable_tuba_linear.py`: the loop gain per partial as the lips rise.
- `scripts/brass/fable_tuba_hold.py`: the hold with one lip dial changed (`hold_dials.json`).
- `scripts/brass/fable_tuba_slur.py`: two-note gestures from held controls (`first` the pinch,
  `over` the long arrival, `release`, `soft`; `slur_*.json`).
- `scripts/brass/fable_tuba_push.py`: the breath's push against its accent (`push.txt`).
- `scripts/brass/fable_tuba_attack.py`: tongued attacks' times, for scale (`attack.json`: at mf
  the level within 3 dB after 60-95 ms on the linear bore).
- `scripts/brass/fable_tuba_release.py`: **the candidate** (`pairs`, `screen`, `listen`).
- `scripts/brass/fable_tuba_window.py`: an unfinished helper (its window search returns
  nothing for every partial but one); not used above.
- `reports/brass/tuba2/fable_slurs/`: the data named above, `z_open.npy` (the open tube's
  impedance), `listen/`.
