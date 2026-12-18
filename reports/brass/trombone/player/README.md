# The trombone's player: the listening set

`scripts/brass/trombone_play.py listen` -> `listen/<phrase>.wav` (and `_plate.wav`): the player
(`tutti/brass/trombone_player.py`, `Habits()`: the trumpet player's drift at degree 0.5) on the
steepened bore (`nl` 1), heard 45 degrees off the bell's axis (the user's point), 48 kHz,
-20 LUFS each file. `listen_plain/` holds the screens of the same phrases with nothing random
(`--plain`; not for the ear). `screen.json` has each note's pitch over its middle and the
slide-legato joins measured as Lisboa et al. 2023 measured trombonists.

| phrase | what to hear |
|---|---|
| `legato_scale` | B flat major slurred up and down: the slide under a soft tongue, natural slurs where the partial changes against the slide |
| `legato_melody` | a lyrical line, slurred, mp |
| `far_legato` | slurs between first and fifth position on one partial (Lisboa's transitions) |
| `lip_slurs` | lip slurs in first position, mf then p |
| `detached` | the scale tongued: the slide in the gaps |
| `far_moves` | first to seventh and back, tongued, quick: the notes shortened so the slide can move |
| `gliss` | glissandi: B flat 2 down to E2, F3 down to C3 and back |
| `pedals` | B flat 2, then the pedals B flat 1, A1, G sharp 1, B flat 1 at f, back to B flat 2 |
| `top` | first position's partials to F5 tongued at f, then slurred down |
| `soft_top` | F4 to C5 at p, tongued up, slurred down |
| `dynamics` | F3 swelled pp to ff and back, then F3-B flat 3 at p and at f |

Questions for the ear: the slide's moves (too quick, smeared, clean), the legato, the natural
slurs, the glissandi, the pedals, the top, the player's drift (half the trumpet's measured
amounts).

Lisboa et al. (SMC 2023), bass trombonists in orchestral legato: transitions over the slide
98 ms, energy index 0.59; over the valve 60 ms, 0.66 (`legato.json`: the soft tongue's ease
swept; 0.8, the trumpet's fitted, kept).
