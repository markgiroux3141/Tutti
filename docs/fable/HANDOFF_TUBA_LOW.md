# Handoff: the tuba's lowest notes carry too much fundamental

Written 2026-12-17 in the tuba worktree (branch `tuba`) at the playbook's stop point 1
(docs/brass/TUBA_PLAYBOOK.md "When to stop": "the fundamental stays strong with the wide lip").
A second measure was taken first. The question is whether the fault is the lips or the tube,
and what physics is missing. Answer with sources, prototype on held notes, and bring it back for
the user's ear. **The user decides whether this handoff is run.**

## Where to work, and what not to touch

- The worktree `D:\Claude Code Projects\Tutti-tuba` has its own .venv. Run Python as
  `.venv/Scripts/python.exe` from that folder.
- `cache` and `real instrument samples` are junctions into the main folder: never delete
  through them.
- Don't touch the main folder `D:\Claude Code Projects\Tutti Physics Based Instruments`.
- Never edit `tuba.py`, `brass.py`, `lips.py`, `lip_soft.py`, `bell.py`, `radiation.py`,
  `steepen.py`, `horn_bell.py`, `horn_embouchure.py`, or any `trumpet_*` / `horn_*` module.
  Caches are keyed on their source.
- New code goes in `fable_tuba_*` files; reports go in `reports/brass/tuba2/fable_low/`.
- Read the tube via `tuba_lab.tube()` / `tuba_player.tube()`, never `tuba.instrument()`.
- Every take goes through `tuba_player.play` or `tuba_horn.simulate` / `held`, inside
  `tuba.engine()`, with the player's radiation (`tuba_player.played()`'s `rad`: the sound power
  of the bell by boundary elements). A take without it reads the 1D bell's radiation, which is
  not what the references are compared with (this session's first pilot made that mistake).
- Read pitch and tone only with `tuba_lab`'s readers (`pitch_hz`, `measure`, `comb_hz`).
- Write JSON and text with `encoding="utf-8"`, `newline="\n"`.
- An engine change is the user's call: prototype it as a wrapper, or as an opt-in input the way
  `horn_embouchure` carries the lips' width and mass per sample, and say so.

## The tuba as it stands

The Besson BE994's bore, fitted to its measured (open) impedance, 12 resonances 12.4 c rms, the
pedal's -7 c (TUBA_PLAN.md "T2"), with:

- its bell by boundary elements (T2);
- the trumpet's door lip at the PT-50's 33 mm, Fable's lip from docs/fable/TUBA_TOP_FABLE.md
  (a mass floor of 3 kg/m², no contact spring, `q_closed` 1; `tuba_horn.LIP`, `mass_track`);
- compensating valves; a chart chosen by playing, B0-F4;
- the dynamics (`config/brass/tuba_play.json`): every note in tune from pp to ff at tubists'
  sound power;
- the player, with Fable's release on slurs up (docs/fable/TUBA_SLURS_FABLE.md, adopted by
  ear 2026-12-17).

## The problem (TUBA_PLAN.md "T8", reports/brass/tuba2/t8/)

**Against a tubist measured in sound power** (TU Berlin, Weinzierl et al. 2017, 32 calibrated
microphones in an anechoic room; `reports/brass/tuba2/fable/tuberlin.json`, from
`scripts/brass/fable_tuba_tuberlin.py`), the fundamental under the strongest harmonic (dB):

| note (fingering, partial) | TU Berlin pp / ff | ours pp / ff |
|---|---|---|
| F sharp 1 (2 3, 2nd) | -16.7 / -22.7 | -3.4 / -7.9 |
| A sharp 1 (open, 2nd) | -13.8 / -19.3 | -12.3 / -17.3 |
| C2 (4, 3rd) | -8.5 / -15.5 | -2.3 / -8.6 |
| F2 (open, 3rd) | 0.0 / -6.2 | -6.4 / -11.8 |
| A sharp 2, D3 | 0.0 / -2 | 0 / -1.5 to -5.7 |

So F sharp 1 is 13-15 dB too strong, C2 6-7 dB; A sharp 1 is right, F2 6 dB weak. At mf
(`t8/scan.json`, `t5/check.json`) TinySOL's tubist agrees: ours from F sharp 1 to D2 is 5-9 dB
under the strongest, his 10-22, and the excess follows the fingering, not the pitch (A1 on
valve 2 and A sharp 1 open are right; F sharp 1 on 2 3, G1 on 1 2, C2 on 4, C sharp 2 on 2 3, D2
on 1 2 are not). **Iowa's tubist is not a reference for the fundamental's level**: his recordings
carry 9-14 dB less fundamental than TU Berlin's sound power on every low note at ff (his chamber
or microphone).

**The lips' dials don't reach it** (`scripts/brass/tuba_low.py pilot | mass`, `t8/pilot.json`,
`t8/mass.json`; held notes on the linear bore at mf with the player's radiation). The lip's mass
by the note (`tuba_horn.mass_track(lip_hz, mass_x)`, the horn's answer to the same fault) moves
the fundamental 3-6 dB at a quarter of today's mass, and the notes hold over fewer tensions; the
bottom (B0-F1) stops holding. The largest opening and q move it 0-4 dB, mostly the wrong way. The
lip is as wide as the cup already (the horn's fix was a lip 1.75 x wider than its own).

**A clue: the mouthpiece looks alike, the radiation does not.** In the cup the four pilot notes
have the fundamental strongest and the harmonics falling 1-2 dB each (C1 0, -0.9, -1.9, -4.9;
F1 0, -0.9, -2.4, -4.5; A sharp 1 0, -1.3, -3.3, -6.4; D2 0, -2.2, -5.8, -11.2), the lips shut
7-10 % of the cycle. In the radiated sound power the fundamental is 16.2 dB under the strongest on
C1, 6.7 on F1 (valve 4), 15.8 on A sharp 1, 5.9 on D2 (1 2). So the note-to-note difference is
made between the cup and the air, at the fundamental, on valved tubes. The BE994's impedance was
measured open only: nothing checks the valved tubes' lowest resonance or the tube's transfer at
40-75 Hz.

## The questions

1. **Source or path?** Split it the way the oboe's "hand of God" did: our tube driven by a
   measured tubist's mouthpiece pressure or flow on a low note (sources: tuba / bass trombone /
   horn players' mouthpiece pressure waveforms and spectra in the low register; the lips' open
   and closed shares), and ours on a measured transfer. Is the excess in the cup spectrum, in the
   tube's input-to-radiation transfer at the fundamental, or both?
2. **The valved tubes at the fundamental.** Why does the fundamental radiate 10 dB more on 2 3,
   1 2 and 4 than on open and 2? Look at the lowest resonance of each valved tube against the
   note's fundamental (its frequency and height, the valve loops' bends, the compensating loops),
   the radiation at 40-75 Hz (the boundary-element bell's low end, the sound power's reading of a
   50 Hz partial), and the measured impedances of other BB flat tubas with valves down if any
   are published.
3. **A candidate** that brings F sharp 1-D2 to a tubist's sound power without losing A sharp 1,
   F2 and the rest. Check it against:
   - TU Berlin's nine notes at pp and ff, TinySOL's at pp, mf, ff (not Iowa's level of the
     fundamental);
   - every note B0-F4 holding in tune at pp, mf, ff (`tuba_dynamics.py check` on a copy);
   - the slur screen (`tuba_phrases.py slurs --player player --seeds 1,2,3`) if the lips change.

## What to read first

- docs/brass/TUBA_PLAN.md "T2", "T5" and "T8"
- docs/fable/TUBA_TOP_FABLE.md (its section 5: the tone against three tubists)
- docs/brass/HORN_PLAN.md "The notes under E2" and "The low register's embouchure"
- `tutti/brass/tuba_horn.py`, `tutti/brass/tuba_bore.py`, `tutti/brass/tuba_radiation.py`,
  `scripts/brass/tuba_low.py`, `scripts/brass/fable_tuba_tuberlin.py`
- `tutti/brass/lips.py` (`Lip`'s fields; read only)

## Reproduce the evidence

```sh
cd "D:\Claude Code Projects\Tutti-tuba"
.venv/Scripts/python.exe scripts/brass/tuba_low.py scan       # from t5/check.json, seconds
.venv/Scripts/python.exe scripts/brass/tuba_low.py pilot      # 324 held notes, ~6 min
.venv/Scripts/python.exe scripts/brass/tuba_low.py mass       # 1 170 held notes, ~19 min
```

A held note costs ~2-3 s on the linear bore and ~40-60 s with the bore's steepening (`nl=1`,
what is played); the radiation is prepared once per worker.

## What to bring back

`docs/fable/TUBA_LOW_FABLE.md`, covering:

- what you found wrong in this handoff;
- the sources on low brass mouthpiece pressure and on valved tubes' low resonances;
- the diagnosis (source, path, or both);
- the candidate, with every value's source;
- its checks as above.

Also bring a short listening set at -20 LUFS in `reports/brass/tuba2/fable_low/listen/`: a slow
low line (B flat 1 F sharp 1 G1 C2 D2 F2 B flat 1, held notes at mf) and the same at ff, today's
tuba against yours, with TinySOL's tubist on those notes beside them. Say plainly what was
measured, what was not, and what is uncertain.

## The prompt

```
You are working in D:\Claude Code Projects\Tutti-tuba (branch `tuba`; its own .venv, run Python
as .venv/Scripts/python.exe from that folder; `cache` and `real instrument samples` are
junctions into the main folder, never delete through them). Don't touch the main folder
D:\Claude Code Projects\Tutti Physics Based Instruments.

Read docs/fable/HANDOFF_TUBA_LOW.md and do what it asks: find why the rebuilt tuba's lowest notes
(F sharp 1 to D2 on valved tubes) radiate 6-15 dB more fundamental than a tubist measured in
sound power (TU Berlin), when the lips' mass, opening and q cannot move it far enough; split
source from path with sources on low brass mouthpiece pressure and valved tubes' low
resonances; and prototype the missing physics on held notes. Follow its rules exactly: never
edit tuba.py, brass.py, lips.py, lip_soft.py, bell.py, radiation.py, steepen.py, horn_bell.py,
horn_embouchure.py or any trumpet_* / horn_* module; new code in fable_tuba_* files; every take
through tuba_player / tuba_horn inside tuba.engine() with the player's radiation; pitch and tone
only by tuba_lab's readers; every value with its source; listening files at -20 LUFS. An engine
change is the user's call: prototype it as a wrapper or an opt-in input and say so. Keep what
Fable's lip and release won (docs/fable/TUBA_TOP_FABLE.md, TUBA_SLURS_FABLE.md). Write your
answer to docs/fable/TUBA_LOW_FABLE.md. Commit nothing.
```
