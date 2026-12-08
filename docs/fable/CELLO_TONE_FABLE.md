# The cello's tone: an outside opinion

Claude Fable 5.2, 2026-12-07, answering `docs/fable/HANDOFF_CELLO_TONE.md`. Worktree
`D:\Claude Code Projects\Tutti-cello`, branch `cello`. No default was changed and nothing under
`tutti/strings/violin/` or `config/strings/cello/` was edited. The study was committed at the
user's request when it ended. Study code is in `scripts/strings/fable_cello_*.py`; audio (WAVs are
git-ignored, on disk in the worktree) and its README are in `reports/strings/cello/fable/`.

**For the session that acts on this, start at `docs/fable/HANDOFF_CELLO_BOWING_ADOPT.md`**: the
short version, the user's verdicts and the steps in order. This file is the evidence behind it.
It was written in rounds as the user listened, so the three updates below overrule the answer
where they differ.

## The answer

1. **Don't run the body search as planned.** It varies three unknowns around two fixed values
   that are wrong against their own sources, it scores on a measure the model already passes,
   and it refits the radiation for every candidate, which hides body errors (shown below: the
   fitted law was absorbing 10 dB of one). What it is meant to find can be had without a search:
   the body's admittance from two printed cello admittances already on disk, and the radiation
   from one set of cached bridge forces, fitted offline in seconds.

2. **The audit found two values wrong against their sources**, both in what the string feels at
   the bridge:
   - the wolf mode is **13 dB (4.5 x) too mobile**: the model's peak is -11.9 dB re 1 m/(s N),
     the source that gave its Q prints -25.0 dB. Its mass, 0.12 kg, is a value Mansour assumed
     "to show the effect in a rather extreme form"; his measured cello's is 0.31 kg;
   - the bridge top is **3-4 x too heavy** (16 g; the printed admittances imply 4-6 g), so the
     model's admittance is 6-13 dB too low from 1 to 4 kHz.

   Correcting them makes the low strings speak at a third of the force (open G: from 1.8 N down
   to 0.6 N at 72 mm). It does **not** change the tone much. These are not the cause of the
   roughness.

3. **What the measure misses is the balance, not the noise.** The noise between the partials,
   measured band by band against the partials it sits among, is within 2 dB of Iowa's at 2-4 kHz
   and 5-12 dB under it in the other bands. The floor measure is right that the noise is fixed. What still differs is each note's
   balance between low and high partials:
   - the body radiates too little at 100-125 Hz, 200 Hz and 315 Hz (11-17 dB short) and too much
     at 3-5 kHz (5-11 dB over), on every string alike;
   - so a low note has most of its power in partials above 500 Hz (the open D: 78 %; Iowa's:
     19 %). Those partials sit several to a critical band and beat at the note's own
     frequency, which the ear hears as buzz. A roughness proxy puts the model's notes below
     150 Hz at 5-10 dB rougher than Iowa's, and its notes above 160 Hz around Iowa's level
     (within 6 dB, either side);
   - one fixed curve, the same for all 53 notes, takes the model from 7.6 dB to 4.1 dB per note
     from Iowa. The same curve, fitted to Iowa only, also takes the model from 7.3 dB to 5.2 dB
     from the Philharmonia's cello, which is exactly how far the two real cellos are from each
     other.

   I can't hear, so whether this balance is what you hear as "rough" is a claim the listening
   set tests directly (next section). If it isn't, the remaining measured differences are small:
   the pitch's steadiness (sd 1.0-1.4 c against 0.56 c) and a slow flutter of the partials at
   500-1000 Hz (2.2-3.0 % against 1.6 %).

4. **The fixes table: about half of it compensates the wolf mode's level**, and two entries were
   chosen by ear against a spectrum that was wrong, so they need judging again. There is no
   single upstream error behind all of it. Details in "The fixes table".

5. **What I would do:** listen to the set (ten minutes), then make the sourced corrections and
   the radiation fit in one batch, then judge the rosin and the bow's place again. Options and
   costs are under "Options".

## Update after the user listened (2026-12-07, later)

The user: "4 is smooth and 5 is rough", so on held notes the roughness **is** the balance, and
option B is confirmed. And: "the bach renders still sounds scratchy, and the scratchiness isn't
just a tone issue, it seems more functional ... like a beginner struggling to get a sound out of
the cello and the start of the notes aren't clean".

That second fault is real and measured, and the study above could not see it (it measured steady
parts only). It is in "The notes' starts" below. In short:

- On the defaults only **25 %** of the Bach's 64 notes reach Helmholtz within 50 ms, 20 % never
  do, and **47 % of the phrase's time** is spent before the string has settled. In nearly all the
  late notes the bow skids (more than one slip a period).
- The bow's place is the main lever, not the rosin. Back at W18's 72 mm, on the corrected body:
  **64 %** within 50 ms, 9 % never, 29 % of the time unsettled, and 84 % of the notes in
  Helmholtz once settled (59 % on the defaults).
- With W18's measured forces as well, 78 % start within 50 ms (median 0.025 s; real cellists
  0.04 s), but the notes then play **19 c flat** in the median and a tenth of them 46 c flat.
  The model has no bowing that both starts quickly and holds its pitch.
- The reason is the friction's force window, which is about four times too narrow: Helmholtz
  over a 3-4.5 x range of force where Galluzzo measured 16 x on a cello D. I had parked this as
  option E. It is now the main open problem for phrases, and it is the upstream error behind
  the trade between smooth and quick that the handoff suspected.
- The open G that begins every stroke (a bow turn and a crossing at once) is late in 16 of 16
  strokes in every condition tried.

New files for the ear: `bach_starts_1` to `_5` in `reports/strings/cello/fable/` (README there).

### Second update (the same day, after three more rounds of listening)

- **`bach_starts_4` "is the worst by far", `_5` "probably the best"**: the ear ranks by pitch and
  tone after the start, not by how fast the note speaks. "Within 50 ms" is not a score alone.
- **The one-string grid: "15-45 cm/s and force around 10-17 is a good range"** (1.0-1.7 N at
  72 mm). That is W18's cellist. On one string, bowed as a cellist bows, the model passes the
  ear. The Bach is not played there: its crossings hold the bow at 14 cm/s throughout.
- **Inside that range the Bach is the best so far** (71 % within 50 ms, 85 % Helmholtz after,
  10 c flat), and what is left is two notes:
  - **the open G at each bow change** never speaks (14 of 14). `player.CHANGE_ACCEL` is a
    violinist's 7.6 m/s^2, never scaled for the cello. At 1-2 m/s^2, 9-12 of 14 speak. A gain,
    not a cure, and not a sourced value.
  - **the second note** (the user: "the worst offender ... problematic no matter what we seem
    to do"): the open D, landed on at rest by a moving bow, plays the octave above for 73 ms
    and then drops. Not a wolf note: a rigid body does the same. No bowing, friction number or
    torsion lands it. What is left is the string's own losses, the landing's shape, and the
    string's state at the landing: section 5, "The second note".

So the order changes again: the second note first (the user's call), as a one-bar test with a
clear number (73 ms of octave), before the friction diagrams of option E.

### Third update: the user's ear settled it

Of the second note's three files the user picked the one the slip measure scored worst (the bow
not slowed at crossings: "sounds the best"), and of the whole Bach so bowed: **"fullspeed
immediately sounds a million times better"**.

- **The Bach's "beginner struggling" was the bowing, and mostly one value**: the bow slowed to
  half speed at every slurred crossing (`PROFILE["CROSS_SPEED"]` 0.5, fitted to the model's
  own catch time, "no measurement"). Every note of the Bach is a crossing, so the piece was
  bowed at 14-15 cm/s with a force meant for 28 cm/s.
- **What the liked takes share is the force per speed of a real cellist.** W18's cellist:
  1.7 N at 34 cm/s, 5.0 N s/m, 70 mm from the bridge. `bach_fullspeed_1`: G 1.4, D 1.2, A 1.1 N
  at 28 cm/s, 4-5 N s/m, 72 mm. `bach_range_1` (the same forces, slowed): 8-9 N s/m. The
  defaults: the G at 3.2 N and 15 cm/s, 21 N s/m, at 43 mm.
- **The measure to steer by is the pitch held, not the start's time.** The pitch after the
  start ranks every verdict the user gave: `bach_starts_5` (-7 c) over `_4` (-19 c), `bar1_1`
  (-5 c) over `bar1_2` (-11 c) over `bar1_3` (-19 c), fullspeed (-0.5 c) over range (-10 c),
  and the grid's "too slow" and "too much force" (both flatten). "Within 50 ms" ranks them
  backwards three times. My guess that a flip inside a note is what offends is not borne out
  either: the full-speed Bach has more late notes (33 % against 17 %) and is far better.
- **Sections 5's window and second-note work stand as measurements and lose their urgency.**
  The window is still narrower than Galluzzo's, and the D still lands on the octave; a
  cellist's bowing sits inside the window as it is.

Two controls for the ear, to say which part does it: `bach_fullspeed_4_default_body` (the same
bowing on the default body: the wolf and the bridge uncorrected) and
`bach_fullspeed_5_defaults_only_not_slowed` (the defaults with only `CROSS_SPEED` 1: 43 mm,
3.2 N on the G, which the measures put on the octave for 60 % of the notes).

The user on `bach_fullspeed_4_default_body`: "this one sounds good to me". So the bowing
carries the Bach without the body's correction: option I stands alone, and A and B are for the
held notes' balance, as before.

Before it becomes a default, two checks, rendered for the ear on the default body (the Bach on
seeds 7 and 8, the other phrases on seed 7):

- **The rosin's grain.** The user chose x 0.25 by ear for held notes (session 6). The Bach with
  the cellist's bowing measures the same at x 0.25 as at x 1 (`bach_fullspeed_6` against `_4`:
  pitch +9 c both, Helmholtz after 55 / 50 %), so the grain can stay where the ear put it.
  **The user: "the low rosin is a bit smoother ... in the final instrument, we can always have
  this as a setting that's configurable, but set it to 0.25 default for now."** So x 0.25 stays
  (it is `cello.py`'s default already), and the approved take is `bach_fullspeed_6`.
- **The other phrases** (`bowing_<phrase>_1_now`, `_2_cellist`, `_3_cellist_rosin1`):

  | phrase | pitch now -> cellist's | Helmholtz after | note |
  |---|---|---|---|
  | `scale_c` (29 notes, detached) | +9.2 -> +3.4 c | 45 -> 76 % | |
  | `legato_tenor` (10 notes, slurred) | +7.8 -> +0.4 c | 80 -> 100 % | |
  | `dynamics_g2` (the open G, pp to ff) | +1.1 -> +1.1 c | 43 -> 43 % | |
  | `open_strings` | +3.8 -> +1.6 c | 50 -> 50 % | the open C: see below |

  **The open C is the open question.** The lean force map gives it 1.6 N where the defaults
  give 5.3 N (W18's cellist: 1.8 N), and by the slip measure it then takes 0.7-1.0 s to settle
  (0.3 s now). That measure has misled three times, so the ear decides: the first note of
  `bowing_open_strings`. If it is slow to speak, the lean map is right for G / D / A and the C
  needs more (the map's power is one number, 0.25; a per-string force is the alternative).

New files: `bach_range_1` to `_4` (the Bach inside the range, then with gentler bow changes) and
`note2/bar1_1` to `_3` (the first bar alone).

## Listen first

`reports/strings/cello/fable/README.md` has the order. In short, for `open_d` and `a2_sulC`:

- `_1_iowa`, `_2_model`: the two as they are;
- `_4_model_as_iowa`: the model with that note's balance set to Iowa's;
- `_5_iowa_as_model`: Iowa's note with the model's balance.

If 4 is smooth and 5 is rough, the roughness is the balance and option B fixes it. If 4 is still
rough and 5 still smooth, it is in the bowing and option D is next. `_3_model_curve` (notes and
four phrases) is the model through the one fixed curve: roughly what option B gives.

All files are at -20 LUFS. Nothing was rendered for them: they are filters on cached notes.

## 1. The audit

Sources are in the main checkout, `cache/sources/bowed_strings/cello/`. Short names as in
`cello.py`: ZW14 (Zhang & Woodhouse 2014, `zhang_2014_reliability_input_admittance_hammer.pdf`),
ZWS16 (Zhang, Woodhouse & Stoppani 2016, `zhang_2016_motion_of_the_cello_bridge.pdf`), M16
(Mansour's thesis 2016), M17 (Mansour, Woodhouse & Scavone 2017,
`mansour_2017_on_minimum_bow_force.pdf`), W18 (Wofford's thesis 2018), G04 (Galluzzo's thesis
2004), I08 (Inacio's thesis 2008).

### The wolf mode is 13 dB too strong

`cello.py` builds the wolf mode from `WOLF_HZ` 175.1, `WOLF_Q` 13.4 (ZW14) and `WOLF_KG` 0.12
(M16's one-mode wolf).

- **The mass is an illustration.** M17 sec. 3.2: "in order to show the effect in a rather extreme
  form, a low effective mass of 120 g is assumed". M16 sec. 4.4 gives his measured cello's two
  dominant modes: 189 and 199 Hz with effective masses 314 g and 1170 g.
- **The source of the Q prints the level too.** ZW14 Table II, the cello held by a player:
  175.1 Hz, Q 13.4, **-25.0 dB re 1 m/(s N)**. On a steel rig: 171.7 Hz, Q 18.1, -25.1 dB. On
  foam: 176.5 Hz, Q 18.5, -25.6 dB. Table I (one, three, four pick-ups): -25.2, -24.4, -25.4 dB.
  As one-mode masses m = Q / (w |Y|): 0.22 kg (player), 0.30 (rig), 0.32 (foam). I08's printed
  peak gives 0.36 kg. M16 Fig. 2.13a, read off the figure, peaks near 0.11 s/kg (-19 dB) on a
  fixture at Q ~41.
- **The model:** the peak of |Y| at the bridge top, bare body, is 0.254 s/kg at 175.1 Hz:
  **-11.9 dB**, 13.1 dB over ZW14. With the eliminator: -21.0 dB at 196.9 Hz
  (`scripts/strings/fable_cello_admittance.py`; picture
  `reports/strings/cello/fable/admittance.png`).
- **Why it is even stronger than 0.12 kg alone.** The wolf mode by itself peaks at -19.5 dB. The
  neighbours P200 and P209 (each set to half the wolf's peak) raise it to -15.4 dB, and the
  statistical modes' compliance below their resonances (7.0e-6 m/N, as large as the wolf mode's
  own 6.3e-6) to -11.9 dB. A mode's mass in a sum of modes is not the peak's level.
- **The test** (`tests/strings/test_cello.py`) checks the peak's frequency, never its level.
- **Consistency.** With the peak set to -25.0 dB the solved mass is 0.41 kg (16 g bridge) or
  0.304 kg (4.5 g bridge), inside the sources' 0.22-0.36 kg. And A0, its mass kept, then stands
  at 0.28-0.38 of the wolf's peak: "the violin's third" that `A0_PEAK = 1 / 9` replaced. A0's own
  level was about right all along (the model's ~-39 dB; ZW14 Fig. 6, read off, ~-40 dB). It was
  the wolf that was high.

### The bridge top is too heavy

`BRIDGE_KG` is the violin's 1.5 g times the bridges' mass ratio: 16 g (provisional). Above the
bridge's resonance the admittance falls as 1 / (w m), so the printed curves give the mass:

| source (read off the figure) | \|Y\| | implied mass |
|---|---|---|
| ZW14 Fig. 6, 4 kHz | ~-40 dB (0.01 s/kg) | 4.0 g |
| M16 Fig. 2.13a, 4 kHz | ~0.01 s/kg | 4.0 g |
| M16 Fig. 2.13a, 7 kHz | ~0.004 s/kg | 5.7 g |

The model's band rms |Y| (bare body, `fable_cello_admittance.bands`):

| band | defaults | wolf corrected (v1) | + bridge 4.5 g (v2) | the figures, read off |
|---|---|---|---|---|
| 150-250 Hz | -19.8 dB | -31.5 | -30.8 | |
| 500-1000 Hz | -36.8 | -36.2 | -25.6 | |
| 1-2 kHz | -41.9 | -41.9 | -28.3 | -30 to -38 (ZW14), 0.03 s/kg = -30 at 2-2.5 kHz (M16) |
| 2-4 kHz | -48.4 | -48.4 | -36.6 | ~-40 at 4 kHz |

So the defaults are 6-13 dB low from 1 to 4 kHz, and **4.5 g with nothing else changed
overshoots at 0.5-2 kHz**. The mass alone is not the fix. The bridge has three numbers (the
top's mass, its resonance, its Q 3), and ZWS16's 1.2 kHz is the resonance measured in place,
where the model uses it as the resonance on a rigid foot. They should be fitted together, with
the statistical modes' mass, to a digitized curve (option A).

**The handoff says "no open cello admittance exists". Two printed ones are on disk:** ZW14
Fig. 6 (to ~5 kHz) and M16 Fig. 2.13a (to 7 kHz). Digitized, they fix the wolf's level, the
bridge and the statistical modes' mean level, which are the body search's three unknowns minus
the random draw.

### The radiation law was hiding both

The radiation is fitted to Iowa's long-term spectrum, with the levels matched, so only the
ratios between its three groups mean anything. I refitted it on the 53 mf notes for three bodies
(`fable_cello_probe.py <variant> tone`; the plate's scale held at 1; each 53-note set took
91-113 s on one thread):

| body | statistical / plate | air (A0) / plate | LTAS misfit, refitted | Helmholtz |
|---|---|---|---|---|
| defaults (the law in force: +30 dB, air +7 dB) | **+25.8 dB** | -60 dB (A0 switched off) | 4.5 dB | 50 / 53 |
| v1: wolf at -25.0 dB, no eliminator | +19.3 dB | -3.2 dB | 4.6 dB | 49 / 53 |
| v2: v1 + bridge top 4.5 g | **+16.0 dB** | -1.4 dB | 4.8 dB | 50 / 53 |

With the body corrected the fit stops asking for 10 dB of extra radiation from the statistical
modes and stops switching A0 off. That is the answer to the handoff's worry: yes, the fitted
radiation was compensating a wrong body, and a search with that fit in its loop would do it
again.

### The force window

A steady bow at 72 mm and 0.28 m/s (the map's mf speed), forces 0.3 to 6 N, one seed
(`fable_cello_probe.py <variant> window`). Helmholtz from / to:

| note | defaults | v1 | v2 |
|---|---|---|---|
| open C | 1.8 N to 4 N (6 N: -25 c, 4 % between the partials) | 1.0 to 2.7 N clean | 1.8 to 2.7 N clean |
| open G | 1.8 to 2.7 N clean | **0.6** to 2.7 N clean | **0.6** to 2.7 N clean |
| open D | 0.6 to 1.8 N clean; 2.7 N: -29 c, 2.5 % | the same | the same |
| A2 on C | 0.3 to 1.8 N clean; 2.7 N: -28 c | to 1.0 N clean; 1.8 N: -16 c | to 1.8 N clean; 2.7 N: -41 c |

The corrected body lowers the window's bottom on the G and (in v1) on the C. The top doesn't
move: it is the friction's (below).

For scale, W18 sec. 7.1.2: a real cello's lower limit is "0.2 Newtons or usually less" away from
wolf notes, and her cellist's mean forces are 1.9 / 1.8 N on the lower strings and 1.6 / 1.7 N on
the higher, at 70 +- 8.8 mm (Table 6.2). On the defaults the model plays the C string at a median
3.15 N at 43 mm (the open C at 5.3 N).

### Checked and not a lever

- **The thermal contact's size.** `thermal.kernel` is given the whole bow's 1.7 N for each
  contact point. With a point's own quarter (0.425 N) and one hair's share (0.034 N,
  provisional), on the open D: the window's top is unchanged (clean to 1.8 N, -29 to -33 c at
  2.7 N, broken at 4 N). Only the mean temperature falls (23 K, 17 K, 9 K) and 0.3 N becomes
  Helmholtz. W03's law is slightly more tolerant at 2.7 N (-12 c, 1.0 % against -29 c, 3.1 %).
  (`fable_cello_probe.py v0 thermal`, 64 short renders.)
- **The friction against Galluzzo.** G04 measured Helmholtz on a cello D between 0.00086 / beta^2
  and 0.13 / beta N at 0.05 m/s (a rosined rod): 0.08 to 1.25 N at this beta. The model at
  0.05 m/s: clean from 0.2 to 0.4 N, -31 c and 3.6 % at 0.8 N, broken at 1.25 N, where his
  string still played. So the model's top is roughly 1.5-2 x low and its bottom ~2 x high. G04 says his thermal model predicts the top well
  and the bottom "almost an order of magnitude too low", and (ch. 7) that a real bow shows "a
  different tribological behaviour" from the rod. This is a real gap but I found no wrong value
  behind it, and it does not touch the balance. Parked (option E).
- **The string's loss above 2 kHz.** The scheme's two-term loss, matched to Valette's at f0 and
  2 kHz (`LOSS_F2_HZ`), under-damps above: its T60 is 1.5-1.8 x Valette's at 4 kHz and 2.4-3 x
  at 8 kHz (C string: 0.089 s against 0.053 s at 4 kHz). Matched at 4 kHz or 8 kHz instead, four
  low notes' medians at 2-8 kHz moved by 0.2-1.2 dB, the most on one note 1.8 dB
  (`fable_cello_bright.py`). Real, small.
- **Torsion on:** no help (4-8 kHz +1.6 dB, one note noisier).
- **W18's bowing** (72 mm, little lean on the low strings: open C at 1.26 N instead of 5.3 N):
  all four notes stay in Helmholtz on the v2 body, and they are 1-3 dB less bright. The
  remaining 8-10 dB is not the bowing's.
- **The partials' phases.** The model's upper partials are somewhat more lined up than Iowa's
  (a coherence of 0.5 against 0.3 above 1 kHz), but scrambling the model's phases with an
  all-pass moved the roughness proxy by 1-3 dB of a 5-10 dB gap (`fable_cello_phase.py`). Not
  the cause.
- **The partials' fine structure.** Neighbouring partials differ by as much in the model as in
  Iowa (sd of the level steps 7.7 dB against 6.4-7.6 dB, 500 Hz-2 kHz). Not the cause.

Not audited: the hair's count and stiffness, the ribbon's width, the player's wander and tremor
magnitudes. I ran out of budget before those, and nothing measured points at them except the
pitch's sd.

## 2. What the ear hears that the measure misses

### The noise really is at Iowa's level

`fable_cello_ear.py` measures a held note's noise per band: the density in the middle of the
gaps between the partials, times the band's width, over the partials' energy in the same band
(`nhr`). Medians over nine notes (the model on the defaults, 3 s notes, seed 7, natural player;
Iowa's same nine):

| band | Iowa | model |
|---|---|---|
| 500-1000 Hz | -32.5 dB | -41.4 |
| 1-2 kHz | -26.5 | -38.4 |
| 2-4 kHz | -25.9 | -23.8 |
| 4-8 kHz | -10.4 | -15.0 |

The floor measure (`off_pct`, the share of all the energy from 60 Hz to 6 kHz that lies between
the partials: Iowa 0.11 %, model 0.064 %) agrees. Both follow your ranking of the bow's place
(43 mm under 72 mm under 90 mm) on the files in `reports/strings/cello/bowplace_ab/`. So the
measure is not blind to what the rosin and the bow's place did. It reads "done" because the noise
is done. Below 2 kHz the model is now 9-12 dB *cleaner* than the real cello, which suggests the
rosin's grain was turned down too far to make up for something else.

### The balance is not

Each note's distance from Iowa's same note: third-octave bands from 200 Hz to 8 kHz that hold a
partial, level differences, the note's own level removed, rms. Bridge forces of the 53 mf notes
from the cache, through the radiation (`fable_cello_source.py`):

| | per note, median | worst tenth |
|---|---|---|
| the law in force | **7.6 dB** | 9.9 dB |
| the best any single curve can do | **4.1 dB** | 6.1 dB |
| the Philharmonia's cello against Iowa's (8 notes, 15 pairs) | 5.2 dB | range 3.6-9.4 |

"Any single curve" is one gain per third octave for all notes plus a level per note: the bound
for every radiation law, body level or microphone colour, since those are functions of frequency
alone. After it, no string is left out: the residual's mean by string and octave is within
+-2.4 dB, except the A string at 200-1000 Hz (-3 to -4 dB). The brightness that looked like the
low strings' own (the C string +9 dB at 4-8 kHz as a share of the note) is this curve seen from
a note whose low partials are missing.

The curve the model is short of (`reports/strings/cello/fable/correction_curve.png`; the table is
in the audio's README): +17 dB at 100 Hz, +11 at 125, +17 at 200, +11 at 315, +6 to +7 at
630-800 and 2000, and -6 at 3.15 kHz, **-11 at 4 kHz**, -3.5 to -5 at 5-8 kHz. On the corrected
body (v2) the same shape, with the 200 Hz ask halved (+8.5) and the 315 Hz one a little smaller
(+8.4).

Where the low end goes: the default body's radiativity, against its own median from 200 Hz to
8 kHz, is -21 to -30 dB from 80 to 140 Hz and has a hole of -16 to -24 dB at 300-320 Hz. That
hole sits on the second partial of D3 and D#3 and on the fundamental of D4 and D#4. It comes from the signature modes' areas and
signs (A0, the wolf, P200, P209, B1+ at 281 Hz with a negative area), which `cello.py` marks
"the violin's CBR / B1+ areas (provisional)".

### The curve is the cello's, not Iowa's

The curve was fitted to Iowa only. Applied to the model's nine cached notes and compared with the
Philharmonia's same notes, which the fit never saw (another cello, room and microphone; MP3s;
`fable_cello_curve_check.py`):

| | model | model through the curve |
|---|---|---|
| distance from the Philharmonia's cello (15 pairs) | 7.3 dB | **5.2 dB** (14 of 15 better) |
| distance from Iowa's (9 notes) | 6.5 dB | 4.7 dB (9 of 9 better) |

5.2 dB is the two real cellos' own distance. One caution on size: a curve fitted between the two
real recordings is as large as the model's (5.8 dB rms each). The difference is its shape. The
two real cellos agree at 4-8 kHz (0.7 dB apart on the octave's mean; on G2 within 1 dB), where the model is 6.5 dB over. On the low notes the model's mf has the top of a real
ff or more: G2's share at 4-8 kHz is -50.5 dB (Iowa mf), -50.4 / -49.7 (Philharmonia), -37.8
(Iowa ff), **-28.9** (model).

### The buzz on low notes

A roughness proxy (`fable_cello_ear.rough_db`): the power of the envelopes' beating at 30-150 Hz
inside third-octave bands from 500 Hz to 8 kHz, over the note's power. It is a proxy, with no
loudness model (provisional: model knowledge, Zwicker & Fastl's roughness peaking near 70 Hz).

| note | Iowa | model | share of the note's power in partials above 500 Hz: Iowa, model |
|---|---|---|---|
| open C | -14.0 dB | -9.4 | 25 %, 39 % |
| A2 on C | -16.6 | -11.3 | 24 %, 72 % |
| open G | -17.3 | -10.8 | 13 %, 42 % |
| open D | -23.3 | -12.8 | 19 %, 78 % |
| E3 on G and the four notes above | -22.7 to -38.8 | within 6 dB, either side | |

The proxy does not follow your bow-place ranking (the bow's place hardly moves the balance), and
follows the rosin's only weakly (0.8 dB from x 0 to x 1). So it is a second thing, beside the
noise, and nothing in six sessions has aimed at it. The fixed curve brings A2 on C to Iowa's
value (-16.4 against -16.6). It does not bring the open D (-13.7), whose hole at 300-320 Hz is
deeper than an average curve fills.

### Proposed measures

1. **Per-note balance**: the third-octave distance above, against Iowa, with the Philharmonia's
   notes as the set the fit never sees. Target: 5 dB, the real cellos' own distance.
2. **The share of a low note's power above 500 Hz** (or `rough_db`), on notes below 160 Hz.
3. **Noise per band** (`nhr`) in place of the single floor number. It is already passed.

## 3. The fixes table

| entry | my reading |
|---|---|
| `A0_PEAK` 1/9 | **Compensation.** It was set so the open G speaks. The open G failed because the wolf mode, 13 dB too mobile, raised the minimum force around it. With the wolf at its level, A0 at its old mass is 0.28-0.38 of it, and the open G is in Helmholtz from 0.6 N. |
| wolf eliminator | **Compensation, at least in part.** It takes 9 dB off a peak that is 13 dB too high. Whether the corrected body still needs one is the wolf report's to say (not run). |
| `FORCE_Z_POWER` (1.25, 0.85) | **Compensation.** The lean on heavy strings was raised because soft notes fell under the minimum force. The minimum was too high for the same reason. W18's cellist leans little (1.9 / 1.8 N against 1.6 / 1.7 N). |
| the radiation law | **Compensation** (not in the table, but the largest): +10 dB on the statistical modes and A0's radiation cut. |
| rosin x 0.25 | **Chosen by ear against a wrong balance.** The noise is now 9-12 dB under Iowa's below 2 kHz. Judge it again after the balance is fixed; I expect it to come back toward x 0.5-1, and the onsets with it. |
| `BOW_PLACE` 0.6 (43 mm) | **The same.** W18's 70 mm may be right once the buzz is gone. On the v2 body the four low notes hold Helmholtz at 72 mm with W18's forces. |
| `STOP_FORCE_POWER` 1 | Sound: it follows Schelleng's maximum. Keep. |
| thermal law "g04", `PP_FORCE`, `LOUD_FORCE` | These answer the friction's low top (1.3-2 x under Galluzzo's). Not explained by the body. Keep until option E. |
| `PP_SPEED_M_S`, `CROSS_SPEED` | Not examined. |

So there are two upstream errors, not one, and they explain different halves: the wolf's level
explains the playability patches, and the radiation's shape explains why smoothing the bow never
reached Iowa. The handoff's hint ("real cellos are smooth and catch quickly; ours trades one for
the other") fits this: the trade was made with the rosin and the bow's place, which were being
asked to fix a fault that isn't theirs.

## 4. The body search

As designed it would:

- hold the wolf's level and the bridge fixed at values that are wrong, and vary the bridge's mass
  upward (the handoff: "the bridge's mass x 2 ... helps on average"), away from the sources;
- score on the floor between the partials, which is already at Iowa's, and on a long-term
  spectrum that a refitted radiation matches to 4.5-4.8 dB for all three bodies I tried,
  whatever the body;
- pick, among 30-40 random draws, the one whose accidents suit Iowa's one cello.

What I would run in its place is not a search:

- **the admittance from the printed curves** (option A): no renders;
- **the radiation from cached forces** (option B): the bridge force hardly depends on the body.
  Between the defaults and v2 (the wolf moved 13 dB, the bridge's mass 3.6 x) the radiativity
  that Iowa asks of the model's force is the same within about 1 dB above 500 Hz. So one
  161-note render (about 5 minutes on one thread, from the measured 91-113 s per 53 notes) serves
  every radiation candidate, and the fit itself takes seconds;
- **the draw** (`BODY_UNIT`) only if a particular note sits badly after that. Choosing a draw is
  choosing one cello among possible ones, not a fix.

## 5. The notes' starts

`scripts/strings/fable_cello_onsets.py`: bars 1-4 of the Prelude (64 sixteenths of 0.227 s, a
half bar slurred per stroke, the take of `cello_listen.py`), two seeds (7, 8), 128 notes per row,
about 14 s of compute per take on one thread. A note's start is `cello_listen`'s time to
Helmholtz: six slips in a row a period apart within 10 %. "After" is the note from 40 % of its
length on: the share in Helmholtz (`classify_motion`) and the pitch from the slips' period.

| body | bowing | within 50 ms | never | time unsettled | Helmholtz after | cents after: median, lowest tenth |
|---|---|---|---|---|---|---|
| defaults | now (rosin x 0.25, 43 mm) | **25 %** | 20 % | 47 % | 59 % | +5, -9 |
| defaults | rosin x 1 | 30 % | 24 % | 49 % | | |
| defaults | 72 mm | 46 % | 15 % | 36 % | | |
| defaults | rosin x 1, 72 mm | 47 % | 12 % | 36 % | 79 % | -1, -20 |
| defaults | rosin x 1, 72 mm, W18's forces | 73 % | 9 % | 27 % | 66 % | -13, -41 |
| corrected (v2) | now | 41 % | 18 % | 42 % | 67 % | -1, -11 |
| corrected (v2) | rosin x 1, 72 mm | **64 %** | 9 % | 29 % | **84 %** | -8, -23 |
| corrected (v2) | rosin x 1, 72 mm, force x 1.5 | 75 % | 4 % | 23 % | 73 % | -14, -39 |
| corrected (v2) | rosin x 1, 72 mm, W18's forces | **78 %** | 7 % | 25 % | 66 % | **-19, -46** |

"W18's forces": her means C 1.8, G 1.9, D 1.7, A 1.6 N (W18 sec. 7.1.2), reached with the lean
on the low strings at Z0 ** 0.25 and the map's force x 1.9 (G 2.0, D 1.7, A 1.6 N in this take).
At 72 mm the model's own mf map gives G 1.9, D 1.1, A 0.8 N: about half her force on the upper
strings. 50 ms is Guettler's acceptance for an attack (CELLO_PLAN.md).

What it says:

- **The starts are the fault the user hears.** A quarter of the notes start cleanly; nearly half
  of the phrase is unsettled string.
- **The late notes skid.** In 73 % of the notes on the defaults the start is late with more than
  1.25 slips a period, in 2 % with fewer than 0.8: too little force for the bow's speed and
  place, not too much.
- **The bow's place is the lever** (25 -> 46 %), the rosin is not (25 -> 30 %). The handoff
  blamed both for the slower crossings; here it is the place. Near the bridge the string asks
  for a slower start (Guettler's diagram narrows as beta falls), and the player was not told.
- **The corrected body helps at every bowing** (25 -> 41 %, 47 -> 64 %): the wolf's level again.
- **More force starts the notes and then flattens them.** With a real cellist's force and place
  the starts are a real cellist's (median 0.025 s) and the pitch is 19-46 c flat. That is the
  top of the model's window arriving far too early.

### The window is four times too narrow

The open D under a steady bow at 72 mm (`fable_cello_probe.py v0 thermal`), Helmholtz and within
15 c of pitch:

| bow speed | law "g04" (the default) | law "w03_s08" | Galluzzo's measurement |
|---|---|---|---|
| 0.05 m/s | 0.2-0.4 N (0.8 N: -31 c) | 0.4-1.25 N | **0.08-1.25 N** (G04, a rosined rod) |
| 0.15 m/s (the Bach's crossings) | 0.3-1.0 N (1.8 N: -34 c) | 0.6-1.8 N (2.7 N: -25 c) | |
| 0.28 m/s (mf) | 0.6-1.8 N (2.7 N: -29 c) | 1.8-6 N | 0.44-7 N if it scales with the speed |

"w03_s08" is already in `thermal.py`: W03's shape between S08's friction levels (0.8 at rest,
0.4 sliding) in place of W03's 1.2 and 0.35 carried down to 0.1. Its swing between sticking and
sliding is 0.4, where "g04" has 1.1. Galluzzo's own upper limit, 0.13 / beta N at 0.05 m/s on
that string, implies about 0.5 by Schelleng's formula.

So each law gets one edge: "g04" has the measured bottom and a top 2.6-3 x low; "w03_s08" has
the measured top and a bottom 4-5 x high. Both move together as Schelleng says they must (both
limits go as one over the swing). Neither has the width: 3-4.5 x against the measured 16 x.

In the Bach "w03_s08" behaves as that table predicts: on the model's own forces the notes are
under its bottom and never settle (1-9 % within 50 ms); with W18's forces on the corrected body
52 % start within 50 ms and they hold their pitch (-7 c median, -21 c lowest tenth, 79 % in
Helmholtz after). It is the mirror of "g04" with W18's forces (78 %, but -19 / -46 c).

A window this narrow is what a beginner has: a small target, missed half the time. A real
cellist's is wide (W18 sec. 7.1.2: the lower limit "0.2 Newtons or usually less", the upper
"tens of Newtons"), so their bowing does not have to be exact. Session 6 moved the bow nearer
the bridge and cut the rosin to smooth held notes whose roughness was the balance; that moved
the Bach's notes out of the narrow window's bottom.

What sets the model's bottom is not known. It is not Schelleng's minimum (the bridge's losses):
the open D's bottom did not move when the wolf's level fell 13 dB. Candidates, none tested: the
ribbon of four contact points on compliant hair (partial slips across the width cost energy
every period), the thermal kernel's cooling during the sticking part (how far the friction
recovers before the corner returns), W03's two dropped terms.

### The window, second pass (after the user heard the five Bach takes)

The user: `bach_starts_4_body_w18force` "is the worst by far", `bach_starts_5_body_w18force_s08`
"is probably the best, but not perfect, still some notes that don't sound totally clean".

- **The ear ranks by what a note does once it has spoken, not by how fast it speaks.** Take 4 has
  the most starts within 50 ms (78 %) and the worst pitch (-19 c, a tenth of the notes -46 c);
  take 5 has fewer (52 %) and holds its pitch (-7 c) and its tone (79 % in Helmholtz after). So
  "within 50 ms" must not be a score by itself. Keep the pitch and the motion after the start
  beside it.
- **The law "w03_s08" is the better base**, by ear. It is in `thermal.py` already.
- **What does not widen the window** (`scripts/strings/fable_cello_window.py`, the open D, a
  steady bow at 72 mm, three speeds, "good" = Helmholtz within 15 c and under 1.5 % between the
  partials): the kernel's contact force at a point's quarter (0.425 N) or one hair's (0.034 N),
  and one contact point in place of the ribbon's four. With either law the good range stays
  1.5-4 x wide. So the narrowness is not the ribbon and not the contact's size; it is in the
  thermal law and kernel themselves (how the friction recovers while sticking), or in how the
  string is started.
- **The bottom of the window is a slow start, not a different motion.** At the low end the string
  does reach Helmholtz, after 0.3-0.9 s. A steady-state diagram (Galluzzo's) counts that as
  playable; a 0.23 s note does not.
- **The slowing at crossings is still needed with "w03_s08"**: with the bow not slowed
  (`CROSS_SPEED` 1) the Bach falls to 35 % within 50 ms and 41 % in Helmholtz after; at 0.75,
  46 % and 66 %; at the default 0.5, 52 % and 79 %.

### The grid by ear

The user's idea: one phrase on one string at a fixed force and speed, over a grid of both, to
pick the cleanest by ear. `scripts/strings/fable_cello_grid.py` ->
`reports/strings/cello/fable/one_string/` (60 files, 12 ladders, a README with the measures).
On the measures no cell is clean on all nine notes within 0.1 s; the best are 8 of 9 (D string:
`default` at 0.28 m/s and 1.7 N, `default` at 0.45 m/s and 2.7 N, `s08` at 0.15 m/s and 1.7 N,
`s08` at 0.28 m/s and 4.0 N).

The user's verdict: "in between 15-45 cm/s and force around 10-17 is a good range. Too slow gets
scratchy, too much force gets scratchy, too fast start to get thin and flips to higher octave."
That is W18's cellist (1.7 +- 0.7 N at 34 +- 11 cm/s, 70 mm), and it is the cells the measures
scored best under the default law. So on one string, at a real cellist's bowing, the model is
acceptable to the ear, and the Bach's fault is in what the Bach adds: crossings and bow changes.
The Bach is also not played inside that range: every note of it is a crossing, so the slowed
crossing (`CROSS_SPEED` 0.5) holds the bow at 14-15 cm/s for the whole piece, the range's slow
edge, with the G at 3.2 N on the defaults.

### The Bach inside the user's range

`fable_cello_onsets.py v2`, corrected body, 72 mm, rosin x 1, the lean force map (Z0^0.25) scaled
so every string is inside 1.0-1.7 N; 128 notes (two seeds):

| bowing | G / D / A force | within 50 ms | never | Helmholtz after | cents median / p10 |
|---|---|---|---|---|---|
| `in13` | 1.4 / 1.2 / 1.1 N | 71 % | 12 % | 85 % | -10 / -29 |
| `in15` | 1.6 / 1.35 / 1.25 N | 74 % | 12 % | 80 % | -14 / -34 |
| `in13_cross075` (crossings at 22 cm/s) | as `in13` | 53 % | 12 % | 78 % | -3 / -16 |
| `in15_cross075` | as `in15` | 66 % | 12 % | 83 % | -6 / -19 |
| `in15`, law "w03_s08" | as `in15` | 44 % | 21 % | 70 % | -3 / -16 |

Better than every earlier row on the starts and the motion together, and still 10-14 c flat: at
14 cm/s, 1.2-1.4 N is above the force the pitch holds at. Faster crossings mend the pitch and
cost the starts. The trade is the same one, smaller.

### The bow change

The "never 12 %" is one note: the open G that begins each stroke, 14 of 14 (the piece's first
note apart). It plays the octave for the whole note (slips alternating 0.38 / 0.62 of a period).
The bow turns from +0.26 to -0.27 m/s in about 60 ms while the tilt hands it the G.

`player.CHANGE_ACCEL` is 7.6 m/s^2, the CNSM Test Violinist's median bow change. The cello's
attack accelerations are scaled from the violin's in `cello.PROFILE`; this one is not in the
profile, so the cello turns its bow as a violinist does. Probed at runtime (`in13_chg*`):

| `CHANGE_ACCEL` | stroke starts that settle | ... and hold Helmholtz | all notes: never | Helmholtz after |
|---|---|---|---|---|
| 7.6 m/s^2 (now) | 0 / 14 | 0 / 14 | 12 % | 85 % |
| 4.0 | 2 / 14 | 0 / 14 | 11 % | 82 % |
| 2.0 | 9 / 14 | 4 / 14 | 5 % | 85 % |
| 1.0 | 12 / 14 | 8 / 14 | 3 % | 91 % |

At 1.0 the acceleration in force is the note's own attack's (about 1.5 m/s^2), the bow reaches
only 14-15 cm/s within the sixteenth, and the G still takes 0.10 s in the median (in the stroke
looked at, twice a period until the note's last 30 ms). So it is a real gain and not a cure. No
cellist's bow-change acceleration is in the sources on disk; 1-2 m/s^2 is a probe, not a value.
Moving the tilt later, so the G takes the bow only after it has turned (`CROSS_LEAD_S` 0.055
or 0: `in13_lead*`), does not help: 0 / 14 still, and every slurred crossing gets worse (within
50 ms 71 -> 36 -> 25 %).

### The second note

The user: "the worst offender in the bach renders is the second note. Is this one of the
problematic wolf notes? ... iron out what's wrong with this individual note first because it's
problematic no matter what we seem to do."

It is the open D (147 Hz), reached by a slurred crossing from the open G, and it is not a wolf
note: the wolf is at F3 (175 Hz), and with every body mode made 30 x heavier at the bridge
(-30 dB of mobility, nearly a rigid bridge) the note does the same thing.

What it does (`scripts/strings/fable_cello_note2.py`, the Bach's first bar alone, `in13`'s
bowing): the D string is at rest, the bow arrives on it already moving at 14 cm/s, the force
rising 0 -> 1.3 N in about 40 ms. The string locks into **slipping twice a period, the octave
above (D4), for 73 ms**, a third of the note, then drops to D3 in one period, 20 c flat. The
same D reached from the G a bar later, when the open string is still ringing from the notes
before, takes 24-38 ms; reached from the A string, 0-5 ms. So the fault is the landing on a
string at rest. (The piece's first note, the open G from the string, also takes 0.14 s.)

One thing changed at a time (the first D: ms twice a period / pitch after; the bar's 16 notes
within 50 ms):

| changed | first D | bar |
|---|---|---|
| nothing (`in13`: 1.3 N, 14 cm/s) | 73 ms, -20 c | 13 |
| force 0.8 / 1.0 / 1.7 / 2.2 N | 189 (never) / 139 / 40 ms at **-60 c** / 44 ms, wrong pitch | 8 / 9 / 13 / 12 |
| crossing's speed 7 / 10 / 21 / 27 cm/s | 36 (then sticks: 181 ms) / 64 / 163 / 224 ms (never) | 11 / 12 / 12 / 7 |
| force through the crossing x 0.6 / 1.5 / 2 / 3 | 162 / 55 / 82 (never) / 51 ms (never) | 9 / 12 / 8 / 4 |
| the tilt's time 0.06 / 0.12 s (0.22) | 29 (Helmholtz at 70) / 63 ms, pitch -1 / -3 c | 11 / 12 |
| rosin's grain x 0.25; one contact point | 73; 77 ms | 13; 13 |
| body: all modes / signature / A0 / wolf / statistical 30 x heavier | 70 / 77 / 115 / 88 / 76 ms | 12 / 10 / 12 / 10 / 12 |
| law "w03" / "w03_s08" | 94 / 153 ms | 11 / 6 |
| thermal law: floor 0.2; fall 20 / 80 K; contact 0.4 / 6 N | 80; 45 / 76; 67 / 153 ms | 12; 10 / 11; 13 / 12 |
| the plain friction curve (no thermal model) | 223 ms (never) | 5 |
| the strings' torsion on | 95 ms (never settles) | 10 |

Nothing lands it. More force shortens the octave and breaks the pitch; nothing else shortens it
without breaking something. Ruled out for this note: the body (so not the wolf, not A0), the
rosin's grain, the ribbon, the thermal law's levels and contact size, torsion, and every
crossing constant of the player. The thermal model is far better than the plain friction curve,
so it is not the culprit either; it is not enough.

What is left, in the order I would test it, each a runtime probe on this one bar:

1. **The string's own losses at the low partials.** The octave is a second corner travelling the
   string; with the body rigid and the friction changed it still lasts ~70 ms, so what removes it
   is the string. `LOSS_F2_HZ`'s scheme is matched to Valette's T60 between the fundamental and
   2 kHz "within ~25 %" on free decay; the bowed transient was never checked. Measure the
   model's open D's decay per partial (pluck it) against a real plucked open D (provisional:
   model knowledge, Iowa MIS records the cello pizzicato; not fetched, not checked).
2. **The landing's shape.** The tilt hands the string 0 -> 100 % of the force linearly while the
   bow moves at constant speed. A real ribbon lands on its edge (a few hairs, a narrow contact)
   and the player's arm gives. The engine has the share of the ribbon's points touching as a
   control; whether the crossing drives it is not checked.
3. **The string at rest.** A real open D beside a sounding open G is not at rest (the G's third
   partial is the D's second). The model has sympathetic strings; how large the D's motion is at
   the landing was not measured.

**The user's ear on those files: `bar1_1_fault_whole_note` "sounds the best".** That is the
file the slip measure scored worst (7 of 16 notes within 50 ms against 13), and the audio agrees
with the measure about what the string does: its second note has the octave 27 dB over the
fundamental for two thirds of the note. So:

- **The time to Helmholtz is not what the ear ranks by.** Third time: `bach_starts_4` (fastest
  starts) was "the worst by far", the grid's good range is a cellist's bowing and not the
  quickest cells, and now this. Do not steer by "within 50 ms". What the three verdicts share:
  the ear prefers the bow at a cellist's speed (27 cm/s against 14), the pitch held (-5 c
  against -11 to -19 c), and a note that stays in one state. `bar1_2` flips from the octave to
  the fundamental inside the note; `bar1_1` does not.
- **The slowing at crossings (`CROSS_SPEED` 0.5) is probably the harm.** It was fitted to the
  model's own catch time, the measure the ear has now contradicted, and it is what holds the
  whole Bach at 14 cm/s, the user's "too slow gets scratchy".
- **Option G's target is wrong as written.** "Twice a period under 40 ms" is the measure again.
  The second note's fault to the ear is more likely the flip inside the note and the slow,
  flat bowing around it than the octave at its start.

The whole Bach with the bow not slowed, for the ear (`bach_fullspeed_1` to `_3`; the measure
calls them worse: 48 % within 50 ms, 72 % Helmholtz after, and the pitch -0.5 c median).

Files for the ear, the first bar only, in `reports/strings/cello/fable/note2/`:
`bar1_1_fault_whole_note` (the bow not slowed: the first D stays on the octave for the whole
note, the fault at full length), `bar1_2_in_range` (73 ms of it), `bar1_3_more_force` (40 ms,
and 60 c flat).

### What is known about how a player starts a note

The user asked. From the sources on disk:

- **A note from the string starts from rest.** The bow sits on the string at the note's force
  and accelerates; there is no starting velocity. What decides a clean start is the
  acceleration against the force at that bow place (Guettler's diagram).
- **Measured on players, violin only:** Schoonderwaldt's thesis Fig. 4.1, three violinists' 162
  attacks: soft 0.2-1.2 m/s^2 at 0.05-0.4 N, neutral 1-2.5 m/s^2 at 0.2-0.6 N, strong
  3-10 m/s^2 at 0.5-2.8 N, force over acceleration about 0.2-0.3 s throughout. The cello's
  player uses these, scaled (`PROFILE["ATTACK_ACCEL"]`).
- **Measured on cello strings by machine, on disk and not yet used:** Guettler diagrams (which
  force and acceleration give a clean start) for a cello G at four bow places (Lampis et al.
  2024, Acta Acustica 8, 44: beta 0.043, 0.079, 0.121, 0.164) and for a cello D (G04). These say
  what the string accepts, not what a cellist does.
- **A cellist's sustained bowing:** W18 Table 6.2, one professional, 1297 notes: force
  1.7 +- 0.7 N, speed 339 +- 111 mm/s, 70 +- 8.8 mm from the bridge.
- **Missing:** a cellist's measured gesture at a note's start, and at a slurred string crossing
  (`CROSS_SPEED` 0.5 is fitted to the model's own catch time, "no measurement"). The motion
  capture of six cellists on open strings (Pamies-Vila 2025, Zenodo 17207713, 824 MB) is listed
  in the sources' README and not fetched; it would give both.

So: good data for held notes, good machine data for what a cello string accepts at a start
(unused), thin data for what cellists do at starts and crossings.

## Options

| | what | expected | cost |
|---|---|---|---|
| **A** | Digitize ZW14 Fig. 6 and M16 Fig. 2.13a. Set the wolf's coupled peak to ZW14's -25.0 dB. Fit the bridge (top mass, resonance in place, Q) and the statistical modes' mass to the curves' band levels. Then re-judge `A0_PEAK`, the eliminator, `FORCE_Z_POWER`. | Low strings speak at a third of the force; the compensations come out; onsets should improve (not measured). Tone: little change (per-note balance 7.6 -> 7.5 dB). | Edits `cello.py`: every cello cache re-fits (tuning, radiation, the tone set). Digitizing: a short session. One batch with B. |
| **B** | Give the radiation the freedom it lacks: the statistical modes' areas scaled per third octave of the mode's frequency in place of the knee and slope, and the five signature modes' signed areas free. Fit on cached bridge forces (mf weighted, pp and ff as checks), the Philharmonia's notes held out. | Per-note balance 7.6 -> toward 4.1 dB (the free curve's bound; how near a per-mode fit gets is not measured). The low notes' buzz down by what the curve gives (A2 on C: to Iowa's). Hear it now: `_3_model_curve`. | Touches `body.Radiation` (shared with the violin: a default of None keeps the violin bit for bit) and `config/strings/cello/radiation.json`. One 161-note render, ~5 min; the fit, seconds. |
| **C** | The search as planned. | A body that agrees with Iowa for the wrong reason. | 1-1.5 h idle. Not recommended. |
| **D** | Only if `_4_model_as_iowa` is still rough to your ear: the bowing. The measured leads are the pitch's sd (1.0-1.4 c against 0.56 c) and the partials' flutter at 500-1000 Hz (2.2-3.0 % against 1.6 %), both from the player's wander and tremor (several are the violin's values, scaled). | Unknown. | An audit of `PROFILE` against W18 Table 6.2 (force sd within a note 0.4 +- 0.2 N, distance sd 2.2 +- 2.3 mm), then A / Bs. |
| **E** | **The friction's window** (promoted after the user listened: section 5). Replicate Lampis 2024's Guettler diagrams (a cello G on a rigid monochord, four bow places) and Galluzzo's Schelleng diagram (a cello D) in the model, with a rigid bridge so only the string and the contact are in play. Find what narrows the window (the ribbon's partial slips, the kernel's cooling, the law's levels) and fix that against the measured diagrams. | The notes' starts and the pitch under a real cellist's forces, together: the "functional" scratch. | The largest item here, and the one with a measured target. Renders are short (a start is 0.3 s): a diagram of 15 x 15 cells is ~225 short renders, a few minutes on one thread. Then the friction's fix re-fits the cello's player (forces, attacks, crossings). |
| **F** | A stopgap for the ear before E: the bow back at W18's 72 mm and the rosin's grain back up, on the corrected body (A). | The Bach's clean starts 25 % -> 64 %, Helmholtz once settled 59 % -> 84 %; pitch -8 c median. Hear it: `bach_starts_3_body_bow72`. | Two profile values, with A. Held notes get the grain's noise back: judge by ear after B. |

| **G** | **The second note** (the user's call, first). The one-bar test in `fable_cello_note2.py`: the open D landed on at rest. Three probes left, all at runtime: the string's losses at its low partials against a real plucked D, the landing's shape (the ribbon's edge first), the string's state at the landing. | The octave at the start of crossings onto a resting string: 73 ms -> the 40 ms real cellists take, with the pitch held. Unknown which probe gives it. | Minutes of compute (a bar is 4 s). The fix, if it is the string's loss, re-fits the strings' decay; if the landing, it is the player's. |
| **H** | The bow change's acceleration in the cello's profile, with the forces inside the user's range (`in13`: the lean map x 1.3 at 72 mm). | The open G at each stroke: 0 -> 9-12 of 14 speaking; the Bach's notes that never speak 12 % -> 3-5 %. Hear it: `bach_range_1` against `_2` / `_3`. | One profile value and the force map. Unsourced until a cellist's bow changes are measured (Pamies-Vila's motion capture, not fetched). |

| **I** | **The cellist's bowing as the default** (heard: "a million times better"). `PROFILE["CROSS_SPEED"]` 1 (no slowing at slurred crossings), the bow at W18's 72 mm (`BOW_PLACE` 1), the force map lean across the strings (`FORCE_Z_POWER` (0.25, 0.25)) and x 1.3 (G 1.4, D 1.2, A 1.1 N at mf). The rosin's grain stays x 0.25 (the user, on `bach_fullspeed_6`). | The Bach as `bach_fullspeed_6` (the default body; the user: "sounds good to me", the low rosin "a bit smoother"). | Four values in `cello.py`, all with a source or the user's ear. Re-fits the cello's caches; `test_cello.py`'s onset tests are written on the slip measure and need rewriting on the pitch. It does not need option A's body first (`bach_fullspeed_4`). Steps: `HANDOFF_CELLO_BOWING_ADOPT.md`. |

My order, revised a third time: **I first**, alone (`bach_fullspeed_4` showed the Bach does not
need the body's correction); A and B after, as one batch, for the held notes' balance. H by ear
(`bach_fullspeed_2`).
G and E wait: a cellist's bowing sits inside the model's window. What follows is the earlier
order, kept for the record: G first (the user's call, and the cheapest), H with it if the ear
prefers `bach_range_2` or `_3`. A and B in one batch (they invalidate the same caches), F
folded into H's bowing. Then E, if G does not also widen the window. D only if held notes are
still rough after B.

## Pick up here

For the session that acts on this. Read `reports/strings/cello/fable/README.md` and ask the user
what they heard before doing anything: it decides B against D.

1. **Reproduce the audit** (minutes, cached after the first run; one thread):
   ```sh
   cd "D:/Claude Code Projects/Tutti-cello"
   export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
   .venv/Scripts/python.exe scripts/strings/fable_cello_admittance.py --png   # the peak: -11.9 dB
   .venv/Scripts/python.exe scripts/strings/fable_cello_probe.py v0 all       # tone, 9 notes, window
   .venv/Scripts/python.exe scripts/strings/fable_cello_probe.py v2 all
   .venv/Scripts/python.exe scripts/strings/fable_cello_source.py --variants v0 --png
   .venv/Scripts/python.exe scripts/strings/fable_cello_source.py --variants v2
   ```
   `fable_cello_probe.apply(name)` shows how each variant is set at runtime (it solves the wolf's
   mass for the coupled peak, keeps A0's mass, re-trims the wolf's frequency). `v1` and `v2` are
   probes, not proposed values: v2's 4.5 g bridge overshoots at 0.5-2 kHz.

2. **Option A, if the user takes it.**
   - Digitize ZW14 Fig. 6 and M16 Fig. 2.13a with the repo's digitizers (`uv sync --extra
     digitize`; remember `uv sync` is exact, and `unset VIRTUAL_ENV` in this worktree). Write
     CSVs with provenance under `data/datasheets/`.
   - In `cello.py`: define the wolf by its **coupled peak level** (ZW14 Table II, -25.0 dB re
     1 m/(s N), player-held), solved as `fable_cello_probe.apply` does, not by `WOLF_KG`. Keep
     A0's mass and let `A0_PEAK` become what it becomes. Fit `BRIDGE_KG`, the bridge's resonance
     and Q, and `mass_stat_kg` to the digitized band levels.
   - Add to `tests/strings/test_cello.py`: the bare body's coupled peak within 1 dB of -25.0 dB,
     and |Y|'s band levels at 1-2 and 2-4 kHz within the digitized curves' spread. The existing
     test checks only the peak's frequency, which is how this got through.
   - Then, in this order: `scripts/strings/cello_tuning.py` (the in-situ tuning is the old
     body's), the radiation fit, the wolf report with and without the eliminator, and the force
     window (`fable_cello_probe.py <variant> window` is the pattern). Decide the eliminator and
     `FORCE_Z_POWER` from those. Estimate each run's time from the measured rates first: about
     2.6-3 s per 3 s note on one thread, 91-113 s per 53-note set.

3. **Option B.**
   - The target and the bound are in `fable_cello_source.py`: `free_fit` gives the curve and the
     4.1 dB bound; `<variant>_eq.json` in `cache/strings/cello/fable/` holds the curve.
   - Parametrise in `body.Radiation` (areas are data: the engine and the Rust port are
     untouched). Fit with `cello_tone.py`'s machinery (`radiativity_basis`, `areas`, `_bands`),
     scoring **per note** (the median third-octave distance), not the summed long-term spectrum:
     the summed spectrum is what let the 300-320 Hz hole and the missing 100-125 Hz through.
   - Hold out the Philharmonia's notes (`fable_cello_curve_check.py --phil DIR`; its notes are in
     the zip under the main checkout's `cache/sources/bowed_strings/cello/`, decoded to WAV as
     `<note>_<forte|mezzo-piano>.wav`). Accept at about 5 dB from both real cellos.
   - Check pp and ff with the fitted law before rendering anything for the ear.

4. **After A and B, by ear** (each an A / B at -20 LUFS, invented phrases plus the Bach): the
   rosin's grain x 0.25 against 0.5 and 1; `BOW_PLACE` 0.6 against 1.0. Measure the slurred
   crossing's time to Helmholtz for each (the handoff's 0.19 s against real cellists' 0.04 s).

5. **Option E, the friction's window.** The targets are measured diagrams, so this is
   "replicate, then relax":
   - Lampis et al. 2024 (`lampis_2024_playability_limits_transients_acta.pdf`): a Dominant G
     (T 116.1 N, L 0.7 m, 6.2 g/m, Z 0.849 kg/s, B 3.03e-4 N m^2) on a monochord, Guettler
     diagrams at beta 0.0429, 0.0786, 0.121, 0.164. Digitize the clean-start regions. Build that
     string on a rigid bridge in the model, bow it with constant accelerations over a grid of
     forces, and score each cell by the time to Helmholtz.
   - Galluzzo 2004 (thesis, the Schelleng diagram of the cello D with a rosined rod at 0.05 m/s):
     Helmholtz between 0.00086 / beta^2 and 0.13 / beta N. `fable_cello_probe.py v0 thermal` is
     the pattern for the force ladder; the rod is one contact point about 0.5 mm wide, so run it
     with one point as well as the ribbon. If one point has the measured width and the ribbon
     does not, the ribbon is the fault.
   - The measures: `fable_cello_onsets.py` (the Bach's starts; `--law`, `--conds`) and the
     table in section 5. A fix must raise "within 50 ms" and keep the pitch after, together.
   - Laws are passed to the Rust engine as numbers (`thermal.law_params`), so a law's levels can
     be probed at runtime without touching Rust.

6. **Option G, the second note.** The test and its table are in section 5.
   ```sh
   .venv/Scripts/python.exe scripts/strings/fable_cello_note2.py v2 --conds base   # 73 ms twice a period
   ```
   A condition is a dict in `CONDS` (force, law, `heavy` body modes, torsion, the thermal law's
   numbers, any `player` constant in capitals); add the next probes there. The target: the
   first D's "twice a period" under 40 ms with its pitch within 10 c, the bar's other notes not
   worse. Then the whole Bach (`fable_cello_onsets.py v2 --conds in13 ...`), where the
   stroke starts' own line (`stroke_starts_settled`) tracks option H.

7. **Screens to keep:** the Bach's starts (`fable_cello_onsets.stats`: within 50 ms, never,
   Helmholtz after, cents after), and `fable_cello_ear.measure` (`nhr_*`, `rough_db`, `cents_sd`), the per-note
   balance, the share above 500 Hz on notes under 160 Hz.

8. **Housekeeping.** The study scripts pass `ruff check` and `ruff format --check`.
   `cache/strings/cello/fable/` is git-ignored and can be deleted; everything in it regenerates
   from the commands above. The WAVs and PNGs in `reports/strings/cello/fable/` are git-ignored
   too: they are on disk in this worktree and regenerate from the scripts their README names.

## What was run, and its limits

- **Compute:** about 15-20 minutes in total on one thread: three 53-note mf sets, 27 three-second
  notes, 84 window renders, 64 friction renders, 24 brightness renders. Everything else is analysis of
  cached forces and existing files.
- **One seed, mf, steady parts** for sections 1-4. The nine notes and the windows are seed 7;
  the tone set is mf only (the law in force was fitted on pp / mf / ff). Section 5 measures
  the Bach's starts on two seeds (another ~25 minutes: about 90 takes of 14 s, 32 window renders,
  60 grid phrases, 55 one-bar renders of the second note, one seed); the scale, the
  legato phrase and vibrato were not measured. Iowa's notes are the middle half of each note.
- **Figures read by eye.** The bridge's 4-6 g and the band levels "read off" ZW14 Fig. 6 and
  M16 Fig. 2.13a are from the printed figures, not digitized. The wolf's -25.0 dB is a printed
  table value.
- **v1 and v2 were not tuned by the bow** (`TUNE_BY_BOW` off, since `tuning.json` belongs to the
  default body), so their notes can sit a few cents off. Their wolf notes, pp, ff and phrases
  were not rendered.
- **The curve is fitted to recordings**, so it carries Iowa's microphone place with the cello's
  radiation. The Philharmonia check says most of it is the cello's.
- **The roughness proxy is mine**, not a calibrated model, and I can't hear. The claim that the
  balance is what sounds rough stands or falls on files 4 and 5.
- **The swap files are limited to +-20 dB** per third octave, so the open D's file 4 still lacks
  low partials (3.4 dB from Iowa's balance, not 0).
