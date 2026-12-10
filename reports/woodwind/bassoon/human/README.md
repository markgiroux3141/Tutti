# The bassoon beyond the artificial mouth: the human target and the items against it (2026-12-08)

The plan: docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md (H0-H5). Scripts: `scripts/woodwind/bassoon_human.py`
(H0 `target`, H1 `ramp`), `scripts/woodwind/bassoon_human_loop.py` (H2 `player`, H3). Nothing here changes
the bassoon's defaults.

## H0. The human target

`uv run python scripts/woodwind/bassoon_human.py target` (~1 min; `target.json`, `h0_target.txt`). First
register, Bb1-F3 (20 notes). Per note: the sustain's rms level re the same set's ff of the same note; the band
tilt (`bassoon_reed_to_room.band_tilt`: the harmonics' power at 1-1.4 / 2-4 kHz re theirs under 500 Hz) and its
growth pp -> ff; the energy above 1 / 2 kHz re the whole (`bassoon_pp_probe.hf_measures`) against TinySOL's
same note and dynamic. Every segment's pitch checked (the first ten harmonics peak within 60 c of the
nominal over +-250 c): none wrong. Medians [quartiles] over the notes.

| | TinySOL | Iowa | RWC | Philharmonia | **humans** (median of the 4; range) | today's default | the seam (`rig_qs`) |
|---|---|---|---|---|---|---|---|
| player, instrument | Ircam SOL, one player | M. Wharton, Fox 601, anechoic | Heckel | Philharmonia player | | | |
| pp re ff, dB | -17.3 [-18.9, -16.6] | -12.9 [-13.5, -12.3] | -11.1 [-12.6, -9.7] (gain: see below) | -6.5 [-7.3, -5.9] | **-12.0** (-6.5..-17.3) | -5.8 [-7.0, -5.2] | -7.2 [-8.0, -6.1] |
| mf re ff, dB | -8.9 | -2.8 | -2.4 | -0.3 (7 notes) | **-2.6** | -3.3 | -3.9 |
| 1-1.4 kHz growth pp -> ff, dB | +12.2 [+7.6, +15.4] | +13.9 [+11.6, +15.7] | +17.3 [+13.3, +19.1] | +10.3 [+8.3, +13.6] | **+13.1** (+10.3..+17.3) | +2.4 [+1.0, +3.5] | +0.7 [-3.0, +4.9] |
| 2-4 kHz growth pp -> ff, dB | +17.5 | +15.1 | +19.1 | +11.4 | **+16.3** (+11.4..+19.1) | +4.8 | -1.1 |
| pp > 1 kHz re TinySOL's pp, dB | 0 | -7.3 | 0.0 | -0.5 | **-0.3** (-7.3..0) | +9.5 [+8.9, +12.9] | +9.3 [+5.8, +16.1] |
| pp > 2 kHz re TinySOL's pp, dB | 0 | -2.5 | +2.7 | +1.3 | **+0.7** (-2.5..+2.7) | +17.1 | +19.5 |
| ff > 1 kHz re TinySOL's ff, dB | 0 | -4.6 | +2.3 | -4.5 | **-2.3** (-4.6..+2.3) | +2.4 | +2.4 |
| notes whole at pp and ff | 18 | 19 | 20 | 18 | | 9 | 6 |
| the reed pressure's own pp re ff | ? | ? | ? | ? | **unknown** (no source) | -5.4 | -5.7 (35 mm) |

**The target every later item is judged on** (the humans' column): pp **-11 to -17 dB** re ff (Philharmonia's
-6.5 is the narrow end: short sample notes, its ladder compressed: piano -6.5, mezzo-piano -2.5, mezzo-forte
-0.3, forte -1.4); the 1-1.4 kHz band growing **+10 to +17 dB** from pp to ff (every set, every player); the pp
**as dark as TinySOL's within ~5 dB** above 1 and 2 kHz. Our ff is already in the humans' band (+2.4 re
TinySOL, they -4.6..+2.3). **The fault is the pp alone: ours is a quieter ff, as bright as ff.**

### Can the sets' levels be read as a range?

- **TinySOL, Iowa: yes.** Each file's noise floor (its quietest 50 ms) is the same at every dynamic (TinySOL pp
  -69 / mf -67 / ff -64 dBFS, Iowa -70.5 / -68.6 / -71.0): a gain raised at pp would raise the pp floor by as
  much. TinySOL's peaks run -41 to -11 dBFS (not normalized).
- **Philharmonia: yes, probably** (floors -52.9 / -52.7 / -51.4, MP3 at 64 kbit/s). Its narrow range is the
  player's, not the engineer's.
- **RWC: uncertain by ~5 dB.** Its gaps are digital silence (a gate), so there is no floor. The gate's edges:
  P and M notes end at -64.7 / -65.0 dBFS, F notes at -59.6 (starts -54.3 / -54.9 / -48.2). A fixed gate with
  F raised ~5 dB would make the real pp re ff ~-6; a gate relative to the note leaves -11. The growth of the
  bands doesn't depend on the gain.

### The human's internal range (the reed's own pp - ff)

**No source gives it.** Read for it:

- **Fuks & Sundberg 1996 / 1999** recorded the SPL at 1 m (Ono Sokki LA-210) but tabulate only mouth
  pressures; the SPL served to check that tasks matched ("inspecting the SPL values revealed that the sustained
  tones were played louder", the saxophone). Bn1's breath pp -> ff is x 1.9 at Bb1 (1.3 -> 2.5 kPa) and x 1.7 at
  F3 (2.2 -> 3.7 kPa): **the human makes 11-17 dB radiated from the same x 1.7-1.9 in breath on which our reed
  makes 6-7.** The crescendo-diminuendo (Figs. 29, 31): the onset pressure equals the sustained pp's, the peak
  the mf / f's, the termination below the onset, by more as the pitch rises. Arpeggio pp and mp pressures are
  alike, "loudness control is mainly realized with other factors than pressure, such as the embouchure" (the
  oboe, the same for the bassoon).
- **Fuks 1998** (thesis conclusions, Paper II): players raise the pressure and loosen the embouchure together to
  play louder; **at a constant embouchure, more pressure gives a softer tone.** Qualitative.
- **Ishibashi & Idogawa 1985** (p. 755, read from the page images): their artificial mouth's loud / soft
  changed the **bocal-entrance pressure by only 3-5 dB** (held within +2 Hz of the pitch); rest openings 1.1-1.2
  mm loud, 0.8 mm soft; the mouth's own pressure level 14-23 dB under the bocal's. Their human-blown reed
  (Sec. 4, Fig. 11) is mf only, and closes once a cycle on the low notes as the rig's. A rig, again: their 3-5
  dB sits beside our reed's 5.4-5.7.

So every internal number we have is a rig's (Grothe's reed pressure 7-12 dB over his 2.3 x breath, all
beating; Ishibashi's 3-5 dB), and every human number is radiated.

## H1. Playing on the hysteresis: negative

`uv run python scripts/woodwind/bassoon_human.py ramp --lips mf pp --fall-s 4 --end-frac 0.25` (24 min on 14
cores; `h1_ramps.json`, `h1_report.txt`). The seam (`bassoon_shell_onset.SEAM`), b3's tongued attack at Bn1's mf
breath, held 0.6 s, then the breath falling linearly to 0.25 x over 4 s; the lip held at the note's mf or pp
force (Grothe's in-tune mean / max). Per 0.25 s window: regime, level, shut share, the opening's minimum.

- **The fold is abrupt.** Every note that holds dies inside one window: the reed pressure's rms falls from
  ~1.5 x pm to ~0.2 x and the next window is silent. The quiet, non-beating windows the first count found (A#1
  -22..-38 dB re ff, E2 -33..-37, F3 -22, the opening's minimum 0.5-0.8 x S0) are the note dying, not a state:
  the report drops the last window before the break.
- **The held branch is the beating one to the end**, and barely quieter than at the start:

| lip | notes held | quietest held re the seam's ff | > 1 kHz re TinySOL's pp | 1-1.4 kHz re TinySOL's pp | opening's min (x S0) | the fold |
|---|---|---|---|---|---|---|
| mf | 13 / 20 | **-5.3 dB** | +10.5 | +13.4 | 0.00-0.02 | 0.62 x the mf breath (1.1-2.2 kPa) |
| pp | 9 / 20 | **-9.3 dB** | +10.1 | +14.1 | 0.01-0.06 | 0.48 x (0.9-2.2 kPa) |
| target (H0) | | -11..-17 | ~0 (+-5) | ~0 | (not beating) | |

- Over the diminuendo the level falls 2-5 dB (A#1 -19 -> -23 dB, E2 -12.6 -> -15, D#2 -15 -> -18 at the mf lip)
  while the breath halves. The fold sits at or under Fuks's pp breath (Bn1 1.3-2.2 kPa), so a player starting
  tongued and tapering can't go lower without the note dying.
- G2-C3 (and B1, C2, D2 at the pp lip) never hold the note: started at the mf breath they sound the octave or
  twelfth (the seam's register / tuning fault, deep_reed README: refit before anything is heard).

**So on the seam the pp is not a player's technique on the hysteresis**: the quietest held state is 2-8 dB too
loud and 10-14 dB too bright, and it still beats. (Today's reed, b3/README.md: the same, -8.4 dB.)

## H2. The player as a closed loop: negative

`scripts/woodwind/bassoon_human_loop.py player` (`h2_player.json`, `h2_*.txt`). The player (`Player`) hears the
level (the radiated pressure, latency 0.12 s) or feels it (the reed's vibration in the lips: the mouthpiece
pressure's AC, latency 0.04 s), integrated over 0.05 s, and moves only the breath, through a 5 Hz muscle
bandwidth, within 0.7 x Bn1's pp to Bn1's ff. A PI law (30 Pa/dB, 150 Pa/dB/s, the error clipped at +-6 dB).
Its numbers are tagged in the module (latencies: provisional, the voice's compensating responses to shifted
feedback, Burnett et al. 1998, Bauer et al. 2006; perioral reflexes; the breath's bandwidth from Fuks 1998's
vibrato). Target: -14 dB re the note's own ff, as sensed. Notes A#1, D2, E2, F#2, D3, F3.

- **From above** (b3's tongued attack at the mf breath, the player from 0.3 s): the beating branch doesn't
  answer the breath. E2: the breath 2.5 -> 1.13 kPa (the floor), the level down 2 dB, the target never reached
  (as H1: the fold lies under the human breath).
- **From below** (a breath start, the player from the first sample): every low note grows from silence straight
  into the beating state; the player then drives the breath to the floor and the note stays there (the
  hysteresis), at -8 to -11 dB re ff, beating. Ear and lip alike.
- **Why** (`growth`, `h2_growth.txt`: a breath start to a fixed breath, no player): the breath-start threshold
  is 1.4-1.7 kPa (E2 1.4-1.7, F#2 1.2-1.4, D3 1.2-1.4) where the tongued one is ~1.0: a wide hysteresis
  window, the unstable small cycle inside it. The growth from 50 to 10 dB under the final level runs **214-1481
  dB/s (e-folding 6-41 ms)** and ends in the beating state every time (-5.5..-10.7 dB re ff, the opening's
  minimum 0.01-0.03). A loop late by 40 ms (the lips) to 120 ms (the ear) sees 1-20 e-folds before it acts;
  holding an unstable state needs latency x growth well under 1. Not a matter of gains, nor of the actuator: a
  lip loop has the same latency against the same growth (so the lip loop was not built).

**So no human-paced loop holds the seam's small cycle.** Kept, unexplained: D3 and F3 breath-started near 0.7
x Bn1's pp sit at -10.8 / -7.2 dB re ff, **as dark as TinySOL's pp** (> 1 kHz +2.5 / +0.6 dB), the opening
nearly shutting (0.03-0.04 x S0) but not shut, wobble 0.04-0.06 dB: the upper first register has a gentler
regime at a low breath that the tongued pp (at Bn1's pp breath) skips.

## H3. The breath as a real source: negative

`scripts/woodwind/bassoon_human_loop.py tract` (`h3_tract.json`, `h3_g5.txt`, `h3_onset.txt`). The mouth is no
longer the rig's ideal pressure but a player's: lungs, a glottis (a Bernoulli orifice, solved implicitly) and a
170 mm, 100 ml vocal tract (Wolfe et al., SMAC; a staggered duct with yielding walls, a mass-spring-damper per
node). Its input impedance at a 5 mm^2 glottis: **2.1 MPa s m^-3 at 219 Hz, 3.6 at 1028 Hz** (Chen, Smith &
Wolfe 2011, saxophonists playing: 2.5 at 240 Hz, 6.0 at 1020 Hz; "expert wind players ... glottis almost
closed"). No bassoonist's or oboist's tract was found measured. The lungs supply the target (b3's breath for
the note and dynamic) plus the glottis's drop for the reed's mean flow (at the breath's 5 Hz bandwidth), and
an integrator trims the mouth's mean onto it (2 Hz).

- **The walls' DC compliance had to go (provisional).** Wolfe's 20 Hz minimum makes the tissue 100 x the
  air's compliance: 140 ml at 2 kPa, more than the tract holds, a ~0.5 s pole with the glottis, and the first
  run's lungs wound up (negative pressures: that run was discarded). The walls are now a player's tensed ones
  (the minimum at 80 Hz, ~9 ml at 2 kPa), held by the muscles against the breath's target; the 200 Hz maximum
  is kept. The mouth's mean settles within ~0.35 s (`test_tract_holds_the_breath_target`); in the notes it sits
  within 1 % of the target and the lungs at 1.6-4.2 kPa (Fuks's players: up to 8.8).
- **The onset is still inverse at every glottis.** The breath swept 0.9-1.8 kPa on A#1 E2 G2 C3 D3 F3 at the
  note's pp lip, glottis 0 (the rig) / 5 / 15 / 50 mm^2: every run is either silent (the reed open, 0.66-0.81 x
  S0) or a full cycle (the reed pressure's rms 0.7-1.6 x pm, the opening's minimum 0.00-0.08 x S0). No small
  cycle anywhere. The threshold moves by at most one step (A#1 1.1 -> 1.2-1.4 kPa); the levels and brightness on
  the beating branch are the rig's within ~1 dB.
- **The 20 notes at 5 mm^2 (pp / mf / ff), against the rig's seam:**

| | whole pp / mf / ff | pp re ff | 1-1.4 kHz growth | pp > 1 kHz re TinySOL | target (H0) |
|---|---|---|---|---|---|
| the seam, the rig's mouth (`rig_qs`) | (pp and ff: 6) | -7.2 dB | +0.7 | +9.3 | |
| the seam with the tract (glottis 5 mm^2) | 10 / 11 / 12 (pp and ff: 7) | **-5.8 dB** | **-3.3** | **+12.5** | -11..-17, +10..+17, ~0 |

  The tract shuffles which notes hold (its ~2 MPa wall peak at ~220 Hz is as strong as the bore's low peaks)
  and moves nothing H0 measures. Three tongued attacks (A#1 mf, C2 mf and ff, D#2 mf) stay silent: the mouth
  pressure now rises over ~50 ms instead of the rig's step, and the reed stays on its static branch, stable
  inside the hysteresis window (H2's breath-start thresholds). C2 ff then drives the lungs to 9.1 kPa (the
  glottis passing the open reed's steady flow), past a human's.

**So the player's source doesn't make the pp.** The mouth is a few MPa s m^-3 behind the reed, the bore tens:
the reed still sees an almost ideal pressure, and the onset stays the reed's own. The tract stays a switch
(`--glottis-mm2`, 0 = the rig) for H5's phrases.

## H4. Cane and a player's reed: negative

`bassoon_human_loop.py tract --reed <name> --glottis-mm2 0 --pm-kpa 1.0 1.2 1.4 1.8` (A#1 E2 G2 D3 F3 at the
note's pp lip; `h4_onset_*.txt`, `h3_tract.json` tags `onset_<reed>`) and `h4-rig` (the rig's V1 / V3 / V4,
`h4_rig.txt`, `h4_rig.json`). The reeds (`REEDS`; switches in `bassoon_shell_play.build`: `eta`, `reeds`,
`rho`, defaults today's):

- **The loss (eta x 2, x 4).** Grand et al. 1997 and Dalmont, Gilbert & Kergomard 2000 / 2005: the onset's
  direction depends on the losses and the flow law's curvature. Wet cane's own loss (Obataya 1999: tan delta_L
  0.0084, air-dried 0.0148) is ~1/25 of the reed's measured 0.23 (Grothe's bare reed, Qr 4.3), and its
  modulus rises ~1.5 % a decade of rate (Kramers-Kronig at that tan delta): ~6 % over the reed's four decades,
  against the 3 x the two-rate reed needed (reed_lab). So the loss is swept far past cane's: at 2 x and 4 x
  every note still goes from silent to the full cycle (the reed pressure's rms 1.0-1.6 x pm, the opening's
  minimum 0.00-0.06 x S0); the thresholds rise by up to one step. **No loss turns the onset direct.**
- **Cane** (`cane`: Obataya's wet E_L 5.82 GPa and density 1078 kg m^-3, the thickness scaled to keep the
  fitted bending stiffness E t^3). Thinner and lighter, it is stiffer where the shell stretches (E t, x 2.3):
  against Grothe's plastic reed it closes at 20-27 % higher pressures (V1 pM 4.9-13.0 kPa, his 4.1-10.4), its
  lip forces 15-30 % higher (V3), the lipped resonance 30-40 % higher (V4 1.9-2.6 kHz, his 1.4-1.8; the bare
  mode 1723 Hz, his 1306), and its lip-force fall dF/dp 64-78 mm^2, **inside** his Fig. 4.21's 60-100 where the
  seam's is 43-59. All legitimate for cane, none tested against a cane rig (none found). On the tube the
  thresholds rise (A#1, E2, F3 to ~1.8 kPa), the onset inverse. **Cane as measured** (`cane_true`: Ewell's
  thicknesses unscaled at E_L 5.82) is 2.4 x the fitted reed's bending stiffness and needs 7.9-13 N of lip
  for the seam's slit (Grothe's players: 3.2-5.2 N): a scraped blade's effective modulus is lower than the
  strips Obataya measured. Not played.
- **A player's reed** (`ewell35/43/44/46`: one of Ewell & Williams's eight measured reeds in place of their
  mean, with Ewell's own pp verdicts). At the mean reed's lip forces they spread as their thicknesses say (the
  rig's F(0.25 mm) 0.56-1.07 N, the seam 0.94): #44 (Sharrow, "wonderful pianissimo control", the softest) is
  pressed to 0.15-0.20 x S0 and mostly silent or on the twelfth; #46 (Weisberg, "thin corners", tip 0.085 mm)
  goes chaotic (the opening flapping to 3.5-4.6 x S0, broadband). With the embouchure set to each reed
  (`<reed>/h`: the lip force giving the seam's rest slit, #44 1.9-3.3 N ... #43 3.6-6.1 N), **every reed is
  inverse at every note**, within ~2 dB of the seam's level and as bright (> 1 kHz +12..+20 dB re TinySOL's pp
  on the low notes); #46 stays register-unstable. Ewell's best pp reed plays like the mean.

**So the pp isn't in the material or the scrape either.** Over H1-H4 the onset was inverse at every breath
path, source, loss, stiffness, mass and profile tried; the quietest held state stays 2-8 dB too loud and ~10
dB too bright, beating.

## Where H1-H4 leave the pp (for the user's call)

H5 ("whatever holds the pp: the whole range and the swell") has nothing to build on: no item held a pp, so
nothing is rendered and no default is proposed. What the items rule out and what is left:

- **Ruled out** (each against H0, on the seam): the hysteresis (H1), a human-paced loop on breath or lip
  (H2: latency x growth 1-20 e-folds), the player's source (H3), the reed's loss, material, mass, stiffness and
  scrape (H4).
- ~~Untried, sourced~~ **Tried later the same day (LEDGER B-113, `film_rows`, ../film/; OPEN C4): at real
  viscosity the reed stops shutting but the onset still jumps and the low notes stay +11..+18 dB too bright;
  x10-1000 went NaN (the film's load is applied one step late), never a valid test.** As first written:
  **the slit's own flow at pp openings.** The shell's slit is Bernoulli's alone (with the
  lateral gaps' area). Grothe 2014 pp. 72-81: below ~0.3 mm the vena contracta vanishes and Poiseuille fits his
  measured flow; the deep-reed plan's D-items (a Reynolds film over the tip) were never built. The theory puts
  the onset's direction in the flow law's curvature near closure, which is where a viscous gap changes it. On the
  lumped reed the viscous slit (reed_lab `vs1`) played the best pp so far (never shut, > 2 kHz within 4 dB of
  TinySOL) but by holding the blades open with a share of the drop that Grothe's static flow contradicts; on
  the shell the gap's film would act through its pressure on the inner faces, resolved, with no share to set.
- **Or the target itself:** every reed number we match is an artificial mouth's; the human pp may not be one
  state of this reed at all (a different reed, adjusted for pp, as Ewell's notes imply players choose reeds
  for it). That would need a measured human pp (a pressure in a player's reed at pp), which H0 found no
  source for.

## After the crackle's fix (2026-12-09, LEDGER B-171; `pp_recheck_sub2.txt`, `.json`)

The deep reed's crackle was its contact unresolved at the tube's step (B-169); the reed now steps twice per
tube step. Every run above carried it, so H0's seam rows and B-072's onset sweep were rerun with the same
commands on the converged reed (`rig_qs_sub2`, `player_qs_sub2`, onset `rig_sub2`):

| | pp re ff | 1-1.4k growth | 2-4k growth | pp > 1k re TinySOL | pp > 2k re TinySOL | whole pp |
|---|---|---|---|---|---|---|
| humans (H0) | -12.0 (-6.5..-17.3) | +13.1 | +16.3 | -0.3 | +0.7 | 18-20 |
| seam, rig lip, before | -7.2 | +0.7 | -1.1 | +9.3 | +19.5 | 9 |
| seam, rig lip, substepped | -6.5 | +4.0 | +3.9 | +9.7 | +17.9 | 15 |
| seam, player's lips, substepped | -6.9 (before -6.8) | +3.6 | +2.8 | +10.2 | +17.0 | 12 (before 10) |

**Nothing about the pp moved.** More notes are whole (state flips; where a note kept its state its level held
within ~0.5 dB), the bands' growth gained ~3-4 dB, still a third of the humans'. The onset is still inverse at
A#1 / E2 / G2 / C3: silence, then pr_rms / pm 1.0-1.7 within one 0.2 kPa step. The pp never shuts, so the
contact's numerics never touched it. H1-H4 stand, and so does the section above (with its film item, since
tried: B-113).
