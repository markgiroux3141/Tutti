# The tuba's top at mf: findings and a prototype

Written 2026-12-16 by Claude Fable 5.2, answering `docs/fable/HANDOFF_TUBA_TOP.md`, in the tuba
worktree (branch `tuba`). `tuba.py`, `brass.py`, `lips.py`, `lip_soft.py`,
`bell.py`, `radiation.py`, `steepen.py`, `horn_bell.py` and every `trumpet_*` / `horn_*` module
are untouched; the engine is not changed. Everything new is in `scripts/brass/fable_tuba_*.py`
and `reports/brass/tuba2/fable/`. I have not listened to anything (I can't): the listening set
is for the user.

**Status (2026-12-16, after the user listened to section 6's set): "they sound pretty good to
me".** No file was named and nothing is adopted: the candidate is still a prototype in
`fable_tuba_lip.py`, and section 8 is the work for the session that builds from this. This
write-up, its scripts and its data were committed on `tuba` at the user's word, alone: the
T1-T4 files they run on (`tuba_notes.py`, `tuba_bore.py`, `tuba_radiation.py`, the handoff)
were the original session's to commit.

## The short version

- **Most of the 15-30 dB is a level mismatch, not the lips.** The provisional mf breath
  (`tuba_lab.breath_mf_pa`, the horn's law: 2.0 kPa at F3) plays a tubist's **ff**: at 1.1 x
  it 109.5 / 115.9 / 118.7 / 119.6 dB of sound power on C2 / B flat 2 / F3 / B flat 3 (1 dB
  less at 1.0 x), where a calibrated anechoic tubist's ff on those notes is 110.4 / 114.2 /
  116.5 / 119.4 dB and his pp 86-99 dB (TU Berlin's database, section 2). The handoff compared
  our ff with TinySOL's mf. At ff a tubist's top is where ours is: TinySOL's ff has -23 to
  -26 dB in the 1.5-4 kHz band, TU Berlin's -18 to -31, ours at that breath -16 to -31.
- **"At every breath" was 0.4 to 1.7 x that ff.** The lips start between 0.04 and 0.07 x it
  (T3's lip; the candidate's B flat 3 between 0.14 and 0.2 x). Played at
  the breath that gives the tubists' own sound power for mf (13 dB under ff: 0.3-0.4 x the
  provisional breath), T3's lip is within 1 dB of TinySOL's mf band on C2, 7 dB over on
  B flat 2, 10 on F3 and 26 on B flat 3.
- **What is left is the lip's mass.** T3's lip gets lighter as 1 / f (0.9 kg/m^2 at B flat 3).
  A light lip makes a given sound power with less breath and a wider swing, which drives the
  cup's pressure deeper against the breath, and that is what makes the top. A mass that stops
  falling at 3.0 kg/m^2 (with the closure below) takes 5 dB off F3's mf band and 11 off
  B flat 3's, and 10-16 dB off their pp.
- **A second fault, found on the way:** where the lips begin to touch (which is where a
  tubist's pp and mf lie on F3-B flat 3) T3's contact spring makes the note alternate between
  two cycles (0.5-1.5 dB of period doubling). A closure with no spring that loses energy
  (`contact_k` 0, `q_closed` 1) is steady at every breath and keeps the lips shut 6-13 % of
  the cycle at ff (trombonists 6-10 %); at pp the top notes' lips no longer touch.
- **The candidate** (`scripts/brass/fable_tuba_lip.py`): T3's lip with that mass floor and that
  closure, the main slide 24 mm further in, and **the dynamics set by sound power** (pp and ff
  lines through TU Berlin's nine notes, mf 13 dB under ff). No engine change for held notes.
  With the bore's steepening on:
  - **36 of 36 notes E flat 1-D4 speak at pp, mf and ff; steady 35 / 36 / 36** (G sharp 3 at pp
    alternates by 0.53 dB);
  - **pitch at mf -2.8 c mean, 7.7 c rms, 30 of 36 within 10 c**; the six outside are
    E flat 1 +13, B2 -20, C3 -19, E flat 3 -12, F sharp 3 -19, C sharp 4 -16 (T3's lip had the
    same five upper notes at -5 to -12: their fingerings); pp 29 within 10 c, ff 25 (the pitch
    falls a mean 5 c from mf to ff);
  - **the 1.5-4 kHz band at mf: -52.8 / -49.1 / -51.1 / -48.5 dB on C2 / B flat 2 / F3 /
    B flat 3, TinySOL's -54.5 / -55.3 / -55.9 / -62.9** (the handoff's take: -30.5 / -22.4 /
    -18.8 / -16.1). 2 to 6 dB bright on three notes, 14 on B flat 3;
  - **brightening from pp to ff 24.5 / 26.6 / 32.4 / 37.8 dB** (TinySOL 31-37, TU Berlin
    23-39); from mf to ff 22-25 dB where TinySOL's is 30-37.
- **Where it falls short.** B flat 3's mf is 14 dB brighter than TinySOL's (whose mf there is
  darker than his own pp). Our mf brightens over pp by 5-12 dB from B flat 2 up where TinySOL's
  does not. The ff is 4-7 dB dark from F sharp 1 to B flat 2. The bottom's fault is not fixed:
  on F sharp 1 the fundamental is 13-23 dB too strong in the sound power and harmonics 7-8
  are 6-17 dB weak at mf. The mouth pressures (mf 0.3-1.7 kPa, ff 0.9-4.7 kPa) are under the one
  old tuba measurement I found by a factor of about 2.5 (section 8).

## 1. What I found wrong in the handoff

1. **The comparison was not level-matched.** `rad_db` at the "power" point is the sphere's rms
   pressure at 1.524 m, so the sound power level is `rad_db` + 14.65 dB
   (10 log10(4 pi 1.524^2)). At 1.1 x the provisional mf breath (the sweep's nearest; at
   1.0 x F3 is 117.7 dB and B flat 2 114.8, listen/listen.json) with the steepening on, the
   model radiates (reports/brass/tuba2/fable/report.txt, "handoff"):

   | note | ours at 1.1 x the provisional mf | TU Berlin's tubist pp | ff |
   |---|---|---|---|
   | C2 | 109.5 dB | 86.0 | 110.4 |
   | B flat 2 | 115.9 | 90.6 | 114.2 |
   | F3 | 118.7 | 92.6 | 116.5 |
   | B flat 3 | 119.6 | 99.1 | 119.4 |

   Weinzierl et al. 2018 (`tutti/rooms/levels.py`) give a tuba's loudest ff note as 122 dB and
   softest pp as 71. So the handoff's "mf" take is an ff, and its top is an ff's.
2. **"At every breath" covered only loud playing.** 0.4-1.7 x the provisional breath is the
   saturated regime throughout: the cup's peak sits at 0.97-0.98 of the breath at every one of
   those breaths (regime_tuba_nl.json), which is why harmonics 6-8 stayed at -28 to -35 dB. The
   model speaks from 0.04-0.07 x (F3 from 80-140 Pa), and the tone changes a great deal below
   0.4 x.
3. **"It is made at the lips' closing" is not what the stages show.** The aperture is close to
   a sine (stages.json: harmonic 2 at -21 dB, harmonic 8 at -48 dB re the fundamental on F3).
   The top is made in the flow: the cup's pressure rises to the breath and the flow is cut off
   at the top of every cycle, with a trough of -3 to -6 x the breath. The closed share being
   6.3-6.4 % at every breath says nothing about the regime. That waveform is itself what
   players do when loud: Boutin et al. 2015 show a trombone's cup capped near the mouth
   pressure (B flat 2: mouth 1.4 kPa, the cup's plateau about +1.3 kPa, its trough about
   -3.2 kPa, read off their figure), and Stevenson 2009 an mf trombone's cup "approximately
   constant" for most of the cycle.
4. **"The bore's steepening adds 12-17 dB more at mf":** at that level it should. It is the
   ff's brassiness, which TinySOL's mf to ff step (+30 to +37 dB in the band) shows on the real
   instrument.
5. **TinySOL's setup** is published: it is OrchideaSOL's source (Cella et al.,
   arXiv:2007.00763): a bass tuba, recorded at Ircam with a microphone close to the
   instrument; the tuba's make is not given. Its levels are preserved between dynamics (the
   median step pp to mf is 9.9 dB, mf to ff 14.3; reference.json), so its files can be ordered
   in level but not placed in dB of sound power.
6. **Iowa's bands at pp and mf are hiss**, as the handoff says (-19 to -34 dB re the whole):
   only its harmonics are used below.

## 2. The reference: three tubists

The handoff asked for a third tubist. **TU Berlin's anechoic database** (Weinzierl et al.
2017, "A database of anechoic microphone array measurements of musical instruments",
doi 10.14279/depositonce-5861.2) has a tuba: single notes at pp and ff, 32 calibrated
microphones on a sphere of 2.1 m radius. `scripts/brass/fable_tuba_tuberlin.py` reads nine
notes (F sharp 1 to D4) out of the archive by HTTP ranges and stores the sound power, the band
and the harmonics in `reports/brass/tuba2/fable/tuberlin.json`. The recordings themselves are
not in the repository (the record's licence is CC BY-NC as I read it: check before copying
them in); they sit in this session's scratchpad and can be fetched again with
`fable_tuba_tuberlin.py fetch DIR`.

| note | pp L_W | pp band | ff L_W | ff band |
|---|---|---|---|---|
| F sharp 1 | 80.6 dB | -42.6 dB | 107.2 | -19.3 |
| C2 | 86.0 | -48.0 | 110.4 | -22.2 |
| B flat 2 | 90.6 | -52.2 | 114.2 | -19.8 |
| F3 | 92.6 | -54.2 | 116.5 | -31.1 |
| B flat 3 | 99.1 | -57.2 | 119.4 | -18.2 |

(the band: 1.5-4 kHz re the whole, by `tuba_lab.tone` on the 32 channels' mean power; the
other four notes are in the file.)

**The three agree where they overlap.** From B flat 2 up at pp, TU Berlin's and TinySOL's
harmonics fall alike (F3 pp: 0 / -6 / -17 / -29 / -38 / -50 / -57 / -60 against 0 / -6 / -17 /
-29 / -38 / -44 / -60 / -62), 8-10 dB a harmonic; at ff both fall 3-5 dB a harmonic. TinySOL's
mf is not unusually dark for its level: on F3 its harmonics 2-8 are 5-15 dB over his pp's,
and only its 1.5-4 kHz band (harmonics 9 and up there) is still his pp's. TinySOL's pp band
is 2-8 dB under TU Berlin's on every note, which a close microphone against the sphere's mean
could account for (not checked). So the target the handoff set is
real. What was missing was the level it belongs to.

The players' dynamics as sound power (`fable_tuba_lip.lw_db`): a line through TU Berlin's nine
pp notes (0.568 dB a semitone, 81.6 dB at F sharp 1, 99.7 at D4) and one through the ff notes
(0.392 dB a semitone, 107.7 to 120.3 dB), and mf 13 dB under ff (TinySOL's median 14.3, Iowa's
11.8). The mf has no calibrated source: it is a step borrowed from two uncalibrated tubists.

## 3. The diagnosis

**3.1 The level.** The same lip, the same tensions, played at the breath that gives the
players' sound power (reports/brass/tuba2/fable/report.txt, "today": T3's lip on T3's slide,
the steepening on, read between the sweep's breaths):

| 1.5-4 kHz band | handoff's take (1.1 x) | T3's lip at the players' mf | TinySOL mf | T3's lip at pp | TinySOL / TU Berlin pp |
|---|---|---|---|---|---|
| C2 | -30.5 | -53.7 | -54.5 | -51.8 | -55.3 / -48.0 |
| B flat 2 | -22.4 | -48.2 | -55.3 | -52.9 | -59.3 / -52.2 |
| F3 | -18.8 | -46.4 | -55.9 | -49.4 | -56.6 / -54.2 |
| B flat 3 | -16.1 | -37.1 | -62.9 | -44.8 | -58.9 / -57.2 |

Setting the level removes 21-28 dB of the handoff's 24-47 dB. The breath for the players' mf
is 0.30-0.41 x the provisional one (0.4-0.8 kPa on these notes).

**3.2 The lip's mass.** The rest grows with the note, as T3's lip gets lighter
(`mu_hz` 0.35 x 678: 3.3 kg/m^2 at C2, 1.9 at B flat 2, 1.2 at F3, 0.9 at B flat 3). At one
sound power on F3 (88.5 and 88.8 dB at the power point, 103.2 and 103.5 dB of sound power:
the players' mf; both on T3's slide at tension 1.125):

| | breath | the opening's peak | cup rms / breath | cup trough / breath | band |
|---|---|---|---|---|---|
| T3's lip (1.2 kg/m^2) | 560 Pa | 1.93 mm | 1.25 | -2.6 | -47.5 dB |
| 3.0 kg/m^2 | 800 Pa | 1.27 mm | 1.05 | -1.9 | -53.1 dB |

The light lip gets the level from a wide swing under little breath, so the cup's swing is
large against the breath and the flow is cut harder each cycle. The heavier lip gets the same
level from more breath and a smaller opening. A lip mass of `mu_hz` 0.8 x 678 (2.8 kg/m^2 at
F3, 7.5 at C2) matches the tubists on F3 but is 16 dB dark on the low notes at ff
(regime_mass08_nl.json): the fit wants about 3 kg/m^2 from C2 to B flat 3, a mass that does not
follow the note. The published one-mass lip used for tubas and trombones also has one mass for
every note: 1 / mu = 0.11 m^2/kg, 9.1 kg/m^2 (Velut, Vergez, Gilbert & Djahanbani, Acta
Acustica 103, 2017, as tabulated in arXiv:2112.08751 Table 1 and used for tubas in
arXiv:2207.05395 Table 2). Under about C sharp 2 a 3.0 kg/m^2 lip is lighter than T3's and is
blown open before it reaches a tubist's ff (E1 silent above 0.6 kPa, 4 dB short;
regime_bot_mu3.json against regime_bot_t3mass.json), so T3's law is kept there: a floor, not a
constant.

**3.3 The closure.** With the level set, a tubist's pp and mf on F3-B flat 3 are where the
lips begin to touch. There T3's contact (a spring 10 x the opening's stiffness, switched on at
contact) makes the note alternate between two cycles: 0.5-1.5 dB of period doubling on F3 at
0.2-0.28 x and on B flat 3 at 0.28-0.56 x the provisional breath (`fable_tuba_settle.py`).
Every spring tried does it (`contact_k` 0.3 to 30, `contact_q` 0.3-0.5); the channel's closed
thickness and the swing's swept flow do not. With no spring the lips stay shut 12-17 % of the
cycle; with no spring and the opening's Q lowered to 1 while they touch (`q_closed`) the note
is steady at every breath, the lips are shut 6-12 %, and the pitch holds within a few cents
over the breath. Trombonists' lips are shut 6-10 % of the cycle (Boutin, Fletcher, Smith &
Wolfe, JASA 137, 2015) and a player's lip Q is 1-2.5 (Newton, PhD thesis, Edinburgh 2009).

**3.4 What it is not.** The eye-shaped area's scale (`smooth_m` 3 / 5 / 8 mm) lifts the level
at which the top turns on by 3-5 dB a step and is not in the candidate (regime_eye*.json):
with the level set it is not needed, and no tuba lip opening has been filmed to size it
(Bromage 2007's are trombone). The mouthpiece throat's loss, a vocal tract and a second lip
mode were not tried: the two changes above account for what the three tubists show on these
notes, within the misses listed in section 5.

## 4. The candidate

`scripts/brass/fable_tuba_lip.py`. Every value, with its source:

| what | value | source |
|---|---|---|
| the lip | `tuba_notes.LIPS["tuba"]` with the three changes below | T3's sweep (TUBA_PLAN.md "T3") |
| mass per area | T3's `mu_hz` 0.35 x 678 / f_lip down to 3.0 kg/m^2 and no lighter (T3's where the lips' resonance is under 79 Hz, to about C sharp 2) | design: optimized (the three tubists' band and harmonics at their own sound power on C2, B flat 2, F3, B flat 3; regime_mu3_nl.json, regime_fable_nl.json, regime_mass08_nl.json, regime_bot_*.json) |
| contact spring `contact_k` | 0 (T3: 10) | design: optimized (no period doubling at any breath, `fable_tuba_settle.py`) |
| Q while the lips touch `q_closed` | 1.0 | design: optimized (shut 6-13 % of the cycle at ff against trombonists' 6-10 %, Boutin 2015; players' lip Q 1-2.5, Newton 2009) |
| main slide `slide_m` | -30.5 mm (T3: -6.3) | design: optimized (15 c at 0.619 c / mm, the shift at which most notes of the first pass had a tension within 10 c; table_fable_pass1.json) |
| pp and ff by note | lines through TU Berlin's nine notes, as sound power | Weinzierl et al. 2017, doi 10.14279/depositonce-5861.2 (tuberlin.json) |
| mf | 13 dB under ff | TinySOL's and Iowa's median steps, 14.3 and 11.8 dB (reference.json) |

**No engine change for a held note:** `mu`, `contact_k` and `q_closed` are fields `lips.Lip`
already has, and the Rust loop plays them. **The mass floor is the one thing the engine does not
have as written:** `Lip` takes `mu` or `mu_hz`, not the larger of the two, so the scripts build
a lip per note (`fable_tuba_lip.lip_for`). A line that crosses 79 Hz needs the mass per sample.
The Rust loop already has that as the horn's opt-in input (`brass_run(..., embouchure=)`: the
width and `mu_hz` per sample, `tutti/brass/horn_embouchure.py`), which a `tuba_*` wrapper can
drive with `mu_hz` = mass x the lips' frequency. A floor inside the loop would be an engine
change, the user's call. I did not build either: the prototype is held notes.

A smooth contact (a spring that grows as the lips close along their width, the physical
version of the lossy closure) was considered and not built: it would be an engine change, and
the two existing fields already give a steady note.

## 5. The checks against the players

All with the bore's steepening on, heard as the sound power, each note at its picked tension
and at the breath that plays the players' sound power for the dynamic
(`fable_tuba_table.py check`, `fable_tuba_report.py`; reports/brass/tuba2/fable/report.txt and
check_fable.json). Levels land within 0.1-0.5 dB rms of the targets.

**The 1.5-4 kHz band, dB re the whole (ours | TinySOL | TU Berlin):**

| note | pp | mf | ff |
|---|---|---|---|
| F sharp 1 | -50.2 / -50.2 / -42.6 | -52.4 / -55.0 / none | -26.4 / -21.8 / -19.3 |
| G sharp 1 | -49.5 / -53.3 / none | -51.0 / -56.2 / none | -24.5 / -20.4 / none |
| C2 | -52.6 / -55.3 / -48.0 | -52.8 / -54.5 / none | -28.1 / -24.1 / -22.2 |
| B flat 2 | -53.8 / -59.3 / -52.2 | -49.1 / -55.3 / none | -27.2 / -22.8 / -19.8 |
| F3 | -59.6 / -56.6 / -54.2 | -51.1 / -55.9 / none | -27.2 / -23.4 / -31.1 |
| B flat 3 | -61.0 / -58.9 / -57.2 | -48.5 / -62.9 / none | -23.2 / -25.5 / -18.2 |

At pp ours lies between the two tubists or within 4 dB of the nearer on every note. At mf it
is 2-6 dB bright on five notes and 14 on B flat 3. At ff it is 4-7 dB dark from F sharp 1 to
B flat 2 and between the two tubists on F3 and B flat 3.

**Harmonics 1-8 at mf, dB re the strongest:**

| note | | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| F3 | handoff's take | -4 | 0 | -4 | -9 | -13 | -16 | -17 | -18 |
| | candidate | 0 | 0 | -12 | -30 | -25 | -30 | -38 | -47 |
| | TinySOL | 0 | -1 | -11 | -19 | -32 | -35 | -45 | -50 |
| | Iowa | -6 | 0 | -8 | -18 | -21 | -30 | -41 | -37 |
| B flat 3 | handoff's take | -2 | 0 | -5 | -10 | -12 | -15 | -17 | -20 |
| | candidate | 0 | -5 | -24 | -27 | -32 | -42 | -51 | -55 |
| | TinySOL | 0 | -4 | -15 | -34 | -42 | -48 | -65 | -75 |
| | Iowa | 0 | 0 | -10 | -18 | -31 | -40 | -37 | -41 |
| B flat 2 | handoff's take | -6 | -2 | 0 | -2 | -6 | -9 | -13 | -16 |
| | candidate | -3 | 0 | -1 | -10 | -28 | -21 | -22 | -28 |
| | TinySOL | 0 | -3 | 0 | -6 | -11 | -18 | -25 | -36 |
| | Iowa | -8 | -1 | 0 | -2 | -10 | -22 | -20 | -22 |
| C2 | handoff's take | -9 | -5 | -1 | 0 | -1 | -2 | -7 | -12 |
| | candidate | -6 | -3 | 0 | 0 | -2 | -6 | -13 | -20 |
| | TinySOL | -15 | -2 | -5 | 0 | -4 | -1 | -2 | -9 |
| | Iowa | -18 | -8 | -5 | -3 | 0 | 0 | -1 | -4 |
| F sharp 1 | candidate | -6 | -1 | -3 | 0 | -2 | -4 | -10 | -18 |
| | TinySOL | -22 | 0 | 0 | -4 | -6 | -3 | -4 | -6 |
| | Iowa | -25 | -10 | -5 | -5 | -4 | -2 | 0 | -1 |

On F3 the candidate's eighth harmonic is at -47 dB (the handoff's target: 45-75 under the
strongest on F3-B flat 3), on B flat 3 at -55. Harmonic 4 on F3 and harmonic 5 on B flat 2
have a dip the players do not have (11-17 dB under TinySOL's), and B flat 3's harmonics 5-8
are still 6-20 dB over TinySOL's (and 1-14 dB under Iowa's).

**The bottom is not fixed, and at mf its middle is weak.** On C2 and F sharp 1 the
fundamental is 9-19 dB stronger than both players' at mf (as the handoff found; here in the
sound power), C2's harmonics 6-8 are 5-16 dB weaker than theirs and F sharp 1's harmonics
7-8 6-17 dB. At ff the bottom's harmonics 2-8 are the players' within about 6 dB and the
fundamental is the fault (C2: -9 against -16 to -24; F sharp 1: -9 against -23 to -32). The
1.5-4 kHz band does not show any of this.

**The brightening, the band's rise in dB:**

| note | ours pp to mf | mf to ff | pp to ff | TinySOL pp to mf | mf to ff | pp to ff | TU Berlin pp to ff |
|---|---|---|---|---|---|---|---|
| F sharp 1 | -2.2 | 26.0 | 23.8 | -4.8 | 33.2 | 28.4 | 23.3 |
| C2 | -0.2 | 24.7 | 24.5 | 0.8 | 30.4 | 31.2 | 25.8 |
| B flat 2 | 4.7 | 21.9 | 26.6 | 4.0 | 32.5 | 36.5 | 32.4 |
| F3 | 8.5 | 23.9 | 32.4 | 0.7 | 32.5 | 33.2 | 23.1 |
| B flat 3 | 12.5 | 25.3 | 37.8 | -4.0 | 37.4 | 33.4 | 39.0 |

From pp to ff the candidate brightens as much as the two tubists. The shape between is off:
from F3 up ours has already brightened at mf where TinySOL's has not, and ours has 22-26 dB
left for mf to ff where his has 30-37.

**Every note** (per note in `check_fable.json`):

| | speak | steady (`lip_soft.steady`) | pitch mean | rms | within 10 c | worst |
|---|---|---|---|---|---|---|
| pp | 36 of 36 | 35 | -2.1 c | 9.1 | 29 | E flat 1 +26 |
| mf | 36 of 36 | 36 | -2.8 c | 7.7 | 30 | B2 -20 |
| ff | 36 of 36 | 36 | -7.7 c | 10.7 | 25 | F sharp 3 -29 |

This is not the handoff's "36 of 36 within about 10 c". The notes over 10 c at mf are
E flat 1 (+13), B2 (-20), C3 (-19), E flat 3 (-12), F sharp 3 (-19) and C sharp 4 (-16). No
tension in their slots reaches pitch on this slide (table_fable.json): they are flat on their
fingerings, as they were on T3's lip to a smaller degree (-12, -11, -8, -7, -5 c), and a chart
chosen by playing, as the horn's was, is the lever. At ff the pitch falls a mean 5 c under mf's
(F3 -11, C2 -15, F sharp 3 -29): the horn's answer was the lips following the breath, a tension
per dynamic. G sharp 3 at pp alternates by 0.53 dB (the limit is 0.5). From B3 up the lips no
longer touch at pp (shut 0-2 % of the cycle), and D4's softest steady note is 3 dB over the pp
line.

The mouth pressures the candidate plays at: pp 0.11-1.3 kPa, mf 0.30-1.65 kPa, ff 0.87-4.7 kPa
from E flat 1 to D4 (F3: 0.40 / 0.79 / 2.37 kPa); the mean flow on F3 0.05 / 0.16 / 0.8 l/s.

## 6. The listening set

`reports/brass/tuba2/fable/listen/` (`scripts/brass/fable_tuba_listen.py`): 14 files, each at
-20 LUFS, 48 kHz, dry, ours heard as the sound power with the steepening on, 3 s a note.

| file | what |
|---|---|
| `F3_today.wav`, `Bb2_today.wav` | T3's lip at T3's tension and the provisional mf breath: the take the handoff describes (117.7 / 114.8 dB of sound power) |
| `F3_fable_pp / mf / ff.wav`, `Bb2_fable_pp / mf / ff.wav` | the candidate at the players' pp, mf and ff sound power |
| `F3_tinysol_pp / mf / ff.wav`, `Bb2_tinysol_pp / mf / ff.wav` | TinySOL's tubist's whole notes |

Every file has the same loudness, so the set shows tone and not level; the levels and each
take's pitch, steadiness and band are in `listen.json`. What to listen for: `_today` should
sound like `_tinysol_ff` or brighter, not like `_tinysol_mf`; `_fable_mf` against
`_tinysol_mf`; whether `_fable_ff` is still a tuba's ff or has lost its edge (the numbers say 4 dB
darker than TinySOL's on both notes); and the candidate's starts, which nothing here measured.

## 7. What was measured, what was not, what is uncertain

**Measured:** everything in sections 1, 3 and 5, on held notes of 2-3 s read over their second
half by `tuba_lab.measure` / `tone`; the three tubists read by the same reader; every run
through `tuba_lab.held`. One run a point: nothing random is in a held note.

**Not measured:**

- **Phrases, starts, slurs, tonguing.** The table's notes are tongued from silence at full
  breath and hold, but no attack was looked at, and a closure with no spring may start
  differently. The first listening set's phrases (`tuba_listen.py listen`) were not replayed.
- **The Python reference** on the candidate's values (`contact_k` 0, `q_closed` 1): every run
  was the Rust loop.
- **Any listening point but the sound power.**
- **The four notes of TU Berlin's set not listed** in section 2 are in the level lines but not
  in the tone tables.
- **The mass floor in a moving line** (section 4).

**Uncertain:**

- **The mf level.** pp and ff are calibrated; mf is "13 dB under ff" from two uncalibrated
  tubists. The band moves about 1-1.5 dB per dB of level around mf on F3-B flat 3, so 3 dB of
  error there is 3-5 dB of band.
- **One calibrated tubist.** TU Berlin's is one player on one tuba, at "pp" and "ff" as he
  understood them. Weinzierl 2018's averages (pp 71 dB at the softest, ff 122 at the loudest)
  bracket him.
- **The mouth pressures are low against the one old measurement.** Stone 1874 (in Goss,
  arXiv:1308.5214, Table 1) gives a bombardon 0.75 kPa on its low B flat rising to 9 kPa at
  G4, at a moderate dynamic; ours at mf is 0.30 kPa on B flat 1, 2.5 x under, and 1.65 kPa
  on D4. Fletcher & Tarnopolsky 1999's threshold for the trumpet, 4-8 Pa per Hz, would be
  0.7-1.4 kPa on F3, where the candidate starts under 0.3 kPa. No modern tuba mouth-pressure
  measurement was found. If a tubist's pressures are really 2-3 x ours, the lip is still too
  easy to blow, and a heavier floor (Velut's 9.1 kg/m^2 is three times mine) or a larger eye
  scale is where to look. The radiated power over the breath's power (pressure x mean flow)
  is 11 % on C2 at ff and 20-26 % on F3 at mf and ff, which I could not check against a
  measured figure.
- **The floor's value** (3.0 kg/m^2) was fitted on four notes and one calibrated tubist, with
  the closure fitted after it. 4.5 kg/m^2 was only tried at the bottom.
- **The slide** is one uniform shift read off the first pass, not `tuba_notes.py slide`'s fit;
  30.5 mm in from the measured tube's position is more than T3's 6.3 mm, and I did not check
  that the BE994's slide has that room. It follows from the springless closure (a contact
  spring pulls the pitch up).
- **The literature numbers** in section 3 and here came from a search in this session; those
  read off figures (Boutin's cup pressures) are approximate.

## 8. For the session that builds from this

1. **Listen first** (section 6). If `_fable_mf` is not nearer the tubist than `_today`, stop.
2. **Set the tuba's dynamics by sound power**, as the horn's were (`horn_dynamics.py`): the pp
   and ff lines of `fable_tuba_lip.lw_db` (or Weinzierl 2018's rows), a breath per note and
   dynamic found by playing. `tuba_lab.breath_mf_pa` is then only a unit of pressure.
3. **Adopt the lip** in a `tuba_*` module: the closure first (two existing fields), then the
   mass floor, with the user's call on how a line carries it (the horn's per-sample embouchure
   input from a wrapper, or a floor in the loop).
4. **Refit the slide** on the lip with `tuba_notes.py slide`, then the table.
5. **The six notes off pitch:** a chart chosen by playing (`horn_chart.py`'s method), the
   fourth valve's alternatives first.
6. **The pitch toward ff:** a tension per dynamic (the lips follow the breath).
7. **Still open after this:** B flat 3's mf (14 dB bright), the mf's shape between pp and ff
   from F3 up, the ff 4-7 dB dark from F sharp 1 to B flat 2, the bottom's fundamental and its
   weak harmonics 6-8 at mf, G sharp 3's pp, the mouth pressures.

## 9. Files

`scripts/brass/` (each has its command in its docstring):

| script | what | writes |
|---|---|---|
| `fable_tuba_lip.py` | the candidate lip, its slide, the players' sound power by note and dynamic | |
| `fable_tuba_table.py grid / pick / check` | every note x tension x breath; the tension and the breaths for pp / mf / ff; the steepened check | `table_fable.json`, `picks_fable.json`, `check_fable.json` (the first pass: `*_pass1.json`) |
| `fable_tuba_report.py` | the tables of section 5 from the stored files | `report.txt`, `report.json` |
| `fable_tuba_listen.py` | the listening set | `listen/` |
| `fable_tuba_regime.py` | a lip (overrides on T3's) over the breath: pitch, the cup against the breath, level, band, harmonics | `regime_<name>.json` |
| `fable_tuba_stages.py`, `fable_tuba_cycle.py` | harmonics at each stage from the aperture to the sound power; two cycles drawn | `stages.json`, `cycle_F3_1.0.png` |
| `fable_tuba_reference.py` | TinySOL's and Iowa's notes read alike, their level steps | `reference.json` |
| `fable_tuba_tuberlin.py fetch / read` | TU Berlin's tuba notes fetched by HTTP ranges and read | `tuberlin.json` |
| `fable_tuba_settle.py` | a long note's steadiness over time (the period doubling) | prints |
| `fable_tuba_pytime.py` | the Python loop's time | prints |

All outputs are in `reports/brass/tuba2/fable/`. Costs on this machine: a held note 3 s on the
linear bore and 40-50 s with the steepening; the grid (36 notes x 11 tensions x 11 breaths)
20 min on 12 workers, the check (108 steepened notes) 10 min.
