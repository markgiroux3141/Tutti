# The soundbox's shell (2026-12-05): built, measured, off by default

The user chose HP2's option C, the shell, to make the harp "richer"
(`reports/strings/harp/release/README.md`, "Your calls" 1 (b)).

My reason for recommending it was:
- T1's modal mass is about half the real one (Le Carrou 2007 Table II);
- a heavier T1 couples less to strings 27-30;
- so partial 1 of E3 / string 30 would come down against partials 2-8, and their decays would
  lengthen.

**The shell is built and checked, and that reason does not hold.** A 6 mm curved beech shell
carries the cavity's pressure in its membrane. It barely moves at T1 / A0, and it changes the
middle strings' partials by about 1 dB, against a 10-30 dB gap. It stays in the code as an
option, off by default: every render is bit-for-bit as before (checked against b480eac).

**What the measurements turned up instead** ("Richer: what the references say"): against TU
Berlin's anechoic harp, the fair reference, the model's A3 is *richer* than the real one, not
purer. "Too pure" holds only for E3 and string 30, whose partial 1 sits on T1 / A0. The middle
register's fault is where the body's peaks fall, not too little harmonic content. That needs your
call ("Your calls").

| What | Command | Time |
|---|---|---|
| the variants' fits and checks, the sound, the rib probe | `uv run python scripts/strings/harp_shell_check.py [fit] [sound] [rib]` | ~20 min (the first run reduces each shell ~100 s) |
| the listening file | `uv run python scripts/strings/harp_anechoic_listen.py` | ~1 min |
| the tests | `uv run pytest tests/strings/test_harp_shell.py` | ~20 s (+100 s on the first run) |

## What was built (`tutti/strings/harp/shell.py`)

**The shell:**
- the air model's half-elliptic box (the 0.029 m^3, as wide as the board);
- meshed on the BEM's back grid, refined 2 x 2, so each facet lies in one air cell and one BEM
  panel (8928 facets, 29 345 unknowns);
- 6 mm beech plywood: Le Carrou 2007 p. 560, his thesis p. 18 ("multiplis de hetre"), Waltham et
  al. 2008. The plywood's moduli are provisional (Wood Handbook beech, cross-banded);
- four hoops, provisional: number, places and size are unpublished for the Camac. Bell's Salvi
  has four struts;
- the holes cut out, the ends clamped.

**The element:** flat facets, a constant-strain membrane plus Morley's plate.
- The unknowns are the vertices' translations and one rotation per edge, shared across a fold,
  so a faceted curved shell needs no drilling term.
- It is checked against closed forms (`tests/strings/test_harp_shell.py`):

| case | error |
|---|---|
| simply supported plate | 0.3 % |
| clamped plate, from below as Morley's should | 1 % |
| orthotropic plate | 1 % |
| a free cylinder's ring modes n = 2-4 | 0-0.3 % |
| its breathing mode | 0.2 % |
| rigid motions of a curved patch | no strain energy |

**In the body** (`body.Options(shell=True)`):
- the shell is reduced (its modes to 5 kHz, plus static shapes for moments along the rim and for
  each air cell's pressure, re-diagonalised);
- the board's edge slope is joined to the shell's rim rotation by a spring per metre
  (`Free.joint_n_rad`);
- its normal motion changes the air cells' volumes;
- it radiates through its back panels, the BEM's own (no new BEM solve);
- it loses its plywood's loss factor.

## What the shell does

`fit.json`: per variant, the joint and the end correction fitted to T1 / A0, then HP2's checks.

| | hoops 20 mm, box compliance x 1.0 | hoops 20 mm, x 1.25 | no hoops, x 1.0 | no hoops, x 1.25 | rigid walls (HP2) | measured |
|---|---|---|---|---|---|---|
| T1 / A0 | 148.5 / 177.0 | 149.2 / 172.5 | 148.4 / 177.0 | 149.2 / 172.6 | 148.6 / 172.0 | 152.2 / 168.5 |
| joint (N m / rad / m) | 535 | 707 | 570 | 775 | (edge 591) | |
| shell's share of T1's / A0's kinetic energy | 0.00 / 0.00 | 0.00 / 0.00 | 0.001 / 0.00 | 0.001 / 0.001 | | "the same order of magnitude" (Le Carrou p. 563) |
| T1 with 2 x 200 g / holes closed (Hz) | -8.3 / +17.1 | -7.5 / +15.8 | -8.3 / +17.1 | -7.5 / +15.8 | -7.3 / +16.0 | -5 / +2.5 |
| Fig. 3, 181-300 Hz, rms | 16.0 dB | 15.0 dB | 15.9 dB | 15.0 dB | 15.5 dB | |

(At x 1.0 the end correction sits on its bound, 1.7, and A0 cannot come down to 168.5.)

- **The shell's walls barely yield:** under uniform pressure, 0.5 % of the air's compliance.
  - HP2's fitted `box_compliance_scale` 1.25 was put down to the shell yielding; it isn't.
  - The scale stays a fitted value, its cause unknown.
- **Its own modes start at 364 Hz** (263 Hz without hoops): 15 below 1 kHz, 76 below 2.5 kHz.
- **Le Carrou's "displacements of the soundbox have the same order of magnitude as those of the
  soundboard"** is then most likely the box moving whole (the global modes, which HP2 puts in as
  measured), not the shell flexing.
- **So the shell does not supply T1's missing mass:** Table II's shifts are unchanged, and the
  xfail stays, its reason corrected.

**The middle strings** (`sound.json`, mf, through the box; partials 2-4 dB re partial 1):

| | E3 (28) | string 30 | B3 (24), partial 2 |
|---|---|---|---|
| rigid walls | -28.8, -23.5, -32.2 | -18.9, -22.3, -25.1 | +3.0 |
| with the shell | -28.7, -23.5, -31.2 | -18.2, -21.7, -23.9 | +3.6 |
| real (VCSL / RWC, rooms) | -7 to -19, -2 to -20, -9 to -26 | +9 to +21 over partial 1 | -12 to -37 |

## Richer: what the references say

**A3 (string 25) against TU Berlin's anechoic harp**, the only anechoic reference (`listen/`,
`manifest.json`):

| A3 | centroid | partial 2 (dB re 1) |
|---|---|---|
| model p / mf / f | 382 / 408 / 445 Hz | -1.3 / -1.2 / -0.6 |
| TU Berlin pp / ff (anechoic) | 91 (low-frequency noise at pp) / 237 Hz | -14 / -19 |
| RWC P / M / F (room) | 235 / 235 / 257 Hz | -41 / -46 / -38 |

- **The model's A3 is the brighter one, against every reference**, anechoic and room (VCSL has
  no A3).
- **"Too pure" holds where partial 1 sits on T1 / A0:** E3 (165 Hz) and string 30 (139 Hz),
  between T1 (149) and A0 (172).
  - Those two are measured on this Camac (Le Carrou).
  - VCSL's and RWC's harps are other makes, whose T1 / A0 may sit elsewhere: Bell's Salvi has
    its air mode at 176 Hz.
- **So the middle register's fault is the body's peaks falling on different notes** from the
  reference harps': at 150-175 Hz (partial 1 of E3 / string 30) and 440-500 Hz (partial 2 of
  A3 / B3).
  - A note-by-note match to another harp is a weak target.
  - The robust one is the register's average, over many notes.
- The references were known to be rooms (HP4 README, "Fairness"); the release pass judged E3
  against them anyway. This corrects that.

**The rib, as a probe of authority** (`rib.json`, HP2's option E, unfitted):

| rib stiffness | x 1 | x 0.5 | x 0.25 |
|---|---|---|---|
| T1 / A0 | 148.6 / 172.0 | 142.0 / 169.1 | 136.6 / 167.8 |
| Fig. 3, 181-300 Hz rms | 15.5 dB | 14.3 dB | 7.8 dB |
| E3 partials 2-4 | -28.8, -23.5, -32.1 | -31.3, -36.0, -35.5 | -37.8, -41.5, -42.1 |
| A3 partials 2-4 | -1.9, -18.2, -10.2 | -10.2, -13.5, -10.3 | -15.9, -20.0, -14.8 |

- A softer rib fills Fig. 3's 200-300 Hz gap and moves A3 toward TU Berlin.
- But it makes E3 / string 30 purer still: the rib alone is not the lever for E3.

## Listening (`listen/anechoic_25_A3.wav`, -28 LUFS, each excerpt matched)

In order:
1. the model's A3 at p, mf and f (anechoic, 2.1 m);
2. TU Berlin's anechoic A3 at pp and ff;
3. RWC's A3 at P, M and F (a room).

What to listen for:
- whether the model sounds richer or poorer than the anechoic harp (TU Berlin);
- how much of what the room recordings have is the room.

## Your calls

1. **The shell:**
   - (a) keep it as a tested option, off (my pick; the default is unchanged);
   - (b) remove it.
2. **The target for "richer":**
   - (a) judge the middle register against the anechoic reference and the register's average,
     not single notes of other harps (my pick);
   - (b) bring the room in: the room engine is VST Experiments', ported later by snapshot
     (ORCHESTRA_REPO_PLAN OS2-OS3), your call.
3. **If, after listening, the body's peaks are the fault:** HP2's option B (statistical box modes
   from 181 Hz, to Fig. 3's 200-300 Hz) is the measured gap.
   - E (the rib) moves Fig. 3 the right way but measured values with it.
   - A softer rib is also a probe of where A3's partial 2 comes from.
4. **The gut's air law** (the release pass's call 2): the shell does not change E3's decay (its
   share of T1 / A0 is nil). The call is open as it was.
