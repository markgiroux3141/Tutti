# HP3: the coupled harp (2026-12-04)

All 47 strings joined to the body, both polarizations, with the axial force
(`tutti/strings/harp/coupled.py`, docs/strings/HARP_PLAN.md "Coupling"). Regenerate:

| What | Command | Time |
|---|---|---|
| Le Carrou 2009 Table II, replayed | `uv run python scripts/strings/harp_lecarrou_2009.py` | ~5 s |
| this listening set | `uv run python scripts/strings/harp_coupled_listen.py` | ~4 min |
| the tests | `uv run pytest tests/strings/test_harp_coupled.py` | ~30 s |

The WAVs and spectrograms are git-ignored; `listen/manifest.json` is tracked.

## What was built

**The engine: coupled modes** (your choice, over the plan's Udwadia-Kalaba per sample). Measured
before choosing:
- The per-sample engine costs 8-16 s per second of audio for the whole harp in numpy, and 195 s
  at Fabre's 1.2 MHz.
- Its truncated free-end strings play ~20 %/N sharp: 0.2 % for string 31, wider than the
  sympathetic modes' spacing.

How the coupled modes work:
- **Items.** Every string mode in both polarizations is an item, with its own losses (HP1), its
  end force g = T k + EI k³ and its modal mass.
- **Ports.** The body is seen through its admittance between ports:
  - each string's in-plane end moves the board's normal by cos θ;
  - its sideways end turns the board across the rib through the eyelet's lever (half the
    board's thickness: Kirchhoff kinematics, provisional).
- **Coupling.** Items couple as Δ_ab = −g_a g_b Y_ab / (2 ω² √(M_a M_b)): the weak-coupling
  result of Gough and Weinreich. On a lone mode this is exactly HP2's `body_sigma` plus the
  frequency shift (a test).
- **Clusters.** Near-coincident partials whose coupling is strong against their detuning are
  solved exactly; weaker links are added to first and second order.
- **Cost.** The whole harp has 7138 items, 349 clusters (largest 5), and builds in ~1 s. A 4 s
  note renders in ~9 s, plus ~6 s for the sound.
- **Validity.** The largest coupling (1.8 /s) is 1/5 of the narrowest body bandwidth below
  2.5 kHz, so the approximation holds (a test).

**The check of the engine:** strings 31, 38 and 42 joined to the body *exactly*, as
Craig-Bampton strings (their pinned modes plus the end's static shape). The constraint is
eliminated from the Lagrangian and the damped system solved in full. The engine agrees to under
0.001 Hz and about 1.5 % in decay. The exact solution also shows the body's mode 3 at 123.37 Hz,
right on string 31.

**Contacts: switching mode sets.** A stopped string is the same items with a hand's loss added
(30 /s, 60 dB in 0.23 s; provisional). The state in item coordinates is re-projected onto the new
coupled modes. Discs (HP5) and hands (HP6) will use the same mechanism.

**The axial force (phantom partials).** The plucked strings' transverse motion drives their
longitudinal modes (Woodhouse 2023 Eq. 14). Their force at the board end pushes the board by
sin θ. Woodhouse found a clamped end matched his harp, and I made that consistent:
- **Taken literally**, his clamped end (drop the slope-squared term, keep every longitudinal mode)
  doesn't converge. The modes' static sum rebuilds minus the very term that was dropped, with
  every pair weighted equally. Near partial 9 the strongest phantom came out at f₁+f₈.
- **Consistently**, an end without slope has a quasi-static force that is just the uniform
  stretch, (EA − T)/2L ∫u_z², which gives 2fₙ only. The phantoms come from the longitudinal
  modes' dynamic part, which converges as 1/j² and carries Bank & Sujbert's selection rules.
- **The result:** near the odd partials 5, 7 and 9 the strongest phantom is the adjacent pair's
  sum (2+3, 3+4, 4+5), 0.5-3.7 Hz below the transverse partial (inharmonicity separates them),
  with other pairs 12-18 dB down. That is Conklin's and Woodhouse's pattern, and the plan's
  "sums like 4+5".

**The body changed** (your choice): the strings' axial springs (EA sin²θ / L, 627 kN/m in all) are
now in HP2's body. The edge spring was refitted from 1358 to 591 N/rad, and HP2's checks and set
were re-run (`reports/strings/harp/hp2/README.md`).

## Checks against what is measured (`tests/strings/test_harp_coupled.py`)

**Le Carrou 2009 Table II, replayed.** The measured harp's tunings are put in, as Le Carrou put
them in his model:
- string 31 at 123.49 Hz (−0.14 cents);
- string 38's second partial at 123.08 Hz (−4.75 cents);
- string 42's third at 123.34 Hz (−4.85 cents).

So the frequencies only check the coupling's shifts. The real tests are which components remain,
and their decays. String 31 is plucked, strings are stopped at 2 s, and the modes at point A
(between strings 30 and 31) are read from 4 s on:

| Config | Stopped at 2 s | Model: components (Hz, decay /s, dB) | Measured (Hz, decay /s) |
|---|---|---|---|
| 1 | none | 123.43 (0.21, 0) · 123.34 (0.09, −25) · 123.06 (0.25, −26) | 123.49 (0.68) · 123.34 (0.15) · 123.08 (0.26) · 123.78 (0.15) |
| 3 | 31 | 123.06 (0.23) · 123.34 (0.08) | 123.35 (0.11) · 123.09 (0.21) |
| 4 | 24, 31, 35, 38, 42 | none | none |
| 5 | 31, 24 | 123.06 (0.23) · 123.34 (0.08) | 123.34 (0.11) · 123.08 (0.22) |
| 6 | 31, 35 | 123.06 (0.23) · 123.34 (0.08) | 123.34 (0.11) · 123.08 (0.21) |
| 7 | 31, 38 | 123.34 (0.09) | 123.30 (0.10) |
| 8 | 31, 42 | 123.06 (0.22) | 123.09 (0.22) |

What holds:
- **The stopping experiment, 6/6.** Stopping strings removes exactly the components Le Carrou
  saw go. Strings 38 and 42 carry the sympathetic modes; 24 and 35 don't matter.
- **The sympathetic decays.** 31-38 is within 10 %; 31-42 runs 1.2-1.6× slow.
- **The order of strength in (1).**

What doesn't:
- **String 31's in-plane decay is 0.21 /s against 0.68 /s (3.2×), an xfail.** It is HP2's
  shortfall again: the body takes too little in the middle band.
- **String 31's sideways component isn't seen at point A.** Point A is on the centre line, where
  the board's antisymmetric modes, which the sideways polarization drives, don't move.
  Le Carrou's accelerometer was presumably a little off the line, or his polarizations were
  rotated.
- **31's 0.29 Hz split between polarizations** (123.49 / 123.78) is not modelled: both of the
  model's polarizations start at one frequency. The split is the string's own (its termination),
  not the body's.
- **Configuration 2** (paper on every other string) is listed but not tested: Le Carrou says the
  paper changes the instrument.

**Phantom partials:** at the adjacent sums (above), and quadratic in the pluck (+12 dB for +6 dB).

## Found: equal temperament makes the harp ring more than a real one

At exact equal temperament, octave partials sit within the body's coupling of each other. String
30's fundamental (138.600 Hz) and string 37's second partial (138.617 Hz) are 0.017 Hz apart,
inside their 0.06 Hz coupling. So they share two modes:
- 0.86 / 0.49 of the energy on 30 / 37, decaying at 0.45 /s;
- 0.50 / 0.87, decaying at 0.08 /s (T60 86 s).

Plucking string 30 leaves a quarter of its fundamental ringing on string 37. That is the piano's
double decay, and it is physical. But a real harp is never tuned that exactly: Le Carrou's
measured harp had strings 38 and 42 about 5 cents flat, and 5 cents at 138 Hz is 0.4 Hz, far
outside the coupling.

**Adopted (your choice): a tuning scatter.**
- `coupled.HARP_TUNING` puts every string off by a normal draw with σ = 3 cents, one seeded
  stream per string. It is provisional; no source on tuning accuracy has been found.
- String 30's fundamental now keeps 0.98 of its mode's energy (0.75 at exact tuning), and the
  slow shared mode is gone (a test).
- The Le Carrou replay keeps its own tunings: the three measured strings, the rest exact.

## The sound (`listen/`, all at −28 LUFS)

Still HP2's provisional monopoles at 1 m; the radiation is HP4.

| File | What to listen for | Numbers |
|---|---|---|
| `lecarrou_by_ear.wav` | String 31 plucked three times, one gain for the file: (1) left to ring; (3) stopped at 2 s, so what rings on is the sympathy of strings 38 and 42; (4) stopped together with 24, 35, 38 and 42, which leaves silence. | After the stop, relative to before: (1) −2.8 dB, (3) −14.2 dB, (4) −44.9 dB |
| `chord_coupled_vs_alone.wav` | A rolled Cb major chord (strings 38, 31, 29, 27, 24, 60 ms apart): on the coupled harp, then each string alone on the body, summed. The coupled harp's tail should bloom a little. | Tail (4-6 s) relative to the attack (0-1 s): coupled −19.6 dB, alone −25.5 dB. Centroid 163 / 160 Hz |
| `axial_on_off.wav` | Strings 30 (gut) and 37 (wound), each with the axial force and then without. | Axial force rms relative to the transverse: 30 −19 dB, 37 −3 dB (see below) |
| `s30_hp2_vs_hp3.wav` | String 30: HP2 (one way, in-plane only), then HP3. | T60 fitted to partials 1-6 (s): HP2 18.3, 22.1, 19.2, 14.2, 8.1, 8.5; HP3 15.4, 4.9, 5.4, 13.4, 8.0, 8.5 (2 and 3 beat: below) |

The listening set is on the scattered harp (`HARP_TUNING`).

String 30's partials 2 and 3 do not decay faster in HP3. They beat, and the T60 fit reads the beat
as a decay.
- **Partial 2** (277.01 Hz) is carried by a mode at 0.27 /s (T60 26 s; 0.93 of its energy on
  string 30). String 34's third partial is 0.23 Hz above and holds a quarter of its amplitude.
- **Partial 3** (415.59 Hz) is carried by a mode at 0.35 /s (T60 20 s). String 33's fourth
  partial is 0.17 Hz above.

Beats like these, a few seconds long and between strings a few cents apart, are what a real harp
has. Exact equal temperament gave shared slow modes instead (above).

## The axial force in the bass: checked against a real harp

The axial force grows down the wound strings. It adds to the sound (the mic's rms, with the
force against without):
- string 30 (gut): −35 dB;
- string 37 (wound): +0.8 dB;
- string 44 (wound): +14 dB.

It is the textbook tension modulation: a pure fundamental's 2f force against the transverse
force is EA πA / (8 L T).
- The formula gives −8.4 dB (37) and +4.6 dB (44); the model −8.2 and +5.1.
- The wound strings' steel cores are 250-700 times stiffer axially than their tension (EA / T).
  At the default pluck they are released at 5-9 mm, so the bass's tension swing exceeds the
  transverse force.
- The mean tension rises by 2.4 N (37) and 9.2 N (44): a pitch glide of ~0.2-1.2 %.

**Against reality: VCSL's concert harp B1** (string 38 flat; `real instrument samples/VCSL concert
harp/KSHarp_B1_f1.wav`).
- In each partial's neighbourhood the real note shows a second peak below the partial. The gap
  grows as the inharmonicity predicts for 2f_(n/2): −6 Hz at n = 17, −10 at 20, −18 at 24.
- At forte these phantoms are 3-13 dB below the partials at n = 16-22, and louder than the
  partial at n = 24. At mf they are weaker (quadratic).
- The model's string 38 puts its phantoms in the same places. One is level with its partial
  (n = 17); the rest are 19-40 dB down.

So the model's phantoms are, if anything, weaker than the real harp's, not stronger. The large
numbers in the bass are the 2fₙ components on the even partials, where the transverse partials
sit too, so no recording can separate them. The axial force stays on.

**Found on the way: the wound strings' inharmonicity is 1.7 times too high.**
- Real B1: B = 5.6e-5 (f and mf alike, fitted to partials 1-12).
- The model's string 38: B = 9.8e-5.
- The config's bending stiffness counts the whole steel core as solid. The real wire is a little
  softer (a stranded or filled core?).

That is HP1's to fix, with the other wound strings checked against VCSL's E1, G1, D2 and F2.

## Open, and options

- **The body's middle band** (HP2's options B-E, after HP4): string 31 decays 3× too slowly, the
  sound is dark.
- **The wound strings' bending stiffness** (above): 1.7 times VCSL's B1, HP1's to fix.
- **The polarizations' own split** and Le Carrou's sideways component: a string-termination
  property, for the ear later.
- **HP4, the radiation**, is next. HP5 (discs) and HP6 (hands) will reuse the mode-set switch.
