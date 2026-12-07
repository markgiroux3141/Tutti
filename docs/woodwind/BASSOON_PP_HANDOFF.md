# The bassoon's pp: a handoff (2026-12-06)

**Goal.** A soft pp that sounds like the reference bassoon: quieter and darker, at the same
breath, without losing the note's register. This is the user's next priority after B3 (decision 9
in BASSOON_PLAN.md).

## Status

- 2026-12-06, leads 1-3 worked (reports/woodwind/bassoon/pp/README.md). None gives the pp.
  - **The target restated.** Grothe's reed-pressure rms is 1.1-1.3 x the breath at both his
    softest and his loudest, so "1.8 against 1.1" is a level fault at every dynamic. What separates
    TinySOL's pp from its ff is the spectrum (pp minus ff: 1 kHz -5.6, 2 kHz -19.1 dB). The model's
    source keeps one waveform at every dynamic (-1.9 / -4.6).
  - **Lead 1, the wall loss** (`--wall grothe`, behind the switch). Fitted to Fig. 2.14 (B♭1's
    first Q 8.5 measured, 32 engine, 10.6 fitted), with the thermal share moved to a shunt (a
    physics fix). The reed pressure comes into Grothe's range (pp / mf / ff 1.26 / 1.44 / 1.60),
    but pp re ff stays -6.0 dB, 2 kHz +17, and whole notes fall 44 -> 34 (G2-B2 octave, loose-lipped
    low notes silent).
  - **Lead 2, the embouchure at the playing dp:** ζ -3..-12 %, small.
  - **Lead 3, the theory:** cones start inverse (DGK 2000). The one route given is a tight lip's
    damping. Probed to Q 0.65 (the firmest human lip): 2 kHz +19 -> +18. Falsified here.
  - **Lead 4** not run (no soft branch). Next: the user's call, with the options in the report.
- 2026-12-06, the hand of God (the user chose decision 10 (a)). The real pp is a non-beating reed:
  it never shuts and swings 0.1 -> 0.6 x S0. Forcing that opening into our loop gives pp -13.7 dB
  re ff and 1-2 kHz +3 / +9 against TinySOL (main -6.3, +10 / +19). The fault is the reed's regime
  at pp, not the tube or the flow law (reports/woodwind/bassoon/pp/README.md).

## Where things stood (2026-12-06, before the leads)

- **The instrument.** `main_bassoon()`, played by `scripts/woodwind/bassoon_b3.py`'s `play`:
  - Fuks & Sundberg's Bn1 breath, pp 1.4-2.2 kPa;
  - Grothe 2015's lips, paired: pp at the largest in-tune force;
  - the reed's volume made up to Grothe's 1.9 cm³ (`bassoon_reed.with_grothe_veq`);
  - the oboe's tongued attack.

  Its run is `reports/woodwind/bassoon/b3/main.json`, with its signals in `main_signals.npz`
  (git-ignored).
- **The fault.** `scripts/woodwind/bassoon_pp_probe.py`, base, on the 7 playable pp notes TinySOL
  has:

  | Measure | Model | Reference |
  |---|---|---|
  | reed-pressure rms / breath | 1.81 | Grothe's softest regimes, the same synthetic reed: ~1.1 (1.1-1.8 kPa at pm 1.3-1.6) |
  | pp re ff | -6.3 dB | TinySOL -16.6 dB |
  | 1k / 2k / 4k bands vs TinySOL pp | +9.9 / +19.1 / +17.6 dB | 0 |

  TinySOL's pp is 14.6 dB darker at 2 kHz than its ff; the model's is 1.9 dB darker. The model's pp
  is a quieter ff.
- **The mechanism.** The reed has no soft regime: it starts and stops at full beating, the conical
  reed's inverse bifurcation. On a falling breath ramp (`ramps.json`) it beats at 1.5-2 x pm right
  down to ~1.3 kPa, then stops.
- **Tried** (reports/woodwind/bassoon/b3/README.md, "pp"):
  - Grothe's global flow parameter `flow_coef` at 0.8, his lowest: a little better (1.61, -7.5 dB,
    2 kHz +14.7).
  - Qr x 0.5: nothing.
  - Sr x 2: brighter.
  - `flow_coef` 0.6 / 0.5, outside his range: soft and dark (0.97 / 0.83, -13.9 / -15.2 dB), but 5 of
    7 notes leave their register. The soft regime is tied to the low register's stability, as in the
    G#2-A#2 octaves.
  - The resonant closed chimneys: heard worse at mf. They're behind `--chimneys`; don't revisit
    them for pp.

## Leads, cheapest first (each checked against the reality anchors below)

1. **The tube's damping at low frequency.** The model's first impedance peaks stand 4-6 dB above
   Grothe's measured B♭1 / F3 (thesis Fig. 2.14, `data/datasheets/grothe_2014_fig2_14_impedance.csv`;
   `bassoon_b3.py passive` prints them). Real tubes lose more than visco-thermal theory: wood, hole
   edges, joints. More loss raises the threshold and shrinks the swing.
   - A loss factor in `bassoon_reed.simulate`'s own loop, fitted so the first peaks match Fig. 2.14.
     That fit is the source; it is not tuned to pp.
   - Then pp, mf and ff again, and the passive pitch.
2. **The embouchure at the working point.** `embouchure()` reads Grothe's Tables 4.1-4.2 at dp = 0.
   At the playing dp (the mean pm - p_reed), qA and pM fall (a1 < 0), which lowers ζ = Zc qA / pM,
   the parameter that set the softness above. Sourced, and cheap.
3. **The theory.** What gives a conical reed a direct (soft) bifurcation? Read
   `cache/woodwind/sources/bassoon/physics/`:
   - dalmont_gilbert_kergomard_2000 (the Helmholtz-motion analogy);
   - kergomard_2016 (idealized conical models);
   - kergomard_2019 (the resonator geometry and the pressure spectrum);
   - guillemain_2004 (a double-reed synthesis model).

   Candidates there: the truncation ratio (the reed's volume), losses, and the reed's damping or
   inertia. Bring the options with numbers.
4. **The attack.** A pp started with the oboe's overshoot may land on the loud branch. Once a soft
   branch exists (1-3), check a gentler tongue: the overshoot is provisional for the bassoon.
5. **Then** `flow_coef` within Grothe's 0.8-1.2, if a lead above restores the register.

## Reality anchors (judge whole notes, all of them)

- **pp re ff:** about -12 to -17 dB, against TinySOL's -16.6.
- **Bands:** pp's 1k-4k within +-5 dB of TinySOL's pp.
- **The reed:** pressure rms / pm 1.1-1.4 at pp (Grothe 2015 Fig. 4a min against Fig. 3a min);
  closed share 0.1-0.45 (Table 1).
- **Unchanged:** the 7 pp notes stay whole; mf / ff no worse (44 / 60 whole notes, `compare`), the
  low register's pitch -31..+25 c.
- **Screen and level:** `describe.py` only from G2 up (it can't read the low register yet); every
  listening file at -20 LUFS (`tone` writes them). Then the user's ear: the ear is final, as the
  chimneys showed.

## Tools

```sh
uv run python scripts/woodwind/bassoon_pp_probe.py base flow0.8      # ~1.5 min a variant, 12 workers
uv run python scripts/woodwind/bassoon_b3.py play --name NAME --jobs 12   # the 60-note grid, ~3-5 min
uv run python scripts/woodwind/bassoon_b3.py compare --runs main NAME
uv run python scripts/woodwind/bassoon_b3.py bands --name NAME       # octave bands vs TinySOL / Philharmonia
uv run python scripts/woodwind/bassoon_b3.py ramp --name NAME --jobs 12   # where notes start / stop
uv run python scripts/woodwind/bassoon_b3.py passive --name main     # impedance peaks vs Petersen, Grothe
uv run pytest tests/woodwind/test_bassoon_reed.py tests/woodwind/test_bassoon.py tests/woodwind/test_bassoon_b3_data.py tests/woodwind/test_bore_impedance.py
```

`play(note, dyn, reed_kw={...})` sets any `BassoonReed` field after the embouchure ('q_scale'
scales Qr). The Python loop runs ~5x slower than real time single-process; the Rust port of this
reed law is the user's call (8d).

## Also open (not this task)

- G2: mf / ff ~80 c flat; mf beats at 4 Hz (an unlocked component at 472 Hz).
- The G#2-A#2 octaves; the stuck D#3 / E3.
- mf / ff +5 dB at 1-2.5 kHz.
- `describe.py` below G2.
