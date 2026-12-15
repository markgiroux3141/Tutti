# Handoff: the clarinet, by the method that replaced the oboe (2026-12-14)

For a new session. The user's words:

- "I'd like to do something similar with the clarinet to improve it" (2026-12-14, after the oboe's deep reed
  with a per-note player was heard as "now better than the original oboe" and replaced it).
- The focus: "improving the clarinet's response (I think the old one has a little difficulty with fast
  attacks), its tone, its dynamic range, etc."

Work on a new branch, `clarinet-deep-reed`, from main, in the main folder. Today's clarinet stays the
clarinet until the user's ear says otherwise. Commit only when asked; never push unless asked.

## Read first

1. CLAUDE.md: the clarinet's and the oboe's entries ("The deep reed on the oboe"), the hard rules, the gotchas.
2. [OBOE_DEEP_REED_PLAN.md](OBOE_DEEP_REED_PLAN.md): the whole oboe story, and at its end "The clarinet,
   afterwards" with the pathway.
3. [reports/woodwind/oboe/deep_reed/README.md](../../reports/woodwind/oboe/deep_reed/README.md): the oboe's
   state, its commands, its faults.
4. [double_reed/](double_reed/README.md) OPEN A12 and A13, NEXT_STEPS "2026-12-14", LEDGER O-157 to O-182 (the
   oboe), B-195 to B-237 (the bassoon's damped lip, map, run-time lip and phrase player), X-203 (Avanzini &
   van Walstijn's clarinet reed replicated with human lips). These are the lessons; do not repeat what is
   falsified there.
5. [CLARINET_DEPTH_PLAN.md](CLARINET_DEPTH_PLAN.md) and [CLARINET_DEPTH_HANDOFF.md](CLARINET_DEPTH_HANDOFF.md):
   where today's clarinet stands against measured players; WOODWIND_PLAN.md "The fingers' clicks".

## Why the oboe's second attempt worked and its first did not

The first pass stacked a new reed, a refitted tube, a phrase player and K. 314 before the user heard any of
it; it was heard as "a synthesizer" and thrown away. The restart put the ear after every step: one held note
(D4), then five notes joined, then the range, then the piece. Keep that order. A new sound source gets a
held-note A / B for the user before anything is built on it, and tone is never traded for robustness unheard.

## Where today's clarinet stands (2026-12-03's numbers; re-measure, the fingers changed on 2026-12-06)

`tutti/woodwind/clarinet.py` on `air.py`'s bore: the designed Y250, a lumped reed with Dalmont, Gilbert &
Ollivier 2003's embouchure and the lay's roll (fitted to their Fig. 8,
`data/datasheets/dalmont_2003_fig8.csv`), the breath in players' pascals, soft-sealing holes. K. 622 508 of
508 in tune. It has no reed per note, so it is on firmer ground than the earlier oboe was: the room for the
ear to prefer a new reed is smaller, and step 1 may end the idea.

| what | ours | players | source |
|---|---|---|---|
| portato attack, 5-95 % of the envelope | 19-23 ms | 33-48 ms | Pàmies-Vilà, Hofmann & Chatziioannou 2018 |
| staccato attack | 24-41 ms | 29-38 ms | the same |
| the sound after the tongue touches | 79-129 ms | 53 ms | the same (our reed's stop is rigid, a tongue is lossy) |
| the mouthpiece's swing over the mouth pressure | 0.76-0.93 | ~0.64 | the same |
| mf - pp | 10.7 dB | 11.2 dB | Iowa MIS |
| ff - mf | 4.6 dB | 2.1 dB | Iowa MIS (our ff breath is provisional) |
| tone at mf | 5.54 dB from Iowa | | `tutti/core/reference.py` |
| phrase bench | 446 ok / 9 late / 1 wrong | | `scripts/woodwind/reed_phrases.py --inst clarinet` |

Read against the user's three complaints:

- **"A little difficulty with fast attacks" is not located yet.** By the numbers the attacks are faster than
  players', not slower. Candidates: the 9 late notes (re-tongued clarion notes, 48-56 ms), the sound
  outlasting the tongue twice as long as a player's (fast repeated notes smear into each other), the tongued
  attacks' click, the squeak. Find it before fixing it (step 0).
- **Dynamic range:** the level range matches Iowa's by measure. What the user misses may be the tone's change
  with the dynamic, or the soft end's character. Measure the spectrum's change pp to ff against Iowa, not
  only the level.
- **Tone:** 5.5 dB from Iowa at mf; the oboe's deep reed sits at 7.9 dB from its player and was preferred by
  ear, so the measure does not decide this. The ear does.

Open on today's clarinet and untouched by this work unless the user says so: the squeak's player fix, written
B4's vent, the breath taper.

## The order of work

**Step 0, the baseline and the symptom (today's clarinet, no new code in the package).** Re-measure the table
above. Write invented phrases that isolate fast attacks: one note re-tongued at 4, 6, 8, 10, 12 a second, in
the chalumeau, the throat, the clarion and the altissimo, at p / mf / f; tongued scales and arpeggios at those
speeds; staccato and portato. Screen them (`describe.py`, `audit.py`, time to speak per note, late and wrong
notes), render at -20 LUFS, and give the user a short set with the worst cases first, asking which files have
the difficulty they hear. Everything after this is judged on those phrases as well as on held notes.

**Step 1, one note by ear (the gate).** A clarinet reed as a shell on today's tube:
- one blade (`tutti/woodwind/depth/reed_shell.py` `Blade`, `Shell`) closing on the mouthpiece's curved lay,
  one lower lip as a viscous pad (the bassoon's and oboe's pad: `scripts/woodwind/bassoon_lip_follow.py`
  `TissueReed`; Gazengel 2007's lip was measured on a clarinettist), the teeth above;
- sourced: Avanzini & van Walstijn 2004's printed reed and lay (Table I, Eqs. 18-19; replicated as a bar in
  `scripts/woodwind/reed_lip_bar.py`), Ukshini & Dirckx 2020's wet clarinet reeds (the moduli, already used
  in `scripts/woodwind/oboe_reed_shell.py`), Dalmont 2003's measured static flow curve as the fit's target
  (the oboe's reed was fitted to Almeida 2007's the same way), a maker's facing chart for the lay
  (provisional until found);
- one chalumeau note and one clarion note, held, soft / medium / loud, beside today's clarinet and Iowa's
  player, plus the step 0 phrase that showed the symptom worst, on those notes.
**If the user does not hear it as better than today's clarinet, stop and say so.**

**Step 2, the map with draws.** Per note, lip force x breath (the pad's place as the third dial), at least
three draws a point; a line of in-tune knots soft to loud per note; the dynamic range and the tone's change
along it against Iowa.

**Step 3, the tube.** Refit to the reed moving only what does not carry the tone (the oboe's lesson: a refit
that moved the bore and the bell made D4 8 dB brighter at 1.8-2 kHz; the holes tune). Every note in tune
along its line. The ear on a heard note after any refit.

**Step 4, the run-time lip and the phrase player.** The oboe's player carries over
(`scripts/woodwind/oboe_shell_phrase.py`: lines, practised arrivals, `sound_s` stops and rests, `shape`,
`vib`; `oboe_shell_live.py` `take`; `oboe_shell_gesture.py`, the bench that counts an arrival over draws).
The clarinet's hard gesture is the break (written A4 to B4, the register key, the twelfth): bench it first.
Then the step 0 phrases, then K. 622 (`scripts/woodwind/clarinet_mozart_k622.py`).

## What exists and what is missing

| piece | where | for the clarinet |
|---|---|---|
| the blade as a shell, lips, the pair | `tutti/woodwind/depth/reed_shell.py` | `Blade` and `Shell` as they are; `Pair` is two blades meeting on a plane |
| the reed on a tube, in Python | `tutti/woodwind/depth/shell_reed.py` (`ShellReed`) | the reference loop |
| the loop in Rust, the run-time lip | `crates/tutti-woodwind/src/shell.rs` (`Shell`, `Live`), `tutti/woodwind/depth/shell_rust.py` | ~15 x the Python loop |
| the viscous lip pad | `scripts/woodwind/bassoon_lip_follow.py` (`TissueReed`) | one lip, not two |
| the lip's height and the pad's place per step | `scripts/woodwind/bassoon_lip_live.py` (`LiveReed`) | as is |
| the oboe's reed at its scale, fitted to a measured flow | `scripts/woodwind/oboe_reed_shell.py` | the template for a clarinet reed |
| a held note on a tube, tubes as JSON | `scripts/woodwind/oboe_shell_play.py` (`geo_of`) | the template; check that the tube it builds takes the clarinet's bore, holes and register vents |
| a note's map, its line | `scripts/woodwind/oboe_shell_note.py`, `oboe_shell_phrase.py` (`line`) | as is |
| the tube refit | `scripts/woodwind/oboe_shell_phrase.py retune --free holes`, `oboe_shell_tune.py` | as is |
| **the contact against a curved rigid lay** | nowhere | **new** |
| **the teeth and one lip instead of two lips** | nowhere | **new** |

`reed_shell.py`, `shell_reed.py`, `air.py`, `clarinet.py` and `crates/` key caches and the Rust build. Put the
clarinet's variant beside them (new files, or switches that leave the oboe and the bassoon bit for bit), and
prove it: `tests/woodwind/test_shell_rust.py`, `test_oboe_deep.py`, `test_clarinet.py`,
`test_clarinet_depth.py`. Prototype the lay's contact in Python first (a held note costs 60-90 s there). The
maps need Rust; a port is the user's call, so bring the cost when it is needed (the bassoon's took one
session and gave ~15 x).

## Lessons that cost the most to learn

- **A tongued run is one draw.** Round-off decides the start. Count every result over draws (three or more)
  and never judge a setting on one run.
- **A note's point belongs in the true middle of its band**, not at its edge (the oboe's softest D4 beat at
  the edge; a tongued C#4 died one cell from silence).
- **Low notes can have silence as a second stable state** at their playing point. On the oboe about 2 300
  takes of gestures did not get leaps down past 9 in 10. If the clarinet shows the same, report it and stop
  searching gestures; the lever is the band's width.
- **The substeps matter:** the oboe needs 8 (4 ring at the start), the bassoon 2. Check the clarinet's before
  any map.
- **Human performance is the target.** Attacks aimed at Pàmies-Vilà's measured players and no further;
  better than a player is a fault too.
- **The user listens to renders as they land.** Screen fast, or say which files are unscreened.
- Per-note embouchure is the method. A reed per range or per note was allowed for the oboe "as long as the
  interpolation between notes for things like slurs remained real sounding"; ask before assuming it here.
- Never edit a script a running batch imports. `OPENBLAS_NUM_THREADS=1` for batches, not for
  `test_shell_rust.py`.

## References on disk

`real instrument samples/Iowa MIS Bb clarinet/` (anechoic, pp / mf / ff; `tutti/core/reference.py`),
`URMP_woodwinds/` (clarinet parts in ensemble pieces; check what is extracted), `Philharmonia woodwind/` and
`Bach10/` (zips; check for the clarinet). The user owns a clarinet and offered home measurements
([CLARINET_MEASUREMENTS_PLAN.md](CLARINET_MEASUREMENTS_PLAN.md)); the kit is not recorded yet.

## The record

The double-reed folder is the oboe's and the bassoon's. For the clarinet: a plan with a "Status" section,
`docs/woodwind/CLARINET_DEEP_REED_PLAN.md`, a numbered ledger in it or beside it (every experiment a row:
hypothesis, method, numbers, verdict, "retry only if"), the user's verdicts quoted and dated, reports in
`reports/woodwind/clarinet/deep_reed/`, scripts as `scripts/woodwind/clarinet_shell_*.py`. Update CLAUDE.md's
clarinet entry and the memory when something is decided.

## The user's calls, when they come up

- which step 0 files carry the "difficulty with fast attacks";
- the gate after step 1;
- a Rust variant for the lay's contact;
- a reed or tube change per note or per range;
- whether the squeak's player fix, B4's vent and the breath taper are in scope;
- replacing today's clarinet (only on the ear, as the oboe's was).
