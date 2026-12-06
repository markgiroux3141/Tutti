# The real reed's closing, with real physics (2026-12-05)

From [docs/woodwind/OBOE_CLOSING_HANDOFF.md](../../../../docs/woodwind/OBOE_CLOSING_HANDOFF.md). The hand of God
showed that our oboe sounds like Iowa when the reed's opening has the player's shape. The tube and the flow law are
right; our reed slams shut where the real one closes gently. This step looks for real physics that closes it gently.

Probes only. Nothing in the engine, the instrument or its config changed. The scripts:

- [scripts/woodwind/oboe_closing.py](../../../../scripts/woodwind/oboe_closing.py): `target` (C0 + C1), `refs`,
  `loopfit`, `screen`, `rank`;
- the new hooks in [scripts/woodwind/oboe_reed_edge.py](../../../../scripts/woodwind/oboe_reed_edge.py): `fa`, `an`,
  `kp`, `sd`, `sdr`. With every hook off the hooked reference is still `double_reed.simulate` to the last bit
  (`oboe_reed_edge.py check --notes A#3 E4`: max |diff| 0);
- `oboe_god.Puppet` got a ramp and the tongue (`oboe_god.py run --ramp`; the default is unchanged).

**Status:** **a heavy, overdamped, nearly shut reed (the lips per note) with the one measured closing law
(Grothe's kappa 1.5) plays A#3-E4 at mf as dark as Iowa, clean, in tune and dark from the attack, on a
self-oscillating reed (no God).** The lips make the darkness; the law makes those states speak at a softer breath
and in tune. F4, ff, a louder breath (the octave) and the level are open. **The user's ear: not adopted** (darker,
but fundamental-heavy and chaotic in phrases; "The user's ear" below). Next: a behavioural reed first.

## C0. The reference, dark from ~50 ms

The god reference (L3: our oboe, closed loop, Iowa's opening clocked by its own bore) now ramps in over the note's
first 50 ms instead of 0.2-0.45 s, and a tongue on the tip shuts what the air sees. The players are bright only for
~50 ms (reports/woodwind/oboe_emitter/README.md Sec. 1). Top in dB (4-16 kHz share), `target.json` `god_ref`:

| | A#3 | B3 | C4 | D4 | E4 | F4 |
|---|---|---|---|---|---|---|
| Iowa mf | -45.8 | -42.5 | -37.7 | -32.7 | -39.3 | -41.3 |
| today | -22.2 | -24.5 | -20.3 | -26.8 | -18.6 | -13.9 |
| god ref, held | -49.2 | -37.5 | -37.9 | -34.0 | -39.4 | -34.4 |
| god ref, 30-130 ms after the note's start | -48.8 | -37.9 | -36.9 | -32.5 | -39.8 | -40.2 |
| gain (Iowa's flow x) | 0.7 | **0.7** | 0.5 | 0.5 | **0.5** | 0.5 |
| pitch (c) | +12 | -10 | -10 | +2 | +1 | -1 |

- Dark from the first window on every note, in tune.
- **B3 and E4 changed gain.** At the old gains (1.0) the early ramp squeaked on B3 and jumped two octaves on E4
  (`refs`: E4 at 1.0 plays +1450 c whatever the ramp). Both lower gains are also feasible (no flow against the
  pressure) and sit closer to Iowa's top (B3 -37.5 against -32.5). The C1 target uses the same gains.
- **D4's reference carries the describer's "squeak"** at every ramp (its only feasible gain is 0.5). Its top and pitch
  are right; listen before trusting it.
- **G4 and C5 don't hold** under the early puppet (G4 -180 c and bright, C5 +43 c). Their targets are in
  `target.json` for reference only.
- Levels: the reference is 3-10 dB quieter than today (E4 -9.5 dB): the players' absolute level is unknown (gain).
  The listening files are loudness-matched anyway.

## C1. The target: the opening a real reed must make

From L2 at the reference's gain: one period of Iowa's required opening S(t), the drop the engine's reed is driven
by, dpc = p_m - p_c (the staple's pressure plus the recovery's suction), and the flow, on the player's own phase
([target.json](target.json), [target.png](target.png)). Areas are x today's rest opening S0 per note.

| | A#3 | B3 | C4 | D4 | E4 | F4 |
|---|---|---|---|---|---|---|
| opening mean, target / today | 0.21 / 0.71 | 0.26 / 0.67 | 0.22 / 0.69 | 0.11 / 0.55 | 0.08 / 0.45 | 0.10 / 0.60 |
| shut share, target / today | 0.05 / 0.11 | 0.03 / 0.12 | 0.05 / 0.12 | 0.11 / 0.12 | 0.07 / 0.15 | 0.06 / 0.14 |
| of which pushed shut (dpc > 0, flow 0) | 0.04 | 0.02 | 0.04 | 0.11 | 0.06 | 0.05 |
| closing 80 -> 10 % (ms), target / today | 0.26 / 3.5 | 0.27 / 3.0 | 0.31 / 2.8 | 0.70 / 2.6 | 0.20 / 2.2 | 0.78 / 2.0 |
| reopening 10 -> 80 % (ms), target / today | 0.89 / 0.17 | 3.3 / 0.21 | 2.5 / 0.20 | 2.1 / 0.17 | 1.8 / 0.12 | 1.8 / 0.09 |
| dpc swing (kPa), target / today | 14.9 / 31.6 | 9.7 / 20.4 | 7.9 / 24.7 | 7.2 / 19.9 | 5.1 / 17.8 | 7.6 / 27.5 |
| dpc range (kPa), target | 0.9-15.8 | 1.4-11.1 | 0.3-8.1 | 0.5-7.7 | 2.1-7.2 | 1.0-8.6 |

- **The shut share is real closure**, not an artifact of the inversion: where L2's opening is 0, the drop is pushing
  (dpc > 0, no flow) on all but 0-1.6 % of the period. L2 can't tell the opening only where the drop is <= 0 or the
  flow is ~0 (`undetermined`, grey in the plot).
- **It is the reopening that differs most.** Today's reed closes over 2-3.5 ms and snaps open in 0.1-0.2 ms, then
  rings. The target closes in 0.2-0.8 ms and reopens over 0.9-3.3 ms. Today's drop then swings 2-3x the target's: the
  slam's spike.
- **The loop (opening against drop) is convex** ([target.png](target.png), bottom row). The opening falls fast at
  small drops and then has a long tail, nearly but not quite shut, out to 8-15 kPa. Today's is the linear law: open
  to ~5 kPa, shut at ~13 kPa (p_M), then shut while the drop spikes to 20-30 kPa.
- **Static laws fitted to the loop** (`loopfit`, [loopfit.json](loopfit.json); in the flow's domain, so the
  ill-conditioned small-drop points weigh little). They leave 27-78 % of the flow's variance, so the dynamics
  matter (the loop's hysteresis, its area over its box: 0.06 on E4 to 0.39 on D4). But on every note the two-slit and
  roll laws beat the linear one. In the two-slit fit the main slit closes at only **2.0-3.1 kPa** (E4 4.8), at or
  below the ~3.8-4.2 kPa breath, and a stiff remainder of **0.15-0.31 S0 (0.2-0.6 mm^2)** carries the flow and
  closes at **7.5-15 kPa**. So the player's reed is nearly shut at the mean drop and opens when the staple's pressure rises
  toward the mouth's.
- **The hysteresis is moderate** (0.06-0.39), so the target is a quasi-static law plus real dynamics; no static law
  alone can reach it.

## C2. Our reed against a real carved one

The full inventory with sources: [C2_inventory.md](C2_inventory.md). What matters here:

- **The one measured closing law that resists closure** is Grothe's (bassoon reed, optical, every embouchure):
  S = S0 (1 - dp / p_M)^kappa, kappa 1.5 +- 0.05 (Grothe 2014 Eq. 4.20c, Figs. 4.13-4.20). Its stiffness grows
  without bound toward closure. Almeida 2007 Fig. 13 fitted the same way gives kappa 1.36 rising and 2.11 falling
  (derived; 0.77-1.29 with the recovery credited upstream). Ours is kappa 1 up to a contact at 0.
- **The slit closes from its corners** (Grothe Fig. 4.12): the equivalent width is flat to h ~ 0.4 mm, then
  collapses. That progressive contact is the physical cause of kappa > 1. The area is linear in the tip's height
  otherwise (Almeida 2002 Fig. 11), so the handoff's "area ~ h^1.5-2" has no source.
- **Near closure the flow stops being a sharp-edged jet** (Grothe p. 72, 80-81: below h ~ 0.3 mm the vena contracta
  vanishes; past 0.5 p_M a Poiseuille gap model fits better). A viscous gap puts a pressure ramp under the narrow
  zone, which weakens the closing force there.
- **The lips cover most of the blade** (Vergez 2003 p. 6; Grothe p. 53) and stiffen the slit near closure (Grothe
  Fig. 4.19b). Lip numbers exist only for a clarinet (Gazengel 2007: 2-6.3 g, 5.8-29 N s/m, a resonance at 57-323 Hz,
  Q ~1.5) and a bassoon.
- **Lipless reeds on artificial mouths slam too** (Almeida 2002 Fig. 10: mean 0.49-0.57 of the maximum, shut
  15-20 %; Vergez 2003 Fig. 12: mean 0.84 S0). The target's gentleness is not in those films, so it needs what they
  lack: the lips and the player's lower p_M.
- **Where the closing force acts** (the hook `fa`): the staple's recovery is only ~300 Pa at our flows against a
  10-30 kPa drop, so moving the force from p_c to p_r can't matter (screen 1 agrees: `fa:1` is within 1 dB of today).
- **Not in any local source:** the oboe's scrape, tip thickness and edge radius, and an oboe reed measured with lips.
  Two papers would help (the user may fetch them): Almeida, Vergez, Causse & Rodet, ISMA 2004 Nara, "Physical model of
  an oboe: comparison with experiments" (the power law on an oboe reed), and the image-analysis paper, Acta Acustica
  93 (2007) 645-658.

## C3. Mechanisms on the real, self-oscillating reed

Held notes at mf (2.1 s) on the Python reference, seed 1. Each hook ramps in at 0.2-0.45 s after the note speaks (the
attack is today's), and is scored on the held second. A note "plays" when it speaks, is within 35 c and the describer
finds no fault. Top vs Iowa mf in dB; "dist" is the opening's period against the target, rms / rms (today 2.2).

The hooks (every value sourced or tagged):

| hook | mechanism | values tried | source |
|---|---|---|---|
| `fa:share` | (a) a share of the blade sees the recovered pressure | 1 | the range 0.2-0.6 is `provisional: model knowledge` (C2 row 3); 1 bounds it |
| `an:n` | (b) the lens: area ~ deflection^n below rest | 1.5, 2 | the handoff's guess; C2: no source (area is linear in h) |
| `kp:kappa` | (c) the measured closing law as a stiffness | 1.36, 1.5, 2.11 | Grothe 2014 (1.5 +- 0.05); Almeida 2007 Fig. 13 (derived 1.36 / 2.11) |
| `sc:k,at` | (c) a progressive contact (the clarinet's roll form) | 1.46,0.415; 5,0.4; 15,0.4 | Dalmont 2003 Fig. 8 (the clarinet's fit); the others `design: swept` |
| `sd:mm2,kPa` | (c') the sides as a stiff second slit, absolute | 0.26,80; 0.26,15 | Almeida 2007 Fig. 13 (bare reed, `MEASURED_*`); 15 kPa from C1's two-slit fit |
| `sdr:share,pfac` | (c') the same, relative to the cell | 0.078,2.31 | the engine's measured closure |
| `vs:l_mm,share` | (d) the tip's viscous gap in series, half its drop on the blade | 4, 8 mm; 0.5 | Grothe p. 81 (a Poiseuille gap past 0.5 p_M); l `provisional: model knowledge` (C2 row 4: 1-5 mm) |
| `pm:x`, `ks:x` | (e) the operating point: p_M x (S0 shrinks), or p_M and k_s x (S0 kept, a softer reed) | 0.6, 0.4, 0.25 | the fit's p_M 4-7 kPa (oboe_god `fit`); C1's 2-3 kPa |

### Screen 1: one mechanism x one operating point (`s1.json`, 588 notes)

14 mechanisms (none, `fa:1`, `an:1.5`, `an:2`, `kp:1.5`, `kp:2.11`, three `sc`, `sdr`, two `sd`, two `vs`) x 7
operating points (none; `pm` 0.6 / 0.4 / 0.25, S0 shrinking; the same with `ks`, S0 kept) on A#3-F4.

- **No mechanism darkens the playing oboe much.** The variants that play all six notes are 1-2 dB darker than
  today: `sc:1.46,0.415` (the clarinet's roll) +17.9 dB over Iowa, `kp:1.5` +18.1, `an:1.5` +18.5, today +19.4.
- **Where a mechanism moves the opening near the target, the note leaves its register.** Of the 267 runs whose
  opening came within distance 1.3 of the target, 162 jumped to the octave or the twelfth (or doubled), 35 warbled
  or sat in between, and 70 played cleanly. The dark state exists in our oboe, but the upper registers own it.
- **This is what the hand of God hid.** Its clock is a band-pass at the note's fundamental: the puppet hears only the
  pressure's fundamental, so it also picks the register. A physical reed responds to every harmonic of the drop.
- **A few clean, in-tune states are darker**: E4 `vs:4,0.5+pm:0.6+ks:0.6` -32.7 (today -18.6, Iowa -39.3), E4
  `sd:0.26,80+pm:0.6` -30.7, C4 `sc:5,0.4` -29.4 (today -20.3). None of these holds on the other notes.
- **(a) is dead, as C2 predicted**: `fa:1` is within 1 dB of today on every note that plays.

### Screen 2: the lips' dynamics added (`s2.json`, 312 notes)

The register needs a reed that answers the fundamental more than its harmonics. The lips add mass and damping
(C2: the clarinet lip, Gazengel 2007), so the reed's resonance x 0.5 / 0.3 (`fr`, more mass, the static law kept) and
its damping x 3 (`dm`) were added to `kp:1.5`, `sc:5,0.4`, `sd:0.26,80` and `vs:4,0.5` at `pm` 0.6 / 0.4 /
0.6 + `ks`.

- **With the damping up, clean, in-tune dark states appear on the physical reed:**

  | note | variant | top (Iowa) | shut | level vs today |
  |---|---|---|---|---|
  | A#3 | `sc:5,0.4+pm:0.6+fr:0.5+dm:3` | -62.0 (-45.8) | 0 | -9.7 dB |
  | C4 | `vs:4,0.5+pm:0.6+dm:3` | -43.1 (-37.7) | 0 | -10.3 dB |
  | C4 | `sc:5,0.4+pm:0.6+ks:0.6+fr:0.5+dm:3` | -39.8 (-37.7) | 0.01 | -6.1 dB |
  | E4 | `vs:4,0.5+pm:0.6+ks:0.6+dm:3` | -41.5 (-39.3) | 0 | -4.8 dB |
  | E4 | `sd:0.26,80+pm:0.6+dm:3` | -39.7 (-39.3) | 0 | -8.8 dB |

  So the regime between "never shuts" (too dark: the reed-alone table's left column) and "slams" (today) is there
  on a self-oscillating reed. The target sits inside it (shut 3-11 %).
- **B3 and D4's in-tune dark states read "squeak", but only in the attack and the hook's ramp** (the describer's
  segments: squeaks at 0.06-0.74 s, then a clean "note" to the end). From here on the held note is judged on the
  words of the segments past 0.8 s (`held_words`); the attack is judged separately, unramped.
- **No one variant holds across the notes** (the best plays 4 of 6). Per-note values are the replicate step (C4).

### The grids: the lips with the closing law, unramped (`g1.json` 870 notes, `g2.json` 432)

From here on every hook and factor is on from the first sample: the note must speak by itself and be dark from the
attack. `g1`: `kp:1.5`, `sc:5,0.4` or `vs:4,0.5` x p_M 0.5-0.8 x damping 2-4 x resonance 1 / 0.5 x S0 kept or shrunk.
`g2`: kappa 1.5 and 2.11 (the sourced ends) x p_M 0.5 / 0.6 / 0.7 x damping 3 / 4 / 5 x resonance 0.4 / 0.5 / 0.7 / 1.

- **The measured closing law with the lips' operating point is the one that works.** `kp:1.5` (Grothe's kappa) with
  p_M x 0.5-0.7, damping x 4-5 and resonance x 0.4-0.7 gives, on A#3-E4, clean held notes in tune whose top is within
  a few dB of Iowa's, dark from the first window (30-130 ms: -48 to -63 dB), with attacks the describer passes. It
  also has the best opening distance to the target of any family (0.4-0.8; today 3.0). The roll (`sc`) and the
  viscous tip (`vs`) find dark states on a few notes only.
- **It closes gently but it does close**: shut 13-23 % of the period (the target 3-11 %; today 10-15 % slammed), the
  drop's swing 6-11 kPa (the target 5-10; today 18-32).
- **The landscape is patchy.** Neighbouring settings flip between the note and its octave or twelfth (the `R` cells
  below), and the S0-kept variants (`ks`) mostly jump: a smaller opening, not a softer reed, is what holds.
  kappa 1.5, damping x 4, top vs Iowa (R: another register, x: a fault in the held note, sil: no note):

  | p_M x, resonance x | A#3 | B3 | C4 | D4 | E4 | F4 |
  |---|---|---|---|---|---|---|
  | 0.5, 0.4 | **+8.0** | sil | sil | sil | sil | -6.9 R |
  | 0.5, 0.5 | +15.7 | sil | **+2.1** | sil | -7.7 R | +18.8 R |
  | 0.5, 0.7 | +5.7 R | -6.2 R | -7.6 R | -9.7 R | +9.4 x | +25.2 x |
  | 0.6, 0.5 | +13.3 | sil | +0.2 | sil | **+0.0** | +11.4 R |
  | 0.6, 0.7 | -9.6 R | +5.2 | -18.6 R | -15.5 R | +2.6 R | +25.0 x |
  | 0.7, 0.7 | +16.9 R | +5.1 | +11.1 | **-1.1** | +0.1 R | +23.9 R |

  (B3's best is at damping x 5: p_M 0.5, resonance 0.7, +0.4.)
- **F4 has no dark state with kappa alone** (the best clean one is +23 dB; its embouchure's resonance is the
  highest, 3.7 kHz).
- **kappa 2.11** (Almeida's falling branch) reaches A#3 at -1.3 dB (p_M 0.5, damping 5, resonance 0.4) but is no
  better elsewhere.
- **What the lips come to, in absolute terms**: the reed's resonance under the lips 640 (A#3), 980 (B3), 750 (C4),
  1160 (D4) and 1610 Hz (E4), roughly rising with pitch; damping 12,000-24,000 1/s, so Q ~0.3-0.5: overdamped. That is
  what `oboe_god.py fit` found for the player's reed from Iowa's opening (quasi-static, overdamped, p_M 4-7 kPa). Here
  p_M is 6.5-9 kPa (Grothe's bassoon: 8.7-9.5). The clarinet lip's own damping (Gazengel 2007: c / m = 0.9-14.5 x 10^3
  1/s) brackets most of it; E4's 24,000 is beyond it.
- **The cost is level**: these notes are 10-16 dB quieter than today at the same breath (the god reference was 3-10 dB
  quieter). A reed that barely closes passes less flow.

### Robustness (`g3.json`, every pick on every note x 3 seeds; `g3f.json`, F4)

- **The seeds agree**: every per-note pick plays the same note, clean, on all three seeds (top within 0.1 dB).
- **No single set carries across the notes**: each pick plays only 1-3 of the six. With the viscous tip added
  (`vs:4,0.5`, one reed for all notes) almost every note stops or jumps.
- **F4 has no clean state** in 54 more tries (kappa 1.5 with and without the tip, p_M 0.5-0.7, damping 2-4,
  resonance 0.3-0.5): twelfths, in-betweens or 40-100 c flat.

## C4. Replicate, then relax

**The replica** (one reed law for every note, the lips per note; `design: fitted to the hand-of-God target
(oboe_god / oboe_closing)` on top of Grothe's measured kappa):

| note | variant (x today's embouchure cell) | p_M (kPa) | f_r under the lips (Hz) | damping (1/s) |
|---|---|---|---|---|
| A#3 | `kp:1.5+pm:0.5+dm:4+fr:0.4` | 6.5 | 640 | 12,000 |
| B3 | `kp:1.5+pm:0.5+dm:5+fr:0.7` | 6.5 | 980 | 15,000 |
| C4 | `kp:1.5+pm:0.5+dm:4+fr:0.5` | 6.5 | 750 | 12,000 |
| D4 | `kp:1.5+pm:0.7+dm:4+fr:0.7` | 9.1 | 1160 | 12,000 |
| E4 | `kp:1.5+pm:0.6+dm:4+fr:0.5` | 7.8 | 1610 | 24,000 |
| F4 | none found | | | |

(Today's cells: p_M 13 kPa on all five, f_r 1606 / 1397 / 1508 / 1651 / 3221 Hz, damping 3000 / 3000 / 3000 / 3000 /
6000 1/s.)

Held notes at mf, seed 1 (the target's values after the slash; today's in the last rows):

| | A#3 | B3 | C4 | D4 | E4 |
|---|---|---|---|---|---|
| top (Iowa / Philharmonia mf) | **-37.8** (-45.8 / -54.3) | **-42.1** (-42.5 / -48.6) | **-35.6** (-37.7 / -45.3) | **-33.8** (-32.7 / -47.5) | **-39.3** (-39.3 / -48.1) |
| god reference | -49.2 | -37.5 | -37.9 | -34.0 | -39.4 |
| today | -22.2 | -24.5 | -20.3 | -26.8 | -18.6 |
| pitch (c) | 0 | -2 | -1 | -4 | -12 |
| first 30-130 ms | -54.9 | -52.3 | -57.0 | -48.8 | -62.9 |
| opening mean (x S0) | 0.14 / 0.21 | 0.12 / 0.26 | 0.13 / 0.22 | 0.22 / 0.11 | 0.11 / 0.08 |
| shut share | 0.18 / 0.05 | 0.21 / 0.03 | 0.23 / 0.05 | 0.15 / 0.11 | 0.21 / 0.07 |
| reopening (ms; today 0.1-0.2) | 0.92 / 0.89 | 0.94 / 3.3 | 0.83 / 2.5 | 0.66 / 2.1 | 0.87 / 1.8 |
| drop's swing (kPa; today 18-32) | 9.4 / 14.9 | 5.9 / 9.7 | 7.4 / 7.9 | 10.0 / 7.2 | 6.9 / 5.1 |
| distance to the target (today) | 0.44 (2.48) | 0.61 (1.65) | 0.69 (1.93) | 1.16 (3.46) | 0.81 (4.53) |
| level vs today / vs god ref | -13.8 / -7.5 dB | -14.7 / -8.4 | -15.6 / -6.3 | -10.0 / -0.8 | -11.3 / -1.8 |
| the describer | note | note | note | note | note |

- Within 2 dB of Iowa on B3, C4, D4 and E4; A#3 8 dB brighter than Iowa (but 15 dB darker than today). A#3 at
  kappa 2.11 (Almeida's falling branch) reaches -47.1 (p_M 0.5, damping 5, resonance 0.4).
- The reed closes gently but more often than the player's (shut 15-23 % against 3-11 %); its reopening is 4-8x
  slower than today's, still faster than the target's on B3-E4.
- **The start is darker than the held note** (-49 to -63 in the first 130 ms, settling by ~300 ms): a soft start,
  where the players are a little brighter for ~50 ms. Listen for it.

**The relax step: no single set.** The cross-product (`g3.json`) shows each note's lips play only their own note
(and 0-2 neighbours). What is common: damping x 4-5 (12,000-24,000 1/s, overdamped) and p_M x 0.5-0.7 (6.5-9 kPa).
The resonance under the lips rises with pitch except for B3 (980 Hz) over C4 (750); a monotone path (C4 at p_M 0.7,
resonance 0.7: 1060 Hz) costs C4 9-11 dB (`g2`: +11.1 over Iowa). A smooth law would have to be fitted with the ff
cells and the rest of the range, which is the adoption's work, not this probe's.

## C5. Judged

- **Pitch**: within 12 c on all five (E4 -12 c).
- **The low phrases** (`phrases`, [phrases.json](phrases.json); each note's lips from its key-down, gliding over 20
  ms; F4 and G4 have no candidate, so they play kappa 1.5 on today's lips): the slurred phrase clean on all 8 notes
  (today: clean); the tongued scale clean but G4 (in-between). In context the candidate's notes are 14-31 dB darker
  than today's (the top per note in the phrase: A#3 -39.3, C4 -35.7, D4 -38.3, E4 -49.8 tongued; C4 -37.6 / -35.6,
  D4 -33.8, E4 -39.3, A#3 -37.8 slurred), while F4 (-15) and G4 (-20) stay today's bright. F4 will stick out.
- **ff is not solved** (`ff.json`, vel 1.0, the mf lips): B3, D4 and E4 jump to the octave. A#3 and C4 hold but barely
  brighten (A#3 -37.8 -> -36.9), where Iowa brightens 14 dB from mf to ff. So the candidate at ff is 5 dB (A#3) and
  10 dB (C4) darker than Iowa's ff, against the rule "ff no darker than the players' ff". The players' ff needs its
  own lips (the embouchure's ff cells), which this probe didn't fit.
- **The control: the lips without the law** (`control.json`, the same per-note `pm` / `dm` / `fr`, kappa 1): nearly as
  dark (A#3 -40.7, B3 -40.8, C4 -35.4, E4 -36.7) but flat (A#3 -34 c, C4 -18, E4 -15, B3 -10), and D4 never shuts
  (-61.5, too dark). So **the lips make the darkness; kappa 1.5 puts it in tune and plays D4.**
- **Breath x 0.88 / 0.95 / 1.05** (`breath.json`; the settle search's robustness test, and the handoff's "mp breath
  -5 %"):

  | | A#3 | B3 | C4 | D4 | E4 |
  |---|---|---|---|---|---|
  | kappa 1.5 + lips | 3 / 3 (0.88: -22 c) | 0.88, 0.95; **1.05 octave** | 3 / 3 | 0.88, 0.95 (onset squeak); **1.05 octave** | 0.88, 0.95; **1.05 octave** |
  | lips alone | **0.88, 0.95 silent** | **0.88 silent** | **0.88 silent**; 0.95 -25 c | **0.88, 0.95 silent**; 1.05 squeak | 3 / 3, 14-22 c flat |

  The law makes the soft side speak (the settle search found nothing robust on B3-D#4; here B3, C4 and D4 hold
  down to 0.88). The louder side runs into the octave on B3, D4 and E4, the same wall as ff.
- **Not run**: the slur gate (`oboe_settle.py phrases`) and the bench (688 notes) need the candidate over the whole
  range; it exists for A#3-E4 at mf only. mp likewise.
- **Level**: 10-16 dB below today at the same breath. Real players' mf breath is what the model already blows
  (Fuks & Sundberg), so either the real reed passes more flow when it barely closes (the leak, a wider stiff
  remainder: C1's two-slit fit had 0.2-0.6 mm^2 closing at 7.5-15 kPa), or the model's level reference is off.
  Open.

## Listening (`listen/`, each file alone at -20 LUFS, dry, gitignored)

Per note (`As3_`, `B3_`, `C4_`, `D4_`, `E4_`; `F4_` has no candidate: its `b_candidate` is kappa 1.5 on today's
lips):

| file | what |
|---|---|
| `a_today` | today's main oboe |
| `b_candidate` | **the closing law (kappa 1.5) with the lips per note: a real, self-oscillating reed** |
| `c_god_ref` | the hand of God, in from the note's first 50 ms (D4's carries the describer's "squeak") |
| `mf_z_iowa`, `mf_z_philharmonia` | the players |

Phrases: `phrase_phrase_slurred_a_today` / `_b_candidate`, `phrase_scale_tongued_a_today` / `_b_candidate`.

Suggested order: on E4 and A#3 first, `a_today` -> `b_candidate` -> `c_god_ref` -> `mf_z_iowa`; then the slurred
phrase. Things to listen for: whether the candidate's tone is the players' (not just their top's number), the soft
start, and F4 in the phrases.

## What it means

- **A physical reed can make the player's tone.** The hand of God's state is reachable without God: a reed made heavy,
  overdamped and nearly shut by the lips (p_M 6.5-9 kPa, f_r 0.6-1.6 kHz, Q ~0.3-0.5), on from the attack. That is
  what the hand-of-God fit said the played reed is (quasi-static, overdamped, p_M 4-7 kPa).
- **What is new against the settled embouchure** (Fable's pinch and damping, robust nowhere on B3-D#4): the lips'
  mass (the reed's resonance x 0.4-0.7) and the measured closing law. Without the law the same lips go flat and fall
  silent at a softer breath; with it B3, C4 and D4 speak down to 0.88 x the breath, in tune.
- **The law alone does little** (1-2 dB at today's lips, screen 1), and the lips alone are flat and fragile: it is
  the pair.
- **The register is the hard part.** The dark state's neighbour is the octave: a little more breath, or ff, and
  B3, D4 and E4 jump. The hand of God's clock chose the register for it. A player holds the fundamental by
  changing the lips with the dynamic, which is the ff cells' job.

## Options (the user's call)

1. **Listen first.** If the candidate sounds like the players on A#3-E4, the adoption is:
   - kappa 1.5 into `double_reed.py` and the Rust reed engine, behind a switch first, keeping the Python reference
     and an agreement test (re-fits the oboe's tunings: minutes to ~40 min, batch it);
   - the embouchure cells re-searched for the law over the whole range and every dynamic, now with the lips'
     mass as a dimension (the work: F4, ff and a louder breath without the octave, the top register, the slur
     gate, the bench). That is a fit of the player's lips per note and dynamic, as Option 1
     did for the openings.
2. **If it isn't the players' tone**, the next physics is in what the candidate misses: it shuts 2-4x more often
   than the target and is 10-16 dB quiet, which both point at the stiff remainder (C1's two slits; the sides'
   leak) being larger in a lipped reed than Almeida's bare one.
3. **Papers that would pin kappa for an oboe reed** (the user may fetch them): Almeida, Vergez, Causse & Rodet,
   ISMA 2004 Nara, "Physical model of an oboe: comparison with experiments"; and the image-analysis paper, Acta
   Acustica 93 (2007) 645-658.

## The user's ear (2026-12-05) and the profile (`scripts/woodwind/oboe_profile.py`, `profile.json`)

**Heard:** single notes darker, but not Iowa's harmonic structure (Iowa has more upper mids); the phrases chaotic,
quiet and very loud notes, "on the brink of falling apart". Not adopted. Next (the user's pivot): a behavioural
reed first, [OBOE_BEHAVIOUR_HANDOFF.md](../../../../docs/woodwind/OBOE_BEHAVIOUR_HANDOFF.md).

**The harmonics** (held part, dB re the note's total; the listening files):

| note | 1-2 kHz: today / cand / god / Iowa / Phil | spectral centroid Hz: same order | h1 (cand / Iowa) |
|---|---|---|---|
| A#3 | -3.6 / -8.5 / -3.4 / -3.3 / -7.0 | 1242 / 675 / 992 / 1004 / 697 | -5.6 / -14.0 |
| B3 | -2.7 / -7.9 / -2.3 / -2.1 / -2.3 | 1111 / 571 / 1115 / 1141 / 1099 | -2.7 / -13.7 |
| C4 | -2.0 / -5.6 / -0.9 / -0.8 / -1.2 | 1434 / 619 / 1178 / 1194 / 1126 | -3.1 / -14.4 |
| D4 | -1.3 / -3.9 / -0.9 / -0.8 / -1.6 | 1164 / 805 / 1262 / 1267 / 1069 | -5.0 / -16.1 |
| E4 | -7.1 / -11.7 / -0.5 / -0.5 / -1.4 | 1213 / 654 / 1302 / 1303 / 1166 | -3.3 / -18.1 |

Iowa's (and the god reference's: the same within ~1 dB) tone is a formant: the harmonic nearest 1.1-1.5 kHz the
strongest (h4-h6 at -0.8 to -5.5 dB), the fundamental weak (-14 to -18), a cliff above ~1.6 kHz. The candidate is
the opposite: the fundamental strongest (-2.7 to -5.6), every harmonic after it falling, its centroid 570-805 Hz
(Iowa 1000-1300). It reached Iowa's 4-16 kHz by removing 1-4 kHz too: **dark for the wrong reason**. The heavy,
overdamped lips (resonance 0.6-1.6 kHz, damping x 4-5) low-pass the opening; its slit barely opens (peak 0.19-0.39
of the rest opening, against today's 0.8-1.5), so the flow and the level fall 10-16 dB. C3-C4's score (the 4-16 kHz
top, the words, the period distance) could not see it: one check where the rules ask for several.

**The phrases** (per note, the held level in dB re the phrase's median note):

| | A#3 | C4 | D4 | E4 | F4 | G4 |
|---|---|---|---|---|---|---|
| Iowa mf, raw (one gain per octave's take) | -1.5 | 0.0 | +0.1 | +1.8 | +2.6 | -2.8 |
| today, tongued scale | +3.1 | +1.0 | -1.0 | -4.3 | +1.0 | -3.9 |
| candidate, tongued scale | +0.1 | -2.7 | -0.1 | -5.1 | **+13.2** | **+8.6** |
| candidate, slurred (C4 D4 E4 F4 E4 D4 C4 A#3) | +2.1 | -2.9 / -1.7 | +1.7 | -2.5 | **+13.6** | |

The jumps are F4 and G4, which have no candidate (they play kappa 1.5 on today's lips) and so play at today's level,
13 dB over their neighbours; the describer called every note "note" (it judges no level across a phrase). Among
A#3-E4 the candidate spans 5-7 dB (Iowa's real A#3-G4 spread: 5.4 dB). In the tongued scale the player's breath
sits 3 % over the held note's with attacks to 12 % over; the candidate's window is x 0.88 (silent) to x 1.05 (the
octave on B3, D4, E4), so each tongued note starts at its window's top: E4 there plays -26 c, 5 dB down.

**Why it is so fragile:** a reed held just over its oscillation threshold (heavy, overdamped, nearly shut) is quiet
and nearly sinusoidal, and its amplitude and register move steeply with the breath; that is the candidate. A real
oboe at mf beats (C1: the slit shuts each period) far over its threshold, so it is loud, keeps its formant and holds
over a wide breath range, and is dark because its closing is gentle, not because its motion is slow. The conical
bore's resonances are harmonic, so the octave and the twelfth are always available once the fundamental weakens
(162 of 267 near-target runs in C3 jumped).

## Caveats

- One seed for the screens; the candidate's picks on three (identical).
- The lips' values (`pm`, `dm`, `fr` per note) are `design: fitted to the hand-of-God target (oboe_closing g1-g3)`;
  kappa 1.5 is Grothe's (a bassoon reed, synthetic and cane, measured); the oboe's own kappa is 0.8-2.1 from Almeida
  2007 Fig. 13 (derived, not pinned).
- `kp`'s power floors at 1e-3 of S0 (numerics: the stiffness stays finite; the contact at 0 as today).
- The target's level is the god's gain choice (the players' absolute level is unknown); its shut share assumes the
  flow's minimum touches 0 (as `oboe_god`).
- The "top" measure reads only frames within 100 c of the written pitch, so it is unreliable on notes that jumped
  register; those are judged by pitch and the describer.
