# Harp: darker and richer (handoff, 2026-12-05)

**Done (the release pass, 2026-12-05): `reports/strings/harp/release/README.md`.**
- A + B: the fingertip's rounded end and refitted grips; no per-register grip.
- C + D: measured. Both are the body (and the gut's air law), so they wait on the user's calls.
- Two numbers below don't hold on recomputation:
  - the release speeds in A's table are the ideal pluck's F / 2 Z0, the same release shape on
    every string;
  - B5's "+54 cents" glide is +7 (see the release README).

The string and finger depth pass is built, rendered and committed on `pedal-harp` (worktree
`D:\Claude Code Projects\Tutti-pedal-harp`, not merged; last commit d826a7d). Read
`reports/strings/harp/depth/README.md` first, and the Status section of `docs/strings/HARP_PLAN.md`.

## What the user said (2026-12-05, after listening to `reports/strings/harp/depth/listen/`)

> "it's sounding better but it's still too bright, the real harp is darker and a much richer
> harmonic content. Also ... you can't hear the finger in the real one but you can in ours. I
> think we should have the physics of the finger, but we shouldn't hear it contact the string
> before it pulls it back."

- **The finger heard before the note: fixed (d826a7d).**
  - The landing at 0.1 m/s was a click 39 dB under the note, mostly above 500 Hz, ~150 ms
    before it.
  - The finger is now placed at 4 mm/s: the click is -67 dB, and the pull is unchanged.
  - `listen/landing.wav` has the A/B; the user hasn't heard it yet.
- **"Still too bright, keep going":** taken as the go-ahead for the README's call 2 (b), my pick,
  a release whose force falls over the slip.
  - The mechanism below is not yet chosen. If it needs anything beyond the finger's own physics,
    bring sourced options first.
  - Calls 1 (the wound strings' air law), 3 (the polarization pin) and 4 (the glide) are still
    open. Don't do them unasked.

## The two targets

"Darker" and "richer" are two different measured faults:

1. **Too much above 2 kHz (the treble: E5, B5, B6, at p and mf).** In the first 30 ms:

   | note | hf share, model | hf share, real | centroid, model | centroid, real |
   |---|---|---|---|---|
   | B5 mf | 0.44 | VCSL 0.09, RWC M 0.14 | 2561 Hz | ~1000-1050 Hz |
   | B6 mf | 0.53 | 0.002-0.06 | 2934 Hz | ~2000 Hz |

   HP4's old pluck had the real centroid on both, but rang 2x too long.
2. **Too little in partials 2-8 (the middle).**
   - E3 (string 28): partials 2-8 at -25 to -53 dB, against -4 to -37 dB real (VCSL / RWC),
     at every dynamic.
   - The model barely changes from p to f; RWC's centroid goes from 181 to 313 Hz.
   - B3: partial 2 is level with partial 1 (real: -16 to -37 dB), so B3 is too bright in its
     partials, not too pure.
   - The per-register picture is in the README's tables (`listen/manifest.json` has every
     excerpt's partials).

## Leads, with the numbers (measured 2026-12-05)

### A. The treble leaves far too fast

At mf every string gets nearly the same grip, 4.0-4.6 N at the slip
(`finger.DYNAMICS`, one gesture for all strings).

| string | T | L | k (string) | k (with the pad) | D | V at release |
|---|---|---|---|---|---|---|
| 3 (B6) | 55 N | 0.11 m | 2457 N/m | 622 N/m | 1.2 mm | **12.9 m/s** |
| 10 (B5) | 78 N | 0.19 m | 1920 N/m | 581 N/m | 1.8 mm | **8.6 m/s** |
| 14 (E5) | 112 N | 0.27 m | 1939 N/m | 583 N/m | 1.8 mm | **5.5 m/s** |
| 24 (B3) | 171 N | 0.59 m | 1251 N/m | 500 N/m | 3.2 mm | 3.7 m/s |
| 30 | 291 N | 0.98 m | 1274 N/m | 504 N/m | 3.2 mm | 2.1 m/s |
| 38 (B1) | 497 N | 1.32 m | 1600 N/m | 548 N/m | 2.4 mm | 0.7 m/s |

- Chadefaux measured 0.2-5 m/s, on string 30 only.
- The velocity jump at the release, F / 2 Z0, grows as the string thins, so B6 leaves at 2.5x
  his ceiling.
- Real players likely pluck the treble with less force and less pull. Look for a per-string
  source before choosing:
  - Chadefaux et al. 2012 (Acta Acustica, the gestural strategies; in
    `cache/sources/harp/`): positions per string 9-30 (Fig. 7), and maybe D / V or forces per
    string;
  - Chadefaux 2013's tables; Le Carrou's plucking papers.
- A per-register grip is a player value, so it needs a source or a `design: optimized` tag fitted
  to several checks, not one.
- The checks: the B5 / B6 / E5 hf share and centroid per dynamic (VCSL / RWC), RWC F's glide
  (README: B5 implies 54 cents against 3 measured), and string 30 kept inside Chadefaux.

### B. The release is a step (call 2 (b))

- In `finger.play` the contact is zeroed when `slid >= slide_m`, about 4 N falling in one step.
- **A rounded pad edge alone can't unload it.** Unloading 4-4.6 N needs the pad's surface to
  recede 6-9 mm (F / k with the pad, table above), against Chadefaux's slide of 0.2-1.5 mm.
  Most of that is the pulp decompressing (F / pulp_k = 4.6 mm).
- A physical fade has to come from the geometry of the turn and the slip:
  - the string rolling off the fingertip's curved end as the finger turns (the local normal
    rotating by s / R, so friction gives way and the normal force falls);
  - or the pulp's contact shrinking at the tip.
- Keep the slip time inside Chadefaux's 1.2-6 ms (Table III) and string 30's D, V, kinetic
  share and angle inside his ranges (`tests/strings/test_harp_finger.py`).
- A slower slide (p) should then fade over longer, so p comes out darker than f, not just
  quieter.
- Do lead A first, or together with B: B alone may not cover a 2.5x speed excess.

### C. E3's purity

- Not yet traced. First split it, with no render change:
  - string 28's end force spectrum (the finger's window plus the free ring) against the sound's,
    the same method as the bass check (the README's "What doesn't hold" 2: the force had 0.3 %
    above 2 kHz, the sound 40-80 %);
  - then the pluck point (`POSITION_POINTS`, 0.385 L on strings 23-30, Chadefaux 2012 Fig. 7)
    and the pad's width (2 cm).
- B3 has the opposite fault (partial 2 too strong), so check the body's transfer at 300-1500 Hz
  under strings 24-28 too.

### D. The middle gut strings decay 1.5-2x fast

- E3 6.7 s against 11-15 s; B3 7.0 against RWC 9.7-10.1; A3 7.1 against TU Berlin 15-17.
- String 31 matches Le Carrou's Camac: 0.67 /s modelled against 0.68 measured, T60 ~10 s.
- String 28 at 6.7 s, three strings away, suggests the body takes much more there (a body mode
  near 165 Hz?).
- Split the decay (air, internal, body) per string from 24 to 31 before any change. A change to
  the decided air law is the user's call.

## Rules (the user's, unchanged from the depth pass)

- **Tool calls:**
  - Keep them simple. The Bash guard refuses compound commands that mention git or chain steps.
  - Write scripts with the Write tool.
  - Commit with simple git commands, one at a time, on pedal-harp, with the trailer
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Python:**
  - Use `"D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"` with
    PYTHONPATH=<worktree>, WITHOUT -I for module code. -I imports the main checkout's tutti,
    which has no harp.
  - -I is fine only for scratch scripts that insert sys.path (use -X utf8 to print).
  - Set OPENBLAS_NUM_THREADS=4.
- **Data:**
  - Sources are in the main checkout's git-ignored `cache/sources/harp/` (pdftotext / pdftoppm
    are on the path).
  - Real notes are in `real instrument samples/` (VCSL, RWC, Commons), loaded by
    `scripts/strings/harp_attacks.py`.
  - TU Berlin's anechoic A3 probes are in `cache/sources/harp/references/tu_berlin_2017/probe/`.
- **Testing and timing:**
  - Targeted tests only: `tests/strings/test_harp_finger.py` (~20 s) plus the string, coupled
    and body tests.
  - Estimate run times from measured rates: a finger note through the box takes ~5-10 s; the
    full listening batch ~9 min on a free machine.
- **Values:**
  - Every value carries a source. Tag moved values `design: by ear` or
    `design: optimized (...)`. Never present invented values as data.
- **Changes:**
  - Bring sourced options before any change outside this handoff that invalidates renders (a
    body refit, the air law, the polarization pin); the user decides.
  - Ask before any Rust port or before downloading TU Berlin's audio.
- **Listening:**
  - At -28 LUFS, loudness-matched. No EQ or filters: relaxing moves physical values only.
  - Check against reality before calling a mechanism done.
  - Listening files are invented phrases or single notes that isolate the symptom. E1 / E3 / E5
    are on strings 42 / 28 / 14.
  - `scripts/strings/harp_depth_listen.py` makes the set (`landing` alone: ~1 min).
- **Reporting:**
  - Flag diminishing returns, and report progress unprompted.
  - Update `docs/strings/HARP_PLAN.md`'s Status and the README (or a new report folder) with a
    listening guide.
- **Files:**
  - Never run ruff --fix / format on a $VAR file list (explicit lists only).
  - LF line endings; encoding="utf-8" in read_text / write_text; no backticks in python -c.

## Paste-ready prompt

```
Continue the Tutti concert pedal harp in the worktree D:\Claude Code Projects\Tutti-pedal-harp
(branch pedal-harp, not merged). Read docs/strings/HARP_DARKER_RICHER_HANDOFF.md first, then
reports/strings/harp/depth/README.md and the Status section of docs/strings/HARP_PLAN.md.

My verdict on the depth pass: it sounds better but is still too bright; the real harp is darker,
with much richer harmonic content. The finger's landing click is fixed (d826a7d). Work the
handoff's leads in order: A (the treble leaves far too fast: a per-register grip, sourced from
Chadefaux 2012 / 2013 if possible) with B (the release's force falling over the slip, from the
turn and slip geometry; my earlier go-ahead for call 2 (b)), checked against VCSL / RWC B5, E5
and B6 per dynamic, RWC F's glide and Chadefaux on string 30. Then C (split E3's purity: string
or body) and D (split the middle strings' decays), measurements before changes. Bring sourced
options before anything outside the handoff that invalidates renders. Follow the handoff's
rules. Finish with one batched listening set at -28 LUFS: old against new per register, the
real notes after, and a listening guide.
```
