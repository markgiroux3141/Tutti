# Harp: the reference audio analysed, then reverse-engineered into the model's values (handoff, 2026-12-05)

The harp is on `pedal-harp` (worktree `D:\Claude Code Projects\Tutti-pedal-harp`, not merged). Read
`reports/strings/harp/shell/README.md` first, then the release README, then the Status of
`docs/strings/HARP_PLAN.md`.

## Why

Five passes have each matched a few notes against a few references, and the last two found:
- **The treble's release was the darkness.** Fixed in the release pass; the user found the WAVs
  "encouraging, darker".
- **"Richer" is not one fault.**
  - Against TU Berlin's anechoic harp, the model's A3 is *brighter* than the real one.
  - E3 / string 30 are too pure, because their partial 1 sits on T1 / A0 (measured on this
    Camac).
  - The references are other harps in rooms, so a note-by-note match to them is a weak target.
- **The shell (HP2's option C) was built for a day and moved the partials ~1 dB.** A cheap probe
  of authority would have said so in minutes.

**The user's ask (2026-12-05):** analyse the reference audio: its harmonic content, how it
develops over time, and anything else it holds. Keep the room in mind. Reverse-engineer how
the model's physical values would give the real harmonic structure and behaviour, and assess
whether a deeper simulation is needed.

## The references (all local; the main checkout's `real instrument samples/` and `cache/sources/harp/`)

| set | notes | dynamics | where | loader (`scripts/strings/harp_attacks.py`) |
|---|---|---|---|---|
| RWC 192 (a Horngacher), run `NL` | all 47 strings, each muted before the next | P / M / F | a room (studio) | `rwc(string, dyn)`, `rwc_notes(dyn)` |
| RWC 192, runs `NS`, `ST`, `G1-G3`, `HL` / `HR` | to identify (RWC's docs: playing styles) | P / M / F | the same room | the raw WAVs |
| VCSL concert harp | 23 notes, E1-F7 (E1 mf only) | mf / f | a room | `vcsl(note, dyn)` |
| TU Berlin 2017 (Weinzierl et al.), the probe | A3 | pp / ff | **anechoic** | `tu_berlin(dyn)` |
| Commons harp techniques | techniques | | rooms | `real instrument samples/Commons harp techniques` |
| Le Carrou 2007 / 2009 / 2010 (this Camac) | body mobility, sympathetic decays, radiation | | measured | the config's datasheets; the tests |

- **Ask before downloading** TU Berlin's full anechoic harp set (the handoff rules). It is the
  fair reference: anechoic, many notes. Ask the user first thing.
- OrchideaSOL's harp (metadata in `cache/sources/harp/references/orchideasol_metadata`) is a dry
  studio set. Its audio is gated, so ask the user if it's wanted.

## The method

### 0. Validate the analyser before it reads a harp (synthetic notes)

One module, `scripts/strings/harp_reference_analysis.py` (or `tutti/strings/harp/analysis.py` if
the model's checks will import it). Its tests are synthetic notes with known values:
- partials with given f_n (inharmonic B), levels, single and double decays, beats and a glide;
- a plucking position's comb;
- the same notes convolved with a synthetic room (an exponential-noise impulse response,
  T60 0.3-1 s, with early reflections).

The tests state how accurately each feature is read, and how much a room biases it. Without
this, every later number is self-agreement.

### 1. The features, per note (references and model renders through the SAME code)

| feature | how | what it informs | room |
|---|---|---|---|
| f0, partial frequencies, B | peak-picking on long windows, then a heterodyne per partial | the strings' stiffness (wound cores) | robust |
| partial levels at onset (0-50 ms) | the heterodyne's envelope | the pluck (position, width) x the body x the radiation | **biased**: the room's response at each frequency, +-5-10 dB above Schroeder's frequency; average over neighbouring notes and both rooms |
| decay rate per partial, early and late slopes | a line fit to the dB envelope above the noise / reverberation floor | air, internal and body losses; double decays | **robust** while the partial outlasts the room (harp partials: seconds; studios: < 1 s) |
| beats (rate, depth) | the envelope's modulation; the two polarizations or a coupled mode | the polarization split (depth call 3), sympathy | mostly robust |
| pitch glide (first 50-300 ms) | the partial's frequency track | tension modulation (depth call 4) | robust |
| attack, 0-100 ms | the spectrum's evolution, precursor, onset | the release (the finger) | biased by early reflections |
| non-harmonic residual | the spectrum with the partials removed | body knock, longitudinal modes (the bass's "second note"), sympathetic strings | biased |
| long-term spectrum per register | averaged over notes | the body + radiation overall | the room averages out partly |

**RWC's mutes give the room's own decay.** At each note's end the hand stops the string, and what
follows is the room's tail: T60 per band, per note boundary. Use it to bound which decays are the
harp's.

### 2. The room, assessed

Three measures:
- **TU Berlin's anechoic A3 against RWC's A3 (room):** the room's gain at A3's partials, in bands.
- **RWC against VCSL** at the notes both have: features that agree across two rooms and two
  harps are the harp's; ones that don't are a room's or a make's.
- **RWC's tails:** the room's T60 per band.

The room engine (VST Experiments, ported later by snapshot, ORCHESTRA_REPO_PLAN OS2-OS3) is a
port: the user's call. Note in the report what it would settle.

### 3. Reverse-engineer: from features to physical quantities (room-robust ones first)

- **The decay maps (the strongest handle):** sigma(partial, string) for all 47 strings x 3
  dynamics.
  - Fit the string's own loss law: the air (W&LA's form, a coefficient per material: gut, nylon,
    wound) plus internal eta.
  - The residual is the body's share. It peaks where a partial meets a body mode.
  - So the residual maps **the body's resonances (frequencies, bandwidths) at the strings**,
    nearly free of the room. Compare it with the model's `body_sigma` map (`body.body_sigma`, no
    render needed).
  - This settles the gut's air law (the release pass's call 2) on data.
- **The plucking position and the pad:** fit beta per note from the comb in the onset levels;
  check it against Chadefaux 2012 Fig. 7.
- **The body + radiation transfer H(f):** onset partial levels / the modelled string force at the
  fitted beta (and the release's own spectrum).
  - Pooled over 47 strings x 3 dynamics, it samples H densely from 40 Hz to 10 kHz.
  - Smooth it (1/3 octave) against the room's ripple, and compare it with the model's
    (admittance x radiation transfer at the listening mic, no render). Where do the peaks fall?
    That's the "richer" question, asked of the whole register at once.
- **Beats:** the polarization split per string (depth call 3), and which sympathetic pairs ring.
- **Glide:** per string and dynamic (depth call 4).
- **The bass:** inharmonicity per wound string; the longitudinal mode's level (HP4's "second
  note").

### 4. Sensitivity, then a constrained fit (replicate, then relax)

- **The Jacobian:** each feature against each free value (`docs/strings/HARP_PLAN.md`, "The free
  values"):
  - the board: thickness / taper / cross-grain / rib stiffness;
  - a rib mass scale (not yet free);
  - the loss scales and `extra_loss`;
  - the holes' area and end correction;
  - the strings' air coefficient per material and eta_E;
  - the pluck's position / width / grips.
- **Speed:** most features come from cheap paths (the body solves in 0.2 s; `body_sigma`,
  `admittance`, `radiation.transfer_modes`; the string's loss law). Render only to confirm.
- **Before any fit:** check each lever's authority on each feature (the shell's lesson).
- **The fit:** least squares inside physical bounds, several checks, held-out notes and
  dynamics. The replica stays the reference: every moved value is tagged `design: optimized
  (...)` and bounded by its sources' range.
- **Nothing that changes renders goes in without the user.** Bring the fitted values as options
  with numbers.

### 5. Assess: does it need a deeper simulation?

The features no free value reaches inside physical bounds are the case for a deeper model. Name
each, with the feature that shows it:
- **The Camac's own board:** western red cedar, carbon, maple veneers, the aluminium bar under
  the rib (Le Carrou thesis p. 18). The config is Bell's Salvi construction; that's HP2's
  option D, done properly.
- **Frequency-dependent body damping:** `extra_loss` is one number fitted at T1. The decay map's
  body share at 0.3-3 kHz tests it.
- **The neck, the pillar and the whole body above 162 Hz** (four measured modes only).
- **The strings' two polarizations on the eyelet** (call 3), **tension modulation** (call 4), the
  longitudinal modes' loss (eta_e, a guess).
- **The room** (a port).

For each: the expected effect from a cheap probe, the cost, and the user's call.

## Deliverables

- `reports/strings/harp/reference/README.md`, with:
  - the analyser's accuracy;
  - the room's assessment;
  - the atlas (per register: partials over time, decays, beats, glide);
  - the reverse-engineered quantities;
  - the authority table;
  - the deeper-simulation assessment;
  - "Your calls".
- `atlas.json` for every reference note and every model note (the same features), plus a few
  figures:
  - decay maps: string x partial, real against the model;
  - H(f): real against the model;
  - onset spectra per register.
- **A listening set at -28 LUFS** that isolates what was found, only if a finding is audible:
  for example, one register's real notes against the model's, or a decay-map extreme. Use
  invented single notes, not repertoire.

## Rules (the user's, unchanged)

- **Tool calls:**
  - Keep them simple. The Bash guard refuses compound commands that mention git.
  - Write scripts with the Write tool.
  - Commit with simple git commands, one at a time, with the trailer
    `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Python:**
  - Use `"D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"` with
    PYTHONPATH=<worktree>, without -I for module code.
  - Set OPENBLAS_NUM_THREADS=4.
- **Testing and timing:**
  - Targeted tests only (the analyser's own; the harp tests a change touches).
  - Estimate run times from measured rates. The harp's first shell run reduces ~100 s; RWC's
    split is cached.
- **Values:**
  - Every value carries a source. Never present invented values as data.
  - No EQ or filters: relaxing moves physical values only.
- **Changes:**
  - Measurements before changes.
  - Bring sourced options with numbers before anything that invalidates renders.
  - Ask before any Rust port or any download (TU Berlin, OrchideaSOL).
- **Reporting:**
  - Flag diminishing returns and timebox side problems.
  - Report progress unprompted.
- **Files:**
  - Never run ruff --fix / format on a $VAR list.
  - LF line endings, utf-8.
- **Calls still open, not to do unasked:**
  - the depth pass's calls 1 (the wound strings' air law), 3 (the polarization pin) and 4 (the
    glide);
  - the shell README's calls.

  This analysis informs them; it doesn't decide them.

## Paste-ready prompt

```
Continue the Tutti concert pedal harp in the worktree D:\Claude Code Projects\Tutti-pedal-harp
(branch pedal-harp, not merged). Read docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md first, then
reports/strings/harp/shell/README.md and the Status of docs/strings/HARP_PLAN.md.

The task: analyse the reference harp audio (RWC's 47 strings x 3 dynamics, VCSL's 23 notes,
TU Berlin's anechoic A3): its harmonic content, how it develops over time (decays, double decays,
beats, glide, the attack) and anything else it holds, with the room kept in mind. First ask me
whether to download TU Berlin's full anechoic harp set. Validate the analyser on synthetic notes
(with and without a synthetic room) before it reads a harp, and run the same analyser on the
model's notes. Then reverse-engineer: the decay maps into the strings' loss laws and the body's
resonances, the onset levels into the plucking position and the body + radiation transfer, beats
into the polarization split, and build the sensitivity of every feature to the model's free
values, checking each lever's authority cheaply before any fit. Finish with an assessment of
what no physical value reaches and which deeper simulation each would need, with numbers and
options for me. Measurements before changes; nothing that invalidates renders without my call.
Follow the handoff's rules; write reports/strings/harp/reference/README.md with "Your calls".
```
