# The reference audio analysed, reverse-engineered (2026-12-05)

From `docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md`. **Nothing in the model changed**: every
render is as before. This is measurements, probes and options.

## In short

1. **Loud notes lose their energy 2-3x faster in their first half second than the model's, and
   soft notes don't.** Three harps, an anechoic chamber and two rooms agree. At p the model's
   decays in the upper, upper-middle and middle registers sit on the real ones within ~1-3 dB
   over the first second. The model is linear: its p and f curves are identical.
   - **The cause found: the air's drag on a string at large amplitude is quadratic**, not the
     linear (Stokes) law the model uses. A cheap probe, one string's modes with the drag
     -1/2 rho C_D d |v| v from the finger's release (C_D 1.2-2, a cylinder's, not fitted),
     reproduces TU Berlin's ff decay of strings 17 and 25 within ~1-3 dB, most of string 10's,
     and changes p by under 2 dB. It is the first deeper-simulation candidate.
2. **The pitch glide is real and the model has none.** Real f / ff notes start +4 to +9 cents
   sharp in the middle, +12 to +15 in the bass, ~0 at p. The model's linear modes hold their
   frequencies (its axial force gives phantoms, not a glide). The tension-modulation estimate
   from the finger's release gives the right size in the middle and bass (+2 to +25 c), and too
   much in the treble (+14 to +28 c against +1 to +4): the model's treble at f vibrates very
   hard (string 3: 18.6 m/s), worth a check.
3. **The model is too bright at the onset in the upper-middle and middle:** partials 4-8 are
   10-15 dB too strong against every reference (upper-middle partial 4: -10.7 dB re partial 1
   against -26 to -35). This confirms the shell README's A3 finding over whole registers. The
   low middle has the opposite fault (point 6); the wound strings' balance agrees within ~5 dB.
   - **The plucking position is part of it:** in the middle register the references' even
     partials (4, 6, 8) sit below their odd neighbours, a comb at beta 0.41-0.48 of the length
     (TU 0.41, RWC 0.47-0.48, VCSL 0.48). The model plucks at Chadefaux's 0.385, which has no
     such pattern.
   - **No body free value reaches it** inside physical ranges with T1 / A0 kept (the authority
     table): the brightness is the pluck's (position, release), not the body's.
4. **The rooms are not the difference.** RWC's room (a Horngacher) and TU Berlin's anechoic
   Horngacher agree on the onset balance within +-6 dB per band below 4 kHz, with no tilt, and
   RWC's fastest decays per band equal TU's: that room's T60 is under ~1.0 s at 1 kHz and ~0.3 s
   at 4 kHz, so its decays are the harp's. The room engine would add reverberation, not settle
   any of the above.
5. **A correction to the last session's loader:** `harp_attacks.tu_berlin` averaged the 32
   microphones' pressures, which cancels high partials (A3 ff partial 3: -30 dB averaged against
   -16 dB on one microphone). Its centroid barely moved (234 against 245 Hz), so the shell
   README's "the model's A3 is brighter" stands. The atlas reads microphone 2 (on the board's
   normal) and the 32-microphone energy average. (That README's "A3, string 25" also compared
   TU's A3, 220 Hz, with string 25, which sounds A#3, 232 Hz.)
6. **The low middle (strings 28-33, A2-F3) has two faults of the model's body and coupling:**
   - Its partial 1, sitting on T1 / A0, radiates ~15 dB too strongly (same strings against TU
     Berlin): too much fundamental, too little 2-3.
   - From 1 s it decays at ~0.8 /s where the real harps do 0.16-0.33 /s. This matches Le Carrou's
     slow polarization (0.15 /s, string 31, all strings free; the model's is 0.64).
   - The wound strings agree on decay and balance.

![decays](decays_by_register.png)

![balance](balance_by_register.png)

![drag probe](drag_probe.png)

## What was downloaded

TU Berlin's whole anechoic harp (Weinzierl et al. 2017, v2 WAV, 3.46 GB; the user allowed it):
`cache/sources/harp/references/tu_berlin_2017/v2_audio/1_Recordings/` in the main checkout. 78
notes B0-F#7 at ff and 78 at pp (+ a scale each), 32 microphones at 2.1 m, Pa, 44.1 kHz, a
Horngacher (2005) at A 443. Licence CC BY-NC-SA 4.0 per its documentation (the repository page
says "In Copyright"): research use; nothing from it is published. Notes are cut at a marked
offset (4-5 s; the bass's decays are short). Its pp notes are near the chamber's floor (A3 pp:
43 dB under ff; a 50-100 Hz rumble), so pp's upper partials and late decays are excluded.

## The analyser (`tutti/strings/harp/analysis.py`) and its accuracy

One note in, every feature out, the same code for the references and the model. Partials found
in turn on the stiff string's law; each partial's envelope by a frequency-domain heterodyne (band
min(f1 / 2, max(50 Hz, 1 % f_n)): a 17-cent glide stays inside); many microphones averaged in
energy. Per partial: onset level (0-50 ms), the decay line's level at the onset, levels in six
time slices, the decay rate, the early (first 0.3 s) and late (from 1 s) rates, a double decay
(two exponentials summed in power), beats, the glide; per note: the attack's HF share and
centroid, third octaves, the plucking position from the onset comb. The onset is anchored on the
partials' energy (a pp click or rumble cannot set it).

Checked on synthetic notes (`scripts/strings/harp_analysis_validate.py`, `validation.json`;
`tests/strings/test_harp_analysis.py`, 4 tests, ~20 s): 7 registers (B0 wound to B6 nylon), each
dry and through synthetic rooms (direct + early reflections + a noise tail, T60 0.3 / 0.6 / 1 s),
with a beat, a double decay and an 8-cent glide built in.

| feature | dry | through a room (T60 0.3-1 s) |
|---|---|---|
| partials found | 133 / 133 | 133 / 133 |
| f1 | <= 0.31 cents | <= 0.43 cents |
| B (wound) | within 5 % | within 5 % |
| decay rate | p90 0.4 % | p90 2-5 % |
| the decay line's level at onset | p90 0.1 dB | +5.6 dB median, p90 11 dB (the room's energy and ripple) |
| onset level (0-50 ms) | -1.5 dB median (the band's rise), scatter 3 dB | scatter 7-9 dB per partial |
| plucking position | <= 0.001 | <= 0.006 |
| beat rate / depth | 0.005 Hz / 6.9 dB (7.4 true) | the same |
| glide (partials 2-4) | 4.88 c (4.8 true, read at 30-130 ms) | 5.0-5.1 c |
| double decay | found when its bend falls inside the fit | the same |

So decays, pitch, glide, beats and the plucking position are room-robust; onset levels are not
(+-5-10 dB per partial in a room), so they are compared pooled over registers or bands, and
absolute levels only against TU Berlin.

## The atlas (`atlas/*.json`, every note's features)

| source | notes | what |
|---|---|---|
| `tub_front` | 156 | TU Berlin ff / pp, microphone 2 |
| `tub_all` | 156 | TU Berlin, 32 microphones in energy |
| `rwc` | 141 | RWC 192 (a Horngacher, a room), P / M / F, the 47 strings in flat tuning |
| `vcsl` | 40 | VCSL concert harp (a room), mf / f |
| `model` | 141 | the model, p / mf / f, every string, Pa at the listening microphone |

Registers: top 00-6 (nylon), upper 7-13, upper-middle 14-20, middle 21-27, low middle 28-33
(gut), wound 34-45.

### How the notes develop: partial 1 (dB re its 0-50 ms level; `decays_by_register.png`)

Medians over each register's notes. In each cell: TU Berlin / RWC → the model. "-" means fewer
than two notes, or the record had ended.

At f / ff (TU ff / RWC F → model f):

| register | 50-200 ms | 0.2-0.5 s | 0.5-1 s | 1-2 s | 2-4 s |
|---|---|---|---|---|---|
| top (nylon) | -9 / -6 → -3 | -22 / -20 → -12 | -41 / -41 → -27 | -56 / - → -49 | - |
| upper | -7 / -3 → -1 | -19 / -13 → -5 | -31 / -24 → -14 | -45 / -34 → -26 | -57 / - → -38 |
| upper-middle | -4 / -2 → -1 | -13 / -12 → -5 | -20 / -17 → -10 | -30 / -26 → -18 | -38 / - → -31 |
| middle | -3 / -3 → -1 | -9 / -10 → -4 | -16 / -16 → -8 | -18 / -22 → -13 | -26 / - → -25 |
| low middle | -3 / -1 → -1 | -7 / -6 → -4 | -10 / -11 → -6 | -15 / -15 → -11 | -18 / - → -21 |
| wound | +1 / +2 → +1 | -1 / +1 → 0 | -2 / -1 → 0 | -3 / -3 → -1 | -5 / - → -2 |

At p / pp (TU pp / RWC P → model p):

| register | 50-200 ms | 0.2-0.5 s | 0.5-1 s | 1-2 s | 2-4 s |
|---|---|---|---|---|---|
| top (nylon) | -4 / -3 → -3 | -14 / -19 → -12 | -33 / -32 → -27 | - / - → -49 | - |
| upper | -4 / 0 → -1 | -10 / -6 → -5 | -22 / -14 → -14 | -27 / -28 → -27 | - / - → -38 |
| upper-middle | -1 / 0 → -1 | -4 / -4 → -5 | -8 / -9 → -10 | -19 / -16 → -18 | - / - → -31 |
| middle | -1 / -1 → -1 | -4 / -5 → -4 | -10 / -10 → -8 | -14 / -19 → -13 | -14 / -22 → -25 |
| low middle | 0 / +1 → -1 | 0 / -1 → -4 | -1 / -3 → -6 | -5 / -7 → -11 | -7 / -11 → -21 |
| wound | - / +2 → +1 | - / +2 → 0 | - / 0 → 0 | - / 0 → -1 | - / +1 → -2 |

- The real decay at f is two-stage: a fast fall of 10-20 dB in the first 0.3-0.5 s, then slower.
  The model's falls at one rate, then meets a plateau of sympathetic modes 35-45 dB down.
- At p the model is on the real curves in the upper three registers below the top. The top
  (nylon) decays faster than the model's even at p.
- The real early rate rises with dynamic in both Horngachers (middle: 2.1-2.4 /s at pp / P,
  4.2 /s at ff / F); the late rate does not (RWC P against M / F: the same). The model's rates
  are the same at every dynamic.
- **The low middle decays too fast late, at p too.** From 1 s on, the model's partial 1 falls at
  ~0.8 /s; TU pp falls at ~0.16 /s and RWC P at ~0.33 /s (the 1-2 s and 2-4 s slices). The
  model's 2-4 s level is 10-14 dB under the references'. At string 31, Le Carrou 2009 Table II
  measured 0.68 and 0.15 /s for the two polarizations with all strings free. The model's coupled
  modes give 0.77 and 0.64. So the real late sound follows the slow polarization, and the
  model's has no slow polarization. With the other strings damped Le Carrou measured 0.57 / 0.54,
  which the model's string loss matches (the depth pass). The gap is therefore in how the
  polarizations couple (the depth pass's call 3, the polarization's pin), not in the string's
  own loss.
- The wound strings hardly decay over 4 s in any reference (partial 1: -3 to -5 dB at 2-4 s).
  The model agrees (0 to -2 dB).

### The harmonic balance at the onset (partials 2-8 re 1; `balance_by_register.png`)

| register | partial | real (TU ff / RWC F / VCSL f) | model f |
|---|---|---|---|
| top | 2 | -8.0 / -5.0 / -9.4 | +0.1 |
| upper | 2 | -17.9 / -14.6 / -5.8 | -2.9 |
| upper-middle | 4, 7 | -31, -39 / -26, -37 / -35, -32 | -10.7, -15.9 |
| middle | 4, 6, 8 | -31.5, -41.7, -38.3 / -36.8, -36.6, -38.7 / -19.5, -24.2, -27.7 | -17.3, -15.2, -41.9 |
| middle | 3, 5, 7 | -18.6, -30.2, -34.5 / -17.9, -24.1, -29.4 | -20.8, -21.7, -21.5 |
| low middle | 2, 3 | +11.1, +6.3 / +10.9, +0.3 / +1.6, -2.7 | -9.7, -16.7 |
| low middle | 4-8 | -7 to -11 / -4 to -13 / -6 to -26 | -17 to -40 |
| wound | 2-8 | +9 to +22 / +5 to +27 / +8 to +22 | +14 to +27 |

- The model gets brighter from p to f much more than the real harp does (top partial 2: -9.6 at
  p, +0.1 at f; real: -6 to 0 at pp / P, -5 to -9 at ff / F, slightly darker loud).
- In the low middle and the bass the real partials 2-5 stand 6-22 dB over partial 1 (partial 1
  sits below T1 / A0 and radiates weakly).
- **The low middle (strings 28-33, A2-F3, partial 1 at 110-175 Hz) is the opposite of the
  middle: there the model's partial 1 is too strong.** Same strings, absolute levels, model f
  minus TU ff, median per partial:

  | register | partial 1 | partials 2-8 |
  |---|---|---|
  | middle | -12.6 | -13 to +15 |
  | low middle | **+5.5** | -2 to -22 |
  | wound | -23.6 | -9 to -28 |

  The model's partial 1 there stands ~15 dB over where its neighbours put it. These
  fundamentals sit on the body's T1 / A0 (measured 152 / 168 Hz). The pooled third octaves
  agree: model minus TU is -1 dB at 160 Hz against -8 at 125 Hz and -33 at 200 Hz. So the model's
  air and plate resonances radiate the low middle's fundamentals too strongly. This is the body
  (HP2); the pluck can't do it.

### Beats and glide (`atlas`, partials 1-3)

| register | beat rate real f (TU / RWC / VCSL) | model | glide real f (c) | model |
|---|---|---|---|---|
| top | 3.9 / 3.7 / 4.3 Hz | 6.8 | +1.6 / +2.0 / -1.4 | -0.1 |
| upper | 3.7 / 2.3 / 1.6 | 2.5 | +0.7 / +4.1 / +3.4 | -0.1 |
| upper-middle | 1.9 / 2.1 / 1.1 | 2.0 | +4.2 / +4.9 / +2.7 | -0.3 |
| middle | 1.2 / 1.0 / 1.2 | 0.6 | +6.3 / +8.6 / +4.7 | +0.1 |
| low middle | 0.8 / 0.9 / 0.4 | 0.6 | +9.5 / +9.2 / +7.3 | +0.3 |
| wound | 0.5 / 0.8 / 0.5 | 0.4 | +14.7 / +11.7 / +5.4 | +0.1 |

At pp / P every register's glide is 0 +- 1 c. Beat depths are 2-6 dB in both.

## The room, assessed

- **RWC (room) against TU Berlin (anechoic), both Horngachers**, the onset balance re partial 1
  in third-octave bands of the partial's frequency (`spectra.json`, "rel1"): within +-6 dB from
  100 Hz to 4 kHz, mean near 0, no tilt. Above 5 kHz too few points.
- **The room's decay bound:** a room cannot decay faster than its T60, and RWC's fastest early
  decays (p90 per band) equal TU's: 4-8 /s at 0.5-1 kHz, 10-15 /s at 1.3-2.5 kHz, 20-34 /s
  at 4-10 kHz. So RWC's room's T60 is under ~1.0 s at 1 kHz, 0.6 s at 2 kHz, 0.3 s at 4 kHz.
- **RWC's note ends are not the room's tails:** its gate cuts the notes while they ring (bass
  -25 dB, treble -35 to -50 dB), without a hand's mute first.
- **Direction:** TU's microphone on the board's normal has 5-8 dB less at 2-3 kHz and ~20 dB less
  at 4 kHz than the 32-microphone average: the harp's highs leave sideways. The model's microphone
  is on the normal too, so like is compared with like; a room (or a listener off-axis) hears more
  top.
- **What the room engine would settle:** nothing found here. It would add the reverberation the
  room recordings carry (the "richness" heard in them), on top of a harp that already differs as
  above.

## Reverse-engineered

| quantity | from | result |
|---|---|---|
| the amplitude-dependent loss | f against p early decays, 3 harps | 2-3x the linear rate in the first 0.5 s at f; ~1x at p; the drag probe (C_D 1.2-2) reproduces it |
| the linear losses | p decays against the model's | within ~1-3 dB over 1 s in the upper, upper-middle, middle; the top faster than the model's |
| the sympathetic tail | 2-4 s levels | real p / pp: -14 to -22 dB at 2-4 s (middle); model -25 |
| the low middle's late loss | 1-4 s slices at p | real 0.16-0.33 /s, model ~0.8 /s; Le Carrou's slow polarization 0.15 /s (model 0.64) |
| the low middle's fundamental | same strings, model minus TU | partial 1 ~15 dB over its neighbours, at T1 / A0 |
| the plucking position | onset comb | middle 0.41-0.48 (model 0.385, Chadefaux 2012 Fig. 7) |
| the glide | partials' frequency, 30-130 ms against late | f: +4-9 c middle, +12-15 c bass; p: 0 |
| tension modulation's size | the finger's release, EA / 8T sum (n pi a / L)^2 | +2-5 c middle, +10-25 c bass (fits); +14-28 c treble (real +1-4) |
| the string's own loss law | late rates against the per-item table | **not separable from these data**: the rendered model's own late decay is 0.44-0.62x its table's (sympathetic coupling), so a fit against the table misleads (a first fit gave gut air x0.64, wound x2.1: discarded) |

Le Carrou 2009 Table II (this Camac, string 31) gives the polarizations 0.68 and 0.15 /s with all
strings free, 0.57 / 0.54 with the others damped; the model gives 0.77 / 0.64. Which of these is
the string's own loss depends on how the coupled modes split, so the gut's air law (the release
pass's call 2) is not decided here.

## The authority table (`authority.json`; each value at its ladder's ends, no render)

| value (range) | T1 / A0 (Hz; measured 152.2 / 168.5) | in-plane body loss (x replica), registers top ... wound | partials 4-8 re 1, body part (dB) |
|---|---|---|---|
| replica | 148.6 / 172.0 | 1 | |
| thickness 0.6 / 1.5 | 105 / 162; 160 / 252 | 0.6-1.7; 0.5-1.9 | -3 to +5; -8 to +17 |
| taper 2 / 5 | ~unchanged | 0.9-1.1; 0.9-1.35 | <= 2.5 |
| cross-grain 0.5 / 2 | ~unchanged | 0.95-1.0; 0.9-1.2 | <= 4 |
| rib 0.25 / 2 | 137 / 168; 155 / 179 | 1.1-1.7; 0.7-1.4 | -11 to +7; -9.5 to +8 |
| loss scale 0.5 / 3 | unchanged | 0.95; 1.1-1.2 | <= 1.6 |
| holes 0.5 / 1.5 | 134 / 165; 154 / 181 | 0.9-1.1; 1.0-1.2 | -7 to +3 |
| extra loss 0 / 0.03 | unchanged | 0.4-0.9; 0.9-1.0 | -4 to +5 |

- No body value moves the in-plane body loss by more than ~2x, and the loud-note early decay is
  not a body matter anyway (it is amplitude-dependent).
- The balance's 10-15 dB excess on partials 4-8 in the upper-middle / middle is out of the
  body's reach without moving T1 / A0 off their measured values (thickness 1.5 puts A0 at 252
  Hz).
- The low middle's strong partial 1 is within partial reach. Rib stiffness x2 lowers partial 1
  ~8 dB against partials 4-8 there, with T1 on its measured value (155 Hz) and A0 6 % high
  (179 Hz). It also darkens the upper and upper-middle (-9.5, -4.8 dB) and brightens the top
  (+8 dB). The holes x1.5 give +3.5 dB. These are cheap model readings (the coupled harp's
  partials, no render). They mark an HP2 option to listen to, not a fit.

## A deeper simulation? What no physical value reaches

| what | feature that shows it | cheap probe | cost | expected effect |
|---|---|---|---|---|
| **1. The air's quadratic drag** (amplitude-dependent loss) | f early decays 2-3x the p ones, 3 harps; the model's f = p | `harp_drag_probe.py`: C_D 1.2-2 reproduces strings 17 / 25 within 1-3 dB, string 10 mostly | the plucked string integrated nonlinearly for its loud first ~1 s (as the finger window already takes it out and puts it back), then handed to the linear coupled harp; Python ~5-10 s a note, Rust later | loud notes fall as the real ones; brightness at f drops a little (the high partials lose more); p unchanged |
| **2. Tension modulation on the pitch** | the glide, +4-15 c at f, 0 at p; the model 0 | `harp_glide_probe.py`: the right size in the middle and bass | the same nonlinear window (the stretch's tension raises the modes' frequencies while loud) | the glide; together with 1, the loud note's "bloom"; check the treble's f amplitude first |
| 3. The plucking position | the middle's even/odd comb at beta 0.41-0.48 | the comb itself (analytic) | a config value (Chadefaux's points) | darker middle at the onset (partials 4, 6, 8 down) |
| 4. The pluck's release in the upper-middle / middle | partials 5-8 still 5-15 dB too strong after 3 | re-run the release pass's fit (B5 / E5 only) on these registers | a fit, renders | darker onset |
| 5. The body's mid band (HP2's diagnosis) | the sympathetic tail 6-14 dB low; the top too slow at p | the authority table: no free value gives more than 2x | HP2's options B / D (statistical box modes; the Camac's cedar) | a higher tail, a faster top |
| 5b. T1 / A0's radiation of the low middle's fundamentals | partial 1 ~15 dB strong on strings 28-33 | the authority table: ribs x2 give ~8 dB | a ladder render of ribs / holes, by ear; or HP2's B / D | less fundamental, more 2-3 in A2-F3 |
| 5c. The polarizations' coupling (the depth pass's call 3, the pin) | the low middle's late loss ~0.8 /s against 0.16-0.33 /s; Le Carrou's slow polarization 0.15 /s against the model's 0.64 | the coupled harp's s_items for string 31 under the pin's options (no render) | a config / coupling choice, renders | the low middle rings on as the real harp does |
| 6. The room | none of the above | | a port (VST Experiments, ORCHESTRA_REPO_PLAN OS2-OS3) | the room's richness on top |

## Listening (`listen/`, -28 LUFS, each excerpt matched)

`string10_B5_loud_early_decay.wav`, `string17_B4_...`, `string25_A#3_...`, in order: the model
at f, TU Berlin ff (anechoic, the same microphone place), the model at p, RWC P (a room).

What to listen for:
- the f notes' first half second: the real one falls much faster, then rings on quietly;
- the p notes: the model and the real harp should be close;
- the model's f onset, brighter than the real one.

## Your calls

1. **The quadratic air drag** (deeper simulation 1): build the nonlinear loud window (my pick:
   it is the largest audible difference found, sourced, unfitted, and the probe shows its
   authority), or not. If yes, also tension modulation (2) in the same window, after checking
   the treble's f amplitude (the probe's +14-28 c there against +1-4 real).
2. **The plucking position in the middle register:** move Chadefaux's 0.385 toward the
   references' 0.41-0.48 (design: fitted to three recorded players, outside his 1/3-2/5), keep
   it, or ladder it by ear.
3. **The onset brightness of the upper-middle / middle:** refit the release (the release pass's
   method) on these registers, after 2.
4. **The low middle (A2-F3):**
   - the polarizations' pin (the depth pass's call 3), now with a target: Le Carrou's slow
     polarization, 0.15 /s at string 31, all free;
   - a ribs / holes ladder for its strong fundamental, by ear (or HP2's B / D).
   My pick: the pin first, checked on the coupled harp's modes without a render.
5. **Still open, informed but not decided:**
   - the gut's air law: the late rates don't separate it (the table above), and string 31's
     damped decay already matches;
   - the beat rates agree from the upper register down, and the top beats faster than real;
   - HP2's options B / D for the sympathetic tail.

## Commands and times

| what | command | time |
|---|---|---|
| the model's notes (cached, resumable) | `python scripts/strings/harp_reference_render.py` | ~80 min idle, ~2.5 h shared |
| the atlas | `python scripts/strings/harp_reference_atlas.py tub_front tub_all rwc vcsl model` | ~5 min |
| the analyser's checks | `python scripts/strings/harp_analysis_validate.py`; `pytest tests/strings/test_harp_analysis.py` | ~25 s; ~20 s |
| the spectra, the room, beta | `python scripts/strings/harp_reference_spectra.py` | ~5 s |
| the model's own decays | `python scripts/strings/harp_reference_reverse.py` | ~5 s |
| the authority table | `python scripts/strings/harp_reference_authority.py` | ~15 s |
| the probes | `python scripts/strings/harp_drag_probe.py`; `harp_glide_probe.py` | ~3 min; ~1 min |
| the figures, the listening set | `harp_reference_figures.py`; `harp_reference_listen.py` | ~10 s; ~20 s |

Run with the main checkout's venv, PYTHONPATH=the worktree, OPENBLAS_NUM_THREADS=4.
