# The viola

Started 2026-12-10 (the user: "start sourcing all the materials we need and planning, so that when the
other sessions wrap up we can hit the ground running and create a viola that sounds right and has all
its articulations"). Worktree `../Tutti-viola`, branch `viola` off main 4b24f99. **Nothing is built
and nothing heavy has run**: other sessions hold the machine (the bassoon, the bass). This file is the
plan; it replaces docs/strings/BOWED_STRINGS_PLAN.md "The viola" (VA1-VA5, written 2026-12-01, before
the cello and the bass taught what follows).

## Status

**2026-12-10, session 0 (sourcing and planning, no simulation).** Done:
- The references on disk, five of them (below, "References"): Iowa 1996 and 2012 (both pp / mf / ff,
  arco and pizz), the Philharmonia violist (974 files, 22 techniques), TinySOL's violas, URMP's violists.
- **The body's measurement:** Maestre, Scavone & Smith 2013's viola, a measured 2 x 2 bridge admittance,
  digitized from the PDF's vector paths with their violin and cello (`scripts/strings/digitize_maestre_2013.py`
  -> `data/datasheets/maestre_2013_{violin,viola,cello}_{measured,model}.csv`). Its level checked against
  Wofford 2018's two measured cellos: Maestre's cello sits a median +2.2 / +3.0 dB from them below ~1.5
  kHz (the two real cellos differ by -3..+3 dB), so the figures' dB are re 1 m/s/N; above 2 kHz his read
  +5-8 dB (the laser at the bridge's corner) (`scripts/strings/viola_maestre_check.py`).
- A fresh literature pass: still no open viola admittance dataset, no measured viola string stiffness,
  no violist's bowing numbers outside two paywalled papers. The fetch list is below.

- **The user's decisions (2026-12-10):** every default below ("Decisions") is taken, and **no Rust for the
  viola**: it runs on the violin's Python engine (`engine.simulate`'s reference loop); Rust for the
  strings is to be planned later as one larger project covering all four instruments.

**2026-12-10, session 1 (the build, on the violin's Python engine).** Package `tutti/strings/viola/`
(`viola.py`, `body_fit.py`, `reference.py`), `config/strings/viola/`, scripts `scripts/strings/viola_*.py`.
Run time: a held note is ~13x real time per core on the C, ~5x on the A (Python reference loop).
- **VA0:** the worktree's `.venv` built. `reference.py` fixed: Iowa 2012's mono files are 96 kHz audio
  under a 44.1 kHz header (read at 96 k now); URMP's Rondeau is in three pieces (35 / 36 / 37), de-duplicated
  on the notes file.
- **VA1 strings** (`viola_strings.py`, `viola_string_loss.py`): Percival's B is 1.3-16 x Iowa's open
  plucks' inharmonicity, so Iowa's B sets EI (`stiffness.json`). The losses: Iowa's open-partial decay
  less the bridge's predicted loss, sigma0 + sigma1 xi on octave-band medians (per-partial fits were
  fragile) -> `losses.json` (T60 at f0 / 2 kHz: C 14.5 / 0.27 s, G 19.6 / 1.11, D 2.5 / 1.36, A 4.1 / 3.5).
- **VA2 body** (`body_fit.py`, `viola_body_fit.py`): Maestre's level first checked on his violin against
  CNSM's violins (`viola_maestre_rig.py`: +0.2 dB median 250-1600 Hz, -3.7 dB at 2-6.3 kHz, inside CNSM's
  3.4 dB spread), so his viola is used uncorrected. Vector fit 180 Hz-6 kHz (the rig's 120 Hz mode
  dropped), the tail above from CNSM's spacing and Q scaled to the viola, its mass matched to his
  6-10 kHz: rms 0.95 dB. The wolf test (F4 at 359 Hz) is still to do.
- **VA3 tuning** (`viola_tuning.py`): the bowed pitch was read as a median of whole-sample slip
  intervals, which steps 7.9 c on the A (218 samples a period) and made it flip -14 / +9 / -7 c; read over
  the run now, converged to 0.04 c: tension x 1.0042 / 1.0053 / 1.0064 / 1.0134 (C G D A).
- **VA5 the stop first** (`viola_ring.py`): the cello's finger (k 5e4, r 100) added only 11-15 dB/s to
  the open strings' loss where Iowa's stopped plucks add 28-39 dB/s at 250-1000 Hz. k 3e4 N/m, r 40 kg/s
  (the default): stopped 45 / 62 / 86 / 137 dB/s at 250 / 500 / 1k / 2k against Iowa 1996's
  46 / 62 / 90 / 150 and Iowa 2012's 70 / 73 / 79 / 149; open strings unchanged.
- **Vibrato** (`viola_vibrato_urmp.py`): URMP's violists 5.49 Hz, 14.7 c half swing.
- **The references against each other** (VA4's first step, `viola_tone.py refs`): Iowa 1996 is the
  bright outlier (+5.5..+8 dB at 1.5-3.2 kHz, 6.4-7.1 dB rms from the others); TinySOL is nearest the
  rest (1.8-2.6 dB), Philharmonia 3.0-3.9, Iowa 2012 3.1-4.6 (a darker top). So the radiation is fitted to
  TinySOL with Philharmonia and both Iowas held out.
- **The loud bow** (`viola_dyn_steps.py`, `viola_loud_sweep.py`): the tone set's ff notes held 7-60 c
  flat, where Iowa's violists' open strings go 1-5 c *sharp* from pp to ff (+0.5..+3.4 c from mf). The
  cause: the player clips the map's fourth column (here a distance, the cellist's scaled by the length,
  26-39 mm) to `BETA_RANGE` (0.04, 0.22), which never bit on the cello's 49-72 mm, so every dynamic sat at
  ~40 mm and the f / ff bow never came nearer the bridge. The cello's bounds scaled by the length too
  (`PROFILE["BETA_RANGE"]`, 21-118 mm): ff now -1.5..+4 c from the same note at mf at the map's own force
  (lighter forces go sharp: x 0.7 up to +9 c, x 0.5 up to +14), Helmholtz 72 / 72. The references' level
  steps disagree (pp -> mf: Iowa 1996 +2.5..+6 dB, Iowa 2012 +10..+14, TinySOL +8..+9; mf -> ff: the Iowas
  +2..+6, TinySOL +9); the model's (+10, +3) sit inside them. Stopped notes scatter +-10-20 c by the
  player's intonation draw (`INTONATION_CENTS` 10.6, `natural=True`), not the stop.
- **VA4 radiation** (`viola_tone.py fit / compare`, `viola_evenness.py`): three fixes to the fit. (1) The
  model is compared on each reference's own notes: it summed all 72 against each reference's subset, and
  TinySOL's missing E3 read as the model 10-13 dB over it at 157 Hz. (2) Scored from the 125 Hz band (below
  the viola's lowest note the references hold their rooms' rumble). (3) **The cancellation below A0**: the
  f-holes' flow cancels the walls' volume change under the Helmholtz mode, an extra 12 dB / octave (Weinreich
  1985; Bissinger; provisional: model knowledge); the violin's law lacks it. A second-order high-pass on the
  radiated pressure (`viola.CANCEL_HZ`, `radiation.json`'s `hp_hz`), its corner fitted: 188 Hz, just under
  A0. Fitted to TinySOL, held out: 3.0-3.3 dB rms TinySOL, Iowa 2012 4.0-5.0, Philharmonia 3.8-4.1 (6.6 at
  pp), Iowa 1996 6.9-7.6 (the references differ from each other by 1.8-4.6, Iowa 1996 by 6.4-7.1).
- **But the notes are uneven.** The bridge force is even along each string (+-4 dB); the radiativity at
  the notes' fundamentals swings +-20 dB (the open A +21 dB over its string's median: B1+ at 452 Hz; D5 /
  E5 -16..-18: a 35-75 dB valley at 550-750 Hz where B1+'s out-of-phase area cancels the rest, Maestre's
  admittance dipping only ~20-25 dB there). Note levels' sd per string 8-10 dB against the references'
  1.5-4.8 (`viola_evenness.py`); the shared law does it to the violin and the cello too (their
  radiativity at the fundamentals: sd 6.8 / 6.4 dB; the viola's 11.2). A second term in the fit (`--even`):
  each note's level re its string's median against the fixed-gain references' (both Iowas, TinySOL; each
  differs from the others' mean by 1.7-4.5 dB). Unbounded it silences the B1 modes (plate x 0.05, not
  physical). The A / B (`peaks` / `even`) was heard: **the user: "the notes sound good, but the tone has
  weird resonances in it and isn't clean like the references"** (e.g. `legato_vib`'s first note against
  the Philharmonia violist's G3: "a high pitched ring that is glaring").
- **The ring** (`viola_peaks.py`: every harmonic against the real violas' median in 1/12 octaves): the open
  G's 11th harmonic (2156 Hz) was the note's loudest, -2 dB re its total, 38 dB over the violist's; across
  the set the model stood +15 dB over the references at 920-980 Hz and 2.2 kHz, +7..+10 at 3.5 and 4.15
  kHz. Single modes: the bridge hill's sharp mode at 2184 Hz (Q 45, its drawn area ~2 sigma, then x 4.1
  in `even`), 931 Hz (Q 18, a large draw), and four poles at the vector fit's Q bound (334 / 596 / 2091 /
  3515 Hz, Q 300-500, heavy at the bridge, 13-30 dB under the measured |Y|: the admittance can't pin
  them, the area rule ~ sqrt(mass) gave the 3515 Hz one 0.16 m^2). The third-octave fit averages a
  harmonic away, and the law's five global knobs can't reach one mode (worst bin +14..+17 at any weight).
  Fixes: (1) the body fit drops poles over Q 200 and refines again (`body_fit.Q_MAX_FIT`; the CNSM violins'
  fitted modes: median Q 36-44, 90th percentile 70-124): 33 modes, max Q 52, the fit unchanged (0.955 dB
  rms). (2) Each fitted mode's area carries a factor in 0.1-3 (`radiation.json`'s `mode_scale`,
  `viola.MODE_SCALE`), fitted with the law to TinySOL's tone, the fixed-gain references' evenness and all
  four references' harmonics in 1/12 octaves, held to its draw by a prior (`viola_tone.py fit --to tinysol
  --even 3 --fine 3 --modes 1`; the law's bounds physical: B1 >= 0.25, A0 <= 5 x, the corner <= A0). Tone
  3.0 dB, evenness 2.6 (the references against each other 1.7-4.5), harmonics 3.2 dB rms (worst +8.8);
  against each reference alone 4.2-5.1 dB, where the real violas against the other three's median score
  4.0-5.6 (worst +6..+14). The 2184 Hz mode at 0.27 of its draw, 931 Hz at 0.17. The cancellation's
  corner went to 102 Hz (nearly off): the fit doesn't ask for it once the modes are free. Second
  listening set: reports/strings/viola/listen/. **Left:** over the four references' median, 2.2 kHz
  +7.8 dB (39 harmonics: the bridge hill; the fit cut the sharp 2184 Hz mode to 0.27 but raised the broad
  2168 Hz one, Q 5.6, x 2.2), 924 Hz +7.8, 6.2 kHz +9.9; 0.8-4 kHz ~2-3 dB bright overall. The open G
  (G3 mf) against the three violas holding it: the fundamental -9 dB, h11-h13 +8, 3.3-3.9 kHz +11..+14
  (the Philharmonia violist's G3 has a notch at 2156 Hz, so against him alone h11 read +34). The bridge
  force is a clean sawtooth there (h10 -20 dB re h1): the brightness is the radiation.

**Heard (the user, 2026-12-10, the second set):** "honestly, it sounds good to me now". The tone is
the default as it stands (the law, the mode factors, the Q cap, the stop, the scaled distances); the
listed leftovers (2.2 kHz, 924 Hz, 6.2 kHz, the open G's brightness) wait unless the articulations'
listening brings them back. Committed on the branch `viola` (not merged: the user's call).

**Next:** the articulations, as the violin, the cello and the bass had them: VA6 pizzicato, then VA7 in
the cello's order, each against the Philharmonia violist's files. Still open from VA5 (do them when they
come up, not first): held notes' time to speak and texture per string against the references, the wolf
(F4 on the C and G at f / ff), the slip classifier's flags on scale_c's first C3, one legato_vib note and
swell_g3's softest notes (unjudged by ear), tests/strings/test_viola*.py. The paste-ready prompt is at
the end ("Handoff").

## What the cello and the bass changed in the plan

The 12-01 plan was written from the violin alone. The cello (nine sessions, "sounds amazing") and the
bass (in progress) found, each at some cost:

1. **Own package.** The violin's and the cello's caches hash the syntax trees of
   `tutti/strings/violin/*.py`; a `viola.py` there would re-fit them. The viola goes in
   `tutti/strings/viola/` as the bass did (`tutti/strings/bass/`), the violin's engine and player
   reached through a `viola.playing()` profile (as `cello.playing()`).
2. **The body from a measured instrument, the radiation from a consensus of recordings.** The cello's
   approved EQ-like curve was beaten by physics: the body fitted to Wofford's measured cellos and the
   radiation's top fitted to Philharmonia with Iowa and URMP held out. Iowa's cello was the bright
   outlier (+8-10 dB at 1.5-3 kHz); one recording is never "reality". The viola has a measured body
   (Maestre) and five recordings from the start.
3. **The finger's stop sets the stopped notes' ring.** The cello's stopped notes rang 3-7 x too long
   in their low partials until the stop's absorption was fitted to Iowa's stopped plucks (`cello.FINGER`
   k 5e4 N/m, r 100 kg/s, with its pitch shift). Check the viola's stopped plucks against Iowa before the
   articulations, not after (the cello found it at step 6).
4. **Bow at a fixed distance from the bridge; force following the stop and the string's impedance;
   a lean on stopped notes.** The cello's bowing (W18's cellist: 72 mm, force x 1.3, the lean ramp
   x 1.15 -> 1.3) is what made it "a million times better". The violist's map starts from the violin's
   measured one (Schoonderwaldt) scaled by impedance, and is checked the cello's way.
5. **Judge notes on the audio against the real player's same note** (level, time to speak, held pitch,
   odd share, roughness), on several seeds; never by slip counts, never by "time to Helmholtz" alone
   (it ranked the ear backwards three times). Texture against Iowa (energy between harmonics) catches
   scratch the slip counter can't.
6. **Strings' losses from the references, not Valette alone.** The bass's Valette coefficients made it
   ~30 dB dark above 1.5 kHz; its two T60 points per string came from Iowa's open plucks, band by band.
   The viola has Percival's measured decays (two violas) as the replica, checked against Iowa's plucks.
7. **Python, not Rust (the user, 2026-12-10).** The cello runs on `crates/tutti-strings` (13x); the viola
   does not: it uses the violin's Python loop (`ENGINE = "python"`), and the strings' Rust is planned
   later as one project for all four instruments. So every run costs ~13x the cello's: measure a held
   note's time in VA0, keep studies to short notes and few seeds, and batch long renders for an idle
   machine. Write nothing that only the Rust engine can do.
8. **Studies in a process pool set every studied constant on every job** (the cello's A / B once played
   B on A's stop).

## References

Five recordings, all in the main checkout's untracked `real instrument samples/` (the worktree reaches
them as the cello's and the bass's readers do). None is committed or redistributed.

| name | what | gives |
|---|---|---|
| `iowa96` | Iowa MIS viola, 1996-03-02, Charletta Taylor, anechoic, Neumann KM 84 at 5 ft, 16 bit / 44.1 kHz mono (web: https://theremin.music.uiowa.edu/MISviola.html). `Iowa MIS viola/` (33 arco files), `Iowa MIS viola pizz/` (31): `Viola.{arco,pizz}.sul<S>.<dyn>.<from><to>.aiff`, pp / mf / ff | held notes per string and dynamic; plucks (open and stopped) |
| `iowa12` | Iowa MIS viola 2012, an Anton Krutz (2001) viola, Manuel Tabora, 2012-05-11, anechoic, Earthworks QTC40 at 5 ft (web: https://theremin.music.uiowa.edu/MISViola2012.html). `Iowa MIS viola 2012/` (64 mono files, arco + pizz, pp / mf / ff; the 12-01 README's "ff only" was wrong) | a second anechoic viola, every note by string; the URL lists in each folder's `urls.txt` |
| `phil` | the Philharmonia Orchestra's violist (web: https://philharmonia.co.uk/audio-sound-samples/, the Strings zip; licence: free to use, not to be sold or made available as is). `Philharmonia strings/viola/`, 974 mp3, close and dry-ish | arco-normal at pp / mp / f / ff, 0.25-1.5 s and long (709 files); 22 techniques and 56 phrases (below) |
| `tinysol` | TinySOL (Zenodo 3685367, CC BY 4.0, IRCAM's Studio On Line), viola ordinario pp-ff, string tagged. `TinySOL viola/Strings/Viola/ordinario/`, 309 files, 221 untouched (`N`; the `T` retuned and `R` transposed ones are skipped) | a third player at pp / mf / ff on all four strings |
| `urmp` | URMP (Li et al., IEEE Trans. Multimedia 2019; research use), the violists' separated stems with note and f0 annotations. `URMP_strings/Dataset/*_va_*` | real phrases: vibrato rate / width per note, shifts, bow changes, levels in context (room sound, not anechoic) |

The Philharmonia violist's techniques (count of files): arco-normal 709, artificial-harmonic 30,
minor trill 21, molto-vibrato 21, non-vibrato 21, major trill 20, arco-glissando 20, natural-harmonic 20,
arco-legato 11, snap-pizz 11, arco-staccato 10, detache 9, spiccato 9, pizz-glissando 8, tremolo 6,
au-talon 4, col legno battuto 1, col legno tratto 1, sul ponticello 1, sul tasto 1, con sord 1, pizz-normal
39. Phrases (mf unless noted) on C3-A5: detache, legato, staccato, spiccato, tremolo (ff too), au talon
(ff), col legno battuto and tratto, sul ponticello, sul tasto, con sord. Unlike the violinist's set: no
martelé file (borrow the violin's), no ricochet (the cello's physics, the violist's bow).

## Sources on disk

`cache/sources/bowed_strings/viola/` (14 PDFs and TU Berlin's directivities; its README has every
number read) and `shared/` (Desvages' and Percival's tables, Guettler, Schelleng scaling). The ones the
build uses:

| topic | source | what it gives |
|---|---|---|
| body | **Maestre, Scavone & Smith 2013** (SMAC, CC BY): `data/datasheets/maestre_2013_viola_*.csv` | one "decent quality" viola, 2 x 2 bridge admittance 20 Hz-10 kHz, measured and the authors' 22-mode passive fit; peaks below ~100 Hz are the holding rig |
| body | Hutchins 1967 / 1988; Coffey 2013; Zopf & Brown 2001 | A0 3-4 semitones over the open G (~220-245 Hz; Coffey 208-244 Hz over five violas), A1 / B1 "F-F# on the D string" (~350-370 Hz), main body resonances 320-500 Hz over 378-420 mm bodies; the wolf in E-F# |
| strings | **Percival 2013** (thesis Tables 3.2-3.10; Artifastring's constants) | two violas' mounted strings measured: L 363-371 mm, d, f0, inharmonicity B, decay rates r1-r5, r10 |
| strings | Thomastik catalogue, Larsen charts, Jargar (diameters + tensions) | tensions at 370 mm: Dominant C 4.9 / G 4.8 / D 5.0 / A 6.0 kg; Larsen Virtuoso 5.1 / 5.2 / 6.1 / 8.2 kg |
| bowing | Schoonderwaldt 2009 (KTH thesis, on disk: `cache/strings/violin/sources/schoonderwaldt/`) | three violists measured, but the thesis summary gives only qualities: forces to 3 N on the viola (2.5 N violin), more force on the C, a stiffer viola bow and more tilt; numbers in the JASA paper (barrier) |
| bow | trade guides (reverb.com; a 2025 Acta Acustica bow paper) | viola bow 67-73 g (violin 57-63), length ~72-75 cm |
| radiation | Pätynen & Lokki 2010; TU Berlin directivities (CC BY-SA) | the viola's long-term spectrum peaks 23-44 % below the violin's; nearly omnidirectional below 630 Hz |
| vibrato | (to measure) URMP's violists; Philharmonia's molto / non-vibrato | MacLeod 2008's 5.5-6.1 Hz, 34-58 cents is secondary only (paywalled) |
| pizzicato | none viola-specific | Iowa's plucks (both sets, pp / mf / ff) and the violist's 39 pizz-normal |

## The build

Milestones in order; each ends on a check against the references, then the user's ear. Every value
carries its source (`web:`, a paper, `design: fitted (...)`, `design: by ear`, `provisional: ...`).

### VA0 setup

- `.venv` in the worktree (`unset VIRTUAL_ENV; uv sync`, `CARGO_BUILD_JOBS=6`). `uv sync` compiles the
  repo's existing `tutti_engines` (other instruments import it); that is setup, not Rust work for the
  viola. Only when the machine is free. Until then the main checkout's venv runs pure-Python reading
  scripts (`-I`, the worktree's path first: `scripts/strings/viola_*.py` insert it).
- `tutti/strings/viola/viola.py` (strings, body, bow, `playing()`, `perform`, `simulate`, `ENGINE =
  "python"`), `tutti/strings/viola/reference.py` (built: the references, the bass's cached reader),
  `config/strings/viola/` (tuning, radiation, vibrato rules), `tests/strings/test_viola*.py`,
  `scripts/strings/viola_*.py`, `reports/strings/viola/`.
- Measure a held note's run time (expect ~1.5x the violin's nodes; the C string the costliest) before
  planning any batch.

### VA1 strings

- **Replica:** L 0.370 m (the makers' charts; Percival's violas 363-371 mm). Per string from Percival's
  viola I (the complete one; II's D was an A tuned down): f0 and inharmonicity B measured, so the bending
  stiffness EI = B T L^2 / pi^2 follows with T from Dominant's medium tensions (the commonest orchestral
  set; Percival's own T is an estimate). Mass per length from T, L and pitch (as the bass).
- **Losses:** Percival's per-mode decay rates (r1-r5, r10, mounted strings, body included) give the two
  T60 points per string; checked band by band against Iowa's open plucks (both sets) as the bass's
  `bass_band_decay.py` does. If they disagree, Iowa's plucks win (the bass's lesson) and the source says so.
- **Stiffness check:** inharmonicity read off Iowa's open plucks (the bass's `bass_strings.py`).
- Torsion off, as the cello and the bass.

### VA2 body

- **Replica:** the modal state space (`body.py`, `body_fit.py`) vector-fitted to Maestre's measured
  |Yhh| (the bowing direction; Yvv and Yhv for the vertical drive later, col legno battuto), 100 Hz-~1.5
  kHz where his model is fitted, statistical modes above as the cello's (`BODY_UNIT`, draws checked for
  holes: the cello's draw 1 had a 13 dB hole at 2 kHz, heard as "muffled"). Drop the rig's peaks below
  100 Hz; put A0 where the body has it (247 Hz).
- The digitized viola's peaks (|Yhh|, `-3 dB` Q, grid-limited): 247 Hz (Q ~10, 0.025 m/s/N: A0, B3,
  4 semitones over the open G: Hutchins, Coffey), **359 Hz (Q ~14, 0.051 m/s/N: F4, Hutchins' A1 / B1
  "F-F# on the D")**, 453 Hz (Q ~8.5, 0.071 m/s/N: B1+), then 772, 918, 1061, 1243, 1458 Hz; the
  bridge hill ~2.1 kHz (0.1 m/s/N).
- **The bridge and the high band:** Maestre's level above 2 kHz is +5-8 dB over Wofford's cellos (his
  laser at the bridge's corner; check whether the cello's own fit saw the same). The bridge's mass and
  rocking from the hill (the cello: 8.86 g at 1093 Hz from Wofford).
- **Acceptance (Hutchins, the wolf):** A0 and the main body mode where the sources put them; **the F4
  mode is the viola's wolf candidate** (Woodhouse 2014: wolves "more common in the viola than the
  violin"): F4 / F#4 on the C and G strings at f and ff is the viola's CE3, judged as the cello's wolf was
  (in or out of Helmholtz, beats; the user's ear first, an eliminator only if it's janky).
- **Size:** Maestre gives no body length. His A0 247 Hz is at the top of Coffey's five (208-244 Hz),
  so likely a 15.5-16 inch viola. If the C string is weak against the references, the designed step
  scales the low modes down (a 16.5 inch viola) by one factor: the user's call, by ear (decision 2).

### VA3 tuning

As the cello's: in situ (the body pulls the open strings), then by the bow (`config/strings/viola/
tuning.json`), `--verify` against played pitch.

### VA4 radiation

- `scripts/strings/violin_radiation_fit.py`'s method, the cello's lesson: fit the top to one reference
  with the others held out; first measure the five references against each other on the same held
  notes (third-octave bands re energy, pp / mf / ff) to find the consensus and any bright outlier before
  fitting (the cello's Iowa was one).
- Pätynen's peaks (23-44 % under the violin's) and TU Berlin's third-octave directivity as checks; the
  listener in a room stays the violin's open item.

### VA5 the player (bowed)

- **Hand:** the violin's (`TETRA`, a whole step a finger), stops scaled by the string length (the
  player's `stop_m`). The violist's reach on 370 mm: provisional, the violin's span in semitones; check
  shifts in URMP's violist stems.
- **Bow:** 70 g (trade guides 67-73 g), hair ~0.66 m (provisional: a 74 cm stick, the violin's ratio),
  hairs and ribbon the violin's (10 mm), balance and inertia scaled as the cello's. Spiccato's hair point
  by the violin's rule, fitted to the violist's spiccato files.
- **Dynamics map:** the violin's measured points (Schoonderwaldt's violinists) with the per-string force
  scaled by the strings' impedance (`force_scale`), the C leaned on (his violists used more force on the
  C, up to 3 N); the bow at a fixed distance from the bridge as the cellist's (W18's lesson), the
  distance a design fit to the references' held notes per dynamic (no violist's beta was read).
- **The stop:** start from the cello's `FINGER` (k 5e4, r 100) and check stopped plucks against Iowa's
  decays per partial (`cello_ring.py`'s method) before anything else on the bow.
- **Vibrato:** measured from URMP's violists (rate, half swing, delay per note; `cello_vibrato_rules.py`'s
  method, style "urmp_violists"), bounded by Philharmonia's molto- / non-vibrato.
- **Checks:** held notes per string and dynamic against the five references (level at the fixed
  playback, held pitch, texture), the attacks' share, phrases (a scale per string, crossings, a slur
  chain), each note on the audio against the violist's same note.

### VA6 pizzicato

The violin's / cello's pluck (`engine.Pluck`, the snap), slip refitted to Iowa's plucks (open and
stopped, pp / mf / ff) and the violist's 39 pizz-normal; T20 per partial against both Iowas.

### VA7 articulations

Every kind the player has (built on the violin, extended on the cello; CELLO_ARTICULATIONS_HANDOFF.md
"What the violin built"), fitted to the violist's files, the order the cello's:
1. from notation: tremolo (6 files + 2 ff phrases), trills (41), staccato, martelé (no file: the violin's
   rule, by ear), accents, portato / louré, detache / legato phrases;
2. double stops and chords (pure to the open string, `chord_hand`);
3. colour: sul tasto, sul ponticello, flautando, natural (20) and artificial (30) harmonics, the mute
   (a viola mute's mass on the viola's bridge, the cello's closed form R / (1 + Y Z));
4. off the string: spiccato (9 + 6 phrases), sautillé, ricochet (the violist's bow);
5. plucked: pizz both hands, snap pizz (11 files), pizz glissando (8), pizz tremolo;
6. col legno battuto (the struck bow, `struck_bow.py`, Python; the body's vertical answer from
   Maestre's Yvv, a measurement the cello didn't have) and tratto;
7. the rest: au talon (4), glissando (20), vibrato marks (molto / non: 21 + 21), the mute mid-piece,
   bariolage.

### VA8 the ensemble

The viola joins `scripts/strings/violin_ensemble.py`'s sections and the Arabian Dance arrangement
(today 2 violins + 2 cellos: a viola part is the user's call). The violin's body-spread plan
(VIOLIN_BODY_SPREAD_PLAN.md) applies to viola sections the same way.

### VA9 repertoire

Test pieces serve the instrument (the user's rule): Telemann's Viola Concerto TWV 51:G9 (slow movement:
long bows, vibrato; fast: detache), the Prelude of Bach's Cello Suite 1 in its viola edition (crossings,
the C string), a Campagnoli caprice (double stops, shifts). IMSLP links in `viola/README.md`.

## Acceptance

As BOWED_STRINGS_PLAN.md "Acceptance", plus:
- Held notes at pp / mf / ff on all four strings: Helmholtz, the held pitch in tune, texture at the
  references' (Iowa's < ~1 % between harmonics), level at the fixed playback (0 dBFS = 2 Pa at 1 m).
- Tone: third-octave bands re energy inside the references' spread at each dynamic.
- The body's notes where Hutchins puts them; the F4 wolf candidate judged by ear.
- Stopped and open plucks' decays per partial on Iowa's.
- Every articulation beside the violist's file, loudness-matched (-20 LUFS).
- A piece from its score, and the user's ear.

## For the user to fetch (barriers; most useful first)

Each alone, as the user asked; none blocks the build (the replica uses the scaled violin where they'd
fill a gap).

Schoonderwaldt's violists' bowing numbers (bow force, speed, beta per dynamic and string; paywalled JASA):

```
https://doi.org/10.1121/1.3203209
```

(Schoonderwaldt 2009, "The player and the bowed string: coordination of bowing parameters in violin and
viola performance", JASA 126(5), 2709-2720; the DOI from model knowledge: if it doesn't resolve,
search the title on pubs.aip.org.)

Bissinger's modal analysis of the violin octet (modes, damping, radiation across sizes; JASA):

```
https://doi.org/10.1121/1.1555614
```

Gough's generic shell model (the IOA site still serves HTML to curl, 2026-12-10; a browser may get it):

```
https://www.ioa.org.uk/system/files/proceedings/ce_gough_a_generic_shell_model_for_instruments_of_the_violin_family.pdf
```

MacLeod 2008, violists' vibrato by register and dynamic (URMP's violists will be measured anyway):

```
https://doi.org/10.1177/0022429408323070
```

MTG-EEP, a violist's bow force and velocity at 240 Hz in quartet playing (non-commercial; bot wall):

```
https://repositori.upf.edu/items/2f736efc-d4c0-478e-b625-2f1a12640618
```

## Decisions (taken by the user, 2026-12-10: "I'll go with the defaults")

1. **Strings:** synthetic-core Dominant tensions with Percival's measured f0 / B / decays (not a
   steel-cored set).
2. **Size:** replicate Maestre's measured viola (A0 247 Hz, likely 15.5-16 inch); if the C is thin beside
   the references, scale the low modes toward a 16.5 inch (A0 ~224 Hz, Coffey) by ear.
3. **How far relaxing goes:** the bass's rule: where data has gaps, any value may move, without bounds, in
   a tight loop of short renders beside a real viola (loudness-matched); sourced values stay the replica.
4. **Test pieces:** Telemann TWV 51:G9, the Bach Prelude (viola edition), a Campagnoli caprice.
5. **TU Berlin's single notes** (4.69 GB): skipped, as the bass did, unless the listener in a room is built.
6. **Engine:** Python only; no Rust for the viola (the strings' Rust is a later, larger project).
7. **Merging** stays the user's call; commit only on the user's word.

## Handoff (paste-ready, for a fresh session)

Session 2: the articulations. Session 0's sourcing and session 1's build (VA0-VA5) are committed on the
branch `viola`.

```
Give the viola its articulations, as the violin, the cello and the bass have them. Work in the worktree
D:/Claude Code Projects/Tutti-viola (branch `viola`): enter it with
EnterWorktree(path="D:/Claude Code Projects/Tutti-viola"). Read, in order: CLAUDE.md;
docs/strings/VIOLA_PLAN.md ("Status", "Decisions", "VA6 pizzicato", "VA7 articulations");
docs/strings/CELLO_ARTICULATIONS_HANDOFF.md and CELLO_ARTICULATIONS_HANDOFF_2.md (what the violin
built, the rules, the work's order); docs/strings/CELLO_PLAN.md from "Articulations ..." to the end;
docs/strings/VIOLIN_PLAN.md "Articulations, the cello's pass carried over". The bass's pass (unmerged,
read only, never edit there): ../Tutti-bass/docs/strings/BASS_ARTICULATIONS_HANDOFF.md and BASS_PLAN.md.

State: the bowed viola is built and the user heard it as good ("honestly, it sounds good to me now",
2026-12-10): Percival's strings on Dominant tensions, Maestre's measured viola body (vector fit, poles
over Q 200 dropped), tuning, the radiation law with per-mode area factors fitted to TinySOL's tone, the
fixed-gain references' evenness and all four violas' harmonics, the stop fitted to Iowa's stopped
plucks, the bow's distances scaled by the string length, URMP's violists' vibrato. The code:
tutti/strings/viola/viola.py (viola.playing() works as cello.playing(); viola.PROFILE),
tutti/strings/viola/reference.py (Iowa 1996 / 2012, the Philharmonia violist, TinySOL, URMP's violists),
config/strings/viola/, scripts/strings/viola_*.py (viola_listen.py makes the listening sets with the real
violas beside them). Leftovers from VA5 are listed under "Next" in Status: do them when they come up.

Do: VA6 pizzicato first (the pluck and snap as the cello's, fitted to Iowa's plucks and the violist's 39
pizz-normal files; decays per partial as the stop was fitted), then VA7 in the cello's order, each
kind beside the Philharmonia violist's files (techniques on disk: arco-normal 709, pizz-normal 39,
artificial-harmonic 30, natural-harmonic 20, non-vibrato / molto-vibrato 21 each, trills 41,
arco-glissando 20, snap-pizz 11, legato 11, staccato 10, spiccato 9, detache 9, pizz-glissando 8,
tremolo 6, au-talon 4, and one each of con-sord, sul-tasto, sul-ponticello, col-legno tratto and
battuto). Build scripts/strings/viola_articulations.py on cello_articulations.py (baseline, reference,
colour_reference, notes, listen, ab) through viola.playing(). philharmonia.ANALYSIS has no "viola"
entry and ANALYSIS[instrument] raises without one: register the viola's settings from the viola's side
(philharmonia.ANALYSIS["viola"] = philharmonia.Analysis(...), sized for C3 as the cello's are for C2),
never by editing the violin's file. Col legno battuto takes the body's vertical answer from Maestre's
Yvv (data/datasheets/maestre_2013_viola_*), which the cello didn't have.

Constraints: NO RUST: the viola runs on the violin's Python engine (viola.ENGINE = "python"); don't
write or use Rust for it. Own package tutti/strings/viola/; never edit tutti/strings/violin/*.py (the
violin's and cello's caches hash it). Other sessions may be running: check the machine's load before
anything heavy and say how many cores you have. Python is slow (a held note ~5-13x real time per core):
measure a run before planning a batch, keep studies short, tell me before anything long. Commit only on
my word; merging is my call.

Rules that cost the earlier sessions: judge each note on the audio against the violist's same note
(level, time to speak, held pitch, texture), several seeds, never by slip counts or time-to-Helmholtz;
check against more than one reference before calling one "reality"; every listening file loudness-matched
(-20 LUFS) with a real viola beside it; set studied constants on every job of a process pool; every value
carries its source; a fix heard as better becomes the default (delete the worse renders). Bring me short
listening sets, one articulation group at a time, and update VIOLA_PLAN.md's Status as you go.
```
