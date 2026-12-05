# The EQ from our oboe to the players' (2026-12-05)

Step E of [OBOE_TOP_HANDOFF.md](../../../../docs/woodwind/OBOE_TOP_HANDOFF.md). It is an intuition, not a fix:
no EQ goes into the instrument. Script: `scripts/woodwind/oboe_eq.py` (`curves`, `analyse`, `listen`).

## How it is measured

- **Notes:** the 32 notes A#3-F6, each at pp, mf and ff, from three sources:
  - the main oboe, held (`oboe_settle.held_run`, velocity 0, 2/3, 1; the middle 0.4-1.9 s);
  - Iowa (the middle half of each note);
  - Philharmonia (the 1.5 s files' middle half, else the 1 s; pp has 27 notes).
- **Spectra:** the mean power per harmonic over 64 ms frames, each frame on its own f0, up to 16 kHz.
  Each spectrum is normalized to its total harmonic power, so it is a shape and level-neutral.
- **The players' spectrum** is the dB mean of Iowa and Philharmonia.
- **An EQ** is players minus model, per harmonic. It is interpolated in log f, held flat past the last harmonic
  seen in both, and smoothed to 1/3 octave. Harmonics under -70 dB re the total in either spectrum are left out.
- **Residuals** are the rms (dB) of each note's raw per-harmonic difference from a curve, over its harmonics in
  250 Hz-12 kHz. The median over the notes is given.
- **The floor for "uniform"** is the same EQ from Iowa to Philharmonia: two real oboes, two players, two rooms,
  two mics.

## The curves

![the EQ per note, in Hz](curves_hz.png)

![the global and register curves, beside Iowa -> Philharmonia](global.png)

The global curve (players - model), per band, relative to its 250-1000 Hz level, in dB:

| | 1-2 kHz | 2-4 kHz | 4-8 kHz | 8-16 kHz |
|---|---|---|---|---|
| pp | -0.2 | -8.0 | -9.7 | -4.7 |
| mf | +4.1 | -3.8 | **-16.3** | -14.0 |
| ff | +3.7 | -0.2 | **-6.2** | -6.2 |
| Iowa -> Phil, mf | -1.9 | -4.6 | -10.8 | -9.8 |
| Iowa -> Phil, ff | +2.5 | +1.0 | -8.2 | -8.4 |

Per register, 4-8 kHz:

| | low A#3-F4 | mid F#4-C#5 | high D5-F6 |
|---|---|---|---|
| pp | -24.8 | -10.8 | +4.0 |
| mf | -20.8 | -12.0 | -16.5 |
| ff | -8.7 | -2.5 | -6.3 |

The two references differ by about 10 dB above 4 kHz themselves: Philharmonia is much darker than Iowa. Against
Iowa alone (anechoic, like our dry render), the ff curve is only -3.0 dB at 4-8 kHz; at mf it is -11.3.

## How uniform it is

Median residual, dB:

| | per-note curve | register (Hz) | register (harmonic) | global (Hz) | global (harmonic) |
|---|---|---|---|---|---|
| model -> players, pp | 2.6 | 9.0 | 9.8 | 12.8 | 11.3 |
| model -> players, mf | 2.7 | 6.6 | 7.3 | 6.8 | 8.5 |
| model -> players, ff | 3.7 | 6.6 | 7.1 | 6.6 | 8.4 |
| Iowa -> Phil, mf (floor) | 3.3 | 6.8 | 7.6 | 7.1 | 9.0 |
| Iowa -> Phil, ff (floor) | 3.1 | 6.3 | 6.7 | 6.8 | 7.9 |

- **At mf and ff, one curve per dynamic explains the gap as well as one curve explains Iowa against Philharmonia.**
  The rest (about 6.7 dB) is note-to-note detail of the size two real oboes also differ by.
- **The three register curves add almost nothing** at mf and ff (6.6 against 6.7). They help at pp
  (9.0 against 12.8), where the gap depends on the note: our low pp is far too bright (-25 dB needed at
  4-8 kHz) and our high pp too dark (+4 dB).
- **Aligned in Hz beats aligned in harmonic number** at mf and ff, by 1.7 dB. Iowa -> Philharmonia shows the same
  margin, 1.9 dB. In harmonic numbers the registers' drops sit at different places (h 4-5 high, h 10-15 low,
  [curves_harmonic.png](curves_harmonic.png)); in Hz they line up at 2.5-6 kHz.
- **The Hz test can't tell the body from the reed here.** The reed's closing edge has a fixed duration in seconds
  (the inversion: 0.2-0.4 ms in the players, 0.05-0.13 ms ours), so it shapes the spectrum in Hz as a body would.
  The harmonic-number test separates only waveform shapes that scale with the period, like the share of the cycle
  the reed is shut.

## mf against ff: the body or the source

The body is linear, so its EQ is the same at every dynamic. The source isn't.

| ff curve - mf curve, dB re 250-1000 Hz | 1-2 kHz | 2-4 kHz | 4-8 kHz | 8-16 kHz |
|---|---|---|---|---|
| model -> players | -0.4 | +3.6 | **+10.1** | +7.7 |
| Iowa -> Phil (the floor) | +4.4 | +5.6 | +2.6 | +1.4 |

Per register at 4-8 kHz the model's EQ changes by +12.1 (low), +9.5 (mid) and +10.2 dB (high) from mf to ff;
two real oboes differ by 3-6 dB. So:

- **Most of the mf gap is the source.** About 10 dB of the -16 dB at 4-8 kHz goes away between mf and ff. That is
  the reed slamming shut at mf where the players' reed closes softly (OBOE_DEPTH_PLAN.md, the emitter inversion).
- **A part is the same at every dynamic.** About -6 dB at 4-8 kHz at ff, -9 dB in the low register. A body, the
  radiation or the recordings could cause it, or a source fault present at ff too. Against Iowa alone it is about
  -3 dB, within what the two references differ by.
- **The players have 2-5 dB more at 1-2 kHz than we do,** relative to the fundamental's region, at every
  dynamic. That region is the oboe's main formant (about 1.1-1.5 kHz; provisional: model knowledge, after
  Meyer's *Acoustics and the Performance of Music*). It is a fixed-Hz feature and a candidate for the body
  (step 1 below).

## What E says about the plan's steps 1-3

- **Step 1 (the low register's body).** The ff curve leaves -9 dB at 4-8 kHz in the low register against -2.5 in
  the middle, at every dynamic. That is room for something linear in the low register, and the 1-2 kHz deficit
  is another fixed-Hz feature. Step 1 tested the tube's losses
  ([../low_body/README.md](../low_body/README.md)): they don't account for it.
- **Step 2 (a reed law fitted to the players' flow).** The mf -> ff change (10 dB at 4-8 kHz, against 3 dB between
  two real oboes) puts most of the mf buzz in the source. A softer closing is the right target.
- **Step 3 (a player who keeps the reed from slamming).** The same: the gap moves with the dynamic, so a player
  who changes the operating point is aimed at the right place.

## Listening (`listen/`, all dry, -20 LUFS)

The EQ is a time-varying filter: an STFT with 2048-sample frames at 48 kHz (hop 256). Each frame takes the
sounding note's curve, interpolated by velocity between pp, mf and ff, crossfaded over 20 ms at note changes. A
per-note EQ keeps each note's total harmonic power, so it doesn't change the notes' balance.

| suffix | what |
|---|---|
| `_a_rendered` | the main oboe as rendered |
| `_b_note` | each note's own curve |
| `_c_global` | one curve per dynamic |
| `_d_register` | three curves per dynamic |
| `_z_iowa`, `_z_philharmonia` | the players (held notes only) |

- **K. 314:** `k314_b32-47_*` and `k314_b82-90_*`, the main oboe's dry takes (mozart_k314_main1205).
- **Held notes, mf and ff:** A#3, C4, E4, G4, C5, E5 and A5 (`As3_mf_*` ...).
- **Phrases at mf:** `scale_tongued_mf_*` and `phrase_slurred_mf_*` (`oboe_settle.LISTEN_*`).
- **Screened:**
  - The describer reads every held note as a clean `note`, with or without the EQ.
  - The K. 314 audit flags 34 of 132 notes in b32-47 and 20 of 95 in b82-90 as rendered, as before
    (`settle/k314_audit.log`). With the EQ it flags 33-35 and 17-19: the takes' own faults, not the filter's.
  - Each EQ'd held note's 4-16 kHz share lands between Iowa's and Philharmonia's.

What the EQ can't add: the players' breath noise, their vibrato and the note-to-note motion. A 2048-sample
zero-phase STFT filter can also smear an attack by up to ~20 ms. Take (e) of the handoff, the settled candidate
with its own EQ, was not made.

## Reproduce

```sh
uv run python scripts/woodwind/oboe_eq.py curves     # ~50 s on 12 workers
uv run python scripts/woodwind/oboe_eq.py analyse
uv run python scripts/woodwind/oboe_eq.py listen     # ~25 s
```
