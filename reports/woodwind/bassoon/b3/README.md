# The reed on the bassoon (B3, 2026-12-06)

## Second pass: the defaults, the tone, pp (2026-12-06)

The user chose decision 8 (a) and (b): Grothe's paired lips and the reed's volume made up to his
1.9 cm³. Both are defaults now:
- `bassoon_reed.with_grothe_veq`;
- `Body.reed_channel_m3`;
- `bassoon_b3.py`'s `--lips paired`, with `--no-veq` to switch the volume off.

`main.json` is the first pass's `paired_veq`, reproduced sample for sample. The superseded renders
are deleted.

**The tone, by octave bands** (`bands`). Each band is in dB relative to the note's whole level,
model minus reference, as the median over the whole notes. The references are TinySOL and
Philharmonia's 1.5 s notes. Against TinySOL, `main` is:

| Band (Hz) | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k |
|---|---|---|---|---|---|---|---|---|
| all | +3.5 | +1.9 | +1.3 | -1.4 | +5.4 | +7.7 | +16.4 | +7.2 |
| pp, low register | +4.9 | +1.4 | +0.9 | -1.8 | +7.2 | +19.0 | +19.8 | +8.7 |

- **The closed chimneys: heard worse, not adopted.** They are kept off, behind
  `bassoon_reed.simulate(chimneys=True)` and `bassoon_b3.py --chimneys`, with tests in
  test_bassoon_reed.py.
  - **What they model.** A closed hole is a side tube shut at its far end. The engine has only its
    low-frequency limit, a volume. Petersen 2021 (Secs. V-VI) puts the real bassoon's lack of
    harmonics above ~2.2 kHz down to the closed chimneys' resonances, a "region of rejection" from
    2200 to 3500 Hz.
  - **How.** Each closed hole gets its first quarter-wave mode as a mass-volume branch, with the
    low-frequency volume and the pitch unchanged. It gives Petersen Table II's ten measured chimney
    resonances within 3 %.
  - **Numbers.** The 4 kHz excess went +16.4 -> +1.2 dB, the formants to 527 / 1225 / 1922 / 2860
    Hz, the centroid 855 -> 719 Hz.
  - **The ear.** The user: "no chim is better for sure". Matching the bands didn't make it sound
    more like a bassoon. Its renders are deleted.
- **Negative probes:**
  - Petersen's measured chimney lengths, with chimneys on: worse at 2.5-3.2 kHz.
  - Qr halved: no change.
- **The mf / ff excess, +5 dB at 1-2.5 kHz.** It is not the source. The reed-pressure waveform sits
  inside Grothe 2015 Table 1 on every measure:
  - τc 1.6-3.1 ms (his 0.75-2.8);
  - τc/τ 0.11-0.35;
  - pc -3.4..-12.6 kPa;
  - |pc/po| 1.9-6.7;
  - the reed pressure's centroid 330-525 Hz, at the dark end of his 380-1000 Hz.

  It is not the tube's damping either: above 600 Hz our impedance peaks stand as high as, or lower
  than, his measured B♭1 / F3 (Fig. 2.14). Our radiated centroid is 2.06 x the reed pressure's;
  Grothe's ranges give ~1.5 x.
- **G2** (the user: "mf beats, pp a semitone too high"):
  - **The pitch.** pp plays -17 c, mf -80 c and ff -78 c, against TinySOL's +7. So mf / ff are flat
    and pp sits ~60 c above them. The lips go 5.1 / 4.2 / 3.3 N (Grothe's in-tune range); his
    bassoons stay in tune over it, ours drops ~60 c.
  - **The beating.** G2 mf has a component at 472 Hz that isn't locked to the note: 5 dB under the
    strongest harmonic and 4 Hz off the 5th, so the level wobbles 5 dB at 4 Hz. This is two
    oscillations at once, near the hole lattice's ~500 Hz cutoff. TinySOL's G2 has none (-25..-33
    dB).
- **pp** (`scripts/woodwind/bassoon_pp_probe.py`). The pp notes TinySOL has, Bb1-F3, 7 of them
  playable.

  | Variant | Whole | prms / pm | pp re ff (TinySOL -16.6 dB) | 1k / 2k / 4k vs TinySOL pp |
  |---|---|---|---|---|
  | base | 7/7 | 1.81 | -6.3 dB | +9.9 / +19.1 / +17.6 |
  | flow 0.8 (Grothe's global flow parameter, his lowest) | 7/7 | 1.61 | -7.5 | +9.0 / +14.7 / +14.3 |
  | Qr x 0.5 | 7/7 | 1.80 | -6.3 | +9.6 / +19.0 / +17.3 |
  | Sr x 2 | 7/7 | 1.77 | -5.7 | +9.1 / +20.6 / +25.8 |
  | flow 0.6 (sensitivity, outside his range) | 2/7 | 0.97 | -13.9 | -1.4 / -7.7 / -12.5 |
  | flow 0.5 | 2/7 | 0.83 | -15.2 | -9.8 / -13.1 / -16.2 |

  - The model's reed starts and stops at full beating. On a falling ramp it beats at 1.5-2 x pm
    until it stops at ~1.3 kPa. Grothe's softest regimes, on the same synthetic reed, run at a
    reed-pressure rms of 1.1-1.8 kPa from pm 1.3-1.6 kPa: ~1.1 x.
  - Less flow (a smaller embouchure parameter ζ = Zc qA / pM) softens and darkens, as the theory
    says. Past Grothe's range, though, the low notes leave their register (octave). The soft
    regime and the register's stability are tied, like the G#2-A#2 octaves. Next:
    docs/woodwind/BASSOON_PP_HANDOFF.md.

## First pass

`scripts/woodwind/bassoon_b3.py`. Plan: docs/woodwind/BASSOON_PLAN.md B3 (decision 7 = (a)).

Every chart note, Bb1-F3, is played at pp / mf / ff on `main_bassoon().bore(reed=True)` with
`bassoon_reed.simulate`. The notes are 1.5 s long, and each is judged whole: four windows of the
sustain from 0.5 s on.

## The data (new, in `data/datasheets/`, each with a provenance sidecar)

| File | Source | How it was read |
|---|---|---|
| `grothe_2015_fig3_fig4.csv` | Grothe 2015 Figs. 3-4: mouth pressure, lip force, reed-pressure rms and mean flow, per note Bb1-D5. Five bassoon-bocal pairs, each with its mean and its in-tune range. | Vector, from the PDF's drawing stream (`digitize_grothe_2015.py`). Exact to the drawing. Cross-checked against the polylines (4e-5) and against the paper's text (flow max 4.25e-4 against "up to 4.5e-4"; Bb1-E2 2.3e-4 against 2e-4). |
| `grothe_2014_fig5_28_intonation.csv` | Thesis Fig. 5.28: a musician's tuning per note without lip corrections, re A4 = 443 Hz, and the literature's sharp / flat notes | Vector (`digitize_grothe_2014.py`) |
| `grothe_2014_fig2_14_impedance.csv` | Thesis Fig. 2.14 (e, g): measured and computed input impedance of his bassoon's Bb1 (all holes shut) and F3 (all open) | Vector (`digitize_grothe_2014.py`) |

Tests: `tests/woodwind/test_bassoon_b3_data.py`, which checks the data's completeness and the papers'
stated values.

## The player

- **Breath**: Fuks & Sundberg Bn1 (Table A7). The up and down arpeggios are averaged, as for the
  oboe's Ob1.
- **Lips**: Grothe 2015 Fig. 3(b), averaged over his five bassoons.
  - `mean`: his mean markers at every dynamic.
  - `paired`: pp at the largest in-tune lip force, mf at the mean, ff at the smallest. Grothe's
    own pairing: thesis Fig. 5.27 plays the pianissimo at F_l,max with p_m,min; the lip loosens as
    the breath rises, to hold the pitch.
- **Attack**: the oboe's tongued attack (the tongue lets go once the breath is built, with Fuks &
  Sundberg's oboe overshoot). This is provisional for the bassoon.
- **Fingering**: the chart's open holes, with the whisper pip shut.

## Runs

Whole notes are notes on their own regime in all four windows, out of 60. The last three columns
count, among those whole notes, how many fall in Grothe's measured ranges for each note:

- closed share: 0.1-0.45;
- reed-pressure rms: Fig. 4a;
- mean flow: Fig. 4b.

| Run | Whole | rms c re A440 | rms c re musicians' tendency | Closed in | p_rms in | Flow in |
|---|---|---|---|---|---|---|
| `first` (mean lips) | 31 | 65 | 61 | 23 | 27 | 21 |
| `paired` | 40 | 60 | 55 | 22 | 28 | 22 |
| `paired_veq` (probe: + a lump to Grothe's Veq 1.9 cm³) | 44 | 49 | 54 | 30 | 33 | 19 |
| `paired_sr2` (probe: the blades' Sr x 2) | 45 | 52 | 50 | 26 | 33 | 22 |

Per note (pp mf ff; o = whole note):

```
paired      A#1:..o B1:ooo C2:ooo C#2:ooo D2:ooo D#2:ooo E2:ooo F2:ooo F#2:ooo G2:... G#2:ooo A2:... A#2:... B2:... C3:..o C#3:oo. D3:ooo D#3:.oo E3:..o F3:ooo
paired_veq  A#1:..o B1:ooo C2:ooo C#2:ooo D2:ooo D#2:ooo E2:ooo F2:ooo F#2:oo. G2:ooo G#2:o.. A2:... A#2:... B2:.oo C3:.oo C#3:ooo D3:ooo D#3:o.. E3:oo. F3:ooo
paired_sr2  A#1:..o B1:ooo C2:ooo C#2:ooo D2:ooo D#2:ooo E2:ooo F2:ooo F#2:ooo G2:... G#2:ooo A2:.oo A#2:o.. B2:... C3:..o C#3:oo. D3:ooo D#3:ooo E3:oo. F3:ooo
```

Low-register pitch, B1-F#2, in cents re A440. Grothe's lips are in tune at A443, so +12 c is the
target.

| Run | Range |
|---|---|
| `paired` | +9 to +69 |
| `paired_veq` | -31 to +25 |
| `paired_sr2` | -12 to +51 |

## What the checks say

- **The reed doesn't start at Bn1's pp, but it sustains well below it.** With no tongue, the ramps
  (`ramps.json`) start every note at 2.4-3.2 kPa. Once sounding, every note holds down to
  0.6-0.9 kPa. Bn1's pp is 1.4-1.6 kPa. With gamma 1.5 the static instability begins only at
  dp/pM = 1/(1+2 gamma) = 0.25, and real players start notes with the tongue. Grothe's minimum
  pressures were also found that way: tone started first, then the pressure lowered.
- **Bb1 at pp / mf stays silent** even tongued and with the tight pp lip. It sustains below that
  pressure once started, so this is the start: the oboe's 490 Pa overshoot isn't enough here.
- **On the rise, the low notes start on the twelfth or the octave.** This is the cone's fault again,
  now on the real tube. It is not the tube's peak heights, though. Grothe's measured Bb1 has its
  upper peaks 6.4-9.9 dB above the first; ours are 4.4-8.2 dB. The real tube is more top-heavy than
  ours.
- **The reed pulls the low notes sharp.** They play 6-67 c above the tube's first peak with the
  reed channel in front (`passive`). The upper peaks are stretched (Bb1: f2 = 2.09 f1,
  f3 = 3.23 f1, f4 = 4.35 f1) and drag the regime up. Grothe's Veq lowers f2 and f3 more than f1
  (G2: -13 / -51 / -64 c), which makes the series more harmonic. That is his Fig. 2.15.
- **Our reed's equivalent volume** is the channel in the bore (0.85 cm³) plus the blades' pumping
  (0.32-0.45 cm³ at these lips), about 1.2 cm³. Grothe's is 1.9 cm³, so ~0.6-0.7 cm³ is missing.
  (The plan's "0.5 against 1.9" compared the pumping alone.)
- **Tone.** The measure is the nearest to Grothe's Burg LPC that we have: four formants under
  5 kHz, plus the harmonic centroid. It reads TinySOL's real notes as 531 / 1124 / 1961 / 3395 Hz,
  against Grothe's 540 / 1200 / 1900 / 3100, so it is sound.

  | Run | F1-F4 (Hz) | Harmonic centroid |
  |---|---|---|
  | TinySOL | 531 / 1124 / 1961 / 3395 | 614 Hz |
  | `paired` | 670 / 1427 / 2385 / 3446 | 1279 Hz |
  | `paired_veq` | 550 / 1304 / 2133 / 3100 | 855 Hz |
  | `paired_sr2` | 680 / 1494 / 2518 / 3540 | 1309 Hz |

  `paired` is bright, near the top of Grothe's 580-1500 Hz radiated range. `paired_veq` has
  Grothe's formants within his spread (F3 at its edge). `paired_sr2` is as bright as `paired`: the
  lump's darkening is the lump itself, a compliance at the input damping the resonances above
  ~500 Hz, as Grothe notes. The blades' pumping is frequency-dependent and doesn't do it.
- **Closed share, reed pressure, flow.** The closed share is 0.05-0.31 (Grothe's range 0.1-0.45;
  the low register's mf sits at 0.05-0.10). The reed-pressure rms is 1.6-6.0 kPa (his 1-9). The ff
  flow in the low register is 2.0-2.7e-4 m³/s with the paired lips (his 2.2e-4). The upper notes'
  flow is about half his.
- **The stuck fingerings show up as off-pitch notes**: A2, D3, D#3, E3, and F3 without the lump
  (+139 to +148 c; -0 to -34 c with it). Petersen's upper first-register peaks sit 100-180 c above
  their notes at the bocal (B2 +119 ... F3 +184). Grothe's measured F3 peaks at ~172 Hz against
  Petersen's 194 Hz (another German bassoon, 212 c apart). That questions the targets of the top
  rows. Not pursued: it is decision 6, which you settled.
- **Screening.** `describe.py` reads every note below G2 as "below", TinySOL's real ones included:
  its tracker doesn't reach the bassoon's low register (plan B0's recalibration, open). From G2 up
  it reads TinySOL as "note". On the model it flags G#2-A#2's octaves, warbles in B2 / C3's onsets
  and in C3's pp, and "in-between" on D#3 / E3 and F3 ff. The whole-note regime check used here
  reads all 37 of TinySOL's as-recorded notes as whole notes within +-10 c (held out).

## Speed

- **Python, the real tube** (637 cells, 32 holes): ~5x slower than real time single-process when
  the machine is idle; 9-13x with 10 workers or under others' load (the cone was ~5x).
- **B3's grid** (60 notes x 1.5 s): 90-170 s wall on 8-10 workers. It doesn't need Rust.
- **Rust**, estimated (not measured): `double_reed_run` did 1.9 us a sample on the oboe (~165 cells;
  ~16x over its Python). The bassoon has ~4x the cells, so expect ~7-8 us a sample: ~0.7-0.8x real
  time, ~6-7x over this Python.
- **What a port takes**: one spring law (S ∝ (1 - dp/pM)^gamma) and the no-recovery setting in the
  double-reed loop, plus the Python-agreement test.
- **Where it would matter**:
  - an embouchure search around Grothe's lips (~25 cells x 60 notes x 1.5 s ≈ 2250 s of sound):
    ~3 CPU-hours in Python (~20 min wall on 10 idle cores) against ~30 CPU-minutes in Rust;
  - the tube's refit with the reed in the loop (many such passes);
  - repertoire (K. 191's first movement, ~6 min, one sequential take: ~30 min in Python against
    ~5 min).

## Listening

`listen/` holds the sustains at -20 LUFS (git-ignored): `main_*` and `tinysol_*`. The low notes
aren't screenable until `describe.py` is recalibrated (above).

## Files

- `main.json` (the defaults: paired lips, Veq), `first.json`, `paired.json`, `paired_sr2.json`:
  per note and dynamic, the windows' regimes and f0, the cents, the closed share, the reed-pressure
  rms and the flow.
- `ramps.json`: the up-and-down breath ramps.
- `*_signals.npz`: git-ignored traces (the mouthpiece and reed opening at 12 kHz, the radiated at
  48 kHz).
