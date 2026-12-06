# The flick: a finger moving through a ringing string (2026-12-06)

The user asked to hear a string plucked once and then replucked every second by a finger in
motion, "the flesh part meets the string and plucks it again" (a guitarist's free stroke), instead
of a finger set on the string first. Script: `scripts/strings/harp_flick_listen.py`. The WAVs are
at −28 LUFS (git-ignored); the numbers are in `flick_<string>.json`.

## The gesture (`finger.Gesture.flick`, off by default)

1. **Approach.** The bone starts 3 mm off the string's rest line, not off its present place, and
   moves at a steady speed.
2. **Grazing.** Inside the string's swing the ringing string strikes the fingertip on every cycle,
   and each touch goes through the skin's loss.
3. **Catching.** The finger presses the string `flick_depth_m` (1 mm) past its rest line.
4. **Release.** The finger curls (45° in 10 ms), and the string slips off its end. The finger
   never stops, and nothing is sensed or placed.

**The curl starts on the finger's own path, not at the first touch.** Starting at the first
graze, the finger had curled past the friction angle before it held the string, and on a third of
the arrival phases the string escaped (C6: −25 dB against −0.7). Starting at the rest line alone,
G4 still flipped between −15 and −2 dB. With the 1 mm push, any arrival phase gives the same pluck
within 1-2.5 dB.

**From rest** (1 mm push, 10 ms curl), re the mf pull's release energy:

| speed | C6 (10) | G4 (20) | the touch |
|---|---|---|---|
| 0.1 m/s | −8.7 dB | −12.8 dB | 26-28 ms |
| 0.2 m/s | −2.5 | −4.5 | 20-21 ms |
| 0.3 m/s | +1.4 | +0.6 | 18-19 ms |

The speeds are provisional (model knowledge); no measured harpists' finger speeds yet.

## The takes

The first note is the usual mf pull, then four replucks a second apart. Per repluck: its level re
the first note, and the most above 4 kHz in the 40 ms before its release re its own attack above
4 kHz.

| take | G4: level / touch | C6: level / touch |
|---|---|---|
| flick 0.15 m/s | −9 to −10.5 / +6 to +9.5 dB | −6.7 / −6 to −8 dB |
| flick 0.25 m/s | −2.3 / +7 to +8 | −0.6 / −10 to −12 |
| flick 0.4 m/s | +4 / +4 to +4.5 | +3.8 / −17 to −23 |
| placed (the score's rule) | +0.6 / −24 | 0 / −52 |

The flicks hold steady across the four replucks (within ~1 dB). On G4 the grazing is louder above
4 kHz than the note's own attack.

## "A bit like a fingernail" (the user, after listening): softer fingers

**What's firm.**
- The skin's surface is a rigid 0.2 g mass on a 5000 N/m layer (the 0.2 g is W&H 2012's apparent
  mass, measured sideways).
- The contact is rigid: a ringing string strikes a small hard mass, a bright impact.
- The treble's end is 1 mm: a sharp edge, fitted to the normal pull's brightness.

**Probed** (`scratch flick_soft.py`). Each finger's speed is bisected to the firm finger's 0.25 m/s
release energy. The graze is the most above 4 kHz from the touch to the release on a string
ringing 1 s, re the note's attack:

| finger | G4: graze | C6: graze | C6: release share > 2 kHz |
|---|---|---|---|
| firm (default) | +14.4 | −7.5 | 0.069 |
| skin layer 500 N/m | +16.3 | −12.3 | 0.064 |
| a 6 mm round end | +14.1 | −8.4 | 0.002 |
| pulp 300 N/m | no change (its damper locks at these speeds) | | |
| surface 0.02 g | +9.1 | −15.0 | 0.078 |
| surface 0.02 g, flesh 3000 N/m | −3.0 | −22.7 | 0.140 |
| **surface 0.02 g, flesh 1000 N/m ("soft")** | −13.6 | −31.2 | 0.157 |
| **surface 0.02 g, flesh 300 N/m ("softer")** | −18.8 | −23.4 | 0.162 |

- **The flesh's give** (`Pad.contact_k_n_m`, a spring in series at the touch, off by default) with
  a light surface takes the grazing to RWC's level for a finger landing on a ringing string
  (upper-middle −20 dB re the attack).
- **The catch:** the softer contact makes C6's release about twice as bright above 2 kHz. The
  "softer" finger needs 1.6 m/s to pluck C6 as loud.
- **Not sourced.** 0.02 g and 300-1000 N/m are provisional (model knowledge: a thin string struck
  into the pulp moves less flesh than W&H's sideways measure, and the fingertip is softest at the
  lightest touch).

Takes `soft` and `softer` are the 0.25 m/s flick's loudness with these fingers (rendered with the
body; level re the first note / touch re the attack, as above):

| take | speed G4 / C6 | G4: level / touch | C6: level / touch |
|---|---|---|---|
| firm (`flick0.25`) | 0.25 / 0.25 m/s | −2.3 / +7 to +8 | −0.6 / −10 to −12 |
| soft | 0.385 / 0.414 | −0.7 to −1.5 / −8 to −11.5 | +2.9 to +3.0 / −43 |
| softer | 0.526 / 1.571 | −19 to +3.8 (erratic) / — | +4.3 / −66 to −74 |

- **"soft"** takes the G4 graze from louder than the attack above 4 kHz to 8-12 dB under it. The
  replucks are steady. C6 comes out 3 dB louder than the firm flick (its brighter release).
- **"softer" fails on G4:** the replucks swing by 23 dB and the release times wander (the touch
  metric reads the wrong window). Not a candidate.

## Where the flick works: strings 14 and up (`scratch flick_scan.py`)

The user picked "soft" by ear and heard the passage with every replay a soft flick
(`pieces/k299_entry_flick.wav`; one sudden rise away from the notes against the placed take's 16)
and the lowest string (`45_soft`: "kind of a mess"). Per string, the soft flick at the pull's
loudness on the string ringing 0.25 / 0.5 / 1 s after a pluck, at 8 arrival phases over a period:

| strings | the repluck's spread | its release, against the flick from rest |
|---|---|---|
| 6, 10, 14 | 0.1-2.1 dB | within 2.3 ms |
| 17-26 | 9-15 dB at 0.25-0.5 s (1-4 dB at 1 s) | up to 28 ms late |
| 28 (plucked at 0.25) | 2.0-2.5 dB | within 1.2 ms |
| 30-45 | 3.3-14 dB | up to 30 ms late from 36 down |

The failures start once the swing at the finger passes ~0.5 mm. The finger then catches the
string on its way back, a swing late. The lowest string still swings 2.2-2.8 mm a second after
an mf pluck.

**The rule** (`harp_mozart_k299.FLICK_LOWEST` = 14, the default since 2026-12-06): from string 14
up, a replay too quick to damp (the placing plan's only answer is a handover, or none) is a soft
flick. Everything else is placed. In the K. 299 entry that is the two G5s (rings 100 and 71 ms
before them, against the handover's 25 and 18). `--repluck flick` flicks every replay from string
14 up (`pieces/k299_entry_flick14.wav`: 2 rises away from the notes, the loudest −6 dB re the
loudest attack).

**The bass, damped.** The landing's tolerance now scales with the string's own swing
(`finger.LAND_TOL_FRAC`: 0.4 % of its mf release displacement, at least 5 µm; the gut strings are
unchanged). At 5 µm no fingertip placing settled the lowest string within a second; at 15 µm it
does. `45_placed` (a replay every second): it rings 555 ms, then 389 ms of placing at x2, then
the quick pull. The replucks land within 0.3 dB of the first, and the damp's sound is −12 to −19 dB
above 4 kHz re the attack (RWC's wound damps −10, IQR −15..0).

## Open

- Measured finger speeds and fingertip surface stiffness at light touch (to source the speeds,
  the 0.02 g and the give).
- Whether a flick belongs in the score's player. It would be a choice per note: placed (damped
  first) or flicked (rings into the next).
- C6's brighter release with a soft contact; a rounder treble end for the flick (between 1 and
  6 mm) is untried.
