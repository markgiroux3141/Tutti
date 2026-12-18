# The timpani

Started 2026-12-17 (branch `timpani`, worktree `../Tutti-timpani`, from main ba47675). The project's
first percussion instrument: a struck membrane on a kettle of air. The user: "physics first and
verified by references", treated like the other instruments (the instrument, then the player, then
the performance; docs/ARCHITECTURE.md).

## Status

- **2026-12-17, discovery (TI0 in part):** the sources and references surveyed (below), the open
  papers in `cache/percussion/sources/` (git-ignored). Nothing built. The user's calls are under
  "Decisions". **The user's calls (2026-12-17): Fleischer's Kolberg is the replica; the air by the
  axisymmetric coupled modes; VCSL "Timpani 2" and TU Berlin's small files downloaded now** (not the
  TU Berlin recordings or RWC).
- **2026-12-17, TI0-TI3's frequencies.** References on disk (`real instrument samples/`): VCSL
  "Timpani 2" (204 hits) and TU Berlin's timpani directivities (per-stroke SOFA, CC BY-NC-SA 4.0,
  D2 at A = 430 Hz; their "harmonics" sit on a 61.8 Hz grid, not a timpano's partials: the
  third-octave files are the usable directivity), pictures and documentation. Built: the head
  (`tutti/percussion/membrane.py`: stiff, pinned rim), the air by axisymmetric finite elements per
  order with a DistMesh mesher and the exact outgoing sphere (`axisym.py`), the coupled modes
  (`timpani.py`), the replica's config (`config/percussion/timpani_kolberg.json`), the ladder
  (`scripts/percussion/timpani_ladder.py`, reports/percussion/timpani/ladder/README.md), tests
  (`tests/percussion/test_timpani_air.py`). **Against Fleischer's 19 measured modes (no kettle at
  A2; kettle B at E2 / A2 / D3): 19.8 c rms, worst 27.8 c; his own FEM / BEM model 16.9 c rms,
  worst 51 c.** The head is 0.19 mm (the timpani standard; his "0.2 mm" ran 37 c rms). The decays
  are radiation only so far: the measured (1,1) to (3,1) ring 1.4 to 100 x shorter. Next: TI3's
  loss (the film's, fitted inside Mylar's range to his Abb. 70 / 77), then TI4 (the mallet).
- **2026-12-17, Rhaouti 1999 in hand** (the user fetched it: `cache/percussion/sources/rhaouti1999.pdf`
  and `.txt`). The second drum through the same code: with the tension fitted to (1,1) as they
  fitted theirs, 17.2 c rms from their 12 measured modes (their FEM 17.3 c). It also gives the
  measured mallet (28 g effective, 20 % over its static mass; F = K x^alpha, K 1.6e8, alpha 2.54;
  1.4 m/s; struck 10 cm from the rim; the contact patch from ink spots; its acceleration in Fig. 11)
  and the head's loss as a viscoelastic term (h = 0.6e-6 s: each partial's decay rate
  2 h pi^2 f^2, fitted to 20-30 measured decays; "+-20 % in h are clearly audible"): TI3's loss
  starts from it, TI4's mallet is theirs.
- **2026-12-17/18, TI3's loss, TI4 and the first listening set (heard: pitch and decay OK, no top end, "knuckles on a large drum filled with water").**
  - The loss (reports/percussion/timpani/loss/README.md): Rhaouti's eta 0.6e-6 s kept (A2 / D3
    rms ln 0.29 from Fleischer's nine T60s on kettle A, his own drum 0.34); D2 and the principal
    ring 2-4 x too long for reasons outside the head and the air (the stand, the joints, the
    support ring: Fleischer 1/08 ch. 9-10), carried by a per-partial stand-in (design: fitted).
  - The stroke (`tutti/percussion/stroke.py`; reports/percussion/timpani/response/ and
    mallet/README.md): the coupled modes' response by left eigenvectors (the direct solve to
    0.07-0.45 dB under 800 Hz), ~5900 head modes above with the air's mass, their sound by
    Rayleigh; Rhaouti's felt (on his drum his model's stroke to 1-2 %; both 20 % long against his
    measured 7 ms); Berger's tension (1-5 c). The strike point's admittance against Fleischer 1/05
    Abb. 38: the higher partials 3-8 dB strong re the principal, 2.6-3 dB rms at A2 once his
    impedance head's few grams are modelled.
  - The set (reports/percussion/timpani/first/README.md): E2 / A2 / D3 at pp / mf / ff (sound
    power on Weinzierl's 58 / 108 dB) beside VCSL's strokes, one loudness for all. Screen: pitches
    and decays right; against the drum's own A2 spectrum (1/08 Abb. 18) the fifth 3-5 dB weak;
    **above 1.5 kHz the strokes are nearly empty** (Rhaouti's contact model: no hysteresis, no
    stick, a fixed patch); no clean glide in VCSL to compare. Next: the
    attack's top (docs/percussion/TIMPANI_HANDOFF.md).
- **2026-12-18, the attack's top (reports/percussion/timpani/top/README.md; the second listening
  set heard, nothing a default):**
  - **Where it was lost:** the force pulse. Rhaouti's elastic felt starts and ends smoothly and
    is -88 dB at 2 kHz re its DC at mf; the drum struck by an impulse keeps 3-6 kHz at -20 dB. The
    window costs 2-20 dB, the high modes' loss 5-15.
  - **Rhaouti's measured stroke** (Fig. 11, read off its pixels) ends on a straight fall into zero
    at 7.1 ms, a kink his model lacks. Stulov's hereditary felt (`stroke.Mallet.eps`, `tau_s`;
    tested against an exact solution) fitted to it: alpha 3.5, eps 0.79, tau 18 ms. Fig. 11 rms
    75 -> 38 m/s^2, contact 8.5 -> 7.3 ms, the end's slope -80 -> -202 per ms (measured -219).
    Alpha is at the top of piano hammers' 2.2-3.5 and tau far slower than the piano felt's; no
    timpani felt measured.
  - **A patch growing from a point** (`Mallet.head_radius_m`: a Hertz disc, exact on the high
    modes by Graf's theorem) spreads the force. The compression is still read over Rhaouti's
    window (read over the patch it chattered).
  - **On the replica:** 1.5-3 / 3-6 kHz and the attack go from 20-60 dB short to within ~+-10-15 dB
    of VCSL and TU Berlin's anechoic D2 at pp and mf. ff at A2 / D3 is still 7-25 dB short.
  - **The second set** (`top/listen/`: `_felt`, `_before`, VCSL, one loudness, -27.8 LUFS),
    screened (pitches, decays unmoved, one contact, no clicks).
  - **Heard (2026-12-18), kept, not adopted:** "this sound is still very off, especially in our loud dynamic. There's sounds like a very loud strike at ff and ours sounds like it's barely tapping it. The sound in the reference sounds like it has something to do with the material of the drum skin maybe." The user's call: an outside
    opinion, docs/fable/HANDOFF_TIMPANI_FF.md (the measures behind it:
    `scripts/percussion/timpani_ff_gap.py`, reports/percussion/timpani/ff_gap/).

## What makes a timpano

An ideal circular membrane is inharmonic (its modes at 1 : 1.59 : 2.14 : 2.30 : 2.65 ...). A
timpano has a pitch because the air moves its modes: the (m,1) modes (m nodal diameters, one nodal
circle at the rim) land near 2 : 3 : 4 : 5 : 6 (the (1,1) mode is the "principal" heard as the
note, an octave under the missing (0,1)-like fundamental of 1). The mechanisms, all sourced below:

1. **The air outside** loads every mode with mass, lowering the low modes most (they move the most
   air per unit motion): the head alone in air is already near-harmonic (Fleischer 1/08 Tab. VI,
   measured).
2. **The air in the kettle** is a stiffness for the modes that change its volume (the (0,n),
   axisymmetric) and a weak load for the rest; it moves (0,1) above (1,1) at low tunings and below
   it at high ones (Fleischer's E2 / A2 / D3 tables). The kettle's vent and the head make a
   Helmholtz resonance at 10-15 Hz (Fleischer 1/08 6.4.2), felt in the mallet's rebound.
3. **Radiation** is the main loss of the low modes: (0,1) a monopole (short, T60 < 0.3-0.7 s), (1,1)
   a dipole, (2,1) a quadrupole, ... (Rossing 2001; Fleischer 1/05 polar patterns), so the
   principal rings for seconds and the (0,1) thud dies at once. The head's own film loss and the
   rim take the rest (to be fitted inside Mylar's published range against the measured T60s).
4. **The felt mallet** is a nonlinear spring (F = K x^alpha, alpha ~2.5: Rhaouti et al. 1999, as
   the piano hammer), in contact 2-7 ms; struck ~10-12 cm from the rim it leaves out the modes with
   a node there and favours the (m,1) family.
5. **Tension modulation**: a loud stroke stretches the head, the pitch starts high and falls
   (Rossing 1992 gives the mechanism; no measured timpani glide found yet: to be measured from the
   recordings).
6. **The kettle's wall** barely radiates (Fleischer 1/08: ~11 % of the power at 250 Hz, 1.5 % at
   500 Hz); its first ovalling mode (138-141 Hz mounted) and a support-ring resonance (147.5 Hz)
   shorten single partials. Rigid in the first pass.

## The replica: Fleischer's large Kolberg timpano (recommended)

Helmut Fleischer (UniBw München) published, openly, one drum studied from every side:

| What | Value | Source |
|---|---|---|
| Drum | Kolberg concert timpano No. 2 (the large one), range D2-D3 | Fleischer 1/08, 2/08 |
| Head | Remo Weather King, Mylar, 0.2 mm | Fleischer 1/08 6.2 |
| Kettles | copper, 73 cm across; A: 50 cm high, 142 l, 12.0 kg; B: 53 cm, 143 l, 8.3 kg; C: 47 cm, 133 l, 11.2 kg | 1/08 Tab. I |
| Vent | 2.6 cm hole in a 1 mm wall | 1/08 6.4.2 |
| Tensions | E2 1465 N/m, A2 2668 N/m, D3 4873 N/m | 1/08 Tab. VII-X |
| Head in air, no kettle, A2 | (0,1) 65, (1,1) 121, (2,1) 174, (3,1) 227 Hz, computed = measured | 1/08 Tab. VI |
| With kettle B, E2 | Helmholtz 10; (0,1) 104 / 104, (1,1) 82 / 82, (2,1) 124 / 125, (3,1) 164 / 164, (4,1) 204 / 204 Hz (computed / measured) | 1/08 Tab. IX |
| A2 | Helmholtz 13; 119 / 118, 110 / 110, 167 / 165, 221 / 216, 274 / 266 Hz | Tab. VII, VIII |
| D3 | Helmholtz 15; 134 / 135, 146 / 147, 223 / 224, 296 / 296, 367 / 366 Hz | Tab. X |
| T60 per partial, kettle A, Mylar, anechoic, 3 m | D2: (0,1) 0.7, (1,1) 3.9, (2,1) 11.8, (3,1) 11.4 s; A2: -, 3.7, 8.5, 7.2 s; D3: -, 1, 2.6, 5.7 s | 1/08 Abb. 70, 77 (read by the survey; to be re-read from the figures) |
| Partial levels | D2, A2, D3, kettle A | 1/08 Abb. 80-82 |
| The head's point mobility, modal analysis at D / A / d, polar patterns, acoustic holography | | Fleischer 1/05 ch. 4-6 |
| Real strokes: waterfalls per kettle and tuning, the partials' frequencies, pitch perception | | Fleischer 2/08 ch. 3-6 |

His model was a coupled FEM / BEM (MSC/NASTRAN + SYSNOISE, Moosrainer 1998, 2000): the head with
bending stiffness (1232 elements), the air inside and outside, the kettle elastic, radiation the only
loss. It matches the measurements to a few Hz, so it is the replica's method too: **the same ladder,
each rung checked against his measurement**.

**Missing:** the kettle's profile (only photographs, Abb. 11, 36, and the mesh, Abb. 37); the head's
radius over the kettle's (the bearing edge); Mylar's modulus and density (DuPont's figures, as VST
Experiments' drum). The profile: digitized from Abb. 37 if it is clean enough, else a family of
bowls fitted to his measured volume and height (provisional), with the frequencies' sensitivity to
it reported (Rossing 1992 and Packer: the shape matters little at the right volume).

**Second drums, independent checks of the same code:**
- Rhaouti, Chaigne & Joly 1999 (JASA 105, 3545; open on HAL, bot-walled: the user fetches): radius
  0.3175 m, 0.262 kg/m^2, 3325 N/m, a paraboloid kettle 0.5 m deep, 12 measured modes (Laird's thesis
  Tab. 7.1-7.2 reproduces them), and the mallet (28 g, K 1.6e8 N/m^alpha, alpha 2.54, 1.4 m/s).
- Christian et al. 1984 (64 cm, 5360 N/m; via Packer's thesis, Tab. 4.1, 6.1, 7.1-7.2): ten modes
  computed and measured, with T60s.
- Webb's thesis (Bilbao & Webb 2013): a 29" drum at G2, 2200 N/m, its FD scheme's parameters.

## References to listen and measure against

Neither Iowa MIS nor the Philharmonia has timpani; TinySOL neither.

| Set | What | Use |
|---|---|---|
| **VCSL "Timpani 2"** (CC0; github sgossner/VCSL `Membranophones/Struck Membranophones/Timpani 2/Hit/`, 292 MB) | 8 drums, 34 drum / tuning pairs, 3 dynamics, 2 round robins; room, undocumented drums; pitches unlabelled (measure them) | pitch x dynamic: the glide, the spectrum's change with dynamic, decays |
| **TU Berlin anechoic database** (Weinzierl et al. 2017, depositonce-5861; CC BY-SA 4.0) | two timpani at D2 (a Hinger pedal drum, plastic head: soft felt, hard felt, leather; a hand-crank copy: wood, leather), 6 dynamics each, 32 directions | anechoic level vs dynamic (Weinzierl 2018: 108 dB ff, 58 dB pp sound power), directivity, mallets. The recordings are ~71 GB; `2_Directivities.zip` (22 MB), `3_Features.zip` (11 MB) and the documentation (16 MB) are small |
| VSCO 2 CE timpani (CC0) | 5 drums, 3 dynamics | a second room set |
| RWC-MDB-I No. 20 (CC BY-NC, 14 GB for all instruments) | 23 / 26 / 29 / 32" named, three players, p / mf / f | sizes known; the licence and size are the user's call |
| García-Canseco et al. 2020 (Applied Acoustics 107284; Mendeley 10.17632/w4pwc8hmkp.1, CC BY-NC) | a 32" copper drum at A and B flat, recordings and code | a known drum's strokes |
| Aalto anechoic orchestra (academic use) | the timpani part of Beethoven 7 i | repertoire, later |

## The method (recommended)

The drum is axisymmetric (head and kettle), so everything separates by azimuthal order m
(cos(m phi)): per m, a 2-D problem in the (r, z) half plane.

1. **The head**: a radial finite-element (or Bessel) basis per m, membrane tension plus Mylar's
   bending stiffness.
2. **The air**: one axisymmetric finite-element mesh per m of the air inside the kettle and outside
   it, bounded by a sphere with its exact outgoing condition (the Dirichlet-to-Neumann map in
   spherical Hankel functions, per m; or the project's boundary elements, `tutti/acoustics/bor.py`
   extended past order 0). The kettle's wall is a rigid boundary, the vent a hole in the mesh (or a
   lumped neck). A thin head in open air is no problem for a volume mesh (it is for a boundary
   integral without a rim).
3. **The coupled modes**: per m, the head and the air solved together as a (weakly)
   frequency-dependent eigenproblem, iterated per mode: each mode's frequency, its radiation decay,
   its shape on the head, its far field. The far field's lowest spherical-harmonic coefficients are
   the room's nine channels directly (`tutti/rooms/directivity.py`, second order).
4. **The time loop**: those modes as damped oscillators (the VST Experiments drum's pattern,
   `varimu/drums/drum.py`: normal modes once, then a cheap loop), the felt mallet's contact solved
   implicitly each step, tension modulation as one shared tension (Berger's average) acting through
   the modes' stiffness. Radiated pressure and nine channels out.

The alternative, the brute-force reference: Bilbao & Webb's 3-D finite-difference air box with the
head embedded (199 s per second of sound on one CPU thread in 2014, 67 s on a Tesla K20; our room's
wgpu FDTD, `crates/roomsim/src/fdtd`, is the start). Slower, staircased kettle, but every
nonlinearity coupled to the air in time. Recommended only as a cross-check if the modal loop and the
references disagree.

## Steps

- **TI0, sources and references.** The papers above in `cache/percussion/sources/`; the user fetches
  Rhaouti 1999; VCSL "Timpani 2" and TU Berlin's small files downloaded (the 71 GB recordings and RWC
  only on the user's word); each reference sample's pitch measured. Mylar's values (DuPont), the
  kettle's profile (digitized or fitted).
- **TI1, the head in vacuo.** Bessel ratios exact; bending stiffness's shift (Fleischer: the (6,1)
  mode under 0.05 % at A2).
- **TI2, the head in air without the kettle.** Against Tab. VI (65 / 121 / 174 / 227 Hz at
  2668 N/m, measured). This rung fixes the head's radius and density against a measurement with no
  kettle in it.
- **TI3, the head on the kettle.** Against Tab. VII-X at E2 / A2 / D3 (modes and Helmholtz), the
  other kettles (A, C) against 2/08 ch. 6, then Rhaouti's and Christian's drums with their own
  parameters. Radiation decays computed; the film's loss fitted (inside Mylar's range) to the
  measured T60s (Abb. 70 / 77) on several partials and tunings.
- **TI4, the mallet and the stroke.** Rhaouti's felt and mallet; the head's point mobility against
  Fleischer 1/05 ch. 5; contact times against 2-7 ms; the glide measured on VCSL / TU Berlin ff
  strokes and compared; strike position's effect against 2/08's waterfalls.
- **TI5, the sound.** Partial levels against Abb. 80-82; directivity against Fleischer 1/05 and TU
  Berlin's; sound power at pp / ff against Weinzierl's 58 / 108 dB. **The first listening set**:
  single strokes at E2 / A2 / D3, pp / mf / ff, beside VCSL's, loudness-matched.
- **TI6, the set.** 32 / 29 / 26 / 23" (and a 20" piccolo), sizes and ranges from makers, kettles
  scaled from the replica; each drum's tension range.
- **TI7, the player.** Strokes (legato, staccato, accent: Bouënard, Wanderley & Gibet's measured
  timpanists), rolls, the hand's damping (a contact on the head), the pedal (tension moving in time:
  glissando, retuning between notes, the time it takes), the other drums ringing in sympathy, a
  player's drift.
- **TI8, Rust, the session and the room.** The loop in a crate with its Python reference, the
  composer's session, a level on Weinzierl's table, the room.

## Decisions (the user's)

1. **The replica drum**: Fleischer's large Kolberg (recommended: the only drum with its geometry,
   tensions, measured modes at three tunings, decays and directivity all open), or another.
2. **The air's method**: the axisymmetric coupled modes (recommended: cheap to play, Fleischer's own
   method) or the 3-D finite-difference box on the GPU (Bilbao & Webb) as the instrument.
3. **Downloads**: VCSL "Timpani 2" (292 MB, CC0) and TU Berlin's small files (~50 MB) now; the
   TU Berlin recordings (~71 GB), RWC (14 GB, non-commercial) and García-Canseco's data later or
   never.
4. **The head**: Mylar first (the replica's); calfskin later (Fleischer has both).
