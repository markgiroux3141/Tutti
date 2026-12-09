# Handoff: the double reeds' record (oboe + bassoon), 2026-12-08

**For:** a fresh Claude Code session in this repo, documentation only.
**Why:** since 2026-11-30 the oboe and the bassoon have been through dozens of mechanisms, probes,
fits and searches aimed at one problem: the reed's pp and its darkness (the user's "white whale"). The
record exists, but it is scattered across ~20 oboe handoffs, ~25 report folders, plan Status sections, a
long CLAUDE.md paragraph, memory notes and commit messages. Nothing indexes what was tried, at what
depth, and what it showed. Ideas have already come back without anyone noticing: lip damping three times,
the reed's loss and cane both falsified in H4 and then re-searched in the reed walk, and a lag / two-rate
reed in three guises. The user wants a full accounting, so the next session can resume and benefit from
the successes and failures without repeating work.

## The deliverable

A folder, `docs/woodwind/double_reed/`, in Markdown (GitHub-flavoured, relative links to the repo's
files):

1. **`README.md`, start here.** The problem in plain words (the user is not an acoustician); the target
   (H0: TinySOL / Iowa / RWC / Philharmonia; pp -11..-17 dB re ff, the 1-1.4 kHz growth pp -> ff +8..+16
   dB); where each instrument stands today, its defaults and its open calls; how to use the other files;
   the house rules that matter for this work (CLAUDE.md's hard rules, the user's ear decides, defaults
   change only with the user, Write / Edit only, run times estimated first).
2. **`ESTABLISHED.md`: what is known, with evidence.** Each fact verified against reality (a
   measurement, a paper, a recording, the user's ear), the evidence (numbers, the report and section),
   its limits (frequency range, notes, which instrument), and the date. Example: "the bassoon's
   reed-to-room path matches Grothe & Amengual 2019 from 0.1 to 1.4 kHz; above 1.4 kHz it is unmeasured".
   Keep the limits: they are where the next hypotheses live.
3. **`LEDGER.md`: every experiment, one row each, both instruments.** Fields:
   - ID (O-nn oboe, B-nn bassoon, X-nn shared), date, instrument;
   - the hypothesis, in one sentence;
   - the family (see 4);
   - the depth: magic / behavioural / lumped reed / two-mode / shell (deep) reed / harmonic balance /
     search;
   - the method: script, switch or settings, notes, sample size, and whether it was screened, measured
     against references, or heard;
   - the result, with its numbers (quoted from the report, not paraphrased);
   - the verdict: **verified**, **falsified**, **inconclusive**, **adopted (heard)**, **rejected by ear**,
     **not adopted** (worked on measures, the user chose otherwise) or **superseded**;
   - why (the mechanism, if known);
   - **"retry only if"**: the condition that would make it worth trying again;
   - links (report section, script, commit).
   Order the rows chronologically per instrument. Mark entries invalidated later (e.g. the bassoon's
   band-contact runs before `quasi_static_hz`, the live ear's EAR 1 references).
4. **`FAMILIES.md`: the same rows grouped by idea**, so near-repeats show. At least: lip damping / lip
   tissue; the reed's own loss; stiffness, material, cane, scrape; lag, two-rate, viscoelastic response;
   reed closing / contact / seam / slit geometry; the flow law, film, leak, Bernoulli; reed volume and
   channel; breath, vocal tract, player loops; embouchure (force, place, overbite, two lips); magic forces
   (wall, cushion, forced opening, the hand of God); the passive path (bore, holes, chimneys, wall loss,
   radiation, directivity); players and searches (listening player, practising player, reed walk). Per
   family: what was tried at which depth, the verdicts, and what is left untried within it.
5. **`TOOLS.md`: the instruments of investigation.** Each probe and measure (describe.py / audit.py, the
   hand of God, harmonic balance, the onset scans, the live ear, the human target, the fizz split, the
   reed-to-room check, ...): what it measures, how to run it, its known faults and fixed bugs (e.g. the
   onset measure once fooled by the tongue's blip; the live ear's 6.7 Hz peak-bin f0; Bernoulli's artifact
   behind the oboe's R0 "nearly shut"). A future session should know which tool to trust for what.
6. **`DECISIONS.md`: the user's calls and ear verdicts**, dated, quoted where possible ("full and gritty
   and real", "a bassoon that's missing the nasally mids", "fake and synthesized", "sounds like an oboe",
   "build the real reed, not another lumped variant", "go beyond the artificial mouth", ...). These
   constrain what is worth trying.
7. **`OPEN.md`: the open questions and untested hypotheses**, ranked by how much each would narrow the
   problem, each with the cheapest decisive test. Include the main session's current suspicion (below)
   as a hypothesis, not a fact. List the contradictions found while reading: for example, the oboe's
   R0 "nearly shut" was shown to be Bernoulli's artifact, yet the bassoon's notes still say "a real reed
   lives nearly shut"; the hand of God was clean on the oboe but left +9 dB at 2 kHz on the bassoon.

Size is not a goal: the ledger is as long as the record needs. Every claim must link to the file it came
from; when two sources disagree, say so and cite both.

## The sources (read all of them)

- `CLAUDE.md` ("Where things stand": the oboe and bassoon paragraphs) and the memory notes
  (`C:\Users\Ria\.claude\projects\d--Claude-Code-Projects-Tutti-Physics-Based-Instruments\memory\`:
  `MEMORY.md` and every oboe-*, reed-*, bassoon-*, woodwind-fingering-experiment, deep-reed-not-lumped,
  judge-whole-notes, screen-renders-by-describer file). Memory notes are summaries written at the time:
  check them against the reports.
- **Plans and handoffs**: `docs/woodwind/` (OBOE_*, BASSOON_*, REED_LAB_*, REED_MOUTH_DEEP_PLAN.md,
  WOODWIND_PLAN.md, TONE_HOLE_PLAN.md, LISTENING_PLAYER_HANDOFF*.md, DIFFERENTIABLE_TUNING_PLAN.md) and
  `docs/fable/` (HANDOFF_REEDS*.md, REEDS_FINDINGS.md, HANDOFF_OBOE_*, OBOE_DARKNESS_FINDINGS.md,
  HANDOFF_REED_LAB.md, REED_LAB_DESIGN.md). Each plan's Status section is its latest state.
- **Oboe reports**: `reports/woodwind/oboe/` (README.md and every subfolder: audit, behaviour, closing,
  design, dynamics, eq, feedback, god, hole_loss, low_body, option1, player, reed_law, reed_response,
  settle, shallow, sweeps) and the older top-level folders `reports/woodwind/oboe_darkness`, `oboe_depth`,
  `oboe_edge`, `oboe_emitter`, `oboe_leak`, `oboe_lips`, `oboe_radiation`, `oboe_reed`, `oboe_room`,
  `oboe_source`, `reed_deep`, `depth`, `fable`, `mozart_k314*`, `swells`, `phrases`.
- **Bassoon reports**: `reports/woodwind/bassoon/` (b3, pp, pp_regime, corners, reed_to_room,
  directivity, crow, reed, reed_lab, film, lip, overbite, deep_reed, human, hb, practice, range,
  reed_walk). `hb/README.md` sections 1-10 are the latest thinking; `human/README.md` is H0-H4.
- **Git history**: `git log --format='%h %ad %s%n%b' --date=short` on `main` (the oboe's work, merged)
  and `main..bassoon` (the bassoon's, 28+ commits). Commit bodies often hold the result in one line.
- The clarinet's and flute's reed lessons only where the double-reed work used them (the clarinet's
  damped reed and overshoot, REEDS_FINDINGS.md).

## How to work

- **Documentation only.** Don't run simulations or fits, don't edit code or existing documents
  (CLAUDE.md included): the main session is running jobs on this branch and the CPU is busy
  (`bassoon_reed_walk.py` walk2, `bassoon_practice_live.py` on the upper notes). Write only inside
  `docs/woodwind/double_reed/`. Reading JSON results with a short read-only Python script is fine
  (`OPENBLAS_NUM_THREADS=1`, `encoding="utf-8"`).
- **Fan out the reading.** It is too much for one context: a reasonable split is one agent for the oboe
  chain (main's history, its handoffs and reports, oldest first), one for the bassoon's (B1 to tonight),
  each returning ledger rows with their sources and numbers. Then check a sample of rows against the
  reports yourself (agents paraphrase; numbers drift), merge, assign families and write the rest.
- **Quote numbers, don't recompute them**, unless a report contradicts itself.
- **Don't judge the physics anew**: record what each experiment showed and why it was believed. Where
  you see a gap or a near-repeat, say so in FAMILIES.md or OPEN.md.
- **Commit only the folder**: `git add docs/woodwind/double_reed && git commit -m "..." --
  docs/woodwind/double_reed` (the `--` keeps the main session's staged files out). End the message
  with the attribution line the session's instructions give.
- Patch with Write / Edit only (no Bash heredocs, sed -i or python -c with backticks), LF and utf-8.

## The state at handoff (2026-12-08, ~23:00, from the main session)

- Branch `bassoon`, last commits db2330c (the full range B♭1-D5) and e659669 (run 4, the reed walk).
  Uncommitted: the reed walk's ff lip-force ladder (`FF_LADDER`, `lip_x` in
  `bassoon_practice_live.session`), the range README's shell-ff section, the runs' outputs.
- Running: **walk2** (`reports/woodwind/bassoon/reed_walk/walk2.txt` / `.json`: an outer (1+4) ES over
  the reed's build, the practising player inside, scored on C2 D3 G3); walk1 had a bias (no ff ladder:
  every new reed lost on "no ff"), its gen 1 is in `walk1.json`. **The upper-notes practice**
  (`practice/live_run_upper.txt`: F#3 G3 G#3 A#3 B3 C4).
- The pp count: the practising player reached H0's level on C3, C#3, D3 (and G2, F3 in run 1-3), but no
  pp passes the tone test: every held pp is 8-14 dB over the players above 1.4 kHz (run 4: 0 / 34).
- **The main session's assessment** (for OPEN.md, as hypotheses):
  1. The last day's runs (practice runs 3-4, the reed walk) are searches, not hypothesis tests: a sign the
     hypotheses ran out. The reed walk recombines dimensions that each failed alone (the reed's loss,
     cane, lip damping, the lips' place).
  2. **The fizz may be partly passive.** It is there at ff too (+7..+11 dB at 1.4-4 kHz, where real
     players beat as ours does); the bassoon's hand of God (TinySOL's implied pp motion forced into our
     loop) still gave +9 dB at 2 kHz and +20 at 4 kHz; the reed-to-room check stops at 1.4 kHz; the ff is
     +16 dB at 4 kHz ("the chimney region"). No reed change can fix a passive excess. The cheapest decisive
     test that splits "the reed makes it" from "the tube / radiation adds it" above 1.4 kHz is the next
     hypothesis, ahead of any more reed search.
  3. Known near-repeats: lip damping (the pp lead's Q 0.65; decision 12's human lip damping; lip_loss on
     2026-12-08); the reed's loss and cane (H4, then the reed walk); the lag (the reed lab's two-rate reed,
     the oboe's lag in K. 314, the bassoon's magic lag on the shell).

## Done when

- A fresh reader can answer, from the folder alone and with links: what the problem is; what is
  established and up to what frequency / which notes; every mechanism tried on either reed and its
  verdict; which ideas were tried at which depth (e.g. "was the reed's loss tried on the shell reed, or
  only lumped?"); what the user heard and said; what is untried and how to test it cheaply.
- Every LEDGER row links to a file that exists; every number traces to its report.
- The folder is committed (its own paths only), and the session tells the user what it found that
  surprised it (contradictions, repeats, gaps).

---

## Paste-ready prompt

```
Read docs/woodwind/DOUBLE_REED_RECORD_HANDOFF.md and do what it asks: build the double reeds' record
(oboe + bassoon) in docs/woodwind/double_reed/ (README, ESTABLISHED, LEDGER, FAMILIES, TOOLS,
DECISIONS, OPEN), a full accounting of every experiment, hypothesis and verdict from the repo's docs,
reports, git history and the memory notes, so a later session can resume without repeating work.
Documentation only: no simulations, no code or existing-doc edits (another session is running jobs on
this branch); write only in that folder and commit only its paths. Fan the reading out to agents (oboe
chain, bassoon chain), then check their rows against the reports yourself; quote numbers with their
sources. When done, tell me what surprised you: contradictions, near-repeats, gaps.
```
