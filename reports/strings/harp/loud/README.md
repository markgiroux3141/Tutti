# The loud window: the air's quadratic drag and tension modulation (2026-12-05)

From the reference analysis's first call (`../reference/README.md`, "A deeper simulation" 1-2).
**The default since the user's verdict (2026-12-05: "it does sound better, so make it the
default")**: `coupled.perform(loud=loud.Loud())`; `loud=None` is the linear harp, kept for the
engine's checks. The listening set below was deleted after the verdict (its manifest stays); the
next question, the tone, is in `../timbre/README.md`.

## What it is (`tutti/strings/harp/loud.py`)

At the finger's release the string stays out of the coupled harp for its loud first moments.
It runs on its own modes, each at its coupled item's complex frequency (the string's loss plus
the body's share). Two forces act on it:

- **the air's drag at large amplitude**, -1/2 rho C_D d |v| v (Morison's form; C_D 1.5,
  provisional: a cylinder in oscillatory flow, 1.2-2);
- **the tension's rise** from the stretch, E A / 4 sum k_n^2 q_n^2 (Kirchhoff-Carrier). It
  raises every mode's pitch while the note is loud.

Its end and axial forces drive the body as the finger's do. When the drag falls under 3 % of
the linear losses, the string goes back into the harp (0.4-0.7 s in the treble, up to 2 s in the
middle at f). Numerics:
- a symplectic split (half kick, the exact linear step, half kick), so the tension's energy
  doesn't drift;
- 48 kHz agrees with 96 kHz;
- ~10-30 s a note, as before.

Checks (`tests/strings/test_harp_loud.py`, 5 tests, ~10 s):
- with both forces off it is the linear modes, exactly;
- lossless with tension only, energy is kept within 0.2 %;
- one mode's pitch rise matches the Duffing estimate, 3 E A k^2 a^2 / (32 T), within 5 %;
- the drag grows with amplitude and is nearly linear 10x smaller.

The analysis's glide probe overstated the glide ~1.3-2x: it squared the peak amplitude, where
the mean tension needs half that.

## What it does: all 47 strings at p and f against the references

Partial 1, dB re its 0-50 ms level, register medians, slices 50-200 ms / 0.2-0.5 / 0.5-1 /
1-2 s (`registers_cd1.5.json`; per note: `probe_cd1.5.json`).

At f:

| register | linear model | loud window | TU ff | RWC F |
|---|---|---|---|---|
| top | -3 / -12 / -27 / -49 | -3 / -16 / -32 / -56 | -9 / -22 / -41 / -59 | -6 / -20 / -41 / - |
| upper | -2 / -5 / -14 / -27 | -4 / -12 / -22 / -36 | -8 / -22 / -33 / -46 | -3 / -13 / -24 / -34 |
| upper-middle | -1 / -5 / -10 / -18 | -3 / -8 / -16 / -27 | -6 / -14 / -20 / -30 | -2 / -12 / -17 / -26 |
| middle | -1 / -4 / -8 / -13 | -2 / -6 / -12 / -20 | -3 / -8 / -15 / -17 | -3 / -10 / -16 / -22 |
| low middle | -1 / -4 / -6 / -11 | -1 / -5 / -10 / -16 | -4 / -8 / -10 / -15 | -2 / -6 / -11 / -15 |
| wound | +1 / 0 / 0 / -1 | +1 / 0 / 0 / -2 | +2 / 0 / 0 / -2 | +2 / +1 / -1 / -3 |

At p:

| register | linear model | loud window | TU pp | RWC P |
|---|---|---|---|---|
| upper | -1 / -6 / -14 / -27 | -2 / -8 / -17 / -31 | -3 / -11 / -22 / -29 | 0 / -6 / -14 / -28 |
| upper-middle | -1 / -5 / -10 / -18 | -1 / -5 / -12 / -22 | 0 / -4 / -7 / -16 | -1 / -4 / -9 / -16 |
| middle | -1 / -4 / -8 / -13 | -2 / -4 / -9 / -16 | -1 / -4 / -10 / -14 | -1 / -5 / -10 / -19 |

- **At f** every gut and nylon register moves most of the way to the references. The upper,
  upper-middle and low middle now sit on RWC; the top and middle are still a few dB slow in the
  first half second. The wound strings, heavy, hardly change, as in the references.
- **At p** most registers stay within the references' spread. In the upper-middle the window
  makes p 2-4 dB too fast at 0.5-2 s: the real harp's p and f differ by more than the drag alone
  gives.
- **The glide** (cents, f; real TU / RWC):
  - top: +2.1 against +1.3 / +2.0;
  - upper: +2.0 against +0.7 / +4.1;
  - upper-middle: +1.4 against +4.3 / +4.9;
  - middle: +1.4 against +5.9 / +8.6;
  - low middle: +1.1 against +9.6 / +9.2;
  - wound: +4.4 against +13.8 / +11.7.

  It is right in the treble and 3-8x short from the upper-middle down. At p, 0 as real.

## Why the glide is still short: two measured causes

1. **The gut is ~2x stiffer than the config's.** The inharmonicity B = E I k^2 / T, fitted on
   every note, is robust in rooms (the analyser's validation: within 5 %). On the model's own
   notes the analyser recovers the config's B within a few %. The real gut strings 17-33 give
   1.6-2.4x the model's on TU Berlin and RWC, and VCSL (another make) agrees. The wound strings
   give 1.0x; the nylon has too few partials. So either the gut's E is ~2x the config's
   2.9-3.4 GPa (Le Carrou 2006 Tab. 7.1, from Bell & Firth's gut on another harp), or these
   harps' gut is thicker. The glide grows with E A: 2x on the gut.
2. **From the upper-middle down the real f plucks are bigger than the model's.** After 1, the
   glide still asks for ~1.2x the amplitude in the upper-middle, 1.4-1.7x in the middle, ~2x in
   the low middle and ~1.7x on the wound strings. The matched levels say the same: the model's f
   is 10-25 dB under TU's ff from the middle down, and level with it in the treble. The model
   uses one f gesture (grip 10 N) for every string, and Chadefaux measured only string 30. A
   bigger pluck there also speeds the early decay (more drag), which the middle still needs, and
   leaves p alone.

## Listening (`listen/`, -28 LUFS, each excerpt matched)

`string10_B5_loud_window.wav`, `string17_B4_...`, `string25_A#3_...`. In each file, in order:
1. model f, linear;
2. **model f with the loud window**;
3. TU Berlin ff (anechoic);
4. RWC F (a room);
5. model p, linear;
6. model p with the loud window;
7. RWC P.

Listen for:
- 2 against 1: the loud note's first half second falls away like 3-4 instead of hanging on;
- 2's start a hair sharp, settling (a few cents: subtle);
- 5 against 6: nearly the same.

## A reproducibility note

The harp's renders depend on the BLAS thread count at -40 dB (string 17 f: max 3.5 % of the
peak). The reference renders were made with `OPENBLAS_NUM_THREADS=2`, so these were too; at 4
threads they differ in that last part. Pinning the coupled build's threads would make renders
reproducible from (code, settings) alone. Not done here.

## Your calls

1. **The loud window as the default** (C_D 1.5), after listening. My pick: yes. It is the
   largest step toward the references found so far at f, and it leaves p nearly alone.
2. **The gut's stiffness:** E x2 on the gut strings (design: fitted to the references'
   inharmonicity, three harps), keep Le Carrou's values as the replica, or ask for the Camac's
   string gauges first. It changes the partials' stretch, the glide and the bending loss.
   Renders change.
3. **The f pluck by register:** a grip (or slide) for f that grows from the upper-middle down,
   fitted to the glide and the early decay together (several checks), inside Chadefaux's
   measured forces (up to 15 N). The p and mf gestures stay. My pick: after 2, since the glide
   fit depends on E.

## Commands

| what | command | time |
|---|---|---|
| the window's checks | `pytest tests/strings/test_harp_loud.py` | ~10 s |
| all strings with the window, against the references | `OPENBLAS_NUM_THREADS=2 python scripts/strings/harp_loud_probe.py --c-d 1.5 00 0 1 ... 45` | ~30 min |
| the register medians | `python scripts/strings/harp_loud_probe.py --c-d 1.5 --registers` | ~2 s |
| the listening set | `python scripts/strings/harp_loud_listen.py` | ~20 s |
