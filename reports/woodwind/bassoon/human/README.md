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
