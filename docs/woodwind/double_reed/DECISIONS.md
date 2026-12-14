# The user's calls and ear verdicts

Dated, both instruments, oldest first. Quotes are verbatim from the file named. Where the record has only a
paraphrase, it says so. These constrain what is worth trying: a direction the user has heard and rejected
shouldn't come back without a reason that answers the verdict.

## Standing directions (they apply to everything below)

- **"Build the real reed, not another lumped variant"** (2026-12-07). The user was frustrated that after many
  iterations we were "still at the reed is a single number"
  ([BASSOON_DEEP_REED_PLAN.md](../BASSOON_DEEP_REED_PLAN.md);
  memory `deep-reed-not-lumped.md`).
  - Both CLAUDE.md and the record handoff quote the first phrase.
  - The plan gives it unquoted, as "build the deep reed, not another lumped variant": a paraphrase.
  - The user's own words in the plan: "how does a real freaking bassoon reed work? ... There has to be a way of
    finding it. How far into simulation can we go?", and on renting GPUs, "8 x H100 for a night ... would be worth
    it".
- **"Go beyond the artificial mouth and replicate what a human does, and fix the dynamic range"** (2026-12-08,
  [BASSOON_HUMAN_PP_HANDOFF.md](../BASSOON_HUMAN_PP_HANDOFF.md), the paste-ready prompt). Rules:
  - physics only;
  - no force onto the reed by hand;
  - the player moves only what a human moves;
  - switches default to today;
  - the playing reed is the deep shell.
- **"Relax the constraints to find the principle, then bring them back"** (2026-12-08, after H1-H4;
  [hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) top).
- **"Ideally we always want to get the physics to work"** (2026-12-07,
  [BASSOON_REED_CORNERS_HANDOFF.md](../BASSOON_REED_CORNERS_HANDOFF.md)). Magic is allowed as a target ("break
  physics ... just to see if we can get a good sound"); physical plausibility comes after.
- **The white whale** (2026-12-07, [REED_LAB_HANDOFF.md](../REED_LAB_HANDOFF.md)): "This is our white whale at
  the moment, and affects the oboe as well. Obviously physics allows for it to be possible because real players
  can accomplish it with a real reed, we just need to find the lever." On cane: "a reed is also non homogenous
  and probably has grain".
- **Never retry a prescribed-opening instrument** (after the behavioural reed; memory `oboe-behaviour.md`).
- **The order when the bassoon won't tune at every dynamic** (2026-12-11, in the session of B-205 to B-214;
  memory `bassoon-tuning-escalation.md`): first "the faster engine"; then loosen the constraints: "we can
  deviate from any aspect of the bassoons shape and geometry as long as it still sounds like the samples";
  and "as a last ditch effort if all else fails, we can try things that would be impossible on a real
  instrument like a special reed for individual notes, or other changed params to allow tuning, and dynamic
  range. There would have to be some interpolation of values that happens as the instrument is playing to
  avoid weird changes being audible. Again, this would be a last resort."
- **Instrument before player** (the oboe's rule, memory `oboe-depth.md`). On the bassoon (2026-12-08) the user
  asked for a practising player alongside the physics.

## Oboe

| date | call or verdict | where |
|---|---|---|
| 2026-11-29 | Bb3 / B3 warble heard; "let's try to fix these issues" | [WOODWIND_PLAN.md](../WOODWIND_PLAN.md) |
| 2026-11-30 | "make this oboe the main oboe instrument" (the designed oboe) **default** | WOODWIND_PLAN.md |
| 2026-11-30 | the dark reed: "go with the dark one" **default** | WOODWIND_PLAN.md |
| 2026-12-03 | Fable's hole loss: "seem to sound a bit better than main, although there's still some issues ... warble, etc."; the variant "does sound better in its attack", "still warbles and breaks up and squeaks a lot", "pp still sounds almost as loud as f" | [HANDOFF_REEDS_ADOPT.md](../../fable/HANDOFF_REEDS_ADOPT.md) |
| 2026-12-03 | "holevisc sounds good, let's go with it" **default** | WOODWIND_PLAN.md |
| 2026-12-03 | law6: "way worse, the notes break and squeak like crazy" (rejected; the audit had scored it better) | WOODWIND_PLAN.md "The reed law" |
| 2026-12-03 | the rescue: "... the rescue notices the flip and corrects the note. Very cool." (not a default) | [LISTENING_PLAYER_HANDOFF_2.md](../LISTENING_PLAYER_HANDOFF_2.md) |
| 2026-12-03 | depth listening labels: the stretched cone "plays the note consistently"; the harmonic cone "a short squeak, then warbles throughout" | [user_labels.json](../../../reports/woodwind/oboe_depth/listen/user_labels.json) |
| 2026-12-03 | Option 1: "if candidate is a better design that will get us further let's go with it" **default** | [OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md) |
| 2026-12-03 | the pivot: the reed and mouth "at least as deeply as the clarinet's"; "a real oboe has a much softer, subdued sound" | OBOE_DEPTH_PLAN.md; [OBOE_REED_PHYSICS_HANDOFF.md](../OBOE_REED_PHYSICS_HANDOFF.md) |
| 2026-12-04 | the measured closure: "not much difference except that I hear some bad notes with closure" (stays off) | [oboe_reed/README.md](../../../reports/woodwind/oboe_reed/README.md) |
| 2026-12-04 | radiation: chose R-C (the source); declined the paywalled Meyer / Benade & Kouzoupis | OBOE_DEPTH_PLAN.md |
| 2026-12-04 | the source: breath sweep "the same"; pinched C4 "a bit more nasal" than Iowa mf, "encouraging"; E5 pinched "darkened nicely"; E5 t4 "much closer to the real thing, the harsh buzz is gone"; the call: "the lips, the mouth or the reed, in depth, with the most isolated experiment" | OBOE_DEPTH_PLAN.md "The source" |
| 2026-12-04 | the lips: the ear agrees with the top measure; D4 captured "a semitone low". The rule amended: sources where they exist, sweeps where gaps ("Replicate, then relax") | OBOE_DEPTH_PLAN.md; [CLAUDE.md](../../../CLAUDE.md) |
| 2026-12-04 | the room: the low notes "still sound like a kazoo" | [oboe_room/README.md](../../../reports/woodwind/oboe_room/README.md) |
| 2026-12-04 | Fable called "the last-ditch try" | [HANDOFF_OBOE_DARKNESS.md](../../fable/HANDOFF_OBOE_DARKNESS.md) |
| 2026-12-04 | the emitter: `As3_6_body_model_pulse_iowa_fall` "sounds much better, not kazoo like at all any more" | [oboe_emitter/README.md](../../../reports/woodwind/oboe_emitter/README.md) |
| 2026-12-04 | the edge: pinched files darker "although there is some jankiness due to the notes needing to settle"; with the tongue "quite good actually". Settle approved, but on hold behind the reed spike | [oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md); [HANDOFF_OBOE_SETTLE_ADOPT.md](../../fable/HANDOFF_OBOE_SETTLE_ADOPT.md) |
| 2026-12-05 | the spike stopped at D1 ("the kazoo is the player's"); D2-D5 shelved | [reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md) |
| 2026-12-05 | the leak: "no leak" | OBOE_DEPTH_PLAN.md |
| 2026-12-05 | settle: "not a bad oboe", Mozart "pretty good"; **not adopted** | OBOE_DEPTH_PLAN.md; [settle/README.md](../../../reports/woodwind/oboe/settle/README.md) |
| 2026-12-05 | the EQ: "a good test" (memory `oboe-top.md` only) | memory |
| 2026-12-05 | **"leave the tube, work on the reed"**; the real oboe "sounds like it has the top completely rolled off" | [OBOE_REED_HANDOFF.md](../OBOE_REED_HANDOFF.md); [low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md) |
| 2026-12-05 | R1, the shallow reed: "it sounds a little darker with the f limit, but most of the notes squeaked and warbled". CLAUDE.md's "not usable" is a paraphrase; the shallow README still says "waiting for the user's ear" | OBOE_REED_HANDOFF.md R1 Status |
| 2026-12-05 | break physics: replicate the real tone by any means, then work backwards (paraphrase) | [god/README.md](../../../reports/woodwind/oboe/god/README.md) |
| 2026-12-05 | **"option A. Push for real physics that makes what the hand of God showed"**; the user's questions: is our tipless lumped reed different from a carved one (the scrape, the tip's thickness and rounding)? | [OBOE_CLOSING_HANDOFF.md](../OBOE_CLOSING_HANDOFF.md) |
| 2026-12-05 | the closing candidate: "single notes darker, but not Iowa's harmonic structure (Iowa has more upper mids); the phrases chaotic, quiet and very loud notes, 'on the brink of falling apart'"; **not adopted** | [closing/README.md](../../../reports/woodwind/oboe/closing/README.md) |
| 2026-12-05 | the pivot: "the oboe hasn't fallen together from the physics the way the other instruments did. Before the physical reed, build the reed's behaviour directly" | [OBOE_BEHAVIOUR_HANDOFF.md](../OBOE_BEHAVIOUR_HANDOFF.md) |
| 2026-12-06 | B1's rules: only "own" usable; the others "weird frequency issues" | [behaviour/README.md](../../../reports/woodwind/oboe/behaviour/README.md) |
| 2026-12-06 | **K. 314 on the behavioural reed: "incredibly fake and synthesized"; today's "sounds like a much more realistic instrument"**; "we falsified this approach" (memory) | behaviour/README.md |
| 2026-12-06 | move straight on to the physical reed with the measured response as target (memory) | memory `oboe-behaviour.md` |
| 2026-12-06 | the overnight: "verify something works or falsify everything on the list, deciding alone". Its "What is left" (stop the reed line / the radiation transfer / per-note picks) **has no recorded choice**; the user moved to dynamics | [OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md) |
| 2026-12-06 | dynamics first: today's oboe is "pretty flat"; "I could live with the tone if the dynamics were fixed" | [OBOE_DYNAMICS_PLAN.md](../OBOE_DYNAMICS_PLAN.md) |
| 2026-12-06 | D0: "super promising", squeaks and stops aside | OBOE_DYNAMICS_PLAN.md D1 |
| 2026-12-06 | the user's own ideas ("not an oboist, grain of salt"): the lips anywhere along the blade pressing it; an outward force so the reed can't slam -> D1.3 and D1.2's `sc` cushion | memory `oboe-dynamics.md` |
| 2026-12-06 | **D1.4: "I think we cracked it" -> the lip law default** (`Oboe.lip_law`) | OBOE_DYNAMICS_PLAN.md D2 |
| 2026-12-06 | D3: "Adopted by the user: 0.5 mm" half-hole **default**; a per-note hole-size hack acceptable only as a last resort | OBOE_DYNAMICS_PLAN.md D3; memory |
| 2026-12-06 | **K. 314: "This sounds like an oboe, aside from maybe being a bit brighter ... if someone played this for me, I might think it was a recording."** | [OBOE_BRIGHTNESS_PLAN.md](../OBOE_BRIGHTNESS_PLAN.md) |
| 2026-12-06 | brightness parked: "I want to get some more instruments done first" | OBOE_BRIGHTNESS_PLAN.md |
| 2026-12-13 | the order: take the bassoon's double-reed learnings to the oboe (tone, dynamic range, attacks, articulations), then the clarinet; on a branch (`reeds-carryover`) | LEDGER O-157 |
| 2026-12-13 | **K. 314 on the deep reed: "the mozart takes are worse than the original oboe in tone, dynamics and attack, and some of the notes don't even work"** | LEDGER O-169 |
| 2026-12-13 | today's oboe is "a bit of a hack that uses different reeds for different notes. It would be good to have something that is more physically accurate like the one you built, if we could get it working properly" | LEDGER O-170 |
| 2026-12-13 | the held-note set: "the tone is much worse than the old version of the oboe. It sounds like a synthesizer." The test: one easy note, a reed and a tube designed for its tone and dynamics; "If you can't do this, then this is basically falsified" | LEDGER O-171 |
| 2026-12-13 | D4: **"it's a lot closer to the original, and it's better than the old oboe"**, "more high frequency buzz somewhere"; keep improving the one note. The fallback if it fails: a model with no directive to replicate physics, the minimum set of levers ("some sort of oscillator, as long as it behaves like a reed and response to things like note switches") | LEDGER O-172 |
| 2026-12-13 | per-note is allowed: "we could have different reeds per range of notes, or in the limit, even a specialized reed per note. We could even make chages to the tube for individual notes ... We would just have to make sure that the interpolation between notes for things like slurs, remained real sounding" | LEDGER O-173 |
| 2026-12-13 | D4 with the reed's air volume: **"d4 does sound better, but the softest note beats"**; "Let's keep going with this idea and build out more" | LEDGER O-174, O-175 |
| 2026-12-13 | **five notes joined (D4-A4, `note/phrase/listen1/`): "this is promising. All of these sound better than todays oboe in tone, danamics, and general behavior around attack, slur,etc."** Asked: the next step, what the full range needs, how close the dynamic range and tone are | LEDGER O-175 |
| 2026-12-13 | after the whole range was handed over (`note/phrase/range1/`, its fault list and the next steps: the break's faults as practised gestures, then the dynamic range): **"that sounds good, let's continue"**. The message names no file, so it is recorded as the go-ahead for those steps, not as an ear verdict on `range1/` | LEDGER O-177 |
| 2026-12-14 | after the whole range's third set (`range3/`) was handed over with the leaps' three options: **"can we render the mozart passages again with a plate reverb, vibrato, and the same swells and dynamics as how the original ones we're created?"** No word on `range3/` or on the leaps. | K. 314's three passages on the per-note player, with today's takes' notes and dynamic shapes (O-181) |
| 2026-12-14 | on the first, unscreened render of those takes, while they were still being made: **"one thing I notice is there's a high note at about 7 seconds that doesn't sound properly, can you isdentify this and see if we can find a solution once the renders are done?"** | bar 42's C6 in `k314_b39-47_lines` (a slur up from the grace: lost for its 0.62 s). A light tongue stroke after a note under 0.1 s lands it (12 of 12); re-rendered, it sounds in all four takes that have it (O-181) |
| 2026-12-14 | **on K. 314's re-rendered takes (plate): "ya, this is sounding really good, it's now better than the original oboe. let's do what we need to and replace the original oboe, and then merge this worktree back into main on the main project, port over a subset of wav files, and then get rid of the worktree. Also, I'd like to do something similar with the clarinet to improve it, would we have a clear pathway for this?"** Then: "sorry... this isn't on a separate worktree, it's just a branch, so just merge this to main" | **the deep reed with its per-note player is the oboe** (O-182): K. 314's script and folder, the phrase player's defaults, tests; the earlier oboe's takes deleted; `reeds-carryover` merged to main. The clarinet's pathway: [OBOE_DEEP_REED_PLAN.md](../OBOE_DEEP_REED_PLAN.md) "The clarinet, afterwards" |

**Oboe defaults today (since 2026-12-14, O-182):**
- **The oboe is the deep reed with its per-note player**: one shell reed with the viscous lip pad (2-10 mm at 3.5e4 Pa s/m, 0.05 cm³ at the reed's top, 8 substeps), the tube `dn-e1`, per note a practised line of lip force and breath (the maps `n7`), the practised arrivals (`note/gesture/practice_dn-e1.json`), D6 with the first finger lifted; `scripts/woodwind/oboe_shell_phrase.py` (the player), `oboe_shell_k314.py` (K. 314). Range A#3-D6.
- The earlier oboe (`oboe_design.main_oboe()`, `config/woodwind/oboe.json`; the deep reed's oboe uses its tube design, chart and fingers, and the earlier studies play it) keeps its settings:
  - The designed tube, the channel, the dark reed's lip damping, the ff embouchure, one embouchure per note.
  - The holes' viscous loss; Option 1's per-note openings (A#3 2.45 mm²).
  - The lip law (with its ff cell above mf); the half-hole at 0.5 mm.
  - Off: `SIDE_SHARE`, `Oboe.settle`.

## Bassoon

| date | call or verdict | where |
|---|---|---|
| 2026-12-06 | started ("the oboe's leg work should help"); decision 1 = (a): a provisional bore fitted to Petersen; range Bb1-D5; Grothe's Selmer 270M reed first | [BASSOON_PLAN.md](../BASSOON_PLAN.md); memory |
| 2026-12-06 | decision 6 = (a): go on with the five stuck fingerings | BASSOON_PLAN.md |
| 2026-12-06 | decision 7 = (a): B3 next | commit 7633969 |
| 2026-12-06 | **decision 8 = (a) paired lips + (b1) the Veq lump (defaults)**, then "keep trying to improve the tone" | BASSOON_PLAN.md; [b3/README.md](../../../reports/woodwind/bassoon/b3/README.md) |
| 2026-12-06 | the closed chimneys: **"no chim is better for sure"** (off) | b3/README.md "Second pass" |
| 2026-12-06 | G2: "mf beats, pp a semitone too high" | b3/README.md "G2" |
| 2026-12-06 | decision 10 = (a) the hand of God first, then (b) the corners | BASSOON_PLAN.md |
| 2026-12-06 | the hand of God's forced variants: a "synthetic quality that no real reed could make" | [pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "The harmonics" |
| 2026-12-07 | the corners, physics first: "ideally we always want to get the physics to work" | [BASSOON_REED_CORNERS_HANDOFF.md](../BASSOON_REED_CORNERS_HANDOFF.md) |
| 2026-12-07 | decision 11: all options in order; "until we figure it out" (memory only); the user fetched Grothe & Amengual 2019 | BASSOON_PLAN.md; memory |
| 2026-12-07 | decision 12: all of (a)-(d) in order | BASSOON_PLAN.md |
| 2026-12-07 | the crow: hers "fluctuate enormously", ours "sounds like a waveform from a synthesizer"; the human takes "sound much more natural" | [crow/README.md](../../../reports/woodwind/bassoon/crow/README.md) |
| 2026-12-07 | "Does the instability of a real human have anything to do with this?"; the waver on the instrument: "much more natural, although it's pretty out of control at the moment ... probably integrate it down the line, and perhaps put it in the oboe as well" (back pocket) | [pp_regime/README.md](../../../reports/woodwind/bassoon/pp_regime/README.md); [REED_LAB_HANDOFF.md](../REED_LAB_HANDOFF.md) |
| 2026-12-07 | decision 13: (b) the crow and (c) the pp regime done; (a) the lips' places "not run" (later run on the shell) | BASSOON_PLAN.md |
| 2026-12-07 | decision 14 = (a): the tube's half (inconclusive) | BASSOON_PLAN.md |
| 2026-12-07 | decision 15: the white whale (quoted above) -> the reed lab | REED_LAB_HANDOFF.md |
| 2026-12-07 | the design's decision 1: M1, hear the two-rate reed first | [REED_LAB_DESIGN.md](../../fable/REED_LAB_DESIGN.md) |
| 2026-12-07 | **first take: the dark reed "sounds like a bassoon that's missing the nasally mids that the real bassoon has"**; then "move on to the next step" | [reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "For the ear, the first take" |
| 2026-12-07 | **second take: today's reed "full and gritty and real" but too bright; the two-rate reeds "sound like they're struggling"; adopting one = "a bandaid"; not adopted.** Memory adds "wants the 'aha'" | reed_lab/README.md "The magic cushion" |
| 2026-12-07 | the magic call: "invent this force and treat it like magic ... break physics ... just to see if we can get a good sound" (memory's wording; the README paraphrases) | memory `bassoon-plan.md` |
| 2026-12-07 | **magic heard: "'wall' is pretty close in tone", "if we can get it to behave with its attack and pitch"** | reed_lab/README.md "The magic cushion" |
| 2026-12-07 | **the wall take: "in the ballpark if we can get it behaving a little better"**; asked for the wall's force to be made plausible physics. (CLAUDE.md and BASSOON_PLAN still say these renders "await the ear": stale) | reed_lab/README.md "The inverse" |
| 2026-12-07 | REED_LAB_SUMMARY's open calls: the start fix (not applied), a per-note embouchure rule, what the force is, the oboe (not tried). The user paused to think | [REED_LAB_SUMMARY.md](../REED_LAB_SUMMARY.md) |
| 2026-12-07 | **the deep reed** (quoted under "Standing directions"); warp-lang as a 'gpu' extra asked, not given | [BASSOON_DEEP_REED_PLAN.md](../BASSOON_DEEP_REED_PLAN.md) |
| 2026-12-08 | the deep reed's decisions listed as the user's, unanswered: adopt the seam and cushion 1e9 (scripts only); `quasi_static_hz` 20 kHz as ShellReed's default; the D3 reduction fix; which of (a) flow law beyond the leak, (b) vocal tract, (c) cane vs plastic, (d) the passive path's dynamic-independent part | [deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "Decisions that are the user's" |
| 2026-12-08 | **go beyond the artificial mouth** (quoted above) -> H0-H5 | BASSOON_HUMAN_PP_HANDOFF.md |
| 2026-12-08 | the user's questions as switches: the overbite (from the user's embouchure video), the lips' corners squeezing the sides, the gap's film | [overbite/README.md](../../../reports/woodwind/bassoon/overbite/README.md) |
| 2026-12-08 | "the top and bottom lip can apply pressure differently" | [hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) sections 5, 9 |
| 2026-12-08 | build the three conditions in any way, and a player that practises: "the random walk would work as the continuous note is playing, because some of the issues might be that it's hard to start a note at pp" | hb/README.md section 9; `bassoon_practice_live.py` docstring |
| 2026-12-08 | "keep experimenting, all notes + the tone"; mid-run "how many notes hit pp" (memory only) | memory |
| 2026-12-08 | "extend the instrument to its full range so we can test those notes" | [range/README.md](../../../reports/woodwind/bassoon/range/README.md) |
| 2026-12-08 | the reed walk: "the user's idea" | hb/README.md section 10; `bassoon_reed_walk.py` |
| 2026-12-09 | walk2 stopped at gen 4 (on the main session's advice) | LEDGER B-145 |
| 2026-12-09 | **the closed chimneys on the deep reed: "doesn't sound too bad, it does have a bit of the bassoon's nasal tone"; "some crackle and fizz"; use the deep reed with the chimneys for the tuned instrument** | LEDGER B-162 |
| 2026-12-09 | the detour: tune B♭1-D5 at ff before more reed work (tone out of scope) | [BASSOON_TUNING_HANDOFF.md](../BASSOON_TUNING_HANDOFF.md) |
| 2026-12-09 | the fizz is "almost like pop rocks crackling in someone's mouth ... very irregular"; the fix "we can step the reed twice per tube step"; **heard: "much cleaner, that seemed to work"** (`ShellReed.substeps` 2) | LEDGER B-168, B-169 |
| 2026-12-09 | the magic squeeze "for completeness"; "can we be confident that ruling out things one by one means that they couldn't work in some combination?"; the tailor-made test tubes; the governor ("almost like a steam governor") | LEDGER B-173 to B-176 |
| 2026-12-10 | the absorber bank; the onset bisected ("keep splitting the difference until you get something soft"); a geometry that puts the octave under the note; the players' pp pitch | LEDGER B-177 to B-180 |
| 2026-12-10 | the soft seal ("Maybe this is our God force"); where the top comes from; the finer mesh; the lopsided reed (after the user traced Fuks & Sarvat's oboe frames, X-204); the twisted pair "for completeness" | LEDGER B-181 to B-185, B-187 |
| 2026-12-10 | **on the soft seal's files: "if you take out the messiness at the top, our soft seal is closer in tone to pp and ff tinySOL than I thought"**; the 4 kHz cut sounded close to TinySOL's pp and ff | LEDGER B-186, B-188, B-189 |
| 2026-12-10 | **the order: "hunt down a solution to this top end noise ... after that see if we can find a way to make all of our notes behave well (including their attacks)"; a top roll-off only as a hack "until we do find a problem", the aim a real physics source** | [NEXT_STEPS.md](NEXT_STEPS.md) "2026-12-10" |
| 2026-12-10 | Brown's IOA papers: "these pages don't exist anymore"; "is this statement 'our model is missing something above 1.4k' even true anymore?" | LEDGER B-191; [OPEN.md](OPEN.md) A1 |
| 2026-12-10 | **the vowel matches: "both pp's make sort of an 'oooo' vowel, where ff makes as 'ahhhh' vowel. It's this sound that matches"** | LEDGER B-191 |
| 2026-12-10 | the slit's viscosity ("would this smooth anything out?"); the shut time ("ya, let's do it"); after the wall loss (B-194) the user paused to think. The handoff and the roll-off are proposed, not chosen | LEDGER B-192 to B-194; NEXT_STEPS "2026-12-10" |
| 2026-12-10 | **the lip that follows the reed: "when we have soft lips pushing on the reed, does the lip pressure persist and damp the reed through it's entire motion? ... the lips will move as well to follow the reed, always touching it and damping it throughout it's entire motion. There might even be some other interesting dynamics to do with the inertia of the lips and the interplay of that and the intertia of the reed. Work with this, see if there's anything there ... or at least falsify some more ideas."** | LEDGER B-195 to B-204; [NEXT_STEPS.md](NEXT_STEPS.md) "2026-12-11" |
| 2026-12-11 | **on the damped lip's result: "this is extremely promising, definitely the best result yet"; the order: "If we could get more notes sounding and even try to figure out how to get the proper ff formant back, that would be amazing"** (no per-file verdict on `lip_follow/listen/` recorded) | [BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md); [NEXT_STEPS.md](NEXT_STEPS.md) "2026-12-11" |
| 2026-12-11 | **the tube refitted to the damped lip's played pitch: "yes, let's do that"** (asked after the idea of "some optimization algorithm that we could run to tune the instrument"); **reed scraping as another dial "if we hit notes that never resolve or behave"** (not run); on a Rust port for the long runs: "let me know" (a recommendation, no port made) | LEDGER B-209, B-213, B-214; FAMILIES 3; [NEXT_STEPS.md](NEXT_STEPS.md) "the second session" |
| 2026-12-11 | **the Rust port of the deep reed's loop: "ok, this is sounding promising. let's do the rust port at least to the state where our experimentation gets cheaper. Once this is done, you can inform me where we shold go from here to improve note and dynamics"** (done: the loop with the pad and the tube, the Python loop kept as the reference; the recommendation written, the user's pick open) | LEDGER B-215; [NEXT_STEPS.md](NEXT_STEPS.md) "after the Rust port" |
| 2026-12-11 | **after the Rust port's report (the ear, the lip x breath map with draws, the loosened tube's lost top, the lip at run time): "commit and go ahead with 2 and 3"** | committed f975764; the map with draws and the top's recovery run (B-216 to B-220): `lip-t2` / `lip-u1`, an in-tune line on 28 of 28 notes (a median 10.4 dB), the lip's place as the loud end's dial; `lip_follow/listen_line/` awaits the ear; no default changed |
| 2026-12-11 | **after the map's report (the ear, the lip's place as a dial on every note, the lip at run time, the short notes): "commit and go ahead with 1 and 2"** (the place's dial and the run-time lip, as numbered in that report) | committed dbd186c; the place at six values on all 28 notes with draws (B-221: the range a median 9.5 -> 15.8 dB, the loud end an ff's bands); the lip's height and the pad's place as run-time inputs, Python and Rust (B-222); swells, the place moved inside a note and four slurred phrases (B-223); `lip_follow/live/listen/` awaits the ear; no default changed |
| 2026-12-12 | **after the report on the place's dial and the lip at run time: "Write me a handoff prompt for your recommended next steps to improve this instrument. I also think we shold to to add vibrato and any other random fluctuations that could add realism, keeping in mind how delicate these fluctuations are allowed to be given that this instrument is pretty sensitive"** | [BASSOON_PHRASE_PLAYER_HANDOFF.md](../BASSOON_PHRASE_PLAYER_HANDOFF.md): the phrase player on the live reed, then vibrato and fluctuations sized per note from the map's slopes and margins; nothing run yet |
| 2026-12-12 | **during the fifth session, on the level being steadier than a player's: "this seems like a thing we could modify right? What randomness could we add to match a human players unsteadiness?"** | the dynamic's own wander added as a third random source (a walk along the note's in-tune path: B-236); the slow band's level 0.29 -> 0.97 of the players' with the pitch unchanged |
| 2026-12-12 | **on the model's slow low attacks: "if there are things that are difficult on a real bassoon, we wouldn't want to over optimize to the point of making this artificial, but we shold aim for human performance. Let's write this in to a doc for future work on this instrument. We won't bloat this session by doing this here though"** | **the target for attacks (and for any player behaviour) is the measured human performance, its slow and failed cases included; better than the players is a fault too.** [BASSOON_ATTACK_HANDOFF.md](../BASSOON_ATTACK_HANDOFF.md) (the target measured first, cheap levers, engine levers, articulations, a stopping rule, a paste-ready prompt); nothing of it run |

**Bassoon defaults today:**
- B1's bore and key map; Grothe's lumped reed; paired lips; the Veq lump; the full range's fingerings.
- **Nothing since 2026-12-06 has changed the instrument's default.** Off: chimneys, wall loss, `smooth_s`, the
  slit, the leak, `reed_track`, two-rate, the wall, the seam, the shell, `lip_loss`, `film_rows`, `Lagged`, the
  tract, the soft seal, the lip's pad (`bassoon_lip_follow.py`, a check script only), the live lip (`bassoon_lip_live.py`, the same).
- **The deep reed's own default:** `ShellReed.substeps` 2 (B-169, heard).
- **The tuned instrument** (the deep reed, the chimneys, the tube fitted to played pitch) is behind
  `main_bassoon(tuned=True)`, off until the user's ear (B-170).

**Bassoon listening files awaiting the ear:**
- `practice/listen/D3_*.wav` and `G2_*.wav`;
- the whole sessions, `practice/live_<note>_s<seed>.wav`;
- `reed_walk/walk1_best_*.wav`;
- the tuned instrument's renders (`tuning/`, B-170);
- the magic squeeze (B-173);
- the lip at run time (B-221 to B-223): `reports/woodwind/bassoon/lip_follow/live/listen/` (per note a swell inside one note, the same with the lip's place moved to the loud end, four slurred phrases; unheard).
- the damped lip's dynamics on `lip-u1` (B-218 to B-220): `reports/woodwind/bassoon/lip_follow/listen_line/` (soft / medium / loud per note, the loud note with the lip further back on 8 notes; unheard).
- the damped lip over the range, its loud note and pp, two refitted tubes (B-211 to B-214): `reports/woodwind/bassoon/lip_follow/listen_range/` (unheard).
- the damped lip (B-202 to B-204): `reports/woodwind/bassoon/lip_follow/listen/` (the user on the result, 2026-12-11: "definitely the best result yet"; no per-file verdict recorded).

**Oboe listening files never judged:** the lag in K. 314 (`reports/woodwind/oboe/reed_response/listen/`).

**Oboe listening files awaiting the ear:** the whole range on one deep reed, A#3-C6, with the break's faults
worked on and a wider dynamic range (O-178 to O-180): `reports/woodwind/oboe/deep_reed/note/phrase/range3/` (every
note soft / medium / loud, 25 phrases beside today's oboe; its README's order). `range1/` (O-176, O-177) is the
same reed and tube before those changes (K. 314's three passages on that player were heard and adopted, O-182: `reports/woodwind/mozart_k314/`).
