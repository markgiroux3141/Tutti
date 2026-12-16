# The clarinet's backlog (2026-12-16)

Written when the clarinet was put down for now (the user, 2026-12-16: "I think we can be done with
the clarinet for now ... write up a doc of backlog items for it that I can pick up later"). Every
item names where its numbers and history live; read that before starting. CLAUDE.md's clarinet
bullet is the state of the instrument; this is what is left.

**Where it stands.** The designed Y250 (four switched register vents, written B4's vent 4.0 mm),
Dalmont's embouchure, the players' pressures, the holes sealing softly. The player
(`tutti/woodwind/clarinet_player.py`, Rust `crates/tutti-woodwind/src/player/`, to the bit, frozen in
`config/woodwind/clarinet/player.json`): the fitted marks, the practised crossing of the break, the
evening, the soft end, and since 2026-12-16 the practised lip (the clarion in tune at every
dynamic). In the composer's session and app, and in the room (WR4, WR5). The deep reed is closed for
this instrument (the user: "buzzy", CLARINET_DEEP_REED_PLAN.md C-012).

Ordered by what each costs, cheapest first inside each group.

## Renders and the ear (no new physics)

1. **Re-render K. 622 with the lip.** `scripts/woodwind/clarinet_mozart_k622.py` (45 takes,
   reports/woodwind/mozart_k622/) and the no-tongue takes (`clarinet_k622_gentle.py`) were last played
   before the lip; only the Adagio in the room is lipped (reports/rooms/k622_adagio/lip/). Keep the
   heard files the user asked to keep (mozart_k622/adagio_no_tongue/, gentle/first_heard/).
2. **The room's levels.** `scripts/rooms/wind_levels.py` again (the lip moved the clarion's p up
   ~1 dB; ff unchanged within 0.1 dB, so the gain should hold). In K. 622's Adagio the clarinet sits
   ~8 dB too loud against the strings at p (reports/rooms/k622_adagio/README.md): a mix call, or the
   strings' soft end (their pp-ff is 15-17 dB against the players' 23-35).
3. **Sets awaiting the ear:** the clarinet alone and in the quintet in the room (reports/rooms/clarinet/,
   WR5); the player's wander at half size (reports/woodwind/mozart_k622/human/, C-009).

## The player (Python and Rust to the bit, `player.json` re-frozen)

4. **The evening at the soft end.** After two passes on the lipped player, notes at p sit 0.44 dB rms
   off their neighbours' line (without the lip 0.36), at pp 1.07 with one note 3.3 dB off
   (reports/woodwind/clarinet/lip/README.md "The lipped evening"). A third pass, or the evening
   measured at the settle's own velocities under 0.
5. **Notes the lip doesn't reach** (reports/woodwind/clarinet/lip/table.txt): F5 6-10 c sharp, the A4
   above the break 5-12 c flat at mf-ff (a firmer lip pinches it: a looser embouchure at the start for
   that note?), the soft chalumeau and throat notes F#3 / A#3 / B3 / G4 11-19 c sharp at pp and
   under (a looser lip dies there). Notes are named as they sound.
6. **Move the K. 622 script's own gestures into the player:** its trills, grace notes and portato,
   the no-tongue player's phrase starts and repeated-note pulse (`clarinet_k622_gentle.py`), the
   wander (`clarinet_human.py`). Until then the session's clarinet has none of them.
7. **A trill across the break** spends 41-44 % of its cycle on the upper note against the fitted 52 %
   (CLARINET_DEEP_REED_PLAN.md "What is left").
8. **Older player items:** the phrase bench's E4 squeak (its player fix, CLARINET_DEPTH_PLAN.md); the
   breath's taper by ear; the flutter half as deep as the Philharmonia clarinettist's.
9. **Not built:** double tonguing; pitch bends and the glissando (now possible: the lip is a live
   control per sample; a bend is a lip track, the depth a measurement of the reach,
   reports/woodwind/clarinet/lip/map.json); slap tongue, subtone, multiphonics.

## The instrument (an engine change: Python reference, Rust, freezes, caches re-fit)

10. **The clarion's slow tongued start:** attacks 4-5 times a player's in periods (B4-C6 63-110 ms
    against 14-29), staccato failing from 6-8 notes a second. Not the reed's (C-012), not the attack's
    strength (C-016). The cheap check first: the same notes with the vent's size and place moved and
    the register key's timing (CLARINET_DEEP_REED_PLAN.md "What is left").
11. **Written B4 tongued late at every rate** (the lower vent; `lvre` the candidate there).
12. **The loud end:** pp-ff 20.6 dB through the session against Weinzierl's clarinettists' 33. Not the
    lip's (a looser lip adds 0.3-0.7 dB; with the breath at Fuks & Sundberg's 5.6 kPa 1.5 dB). What is
    left is the reed or the bore, a real investigation (docs/woodwind/CLARINET_RANGE_HANDOFF.md).
13. **The tone:** 8-12 dB under Iowa above 8 kHz at mf and ff; the pp 7 dB too bright at 4-8 kHz; the
    low chalumeau's softest note 2-7 dB louder than the player's (C-002).
14. **D3 / D#3 (sounding) 18-27 c flat** at every dynamic (the bore; no lip reaches them).
15. **The tongued attack's click** (WOODWIND_PLAN.md "The fingers' clicks").
16. **No altissimo:** the range stops at written C6 (a vocal-tract resonance was the candidate,
    WOODWIND_PLAN.md).

## The user's own (CLARINET_MEASUREMENTS_PLAN.md)

17. The user owns a clarinet: the home measurements CM0-CM17 (reed, mouthpiece, airway, breath,
    recordings) would replace provisional values where they feed in.

## Closed, do not reopen unknowingly

- The deep (shell) reed: heard worse, "buzzy" (C-010 to C-012).
- A stronger tongued attack for the clarion: falsified (C-016).
- A lip held from a note's start: slows the clarion's tongued start (Bb5 0.5 s); the player firms it
  after the start (reports/woodwind/clarinet/lip/README.md).
