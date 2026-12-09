# Tchaikovsky, Violin Concerto, Op. 35, on our violin (2026-12-09)

Passages of the solo part (`data/scores/tchaikovsky/violin_concerto/solo_violin.ly`, converted
from Mutopia 466) played by `scripts/strings/violin_tchaikovsky.py take PASSAGE`. Each take:
`<name>.wav` (dry, fixed playback level), `<name>_plate.wav`, `.json` (each note's motion, the
timing), `.png`, `_signals.npz`. `listen/`: the plate files at -20 LUFS for the ear.
Seed 1, Elman's timing rules, the bowing plan's directions. Tempi are provisional (the
typesetter's hidden marks, or model knowledge).

| take | passage | Helmholtz / settled in 90 ms | heard |
|---|---|---|---|
| `canzonetta` | II bars 12-34, con sordino, 56 bpm | 96 / 95 % | not yet |
| `bagpipe` | III bars 368-392, 155 bpm: double stops over the open D, octaves, the run to E7 | 55 / 71 % | the short dots as détaché (the default) |
| `bagpipe_spicc` | the same, the short dots as spiccato (`--dots spicc`) | 48 / 62 % | not yet |
| `ab_drone_detache`, `ab_drone_spicc` | III bars 368-371 only | 19 / 41 %, 16 / 38 % | "a lot cleaner" than the stopped staccato (deleted) |
| `theme` | I bars 28-35, the first theme, 80 bpm | 95 / 93 % | not yet |
| `theme_white` | the same with the timing's random part, white (`--timing-noise white`, 8 % a note) | 93 / 90 % | not yet |

The ear and the slip counter disagree on the fast double stops: the stopped staccato, détaché and
spiccato all scored 12-19 % Helmholtz on bars 368-371, yet détaché and spiccato sounded "a lot
cleaner" (the user). The first bagpipe take played the edition's dots as on-string staccato,
whose stop can't fit a 0.1 s note, and put the drone's D4 on the G string; both are fixed in the
script. Left: the short strokes still spend about half of each note turning at a sustained
note's force (the player's turn and force on short strokes, untried).
