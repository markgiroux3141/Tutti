# The trumpet's legato: note changes without the hole

2026-12-11, a brainstorm with the user, written up for later; nothing run. The user: the note
changes "aren't as fluid as an actual trumpet. There's a very clear moment where the sound
completely cuts off and the next one sounds instead of a more legato sound."

**Status (2026-12-13): L0-L5 run, `legato40` adopted by ear** ("Results" below). The hole was
measured (31 ms and -28 dB where a professional's tenuto has 14.5 ms and -17 dB). The fix is the
soft tongue: a tongued note inside a line played as a slur with a deeper dip of the breath, on
fingers of 20 / 30 ms. The user heard the depths 0.4 / 0.6 / 0.8 against the old join: "legato
40 is the best, it's the smoothest". It is `trumpet_player.LYRICAL` now (`legato_ease` 0.4, the
fingers, the slur's dip 0.15); the other renders are deleted, and the bench keeps the old
habits as its base (`trumpet_legato.OLD`) so its tables reproduce. Hypothesis 1 was wrong
(faster pistons are noisier); a leak is not a lever; L6 was not needed. Not done: the URMP
pieces re-rendered on it.

The plan as written on 2026-12-11 follows; each step is a few two-note renders with
`scripts/brass/trumpet_legato.py`.

## How a real trumpet changes notes

- **The valve.** Each valve is a piston with ports drilled through it. With the valve up, the air
  goes straight through. Pressed, it goes round an extra loop of tubing, which lowers the pitch.
  The stroke is about 17-18 mm. Partway down, both paths are partly open (the "half-valve" sound
  players use as an effect).
- **In legato the air never stops.** The lips keep buzzing. The old tube's standing wave rings
  down over about Q / (pi f), ~30 ms at 400 Hz for the trumpet's Q of 36-38 (Fable 2.2). The new
  tube's wave builds up meanwhile and pulls the lips onto the new note. The overlap of the dying
  note and the growing one is what sounds smooth.
- **There is a short mess.** A horn's valve slur has a ~15 ms noise band between the notes
  (Widholm, Forum Acusticum 2005). One trumpeter's lips kept oscillating after the tone ended
  (Hruška et al., Vienna Talk 2015). A room covers much of the join.
- **Players snap the valves.** Brass teaching drills fast, decisive valves for clean slurs, so the
  half-valve moment is too short to hear (provisional: model knowledge, pedagogy; no measured
  piston stroke times exist, TRUMPET_PLAN.md "The joins, predicted before measuring"). Lyrical
  playing mostly uses a soft "da" tongue that dips the air without stopping it: URMP's lyrical
  parts are 45 % legato-tongued, 41 % detached, 10 % slurred (TRUMPET_PLAN.md TP5).

## What ours does

The default player, `trumpet_player.LYRICAL` (TRUMPET_PLAN.md "Noisy joins" and "The joins,
measured"):

- **The tongue seals.** Every tongued note inside a line gets a full seal (`tongue_depth` 1.0)
  of 30 ms (`stop_s`).
- **The valves move inside the silence.** The pistons arrive 2 ms before the tongue opens
  (`valve_margin_s`).
- **A ~45-50 ms hole.** The seal's 30 ms plus the new note's 15-20 ms build-up before it is
  audible. The join dips -24 dB.

**This was a deliberate choice.** Valves moved under a sounding note gave -20 dB of energy between
the harmonics and +5 dB high-frequency bursts (URMP's lyrical parts: about -31 dB, +1.4-2.1 dB).
The seal hid that noise. The dip was fitted to dry orchestral professionals (PHENICX-Anechoic:
-26 dB, articulated playing), not to URMP's lyrical players (-10 to -14 dB, partly the booth
filling the gaps). So the default plays detached, and slurred valve changes stay noisy in every
variant tried.

The real problem is the slurred valve change: if it were clean, the player wouldn't need the hole.

## Why our slurred valve changes are noisy: hypotheses, likeliest first

1. **Slow, staggered pistons.** `brass.VALVE_*` came from the flute's keys (provisional): press
   12 ms, release 18 ms, each finger late by up to 10 ms (`VALVE_BIAS_S`), plus 3 ms of jitter
   and a 15 % speed spread. A two-valve change can spend 20-30 ms in half-valve states.
2. **The half-valve nearly blocks the tube.** The ports are circles of the bore's radius (5.82
   mm) over an 18 mm stroke (`brass.port_areas`). Both paths are partly open between 35 % and
   65 % of the stroke. At mid-stroke each is 12.5 % open, so 25 % of the bore in all (computed
   2026-12-11 from `port_areas`). Real valves look the same on paper, but they pass this point
   quickly. They also leak around the piston, so they never shut fully. Ours seal perfectly.
3. **The lips may not buzz on their own.** If the door lip needs the tube's feedback to keep
   going, it collapses in the blocked moment and has to restart, which is a click. Unverified.
4. **The lips retune at the wrong moment.** In a slur the lips retune from the note's onset over
   `slur_s` (40 ms, at most 0.2 of the note), not timed to the piston crossing mid-stroke. A player
   sets the lips as the valve lands.
5. **The bore's nonlinearity sharpens the bursts.** The steepening makes about 6 dB of the 8-16
   kHz bursts at mf (TRUMPET_PLAN.md "Noisy joins"), so any mess sounds harsher.
6. **The renders are dry.** No room yet (the room engine is still in VST Experiments).

## Steps

All measured with the join bench's existing measures: the off-harmonic peak, the 8-16 kHz burst,
the dip, and the pitched share of the spacing. The targets are URMP's lyrical parts and
PHENICX's dry players, as in TRUMPET_PLAN.md "The joins, measured". Renders loudness-matched at
-20 LUFS for the ear; the ear is final.

**Cache warning.** `brass.py` is hashed by the code-keyed caches (the trumpet's tunings, `lip_soft`;
CLAUDE.md "Caches keyed on code"). Editing `VALVE_*` there re-fits on next use. Patch the module's
values at run time from the bench instead, and set them in every worker of the process pool (the
cello's lesson: a study that switches a module setting in a pool must set it on every job).

- **L0. Hear the hole.** Render one valve pair (F4 <-> G4, open <-> 1+2) and one partial pair
  (F4 <-> Bb4), as today, beside URMP's lyrical joins, so the user's "cut off" is pinned to
  numbers.
- **L1. A legato tongue on lyrical lines.** `tongue_depth` 0.5 already exists. On the chromatic
  line it was clean at p / mf and lost one F4 at f (TRUMPET_PLAN.md "Fable's 'not run' checks"),
  but its joins were measured only before the door's fit, by `trumpet_diag/join_noise.py`
  (-16 to -18 dB on the valve change; -7.4 on the partial, worse than the seal). Measure it with
  the join bench on today's player at 0.3 / 0.5 / 0.7, with a shorter `stop_s`. If it is clean, the legato tongue
  becomes the default for lyrical lines (marked slurs and legato), the full seal for detached
  ones. No change to the instrument.
- **L2. The control: ideal pistons.** `brass.perform(ideal=True)` moves every piston in 0.3 ms
  (and retunes the lips at once). It has never been run on the door's joins. Run slurred valve
  changes with it. If they come out near URMP's -31 dB, the instrument is fine and the fault is
  the fingers' timing (go to L3). If they are still noisy, the fault is in the instrument (go to
  L4-L5).
- **L3. Fast, synchronised fingers.** Sweep press 3-8 ms, the stagger (`VALVE_BIAS_S`) 0-10 ms,
  the release 6-18 ms, on slurred and legato-tongued valve changes. Find the slowest fingers that
  stay clean. Provisional (no measured stroke times). If a search turns up measured piston
  timings (high-speed video, valve-sensing trumpets), use those instead.
- **L4. The lips' timing in a slur.** Start the lips' retune at the piston's mid-stroke instead
  of the note's onset, and sweep the offset ±10 ms.
- **L5. The piston's leak (a physics change: options to the user first).** A clearance gap
  around the piston, so neither path ever closes completely, as a small parallel area on both
  paths. Bring sourced clearance figures and the numbers from L2-L4 before touching
  `port_areas`.
- **L6. Does the lip buzz on its own?** If L2 is still noisy: run the door lip against a tube
  that loses its resonance for 10-30 ms (a blocked column), and see whether it keeps oscillating
  or dies. Compare with Hruška 2015's lips oscillating past the tone's end.

Then the pieces: the URMP lyrical parts (Ode, Jesu, Air, Arioso) with the new default, heard by
the user. Later, with the room ported, the same pieces in a room, since URMP's smooth joins are
partly the booth.

## Results (2026-12-13, branch `trumpet`)

`scripts/brass/trumpet_legato.py` (-> `reports/brass/trumpet/legato/`): five two-note lines
(`valve` F4 <-> G4, `valve1` Bb4 <-> A4, `valve3` C4 <-> D4, `partial` F4 <-> Bb4, `cross`
G4 <-> Bb4), tongued or slurred, p and mf. Per join: the **hole** (how long the level sits 12 dB
or more under the quieter held note, a 3 ms level every 1 ms), the dip, the energy between the
harmonics, the 8-16 kHz burst, whether the new note lands. The fingers are the trumpet's own now
(`trumpet_player.Habits.valve_*`, defaults `brass.VALVE_*`), so a study moves them without
touching `brass.py`.

### L0. The hole, in numbers

| | hole (12 dB) | hole (6 dB) | dip | between the harmonics | 8-16 kHz burst |
|---|---|---|---|---|---|
| ours, tongued (the default) | 31 ms | 45 ms | -28 dB | -23 dB | +3 dB |
| ours, slurred | 0 ms | 15 ms | -9.5 dB | -20 dB | +7 dB |

The Philharmonia trumpeter (one player, a fairly dry room; `scripts/brass/trumpet_articulations.py
refs`, a note sounding within 12 dB of its own held level): a **tenuto** note sounds 0.97 of its
spacing and dips 16 dB before the next; a **tongued slur** 0.90 and 21 dB; nonlegato 0.69 and
33 dB. So the default's 31 ms is about a professional's tongued slur in length, but it goes to
silence (-28 dB) where his tenuto only dips 16 dB: the tongue never seals in his connected
playing.

### L2. The control: ideal pistons are worse, not better

Every piston moved in 0.3 ms with no stagger (`ideal`), slurred:

| | between the harmonics | 8-16 kHz burst |
|---|---|---|
| today's fingers (press 12 ms, release 18 ms, up to 10 ms apart) | -20 dB | +7 dB |
| ideal pistons | -8 dB | +38 dB |
| ideal pistons and lips that retune in 3 ms | -6 dB | +40 dB |

**Hypothesis 1 is wrong.** A piston that switches the tube at once under a blown note is a click
(the old standing wave meets a different tube in one step). The fingers' slowness is not the
fault; if anything a slower, smoother change is cleaner. The plan's fork ("if ideal pistons come
out near URMP's -31 dB the fault is the fingers' timing") resolves the other way: go to the
instrument and the player's breath (L4-L6), and test slower fingers.

### L1. A legato tongue removes the hole but is as noisy as a slur

`tongue_depth` x `stop_s` on the tongued lines (the pistons moving under the dipped breath):

| depth, stop | hole (12 dB) | dip | between the harmonics | burst |
|---|---|---|---|---|
| 1.0, 30 ms (the default) | 31 ms | -28 dB | -23 dB | +3 dB |
| 0.7, 30 ms | 30 ms | -22 dB | -20 dB | +7 dB |
| 0.7, 20 ms | 19 ms | -19 dB | -20 dB | +8 dB |
| 0.7, 10 ms | 7 ms | -15 dB | -17 dB | +7 dB |
| 0.5, 20 ms | 3 ms | -14 dB | -18 dB | +9 dB |
| 0.5, 10 ms | 0 ms | -11 dB | -17 dB | +8 dB |
| 0.3, 10 ms | 0 ms | -8 dB | -18 dB | +8 dB |

Every note lands in every variant. A tongue of 0.7 for 10 ms is his tenuto's dip (-15 against
-16 dB) with a 7 ms hole; 0.7 for 20 ms his tongued slur's (-19 against -21). What they cost is
the join's noise: 3-6 dB more between the harmonics and +4 dB of burst over the sealed tongue.

### The targets: real players' joins by kind

`trumpet_legato.py refs` (-> `refs.json`), measured exactly as the renders are. URMP's joins are
sorted by `tutti.performance.articulation` (detached, legato-tongued, slurred); the Philharmonia
trumpeter's by the exercise's name. Medians:

| | joins | hole (12 dB) | hole (6 dB) | dip | between the harmonics | burst |
|---|---|---|---|---|---|---|
| URMP lyrical, legato-tongued (a treated booth) | 429 | 0 ms | 15 ms | -10 dB | -33 dB | +1.4 dB |
| URMP lyrical, slurred | 110 | 0 ms | 0 ms | -5 dB | -30 dB | +2.0 dB |
| URMP lyrical, detached | 488 | 78 ms | 94 ms | -37 dB | -29 dB | +1.4 dB |
| Philharmonia tenuto (one player, fairly dry) | 46 | 14.5 ms | 38 ms | -17 dB | -36 dB | +1.8 dB |
| Philharmonia tongued slur | 41 | 37 ms | 62 ms | -22 dB | -31 dB | +1.4 dB |
| Philharmonia nonlegato | 83 | 70 ms | 82 ms | -28 dB | -19 dB | +5.2 dB |
| **ours, tongued (the default)** | | **31 ms** | **45 ms** | **-28 dB** | **-23 dB** | **+3 dB** |
| ours, slurred | | 0 ms | 15 ms | -9.5 dB | -20 dB | +7 dB |

So the user's "cuts off" is measured: our connected join is as deep as his nonlegato. The
target for a lyrical line is his tenuto, the dry one: a hole of about 15 ms, a dip of about
-17 dB, and a join 10-15 dB cleaner than any of ours. URMP's detached joins fall 37 dB inside
80 ms, so its booth fills little of a 30 ms hole: its legato-tongued joins really are shallow.
(PHENICX's split by kind is not usable: its note times are score-aligned, and the three kinds
all read as 90-110 ms holes.)

### L3. Slower fingers are cleaner

Slurred, press / release / the stagger between fingers (ms); the jitter 1 ms:

| fingers | between the harmonics | burst | dip |
|---|---|---|---|
| 3 / 5, together | -16 dB | +20 dB | -9 dB |
| 5 / 8, together | -17 | +13 | -9.5 |
| 8 / 12, together | -18 | +9 | -9 |
| 12 / 18, together | -19.5 | +6 | -9 |
| 12 / 18, up to 10 apart (today) | -20 | +7 | -9.5 |
| 16 / 24, together | -19.5 | +5 | -9 |
| **20 / 30, together** | **-22** | **+1** | -10 |
| 20 / 30, up to 3 / 6 apart | -22 / -21 | +2 / +1 | -10 |
| 30 / 45, together | -21.5 | -2 | -11 |

The burst falls steadily with the stroke's time and meets the players' +1.4 to +2.0 dB at
20 / 30 ms. The stagger between fingers hardly matters. No published stroke time exists (two
more searches, 2026-12-13: only lip-slur studies, e.g. Logie et al., DAGA 2009), so the value is
a fit to the players' joins: `design: fitted (the slowest stroke whose slurred burst is the
players')`. A real piston's 17-18 mm in 20-30 ms is a finger at 0.6-0.9 m/s, which is plausible
(provisional: model knowledge).

### L4. The fingers' timing in a slur

With the 20 / 30 ms fingers, the mean mid-stroke placed after the note's onset
(`Habits.slur_valve_mid_s`; today the strokes start at the onset, so their middle is at 10-15
ms; the lips retune over 40 ms from the onset):

| mid-stroke at | between the harmonics | burst | the F4 <-> G4 pair alone |
|---|---|---|---|
| 0 ms | -22 dB | +3 dB | -24 dB |
| today's start at the onset | -22 | +1 | -24 |
| **+20 ms** | **-23** | **+1** | **-26** |
| +30 ms | -23 | -1 | -29 |
| the lips starting 10 ms late (`slur_lip_start_s`) | -20 | +2 | -21 |

The pistons crossing as the lips are halfway through their own move (+20 ms) is the cleanest
that still sounds on the beat. Hypothesis 4 holds weakly (1-3 dB).

### The breath through a slur

`slur_ease` (the breath eased by this share through the slur; today 0.3): 0 gives a dip of -6 dB
with no 6 dB hole at all (URMP's slurs: -5 dB, 0 ms), 0.3 a dip of -9.5 dB and a 15 ms hole at
6 dB, 0.5 -13 dB and 30 ms. Not eased, the join is 1-2 dB noisier. A slur's dip is the player's
choice, and the real one is shallower than ours.

### L5. A leak around the piston: not as an opening

A clearance modelled as an opening that never closes (2 / 5 / 10 % of the port's area on both
paths, a bench patch of `brass.port_areas`): the held notes break. At 0.2 % a held F4 loses
3 dB and goes 10 c sharp; at 2 % F4 and G4 fall ten semitones to another regime, 12 dB down. An
opening of that size into a loop is a strong side branch in this network, where a real
clearance (some tens of micrometres around a 17 mm piston: provisional, model knowledge) is a
thin viscous film that passes almost nothing. So a leak is not a lever, and a real one would
need a film's resistance, not an orifice. Dropped.

### The bore's steepening

Slurred on the linear bore (`nl` 0): the burst +5.5 dB against +6.6, between the harmonics the
same. Hypothesis 5 is a small part (1 dB of the burst at p / mf).

### The legato tongue as a tongue: its burst stays

With the 20 / 30 ms fingers under a tongue that closes 0.5-0.85 of the way: the burst stays at
+6 to +8 dB and the energy between the harmonics at -18 to -23 dB, whatever else is changed:

- the pistons' timing (as today, their mid-stroke 10 ms before the tongue opens, as it opens,
  20 or 30 ms after; the tongue's own lead 20 or 0 ms): no change;
- the tongue's edges (closing in 4 / 10 / 20 ms, releasing in 12 / 20 / 30 ms, a stop of 0 /
  5 / 10 ms): no change.

A trace of one join (`reports/brass/trumpet/legato/listen/*_trace.npz`): the 8-16 kHz band
jumps 6-8 dB while the tongue closes (the lips' opening collapses from 1.4 to 0.8 mm in 10 ms),
and again by 11-14 dB 30-50 ms after it reopens, with the level back and the cup's pressure
normal: the lips swing wider for a few cycles after the air returns at once.

**The burst measure was also wrong for unequal notes** (`burst_db`, from `join_noise.py`: the
band's peak re the new note's own band level, so a step down from a brighter note read as a
+20 dB burst of the old note's brightness). The table has a second measure since, `flash_db`:
the 8-16 kHz band's peak (a 5 ms level, -60 to +80 ms) re the brighter of the two held notes.
The players by it: URMP's lyrical joins +1.3 to +1.9 dB, the Philharmonia tenuto -1.7, his
tongued slur +1.7, his nonlegato +8.8.

### The soft tongue: a slur with a deeper dip (the candidate)

What a "da" does to the air is dip it, and the one clean join found is the slur with slow
fingers. So a tongued note inside a line is played as a slur is (the lips retune over 40 ms as
the pistons cross, mid-stroke at +20 ms), with the breath eased further than a slur's and back,
and the tongue left open. Slurred lines with the breath eased by a share (`slur_ease`; 20 / 30
ms fingers, mid-stroke at +20 ms):

| eased by | hole (12 dB) | hole (6 dB) | dip | between the harmonics | flash |
|---|---|---|---|---|---|
| 0.15 | 0 ms | 6 ms | -9 dB | -21 dB | |
| 0.3 | 0 | 14.5 | -11 | -23 | +2.8 dB |
| 0.5 | 4 | 28 | -14 | -25 | |
| 0.6 | 12 | 31.5 | -16 | -26 | +5.4 |
| 0.7 | 17.5 | 34.5 | -19 | -25.5 | |
| 0.8 | 21 | 37 | -21 | -27 | |
| the Philharmonia tenuto | 14.5 | 37.5 | -17 | -36 | -1.7 |
| his tongued slur | 37 | 62 | -22 | -31 | +1.7 |
| URMP lyrical, legato-tongued | 0 | 15 | -10 | -33 | +1.4 |

0.6 is his tenuto's hole and dip, 0.8 his tongued slur's dip (its hole 21 ms against his 37),
0.3-0.4 URMP's legato tongue. The deeper the dip, the cleaner the join between the harmonics.

**In the player** (`trumpet_player.py`): the soft tongue is `Habits.ten_ease` 0.6 for a tenuto
mark, `leg_ease` 0.8 for a tongued slur, and `legato_ease` for every unmarked tongued note
inside a line (None today: the tongue stops the air as before). A soft-tongued note starts
`soft_lead_s` (20 ms) early, so the dip's bottom is on the written onset. A note with a hard
mark (staccato, accents) or after a note cut short still starts from the tongue's stop.

**The candidates for lyrical lines** (`trumpet_legato.py`'s `legato40` / `legato60` /
`legato80`: fingers 20 / 30 ms up to 3 ms apart, mid-stroke at +20 ms, the slur eased by 0.15,
`legato_ease` 0.4 / 0.6 / 0.8), on the two-note lines, two seeds, every note landing:

| | tongued: hole (12 dB) | hole (6 dB) | dip | between the harmonics | flash | slurred: dip | flash |
|---|---|---|---|---|---|---|---|
| today | 31 ms | 45 ms | -28 dB | -23 dB | +6.2 dB | -9.5 dB | +6.4 dB |
| `legato40` | 0.5 | 23.5 | -12 | -22 | +4.5 | -8.6 | +3.4 |
| `legato60` | 12.5 | 31 | -16 | -23 | +5.9 | -8.6 | +3.4 |
| `legato80` | 22.5 | 37.5 | -21 | -23 | +6.0 | -8.6 | +3.4 |
| the tongue closing 0.7 for 10 ms (L1) | 7 | 20.5 | -15 | -17 | +6.3 | | |

So `legato60` has the Philharmonia tenuto's hole and dip and is as clean as today's sealed
join; today's hole is 2.5 times longer and 12 dB deeper. What stays open: every one of our
joins carries 8-13 dB more energy between the harmonics than the players' (-22 to -26 dB
against -31 to -36), and a flash of +3 to +6 dB where theirs is under +2.

**For the ear** (`trumpet_legato.py phrase`, -20 LUFS, dry and `_plate`):
`reports/brass/trumpet/legato/listen/phrase_{today,legato40,legato60,legato80}_{p,mf}.wav`, an
invented line in F with tongued notes, slurs, valve changes and lip changes. Its joins (two
seeds, p and mf; no note off pitch in any):

| | tongued: hole | dip | slurred: hole (6 dB) | dip |
|---|---|---|---|---|
| today | 36 ms | -29 dB | 14.5 ms | -8.6 dB |
| `legato40` | 4 | -15 | 2.5 | -7.3 |
| `legato60` | 17 | -20 | 3 | -7.1 |
| `legato80` | 25.5 | -25 | 2.5 | -6.8 |

**The user's ear (2026-12-13): `legato40`**, "the smoothest". Its hole is the shortest of the
three (URMP's legato tongue, not the Philharmonia tenuto's 14.5 ms). It is `LYRICAL`; the
phrase's other renders are deleted (`phrase_legato40_{p,mf}.wav` stay). Next: the URMP pieces
on it.

### What was not found

- L6 (does the lip buzz on its own through a blocked moment) was not needed: the slur with slow
  fingers never loses the note.
- Why our joins stay 8-13 dB dirtier between the harmonics than the players'. The lip change
  alone (no valve) reads -20 to -28 dB, so it is the lips' own move between two notes, not the
  valves. Part may be the measure: a pitch gliding between two notes puts energy off both
  notes' harmonics for as long as it glides (ours 15 ms, URMP's slurs 36-41 ms for the middle
  80 % of the move).

## Sources

- TRUMPET_PLAN.md TP5 "What real trumpeters do", "Noisy joins", "The joins, predicted before
  measuring", "The joins, measured" (the measures, URMP and PHENICX numbers, the variants tried).
- Widholm, Forum Acusticum 2005: a horn's valve slur, ~15 ms noise band.
- Hruška et al., Vienna Talk 2015: a trumpeter's lips oscillating past the tone's end.
- Hofmann & Goebl 2014 (alto saxophone, sensor reed): the tongue's contact in portato 25.5 ms,
  SD 4.1, https://www.frontiersin.org/articles/10.3389/fpsyg.2014.00690/full
- `brass.port_areas`, `brass.VALVE_*`, `trumpet_player.Habits` (the code as of 2026-12-11).
