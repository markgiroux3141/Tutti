# The experiments grouped by idea

The [LEDGER](LEDGER.md)'s rows grouped into families, so repeats show. A row can sit in more than one family.
Each family lists:

- what was tried, at which depth, with the verdict;
- the repeats, and whether the later try knew of the earlier one;
- what is left untried inside it.

**Depths:** *magic* (forced motion or force) · *behavioural* (a prescribed opening) · *lumped* (the one-mass,
area-law reed) · *two-mode* (blade + lip masses, beams) · *two-rate* (lumped, with a fast stiffness) · *shell*
(the deep finite-element reed with the seam, contact and lips) · *HB* (harmonic balance / small-signal) ·
*search* (ES, practising player, census) · *passive* (bore, holes, radiation).

Verdict shorthand: ✔ verified · ✘ falsified · ~ inconclusive · ★ adopted (heard) · ✋ rejected by ear ·
○ not adopted · ↷ superseded.

---

## 1. Lip damping, lip mass, lip tissue

The most repeated idea in the record: **at least 15 passes over the two instruments.**

**2026-12-10 / 11, the first pass that moved the top (B-195 to B-204; the user's "the lips will move as well to
follow the reed, always touching it and damping it throughout it's entire motion").** The shell's lip had been a
lossless spring glued to the blade (B-195). Gazengel's measured damping laid *on the blade* as a viscous pad (the
full damping matrix, in parallel with the spring) makes the reed two-rate (B-197) and, **3 mm behind the tip**,
takes every note's 4-8 kHz to within +8 dB of TinySOL's ff, in tune (B-203), and holds five of five tongued pp
notes (B-204). In the model, one run each, unheard. **Why the 15 earlier passes missed it:**

- the lumped and two-mode tries have no blade tip to hold;
- V8 (B-069) put the lip's mass and loss *behind* a cushion, in series;
- `lip_loss` (B-133, B-134) is a per-mode loss with the modes' cross terms dropped, at Grothe's 10.75 mm line, at
  the standard embouchures, judged on 1.4-4 kHz (which it moves 1-2.5 dB; the pad moves those bands 0-5 dB too:
  the gain is above 4 kHz and needs the embouchure retrimmed, B-198 to B-200);
- every try before 2026-12-10 was aimed at the pp's onset or the 2 kHz fizz, not the band above 4 kHz.

| depth | oboe | bassoon / shared |
|---|---|---|
| lumped | O-004 dark reed ★ (the damping is still in the default); O-008 soft embouchure ★ (later replaced by the lip law); O-026 step 0; O-035 t3 cushion and damping ("darken a few dB but silence notes"); O-036 S-A; O-061 edge `dm` x2-16 ✘ ("edge unchanged"); O-101 R1(a) `dm:x` ✘✋; O-116-O-119 the closing's heavy lips ○✋ (fundamental-heavy, no formant); O-129 R1 ✘; **O-146 the lips' damping x4 and resonance x0.85 rising with the pinch ★ (inside the lip law)** | B-018 pp lead 3, Q to 0.65 ✘; B-032 decision 12(c), Gazengel's lip on 60 notes ✘ (knew of lead 3); B-033 the crow's Q 1.5; B-043 the lipped resonance lowered ✘ |
| two-mode | O-042 E0 + lips ✘; O-043 E1; O-044 E2 ✘ ("ruled out as built"); O-046 Gazengel's lip as a heavy clamp on a cane beam ✘; O-047 the 1050-contact sweep ✘ ("at kHz the contact is only damping") | X-203 Avanzini & van Walstijn's bar with a human lip's mass ✔ (on a clarinet reed: 1.4-3.4 x two-rate) |
| two-rate | | B-049 the lips' numbers ~; B-050 the lip as a damped mass on the tube ○✋ ("missing the nasally mids") |
| shell | | B-069 V8, lips as bodies ✘ (under 1.5 x); B-118 / B-121 / B-123 / B-124 lips tuned per note, place, unequal (small signal ✔ in model); B-119 / B-125 on the tube ✘ (still a jump); **B-133 `lip_loss` small signal ✔, B-134 on the tube ✘ (buys 1-2.5 dB of the fizz)**; B-138 run 5 (stopped); **B-195 the lip is a glued lossless spring ✔; B-196 a one-way lip ✘ (E2, 1 dB); B-197 a viscous pad on the blade: two-rate 1.9-3.3 x ✔ (small signal); B-198 at the old embouchures silent / octaves ✘; B-199 weak pads: 4-8 kHz -5..-14 dB at ff, 35-70 c flat ✔; B-200 retrimmed, with the lip's mass: C3's top on the players' ✔, E2's not, the mass 1-3 dB ✘; B-201 gentle onset still a jump ✘, C3's pp held ✔; B-203 the pad 3 mm behind the tip: all five notes' 4-8 kHz within +8 dB of TinySOL's ff ✔ (unheard); B-204 five of five tongued pp notes ✔ in part** |
| HB | | B-117, B-120 graded branches with the lip's Q (lumped) ~ |
| search | O-052 / O-064 frontier and settled (damping x2-6 as part of a moved set) ✔ on E4 | B-142 / B-145 the reed walk's `lip_loss` 0-3 |

- **Repeats:**
  - The oboe's own slice repeated it eight times by 2026-12-05, each try moving the top "a few dB" or stopping
    notes. The bassoon's pp lead 3 and decision 12(c) knew of each other.
  - **hb section 10's `lip_loss` doesn't cite either of them, nor the oboe's tries.** The reed walk re-searches
    it.
  - Lip *mass* came back three times: positive on the clarinet bar, too dark as a lumped damped mass, and
    falsified on the shell (V8).
- **A tension:**
  - The closing (O-121) rejected heavy lips as "dark for the wrong reason". The lip law then adopted damping x4
    and resonance x0.85 at pp (O-146), and the brightness plan proposes lip loading at mf. Neither cites the
    closing's lesson.
  - The lip law lowers the reed's resonance as the lips pinch, while Grothe 2012 measured the bassoon reed's
    resonance **rising** 1.4 -> 1.8 kHz as the lip tightens.
- **Left untried:**
  - Feed `lip_loss` 3's "flat with a growing lag" small-signal response to `bassoon_hb_kind.py` for the three
    onset conditions (seconds; [OPEN.md](OPEN.md) A3).
  - L-B, the lip as a tissue impedance on the oboe. Its prior: damping, 2-3 dB.
  - A lip resonance that rises with tightness, as Grothe measured.
  - **Done 2026-12-11 / 12 (B-221 to B-223):** the pad's place as a dial on all 28 notes with draws
    (B-221: the loud end a median +5.4 dB in tune with an ff's bands, the range 9.5 -> 15.8 dB; the
    in-tune points' steady share 96 % at 3 mm to 79-89 % further back); the lip's height and the pad's
    place as run-time inputs of one reed build (B-222, in Python and Rust); swells, slurs and phrases
    on it (B-223). Still untried: the static lip moved with the pad (the place past 7.5 mm), the pad
    fixed to the lip instead of the ground, a bassoonist's lip values, the oboe.
  - **Done 2026-12-11 (B-216 to B-220), three draws a point:** the damped lip's map over lip force and
    breath on all 28 notes (B-218: an in-tune line on every note, a median 10.4 dB of it); the pad's place
    as the loud end's dial (B-219, a pilot on the low half: louder, brighter, in tune, less steady). The
    dial on every note and the phrases and slurs followed (the line above).
  - **Done 2026-12-11 (B-205 to B-214):** the damped lip over B♭1-C#4 (every note a whole note), a loud note
    with an ff's mids (D3; C3 and G2 within 2-3 dB on one band), the pp in tune on a refitted tube. Still
    untried from the line below: the static lip moved with the pad, seeds, phrases and slurs, a bassoonist's
    lip values, the oboe.
  - **After B-203 / B-204 (the damped lip near the tip):** the ear on `lip_follow/listen/`; a loud note with a
    damped lip (the mids of an ff); a dynamic ladder over the lip's place, force and the breath; the static lip
    moved with the pad; seeds, phrases and slurs; a bassoonist's lip values (Gazengel's are a clarinettist's on a
    mouthpiece); the same pad on the oboe's deep reed (built 2026-12-13, O-157 to O-175: the pad near the tip was robust but "a synthesizer"; a light long contact 2-10 mm at a quarter of Gazengel's damping passed the ear on D4). **The player's gestures on that
    reed (O-178 to O-180, `oboe_shell_gesture.py`): a low note's playing point also has silence as a stable state,
    so an arrival is a throw into the note; landing places, pushes, glides, the tongue's timing, force and a
    legato tongue (about 2 300 takes over draws) end at 88-92 % of leaps down landing. What did help: the point
    at the band's true middle, the fingers down before the tongue lets go, half the accent on the half-hole
    notes. Do not search more gestures of these kinds; the lever left is the band's width.**

## 2. The reed's own loss

| depth | rows |
|---|---|
| lumped | O-013 the reed law (law1-law6) ✋ ("way worse"); O-054 Fable's census on the cone ✘; X-001 Fable R1 ~; B-013 Qr inside Grothe's range ✘; B-037 the onset with eight reed / flow variants ✘ |
| shell | **B-108 H4a: the loss x2, x4 ✘** (for the onset); hb section 6: eta x4 removes the reed's 2 kHz rise in small signal |
| search | B-142 / B-145 the reed walk's `eta_x` 0.5-4 |

- **Repeats:** H4 on the shell, then the reed walk. The walk knew: its source string cites H4.
- **Answer to "was the reed's loss tried on the shell or only lumped?":** both. Lumped (B-013, B-037) and on the
  shell (B-108), with the same answer: the onset stays inverse.
- **Left untried:** a frequency-dependent (viscoelastic) loss. That is the lag family (4).

## 3. Stiffness, material, cane, scrape

| depth | rows |
|---|---|
| lumped | O-036 / O-037 the reed's resonance moved with the pinch; O-063 a stiffer reed ✘; O-108 a linear reed fitted to Iowa's opening ~ (p_M at about half); O-109 in the engine ✘ (still slams); O-129 R1 ✘; **O-143 / O-147 the lip law uses `ks` (a stiffer reed at pp)** ★ |
| two-mode | O-046 a tapered cane beam ✘ |
| literature | O-113 C2, our reed against a carved reed ✔ (as a summary); B-044 Ewell & Williams 2002's thickness maps digitized |
| reed alone | B-033 the crow: our reed vs a player's cane reed ✔ (one phone recording) |
| shell | B-060 D1, the shell fitted to Grothe ~; B-064 levers inside the shell ✘; B-066 what the shell was missing ✘ / the seam ✔; **B-109 H4b cane (Obataya's wet E_L 5.82 GPa) ✘; B-110 H4c four of Ewell's measured reeds ✘** |
| search | B-142 / B-145 the reed walk: E, grain ratio, scrape (`thick_scale`), tip, seam |

- **Repeats:** H4 (cane, Ewell's reeds), then the reed walk. The walk cites a **different** cane modulus
  (Ukshini & Dirckx 2020: wet 3.1 ± 0.4, dry 5.0 GPa) from H4's Obataya 5.82 GPa, and neither mentions the
  other.
- **Left untried:**
  - A thickness profile on the shell (the deep-reed plan's idea 1). **The user's "reed scraping"
    (2026-12-11): the blade's thickness by zone as a dial for notes that never resolve (the low notes'
    octave, A#1); one reed for all notes, each scrape a new build, the directions best taken from how
    Ewell's measured reeds differ. Not run.**
  - A rate-dependent modulus (idea 4).
  - The oboe's deep reed (done 2026-12-13, O-157: the blade fitted to Almeida 2007's bare reed): "it needs its own reed's geometry (no thickness field ...)"
    ([REED_LAB_DESIGN.md](../../fable/REED_LAB_DESIGN.md)).
  - The oboe reed's resonance (1397 Hz, Q 2.9) is unsourced. The played reed rings at ~3 kHz (Almeida 2002). It
    was varied many times but never set to a measurement.

## 4. Lag, two-rate, viscoelastic response

Three to five guises over both reeds.

| depth | rows |
|---|---|
| lumped (oboe) | O-041 E0; O-061 a delayed drive ✘; O-112 C1's target; **O-128 R0: the real reed's apparent response, flat ~0.05 mm²/kPa to 1.7 kHz with a 15-35° lag** ✔ in part (self-consistent, F in ESTABLISHED); O-130-O-132 R2 / R2b, the Zener reed sized to that lag ✘ (E4-E5 jump octave / twelfth like the no-lag control); O-137 R3 at the corrected point ✘; **O-138 the lag in K. 314 ✘ by the in-tune screen (32/63 vs 55/63), never heard**; O-145 the lag hook in D1.2 ✘ |
| two-rate | O-156 = X-202 the two-rate reed on the oboe ~ (leaning negative; run at the artifact operating point); B-046 / B-047 the design's two-rate reed (20 / 20 pp whole, "whole" = within 150 c); B-050-B-053 heard: **"struggling", a bandaid ✋** |
| HB | B-116 the reed lab's cliff explained by D(f) ✔; B-117 a two-rate shelf ~; B-120 graded branches ~; **B-122 the onset's kind set by the response at 2 f1; B-126 short lags (0.25 ms, 24-27° at 2 f1) meet all three conditions on C3-D3 ✔ (lumped only)** |
| shell | B-069 V8: no sourced lip makes the shell two-rate ✘ (**overturned by B-197: Gazengel's damping as a pad on the blade makes it 1.9-3.3 x two-rate with a 10-38 deg lag; V8's cushion was in series**); B-198 / B-201 the played onset with it: still a jump ✘, the note held on C3 ✔; **B-127 the magic lag on the shell (`Lagged`) ✘** (the whole-band lag blew up the reed's 2 kHz resonance; the band-limited one is not clean); at ff silent or blows up (hb section 10) |

- **Repeats:** each bassoon guise cites the one before, and the reed lab cites the oboe's R2. None cites the oboe's
  K. 314 lag render, whose listening files exist but whose verdict was never asked for.
- **The reality anchor of the whole family is the oboe's R0**, inverted from Iowa through our body and flow law. It
  is not a measured bassoon reed (ESTABLISHED F).
- **Left untried:**
  - A physical source of a small lag with a flat magnitude on the shell. `lip_loss` 3 is the candidate
    ([OPEN.md](OPEN.md) A3). **Found 2026-12-10: the lip's viscous pad (B-197), sourced; on the tube the onset
    still jumps (B-201), so the lag family's promise for the onset is spent on the shell too.**
  - The oboe's lag files heard.
  - The lag at the oboe's corrected operating point (0.16-0.46 S0), in phrases.

## 5. Reed closing, contact, seam, slit geometry

| depth | rows |
|---|---|
| lumped (oboe) | O-004 closure smoothing ★; O-026 / O-027 the measured closure `SIDE_SHARE` ✋ ("I hear some bad notes"); O-029 a played reed's motion; O-041 E0; O-058 the body inverted: the real flow closes over 0.2-0.4 ms ✔ (through our body); O-060 the fold (zeta_eff) ✔ as analysis; O-061 soft contact, squeeze film ✘; O-070 the slit shuts at the real reed's pace ✔; O-106 L2; O-112-O-120 the closing with real physics: kappa 1.5 + per-note heavy lips ○✋ |
| magic (oboe) | O-059 the swapped edge ✔ (by ear); O-102 R1(b) a depth limiter ✋ |
| magic (bassoon, shell) | **B-181 the soft seal (a leak through +-d of imperfections, ironed out by the clamp): pp whole 4 / 5 (bare 1 / 5), pp level near TinySOL's, but > 2 kHz 15-25 dB bright** ○; **B-183 the attribution: the jet's area edge makes the top (the area low-pass: E2 ff > 2 kHz +12.4 -> +3.6, but -121 c and notes lost, as O-062), the pumped flow cancels part of it** ✔ (as attribution) |
| 2D flow | O-068 a lip-flattened tip moves the fold (zeta_eff 3.0-3.8) ✘ ("The answer: no") |
| lumped (bassoon) | B-003 / B-004 Grothe's quasi-static law; B-022-B-024 the corners and `smooth_s` ✘ (≤ 2.6 dB, loses G2); B-023 the edges match Ishibashi ✔ (artificial mouth); B-040 a nearly-shut operating point ✘ ("can't hold the state"); B-047 a mass on the slit's height; B-048 a static strip ✘; B-056 the inverse; B-057 the lipped curves and hysteresis; **B-059 the hysteresis as friction ✘** |
| shell | B-061 D2: the closing from the corners inward ✔; B-063 V3 ✔; B-064 ✘; B-065 (invalid: reduction bug); B-066 / B-067 **the seam band** ✔ (fitted); B-068 `quasi_static_hz` (every earlier band-contact run is invalid); B-070 V9 ✔; B-071, B-072 inverse at every embouchure ✘; B-112 (= B-075) the lips' corners squeezing the sides ✘; **B-182 the tip closes all at once (self-similar to the rest lens; the corners shut all cycle at pp)**; B-183 contact softness (the tip's or every contact's, to 1 mm of give) doesn't move the flow's top ✘; B-184 the finer mesh (27 x 31): the same reed, the same closing ✘; **B-185 the lopsided blade (Ewell's odd part x 0-2.5): a zipper, 0.2-0.4 ms at pp, ~0.08 at ff, 1.5-3 dB above 2 kHz** ✘; **B-187 the twisted pair (unequal blades, `unequal_pair`): no zipper (the slit is the blades' sum, the twist cancels), within ~1.5 dB of the symmetric blade** ✘ |
| renders (bands) | B-186 where ours and TinySOL differ: 4-24 kHz +18..+31 dB at ff (harmonic: the reed's pulse), +26..+48 at the seal's pp (noise: the leak's crackle); 1-4 kHz -3..+13 at ff; band files for the ear ✔ (diagnosis); B-193 the shut time and closings against Ishibashi's G2: edges alike, shut 1.2-2 x his but alike on every note, not tracking the 4-8 kHz excess ✘ (as the top's cause) |
| measured (oboe, images) | X-204 Fuks & Sarvat's stroboscopic frames traced: a ~3 deg twist (built in, in the shut frame too), a lopsided opening, near-shut a thin slit over much of the width, wide a centred lens ✔ (shapes; no timing) |

- **Repeats:** the oboe's reed-deep spike found "the lever is the reed's area law (stiffening as it closes from
  the sides), not the flow" (2026-12-05). The bassoon's seam band found the same thing two days later without
  citing it.
- **The "nearly shut" target:**
  - The oboe's R0 "real reed nearly shut" was Bernoulli's artifact (re-inversion, 2026-12-06).
  - Yet BASSOON_PLAN decision 15 and REED_LAB_HANDOFF aimed at "a reed that lives nearly shut without touching".
  - REED_LAB_SUMMARY §5 retracted it ("the wrong target").
  - deep_reed/README.md and CLAUDE.md reassert it.
  - See [OPEN.md](OPEN.md) C1.
- **Left untried:**
  - **The reopening's asymmetry.** C1 found real reopening takes 0.9-3.3 ms against our 0.1-0.2. It was the
    largest single difference C1 found, and no mechanism has targeted it by name.
  - The oboe's closing on a shell.
  - The rails' in-plane hold, measured.

## 6. The flow law, film, leak, Bernoulli

| depth | rows |
|---|---|
| lumped (oboe) | O-017 turbulence at the slit, a 3 % stand-in ○; O-020 the law against Almeida 2007 ✔; O-028 unsteady Bernoulli, the slit's inertia ✘; O-035 the slit's viscosity; O-062 slit viscosity, jet inertia ✘; O-067 the water film ✘; **O-071 the leak ✋ ("no leak")**; O-114 where the closing force acts ✘; O-115 the viscous tip ✘; O-136 **the re-inversion with a viscous slit: the real reed never shut, 0.16-0.46 S0** ✔ (as a re-analysis); O-137 R3 with the viscous slit in the engine ✘; O-145 Psi, the viscous slit ✘; X-003 the lipped recovery ~ |
| 2D Navier-Stokes | O-066 the solver validated (Cd 0.69-0.73 vs ~0.62-0.65); O-068 the discharge map and the fold ✘; O-069 the unsteady closing ✘. Verdict: "resolved flow doesn't taper" |
| lumped (bassoon) | B-013 the flow parameter (below 0.8 softens but loses the register); B-037 ✘; **B-041 the viscous slit `vs1`: the best pp so far, but falsified by Grothe's Fig. 4.16 (B-042)**; B-058 Grothe's residual flow ✘ |
| shell | B-073 V2 and the lateral gaps' flow `side_leak` ✘ (as a pp lever); **B-113 (= B-074) the gap's viscous film `film_rows`: at real viscosity "the reed stops shutting (open_min 0.04-0.11) but the onset still jumps and the low notes stay +11..+18 dB too bright"; x10-1000 numerically unstable (NaN)**; **B-172 the squeeze's lag read without playing: at air's and a saliva-filled gap's viscosity no more than H4's loss x 4 (2-7 deg at 2 f1); the onset's 24-27 deg only at ~x1000 near closure**; **B-173 that magic x1000 squeeze played (a pure squeeze, shut strips sealed): the onset still jumps at 0.05 kPa steps (smallest C3 pr/pm 0.61), range 1-8 dB, but the source 5-9 dB darker above 1 kHz, 10-13 above 2 kHz** ✘; **B-192 the drag alone (`film_rows` 4, air, no squeeze) against the top: ff within 1-3 dB of bare below 8 kHz** ✘ (the squeeze unplayable on the substepped reed) |

- **Repeats:** the viscous slit came three times, as the oboe's `vs` / `visc` (12-04, 12-06), the bassoon's lumped
  `vs1` (12-07) and the shell's film (12-08). Each knew the one before.
- ~~**Contradiction:** CLAUDE.md, human/README.md's last section and the bassoon memory note still call the film
  "the untried sourced lever".~~ Corrected 2026-12-09 (it misled once more first: OPEN C4).
- **Left untried:**
  - Head loss and pressure recovery in the channel (deep-reed candidate (a)).
  - ~~A stable solver for the exaggerated film.~~ Answered without one (B-172): no lag at a physical viscosity; the magic one played (B-173): onset still inverse.
  - Slit turbulence as physics.
  - 3D side-edge flow.
  - A resolved flow coupled to the shell (tier 2, LBM on the GPU; warp-lang pending the user).

## 7. Reed volume and channel

| depth | rows |
|---|---|
| lumped | O-001 the first oboe's 0.264 cm³ lump at the staple (bands 7.3 dB vs Iowa mf: the best tone on the old measure) ↷; O-002 the channel ★; O-028 the lump is "today's darkener" ✘ for physical additions; O-063 the channel duct, reed volume ✘; **B-008 the Veq lump to Grothe's 1.9 cm³ ★ (default)**; B-009 Sr x2 ○; B-052 the retune: lump off, 59 / 60 whole |
| shell | B-164 the channel volume as the shell's tuning lever: none below ~1.65 cm³ (the shell's own pumping) ✘; the tube fit kept 1.74 cm³ |

- **A standing inconsistency:**
  - The Veq lump is the bassoon's default, and the crow supports it.
  - The two-rate reeds drop it, and the shell has "no lump left".
  - The seam's tuning is off because the lump and channel were fitted to today's reed. Every candidate is compared
    with a baseline carrying a lump the candidate does without.
- **Left untried:**
  - ~~Refitting the channel and lump to the shell.~~ Tried 2026-12-09 (B-164): the lump acts only above
    ~1.65 cm³ (the shell pumps 0.77-0.87 cm³ itself); the shell was tuned by the tube and the lips instead.
  - What the oboe's 0.264 cm³ lump stood for physically.

## 8. Breath, vocal tract, player loops

| depth | rows |
|---|---|
| lumped (oboe) | O-006 vibrato ★; O-007 / O-008 dynamics within a note; O-015 LipListener ~; O-034 t2 the breath swept ✘ (no recolour); O-039 the airway ✘; O-110 a breath governor holding Iowa's swing ✘; O-135 the airway again (overnight) ✘; O-142 D0 the breath alone ✔ (not the lever) |
| lumped (bassoon) | B-014 the breath ramps; B-034 the player's waver on the crow ★ ("much more natural", back pocket); B-035 / B-036 the pp regime ramp and hold (228 runs) ✘; B-039 the waver on the instrument ✘ for pp (it flips borderline regimes) |
| shell | B-103 H1 the hysteresis ✘; B-104 H2 the player as a closed loop ✘ (latency x growth 1-20 e-folds); B-105 growth rates; **B-106 a gentler regime at low breath on D3 and F3 (kept, unexplained)**; B-107 H3 lungs, glottis, tract ✘ |
| harmonic balance (linear) | **B-174 the threshold-order atlas, A1: Story's whole tract space (297 shapes x glottis 5 / 15 / 50 mm^2) on 20 notes: the note never goes first where it isn't bare (the margin moved <= 0.02 kPa); A1b a hand-of-God mouth resonance at f or 2 f, 1-50 MPa s m^-3: at 2 f worse, at f the note first only on D3 at >= 20 (bore-sized)** ✘ |

- **Repeats:** the airway twice on the oboe (12-04, 12-06), then the tract on the bassoon (H3). The hysteresis on
  today's reed, then on the seam (H1). H1 knew of the earlier.
- **A gap:** H2's low-breath D3 / F3 state foreshadows run 1's D3 find, and hb section 9 doesn't cite it.
- **Left untried:**
  - The waver folded in, on both reeds (the user's back pocket).
  - A measured human internal pp pressure. No source exists.
  - ~~A tract tuned against 2 f~~ (the user's brainstorm, 2026-12-09): answered by B-174 A1b, no.

## 9. Embouchure: force, place, overbite, two lips, the opening

| depth | rows |
|---|---|
| lumped (oboe) | O-005 the ff embouchure ★; O-009 one embouchure per note ★; O-020-O-025 the lip laws, **Option 1 per-note openings ★**, A#3 2.45 mm² ★; O-035-O-037 t3-t5 the opening, the only lever "of size" ✔; O-040 harmonicity gates playability; O-108 / O-109 the operating point; **O-141-O-151 the lip law (the dynamic as the reed's opening) ★**; X-101 both reeds lose the register at "the real reed's operating point" |
| search (oboe) | O-052 the players' mf exists by continuation ✔; O-053 settled ✔ (approved, on hold); O-057 moved with the tongue ★ (for a build); O-064 the settled regime has the edge on E4 ✔, A#3 12 dB short; O-072 / O-073 settle in phrases: robust states for 11 of 32 notes, the candidate uses 9 ○ ("not a bad oboe") |
| lumped (bassoon) | B-005 / B-006 Grothe's mean lips; **B-007 paired lips ★**; B-017 the embouchure at the playing dp ✘; B-040 nearly shut ✘; B-045 the plain reed's map; B-055 the wall's per-note table (magic); B-057 Grothe's lipped curves |
| shell | B-063 V3 both blades under the lip ✔; B-070 lip place 7 / 12 mm, two lips, the seal; B-072 inverse at every embouchure ✘; **B-111 (= B-075) the overbite ✘; B-112 the corners ✘**; B-118 / B-121 / B-123 / B-124 lips per note, place, unequal (unequal forces shape the 2 kHz resonance: a tone lever, not the onset); **B-202 the lip's force as the top's control: the bare reed's 4-8 kHz excess falls 4-13 dB from Grothe's ff forces to 3-4.7 N ✔; B-203 the damped lip's place: +16 -> 0 dB on E2 from 6 to 1.5 mm behind the tip ✔** |
| search (bassoon) | **B-128 run 1: a human pp level on D3 and G2 (on the > 1 kHz measure only)**; B-136 / B-137 runs 3-4 0 / 34; B-142 / B-145 the reed walk's `x_lip_mm` |

- **Under the damped lip (2026-12-11, B-206 to B-214):** the lip's force is no longer a pitch trim (B-207: a
  little firmer than a flat note is the octave on A#1-C#2 and the reed held shut on C#3-E3), so the tube
  carries the pitch (B-209, B-213, B-214). The force and the breath together set the dynamic: a looser lip
  with more breath is the loud note (B-211), and the pad's place and damping are one dial for its tone
  (B-212). The breath has a ceiling one step above the loud note (the reed blown shut).
- **The embouchure law under the damped lip (2026-12-11, B-218, B-219; three draws a point, unheard):** on
  the refitted tube every note B♭1-C#4 has a line in (lip force, breath) that stays within 15 c from soft to
  loud, and one law fits all 28: breath kPa = 8.4 - 5.8 x (lip force / the note's pp force), rms 0.7 kPa.
  The lip sets the level (-1.4 to -1.8 dB per +0.1 of the share), the breath barely; from C3 up both move
  the pitch ~46 c per 0.1 and ~48 c per kPa, so they must move together. The line's range is a median
  10.4 dB (4.8-17.7; TinySOL 17.3): its soft end is a pp by level and bands, its loud end 4-8 dB dark of an
  ff. **The lip's place is the third dial** (B-219): the pad 1.5-3 mm further back is 20-50 c sharper,
  2-5 dB louder and as bright as an ff, and 8 of 14 low notes gain a louder in-tune note (the low half's
  median 10.0 -> 13.9 dB); the further back the less steady (the octave competes). This is the oboe's lip
  law's counterpart: there the opening pinched at constant breath, here force, breath and place together.
- **The place as a dial, and the embouchure moving inside a note (2026-12-11 / 12, B-221 to B-223; unheard):**
  with the pad's front edge at 3 to 7.5 mm on every note (three draws a point) the loud end is a median
  5.4 dB louder in tune, 28 of 28, and its bands are an ff's (ours minus TinySOL's ff at 1-1.4 / 1.4-2 /
  2-4 / 4-8 kHz: -6.3 / -4.4 / -8.2 / -6.5 -> -1.5 / +2.4 / +3.9 / +3.2 dB); **the range soft to loud is a
  median 15.8 dB (8.3-21.2; TinySOL 17.3)**. Each step back is ~6-11 c sharper at the same lip and breath,
  which lets a looser lip and stronger breath play in tune (the loud ends: a median 0.40 of the pp force,
  6.1 kPa, 16 of 28 at 7.5 mm, the grid's end). Steadiness costs 7-17 points of the in-tune share.
  **A straight line in (lip force, breath) is not playable** (9 soft ends under threshold): the path is
  through the map's own points. On it a swell inside one note holds the note, returns the way it went (up
  against down 1 c) and ranges a median 10.0 dB; with the place moved inside the note 15.7 dB. A breath
  correction from the pitch heard (a player's ear) brings C3 up within a few cents; the low notes' lever
  is the lip, untried. **At the loose far end the state is path-dependent on G3, G#3 (F#3 at one place):**
  slid there the note is 30-90 c flat and softer than the note tongued there, which the map's tongued
  points cannot see. Slurred phrases land every note on its pitch.
- **A player on the practised paths, and its fluctuations (2026-12-12, B-225 to B-237; unheard):** the
  loud end's corner was the straight line's (along a chain of the middle places' in-tune points G3 and
  G#3 land in 3 of 3 draws, B-227); a swell is the same in every draw once started (B-226). **The
  practised path per note** (a table over the dynamic; the pitch corrected on the breath from C3 up and
  **on the pad's place below, the low notes' lever inside a note**): 26 of 28 notes within 15 c at every
  dynamic, a median 15.5 dB (B-228). G3 holds two branches at the middle places (36-46 c sharp on the way
  down). **The budget by ramps** (B-232): from C3 up 96 / 49 / 26 c per kPa and 96 / 75 / 63 c per N at
  soft / medium / loud, a third of the way to losing the note 3.8-5.4 % of the breath or 0.09-0.14 N;
  below C3 13-31 c per unit and three times the room; the pitch more sensitive than the level by 2-4 x
  the players' ratio. **The dials at 4 Hz** (B-233): from C3 up static; below C3 the pitch answers 1.4-1.9
  x more (per note 0.4-5.9 x: B-235); the level lags and is gone at 14 Hz; more breath is sharper and
  louder, a tighter lip sharper and softer. **The lip carries the vibrato** in the model (the breath
  gives a third of the players' level swing, the place has no room). **Along the path the level moves
  and the pitch does not** (the dynamic's wander, B-236). With draws no note is lost to the vibrato or
  the random part where the plain note holds (82 of 84 cells, B-235).
- **A blind spot found 2026-12-11 (B-202):** every ff in the top's hunt (B-186 to B-194) was played at Grothe's
  artificial-mouth lip forces, 0.17-0.58 N on C2 / E2. Compare tops only at like embouchures and levels.
- **Repeats:** the lip place came a sixth time in B-203, as the place of the lip's *damping* (the static lip not
  moved), the first with a large effect. Before it the lip place came at least five times on the bassoon: the deep reed 7 / 12 mm, hb section 6
  (7 / 10.75 / 14), `lip_loss` at 7 mm, run 5, the reed walk. BASSOON_PLAN's decision 13(a) still says "not run".
- **A gap:** the oboe's dynamics were cracked by the embouchure (the lip law: pinch the opening at constant
  breath). The bassoon's practising player searches the same lever, but no bassoon doc cites the oboe's lip law as
  a model or a warning. The lip law's pp is "darker than Iowa's on most notes".
- **Left untried:**
  - Decision 13(a), Grothe's lips' places on the lumped reed.
  - Option 1's opened oboe notes revisited. They are the notes that resist darkening (A#3 is the deepest fold,
    zeta_eff 3.2).
  - The oboe's low notes by continuation, rather than by attacks from silence.

## 10. Magic forces: wall, cushion, forced opening, the hand of God

| depth | rows |
|---|---|
| oboe | O-059 the parametric pulse and swapped edge ✔ (by ear); O-062 an area low-pass ("fall 0.29, top -31, h1 intact"); O-065; O-102 / O-103 R1 depth limiter, scaled motion ✋; **O-105 / O-107 the hand of God L1 / L3** ✔ (self-consistent, ESTABLISHED F); O-111 the reference ramped over 0-50 ms; O-123 / O-124 the inversion over the range ("own" openings usable as held notes); **O-145 the user's cushion `sc:` (an outward force) ✘: "the onset stays hard ... C4, A4, C5, E5 stop speaking"** |
| bassoon | **B-019 / B-020 the hand of God: TinySOL's implied pp motion gives pp -13.7 dB re ff, "+2.7 / +9.1 / +19.7" at 1 / 2 / 4 kHz vs TinySOL pp**; heard "a synthetic quality that no real reed could make"; **B-054 the cushion (wall, brake, floor) ★ as a target ("pretty close in tone")**; B-055 the wall behaving (20 / 20 pp whole) ★ as a target ("in the ballpark"); B-056 the inverse (the force the real pp needs); B-127 the magic lag on the shell ✘ |

- **Repeats:** the bassoon's magic cushion (12-07) repeats the oboe's `sc:` cushion of 12-06 without citing it. On
  the oboe it didn't soften the onset; on the bassoon, with a tighter embouchure and a per-note table, it was the
  closest tone heard.
- **A difference between the two hands of God:**
  - The oboe's was scored on the 4-16 kHz top (L3: B3 +10.0, F4 +6.9 dB brighter than Iowa) and, on A#3-E4, the
    1-2 kHz share. Its 2-4 kHz residue was never reported.
  - The bassoon's 'ratio' left +9.1 at 2 kHz and +19.7 at 4 kHz, but the 4 kHz is inherited from main's ff
    ("says nothing about pp") and above 2 kHz TinySOL pp is half noise.
  - So neither result separates the source from the path above 1.4 kHz.
- **Left untried:**
  - The wall on the oboe ("Not tried", REED_LAB_SUMMARY decision 5).
  - The oboe's hand of God with the corrected (viscous, never-shut) opening.
  - A hand of God that forces the players' *mouthpiece* spectrum through the passive path alone, to split source
    from path ([OPEN.md](OPEN.md) A1).

## 11. The passive path: bore, holes, chimneys, wall loss, radiation, directivity, room

| depth | rows |
|---|---|
| onset bisected (shell on tube) | **B-178 the breath split to ~10 Pa with a gentle start: the deep reed's onset is direct on C3 t0 / t25 (the octave -10 / -7 dB re the note; a swing from 0.11, never shut) and a jump from -4 dB up (t50, t75, a designed bocal, main; E2 t25 / t50 / main), 120-750 Pa of hysteresis; B-175's "still jumps" was the grid and the tongue** ✔ (as a fact; no bassoon gets there) |
| geometry (linear, then shell on tube) | **B-179 holes x 0.5-2 (+-0.5 dB), a local bump anywhere (<= 0.6 dB), a designed bocal (octave -3 dB, still jumps), the boot's bend (<= 0.4 dB): no geometry nears -7 dB; a measured bassoon's octave peak is +6.3 dB (Grothe Fig. 2.14; the "Strasser 4-5 dB" was an oboe's)** ✘ |
| players' pitch (recordings) | B-180 pp - ff pitch: TinySOL / RWC / Philharmonia within +-1 c median, Iowa +12 c everywhere; no detour around the octave ✔ |
| absorber (HB, shell on tube) | **B-177 a hand-of-God absorber at the reed: a passive bank at 2-6 f1 puts the note first on all 20 notes (the Butterworth's Re < 0 makes it worse: absorbers must be positive-real); played, the note holds (30 / 60 whole vs 26) and starts 4-13 dB quieter, but still jumps, the range 2-7 dB, flat 30-130 c, and the 0.5-1 kHz mids 6-17 dB under TinySOL's with the top still 15-30 dB bright: the peaks that order the onset are the ones that make the mids** ✘ |
| governor (shell on tube) | **B-176 the openings' v\|v\| loss made strong (holes x 10-100, bell C_nl 7-70): on main quieter but the twelfth / octave and no ff; on note-first tubes the onset still jumps** ✘ |
| test tubes (shell on tube) | **B-175 tubes cut to the note, a cylinder to the bassoon's bore (the 2nd peak -10 to +5 dB re the 1st): the note's peak leading shrinks the first swing (C3 1.22 -> 0.56 pm) and takes the slam out of the threshold, C3 t25 grows +15 dB above 1 kHz pp -> ff as a human's; but the onset still jumps (condition 3 is the deep reed's own)** ~ |
| oboe | O-011 / X-002 the holes' viscous loss ★; O-029-O-031 radiation: the path is linear and right as physics (self-consistent); Iowa through it asks for a source 5-15 dB darker > 2.5 kHz ✘ (radiation not the darkener); O-038 directivity, losses ✘; O-049 the room explains ~3-5 dB; O-055 Fig. 7 the tube vs YOB-441 (peaks 1.5-2.6 kHz 5-9 dB over) ~; O-074 the EQ (the gap is the source) ✔; O-075-O-078 low body: **Bb3 right to 1.9 kHz ✔**, Plitnik & Strong ~, loss is not the darkener ✘; **O-133 open holes +7 dB at 2-3 kHz ✔ (measured, never fixed)**; O-134 the upper peaks lowered in the loop ✘; O-140 the radiation transfer ~ (no reference); O-150 the half-hole 0.5 mm ★; O-154 Almeida 2004 has no spectra; O-183 the holes and its own bell as two room sources at order 2: r with TU Berlin 0.17-0.21 -> 0.38-0.44 at 2.5-8 kHz (ceiling 0.48-0.52), the spread 4-9 dB short (the player's body) ✔ |
| sphere (human, recordings) | B-190 a human bassoon's sound power (TU Berlin, 32 capsules, anechoic) is as dark as its front capsules (1-3 dB) and the studio sets: directivity is not the missing edge; ours +5..+12 dB over it at 1.4-2 kHz, +7..+17 above ✔; B-191 today's seal the same at ff; vs TinySOL matched below 4 kHz on C2 only, one slope from ~1.4 kHz, +10..+42 above 4 kHz ✔ |
| bassoon | B-010 the resonant closed chimneys ✋ ("no chim is better for sure"); B-012 the mf / ff excess: source or tube? ~; B-016 the wall loss fitted to Grothe ✔ (off: costs 10 whole notes; B-194 on today's reed: 1-2 dB off 4-8 kHz at ff, costs notes ✘ as the top's lever); B-025 "the brightness is made between the reed and the microphone" ↷; **B-026 the reed-to-room transfer ✔ Bb1 0.1-1.4 kHz, nothing above**; B-027 the impedance to 2.5 kHz ✔; B-028 / B-029 vs Fig. 5.17 and TinySOL; B-030 directivity ✔ (±3 dB); B-031 DAGA ✔ (one note); B-038 DGK's criterion ~; B-115 the higher resonances first (HB); B-132 the deep reed's ff vs the players; **B-135 the fizz split** ~; B-139 the full range's passive peaks; **B-150 the split on D3 / C2 / G3 ✔ (D3's excess in the path); B-151 the variants on the played spectra ✘; B-152 no reference above 1.5 kHz ~; B-153 the listener's place ✔; B-154 the players' edge above 1.4 kHz ✔; B-155 the variants played closed loop, 23 notes ✘ (chim -5.5 dB at 2-4 kHz only); B-156 the implied source ✔ (ours to 1.4 kHz, 8-11 dB darker above); B-158 Fig. 5.17 above 1.4 kHz ~ (no data); B-159 the holes' jet loss x 0 / x 2 ✘; B-160 the holes' size ~ (retunes); B-161 the source vs Ishibashi's measured one ✔ (not darker than ours above 1.4 kHz)** |

- **Repeats on the oboe:**
  - Extra wall loss x1.5 / x2, three times: 2026-11-29 ("they silence the low notes"), 12-04, and low_body
    12-05. The later tries don't cite the first.
  - The swept flow twice: 11-29, then 12-04.
- **The brightness was blamed on four places in turn on the bassoon** (pp lead 3 the corners -> corners/README the
  path -> reed_to_room the source / artificial mouth -> deep_reed "~8 dB dynamic-dependent" with the path as
  candidate (d)). The earlier conclusions were never amended.
- **The biggest gap in the record: nothing above 1.4 kHz on the bassoon's passive path has been split from the
  source**, yet the fizz lives at 1.4-4 kHz (worked 2026-12-09, B-150 to B-154: split inside the model, still
  unmeasured):
  - The ff's +16 dB at 4 kHz is "the known chimney region".
  - The closed chimneys cut our own Bb1 transfer by 9.2 dB at 2-4 kHz in the untracked
    `reed_to_room/*.npz`. That was read for this record, and is in no report.
  - The fizz split's mouthpiece bands (-30.0 / -34.1 dB at 1.4-2 / 2-4 kHz, re < 500 Hz) become -14.9 / -16.8
    radiated, while the players' radiated ff is -33.4..-28.0 / -41.0..-29.0.
  - See [OPEN.md](OPEN.md) A1.
- **Added 2026-12-08, late:** B-147 the lattice cutoff by Wolfe's formula, 330-530 Hz (not too high ✘);
  B-149 localized nonlinear losses (Szwarcberg et al. 2024), absent from our tube.
- **Added 2026-12-09 (the passive-path handoff):**
  - **B-150 the fizz split on D3 / C2 / G3 ✔:** D3's excess appears between the mouthpiece and the room.
  - **B-151 the four variants on the played spectra ✘** (the decision rule: none within 3 dB; nothing acts at
    1.4-2 kHz).
  - **B-152 no reference above ~1.5 kHz** ~.
  - **B-153 the listener ✔:** one abeam point on the unfolded line swings multi-opening notes by up to ±10 dB
    per band. In sound power the fizz is on every note.
  - **B-154 the players' edge ✔:** they fall 4-30 dB from 1-1.4 to 1.4-2 kHz; ours doesn't, at the mouthpiece
    either.
  - So the fizz has a common part (source-like, unproven) and a note-dependent part made in the path (D3).
- **Added 2026-12-09, overnight (closed loop, 23 notes; passive/README.md section 5):**
  - **B-155 the variants played ✘:** the reed doesn't answer them (mouthpiece < 0.5 dB); the chimneys -5.5 dB at
    2-4 kHz in sound power and nothing at 1.4-2 kHz; the wall nothing. The excess stays +8 / +11 dB (1.4-2 / 2-4
    kHz, base) or +8 / +6 (chim).
  - **B-156 the implied source ✔:** the players through our path need our mouthpiece to 1.4 kHz (within 1.4 dB)
    and 8-11 dB less above, on every note.
  - **B-158 ~:** Fig. 5.17's reed pressure ends at -24 dB by harmonic 4-5: no path data above 1.4 kHz.
  - **B-159 ✘:** the time-domain tube has the holes' jet loss already (`HOLE_LOSS` 1.0); x 2 lowers the ff 1.5-2.7
    dB and flattens 9-18 c, the top not darker.
  - **B-160 ~:** the provisional holes x 0.8 / x 1.25 retune the tube; unreadable open loop.
  - **B-161 ✔:** the one measured bassoon source above 1.4 kHz (Ishibashi & Idogawa 1985, an artificial mouth)
    is not darker than ours: E2's opening equal to 4 kHz, the pressure inside 4-6 dB darker at 1.4-2 kHz. So the
    missing edge is a human source unlike an artificial mouth's, or the path above 1.4 kHz.
- **Added 2026-12-11 (B-216, B-217, B-220; the damped lip played closed loop, three draws):**
  - **B-216 ✔ the closed chimneys of Petersen's six measured holes carry the played top.** B-214's loosened
    tube shortened holes 6 and 7's 31 mm chimneys to 17-18 mm; put back alone they return 4-8 kHz from
    -10.3 to -4.4 dB re TinySOL's ff (the tuned tube -3.4). The radii, the provisional holes, the bocal
    and the reed seat cost nothing there. (B-155: the chimneys act at 2-4 kHz in sound power; here they
    are the quarter-wave branches whose notch the fit moved up into 4-8 kHz.) The reed-seat lump is zero
    on the deep reed with the pad (the channel and the blades' pumping exceed it): not a lever.
  - **B-217 ✔ `lip-t2`**: refitted with those chimneys held, 17 of 20 in tune with the top kept.
  - **B-220 ✔ the bell's length** (`lip-u1`, -30 mm): A#1 in tune, no other note's pitch moved.
  - **B-224 ✔ the bell is not tone-neutral** (2026-12-12): at the same embouchures `lip-u1` has 1.4-2 kHz
    over `lip-t2` on 25 of 28 notes, a median +4.3 dB (the other bands' medians within 1 dB, single notes
    +-9 dB); one listener, not sound power. The bell's length and flare are an untried dial on the mids.
- **Left untried:**
  - **Localized nonlinear losses at the bell** (vortex shedding, p = rho C_nl v|v|; B-149, OPEN A9), and A9's
    onset question at the holes (the shallow branch at pp). The holes' loss at ff is done (B-159).
  - The holes' external interaction (Lefebvre, Scavone & Kergomard 2013): "the next probe if the user wants the
    upper peaks pursued".
  - Distributed oblique chimneys (bassoon decision 6(b), "cheap, never run").
  - The chimneys on the deep reed by ear (B-155 played them; `passive/listen/`, unheard).
  - The bands scored by the sound power instead of the one abeam point (B-153; `closed.json` keeps each note's
    power - abeam); a folded bassoon's opening positions.
  - The holes' sizes with B1 refit around them, then played (B-160 open loop is unreadable).
  - Refitting the oboe's tube into the harmonicity window. It was proposed four times (Fable R1, Options 1 / 1b,
    t7, edge option 2) and never done; the windows' bounds disagree (2.007-2.03, ≥ 2.009, < 2.02, 2.013), and the
    measured Strasser (2.05-2.10) lies outside all of them.
  - A reference for the oboe's radiation transfer (simultaneous mouthpiece + external spectra). The bassoon's
    equivalent exists in Grothe's hands (a bassoonist's mouthpiece + room pressure, 2019 / DAGA 2021; B-152).

## 12. Players and searches

| kind | rows |
|---|---|
| oboe tools and players | O-010 the phrase bench; O-014 sweeps; O-015 LipListener; O-016 the audit and the rescue ("Very cool", not a default); O-018 the audit recalibrated; O-023 the describer; O-056 / O-057 the emitter's early states |
| oboe searches | O-072 / O-073 settle; O-139 the 981-run census ✘ (no reed-side lever moves E4-A5's h1 while holding the register); O-155 = X-201 the listening player at the nearly-shut point ✘ |
| behavioural | O-122 the B0 spec; O-125 smooth rules ✋; O-126 the PLL reed; **O-127 K. 314 on the behavioural reed ✋ ("incredibly fake and synthesized")** |
| bassoon practising player | B-128 run 1 (2 / 8 sessions; D3 -16.8, G2 -17.3 dB re ff; passed on > 1 kHz only); B-129 the replay; B-130 run 2 and the ear's faults (6.7 Hz peak-bin f0 -> `comb_f0`); B-131 the ff refs re-measured; B-136 run 3 ✘; **B-137 run 4: 0 / 34**; B-138 run 5 stopped; B-144 the upper notes (running; 0 / 2 so far); B-146 the offline player (never run) |
| bassoon phrase player (the live reed) | B-228 the practised paths ★ (design: optimized); B-229 real bassoonists' vibrato and unsteadiness measured (`bassoon_wobble.py`); **B-230 twelve invented phrases x 3 draws: 104 notes, one off (D2)**; B-231 Bach10's chorale part, 36 of 36; B-234 the vibrato's and the random part's rules; **B-235 robustness with draws (82 of 84 cells; the low notes' vibrato practised by ear)**; B-236 the dynamic's wander (the user's idea); B-237 the listening set (awaiting the ear) |
| reed walk | B-141 smoke; B-142 walk1 (gen 1 only, biased: no ff ladder); B-145 walk2 ✘ (stopped at gen 4, plateau 28.2 vs today's 32.6; the check it gave: D3's ff fizz +11..+21 dB at 1.4-2 kHz over 13 reeds, C2 / G3 near the players: the fizz is note-specific, not the reed's build; **qualified by B-153:** partly the abeam listener's place, and in sound power the fizz is on every note) |

- **The main session's own assessment:** runs 3-4 and the reed walk are searches, not hypothesis tests, a sign
  the hypotheses ran out. The walk recombines dimensions that each failed alone (the loss, cane, lip damping, the
  lip place). The only new element is its score, the ff fizz.
- **Generosities to remember:**
  - "0 / 34" is two seeds per note, reused across runs 3-4.
  - Run 1's D3 damping (2 N s/m) lies below Gazengel's human range (5.8-29), and G2's sits at its top (29).
- **No ear verdict exists on any bassoon search result** (nor on the phrase player's: B-237).

## 13. Tuning and design

| instrument | rows |
|---|---|
| oboe | O-001-O-003 the designed oboe ★; O-019 / O-021 / O-040 / O-065 harmonicity; O-024 / O-025 Option 1 ★; O-148 the ff cell above mf ★; O-150 the half-hole ★ |
| bassoon | B-001 / B-002 the key map and bore fitted to Petersen ★ (46 c rms; A2, A#2, D3, D#3, F3 stuck); B-011 G2's flat pitch and 4 Hz beat ~; B-139 the full range (A3-E4 a semitone or more flat on the lumped reed); B-143 the shell's ff up the range; **B-163 to B-165 the tuning on the shell with chimneys (B♭1-C#4 27 / 28 pass, D4-D5 open) ★ (a switch, awaiting the ear)**; B-166 the moving chimneys ★; B-167 the slurs (whole, glides a player's, clicks +9 dB) ○ |

- **The tube refitted to the damped lip (2026-12-11; B-209, B-213, B-214, B-216, B-217, B-220):** the pitch
  follows the tube's peak, so the maker's loop converges in a round. `lip-r1` (inside the replica's bounds)
  12 of 20; `lip-s2` (the measured holes freed) 17 of 20 but dark at 4-8 kHz; **`lip-t2`** (the measured
  chimneys held, `--hold-chimneys measured`) 17 of 20 with the top; **`lip-u1`** (+ the bell 30 mm shorter,
  tier `bell`) A#1 too: on it 28 of 28 notes have an in-tune line over the dynamics (B-218). All design:
  optimized, check scripts only, unheard. Stuck: A2's peak 24 c short (in tune only on firm lips). The
  shorter bell also lifts 1.4-2 kHz a median 4 dB (B-224).
- **A tuning thread that touches the reed:** B1's stuck fingerings (A2, D3, D#3, F3) reappear as problem notes on
  every reed. Their second peak is 40-90 c flatter than Petersen's from A#2 up, which is blamed for the wall's
  octaves.

---

## Which ideas reached which depth

| family | magic | behav. | lumped | two-mode | two-rate | shell | HB | search |
|---|---|---|---|---|---|---|---|---|
| 1 lip damping / mass / tissue | | | oboe, bassoon | oboe, clarinet bar | bassoon | bassoon | bassoon | both |
| 2 the reed's loss | | | both | | | bassoon | | bassoon |
| 3 stiffness / cane / scrape | | | both | oboe | | bassoon | | bassoon |
| 4 lag / two-rate | bassoon (shell) | | oboe | | both | bassoon (V8) | bassoon | |
| 5 closing / contact / seam | oboe | | both | oboe | bassoon | bassoon | | |
| 6 flow law / film / leak | oboe | | both | | | bassoon | | |
| 7 volume / channel | | | both | | bassoon | (none: no lump on the shell) | | |
| 8 breath / tract / loops | | | both | | | bassoon | | |
| 9 embouchure | bassoon (wall table) | | both | | | bassoon | bassoon | both |
| 10 magic forces | both | oboe | | | | bassoon | | |
| 11 passive path | | | both | | | bassoon (ff) | bassoon | |

**The oboe has never had a shell (deep) reed.** Every oboe reed idea was tried lumped, two-mode or as magic. The
bassoon's deep shell exists, but its seam geometry is unsourced, and it plays only through scripts.
