# The oboe's brightness (parked 2026-12-06)

**For the deep-reed oboe (the project's oboe since 2026-12-14) read [OBOE_TONE_IDEAS.md](OBOE_TONE_IDEAS.md)
first** (2026-12-16): this plan was written for the earlier lumped oboe.

**Status: parked by the user** ("I want to get some more instruments done first"). Nothing built. This collects
what is known and what to try first, so the work can pick up cold.

## Where it stands

After the lip law and the 0.5 mm half-hole (docs/woodwind/OBOE_DYNAMICS_PLAN.md D1-D3), the user heard K. 314
(`reports/woodwind/mozart_k314/`) and judged it: "This sounds like an oboe, aside from maybe being a bit
brighter ... if someone played this for me, I might think it was a recording." So the brightness is the one flaw
left by ear. **Whatever fixes it must keep the dynamics** (the swells and phrasing heard in K. 314) and the clean
half-hole notes.

## What is known

- **Our mf is the players' ff**, band by band to 9 kHz, from F#4 up (D4, G4, A4, C5; A#3 and C4 brighter
  still): OBOE_DEPTH_PLAN.md ("The model's mf is the players' ff"), `reports/woodwind/oboe/eq/README.md` (an EQ
  to the players moves 10 dB from mf to ff).
- **The tube and the flow law are right.** Bb3 is within 3 dB of five measured Howarths
  (`reports/woodwind/oboe/low_body/`). Played through our oboe, Iowa's reed opening sounds like Iowa
  (`reports/woodwind/oboe/god/`). The fault is how the reed closes: ours slams, the real one closes gently.
- **The reed side is exhausted at mf.** OBOE_REED_RESPONSE_PLAN.md: the real reed's measured response is a
  flat ~0.05 mm^2/kPa to 1.7 kHz with a 15-35 deg lag. R1, R2 and the overnight options (bore peaks, airway, lag)
  were all negative. E4-A5's excess first harmonic did not move in 981 runs. Our opening misses the
  1.3-1.7 kHz formant by 12 dB at mf. The closing with real physics (kappa 1.5, heavy lips) was dark but lost the
  formant and was fragile in phrases (`reports/woodwind/oboe/closing/`). The behavioural reed sounded fake.
- **The lip law darkens as it pinches.** In D1's swells the top band moves 20-30 dB from pp to ff, where Iowa's
  moves 4-16 dB, so our pp is darker than Iowa's while our mf (opening x 1, no lip loading) is the old, bright
  mf. At pp the reed stops slamming (shut 0), the regime the re-inversion found the real reed in.
- Fable's answer on why real oboes are darker: docs/fable/OBOE_DARKNESS_FINDINGS.md.

## What to try first (cheapest first)

1. **Put the score's mf on a partly pinched opening.** This is new since the lip law, and nothing in the model
   changes. If our mf (opening x 1) is the players' ff, a player's mf is probably a pinched opening, darker and
   no longer slamming. Try moving the law's mf point, so that the score's mf plays at opening x 0.7-0.85 with
   the matching lip loading (`pinch_at`: today 1 at `MF_VEL`). Velocities above that would rise to x 1 (and the
   ff cell). Check, per note against Iowa: the band tops at mf and ff, the level steps pp / mf / ff (they must
   stay near D2's), the stops (a pinched mf sits nearer the stop, so a squeak risk), and pitch (the lip loading
   pulls flat; A5's pp is already 29 c flat). Render K. 314 at -20 LUFS beside today's for the ear.
2. **Lip loading at mf.** The lips' damping (x dm^u) darkens. A small loading already at opening x 1
   (u > 0 at mf) is a one-parameter variant of 1, to try if 1 costs too much level.
3. **The radiation transfer.** The user has Almeida, Vergez, Causse & Rodet 2004
   (`cache/woodwind/sources/oboe/Physical model of an oboe.pdf`). If it carries measured internal and external
   spectra, compare them with `reports/woodwind/oboe/reed_response/transfer.json`. If the real transfer rises
   more steeply to the formant and flattens above it, the fix is in the holes' and bell's radiation, not the
   reed (OBOE_REED_RESPONSE_PLAN.md "What is left", 2).
4. Only then the reed's closing again, and only with a new idea; the knobs tried are listed in
   OBOE_REED_RESPONSE_PLAN.md.

## How to judge

- Screen first: band tops and the first harmonic per note against Iowa (pp / mf / ff), describe.py / audit.py
  on K. 314 (no new squeaks or breaks; the describer calls vibrato "warble"), the level steps of the nine swell
  notes (`scripts/woodwind/oboe_dynamics.py swell`).
- Then the user's ear on K. 314, loudness-matched, beside today's takes. A darker tone that loses the swells is
  a regression.
- Options that change the model or invalidate renders go to the user with numbers first.
