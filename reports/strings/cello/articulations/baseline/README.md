# The cello's articulations, as the violin built them (baseline, 2026-12-08)

Every articulation the violin built, played through `cello.playing()` with the violinist's
constants (none refitted for the cello), each on an invented phrase in the score's marks
(`scripts/strings/cello_articulations.py baseline`, `violin_meditation.play(instrument="cello")`),
seed 7. `baseline.json` has every note's motion and the measures; `takes/` the takes at the fixed
playback level with their analyses; `listen/` -20 LUFS copies (dry). This is the screen, not a
listening folder: the groups' folders come as each is built.

Helmholtz: S08's classes on the cello's classifier (`cello.classify_motion`); a tremolo note by its
strokes, a trill by its notes, a harmonic by its sound (`harmonicity`'s "speaks"), a spiccato by its
contact's force peak, a plucked note always "decaying". Rough frames: `cello_texture.periodicity`
under 0.95 (the cello's ordinary phrases 13-25 % in session 7, URMP's cellists 34-81 %).

| Take | What it plays | Runs? | Helmholtz | Rough | The articulation's own measure | Verdict |
|---|---|---|---|---|---|---|
| ordinary | C major line, slurred pairs, mf | yes | 12 / 14 | 40 % | | the reference phrase |
| tremolo | G2 D3 A3 E4 half notes, mf | yes | 0 / 4 notes (0 % of strokes) | 98 % | 12.4-12.7 strokes/s, swing 5.8-13.6 dB | **wrong**: every stroke multiple-slips (the violin's force x 3) |
| tremolo_pp | the same, pp | yes | 0 / 4 | 83 % | 13.7-13.9 /s | **wrong** as above; the rate falls with the dynamic, the cellist's rises |
| trill | D3 G3 C4 F4, whole tone, mp | yes | 4 / 4 | 55 % | 12.7-12.9 notes/s | works; rate the violinist's (the cellist's 14.0) |
| trill_minor | semitone trills | yes | 4 / 4 | 38 % | 12.6-12.8 /s | works, as above |
| staccato | the line in eighths, each its own bow | yes | 2 / 14 | 52 % | 0.37 s apart, fall 84 ms, end -22 dB | **wrong**: multiple slipping, the end too high |
| martele | quarters at f | yes | 5 / 8 | 33 % | fall 284 ms | partly; no cellist's martelé to fit |
| accent | accented quarters | yes | 14 / 14 | 34 % | | works |
| portato | dots under slurs of four (a louré) | yes | 10 / 14 | 27 % | | works mostly |
| double_stops | open fifths, sixths, thirds | **crashed** -> fixed | 6 / 8 (top voice) | | | the crash: `ATTACK_STRING` indexed by the bow's tilt between strings (fixed: the more demanding string's factor); each voice judged in step 3 |
| chords | rolled 3- and 4-note chords, f | **crashed** -> fixed | 4 / 4 | | | as above |
| harmonics | natural: C3 G3 D4 A4 E5 A5 | yes | speaks 4 / 6 | 5 % | C3, G3 (n = 2 on the C and G) don't speak (share 0.70-0.75) | **partly**: the low strings' octave harmonics fail |
| artificial | E5 F#5 A5 C6 | yes | speaks 4 / 4 | 4 % | | speaks, but with the violinist's stretch (a fourth over a stop two octaves down): a cellist needs the thumb (step 8) |
| ponticello | the line, sul pont. | yes | 0 / 14 (multiple) | 44 % | centroid x 1.77, h1 -13 dB, floor +4 dB vs the ordinary phrase | as the violin's (it multiple-slips there too); the place is the violin's 8 mm |
| tasto | the line, sul tasto | yes | 10 / 14 | 42 % | centroid x 1.04 | **wrong place**: the violin's 62 mm is *nearer* the bridge than the cello's ordinary 72 mm |
| flautando | the line, flautando | yes | 3 / 14 | 48 % | centroid x 1.11 | **wrong**: the same 62 mm, light and fast: multiple slipping |
| mute | con sordino | **no** | | | | not built: `cello.simulate` has no mute (the violin's is fitted through its own body) |
| spiccato | eighths, ~2.8 a second | yes | 4 / 14 | 61 % | fall 259 ms (the cellist's 108) | **wrong**: the violin's bow (60 g, its balance and hair) on cello strings |
| spiccato_fast | eighths at 4 a second | yes | 0 / 28 | 69 % | | **wrong**, as above |
| ricochet | four notes a throw | yes | 0 / 16 (6 never touch) | 70 % | | **wrong**: the violin bow's throw |
| pizz | a walking line | yes | (plucked) | 50 % | | runs; the refit on the new body is step 6 |
| lh_pizz | left-hand plucks on open strings between bowed notes | yes | bowed 4 / 4 | 59 % | | runs |
| slides | `port` shifts, one with `sul:D` | yes | 6 / 6 | 33 % | | works |
| sul_string | the line marked `sul:G` | yes | 5 / 5, all on the G | 19 % | | works since `player.STRING_NAMES` (before it, `sul:G` would have put the line on the cello's C string) |

What the baseline asks of the next steps, in the handoff's order:

- **Step 2 (notation):** the tremolo's force (x 3 is the violin's fit; the cello's every stroke
  multiple-slips) and rate by dynamic; the trill rate (14.0); the staccato's stop.
- **Step 3:** each voice of a double stop judged on its own string.
- **Step 4:** sul tasto and flautando at the cello's distances (fitted to the cellist's 2 sul tasto
  phrases); the octave harmonics on the C and G strings; the mute on the cello's bridge.
- **Step 5:** the cello's bow (mass, balance, hair) for spiccato and ricochet.
- **Step 6:** the pizzicato refit.
- **Step 8:** the thumb position for the artificial harmonics.
