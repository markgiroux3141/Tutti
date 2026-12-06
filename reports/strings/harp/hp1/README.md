# HP1: one string (2026-12-04)

The modal harp string on a **rigid end**, plucked as a harpist does (docs/strings/HARP_PLAN.md).
Regenerate everything here with `uv run python scripts/strings/harp_string_listen.py`
(about 30 s). The WAVs and spectrograms are git-ignored; `listen/manifest.json` is tracked.

## What you are hearing, and what you are not

The output is the **force on the board's end**, the signal the soundboard will be driven by. There
is no soundboard, no box and no radiation yet (HP2), and the body's share of the string's damping
is missing too. So expect:

- a thin, wiry, close sound, darker than a real harp's (the spectral centroid is ~145 Hz for
  string 30, VCSL's C3 ~360 Hz): the body is what lifts the upper partials;
- decays 3-10x too long (below).

This is a check of the string and the pluck, not of the harp. Don't judge the harp by it.

## The files (`listen/`, all at -28 LUFS)

-28, not the project's -20 (`common.LUFS_TARGET`): a plucked note's peak is so far above its
loudness that VCSL's C5 forte clips at -20. Every file in the set is at the same -28.

| File | What | Listen for |
|---|---|---|
| `s30_forces.wav` | string 30 (C#3, 138.6 Hz), 2 / 5 / 9.5 N, **levels as rendered** | the dynamics: the bright edge should grow with force |
| `s16_forces.wav` | string 16 (C#5, 554 Hz), the same three forces | the same, higher up |
| `s30_slip.wav` | slip time 1.2 / 2.4 / 3.6 / 4.8 / 6.1 ms, each step at -28 LUFS | the attack's edge: shortest is clickiest, longest softest |
| `s30_position.wav` | pluck 0.15 / 0.25 / 0.35 / 0.45 / 0.5 of the length from the board | colour: nearest the board thinnest and brightest |
| `ref_vcsl_C3_mf/f.wav` | VCSL concert harp C3 (130.8 Hz) | the real note beside string 30. **A semitone below it: the flat string is C#3, and VCSL has no C#; the discs are HP5.** |
| `ref_vcsl_C5_mf/f.wav` | VCSL C5 (523.3 Hz) | beside string 16 (C#5, 554 Hz) |

Each ladder is one file: the same pluck repeated, a 0.4 s gap, the value stepping. `manifest.json`
holds each step's value and numbers. The ladder's picks go to the Sweep Ear Test page or to chat
(HARP_PLAN.md "Working by ear"). At this stage there is nothing to pick for the colour of the harp:
the ladders show the *direction* each value moves the sound, so the user can say whether they move
it the way a real harp's does.

## Checks run (`tests/strings/test_harp_string.py`)

- **Modal against finite difference** (Bilbao's stiff lossy string, `tutti/strings/violin/fd.py`, the
  same PDE and loss law), released from a triangle: relative RMS difference over 0.5 s at 96 kHz,
  string 45 0.16 %, string 30 0.96 %, string 16 6.3 %. Not round-off (the plan's hope): the FD
  scheme's own numerical dispersion drifts from the exact modes as the partials near its grid's
  limit, so the coarser the grid (string 16: 76 nodes) the larger the difference. That is the FD's
  limit, not the modal string's.
- **The fundamental is exactly the tuned pitch** (the tension is solved with the stiffness in), and
  the partials follow f_n = n f1 sqrt(1 + B n^2) (B ~1e-4 for the gut strings, 4e-4 for the lowest
  wire, 1.5e-3 for the top nylon).
- **Tensions**: strings 16 and 30 give 129.4 and 260.0 N, Chadefaux et al. 2012 Table I's 129 and 260
  (the same computation); the wires land at 374-610 N (Galli's published concert wires: 360-705 N);
  the harp's total is 11.2 kN (Waltham: ~12 kN; Bell's Salvi 9350 N).
- **The pluck against Chadefaux's measured release** (string 30, JASA 131, 2012). Forces in his
  musical range (1.3-8.2 N) give releases of 1.1-6.9 mm, his mean 4 mm sits at 5 N, his largest
  8 mm needs 9.5 N, and at his mean finger speed 2 m/s the kinetic share is 18 % (his 15-37 %).
  **One thing does not hold**: his 15 N peak force with 8 mm largest release. The string's own
  static stiffness (1.2 kN/m at the contact) makes 15 N a 12.7 mm pull, so the larger forces he
  measured include the finger's dynamic part. Render forces up to ~10 N as mezzo-forte-to-forte.
  The finger speed is an input (2 m/s, his mean); whether it should grow with force is open.
- **The measuring tool**: the band-envelope T60 estimator used for the manifest reproduces the
  analytic decay rates of the modal string to 0.1 s (37.3, 25.9, 19.6, 15.0, 11.4, 8.7 s for string
  30's first six partials), so its numbers on the real harp can be trusted to the same degree.

## Against the real harp: what the numbers say

T60 (s) of the first six partials, the band's envelope from 0.15 s after its peak to 30 dB down.

| | n=1 | 2 | 3 | 4 | 5 | 6 | centroid (first 0.5 s) |
|---|---|---|---|---|---|---|---|
| model string 30 (C#3) | 37.3 | 25.9 | 19.6 | 15.0 | 11.4 | 8.7 | 145 Hz |
| VCSL C3 mf / f | 11.0 / 14.1 | 12.0 / 7.9 | 3.5 / 5.1 | 4.3 / 6.2 | 6.4 / 5.5 | 4.4 / 3.1 | 371 / 356 Hz |
| model string 16 (C#5) | 11.0 | 7.5 | 5.5 | 4.0 | 2.9 | 2.1 | 572 Hz |
| VCSL C5 mf / f | 4.1 / 6.0 | 4.6 / 1.4 | 1.2 / 1.9 | 1.0 / 1.0 | 1.1 / 1.4 | 0.7 / 0.8 | 538 / 700 Hz |

The model's decays are 3x (the fundamentals) to 5-10x (the upper partials) too long: expected with
no body. The body's damping, and the energy the strings give the board, are what HP2 and HP3 add.
The real notes' decays do not fall smoothly with partial number (the body's modes, the second
polarization's beating): another thing the body will supply. HP1 is not judged by these numbers;
HP4 is (decays per register within ~30 % of VCSL's).

## What this does not yet have

- the clamped end and the axial coupling (phantom partials, the glide: HP3);
- the second polarization as its own string mode (the plane's share is a cos(angle) here);
- the wound strings' damping (a guess: eta_E 2e-3; the bass strings decay for minutes on a rigid
  end, because only the air damps them);
- discs and pedals (HP5): string 30 plays only its flat pitch.
