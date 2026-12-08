# The reed lab's cheap checks (docs/woodwind/REED_LAB_HANDOFF.md Step 1, 2026-12-07)

**Result: no cheap lever. The bassoon can't hold a nearly-shut operating point (it beats there, or with
the slit it loses the register, as the oboe's E4-A5 did); the one variant that played a quiet, dark,
never-shut pp (the viscous slit at today's operating point) does it by a mechanism Grothe's static
measurement of our own reed contradicts; the lowered lipped resonance changes nothing; and on the oboe
the listening player doesn't hold the register at the nearly-shut point.** What the static data do show
is a flow that doesn't stop where the visible slit shuts (side gaps), a target for the reed lab.

**Later the same day** (the design, "The design's checks" below): a reed that is stiffer for fast motion
than for slow, its static law unchanged, does hold the register nearly shut. Step 1's "no cheap lever" stands
for one-number changes only.

`scripts/woodwind/bassoon_reed_lab.py` (`slit`, `lip`, `flow`, `summary`) -> `slit.json`, `lip.json`,
`flow.json`; `scripts/woodwind/oboe_shut_player.py` -> `reports/woodwind/oboe/reed_response/shut_player.json`.
All 60 notes (Bb1-F3 x pp / mf / ff, `bassoon_b3.play`: Bn1's breath, Grothe's paired lips, the volume
lump, tongued). New in `bassoon_reed.BassoonReed`: `slit_l_m` (0, off: bit for bit today's), `slit_share`,
`slit_w_m`, `operating_point()` (tests/woodwind/test_bassoon_reed.py `test_slit_operating_point`).

## Step 1 (a): the viscous slit and a nearly-shut operating point

The slit: Poiseuille's drop 12 mu l w^2 q / S^3 in series with Bernoulli, w 14 mm (Grothe's tip), l
provisional; the blades feel `slit_share` of it (0.5, the oboe's `vs`). 'nsX': pM per note and dynamic
so the static opening at that dynamic's breath is X x today's S0, the compliance kept (the oboe's
`--mean`). Today's static openings: 0.40-0.75 S0. Medians over the whole notes; TinySOL per note.

| variant | whole / 60 | pp shut (of the cycle) | pp re main's ff (TinySOL -17) | pp > 1 / > 2 kHz re TinySOL | mf shut | low notes abs c |
|---|---|---|---|---|---|---|
| today | 44 | 0.13 | -6.9 | +15.0 / +20.2 | 0.14 | 12.9 |
| ns 0.2 / 0.3 / 0.45 | 21 / 32 / 37 | 0.24 / 0.20 / 0.17 | -9.7 / -8.0 / -7.4 | +14.2..+16.0 / +16.2..+17.4 | 0.18-0.24 | 18 |
| slit 0.5 mm | 48 | 0.00 | -9.1 | | 0.00 | 12.9 |
| **slit 1 mm (`vs1`)** | **50** | **0.00** | **-10.1** | **+8.2 / +3.8** | **0.00** | **12.0** |
| slit 2 mm | 43 | 0.00 | -11.6 (8 whole at pp) | | 0.00 | 12.1 |
| slit 4 mm | 35 | 0.00 | -27 (2 whole at pp) | | 0.00 | 11.8 |
| slit 1 mm, share 0 / 1 | 26 / 42 | - / 0.11 | - / -6.9 | | 0.00 / 0.11 | 8.3 / 12.1 |
| ns 0.2 + slit 1 mm | 19 | 0.00 | -18.2 | -6.8 / -8.8 | 0.05 | 33.7 |
| ns 0.3 + slit 1 mm | 29 | 0.00 | -14.4 | -2.8 / -2.0 | 0.04 | 24.1 |
| ns 0.45 + slit 1 mm | 42 | 0.00 | -12.5 | +4.9 / +4.2 | 0.00 | 21.2 |

- **The nearly-shut point alone doesn't help**: the reed still beats (shut 17-24 %), no darker, and the
  register goes (21-37 whole notes). With the slit it reaches a real pp (level and > 1 / 2 kHz on TinySOL's,
  never shut) but the register goes again (19-42 whole notes, the low notes 21-34 c off). The bassoon's
  answer to the handoff's question: it **can't hold** the state, as the oboe couldn't.
- **`vs1` at today's operating point** played the best pp so far: never shut at pp and mf, 3 dB quieter, the
  energy above 2 kHz within 4 dB of TinySOL (today +20), 1-1.4 kHz growing 9 dB from pp to ff (today 2.5,
  TinySOL ~13), G2-A#2 rescued at mf / ff (G2 -74 -> -10 c at mf). Some pp notes fade or go to the octave
  (B1, B2, C3, C#3, D3).
- **Its mechanism is the share**: with the blades feeling the whole viscous drop (share 1) everything is
  today's (shut 0.11, -6.9 dB); with none of it the pp doesn't speak. The slit works by holding the blades
  open as they near closure, a force growing as 1 / S^3.

## The static check against Grothe's own reed (`flow`)

Grothe 2014 Fig. 4.16 (a) (his bare reed's measured flow under a steady drop) digitized from the thesis'
vectors (`digitize_grothe_2014.py` -> `data/datasheets/grothe_2014_fig4_16_flow.csv`, 26 points; y's zero
from his S = 0 crosses above 9.9 kPa). Against his own fit (Fig. 4.15: S_inf 6.90 mm^2, pM 8.66 kPa,
kappa 1.48, alpha 1.016):

| model | rms error > 4 kPa (ml/s) | model / measured at 6.8 / 7.7 / 8.7 / 10.3 kPa | area at 7.7 kPa / his law |
|---|---|---|---|
| Bernoulli (today) | 15.5 | 0.86 / 0.53 / 0 / 0 | 1.00 |
| + a linear leak (his p. 81), fitted above pM | 9.0 | 0.96 / 0.71 / 0.65 / 1.56 | 1.00 |
| slit 1 mm, share 0.5 (`vs1`) | 24.2 | 1.38 / 1.75 / 0 / 0 | **4.22** |
| slit 1 mm, share 1 | 30.2 | 0.48 / 0.06 / 0 / 0 | 1.00 |
| every slit (0.5-4 mm x share 0 / 0.5 / 1) | 18.5-77.7 | | 1.00-8.52 |

- **Every slit fits the measured flow worse than Bernoulli.** `vs1` holds the reed 4.2 x more open near
  closure than his measured area (1.10 against 0.26 mm^2; his points sit on the law within ~0.1 mm^2), and
  the share that keeps the area right starves the flow. **`vs1` is not a candidate** (not adopted, left off).
- **What the measurement does show** (his p. 81: "lateral gaps at the sides of the reed blades, which are
  not detectable in the front view"): the flow doesn't stop where the visible slit shuts. Below ~5 kPa the
  flow is ~3 % under Bernoulli; near closure it exceeds it by an area of up to ~0.2 mm^2 (0.03 S_inf, at
  7.7-8.8 kPa), and ~0.06 mm^2 still passes at 1.2 pM, where the reed looks shut. The excess grows as the
  centre closes and then closes slowly itself: a second, stiffer opening, not a fixed leak (a constant side
  area fits nothing). The fall from saturation to closure is ~15 % gentler than Bernoulli's (-50 against -58
  ml/s per kPa at 5.8-7.7 kPa). Small: the oboe's leak of 0.01-0.05 S0 did nothing there
  (reports/woodwind/oboe_leak/), and the oboe's squeeze film reshaped the area, not the flow
  (reports/woodwind/oboe_edge/). But it is measured, and the reed lab's blades should reproduce it.

## Step 1 (b): the lipped resonance lowered (`lip`)

| variant | whole / 60 | low abs c | pp shut | pp re ff | pp > 1 / > 2 kHz re TinySOL | 1-1.4 kHz pp -> ff |
|---|---|---|---|---|---|---|
| today (Fig. 4: ~1.8 kHz) | 44 | 12.9 | 0.13 | -6.9 | +15.0 / +20.2 | 2.5 |
| 1.4 kHz, Q kept | 45 | 14.7 | 0.13 | -7.0 | +14.6 / +19.8 | 2.3 |
| 1.1 kHz, Q kept | 40 | 15.1 | 0.13 | -7.0 | +13.8 / +19.2 | 2.2 |

**Nothing moves** (<= 1.3 dB anywhere); 1.1 kHz costs 4 whole notes. The crow's placement of a human lipped
reed's resonance (../crow/) is not the pp's lever.

## Side probe: the oboe's listening player at the nearly-shut point

E4, G4, A4, C5, E5, A5 at mf, 2 seeds; the oboe's hooked reference (`oboe_reed_edge`); 'm0.15' R2's
nearly-shut point, 'm0.3vs1' the corrected one (the slit, never shut). 'human': the muscles' wander and
tremor (`feedback.humanize`); 'player': plus `feedback.Player` (pitch hold and rescue).

| point | open | human | player | player: rescues / bite / heard its note |
|---|---|---|---|---|
| today | 12 / 12 (h1 +10.8 over Iowa) | 12 / 12 | 12 / 12 | 0 / -0.05 / 100 % |
| m0.15 (mean 0.11 S0, shut 46 %) | 0 / 12 | 0 / 12 | 2 / 12 (A5 only) | 3 / -0.11 / 0 % |
| m0.3vs1 (mean 0.22, shut 0 %) | 0 / 12 | 0 / 12 | 4 / 12 (G4, A5) | 3 / -0.11 / 0 % |

The player rescues three times a note and never hears its note: E4, A4, C5, E5 stay in the twelfth or the
octave at every seed. Its rescue opens the reed ~10 %, which isn't enough, and opening it far enough is
leaving the nearly-shut point. A player's correction doesn't hold the state; the open loop's loss of the
register is not a lack of feedback.

## The design's checks (2026-12-07, later; docs/fable/REED_LAB_DESIGN.md section 0)

**Result: a cheap lever after all. A reed that keeps Grothe's static law but is 3-5 x stiffer for fast motion
than for slow, changing over at ~0.5 ms (the two-rate reed: a relaxing branch beside the spring), holds the
register at a nearly-shut point.** Not adopted, not in `bassoon_reed.py`: `scripts/woodwind/
bassoon_reed_dyn.py` patches a copy of `simulate` (`check`: bit for bit with the changes off) and writes
`dyn_map.json`, `dyn_two.json`, `dyn_strip.json`. The commands and the full tables are in the design.

| reed (20 notes unless said) | whole pp / mf / ff | pp shut | pp re main's ff (TinySOL -17.3) | pp > 1 / > 2 kHz re TinySOL |
|---|---|---|---|---|
| today | 15 / 15 / 14 | 0.13 | -6.9 | +15.0 / +20.2 |
| two-rate a 4, tau 0.5 ms, opening 0.2 | 14 / 17 / 16 | 0.10 | -18.9 | -8.2 / -1.6 |
| **two-rate a 4, tau 0.5 ms, opening 0.15** | **19 / 17 / 13** | 0.15 | **-17.8** | **+2.1** / +7.1 |
| two-rate a 4, tau 0.5 ms, opening 0.12 | 15 / 13 / 11 | 0.18 | -19.2 | +1.4 / +7.1 |
| a 4 at tau 50 / 2 / 1 ms; a 6, 8 (6 notes) | silent | | | |
| a 4 at tau 0.15 / 0.25 ms; a 2 at opening 0.15 (6 notes) | 1-2 of 6 (octave) | | | |
| the mass on the height alone (`h1`, 6 notes) | 5 / 5 / 5 of 6 | 0.15 | -7.2 | +11.9 / +22.0 |
| **`h1` + a 2, tau 0.5 ms, opening 0.2** | **20** / 17 / 12 | 0.14 | **-16.2** | **-0.3 / +0.2** |
| `h1` + a 2, tau 0.5 ms, opening 0.25 | 18 / 18 / 16 | 0.11 | -15.7 | -1.0 / +1.3 |
| `h1` + a 2, tau 0.5 ms, opening 0.3 | 13 / 15 / 16 | 0.00 (7 notes never shut) | -16.2 | -10.4 / -28.9 |
| `h1` + a 1, tau 0.5 ms, opening 0.45 | 18 / 18 / 14 (ff -2.8 dB) | 0.11 | -10.1 | +5.4 / +9.1 |

With pp at opening 0.2, mf at 0.25 and ff at a 1 and 0.45: 52 of 60 whole notes (today 44) and 13.4 dB from
pp to ff (TinySOL 17.3, today 6.9). "Whole" accepts up to 150 c: within 50 c the best pp setting has 15 of
20 (today 12); A2 and C#3-E3 are 76-150 c flat at every setting, and the volume lump is not retuned.

- **The map** (`map`): a plain reed has a quiet, dark pp at gamma_m ~0.35 and zeta 0.3-0.6 x today's (E2:
  -16.2 dB, > 1 kHz -0.6 dB re TinySOL), in a narrow window (at most 4 of 6 notes) that static lips can't
  reach: closing the lips raises gamma_m and lowers zeta only as the root of the slit's height.
- **The two-rate reed** (`two`): the relaxation must sit in the band (soft for the fundamental, stiff for
  the harmonics). Still shuts 10-21 %; its own ff 7 dB under main's; C#3-E3 60-190 c flat at some settings;
  a and tau are swept, not sourced. Sourced lips (Gazengel 2007 with Grothe's slit stiffness, `lips`) put a
  lip-held blade's changeover at 0.3-1.0 ms.
- **The mass on the height** (`h1`; Grothe's Fig. 4.12: the slit closes from its corners, S ~ h^1.5): nothing
  alone; with it the two-rate reed works at a 2 and holds every pp note.
- **The strip** (`strip`): a flat strip across the tip closes centre-first with kappa 1.00, against Grothe's
  measured 1.48 and converging contact points: the blade's arch is needed (a shell, not beams).
- **The oboe** (`oboe_reed_response.py`, `reports/woodwind/oboe/reed_response/two_rate.json`): `ve:1,2,0.1`
  holds 3-4 of 6 notes at the nearly-shut points (today's reed 0-1) but the fundamental's excess and the
  missing formant get worse; a 4 and 8 mostly silent. Inconclusive, leaning negative.

### The lip as a body (the design's 0.7-0.8b; the user's copies of Avanzini & van Walstijn 2004 and van Walstijn & Avanzini 2007)

`scripts/woodwind/reed_lip_bar.py` (~70 s) -> `lip_bar.json`: their clarinet reed (a clamped bar on a curved
lay, Table I and Eqs. 18-19) replicated, then given Gazengel 2007's lips as bodies.

- **The replica**: bare modes 1411 / 3416 / 6971 Hz (theirs 1405-1408 for the first); the stiffness per area
  against pressure 0.74 / 0.75 / 0.78 / 1.00 / 1.29 / 2.02 e7 N/m^3 at 0.5 / 1 / 1.5 / 3 / 5 / 8 kPa (their
  Fig. 3: 0.75 / 0.75 / 0.75 / ~1.0 / ~1.3 / ~2.1); the small-signal resonance 1850 Hz (1890-1910), its
  width 30 % low. The lip is set for their rest opening (0.4 mm): at the printed lip position ours rests at
  0.647 mm, so that datum is not ours.
- **Their papers' answer to the handoff's question**: a one-mass reed with the distributed reed's static
  stiffness law reproduces the distributed reed. Ours is already that kind of reed, so distribution alone is
  not the lever.
- **The lips** (tip motion re each lip's own static, 400-1000 Hz): their massless balloon lip +0.4..+2.9 dB
  (no hold); a relaxed human lip -3.0..-10.7 dB (1.4-3.4 x stiffer fast than slow); a medium one -0.8..-3.6
  dB with a 10-25 degree lag; a firm one nothing; glycerin lips ring (+4..+11 dB, then -20). With the human
  lip's mass removed the hold goes (<= 1.7 dB); with its damping removed it stays and rings. **The lip's
  mass holds the blade.** The limit on this reed (the blade pinned at the lip) is 3.6 x.

On the bassoon's tube the slow branch as a damped mass (`l<Hz>_q<Q>`, with `h1` and a 2; `dyn_two.json`):

| lip (20 notes, opening 0.2) | whole pp / mf / ff (within 50 c) | pp shut | re main's ff, pp / mf / ff | pp > 1 / > 2 kHz re TinySOL |
|---|---|---|---|---|
| first-order, 0.5 ms (above) | 20 (15) / 17 (13) / 12 (8) | 0.14 | -16.2 / -10.6 / -6.2 | -0.3 / +0.2 |
| **500 Hz, Q 0.5 (human-like)** | 17 (13) / 18 (12) / 16 (10) | **0.02** (8 notes never) | -18.8 / -12.1 / -7.4 | -18.7 / -20.9 |
| 300 Hz, Q 1 | 17 (12) / 15 (9) / 13 (8) | 0.06 | -20.4 / -12.9 / -8.2 | -11.4 / -11.5 |
| 300 Hz, Q 4 (glycerin-like) | 7 (3) / 6 (3) / 5 (2) | 0.27 | -13.7 / -9.1 / -4.9 | |

The human-like lips keep the register with the pp reed all but never shutting, but 11-21 dB too dark (C2 and
C#2 are whispers); the under-damped one loses the range (18 of 60, the low notes to the octave or beyond).
The real reed sits between the first-order form and the damped mass; the lip numbers are Gazengel's order
of magnitude (one plate on one lip), not a bassoon reed's, and nothing is heard.

### For the ear, the first take (2026-12-07; `listen/first_take/`)

Four reeds beside TinySOL, each comparison clip at -20 LUFS: today's, the first-order two-rate reed, and the
lip as a damped mass at 300 Hz Q 1 and at 500 Hz Q 0.5 (the dark one), all with the volume lump on.
**The user: the tuning and the attacks are what one hears first; the dark reed "sounds like a bassoon that's
missing the nasally mids that the real bassoon has".** The screen had said the same of the tuning (C#3
-76..-149 c on the two-rate reeds, B2 and C3 -51..-196 c at ff) and found the slow starts.

### The retune and the attack (2026-12-07; `bassoon_reed_dyn.py two`, variants `..._v<x>`, `..._s<x>_c<ms>`, `..._p<x>`)

- **The retune is the volume lump off (`v0`).** The lump (0.64-0.78 cm^3, B3's decision 8 (b)) makes our
  plain reed's equivalent volume up to Grothe's 1.9 cm^3. On the two-rate reeds it is worth +16 c at E2 and
  G2, +48 c at B2, +63 c at C#3 and +82 c at E3 (pp, the dark reed; the first-order one within 5 c of that).
  Without it they sit on today's pitches or nearer: E2 / G2 / B2 / C#3 / E3 at pp +22 / +1 / +54 / -15 / -71
  c (first-order), +10 / -10 / +46 / -29 / -74 c (dark); today's +17 / -17 / octave / -38 / -139 c. Hypothesis:
  a reed that lags its pressure is an equivalent volume, and the two-rate reed's lag is what the lump stood
  in for (by the lump's own sensitivity the two-rate reeds' flattening is 0.1-1.0 cm^3 by note: its order,
  not a fit).
- **What stays off pitch is mostly the tube's**: A2, D3, D#3, E3 flat and B2, F3 sharp by 50-140 c at
  every setting. A2, D3, D#3 and F3 are among B1's stuck fingerings (BASSOON_PLAN.md decision 6); E3 and B2
  are off on today's reed too (-139 c, +51 c).
- **The attack.** The onset's length (`rise_s`: from 30 dB under the held level to the last time the level
  is more than 3 dB under it; TinySOL's median 0.035 s at pp, files trimmed at the onset) on the 20 notes:
  today's 0.07 / 0.06 / 0.06 s (pp / mf / ff); the first-order reed 0.18 s at pp (quartiles 0.11-0.28, max
  0.74), 0.11 at mf, 0.06 at ff; the dark reed 0.37 s at pp (max 0.70), 0.15 at mf, 0.11 at ff. Starting the
  embouchure at the static opening 0.45 and closing to 0.2 over 50 ms after the tongue lets go
  (`s0.45_c50`; provisional: model knowledge, no source) gives 0.14 s (quartiles 0.10-0.15, max 0.52) and
  0.15 s (0.08-0.30, max 0.45) at pp, and it brings the last pp notes in (20 / 20 on both). A slower close
  (100, 200 ms), a wider start (0.6), and the breath's overshoot at 0, 2 and 3 x do less or harm. **The
  attack is 2 x today's, 4 x TinySOL's, and not fixed.**
- An error on the way: the first onset measure took the first passing of -3 dB and read 0.01 s on notes
  that build for a second (the tongue's blip reaches the held level at once). `rise_s` was corrected and
  checked against the envelopes; the numbers above are the corrected ones.

The 20 notes, the lump off, the open attack at pp (and at mf on the first-order reed):

| reed | whole pp / mf / ff (within 50 c) | pp shut | re main's ff (TinySOL -17.3 / -9.1 / 0) | > 1 / > 2 kHz re TinySOL, pp | mf | ff |
|---|---|---|---|---|---|---|
| today | 15 (12) / 15 (11) / 14 (12) | 0.13 | -6.9 / -3.3 / 0 | +15.0 / +20.2 | +6.0 / +12.5 | +4.0 / +10.2 |
| **first-order** (pp 0.2, mf 0.25, ff a 1 at 0.45) | **20 (16) / 20 (16) / 19 (16)** | 0.10 | **-15.9 / -9.5 / -1.1** | **-2.6 / -3.7** | -1.0 / +1.2 | +2.9 / +6.8 |
| dark (500 Hz, Q 0.5, opening 0.2) | 20 (17) / 20 (15) / 20 (15) | 0.00 (15 notes never) | -20.6 / -11.9 / -7.2 | -23.6 / -34.7 | -7.4 / -11.3 | -1.7 / -4.1 |

- The first-order reed: 59 of 60 whole notes (today 44), 48 within 50 c (today 35), pp to ff 14.8 dB
  (TinySOL 17.3, today 6.9), within 4 dB of TinySOL's brightness at pp and mf.
- The dark reed: 60 of 60, but its pp is nearly a pure tone, 3 dB too quiet, six notes whispers (A#1-C#2,
  F#2, D#3); its mf and ff are 2-11 dB darker than TinySOL.
- Between them the brightness is a cliff, not a slope: with the lump off, 500 Hz Q 1 and 1000 Hz Q 0.5 shut
  19-20 % and are 4-10 dB *brighter* than TinySOL; 300 Hz Q 1 and 500 Hz Q 0.5 never shut and are 22-36 dB
  darker (6 notes, pp). The reed either beats or doesn't.

### For the ear, the second take (`scripts/woodwind/bassoon_reed_dyn_listen.py` -> `listen/`, `listen.json`)

`1_today`, `2_first_order`, `3_dark` as in the table, beside TinySOL (`0_tinysol`), each comparison clip at
-20 LUFS. `tone_<note>_pp_*`: held pp notes (E2, G2, B2, C3, C#3; `_all` = TinySOL then the three);
`dynamics_<note>_*`: pp, mf, ff at their true relative levels; `walk_pp_*`: the 20 notes at pp, the faults
left in. Awaiting the user's ear. `describe.py` reads "below" on most low notes for every reed, today's
included (its thresholds are the clarinet's and oboe's): no information there.

### The magic cushion (2026-12-07; `bassoon_reed_dyn.py two`, variants `w`, `b`, `j`; `listen/magic/`, `listen_magic.json`)

The user heard the second take: today's reed is "full and gritty and real" but too bright; the two-rate reeds
"sound like they're struggling", and putting one in the bassoon would be a bandaid. They are pinched reeds
near their threshold (static opening 0.2, slow onsets, a narrow ridge). The hand of God's real pp is not
that: it travels 0.11-0.14 -> 0.5-0.75 of today's opening and turns round before it touches, today's reed
with a cushion under it. **The user's call: invent that force, physics aside, and hear whether the sound is
right; what it is comes after.** Three inventions on today's reed (lump on, Grothe's lips), no source and no
mechanism claimed:

- **A wall** (`w<x>_n<n>`): an opening pressure pM (x S0 / S)^n on the blades. **A brake** (`b<g>`): damping
  that grows as (0.15 S0 / S)^3 while the reed closes. **A flow floor** (`j<x>`): the flow's area never
  under x S0, the reed free to shut behind it.
- All three stop the shutting on every note and all three trade the same way (6 notes, pp): a low floor
  (0.06-0.13 S0) gives -9..-13 dB re main's ff and stays 9-13 dB brighter than TinySOL above 1 kHz; a floor
  near 0.2 lands on TinySOL's level and brightness on the notes that hold it and loses the others.
- **Low notes go silent under a high floor** because their pp breath is under the gentle threshold (pm / pM
  0.22-0.24 against 0.25): today's reed sounds them only by slamming. A tighter embouchure (`o0.45`: the
  static opening 0.45 S0, pm / pM 0.29-0.31) brings them back.
- **The wall with the tighter embouchure (`o0.45_w0.15_n3`) on the 20 notes at pp: 11 whole, never shut, and
  on those -16.7 dB re main's ff (TinySOL -16.6), -3.2 / -0.4 dB re TinySOL above 1 / 2 kHz, 10 within 50
  c, the reed's pressure 0.64 of the breath (the hand of God's 0.68), onsets as today's (0.03-0.07 s; D2
  0.47 s).** E2: -17.4 dB, -1.7 / +0.8 dB, the reed 0.17 -> 0.64 S0. B1-F2, G2 and D#3-F3 hold;
  **F#2-D3 go to the octave** (A#1 silent). At mf (`o0.55_w0.1_n3`): 16 of 20, -8.0 dB (TinySOL -9.2),
  +3.2 / +8.5 dB.
- The flow floor alone (`j0.2`): 7 of 20 at pp (the bottom silent, G#2-D3 lost), -13.1 dB, +7.7 / +2.6 dB.

`listen/magic/` (each comparison clip at -20 LUFS): `1_today`, `2_wall` (pp `o0.45_w0.15_n3`, mf
`o0.55_w0.1_n3`, ff today's), `3_wall_brighter` (pp floor 0.12), `4_flow_floor` (pp `j0.2`, mf `j0.1`), held
D2, E2, G2, D#3, F3 (notes that hold it), the dynamics, and the 20-note walk with the octaves left in.
Heard (2026-12-07): **"wall" is pretty close in tone**, "if we can get it to behave with its attack and
pitch".

### The wall, behaving (2026-12-07; variants `i1`, `p<x>`, `y<ms>`, `u<ms>`, `r<ms>`, `m<ms>`; `listen/wall/`, `listen_wall.json`)

Still magic: no source, no mechanism claimed. What misbehaved, measured on the heard files, and what was
done in the check script (`bassoon_reed.py` untouched):

- **The click before the note was not the tongue's release.** `bassoon_reed.simulate` starts the reed open
  and the tongue shuts it at time 0: 25 ms before the release a click at -16 dB re the held note, 10-16 dB
  brighter than a dark note's held sound above 1 kHz (today's bright reed masks it: 8-14 dB under its own).
  `i1` starts the reed where the tongue holds it: the pre-note sound falls to -48 dB (G2 pp). A slower
  release (`u20`) changes nothing; a breath attack with no tongue (`r30`) has no click and starts 0.1-0.2 s
  late. This is a fault of the start on every reed, today's included (a candidate fix for `simulate`).
- **The bright hump after the start follows the breath's overshoot** (490 Pa falling over 250 ms, the
  oboe's player, on a pp breath of 1.5-2 kPa): +6 dB above 1 kHz for 100-300 ms on G2. Half the overshoot
  halves it; without it or with a short one (`y80`, `y120`) the low notes start late (0.2-0.35 s) or not at
  all (D2, D#2). Kept at 0.75 at pp, 0.5 at mf.
- **The attack's measures** (`attack_shape`: the loudest 20 ms frame of the first 0.4 s re the held level,
  the same above 1 kHz, and the first 60 ms' brightness re the held note's): TinySOL's medians +1.2 / +0.9
  / +0.9 dB at pp (quartiles +0.3..+1.6, -0.1..+2.6, +0.3..+4.4), 0 / -0.5 / -0.2 at mf. The wall as first
  heard: +0..+6, -1..+22, +13..+32 dB (the click).
- **The octaves are the tube's choice for a reed that never beats.** On F#2-A2 the second peak is ~1.75 x
  the first and sits on its octave (`pp_regime/dgk.json`: Re Y(2 f1) / Y(f1) 0.55-0.58, Im ~0; Petersen's
  measured peaks are placed alike there); from A#2 up our second peak is 40-90 c flatter than Petersen's
  (the provisional bore). Each note has an embouchure and wall that holds the fundamental: a more open
  embouchure from F#2 up (`o0.55`-`o0.7`), and for B2, C3, C#3, D3 a mild fast-rate stiffening
  (`a0.5_t0.5`, the two-rate reed at a quarter of the heard one's). Grids: `o` 0.45 / 0.55 / 0.7 x `w` 0.1
  / 0.11 / 0.12 / 0.13 / 0.15 / 0.2 x `a` 0 / 0.5 on the 20 notes at pp; `o` 0.55 / 0.7 / 0.85 x `w` 0.07 /
  0.1 x `a` at mf. A wall only while the reed closes (`k1`) and a wall growing in after the release
  (`m60`: a bright accent, +17 dB above 1 kHz) are worse.
- **Pitch.** The plain wall is 10-30 c sharper than today's reed on the low notes (B1-E2 +10..+31); the
  stiffening takes ~15 c off. A larger lump (`v1.5`) flattens too (D2 +11, E2 +4) but slows the start and
  loses G2. A2 (-116), D3, D#3 and E3 (-75..-134 at mf) are the tube's stuck fingerings, on every reed.

The per-note tables are `WALL_PP`, `WALL_PP_STIFF`, `WALL_MF` in `bassoon_reed_dyn_listen.py`, each choice
screened at 2.5 s. On the 20 notes (1.5 s, whole notes; level re main's ff, energy re TinySOL):

| reed | dyn | whole (within 50 c) | shut | level (TinySOL) | above 1 / 2 kHz re TinySOL | onset median (max) |
|---|---|---|---|---|---|---|
| today's (`i1`) | pp | 15 (12) | 0.13 | -6.9 (-16.9) | +15.0 / +20.2 | 0.04 (0.08) s |
| `2_wall` | pp | 20 (18) | 0 | -15.6 (-17.3) | +5.5 / +4.7 | 0.05 (0.09) s |
| `3_wall_stiffened` | pp | 20 (17) | 0 | -14.3 (-17.3) | +3.5 / +5.7 | 0.06 (0.18) s |
| today's (`i1`) | mf | 15 (11) | 0.14 | -3.3 (-9.1) | +6.0 / +12.5 | 0.04 (0.48) s |
| the wall | mf | 20 (16) | 0 | -7.8 (-9.1) | +3.2 / +8.5 | 0.04 (0.10) s |

Left in, for the ear: the scale is uneven in level where the embouchure changes (pp G#2, A2 -9.5 dB and E3
-10.6 against -15..-17 around them; D3 -23.6 and warbling), B2 is 18 dB darker than TinySOL above 1 kHz,
B2 and D#3 warble for 0.25 s at the start, Bb1's pp holds on one setting only. A per-note table is a
player's embouchure by hand; a rule for it is not written.

`listen/wall/` (each comparison clip at -20 LUFS): `1_today` (with the shut start), `2_wall`,
`3_wall_stiffened`, TinySOL; held D2, E2, G2, A#2, C3, C#3, F3 (`tone_*`, `dynamics_*`), the walks at pp
and mf. Awaiting the user's ear: the attack, the pitch, and whether the stiffening costs the tone.

    uv run python scripts/woodwind/bassoon_reed_dyn.py two --dyns pp --notes ... --variants o0.45_w0.15_n3_i1_p0.75 ...
    uv run python scripts/woodwind/bassoon_reed_dyn_listen.py --set wall --walks pp mf --jobs 10   # ~4 min

### The inverse: the force the real pp needs (2026-12-07; `bassoon_reed_inverse.py` -> `inverse.json`)

The user heard `listen/wall/` as "in the ballpark if we can get it behaving a little better" and asked for
the wall's force to be made plausible physics. The inverse puts the hand of God's real-pp motion (C#2, D2,
E2, G2, C#3; `../pp/README.md` decision 10 (a)) into our reed's own equation under main pp's lips and solves
for the missing pressure F (> 0 opens): F = dp - pM el(S) + (k / w^2)(S'' + g S').

- **The inverse is sound.** On main pp's own signals at FS_SIM it leaves 0.005 pM rms (the engine's
  equation); through the hand of God's chain (harmonics to 5 kHz) 0.01-0.02 pM where the reed never shuts
  (E2) and 0.06-0.09 pM where it shuts (C#2). The real-pp estimates never shut, so the chain is exact there.
  D2's estimates shut (it is left out); 'ratio_tphase' (TinySOL's phases) gives negative openings, unusable.
- **The DC decides, and Grothe measured it.** TinySOL has no DC: the hand of God took main pp's mean flow and
  breath. At those, the wide part of the cycle sits 0.19-0.23 pM more closed than our law and the turning
  point lies on it. Grothe 2015's softest mean flows on these notes are 1.2-1.8 x main pp's (C#2 119-203 ml/s
  against 96, E2 87-192 / 75, G2 65-91 / 51, C#3 35-146 / 57) at breaths like Bn1's; a reed that never
  shuts passes more mean flow than one shut 13 % of the cycle. A scan of both (mean flow x 0.6-1.5, breath
  x 0.8-2) puts the least F at x 1.3-1.5 and x 0.8-1.0, Grothe's.
- **At Grothe's DC the real pp asks for the magic wall, at our own lips.** The embouchure's terms fit to ~0
  (no other lip force needed); what is left is wall-shaped:

| note | DC (flow x, breath x) | explained: lips only / + wall / + friction pM / + squeeze / + mass and damping | wall w | turning point S / S0, dp / pM | push there |
|---|---|---|---|---|---|
| C#2 | 1.5, 0.9 | 0.43 / **0.87** / 0.44 / 0.44 / 0.45 | 0.165 | 0.22, 0.76 | +915 Pa |
| E2 | 1.5, 0.9 | 0.13 / **0.63** / 0.13 / 0.13 / 0.25 | 0.159 | 0.22, 0.75 | +790 Pa |
| G2 | 1.5, 0.9 | 0.41 / **0.88** / 0.42 / 0.41 / 0.52 | 0.175 | 0.25, 0.67 | +430 Pa |
| C#3 | 1.5, 0.9 | 0.61 / **0.78** / 0.65 / 0.65 / 0.69 | 0.132 | 0.21, 0.77 | +753 Pa |
| (4 notes) | 1.3, 0.9 | wall adds 0.06-0.57 | 0.105-0.144 | 0.17-0.21, 0.67-0.77 | +163..+539 Pa |

  The magic wall heard in `listen/wall/` is w 0.10-0.15 with n 3: the same form and strength.
- **Not a loss.** The work F does per cycle is -0.01 to -0.03 pM S0. A friction-shaped term (a pM that differs
  with the direction, Grothe 2014 p. 85) takes the right sign (+50..+250 Pa, opening while closing) but adds
  <= 0.04; squeezed air, damping and mass add nothing. The squeeze film's Reynolds pressure at a 1 mm strip is
  10-50 x weaker than its fit asks. Caveat: the estimates borrow main pp's phases, so terms in S' and S'' are
  weakly constrained; the wall's form and size are not (they are set by where the cycle turns).
- **The static data on the bare reed don't allow it.** At the turning point's drop (0.67-0.77 pM), Grothe's
  bare reed (Fig. 4.16 against Fig. 4.15's law) holds 0.03-0.11 mm^2 over the law, a static push of 0-0.02
  pM; the real pp needs 0.20-0.53 mm^2 and 0.08-0.13 pM (2-15 x the area, 4 x the push at least). What
  differs in playing: the lips (his
  lipped flow curves, Fig. 4.22 (a), show long tails toward closure, decreasing branch only, fitted by Eq.
  4.28, which closes at pM by construction; not digitized), his lipped closing pressure's ~1 kPa hysteresis
  between rising and falling pressure "possibly due to friction between the lateral contact areas" (p. 85),
  and the lipped reed's residual flow once closed, q_res = 1.14e-9 dp + 2.89e-6 m^3/s (Eq. 4.29: 9-14 ml/s at
  5-10 kPa, ~0.1 mm^2 equivalent; not in our model, BASSOON_PLAN.md line 389's option).

    uv run python scripts/woodwind/bassoon_reed_inverse.py   # ~3 min the first time (rebuilds the
                                                             # hand of God's harmonics), then seconds

### The lipped reed's static curves and its hysteresis (2026-12-07, the user's step 1)

Grothe 2014 Fig. 4.22 (a), (c) digitized (`digitize_grothe_2014.py` ->
`data/datasheets/grothe_2014_fig4_22_lipped_flow.csv`): his reed under the artificial lip at 10.75 mm (our
lip's place), 11 lip forces 1.0-5.9 N, the flow and the lip force along each curve, the falling pressure
branch only. His complete model (Eq. 4.28, Tables 4.1-4.2 with the lip force along the curve, + Eq. 4.29)
reproduces the points to 3-12 ml/s rms: the digitizing is sound and our law (his tables) is this branch.

- **The falling branch does not supply the wall.** Against our law at each curve's resting lip force
  (`embouchure(Fl)`), the measured opening agrees within +-0.04 mm^2 up to 0.67 pM; beyond, the lipped
  reed is more open: +0.03..+0.10 mm^2 at 0.75 pM, +0.06..+0.15 at 0.8, +0.09..+0.23 at 0.9. The static
  push that takes is 0.016-0.031 pM at 0.75 pM (0.03-0.05 at 0.8), against the 0.08-0.13 pM the real pp
  needs where it turns (0.67-0.77 pM); most of it is Eq. 4.29's residual flow (taken out, the push at
  0.75 pM is -0.03..+0.003 pM). On the pp lips (curves 7-10, 3.9-5.5 N) the same.
- **The rising branch is the wall's size.** Grothe p. 85 (Fig. 4.20 (b)): under rising pressure the lipped
  reed's closing pressure is higher than under falling by "approximately 1 kPa" for any embouchure,
  "possibly due to friction between the lateral contact areas of the reed blades" (others: viscoelastic,
  his footnote 15). A reed closing on the rising branch (our law's pM + 1 kPa, statically) is held open
  at each note's turning point by dp (1 / pM - 1 / (pM + 1 kPa)):

| note | turning point (Grothe's DC) | push the real pp needs: flow x 1.5 / x 1.3 | the rising branch gives |
|---|---|---|---|
| C#2 | 0.22 S0 at 0.76 pM (7.17 kPa) | 915 / 539 Pa | 670 Pa |
| E2 | 0.22 S0 at 0.75 pM (6.66 kPa) | 790 / 470 Pa | 655 Pa |
| G2 | 0.25 S0 at 0.67 pM (5.67 kPa) | 430 / 163 Pa | 574 Pa |
| C#3 | 0.21 S0 at 0.77 pM (5.97 kPa) | 753 / 471 Pa | 663 Pa |

  The measured hysteresis is the size the inverse asks for, where it asks for it. Open: whether it acts
  at 70-140 Hz (friction: rate-independent, yes; viscoelasticity: his runs took minutes, perhaps not), and
  its opening half (a friction holds the reed shut while it opens too, which the inverse's fits, on
  borrowed phases, don't show: `+fric_pm` adds <= 0.04 and takes +50..+250 Pa).

### Grothe's residual flow on the instrument (2026-12-07, the user's step 2; `bassoon_reed_lab.py leak`)

`BassoonReed.leak_scale` (off at 0; 1: Eq. 4.29, q_res = 1.138e-9 dp + 2.89e-6 m^3/s, in parallel with the
intake, solved implicitly with the first node; its constant ramps in over the first 100 Pa of drop,
provisional numerics). Off it is bit for bit today's (G2 pp, C#2 mf against HEAD's `simulate`; the check
script's patch too); `tests/woodwind/test_bassoon_reed.py::test_residual_flow_is_grothes`. All 60 notes
(180 runs, 268 s on 10 workers):

| variant | whole / 60 | pp closed | pp re ff (TinySOL) | pp > 1 / 2 kHz re TinySOL | pp reed prms / pm | mf > 1 / 2 kHz re TS |
|---|---|---|---|---|---|---|
| today | 44 | 0.13 | -6.9 (-16.9) | +15.0 / +20.2 | 1.55 | +6.0 / +12.5 |
| leak x 0.5 | 44 | 0.13 | -7.1 | +15.1 / +19.7 | 1.49 | +6.1 / +12.4 |
| **leak x 1 (Grothe)** | **45** | 0.13 | **-7.5** (-17.1) | +15.1 / **+18.9** | 1.43 | +5.8 / +12.4 |
| leak x 2 | 43 | 0.12 | -7.7 | +14.5 / +18.1 | 1.34 | +6.6 / +12.9 |

The leak is a small step the right way (pp 0.6 dB quieter, 1.3 dB less above 2 kHz, the reed's pressure
swing 8 % smaller, one more whole note) and no lever: the reed still shuts 13 % of the cycle.

    uv run python scripts/woodwind/bassoon_reed_lab.py leak --variants leak1 leak0.5 leak2   # ~5 min

### The hysteresis as friction on the instrument (2026-12-07, the user's next step; `bassoon_reed_dyn.py`, variants `x`, `H`, `X`, `L`)

Grothe's ~1 kPa built as he names it: friction at the blades' lateral contacts, in the check script's patch
(`bassoon_reed.py` untouched; with it off the patch is bit for bit `simulate`, `check`). Coulomb friction
with sticking (implicit: it opposes each step's own motion and can at most stop it), of size D / 2 el(S)
(el in [0, 1]: the contacts grow as the reed closes, none wide open), plus a spring of the same D / 2 el(S),
so the closing branch is (pM + D) el(S) and the opening branch is our law, both his branches. `fric` checks
it statically (the reed alone, slow ramps up and down): it closes 993-1001 Pa later under rising pressure
than it reopens under falling, at pM 3, 6 and 10 kPa, and lies on (pM + D) el and on our law to 0.005 S0.

The 20 notes at pp (1.5 s, 240 runs, 340 s on 10 workers; the wall's attack, `i1_p0.75`):

| variant | whole / 20 | shut | prms / pm | level re ff (TinySOL) | > 1 / 2 kHz re TinySOL |
|---|---|---|---|---|---|
| today (`i1_p0.75`) | 15 | 0.13 | 1.55 | -6.9 (-16.9) | +15.0 / +20.2 |
| the wall as heard (`o0.45_w0.15_n3`, one setting) | 11 | **0** | 0.70 | -16.6 (-16.6) | +0.4 / +1.5 |
| **D = 1 kPa (Grothe)** (`x1`) | 10 (9 silent) | 0.15 | 1.30 | -8.3 | +13.3 / +16.4 |
| + his residual flow (`x1_L1`) | 10 | 0.15 | 1.21 | -8.9 | +12.9 / +16.2 |
| the wall's embouchure (`o0.45_x1`) | 19 | 0.15 | 1.37 | -8.6 (-17.3) | +13.1 / +16.6 |
| + his residual flow (`o0.45_x1_L1`) | 18 | 0.15 | 1.31 | -9.2 | +12.7 / +16.3 |
| `o0.55_x1` / `o0.7_x1` | 16 / 9 | 0.14 / 0.13 | | -7.7 / -6.2 | +11.3 / +16.6, +12.0 / +14.4 |
| D = 2 kPa (`x2`, `o0.45_x2`) | 1, 1 (18 silent) | | | | |
| no spring, branches pM +- D / 2 (`x1_H0`) | 13 | 0.16 | 1.39 | -8.0 | +11.4 / +18.7 |
| D / 2 at every opening (`x1_X1`) | 1 (18 silent) | | | | |

**Friction is not the wall.** It does push the closing reed open by the right amount, but it holds the shut
reed shut just as hard until the drop has fallen by D, so the shut share grows (0.13 -> 0.15) where the wall
takes it to 0. It is a loss (its work per cycle is ~ -D <|dS|> el, against the inverse's -0.01..-0.03 pM S0),
so it raises the threshold: at Grothe's 1 kPa half the notes at today's embouchure don't start, and at 2 kPa
or with a constant friction nearly none do. What it gives is 1.5-2 dB less level and 3.5 dB less above 2 kHz,
the leak about as much again: 10 dB short of TinySOL's darkness, where the wall reaches it. The inverse said
so (the force is conservative and set by where the cycle turns; `+fric_pm` explains <= 0.04); this is that
result on the instrument. If Grothe's hysteresis is real at 70-140 Hz it is friction-shaped and costs the pp;
if it is viscoelastic it is the two-rate reed, heard as "struggling".

    uv run python scripts/woodwind/bassoon_reed_dyn.py fric
    uv run python scripts/woodwind/bassoon_reed_dyn.py two --dyns pp --notes A#1 B1 ... F3 \
        --variants i1_p0.75 x1_i1_p0.75 o0.45_x1_i1_p0.75 o0.45_x1_L1_i1_p0.75 ...   # ~6 min, 10 workers

## What it says

- The bassoon and the oboe agree: **put at the real reed's operating point, our reed loses the register**,
  whether it gets there by the lips (pM), by the slit's flow, or with a listening player. A real reed holds
  it. Every one-number change to the reed (resonance, damping, opening law, flow law, operating point) has
  now been tried on both instruments.
- The one route that kept the bassoon's register and gave a quiet, dark, never-shut pp, a force holding the
  blades off the staple as they near closure, does it with physics the reed's static curves forbid. A
  reed whose closing resists itself *dynamically* while its static area and flow stay Grothe's is what the
  reed lab has to find (or rule out): the distributed blade (thin corners closing first, Ewell & Williams
  2002: the edges 0.43-0.68 of the centre's thickness near the tip), the lips as bodies, and the side gaps.
