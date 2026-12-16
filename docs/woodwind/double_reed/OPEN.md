# Open questions, contradictions, gaps

- **Section A:** the open questions, ranked by how much each would narrow the problem, each with its cheapest
  decisive test.
- **Section B:** the main session's assessment at the time of writing, recorded as hypotheses.
- **Section C:** the contradictions and stale claims found while reading. Several are in CLAUDE.md and the plans'
  Status sections.
- **Sections D-E:** the gaps, and how this record was checked.

Row IDs point into the [LEDGER](LEDGER.md).

## A. Open questions, ranked

### A1. Is the bassoon's fizz above 1.4 kHz partly passive (the tube, the chimneys, the radiation), rather than made by the reed?

**Why it ranks first:**
- Every held pp and the ff alike are 7-14 dB over the players at 1.4-4 kHz (B-132, B-137).
- If part of that is passive, no reed change can remove it. Then the reed search is aimed partly at the wrong
  thing, and the "inverse onset" and the "fizz" are two problems, not one.

**What the record has:**
- **For:**
  - The ff's +16 dB at 4 kHz is "the known chimney region"
    ([pp/README.md](../../../reports/woodwind/bassoon/pp/README.md)).
  - The bassoon's hand of God left "+2.7 / +9.1 / +19.7" dB at 1 / 2 / 4 kHz vs TinySOL pp (B-019).
  - Our ff over-reaches the players at 1.4-4 kHz while the mids are right (B-132).
  - The reed's pressure is as dark as Grothe's, through harmonic 10 (C7 in [ESTABLISHED.md](ESTABLISHED.md)).
  - **The untracked `reed_to_room/*.npz` (our own transfer to 5 kHz, read for this record, not in any report):**
    the closed chimneys cut Bb1's room / mouthpiece transfer by -0.6 / **-9.2** / -6.3 dB at 1.4-2 / 2-4 / 4-5 kHz,
    and F3's by -0.1 / -2.5 / -4.7. Grothe's wall loss is ~-1.5 dB flat in every band.
  - The fizz split (D2 ff): the mouthpiece's -30.0 / -34.1 dB (1.4-2 / 2-4 kHz, re < 500 Hz) become -14.9 / -16.8
    radiated. The players' radiated ff is -33.4..-28.0 / -41.0..-29.0 ([hb/README.md](../../../reports/woodwind/bassoon/hb/README.md)
    section 10).
- **Against, or not separating source from path:**
  - The hand of God's 4 kHz is inherited from main's ff ("says nothing about pp"), and its forced 4-8 kHz bands
    "are not evidence".
  - Above 2 kHz TinySOL pp is half breath noise.
  - The fizz split rules out the shutting corner and mostly the reed's resonance, but has no reference above
    1.4 kHz.
  - The reed-to-room match stops at 1.4 kHz.
  - The fizz is at ff too, where real players' reeds beat as ours do.
- **New, 2026-12-09 (B-145, the reed walk as a check):**
  - Across 13 reed builds that played ff, D3's ff stays +11..+21 dB over the players at 1.4-2 kHz.
  - With the same reeds, C2 sits at +1.4..+6.3 dB and G3 at -2.3..+5.9 dB.
  - So the excess depends on the note, not on the reed. That favours the passive path, though it is still not
    proof: the reed's coupling to D3's impedance could also be note-specific.
  - It makes **D3 the test note**, with C2 and G3 as controls. The npz cover only Bb1 and F3, so
    `bassoon_reed_to_room.py` needs D3 / C2 / G3 added to its `NOTES` (ours only; Grothe measured just Bb1 and
    F3).

- **Done, 2026-12-09 (B-150 to B-154, [passive/README.md](../../../reports/woodwind/bassoon/passive/README.md);
  BASSOON_PASSIVE_PATH_HANDOFF steps 1-4):**
  - **The decision rule: no.** No variant (chim, wall, chim_wall) brings any note within ~3 dB at 1.4-4 kHz.
    D3's best is +10.3 / +7.2. The chimneys act only from 2 kHz (-1..-7 dB at 2-4 kHz), nothing at 1.4-2
    (B-151).
  - **But D3's excess is not in its mouthpiece** (B-150): D3's mouthpiece is darker at 1.4-2 kHz than C2's and
    G3's. The path adds +20.4 dB there on D3, against +12.4 on C2 and +7.7 on G3.
  - **The note-specificity was partly the listener** (B-153): one point abeam an unfolded line. In sound power
    the fizz is on every note, +4..+16 dB at 1.4-2 kHz and +8..+16 at 2-4. G3's "near the players" was a null
    at the listener.
  - **The common part looks like the source** (B-154): every player set falls 4-30 dB (median ~12) from the
    1-1.4 to the 1.4-2 kHz band on every note. Our mouthpiece falls 3-7, our sound power -4..+5. Bb1's
    measured path follows ours up to that edge.
  - **No measured path or human spectrum above ~1.5 kHz exists** in our sources (B-152). Grothe recorded a
    bassoonist's mouthpiece and room pressure together (2019, DAGA 2021): that pair would settle A1.
  - **So A1 now reads:** a common missing edge above ~1.4 kHz (source-like, unproven), plus a note-dependent
    part made in the path on D3 (unmeasured, its holes mostly provisional), seen through a listener that
    swings multi-opening notes by up to ±10 dB per band.

- **Done, 2026-12-09 overnight (B-155 to B-160, passive/README.md section 5):**
  - **Closed loop, 23 notes: still no.** The reed doesn't answer the variants (its mouthpiece moves < 0.5 dB).
    The chimneys take 5.5 dB off 2-4 kHz in sound power (medians), nothing at 1.4-2 kHz; the wall nothing. The
    excess: base +8.4 / +10.7 dB (1.4-2 / 2-4 kHz), chim +8.1 / +5.7 (B-155).
  - **The implied source** (B-156): the players' bands taken back through our sound-power path need a mouthpiece
    equal to ours within 1.4 dB up to 1.4 kHz, and 8-11 dB darker above (17 at 4-5 kHz), on every note.
  - **Fig. 5.17 has no path data above 1.4 kHz** (B-158): his reed pressure is under the figure's -24 dB by
    harmonic 4-5.
  - **The literature** (a search, 2026-12-09 night): no published human-played double-reed internal spectrum
    above ~1.5 kHz, none for a bassoon at any bandwidth. Leads: Brown's IOA papers (c. 1987, the bassoon's reed
    cavity probed while played; bandwidth unknown), Aragó et al. IOA 2024 (crumhorn; a sentence that lips
    "filter high frequencies", unverified), Li et al. 2015 (saxophonists' tracts shape harmonics to 10 kHz).
    Grothe & Amengual Garí's DAGA 2021 musician recordings remain the direct route.
  - **A measured source above 1.4 kHz, missed until now** (B-161): Ishibashi & Idogawa 1985 Fig. 12 (an
    artificial mouth, C2 / E2). Our deep reed's opening equals his on E2 to 4 kHz; our pressure inside is 4-6 dB
    *darker* than his at 1.4-2 kHz, with the same edge.
  - **So A1 now reads:** the path, as modelled, is right to 1.4 kHz (B-026) and its variants can't make the
    edge; through it the players imply a source 8-11 dB darker above 1.4 kHz than ours, on every note; but an
    artificially blown source isn't darker than ours. Either **a human source is ~8-14 dB darker above 1.4 kHz
    than an artificial mouth's** (the lips, the tract), or **the real path is darker than ours above 1.4 kHz**
    on every note alike. A human mouthpiece spectrum (Grothe's) tells which; so would a measured path above
    1.4 kHz.
  - **2026-12-10 (B-190): not the microphone.** A human-played bassoon's sound power (TU Berlin's anechoic
    32-capsule sphere) is as dark as its front capsules (within 1-3 dB, 0.5-16 kHz) and as TinySOL / Iowa;
    ours in sound power stays +5..+12 dB over it at 1.4-2 kHz, +7..+17 above. The path option narrows to
    the inside (bore, holes, radiation impedance); the fork H / P stands.
  - **2026-12-10 (B-191): one slope, the edge is the target.** B-190's "ours" was B-153's older reed; today's
    seal gives the same ff. Against TinySOL (heard) the seal's ff is matched below 4 kHz on C2 (TinySOL's C2 is
    bright: +14 dB at 2-4 kHz over the sphere), +5..+7 on E2 / G2, +14..+15 at 2-4 kHz on C3 / D3; every pp
    +3..+22 at 1.4-4 kHz; above 4 kHz +10..+42 everywhere. The excess rises steadily from ~1.4 kHz: one
    cause, the pulse's edge (B-183, A11). The user's framing: hunt the high end's physical source; H / P is
    no longer the frame. The user's ear: the vowel matches (pp "oooo", ff "ahhhh", ours and TinySOL alike):
    the formants are right, the slope above them is wrong.
  - **B-192: not the slit's viscous drag.** At air's viscosity (no squeeze) the ff top moves 1-3 dB below
    8 kHz: the drag rules only the last ~0.1 mm of the gap, a few % of the period.
  - **B-193: not the shut time or extra closings.** The edges match Ishibashi's G2, the shut time is
    1.2-2 x his but alike on every note, and the 4-8 kHz excess doesn't track it; extra closings are octave
    regimes. Side lead: the 2-4 kHz excess at ff rises with the share of the period shut (C3 / D3).
  - **B-194: not the wall loss.** Grothe's measured wall takes 1-2 dB off 4-8 kHz at ff and costs C3 ff
    and every sealed pp.
  - **Where A1 stands (2026-12-10, end of session).** The reed's motion matches the one measured reed to
    ~4 kHz. The excess lives above that, where nothing inside a bassoon is measured and our path is
    unchecked (B-026: to 1.4 kHz). The cheap probes are spent. Untried suspects:
    - the jet's formation (the flow law is quasi-static);
    - the reed's internal channel as a waveguide above ~3 kHz (a lumped volume today);
    - the 1D tube's limit (higher modes, non-planar radiation);
    - B-193's 2-4 kHz shut-share lead (C3 / D3).
  - **2026-12-11: a physical lever found, in the model (B-195 to B-204; A12).** The hunt's ff notes were all at
    Grothe's loose artificial-mouth lip forces; at a firm lip the bare reed's 4-8 kHz excess is 4-13 dB smaller
    (B-202). With a measured lip's damping on the blade 3 mm behind the tip it is +2.9 (C2), +7.9 (E2), +0.8
    (G2), -0.1 (C3), +1.7 dB (D3) over TinySOL's ff, in tune, on soft-to-medium notes (B-203). The suspects
    above are not ruled out; they are no longer the only way forward.

    Proposed and the user's call ([NEXT_STEPS](NEXT_STEPS.md) "2026-12-10"): a `docs/fable/` handoff, and a
    labelled roll-off for listening while the notes' behaviour is worked on.

**Cheapest decisive tests now:**
- Ask Grothe for a human mouthpiece spectrum above 1.4 kHz (Bb1 / F3; his ys,mus).
- ~~Fetch Brown's IOA papers~~ (the user, 2026-12-10: the pages no longer exist).
- ~~Hear the chimneys on the deep reed (`passive/listen/`)~~ (heard 2026-12-09, chosen for the tuned
  instrument: B-162).
- Score bands by the sound power, not the abeam point (the user's call).

**The earlier tests (1-2 done 2026-12-09, above; 3 still open):**
1. **Offline arithmetic:** take the fizz split's D2 ff mouthpiece spectrum. Apply the base / chim / wall /
   chim_wall transfers from the npz (`hsr`), and compare the radiated 1.4-4 kHz bands with the players' ff. If
   the chimneys bring 2-4 kHz into the players' band, a measurable share of the fizz is passive. That takes
   seconds once a D2 or Bb1 / F3 mouthpiece spectrum is saved. Bb1 and F3 are the notes the npz cover.
2. **A reference above 1.4 kHz:**
   - Check whether Grothe & Amengual Garí 2019 has data past 1404 Hz (the digitized curve ends there).
   - DAGA 2021's human Bb1 reaches 10 kHz (B-031): compare its tilt above 1.4 kHz with our radiated Bb1
     through each transfer.
3. Only then, with the user: hear the closed chimneys again **on the deep reed at ff**. The 2026-12-06 rejection
   ("no chim is better for sure") was on the lumped reed at mf, before the fizz was found.

**New, 2026-12-09 late (B-168): the fizz is irregular, and it is made at the reed.** The user described it as
"pop rocks crackling in someone's mouth ... very irregular", not a steady noise. Folded into its periods, our
1.4 kHz+ band has a non-repeating part -8 dB re the repeating one (TinySOL ff -21, 17 notes), spiky (kurtosis 14
against 6), and it is already in the mouthpiece pressure. Every fizz measure before this one averaged band
levels, so it couldn't tell a brighter steady tone from crackle. **Answered (B-169): numerical.** The contact
is unresolved at the tube's 96 kHz step; the reed stepped at dt / 2 converges it to TinySOL's level (B2 / D3 / G3
-11 / -8 / -2 -> -25 / -22 / -19 dB), pitch and level held. The crackle is the user's "pop rocks", not the band
excess: the bands move 1-3 dB. The fix (`ShellReed.substeps` 2) is adopted (the user: "much cleaner"); the
A / B is in `tuning/listen/crackle/ab/`, the tuning rechecked on it (B-170). The band excess above 1.4 kHz stays
open as above. The pp re-checked on the substepped reed (B-171): unchanged (pp re ff -6.5 / -6.9 dB, the
onset inverse): the crackle was not the pp's problem.

### A2. Is the human pp a state of *this* reed at all?

- Every reed reference matched is an artificial mouth, and Grothe's rig beats at its softest too (ESTABLISHED C5).
- H0 found no measured human internal pp. The human README's last section: "the human pp may not be one state of
  this reed at all (a different reed, adjusted for pp, as Ewell's notes imply players choose reeds for it)".
- **Cheapest test:**
  - A literature search for any pressure measured inside a human-played double reed at pp. REED_LAB_DESIGN 1.8
    lists the wished-for measurements: "A lipped reed's compliance against frequency, human lips against
    artificial, 50 Hz to 2 kHz", and "A player's slit filmed from the front at pp".
  - The user may fetch walled sources.
  - If none exists, say so and stop treating the rig's numbers as the upper bound of what this reed can do.

### A3. Does `lip_loss` 3's small-signal response ("flat with a growing lag") meet the three onset conditions?

- It is the shape hb section 8 asks for (a small flat lag), from a sourced lip (Gazengel's near-critical lips). It
  was never fed to the onset tools.
- **Cheapest test (seconds):** `bassoon_hb_lipdump.py` with `lip_loss` 3 -> `bassoon_hb_kind.py ... file:<npz>`
  on C3, D3, E2, G2.
- If it meets conditions 1-2 and the branch is shallow (condition 3), it is the first physical candidate for the
  lag. If not, the lag family (FAMILIES 4) has no physical source left in the record.
- **Answered 2026-12-10 with a better lip model (B-197, B-198, B-201).** The lip's damping as a viscous pad on the
  blade (the full matrix; `lip_loss` drops the cross terms) gives the shape (flat, 10-38 deg lag, 1.9-3.3 x
  two-rate). In the lumped HB it puts the note's threshold first on C2-D3 and makes C3's onset direct at Gazengel's
  smallest damping. **On the shell, played from a gentle start on a 0.1 kPa grid, the onset still jumps** (E2, C3);
  what carries is C3's note held at a pp's level without shutting. The HB's margins don't carry, a third time.

### A4. Is the oboe's remaining brightness (and E4-A5's h1 excess) partly passive too?

- The open-hole fingerings are ~7 dB too resonant at 2-3 kHz against two measured oboes (ESTABLISHED B2), never
  fixed.
- The emitter's and the hand of God's "real flow" absorb that error on the open-hole notes.
- Lowering the peaks non-physically in the loop (`hf:`, O-134) did not fix the h1.
- **Cheapest test:** `oboe_register.py imp` with a hole model that carries the holes' external interaction
  (Lefebvre, Scavone & Kergomard 2013). Bb3 must stay on the Howarths. Then the 981-run census's best per note
  re-scored on the corrected tube.

### A5. The start click and the onset measures

- `bassoon_reed.simulate` starts the reed open, so there is a -16 dB click 25 ms before every note. `i1` fixes it
  and was never applied (REED_LAB_SUMMARY decision 2).
- **Cheapest test:** re-render main's 20 pp notes with `i1` (seconds a note) and re-measure the attack. This is
  needed before any attack comparison is trusted.

### A6. The seam's geometry and the shell's tuning

- The seam band (0.45 mm, slope 0.09) is unsourced and fitted to the checks it passes.
- The shell's tuning (+30-40 c / -70..-130 c) needed the channel and lump refitted "before anything is heard".
  **Done another way (2026-12-09, B-163 to B-165):** the channel volume acts only above ~1.65 cm³ (the channel
  plus the deep reed's own pumping already make that), so the tube was fitted to played pitch instead and the
  embouchure trimmed: B♭1-C#4 27 / 28 pass at ff (`main_bassoon(tuned=True)`, off, awaiting the ear). D4-D5
  stay open: no hole lever stands the register; the bore's inharmonicity is the limit (B-164).
- **Cheapest test:** a source for the seam: Ewell's thickness maps, or a photograph of a cut reed.

### A7. The oboe's open calls (the user's)

- The reed-response plan's "What is left": stop the reed line, the radiation transfer, or per-note picks.
  No choice has been recorded ([OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md)).
- The brightness plan's first try: the score's mf on a pinched opening x0.7-0.85, with matching lip loading.
  Mind the closing's lesson: lip loading made the tone fundamental-heavy
  ([OBOE_BRIGHTNESS_PLAN.md](../OBOE_BRIGHTNESS_PLAN.md)).
- The lag-in-K. 314 listening files, never heard.
- The lip law's opens: A5's pp 29 c flat, the tongued pp blip, the low notes' depth (5-7 of Iowa's 12-13 dB),
  vel-0 pp dying.

### A8. Smaller, cheap, never done

- **The oboe's tube refitted into the harmonicity window** (f2/f1 ~2.01 on the low notes). Proposed four times.
  First test given: "cheap to confirm on the instrument (`passive_table` + the probe) before any re-fit"
  ([OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md) Option 1b). Settle the window's bounds first: they disagree
  (2.007-2.03 / ≥ 2.009 / < 2.02 / 2.013), and the measured Strasser's 2.05-2.10 is outside all of them.
- **The oboe's hand of God with the corrected, never-shut opening** (0.16-0.46 S0, viscous slit): does it still
  sound like Iowa?
- **The wall on the oboe:** "Not tried" (REED_LAB_SUMMARY decision 5). The oboe's `sc:` cushion (O-145) was a
  different, unlipped form.
- **The reopening's asymmetry** (oboe C1: real reopening 0.9-3.3 ms vs ours 0.1-0.2). Check first whether it
  survives the Bernoulli correction: C1's target came from the artifact inversion. The bassoon's reopening
  matched Ishibashi (C6).
- **Distributed oblique chimneys** in `bore_impedance` (bassoon decision 6(b)): "cheap, never run".
- **H2's gentle low-breath regime on D3 and F3** (B-106): kept, unexplained. Compare it with run 1's D3 state.
- **The 1-2 kHz formant deficit and the fixed ~-6 dB at 4-8 kHz in the oboe's EQ:** "a candidate for the body",
  untested ([eq/README.md](../../../reports/woodwind/oboe/eq/README.md)).
- ~~**The film at exaggerated viscosity** with a stable solver (B-113: x10-1000 gave NaN). The exaggerated case was
  never a valid test.~~ **Answered without a solver (B-172):** the squeeze's lag at 2 f1 at air's and a wet gap's
  viscosity is no more than H4's loss x 4 (falsified); the onset's 24-27 deg only at ~x1000 near closure (magic).
  Played as magic (B-173): the onset still inverse, but the source 10-13 dB darker above 2 kHz.
- **A damper near closure as a tone lever** (B-173, magic): x1000 air's squeeze darkens the deep reed's source by
  about the 8-11 dB above 1.4 kHz that B-155-B-161 said the players need, without making the onset direct. No
  physical cause known; unheard. The user's call whether to render it.

### A9. Localized nonlinear losses at the holes and the bell (added 2026-12-08, late)

Szwarcberg et al. 2024 (B-149): vortex shedding at an open end (p = rho C_nl v|v|, C_nl ~0.7 measured) lowers
the amplitude's slope at the threshold without turning the onset inverse, "could help clarinetists to control
the softest dynamics". That is onset condition 3 (the shallow branch). ~~Our tube has no nonlinear loss
anywhere~~ **Corrected 2026-12-09 (B-159):** the time-domain tube has one at each open hole (`air.HOLE_LOSS`
1.0 on rho / (2 A^2) U|U|, Bernoulli's jet); only the bell and the HB model are without. At ff, x 2 lowers the
level 1.5-2.7 dB and flattens 9-18 c, and the 1.4-4 kHz bands don't darken: not the fizz's lever. The onset
question (below) is still untested.

- **Cheapest test:** the loss at the first two or three open holes (and the bell) in the harmonic-balance model
  (`bassoon_hb*.py`), C3 D3 E2 G2: do conditions 1-3 move, and does the ff's level fall (it acts more at ff)?
  Minutes, no shell run.
- **Caveat:** a clarinet model whose onset is direct to begin with; ours is inverse for the cone's own reason
  (B-115). It may give the shallow branch and leave condition 1 (the note first) where it is.
- **Also check:** whether it touches the 1.4-4 kHz bands (A1): an amplitude-dependent loss at the holes changes
  the ff's waveform.
- **Answered (2026-12-10, B-176, `scripts/woodwind/bassoon_governor.py`): no.** On main, strong (holes x 10-100,
  bell C_nl 7-70) it quiets the note but flips it to the twelfth / octave and caps the level (+3-8 dB to 5 kPa:
  no ff); on note-first test tubes it trims the first swing by up to a quarter but the onset still jumps (A10).

### A10. The deep reed's own onset (B-175, 2026-12-09)

With the note's resonance first (the test tubes), the deep reed still jumps to >= 0.56 pm where the lumped
quasi-static reed's branch is direct: something in the shell (the contacts, the seam band, the slit's shape)
makes its onset subcritical. Cheap next: a finer breath step at t0 / t25's threshold (C3 1.0-1.2 kPa); the
shell's static S(dp) near rest against Grothe's law (its curvature sets the branch's kind).

**The mode order is not the way in (B-177, 2026-12-10).** A passive absorber bank at 2-6 f1 reorders every note
on paper and, played, keeps the note against the octave, but the onset still jumps, and it takes the mids with it:
the upper peaks that let the octave go first are the ones the note's harmonics 2-6 (the 0.5-1 kHz formant) sit on.
A real bassoon keeps them, so this question (the reed's own jump) is the one left.

**Answered: the jump is the mode order's after all, at a finer step (B-178, 2026-12-10).** Bisected to ~10 Pa
with a gentle start, the deep reed's onset is **direct** on C3 t0 / t25 (the octave's peak -10 / -7 dB re the
note's: a swing from 0.11 growing with the breath, never shut) and a jump from -4 dB up (t50, t75, the designed
bocal, main; E2 t25 / t50 / main), with 120-750 Pa of hysteresis. B-175's "still jumps" was the 0.2 kPa grid and
the tongue. No geometry of ours reaches -7 dB (B-179: holes, local bumps, a designed bocal at -3 dB, the bend),
and a measured bassoon's octave peak is +6.3 dB (Grothe Fig. 2.14). The players play pp in tune (B-180). So a
direct onset is out of reach on a bassoon; the open question moves to the beating state's tone (A11).

### A11. Does a real pp beat? The seal (B-181, 2026-12-10)

"pp keeps the reed from closing" came from our own inversion (B-019), through our tube and flow law, and
depends on the mean flow assumed (B-056). Grothe, who measured lipped bassoon reeds: "in the normal playing
regimes on the bassoon, the reed closes once per period"; "tight embouchures, with small slit heights, are
required to play softly". Our tight embouchures already reach the pp's level while beating (B-036, the
practising player); the tone is what fails. Our closing edge matches the only measured one (Ishibashi 0.252 ms,
B-025), but light measures the visible gap, not the air. The user's idea: a real edge is imperfect (warp,
fibres, a wet porous tip) and leaks after it touches, until the clamp irons it out; a light pp clamp leaks
longer than a hard ff one. Tested as a hand-of-God seal in B-181.

**What followed (2026-12-10).** The seal (B-181) holds the pp's note and level on 4 / 5 notes but leaves
> 2 kHz 15-25 dB bright: the top isn't made at the seal's instant. The attribution (B-182, B-183): the top
is the jet's area waveform, its fast edges (the area low-pass at 1.5 kHz takes E2 ff > 2 kHz re TinySOL
+12.4 -> +3.6 dB, but as a loop lag: -106..-121 c, three notes lost); the blades' pumped flow is
anti-phased and cancels part of it (without it every note is 5-10 dB brighter); no contact softness
(the tip's or every contact's, to 1 mm of give) moves it. The tip closes all at once across its middle,
at 27 x 15 and 27 x 31 alike (B-184). A lopsided blade zips the slit shut (0.2-0.4 ms at pp) but at ff
too fast to matter (1.5-3 dB at 2.5 x Ewell's mean lopsidedness, B-185). A real oboe reed seen vibrating
(X-204, no lips) is twisted and opens lopsided, and its near-shut slit spans much of the width, not a
scaled lens. The twisted pair (B-187, unequal blades in the solver) doesn't zip: the slit is the
blades' sum and the twist cancels in it (the frames' tilt is the assembly's twist, which leaves the
gap). Where the excess sits (B-186): 4-24 kHz, 20-45 dB over TinySOL, harmonic at ff (the edge),
noise at the seal's pp (the leak's crackle); 1-4 kHz is within -3..+13 dB at ff. The user's ear on
the band files decides which band is "the top". Without the attack and the noise (B-188) the excess stays: on C2 / E2 the
seal is near TinySOL below ~2-4 kHz and 15-36 dB over it above 4 kHz, harmonic and steady; the
attack spike and the crackle belong to the poor pp notes (C3, D3, G2). **Open:** what rounds the area's edge without a
lag; the reed's own closing mechanics at ff. Since then (B-191 to B-194): one slope from ~1.4 kHz; not the
slit's viscous drag, the shut time or the wall loss; the hunt's state is under A1, "Where A1 stands".

### A12. The damped lip near the tip (B-195 to B-204, 2026-12-11): is it the players' top, and the pp?

The user's idea (the lip follows the blade and damps it all cycle), built as a viscous pad on both blades with
Gazengel 2007's measured lip damping. In the model it is the first physical lever on the top above 4 kHz (all five
test notes within +8 dB of TinySOL's ff at 4-8 kHz, in tune, from +12..+26) and it holds five of five tongued pp
notes. Open, in the order that decides most:

**The user (2026-12-11):** "this is extremely promising, definitely the best result yet". The order: more notes sounding (item 6's range), then the ff's mids
(item 2): [BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md).

1. **The ear** on `reports/woodwind/bassoon/lip_follow/listen/` (no per-file verdict is recorded).
2. **The loud end.** The good notes are soft to medium, with the 1-2 kHz formant 8-14 dB under TinySOL's ff on
   C3, G2, D3. Is there a loud note with a damped lip whose mids are an ff's and whose top stays down? (The lip
   further back, a looser force, more breath: the top came back up as the pad moved back, B-203.)
   Leads already in B-203's runs, untested as hypotheses: on C3 the weaker damping (c 6e4) brings 1.4-2 kHz
   back 9 dB for 1 dB at 4-8 kHz (2-4 kHz rises 8 dB; on E2 that damping gave no whole note); on D3 a looser
   lip with 1 kPa more breath brings 1-1.4 kHz back 13 dB with the top unmoved, but flat (main's tube plays D3
   flat passively, so its firm lip is paying for the tube: judge it on the tuned tube).
3. **The range.** pp re the damped lip's own louder notes is 2-11 dB so far (TinySOL 17.3). A ladder over the
   lip's place, force and the breath per note, scored on level and bands at both ends.
4. **2-8 kHz at pp** is still +4..+22 dB over TinySOL's pp, and E2's pp is bright throughout.
5. **The values.** A clarinettist's lip on a mouthpiece (Gazengel), spread over a guessed 8 mm pad; only the
   damping's place was moved, the static lip stayed at Grothe's 10.75 mm. A bassoonist's lip on a blade is
   unmeasured as far as the record knows.
6. **Robustness.** One run each; seeds, phrases, slurs, the notes above D3, the tuned instrument.
7. **The onset** is still a jump from a gentle start (B-201); with B-178's implication (a real pp may beat, and
   players tongue) this may not matter. C3's pp doesn't shut; C2's and E2's beat.

**After the second session (2026-12-11, B-205 to B-214; [BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md)'s
steps 0-3).** Answered, in the model, one run a point, unheard:

- *The range (items 3, 6).* The damped lip plays every note B♭1-C#4 as a whole note from a tongued start under
  one rule for the lip (0.7-0.9 of the note's pp force, 3-4 kPa; B-206, B-208, B-210). The bare reed at the same
  lip plays the octave or higher on E2-C#3: there the pad is what holds the note.
- *Tuning.* The lip's force and the pad's damping are not trims (B-207: a little firmer is the octave or the
  reed held shut). The pitch follows the tube: the damped lip's pull changes by a median 4 c from tube to tube
  (B-209), so the maker's loop converges in one round (B-213: 12 of 20 inside the replica's bounds). With
  Petersen's measured holes freed (B-214, design: optimized; the user's "we can deviate from any aspect ... as
  long as it still sounds like the samples") 23 of 28 notes are within 15 c on one tube, and the pp of C3, D3,
  G2 is in tune.
- *The loud end (item 2).* On the tuned tube D3 meets the ff target at five points (mids within 4 dB, 2-8 kHz
  under +6 dB, in tune, 7-10 dB over its pp); C3 is 2.2 dB off on one band (2-4 kHz), G2 3.2 dB (1-1.4 kHz)
  (B-211, B-212). The pad's place and damping are one tone dial: they rotate the spectrum about ~2 kHz.

Open now, in the order that decides most:

1. **The ear** on `reports/woodwind/bassoon/lip_follow/listen_range/` (28 notes; C3, G2, D3 with the loud note,
   the pp and both refitted tubes). Nothing here has been heard.
2. **Tuning against tone between the tubes.** The loosened tube (`lip-s2`) is 6-10 dB darker at 4-8 kHz than the
   tuned one at the same embouchure and loses D3's ff bands; the in-bounds one (`lip-r1`) keeps the tone with 12
   of 20 in tune. Which loosened lever costs the top is not separated (the chimneys' lengths, the radii, the
   bocal, the reed seat).
3. **A#1** (23-30 c flat on every tube and lip: the bore's length, for which the fit has no lever) and the
   narrow low notes (B1, C2: one in-tune point, the octave 0.5 kPa above).
4. **The range of dynamics**: 8-12 dB pp to loud in tune (TinySOL 17.3); the padded reed is blown shut one
   breath step above its loud note, and from C3 up the pitch moves 40-50 c per kPa, so lip and breath must move
   together.
5. **Robustness**: single tongued notes; no slurs, phrases or moving fingers; D4 up untried. The pad lives in
   a wrapper script, not in the instrument. **One run a point was one draw (B-215):** a tongued start amplifies
   round-off, and one stored point in five lands in more than one state (9 of 18 bare rows, 9 of 77 padded
   ones in a sample of 100). The listening set's points are steady (40 of 41 in eight draws; C#2's pick has two
   pitches, -36 and +3 c; C3's loud note on main's tube breaks to the octave once in eight). Every boundary
   read off a one-run grid (a note's window, "the octave 0.5 kPa above") wants draws:
   `bassoon_lip_follow.py steady`.

**After the third session (2026-12-11, B-216 to B-220; the user: "go ahead with 2 and 3").** Answered, in
the model, three draws a point, unheard:

- *Item 2 above (tuning against tone).* The measured holes' closed chimneys carried the top, alone (B-216);
  refitted with them held, `lip-t2` has `lip-s2`'s tuning and the tuned tube's 4-8 kHz (B-217).
- *Item 3 (A#1, the narrow low notes).* The bell 30 mm shorter (`lip-u1`) puts A#1 in tune (B-220). C2
  and C#2 have lines of 10.5 and 10.7 dB; B1's is still narrow (4 points, 4.8 dB, one diagonal).
- *Item 4 (the range).* With draws, on every note: an in-tune line from soft to loud, a median 10.4 dB
  (4.8-17.7; TinySOL 17.3), under one law (breath kPa = 8.4 - 5.8 x the lip's share of the pp force). The
  soft end is a pp; **the loud end is 7 dB short and 4-8 dB dark of an ff** (B-218). The lip's place is
  the lever for it (B-219, a pilot: 8 of 14 low notes louder in tune with an ff's bands, less steadily).

Open now, in the order that decides most:

1. **The ear** on `reports/woodwind/bassoon/lip_follow/listen_line/` (28 notes on `lip-u1`: soft, medium,
   loud beside TinySOL's pp and ff, the three in a row at their played levels, and on 8 notes the loud
   note with the lip further back). Is it a bassoon at each dynamic; is the crescendo a crescendo; is the
   further-back loud note the ff. `listen/` and `listen_range/` are still unheard too.
2. **The loud end as a three-dial line.** The lip's place only at two values, on the low half, at twelve
   lip x breath points: the place as a continuous dial (3 to 6 mm) on all 28 notes with draws, the damping
   with it (B-212's one tone dial), and whether the lost steadiness (one point in four mixed at 4.5 mm,
   one in two at 6 mm) is the place itself or the coarse grid's edge. The target: 17 dB in tune with an
   ff's bands at the top of it, steady in every draw.
3. **The lip at run time.** The line is 392 separate tongued notes; a crescendo, a slur and a phrase need
   the lip's force (and now its place) to move inside a note: the engine's next step (NEXT_STEPS).
4. **Notes still short:** B1 (4.8 dB), D2 (5.7 dB: its firm-lip points 11-32 c sharp), G#3, G3 (7.5-7.9
   dB), A2 (its peak 24 c short: in tune only on firm lips, all soft). D4 up untried.
5. **Longer notes.** The lines are 1.5 s notes; replayed at 2.5 s for the listening set four of 92 points
   sit 16-22 c out (A#1, G2, A#2 loud; G#3 medium) and three have a fault word at the start. Very quiet
   settled states exist past a level gap (A3 at -52.6 dB): not counted, not understood.
6. **Untried dials**: the blade's thickness by zone (the user's "reed scraping"; FAMILIES 3), the lip's shape
   (a graded pad, two lips). **The faster engine exists (B-215: the loop in Rust, ~15 x; a 1.5 s point 1.3-1.8 s
   in batches)**, so the per-note lip-and-breath map is affordable; what it lacks is the lip's force as a
   run-time input (each force is a 12.5 s reed build; no crescendo inside a note, no slur).
7. Items 4-5 and 7 of the first list stand (2-8 kHz at pp is nearer on the loosened tube; the lip's values).

**After the fourth session (2026-12-11 / 12, B-221 to B-224; the user: "commit and go ahead with 1 and 2").**
Answered, in the model, unheard, no default changed:

- *Item 2 above (the loud end as a three-dial line).* The place at six values (3 to 7.5 mm) on all 28
  notes, three draws a point (B-221): the loud end a median 5.4 dB louder in tune on 28 of 28, its bands
  an ff's (medians within +-4 dB of TinySOL's ff at 1-8 kHz; note to note it scatters), **the range soft to
  loud a median 15.8 dB (8.3-21.2; TinySOL 17.3)**, 9 notes at 17.3 or more. Of the pilot's lost
  steadiness about a third is the place itself (the in-tune points' steady share 96 % at 3 mm, 79-89 %
  further back); the rest was out-of-tune points at its grid's edge. The damping with the place was not
  swept.
- *Item 3 (the lip at run time).* One reed build with the lip's height and the pad's place as inputs
  plays the other builds' notes (B-222: 82 of 84 points the same whole note, a median 0.3 c and 0.03 dB
  apart; approximate under 2.5 N), in Python and Rust. On it (B-223): a swell inside one note holds the
  note and comes back the way it went (a median 10.0 dB on the standard pad, 15.7 dB with the place
  moved inside the note; within 15 c throughout on 26 and 24 of 28), a breath correction from the pitch
  heard brings C3 up within a few cents, and four slurred phrases land every note on its pitch.
- *A side finding (B-224).* The shorter bell of `lip-u1` lifts 1.4-2 kHz a median 4 dB (25 of 28 notes).

Open now, in the order that decides most:

1. **The ear** on `reports/woodwind/bassoon/lip_follow/live/listen/` (62 clips: per note a swell on the
   standard pad and one with the place moved to the loud end, four slurred phrases). Is the swell a
   bassoon's crescendo; is the dial's loud end the ff; do the slurs sound joined. `listen/`,
   `listen_range/` and `listen_line/` are unheard too.
2. **The loud end is path-dependent on G3 and G#3 (F#3 at one place)** (B-223): slid there inside a note
   the reed sits 30-90 c flat and softer than the note tongued there. Untried: the dial's path through the
   middle places' in-tune points instead of a straight move; draws on the slide; whether a player's ear on
   the lip pulls it over. More generally **every gesture is one draw**, and the far places' tongued points
   are unsteady on 11-21 % of in-tune points (the octave in some draws on 4-12 %; B-221): a player's
   choice of a steadier point per note is not made yet.
3. **The dial's end is not reached**: 16 of 28 loud ends sit at 7.5 mm, the last place tried, where the
   pad is under the static lip's own patch. Past it the static lip has to move with the pad (a reed build
   per place). B1 (8.3 dB), D2 (9.2) and B2 (9.9) stay short.
4. **The low notes' pitch inside a swell** (A#1-B2: +-10-20 c along the path) has no trim yet: the breath
   barely moves their pitch (5-26 c/kPa), the lip does (B-218). And the soft ends from C3 up (5-15 c left
   after the breath's trim).
5. **The live reed's limits** (B-222): approximate under 2.5 N (bands to 1.5 dB; F#3's loose loud end a
   different state): a second reference build there. Its cost (a live note 4.4 x a built one: the lip's
   387 points each reed step). Its pad is fixed to the ground, not to the lip. The pad is still in a
   wrapper script, not in `main_bassoon`.
6. **The bell as a tone dial** (B-224): one listener's bands; the same in sound power, and the bell's
   length and flare against the mids.
7. Standing from before: D4 up, notes longer than 2.5 s, faster gestures (an accent, a tongued repeat),
   the damping per dynamic (B-212), reed scraping, a bassoonist's lip values, 2-8 kHz at pp.

**After the fifth session (2026-12-12, B-225 to B-237; the phrase-player handoff's steps 0-2).** Answered,
in the model, unheard, no default changed:

- *Item 2 above (the path-dependent loud end, every gesture one draw).* The corner is the straight line's:
  along a chain of the middle places' in-tune points F#3, G3 and G#3 land on the note in 3 of 3 draws
  (B-227). A swell is the same in every draw once started; the draw decides only the tongued start
  (B-226).
- *Item 4 (the low notes' pitch inside a swell).* The pad's place is their lever (B-228): the practised
  path per note (a table over the dynamic, three draws) is within 15 c at every dynamic on 26 of 28 notes,
  a median 15.5 dB.
- *Item 5 (the live reed's cost).* No exact fold: the lip's points are a full-rank load (B-225).
- *The phrase player* (B-230, B-231): 104 notes of twelve invented phrases, three draws: one note off
  (D2), no note's median past 15 c; Bach10's chorale part as written, 36 of 36 notes on pitch tongued,
  slurred and with the random part.
- *Vibrato and the random part* (B-229, B-232 to B-236): real bassoonists' vibrato measured (4.1 Hz, 8 c
  peak to trough, from 0.6 s, mostly pitch) and straight notes' unsteadiness per band; the budget per note
  and dynamic measured by ramps (from C3 up a third of the way to losing the note is 3-5 % of the breath
  or 0.1 N of lip); the lip carries the vibrato; the random part on the breath, the lip and the dynamic's
  own wander matches the players' pitch and slow level unsteadiness; **with draws no note is lost to a
  fluctuation where its plain control holds (82 of 84 cells)**.

Open now, in the order that decides most:

1. **The ear** on `reports/woodwind/bassoon/lip_follow/player/listen/` (B-237: swells and phrases plain /
   with the vibrato / with the random part / with the dynamic's wander too; the chorale four ways; a
   scale at three balances). Is the vibrato a bassoonist's (it is on the lip here: B-233); does the
   random part sound alive or unsteady; is the wander wanted; `BALANCE`. `live/listen/` and the older
   sets are unheard too.
2. **The attacks, to a human player's and no further** (the user, 2026-12-12:
   [BASSOON_ATTACK_HANDOFF.md](../BASSOON_ATTACK_HANDOFF.md)). Low notes take 0.2-0.45 s to speak and start
   clean only on patches of their range (A#1, B1 nowhere); a start is a draw (A#2 loud: the octave in 4 of
   4 takes without the random part); the placed attack is a workaround on the sustained path. Untried:
   the real attacks measured, the breath built behind the tongue, an attack embouchure of its own, breath
   noise in the flow, the tongue as a contact; staccato, repeats faster than 0.3 s, accents.
3. **Notes that do not behave on the practised path**: G3 (two branches in the middle places: 36-46 c
   sharp on the way down, a loud start above 0.45 lands on the other branch, up to +28 c while crossed),
   D2 (5.9 dB of range, at a regime's edge at medium), D#2 medium (beats by itself, 10 c at 3.5 Hz),
   the low notes' soft ends 5-13 c sharp (the pad at its nearest place), D3's and C3's loud notes
   breaking with 0.8-1.1 kPa more breath.
4. **The low notes' answer at 4 Hz is the note's own** (0.4 to 5.9 x the register's, B-235): practised by
   ear per note and dynamic now; why (a slow mode of the reed and the pad?) is not understood, and between
   the three practised dynamics it is interpolated.
5. **What the fluctuations lack**: the level's fast shimmer (no dial gives it: breath noise), the vibrato
   band's level 1.5 x the players' (the slow noise's skirt), the slow level answering a walk along the
   path with half the static slope (B-236); the vibrato's level swing 0.43 dB of the players' 0.71; its
   rise and rate spread provisional; its mechanism in a player unread (Pool 2004). Three draws a cell,
   one draw a ramp.
6. **The player is a script** (`bassoon_lip_player.py`), per-note tables and practised answers, design:
   optimized; not in `main_bassoon`. Its cost stands (a live note ~30 s per 1.5 s on one core). The
   phrasing has no rules (the chorale has no dynamics or slurs); a part that lives below C3 is untried.
7. Standing from before: the dial's end past 7.5 mm, the live reed under 2.5 N, the pad fixed to the
   ground, the bell as a tone dial, D4 up, the damping per dynamic, reed scraping, a bassoonist's lip
   values, 2-8 kHz at pp.

### A13. The oboe's deep reed (O-157 to O-182, 2026-12-13/14): does one reed with a practised embouchure per note make the instrument?

The user's frame (2026-12-13): today's oboe is "a bit of a hack that uses different reeds for different
notes"; a physically truer one is worth chasing if it works; the per-note part may be as large as needed (a
reed per range or per note, even the tube) "as long as the interpolation between notes for things like slurs
remained real sounding". So far the per-note part is the embouchure alone. Open, in the order that decides most:

1. ~~The ear on five notes joined~~ (heard 2026-12-13: "All of these sound better than todays oboe in tone,
   danamics, and general behavior around attack, slur,etc."). **Now: the ear on the whole range**
   (`reports/woodwind/oboe/deep_reed/note/phrase/range3/`: its README's order; after `range1/` the user wrote
   "that sounds good, let's continue", naming no file).
2. **The low notes' narrow band** (A#3-E4: 3-5 whole notes of 36 on the survey, 0.25-1.25 kPa of breath between
   silence and the octave; F#4 up 1-3.5 kPa). It follows the octave resonance's strength (r = -0.82 over three
   tubes); the fit cannot lower that with the pitches held (-0.02). Untested: a bore-first redesign, a reed-side
   lever (the reed's volume moved the octave the other way: from 0.075 cm³ the loud D4 flips). **This is now
   the item that decides the leaps (O-178):** at its playing point every low note also has silence as a stable
   state, an arrival from the octave above catches only in the band's top cell, and about 2 300 takes of
   gestures (landing places, pushes, glides, the tongue's timing and force, a legato tongue) end at 88-92 %
   of leaps landing. The lever left is the band's width (a reed or tube trim per note, which the user allows)
   or a player that hears a miss and re-kicks (a hole of 0.1 s).
3. **The break's three faults (O-177), after O-178 to O-180:** (a) the half-hole notes' tongued start inside
   a phrase is clean with half the accent (60 of 60); from silence D5 still starts with 0.09 s of dirt and soft
   C#5 / D5 take 0.24-0.28 s; (b) a slur down from the octave lands by the band's top and a glide (all eleven
   low notes), through an octave blip of 0.05-0.16 s on E4, F#4, G4, A4, D4, B3; other leaps down by a
   practised arrival per note: 88 % on held-out takes, so **open**; (c) C6 lands from A5, B5 and G5 with a
   brush of the tongue and the push (not from E5); G5 slurred down from C6 has 0.13 s of dirt.
4. **Tongued notes are draws:** ~~on A#3-C#4 a tongued note starts and dies about 1 time in 12~~ (the knot sat
   one cell from silence; at the band's middle 120 of 120, O-178). A tongued **leap** down still fails 1 time
   in 12 with the fingers first (1 in 4 before): D#5 to B3 / C#4, A5 to E4, A4 to A#3 in the phrases. The
   accent's size, hold and length, the tongue's force, release time and timing are spent (O-178's counts).
5. **The tick on descending slurs** (G4-F#4, E4-D4; 4-7 dB over the crest above 4 kHz for one 5 ms frame). Not
   the embouchure's move (5 / 30 / 80 ms alike): the closing hole's; today's oboe with the same fingers has none.
6. **The top above 7.5 kHz** (loud +11..+13 dB over the Iowa oboist at 7.5-13 kHz on D4; O-173) and the medium
   and loud notes steadier than a player (sd 0.05 dB). A labelled roll-off was rendered once as a hack (O-172). Ideas not yet tried (2026-12-16, unrun): [OBOE_TONE_IDEAS.md](../OBOE_TONE_IDEAS.md).
7. **The dynamic range:** with looser lips and more breath (maps `n7`, O-180) 10.5-18.0 dB per note's line
   (median 15.4; 11.9 before), 12.9 dB in the levels files (the Iowa oboist's median 14.4; today's oboe 5.9).
   The loud ends run 10-14 c flat (21 of 27 notes), F#4 13-18 c sharp at soft and medium: a tuning pass over
   the dynamics is open (the holes were fitted at the band's middle of the old maps). A#3's soft end is still
   +14 c and -17 dB (the bell's note). The pad's place gave 1-3 dB with broken bands (not adopted). Unheard:
   whether the loosest lip's loud note is still an oboe.
8. **The tube's rule (O-176):** the bore and the bell are the tone (D4 +8 dB at 1.8-2 kHz when a refit moved
   them); only the holes tune. A#3's pitch and the low notes' octave resonance are bell and bore questions, so
   they cost a listening test on D4.
9. Not run-time inputs: the reed's volume and the pad's damping (a per-note reed value could not move inside a
   slur without engine work); the lip's force, the breath and the pad's place are.
10. **From K. 314 (O-181):** a tongued low note starts flat (-13 c at the release, -35 c after 50 ms, on
    pitch after ~90 ms; A4 to -63 c), so a tongued 16th of E4, F4, D4 reads 17-28 c flat as a whole (today's
    oboe: +24 c, on pitch in 30 ms); its cause is not looked at (the accent's fall is the first suspect; the
    accent itself is needed: at 0.25 the low notes die, O-178). The vibrato's level is under the players'
    (0.6-2.1 dB against 2.0-3.2) because the lip that raises the pitch lowers the level; whether a player's
    pitch and level swing in phase on the oboe has no source here. D6 exists only by a fingering with the
    first finger lifted (design: chosen; heard in K. 314's bars 37, 83, 85, 90 with no remark).
11. **Since the adoption (O-182: the deep reed is the oboe):** the third octave is missing (a pilot on the
    chart's fingerings: C#6 22 whole notes of 70 cells but most of them sharp, D#6 0, E6 6, F6 1; the
    earlier oboe played to F6): a map for C#6, other fingerings or a reed for that range for the rest. The
    player is scripts on the bassoon's run-time reed with its data under `reports/` and costs ~40 x real
    time on one core: into the package, then Rust, is the user's call. The earlier oboe's code stays
    (the tube design, the chart and the fingers are shared; the earlier studies play it).

## B. The main session's assessment (2026-12-08, ~23:00), as hypotheses

From [DOUBLE_REED_RECORD_HANDOFF.md](../DOUBLE_REED_RECORD_HANDOFF.md):

1. **The last day's runs (practice runs 3-4, the reed walk) are searches, not hypothesis tests:** a sign the
   hypotheses ran out. The reed walk recombines dimensions that each failed alone: the reed's loss (H4), cane
   (H4), lip damping (four passes), the lips' place (five passes). *This record agrees on the facts*
   ([FAMILIES.md](FAMILIES.md) 12). The walk's only new element is its score (the ff fizz).
2. **The fizz may be partly passive.** Recorded as A1 above, with the npz evidence this record found. It is
   **a hypothesis, not a fact**: nothing above 1.4 kHz has been checked against a measurement.
3. **Known near-repeats:** lip damping, the reed's loss and cane, the lag. All confirmed, and more were found
   (section D).

## C. Contradictions and stale claims

Each gives both sources. Where CLAUDE.md or a plan's Status is stale, the report named is the later word.

| # | the claim | what the record shows |
|---|---|---|
| C1 | "a real reed lives nearly shut" (CLAUDE.md's bassoon paragraph; [BASSOON_PLAN.md](../BASSOON_PLAN.md) decision 15; [REED_LAB_HANDOFF.md](../REED_LAB_HANDOFF.md): "a reed that lives nearly shut without touching"; [deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md): the seam "lives nearly shut (min 0.01-0.07 S0), as the real one does") | The oboe's R0 "nearly shut" was **Bernoulli's artifact**: "the real reed is never shut ... today's reed already sits at a mean of 0.23-0.72 S0" ([OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md), committed 2026-12-06 in e20a414, a day before the bassoon claims). [REED_LAB_SUMMARY.md](../REED_LAB_SUMMARY.md) §5: "My aim at 'a reed that lives nearly shut' was the wrong target". The bassoon's hand of God swings 0.11-0.14 -> 0.5-0.75 S0 and turns round before touching. The seam's minimum (0.01-0.07) is an order below that. |
| C2 | "the tube and the flow law are right" (CLAUDE.md; [OBOE_CLOSING_HANDOFF.md](../OBOE_CLOSING_HANDOFF.md); [OBOE_BRIGHTNESS_PLAN.md](../OBOE_BRIGHTNESS_PLAN.md); REED_LAB_HANDOFF.md) | Self-agreement (ESTABLISHED F). The tube's real evidence covers Bb3 closed to 1.9 kHz only; the open holes are +7 dB at 2-3 kHz. The re-inversion shows L3 doesn't identify the flow law. |
| C3 | "the tube is right (Bb3 within 3 dB of five measured Howarths)" (CLAUDE.md; memory `oboe-top.md`) | One fingering, holes shut, peaks only, to 1.9 kHz. The same report: against the Strasser "too resonant at every frequency" ([low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md) 2b). |
| C4 | "the untried sourced lever is the slit's viscous film at pp openings" (CLAUDE.md; [human/README.md](../../../reports/woodwind/bassoon/human/README.md) last section; memory `bassoon-plan.md`) | It was tried twice: lumped (`vs1`, falsified by Grothe Fig. 4.16, 2026-12-07, B-041 / B-042) and on the shell (`film_rows`, e762b42, B-113: the onset still jumps, low notes +11..+18 dB too bright). [hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) §2 lists "this session's film" among the failed static levers. **Resolved 2026-12-09:** CLAUDE.md and human/README.md corrected (the claim misled again that day). |
| C5 | the wall renders "await the ear" (CLAUDE.md; BASSOON_PLAN.md Status; memory) | Heard: "in the ballpark if we can get it behaving a little better" ([reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "The inverse"). |
| C6 | Ishibashi & Idogawa 1985 as "a player" ([deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "Where the pp gap is (not) made"; commit 1ba12c6; [REED_LAB_DESIGN.md](../../fable/REED_LAB_DESIGN.md) 1.8) | An artificial mouth: "silicone-rubber KE114S lips set by screws" ([ishibashi_1985.provenance.yaml](../../../data/datasheets/ishibashi_1985.provenance.yaml)). "Not too bright" was only ever checked against artificial mouths. |
| C7 | the 1-1.4 kHz growth target "+8..+16 dB (median +13.3)" ([BASSOON_HUMAN_PP_HANDOFF.md](../BASSOON_HUMAN_PP_HANDOFF.md); the record handoff; memory) | H0: TinySOL +12.2 [+7.6, +15.4]; the humans' target +10..+17 (median +13.1) ([human/README.md](../../../reports/woodwind/bassoon/human/README.md)). The +8..+16 is the pre-H0 TinySOL range (reed_to_room); +13.3 matches neither. |
| C8 | "gamma 1.43 (Grothe 1.47)" for the shell (CLAUDE.md; memory) | It compares a bare shell with the lipped law, with the rails held in plane, later judged "absurd". With the rails free it is 1.18-1.20 ([deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md)). |
| C9 | "the onset is inverse everywhere" / "at every embouchure" (CLAUDE.md, H1-H4) | Partly superseded: graded branches in the lumped model (B-120, B-126); "a quieter state first" at C3 with a 0.25 ms band-limited lag (B-127); "a small state at threshold" on C3 / D3 with tuned lips (B-125). |
| C10 | memory `bassoon-plan.md`: "the principle found ... two relaxed human lips fixes it" | hb §7 is marked "(Superseded by section 8: three conditions, not two.)", and on the tube two relaxed lips "still jump". The memory's "How to apply" points at the deep-reed plan; MEMORY.md's index points at hb §10. |
| C11 | wet cane's modulus: Obataya 5.82 GPa (H4, [human/README.md](../../../reports/woodwind/bassoon/human/README.md)) | Ukshini & Dirckx 2020: wet 3.1 ± 0.4, dry 5.0 GPa (`scripts/woodwind/bassoon_reed_walk.py` STRUCT). Nearly 2 x apart; neither cites the other. |
| C12 | the lip law cites "Grothe 2014 Sec. 4.3" and calls the `pm` lever "Grothe's law" ([OBOE_DYNAMICS_PLAN.md](../OBOE_DYNAMICS_PLAN.md) D0) | The law uses `ks` (a stiffer reed, p_M held), because `pm` "holds fewer windows". It lowers the reed's resonance (x0.85) with the pinch, where Grothe 2012 measured it rising 1.4 -> 1.8 kHz as the lip tightens. |
| C13 | the oboe's overnight is "2026-12-07" and "uncommitted" (CLAUDE.md; memory `oboe-behaviour.md`) | Committed in e20a414, 2026-12-06 16:38. The 2026-12-07 oboe probes (shut player, two-rate) exist only on branch `bassoon` (b30ad00). |
| C14 | "981 runs" as the overnight's count; BASSOON_PLAN: the slam "was found late, after 981 runs" | The 981 include R1 (162) and R2 (126 + 72); the overnight was 621. The slam was found before the 981 runs (the emitter / hand of God, 2026-12-05). |
| C15 | "Iowa +10-18" pp -> ff (CLAUDE.md) | Eight notes +10.5..+18.4, and C6 -0.7 (Iowa's C6 pp file is louder than its ff). |
| C16 | the shallow reed "heard and not usable" (CLAUDE.md) | A paraphrase. The words: "it sounds a little darker with the f limit, but most of the notes squeaked and warbled" ([OBOE_REED_HANDOFF.md](../OBOE_REED_HANDOFF.md)). The shallow README still says "waiting for the user's ear". |
| C17 | the lag in K. 314 "falsified" (CLAUDE.md) | By the in-tune screen (32/63 vs 55/63), not by ear. Its files were never judged. |
| C18 | Almeida 2007 Fig. 13 | Read three ways: "closes gradually, not linearly" (O1); "close linearly to ~0.4 mm^2 ... then hold a floor" (step 0); "falls in a straight line from its peak" yet "peaks earlier than any flow law allows" ([reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md)). Never reconciled. |
| C19 | "Machine-blown oboes are bright" and "a lipped reed beats hard at every dynamic" (12-04) led to dropping L-A, the harmonic balance on the oboe's regime | Fable later read Grothe Sec. 4.3 as the source *for* the soft-embouchure regime. L-A was never resumed on the oboe. The bassoon built harmonic balance independently four days later. |
| C20 | run 1 "FOUND HUMAN pp on D3 and G2" (memory; hb §9) | On the > 1 kHz energy only. The band measure (run 3) shows such states miss above 1.4 kHz by 9-13 dB. Run 1's D3 lip damping (2 N s/m) is below Gazengel's human 5.8-29. |
| C21 | A3-E4 "75-150 c flat" (memory) | "a semitone or more" (mf -124..-205 c; ff to -255 c) ([range/README.md](../../../reports/woodwind/bassoon/range/README.md)). |
| C22 | walk1 "10 gens ... launched" (memory) | Gen 1 only on disk (3 children); stopped for the ff ladder. |
| C23 | settle's count: "robust states for 9 notes" (CLAUDE.md) vs "11 of 32" (memory `oboe-leak.md`) | Both right: 11 of 32 have robust states, and the candidate uses 9 ([settle/README.md](../../../reports/woodwind/oboe/settle/README.md)). |
| C24 | `h2_growth.txt`'s "settles re ff" column: -87..-94 dB | The README says -5.5..-10.7 dB. The column is wrong by ~80 dB; the judge's own level in `h2_player.json` is -15.7..-21.0. |
| C25 | "the reed's 'nearly shut' operating point" as a target for the 2026-12-07 oboe probes (O-155 / X-201, O-156 / X-202) | Run a day after the artifact was known. Only R3 (O-137) and the shut player's m0.3 point tested the corrected point (both negative). |

**Stale plan and status sections** (the later word is in the reports):
- [BASSOON_PLAN.md](../BASSOON_PLAN.md)'s Status stops at "The wall, behaving" (2026-12-07). The inverse, the
  lipped curves, the leak, the friction, the whole deep reed, H0-H4, hb, the practice, the range and the reed walk
  are missing. Decision 13(a) still says "not run", though the lips' places were run on the shell.
- [OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md) and [WOODWIND_PLAN.md](../WOODWIND_PLAN.md) stop at the closing /
  the behavioural pivot (2026-12-05).
- CLAUDE.md's bassoon paragraph stops at H4.
- [swells/README.md](../../../reports/woodwind/swells/README.md) and [mozart_k314/README.md](../../../reports/woodwind/mozart_k314/README.md)
  predate the lip law.
- The closing and behaviour reports were never annotated after the Bernoulli correction.

## D. Near-repeats (details in [FAMILIES.md](FAMILIES.md))

- **Lip damping, mass and tissue: 15+ passes** over the two reeds, at lumped, two-mode, two-rate, shell, HB and
  search depth. Lumped and two-mode: "a few dB or notes stop". Shell: `lip_loss` buys 1-2.5 dB. hb §10 doesn't cite
  the earlier bassoon passes.
- **The reed's loss and cane:** H4 on the shell, then the reed walk (which knew of H4's loss but cites a different
  cane modulus).
- **The lag / two-rate:** the oboe's R2 `ve`, the lag in K. 314, the reed lab's two-rate reed, its oboe check, the
  damped-mass lip, hb's shelf, the pure and short lags, the magic lag on the shell. Each bassoon guise knew the
  previous one.
- **The cushion / outward force:** the oboe's `sc:` (D1.2, 2026-12-06), then the bassoon's magic cushion and wall
  (2026-12-07). The bassoon doesn't cite the oboe's.
- **The area law's stiffening from the sides:** found by the oboe's reed spike (2026-12-05), and again by the
  bassoon's seam band (2026-12-08) without citation.
- **Extra wall loss:** three times on the oboe (11-29, 12-04, 12-05), plus the bassoon's Grothe wall. Each time
  notes go silent or near-sine.
- **The swept flow:** twice on the oboe (11-29, 12-04).
- **The airway / tract:** twice on the oboe, then the bassoon's H3.
- **The lip place:** five passes on the bassoon.
- **The brightness's location:** four attributions on the bassoon in two days, the earlier never amended.

## E. Gaps

- **No human-played reference for any reed's motion or internal pp pressure** (A2).
- **Nothing above 1.4 kHz on the bassoon's passive path is checked against a measurement**, though our own
  transfer to 5 kHz sits in the untracked npz (A1). Confirmed 2026-12-09 (B-152): none of the cached sources
  reaches past ~1.5 kHz; Grothe's simultaneous human mouthpiece + room recordings would.
- **Every spectral score of ours uses one listener** (1 m abeam an unfolded line), which swings multi-opening
  notes by up to ±10 dB per band (B-153).
- **Every deep-reed result before 2026-12-09 night was one draw of a random process** (B-157: ARPACK's random
  start; fixed). Per band ~0.1-0.5 dB, up to 5-6 dB on a note, and ~1 note in 10 in another state. Rankings by
  under ~1 dB (walks, the practising player's keeps) were inside that noise.
- **The oboe has never had a deep (shell) reed.** Every oboe reed idea was lumped, two-mode or magic.
- **No ear verdict on the bassoon since 2026-12-07.** Every 2026-12-08 result is by measure.
- **Unreproducible pieces:**
  - `oboe_room.py` is still in VST Experiments.
  - hb §6's lip-place table came from a scratch `lip_bodies2.py`, not in the repo.
  - `kind_shell_lags.txt` mixes crashed jobs with results.
- **Uncommitted at writing:**
  - The reed walk's ff ladder, the range README's shell-ff section, `bassoon_practice.py`, the reed_to_room npz,
    walk2's output.
  - The npz are untracked by design ("`*.npz` ... not committed"), but they now hold evidence for A1.

## F. How this record was checked

Four readers wrote the rows from the sources. The merger then checked these claims against the files themselves
(2026-12-08 night). All held:

- **The npz band read (C/A1):** recomputed with a read-only script.
  - Bb1 chim re base: -0.0 / -0.1 / -0.6 / -9.2 / -6.3 dB at 0.5-1 / 1-1.4 / 1.4-2 / 2-4 / 4-5 kHz.
  - F3: +0.0 / -0.1 / -0.1 / -2.5 / -4.7.
  - The wall: -1.4..-1.8 everywhere.
  - chim_wall: Bb1 -10.8 and F3 -4.1 at 2-4 kHz.
- **The bassoon's hand of God 'ratio' row:** "+2.7 / +9.1 / +19.7", with "'ratio' inherits main ff's 4 kHz
  excess" and "The forced runs' 4-8 kHz bands are not evidence" ([pp/README.md](../../../reports/woodwind/bassoon/pp/README.md)
  lines 151-159).
- **Run 4's "0 / 34"** and the fizz split's mouthpiece / radiated rows ([hb/README.md](../../../reports/woodwind/bassoon/hb/README.md)).
- **H0's table:** -17.3 / -12.9 / -11.1 / -6.5; +12.2 / +13.9 / +17.3 / +10.3; median +13.1
  ([human/README.md](../../../reports/woodwind/bassoon/human/README.md)).
- **The film tried on the shell** (commit e762b42's body; hb §2) vs "untried" (human/README.md's last section).
- **Ishibashi's provenance:** "artificially blown ... silicone-rubber KE114S lips".
- **The oboe's re-inversion:** "the real reed is never shut ... 0.23-0.72 S0" (OBOE_REED_RESPONSE_PLAN.md
  l. 187-190) vs "nearly shut" in BASSOON_PLAN.md l. 166 and REED_LAB_HANDOFF.md l. 26, 156.
- **e20a414's date** (2026-12-06 16:38) and its reed_response files.
- **low_body 2a** (-0.8..+2.8 dB to 1.9 kHz, Bb3; "too resonant at every frequency" vs the Strasser);
  `oboe_room.py` absent.
- **The lip law's swells** (+5.4..+13.9; Iowa +12.3..+18.4, C6 -0.7), the 981 runs' "E4 +4.5 ... E5 +13.1", the
  open holes' "+7.0 / +7.3", and the closing's centroid "570-805 Hz".
- **The pp lead's Q 0.65 row** (7 / 7 whole, -6.9 dB).

Every ledger row's links were checked to exist when the ledger was assembled. The one unresolved path is a glob
(`reports/woodwind/bassoon/reed/cone*.json`).
