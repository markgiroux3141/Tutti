# Harp HP4 handoff: the sound (radiation)

Written 2026-12-04 at the end of HP3's session, for a fresh session. The prompt to paste is at
the end.

## Where things stand

The work is on branch `pedal-harp`, in worktree `D:\Claude Code Projects\Tutti-pedal-harp`. It
is not merged.

| Milestone | Commit | The user's verdict |
|---|---|---|
| HP1, one string | 672c955 | accepted by ear |
| HP2, the body | 5720d7b | option A: the colour is judged after HP4 |
| HP3, the coupled harp | 96d149e, + the tuning scatter | "everything sounds good so far" |

Read, in this order:
1. `docs/strings/HARP_PLAN.md`: its Status sections (HP3 first), "Radiation", "Tone
   references", and the Milestones' HP4.
2. `reports/strings/harp/hp3/README.md`.
3. `reports/strings/harp/hp2/README.md`: its "What does not hold" section and options B-E.

The code:
- `tutti/strings/harp/strings.py`: HP1's strings and the pluck.
- `tutti/strings/harp/body.py`: HP2's body. `BodyModes.pressure_ports` is the provisional sound:
  each mode's net outward volume (board plus holes) as a monopole at 1 m.
- `tutti/strings/harp/coupled.py`: HP3. `perform(events, seconds)` gives a `Performance`
  (forces at the 94 ports, the axial forces); `sound(perf)` is the provisional sound. HP4
  replaces `sound`'s radiation.

`HARP_TUNING` is the default harp: a seeded scatter of 3 cents per string (the user's choice).

## HP4, as the plan has it

- **Build:** the radiation. The plan starts from the violin's way: each mode a monopole of an
  effective area, the holes as volume flow (`tutti/strings/violin/body.py: radiativity`,
  `body_fit.py: modal_radiativity`).
- **Checks:** Le Carrou 2010 (`cache/sources/harp/physics/lecarrou_2010_harp_radiation.pdf`):
  - omnidirectional below ~220 Hz;
  - lobes from 250 to 892 Hz;
  - the equivalent source climbs the box with frequency.

  A harp is a tall box with a line of strings on it, so a single monopole is probably not
  enough above ~250 Hz.
- **Done when:**
  - the user accepts the single notes per register at p / mf / f against VCSL and RWC (in
    `real instrument samples/`);
  - decays per register are within ~30 % of VCSL's.
- **Then:** the ladders on the body and the strings, until the user picks.

## Open items that HP4 meets (bring options, the user decides)

1. **The colour is dark, and string 31 decays 3x too slowly** (0.21 /s against Le Carrou's
   0.68). The body takes too little in the middle band. HP2's options B-E are in its README; the
   user deferred them to after HP4. HP4's per-register decays against VCSL will show how far
   off this is.
2. **The wound strings are too stiff.** Their inharmonicity is 1.7x VCSL's B1 (B = 9.8e-5
   against 5.6e-5, fitted to partials 1-12): the config's bending stiffness counts a solid steel
   core.
   - Check E1, G1, D2 and F2 the same way.
   - Then offer the user a fit of the wound strings' EI (tag it `design: optimized`).
   - It moves every bass render.
3. **TU Berlin's anechoic harp** (the plan's Open item 3): the subset to fetch is the user's
   call (one note per register at ff and pp, the front mics; or all 3.46 GB). It is calibrated
   in pascals at 2.1 m with 32 mics, so it is the best check of the radiation's level and
   directivity. Its documentation is in `cache/sources/harp/references/tu_berlin_2017/`.
4. **The room:** none yet. All the references are recordings in rooms (VCSL, RWC) or anechoic
   (TU Berlin). Compare decays and spectra, and keep the replica dry and anechoic.

## Measured rates (for estimates)

- `coupled()` for the whole harp: ~1 s; a 4 s single note's `perform`: ~9 s; `sound`: ~6 s.
- HP3's listening set: ~4 min; `tests/strings/test_harp_coupled.py`: ~30 s.
- `tests/strings/test_harp_body.py` + `test_harp_string.py`: ~25 s.

## The prompt to paste

```text
Continue the Tutti concert pedal harp: HP4, the sound (the radiation).

Work in the worktree D:\Claude Code Projects\Tutti-pedal-harp (branch pedal-harp, not merged).
Read docs/strings/HARP_HP4_HANDOFF.md first, then what it lists (HARP_PLAN.md's Status sections
and HP4, the HP3 and HP2 READMEs). HP1-HP3 are built and accepted by ear.

Rules for this session:
- Tool calls: keep them simple. The Bash guard refuses compound commands that mention git or
  chain steps. Write scripts with the Write tool. Commit with simple git commands, one at a time,
  on pedal-harp, with the trailer
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>.
- Python: use the main checkout's interpreter,
  "D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe", with
  PYTHONPATH=<worktree> and WITHOUT -I for module code (with -I the main checkout's tutti, which
  has no harp, is imported). -I is fine only for scratch scripts that insert sys.path.
- Data: the sources are in the main checkout's git-ignored cache/sources/harp/ and
  real instrument samples/ (VCSL concert harp, RWC harp, Commons harp techniques).
- Testing and timing: targeted tests only. Estimate run times from the handoff's measured
  rates before calling anything quick.
- Values: every value carries a source. Tag moved values "design: by ear" or
  "design: optimized (...)". Never present invented values as data.
- Changes: bring sourced options before changes that invalidate renders (the radiation model's
  form, the wound strings' EI, HP2's options B-E); the user decides. Ask before any Rust port
  or before downloading TU Berlin's audio (ask which subset).
- Listening: at -28 LUFS, loudness-matched. No EQ or filters; relaxing moves physical values
  only. Check against reality (VCSL / RWC decays and spectra, Le Carrou 2010) before calling a
  mechanism done.
- Reporting: flag diminishing returns and report progress unprompted. Update the Status
  section of docs/strings/HARP_PLAN.md and write reports/strings/harp/hp4/README.md with a
  listening guide.
- Files: never run ruff --fix/format on a $VAR file list (explicit lists only); LF line
  endings; encoding="utf-8" in read_text/write_text; no backticks in python -c.

Start by reading Le Carrou 2010 and the violin's radiation code, then bring me the options for
the harp's radiation model (with sources and numbers) before building.
```
