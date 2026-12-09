# Handoff: Physics-based bassoon simulation — reaching "pp" with a realistic embouchure

Prepared: 2026-12-08
Purpose: Context for a person or LLM picking up this problem. All links are written out as plain URLs.

---

## 1. Project state (as reported by the user)

- Goal: a physics-first simulation of a bassoon — air flow through a double reed, with a modelled embouchure (lips on the reed), coupled to the bore.
- Done so far: reproduced the behaviour of Timo Grothe's artificial-mouth bassoon experiments.
- Problem: the artificial-mouth regime falls short of what a human player can do. The main gap is the **pp (pianissimo) dynamic**.
  - A few notes sound at pp, and their **darkness matches** a human bassoon.
  - The **tone profile (spectrum) is still off**, even on those notes.
  - **Many low notes will not sound at pp at all.**
- Unknown / not yet stated: how the reed and lip are modelled (single-mass oscillator vs. distributed or multi-mode reed; lumped vs. distributed lip contact), and which flow law is used.

---

## 2. Short answer: is this genuinely hard?

Yes. It touches several open or partly open questions in reed-instrument physics. It is more likely a modelling limitation than a simple bug.

---

## 3. Technical leads (ranked by likely payoff)

### 3.1 Humans also find low-register pp hard
- Joe Wolfe's double-reed overview says the lowest notes are harder to play softly than loudly, because the player depends mainly on the first bore resonance, and that these notes are the most sensitive to leaks.
- Implication: define a measured human target for low-note pp (mouth pressure, mouthpiece pressure, radiated spectrum) before tuning further. The model may be physically right and missing a human workaround.
- Source: https://phys.unsw.edu.au/jw/double-reed-acoustics.html
- Human blowing-pressure data at different dynamics, including pp (Fuks & Sundberg): https://www.speech.kth.se/music/publications/leofuks/thesis/paper1/ifuks4.html

### 3.2 Pp lives at the oscillation threshold, so bifurcation type matters
- Direct (supercritical) Hopf bifurcation: amplitude grows continuously from zero as blowing pressure rises, so pp is possible.
- Inverse (subcritical) Hopf bifurcation: oscillation appears suddenly at a finite amplitude, so very soft playing is hard or impossible. The onset and extinction thresholds differ (hysteresis).
- Taillard: in clarinet-like models the emergence bifurcation can become inverse when losses are very strong.
- **Diagnostic to run:** on a failing low note, ramp blowing pressure slowly up, then slowly down. If the note dies at a lower pressure than it started at, the bifurcation is inverse. Then search for the embouchure parameters (lip damping, reed rest opening, effective stiffness, lip position) that make it direct.
- **Possible artifact:** with a steadily increasing pressure, onset happens later than the static threshold (bifurcation delay, Bergeot et al.). Simulated onset pressures may be inflated by the ramp rate. Use very slow ramps or numerical continuation.
- Sources:
  - Taillard et al., analytical bifurcation scheme, effect of resonator losses: https://arxiv.org/abs/1307.6325
  - Szwarcberg et al., direct vs inverse Hopf and pianissimo (Raman clarinet): https://export.arxiv.org/pdf/2411.18185
  - Bergeot, Almeida, Vergez, Gazengel, dynamic oscillation threshold / bifurcation delay: https://pdf.arxiv.org/pdf/1207.4636
  - Karkar, Vergez, Cochelin, oscillation threshold by numerical continuation (Hopf path following): https://arxiv.org/abs/1202.2562
  - Silva, Kergomard, Vergez, Gilbert, threshold and nature of bifurcation (direct/inverse) in reed models: https://arxiv.org/abs/0810.2870

### 3.3 The double-reed flow law is not the clarinet one
- Almeida, Vergez & Caussé (JASA 2007) measured the quasi-static pressure-flow characteristic of oboe and bassoon reeds. The working principles resemble the clarinet's, but the differences come from **pressure recovery in the conical downstream section (the staple), which acts as a diffuser**.
- The bassoon reed's rest opening area is much larger than the oboe's (about 7 mm² vs about 2 mm², per that paper).
- Guillemain (2004) included a **confined air jet** in the embouchure in a double-reed synthesis model.
- Implication: at pp the reed does not beat, so the slope of the characteristic near the operating point dominates. A flow law tuned at mf can be wrong exactly where pp lives.
- Sources:
  - Almeida, Vergez, Caussé, "Quasi-static non-linear characteristics of double-reed instruments": https://arxiv.org/abs/physics/0607011
  - Guillemain, "A Digital Synthesis Model of Double-Reed Wind Instruments": https://doi.org/10.1155/S1110865704402194
  - Almeida thesis, "The Physics of Double-reed Wind Instruments and its Application to Sound Synthesis" (draft copy on Scribd): https://www.scribd.com/document/551675106/ThesisAlmeida-Draft22052006

### 3.4 A static artificial lip is not a human embouchure
- A real lip adds distributed mass, damping and contact over part of the blades, and the player adjusts it continuously.
- Wolfe's overview: the lip damps high-frequency reed vibration that would otherwise cause squeaks. Vertical lip force tends to close the reed opening. Pushing the reed further in opens it and changes its effective stiffness.
- Darabundit, Chatziioannou & Scavone (DAFx 2025) model the lay and lip as distributed viscoelastic barriers (static and dynamic) and the reed as a modal expansion (Rayleigh–Ritz). It's built for single reeds, but the approach should transfer.
- The Vienna group's real-time model varies embouchure parameters, based on data from human players and an artificial blowing machine.
- Sources:
  - DAFx25 distributed lip/lay model: https://dafx25.dii.univpm.it/wp-content/uploads/2025/09/DAFx25_paper_3.pdf
  - Chatziioannou, Hofmann, Schmutzhard, real-time model of player control (ISMA 2019): https://iwk.mdw.ac.at/hofmann/mypapers/2019_A_real-time_physical_model.pdf
  - Project page: https://iwk.mdw.ac.at/?PageId=148
  - Chatziioannou, Pàmies-Vilà, Hofmann, "Physics-based playability maps for single-reed woodwind instruments" (JASA Express Letters 2024): https://pub.mdw.ac.at/media/content_files/033201_1_10.0025281.pdf

### 3.5 Why the tone (spectrum) may still be off
- **Soft-note spectra.** Soft notes are close to linear, so harmonics are weaker. But double reeds close easily, so high harmonics usually stay strong, and in the low range the fundamental is often weaker than some harmonics. Check that the simulated reed isn't too "clean" at pp. (Wolfe page, above.)
- **Radiation and measurement point.** For the bassoon, harmonic amplitude drops above the tone-hole cutoff of about 600 Hz. Lehman reported formants around 440–500 Hz and 1220–1280 Hz. Compare simulation and recordings at equivalent points (mouthpiece pressure vs radiated sound) and account for tone-hole radiation and the room. (Wolfe page, above.)
- **Missing randomness (hypothesis, not from the sources).** At pp, turbulent/breath noise and small fluctuations are a larger share of the sound. A fully deterministic model can match brightness/darkness and still sound wrong.
- **Non-stationarity.** Almeida studied whether non-stationary reed tones (e.g. with vibrato) behave like a sequence of stationary states: https://www.phys.unsw.edu.au/jw/reprints/ISMRA2016-85.pdf
- **Vocal tract.** Effects are thought to be small for double reeds, but per Wolfe this hasn't actually been studied. That's an open gap, not a settled answer. Related work on other instruments:
  - Wolfe, Garnier, Smith, vocal tract resonances review: https://pmc.ncbi.nlm.nih.gov/articles/PMC2689615
  - Wolfe et al., the player–wind instrument interaction: https://www.phys.unsw.edu.au/jw/reprints/SMACinteraction.pdf
  - Scavone, Lefebvre, da Silva, vocal-tract influence in saxophone performance: https://escholarship.mcgill.ca/downloads/2v23vx86w

### 3.6 Grothe's experimental data as validation
- Grothe's PhD (TU Dresden, 2014) measured blowing pressure, mouthpiece pressure, volume flow and axial lip position on the reed for given resonator settings. The thesis suggests the data could be used to validate dynamic physical models.
- His Vienna Talk 2015 paper gives parameter ranges for artificial bassoon playing: lip force, blowing pressure, reed slit height, flow, RMS reed pressure, spectral centroid, formants, loudness. One synthetic reed was used on five modern German bassoons.
- Sources:
  - Thesis, "Experimental Investigations of Bassoon Acoustics": https://nbn-resolving.org/urn:nbn:de:bsz:14-qucosa-150193
  - Vienna Talk 2015 paper page: https://viennatalk2015.mdw.ac.at/index.htmlpage_id=13002&pap=78.html
  - Background news article (TU Dresden, 2009): https://tu-dresden.de/tu-dresden/newsportal/news/obertoene

---

## 4. Suggested next steps

1. State the reed/lip/flow model precisely (single-mass vs multi-mode reed; lumped vs distributed lip; flow law with or without pressure recovery or jet confinement).
2. For 3–4 failing low notes, run slow up/down pressure ramps or numerical continuation. Classify each as direct or inverse at onset.
3. Sweep lip damping, rest opening, effective stiffness and axial lip position. Map where onset becomes direct (a playability map in the style of the Vienna group).
4. Replace or extend the flow law with double-reed pressure recovery (Almeida 2007) and test whether the near-threshold slope changes.
5. Get a human pp target: recordings with mouthpiece pressure if possible, at a matched mic position.
6. Add a small stochastic flow/turbulence term and check whether the perceived pp timbre gets closer.
7. Email one or two of the contacts below with one plot and one concrete question.

---

## 5. Contacts

Emails below were found in published papers or official pages. Treat them as possibly out of date and check against the institution's current staff page before sending.

| Person | Affiliation (latest found) | Why relevant | Email (as published) | Source link |
|---|---|---|---|---|
| Timo Grothe | HfM Detmold, Erich-Thienhaus-Institut (listed at DAS/DAGA 2025) | Artificial-mouth bassoon work the user replicated | Not found — check the institute staff page | https://pub.dega-akustik.de/DAS-DAGA_2025/konferenz-523.html?person=908 |
| André Almeida | Adjunct Lecturer, School of Physics, UNSW | Main thesis on double-reed physics; quasi-static characteristics | a.almeida@unsw.edu.au (from a 2016 paper; may be stale) | https://www.unsw.edu.au/staff/andre-goios-borges-de-almeida |
| Joe Wolfe | School of Physics, UNSW | Player–instrument interaction, vocal tract, double-reed overview | J.Wolfe@unsw.edu.au | https://phys.unsw.edu.au/jw/double-reed-acoustics.html |
| Vasileios Chatziioannou | mdw – University of Music and Performing Arts Vienna | Embouchure-aware physical models, playability maps | chatziioannou@mdw.ac.at | https://pub.mdw.ac.at/media/content_files/033201_1_10.0025281.pdf |
| Montserrat Pàmies-Vilà | mdw Vienna | Playability maps, player measurements | pamies-vila@mdw.ac.at | https://pub.mdw.ac.at/media/content_files/033201_1_10.0025281.pdf |
| Alex Hofmann | mdw Vienna | Player control measurements, real-time model | hofmann-alex@mdw.ac.at | https://pub.mdw.ac.at/media/content_files/033201_1_10.0025281.pdf |
| Champ Darabundit | McGill University / CIRMMT | Distributed lip/lay contact model | champ.darabundit@mail.mcgill.ca (student address; may lapse) | https://dafx25.dii.univpm.it/wp-content/uploads/2025/09/DAFx25_paper_3.pdf |
| Gary Scavone | McGill University / CIRMMT | Co-author of the lip model; vocal-tract measurements | Not found in sources — check McGill page | https://dafx25.dii.univpm.it/wp-content/uploads/2025/09/DAFx25_paper_3.pdf |
| Christophe Vergez | LMA (CNRS), Marseille | Double-reed characteristics; oscillation thresholds and bifurcations | Not found in sources — check the LMA site | https://arxiv.org/abs/physics/0607011 |

### Email tips
- Keep it short. Say that you reproduced Grothe's artificial-mouth results.
- Attach one plot (e.g. an up/down pressure ramp on a low note showing threshold and hysteresis).
- Ask one concrete question, e.g. "Have you seen inverse onset bifurcations on low bassoon notes, and what embouchure parameters changed that?"

---

## 6. Open questions for whoever picks this up
- Which reed/lip/flow model is in use now? (Not yet answered by the user.)
- Is low-note pp failing because of an inverse onset, a too-high threshold, or a ramp-rate artifact?
- Is the spectrum mismatch present in the mouthpiece pressure, or only in the radiated sound?
- How much of the human pp timbre comes from noise and fluctuations that a deterministic model leaves out?
