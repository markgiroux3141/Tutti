# The oboe's tone: ideas to soften it (2026-12-16)

**Status: ideas only, nothing run.** A brainstorm with the user, written down so it isn't lost (the user: "these
are good ideas and I don't want to lose them ... I'll pick it up later"). It is about **the deep-reed oboe**,
the project's oboe since 2026-12-14 (LEDGER O-182), not the earlier lumped oboe that
[OBOE_BRIGHTNESS_PLAN.md](OBOE_BRIGHTNESS_PLAN.md) was written for.

The user's ask: our oboe is "a little too bright. A real oboe is a much more subtle sounding instrument than
ours." Which ideas were **not** tried in the double-reed record ([double_reed/](double_reed/README.md))?
Before building any of them, read [FAMILIES.md](double_reed/FAMILIES.md) and [OPEN.md](double_reed/OPEN.md)
A4 and A13, and write every result into the record (a LEDGER row, its family, OPEN), as for any reed work.

## Pick up here

1. Run step 0 (the diagnostic for the ear, below). It costs one render of K. 314's passages plus filters, and
   it decides which ideas are worth building.
2. If the ear points at the top octave: ideas 1 and 2 (no engine change), then 4.
3. If it points at 2-3 kHz: idea 3.
4. Ideas 5-7 are heavier and come after.

Every option that changes the model or the adopted reed goes to the user with numbers first; the ear on
K. 314, loudness-matched at -20 LUFS beside today's takes (`reports/woodwind/mozart_k314/`), is final.

## Where the brightness is (the record's numbers)

- **Under ~5.5 kHz D4 is within 5 dB of the Iowa oboist at every dynamic** (O-172). Over the whole range our
  harmonics are 7.9 dB from him, and the Philharmonia oboist is 8.6 dB from him (deep_reed README "The
  numbers"): there we are already as far from him as another real player.
- **The excess is the top octave, and worst at the medium dynamic** (O-173, D4): loud +11..+13 dB at
  7.5-13 kHz; medium +13..+22 dB at 5.5-13 kHz; soft within +8 dB everywhere. His mf is darker up there than
  his pp. Ours is the other way round.
- **Our medium and loud notes are too steady:** the level's sd over 50 ms frames is 0.05 dB, his 0.2-1.2 dB
  (O-173). There is no player's unsteadiness yet; K. 314 has a vibrato sized per note (O-181).
- Where the top is made: O-172 found that the blade's modes between 10 and 14 kHz carry part of it
  (`quasi_static_hz` 1.0e4 takes 6-10 dB off everything above 5.5 kHz; a numerical device, not physics),
  and that the cane's loss x 8 moves only 13-17 kHz (-9 dB). On the earlier oboe, Fable put half to three
  quarters of the energy above 4 kHz within 0.12 ms of the reed's closing
  ([OBOE_DARKNESS_FINDINGS.md](../fable/OBOE_DARKNESS_FINDINGS.md), experiment 6).

So the ideas below are the ones that act above ~5 kHz or on the mf, plus one measured fault at 2-3 kHz.

## Step 0: a diagnostic for the ear

Before building anything, find out *which band* the user hears as "too bright". K. 314's passages
(`scripts/woodwind/oboe_shell_k314.py`), four ways, each at -20 LUFS, labelled as diagnosis (not candidates,
deleted after):

- a. as today;
- b. the top cut: a low-pass from ~5.5 kHz (O-172's labelled roll-off, a 2nd-order low-pass at 4.75 kHz,
  brought D4's three dynamics within ~6 dB of the Iowa oboist above 4 kHz except mf at 5.5-10 kHz);
- c. a dip of ~6-7 dB at 2-3 kHz (the size of ESTABLISHED B2's excess, idea 3);
- d. heard at a listener's angle (idea 1), if it is built by then.

If b sounds like a real oboe, the work is the top octave (ideas 1, 2, 4, 5). If c does, the lattice (idea 3).
If neither, "subtle" may be the steadiness (idea 4) more than the spectrum.

## The ideas, cheapest first

### 1. Hear the oboe where a listener sits (no physics change)

- **What:** today's dry takes are the "monopole line": `rho / (4 pi) d/dt` of every hole's and the bell's
  outflow, summed, with no direction (`tutti/woodwind/air.py`'s header; O-183 calls it "today's monopole
  line"). A real oboe's bell points down at the floor, and a listener or a microphone in front is well off its
  axis.
- **Why it could work:** O-183 (2026-12-15; on the branch `winds-rust`, not on main yet:
  `scripts/woodwind/oboe_directivity.py`, `reports/woodwind/oboe/directivity/README.md`) found the bell
  carries 88-89 % of the power above 2.5 kHz and beams. Its own BEM pattern (`tutti.brass.bell`) is -4.7 dB
  abeam at 4-8 kHz and -10.9 dB at 8-16 kHz: the size and the band of the excess that is left.
- **The precedent:** the trumpet was 14 / 20 dB over Iowa and the Philharmonia at 4-8 / 8-16 kHz on its
  axis; heard 45 deg off it, "45 degrees sounds much better for all dynamics" (TRUMPET_PLAN.md "The loud
  tone", `trumpet_lab.RAD`, `radiation.POINTS["off_45"]`). There only what the listener is sent changed: the
  fits and levels stayed on the axis. Do the same here.
- **How:** take the held-note sets (D4 `note/D4/listen3/`, the levels files of `note/phrase/range3/`) with
  their sources kept (O-183's wrapper of `shell_rust.simulate`), send them to a point in front of the player
  at the bell's real angle, and compare per band with the Iowa oboist. If the 7.5-13 kHz gap closes, K. 314
  at that point for the ear.
- **To find:** the playing angle (the bell below horizontal; provisional: model knowledge until sourced; TU
  Berlin's capture geometry in O-183's README is one lead); where Iowa's microphone stood relative to the bell.
- **Against:** O-038 tried directivity on the earlier oboe and found nothing, but its excess was at 2-6 kHz
  and its pattern weaker. On the bassoon a human's sound power is as dark as the front capsules (B-190), so
  direction was not the bassoon's missing edge. In the room the oboe already radiates with directions at
  order 2 (O-183), so this matters most for the dry takes and the composer app.

### 2. Start, then settle (the player only)

- **What:** the note is tongued on today's robust point, then the embouchure moves to a darker state that
  can't be tongued from silence. This is the clarinet's step 1, adopted 2026-12-16 (CLARINET_DEPTH_PLAN.md
  "The range": a pp starts at pp's breath and settles).
- **Why it could work:** Fable found the earlier oboe's mf was such a state: slit / 1.5, the lips' damping
  x 2-4, the pressure swing 1.0-1.2 p_M, reached by moving the embouchure 0.15-0.40 s after a tongued attack,
  in tune and steady, on Iowa's mf top on E4, A4, C5, E5 ([OBOE_DARKNESS_FINDINGS.md](../fable/OBOE_DARKNESS_FINDINGS.md)
  "The answer", experiment 4). **Every deep-reed map (`n7`) was built from tongued starts from silence** (O-173:
  "every point a tongued accent start from silence"; the README: a note's point is the middle of its band
  "above silence"), so states only reached by continuation are invisible to it. FAMILIES section 9 lists
  "the oboe's notes by continuation" as untried. It aims at the medium dynamic, the worst cell.
- **How:** from each note's medium point on the run-time reed (`scripts/woodwind/oboe_shell_live.py`; O-171's
  soft point was already reached this way) move lip force, breath and the pad's place over 0.3-1 s; keep the
  held states that are whole, in tune and steady; score their top against the Iowa oboist's mf. Templates:
  the clarinet's `clarinet_soft_probe.py sweep` / `settle-table` (on `winds-rust`) and the bassoon's
  practised paths (B-226 to B-228).
- **Against:** the earlier oboe's settle (`Oboe.settle`, O-072 / O-073) was not adopted: robust states for
  9 notes, none for B3-D#4. The deep reed's low notes have a narrow band (A#3-E4 0.25-1.75 kPa of breath
  between silence and the octave, OPEN A13 item 2), so they may have no room to settle.

### 3. The open-hole lattice (a measured fault, never fixed)

- **What:** the fingerings with open holes are ~7 dB too resonant at 2-3 kHz against measured oboes
  (ESTABLISHED B2: E4 vs the Strasser +7.0 dB, every key open vs the YOB-441 +7.3, while the all-closed Bb3
  vs the Howarths is -3.7; different instruments, impedance only, to 3 kHz). D4, the best-matched note, has few open holes; most of K. 314 is on
  open-hole notes.
- **What the hole model lacks** (`air.py`'s header and constants; the deep reed's loop in
  `crates/tutti-woodwind/src/shell.rs`): each open hole has an end-corrected mass, Bernoulli's loss, the
  chimney's viscous loss and a radiation mass in parallel with `rho c / A`. Missing:
  - the holes' external interaction (Lefebvre, Scavone & Kergomard 2013): OPEN A4's cheapest test,
    `scripts/woodwind/oboe_register.py imp` with it; Bb3 must stay on the Howarths;
  - key pads and fingers hovering over open holes (zero mentions in the record): the curtain `2 pi b h` is
    modelled, the pad's effect on the hole's mass and radiation is not (to read: Nederveen's book and Keefe
    1982's tone-hole theory treat a pad over a hole);
  - the bell's inward rim and its resonance hole (the design's bell is a three-point flare,
    `oboe_design.BELL_POINTS`; provisional: model knowledge, a measured bell profile is needed).
- **How:** the linear check first (seconds), then the census's best per note re-scored on the corrected tube
  (A4), then the holes refitted only (`oboe_shell_phrase.py retune --free holes`; the tube's rule: the bore and
  the bell are the tone, O-176), and a heard note's harmonics checked after.
- **Against:** the earlier oboe's upper peaks lowered by hand in the loop (`hf:`, O-134) did not move its h1.

### 4. A player's unsteadiness, and the closing's jitter

- **What:** a real reed never closes at the same instant twice, which smears the top harmonics; ours locks
  into a pulse train (level sd 0.05 dB against the player's 0.2-1.2). Part of "subtle" may be that, not the
  mean spectrum.
- **How:** two layers.
  - The player: a wander of breath and lip sized to oboists' held notes, as the bassoon's
    (`scripts/woodwind/bassoon_wobble.py`, B-229, B-236) and the clarinet's (`scripts/woodwind/clarinet_human.py`,
    C-008 / C-009; the user chose half the measured size there, and half for the trumpet's drift).
  - The physics: turbulence at the slit as a source of cycle-to-cycle jitter ("slit turbulence as physics" is
    untried, FAMILIES section 6). Measure first: the period jitter and the top harmonics' phase coherence on
    the Iowa and Philharmonia oboists' held notes.
- **Against:** the earlier oboe's "turbulence at the slit, a 3 % stand-in" (O-017) was not adopted. This
  changes texture more than the average spectrum; the measures above won't show it, the ear will.

### 5. Scrape the reed as an oboist would

- **What:** oboists darken a reed by how they make it: more wood in the heart and back, a thicker gouge, a
  longer scrape, the shape's width (reed-makers' lore: **needs a source**; measured oboe scrape profiles to
  find). The deep reed's blade (O-157) has a provisional scrape, fitted as a whole to Almeida 2007's bare reed
  (E 25.6 GPa, tip 0.359 mm: deep_reed README).
- **Why it could work:** the blade's modes at 10-14 kHz carry part of the top (O-172); their place and damping
  follow the thickness. The user's "reed scraping" (2026-12-11) is listed and never run on any shell reed
  (FAMILIES section 3).
- **Cost:** each scrape is a new reed with all 27 notes re-mapped (a map ~1.5 min a note on 8 cores), the lines
  and the holes' tuning after; it touches the adopted reed, so a held-note A / B for the ear first
  (one note, then a few) before stacking. The user allows a reed per range or per note if slurs stay real.

### 6. What the 0.05 cm³ at the reed's top stands for

- **What:** the air volume at the reed's top (`lump_m3` 5e-8, design: optimized, O-173) darkened D4 by -3 / -4
  / -3 / -5 / -11 dB at 4-5.5 / 5.5-7.5 / 7.5-10 / 10-13 / 13-17 kHz with the bands under 4 kHz within 0.7 dB;
  from 0.075 cm³ the loud note goes to the octave. It works but means nothing physical yet (FAMILIES section 7:
  "what the lump stood for", untried).
- **A candidate:** the flattened channel between the blades as a lossy duct. A narrow slot loses far more to
  its walls at high frequency than a round tube of the same area (the boundary layer's loss goes with the
  perimeter over the area). Read first whether `shell.rs`'s channel carries any wall loss. A sourced version
  that darkens without the octave's cost would replace a fitted number with physics.
- **Against:** the earlier oboe's channel duct and reed volume (O-063, lumped) failed.

### 7. Losses at the bell and holes at high amplitude

- Vortex shedding at the bell (`p = rho C_nl v|v|`; Szwarcberg et al. 2024, B-149, OPEN A9) is absent; the
  holes' jet loss is there (`HOLE_LOSS`). It acts on loud notes only, so it is the weakest lead for the mf.

### The floor: a labelled roll-off

O-172's 2nd-order low-pass at 4.75 kHz is a hack, not physics; rendered once on D4. It stays the user's call
and the fallback if nothing physical closes the top.

## Already tried: don't retry unknowingly

From FAMILIES and the LEDGER (the earlier oboe unless said):

- lip damping, mass, tissue: 15+ passes on both reeds (section 1); the deep reed's pad is already Gazengel's
  damping at a quarter (O-172);
- the reed's own loss (section 2); the cane's loss x 8 on the deep reed moves only 13-17 kHz (O-172);
- lag, two-rate, viscoelastic response (section 4; the lag in K. 314, O-138, failed the in-tune screen);
- rounding the closure, contact softness, the lopsided and twisted blades (section 5);
- the capillary water film (O-067: it "acts after the flow has already fallen");
- the viscous slit and the gap's film (section 6; B-172, B-173);
- the airway and vocal tract (O-039, O-135, B-107, B-174);
- extra wall loss x 1.5-2, three times ("silences the low notes"); the EQ to the players (O-074) only showed
  the gap is the source's;
- kappa 1.5 with heavy lips (O-116 to O-121, dark without the formant); the behavioural reed (O-127, "fake");
- the leak (O-071, "no leak"); the earlier oboe's settled embouchure (O-072 / O-073, not adopted).

## How to judge a candidate

- Screen per note at soft / medium / loud: the harmonics' distance to the Iowa oboist (O-171's measure,
  `oboe_shell_note.py refs` and the `levels_<note>` files), the bands above 5.5 kHz, and the players'
  signature (mf darker than pp up there); the Philharmonia oboist as the second anchor.
- Keep what the user liked: the dynamics (levels files' median 12.9 dB, the Iowa oboist's 14.4), the attacks
  and slurs, the notes landing (`range3/`: 427 of 447); the describer and audit on K. 314.
- Then the ear on K. 314 at -20 LUFS beside today's. A darker tone that loses the dynamics or the slurs is a
  regression.
