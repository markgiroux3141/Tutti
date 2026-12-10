# The English horn (cor anglais), from the oboe

2026-12-10, a plan for later (the user's ask: "so we're ready when it's time to pick it up"). Nothing is built.
The alto oboe in F: the designed oboe's engine, reed and player on a longer, wider tube, with three new parts.
**The bocal** is the curved metal crook the reed sits on. **The bulb bell** (Liebesfuss) is the pear-shaped bell.
**The transposition**: the part is written a fifth above how it sounds, and the player reads it as written.
It is built the way the oboe and the bassoon ended up being built: design the tube against measured pitches and
spectra, put the double reed on it, then judge whole notes against real players.

**Values below are provisional (model knowledge or web) unless a source is named; check each one before
using its number** (the Hard rules' `source` tags still apply). Values marked "derived" are computed from
those.

## Status

- 2026-12-10: sources surveyed, plan written. Nothing built. The open decisions at the end are the user's.
  The reed is not this plan's problem: it takes whatever reed the double-reed work
  (`docs/woodwind/double_reed/`) has made the default by then.

## What is available

### Recordings (good: better than the bassoon had at its start)

| set | what | where |
|---|---|---|
| **Philharmonia** | **691 notes**, E3-B5 (all 32 semitones), concert pitch in the names. Lengths 0.25 / 0.5 / 1 / 1.5 s and "very-long". Dynamics pp / mp / mf / f / ff (piano on 6-7 notes). The 1.5 s set has 24-30 notes per dynamic. **11 cresc-decresc swells**. Phrases at mf: staccato, staccatissimo, tenuto, legato, tongued-slur, flutter-tonguing, glissando. | **On disk**, not extracted: `real instrument samples/Philharmonia woodwind/Woodwind.zip`, member `Woodwind/cor anglais/` (loose mp3s plus a nested `cor anglais.zip`, 15.6 MB). Licence as the other Philharmonia sets: analysis yes, redistribution never. |
| **RWC** (RWC-MDB-I-2001 No. 29, variation 3, folder `293`) | One **F. Lorée** English horn, E3-A5. Normal, staccato, trill and **vibrato** takes, each at F / M / P (`293EH{NO,ST,TL,VI}{F,M,P}.WAV`, ~1:40 a take normal). The same record has two oboes, `291` and `292`. | Not fetched. Zenodo record 17170844 (CC BY-NC 4.0). Fetch by HTTP range requests from `RWC-I.zip`'s central directory, exactly as `real instrument samples/RWC bassoon/README.md` did. The catalogue CSVs are already in that folder. |
| Iowa MIS, TinySOL, URMP | No English horn (from memory; their woodwind lists are flute, oboe, clarinets, bassoon, saxophones). | Check the full lists before relying on this. |
| VSL, Spitfire and other commercial libraries | Processed sample libraries. | Not references. |

So the anchors are Philharmonia (main) and RWC (a second player, a second maker). There is no Iowa set, so
`describe.py` / `audit.py`'s Iowa-anchored calibration has to be checked on Philharmonia's cor anglais
before it screens anything (the bassoon's B0 found the describer misreading low notes as "below").

**The relative target.** Philharmonia's oboe (`real instrument samples/Philharmonia oboe/`) and RWC's oboes
`291` / `292` were recorded in the same projects as their English horns, probably in the same rooms with the same
microphones (unverified: check the sets' notes). The difference "English horn minus oboe" per dynamic and per
band, measured within each set, then cancels the room and the microphone. Matching that
difference also keeps our oboe's own open faults from being counted twice. Ours should show the same
difference between `main_oboe()` and the English horn. That is the main tone check, with the absolute
spectra second.

### The instrument's physics (thin)

- **No measured bore, no measured input impedance found** (2026-12-10 web searches: impedance, BIAS,
  reflectometry, bore profile). The oboe had Plitnik & Strong 1979's measured Strasser and Mamou-Mani 2012's five
  measured Howarths; the English horn has nothing equivalent in the open literature that we found. Makers (Lorée,
  Marigaux, Howarth, Fox) don't publish bores.
- **The bell.** Wolfe's UNSW double-reed page (on disk: `cache/woodwind/sources/oboe/unsw_double_reed.html`):
  "The cor anglais bell has only a modest effect on the timbre". The bell acts as a high-pass filter for the lowest
  few notes, like a tone-hole lattice's cutoff.
  Stanton's thesis (UNT, `web: https://digital.library.unt.edu/ark:/67531/metadc798139/m2/1/high_res_d/1002774332-Stanton.pdf`)
  reports Bernard fitting an oboe d'amore with plain and bulb bells: little difference to the ear beyond the
  first few notes (poor OCR; check the original). Popular sources credit the bell with the "covered" tone. The
  physics says that is overstated, so **expect the darkness to come mostly from the larger tube and reed, not the
  bell** (a prediction to test in EH2).
- **The lowest note.** UNSW: E3 is the cor anglais's lowest sounding note (written B3). Its cone with the
  apex restored is v / 2f = 345 / (2 x 164.8) = **1.05 m** (derived; the oboe's Bb3 gives 0.74 m, ratio 1.41).
  Cone semiangle: the oboe ~0.7 deg (UNSW). The English horn's is unknown.
- **The reed and staple** (web sources, which disagree by a few mm):
  - finished reed 53-58 mm (`web: https://www.kharawolf.com/blog/english-horn-reeds`, 57-58 mm American scrape;
    `web: https://magicreed.com/blogs/oboe-blog/learn-about-the-english-horn`, 55-57 mm);
  - staple about 25-27 mm with **no cork**, the reed fits straight onto the bocal (Stanton's thesis ~25 mm;
    a reed-maker's comparison 27 mm against the oboe's 47 mm);
  - the blades wider than the oboe's, the tip and heart relatively longer.
- **The rest, provisional (model knowledge, to check):**
  - instrument length ~81 cm without the bocal (one web source; which one is unrecorded);
  - fingered like the oboe at written pitch, conservatoire system, two octave keys, the half-hole;
  - some instruments have a low B-flat key (written Bb3, sounding Eb3; Philharmonia's and RWC's lowest note is
    E3, so theirs have none or don't use it);
  - bocals sold in numbered lengths a few mm apart, for pitch.
- **Sources to find** (none on disk):
  - a measured bore: museum technical drawings (the Bate Collection, MIMEd, the Galpin Society Journal),
    OpenWInD's example set (unchecked), Nederveen's *Acoustical Aspects of Woodwind Instruments* (whether it
    treats the cor anglais is unchecked);
  - any measured cor anglais impedance (a maker's BIAS curve would do);
  - the bocal's taper and length;
  - an expert by email (`docs/woodwind/expert_emails/` holds the earlier ones): a maker or the Mamou-Mani /
    Caussé group. This is the user's call.

## What carries over, what doesn't

- **Carries over:** the double reed (`double_reed.py`, its Rust loop `reed_rust.py`) or whatever replaces it from
  the double-reed work; the general impedance (`bore_impedance.py`, made for the bassoon); `oboe_design`'s fit
  machinery (`input_impedance`, `design`: pitch with the reed's pull, harmonic resonances, weak wrong regime,
  bounds); the per-note embouchure search (`oboe.most_secure`); the lip law (`Oboe.lip_law`, `dynamics.py`); the
  soft hole sealing (`fingers.py`); the open end's load (`air.py`: a radiation mass in parallel with rho c / S;
the bulb itself is just bore segments in front of it; the brass's bell BEM, `radiation.py`, if the bulb's far
field ever matters); `describe.py` /
  `audit.py`; the oboe's player (breath, tonguing, vibrato) as the starting player.
- **Doesn't:** the Strasser's bore and hole sizes (the starting point only, scaled); the oboe's per-note reed
  openings and embouchures (refound); Ob1's breath anchor (no measured English-horn player pressures found:
  start at the oboe's, check against Philharmonia's levels); the oboe's bell (replaced by the bulb).
- **Don't edit `oboe.py`, `oboe_design.py`, `double_reed.py`**: their tunings are cached on their source, and an
  edit refits for minutes to ~40 min. New modules beside them: `tutti/woodwind/english_horn.py` (geometry, keywork,
  fingering chart), `english_horn_design.py` (the fit), `config/woodwind/english_horn.json` (the frozen design),
  scripts in `scripts/woodwind/english_horn_*.py`, reports in `reports/woodwind/english_horn/`.

## The work

### EH0. References and baselines (cheap, no physics)

- Extract Philharmonia's cor anglais into `real instrument samples/Philharmonia cor anglais/` with a README.
  Fetch RWC `293` (and `291` / `292`, the oboes, for the relative target) into `real instrument samples/RWC
  english horn/`, the bassoon's way.
- Measure them as the oboe's references were: h1-h6 and bands per note per dynamic, level vs note and dynamic,
  pp -> ff range per note, the swells, attack times, vibrato rate and depth (RWC's VI takes, Philharmonia's
  phrases). Measure the same on the oboes in both sets, and record **the English horn minus the oboe**.
- Check `describe.py` / `audit.py` on the real notes (no false squeak, octave or "below"); recalibrate in a
  separate module if needed.

These rows are the targets every later step is judged on.

### EH1. The keywork and the fingering chart

The oboe's chart at written pitch, sounding a fifth lower (the oboe's `oboe.py` keywork as the template: the
half-hole, the two octave keys, the forks). Low Bb (written) by decision 2. The chart is data with a source (the
Woodwind Fingering Guide has cor anglais charts: to check).

### EH2. The tube, designed

`english_horn_design.py`, `oboe_design`'s method on `bore_impedance.py`:
- **Start**: the designed oboe's bore and holes, lengths scaled to the E3 tube (x ~1.41-1.5, derived), radii by
  decision 1 (scaled, or a found measurement). Holes placed by the fit, sized within reach of a hand with keys.
- **The bocal**: a conical tube continuing the body's cone (its bend ignored: UNSW, "bends have only a modest
  acoustic effect" for the bassoon), length and taper fitted within web / maker ranges once found.
- **The bulb bell**: a few parameters (the neck's narrowing, the bulb's diameter, the opening), within
  photographed ranges (museum photos are the bound), as bore segments ending in the usual open-end load.
- **The fit's targets** per fingering: the played resonance at the note plus the reed's pull, the harmonics on
  resonances, the wrong regime weak (the oboe's set, unchanged).
- **The bell's check** (prediction from Wolfe and Bernard): the bulb against a plain flared bell of the same
  length should move the low notes' cutoff and only a little of the tone. If our bulb changes the tone a lot,
  suspect the radiation model before believing it.

### EH3. The reed on the bocal

The double-reed work's current default reed, with English-horn dimensions: the blades wider, the staple 25-27 mm
with no cork, the reed 53-58 mm (EH0's web values, provisional), the channel's volume scaled. Under the bible's
convention, any reed experiment made here is written into `docs/woodwind/double_reed/` (LEDGER row, FAMILIES,
OPEN).

### EH4. The played check

Every note E3-B5 at pp / mf / ff with the embouchure found per note (`most_secure`), judged on whole notes
(`audit.py`: flips, wobble, breaks inside notes). Several checks against Philharmonia and RWC: in tune, the
relative target (English horn minus oboe), the absolute bands, pp -> ff range per note, the swells. The reed's
pull feeds the next tube fit (the oboe's `loop`).

### EH5. The player

Ob1's breath and the lip law at first, refitted to EH0's levels and ranges. Vibrato from RWC's and
Philharmonia's English horn (rules, not copies). Tonguing, staccato, legato and trills from the phrases.
The part is read as written in F: the score holds written pitch, and the instrument sounds a fifth lower.
Like the Bb clarinet, it is never forced to act as another instrument.

### EH6. Listening and repertoire

Invented phrases first, isolating the low register, the break over the octave keys and the swells. Then
repertoire, the user's choice of these (public domain, to check per score):
- Wagner, *Tristan und Isolde*, Act III's shepherd's tune (unaccompanied: the instrument alone);
- Dvořák, Symphony No. 9, Largo;
- Rossini, *William Tell* overture's pastorale;
- Berlioz, *Le carnaval romain*;
- Franck, Symphony in D minor, II.

Scores from IMSLP / Mutopia through `scripts/scores/` (docs/orchestration/SCORE_DIGITIZING.md).

## Open decisions (the user's)

1. **The bore's source**: (a) the designed oboe scaled to E3 and fitted (cheap, no data needed); (b) search
   museum drawings / OpenWInD first; (c) email a maker or a lab for a bore or a BIAS curve, and wait.
   Recommended: (a) with (b) as a short timeboxed search in EH0. A found measurement later becomes the
   replica, and the design is relaxed from it.
2. **The low Bb key**: the references don't use it. Recommended: leave it off.
3. **Where**: a worktree `../Tutti-english-horn` (branch `english-horn`), the viola's and bass's way, or main.
4. **When**: after the double-reed work lands a default reed, or now on today's reed (EH0-EH2 don't
   need the reed; EH3 onwards do).

## Sources (from the 2026-12-10 survey)

- Philharmonia samples: `web: https://philharmonia.co.uk/audio-sound-samples/` (the woodwind zip's URL is in
  `real instrument samples/Philharmonia woodwind/README.md`).
- RWC: Zenodo 17170844, `web: https://zenodo.org/records/17170844`; Goto et al., ISMIR 2003.
- Wolfe, UNSW, "Double reed acoustics" (on disk, above); `web: https://newt.phys.unsw.edu.au/jw/double-reed-acoustics.html`.
- Stanton, "The English horn: its history and development into orchestral music", thesis, UNT (link above).
- Reed and staple: kharawolf.com and magicreed.com (links above).
- `web: https://en.wikipedia.org/wiki/Cor_anglais`, `web: https://en.wikipedia.org/wiki/Liebesfuss` (general
  construction; not used for numbers).
