# The harmonic glissando under the two fingers (2026-12-12)

Why a cut moved the harmonic glissando of `data/scores/sketches/violin_articulations_2.ly`
(bar 7) by 12 dB: docs/orchestration/COMPOSER_APP.md "The harmonic glissando's 12 dB". A take
that holds a col legno battuto or a snap pizzicato plays every finger as the clamp; any other
take plays the pad (docs/strings/FINGER_PLAN.md). The whole sketch holds both strokes, the piece
a cut makes from the glissando on holds neither.

Made by `uv run python scripts/strings/composer_hgliss.py listen` (the levels:
`... composer_hgliss.py table`). 48 kHz, each file at -20 LUFS, seed 1.

| file | what |
|---|---|
| `bar7_pad.wav` | bar 7 alone (the harmonic glissando, then the fingered tremolo), the pad: what a piece without a battuto or a snap plays |
| `bar7_clamp.wav` | the same performance (the same controls to the sample), the clamp: what the whole sketch's take plays there |
| `sketch_pieces.wav` | the sketch as the window plays it: three pieces, the glissando (at 20 s) on the pad |
| `sketch_one_take.wav` | the sketch as one take: the clamp throughout |

The glissando's level, dB re 1 Pa, 0.05 s after its onset to its end (the frozen instrument):

| | seed 1 | seed 2 | seed 3 | mean |
|---|---|---|---|---|
| the whole take: the clamp (as played) | -60.6 | -59.1 | -58.5 | -59.4 |
| the whole take made to play the pad | -54.7 | -49.2 | -52.8 | -52.2 |
| the piece from the glissando: the pad (as played) | -48.0 | -49.9 | -48.3 | -48.7 |
| the piece made to play the clamp | -54.5 | -55.3 | -56.6 | -55.5 |

The piece with the whole take's controls over the note, on the pad: -54.7 dB (the whole take
on the pad: -54.7); without the player's variation -57.2 against -57.2. So the finger model is
7 dB and each take's own performance of this fragile note the rest; nothing is carried from the
earlier notes.

To listen for: which glissando is the violin's (the two bar files), and whether the difference
matters in the phrase (the two sketch files). The choice that follows is COMPOSER_APP.md's open
call 10. Unheard.
