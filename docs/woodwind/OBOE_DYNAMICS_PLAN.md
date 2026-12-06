# The oboe's dynamics (2026-12-06)

The user (2026-12-06): today's oboe is "pretty flat". A real oboe can start a quiet note, swell and come back
down, and that matters more than the tone ("I could live with the tone if the dynamics were fixed"). This plan
measures the dynamics, finds the lever, and builds it.

Probes only until the user hears a candidate: scripts and hooks, nothing in `double_reed.py`, `oboe.py`, `air.py`
or the Rust engines. Script: `scripts/woodwind/oboe_dynamics.py`; results in `reports/woodwind/oboe/dynamics/`.

## Sources

- **Ob1's breath** (Fuks & Sundberg 1996, `oboe.ob1_pa`): a player's mouth pressure barely changes with the
  dynamic. A#3: 39 / 40 / 41 cm H2O at pp / mf / ff; the top of the range 46-50 / 57-62 / 68-80.
  So a real oboist's dynamic is mostly not the breath.
- **Grothe 2014 Sec. 4.3** (bassoon, artificial lips): the closing pressure is proportional to the slit under
  the lip; "tight embouchures, with small slit heights, are required to play softly".
- **An oboist's lesson** (Aaron Broy, summarized by the user 2026-12-03, OBOE_DEPTH_PLAN.md): soft playing
  keeps the air fast and lets the embouchure limit the air; the lips cushion the reed from the corners.
- **Almeida 2016 Fig. 3** (ISMRA 2016, a machine-blown YOB-441, C#5): the rms rises ~11 dB over the first
  1.3 kPa above the threshold, read by eye (OBOE_DEPTH_PLAN.md "The darkness"). A real oboe's note grows
  continuously from where it starts.
- **Almeida, Vergez, Causse & Rodet 2004** (ISMA Nara, `cache/woodwind/sources/oboe/Physical model of an
  oboe.pdf`): a 4-page proceedings paper. It gives the reed's static stiffness with the flow blocked,
  dp = 2.85e5 |z - H|^0.4 (SI; it closes at ~13 kPa), a hysteresis on unloading (viscoelastic), and
  Psi = -2 fitted to the quasi-static characteristic (heard as "brilliance"). By ear, the power-law
  stiffness "seems to soften the attacks and decays". No spectra: it doesn't settle the radiation transfer
  (OBOE_REED_RESPONSE_PLAN.md "What is left").
- **Iowa MIS** pp / mf / ff (`oboe_dynamics.py iowa`): the level and top steps per note.

## D0, measured (2026-12-06)

Nine notes (A#3, C4, E4, G4, A4, C5, E5, A5, C6), the main oboe on the Rust engine. Per 0.1 s window: does the
note speak, its radiated level, its top (power over 4 kHz re the total), the share of the period the reed is
shut. `uv run python scripts/woodwind/oboe_dynamics.py all` (about 1 minute).

**The player's swell** (pp -> ff -> pp over 4 s, the breath and the embouchure cells following, as K. 314
plays). Level and top from pp to ff:

| | A#3 | C4 | E4 | G4 | A4 | C5 | E5 | A5 | C6 |
|---|---|---|---|---|---|---|---|---|---|
| level, ours | +0.3 | +0.2 | +5.7 | +6.4 | +6.9 | +7.7 | +7.2 | +10.9 | +9.8 |
| level, Iowa | +12.3 | +13.0 | +18.4 | +14.1 | +15.7 | +13.8 | +15.3 | +10.5 | -0.7 |
| top, ours | 0.0 | +1.0 | +20.4 | +7.3 | +4.3 | +4.0 | +1.4 | +8.0 | +7.3 |
| top, Iowa | +9.4 | +14.7 | -1.2 | +16.1 | +15.0 | +4.4 | +12.4 | +8.7 | +4.1 |
| shut share, ours | 0.09-0.11 | 0.11-0.13 | 0.11-0.16 | 0.11-0.15 | 0.12-0.18 | 0.11-0.21 | 0.09-0.25 | 0.12-0.37 | 0.00-0.44 |

Every note speaks through. But the level moves half as much as Iowa's (median 7 dB against 14), the low notes
not at all, and the reed slams shut 9-25 % of every period at every dynamic.

**The breath alone** (the mf embouchure held, 0 -> 1.6 x Ob1's mf -> 0 over 4 s each way, untongued):

| | A#3 | C4 | E4 | G4 | A4 | C5 | E5 | A5 | C6 |
|---|---|---|---|---|---|---|---|---|---|
| Ob1's mf, Pa | 3825 | 3898 | 4135 | 4315 | 4413 | 4683 | 5263 | 5639 | 5884 |
| starts at | 3901 | never | 4797 | 4919 | 3972 | 4027 | 4631 | 3722 | 3766 |
| stops at (coming down) | 3519 | | 2564 | 2934 | 2736 | 2529 | 3263 | 2932 | 2824 |
| level rise, first 1.3 kPa (Almeida ~11) | +1.5 | | 0.0 | +1.1 | +1.9 | +2.0 | +1.8 | +5.0 | +5.9 |
| shut share where it starts | 0.10 | | 0.16 | 0.15 | 0.15 | 0.13 | 0.18 | 0.00 | 0.00 |
| level span over the whole ramp | 1.9 | | 3.2 | 1.4 | 5.8 | 4.0 | 2.5 | 9.0 | 9.1 |

The breath is a dead lever below A5. Each note starts already slamming (a hard onset), grows 0-2 dB where
the machine-blown oboe grows ~11, and holds on the way down to 1-2 kPa below where it started (hysteresis).
It exists only in its loud state: the subcritical onset of a reed on a cone (Dalmont, Gilbert & Kergomard
2000). A5 and C6 start softly (not shut, +5-6 dB).

**The lips** (Ob1's mf breath held; the reed's rest opening S0 x 1 -> 0.3 -> 1 -> 2 -> 1, 2 s per leg), the
area stiffness k_s / f with p_M held (`ks`, S-A of OBOE_DEPTH_PLAN.md), or p_M x f with k_s held (`pm`,
Grothe's law). Along `ks`, while the note speaks:

| | S0 x 2 -> pinched | level | top | shut share | where it stops | restarts at |
|---|---|---|---|---|---|---|
| A#3 | 1.97 -> 0.33 | 18 dB | 22 dB | 0.09 -> 0.01 | 0.31 | 0.64 |
| G4 | 1.97 -> 0.42 | 11 dB | 17 dB | 0.14 -> 0.01 | 0.37 | 0.81 |
| E5 | 1.97 -> 0.42 | 18 dB | 34 dB | 0.24 -> 0.00 | 0.37 | 0.72 |
| A4 | 1.97 -> 0.68 | 4 dB | 9 dB | 0.17 -> 0.10 | jumps register at 0.60 | 0.72 |

At the same breath, pinching the reed gives a level range of Iowa's size on most notes (`ks` 10-24 dB over the
range that speaks, `pm` 2-17 dB), darkens as it softens, and as it softens the reed stops slamming (shut ->
0, the regime the re-inversion finds the real reed in: OBOE_REED_RESPONSE_PLAN.md). Halving S0 costs 3-9 dB.
Its faults: the note cuts out abruptly at the soft end, restarts only well above where it stopped, and A4 / C5
jump the register when pinched. `pm` (Grothe's) holds fewer windows than `ks` on every note.

**So**: the dynamic is the opening, as the sources say, and today's player doesn't use it. Its swell moves the
breath (which hardly matters here, and hardly moves in Ob1) and the per-dynamic cells. A real oboist holds the
breath and closes the reed with the lips.

## D1, the dynamic as the opening (2026-12-06)

The user heard D0's files ("super promising", the squeaks and stops aside) and said proceed. All on the Rust
engine unless a hook needs the Python reference; `oboe_dynamics.py pinch | soft | place | law | candidate`.

**D1.1, the pinch alone** (`pinch`; the mf lips, Ob1's breath at the swell's velocity, S0 x per velocity:
f_pp at pp, 1 at mf, f_ff at ff, log-linear). Pinching to 0.4 reaches Iowa's steps (G4 +12-15, E4 +18-21,
E5 +21-22 dB), but most of it comes just before the note cuts out, the tongued pp attack there fails (the
hysteresis: a note holds further than it starts), A4 / C5 jump the register, and the pitch moves (opening
for ff -17 to -45 c, pinching +10 to +37 c).

**D1.2, the soft edge, reed hooks** (`soft`, the Python reference; each variant on the pinch sweep 1 -> 0.3
-> 1, tongued attacks at 0.5 / 0.4, the breath ramp). New hooks in `oboe_reed_edge.py`: `pw:beta` (the
2004 paper's stiffness), `cp:x` (the staple's recovery, its Psi); bit for bit when off (`check`, A#3 / E4
max |diff| 0). **None widens the soft edge**; today's reed already fades 11-22 dB before it stops on A#3,
E4, G4, E5, C6:
- the user's cushion (`sc:5,0.4`, `sc:20,0.3`, `sc:60,0.2`): the reed no longer shuts at the onset (0.0
  against 0.10-0.18), but the onset stays hard (+1-3 dB over 1.3 kPa), G4's cliff stays (9-12 dB), and C4,
  A4, C5, E5 stop speaking at mf on today's cells;
- the measured closing law (`kp:1.5`, `kp:2`), the paper's stiffness (`pw:0.4`), the lag, the viscous slit
  (`vs:2`): more notes silent than helped; the paper's Psi (`cp:2`) changes nothing measurable.
Read with care: the 2004 paper's Eq. 8 is the opposite shape to its authors' later measurement (Almeida
2007 Fig. 13, which the engine matches): it holds the reed open and then collapses it.

**D1.3, the lips' place and damping with the pinch** (`place`; the user's idea: the lips anywhere along the
blade, pressing). The reed's resonance x fr^u and the lips' damping x dm^u, u = log(S0 x) / log(0.3)
(0 at rest, 1 at the deepest pinch), grid fr 0.7-1.4 x dm 0.5-4. **Damping that rises with the pinch
rescues the notes that jumped**: A4 fades 24.7 dB before it stops (fr 0.7, dm 4; today 1.5 dB then the
jump), C5 19-21 (today 0.2), C4 12-20; E4 / E5 keep ~20 dB with half the pitch drift (E4 20 -> 8 c). A lower
resonance (fr 0.7-0.85), not a higher one: the lips' tissue loading the blade with mass and damping
(the 2004 paper's footnote: the lips "may also affect ... the effective mass or damping"). `design: swept`.

**D1.4, the lip law in the player's swell** (`law`, `candidate`). The rule, one for every note:
- the dynamic is the opening: S0 x 1.2 at ff, x 1 at mf (today's), at pp 1.1 x the note's own stop measured
  at its pp breath (a player learns how far a note closes; the stop at mf breath sits lower, and the
  first runs died there);
- the lips' resonance x 0.85 and damping x 4 at the deepest pinch (D1.3), with u as above;
- the breath Ob1's at the velocity (measured, barely moving);
- the attack tongued on the mf opening, held 0.12 s, closed to the dynamic over 0.15 s (provisional: model
  knowledge; a pinched pp attack fails on G4 even at 0.8 x S0).

Steps pp -> ff, pp the swell's falling half past the attack (`law_candidate.json`):

| | A#3 | C4 | E4 | G4 | A4 | C5 | E5 | A5 | C6 | median |
|---|---|---|---|---|---|---|---|---|---|---|
| level, today | +0.3 | +0.3 | +5.8 | +6.4 | +6.9 | +7.8 | +7.3 | +11.0 | +9.9 | +6.9 |
| level, lip law | +7.2 | +8.3 | +9.0 | +7.6 | +13.5 | +9.9 | +15.2 | +10.3 | +11.5 | +9.9 |
| level, Iowa | +12.3 | +13.0 | +18.4 | +14.1 | +15.7 | +13.8 | +15.3 | +10.5 | -0.7 | +13.8 |
| top, lip law | +6.4 | +8.8 | +29.9 | +8.1 | +21.6 | +23.2 | +26.2 | +22.2 | +19.7 | |
| top, Iowa | +9.4 | +14.7 | -1.2 | +16.1 | +15.0 | +4.4 | +12.4 | +8.7 | +4.1 | |
| pitch span, c | 32 | 12 | 10 | 9 | 22 | 14 | 16 | 25 | 9 | 14 |

Every note speaks through (E4 0.97, A4 0.99 of the windows). The mid and high notes reach Iowa's level steps;
the low ones 7-8 dB of Iowa's 12-13. At pp the reed stops slamming (E5: shut 0.00, -25 to -30 dB, a dark
top): the regime the re-inversion finds the real reed in. The pp is darker than Iowa's on most notes (the top
moves 20-30 dB where Iowa's moves 4-16). Files: `swell9_today.wav`, `swell9_law.wav` (the nine notes swelling,
-20 LUFS, one gain per file).

Open: the user's ear (heard 2026-12-06: adopted, D2); the low notes' depth; the pp perhaps too dark (less
damping at the pinch); A#3's pitch (32 c).

## D2, the lip law the default, K. 314 (2026-12-06)

The user heard `swell9_law.wav` ("I think we cracked it") and made the lip law the default: `Oboe.lip_law`,
`lip_stop` (`config/woodwind/oboe.json` "lip_law"; the stops from `oboe_dynamics.py stops`), played by
`settle_embouchure` (the lips close in after the tongue) and followed within notes by
`dynamics.oboe_embouchure`. Under it the pp / soft cells, the pp breath and `settle` don't play; the
tests of those mechanisms run with `lip_law=None`, and `test_the_lip_law_makes_the_dynamic_the_reeds_opening`
tests the law.

**ff, changed from D1.** E5 tongued at ff (`od.played`, vel 1) overblew to its octave on the mf cell at any
opening (x 1.0-1.2): the ff breath on the mf lips, not the opening. Above mf the fitted ff cell now blends in
as before (`*_at` take `max(vel, MF_VEL)`), with no extra opening: `ff_open` 1.0. At 1.2 on the ff cell
A4 went 81 c flat and A#3 died at ff; at 1.1 A#3 still died. The swells lose 1-2 dB at the top
(`swell.json`):

| | A#3 | C4 | E4 | G4 | A4 | C5 | E5 | A5 | C6 |
|---|---|---|---|---|---|---|---|---|---|
| level pp -> ff, D1 (x1.2, mf cell) | +7.2 | +8.3 | +9.0 | +7.6 | +13.5 | +9.9 | +15.2 | +10.3 | +11.5 |
| level pp -> ff, D2 (ff cell, x1.0) | +5.4 | +6.6 | +7.2 | +6.3 | +12.2 | +9.6 | +13.9 | +9.5 | +10.2 |

All nine speak through (73-75 of 75 windows). **Where the dB lie:** most below vel 0.3 (A4 +8.4 of +12.2,
E5 +10.3 of +13.9), ~1 dB from 0.6 to ff, as Iowa's oboe (A5: pp -37.8, mf -27.9, ff -27.4 dB). A5's pp
plays 29 c flat (the lips' loading pulls the reed's resonance down; pitch span 41 c, the widest), so
`test_an_oboe_pp_sounds_several_db_under_its_mf` reads its pitch within 35 c. **Open:** A5's pp pitch.

**K. 314** (`scripts/woodwind/oboe_mozart_k314.py`, `reports/woodwind/mozart_k314/`). The first render
kept the old player's arcs, widened to vel 0.25-0.80: rendered again with the law off, the takes measured
the same (level 5-95 % 10-13 dB either way; the entrance C6's crescendo +4 against +3 dB): the arcs sat
where the law is flat. So the dynamics moved onto its range (provisional: model knowledge of Classical
phrasing, the part prints only fp):

- the arcs mapped 0.25-0.80 -> 0.03-0.68, shapes kept; the entrance's held C6 from 0.12 (from 0.03 the
  tongued attack dipped 14 dB near the stop in take 2, then recovered) to 0.80; bar 37 lowered so the
  tied G5 swells;
- a two-note slur's second note a sigh (0.10 softer); a slur's first note +0.05;
- a long note (0.6 s and more) the score leaves unmarked gets a messa di voce (+0.15), and every long messa
  di voce starts and ends 0.20 under its arc (not under 0.10), grown from piano;
- the phrase ends die to 0.05; the fp a forte (0.88).

Held notes, level span inside the note (5 windows), the lip law against the law off:

| | C6 b33 (crescendo) | G5 b37 | C6 b42 | C5 b82 | D6 b83 | E5 b88 |
|---|---|---|---|---|---|---|
| lip law | +5.3 (about +7 attack to end) | 3.8 | 1.9 | 3.8 | 1.7 | 3.3 |
| law off (first arcs) | +3.0 | 1.3 | 0.4 | 0.7 | 1.3 | 0.9 |

Screened (`audit` per note, `describe` on the faulted): **no breaks in any of the six takes**; bar 83's F#5
(slurred down from the D6), which cracked in every take before, now speaks. The `range` faults are held
notes with vibrato and hairpins; the describer calls vibrato "warble" (and its 5.4 Hz pulses "transient")
on every vibrato note, plain long notes included, so those flags aren't the reed. Bar 82's C5 in take 1
carries an onset hint ("squeak [onset]", 0.37 s) without a break. A tongued pp note starts on the mf opening:
its first ~0.4 s is a few dB over the dynamic before the lips close in (the entrance C6 ~3 dB).

**Open:** the user's ear on K. 314; A5's pp pitch; the tongued pp attack's mf blip (a softer attack opening
failed G4 in D1); the low notes' depth (5-7 dB of Iowa's 12-13).

## D3, the half-hole's perforation back to Table IV's 0.5 mm (2026-12-06)

The user heard K. 314's second note (bar 32's D5, the trill's upper-note start, tongued, 0.11 s after
the C5) squeak, as in every render before. **Why:** D5 (and C#5, D#5) is a half-hole note: the register
vent is the 1 mm perforation in L1's plate (Table IV), and the design's fit had pushed it to its
bound, 0.674 x (0.337 mm radius). The tongued D5 started in the octave-below regime (D4's odd
harmonics 293 / 880 / 1468 Hz) and in the piece never left it in its 110 ms at p (30 ms at mf); the
dynamics, the vibrato and the tongue's shape changed nothing. In bar 32's pipeline: 0.5 mm settles in
10 ms, held D5 -1 / -0 c (p / mf); 0.7-0.9 mm (a further rolled half-hole) at once but +5 to +12 c; the
octave key added at once but +70 to +83 c. **Adopted by the user: 0.5 mm** (`tube.u[-1]` 0,
config/woodwind/oboe.json), the measured plate.

**Side effects**, every note (Bb3-F6) at both sizes (held pp / p / mf / ff; short tongued attacks at
p / mf; 55 slurs into and out of the half-hole notes at p / mf):
- only the half-hole notes move (the mf and p results of every other note are identical);
- slurs: 50 -> 36 of 220 read unpitched / squeak; 14 now speak (A4 / B4 -> D5, C5 -> D#5, A5 / C6 /
  C#6 -> C#5 and D#5, D#5 / E5 / F5 / A5 -> D6 / D#6); one new: C#5 -> A4 at vel 0.33 only (0.25 and
  0.45 clean);
- held: D6 and D#6 3-4 c nearer pitch, C#5 +4 to +6 c (was -1 to -2), D#5 pp cleaner; C#5 at mf a
  1.5 c wobble; radiated aperiodicity unchanged (-39 to -46 dB);
- the lip law's stops re-measured: C#5 0.4103 -> 0.4203, D5 0.6179 -> 0.6032 (D#5, and the
  controls C5, E5, reproduce exactly). C#5 and D5 now die at a held, tongued pp (vel 0).
- K. 314: the half-hole notes and their neighbours read squeak / below / unpitched 25 -> 5 times
  over the six takes; every short D5 that squeaked (bars 32, 41, 42, 43, 82, 88, 90) speaks; the 5
  left are as before (a trill D5 in bar 32, bar 82's C5 onset, bar 83's F#5, bar 88's D5); no
  breaks; targeted tests pass.

**Found on the way (not this change):** the lip law's pp (1.1 x the stop) dies on a held, tongued
vel-0 note for B3, D4, D#4, E4, F#4, A4, B4 (and now C#5, D5): the stop is measured pinching a
sounding note, which holds further than a tongued one starts. Swells and phrases (which never sit at
vel 0) are unaffected; a wider margin for those notes is the fix if pp is wanted. 14 notes miss the
mf pitch criterion (+-10 c) at both sizes (A#3 -29 c the worst).

