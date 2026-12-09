# Cello double stops and chords: listen (step 3)

All files are -20 LUFS, dry, seed 7. The Philharmonia cellist has no double-stop files, so there is no
real reference: as on the violin, the check is physics and practice.

| file | what |
|---|---|
| `listen/model_held_pairs.wav` | held pairs: C2/G2, G2/D3, D3/A3 (open fifths), E2/C3, B2/G3 (sixths), A2/F3 (the wolf's F3), F3/A3, G3/B3 (thirds), D3/D4 (an octave) |
| `listen/model_sixths_thirds.wav` | an invented phrase in D: sixths (D3/B3 ... C#3/A3), then thirds (F#3/A3 ... D3/F#3), slurred in pairs, mf |
| `listen/model_chords.wav` | rolled chords at f: G2/D3/B3, C2/G2/E3/C4, D3/A3/F#4, G2/D3/B3/G4 |

**Listen for:**
- both voices speaking at once;
- the intervals' tuning, especially the thirds;
- the wolf's F3 inside a pair;
- the chords' roll from the bottom.

**Checked** (`scripts/strings/cello_doublestops.py held`: 12 pairs, each held and each note alone):

- **All 24 voices are in Helmholtz.** The notes alone are 95.8 %: the open C alone starts
  multiple-slipping.
- **Each voice's force follows its own string's impedance:** C 2.21, G 1.77, D 1.39, A 1.25 N.
- **The tuning.** A stopped note against an open string is now tuned pure to it (`player.chord_hand`).
  - F3/A3 was 410 c; now 386.5 (pure 386.3).
  - Two stopped notes keep the violin's rule, between pure and tempered: C3/E3 392 c, G3/B3 390 c.
- **Levels.** Each string moves as much as it does alone (within 0.1 dB, except the open C, +1.8 dB).
  - The radiated G3 in B2/G3 is 8 dB under its level alone, and C3 in E2/C3 3.4 dB under.
  - Alone, the open string below rings in sympathy at that note's pitch: G2's second harmonic is G3,
    C2's is C3. In the pair that string is stopped, so the ring is gone. A real cello does the same.
