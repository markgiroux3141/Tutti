# The bassoon reed's corners: a handoff (2026-12-07)

**Goal.** A reed whose closing and reopening are as round as a real one's, so that the bassoon is
as dark as the real instrument and its brightness follows the dynamic. Physics, not filters. This
is the user's choice after the pp work (decision 10, BASSOON_PLAN.md). The user: "ideally we always
want to get the physics to work". What is learnt here may later retrofit the oboe's tone: the
bassoon has measurements the oboe never had.

## Why the corners

Results so far: reports/woodwind/bassoon/pp/README.md.

- **The real bassoon is dark, and darker at pp.** `bassoon_pp_probe.py --hf` gives the energy
  above each frequency re the whole note, Bb1-F3, median:

  | | > 1 kHz | > 2 kHz | > 4 kHz | harmonic share > 2 kHz |
  |---|---|---|---|---|
  | TinySOL / Philharmonia pp | -26 / -28 dB | -43 / -42 | -52 / -55 | 0.5-0.6 (half breath noise) |
  | TinySOL / Philharmonia ff | -15 / -18 | -29 / -31 | -42 / -41 | 0.75-0.93 |
  | main pp | -13.0 | -24.0 | -42.9 | 1.00 |
  | main ff | -10.5 | -18.6 | -33.7 | 1.00 |

  Our pp is brighter than a real ff. From pp to ff the real bassoon gains ~11-13 dB above 1 kHz;
  ours gains 2.5-5.
- **The brightness is made at the corners.** `bassoon_pp_probe.py --corners`: the windows of
  +-0.3 ms around the reed's shutting and reopening instants cover 7-20 % of the time, and hold
  44-78 % of the reed pressure's energy above 1 kHz (25-51 % of the flow's).
- **The real pp is a non-beating reed.** The hand-of-God test (`bassoon_pp_god.py`): TinySOL's
  pp / ff per harmonic, applied to our ff source, implies a reed that never shuts and swings
  0.1 -> 0.6 x S0. Ours beats 0 -> 1.5 x S0. Forcing that opening into our loop gave pp -13.7 dB
  re ff (TinySOL -16.6), and 1-2 kHz +3 / +9 dB against TinySOL (main +10 / +19). The tube and
  the flow law can make it.
  - **Caveats** (`--harmonics`, harmonics.png): the 'ratio' target divides by TinySOL ff's weak
    harmonics. Its spikes made a "synthetic" sound (the user's ear), and forcing adds a raised
    floor above ~3 kHz.
  - **Missing from every model note:** breath noise (none), the real tone's wander (1-3 dB, 3-6 c
    over 50 ms frames; ours 0.1 dB, 0.02 c), and the steep fall of harmonics above 1 kHz.
- **Ruled out for this:**
  - the reed's resonance damping (Q down to 0.65, the firmest human lip: 2 kHz +19 -> +18);
  - Grothe's flow parameter inside his range;
  - the embouchure read at the playing dp (ζ -3..-12 %);
  - the tube's wall loss. It is fitted to Grothe Fig. 2.14 and right (`bore_impedance.WallLoss`,
    `bassoon_reed.GROTHE_WALL`, `--wall grothe`, off), but it costs 10 whole notes and leaves the
    spectrum's tilt.
  - The theory (Dalmont, Gilbert & Kergomard 2000): a cone's onset is inverse; only a tight lip is
    reported to give a soft one.

## What in our reed is sharp

`tutti/woodwind/bassoon_reed.py`, `simulate`:
- **The blades' contact.** `double_reed.CONTACT_STIFFNESS` 20 x the reed's, "numerics: stiff",
  with critical damping. Real blades land on lip tissue and close from the slit's sides inward.
- **Bernoulli's square root at the flow's reversal**, sign(dp) |dp|^(1/2): an infinite slope at
  dp = 0.
- **The area near closure** is used as is: `BassoonReed.smooth_s` = 0. The engine's rounding
  se = s² / (s + smooth_s S0) exists and is off.
- Grothe's stiffening blades (S ∝ (1 - dp/pM)^1.47) already make the closing gradual
  quasi-statically (B2: half open -> shut ~0.25 ms). The corners remain.

## Steps

1. **The measured edges: Shimizu 1989.**
   - The source: `cache/woodwind/sources/bassoon/instrument/shimizu_1989_vibrations_reed_air_column_bassoon.pdf`
     (.txt beside it).
   - What it holds: the reed opening y(t) and the reed pressure p(t), measured together on an
     artificially blown bassoon (B♭1, all holes shut) and on a cone. The optical detector has
     < 5 µs delay and is flat 10-20,000 Hz, so the edges are real. Figs. 4-5 show the waveform
     patterns (Cn1-1, ...) against the blowing pressure.
   - Digitize Fig. 5 (and any B♭1 trace) as Grothe's figures were (`digitize_grothe_2015.py`
     reads vectors; if the figure is raster, read it from a rendered page). Save under
     `data/datasheets/` with a provenance sidecar and a data test.
   - Measure each trace's closing and reopening times (10-90 % of the opening), the waveform's
     pulses per period, and the pressure's rise time. Compare with ours at his conditions: B♭1, his
     blowing pressure, a lip force giving his rest opening Y0.
2. **Rounding probes**, each behind a switch defaulting to today's. Check them on the cone first
   (`bassoon_reed_check.py cone`), then B♭1 against Shimizu, then the grid.
   - **(a) `smooth_s` > 0**: the area's rounding near closure (exists).
   - **(b) A soft contact**: the lip tissue as the blades' landing (stiffness and damping as
     `BassoonReed` fields; don't edit `double_reed.py`). Sources: Gazengel's lip damping, q_r up to
     1.54 (cited by Karkar, Vergez & Cochelin 2012, web: https://arxiv.org/abs/1202.2562), and the
     clarinet's lip notes in `clarinet.py`.
   - **(c) Kergomard 2016's regularized flow law** (eqs. 46-48: H1 at the beating limit, H2 at the
     flow's sign change; widths Oa, Va). The pdf is in `cache/woodwind/sources/bassoon/physics/`; `pdftotext -layout`
     extracts it. Dalmont, Gilbert & Kergomard 2000 there does not extract: read it as page images.
   - **(d) The reed channel's air mass** (an inertance between the intake and the bore), if (a)-(c)
     fall short.
   - **Fit the widths to Shimizu's edges, not to the spectrum.** Then judge:
     - brightness by dynamic (`--hf`) against TinySOL / Philharmonia;
     - `--corners`;
     - the whole notes (`bassoon_b3.py play` / `compare`, 44 / 60 now) and the low register's pitch
       (-31..+25 c);
     - the pp anchors (`bassoon_pp_probe.py`).
3. **The low-pass reference.** A filter on the reed's flow inside the loop, and an EQ on the output,
   as the bar a physical rounding is measured against. Never a candidate.
4. **For the user's ear:** each candidate at -20 LUFS beside main and TinySOL (`bassoon_b3.py tone`
   writes them). Screen with `describe.py` from G2 up first.
5. **Then** (the user's order): a short invented phrase on the working notes (B1-F#2, C3, F3) for
   the ear; a minimal phrase player is needed (per-sample fingering, breath, tongue; the reed's lip
   force per note, which `simulate` doesn't take yet). Then the range: the stuck fingerings A2, D3,
   D#3, E3, and the second register (tube first).
6. **The oboe.** Record what rounds the bassoon's edges in a form the oboe can test. Any change to
   `double_reed.py` re-fits the oboe's caches: bring it to the user first.

## Tools and times

```sh
uv run python scripts/woodwind/bassoon_pp_probe.py --corners        # seconds (reads main)
uv run python scripts/woodwind/bassoon_pp_probe.py --hf             # ~18 min (slow f0 refinement)
uv run python scripts/woodwind/bassoon_pp_probe.py base flow0.8     # ~2 min a variant, 12 workers
uv run python scripts/woodwind/bassoon_pp_god.py [--harmonics]      # ~3 min
uv run python scripts/woodwind/bassoon_b3.py play --name NAME --jobs 12   # 60 notes, ~2-4 min
uv run python scripts/woodwind/bassoon_b3.py compare --runs main NAME
uv run python scripts/woodwind/bassoon_b3.py tone --name NAME       # -20 LUFS files
uv run python scripts/woodwind/bassoon_reed_check.py cone           # the reed on Shimizu's cone
uv run pytest tests/woodwind/test_bassoon_reed.py tests/woodwind/test_bassoon.py tests/woodwind/test_bassoon_b3_data.py tests/woodwind/test_bore_impedance.py
```

`play(note, dyn, reed_kw={...}, wall=...)` sets `BassoonReed` fields after the embouchure ('q' or
'q_scale' for Qr). The Python loop runs 5x real time single-process, 13x with the wall's shunts.

## Rules

- Don't edit air.py, double_reed.py or oboe.py (the oboe's caches re-fit).
- Every value sourced or tagged provisional.
- Patch scripts with the Write tool, LF + utf-8.
- Ruff only on named files.
- Targeted tests only.
- Commit when the user says.
- Physics options that change behaviour go to the user with numbers.
- The ear is final.
