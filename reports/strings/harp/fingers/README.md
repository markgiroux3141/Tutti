# The harp's fingers and thumb (F0-F1)

docs/strings/HARP_FINGERS_HANDOFF.md. The harp plucked every note with one pooled finger; the
user heard it as "midi". Here each finger and the thumb get their own pluck, from what was
measured, and the left hand becomes the right hand's mirror.

**Heard and parked (the user, 2026-12-16): "I don't notice much difference at all, maybe this is a complexity we don't need for now."** The code is not in the player: it is `fingers_f1.patch` here (`finger.Finger`, `FINGERS`, `fingered`, `Gesture.mirror`, `Pad.tip_scale`; `player.Habits.fingers`, `Note.finger`; `git apply` it to run the three scripts that need it, `harp_fingers_listen.py`, `_check.py`, `_screen.py`). The listening set was heard: kept. F2-F5 not built.

## F0: what the sources say (`sources.json`, `scripts/strings/harp_finger_sources.py`)

Chadefaux et al. 2012 (JASA 131, 844) and 2013 (JASA 133, 2444) filmed ten harpists plucking
string 30 with the right forefinger and ring finger, in chords and arpeggios. Paired per harpist
and context, the ring finger against the forefinger:

| what | ring / fore | pairs | holds? |
|---|---|---|---|
| release direction (2012 Table VI) | -8 deg (IQR -13.6 to -1) | 14 of 17 lower | yes, p 0.013 |
| force at the slip (2013 Table V) | x 1.31 (IQR 1.13-1.54) | 10 of 12 higher | yes, p 0.04 |
| release displacement (2012 Fig. 8, read by eye) | x 1.28 (IQR 1.11-1.74) | 15 of 16 higher | yes |
| release speed (Fig. 8) | x 1.27 (IQR 0.94-1.74) | 11 of 16 higher | weakly |
| own spread of the direction (Table VI CIs) | 5.4 deg against 3.2 | | |
| sticking time, slipping time, turn | x 1.03 / 1.00 / 0.90 | | no (p 0.3-1) |
| pulp stiffness, damping, friction, slide | x 1.08 / 0.87 / 1.04 / 1.4 | | no (p 0.3-0.8) |

The papers' text calls the two fingers' releases "usually close"; read pair by pair, the ring
finger plucks harder and releases wider ("a compensation of the weaker control possible with the
annular", 2013).

The thumb and the middle finger were not measured on their own (the thumb's plucking position is
the fingers', within 1 %). The harp method (Rensch 1969, in Chadefaux's thesis): thumb, index,
middle and ring finger only; the thumb upright, the string plucked "by the sides rather than the
centre tips of the thumbs"; the thumb pulls the other way from the fingers. Its size against the
forefinger's is model knowledge here (x 1.2): the anthropometric tables (Greiner 1991; Laing 2022)
could not be fetched.

## The fingers (`finger.FINGERS`, `finger.fingered`)

| finger | grip | direction | own spread | pad | mirror |
|---|---|---|---|---|---|
| 1 thumb | pooled | pooled | pooled | contact x 1.2 wider, end x 1.2 larger (provisional) | yes |
| 2 forefinger | x 0.874 | +4 deg | 3.24 deg | pooled | |
| 3 middle | pooled | pooled | pooled | pooled (provisional: between 2 and 4) | |
| 4 ring | x 1.144 | -4 deg | 5.41 deg | pooled | |

Each measured difference is split evenly about the pooled finger, which stays today's. The left
hand's fingers are the right's mirror (the hands pull from opposite sides of the strings' plane);
its thumb, mirrored twice, is not. The mirror is `Gesture.mirror`: the sideways polarization
reversed going in and out of the contact. On the string alone it is the same pluck; on the harp
the two polarizations reach the body by different paths (on B5 at mf: +5 dB at 2-4 kHz, -7 dB
above 8 kHz).

Checked against Chadefaux on string 30 at his position (`release.json`,
`scripts/strings/harp_fingers_check.py`): the ring finger's release 8.5-9 deg below the
forefinger's at p / mf / f (measured 8), its displacement x 1.34 and speed x 1.32 (Fig. 8: x 1.28
and x 1.27, inside the IQRs).

The player: `player.Habits.fingers` (off until heard: the player before the fingers, unchanged)
and `Note.finger`.

## The screen against the recorded harps (`screen.json`, `scripts/strings/harp_fingers_screen.py`)

The recordings don't say which finger played and hold one take per note and dynamic, so there is
no spread to sit inside; what the fingers do to each note:

- **C#3 (string 30)** and **B1 (string 38)**: the fingers differ mostly in level, forefinger
  -1.7 dB and ring finger +1.7 dB against today's, the thumb and the middle finger at today's. The
  partials up to the 8th move under 1-2 dB.
- **B5 (string 10)**: the thumb is *brighter*, not rounder: its share above 2 kHz over the first
  30 ms 0.45 at mf against today's 0.21 (the one recorded B5 at mf: 0.085; at f 0.67 against
  today's 0.41 and the recording's 0.42). The mirror's path into the body lifts B5's third partial
  ~6 dB, more than the thumb's larger pad takes off. On string 30 the thumb's pad alone is 2-5 dB
  darker at 1-8 kHz. The thumb's direction is the least sourced part of it, hence `thumbs*`.

## F1's listening set (`listen/`, -28 LUFS each file, `scripts/strings/harp_fingers_listen.py`)

Heard (2026-12-16): no difference worth the complexity (above).

| file | what |
|---|---|
| `note38_<p,mf,f>`, `note30_*`, `note10_*` | one note five times, 2 s apart: today's finger, thumb, forefinger, middle, ring (no drift: only the finger differs; the file matched as a whole, so the fingers' levels stay) |
| `thumbs30_mf`, `thumbs10_mf` | today's finger, the thumb, the thumb's pad pulling the fingers' way (unmirrored) |
| `scale_today`, `scale_fingers` | a right-hand scale up and down an octave (strings 24-17), eighths at 120, drift 1: one finger against 4 3 2 1 4 3 2 1 / 1 2 3 4 1 2 3 4 |
| `arpeggio_lh_today`, `arpeggio_lh_fingers` | a left-hand broken chord on strings 38 36 34 31, 4 3 2 1 2 3 4 twice, drift 1; the fingers' take also the left hand's mirror |
