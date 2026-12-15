# K. 622 on a deep (shell) reed beside today's clarinet: the quick test

2026-12-14, ledger C-010 to C-012 in `docs/woodwind/CLARINET_DEEP_REED_PLAN.md`. The user's question: "is
there a quick way to test if the deep reed would add anything here?" Nothing in the package changed;
today's clarinet is the clarinet.

**Heard (the user, 2026-12-14): "nope.. it's worse. It's buzzy sounding. The original is much better. I
think we don't need deep reed for this instrument." The shell reed is falsified by ear; the deep reed is
closed for the clarinet.**

## What was built

A clarinet reed as a shell, on today's tube, played by today's player:

- **The reed** (`scripts/woodwind/clarinet_reed_shell.py`): a single reed closing on a rigid lay is one
  half of the double reed's symmetric pair (the lay is the mirror plane), so the oboe's and bassoon's shell
  engine runs it with no engine change. Geometry and material: Avanzini & van Walstijn 2004, Table I (a
  Plasticover reed on a Bundy lay). Fitted to Dalmont, Gilbert & Ollivier 2003's measured flow (Fig. 8):
  7 cm³/s rms over 0.5-6 kPa (their peak 330). Design values from that fit: thickness x 1.3, the edges at
  0.6 of the centre's thickness.
- **On the tube** (`scripts/woodwind/clarinet_shell_play.py`): today's designed bore, fingers, tongue and
  breath noise, the Rust shell loop. The lip at 12 mm from the tip, the tip opening 0.5 mm (design:
  searched; Dalmont's embouchure 0.64 mm left the chalumeau's p silent), a viscous pad behind the lip line
  at 3e4 Pa s/m (design: searched; a pad of Gazengel 2007's measured strength under the lip pinned the reed
  and every note was silent). One embouchure for the whole range.
- **The same take on both reeds** (`scripts/woodwind/clarinet_shell_k622.py`): the notes, fingers, tongue
  and the breath's shape are today's player's. Each note's breath is carried over by level (1 260 held
  notes on both reeds), so both takes play the same dynamics.

Provisional, to be clear about it: the lip force the fit lands on is 9.5 N (high for a player), the pad's
strength is a quarter of the measured lip's, and nothing is per note.

## The files

**The fifteen files to hear are copied alone into `listen/`.** Each pair is the same take,
loudness-matched at -20 LUFS (`_plate` versions and plots beside them in this folder).

| passage | without the tongue | as printed (tongued) |
|---|---|---|
| II bars 1-8 (the Adagio) | `k622_II_b1-8_gentle_today.wav` / `..._shell.wav` | `k622_II_b1-8_printed_today.wav` / `..._shell.wav` |
| I bars 57-64 (the theme) | `k622_I_b57-64_gentle_today.wav` / `..._shell.wav` | `k622_I_b57-64_printed_today.wav` / `..._shell.wav` |
| I bars 134-140 (the quick passage) | `k622_I_b134-140_gentle_today.wav` / `..._shell.wav` | `k622_I_b134-140_printed_today.wav` / `..._shell.wav` |

Held notes, to hear the tone alone: `held_G3_...wav`, `held_A4_...wav`, `held_G5_...wav` (written notes;
each file is mf today, mf shell, ff today, ff shell).

## What the screen says

**The takes** (`screen.json`):

| take | notes in tune | median abs cents (today / shell) | beyond 15 c | holes at joins | audit |
|---|---|---|---|---|---|
| Adagio, no tongue | 25 of 25 both | 12.2 / 4.2 | 7 / 3 | 2 / 2 | clean / clean |
| Adagio, printed | 25 of 25 both | 11.0 / 3.6 | 6 / 3 | 1 / 1 | clean / clean |
| theme, no tongue | 37 of 37 both | 6.9 / 2.7 | 0 / 7 | 1 / 1 | clean / one B4 drops out 50 ms |
| theme, printed | 37 of 37 both | 6.3 / 2.9 | 0 / 8 | 1 / 1 | clean / the same B4, 60 ms |
| quick, no tongue | 105 of 105 both | 2.8 / 8.4 | 1 / 7 | 5 / 5 | clean / clean |
| quick, printed | 105 of 105 both | 3.1 / 8.4 | 4 / 7 | 2 / 2 | clean / clean |

- The holes are the same slurs on both reeds (C6 to D5, A5 to C5, G4 to F5, G4 to B4 / C5: across the break
  and leaps down in the clarion), as deep (22-30 dB), and 10-50 ms longer on the shell reed (the Adagio's
  C6 to D5 130 ms against 100). **The break's hole is not the reed's.**
- **Breath starts are slower on the shell reed.** From silence it needs 1.3-2 times today's time to speak
  (a quick start on C5 335 ms against 170) and one draw in eight is 200-270 ms later still. With its own
  practised leads, then rehearsed inside each passage, the Adagio's starts land within 49 ms; in the theme
  two entries after short rests (bar 59's F5, bar 60's C5) are still 231 and 204 ms late: the rest is
  shorter than the reed's time to speak. You will hear those two.

**Held notes on both reeds** (reports/woodwind/clarinet/deep_reed/shell/):

- Pitch: the shell reed sits within 1-3 cents of today's on every note, without retuning.
- Dynamic range: the same within 1-3 dB (the loud end 0.7-2.6 dB short at 5.8 kPa; the soft end equal or
  softer on 17 of 20 notes). It needs 0.2-0.8 kPa more breath to start.
- Written B4 speaks as a held note on the shell reed (today's does not inside 1 s), but slowly.
- Tongued attacks, time to 90 % of the level, today / shell, three draws each (`attacks.json`):

  | written | mf | f |
  |---|---|---|
  | E3 | 62 / 90 ms | 81 / 60 |
  | C4 | 44 / 54 | 58 / 43 |
  | A4 | 26 / 32 | 36 / 24 |
  | B4 | 103 / 216 | 204 / 382 |
  | C5 | 89 / 210 | 140 / 74 |
  | G5 | 70 / 132 | 108 / 55 |
  | C6 | 63 / 112 | 85 / 46 |

  At f the shell reed is about twice as fast from C5 up; at mf it is 1.2-2.4 times slower. The player's
  clarion attack is 14-29 ms (C-001): neither reed reaches it.
- Tone against the Iowa clarinettist (`tone.json`; ours minus Iowa's, median dB in 1.5-4 / 4-8 / 8-16 kHz;
  distance: rms dB over 12 harmonics and four bands):

  | | today | shell |
  |---|---|---|
  | chalumeau mf | +7.4 / +1.4 / -3.6, distance 9.7 | +1.8 / +2.1 / -5.4, distance 8.3 |
  | clarion mf | +1.0 / +1.8 / -9.4, distance 7.3 | -5.9 / -0.4 / -9.9, distance 9.2 |
  | all notes mf | distance 8.8 | distance 9.0 |
  | chalumeau ff | +5.8 / +1.6 / -7.5, distance 7.6 | +3.7 / +10.1 / +12.0, distance 7.3 |
  | clarion ff | +1.2 / +2.0 / -14.1, distance 9.0 | -0.5 / +7.1 / +11.8, distance 13.0 |
  | all notes ff | distance 8.6 | distance 10.7 |

  At mf the two are equally far from the player (the shell reed nearer in the chalumeau, further in the
  clarion). At ff the shell reed is 10-12 dB over the player above 4 kHz, where today's is 8-14 dB under
  above 8 kHz: it overshoots the top that today's lacks.

**Cost:** a take is about 2.8 x real time on one core (today's about 1 x).

## Reading

On the numbers this quick build is level with today's clarinet, not ahead of it: the same pitch and range,
faster loud attacks, slower soft ones, the same hole at the break, a tone no nearer the player. It has had
one afternoon of fitting and one embouchure for every note; the oboe's gain came from a practised lip and
breath per note, which is not built here. Whether it is worth that work is the ear's call on these files.

## To reproduce

```sh
uv run python scripts/woodwind/clarinet_shell_play.py reed
uv run python scripts/woodwind/clarinet_shell_k622.py levels
uv run python scripts/woodwind/clarinet_shell_k622.py practise
uv run python scripts/woodwind/clarinet_shell_k622.py rehearse
uv run python scripts/woodwind/clarinet_shell_k622.py render
uv run python scripts/woodwind/clarinet_shell_k622.py attacks
uv run python scripts/woodwind/clarinet_shell_k622.py tone
uv run python scripts/woodwind/clarinet_shell_k622.py held
```
