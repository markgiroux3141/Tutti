# The oboe's deep reed: the bassoon's learnings carried over (2026-12-12)

The user (2026-12-12): "We did a recent session with the bassoon where we solved some difficult issues to do
with the double reed. What I want to do is take our learnings from that and apply it to the oboe to improve
the instrument's tone, dynamic range, attacks, etc. as well as add any articulations we are missing." The
clarinet follows when the oboe is done ([CLARINET_DEPTH_PLAN.md](CLARINET_DEPTH_PLAN.md); what carries over
to a single reed is listed at the end). Branch `reeds-carryover`.

The record for both double reeds is [double_reed/](double_reed/README.md); this plan's results are LEDGER
rows O-157 on. **Nothing here is a default: the oboe is still `oboe_design.main_oboe()` with the lumped reed
and the lip law.** Everything below is unheard.

## What the bassoon learned, and what it means here

From [reports/woodwind/bassoon/lip_follow/README.md](../../reports/woodwind/bassoon/lip_follow/README.md)
(LEDGER B-195 to B-237):

| the bassoon's finding | on the oboe |
|---|---|
| the reed is the distributed shell, not one number (the user, 2026-12-07) | the oboe never had one (NEXT_STEPS 2026-12-09, step 5): D1 builds it |
| the lip is a viscous pad on the blades (Gazengel 2007's lip damping per area), which makes the reed two-rate | the same tissue on the oboe's blades (D3, D4) |
| firm lips, the breath following: the lip sets the level, one law for breath against lip | D4: the same, the lip force sets the level |
| the pad's place is a dial (further back: louder, brighter, less steady) | D4, D5: the same, and it is the register's dial too (more reed in the mouth for high notes) |
| the pitch follows the tube's peak, so the tube is refitted to the damped lip | D6: the same loop that designed the oboe, the deep reed as the player |
| a tongued run is one draw; points are judged over draws | D7 |
| the lip at run time (`LiveReed`), a practised path per note, a phrase player, vibrato on the lip, a random part | D8 on: `oboe_shell_live.py` carries `LiveReed` over |
| the contact needs the reed's own substeps; the loop in Rust | the Rust loop takes the oboe's flow law as it is (D3) |

## D1. The blades (O-157; `scripts/woodwind/oboe_reed_shell.py`, reports/woodwind/oboe/deep_reed/d1.json)

`tutti/woodwind/depth/reed_shell.py`'s shell (untouched: its bytes key the bassoon's cached reeds) with an
oboe blade, `OboeBlade`:

- outline: 25 mm of free blade, 7.2 mm wide at the tip (Vergez 2003 Fig. 4), 5.1 mm at the tie (web: G.
  Salter's staple);
- the arch: Almeida, Vergez & Causse 2007 Fig. 14's measured channel area along the reed, as a lens, shifted so
  the tip's is the fitted opening;
- the thickness: a scrape profile along the centre line (0.10 mm at the tip to 0.60 mm at the back, the
  gouge's centre: web: UNT reed clinic handout, 0.59-0.61 mm; the profile's shape is `provisional: model
  knowledge`, "short" and "long" scrapes), thinning to 0.78 at the edges (the gouge's sides 0.45-0.50 mm);
- cane: density 870 kg/m³ and the modulus along the grain inside 15-25 GPa (Materials 18, 2759 (2025), Table
  1), the cross-grain ratio 0.1 / 3.1 (Ukshini & Dirckx 2020, Table 2).

Two numbers are fitted (the modulus along the grain and the tip's opening) to three features of Almeida
2007 Fig. 13's rising branch, a cane oboe reed blown without lips: the flow's maximum (0.312 l/s at 8.4 kPa)
and the pressure that shuts it (35.2 kPa).

| case | E GPa | tip opening mm / slit mm² | compliance mm²/kPa | first mode Hz | curve rms / worst re top |
|---|---|---|---|---|---|
| short scrape, 27 x 15 (the one used) | 25.6 | 0.359 / 3.43 | 0.103 | 5051 | 0.061 / 0.208 |
| long scrape | 32.6 | 0.360 / 3.44 | 0.103 | 5200 | 0.060 / 0.208 |
| short, 41 x 21 mesh | 25.3 | 0.358 / 3.43 | 0.103 | 5046 | the same |
| cross-grain ratio 0.1 / 0.3 | 13.5 / 7.4 | | | 5420 / 5759 | |
| no thinning at the edges | 21.0 | | | 4935 | |
| 1.3 x thicker | 12.4 | | | 4480 | |

Almeida's own lumped fit of that reed: 3.37 mm², 0.096 mm²/kPa. The model is within ~0.01 l/s of his markers
from 5 to 33 kPa and has too much flow below 3 kPa. The slit closes from the corners inward and its area is
linear in the pressure (as his model's). The fitted modulus is at the top of the cane's range (25.6 against
15-25 GPa): the thickness map and the modulus are one dial and only their product is fitted.

Not matched, and not fitted: the flow left past the shutting pressure (measured 0.028 l/s, a ~0.1 mm² leak;
the model shuts: as the lumped oboe, where the measured leak was tried and not adopted), and the ringing of
a played reed (Almeida 2002 Fig. 10: components near 1.8 and 3 kHz, not cleanly a mode; the bare blade's
first mode is 5.05 kHz, under the lips 3.3-3.9 kHz).

## D2. The lips (O-158; `oboe_shell_play.py press`, press.json)

Two lips, one on each blade at the same place: cylinders of 5 mm radius (`provisional: model knowledge`)
over a cushion of 5e8 Pa/m (Gazengel 2007's medium lip, 55 µm/N, over ~28 mm²). The force at rest per lip
against the slit (bare 3.43 mm²), lips 5 mm from the tip: 1.2 N 2.01 mm², 2.0 N 1.20, 2.4 N 0.83, 3.0 N
0.29, 3.4 N 0.02: linear, 0.9 mm² per N, shut at 3.4 N. At 7 mm the same share needs ~1.4 x the force. No
contact behind the tip.

## D3. On the tube (O-159; `scripts/woodwind/oboe_shell_play.py`)

The bassoon's Rust loop (`tutti/woodwind/depth/shell_rust.py`, `crates/tutti-woodwind/src/shell.rs`, not
edited) with the main oboe's tube and `double_reed`'s flow law (Bernoulli at the slit, the staple's
recovery: the loop already takes `inv_sc2`), the lip's tissue `bassoon_lip_follow.TissueReed`'s pad at
Gazengel's 1.4e5 Pa s/m (the bassoon's). A 1 s note costs ~0.2 s of wall time in batches of 8.

- **The 17.6 kHz mode runs away in the loop** (every point "lost": 8-16 kHz, the slit 3-200 x its rest): the
  flow answers one tube step late, 66° at that frequency. Modes above `QS_HZ` 14 kHz follow without inertia
  (12 and 14 kHz agree to the cent; 9 kHz drops the 11.2 / 11.8 kHz pair and moves the pitch up to 19 c; 5 kHz
  diverges). The reed's substeps 2 / 4 / 8 agree within 1.5 c and 0.2 dB; the cane's own loss (0.05 against
  0.3) and the contact's stiffness (1e5 to 1e7) change nothing under the pad.
- **The threshold wants firm lips.** At 1-2 N per lip nothing sounds at a player's 3-6 kPa (the slit would
  shut only at 16-28 kPa). From ~2 N the notes speak; at 3.2 N the breath holds the reed shut.
- **The shell's own pumped volume is 0.061 cm³** (rho c² x the blades' swept volume per pascal), against the
  lumped oboe's fitted reed volume of 0.0756 cm³ ("the blades' give"): the two agree without being fitted to
  each other. An added lump flattens every note (~0.7 c per mm³ at A4) and tips the low notes to the octave:
  not a tuning tool.
- The small-signal response of the lipped reed (area per pascal, lips at 5 mm, 1.5 N): bare 0.075 mm²/kPa flat
  to 2 kHz with a resonance near 6 kHz; with the pad at 3-7 mm 0.071 at 440 Hz, 0.063 at 880, 0.051 at 1.5 kHz,
  0.038 at 2.5 kHz, lagging 15° / 27° at 440 / 880 Hz: two-rate, as on the bassoon. (The real reed's response
  inferred from Iowa in the behavioural-reed work, O-1xx R0: "flat ~0.05 mm²/kPa to 1.7 kHz, a 15-35° lag".)

## D4. The dials (O-160, O-161; map1 / map2 / dials1.json, `oboe_shell_map.py`)

On D4, A4, E5 and then twelve notes (one draw a point, 0.8-1.2 s notes, whole notes judged by
`audit.track`, steady between the sustain's halves):

- **The lip force sets the level**: on A4 17 dB from 2.2 to 3.0 N with the pad at 3-7 mm. Each force has its
  window of breath (threshold to the breath shutting the reed): 3.0 N plays at 2.5-3.75 kPa, 2.2 N at 6-7
  kPa. Looser lips want more breath, as on the bassoon. The breath trims the pitch inside the window.
- **The pad's place** (lips at 5 mm): toward the tip (1-5, 2-6 mm) softer, darker, flatter, and the second
  register's upper notes drop to a lower resonance; further back (5-9 mm) louder, brighter, sharper, and every
  note from A#3 to B5 speaks. Doubling the tissue's damping loses most notes.
- **The lips' place with the pad** (4 to 8 mm from the tip): more reed in the mouth plays the low notes in
  tune (A#3 at 6-8 mm) and the high ones at firmer lips (C6, D6, F6 at 4.4-4.8 N): an oboist's "more reed in
  the mouth for the high notes".
- With the pad's place as a dial the in-tune range soft to loud is 19-35 dB on D4-E5 (the Iowa oboist's pp to
  ff: 13-18 dB): more than a player's, to be bounded by a player's breath and lips.

## D5. The tone so far (`oboe_shell_map.py tone | dials | lines`, reference.json)

Band shares against the Iowa oboist's and the Philharmonia oboist's held notes, and today's oboe at velocity
0, 2/3, 1:

- 4-8 kHz: the loud ends are at the Iowa oboist's ff with the pad at 3-7 mm (a median +2 dB) and under it
  with the pad toward the tip (-5 dB); the soft ends are 0 to +9 dB over his pp.
- 8-16 kHz: +3 to +13 dB over the players at every level and pad. The mouthpiece pressure falls steeply there
  (8-9 kHz -51 dB re the total); the path to the radiated sound lifts it ~20 dB re 1 kHz. This is the passive
  path's top (OPEN A4, and the bassoon's hunt B-188 to B-194), not the reed's.
- Today's oboe by the same two bands sits on the Iowa oboist (within a few dB), so the deep reed is not yet a
  gain in tone by these numbers; what it adds so far is a soft end that holds in tune and a level set by the
  lips. The ear has heard nothing.

## D6. The tube (O-163; `scripts/woodwind/oboe_shell_tune.py`)

Every note's pitch at two embouchures (chrom1.json): C4 and G5 are 30-90 c sharp at every embouchure, the low
notes +19..+46, G5-B5 +38..+67 with more reed in the mouth, while F4-F#5 sit within ±12 c at the firmer
middle embouchure (G#4 -30, B4 +26, C5 -17). The main tube's resonances sit at +50 c on A#3 and C4 and +80
to +100 c on G5-B5: it was designed around the lumped reed, which pulls those notes down with a per-note
embouchure; the deep reed plays near the resonance (as the bassoon's: B-207). So the tube is refitted with
the loop that designed it (`oboe_design.design`: the 50 variables inside the design's bounds, the harmonics'
and the wrong regime's terms kept), each note's target moved by its played error at its home embouchure
(lips at 5 mm; the pad at 3-7 mm where the note is whole there, else 5-9 mm). The tubes are files in
reports/woodwind/oboe/deep_reed/tubes/, read by `oboe_shell_play.py --tube`.

## D7. The first pass, falsified by ear (O-164 to O-169)

Clean starts (two numerical start blasts found and removed), a map per note at the pad's "robust" place, the
tube refitted there (`ds-*`), a phrase player (`oboe_shell_live.py`), K. 314 (`oboe_shell_mozart.py`). The user:
"the mozart takes are worse than the original oboe in tone, dynamics and attack, and some of the notes don't
even work". The retro: the pad 1-3 mm from the tip was chosen for robust notes and had removed the oboe's
1.3 kHz peak (held notes heard as "a synthesizer"), and five layers were stacked without the ear. The rule
since: a held-note A / B for the user before anything is built on a new sound source, and after each step.

## D8. One note first, then the notes joined, then the range (O-170 to O-177)

The user's test: one easy note designed for its tone and dynamics, or the idea is falsified. D4 passed
(`oboe_shell_note.py`): a light long lip contact (the pad 2-10 mm at 3.5e4 Pa s/m), 0.05 cm³ of air at the
reed's top (the lumped oboe's darkener, dropped in D3), 8 substeps, accent starts. The same reed then plays
every note; the tube is refitted to it with the second resonances kept sharp (`dn-b2`); D4-A4 each have a
practised line of lip force and breath and are played joined (`oboe_shell_phrase.py`). The user allows the
per-note part to grow (a reed per range or per note, even the tube) "as long as the interpolation between
notes for things like slurs remained real sounding"; so far it is the embouchure alone. The user on the five
notes joined: "All of these sound better than todays oboe in tone, danamics, and general behavior around
attack, slur,etc." Then every note A#3-C6 got its line on `dn-e1` (the heard tube with only its tone holes
moved: the bore and the bell are the tone) and the range was played in phrases (393 of 403 notes; the first
register 214 of 216).

## D9. The player's gestures and the loud end (O-178 to O-180)

`scripts/woodwind/oboe_shell_gesture.py` counts an arrival over draws. What it found: a note's point belongs
in the true middle of its band (a tongued C#4 died one cell from silence); a slur from the octave above
catches only at the top of the low note's band (land there, glide down); other leaps down take a practised
arrival per note (`note/gesture/practice_dn-e1.json`), 88 % on held-out takes; a tongued leap needs the
fingers down before the tongue lets go (75 % -> 92 %); C6 after a slur sounds a lower regime of its fingering
unless the tongue brushes the reed; the half-hole notes want half the accent. The loud end was the maps'
edge: looser lips (1.7 N) and more breath (10 kPa) give a median 15.4 dB per line, 12.9 dB in the levels
files (the Iowa oboist 14.4). The leaps down are where it stops: about 9 in 10, whatever the player does,
because the low notes' playing points also have silence as a stable state.

## Status (2026-12-14)

**The deep reed with its per-note player is the oboe since 2026-12-14** (LEDGER O-182). The user on K. 314's
three passages played by it (O-181: `scripts/woodwind/oboe_shell_k314.py`; D6 by a fingering with the first
finger lifted, stops and rests, the dynamic inside a note, a vibrato sized per note): "ya, this is sounding
really good, it's now better than the original oboe. let's do what we need to and replace the original
oboe". Replaced: K. 314's script and folder (reports/woodwind/mozart_k314/ holds these takes, the earlier
oboe's are deleted), the phrase player's defaults (`dn-e1`, `n7`), tests
(`tests/woodwind/test_oboe_deep.py`). Not replaced: `oboe_design.main_oboe()` and `tutti/woodwind/oboe.py`
stay as the earlier oboe (the deep reed's oboe uses its tube design, chart and fingers; the earlier studies
play it).

What it costs against the earlier oboe: the range ends at D6 (a pilot on the chart's fingerings: C#6 22
whole notes of 70 cells, D#6 0, E6 6, F6 1; the earlier oboe played to F6); a passage takes ~40 x its length
on one core; the player is scripts on the bassoon's run-time reed, not a part of the `tutti` package; leaps
down into the low register land about 9 times in 10. The whole range's set
(reports/woodwind/oboe/deep_reed/note/phrase/range3/) has no verdict of its own.

The numbers as they stand, the current reed and tube, the faults and the commands are in the README in
[reports/woodwind/oboe/deep_reed/](../../reports/woodwind/oboe/deep_reed/README.md); what is open and the next
steps in [double_reed/OPEN.md](double_reed/OPEN.md) A13 and [double_reed/NEXT_STEPS.md](double_reed/NEXT_STEPS.md)
"2026-12-14, after the adoption".

## The clarinet, afterwards

What carries to a single reed (the user's ask: tone, dynamic range, attack, articulations, tongued and
breath-only starts): Gazengel's lip is a clarinettist's lower lip on a clarinet reed (the measurement the
bassoon's pad came from); the lip force x breath map with draws; the lip's place as a dial; the lip at run
time; practised paths; the start's click as the simulation's start; attacks aimed at a measured player's.
What does not: two blades, the slit's corner closing, the staple's recovery.

### The pathway (2026-12-14, the user: "I'd like to do something similar with the clarinet to improve it, would we have a clear pathway for this?")

The method is the oboe's, in its order, with the ear after every step (the oboe's first pass stacked a tube
refit, a player and K. 314 unheard and was thrown away):

1. **One note, by ear.** A clarinet reed as a shell: one blade (`reed_shell.Blade`; Avanzini & van Walstijn
   2004's printed reed, already replicated as a bar in `scripts/woodwind/reed_lip_bar.py`, X-203) closing on
   the mouthpiece's curved lay instead of on a second blade, with one lower lip as a viscous pad (Gazengel
   2007's lip was measured on a clarinettist) and the teeth above. On today's clarinet tube, one chalumeau
   note and one clarion note, held, soft / medium / loud, beside today's clarinet and a recorded player.
   **The gate: is it better than today's clarinet on those two notes?** If not, it stops there.
2. **The map with draws** per note (lip force x breath, the pad's place as the third dial), a line soft to
   loud per note, the dynamic range against players'.
3. **The tube refitted to the reed with only what does not carry the tone** (the oboe's lesson: the holes,
   not the bore or the bell), every note in tune along its line.
4. **The run-time lip and the phrase player** (the oboe's: stops, rests, the dynamic inside a note, vibrato,
   practised arrivals counted over draws), invented phrases for the ear, then K. 622.

What is different from the oboe, and unknown until step 1:
- **Today's clarinet is better founded than the earlier oboe was** (Dalmont's embouchure, the lay's roll, a
  player's pressures, K. 622 508 of 508 in tune; no reed per note), so the room for the ear to prefer the
  shell reed is smaller. Its open faults are the squeak, the tongued attacks' click, written B4, the breath's
  taper; the user's ask is tone, dynamic range, attacks and articulations.
- **The engine needs one new piece:** the contact against a curved rigid lay (the double reed's blades meet
  each other on a plane). `reed_shell.py`, `shell_reed.py` and `crates/tutti-woodwind/src/shell.rs` are keyed
  into caches and the Rust build: the clarinet's variant goes beside them, the oboe's and bassoon's bit for bit
  unchanged.
- **The register key and the twelfth** replace the oboe's octave mechanisms: arrivals over the break (A4 to
  B4 written) are the clarinet's hard gesture and get the gesture bench first.
- A mouthpiece's lay and tip opening need a source (a maker's facing chart; provisional until one is found).
