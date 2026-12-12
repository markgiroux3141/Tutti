# The bassoon (2026-12-06; B1-B2 built, B3 first pass)

A modern German (Heckel-system) bassoon on the oboe's engine (`double_reed.py`, the Rust double-reed loop), built
the way the oboe ended up being built, with the oboe's lessons applied from the start. The sources are in
`cache/woodwind/sources/bassoon/` (README per folder; the index is its README.md). The recordings are in
`real instrument samples/` (`Iowa MIS bassoon/`, `Philharmonia bassoon/`, `TinySOL bassoon/`, `URMP bassoon/`, `Bach10 bassoon/`,
`PHENICX-Anechoic bassoon/`, `TU Berlin anechoic Beethoven 8 bassoon/`, `RWC bassoon/`).

## Status

- 2026-12-06: sources gathered, plan written. Nothing built. The open decisions at the end are the user's.
- 2026-12-06, later: the user fetched Fuks & Sundberg 1999 and Bach10. Sharp et al. 2003 has no open full text.
- 2026-12-06, B0-B1 started (decision 1 = (a), the plan's defaults for 2-3): Petersen 2021 digitized
  (`scripts/woodwind/digitize_petersen_2021.py` -> Fig. 2's peaks for 20 fingerings, Fig. 7's 32 holes and their
  states in Bb1 / Bb2 / F3, Table II). `tutti/woodwind/bore_impedance.py` (oboe_design's impedance made general,
  equal to it to 1e-12). `tutti/woodwind/bassoon.py`: the provisional bore, the 32 holes, Grothe's reed channel,
  the key map and the first-register chart. The key map from the measured peaks plus Fig. 7: low C# 2000 mm, Eb
  1743, F 1321 (clear); the Bb thumb also vents 1416 / 1426 (inferred: the only key pressed in Bb2 and in neither
  Bb1 nor F3); F# (1388 / 1392), G# (1252 / 1273) and the C# thumb hole not separable (provisional).
  `bassoon_design.py`: the fit of the provisional holes, Table II's chimneys (+-30 %) and the bocal / wing-top /
  long-joint / bell radii to the peaks under 480 Hz -> `config/woodwind/bassoon.json`: **72 c rms -> 46 c** over
  95 peaks. Bb1-G#2, B2, C3: 13-38 c. **Stuck at 75-100 c: A2, A#2, D3, D#3, F3**, with the wrong inharmonicity
  (e.g. D#3's 2nd peak at 1.91 x f1 measured, 2.14 x in the model): a second round with more freedom moved them
  little, so it is the hole model or the map, not the sizes. Options in "Open decisions" 6.
- 2026-12-06, B2 (the user chose 6(a): on with this tube). `tutti/woodwind/bassoon_reed.py`: Grothe's reed
  with its stiffening blades (S = S0 (1 - dp/pM)^1.47, Fig. 4.13), plain Bernoulli (his Sec. 4.1: no recovery), the
  engine's tube loop kept beside double_reed.py (equal to it at gamma 1, tested). `embouchure(F_lip)`: Tables
  4.1-4.2 at the lip 10.75 mm, the resonance from Grothe 2012 Fig. 4 (1.8 kHz, Q 5.6 under a lip). Quasi-static:
  Table 3.2's saturation (2.41 vs 2.4 kPa) and maximum flow (0.348 vs 0.35 l/s) from the opening alone. **The
  closing is gradual** (half open -> shut ~0.25 ms; no recovery fold, so no snap). On Shimizu's cone the bare reed
  and a light lip (1 N) give his order with hysteresis (B♭1 with 2-3 pulses a period, then B♭2 on a rise), the
  closed share in Grothe's 0.1-0.45. Off: thresholds 3-4 kPa (2.1), B♭1 45-70 c sharp (+30), the octave falling
  back at 2-3 kPa (7.2), no wolf, and tighter lips start the twelfth instead of B♭1 (the cone's upper peaks stand
  5-8 dB taller). Details: reports/woodwind/bassoon/reed/README.md. Options in "Open decisions" 7.
- 2026-12-06, B3 first pass (the user chose 7(a)). Grothe 2015 Figs. 3-4 digitized from the PDF's vectors
  (`digitize_grothe_2015.py`: mouth pressure, lip force, reed-pressure rms, flow; five bassoons, Bb1-D5), and
  thesis Figs. 5.28 (the musicians' intonation) and 2.14 (e, g) (measured Bb1 / F3 impedance)
  (`digitize_grothe_2014.py`). `scripts/woodwind/bassoon_b3.py` plays Bb1-F3 at pp / mf / ff (Bn1's breath,
  Grothe's lips, the oboe's tongued attack, the pip shut), judged on whole notes (four windows of the sustain).
  - **Grothe's lips at their means: 31 / 60 whole notes.** **Paired as he plays them** (pp at the largest in-tune
    lip force, ff at the smallest; thesis Fig. 5.27): **40 / 60**, B1-F#2 at every dynamic, ff flow 2.0-2.7e-4
    (his 2.2e-4). Still sharp low: B1-F#2 +9..+69 c re A440 (his lips are in tune at A443, +12 c).
  - Notes start untongued at 2.4-3.2 kPa but sustain down to 0.6-0.9 kPa: Bn1's pp lies in the sustain range, the
    start is what fails (B♭1 pp / mf silent even tongued).
  - The reed pulls the low notes 6-67 c above the tube's first peak; the upper peaks are stretched (B♭1:
    2.09 / 3.23 / 4.35 x f1). Not the peak heights: Grothe's measured B♭1 is more top-heavy than ours.
  - Our reed's equivalent volume is ~1.2 cm³ (channel 0.85 + pumping 0.32-0.45) against Grothe's 1.9.
    **Probe: a lump to 1.9 cm³: 44 / 60**, B1-F2 within -31..+25 c, formants 550 / 1304 / 2133 / 3100 Hz (his
    540 / 1200 / 1900 / 3100; without it 670 / 1427 / 2385 / 3446), centroid 855 Hz (TinySOL 614, unlumped
    1279). G#2 / F#2 ff go to the octave. **Probe: the blades' Sr x 2** (inside Grothe's "factor 2"): 45 / 60,
    the best tendency (50 c rms), A2 and D#3 play, but bright as before.
  - Off: A2-B2 unstable or octave, D3 / D#3 / E3 off pitch (the stuck fingerings), the upper notes' flow half
    Grothe's. `describe.py` reads every note under G2 as "below", TinySOL's too (B0's recalibration is open).
  - Speed: Python 5x slower than real time idle (9-13x loaded); the 60-note grid takes 90-170 s on 10 workers.
    Rust estimated 0.7-0.8x real time. Details: reports/woodwind/bassoon/b3/README.md. Options in "Open
    decisions" 8.
- 2026-12-06, B3 second pass (the user chose 8(a) and (b), then "keep trying to improve the tone").
  - Defaults now: paired lips, and the reed's volume made up to Grothe's 1.9 cm³
    (`bassoon_reed.with_grothe_veq`).
  - **The resonant closed chimneys** (`simulate(chimneys=True)`, Petersen's region of rejection)
    matched the bands (4 kHz +16.4 -> +1.2 dB) but were heard worse. The user: "no chim is better
    for sure". They are off, kept behind the switch.
  - G2: mf / ff ~80 c flat (pp ~60 c above them: the lips 5.1 -> 3.3 N); mf beats at 4 Hz (an
    unlocked component at 472 Hz).
  - **pp**: 6 dB under ff against TinySOL's 17, +19 dB at 2 kHz. The reed has no soft regime.
    Grothe's flow parameter at 0.8 helps a little; below his range it softens but loses the
    register (`scripts/woodwind/bassoon_pp_probe.py`). The pp work continues from
    docs/woodwind/BASSOON_PP_HANDOFF.md (decision 9).
- 2026-12-06, pp leads 1-3 (reports/woodwind/bassoon/pp/README.md). None gives the pp.
  - The real difference is pp's darker spectrum (TinySOL 2 kHz -19 dB re ff; ours -5), not the
    reed's level: Grothe's prms / pm is 1.1-1.3 at both extremes.
  - The tube's wall loss fitted to Grothe Fig. 2.14 (`bore_impedance.WallLoss`,
    `bassoon_reed.GROTHE_WALL`, `--wall grothe`; off). It matches the measured Q's (B♭1 8.5-33).
    It costs 10 whole notes (34 / 60) and leaves pp's spectrum as it was.
  - The embouchure at the playing dp: small. The theory: cones start inverse; a tight lip's
    damping is the one route given, falsified to Q 0.65.
  - Options are the user's (decision 10).
- 2026-12-06, decision 10 = (a), the hand of God (`scripts/woodwind/bassoon_pp_god.py`;
  reports/woodwind/bassoon/pp/README.md).
  - TinySOL's pp / ff per harmonic, applied to main's ff source, implies a **non-beating** reed at
    pp. It never shuts, and swings 0.1 -> 0.6 x S0 where ours beats 0 -> 1.5.
  - Forced into our loop, that opening gives pp 13.7 dB under ff (TinySOL 16.6) and 1-2 kHz within
    +3 / +9 dB of TinySOL (main +10 / +19). The tube and the flow law can make the pp; the reed's
    regime at pp is the fault.
  - Next: a mechanism that keeps the pp reed's swing small and off the staple (the user's call).
- 2026-12-07, the brightness's source (reports/woodwind/bassoon/pp/README.md).
  - A real bassoon's pp keeps -26..-28 dB above 1 kHz; ours -13, brighter than a real ff. Its
    brightness grows 11-13 dB from pp to ff; ours 2.5-5.
  - The reed's shut / reopen instants (+-0.3 ms, 7-20 % of the time) make 44-78 % of the reed
    pressure's energy above 1 kHz.
  - **The user chose the reed's corners next, physics first**, a low-pass only as the reference:
    docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md (Shimizu 1989's measured edges first). Then a
    phrase for the ear, then the range.
- 2026-12-07, the corners against the measured reed (reports/woodwind/bassoon/corners/README.md).
  - Shimizu 1989 shows no reed opening (p. 277). Ishibashi & Idogawa 1985 does: G2's opening loud /
    soft and C2 / E2's opening spectra, digitized (`digitize_ishibashi_1985.py`).
  - **Our reed's edges match the measured reed**: closing ½ -> 10 % 0.26-0.37 ms (measured
    0.24-0.45), reopening 0.16-0.24 (0.14-0.60); E2's opening spectrum within -2..+7 dB, C2's +10..+19
    at 1-2 kHz. Our internal pressure is darker than the measured.
  - `smooth_s` up to 0.4 darkens the radiated sound by <= 2.6 dB (12-17 wanted) and loses G2.
  - The excess brightness is in the passive path from the reed to the room: ours gains +2..+16 dB
    from internal pressure to radiated above 1 kHz, the real bassoon loses 7-34 (rough bar).
  - Options are the user's (decision 11).
  - The user chose to work all of decision 11's options; the corner probes (c) stopped, (a) and (b)
    done, next.
- 2026-12-07, the reed-to-room path against the measured (reports/woodwind/bassoon/reed_to_room/README.md).
  - Grothe & Amengual Garí 2019 fetched (Fig. 3's vector curves: `digitize_grothe_2019.py`). Ours by a
    flow pulse in place of the reed (`bassoon_reed.simulate(drive_flow_m3s=...)`).
  - **Our reed-to-room transfer matches the measured** from 100 Hz to 1.4 kHz: Bb1's band shapes
    within +-5 dB, peak for peak. F3's second resonance sits at 322 Hz against 357, B1's known fault.
  - Our input impedance to 2.5 kHz rings *less* above 1 kHz than Grothe's measured (Fig. 2.14). The
    wall loss is not too small; the chimneys act only above 1.4 kHz.
  - Grothe 2014 Fig. 5.17 (`digitize_grothe_2014.py`): our reed pressure is as dark as or darker than
    his artificially blown bassoon's through harmonic 10 (reed > 1 kHz: -5..-12 dB). Our radiated
    sound is no brighter than his.
  - Against TinySOL ours is +2..+21 dB at 1-1.4 kHz. It gains 1-6 dB there from pp to ff, the
    players 8-16. The pipe is linear, so that excess is the source at the players' dynamics: **our
    bassoon is an artificially blown one, and players are darker.**
  - Options are the user's (decision 12).
- 2026-12-07, decision 12 worked in order (the user: all of (a)-(d), numbers after each).
  - (a) **The microphone** (reports/woodwind/bassoon/directivity/README.md; `bassoon_directivity.py`).
    Grothe & Kob 2019's measured F3 directivity moves the 1-2 kHz bands re 50-500 Hz by ~+-3 dB over a
    recording's plausible directions (5-95 %: an 8 dB span). That can't explain the dynamic's tilt: a
    fixed microphone adds the same offset at pp and ff. Our abeam listener sits on our model's dark
    side (-4..-6 dB at 1-2 kHz re its sphere's mean).
  - (b) **A bassoonist on Grothe's bassoon** (DAGA 2021 Fig. 3, `digitize_grothe_2021.py`;
    reed_to_room/README.md). The same bassoon our pipe and reed match, played by a person, is as dark
    as the recordings (on Iowa's mf within 2.2 dB in every band but 1-1.4 kHz). Our Bb1 ff against it:
    +6 dB at 1-1.4 kHz, +16..+18 above 1.4 kHz. Every reference we match is an artificial mouth; every
    human-played one is darker.
  - (c) **The human lip** (reports/woodwind/bassoon/lip/README.md; `bassoon_lip_probe.py`). Grothe's
    lip is Gazengel 2007's glycerin design, which has 5-11x less damping than a human lip and is 3-15x
    softer. That damping on our reed (Q 1.5 / 0.65, or the lip's share x5 / x11), all 60 notes: 1-5 dB
    darker at 1-4 kHz, pp -> ff still +2 dB (TinySOL +13), Q 0.65 costs 3 whole notes and the low
    notes' pitch (13 -> 24 c). Not the mechanism. Open: the lips' places (two lips, an overbite) and
    the reed alone (the crow), from the user's video stills and clips (decision 13).
- 2026-12-07, the crow (13 (b); reports/woodwind/bassoon/crow/README.md, `bassoon_crow.py`). One
  player's cane reed from the user's video against our reed alone. Ours sounds the "too tight" single
  tone (840-990 Hz against her 830-906), rising with the lip as she describes, and is no brighter than
  her crow. Without Grothe's volume lump it is too high (1.0-1.3 kHz), a check on decision 8 (b1). Her
  good crow is a subharmonic-rich buzz (period 190-417 Hz, peak ~780). Ours enters it only with a
  loose lip, low breath and the lipped resonance at 1.1-1.4 kHz. The crow shows no darker source;
  the stills show the whole blade in the mouth, the wires at the lips.
  The user heard hers "fluctuate enormously", ours "a waveform from a synthesizer". Measured: her slow
  waver is 3 x the oboe player's muscle wander, her tremor 10 x its tremor (`bassoon_crow.py human`,
  through the new `bassoon_reed.simulate(reed_track=)`, default off); her fast flicker (> 15 Hz) isn't
  reached by any muscle scale or 10 x the breath turbulence: the crow's own irregularity. The user's
  ear: much more natural; most crow-like at 3 x wander, 10 x tremor and 10 x turbulence (0.03).
- 2026-12-07, the pp regime (13 (c); reports/woodwind/bassoon/pp_regime/README.md,
  `bassoon_pp_regime.py`). **No quiet non-beating state: an inverse onset on every note but F3.** The
  softest held note beats (closed 3-20 %), a median 8.4 dB under ff (TinySOL's pp 12.5-20.5), > 1 kHz
  -15 (TinySOL -17..-32); a tongued attack needs 1.32 kPa, a fall holds to 1.13. Eight reed / flow
  variants (gamma 1 / 2.5, Q / 2, no lump, recovery, flow 0.8 / 1.2) move where the note dies, not the
  onset's kind. Decision 14.
- 2026-12-07, decision 14 (a), the tube's half (pp_regime/README.md, `bassoon_onset_dgk.py`). DGK's
  second-order criterion says direct on 18 of 20 notes; our model, seeded and held, has no small
  oscillation wider than a sliver (< 5 % of the breath), even with a near-massless reed. The criterion
  can't judge the tube, so the tube isn't shown to be the fault. Grothe's artificial mouth swings
  1.1-1.3 pm at pp too: the large branch is real; a player's pp keeps the reed off the staple under it.
- 2026-12-07, the player's waver on the instrument (the user's question; `bassoon_pp_regime.py human`).
  The crow's most crow-like waver on all 20 notes at pp and mf: no quieter or darker pp (closed the same,
  level <= 1.1 dB, > 1 kHz <= 1.5 dB), but borderline notes change regime: pp whole notes 15 -> 17 of 20
  (A2, A#2, C3 rescued; E3 breaks), mf 15 -> 14. Listening: pp_regime/listen/. The user: "much more
  natural, although it's pretty out of control"; kept for later (and the oboe).
- 2026-12-07, **next: docs/woodwind/REED_LAB_HANDOFF.md** (decision 15, the user's): the pp and the darkness
  are one problem on both double reeds (ours slams shut; a real reed lives nearly shut). Two cheap checks
  on the bassoon (the viscous slit at a nearly-shut point; the lipped resonance lowered on the tube), a
  side probe (the oboe's listening player there), then a reed lab: distributed orthotropic blades, lips as
  bodies, progressive closure, the slit's viscous and inertial flow; validated on Grothe's tables, then
  distilled into the fast reed.
- 2026-12-07, the reed lab's Step 1 (reports/woodwind/bassoon/reed_lab/README.md; `bassoon_reed_lab.py`,
  `oboe_shut_player.py`). **No cheap lever.**
  - (a) A nearly-shut operating point (0.2-0.45 S0) keeps beating and loses the register (21-37 / 60). With the
    viscous slit (`BassoonReed.slit_l_m`, off) it reaches a real pp (never shut, -14..-18 dB re ff, > 1 / 2 kHz
    on TinySOL's) but loses the register (19-42 / 60). The bassoon can't hold the state, as the oboe couldn't.
  - The slit at today's point (1 mm, the blades feeling half its drop) played the best pp so far (never shut,
    -10 dB, > 2 kHz +4 over TinySOL against +20, 50 / 60 whole), **but Grothe's measured static flow and area of
    our own reed (Fig. 4.16, digitized) falsify it**: it holds the reed 4.2 x more open near closure than his
    measured area, and every slit fits his flow worse than Bernoulli. Off, not a candidate.
  - His data show instead a flow that outlives the visible slit (~0.2 mm^2 near pM, side gaps, his p. 81).
  - (b) The lipped resonance at 1.1 / 1.4 kHz: nothing moves (<= 1.3 dB), 1.1 kHz costs 4 whole notes.
  - Side probe: the oboe's listening player at the nearly-shut point rescues 3 times a note, never hears E4,
    A4, C5, E5 (2-4 / 12 play, only G4 and A5).
  - Ewell & Williams 2002 (the user's PDF; `digitize_ewell_2002.py`): eight cane reeds' thickness maps; the
    corners 0.43-0.68 of the centre's thickness near the tip (3-12 x softer). Next: the reed lab's design
    (docs/fable/HANDOFF_REED_LAB.md), the user's call before building.
- 2026-12-07, the reed lab's design (**docs/fable/REED_LAB_DESIGN.md**; checks in
  `scripts/woodwind/bassoon_reed_dyn.py`, reed_lab/README.md "The design's checks"). Nothing adopted; the
  reed in `bassoon_reed.py` is untouched (the checks patch a copy of `simulate`).
  - **A lumped lever exists: the two-rate reed.** Grothe's static law kept; a relaxing branch makes the reed
    3 x stiffer for fast motion than for slow, changing over at ~0.5 ms; the mass on the slit's height (his
    Fig. 4.12: the slit closes from its corners, S ~ h^1.5). At a static opening of 0.2 x today's rest opening:
    **20 / 20 whole notes at pp, -16.2 dB re main's ff (TinySOL -17.3), > 1 / > 2 kHz -0.3 / +0.2 dB re
    TinySOL** (today 15 / 20, -6.9, +15 / +20). With the embouchure opening toward ff (0.25 at mf; a 1 at 0.45
    at ff): 52 / 60 whole, pp to ff 13.4 dB (TinySOL 17.3, today 6.9).
  - Not done: it still shuts 14 % of the period (seven pp notes never shut at opening 0.3, too dark, the
    bottom silent); A2 and C#3-E3 76-150 c flat ("whole" accepts 150 c; within 50 c: 15 / 13 / 8 against
    today's 12 / 11 / 12), the volume lump not retuned; ff keeps 12-16 / 20; a narrow ridge (a slower or
    stiffer branch is silent, a faster or weaker one goes to the octave); a and tau swept, not sourced;
    unheard. On the oboe (`ve:1,2,0.1`): 3-4 / 6 notes held at the nearly-shut point (today 0-1) but the
    fundamental's excess worse: inconclusive.
  - The physical candidate (hypothesis): the lips as bodies. Gazengel 2007's human lips with Grothe's slit
    stiffness change over at 0.3-1.0 ms; Grothe's rig holds one blade with one under-damped lip, a player
    both. The stiffness ratio has no source: the lab's first model (a static and frequency-domain shell of
    one blade with lips, seconds a case) computes it (the design's V8, which can sink the hypothesis).
  - One test passed (the user's copies of Avanzini & van Walstijn 2004 and van Walstijn & Avanzini 2007,
    read; `scripts/woodwind/reed_lip_bar.py`, ~70 s). Their finding: a one-mass reed with the distributed
    reed's static stiffness law reproduces the distributed reed, so distribution alone is not the lever (our
    reed is that kind already). Their clarinet reed replicated (statics within 4 % of their Fig. 3, the
    resonance 1850 against 1890-1910 Hz, its width 30 % low), then given Gazengel's lips: their massless
    lip holds nothing; a relaxed human lip makes the reed 1.4-3.4 x stiffer over 400-1000 Hz, **by its
    mass, not its damping**; a firm lip props it at every rate; a glycerin lip rings.
  - On the tube, the slow branch as a damped mass (`l500_q0.5`, human-like): 17 / 18 / 16 whole (51 / 60),
    **the pp reed shut 2 % of the period** (eight notes never), -18.8 dB re main's ff, but 19-21 dB darker
    than TinySOL above 1 and 2 kHz. An under-damped lip (Q 4, the rig's kind): 18 / 60. The real reed lies between
    this form and the first-order one; M1 sweeps the lip's resonance and Q inside Gazengel's range.
  - A plain reed has a quiet dark pp at zeta 0.3-0.6 x today's and gamma_m ~0.35, a narrow window static
    lips can't reach. A flat strip across the tip closes centre-first with kappa 1.00, against Grothe's 1.48
    and converging contact points: the lab's blade is a shallow shell. His "side gaps" fit a slit under his
    0.03 mm detection limit with viscous flow.
  - The user chose to hear it (`scripts/woodwind/bassoon_reed_dyn_listen.py`, reed_lab/listen/first_take/):
    the tuning and the attacks are heard first; the dark reed "sounds like a bassoon that's missing the
    nasally mids". Then, still in the check script (reed_lab/README.md "The retune and the attack"):
    - **The retune = the volume lump off** (worth 16 c at E2, 82 c at E3; hypothesis: the two-rate reed's lag
      is the equivalent volume the lump stood in for). With it the first-order reed (opening 0.2 / 0.25 at pp
      / mf, a 1 at 0.45 at ff) holds **59 / 60 whole notes** (today 44), 48 within 50 c (today 35), -15.9 /
      -9.5 / -1.1 dB re main's ff (TinySOL -17.3 / -9.1 / 0), within 4 dB of TinySOL's brightness at pp and
      mf. The dark reed: 60 / 60, never shut on 15 pp notes, but nearly a pure tone at pp. What stays off
      pitch (A2, D3-E3, B2, F3) is the tube's or today's too.
    - Between the two the brightness is a cliff (the reed beats or doesn't); a non-beating pp with the mids
      is still not reached.
    - **The attack is open**: onsets at pp 0.18 s (first-order) and 0.37 s (dark) against today's 0.07 and
      TinySOL's 0.035; an embouchure starting open and closing in 50 ms (provisional) gives 0.14-0.15 s.
  - The user heard the second take (reed_lab/listen/): today's reed is "full and gritty and real" but too
    bright; the two-rate reeds "sound like they're struggling", a bandaid if adopted. **Not adopted.** They
    are pinched reeds near threshold; the hand of God's real pp is today's reed with a cushion under it (it
    travels 0.11-0.14 -> 0.5-0.75 S0 and turns round before touching). What the retune found stays true: a
    lagging reed makes the volume lump unnecessary.
  - **The magic cushion** (the user's call: invent the force, physics aside, hear it, find what it is after;
    reed_lab/README.md "The magic cushion", `listen/magic/`). A wall, a brake and a flow floor on today's
    reed all stop the shutting and trade alike. The wall with a tighter embouchure (`o0.45_w0.15_n3`) at pp:
    11 / 20 whole, on those TinySOL's level (-16.7 against -16.6 dB) and brightness (-3.2 / -0.4 dB), today's
    fast onsets; F#2-D3 go to the octave. Heard: **"wall" is pretty close in tone**, "if we can get it to
    behave with its attack and pitch".
  - **The wall, behaving** (reed_lab/README.md "The wall, behaving", `listen/wall/`; still magic, in the check
    script). The click before the note was the simulation's start (the reed starts open and the tongue shuts
    it at time 0; `i1` starts it shut: -16 -> -48 dB; a fault on today's reed too, masked by its brightness).
    The bright hump follows the breath's 250 ms overshoot (x 0.75 at pp, x 0.5 at mf; the low notes need it
    to start). The octaves are the tube's choice for a reed that never beats (the second peak taller and on
    the octave at F#2-A2); an embouchure and wall per note holds every fundamental (a more open embouchure
    from F#2 up; B2, C3, C#3, D3 with a mild fast-rate stiffening). **pp: 20 / 20 whole (today 15), 18 within
    50 c, never shut, -15.6 dB re ff (TinySOL -17.3), +5.5 / +4.7 dB re TinySOL above 1 / 2 kHz (today +15.0
    / +20.2), onsets 0.05 s; mf: 20 / 20 (today 15), -7.8 dB (TinySOL -9.1).** Left in: an uneven scale in
    level where the embouchure changes, the plain wall 10-30 c sharp on the low notes (the stiffening takes
    ~15 c off), the tube's stuck fingerings. **Next: the user's ear on `listen/wall/`**, then a rule for the
    per-note embouchure, then what the force is (candidates: the air squeezed between the closing blades,
    friction where they meet, a flow that outlives the slit).
- 2026-12-09, **the tuning** (the user's detour, docs/woodwind/BASSOON_TUNING_HANDOFF.md; branch `bassoon-tuning`,
  reports/woodwind/bassoon/tuning/README.md; LEDGER B-163 to B-167). The deep reed with the closed chimneys at ff.
  The tube fitted to played pitch (bocal -13.9 mm, the provisional holes, the whisper pip; Petersen's 95 peaks
  46.5 c rms, the replica 45.8), the lips' force, press and breath trimmed per note. **30 / 41 pass (±20 c), 2 close,
  6 off, 3 no note; B♭1-C#4 27 / 28 (C3 +27 c)**; robust 23. D4-D5 open: no hole lever stands the register, the
  provisional bore's inharmonicity is the limit. Behind `main_bassoon(tuned=True)` (config/woodwind/bassoon_tuned.json,
  `design: optimized`), off. The fingers move while the reed plays (moving chimneys, `bassoon_perform.py`); slurs
  30 / 30 whole, glides as Philharmonia's, clicks ~9 dB over. Listening files in tuning/listen/ await the ear.
- 2026-12-09 (late), **the crackle and the retune** (LEDGER B-168 to B-170). The user's "pop rocks" (~10 random clicks
  a second) was the deep reed's contact unresolved at 96 kHz; `ShellReed.substeps` 2 (the reed at dt / 2) is the
  default, heard "much cleaner". The tuning rechecked and re-trimmed on it: **28 / 41 pass, 3 close, 6 off, 4 no
  note; B♭1-C#4 26 / 28 (C3 +21, A3 -20)**, robust 22; slurs' click median +10 dB (Philharmonia +6.6, the old
  reed +16). The listening files re-rendered on it; the switch stays off until the ear. The pp re-checked on it
  (B-171, reports/woodwind/bassoon/human/README.md "After the crackle's fix"): unchanged, pp re ff -6.5 dB
  (humans -12), the onset inverse; the crackle was not the pp's problem.

## What the oboe taught, and what it means here

| The oboe's lesson | Where it came from | For the bassoon |
|---|---|---|
| A measured tube from incomplete data plays stretched and out of tune. The cure was a design fit on input impedance. | The Strasser was 42 c rms off and warbled. The designed oboe was 9.9 c rms with no warble (WOODWIND_PLAN.md, "The designed oboe"). | Same method (`oboe_design.design`'s least-squares fit on `input_impedance`). The bassoon is better placed: Petersen 2021 measured the **impedance of every first-register fingering**, so the fit can aim at measured peaks, not only at the notes. |
| The reed's channel belongs to the bore. A volume lump at the staple stretched the resonances. | The oboe's second round: Almeida 2007 Fig. 14. | Grothe's measured reed channel (thesis p. 62, Fig. 4.4: 14.4 x 1.6 mm at the tip to 5.3 x 5.3 mm at 55 mm) goes in the bore from the start. The reed's remaining give is a lump, with a measured target: Veq 1.9 cm^3, about 2.3 x the reed's volume (thesis Secs. 2.4.2, 5.3.4). |
| Inharmonic first resonances make the low notes warble. | Dalmont & Gilbert 2023; the Strasser's Bb3 / B3. | The bassoon's low notes lean on up to 7 near-harmonic peaks (Grothe 2015 Fig. 5). Petersen 2021 shows the stopband below ~500 Hz. Harmonicity is a fit target from the first round (Grothe thesis Sec. 2.4.3, the harmonicity map). |
| The reed's closing was the unsolved fault: it slams shut, and the tone came out bright. This was found late, after 981 runs. | OBOE_REED_RESPONSE_PLAN.md, the hand of God. | **Check the closing first, before any tuning.** The bassoon has what the oboe never had: the reed's opening and pressure measured together during playing (Shimizu 1989, Bb1). It also has the closed share of each period (0.1-0.45 of it) and the closed episode's pressures (mean -12 to -2 kPa, min -24 to -5) across the range (Grothe 2015 Table 1). |
| The dynamic is the reed's opening under the lips, not the breath (the lip law). | OBOE_DYNAMICS_PLAN.md; the user: "sounds like an oboe". | The lip law from day one. Here it is **measured**: slit 1.4 mm (no lip) down to 0.2 mm, fr 1.4 -> 1.8 kHz as the lip tightens, piano taking ~40 % more lip force than forte, lip force per note at p and f (Grothe 2012 Fig. 5, Grothe 2015 Fig. 3). |
| Per-note embouchures found by a playability search are fragile. Holding them while tuning is what converged. | The designed oboe, first session. | Measured lip forces per note make a prior. `most_secure`'s search stays, but runs around the measured lips, and the embouchures are held while the tube is fitted. |
| The tube was right, and the reed was the fault. Proved by forcing Iowa's reed opening into the model. | reports/woodwind/oboe/god/ | The same test, sooner, against Shimizu's measured opening and Grothe's measured reed pressure. |
| Brightness is judged on whole notes, against Iowa's bands, loudness-matched. | describe.py / audit.py | Direct targets: formants F1 540 +- 110 Hz, F2 1.2 kHz, F3 1.9, F4 3.1 (Grothe 2015). Petersen 2021 and Grothe Sec. 5.4 put the 500 Hz formant at the open-hole lattice's cutoff (the tube), not the reed. Above ~2.2 kHz the closed long chimneys suppress radiation. **The tone's darkness is the tube's job here, and it can be checked passively.** |
| Iowa recordings carry vibrato. | | The Iowa bassoon is played with vibrato. Use TinySOL / Philharmonia / RWC for steady-tone measures, and Iowa for levels. |

## The parts and their sources

| Part | Best source | What it gives | Gap and fallback |
|---|---|---|---|
| Bore | Petersen 2021 Table II (Heckel) | The bore radius under 10 holes, 6.1 mm at 544 mm to 12.6 mm at 1426 mm from the bocal input. Overall: 4 -> 40 mm over ~2.5 m. Diameter gradient ~1/70 (Grothe p. 1). | **No full profile is published.** Fallback: a provisional profile through those anchors, then the design fit against Petersen's measured impedances (decision 1). |
| Bocal | Grothe Fig. 2.14 | Straight bocal, r 2.1 -> 4.4 mm over 328 mm. Heckel CD0 ~5 mm shorter than CC1 (Grothe 2015). Bend centreline ranges (Grundmann patent). | Taper shape; the whisper-key pip's place and size (Yamaha: a thin tube into the bocal's centre, near the cork). Provisional. |
| Tone holes | Petersen Table II; Ernoult & Grothe 2023 Table I (named, French); Graz seminar (29 diameters, no places) | 10 Heckel holes with radii and chimneys (3-31 mm). 9 named French holes (chimneys up to 45.5 mm). Finger holes 4-9 mm wide, 14-37 mm long (Wolf patent). | ~20 holes' positions, the obliqueness, pads and lifts. Fallback: placed by the design fit within a hand's reach, as the oboe's. Petersen Figs. 6-7 can be digitized for more positions. |
| Long chimneys | Ernoult & Grothe 2023; Grothe & Ernoult 2022; Petersen 2021 | A closed chimney's own resonance (1.8-3.7 kHz) and its suppression of radiation above ~2.2 kHz | The engine treats a closed hole as a volume, which can't resonate. A distributed chimney behind a switch (B1), if the passive check needs it. |
| Keywork | WFG charts (`instrument/wfg/`, parseable); IDRS Heckel key picture; Ewell 2011 | Every note's fingering Bb1 upward. Whisper key held E2-G#3; half-hole for F#3-G#3; flick keys (A4 and Bb4 use the A key) | No key-to-hole table. Inferred and checked on input impedance, as the oboe's (first-open hole a semitone up). |
| Reed, quasi-static | Grothe thesis Table 3.2, Grothe 2015 Table 1 | h0 1 mm, w 14 mm, pM 7.1-9.5 (7.4 +- 1.8) kPa, Ks 0.85-1.6e9 Pa/m^2, qA 0.6-0.9e-3 m^3/s | One synthetic reed (Selmer 270M); cane reeds are stiffer-resonant (Almeida's 2.4 / 2.7 kHz dry, quoted by Grothe 2012). |
| Reed, dynamic | Grothe Table 3.2 (fr 1306 Hz, Qr 4.3); Grothe 2012 (fr 1.4-1.8 kHz with the lip); Shimizu 1989 (opening + pressure waveforms) | The resonance and damping with and without lips. The closing as measured. | Qr is a rough estimate (x/÷ 2, thesis p. 51). |
| Player's breath | Fuks & Sundberg 1996 Table A7 = 1999 Table VIII (Bn1, Fox) | Mouth pressure per note, pp / mp / mf / ff, Bb1-Bb4: e.g. Bb1 1.3 / 1.5 / 1.8 / 2.5, F4 3.2 / 3.7 / 4.7 / 6.4 kPa. Sustained tones up to 8.8 kPa (1999 Figs. 7a-f, to digitize). | Bn2's mp row is a copy error, repeated in the 1999 print; use Bn1. Above Bb4: Grothe 2015 (4.5-9 kPa for A3-D5). |
| Player's lips | Grothe 2012 Fig. 5, Grothe 2015 Fig. 3 | Lip force per note at p / f on five bassoons, 0-7 N | Lips from an artificial mouth, not players. Players use an overbite (Grothe 2012). |
| Vibrato | Fuks & Sundberg 1996 Fig. 6; Fuks thesis | Pressure swing 1.5-3 cm H2O; intense 10-20 | Rate: none measured. Provisional (or from Iowa's vibrato, as a principle). |
| Attack, tonguing, flicking | Fuks & Sundberg Figs. 7-8 (oboe / clarinet only) | The oboe's overshoot, provisional for the bassoon | Nothing measured on the bassoon. Flicking's acoustics are a probe (B4). |
| Radiation | Grothe & Kob 2019 data (3D, F3, CC BY); Ackermann 2024; Patynen & Lokki 2010 | Directivity | The engine listens at 1 m abeam; enough until the room arrives. |
| References | Iowa (vibrato), TinySOL, Philharmonia, RWC, URMP and Bach10 (phrases; Bach10's 10 chorales: 557 annotated notes, D2-D4), PHENICX / TU Berlin (anechoic orchestral parts) | Levels per dynamic, bands, transitions | |
| Repertoire | Mozart K. 191 (Mutopia #686, public domain LilyPond, range Bb1-Bb4); Tchaikovsky 6 I bars 1-12 and 160 (the pppppp), IV 28-46; Beethoven 9 IV 117-140, 6 III 96-132 | Solo and orchestral tests | K. 191 is not MusicXML yet (decision 4). |

## The ladder

Each step is judged against its own reality, then carried forward. Probes and switches until the user's ear;
nothing becomes a default unheard.

- **B0. The data.**
  - Digitize into `data/datasheets/` with provenance sidecars: Petersen Fig. 2 (impedance, 20 fingerings) and
    Figs. 6-7 (hole positions), Grothe thesis Fig. 2.14 (B♭1 / F3 / F4 impedance) and Fig. 4.4 (the reed channel),
    Grothe 2012 Fig. 5 and Grothe 2015 Fig. 3 (breath and lip force per note), Shimizu 1989 (the opening and
    pressure waveforms).
  - Parse the WFG charts into a chart table.
  - Run the reference measures (`core.reference`'s tone measure: levels, bands, h1, the formant) on TinySOL /
    Philharmonia / Iowa, Bb1-D5.
  - Recalibrate `describe.py` / `audit.py` on the bassoon's references: their thresholds were set on the clarinet
    and oboe, whose lowest notes are ~150 Hz against the bassoon's 58.
- **B1. The tube, passive.**
  - A provisional Heckel bore through Petersen's anchors and Grothe's bocal (each point sourced or tagged
    `provisional`). Petersen's 10 holes measured; the rest placed provisionally.
  - `input_impedance` (generalised from `oboe_design`) against Petersen's 20 fingerings and Grothe's three. This
    first cut is expected to be off; the measure is the peaks' cents and the stopband / passband / rejection bands.
  - Then the design fit, aimed at the measured peaks, the notes plus the reed's pull, and harmonicity. Limits keep a
    bassoon: radii near the anchors, holes within reach, no hole wider than the bore.
  - The long closed chimneys as distributed side tubes behind a switch, if the band above 2.2 kHz needs them.
- **B2. The reed alone.**
  - `double_reed.py` with Grothe's parameters (h0 1 mm, w 14 mm, pM 7.4 kPa, Ks from Table 3.2, fr 1306 Hz, Qr 4.3)
    and his channel.
  - Quasi-static: against Table 3.2's measured h(p) and q(p).
  - Dynamic: on Shimizu's 2520 mm cone (4 -> 40 mm, measured thresholds 2.1 kPa, wolf 3.9-5.3 kPa, register jumps
    at 7.6 / 7.2 kPa), the closed share, and the opening waveform.
  - **The closing is judged here.** The oboe's closure options (the measured closure switch, the viscous slit) are
    tried here if the model slams.
- **B3. The reed on the tube.**
  - Every note at pp / mf / ff with Bn1's breath and Grothe's lips as the embouchure prior (`most_secure` around
    it, held while the tube refits).
  - Checks: pitch (Grothe's musicians' intonation per note as the tendency), the closed share and reed-pressure
    rms against Grothe 2015, the formants and bands against TinySOL / Philharmonia, whole notes by the describer.
  - The hand of God with Shimizu's opening if the tone is off.
- **B4. The keys.**
  - The chart's fingerings, the key-to-hole map inferred and checked on impedance.
  - The whisper key and the bocal's pip: the pip as a small vent on the bocal, with its size and place provisional
    and swept for the low register's stability.
  - The half-hole.
  - The flick keys as momentary vents at the attack: a probe of what they do on A3-D4 slurs.
- **B5. The player.**
  - Bn1's breath (log-frequency interpolation, as Ob1's).
  - The lip law (the dynamic as the opening, with the lip force's measured direction).
  - The oboe's attack overshoot (provisional).
  - Vibrato at Fuks's pressure swing.
  - The whisper-key and flick rules from the chart.
- **B6. Listening files.** Invented phrases that isolate symptoms:
  - Bb1-F2 held at pp / mf / ff;
  - swells;
  - tenor-register slurs with and without flicks;
  - the half-hole octaves.
  - Screened by the describer, loudness-matched, then the ear.
- **B7. Repertoire.** K. 191's first movement, and Tchaikovsky 6's opening and pppppp bars, then the user's ear.

**Cost.** The grid is 96 kHz at 4 mm (`air.py`). A ~2.6 m bassoon is ~640 cells against the oboe's ~165, about 4x
per sample. The Python reference is roughly 14x slower than real time, so render through the Rust loop from B2
(`reed_rust`); measure the rate before estimating any sweep. The design fit's caches are keyed on `air.py` /
`double_reed.py` bytes: a bassoon module beside them (`bassoon.py`, `bassoon_design.py`) keys its own and leaves
the oboe's alone. Engine changes (the distributed chimney, the pip) go behind switches, batched.

## Open decisions (the user's)

1. **The bore.**
   - (a) Recommended, can start now: a provisional profile through Petersen's 10 anchors and Grothe's bocal, then the
     design fit to Petersen's measured impedances. This is replicate-then-relax with a better reference than the
     oboe had.
   - (b) Also ask for the measured geometry: Petersen / H.-Turcotte (the Montréal Heckel database), Grothe (the Wolf
     S2000).
   - (c) Fetch Sharp et al. 2003 (crook profiles).
   - (b) and (c) can run beside (a).
2. **The range.** Bb1-D5 first (Iowa's and Grothe's range; K. 191 needs Bb1-Bb4, Tchaikovsky 6 reaches C#5), the
   top later.
3. **The reed.** Grothe's measured synthetic reed (all the reed data is on it) as the first reed. A cane reed (fr
   ~2.4-2.7 kHz dry) as a variant only if the ear asks.
4. **K. 191 as MusicXML.** Convert Mutopia's public-domain LilyPond source (`python-ly` or LilyPond's
   `musicxml` export: a tool install), or transcribe the solo part by hand into the score format. The Tchaikovsky /
   Beethoven solos are usable now.
5. **The whisper-key pip.** Its size and place are not published anywhere found. Sweep within a physical range
   (a vent of ~1 mm, provisional), or have the user measure one.

6. **The five stuck fingerings (B1, 2026-12-06).**
   - (a) Recommended: go on to B2 (the reed alone) with this tube. The reed's pull and the player move the played
     pitch more than 50 c anyway, and B3 will show whether these notes play badly.
   - (b) Distributed oblique chimneys: each hole a side tube with its own resonance, in `bore_impedance` first (a
     cheap check, no engine change), then behind a switch in the engine if it helps.
   - (c) Ask Petersen / H.-Turcotte for the Heckel's measured geometry (decision 1b), which would settle the bore
     and the holes at once.
   - **Chosen: (a)** (the user, 2026-12-06).
7. **After the reed alone (B2, 2026-12-06).**
   - (a) Recommended: B3, the reed on the bassoon, every note at pp / mf / ff with Bn1's breath and Grothe's lip
     forces. That needs his 2015 Fig. 3 (lip force per note) digitized. The bassoon's open-hole lattice shapes the
     upper peaks unlike the cone, and Grothe 2015 gives direct targets there (the reed-pressure rms, the flow, the
     closed share per note). The cone's faults are kept as watch items.
   - (b) First chase the cone's faults: the sharp B♭1 and the late octave. Candidates: the reed's pumped volume
     (Grothe's Veq 1.9 cm³ against our ~0.5 cm³ from Sr) and the residual leak (his Eq. 4.29). Each would be checked
     against Shimizu again.
   - (c) Port the reed loop to Rust now (the Python loop runs at ~5x real time with no holes and slower with them;
     B3's note grid will want it). The reeds' Rust port was approved 2026-12-02, but this is a new reed law.
   - **Chosen: (a)** (the user, 2026-12-06): B3 next, in a fresh session.
8. **After B3's first pass (2026-12-06).** Numbers in reports/woodwind/bassoon/b3/README.md.
   - (a) The player's lips: Grothe's pairing (pp at F_l,max, ff at F_l,min) as the rule, the lip law's measured
     direction. 31 -> 40 whole notes, no physics change. Recommended.
   - (b) The reed's missing volume (~0.7 cm³ to Grothe's Veq):
     - (b1) a lump at the reed (a compliance, in the bassoon's own loop, no shared file touched): 44 / 60, the low
       register in tune, Grothe's formants. It costs G#2 / F#2 ff (octave). Recommended to adopt and then listen.
     - (b2) the blades' Sr x 2 (Grothe's stated uncertainty): 45 / 60, the best tendency, still bright.
     - (b3) both, to measure (not yet run).
   - (c) The remaining faults, in this order:
     - the stuck fingerings (A2, D3, D#3, E3): decision 6's (b) distributed chimneys in `bore_impedance` first;
     - B♭1's start at pp / mf: a bassoon attack (a stronger tongue overshoot, provisional) or the pip open;
     - G#2-A#2's octave: the pip (B4) is the bassoon's own cure, the whisper key held E2-G#3;
     - the remaining brightness above 2 kHz: the closed long chimneys (B1's switch).
   - (d) The Rust port of this reed law: estimated ~6-7x over the Python (0.7-0.8x real time). B3's grid doesn't
     need it; an embouchure search (~3 CPU-h Python vs ~30 CPU-min), the tube's refit with the reed, and K. 191
     (~30 vs ~5 min a take) would.
   - (e) Recalibrate `describe.py` for the bassoon's low register (B0), before any low note goes to the ear.
   - **Chosen: (a) and (b1)** (the user, 2026-12-06), then "keep trying to improve the tone": the chimneys
     followed (Status).
9. **The tone after B3's second pass (2026-12-06).** The user heard main against the chimneys
   (chimneys worse) and chose the pp regime next: docs/woodwind/BASSOON_PP_HANDOFF.md. Also open:
   G2 (flat mf / ff, the 4 Hz beat), the G#2-A#2 octaves, the stuck D#3 / E3, mf / ff +5 dB at
   1-2.5 kHz, the Rust port (8d), `describe.py` (8e).
10. **pp after leads 1-3 (2026-12-06; reports/woodwind/bassoon/pp/README.md).**
    - (a) **Hand of God first** (the oboe's test, ~30 min). Play TinySOL's pp spectrum into our
      tube as a forced reed pressure, low-passed by degrees, and see what source darkening gives
      its radiated pp. That says what the reed must do at pp before any mechanism is built.
    - (b) **The source of the waveform's corners.** The flow through the intake is quasi-static
      Bernoulli. The reed channel's air mass would round the flow's jumps (the double-reed duct
      models of Almeida / Ollivier). Also the tube's loss above 700 Hz against Fig. 2.14 up to
      2.5 kHz. Sourced, more work.
    - (c) **Adopt the wall loss as the tube** (it matches the measurement and Grothe's reed
      levels) and win the register back by a per-note embouchure search around his lip ranges on
      the new tube. ~3 CPU-hours in Python, ~30 CPU-minutes after the Rust port (8d).
    - (d) Park pp; G2, the octaves and D#3 / E3 instead.
    - **Chosen: (a)**, then the corners (decision 10's (b), physics first): Status.
11. **After the corners (2026-12-07; reports/woodwind/bassoon/corners/README.md).** The reed's
    edges and opening spectrum match Ishibashi & Idogawa 1985; the brightness is between the reed
    and the room (+2..+16 dB from internal pressure to radiated above 1 kHz, where the real one
    loses 7-34).
    - (a) **The passive path, cheap checks first** (minutes each, no reed change): what in the tube
      makes its pressure-to-radiated transfer bright. The closed chimneys (on: 4 kHz +16 -> +1 dB,
      heard worse), the wall loss above 1 kHz, the radiation model. Measured against the reed's
      own pressure and TinySOL.
    - (b) **Fetch the measured reed-to-room transfer** (Grothe & Amengual Garí, Acta Acustica
      united with Acustica, Dec. 2019) as the reference for (a).
    - (c) The handoff's probes (b)-(d) anyway (soft contact, Kergomard's regularized flow, the
      channel's air mass). They can only move the opening away from the measured one; (a) gave
      <= 2.6 dB.
    - (d) The pp regime on its own (the hand of God's non-beating reed), apart from the brightness.
    - **Chosen (2026-12-07): all of them, in order.** (c) stopped after (a) showed the opening
      matches. (a) and (b) worked together, giving decision 12.
12. **After the reed-to-room path (2026-12-07; reports/woodwind/bassoon/reed_to_room/README.md).**
    Where measured, the pipe (to 1.4 kHz, its impedance to 2.5 kHz) and the reed pressure (harmonics
    1-10) match Grothe's artificially blown bassoon. The excess against players is above ~1.4 kHz
    and in the dynamics' tilt.
    - (a) **The recordings' microphone** (cheap): Grothe & Kob 2019's measured directivity (F3, 12
      harmonics to 2.1 kHz). How far the 1-2 kHz harmonics move with direction says how loose
      TinySOL's single microphone is as a bar.
    - (b) **A human player through Grothe's chain** (cheap): DAGA 2021 Fig. 3 (a bassoonist's Bb1
      in the room, to 10 kHz) against our Bb1 ff and TinySOL's Bb1.
    - (c) **The human lip** (physics, a source to find): a real lip's damping and mass on the
      blades, against the silicone lips replicated in B3. The likely mechanism for a darker tone
      whose brightness follows the dynamic.
    - (d) The pp regime on its own, as 11 (d).
    - **Chosen: all, in order** (the user, 2026-12-07). (a)-(c) done (Status); (c)'s damping falsified.
13. **After the human lip's damping (2026-12-07; reports/woodwind/bassoon/lip/README.md).** Our reed
    beats at every dynamic, so its brightness can't grow with the breath; the players' grows 13 dB at
    1-1.4 kHz from pp to ff.
    - (a) **The lips' places** (cheap, sourced inside 7-12 mm): Grothe's tables at 7 mm (nearer the tip)
      against today's 10.75, all 60 notes, ~3 min a position. The user's video stills of players would
      say where a real lower lip sits; under 7 mm extrapolates his fit (provisional).
    - (b) **The crow** (an afternoon): our reed alone (no bocal or tube) under Grothe's lip against
      players' crows, squeak to crow (the user's YouTube clips: pitch first, then the low/high balance).
      It measures the human lipped reed in vivo, which no paper does.
    - (c) **The pp regime alone** (12 (d) / 11 (d)): what keeps a real reed off the staple at pp, the hand
      of God's non-beating reed. The most direct route to a tilt that grows with the dynamic.
    - Done: (b) and (c) (Status, 2026-12-07); (a) not run.
14. **After the pp regime (2026-12-07; reports/woodwind/bassoon/pp_regime/README.md).** Our onset is
    inverse on 18 of 19 notes whatever the reed and the quasi-static flow; a real pp doesn't shut. The
    oboe spent many sessions on the same question, so each option is timeboxed:
    - (a) **The tube's half (an hour, no model change):** DGK 2000's criterion (Eq. 11) from the
      impedance at f and 2f, ours against Petersen 2021's measured 20 fingerings. If the real tube's
      Y2 / Y1 says direct (or barely inverse) where ours says strongly inverse, the fault is in B1's
      tube (its inharmonicity, already 75-100 c off on A2, A#2, D3, D#3, F3), and the fix is there.
    - (b) **The flow at small openings (an afternoon, behind a switch):** a viscous term in the slit
      (Poiseuille, 12 mu L / (w h^3); h 0.1-0.3 mm at pp), sourced (van Zon et al. 1990; Hirschberg),
      which changes the flow law's curvature at the onset that Bernoulli sets.
    - (c) **The players' waver at pp:** the `reed_track` muscles on the instrument, on the chance that a
      moving player holds an inverse branch's quiet end (cheap; doubtful: the branch has no quiet end).
    - (d) **Accept the floor for now** (~8 dB under ff, brighter than a real pp) and go on with the
      listening files, a phrase and the range, coming back with (a) later.
    - **Chosen: (a)** (the user, 2026-12-07). Done: inconclusive (Status); its full form (a modal
      time-domain model with Petersen's peaks, 2-3 h) has a low prior.

## For the user to fetch

Most useful first; each URL alone. Save into the folder named.

Fetched by the user 2026-12-06: Fuks & Sundberg 1999 (it repeats Bn2's error, so Bn1 stays the player) and
Bach10 (`real instrument samples/Bach10 bassoon/`). Sharp, Wright & Ring 2003 has no full text at Open Research
Online (its record says "none"). Only the publisher has it, paywalled; fetch it only if the bocal's profile turns
out to matter:

```
http://www.ingentaconnect.com/content/dav/aaua/2003/00000089/00000001/art00016
```

1. Dalmont, Curtit & Yahaya 2012, JASA, the bassoon crook's bore reconstructed -> `.../bassoon/instrument/`

```
https://doi.org/10.1121/1.3651793
```

2. A. E. Brown's Institute of Acoustics bassoon papers (impedance, intonation; may hold bore data). The archive has
   moved to pub.ioa.org.uk; the old link is in `instrument/README.md`.
3. Almeida's 2006 thesis (his bassoon-reed measurements), Grothe & Amengual 2019 (Acta Acustica 105, reed-to-room
   transfer functions), Ollivier et al. 2004: links in `physics/README.md`.

## Rules

As the oboe's:
- Every value sourced or tagged (`design: optimized (...)`, `provisional: model knowledge (...)`).
- Replicate, then relax: the reference stays.
- Judge whole notes against Iowa / TinySOL / Philharmonia, loudness-matched at -20 LUFS.
- Probes and switches until the ear; new physics behind switches defaulting to today's, Rust checked against
  Python.
- Targeted tests only.
- Listening files short and isolating.
- Report progress and flag diminishing returns.
- Commit only when the user says.
