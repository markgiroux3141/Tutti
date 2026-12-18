# The trombone's top at p, its pedals, its second resonance: an outside opinion

Claude Fable 5.2, 2026-12-17, answering `docs/fable/HANDOFF_TROMBONE_ENDS.md`. Branch `trombone`.
**Nothing outside `docs/fable/` was changed**: no engine, default, config or stored fit. The
checks are scripts in `docs/fable/trombone_ends/` (each writes a JSON beside itself; the commands
are in "What was run"). They build the player's own controls, may rewrite them in memory, and
play them through the Rust loop. Every take is the player with nothing random
(`trombone_player.PLAIN`), **one draw each**. Every change proposed here is the user's call.

## In short

1. **One value fails its audit and touches all three problems: the mouthpiece.** Its cup holds
   5.65 cm³; a measured tenor trombone mouthpiece's holds 12 cm³ (a Denis Wick 7AL, a smaller
   model than the 5AL the measured trombone was played with). Because of it our bore's
   resonances 6 to 10 stand 3.5-5 dB taller than the measured Conn 88H's. With a 10 cm³ cup
   they are within 2 dB of it, with 12 cm³ 1-4 dB under.
2. **Problem 3 (resonance 2):** it is set behind the mouthpiece, about half by the slide's
   proportions and half by the neckpipe, tuning slide and bell stem. Our bore is three sources
   joined (Smyth & Scott's tubes, Hélie's bell, a guessed front). The measured 88H's own slide and
   back, with our front, put resonance 2 at -67 c (measured -64, ours -21). The mouthpiece does
   not move it, as Braden measured. The change: replicate the 88H whole.
3. **Problem 1 (the top at p):** the join is a race on a basin boundary. The old partial's ring
   is still 15 dB under the note when the tongue opens, and 5 ms of stop, 2 dB of breath or 10 c
   of lips flips the result either way, so no gesture tuned on one join is safe. The cause
   upstream: **the path puts the lips on the floor of each top note's slot**, because it tunes
   by the lips where the pitch barely follows them. With the arriving note's lips 25 c higher,
   14 of 15 join cells land on the linear bore (5 as played), 2-9 c sharp; on the steepened
   bore both misses of the listening set land at +50 c, and the margin wanted is 50 c at p and
   25 c at mf, under a ceiling 25-50 c further up. The measured trombonist plays his
   soft top 14-34 c sharp. The horn's path already keeps an edge margin; the trombone's has none.
4. **Problem 2 (the pedals' pp):** it is the stored grid's breath floor. The grid starts at
   0.5 x the mf law. At 0.15 x B flat 1 plays 72.8 dB at -2 c (his 72.1) and G sharp 1 69.9 dB.
   Two further findings: his own reference recording has **G1 at ff, 100.6 dB**, so "G1 to E1 only
   softly" is not a tenor's trait on his instrument; and the pedal lip opens 10 mm at half the
   mf breath, wider than the mouthpiece's throat is across.
5. **The lip's other values:** the opening's area is twice its source's and the soft thresholds
   are low, but no single sourced lip value cures problem 1 and each costs the soft end. The wall
   loss and the ring's decay are right. I would leave the lip until the bore and the path are done.

## The audit

| value | ours | its source says | verdict |
|---|---|---|---|
| mouthpiece cup | 5.65 cm³ (`trombone.MOUTHPIECE_MM`, provisional) | 12 cm³, a Denis Wick 7AL (Campbell, Gilbert & Myers 2021, as given in Woodhouse, Euphonics 11.5.2) | **half** |
| mouthpiece alone, Helmholtz resonance | 570 Hz, Q 34 (`e5b_popping.py`, transfer matrices) | 535 Hz, Q 23 alone; 460 Hz as it fits on the trombone (same source) | close, because our backbore's inertance is about twice a real one's: the two errors cancel here and nowhere else |
| heights of resonances 2-10 | +3.5, 3.7, 5.6, 5.6, 4.0, 3.7, 5.1, 3.5, 4.4 dB over the 88H's | Braden 2006 Fig. 8.3 (BIAS, a Denis Wick 5AL): 22.6, 20.8, 17.0, 23.6, 26.3, 17.0, 16.9, 16.0, 8.8 MΩ | **too tall**; 6-10 are the cup (below), 2-5 are partly the measurement (Braden's own model of the measured bore is 1.7-4 dB over it there) |
| the ring's decay | the cup's pressure falls x 0.67 per 10 ms in the stop after F4 (`e1_seed.py`): Q 27 at 340 Hz | the 88H's 6th peak Q 31 (Fig. 8.3's width) | right; the wall loss is not the fault |
| lip width | 13 mm | 1.1-1.5 cm on B flat 2, 1.1-1.3 on F4 (Boutin et al. 2015) | right |
| lip opening's area | 13 mm x a² / (a + 0.75 mm): 7.4 and 10.2 mm² at 1 and 1.25 mm | 3.5 and 5.5 mm², a trombone's F4 at mf (Bromage 2007 Fig. 4.28(b), as cited in `trumpet_lab.py`, whose first door was fitted to it at 10 mm with 1.5 mm; the wider eye is noted there as 1.4-2.7 x it, "plausible for a trumpet's low register") | **2.1 x and 1.85 x on the instrument the data is from**; 13 mm with 2.5 mm would give 3.7 and 5.4 |
| lip mass | 678 / f_lip kg/m² (Adachi & Sato's trumpet lip): 1.6 at F4, and above F4 x (f / F4)^-1.32 (design) | 9.1 kg/m², a trombone's one-mode outward lip (1/μ 0.11 m²/kg: Velut et al. 2017, as tabulated in Mattéoli et al. 2021 Table 1) | not like for like (another lip model); 2.5 x heavier already loses the soft end (`e4_sens.py`) |
| lip Q | 4 (opening), 1.7 (swing) | 2-5 and 1.5-2.4 (Newton's ranges as quoted in `lips.py`) | inside |
| soft threshold | 1.6-1.9 Pa/Hz (the wider door on the trumpet, TRUMPET_SOFT_LIP_FABLE.md; here B flat 1 speaks at 2.2 Pa/Hz, `e6`) | 4-8 Pa/Hz, trumpet players (Fletcher & Tarnopolsky 1999) | low; at p the top's lips do not buzz without the tube (`e2_free_buzz.py`) |
| the tongue's stop | sealed about 55 ms between 0.6 s notes: the trumpet's `Habits` (`sounding_share` 0.91 from URMP's trumpets, `stop_s` from an alto saxophone's tongue contact, 25.5 ms, Hofmann & Goebl 2014) | no measured trombone stop found (searched; Lisboa 2023's 98 ms is a legato slide transition, ours 79-84) | unsourced for a trombone, and not a lever (problem 1) |
| the path's place in a slot | on the slot's floor at pp and p from F4 up (G4: tension 1.175 and 1.214; from silence the slot is 1.175-1.25, `dynamics/grid.json`) | TU Berlin's trombonist's soft top is sharp: F4 +14 c, A sharp 4 +29, D5 +34, F5 +20 at pp (re A 443; his D3, F3, A sharp 3, D4 within 4 c; `reports/brass/trombone/tuberlin.json`) | **the path tunes by the lips to 0 c, which is the floor**; the horn's path keeps a margin (`horn_dynamics.py path --guard 0.025`), the trombone's has none |
| the pedals' softest breath | 0.5 x the mf law, the grid's first column (`trombone_ends.PEDAL_GRID_BREATHS`): 431 Pa on B flat 1 | none: the pedals' mf law is the upper notes' carried down (design) | **the pp gap** (problem 2) |
| the pedals' lip | 25 mm wide, mass 1.3-3.7 kg/m² (a quarter of the law x 0.5-1.4), opening 3.1 mm at 0.15 x and 10.2 mm at 0.5 x the mf breath (`e6b`: 63 and 237 mm²) | the throat is 38.5 mm² and the rim 25.4 mm across; no pedal embouchure measured (TROMBONE_PLAN.md T9) | a flap, not a lip, from 0.5 x up: design, and to be re-fitted after the bore |
| "G1 to E1 only softly: a tenor's trait" | G1 78.8 dB at every dynamic (`path_nl.json`) | TU Berlin's trombonist, a Bach 42 (`tuberlin.json` meta): **G1 ff 100.6 dB at +1 c**, pp 68.2 at -37 c | **not this instrument's trait**; Myers 1998 excepts wide bores, and ours (radius 6.9 mm) is the 88H's and the 42's bore (6.95 mm, Braden Table 5.1; the 42's: provisional, model knowledge) |

## Problem 3. The second resonance

Asked first here because its answer changes the bore the other two are played on.

**What sets it** (`e3_res2.py`, `e5c_cup12.py`: our bore and Braden's measured 88H through one
transfer-matrix model with the wall's dispersion, `scripts/brass/trombone_bore.py`; the
equivalent fundamental pitch re resonance 4, cents):

| bore | 2 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|
| the 88H measured (Braden Fig. 8.4) | **-64.0** | +34.3 | +18.3 | +15.2 | +23.8 | +27.2 |
| ours | **-20.9** | +42.0 | +24.8 | +13.1 | +14.7 | +22.9 |
| ours with the 88H's measured back (Fig. 9.5: neckpipe, tuning slide, sleeve, bell) | -44.6 | +19.0 | +3.1 | +3.3 | -3.6 | +4.4 |
| ours with the 88H's slide (Table 5.1: 139.4 cm at 6.95 mm, no wider crook) | -44.0 | +23.5 | +30.3 | +7.7 | +1.0 | +24.7 |
| the 88H's slide and back, our mouthpiece and leadpipe | **-67.5** | +2.0 | +8.5 | -2.2 | -16.2 | +6.3 |
| the same with a 12 cm³ cup (throat 7.3 mm, below) | **-67.2** | +1.5 | +15.5 | +16.5 | +6.4 | +31.3 |
| ours with that 12 cm³ cup | -25.5 | +33.9 | +29.0 | +32.2 | +30.8 | +44.7 |

- The slide's proportions give about half of the 43 c and the back the other half. Ours differ
  from the 88H's in both: the slide's air is 136.6 cm with a 7.4 mm crook (Smyth & Scott) against
  139.4 cm of plain 6.95 mm; behind it we have a 24.1 cm gooseneck at 7.1 mm, a 25.4 cm tuning
  slide 7.5 to 10.4 mm and Hélie's 56.8 cm bell, against a 26.9 cm neckpipe at 7.25 mm, a 22.0 cm
  tuning slide 7.55 to 9.9 mm, a 6.7 cm sleeve and the 88H's own bell.
- **The front does not set it.** A cup of twice the volume moves resonance 2 by 4 c re the 4th
  (-20.9 to -25.5). Braden measured the same: three mouthpieces on one trombone, "the alignment
  of peak 2 is largely unaffected" (thesis 7.2.2). That is why the handoff's fit of the front
  could not reach it.
- Braden's own experiment agrees on where it lives: his optimizer raised peak 2 from 112.0 to
  114.7 Hz by narrowing the slide 6.95 to 6.63 mm, shortening the horn 2.6 cm and reshaping the
  tuning slide's taper and the bell (thesis pp. 116-118, Experiment VII).
- With a measured-size cup the 88H's slide and back also give resonances 6, 7 and 9 within
  4 c of the measured ones. Resonance 5 stays 33 c under the measurement and 8 17 c under.
  Braden's own models of the measured bore miss the 5th the same way (+6.8 and +9.8 c re his F
  against the measured +44.5, Fig. 8.4), so the measured 5th is not in the bore's drawing. The
  handoff rules the 5th out as a question; I only note that the replica will lose our present
  agreement on it, and that the 88H has a rotary valve in its length which the drawing leaves out.

**The change I would make:** replace the three-source bore by the one trombone that has both a
measured bore and a measured impedance, the 88H: Table 5.1's slide, Fig. 9.5's back and bell, a
mouthpiece of measured size (next section). It is "replicate, then relax" applied to the bore:
today's reference is an instrument that does not exist. TU Berlin's trombonist's Bach 42 has the
same bore size, so the dynamics' reference stays apt.

**The check before any refit** (cheap, not run: it needs a new bell solution, about 6 min, and I
was asked not to touch stored data): solve the 88H's bell by the horn's boundary elements, then
`scripts/brass/trombone_bore.py` on the whole against Fig. 8.3 and 8.4. Pass: resonance 2 within
10 c, 3-4 and 6-10 within 10 c, heights within 3 dB. Then the cost is the trombone's whole fit
again (positions, grid, path, the pedals, the player's practice): hours, the user's call.

## The mouthpiece (it bears on problems 1 and 2)

`e5_mouthpiece.py`, `e5b_popping.py`, `e5c_cup12.py`. A cup shaped as a bowl from our 25.4 mm rim,
its depth solved for the volume, a throat and a backbore to a large shank's end. The 12 cm³ is
the measured number; the throat 7.30 mm is the Denis Wick 5AL's (web: guitarcenter.com's
listing, as a search returned it); the exit radius 5.5 mm and the 83 mm length are provisional, model knowledge. dB over
the measured 88H's peaks:

| mouthpiece | resonances 2-5 | resonances 6-10 | pops at |
|---|---|---|---|
| ours, 5.65 cm³ | +3.5, +3.7, +5.6, +5.6 | +4.0, +3.7, +5.1, +3.5, +4.4 | 570 Hz |
| 10 cm³, on our bore | +3.3, +2.9, +4.1, +3.2 | +0.1, -0.7, +0.5, -1.7, -0.7 | 520 Hz |
| 12 cm³, on our bore | +3.3, +2.8, +3.9, +2.6 | -1.3, -2.3, -1.4, -3.9, -2.7 | 498 Hz |
| 10 cm³, on the 88H's slide and back | +2.8, +2.7, +4.9, +2.3 | +0.1, +0.8, -0.8, -1.7, +0.8 | 520 Hz |
| 14 cm³, on our bore | +3.3, +2.7, +3.6, +1.8 | -2.8, -3.9, -3.2, -5.8, -4.6 | 483 Hz |

- The top's partials (the 6th to the 10th: F4 to D5) are the ones 4-5 dB too tall. A taller
  peak holds its regime over a wider band of lip tension, which is the bistability of problem 1.
  Braden measured the direction: "The small mouthpiece makes the upper peaks much taller"
  (7.2.2).
- 12 cm³ with a 7.3 mm throat pops at 498 Hz and with a 9 mm one at 546 Hz; the measured 535 Hz
  needs a faster backbore than my sketch. The sketch is a check, not a design. **A drawing or a
  measurement of a 5AL or a 6 1/2 AL is the value to find** (none turned up: retailers list rim,
  throat and backbore names only). Until then 10-12 cm³ and 500-535 Hz are the two sourced
  numbers to hold a provisional shape to.
- On the lips this was tried only as our own cup stretched to 8.5 cm³ (`e4_sens.py`, row
  `cup8.5`): at the softest breath both slot cells of G4 land after F4 where one of two did, and
  the levels fall 1-2 dB. A real test needs the positions and paths found again on the new bore.

## Problem 1. The top at p

### What happens (`e1_seed.py`, `e1b_which.py`, `e2_free_buzz.py`, `e4_sens.py`)

- As the player plays it, steepened bore: F4 then G4 at p lands -230.5 c; G4 alone +4.3; after
  E4 -230.3; after A sharp 3 +4.0; after F4 and 0.25 s of rest +5.0; at mf -216.5; at f +1.5.
- The tongue seals from about 65 to 10 ms before the onset, the breath held behind it. The
  cup's pressure rings down from 890 Pa (F4) to 117 Pa at the release, x 0.67 per 10 ms, which
  is the bore's measured Q. That is 15 dB under G4's final 668 Pa. From silence G4 at p has
  only 45-60 Pa in its first 30 ms and needs 110 ms to full size. **The old partial starts
  the race 6-8 dB ahead of the new note's own start.** The moving slide carries the ring down to
  the new position's 6th partial, which is why E4 (no move) seeds it as well.
- At p the lips cannot decide for themselves. On a tube with no reflection (`e2`), at the mf
  breath they buzz on their own at 0.96 x the note (G4, tension 1.2: 377.6 Hz, 1000 Pa within
  30 ms); at the p breath (0.45 x) they do not buzz at all at tensions 1.2 and 1.4. So at p the
  note exists only through the tube, and the tube's loudest ring picks the partial.
- The path sits on the slot's floor. G4's slot from silence is tension 1.175 to 1.25
  (`dynamics/grid.json`); across it the pitch moves only 0 to +10 c (the slope of pitch on
  tension at the top is 0.03-0.1, about Q_lip / (Q_lip + Q_bore)). The path asks for 0 c, so it
  takes the lowest cell: 1.175 at pp, 1.214 at p. With a seed in the tube the floor is higher:
  on a 0.05 grid at the p breath, 1.20 lands from silence and falls a partial after F4, 1.25
  lands both ways (`e4_sens_base.json`).
- At mf the failure needs the steepened bore (the linear one lands +0.5 c) and is as marginal.

### Three gestures tried on five joins at pp, p, mp (`e1d_stop.py`, linear bore, 15 cells)

Landed on the note (within 30 c):

| the one change | of 15 |
|---|---|
| as played | 5 |
| the tongue closes 5 / 10 / 15 / 20 / 30 ms earlier | 8 / 11 / 11 / 9 / 10 |
| a breath puff of 2 / 4 / 6 dB for 30 ms at the release | 5 / 6 / 6 |
| the arriving note's lips 10 / 25 / 50 / 75 c higher, for the whole note | 10 / **14** / 13 / 13 |

- **The stop and the puff are not levers.** They are not monotone: F4 to G4 at mp lands with the
  stop 5, 10, 15 and 30 ms longer and fails at 20; F4 to A4 at p lands as played and fails with
  a 4 dB puff or 30 ms more stop. The result follows the ring's phase at the release. This is why
  the handoff's trials of the aim and the dip found no pattern, and it is the reason not to fit
  a gesture to these joins. (On the steepened bore, `e1b`: +30 ms and a 6 dB puff both land F4 to
  G4 at p; that was one cell of this patchwork.)
- **The lips' place in the slot is the lever.** At +25 c only F4 to G4 at p still falls; at +50 c
  that lands too, and the two misses are A4 at pp, pushed out of the top of its slot (it reads an
  octave down). The pitch as played is +2 to +9 c at +25 c and +3 to +11 c at +50 c.
- The reference agrees in direction: TU Berlin's trombonist's pp is +14 c on F4, +29 on
  A sharp 4, +34 on D5, +20 on F5, where his middle register is within 4 c and his ff top
  +8 to +11 (`tuberlin.json`; one player, single notes). A soft top that sits sharp is lips high
  in the slot. Ours is tuned to 0 c by the lips.

### Ranked by the cost of checking

1. **The path's margin (the fit and the player; no engine change).** Missing: an edge margin on
   the top notes' paths, measured against the seeded floor and not the floor from silence.
   Source: the horn's own rule (`horn_dynamics.py path --guard 0.025`, adopted after F sharp 2
   cracked 0.02 under an edge), and the trombonist's sharp soft top above. Check: done on the
   linear bore (the table) and on the steepened one ("The slurs" below); then the player's
   listening set, whose two misses are these joins. The change: in
   `scripts/brass/trombone_dynamics.py`, from F4 up a path row keeps its margin over the floor
   **as read with the partial below ringing** (a seeded column beside the grid's, from the
   partial below and from the one above: two more runs per cell; on today's bore about 25 c at
   pp and mf and 50 c at p, "The slurs" below), bounded by the seeded ceiling. The few cents it
   costs go to the slide (`notes/positions.json` is already found by playing; 9 c is about
   15 mm of slide at `trombone_ends.SLOPE_C_PER_M`'s 587 c/m) or are left, since his are
   larger. `trombone_player.Follow.floor` then has room for the downward gestures it now bounds at
   0-15 c, and a slur down needs them ("The slurs").
2. **The mouthpiece's cup (the bore).** Missing: half the cup. Source and check: the section
   above. The change comes with problem 3's bore. Expect narrower hold bands at the top; I have
   not shown that it cures the joins by itself, and with the margin it may not need to.
3. **The lips' soft end (the lip; a refit of everything).** The opening passes twice the flow of
   its source per millimetre, and the thresholds are a third to a half of players'. So the
   top's p is played below the lips' own buzz, where the ring decides. Check done (`e4_sens.py`, G4 after
   F4, tensions 1.0-1.5 at four breaths, 16 variants): Bromage's area keeps 1 of 1 slot cells at
   p but the note is then 66 dB, 26 dB softer; a mass x 2.5 does not speak at p; opening Q 5,
   swing Q 2.4, lever 1 and a 2 mm channel each land 2 of 2 at p (base 1 of 2) on a coarse grid.
   No single sourced value is the cause. I would not move the lip for this problem. If it is
   re-fitted after the bore, hold it to Bromage's area and to Fletcher & Tarnopolsky's thresholds
   together, with the breath law raised to match, and judge it on the whole range.
4. **Not worth a check:** the wall loss (the ring decays at the measured Q), the tongue's stop
   and the start's puff (above), the lips' aim at the start (the handoff's own trials).

### The slurs

`e1e_slurs.py`, `e1f_down.py` (linear bore): six joins between neighbouring partials (D4 to F4,
E4 to G4, G4 to A4, F4 to G4 up; A4 to G4, G4 to F4 down) at pp, p, mp, as the player plays
them, with the arriving note's lips held higher from the join on. Landed, of 18:

| the arriving note's lips | +0 | +25 c | +50 c | +75 c |
|---|---|---|---|---|
| slurred | 11 | 15 | 16 | 13 |
| soft-tongued (`leg`) | 12 | 15 | 17 | 15 |

- **The three slurs up that found no reach at p land with the lips 50 c higher**, slurred and
  soft-tongued (D4 to F4 +5 c, E4 to G4 +7 and +14, G4 to A4 +6). At +25 c they still fall at p
  and land at pp and mp. At +75 c the notes begin to leave the top of the slot (A4 at pp reads
  an octave down, E4 to G4 at p +37 c).
- The practice's reach could not do this because a reach is passed through: the lips go past
  the note and settle on the path, which is back on the floor with the lower partial still
  ringing. Here they stay.
- **A slur down wants the other side, and gets it from the room.** A4 to G4 lands as played and
  at +25 c, and stays on A4 at +50 c at p and mp. With the player's dip given the room the
  margin makes (today the floor bounds it at about 5 c), it lands: the lips 50 c under the
  raised place for 20 ms at p, 75 c at mp; A sharp 4 to G sharp 4 and G4 to E4 land at every
  dip. No dip to 100 c fell through to the partial below (three slurs at three dynamics: at
  +25 c 9 of 9 land at every dip; at +50 c 7 of 9 with no dip, 8 with 50 c, 9 with 75 and 100 c).
- So on the linear bore the margin reads 25 c at pp and 50 c at p and mp over the floor from
  silence, with the dip on a slur down sized to that room. A 25 c ladder, one draw each.

**On the steepened bore** (`e1g_steep.py`, the bore the listening set is played on; cents of the
arriving note with its lips +0 / +25 / +50 c):

| join | +0 | +25 c | +50 c |
|---|---|---|---|
| F4 to G4 tongued, p (the listening set's miss) | -231 | -227 | **+11** |
| D4 to F4 slurred, p (its other miss) | -266 | **-2** | +4 |
| E4 to G4 slurred, p | -231 | -226 | **+10** |
| G4 to A sharp 4 tongued, p | -212 | **+5** | +7 |
| F4 to G4 tongued, mf | -217 | **+1** | +3 |
| G4 to A4 slurred, p | -190 | -188 | -171 |

Five of six land by +50 c, both of the listening set's misses among them. The full ladder
(`e1c_slot.py`: nine joins, tongued, slurred and soft-tongued, at p and mf, 18 cells; landed):

| the arriving note's lips | +0 | +25 c | +50 c | +75 c | +100 c |
|---|---|---|---|---|---|
| of 18, steepened | 8 | 12 | 14 | 15 | 10 |

- **At p the margin is 50 c, at mf 25 c.** At p everything that arrives from below lands at
  +50 c but G4 to A4 slurred (+75 c; soft-tongued it lands at +50). At mf everything lands at
  +25 c, and seven of the nine joins land as played.
- **There is a ceiling as well as a floor.** At mf a slur up overshoots when the lips are too
  high: E4 to G4 slurred lands as played and at +25 c, and goes on to the partial above (+194 c)
  from +50 c; at p F4 to G4 tongued does the same at +100 c.
- The slur down A4 to G4 stays on A4 from +50 c at both dynamics, as on the linear bore, where
  the dip with its new room brought it down (`e1f`; not repeated steepened).
- So no one number serves every note and breath: the window is 25-50 c wide at the top and it
  moves with the dynamic. That is the case for reading it per note and breath with the
  neighbour ringing (item 1 above) instead of adding a constant.

## Problem 2. The pedals

### The pp is the grid's floor (`e6_pedal_soft.py`, `e6b`: linear bore, 2-3 s notes from silence)

The pedal lip as it is, breaths under the grid's 0.5 x; the softest cell in tune (30 c) and
steady, the period checked by autocorrelation:

| breath x the mf law | B flat 1 (his pp 72.1 dB) | G sharp 1 (his B flat 1 72.1, his G1 68.2) |
|---|---|---|
| 0.15 | **72.8 dB, -2 c** (mass x 0.5, tension 1.2) | **69.9 dB, -6 c** |
| 0.20 | 77.1, -4 c | 75.1, -10 c |
| 0.25 | 76.0, -15 c | 73.8, -22 c |
| 0.30 | 79.9, -22 c | 75.7, -6 c |
| 0.40 | 82.7, -6 c | 78.8, +16 c |
| 0.50 (the grid's first) | 80.5, -18 c (the stored path's pp, nearer 0 c: 88.3) | 78.7, -25 c (stored: 85.0) |

- 0.15 x is 129 Pa on B flat 1, 2.2 Pa/Hz: low against players' 4-8 Pa/Hz, as the door lip is
  everywhere. At 0.12 x it plays 69.5 dB at -20 c and at 0.10 x 66.7 dB at -36 c: no cliff down
  to 67 dB.
- So the first regime's inverse bifurcation, which would forbid a soft pedal, is not what
  limits ours. (It is real in the one-mode trombone model: regimes 1-3 "emerge through inverse
  Hopf bifurcations", Mattéoli et al. 2021 Sec. 4.2, and their thresholds are "too low for the
  first regimes" against players, Sec. 3.2.)
- A narrower opening is no help: 17.5 mm reaches 73.7 dB at -21 c (0.2 x), 13 mm nothing under
  75.6 dB.

**The change:** `PEDAL_GRID_BREATHS` from 0.1 x, tensions to 1.25, the same grid and path again
(`trombone_ends.py pedal-grid`, `pedal-path`; minutes). It is a fit inside the model, no engine
change.

### What the level alone hides

- **His soft pedal is flat, ours is in tune.** B flat 1 -40 c at pp and -20 at ff, G1 -37 at pp
  (re A 443, where his middle register is within 4 c). A pedal has no resonance of its own; it
  sits where resonances 2, 3, 4 pull it, and his second is some 43 c flatter than ours (problem
  3). I would not tune the pedals' pitch before the bore is the 88H's.
- **The tone.** His pp B flat 1 has harmonics 1-4 within 3 dB of each other and the 10th 13 dB
  down. Ours at 0.15 x has harmonics 1-9 6-14 dB under the 10th (583 Hz), which is at our
  mouthpiece's own resonance (570 Hz alone). A measured cup puts that resonance near 460-500 Hz
  with less height. Read on the sound power as one signal against his 32 microphones' mean, so
  a flag, not a measure: compare again on the new mouthpiece.
- **G1 to E1.** His G1 at ff is 100.6 dB in tune, ours 78.8 dB at every dynamic. The pedal lip
  was optimized on B flat 1 (T9), and a pedal leans on resonances 2 to 4, the ones problem 3
  moves. Check after the bore: the pedal probe and grid on G1 to E1 again. If they still fail,
  the lip is next (below).
- **The pedal lip is a flap.** A quarter of the mass law and 25 mm give an opening 10 mm tall at
  half the mf breath, 237 mm² through a mouthpiece whose throat is 38.5 mm². It plays, but it is
  not a lip, and it is why the mass has to rise with the breath. A sourced pedal embouchure
  does not exist in what I found; what does exist is the open area's size on low notes
  (Bromage, Campbell & Gilbert 2010, Acta Acustica 96: trombonists' lips filmed over the
  register; provisional: model knowledge that it covers low notes, the paper is not in
  `cache/`). The check: fetch it, and hold the pedal lip's greatest opening to its largest
  measured area when the pedals are fitted again.

### Ranked by the cost of checking

1. The grid's breaths from 0.1 x (done here as a check; the refit is minutes).
2. The pedals again on the 88H's bore with a measured cup: pitch against his flat pedal, G1's
   loud end, the pp's harmonics.
3. The pedal lip's opening against Bromage 2010's areas.

## The order I would work in

1. The edge margin on the top's paths (problem 1, item 1): player and fit only, today's bore.
   It is the one change that both lands the joins and matches the reference's pitch.
2. The pedals' grid from 0.1 x (problem 2, item 1): minutes.
3. The 88H's bell solved and the whole 88H checked by transfer matrices against Fig. 8.3 and 8.4
   (problem 3's check): about 6 min of solving, no fit moved.
4. The user's call: the bore replaced by the 88H with a measured-size mouthpiece, and the whole
   fit again. It answers problem 3, takes 4-5 dB off the top's peaks, and moves the pedals.
5. Only then the lip (the opening's area, the thresholds, the pedal's flap), on the new bore.

Not proposed: any change to the wall loss, to the lips' Q, or a tongue gesture fitted to a join.

## What was run

All with `.venv/Scripts/python.exe docs/fable/trombone_ends/<script>`; results in the JSON of
the same name beside it. `common.py` holds the helpers.

| script | what | cost |
|---|---|---|
| `e1_seed.py` | the player's joins with a 10 ms timeline of tongue, breath, lips, slide, cup pressure | a few steepened takes |
| `e1b_which.py` | F4 to G4 with one change: the bore linear, the stop longer, a puff | 24 steepened takes |
| `e1c_slot.py` | nine joins (tongued, slurred, soft-tongued) at p and mf, the lips 0-100 c higher, steepened | 90 takes, six at a time, about 10 min |
| `e1g_steep.py` | six of those joins at +0 / 25 / 50 c, steepened | 18 takes, 2 min |
| `e1d_stop.py` | five joins at pp, p, mp with the stop, the puff and the lips changed, linear | 195 takes, 2 min |
| `e1e_slurs.py` | six slurs at pp, p, mp, slurred and soft-tongued, the lips 0-75 c higher, linear | 144 takes, 1 min |
| `e1f_down.py` | three slurs down with the lips higher and a dip of 0-100 c at the join, linear | 90 takes, 1 min |
| `e2_free_buzz.py` | the lips on 60 m of slide bore: do they buzz without a reflection | 48 runs |
| `e3_res2.py` | our bore and the 88H's parts spliced, transfer matrices | seconds |
| `e4_sens.py` | G4 after F4 over tension and breath for 16 lip and cup variants, linear | 1 400 runs, 12 min |
| `e5_mouthpiece.py`, `e5b_popping.py`, `e5c_cup12.py` | peak heights, the Helmholtz resonance, a measured-size cup on both bores | seconds |
| `e6_pedal_soft.py` | two pedals under the grid's breath floor over mass, tension, width | 900 runs, 8 min |

`e6b_pedal_tone.json` (five pedal cells' harmonics and openings) came from an inline run of
`e6_pedal_soft.py`'s cell with 3 s notes; it has no script of its own.

Limits: one draw a take and nothing random; the bell in every transfer-matrix check is a
radiating piston at the mouth, not the boundary-element bell (differences between bores are
what is read, not absolutes); the measured-size mouthpiece is a sketch held to two numbers.

## Sources

- Braden, "Bore optimisation and impedance modelling of brass musical instruments", PhD thesis,
  Edinburgh 2006 (`cache/brass/sources/trombone/`, `data/datasheets/braden_2006_trombones.json`):
  Table 5.1, Fig. 8.3, 8.4, 9.5, section 7.2.2, Experiment VII, Appendix E (the 5AL).
- Campbell, Gilbert & Myers, The Science of Brass Instruments, Springer 2021, the Denis Wick
  7AL's 12 cm³, 535 Hz, Q 23, 460 Hz; as given in Woodhouse, Euphonics 11.5.2, web:
  https://euphonics.org/11-5-2-modelling-a-brass-mouthpiece/ (the book itself not seen).
- Mattéoli, Gilbert, Vergez, Dalmont, Maugeais, Terrien & Ablitzer, "Minimal blowing pressure
  allowing periodic oscillations in a model of bass brass instruments", Acta Acustica 2021,
  web: https://arxiv.org/abs/2112.08751 (Table 1, Sec. 3.2, 4.2).
- TU Berlin anechoic microphone array database, tenor trombone (`reports/brass/trombone/tuberlin.json`).
- Boutin, Fletcher, Smith & Wolfe, JASA 137(3) 2015; Bromage 2007 (thesis, Fig. 4.28(b));
  Fletcher & Tarnopolsky, JASA 105(2) 1999; Hofmann & Goebl 2014; Lisboa et al., SMC 2023;
  Myers 1998: as cited in `lips.py`, `trumpet_player.py` and TROMBONE_PLAN.md, not re-read here
  except Fletcher & Tarnopolsky's abstract.
- Throat sizes, retailers' figures as a web search returned them (the pages not opened): the
  Denis Wick 5AL's 7.30 mm, web: guitarcenter.com's Denis Wick Classic series listings; the Bach
  6 1/2 AL's 6.63 mm, web: https://www.thomann.co.uk/bach_350_posaunenmundstueck_6_12al.htm
- Not reached: Velut, Vergez, Gilbert & Djahanbani 2017 (HAL refused the fetch; its lip values
  are quoted from Mattéoli's Table 1).
