# The clarinet's lip as a control: sources (2026-12-16)

Gathered for step 2 of docs/woodwind/CLARINET_RANGE_HANDOFF.md (the lip as a live control),
before anything is built. A literature search; the numbers are the papers', "(arithmetic)" marks
a value derived here from theirs. Nothing below is in the engine yet.

## What is measured

- **Dalmont, Guillemain & Taillard 2012**, "Influence of the reed flow on the intonation of the
  clarinet", Acoustics 2012 Nantes (web: https://irf.fhnw.ch/bitstreams/1d78e2c2-d5ba-4d19-afa2-8eacf82dcc63/download).
  Table 1, the data of Dalmont & Frappé 2007 (JASA 122, 1173): an artificial mouth with a lip
  force sensor, a Vandoren RV40 mouthpiece, a Rico Plasticover reed, on a cylinder (143 Hz), the
  quasi-static characteristic per embouchure:

  | h0 (mm) | pM (hPa) | Cr (mm/kPa) | f at beating (Hz) |
  |---|---|---|---|
  | 1.10 | 73.8 | 0.149 | 135.9 |
  | 0.86 | 74.4 | 0.116 | 137.9 |
  | 0.73 | 71.0 | 0.103 | 139.1 |
  | 0.68 | 66.7 | 0.101 | 140.1 |
  | 0.49 | 61.1 | 0.080 | 141.2 |
  | 0.41 | 60.3 | 0.068 | 141.4 |
  | 0.28 | 51.7 | 0.054 | 141.8 |

  A firmer lip lowers h0 strongly and pM weakly; K = 1/Cr rises ~9.9e6 -> 1.85e7 Pa/m over
  h0 0.68 -> 0.28 mm (arithmetic). Ours (pM 6000 Pa, H0 0.6 mm, K 1e7) sits between the 0.68 and
  0.49 mm rows. The pitch at beating rises +21 c from 0.68 to 0.28 mm (arithmetic); the authors:
  for realistic h0 (< 0.7 mm) pressure and embouchure each move the pitch "not more than
  ±10 cent". Reed equivalent volume ~1 cm³.
- **Almeida, George, Smith & Wolfe 2013**, JASA 134(3) 2247 (doi 10.1121/1.4816538; web:
  https://www.phys.unsw.edu.au/jw/reprints/PlayingParameters.pdf): a robot on a Yamaha YCL250,
  lip forces ~0.25-1.5 N, 2-7 kPa. Pitch rises with lip force over the whole playing region;
  equal-pitch lines slope "a few cm²" (1 N ~ 3 kPa); the extinction line ~3 cm²; loudest and
  flattest at high pressure and low force; a crescendo at constant pitch is more pressure with
  less lip force, possible only away from extinction; the threshold falls ~4 -> 2 kPa as the lip
  force rises. Written G5 plays over a smaller, lower range of lip force than G4 (squeaks at
  high force). Cents per newton in the clarion only as contours.
- **Gazengel, Dalmont, Gaillard, Brasseur & Taillard 2025**, Acta Acustica 9, 5 (doi
  10.1051/aacus/2024082): tenor saxophone, 24 reeds; every lip force's characteristic collapses on
  one curve of the opening against Δp + F/Ar, Ar ≈ 3 cm² (cane 3.1-3.4, synthetic 2.9); linear
  (K constant) to an elbow, then stiffening to closing. A lip force moves the operating point along
  one curve; K rises only when the lip pushes the reed into the curling near the lay.
- **Chen, Smith & Wolfe 2009**, JASA 126(3) 1511: players' reed equivalent volume 1.1 ml tight,
  1.7 ml relaxed (~10 c in the clarion, arithmetic); large bends are the vocal tract's.
- **Fuks & Sundberg 1996**, KTH TMH-QPSR 3/1996: two professionals' clarion pressures, pp
  2.3-3.0 kPa, mf 3.3-4.3, ff 4.3-5.6.
- Pàmies-Vilà, Hofmann & Chatziioannou 2018 (Front. Psychol. 9:617): pressures by dynamic,
  chalumeau, no lip force.

## Not found (would be design)

- Players' lip force by dynamic (pedagogy conflicts).
- Cents per newton for a clarion note in numbers.
- How far a player lips a clarion note.
- The measured in-tune spread of real clarion notes at p.

Table 1 is on a cylinder at 141 Hz: carrying it to the clarion is an inference.
