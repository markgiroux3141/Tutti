# What is established, with evidence and limits

Only facts checked against reality: a measurement, a paper, a recording, or the user's ear. Each carries its
evidence (numbers quoted from the report named), its **limits**, and its date. The limits matter most: a fact
that holds on Bb3 below 1.9 kHz says nothing about E4 at 3 kHz. Section F lists what is often stated as
established but is only self-consistent.

Paths are relative to this folder. `R/` below means the repo root (`../../../`).

## A. The real players (the targets)

**A1. Bassoon: human pp is 11-17 dB under ff, and its 1-1.4 kHz band grows ~+13 dB from pp to ff.**
- Evidence: TinySOL -17.3, Iowa -12.9, RWC -11.1, Philharmonia -6.5 dB pp re ff. The 1-1.4 kHz growth is
  +12.2 / +13.9 / +17.3 / +10.3. Ours: -5.8 / -7.2 dB and +2.4 / +0.7 (seam shell / today)
  ([human/README.md](../../../reports/woodwind/bassoon/human/README.md) "H0").
- Limits:
  - The first register, Bb1-F3, later extended to B4 (db2330c).
  - One player per set; radiated sound only.
  - RWC's level is uncertain by ~5 dB (its gate), and Philharmonia's ladder is compressed.
  - Levels are trusted for TinySOL and Iowa: their noise floors are equal across dynamics ("Can the sets'
    levels be read as a range?").
- Date: 2026-12-08.

**A2. Bassoon: the human's breath range is small.**
- Evidence: Fuks & Sundberg 1999 (Bn1): Bb1 1.3 -> 2.5 kPa, F3 2.2 -> 3.7 kPa (x 1.7-1.9) for the 11-17 dB
  radiated ([human/README.md](../../../reports/woodwind/bassoon/human/README.md) "The human's internal range").
- Limits:
  - **No source gives the pressure inside a human-played reed at pp.** Every internal pp - ff number is a
    rig's: Ishibashi's 3-5 dB, Grothe's 7-12 dB.
- Date: 2026-12-08.

**A3. Bassoon: players are darker than artificially blown bassoons, and the darkness grows with softness.**
- Evidence:
  - TinySOL above 1 / 2 / 4 kHz: pp "-26.2 / -43.3 / -52.1", ff "-15.3 / -28.5 / -42.1".
  - "From pp to ff the real bassoon gains ~11 dB above 1 kHz, ~13 above 2 kHz and ~11 above 4 kHz".
  - TinySOL and Philharmonia agree within ~2-3 dB ([pp/README.md](../../../reports/woodwind/bassoon/pp/README.md)
    "How much high frequency").
  - A bassoonist on Grothe's bassoon (DAGA 2021) "lies on Iowa's mf within 2.2 dB in every band but 1-1.4 kHz"
    ([reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md)).
- Limits:
  - **TinySOL pp's energy above 2 kHz is about half breath noise** (harmonic share 0.51; pp/README.md "The
    harmonics"). Every later "> 2 kHz re TinySOL" figure compares our noise-free harmonics with that half-noise
    band.
  - DAGA is one note (Bb1), dynamic unstated.
- Date: 2026-12-06 / 07.

**A4. Bassoon: a single microphone's direction moves the 1-2 kHz bands by about ±3 dB (5-95 %: 8 dB), and
it cannot make the dynamic's tilt.**
- Evidence: [directivity/README.md](../../../reports/woodwind/bassoon/directivity/README.md).
- Limits: F3 only, valve-driven, no player, harmonics 176-2096 Hz. The valve is ~10 dB down by 1.5 kHz.
- Date: 2026-12-07.

**A5. Oboe: the mf tone is a 1.1-1.5 kHz formant with a weak fundamental.**
- Evidence: "the harmonic nearest 1.1-1.5 kHz the strongest (h4-h6 at -0.8 to -5.5 dB), the fundamental weak
  (-14 to -18), a cliff above ~1.6 kHz"; centroid 1004-1303 Hz
  ([closing/README.md](../../../reports/woodwind/oboe/closing/README.md), "The user's ear ... and the profile").
- Limits: Iowa (Philharmonia in the table) at mf, A#3-E4. The behavioural B1 inversion carries the formant
  "1.2-1.6 kHz at mf / ff" over Bb3-D6, but through our body.
- Date: 2026-12-05.

**A6. Oboe: real players are bright only in the first ~50 ms.**
- Evidence: Iowa A#3 -36.6 (0-50 ms), then -41.2 / -43.3
  ([oboe_emitter/README.md](../../../reports/woodwind/oboe_emitter/README.md) section 1).
- Limits: Iowa and Philharmonia, A#3 and E4 tabled.
- Date: 2026-12-04.

**A7. Oboe: the oboist's breath barely changes with the dynamic; the dynamic is the reed's opening.**
- Evidence:
  - Fuks & Sundberg 1996: A#3 39 / 40 / 41 cm H2O at pp / mf / ff.
  - Pinching the opening at constant breath gives 10-24 dB (Iowa's steps 12-18). The breath lever gives 0-2 dB
    per 1.3 kPa ([OBOE_DYNAMICS_PLAN.md](../OBOE_DYNAMICS_PLAN.md) Sources, D0).
- Limits: Almeida 2016's machine-blown ~11 dB was read by eye, on one note (C#5).
- Date: 2026-12-06.

**A8. Oboe: Iowa's level steps and the players' tops.**
- Evidence:
  - mf - pp 10.8, ff - mf 2.5 dB median ([WOODWIND_PLAN.md](../WOODWIND_PLAN.md) "Loudness").
  - Framewise tops: A#3 -45.7 / -55.7 ... E5 -38.6 / -55.2 (Iowa / Philharmonia mf;
    [OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md), the measure fix).
- Limits:
  - Fable: "Iowa's level steps trusted, not verified" (gain).
  - Iowa's pp C#4-B4 file is misnamed.
  - The two sets differ 7-20 dB in the top: the target is a band.
- Date: 2026-12-01 / 04.

**A9. Bassoon: a human's sound power is as dark as the front microphones, and carries little above 4 kHz.**
- Evidence:
  - TU Berlin's anechoic 32-capsule sphere (Weinzierl et al. 2017): the sound power is within 1-3 dB of the
    front capsules in every band, 0.5-16 kHz, on A#1 C2 E2 C3 D3 F3 (B-190).
  - The anechoic player agrees with TinySOL / Iowa within ~6 dB per band.
  - Band shares re the note, four sets (B-189): 4-8 kHz pp -50..-56, ff -35..-43 dB; 8-24 kHz pp -55..-64,
    ff -42..-47 dB. At pp much of it is noise (partials' share 0.24-0.56).
- Limits:
  - One player on the sphere.
  - TinySOL's C2 ff is bright at 1.4-4 kHz (+7 / +14 dB over the sphere, B-191).
- Date: 2026-12-10.

## B. The passive path (bore, holes, radiation, room)

**B1. Oboe: Bb3's tube is right, up to ~1.9 kHz.**
- Evidence: within -0.8 to +2.8 dB of five Howarth S10s' ten impedance peaks up to 1.9 kHz, and 2-4 dB *under*
  them at 2.1-2.4 kHz (Mamou-Mani 2012 Fig. 10;
  [low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md) 2a).
- **Limits:**
  - One fingering, every hole shut; peaks only, not dips.
  - Not shown for any open-hole fingering, nor above 2.4 kHz.
  - The same report: against the measured Strasser (Plitnik & Strong 1979) "our tube is too resonant at every
    frequency, most at the bottom" (2b). Its weight was reduced: an old measurement, relative dB.
  - CLAUDE.md's "the tube is right" is wider than this.
- Date: 2026-12-05.

**B2. Oboe: the open-hole fingerings are ~7 dB too resonant at 2-3 kHz.**
- Evidence:
  - Bb3 vs the Howarths, in 150-1200 / 1200-2000 / 2000-3000 Hz: "+1.7 / -0.6 / -3.7 dB".
  - E4 vs the Strasser: "+2.1 / +2.0 / +7.0".
  - Every key open vs the YOB-441: "- / +2.9 / +7.3".
  - From [OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md) "Option 1";
    [TONE_HOLE_PLAN.md](../TONE_HOLE_PLAN.md) puts the excess "only when holes are open".
- Limits:
  - Different instruments; impedance only; to 3 kHz.
  - Lowering the peaks in the loop (`hf:`, non-physical) didn't fix the tone (O-134).
  - **Never fixed.**
- Date: 2026-12-06.

**B3. Bassoon: the tube fits Petersen 2021's measured peaks to 46 c rms, except five fingerings.**
- Evidence: "72 c rms -> 46 c ... Stuck at 75-100 c: A2, A#2, D3, D#3, F3"
  ([BASSOON_PLAN.md](../BASSOON_PLAN.md) Status 2026-12-06).
- Limits:
  - First-register peaks under 480 Hz.
  - Petersen's and Grothe's F3 differ by 212 c ([b3/README.md](../../../reports/woodwind/bassoon/b3/README.md)),
    so the top rows' targets are uncertain.
  - The upper fingerings (B-139) were checked only against WFG's chart, not against played pitch.
- Date: 2026-12-06.

**B4. Bassoon: the engine's low peaks are 2-4 x too sharp; Grothe's wall loss fits Fig. 2.14's Q's.**
- Evidence: Bb1's first Q is "31.7" in the engine, "8.5" measured, "10.6" fitted; the fit is "1.1 dB rms"
  ([pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "Lead 1").
- Limits: Bb1's first six peaks and F3's first, under ~400 Hz. Off by default: it costs 10 whole notes, and it
  lowers the first peak most, which makes the onset worse (hb section 2).
- Date: 2026-12-06.

**B5. Bassoon: above 1 kHz our bore rings less than Grothe's measured one, not more.**
- Evidence: Bb1 1.5-2.5 kHz "+0.7 / +5.7"; F3 "-12.3 / -8.3"
  ([reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md) "The input impedance to
  2.5 kHz").
- Limits: Bb1 and F3 only, to 2.5 kHz. Input impedance, not radiation.
- Date: 2026-12-07.

**B6. Bassoon: the reed-to-room transfer matches Grothe & Amengual Garí 2019 on Bb1 from 0.1 to 1.4 kHz.**
- Evidence: Bb1's third-octave shapes are within -5..+2 dB over the 62-1000 Hz bands. "Bb1 follows the measured
  peaks one by one from 100 Hz to 1.4 kHz"
  ([reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md) "The measured transfer").
- **Limits:**
  - **Above 1.4 kHz unmeasured**: the digitized curve ends at 1404 Hz.
  - The numeric table stops at the 1 kHz band; 1.1-1.4 kHz is read from the plot.
  - F3 matches only above ~400 Hz.
  - Valve-driven, no player.
  - Our own transfer is computed to 5 kHz in the untracked `reed_to_room/*_{Bb1,F3}.npz` (OPEN.md, A1).
- Date: 2026-12-07.

**B7. Room and microphone: the oboe's recordings explain ~3-5 dB of the gap, at most ~10.**
- Evidence: [oboe_room/README.md](../../../reports/woodwind/oboe_room/README.md).
- Limits:
  - A#3, C4, D4, E4 at mf; the bell geometry is provisional.
  - The script (`oboe_room.py`) is still in VST Experiments, not in this repo.
- Date: 2026-12-04.

**B8. The player's airway is negligible as a load on the oboe's reed.**
- Evidence: the tract is 20-50 dB under the bore, tone ≤ 1 dB ([OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md),
  the source). Again 2026-12-06: 0.8-17 MOhm vs the bore's 200-335 MOhm, every measure within 0.1-0.5 dB
  ([OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md) "Option 2").
- Limits: a clarinettist's / saxophonist's tract model.
- The bassoon's tract matches Chen, Smith & Wolfe 2011's magnitudes: 2.1 / 3.6 vs 2.5 / 6.0 MPa s m^-3 at
  219 / 1028 Hz ([human/README.md](../../../reports/woodwind/bassoon/human/README.md) H3). No bassoonist was
  measured.

## C. The reed against measured reeds (all artificial mouths)

**Every reed-motion reference in this record is an artificial mouth:** Almeida, Vergez, Shimizu, Ishibashi
(silicone-rubber lips, per
[ishibashi_1985.provenance.yaml](../../../data/datasheets/ishibashi_1985.provenance.yaml)), Grothe's rig. No
human-played reed's motion or internal pp pressure has been found.

**C1. Oboe: the engine's static flow law is Almeida, Vergez & Caussé 2007's.**
- Evidence: "reproduces their Fig. 15 curves to 0.004 l/s rms"
  ([OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md), O1).
- Limits: no lips; static.
- Date: 2026-12-03.

**C2. Oboe: the real (unlipped) reed never seals.**
- Evidence: the flow floors at ~9 % of its peak (rising 0.087, falling 0.091 share), ~3 % of S0. Ours shuts to
  zero ([reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md), "After D1").
- Limits: Almeida 2007, no lips. "Whether a lipped reed keeps the leak is not measured anywhere." The leak
  itself was rejected by ear ("no leak", O-071).
- Date: 2026-12-05.

**C3. Oboe: our slit shuts at the real reed's pace; the difference is the flow on it (the fold).**
- Evidence: from 55 %, real 155-186 µs vs the engine's E4 125-135 µs
  ([reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md), "After D1").
- Limits: Almeida 2002 Fig. 10, one reed at ~377 Hz. Only E4 matches; A#3's is 500 µs.
- Date: 2026-12-05.

**C4. Lipless artificial-mouth reeds slam too.**
- Evidence:
  - Almeida 2002 Fig. 10: mean 0.49-0.57 of max, shut 15-20 %.
  - Vergez 2003 Fig. 12: mean 0.84 S0.
  - Grothe's measured closing exponent: kappa 1.5 ± 0.05 (bassoon).
  - All from [closing/C2_inventory.md](../../../reports/woodwind/oboe/closing/C2_inventory.md).
- Date: 2026-12-05.

**C5. Bassoon: Grothe's rig plays a reed pressure of 1.1-1.3 x the breath at both his softest and his
loudest, and his softest sits where our inverse onset sits.**
- Evidence:
  - "his pr_rms / pm 1.0-1.3 (A#1 1.82 / 1.4 kPa, G2 1.56 / 1.3, C3 1.54 / 1.5)"
    ([deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "The onset is inverse";
    [pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "The target, restated").
  - Our seam shell reproduces his reed pressure there (V9): "+1.6 dB (median; -2.6..+3.5) ... at his loudest
    +0.1 dB".
- Limits: an artificial mouth (a rigid rib under rubber, a glycerine lip), five bassoons averaged.
- **This is the basis for "the human pp is outside what was replicated".**
- Date: 2026-12-06 / 08.

**C6. Bassoon: our reed's closing and reopening edges match Ishibashi & Idogawa 1985 at G2, and E2's
opening spectrum matches. C2's spectrum does not.**
- Evidence: closing "0.26-0.37 ms (measured 0.24-0.45)", reopening "0.16-0.24 (0.14-0.60)". C2's spectrum is
  off by +10..+19 dB at 1-2 kHz ([corners/README.md](../../../reports/woodwind/bassoon/corners/README.md)).
- Limits:
  - One artificially blown bassoon, whose soft is only 3-5 dB under its loud.
  - Ours stays shut longer (w90 1.1-1.7 vs 0.6-1.1 ms).
  - The seam shell matches G2's edges too (V6).
  - deep_reed/README.md and commit 1ba12c6 call this rig "a player": it isn't.
- Date: 2026-12-07.

**C7. Bassoon: our reed pressure is as dark as or darker than Grothe's artificially blown bassoon's,
through harmonic 10.**
- Evidence: reed > 1 kHz "-11.2 / -11.8 / -5.4" pp / mf / ff
  ([reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md) "The reed pressure and
  the sound", vs Grothe 2014 Fig. 5.17).
- Limits:
  - Harmonics 1-10 only: 0.6 kHz (Bb1) to 1.75 kHz (F3). The fizz above 1.4 kHz is mostly outside this check.
  - "A moderate dynamic"; Fig. 5.17's grey levels are read as linear (provisional).
- Date: 2026-12-07.

**C8. Bassoon: Grothe's static flow through the lipped reed (Fig. 4.16) falsifies the lumped viscous slit
`vs1`, and shows flow outliving the visible slit.**
- Evidence: `vs1` "holds the reed 4.2 x more open near closure", and every slit fits worse than Bernoulli. The
  residual flow is "up to ~0.2 mm^2 (0.03 S_inf ...) and ~0.06 mm^2 still passes at 1.2 pM"
  ([reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "The static check").
- Limits: one synthetic reed (Selmer 270M) under his artificial lip.
- Date: 2026-12-07.

**C9. Bassoon: the seam-band shell reproduces Grothe's lip rig (V1, V3, Fig. 4.12, V4 nearly).**
- Evidence: V1 pM within 5 % (4.32 / 6.34 / 8.49 / 10.18 vs 4.11 / 6.20 / 8.28 / 10.37 kPa); V3 rms h
  0.033-0.094 mm; V4 within -9..+12 % ([deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md)
  "The seam band").
- **Limits:**
  - **The seam geometry (0.45 mm, slope 0.09) is unsourced, fitted by sweep against these same checks.**
  - V4's trend is wrong at the open end. V2's flow is 12-31 ml/s against the design's < 9; V5's Sr is 2.6 x.
  - The rails held in plane were later judged "absurd" (bare mode 3922 Hz).
- Date: 2026-12-08.

**C10. Bassoon: no sourced lip as a body makes the shell reed two-rate (V8 fails, under 1.5 x).**
- Evidence: on Avanzini & van Walstijn's clarinet bar, a relaxed human lip's mass gives 1.4-3.4 x
  ([REED_LAB_DESIGN.md](../../fable/REED_LAB_DESIGN.md) 0.7;
  [deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "V8").
- Limits: Gazengel's lumped lip values (measured under a plate, clarinet set-up).
- Date: 2026-12-07 / 08.

**C11. Bassoon: the human lip's measured damping (Gazengel 2007) does not make the brightness follow the
dynamic.**
- Evidence: pp -> ff at 1-1.4 kHz stays "+2.1-2.4 dB" vs TinySOL "+13.3"; it darkens by "0-5 dB" at 1-4 kHz
  ([lip/README.md](../../../reports/woodwind/bassoon/lip/README.md)).
- Limits: the lumped reed, damping only.
- Date: 2026-12-07.

**C12. Bassoon: the reed alone under Grothe's lip with the Veq lump crows where a player's cane reed does
when "too tight" (840-990 vs 830-906 Hz).**
- Evidence: without the lump it crows too high, 1.0-1.3 kHz
  ([crow/README.md](../../../reports/woodwind/bassoon/crow/README.md)).
- Limits: one player, one reed, a phone recording (MP3 128 kb/s). The "good crow" needs a loose lip and a
  lowered resonance.
- Date: 2026-12-07.

## D. The models against the players (diagnoses checked against references)

**D1. Oboe: the model's mf is the players' ff, band by band to 9 kHz.**
- Evidence: G4 -20.6 vs Iowa ff -20.1; A4 -24.1 vs -24.0
  ([OBOE_DARKNESS_FINDINGS.md](../../fable/OBOE_DARKNESS_FINDINGS.md);
  [OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md) "The source").
- Limits: D4-C5 (from F#4 up per the EQ). A#3 and C4 are brighter than Iowa's ff.
- Date: 2026-12-04.

**D2. Oboe: most of the mf gap is the source, not the body.**
- Evidence: the EQ from our oboe to the players' changes "+10.1 dB at 4-8 kHz" from mf to ff, against +2.6
  between Iowa and Philharmonia ([eq/README.md](../../../reports/woodwind/oboe/eq/README.md)).
- Limits:
  - 32 notes.
  - A fixed ~-6 dB (ff, 4-8 kHz; -9 dB low register) is unassigned: "The Hz test can't tell the body from the
    reed here."
  - The 1-2 kHz formant deficit (+2-5 dB in the players) is "a candidate for the body", untested.
- Date: 2026-12-05.

**D3. Oboe: the breath barely changes the beating reed's colour.**
- Evidence: "0.2-0.6 dB of top per dB of breath ... Iowa's top rises +10-14 dB mf -> ff". The user: "sounds
  the same" ([OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md) t2).
- Date: 2026-12-04.

**D4. Oboe: the real players' reed flow closes over ~0.2-0.4 ms with a smooth minimum; ours takes
0.05-0.13 ms onto a plateau.**
- Evidence: A#3's fall is 0.08 in the model vs Iowa mf 0.39 / Philharmonia mf 0.28
  ([oboe_emitter/README.md](../../../reports/woodwind/oboe_emitter/README.md) section 4). Swapping only the edge
  (magic) takes A#3 -21.2 -> -37.1 (Iowa -42.4), C4 -> -37.7 (-38.8), D4 -> -34.5 (-33.8), E4 -> -37.6 (-37.8).
  The ear: "not kazoo like at all any more".
- **Limits:**
  - Inferred by inverting our body, so it assumes the body is right: true for A#3-C4 to ~2 kHz (B1), unknown on
    the open-hole notes (B2).
  - A#3-G4 only (G4 misfit 8.5 dB).
- Date: 2026-12-04.

**D5. Oboe: the lip law's swells are +5.4 to +13.9 dB pp -> ff on nine notes (Iowa +10.5..+18.4; C6
-0.7).**
- Evidence: most of the range lies below vel 0.3, ~1 dB from 0.6 to ff, as Iowa's A5
  ([OBOE_DYNAMICS_PLAN.md](../OBOE_DYNAMICS_PLAN.md) D2).
- Limits: the low notes are short: A#3 +5.4, C4 +6.6 vs Iowa +12.3 / +13.0.
- Heard and adopted. Date: 2026-12-06.

**D6. Oboe: the English-horn fault is an h1 excess on E4-A5 that no reed-side lever removed.**
- Evidence: the best while holding the register over 981 held-note runs: "E4 +4.5, A4 +5.1, A5 +4.8, C5 +8.9,
  E5 +13.1, and none of these five within 4 dB in any of the 109 variants"
  ([OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md) "What the 981 runs say together").
- Limits: mf held notes, 9 notes. A#3, C4, G4, C6 are within 4 dB. The 981 include R1 and R2; the overnight
  itself was 621.
- Date: 2026-12-06.

**D7. Bassoon: our pp - ff range and brightness growth are a fraction of the players'.**
- Evidence:
  - The hold test: median -8.4 dB re ff, against TinySOL's 12.5-20.5
    ([pp_regime/README.md](../../../reports/woodwind/bassoon/pp_regime/README.md)).
  - The 1-1.4 kHz growth: "ours gains 1-6" vs 8-16 for TinySOL.
  - The seam shell: "-5.4..-7.4 dB; TinySOL -17.3"
    ([deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md)).
- Date: 2026-12-07 / 08.

**D8. Bassoon: the deep reed's ff has the right mids and a fizz above 1.4 kHz.**
- Evidence: vs TinySOL / Iowa ff, 0.5-1 kHz +0.6, 1-1.4 +3.5, 1.4-2 +7.2, 2-4 +10.9 dB
  ([hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) section 10).
- Limits: 17 notes, two relaxed lips ('human small'), one reed.
- Date: 2026-12-08.

**D9. Bassoon: every pp state the practising player found misses the players' bands above 1.4 kHz.**
- Evidence: by 9-13 dB in run 3 and 8-14 dB in run 4. The strict pass is "**0 / 34**"
  ([hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) section 10).
- Limits: two seeds per note (runs 3-4 reuse seeds 1, 2); states last a 0.15 s listen, not 3 s.
- Date: 2026-12-08.

**D10. Bassoon: the players' ff falls steeply above ~1.4 kHz on every note; ours doesn't, radiated or at the
mouthpiece.**
- Evidence: the fall from the 1-1.4 kHz band to the 1.4-2 kHz band (each re 50-500 Hz) on D3, C2, G3, Bb1,
  F3, D2.
  - TinySOL / Iowa / Philharmonia: +4.2..+29.5 dB, median ~12, all positive.
  - Our sound power: -3.8..+4.8.
  - Our mouthpiece: +3.0..+7.3.
  - Source: [passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "What every note
    shares", B-154.
- Limits:
  - Six notes at ff, the deep reed only.
  - Whether the edge is the source's or the path's is not shown: no path or human spectrum above ~1.5 kHz is
    measured (B-152).
  - The players' single microphones move bands about ±3 dB (A4).
- Date: 2026-12-09.
- **Extended overnight (B-155, B-156):** on the 20 notes every passive variant plays, medians: the players +10.0,
  our mouthpiece +7.4, our sound power +4.6. The players' bands taken back through our path imply a mouthpiece
  within 1.4 dB of ours to 1.4 kHz and 8-11 dB under it above. No passive variant moves our mouthpiece (< 0.5
  dB) or the 1.4-2 kHz band. An artificially blown reed (Ishibashi & Idogawa 1985, C2 / E2) is not darker than
  ours above 1.4 kHz (B-161), so the edge is not shown to be the source's.

**D11. Bassoon: today's deep reed has the players' formants, and one slope too many above ~1.4 kHz.**
- Evidence: the deep reed (substepped, bare or with the soft seal) against TinySOL and the sphere (B-191):
  - below 1.4 kHz matched;
  - from ~1.4 kHz a steady rise (C2 ff re the sphere -3, +5, +13, +19, +23 dB from 1-1.4 to 8-16 kHz);
  - above 4 kHz +10..+42 dB on every note and dynamic, harmonic at ff (the area's edge, B-183).
- The ear agrees on the vowel (E, 2026-12-10).
- Not the cause, measured (B-192 to B-194):
  - the slit's viscous drag at air's viscosity (1-3 dB);
  - the shut time and the closings (the edges match Ishibashi's G2);
  - Grothe's measured wall loss (1-2 dB, and it costs notes).
- Limits:
  - Five notes (C2 E2 G2 C3 D3), abeam radiated.
  - Our path is checked only to 1.4 kHz (B6).
- Date: 2026-12-10.

## E. The ear (verified only on the files heard)

The verdicts are quoted in [DECISIONS.md](DECISIONS.md). The ones that act as facts:

- **The oboe on the lip law is an oboe:** "This sounds like an oboe, aside from maybe being a bit brighter"
  (2026-12-06).
- **A prescribed-opening (behavioural) oboe sounds fake:** "incredibly fake and synthesized" (2026-12-06).
  Realism lives in the reed-tube coupling, and held-note scores can't see it.
- **Today's bassoon reed is "full and gritty and real" but too bright.** The two-rate reeds "sound like they're
  struggling"; the dark lip reed is "a bassoon that's missing the nasally mids"; the magic wall is "pretty close
  in tone", then "in the ballpark" (2026-12-07).
- **The closed chimneys sound worse on the lumped reed:** "no chim is better for sure" (2026-12-06).
  Band-matching is not the ear.
- **On the deep reed the chimneys are chosen:** "it does have a bit of the bassoon's nasal tone" (B-162,
  2026-12-09).
- **The deep reed's crackle was numerical:** substepped, "much cleaner, that seemed to work" (B-169, 2026-12-09).
- **Cut at 4 kHz, the soft seal's C2 sounds close to TinySOL's pp and ff** (B-188, B-189, 2026-12-10).
- **The vowel matches:** "both pp's make sort of an 'oooo' vowel, where ff makes as 'ahhhh' vowel. It's this
  sound that matches" (B-191, 2026-12-10). The fault is the top, not the formants.
- **The god files with the swapped closing edge are "not kazoo like at all any more"** (oboe, 2026-12-04).

## F. Often stated as established, but only self-consistent

These are model-internal results. They may be right, but no real measurement checked them.

- **The oboe's hand of God, "the tube and the flow law are right".**
  - L1 plays Iowa's flow, inverted through our body, back through our body: an identity up to the engine's
    agreement with its own frequency domain.
  - L3 replays an opening found with our Bernoulli law through the same law, and its clock picks the register.
  - The re-inversion (O-136) shows a viscous law passes the same flow with a different opening, so L3 does not
    identify the flow law.
  - The tube's real evidence is B1 (Bb3 closed) and B2 (open holes +7 dB).
  - Sources: [god/README.md](../../../reports/woodwind/oboe/god/README.md),
    [OBOE_REED_RESPONSE_PLAN.md](../OBOE_REED_RESPONSE_PLAN.md).
- **The oboe's R0 response** (compliance ~0.05 mm²/kPa flat to 1.7 kHz, a 15-35° lag; 24-31° with the viscous
  slit) is inverted through our body and flow law. Its "nearly shut" was Bernoulli's artifact (the real reed
  works at 0.16-0.46 S0, never shut). **The bassoon's three onset conditions use this oboe response as their only
  reality anchor** ([hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) section 8).
- **The bassoon's hand of God** (TinySOL's implied pp motion, 0.11-0.14 -> 0.5-0.75 S0, never shut) is inferred
  through our flow law and tube, at main pp's DC and phases. "TinySOL has no DC." It is a bound, not a measured
  motion. Its 'ratio' variant is built on main's ff, so it carries main ff's 4 kHz excess
  ([pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "Decision 10 (a)").
- **The harmonic-balance findings** (B-114..B-126: the higher resonances start first; the three onset
  conditions; short lags on C3-D3): the lumped model only. Its margins "don't carry" to the shell (hb section 9).
- **The inverse onset "everywhere"** (pp_regime, deep_reed, H1-H4): our models, with C5 as the only reality
  anchor (the rig also beats at its softest). Partly superseded: graded branches exist in the lumped model
  (B-120, B-126), and C3 with a 0.25 ms band-limited lag shows a quieter state first (B-127).
- **Oboe analyses:** O0's thresholds and bifurcations, the zeta_eff fold, E0 / E1 maps, the cone census, TD = FD
  ([OBOE_DEPTH_PLAN.md](../OBOE_DEPTH_PLAN.md)).
- **D1-D2's "gamma 1.43 (Grothe 1.47)"** compares a bare shell with the lipped law, with the rails held in plane
  (both premises later rejected). With the rails free it is 1.18-1.20.
- **The two-rate reed's (a, tau)** are swept, and "the lag as volume" is "its order, not a fit"
  ([reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md)).
- **The seam band:** fitted to the rig it is then checked against (C9).
