# The cello's articulations, part 2: handoff (2026-12-08)

For the next session on the cello's articulations. Part 1, [CELLO_ARTICULATIONS_HANDOFF.md](CELLO_ARTICULATIONS_HANDOFF.md),
still holds for the sources, the rules and the order. This handoff says what is done, what the user
asked for next, and in what order.

## Where it stands

Worktree `D:/Claude Code Projects/Tutti-cello`, branch `cello`, unmerged (never merge: the user's call).
Session 8 did part 1's steps 1-6. The details are in [CELLO_PLAN.md](CELLO_PLAN.md), from
"Articulations: setup and baseline" to "Pizzicato's refit"; read its "Status" first.

| step | done | open |
|---|---|---|
| 1. setup, baseline | the cellist's files, the measures made instrument-aware, the baseline table | |
| 2. notation | tremolo (the user: "totally fine"), trills, staccato, martelé, accents, portato | martelé slips more than once a period |
| 3. double stops | 24 / 24 voices in Helmholtz, forces by impedance, pure to the open string | B2/G3's upper voice -8 dB (sympathetic, physics) |
| 4. colour | sul tasto 0.11 m, sul ponticello 6 mm, flautando, natural harmonics, the mute (2 g, 2.8 kHz, Q 6) | artificial harmonics need the thumb (step 8) |
| 5. off the string | spiccato on the cello's bow (80 g), the landing at >= 0.26 m | ricochet; sautillé's roughness; the landing force's A / B |
| 6. plucked | left-hand pizzicato; the pluck's colour measured against the Philharmonia cellist | the 6-8 kHz top (a fingertip click); the ring |
| vibrato | URMP's cellists' rules, on | |

**Awaiting the user's ear** (under `reports/strings/cello/articulations/`, each with a README):
- step 2: `tremolo/`, `trill/`, `staccato/`, `martele/`, `accent/`, `portato/`;
- `vibrato/ab/`, `doublestops/`, `colour/`, `harmonics/`, `mute/`, `spiccato/` (and `spiccato/ab/`),
  `pizz/`.

## What the user asked for (2026-12-08)

> "I'll leave it up to you whether to do the fingertip damping or the losses into the bridge and body.
> As long as the result matches what reference we have and doesn't cause our open notes to be muffled or
> not respond like a real cello. For the pizzicato we can try a fingertip click and see what it sounds
> like. Let's try and fix ricochet if you have any ideas, and then move to col legno."

So, in order: **A** the ring, **B** the fingertip click, **C** ricochet, **D** col legno, then **E** the
rest of part 1's steps 7-8.

## A. The free string rings about twice as long as a real cello's

**The evidence** (CELLO_PLAN.md "Spiccato, ..." and "Pizzicato's refit"):
- **Iowa's single plucked notes** (`scripts/strings/cello_pizz.py`, mf): our T20 is x 1.35 on open strings
  and x 1.68 on stopped ones. One take per note scatters x 0.9-6.8, so use medians.
- **The Philharmonia cellist's pizzicato phrases** (`scripts/strings/cello_pizz_phil.py`): his notes fall
  ~60 dB/s. Ours are +11.2 dB at 0.3 s and +20.6 at 0.6 s at ff; +6.8 / +8.9 at p. In a melody he may
  lift or damp before the next note, so his 0.6 s figure overstates the gap; the 0.3 s one is the
  cleaner of the two.
- **The tails of the bowed strokes:**
  - Spiccato, with the bow off the string: -13 dB at the next note, his -26.
  - Staccato: -20, his -28.5. That was blamed on the resting bow, but spiccato shows the free string
    is the cause.
  - Spiccato over our own staccato is +3.5 dB (his +2.5): the strokes themselves are right.

**What the model has:**
- The string's own loss is Valette's measured Q (CE1, a granite rig; `cello.STRINGS`, `fd.losses`).
- The nut is rigid. One polarization is modelled; the engine has a second one (`vertical=`) that is off.
- The stop is the violin's finger: r 30 kg/s, k x 2.39 by tension (`cello.FINGER`; CE6 fitted it to
  Iowa's stopped decays on the old body).
- The body is fitted to Wofford 2018's two measured cellos (mobility within 2.8 dB rms).

**What the violin already learned** (VIOLIN_PLAN.md "The finger's termination", "Pizzicato"). Read it
before changing anything:
- The stop is a Kelvin-Voigt end. Its absorption, 4 Z0 r / (r^2 + (k / omega)^2), is set by the
  compliance at the fundamentals and by the damping above k / r. More damping made the stop more
  rigid, so the notes rang longer.
- A damper on the fingertip's pulp beside the stop (`Finger.pulp_r_n_s_m`) fitted Iowa's decays. But it
  absorbed 50-75 % of the Helmholtz corner at every reflection, and that **broke Helmholtz motion at p on
  stopped notes**. Iowa's stopped-minus-open excess is only ~1.3 % per reflection at the fundamentals and
  ~2-3 % above 1.5 kHz: aim there, not further.
- The second polarization (c 0.15-0.3) changed the violin's decays by under 3 %.

**The choice is ours (the user left it to us). Do it in this order:**
1. **Diagnose per partial first** (cheap).
   - `cello_pizz.py` already records each harmonic's T60 (`harmonic_t60_s`, `h123_t60_ratio`). Add the
     same per-partial decay to `cello_pizz_phil.py`.
   - If the excess is the same on open and stopped notes, the cause is what all notes share (the
     bridge and body, or the polarization).
   - If it is mostly on stopped notes and grows with frequency, it is the finger.
   - If it sits near the body's modes, it is the body's damping.
2. **Stopped notes: the finger.** This route can't touch the open notes, so it meets the user's
   condition by construction.
   - Lower the stop's stiffness k toward Iowa's ~1.3 % per reflection at the fundamentals.
     `cello.stop_correction_m` re-tunes the stops automatically, through T / k.
   - If the corner's frequencies still ring long, add a small pulp damper: a few % per reflection, never
     the violin's 50-75 %.
   - Check the stopped notes at p (the crossing cases and `test_cello.py`'s onset tests) before keeping
     it.
3. **Open strings, only if step 1 says so.**
   - First, compare the model's bridge conductance Re(Y) at the open strings' partials with Wofford's
     measured cellos: a fit on the magnitude can leave the modes' damping wrong.
   - Then the second polarization: the cello's vertical admittance is unmeasured (look for a source; the
     violin found none), so it is provisional.
   - Change the body's modal damping only inside the Wofford fit's tolerance.

**Acceptance (the user's conditions):**
- **"Matches the references":**
  - Iowa's T20 medians within ~30 %, open and stopped (the violin's done-when);
  - the Philharmonia cellist's level 0.3 s after the pluck within ~3 dB;
  - the spiccato and staccato tails toward his -26 / -28.5 dB.
- **"Open notes not muffled":**
  - the tone set's spectra against the Philharmonia cello unchanged within ~1 dB per third octave
    (`scripts/strings/cello_tone.py` render / compare);
  - the user's approved takes (`reports/strings/cello/body/listen/*_4_draw10_raw.wav`: the Bach, the open
    strings, the scale, the swell, the legato; "sounds amazing") as A in the A / B.
- **"Responds like a real cello":**
  - the tone set's Helmholtz share (90 / 96 / 97 % at pp / mf / ff) unchanged;
  - the held pitch after the start and no flips (steer by these, never by the time to Helmholtz);
  - `tests/strings/test_cello.py` green;
  - the wolf (`scripts/strings/cello_wolf.py`, the eliminator on) still 0 of 36;
  - `scripts/strings/cello_tuning.py --verify`.
- **This moves the tone:** render A / B folders (the Bach, an open-string phrase, the pizzicato, the
  spiccato) and let the user's ear decide before it becomes the default.

## B. The pizzicato's fingertip click

- **The miss:** the first 100 ms of our plucks is 7-16 dB dark at 6.3-8 kHz against the Philharmonia
  cellist (`reports/strings/cello/pizz/phil/defaults.json`).
- **Already ruled out:** neither the pluck's place (0.09-0.16 m) nor its slip (0.8-1.6 ms) reaches the top;
  each moves 1.6-3 kHz first (`sweep1.sh`).
- **The hypothesis:** the real fingertip leaves the string abruptly, which the smooth pad
  (`cello.PLUCK`: a slipping phase of 1.6 ms) doesn't. Candidates, sourced where possible:
  - the skin's last stick releasing suddenly: a short broadband force step at the release;
  - a two-stage release (a slow slide, then a snap);
  - the string touching the fingerboard on a hard pluck. That is snap pizzicato's contact, item E.
- **Sources:** Chadefaux et al. 2012 measured the finger-string release on the harp (`tutti/strings/harp/`
  already has a contact-simulated fingertip; look there first). Guitar plucking studies too.
- **The check:** the 6.3-8 kHz bands of `cello_pizz_phil.py` against his, the shape rms not worse, then the
  ear. Render an A / B in `articulations/pizz/ab/` and let the user hear it ("see what it sounds like").
- **The violin:** the same pluck code serves the violin's pizzicato. Keep the violin's default unless it
  checks out against Iowa's violin too (`test_violin_pizz.py`).

## C. Ricochet

- **The symptom** (`articulations/spiccato/listen/model_ricochet.wav`): every bounce classifies raucous,
  and 3 of 16 notes get no contact (O).
- **The model:** the violin's `RICOCHET_*`: the hair point 0.45 m, the throw solved over
  `RICOCHET_PEAK_RANGE_N` (0.15, 3.0) N, the speed `RICOCHET_SPEED` 0.64 x the spiccato's peak. See
  `player.ricochet_throw` and the code near it, and VIOLIN_PLAN.md's ricochet sections.
- **Ideas, cheapest first:**
  1. **The throw's solver at its cap.** The cello's forces are bigger: the map is 1.25-2.2 N per string,
     the spiccato's peaks 2.6-3.7 N. If `ricochet_throw` hits 3 N, the bounces can't keep the notes'
     rate, which would give the missing contacts. Print the solved peak and each bounce's time against
     the notes.
  2. **Raucous means the force is past Schelleng's maximum for the speed.** ~3 N at 0.21 m/s (0.64 x
     0.33) is a violinist's speed on cello strings. The user's own grid on one string says 15-45 cm/s
     with a force around 1.0-1.7 N is clean (CELLO_PLAN.md, the bowing sessions). Check each bounce
     against the cello's Schelleng window at its beta (`scripts/strings/violin_schelleng.py`).
  3. **The hair point:** 0.45 m is 74 % of the cello's 0.61 m hair (the violin's 69 %). Scale it, or derive
     it from the bounce rate the notes need, with the cello bow's (lower) bounce.
- **The reference:** neither set records a cello ricochet. Judge by the per-bounce Schelleng window,
  Helmholtz or settled bounces, contacts = notes, and the ear. Guettler & Askenfelt 1998 ("On the
  kinematics of spiccato and ricochet bowing") is the sourced kinematics.
- **Then sautillé** (6.4 a second: mostly raucous or multiple), probably by the same cause.

## D. Col legno (battuto and tratto): new contacts, on both instruments

A sourced plan first (part 1's rule), then build. **It waits on A:** battuto is mostly the ring after
the strike.

- **Measure first:**
  - the Philharmonia cellist's `arco-col-legno-battuto` (18 files) and `arco-col-legno-tratto` (1);
  - the violinist's 44 / 29;
  - figures: attack, the fall and the level at the next note, colour against his ordinary note (centroid,
    h1, floor), and for tratto the noise between the harmonics.
  - Add `arco-col-legno-*` to `cello_articulations.py`'s `colour` / stroke references. Note that
    `arco-col-legno-tratto` is already in `COLOUR_TECHS`.
- **Battuto:** the stick strikes, usually with some hair touching.
  - It is a contact like the bounce's (`player.bounce_contact`, `bounce_pulse`): the bow's mass J / r^2 at
    the contact, but the round wooden stick's contact stiffness (a Hertz contact of pernambuco on the
    string; look for wood's modulus and the stick's diameter) in place of the hair's compliance. Brief,
    hard, brighter.
  - The stick's own modes ring in it: Askenfelt & Guettler 1998 Fig. 6, 59 / 157 / 169 Hz, Q ~30; the
    violin's `player.STICK_NOISE` uses them.
- **Tratto:** the stick drawn along the string.
  - A low-friction, low-grip contact: the friction of wood on string without rosin, mixed with a few
    hairs. Find a tribology source for wood on steel or gut, not rosin.
  - A friction law in the engine (`engine.BowModel`; the thermal law is rosin's), so this touches the Rust
    engine and its Python reference. Keep them agreeing (`tests/strings/test_bowed_rust.py`); a new Rust
    path is the user's call per the project's rules, so ask.
- **Check each on the violin too** (VIOLIN_HANDOFF.md "Articulations not built" lists them). The violin's
  defaults don't move; its tests stay green.

## E. Then part 1's remaining steps

- **The cheap notation marks** (VIOLIN_HANDOFF.md "Articulations not built"):
  - per-note vibrato (the cellist's molto-vibrato 9 files, non-vibrato);
  - the mute mid-piece (con sord / senza; `cello.MUTE_KG` exists for a whole take only);
  - a notated glissando (his `arco-glissando`, 1 file).
- **Snap pizzicato:** the string striking the fingerboard, a string-fingerboard collision (his
  `snap-pizz`, 1 file; the violinist's 12).
- **Pizzicato glissando and tremolo.**
- **The thumb position** (part 1's step 8) when artificial harmonics or a high double stop needs it.
- **"Anything missing"** (the user): au talon / punta d'arco (the bow's place along the stick is fixed
  at its middle), bariolage on the cello.

## Rules (part 1's, the ones that bit in session 8)

- **The worktree's environment:**
  - Use its `.venv` (`PYTHONPATH=. .venv/Scripts/python.exe`).
  - The guard refuses compound shell commands with git: run git alone.
  - Write patch scripts with Write, using `encoding="utf-8", newline="\n"`. Bash heredocs collapse
    `\\n`.
- **Fitting tools:**
  - `scripts/strings/cello_articulations.py`:
    - `notes --kinds K --set NAME=VALUE --tag T` fits against his references; `--set` sets
      `cello.PROFILE` and is parsed with `ast.literal_eval`.
    - `listen` takes `--only KIND`, not `--kinds`: without it every folder re-renders.
    - `ab --only KIND` renders the `AB` dict's variants.
  - `cello.simulate` takes `mute_kg`. The engine is Rust (`cello.ENGINE`).
- **Measures:**
  - Slip counts are blind to scratch. Compare floors between harmonics **absolute** (re the harmonics):
    his ordinary notes carry the room's floor, ours are cleaner.
  - Use YIN for vibrato on the cello. `harmonicity` reads at least 100 periods on the cello.
  - His spiccato phrases are chromatic wedges, not repeated notes (`phrase_notes` per note).
- **The violin doesn't move.** Before any commit, run
  `tests/strings/test_violin_{articulations,chords,spiccato,timbre}.py`, `test_violin_pizz.py`,
  `test_cello.py`, `test_bowed_rust.py` and `test_violin_vibrato_rules.py` (83 tests, ~4 min).
- **Changes that move the tone are the user's call.** Bring sourced options with numbers and A / B
  folders at -20 LUFS, dry, seed 7.
- **At the end of the session:** a CELLO_PLAN.md section per item, its "Status", the worktree's
  CLAUDE.md cello entry, and the folders the user should hear. Commit only at the user's request.

## Paste-ready prompt

```text
We're continuing the cello's articulations in the worktree D:/Claude Code Projects/Tutti-cello
(branch cello, unmerged, never merge: my call). Session 8 did steps 1-6 of the first handoff.
Read docs/strings/CELLO_ARTICULATIONS_HANDOFF_2.md first, then CELLO_PLAN.md "Status" and the
sections it names, and VIOLIN_PLAN.md "The finger's termination" before touching the strings'
losses. Use the worktree's own .venv.

Work in the handoff's order:
A. The free string rings about twice as long as a real cello's (plucks against Iowa and the
   Philharmonia cellist; the spiccato and staccato tails share it). Whether you fix it through
   the fingertip's damping or the losses into the bridge and body is your call: diagnose per
   partial first, as the handoff says. The result must match the references we have, must not
   muffle the open notes, and the cello must still respond like a real cello. Check that by the
   handoff's acceptance list, and bring me an A / B against my approved take before it becomes
   the default.
B. Try a fingertip click on the pizzicato (its 6-8 kHz top is 7-16 dB dark) and let me hear it.
C. Fix ricochet if you can (every bounce raucous, notes without a contact): start with the
   throw's force cap and the cello's Schelleng window.
D. Then col legno, battuto and tratto: measure the cellist first, a sourced plan, then build,
   checked on the violin too. A new Rust engine path is my call, so ask.
E. Then the rest of the first handoff's steps 7-8.

Cello values go in cello.PROFILE with sources; the violin must not move (run the handoff's test
list before any commit). Changes that move the tone are my call. Bring me listening folders
(invented phrases beside the real cellist, -20 LUFS) as each group is done. Commit only when I
ask.
```
