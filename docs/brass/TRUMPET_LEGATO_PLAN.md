# The trumpet's legato: note changes without the hole

2026-12-11, a brainstorm with the user, written up for later; nothing run. The user: the note
changes "aren't as fluid as an actual trumpet. There's a very clear moment where the sound
completely cuts off and the next one sounds instead of a more legato sound."

**Status: planned, nothing run.** Start at L1, which needs no change to the instrument. Each step
is a few two-note renders with the join bench (`scripts/brass/trumpet_join_bench.py`), so the work
is cheap. Still, run it on an idle machine, not beside other sessions.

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

## Sources

- TRUMPET_PLAN.md TP5 "What real trumpeters do", "Noisy joins", "The joins, predicted before
  measuring", "The joins, measured" (the measures, URMP and PHENICX numbers, the variants tried).
- Widholm, Forum Acusticum 2005: a horn's valve slur, ~15 ms noise band.
- Hruška et al., Vienna Talk 2015: a trumpeter's lips oscillating past the tone's end.
- Hofmann & Goebl 2014 (alto saxophone, sensor reed): the tongue's contact in portato 25.5 ms,
  SD 4.1, https://www.frontiersin.org/articles/10.3389/fpsyg.2014.00690/full
- `brass.port_areas`, `brass.VALVE_*`, `trumpet_player.Habits` (the code as of 2026-12-11).
