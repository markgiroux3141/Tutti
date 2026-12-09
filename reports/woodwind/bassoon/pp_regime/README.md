# The pp regime (decision 13 (c), 2026-12-07)

**Result: our bassoon has no quiet, non-beating state. Every note is born large and beating (an inverse
onset), and the softest held note is a median 8.4 dB under main's ff, where TinySOL's pp is 12.5-20.5 dB
under its ff.** The onset's kind doesn't move with the reed's opening law, its damping or Grothe's volume.
It is the cone with the flow law (Dalmont, Gilbert & Kergomard 2000), so the real bassoon's pp, a reed
that never shuts (the hand of God, ../pp/README.md), needs something our reed and flow don't have.

`scripts/woodwind/bassoon_pp_regime.py`. Main's pp reed throughout: the paired pp lip (Grothe 2015), the
reed's volume made up to Grothe's 1.9 cm^3, tongued.

## ramp (-> ramp_pp.json; 20 notes, ~4 min)

Tongued at Bn1's mf breath, held 0.5 s, then the breath falls linearly to 0 over 6 s; 0.2 s windows.

- At Bn1's pp breath (1.4-2.2 kPa) every note beats: closed 7-24 % of the cycle, -5 to -13 dB re ff,
  > 1 kHz -9 to -19 dB (TinySOL pp -17 to -32), > 2 kHz -20 to -33 dB (TinySOL -38 to -48).
- On 13 notes, the last window before silence (0.87-1.47 kPa) doesn't shut, and where it is still loud
  it lands on TinySOL's pp (-12 to -22 dB re ff, > 1 kHz -15 to -26). The hold test shows it is the note
  dying, not a state.

## hold (-> hold_pp.json; 228 runs, ~20 min)

Per note, 1.0-1.5 x the ramp's lowest breath: 'fall' (from mf onto it over 1 s, held 2.5 s) and 'attack'
(tongued straight at it); the last 1 s read.

| per note (19) | quietest held state | TinySOL pp |
|---|---|---|
| reed shut | 3-20 % of the cycle (median 5 %); 18 of 19 notes | never (S/S0 0.1-0.6, ../pp) |
| level re ff | -6.4 to -15.5 dB, median -8.4 | -12.5 to -20.5 |
| > 1 kHz | -8.9 to -20.0 dB, median -15.1 | -17 to -32 |
| > 2 kHz | median -31.2 dB | -38 to -48 |

- The swing at the lowest held breath is already 1.3-1.9 x the mouth pressure; a step lower is silence.
- Hysteresis: a tongued attack needs a median 1.32 kPa, a fall holds to 1.13.
- F3 alone holds a non-beating state (S/S0 >= 0.1): -12.0 dB re ff, > 1 kHz -20.0, > 2 kHz -59.1.

## onset (-> onset.json; C2, F2, A#2, D3, ~4 min)

The ramp with one reed property changed; read one window above extinction (the last can be the tail).
A direct onset's swing shrinks toward 0 there; an inverse one's stays.

| variant | swing / pm near the fold (C2 / F2 / A#2 / D3) | re ff (dB) | dies at (kPa) |
|---|---|---|---|
| base (Grothe's gamma 3/2) | 1.46 / 1.78 / 1.00 / 1.31 | -10.8 / -6.0 / -18.3 / -9.1 | 0.87-1.08 |
| gamma 1 | 1.53 / 1.42 / 1.09 / 1.29 | -8.9 / -6.1 / -15.3 / -7.4 | 1.10-1.34 |
| gamma 2.5 | 1.75 / 1.89 / 1.27 / 1.41 | -11.9 / -7.8 / -18.9 / -11.1 | 0.63-0.82 |
| damping x 2 (Q / 2) | 1.21 / 1.52 / 0.96 / 1.32 | -12.3 / -7.1 / -18.8 / -8.9 | 0.87-1.08 |
| no lump | 1.64 / 1.65 / - / 1.51 | -10.2 / -7.4 / - / -9.3 | 0.81-1.00 |
| recovery (C_P 0.8 past the 15.4 mm^2 tip) | 1.70 / 1.72 / 1.04 / 1.33 | -9.8 / -6.4 / -18.0 / -9.1 | 0.87-1.08 |
| flow parameter 0.8 (Grothe's low end) | 1.45 / 1.59 / 1.06 / 1.24 | -11.8 / -7.8 / -17.1 / -10.9 | 0.92-1.26 |
| flow parameter 1.2 (his high end) | 1.74 / 1.77 / 1.36 / 1.46 | -8.6 / -5.3 / -14.8 / -7.5 | 0.87-1.02 |

The opening law, the damping, the lump, the recovery and the flow parameter move where the note dies,
not how it is born.

## The tube's half, decision 14 (a) (the user, 2026-12-07)

**Result: the second-order criterion can't judge the tube. It predicts a direct onset where our own
model, even with a near-massless reed, is inverse.** So it can't say whether Petersen's tube differs.

`scripts/woodwind/bassoon_onset_dgk.py` -> `dgk.json` (13 s): DGK 2000's harmonic balance to the second
harmonic, K = Re[B^2 / (2 (Y2 - Y1))] + 3C/4 (direct if K < 0), from main's pp reed (Grothe's law,
quasi-static) and main's tube with the reed channel and Grothe's Veq; kappa = K / (3|C|/4).

- kappa < 0 (direct) on 18 of 20 notes (-0.6 to -10.7); F3 0.06; the Hopf thresholds 1.39-2.56 kPa.
  Our second peaks are taller than the first (Re Y2 / Y1 0.4-0.6 to A2), which drives K negative.
- Moving our second peak to Petersen's measured inharmonicity (f2 / 2 f1 at the bocal: ours +5..+102 c,
  his -78..+117 c) keeps kappa negative but on E3 (0.43); the one-mode fit gives our own kappa back
  within ~10 % ("modal").

`bassoon_pp_regime.py rise` (no tongue, the breath rising over 8 s): born at 1.76-2.37 kPa, 10-30 % over
the criterion's threshold, jumping to a swing of 0.6-1.6 pm and beating within ~35 Pa. A noiseless ramp
delays the onset (Bergeot et al. 2013's dynamic threshold), so `seed`: held breaths from rest at 1.0-1.3 x
the criterion's threshold, the breath turbulence seeding it, 4 s:

| note | main's reed | near-massless reed (f 4 kHz, Q 1, no pumping, its volume as a lump) |
|---|---|---|
| C2, F2 | beating at 1.00 x (swing 1.5-1.75 pm) | the same |
| A#2 | beating at 1.00 x | 1.00 x: **a small non-beating state** (swing 0.20 pm, S/S0 0.50-0.72); 1.05 x beating |
| D3 | silent at 1.00 x, beating at 1.05 x | silent to 1.05 x, beating at 1.10 x |
| F3 | silent to 1.05 x, beating at 1.10 x | the same |

No note holds a small oscillation over more than a sliver (< 5 % of the breath): the onset is inverse, or
direct with a branch too narrow to play, with or without the reed's mass and pumping. The criterion's
second-order truncation misses it (the bassoon's higher harmonics). A test of the tube against Petersen's
would need the full harmonic balance or a modal time-domain model with his peaks (2-3 h); its prior is low.

One more fact from the pp work (../pp/README.md): Grothe's artificial mouth measured a reed pressure swing
of 1.1-1.3 pm at both dynamic extremes, as ours. The large branch is real for an artificial mouth; what a
player's pp changes is that the reed doesn't shut under it.

## The player's waver on the instrument (the user's question, 2026-12-07)

"Does the instability of a real human have anything to do with this?" `bassoon_pp_regime.py human` ->
`human.json` (80 runs, 8 min): every first-register note tongued at Bn1's pp and mf breaths, held 3 s,
with and without the waver the user heard as the most crow-like (the oboe player's muscles at 3 x wander
and 10 x tremor on the breath, lip force and cushion; 10 x the breath turbulence); the last 2 s read.

- **The waver doesn't make a quiet pp.** The reed shuts as often (closed 7-24 % on every sounding note,
  each within +-0.04 of the steady take), no 0.1 s window stays open, the level moves <= 1.1 dB (one note
  2.7) and the energy above 1 / 2 kHz <= 1.5 / 2.7 dB (slightly brighter, if anything).
- **It does move the borderline notes between regimes.** At pp, A2, A#2, C3 (steady: a wrong regime) and
  B2 (70 %) become the note with the waver; E3 breaks (10 % note) and D3 slips (80 %). Whole notes held
  at pp: steady 15 of 20, with the waver 17. At mf: 15 -> 14 (E3 breaks; D#3 0 -> 50 %). Where two regimes
  compete, the player's motion picks one; the oboe's listening player (feedback.Player) is that role.
- Steady C3 at pp sat in a wrong regime that barely shuts (closed 0.01, swing 0.82 pm): the one
  non-beating state in this set, not the note.

Listening (-20 LUFS, git-ignored): `listen/{G2,C3,F3}_{pp,mf}_{steady,human}.wav`.

## What it says

- The ear's "too loud at pp" is the inverse onset: the quietest note our bassoon can hold is a beating
  one ~8 dB under ff. No breath and no lip of the measured ranges reaches a real pp.
- Neither the reed's properties nor the quasi-static flow's make the onset direct. What is left: the
  tube's second-harmonic admittance at the reed (DGK's Y2 / Y1: a cone's makes the onset inverse; ours
  against Petersen 2021's measured impedances), the flow at small openings (viscous in a 0.1-0.3 mm slit,
  not Bernoulli; the oboe's R0 found its "nearly shut" reading was Bernoulli's artifact), and the
  player (a real pp may sit on an inverse onset made gentle by something outside this model).
- These are model questions: options to the user (BASSOON_PLAN.md decision 14).
