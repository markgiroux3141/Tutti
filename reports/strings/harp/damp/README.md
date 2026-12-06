# Placing: a string played again while it rings (2026-12-06)

The user heard "weird clicky scratchy sounds" in the first K. 299 bar
(`reports/strings/harp/pieces/`). They asked how a real harp handles a string that is still
ringing, and to build whatever the piece needs.

## What a harpist does

- The harp has no damper pedal. The seven pedals only move the discs, which change pitch.
- Strings are stopped by hand:
  - **placing**: the finger is set on the string before the pull, which stops a ringing string
    almost silently;
  - fingers alternate on repeated notes;
  - the flat of the hand or palm damps, mostly in the bass (HP6, not built).
- A finger landing on a moving string is new physics for the model. The gesture had only ever
  started from rest.

## What the clicks were

Every loud transient in the bar matched a finger landing (±2 ms) on a string still ringing: C6 and
B5 replayed every 250 ms, and the left hand's G4 / E4 / C4 every 0.5 s. The pad is one-sided, and
a ringing string swings ±0.6 mm at the patch (G4). The string bounced off the slowly approaching
pad: 30 separations in 60 ms, force spikes of 0.2-6 N. Each bounce was a click, up to +26 dB re the
note's own attack above 4 kHz (G4, string 20, ringing 316 ms). Between the notes, the bar's level
above 4 kHz reached **+10 dB over its loudest attack**.

## The reference: RWC's real damps

`scripts/strings/harp_damp_reference.py` → `reference.json`.

- **Source:** RWC's staccato runs (harps 191 / 192 / 193 at F / M / P, every string, each note
  plucked then stopped by the player), 451 notes measured.
- **Measured per note:**
  - the damp's start: a 10 dB fall within 25 ms, at least 30 ms after the peak;
  - the fall to −30 dB;
  - the most above 4 kHz in the 15 ms from the damp's start, re the note's attack and re the
    level just before.

| register | n | above 4 kHz re attack, median (IQR) | re just before | fall to −30 dB, median (IQR) |
|---|---|---|---|---|
| top 00-6 | 61 | −40 (−51..+2) | −0.3 (−1..+1) | 194 ms (144-334) |
| upper 7-13 | 48 | −33 (−45..−23) | +1.0 (−1..+9) | 135 ms (56-239) |
| upper-middle 14-20 | 51 | −20 (−25..−15) | +2.7 (−1..+11) | 162 ms (54-414) |
| middle 21-27 | 52 | −8.6 (−15..−3) | +12.4 (0..+21) | 208 ms (89-389) |
| low middle 28-33 | 46 | −11 (−18..−6) | +1.1 (−1..+5) | 384 ms (214-611) |
| wound 34-45 | 93 | −10 (−15..0) | +1.0 (0..+2) | 416 ms (220-534) |

A real damp adds little above 4 kHz. The "just before" level includes RWC's rooms, which keep the
treble's tail up. The model is dry, so its own ringing above 4 kHz is far lower (G4 at 316 ms: −22
to −37 dB re its attack). That makes "re attack" the robust target here. The falls include the
rooms' tails.

## What did not work: placing by contact mechanics alone (probes, not kept)

All runs were on G4 after 316 ms and C6 after 66 ms, mf, rigid ends.

| probe | separations / 60 ms | above 4 kHz re the ringing before (G4, first bins) | note |
|---|---|---|---|
| the default (pad 0.04 mm from the swinging string) | 30-39 | +61..+64 | the click |
| a soft contact, 2e3-1e5 N/m | 9-17 | +40..+64 | the window grows to 181-250 ms |
| start outside the swing, faster approach | 8-11 | +35..+56 | the fast approach clicks itself (20 dB / decade) |
| contact stiffening with force (Serina-like k + m F) | — | — | unstable in the pull (kN forces); the pluck changes (window 91 ms) |
| contact held through the pull (bilateral) | 0 | +47..+57 | no bounces; the pinned string's segments ring (4.3 / 5.2 / 6.0 kHz) |
| held, meeting the swing at its extreme at 4 mm/s | 0 | +43..+48 | C6 lands 66 ms late |

The bounce goes once the contact can't break. What remains is the pad pinning the string: the
segments either side of it ring on, because a one-patch pad reflects them instead of absorbing
them. A real fingertip takes the string into 1-2 cm of soft, lossy pulp. A single contact node
can't hold that without a distributed pad model, so I stopped there.

## First pass: placing as the skin's loss (`finger.Gesture.place_s`, `finger._place`)

Superseded by the second pass below: its loss stopped the strings 10-20x faster than RWC.

The finger rests on the string for `place_s` before the gesture. With the string pressed into the
pad, the skin's loss (`Pad.skin_r_n_s_m`, 1 N s/m, Wiertlewski & Hayward 2012) acts on the patch's
velocity.

- **Fade-in:** the loss fades in over `place_ramp_s` as the pulp takes the string. A step in the
  loss would be a force step R·v, a click.
- **Solved exactly:** the string's modal state space with the damper's full matrix
  `R sw swᵀ / M`, stepped through 64 levels of the fade-in. The diagonal approximation fails:
  in the treble R exceeds the string's 2 Z0 (0.4-1 N s/m), so the damper pins rather than damps,
  and the full matrix carries that.
- **Wound strings:** 2 Z0 is 5-6 N s/m, so the same loss damps slowly. They need ~100 ms.
- **Then the gesture:** it starts from what is left, at its usual 4 mm/s landing.
- **On a silent string:** the release is bit for bit the one without placing; only the window
  starts earlier (tested).

Above 4 kHz over the whole window (placing, landing, pull), re the first pluck's attack.
Scratch `place_check.py`; the tests pin three of these.

| string | ringing | placing / fade-in | loudest 5 ms bin re attack | re just before | RWC re attack |
|---|---|---|---|---|---|
| C6 (10) | 66 ms | 50 / 20 ms | −6 (the ringing's own level) | −2 | upper −33 |
| B5 (11) | 250 ms | 50 / 20 ms | −14 | −1 | upper −33 |
| G4 (20) | 316 ms | 70 / 40 ms | −13 | +9 | upper-middle −20 (−25..−15) |
| C4 (24) | 500 ms | 70 / 40 ms | −13 | +18 | middle −8.6 (−15..−3) |
| G#2 (35) | 320 ms | 100 / 40 ms | −5 | +1.5 | wound −10 (−15..0) |
| G2 (34) | 300 ms | 100 / 40 ms | −6 | +0.1 | wound −10 (−15..0) |
| A#3 (28) | 320 ms | 100 / 40 ms | −21 | +8 | low middle −11 |

- **Outside the spread:** G4 sits at the edge of RWC's spread. A slower fade-in moves it only
  2-3 dB: the damper pinning G4 rings its segments a little.
- **Matches:** the wound strings match RWC "re just before". Their level re the attack is high
  only because the model's wound strings ring long above 1 kHz (tone3).
- **Not enough time:** with 50 ms the wound strings still swing past the gap, and the landing
  that follows bounces (+2 to +5 dB re attack). Hence 100 ms.

## The first pass's score rules (superseded below)

- A note on a string played earlier is placed. The previous note rings at least 40 % of the gap.
  Placing takes what remains after the gesture, from 30 ms to 100 ms, with a fade-in of 40 ms or
  half the placing, whichever is less.
- **Fast repeats.** A repeat too fast for the full gesture (~184 ms, Chadefaux's ~150 ms pull)
  gets a 60 ms pull (Chadefaux et al. 2012 Table II's shortest contact, 56 ms). Its grip is
  bisected so the release energy matches the dynamic's.
  - At the same grip a faster pull is louder: +1.2 dB at 100 ms and +2.6 dB at 70 ms on C6.
  - A player aims for the same loudness, so the grip falls to 2.6-3.2 N, inside Chadefaux's
    1.3-8.2 N.
  - The release's displacement and kinetic share stay close (C6: 1.21 vs 1.24 mm, 0.30 vs 0.28).
  - The window falls to ~105 ms. C6 sixteenths 250 ms apart then ring ~100 ms each, not ~40.
- **Too fast to replay.** The edition's grace G5, 96 ms after a G5, can't be replayed on the same
  string by any gesture. The ringing G5 stands for it (`merged` in the JSON).

## The first pass's result

Bars 58-59: above 4 kHz between the notes (each attack masked for 25 ms), re the loudest attack.
Scratch `between_notes.py`.

| take | loudest | frames above −30 dB | median |
|---|---|---|---|
| before (from rest, no placing) | **+10.2 dB** | 594 | −26.9 |
| placing | −3.4 dB (25-27 ms after loud notes: their own decaying attacks) | 593 | −26.0 |

The rest of the between-note level is the strings' own ringing in both takes.

**The full passage** (`pieces/k299_entry.wav`, bars 58-64):

- **Render:** 143 notes, 15.6 s, rendered in 28 min (OPENBLAS_NUM_THREADS=4).
- **Placing:** 41-100 ms (median 100). 14 notes use the short pull.
- **Between the notes:** the loudest frame is −2.7 dB re the loudest attack; the median is −33 dB.
- **HF peaks more than 30 ms from any note (13):**
  - the first landings into silence: −58 to −76 dB;
  - the tail: −57 to −59 dB;
  - two at −39 / −41 dB;
  - three at −16 to −23 dB, which are notes' own attacks 31-36 ms after their time.
- **Two notes merged into the ringing string:**
  - the grace G5 (96 ms);
  - a repeated G5 sixteenth 125 ms after the last one (beat 12). The shortest gesture window,
    ~105 ms plus 30 ms of placing, doesn't fit.

  A harpist plays that repeat with two fingers, the second placed as the first lets go. That is
  open.

## Second pass: the damp's speed, placing late, the G5s (2026-12-06, later)

The user heard the first pass's damps as "very sudden ... a bit artificial, like midi". They asked
for the G5s to be played and for more accurate playing technique: a slight sound when a ringing
string is replucked is welcome, the first take's clicks were not.

### The fall (`scratch damp_shape2.py`, `place_fall.py`)

- **The real fall.** RWC's damps, aligned on the −3 dB point (the start: 6 dB within 60 ms;
  2 ms frames, a 3-frame median). Medians (IQR), ms:

  | register | n | −3 to −10 dB | to −20 dB | to −30 dB |
  |---|---|---|---|---|
  | top 00-6 | 64 | 46 (32-65) | 154 (114-193) | 280 (240-345) |
  | upper 7-13 | 56 | 30 (18-51) | 178 (68-276) | 405 (360-552) |
  | upper-middle 14-20 | 55 | 24 (12-34) | 78 (52-292) | 390 (168-541) |
  | middle 21-27 | 54 | 13 (8-31) | 66 (42-162) | 418 (187-639) |
  | low middle 28-33 | 46 | 53 (22-151) | 320 (235-526) | 676 (547-878) |
  | wound 34-45 | 93 | 156 (36-300) | 364 (138-507) | 561 (383-1097) |

  The later times include RWC's rooms; the −10 dB time is mostly the string.
- **The first pass's fall.** The skin's whole loss (1 N s/m) took the gut strings from −3 to
  −20 dB in **2-12 ms** (the wound 36-42 ms). That is 10-20x RWC: the sudden cut the user heard.
- **The fit.** The placed finger's loss is `Pad.place_z_frac` = 0.05 of the string's 2 Z0,
  fading in over `Gesture.place_ramp_s` = 100 ms. One fixed loss for every string doesn't fit: the
  real damps get slower toward the treble, where ours got faster. A loss in proportion to the
  string's impedance does (a light finger takes less from a thin string, which sinks less into
  the pulp). −3 to −10 dB:

  | string | 3 | 10 | 17 | 24 | 30 | 38 |
  |---|---|---|---|---|---|---|
  | model, ms | 14 | 16 | 20 | 26 | 40 | 60 |
  | RWC IQR | 32-65 | 18-51 | 12-34 | 8-31 | 22-151 | 36-300 |

  Four of six inside, string 10 at the edge, the top 2-3x fast (its RWC notes are the quietest,
  so their room weighs most; not separated).
- **The loss goes on through the pull.** The finger stays on the string, so the loss continues
  through the approach and the pull and lets go over the turn, as the string starts to slide
  (semi-implicit on the patch; the loss is a twentieth of its impedance).

### Landing cleanly (`finger.settle_time`, `LAND_TOL_M`)

A gentler loss leaves the string swinging longer. Landing on a swing over ~0.02 mm still bounced
(−12 to +23 dB re the attack above 4 kHz, and the windows wandered by up to 280 ms). Under 5 µm at
the patch every probe landed cleanly. `settle_time` is the player's estimate of how long the
placed finger needs to get there, and the score places that long. With the pull from the string
(the placing was the approach), mf, rigid ends (`scratch settle_nums.py`):

| string | ringing | pressure | settle | above 4 kHz re attack | RWC re attack |
|---|---|---|---|---|---|
| G4 (20) | 316 ms | x1 | 112 ms | −18.6 | −20 (−25..−15) |
| C4 (24) | 500 ms | x1 | 146 ms | −14.6 | −8.6 (−15..−3) |
| G#2 (35) | 320 ms | x1 / x2 | 304 / 183 ms | −2.6 / −7.8 | −10 (−15..0) |
| B5 (11) | 250 ms | x1 | 71 ms | −13.7 (the ringing's own level) | −33 |
| C6 (10) | 66 ms | x1 / x4 | 71 / 44 ms | −4.4 (the ringing's own level) | −33 |

The old ring left in the new release is −27 to −36 dB (x1).

### The score's rules (`scripts/strings/harp_mozart_k299.py`)

The player places as late as the gap allows and only as long as the string needs:

- the old note rings at least half the gap;
- the gentlest placing that settles the string in time, with the full pull, else the quick pull,
  else firmer (x2 at a time, up to the skin's whole loss; `Gesture.place_firm`);
- **the quick pull** (`finger.QUICK`, `quick_gesture`): a 30 ms pull, its ramp and the turn
  10 ms, the whole contact ~54 ms (Chadefaux et al. 2012 Table II's shortest, 56 ms). The grip
  is bisected to the full pull's release energy (2.4-3.0 N), and the release matches the full
  pull's (C6: displacement 1.39 vs 1.37 mm, kinetic share 0.25 vs 0.26). The first pass's short
  pull mapped Chadefaux's contact onto the pull alone (contact ~96 ms);
- **the handover:** a repeat too fast for that (beat 12's G5, 125 ms; the edition's grace G5,
  96 ms) takes the next finger, placed 15 ms after the last one lets go (harpists alternate
  fingers on fast repeated notes).

The passage's plan: 114 replays, nothing merged.

- **Ring:** the old note rings a median of 71 % of the gap (10-90 %: 53-90 %). In the first pass
  it was cut at 40 %.
- **Pressure:** 96 placings at x1, 15 at x2, 2 at x4, 1 at x32 (the grace).
- **Placing:** a median of 72 ms (10-90 %: 54-154).
- **Pulls:** 75 full, 38 quick plus the handover.

### The G5 handovers (`scratch handover_nums.py`)

| repeat | settle | the release re rest | lands |
|---|---|---|---|
| beat 12, 125 ms (x4) | 44 ms | +1.8 dB | 2 ms late |
| grace, 96 ms (x32) | 23 ms | +4.7 dB | 10 ms late |

The firm finger stops the string under it, but on a freshly plucked G5 the partials with a node
near the finger (it is near the middle, 0.47) ring on: briefly the octave harmonic, as a harpist's
touch at the middle makes. They add to the new note. That is the "slight sound" of a fast
replay; whether it is too much is the user's ear.

### The renders

`pieces/k299_entry.wav` (145 notes, 15.9 s, rendered in 26 min) and `pieces/k299_entry_bars58-60.wav`
(the bar the user heard, now with bar 59 and 60's downbeat; 50 notes). Scratch `between_notes.py`,
`far_peaks.py`.

- **Between the notes** (each attack masked for 25 ms): the loudest frame is −3.2 dB re the
  loudest attack (bars 58-60: −2.4). Every loud frame is 25-33 ms after a two-note onset: the
  notes' own attacks. The median is −29.6 dB (the first pass −33): the old notes ring longer.
- **Sudden rises away from the notes** (> 3 dB in 4 ms, more than 40 ms from a note, above
  −40 dB): 16. All come 45-57 ms before a quick pull's release or a handover's, at −20 to −30 dB
  re the loudest attack.
  - These are the finger's landing and the pull's start. From rest the same gesture ticks −30 to
    −36 dB under its own attack on string 19 (the full pull too: this predates the second pass)
    and −54 on C6.
  - On a placed replay they come out ~10 dB louder: the finger lands on what is left of the
    swing.
  - They're inside RWC's damp levels for the upper-middle (−20, IQR −25..−15) and above the
    upper register's (−33). To be judged by ear.
- **The first pass's bars 58-59 take** (`pieces/k299_entry_bars58-59.wav`) is kept for the A/B
  until the user has listened.

## Open

- The landing ticks above (a pre-note tick on placed quick pulls). The flick test (the user's
  next request: a finger moving through a ringing string without placing) bears on them.
- Hand damping (HP6) for the music's own damps (rests, the bass) isn't built. Placing stops
  only a string that is played again.
- The top register's fall is 2-3x fast against RWC (rooms not separated).
- The handover's harmonic (above) is physical but unverified against a real fast repeat; no
  recording of one is measured.
- The rules (half the gap, the 15 ms handover, x2 steps, 20 ms minimum) are provisional
  technique. The fall is checked against RWC; the rest is by ear.
- A distributed pad (1-2 cm of pulp) would absorb the pinned segments under a firm placing.
