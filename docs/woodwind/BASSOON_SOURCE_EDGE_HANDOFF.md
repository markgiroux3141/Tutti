# Handoff: the bassoon's missing edge above 1.4 kHz, a human source or the path? (2026-12-09, after the night)

Written for a fresh session; the paste-ready prompt is at the end. It follows
[BASSOON_PASSIVE_PATH_HANDOFF.md](BASSOON_PASSIVE_PATH_HANDOFF.md) (steps 1-4 done) and the overnight closed-loop
runs. Results: [reports/woodwind/bassoon/passive/README.md](../../reports/woodwind/bassoon/passive/README.md)
(section 5), LEDGER B-150 to B-161.

**The branch:** keep working on `bassoon-passive` (unmerged; merging into main is the user's call). Its last
commits: feae7cb (steps 1-4), bd5f582 (the closed loop, the reproducibility fix), and the record's commit after it.

## Read first: the double-reed record

`docs/woodwind/double_reed/` is the record for all oboe and bassoon reed work (the user's "bible"). Read it
before touching anything and write every result back:

- [README.md](double_reed/README.md): where things stand (the "Overnight 2026-12-09" entry is the newest).
- [OPEN.md](double_reed/OPEN.md) A1 (the fizz: now "a human source or the path"), A9, E (the gaps).
- [FAMILIES.md](double_reed/FAMILIES.md) 11 (the passive path: everything tried, and what's left untried).
- [ESTABLISHED.md](double_reed/ESTABLISHED.md) D10, [TOOLS.md](double_reed/TOOLS.md) (lessons 7-8, the passive
  path's tools).
- [LEDGER.md](double_reed/LEDGER.md): search it. The newest rows are B-150 to B-161; **the next new row is
  B-162.**

Also follow the project's [CLAUDE.md](../../CLAUDE.md).

## Where things stand

The goal is unchanged: a bassoon pp a human would make and a pp-ff range near TinySOL's 17.3 dB. What blocks
it is "the fizz": our sound is 8-14 dB over the players above ~1.4 kHz, at pp and at ff. The night settled what
the model can settle:

1. **The path as modelled can't remove it.** The chimneys, Grothe's wall and both, played closed loop on 23
   notes (B-155): the reed doesn't answer them (its mouthpiece moves < 0.5 dB); the chimneys take 5.5 dB off
   2-4 kHz in sound power and nothing at 1.4-2 kHz; the wall nothing. Medians over the 20 notes every variant
   plays, sound power minus the players (TinySOL / Iowa), 1.4-2 / 2-4 kHz: base +8.4 / +10.7, chim +8.1 / +5.7.
2. **Through our path, the players need a different source** (B-156): equal to our mouthpiece within 1.4 dB up
   to 1.4 kHz and 8-11 dB darker above, on every note.
3. **But the only measured bassoon source above 1.4 kHz is not darker than ours** (B-161, Ishibashi & Idogawa
   1985 Fig. 12, an artificial mouth, C2 / E2): our reed's opening equals his on E2 to 4 kHz, our pressure
   inside is 4-6 dB *darker* than his at 1.4-2 kHz, with the same edge. Our closing speed is his (0.25 ms on
   G2; the deep reed doesn't slam).
4. **So the missing edge is one of two things, and only a measurement tells which:**
   - **(H) a human source ~8-14 dB darker above 1.4 kHz than an artificial mouth's** (the lips, the tract);
   - **(P) the real path darker than ours above 1.4 kHz, on every note alike.** With Ishibashi's source standing
     in for a player's, our path's error at 1.4-2 kHz is ~+3 dB on C2 and ~+12.5 on E2 (two notes, another
     bassoon).
5. **Also found:**
   - **The deep reed was not reproducible** (B-157): ARPACK's random start; fixed (`v0`). Every earlier single
     run carries ~0.5 dB per band and a state flip on ~1 note in 10.
   - A9's "no nonlinear loss anywhere" was wrong: the holes have Bernoulli's jet loss (`air.HOLE_LOSS`); x 2
     doesn't darken the top (B-159).
   - Fig. 5.17 has no path data above 1.4 kHz (B-158).
   - The hole sizes are unreadable open loop (B-160).
   - G2 closes ~2.3 times a period (others 1.1-1.5; Ishibashi's G2 once) and flips state.

## Waiting on the user (ask before starting work that depends on them)

- **The ear:** `reports/woodwind/bassoon/passive/listen/`, the deep reed's ff with and without the closed
  chimneys (`<note>_ff_base.wav` / `_chim.wav`), TinySOL's ff beside them, on A#1 C2 E2 C#3 D3 F3 G3 B3, -20 LUFS.
  The chimneys were heard worse on the lumped reed (2026-12-06); never on the deep reed.
- **The email to Grothe** ([email_grothe.md](expert_emails/email_grothe.md)): now asks for his bassoonist's
  mouthpiece pressure above 1.4 kHz. That splits (H) from (P) directly.
- **The sources a fetcher can't get** (bot-blocked; the user fetches): A. E. Brown's IOA papers (c. 1987),
  possibly the only human-played bassoon reed-cavity spectra, and Aragó et al., IOA 2024 (a crumhorn; a
  sentence says human lips "filter high frequencies", unverified):

```
https://www.ioa.org.uk/system/files/publications/AE%20BROWN%20SOME%20FACTORS%20AFFECTING%20INTONATION%20AND%20TONE-QUALITY%20OF%20THE%20BASSOON.pdf
```
```
https://www.ioa.org.uk/system/files/publications/AE%20BROWN%20REED%20ACTION%20IN%20THE%20BASSOON.pdf
```
```
https://www.ioa.org.uk/system/files/publications/MG%20ARAG%C3%93%20BISHOP%20M%20CAMPBELL%20A%20WOOLLEY%20DOUBLE%20REED%20SOUND%20PRODUCTION%20ON%20THE%20BASS%20CRUMHORN.pdf
```

- **Scoring by sound power** instead of the one abeam listener (B-153): a measuring choice that changes every
  spectral score (the practising player's ear, the walk's).

## The work, in order

### 1. If the user has fetched Brown's papers: the human source (H)

Read them for any spectrum of the pressure inside a human-played bassoon reed or bocal. If one reaches above
1.4 kHz, digitize it (`scripts/woodwind/digitize_*.py`'s pattern; `data/datasheets/` with a provenance yaml),
and compare with our deep reed's mouthpiece and with Ishibashi's (`bassoon_passive_path.py ishibashi` is the
template: harmonics re the strongest, band means, the fall at the edge). Darker than Ishibashi's above 1.4 kHz
by ~8-14 dB is (H); equal to it is (P). Either answer is a LEDGER row and rewrites OPEN A1.

### 2. The path above 1.4 kHz (P): physics our model lacks

Each is a switch, off by default, in a check script or a `simulate` keyword (not in air.py / double_reed.py /
oboe.py). Each is played closed loop with the fizz split (`bassoon_fizz_split.py NOTE STRUCT MODE OUT_DIR`, add
the key to its struct as `chimneys` / `wall` / `hole_loss` are), on the 23 notes, scored by
`bassoon_passive_path.py closed` (add the variant to `VARIANTS`). **The bar:** within ~3 dB of the players at
1.4-4 kHz in sound power, **and** an error pattern like Ishibashi's (small on C2, ~12 dB on E2 at 1.4-2 kHz).
Estimate first: one variant on 23 notes is ~21 min at 12 jobs.

- **(a) The radiation's direction at the players' microphones.** Our openings are omnidirectional monopoles on
  an unfolded line (TOOLS D). The bassoon is folded, its bell points up, and TinySOL / Iowa record from the
  front. Grothe & Kob 2019's measured directivity was used only at F3 to 2.1 kHz (B-030, ±3 dB): read it for
  more notes and higher, before building anything. Cheap, and it may show the players' bars themselves are
  directional.
- **(b) The holes' external interaction** (Lefebvre, Scavone & Kergomard 2013): the open holes radiating into
  each other; "the next probe if the user wants the upper peaks pursued" (FAMILIES 11). Sourced.
- **(c) Distributed oblique chimneys** (the bassoon's long, slanted wing / boot holes; bassoon decision 6(b),
  "cheap, never run").
- **(d) A bell nonlinear loss** (A9's remainder; Szwarcberg et al. 2024's C_nl ~0.7). Lower priority: the holes'
  version did nothing for the top.

### 3. Small, cheap, if time is left

- **G2's double closing** (2.3 a period, the state flip): G2 against Ishibashi's Fig. 8 G2 (one closing); is
  the second closing a higher resonance's? A diagnosis, not a reed search.
- **A9's onset question** (a shallow branch at pp from the holes' jet loss): untested; the HB model has no
  internal field, so it needs a ramp in time (`bassoon_b3.py ramps` style) with `hole_loss` 2.
- **C2's opening +12..+16 dB at 1-2 kHz over Ishibashi's** (both our reeds, B-023 / B-161): C2-specific.

## Standing rules (as before)

- Physics only; every value sourced or tagged provisional (CLAUDE.md "Hard rules").
- **No reed searches** (walks, practising-player runs, lip damping or mass passes) **and no lumped-reed
  variants.** The deep reed (`depth/shell_reed.py`) is the reed.
- Experiments live in check scripts and switches that default to today's behaviour. Don't edit air.py,
  double_reed.py or oboe.py.
- Targeted tests only (`tests/woodwind/test_bassoon*.py`, `test_bore_impedance.py`), plus a test for each new
  switch. `test_bassoon_reed_shell.py` restores `bassoon_reed.simulate` after each test (importing
  `bassoon_shell_play` replaces it process-wide).
- Patch with Write / Edit only: no heredocs, no `sed -i`, no `python -c` with backticks. LF, utf-8. ruff on
  named files only.
- `OPENBLAS_NUM_THREADS=1` for parallel jobs; run `.venv/Scripts/python.exe` directly in parallel batches
  (`xargs -P 12`, one log per job, logs under `reports/**/logs/` are git-ignored).
- The `*_harm.npz` signals are not committed (28 MB a run); the JSON / text results are.
- Nothing becomes a default without the user's ear; listening files at -20 LUFS, screened with describe.py
  first (its "below" on the low notes is its range, TinySOL reads the same).
- Commit at milestones on `bassoon-passive`; write each result into the record (LEDGER row, FAMILIES, OPEN,
  README's state, NEXT_STEPS).

## Paste-ready prompt

```
We're continuing the bassoon on branch `bassoon-passive` (not merged; merging is my call). Read
docs/woodwind/BASSOON_SOURCE_EDGE_HANDOFF.md first, then the double-reed record it lists
(docs/woodwind/double_reed/: README, OPEN A1, FAMILIES 11, TOOLS lessons 7-8), and write every result back
into the record (LEDGER from B-162, FAMILIES, OPEN, README's state, NEXT_STEPS).

The question: our bassoon is 8-14 dB too bright above ~1.4 kHz. Through our path the players need a source
8-11 dB darker than ours, yet the one measured (artificially blown) source isn't darker. So it's either a
human source unlike an artificial mouth, or the real path above 1.4 kHz. [Say here whether I've fetched
Brown's IOA papers (they'll be in cache/woodwind/sources/bassoon/), whether Grothe answered, and what I heard
in reports/woodwind/bassoon/passive/listen/.]

Do the handoff's work in order: step 1 if the papers are there, then step 2's path physics, (a) the
directivity reading first, then (b)-(c) as default-off switches played closed loop on the 23 notes. Estimate
run times first, change no defaults, follow the standing rules, and stop for my ear before anything is heard
or adopted. Report with the bar's answer for each variant.
```
