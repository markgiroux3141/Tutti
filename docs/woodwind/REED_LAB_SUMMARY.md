# The reed lab so far: a summary (2026-12-07)

What was done on the double reeds' pp in the reed-lab sessions of 2026-12-07, in the order it happened,
what it established, and what is waiting on a decision. Details and the commands behind every number are in
`reports/woodwind/bassoon/reed_lab/README.md` and `docs/fable/REED_LAB_DESIGN.md`.

## Where it stands

- **The problem.** Our bassoon's pp is too loud and too bright (brighter than a real ff), because the reed
  slams shut every cycle. A real pp reed does not. The oboe has the same fault.
- **The sound is found; the physics is not.** An invented force that stops the reed touching (the "wall")
  on today's reed gives a pp at TinySOL's level and close to its brightness. You heard it as "pretty close
  in tone".
- **It now behaves over the range.** With the start's click fixed and an embouchure chosen per note, all 20
  notes Bb1-F3 hold at pp and at mf (today's reed: 15 of 20 at each).
- **Nothing is adopted.** The wall is magic, it lives only in a check script, and the bassoon is unchanged.
- **Waiting on you:** the new take in `reports/woodwind/bassoon/reed_lab/listen/wall/`, and the decisions
  at the end of this page.

## The path

### 1. One-number changes: no lever (before the design)

The first cheap checks changed one thing at a time on today's reed: a viscous slit, a nearly-shut operating
point, a lower lipped resonance, and on the oboe a listening player. Put where a real reed works, our reed
lost the register every time.

### 2. The design, and the two-rate reed

The design (`docs/fable/REED_LAB_DESIGN.md`) was asked to plan a detailed reed model. Its cheap checks found
something simpler first:

- **The two-rate reed:** the reed keeps Grothe's measured static law but is about 3 times stiffer for fast
  motion than for slow, changing over at about 0.5 ms.
- Pinched nearly shut by the lips, it held all 20 pp notes at TinySOL's level and brightness on paper.
- Its two numbers were swept, not sourced, and it had not been heard.

### 3. The papers: a lip's mass

You pointed to Avanzini & van Walstijn 2004 and van Walstijn & Avanzini 2007. Their clarinet reed was
replicated (`scripts/woodwind/reed_lip_bar.py`) because it is published in enough detail to check against.

- Their massless artificial lip does not stiffen the reed for fast motion.
- A relaxed human lip (Gazengel's measured values) does, by 1.4-3.4 times between 400 and 1000 Hz. The lip's
  mass does it, not its damping.
- On the bassoon's tube this lip stops the pp reed shutting but is 11-21 dB too dark.
- This is still a hypothesis for the bassoon: the replica is one clarinet blade, not two arched blades.

### 4. Two listening takes: not adopted

- **First take** (`listen/first_take/`): you heard tuning and attack faults first, and the dark reed as "a
  bassoon that's missing the nasally mids".
- **The retune:** taking the volume lump at the reed's tip off fixed the tuning (59 of 60 whole notes
  against today's 44). A lagging reed seems to supply the compliance that lump stood in for (a hypothesis).
  The attack stayed about twice as slow as today's.
- **Second take** (`listen/`): today's reed is "full and gritty and real" but too bright; the two-rate reeds
  "sound like they're struggling", and adopting one would be a bandaid.

### 5. The insight: a cushion, not a pinch

The two-rate reeds were pinched reeds working near their threshold, which is why they struggled. The real
pp, as inferred earlier from TinySOL (the "hand of God" run), is different: the reed swings widely, from
about 0.12 to 0.5-0.75 of today's rest opening, and turns round just before it touches. That is today's reed
with something soft under it. My aim at "a reed that lives nearly shut" was the wrong target.

### 6. The magic cushion

Your call: invent the force, physics aside, and hear whether the sound is right. Three inventions on
today's reed (`scripts/woodwind/bassoon_reed_dyn.py`):

| Invention | What it does | Result at pp |
|---|---|---|
| Wall | A pressure that pushes the blades apart, growing steeply as they near shut | The one that works |
| Brake | Damping that grows as the reed closes | Stops the shutting on 6 of 6 test notes, 12 dB too bright above 1 kHz |
| Flow floor | Air keeps passing after the reed shuts | Holds 7 of 20 notes |

The wall with a slightly tighter embouchure held 11 of 20 notes, never shut, at -16.7 dB re ff (TinySOL
-16.6) and -3.2 dB above 1 kHz re TinySOL. The notes F#2-D3 jumped to the octave. You heard the take
(`listen/magic/`): **"wall" is pretty close in tone, if it can be made to behave in its attack and pitch.**

### 7. The wall, behaving

- **The click was a fault of the simulation's start, on every reed.** The reed starts open and the tongue
  snaps it shut at time zero, 25 ms before the note. Today's bright reed masks it. Starting the reed shut
  under the tongue removes it (-16 to -48 dB re the held note).
- **The bright hump after the start follows the breath's overshoot.** It is cut to 0.75 at pp and 0.5 at mf.
  The low notes need some of it to start.
- **The octave jumps are the tube's preference for a reed that never beats.** On F#2-A2 the second resonance
  is taller than the first and sits on its octave. Each note still has an embouchure and wall strength that
  holds the fundamental, so the take uses a table per note (more open from F#2 up; B2, C3, C#3 and D3 also
  take a mild two-rate stiffening).
- **Pitch.** The plain wall is 10-30 cents sharp on the low notes; the stiffening takes about 15 cents off.

| Reed | Dynamic | Whole notes of 20 (within 50 c) | Level re ff (TinySOL) | Above 1 kHz re TinySOL | Onset |
|---|---|---|---|---|---|
| Today's | pp | 15 (12) | -6.9 dB (-16.9) | +15.0 dB | 0.04 s |
| Wall | pp | 20 (18) | -15.6 dB (-17.3) | +5.5 dB | 0.05 s |
| Wall, stiffened | pp | 20 (17) | -14.3 dB (-17.3) | +3.5 dB | 0.06 s |
| Today's | mf | 15 (11) | -3.3 dB (-9.1) | +6.0 dB | 0.04 s |
| Wall | mf | 20 (16) | -7.8 dB (-9.1) | +3.2 dB | 0.04 s |

Faults left in the take: the scale is uneven in level where the embouchure changes (pp G#2, A2 and E3 about
6 dB loud, D3 7 dB quiet and warbling), B2 is 18 dB too dark above 1 kHz, B2 and D#3 warble for 0.25 s at
the start, and Bb1's pp holds on one setting only. A2, D3, D#3 and E3 are 75-134 cents flat on every reed:
that is the tube's stuck fingerings.

## What stands, whatever comes next

- The tube, the flow law and the reed's static law are not the fault. The fault is what happens in the last
  part of the closing.
- A reed that turns round before touching gives the real pp's level and darkness. A pinched reed does not
  sound right, however good its numbers.
- A reed that never beats loses the help beating gives in holding the fundamental, so the embouchure has to
  do more, note by note.
- Measures have misled twice (band matching against the ear; an onset measure fooled by the tongue's blip).
  Each new measure is now checked against envelopes and TinySOL before it is trusted.

## Decisions to think about

1. **The take in `listen/wall/`.** Is the attack right now? Does the stiffened version cost the tone you
   liked, in exchange for better pitch?
2. **The start fix.** Starting the reed shut under the tongue is a real fix for today's bassoon. It changes
   the first 25 ms of every render, so it is not applied. Apply it?
3. **The per-note embouchure.** It is a hand-picked table. The options are a fitted rule (as the oboe's
   per-note reed openings), or fixing the tube first, since part of the octave trouble from A#2 up is our
   second resonance sitting 40-90 cents flatter than the measured one.
4. **What the force is.** (Update, 2026-12-07 evening: the inverse is done, `reed_lab/README.md` "The
   inverse". At the mean flow Grothe measured, the real pp's motion needs the wall itself on today's
   lips: the same form and w 0.13-0.175, a 430-915 Pa push where the reed turns round at ~0.2 S0. It is
   not a loss; the bare reed's static curve allows at most a quarter of it, so it comes from the lips or
   the motion. Later the same evening: the lipped reed's falling branch (Grothe Fig. 4.22, digitized)
   gives a quarter to an eighth of it; his ~1 kPa hysteresis between rising and falling pressure,
   "possibly friction between the lateral contact areas" (p. 85), gives 574-670 Pa at the turning
   points, the size needed. His residual leak (Eq. 4.29, `leak_scale`, off) on all 60 notes: pp 0.6 dB
   quieter, 1.3 dB less above 2 kHz, the reed still shuts. Then that hysteresis built as friction at
   the blades' sides (check script, variants `x`; it reproduces Grothe's two branches statically): it
   holds the shut reed shut as hard as it holds the closing reed open, so the shut share grows (0.13 to
   0.15), and as a loss it silences half the notes at today's embouchure (19 / 20 whole at the wall's,
   only 3.5 dB darker above 2 kHz, 10 dB short of TinySOL). Friction is not the wall; the sourced static
   candidates are spent. Next steps are the user's call.) Candidates, none tested: air squeezed out between the closing blades, friction
   where the blades meet at their edges (Grothe saw about 1 kPa of hysteresis, against a pp breath of 1.5-2
   kPa), and a flow that outlives the visible slit. Two tools are ready to plan: an inverse run that asks
   what force the hand-of-God motion needs at each opening and speed, and the design's small shell model of
   one blade with lips.
5. **The oboe.** The same wall may be its pp and brightness too. Not tried.

## Where things are

| What | Where |
|---|---|
| The design and its checks | `docs/fable/REED_LAB_DESIGN.md` |
| Every result, with commands | `reports/woodwind/bassoon/reed_lab/README.md` |
| The bassoon's status | `docs/woodwind/BASSOON_PLAN.md`, "Status" |
| The patched reed and its sweeps | `scripts/woodwind/bassoon_reed_dyn.py` (`check` proves it equals today's reed with the options off) |
| The listening takes | `scripts/woodwind/bassoon_reed_dyn_listen.py` (`--set retuned`, `magic`, `wall`) |
| The published reed with lips | `scripts/woodwind/reed_lip_bar.py` |
| The takes (WAVs, not in git) | `reports/woodwind/bassoon/reed_lab/listen/first_take/`, `listen/`, `listen/magic/`, `listen/wall/` |

To make the newest take again (about 4 minutes on an idle machine):

    uv run python scripts/woodwind/bassoon_reed_dyn_listen.py --set wall --walks pp mf --jobs 10
