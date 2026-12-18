# Handoff to Claude Fable 5.2: a tuba's lips that play dark at mf

Written 2026-12-16 by Claude Opus 5.5 at the user's request ("if we hit a wall ... I can send a
targeted prompt to a more powerful model"), for Claude Fable 5.2 working in the **tuba
worktree**, `D:\Claude Code Projects\Tutti-tuba` (branch `tuba`, off main). **Discovery plus a
prototype**: find what the door lip is missing on the tuba, so that its top at mf falls as a
tubist's does and grows toward ff as theirs does; show it on held notes; write it up in
`docs/fable/TUBA_TOP_FABLE.md`. The session that wrote this will build from your write-up.

## Where to work, and what not to touch

- Work only in the worktree. It has its own `.venv`: run Python as `.venv/Scripts/python.exe`
  from the worktree's folder. `cache` and `real instrument samples` are junctions into the main
  folder: never delete through them. The main folder
  (`D:\Claude Code Projects\Tutti Physics Based Instruments`) is on another branch with another
  session's work: don't touch it.
- **Never edit** `tuba.py`, `brass.py`, `lips.py`, `lip_soft.py`, `bell.py`, `radiation.py`,
  `steepen.py`, `horn_bell.py`, or any `trumpet_*` / `horn_*` module: caches across the project
  are keyed on their source bytes, and an edit refits for up to an hour. New code goes in
  `tutti/brass/tuba_*` modules and `scripts/brass/tuba_*.py` (or `scripts/brass/fable_tuba_*.py`);
  reports in `reports/brass/tuba2/fable/`. If the fix needs the lip's engine changed (the Rust
  loop behind `lips.simulate`), prototype it as a wrapper or an opt-in input and say so: an
  engine change is the user's call.
- Every `brass.perform` / `lips.simulate` call goes through `tutti/brass/tuba_lab.py` (inside
  `tuba.engine()`: the tuba's piston stroke is read at call time).
- Read the tube with `tuba_bore.frozen()` / `tuba_notes.played(slide_m)`, never
  `tuba.instrument()` (its cache keys are stale; it would refit for up to an hour).
- Read pitch and tone only with `tuba_lab.measure` / `pitch_hz` / `tone`. `lip_soft`'s and
  `horn_lab`'s readers misread a tuba's weak fundamental; `reference.tone` has too few bins below
  ~50 Hz. If `pitch_hz` and `comb_hz` disagree, look at the note before calling it anything.
- Write JSON / text with `encoding="utf-8", newline="\n"`; patch files with Edit / Write, never
  shell heredocs or sed (the shell collapses backslashes; a bad `newline=` empties the file).
- The project's hard rules (`CLAUDE.md`): no invented value presented as data (every value a
  paper, `web: <url>`, `design: optimized (...)` or `provisional: model knowledge (...)`);
  replicate, then relax; check against real players before calling a mechanism done; every
  result reproducible from (code, settings, seed); every listening comparison at -20 LUFS.
- Commit nothing; the user commits.

## The problem

The tuba is being rebuilt on the trumpet's and the horn's stack (`docs/brass/TUBA_PLAYBOOK.md`,
the record `docs/brass/TUBA_PLAN.md`): the Besson BE994's bore refitted with a boundary-element
bell, the trumpet's door lip (`lips.Lip`, from `docs/fable/TRUMPET_SOFT_LIP_FABLE.md`) widened
for the tuba by a sweep (`tuba_notes.LIPS["tuba"]`). At mf every note E flat 1-D4 holds, in tune
(-0.3 +- 6.3 c on the pulled slide). But **from B flat 2 up its top is 15-30 dB brighter than a
tubist's, at every breath and with every lip setting tried**:

1. **Against TinySOL's bass tuba** (Ircam, `real instrument samples/TinySOL tuba/`, ordinario
   pp / mf / ff): the 1.5-4 kHz band re the whole at mf is -55 to -63 dB on C2, B flat 2, F3,
   B flat 3 (pp -55 to -59, ff -23 to -26: **+30 dB from mf to ff**). Its harmonics there stand
   10-19 dB above the noise between them: real. Harmonics 1-8 at mf, B flat 3:
   0 / -3.5 / -15 / -34 / -42 / -48 / -65 / -75 dB; F3: 0 / -1 / -11 / -19 / -32 / -35 / -45 /
   -50.
2. **Ours, heard as the sound power** (the horn's point; `tuba_listen.py points` shows no listening
   point fixes it: 90 / 135 deg are darker at 1.5-4 kHz but 10-20 dB too dark at 4-8 kHz), the
   linear bore: B flat 2 -46 / F3 -38 / B flat 3 -33 dB at 0.6 x the mf breath; at 0.4 x, -46 /
   -46 / -37. **Harmonics 6-8 sit at -28 to -35 dB at every breath from 0.4 to 1.7 x.** The
   bore's steepening adds 12-17 dB more at mf.
3. **It is made at the lips**: in the mouthpiece harmonics 5-8 are already -28 to -32 dB; the bell
   passes them on. The lips are shut 6.3-6.4 % of every cycle at 0.6, 1 and 1.7 x the breath on
   every note.
4. **Iowa's tuba** (`real instrument samples/Iowa MIS tuba/`, a Miraphone CC, 1.52 m from a bell
   pointing up) agrees in direction: on B3 and C4 ours is 3-8 dB brighter on harmonics 3-8. Its
   bands above 1.5 kHz are its hiss (-26 to -38 dB re the whole, flat to 16 kHz), so it bounds the
   top from above only. No third tubist is on disk (URMP's tuba stems were not copied; only the
   mixes are).

Tried, each failing (numbers in `TUBA_PLAN.md` "T3" and "T4"):

- **The breath** (`tuba_mf_breath.py`): 0.4-1 x the provisional mf; the top falls 4-9 dB over
  that range on F3 / B flat 3 and stays 16-30 dB over TinySOL's mf. (The breath itself is
  provisional: no tubist's mouth pressure was found, `TUBA_PLAN.md` "The breath".)
- **T3's lip sweep** (`tuba_lips.py`, 32 lips: mass, Q, width, eye, the channel's thickness, the
  swing's place, open, lever, Q, the contact's Q, pairs, four together): the closed share stays
  4.5-9 %, F3's band at the soft breath -29 to -48 dB.
- **The closing's own dials** (`tuba_top.py`), the trumpet answer's levers: a softer contact
  (`contact_k` 10 -> 0.3) **brightens** the tuba's top (the lips stay shut longer, 7-12 %), the
  reverse of the trumpet; the swing's swept flow off moves the pitch 10-26 c flat, not the top;
  an area exponent of 1 is no darker; the area law's smoothing to 3 mm is the one dial that
  darkens, F3 / B flat 3 -45 / -41 at the soft breath, still 11-22 dB short.

A second, smaller fault, probably related: at the bottom (F sharp 1-G sharp 1) the fundamental
is 5-7 dB stronger than both players' on the bell's axis (and more in the sound power); in the
cup it is the strongest line, as on the horn.

**The question: what physics are the tuba's lips missing, such that at mf they make a top that
falls as steeply as a tubist's (harmonic 8 some 45-75 dB under the strongest on F3-B flat 3) and
brightens by ~30 dB toward ff?** Is it the lips (their closing along a 33 mm width, the tissue's
damping in contact, a second mode, a lip that does not close at mf on this size of lip), the
airway or vocal tract, the mouthpiece (the throat's loss, found real and missing on the trumpet:
TRUMPET_PLAN.md "The two ends' physics"), or a reference problem (is TinySOL's mf unusually dark,
its microphone far or behind a screen)? Check the reference before building on it: a third
tubist's sustained mf notes, from a source you can cite, would settle how dark mf is.

## What to read first

1. `CLAUDE.md`: **Hard rules**, **Conventions**, **Gotchas**, and the tuba's and the trumpet's
   lines in "Where things stand".
2. `docs/brass/TUBA_PLAN.md`: T0 (the readers, why the old ones fail), T3 (the lips: rounds 1-2c,
   the listening points), T4 (this problem's evidence).
3. `docs/fable/TRUMPET_SOFT_LIP_FABLE.md`: the door lip's design and why it closes softly; section
   1.2 (closing is the rule, Bromage 2007; what makes the top is how the lips close).
4. `docs/brass/HORN_PLAN.md` "The notes under E2", "The low register's embouchure", "The listening
   point": the horn's low end, the same symptom at the bottom.
5. Code: `tutti/brass/tuba_lab.py` (the lab), `scripts/brass/tuba_notes.py` (the lips, the table,
   `played`), `scripts/brass/tuba_top.py`, `scripts/brass/tuba_mf_breath.py`,
   `scripts/brass/tuba_listen.py` (the points and the phrase player), `tutti/brass/lips.py`
   (`Lip`'s fields; read only).

## Reproduce the evidence

```sh
cd "D:\Claude Code Projects\Tutti-tuba"
.venv/Scripts/python.exe scripts/brass/tuba_top.py          # the closing's dials, ~2 min
.venv/Scripts/python.exe scripts/brass/tuba_mf_breath.py    # the breath, steepening on / off, ~3 min
.venv/Scripts/python.exe scripts/brass/tuba_listen.py points --table tuba_slide   # every note x point
```

A held note on the linear bore costs ~3 s; with the bore's steepening (`nl=1`) ~43 s.

## What to bring back

`docs/fable/TUBA_TOP_FABLE.md`: what you found wrong in this handoff, the diagnosis with its
sources, the candidate with every value's source, and its checks against the players: on C2,
B flat 2, F3, B flat 3 (and the bottom F sharp 1-G sharp 1, C2) the 1.5-4 kHz band and harmonics
1-8 at mf against TinySOL's (and Iowa's harmonics), the brightening from soft to loud against
TinySOL's pp / mf / ff, every note E flat 1-D4 still holding in tune at mf (`tuba_notes.py table`
on your lip: 36 of 36, within about 10 c), held notes steady (`lip_soft.steady`). A short
listening set at -20 LUFS in `reports/brass/tuba2/fable/listen/` (held F3 and B flat 2 today and
with your lip, TinySOL's same notes beside them). Say plainly what was measured, what was not, and
what is uncertain.

## The prompt

```
You are working in D:\Claude Code Projects\Tutti-tuba (branch `tuba`; its own .venv, run Python
as .venv/Scripts/python.exe from that folder; `cache` and `real instrument samples` are
junctions into the main folder, never delete through them). Don't touch the main folder
D:\Claude Code Projects\Tutti Physics Based Instruments.

Read docs/fable/HANDOFF_TUBA_TOP.md and do what it asks: find why the rebuilt tuba's door lip
plays 15-30 dB too bright above 1.5 kHz at mf from B flat 2 up (against TinySOL's and Iowa's
tubists), at every breath and lip setting tried, and prototype the missing physics on held
notes. Follow its rules exactly: never edit tuba.py, brass.py, lips.py, lip_soft.py, bell.py,
radiation.py, steepen.py, horn_bell.py or any trumpet_* / horn_* module; new code in tuba_* /
fable_tuba_* files; every lips.simulate call through tuba_lab; pitch and tone only by
tuba_lab's readers; every value with its source; listening files at -20 LUFS. An engine change
is the user's call: prototype it as a wrapper or an opt-in input and say so. Write your answer
to docs/fable/TUBA_TOP_FABLE.md. Commit nothing.
```
