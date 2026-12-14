# The double reeds' record (oboe + bassoon): start here

Written 2026-12-08, late, on branch `bassoon`, from the repo's docs, reports, git history and memory notes,
as [DOUBLE_REED_RECORD_HANDOFF.md](../DOUBLE_REED_RECORD_HANDOFF.md) asked. Documentation only: nothing in
this folder was measured anew. The record stops at commit 1cec0af plus the working tree of that night, with
walk2 and the upper-notes practice still running. Both have since ended and are written in (B-144, B-145;
"where things stand" below is kept current).

## The problem, in plain words

A double reed is two thin blades of cane tied face to face. The player's breath pushes air through the slit
between them. The air's speed sucks the blades together, they spring back, and they do this hundreds of
times a second, chopping the airflow into pulses that the tube turns into a note.

Our simulated reeds, on both the oboe and the bassoon, **slam shut** once per cycle at every dynamic. The
slam's sharp corner makes strong high harmonics, so:

- **the soft notes are too loud and too bright.** A real player's pp is 11-17 dB under their ff, and
  noticeably darker. Our bassoon's pp is 5-7 dB under its ff and about as bright, brighter than a real ff
  above 1.4 kHz.
- **the tone is buzzy where real players are dark:** the oboe's "kazoo" low notes, its English-horn-like
  fundamental, and the bassoon's "fizz" above 1.4 kHz.

Real players get a quiet, dark pp. Nobody has measured how: every measured reed we can match was blown by
an **artificial mouth** (rubber or glycerine lips on a rig), and those rigs beat hard at their softest too.
The user calls this problem "the white whale". It is one problem on both instruments.

Since 2026-11-29 about 260 experiments have gone at it (the [LEDGER](LEDGER.md)). They range from magic
(forcing the real players' motion into our loop) to a deep reed, a finite-element shell with lips, contact
and a seam. Some ideas came back two to five times without the later try knowing of the earlier one
([FAMILIES](FAMILIES.md)).

## The target (H0)

Real players, per note, first register, radiated sound
([reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) "H0"):

| | TinySOL | Iowa | RWC | Philharmonia | humans (median) | ours (seam shell / today) |
|---|---|---|---|---|---|---|
| pp re ff, dB | -17.3 | -12.9 | -11.1 | -6.5 | **-12.0** (-6.5..-17.3) | -5.8 / -7.2 |
| 1-1.4 kHz growth pp -> ff, dB | +12.2 | +13.9 | +17.3 | +10.3 | **+13.1** (+10.3..+17.3) | +2.4 / +0.7 |

The handoffs quote the growth as "+8..+16 dB". That figure is TinySOL's range from before H0
(reed_to_room). H0's per-set medians are above. Both are real; quote H0's.

For the oboe the targets are Iowa and Philharmonia: the two differ 7-20 dB in their tops, so the target is
a band. Iowa's pp -> ff is +10.5..+18.4 dB on eight notes, but -0.7 on C6, whose pp file is louder than its
ff ([OBOE_DYNAMICS_PLAN.md](../OBOE_DYNAMICS_PLAN.md) D2 table). The oboe's mf tone is a 1.1-1.5 kHz formant
with a weak fundamental ([closing/README.md](../../../reports/woodwind/oboe/closing/README.md), the profile).

## Where each instrument stands (2026-12-08 night; the bassoon kept current to 2026-12-12, B-237)

**Oboe** (main; parked by the user for other instruments since 2026-12-06):

- **Defaults:**
  - The designed oboe with per-note reed openings (Option 1).
  - The dark reed's lip damping.
  - The holes' viscous loss.
  - **The lip law** (`Oboe.lip_law`: under mf the dynamic is the reed's opening under the lips, with their
    loading; from mf the ff cell).
  - The half-hole at Table IV's 0.5 mm.
- **The ear:** "This sounds like an oboe, aside from maybe being a bit brighter"
  ([OBOE_BRIGHTNESS_PLAN.md](../OBOE_BRIGHTNESS_PLAN.md)).
- **Off, behind switches:** `SIDE_SHARE` (the measured closure), `Oboe.settle`.
- **Open:**
  - The brightness (parked; first try: the score's mf on a pinched opening).
  - The reed-response plan's "What is left", the user's call: stop the reed line, the radiation transfer, or
    per-note picks ([OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md)).
  - A5's pp 29 c flat; the tongued pp attack's mf blip; the low notes' depth; held vel-0 pp dying on 9 notes.
- **The oboe's deep reed, 2026-12-13/14 (O-157 to O-180; branch `reeds-carryover`, nothing a default; the user's
  order: take the bassoon's learnings to the oboe).** Scripts `scripts/woodwind/oboe_shell_*.py`, results in
  [reports/woodwind/oboe/deep_reed/](../../../reports/woodwind/oboe/deep_reed/).
  - Built: the blades as a shell fitted to Almeida 2007's bare reed, two lips, Gazengel's pad, the loop in Rust,
    the lip at run time (O-157 to O-161).
  - **First pass, falsified by ear (O-162 to O-169):** a map per note, the tube refitted, a phrase player, K. 314:
    "worse than the original oboe in tone, dynamics and attack". Two causes: the pad 1-3 mm from the tip, chosen
    for robust notes, had removed the 1.3 kHz peak ("a synthesizer", O-171), and too much was stacked unheard.
    Two numerical start blasts on the way (O-164, O-165: the tongue-shut reed rings up; **8 substeps**, and every
    run reports its start's peak).
  - **One note first (the user's test, O-171 to O-173):** D4 designed for tone and dynamics. A light long lip
    contact (pad 2-10 mm at 3.5e4 Pa s/m, a quarter of Gazengel's damping; design: chosen) and 0.05 cm³ of air at
    the reed's top (the lumped oboe's darkener, dropped by mistake in O-159; design: optimized) on the main tube.
    The ear: "a lot closer to the original, and it's better than the old oboe", then "d4 does sound better, but
    the softest note beats" (the point's own 8.5 Hz wobble at its band's edge; a steady soft point is next to it).
  - **The same reed on every note (O-174, O-175):** all 27 notes sound; the tube refitted to it with the second
    resonances kept sharp (`dn-b2`: 9.6 c rms, 24 of 27 within 15 c on the survey). D4-A4 each have an in-tune
    line of lip force and breath (10-13 dB); twelve slurred and tongued phrases land 78 of 79 notes, levels even,
    tone 8.1 dB from the Iowa oboist (today's oboe 9.0, the Philharmonia oboist 8.9). **The ear
    (`note/phrase/listen1/`): "All of these sound better than todays oboe in tone, danamics, and general behavior
    around attack, slur,etc."**
  - **The whole range (O-176, O-177):** every note A#3-C6 has a line (8.0-13.9 dB, 26 of 27 within 15 c at its
    band's middle) on `dn-e1`: the heard tube with only its tone holes moved. **The bore and the bell are the
    tone: a refit that moved them made D4 8 dB brighter at 1.8-2 kHz (discarded unheard); tune with the holes.**
    49 takes over the range land 393 of 403 notes; the first register 214 of 216. Tone over the range 7.9 dB from
    the Iowa oboist (today's oboe 8.9; level in the second register, 7.8 both). The set `note/phrase/range1/`;
    the user after it: "that sounds good, let's continue" (the message names no file).
  - **The break's faults as gestures, and the loud end (O-178 to O-180, `oboe_shell_gesture.py`; about 2 300
    short takes counted over draws):** a tongued low note died where its point sat one map cell from silence;
    at the band's true middle the tongued phrases land 120 of 120 (117). A slur from the octave above catches
    only at the top of the low note's band, so the player lands there and glides down (all eleven low notes);
    other leaps down take a per-note practised arrival: 88 % on held-out draws and intervals (a plain slur
    about half), with an octave blip of 0.05-0.16 s on several. **A tongued leap failed too (75 %): the tongue
    let go 2 ms after the fingers' time and a key lands up to 20 ms later; fingers first, 92 %.** C6 after a slur
    sounds 664 Hz (a lower regime of its fingering); a brush of the tongue with the push lands it. The
    half-hole notes want half the accent (60 of 60 starts; 53). The loud end was the maps' edge: with looser
    lips (to 1.7 N) and more breath (to 10 kPa) a note's line is a median 15.4 dB (11.9) and the levels files
    span 12.9 dB (10.0; the Iowa oboist 14.4); the pad's place gave 1-3 dB and broken bands (not adopted).
    **The ear pending: `note/phrase/range3/`** (427 of 447 notes; tone 8.0 dB from the Iowa oboist).
    K. 314's three passages on it (O-181, `oboe_shell_k314.py`: today's takes' notes, swells and dynamics,
    a vibrato sized per note, the plate; D6 by a fingering with the first finger lifted): six takes, no held
    note lost, 179 of 212 notes of 0.12 s and longer on pitch (the misses: tongued low 16ths starting
    20-35 c flat). **Heard (2026-12-14): "this is sounding really good, it's now better than the original
    oboe"; the user had it replace the original, so the deep reed with this player is the oboe (O-182;
    the takes are `reports/woodwind/mozart_k314/`, the earlier oboe's deleted). Its range ends at D6 (a
    pilot: C#6 22 whole notes of 70 cells, D#6 0, E6 6, F6 1); the player is scripts, ~40 x real time.**
  - Open: **leaps down into the low register are not robust (about 90 %: every low note's playing point also
    has silence as a stable state, and more gestures did not get past that)**, the octave blip on arrivals,
    D5's start from silence, F#4 13-18 c sharp, the loud end 10-15 c flat, the tick on descending slurs, the top
    above 7.5 kHz ([OPEN](OPEN.md) A13, [NEXT_STEPS](NEXT_STEPS.md) "2026-12-14").

**Bassoon** (on `main` since 2026-12-09, f21b0a9; the `bassoon` branch is merged):

- **Defaults:**
  - B1's provisional Heckel bore fitted to Petersen 2021 (46 c rms).
  - Grothe's lumped reed with his paired lips.
  - The Veq volume lump (44 / 60 whole notes Bb1-F3).
  - The full range Bb1-D5 (WFG's fingerings; A3-E4 a semitone or more flat on the lumped reed).
- **Not defaults:** the deep shell reed with the seam band (`depth/shell_reed.py`) is the reed of every
  2026-12-08 experiment, but it plays only through scripts. Every mechanism since B3 is a switch: wall loss,
  chimneys, two-rate, the magic wall, `lip_loss`, `film_rows`, `Lagged`, the tract.
- **The pp count:** the practising player reaches H0's level on C3, C#3, D3, but **no held pp passes the tone
  test (run 4: 0 / 34)**. Every one is 8-14 dB over the players above 1.4 kHz: the "fizz". The deep reed's ff
  carries the same fizz (+7.2 / +10.9 dB at 1.4-2 / 2-4 kHz).
- **walk2 stopped after 4 generations (2026-12-09; B-145):** an outer (1+4) ES over the reed's build
  ([reed_walk/](../../../reports/woodwind/bassoon/reed_walk/)). It plateaued at 28.2 against today's 32.6 from
  gen 2, and a third of the children played no ff at all. Its lesson is a check, not a reed: **the ff fizz is
  note-specific and no reed build removes it.** Over 13 reeds D3's 1.4-2 kHz stays +11..+21 dB over the players,
  while C2 sits at +1..+6 and G3 at -2..+6 with the same reeds. That points at D3's passive path ([OPEN](OPEN.md) A1).
- **The passive path, 2026-12-09 (B-150 to B-154, branch `bassoon-passive`;
  [passive/README.md](../../../reports/woodwind/bassoon/passive/README.md)):**
  - **The decision rule says no:** no passive variant brings our ff within ~3 dB of the players at 1.4-4 kHz.
    D3's best is +10.3 / +7.2 dB; nothing we have acts at 1.4-2 kHz.
  - **D3's excess is made in the path, not its mouthpiece.**
  - **"D3 alone" was partly our listener:** one point abeam an unfolded line, ±10 dB per band on multi-opening
    notes. In sound power the fizz is on every note (+4..+16 dB at 1.4-2 kHz).
  - **Every player set falls 4-30 dB above ~1.4 kHz; ours doesn't, even at the mouthpiece.** That common part
    looks like the source, unproven.
  - **No measured path or human spectrum above ~1.5 kHz exists in our sources.** Grothe's simultaneous
    mouthpiece + room recordings of a bassoonist would settle it.
  - The user's calls are in [NEXT_STEPS](NEXT_STEPS.md) step 1.
- **Overnight 2026-12-09 (B-155 to B-160; passive/README.md section 5):** the variants played closed loop on 23
  notes. Still no: the chimneys take 5.5 dB off 2-4 kHz and nothing at 1.4-2 kHz, the wall nothing, the reed
  doesn't answer either. **Through our path, the players need our mouthpiece to 1.4 kHz and 8-11 dB less above,
  on every note** (B-156), **yet the one measured source above 1.4 kHz (Ishibashi 1985, an artificial mouth) is
  not darker than ours** (B-161). So the edge is a human source unlike an artificial mouth's, or the path above
  1.4 kHz.
  **The deep reed wasn't reproducible** (B-157, ARPACK's random start, fixed): ~0.5 dB per band, a state flip on
  ~1 note in 10, in every earlier single run. A9's holes' jet loss exists already and isn't the lever (B-159).
  The chimneys on the deep reed were heard and chosen for the tuned instrument (B-162).
- **The tuning detour, 2026-12-09 (B-163 to B-167, branch `bassoon-tuning`;
  [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md)):** the deep reed with chimneys at
  ff, the tube fitted to played pitch and the embouchure trimmed per note: **30 / 41 pass, B♭1-C#4 27 / 28**;
  D4-D5 open (the bore's inharmonicity). Fingers move while the reed plays (moving chimneys); 30 / 30 slurred
  transitions whole, glides as Philharmonia's, clicks ~9 dB over. A switch, off; the listening files await the
  ear. The reed work resumes from [BASSOON_SOURCE_EDGE_HANDOFF.md](../BASSOON_SOURCE_EDGE_HANDOFF.md).
- **The crackle is numerical (2026-12-09 late, B-168, B-169):** the user's "pop rocks" (~10 random clicks a
  second) is the deep reed's contact unresolved at the tube's step; the reed at dt / 2 converges it to TinySOL's
  level. **Every deep-reed run before it carries it.** The fix (`ShellReed.substeps` 2) was adopted the same night
  and heard: "much cleaner, that seemed to work". It is not the band excess above 1.4 kHz, which stays open.
  On the substepped reed the tuning was rechecked and re-trimmed (B-170): **28 / 41 pass, B♭1-C#4 26 / 28** (2
  close), the slurs' click +10 dB re the note (Philharmonia +6.6, the old reed +16); renders await the ear.
  **The pp re-checked on it (B-171): unchanged** (pp re ff -6.5 dB, humans -12; the onset inverse; pp > 1 kHz
  +10 dB re TinySOL). The pp never shuts, so the contact's numerics never touched it: H1-H4 stand.
  The film at exaggerated viscosity, answered without a solver (B-172): the squeeze lags the reed at 2 f1 no more
  than H4's loss x 4 at air's or a wet gap's viscosity; the onset's lag only at ~x1000 near closure. That magic
  x1000 squeeze played on the tube (B-173): the onset still jumps (lag alone doesn't make it direct), the range
  unchanged, but the source 5-9 dB darker above 1 kHz and 10-13 dB above 2 kHz (unheard; OPEN A8).
  Combinations, checked whole (B-174): no vocal tract (Story's 297 shapes, or a tuned resonance at a human's
  strength) reorders the thresholds; a mouth would need 50-800 MPa s m^-3 at f (a human's 2-6). Test tubes
  (B-175): with the note's peak leading, the first swing shrinks (C3 1.22 -> 0.56 pm) and stops slamming, C3's
  tone grows as a human's, but the onset still jumps (OPEN A10). The governor (amplitude-dependent loss at the
  openings, B-176): no. Strong on the bassoon it quiets the note but flips it to the twelfth / octave and caps the
  level (no ff); on note-first tubes it trims the first swing, the onset still jumps. A passive absorber bank at
  2-6 f1 (B-177) reorders every note's thresholds on paper and, played, holds the note against the octave and
  starts 4-13 dB quieter, but still jumps, narrows the range to 2-7 dB, flattens, and strips the 0.5-1 kHz mids
  while the top stays bright: the peaks that order the onset make the mids. Left: the reed's own jump (OPEN A10).
  The onset bisected to ~10 Pa with a gentle start (B-178, 2026-12-10): **direct** where the octave's peak sits
  >= 7 dB under the note's (C3 t0 / t25: a swing from 0.11, never shut), a jump from -4 dB up, so A10's "own jump"
  was the 0.2 kPa grid and the tongue. No bassoon geometry gets near -7 dB (B-179: holes, bumps, a designed bocal at
  -3 dB that still jumps, the bend; a measured bassoon is +6.3 dB), and players play pp in tune (B-180). The
  question moves to whether a real pp beats, and what makes its tone (OPEN A11; the soft seal, B-181).
  The same day (B-181-B-185): the soft seal holds the pp's note and level but not its tone; the top is the
  jet's area edge (a low-pass of the area removes most of it, as a loop lag that detunes); the pumped flow
  cancels part of it; contact softness, a finer mesh and a lopsided blade don't round the edge. A real oboe
  reed's stroboscopic frames (X-204) show a twisted, lopsided, non-self-similar opening. A twisted pair
(B-187) cancels in the slit. The excess is mostly 4-24 kHz (B-186: harmonic at ff, the leak's noise at
the seal's pp); the user heard the band files and the 4 kHz cut (B-188, B-189).
- **The top's hunt, 2026-12-10 (B-188 to B-194).** The user's order: "try and hunt down a solution to this
  top end noise ... and after that see if we can find a way to make all of our notes behave well (including
  their attacks). If we really can't find a solution a top rolloff could work as a hack ... but it would be
  good to pin this down to a real physics source."
  - **What the top is.** Neither the attack nor the noise skews it (B-188). Real bassoons carry little
    above 4 kHz, at pp mostly noise (B-189). A human's sound power (TU Berlin's anechoic sphere) is as dark
    as its front microphones, so it is not the microphone (B-190). Today's reed against them (B-191): **one
    slope rising from ~1.4 kHz, worst above 4 kHz** (+10..+42 dB on every note and dynamic, harmonic at
    ff: the pulse's edge, B-183).
  - **The ear: the vowel matches** ("both pp's make sort of an 'oooo' vowel, where ff makes as 'ahhhh'
    vowel. It's this sound that matches"). The formants are right; the slope above them is wrong.
  - **Falsified as the lever:** the slit's viscous drag at air's viscosity (B-192, 1-3 dB); the shut time
    and extra closings (B-193: the edges match Ishibashi's G2, and the excess doesn't track them);
    Grothe's measured wall loss (B-194: 1-2 dB above 4 kHz, and it costs C3 ff and every sealed pp).
  - **Where it stopped (the user paused to think, 2026-12-10).** The reed's opening matches the one
    measured reed wherever he measured it (to ~4 kHz). Nothing above ~4 kHz is measured inside a bassoon,
    and our path is checked only to 1.4 kHz (B-026). The cheap probes are spent. Two ways forward were
    proposed and not chosen ([NEXT_STEPS](NEXT_STEPS.md), "2026-12-10"):
    - a `docs/fable/` handoff on what limits the pulse or the path above 4 kHz;
    - the user's roll-off as a labelled hack, then the notes' behaviour (C3, D3, G2 pp, the attacks).
- **The lip that follows the reed, 2026-12-10 / 11 (B-195 to B-204; the user's idea).** The deep reed's lip was a
  lossless spring glued to the blade; a measured human lip's damping is 20-100 x the reed's own loss (B-195).
  - As a viscous pad on the blades it makes the reed two-rate (1.9-3.3 x, B-197: V8's verdict overturned), and at
    the old embouchures it won't play (B-198).
  - **A blind spot:** the top's hunt played every ff at Grothe's artificial-mouth lip forces (0.17-0.58 N on C2 /
    E2). At a firm lip (3-4.7 N) the bare reed's 4-8 kHz excess is 4-13 dB smaller (B-202).
  - **The lever:** the damped lip 3 mm behind the tip, embouchure retrimmed: 4-8 kHz +2.9 (C2), +7.9 (E2), +0.8
    (G2), -0.1 (C3), +1.7 dB (D3) over TinySOL's ff, each within 15 c (B-203). Its place is a smooth control (E2:
    +16 -> 0 dB from 6 to 1.5 mm, softer and darker as it nears the tip). Five of five tongued pp notes hold
    (B-204), 8-40 dB darker than the seal's above 4 kHz.
  - **Not shown:** a loud note with it (the good notes are soft to medium, their 1-2 kHz formant low), the
    dynamic range (2-11 dB so far), 2-8 kHz at pp (+4..+22 dB), more than one run a note. The lip's inertia and a
    lip that lets go are not levers (B-196, B-200). The onset from a gentle start still jumps (B-201).
  - **The second session (2026-12-11, B-205 to B-214; the handoff's steps 0-3), in the model, one run a
    point, unheard:**
    - the damped lip plays every note B♭1-C#4 as a whole note under one rule for the lip (B-206, B-208,
      B-210); on E2-C#3 the bare reed at the same lip plays the octave or higher;
    - the lip's force and the pad's damping are not pitch trims (B-207); the pitch follows the tube: the
      pull changes by a median 4 c from tube to tube (B-209), so the tube's fit to played pitch converges
      in one round (B-213: 12 of 20 in tune at one embouchure each, inside the replica's bounds);
    - with Petersen's measured holes freed (B-214; design: optimized, the user's call) 23 of 28 notes are
      within 15 c on one tube and the pp of C3, D3, G2 is in tune, but that tube is 6-10 dB darker at
      4-8 kHz; A#1 stays 23-30 c flat;
    - **a loud end exists**: D3 meets the ff target on the tuned tube at five points (mids within 4 dB,
      2-8 kHz under +6 dB, in tune, 7-10 dB over its pp); C3 2.2 dB off on one band, G2 3.2 dB (B-211,
      B-212). The pad's place and damping are one tone dial (they rotate the spectrum about ~2 kHz).
    - Not shown: the ear; a tube with both the tuning and the tone; more than 8-12 dB of range in tune;
      slurs and phrases; D4 up. The pad still lives in a wrapper script.
  - **The loop in Rust (B-215, 2026-12-11, the user's first escalation):** the reduced reed with the pad and
    the tube's loop, ~15 x faster (a 1.5 s point 1.3-1.8 s in batches), the Python loop kept as the reference
    (`tests/woodwind/test_shell_rust.py`); no default changed. **A tongued run is one draw:** round-off
    decides the start, and one stored point in five lands in more than one state, in the reference too. Of
    100 stored runs 79 are one state in three Rust draws, all 79 Python's; the listening set's points are
    steady (40 of 41 in eight draws). `bassoon_lip_follow.py steady` before any point is called a note.
  - **The map (B-216 to B-220, 2026-12-11; three draws a point):** the loosened tube's lost top was the
    measured holes' shortened chimneys, alone; refitted with them held (`lip-t2`) and the bell 30 mm
    shorter for A#1 (`lip-u1`) the tube tunes as well and keeps 4-8 kHz. On it **every note B♭1-C#4 has an
    in-tune line from soft to loud, a median 10.4 dB (4.8-17.7; TinySOL 17.3), under one law: breath kPa =
    8.4 - 5.8 x the lip's share of the note's pp force.** The soft end is a pp by level and bands; the loud
    end is 7 dB short and 4-8 dB dark of an ff. The lip's place is the third dial: further back it is
    louder, in tune and as bright as an ff on 8 of 14 low notes, less steadily (a pilot).
    `scripts/woodwind/bassoon_lip_map.py`; `lip_follow/listen_line/` awaits the ear.
  - **The place's dial and the lip at run time (B-221 to B-224, 2026-12-11 / 12):** the pad's place at
    3 to 7.5 mm on every note, three draws a point: the loud end a median 5.4 dB louder in tune with an
    ff's bands, **the range soft to loud a median 15.8 dB (8.3-21.2; TinySOL 17.3)**; the in-tune points'
    steady share falls from 96 % to 79-89 % further back. **One reed build with the lip's height and
    the pad's place as inputs per step** (`scripts/woodwind/bassoon_lip_live.py`, the loop in Rust too)
    plays the other builds' notes (82 of 84 points, a median 0.3 c apart; approximate under 2.5 N). On
    it a swell inside one note holds the note and returns the way it went (a median 10.0 dB; 15.7 dB
    with the place moved inside the note), a breath correction from the pitch heard brings C3 up within
    a few cents, and slurred phrases land every note on its pitch. G3's and G#3's loud end is
    path-dependent (30-90 c flat when slid there). The shorter bell lifts 1.4-2 kHz a median 4 dB
    (B-224). `lip_follow/live/listen/` awaits the ear.
  - **The phrase player, the vibrato and the random part (B-225 to B-237, 2026-12-12):** a practised
    path per note (a table over the dynamic, 26 of 28 notes within 15 c throughout, a median 15.5 dB;
    the low notes' pitch lever is the pad's place); a player that reads it
    (`scripts/woodwind/bassoon_lip_player.py`): tongued and slurred notes with a dynamic, every note
    placed (started where it starts cleanly, then moved): **twelve invented phrases x three draws, 104
    notes, one off its pitch (D2); Bach10's chorale part as written, 36 of 36.** Real bassoonists
    measured (`bassoon_wobble.py`): a vibrato of 4.1 Hz, 8 c peak to trough, from 0.6 s into a note,
    mostly pitch; straight notes' unsteadiness per band. The budget per note and dynamic measured by
    ramps; the lip carries the vibrato; the random part moves the breath, the lip and (the user's idea)
    the note's dynamic along its in-tune path, matching the players' pitch and slow level unsteadiness.
    **With draws no note is lost to the vibrato or the random part where its plain control holds (82 of
    84 cells).** Below C3 the vibrato's size had to be practised per note, starts are slow and patchy
    (the next session, to a human player's and no further:
    [BASSOON_ATTACK_HANDOFF.md](../BASSOON_ATTACK_HANDOFF.md)); G3 and D2 do not behave.
    `lip_follow/player/listen/` awaits the ear.
  - **In the model only, unheard**, a check script ([reports/woodwind/bassoon/lip_follow/README.md](../../../reports/woodwind/bassoon/lip_follow/README.md));
    [OPEN](OPEN.md) A12, [NEXT_STEPS](NEXT_STEPS.md) "2026-12-11".
  - **The user (2026-12-11):** "this is extremely promising, definitely the best result yet". Next, by the user's order: more notes sounding, then the ff's mids
    ([BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md), with a paste-ready prompt).
- **Since the record was written (2026-12-08, late; B-144, B-147-B-149):** the upper-notes practice ended 0 / 6,
  but **G3 held the darkest pp yet** (-14.5 dB re ff, bands within 0-7 dB of the players'); our lattice cutoff
  is 330-530 Hz (not too high); a blind LLM's map found no missed textbook lead but two new things, Szwarcberg
  et al. 2024's **localized nonlinear losses** (absent from our tube: [OPEN](OPEN.md) A9) and **writing to the
  experts** ([expert_emails/](../expert_emails/README.md), drafts for the user to send).
- **The ear since 2026-12-07:**
  - the closed chimneys on the deep reed, chosen for the tuned instrument (B-162);
  - the substepped reed, "much cleaner" (B-169);
  - the soft seal's files, the band files and the 4 kHz cut (B-186 to B-189);
  - the vowel (B-191);
  - the oboe's deep reed: D4, D4-A4 joined, then K. 314 on the per-note player, "now better than the
    original oboe": it replaces it (O-171 to O-182).
- **Awaiting the ear:**
  - run 1's D3 / G2 files, walk1's and walk2's best files;
  - the tuned instrument's renders (B-170, behind `main_bassoon(tuned=True)`);
  - the magic squeeze (B-173);
  - **the damped lip, `reports/woodwind/bassoon/lip_follow/listen/` (B-203, B-204): no per-file verdict recorded.**
  - **the damped lip over the range, `reports/woodwind/bassoon/lip_follow/listen_range/` (B-211 to B-214):
    28 notes B♭1-C#4 on the loosened tube beside TinySOL's ff and pp; C3, G2, D3 with the loud note, the pp,
    the old ff and the in-bounds tube.**
  - **the damped lip's dynamics, `reports/woodwind/bassoon/lip_follow/listen_line/` (B-218 to B-220): 28
    notes on `lip-u1`, soft / medium / loud beside TinySOL's pp and ff, the three in a row at their played
    levels, and on 8 low notes the loud note with the lip further back.**
  - **the lip at run time, `reports/woodwind/bassoon/lip_follow/live/listen/` (B-221 to B-223): 62 clips,
    per note a swell inside one note on the standard pad and one with the lip's place moved to the loud
    end, and four slurred phrases (a scale, two arpeggios with a dynamic, a fifth).**
  - **the phrase player with vibrato and the random part,
    `reports/woodwind/bassoon/lip_follow/player/listen/` (B-237): swells and phrases plain / vibrato /
    random part / with the dynamic's wander, a Bach chorale's bassoon part four ways, a scale at three
    balances.**

## How to use this folder

| file | read it for |
|---|---|
| [ESTABLISHED.md](ESTABLISHED.md) | what is known against reality, with its limits (notes, frequencies, dynamics). The limits are where the next hypotheses live. A separate list says what is only self-consistent. |
| [LEDGER.md](LEDGER.md) | every experiment, one row each, with quoted numbers, verdict, "retry only if" and links. Search it by ID, script or hook name. |
| [FAMILIES.md](FAMILIES.md) | the rows grouped by idea: what was tried at which depth, and what is left inside each family. Read the family before proposing anything in it. |
| [TOOLS.md](TOOLS.md) | each probe and measure: what it measures, how to run it, its known faults and fixed bugs, what to trust it for. |
| [DECISIONS.md](DECISIONS.md) | the user's calls and ear verdicts, dated and quoted. They constrain what is worth trying. |
| [NEXT_STEPS.md](NEXT_STEPS.md) | where to pick up (2026-12-11: the damped lip near the tip, the user's order and its handoff, [BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md); 2026-12-10: the top's hunt paused, two proposals for the user); the recommended order of work (2026-12-09): settle the passive path above 1.4 kHz, a measured test bench, a physical lag, a human reference; what to stop; a paste-ready prompt. |
| [OPEN.md](OPEN.md) | the open questions ranked, each with its cheapest decisive test; the contradictions and stale claims found while reading; how this record was checked. |

**Before proposing an experiment:** find its family in FAMILIES.md, read the rows' "retry only if", and check
OPEN.md's contradictions. Several claims in CLAUDE.md and the plans' Status sections are stale or wider than
their reports (OPEN.md, section C).

## House rules that matter here

From [CLAUDE.md](../../../CLAUDE.md) and the user's standing instructions:

- **Never present invented values as data.** Every value carries a source: the paper, `web: <url>`,
  `design: optimized (...)` or `provisional: model knowledge (...)`.
- **Replicate, then relax.** Real sources where they exist; gaps filled by sweeps inside physical ranges,
  judged on several checks against real players.
- **Check against reality before calling a mechanism done.** Self-agreement is not validation. Many "verified"
  results in this record are self-consistency only: ESTABLISHED.md lists them separately.
- **Judge whole notes, not attacks.** Screen with `describe.py` / `audit.py` before the user listens.
- **Loudness lies:** listening files at -20 LUFS. A darker note also reads quieter in rms / LUFS at the same
  fundamental, so compare levels by the flow's h1 or the mouthpiece.
- **The user's ear decides.** Held-note scores passed the wrong candidate at least three times (law6, the
  closing's kappa 1.5, the behavioural reed). Defaults change only with the user, and a fix heard as better
  becomes the default.
- **The user wants the deep reed, not another lumped variant** (2026-12-07, [DECISIONS.md](DECISIONS.md)).
- **Estimate run times first** from measured rates. Shell runs are ~60-90 s a note; a practice session is
  ~20 min; a reed-walk generation ~25 min. Pin BLAS to one thread when another job runs.
- **Patch with Write / Edit only**: no heredocs, no `sed -i`, no `python -c` with backticks. Write files as
  UTF-8 with LF.
- **Caches are keyed on code.** Editing `double_reed.py`, `oboe.py`, `bassoon_reed.py` etc. re-fits on next
  use, so batch such edits.
