# The bassoon's fizz: reed or passive path? (2026-12-09)

[BASSOON_PASSIVE_PATH_HANDOFF.md](../../../../docs/woodwind/BASSOON_PASSIVE_PATH_HANDOFF.md), steps 1-4, on branch
`bassoon-passive`. Nothing here changes a default; nothing was heard. Ledger rows B-150 to B-154
([LEDGER](../../../../docs/woodwind/double_reed/LEDGER.md)).

**The answer, in short:**

- **The decision rule says no.** No passive variant (the closed chimneys, Grothe's wall loss, both)
  brings our ff within ~3 dB of the players at 1.4-4 kHz. The best on D3, chim_wall, leaves +10.3 / +7.2 dB,
  and none of the four touches 1.4-2 kHz on any note (0 to -1.7 dB).
- **But by the handoff's own test, D3's excess is not in the mouthpiece.** D3's mouthpiece is darker at
  1.4-2 kHz than C2's and G3's. Our path from mouthpiece to listener adds +20.4 dB there on D3, against
  +12.4 on C2 and +7.7 on G3.
- **Part of D3's note-specificity is where our listener stands.** The radiated is one point, 1 m abeam the
  middle of an unfolded line of openings. On notes with many open holes the openings interfere there, by up
  to ±10 dB per band. In sound power (all directions), D3's 1-1.4 kHz dip goes, and **the fizz is on every
  note**: +4..+16 dB at 1.4-2 kHz and +8..+16 at 2-4 kHz, beyond a microphone's ±3-4 dB (ESTABLISHED A4).
- **What is common to all notes looks like the source.** Every player set falls 4-30 dB from the 1-1.4 kHz
  band to the 1.4-2 kHz band, on every note. Our mouthpiece falls 3-7 dB, our sound power -4..+5. No variant
  makes such an edge, and Bb1's measured transfer follows ours up to 1.4 kHz.
- **No measurement above ~1.5 kHz exists in our sources for the path** (step 3), so this is not settled.
  The data that would settle it exists: Grothe recorded a bassoonist's mouthpiece and room pressure at the
  same time (2019 Fig. 2, DAGA 2021). A human mouthpiece spectrum above 1.4 kHz splits source from path
  directly.

## 1. Where the excess appears: mouthpiece or path (`bassoon_fizz_split.py`)

Each note played as its practising-player ff reference on the deep reed (D3 and F3 as `ff_mf`, the ff
breath on the mf lips, as their references in `practice/live_ff.json`; the others `ff`). ~1.5 min a
note, five at once in ~2 min. The split now also writes the mouthpiece's and the radiated's harmonics
(`hb/fizz_<note>_<mode>_0_harm.npz`, to 10 kHz). Bands re < 500 Hz (dB):

| note | | 0.5-1 kHz | 1-1.4 kHz | 1.4-2 kHz | 2-4 kHz |
|---|---|---|---|---|---|
| **D3** | mouthpiece | -15.4 | -31.1 | **-35.4** | -39.3 |
| | radiated | -4.5 | -24.3 | **-14.9** | -22.2 |
| | players' ff (TinySOL..Iowa) | -1.7..+2.3 | -15.9..-6.3 | -28.8..-25.8 | -37.4..-31.8 |
| C2 | mouthpiece | -9.3 | -23.4 | -27.5 | -32.3 |
| | radiated | -0.5 | -7.6 | -13.8 | -17.5 |
| | players' ff | -3.3..-1.5 | -14.0..-13.4 | -21.7..-17.7 | -32.0..-21.2 |
| G3 | mouthpiece | -9.3 | -23.4 | -30.7 | -32.9 |
| | radiated | -5.1 | -12.6 | -21.9 | -15.0 |
| | players' ff | +0.5..+3.3 | -12.2..-9.7 | -27.2..-24.0 | -34.1..-22.9 |
| A#1 | mouthpiece / radiated | -15.3 / -5.0 | -28.6 / -14.2 | -33.5 / -15.3 | -35.8 / -18.3 |
| F3 | mouthpiece / radiated | -17.3 / -0.2 | -30.3 / -12.9 | -36.3 / -10.7 | -38.7 / -15.6 |
| D2 | mouthpiece / radiated | -10.8 / +1.6 | -27.6 / -9.6 | -30.6 / -15.6 | -34.7 / -17.5 |

- **The difference of differences at 1.4-2 kHz, D3 against C2:**
  - Our radiated: D3 1.1 dB under C2.
  - The players: D3 7.6 dB under C2.
  - So D3's excess over C2's is 6.5 dB.
  - It splits into the mouthpiece, -7.9 dB (D3 darker, about as the players are), and the path, **+6.8 dB**.
- **Against G3:** mouthpiece -4.7 dB, path +11.7 dB, players -1.7 dB.
- **So, by step 1's test, D3's excess appears between the mouthpiece and the room.** Its mouthpiece is the
  darkest but F3's at 1.4-2 kHz.
- **D2 re-run on today's main** is within 0.7 dB of hb/README.md section 10 (mouthpiece -30.6 / -34.7 against
  -30.0 / -34.1). The committed `hb/fizz_D2_ff_0.json` is kept; today's is `fizz_D2_ff_0_main.json` here.
- **A caveat on "path":** the flow is a split point too. D3's flow q is -17.6 dB at 1.4-2 kHz against C2's
  -14.3, so D3's flow is also darker than C2's. Its flow-to-room transfer is +2.2 dB brighter than C2's
  (`hb/fizz_*.json`, rows q and radiated).

## 2. The passive variants on the played spectra (`bassoon_reed_to_room.py run --notes`, `apply`)

- **The new notes:** `run --notes D3 C2 G3 D2` adds their transfers (16 s). The default stays Bb1 / F3, and
  their eight npz regenerate bit for bit.
- **The fingering:** `run_one` now opens the holes as played (`hole_fractions`, half-holes as played: G3's hole
  6 at 0.5). On Bb1 and F3 that is every hole full, as before.
- **The method:** `apply` puts each variant's h_s,r on the saved mouthpiece harmonics, open loop. The variant's
  change to the input impedance, and so to the reed's answer, is not in it. It compares the result with
  TinySOL's, Iowa's and Philharmonia's ff, measured on the human target's sustains and widened to 5 kHz.
- **The method's check:** 'base' reproduces each note's played radiated within 0-1.5 dB per band above
  1 kHz, and within 2.5 dB at 0.5-1 kHz (G3 +2.5, C2 +1.8).

Ours minus the players' ff (the mean of TinySOL and Iowa), bands re 50-500 Hz (dB), `apply.txt`:

| note | variant | 0.5-1 | 1-1.4 | 1.4-2 | 2-4 | 4-5 kHz |
|---|---|---|---|---|---|---|
| **D3** | base | -4.1 | -13.5 | **+12.3** | **+12.2** | +17.4 |
| | chim | -4.2 | -13.3 | +12.1 | +9.4 | +13.5 |
| | wall | -5.6 | -14.0 | +10.6 | +10.8 | +15.6 |
| | chim_wall | -5.7 | -13.8 | **+10.3** | **+7.2** | +11.8 |
| C2 | base / chim_wall | +3.7 / +3.2 | +4.8 / +4.5 | +4.5 / +4.5 | +7.8 / +1.0 | +21.6 / +14.5 |
| G3 | base / chim_wall | -4.5 / -6.5 | -2.1 / -3.9 | +2.6 / +0.6 | +12.4 / +7.5 | +9.8 / +3.5 |
| Bb1 | base / chim_wall | -2.5 / -2.4 | +1.1 / +1.1 | +8.4 / +8.4 | +11.0 / +5.8 | +21.9 / +14.5 |
| F3 | base / chim_wall | -5.9 / -7.6 | -6.1 / -6.6 | +5.1 / +4.0 | +7.9 / +5.4 | +8.4 / -0.2 |
| D2 | base / chim_wall | +11.0 / +9.9 | +9.5 / +8.3 | +14.2 / +12.7 | +16.4 / +7.8 | +26.6 / +20.1 |

- **The chimneys act from 2 kHz up:**
  - 2-4 kHz: -1 to -7 dB (D2 -7.1, C2 -6.2, Bb1 -4.5, G3 -3.9, D3 -2.8, F3 -1.2).
  - 4-5 kHz: -4 to -7 dB.
  - 1.4-2 kHz: nothing (-1.2..+0.4).
- **The wall loss** is ~-1.5 dB in absolute level, nearly flat (B-026), so it moves these tilts by only
  +0.2..-1.7 dB.
- **The decision rule (within ~3 dB at 1.4-4 kHz, D3 above all): not met by any variant on any note.**
  G3's chim_wall comes nearest (+0.6 / +7.5). So runs 3-4's held pp states were not re-scored.

## 3. A reference above 1.4 kHz

- **Grothe & Amengual Garí 2019:** no h_s,r past 1.4 kHz.
  - Fig. 3's axis is 0.04-1.4 kHz.
  - The valve's excitation "has a flat frequency response below 500 Hz".
  - Fig. 2 is at fs = 8 kHz.
  - The paper ascribes a "subtle decrease in perceived brightness" of its synthesis to "the limited
    bandwidth of the excitation signal".
  - It does record a musician's mouthpiece pressure (ys,mus) together with the room's (Fig. 2, waveforms
    only).
- **DAGA 2021 (Grothe, Amengual Garí & Baskind)** extends the transfer with a swept horn driver. Even so,
  "single partials deviate by up to 20 dB from 2 kHz onwards" between the synthesis (the musician's mouthpiece
  pressure through the measured transfer) and the measured room sound (Fig. 4). Fig. 3 is the bassoonist's
  room spectrum, Bb1, already digitized (B-031). No mouthpiece spectrum is printed.
- **Our Bb1 (one opening, so the listener's place doesn't matter) through each variant, against DAGA's
  bassoonist**, bands re 50-500 Hz (dB):

| Bb1 | 0.5-1 | 1-1.4 | 1.4-2 | 2-4 | 4-5 kHz |
|---|---|---|---|---|---|
| DAGA 2021 bassoonist (room) | -1.0 | -20.0 | -27.5 | -31.9 | -50.6 |
| ours base - DAGA | -4.0 | +5.8 | +12.3 | +13.6 | +25.8 |
| ours chim - DAGA | -4.0 | +5.6 | +12.7 | +9.1 | +19.0 |
| ours chim_wall - DAGA | -3.9 | +5.8 | +12.3 | +8.3 | +18.4 |

  On Bb1 the path is the closed tube and the bell, matched to Grothe's measurement up to 1.4 kHz (B-026), and
  our excess there starts at the 1.4 kHz edge.
- **The cache's other sources** were read for this and give no human mouthpiece spectrum or path above
  ~1.5 kHz:
  - Grothe & Kob 2019: its excitation reaches "about 1.5 kHz".
  - Grothe, Ioannou & Amengual 2019: a listening test.
  - Fransson 1966/67: the 500 Hz formant's origin, artificial sources.

## 4. The radiation model: the listener and the sound power (`bassoon_passive_path.py openings`)

`openings` drives the tube with the flow pulse (as `run`), keeps each opening's flow (`simulate(sources=True)`), and
radiates each alone as `simulate` does (a monopole, its own distance and delay, 1 m abeam the middle). The openings'
sum reproduces `simulate`'s radiated within 1 dB per band (test). Weighted by the played ff mouthpiece harmonics:

- **D3 opens 11 holes** (`holes.txt`: LH 1-2 only, "W 12-|---"; hole 8 at 668 mm is the first, then 12, 14,
  16, 17, 20, 25, 26, 28, 30, 31, most of them provisional in size). C2 opens 2, G3 8, F3 13, D2 3, Bb1 none.
- **On D3 at 1-1.4 kHz each opening alone is within 1-4 dB of the total**, yet the total is 13.5 dB under the
  players: the openings cancel at our listener. At 1.4-2 kHz they add.
- **The sound power** (all directions, the unfolded line: sum_ij s_i s_j* sinc(k d_ij)) and the incoherent sum
  (no geometry), against our abeam point, ours minus the players' ff (dB):

| note | | 0.5-1 | 1-1.4 | 1.4-2 | 2-4 | 4-5 kHz |
|---|---|---|---|---|---|---|
| D3 | abeam / **sound power** / incoherent | -4.1 / -0.6 / +2.0 | -13.5 / **-4.3** / -1.0 | +12.3 / **+15.6** / +19.6 | +12.3 / **+16.3** / +20.5 | +17.6 / +22.0 / +26.5 |
| G3 | abeam / **sound power** | -4.5 / +3.6 | -2.1 / +3.0 | +2.6 / **+12.8** | +12.5 / +15.3 | +10.0 / +18.4 |
| F3 | abeam / **sound power** | -6.0 / -2.8 | -6.1 / +0.0 | +5.1 / **+6.8** | +7.9 / +10.4 | +8.6 / +11.5 |
| D2 | abeam / **sound power** | +11.0 / +10.9 | +9.5 / +7.0 | +14.2 / **+14.7** | +16.4 / +16.0 | +26.8 / +27.3 |
| C2 | abeam / **sound power** | +3.7 / +5.5 | +4.8 / +1.2 | +4.6 / **+4.4** | +7.9 / +8.2 | +21.8 / +21.6 |
| Bb1 | (one opening: all the same) | -2.5 | +1.1 | +8.4 | +11.1 | +22.2 |

- **G3 sat near the players in the reed walk because our listener stands in a null there.** Its 1.4-2 kHz is
  10 dB under its own sound power.
- **D3's 1-1.4 kHz "too dark" is the same effect.** Its sound power is 9 dB brighter there.
- **The reed walk's "D3 alone" (B-145) was partly this.** The walk's and the practising player's spectral ear
  score this one point.
- **Grothe & Kob 2019's measured F3 spread** across the axis is about ±3 dB per band (directivity/README.md).
  Our F3 abeam sits within it. No measurement exists for D3 or G3, and Grothe & Kob show a semitone moving
  single partials by > 12 dB in some directions. The measured data stop at 2.1 kHz (F3) and alias from
  1 kHz, so they can't check the model above 1.5 kHz. **No new radiator was built.**

### What every note shares: no edge above 1.4 kHz

The fall from the 1-1.4 kHz band to the 1.4-2 kHz band (dB; positive = falls):

| note | TinySOL | Iowa | Philharmonia | ours abeam | ours sound power | our mouthpiece |
|---|---|---|---|---|---|---|
| D3 | +19.4 | +12.9 | +29.5 | -9.6 | -3.8 | +4.3 |
| C2 | +4.2 | +7.8 | +9.9 | +6.2 | +2.8 | +4.1 |
| G3 | +14.3 | +15.0 | +15.7 | +10.0 | +4.8 | +7.3 |
| Bb1 | +5.1 | +11.6 | +6.1 | +1.1 | +1.1 | +4.9 |
| F3 | +12.2 | +5.9 | +19.9 | -2.2 | +2.3 | +6.0 |
| D2 | +11.7 | +9.7 | +4.8 | +6.0 | +3.0 | +3.0 |

- **The three players' sets agree:** a fall of 4-30 dB (median ~12) above the bassoon's ~1.1-1.2 kHz formant
  (Meyer's 1100 Hz, via Fransson 1967), on every note.
- **Ours falls 1-5 dB in sound power, or rises.** Even our mouthpiece falls only 3-7 dB.
- **For the path alone to make the players' edge,** the real path would have to fall 4-24 dB more than ours
  between adjacent bands, on every note. That includes Bb1, whose closed-tube path is measured right up to
  1.4 kHz and where the chimneys act only from 2 kHz.
- **A steep fall on every note is easier to read as the source:** a reed (with lips) whose response falls off
  above ~1.2-1.4 kHz. Ours rises to the shell's own ~2 kHz resonance (B-133). That is a reading, not a
  result: lip_loss 3, which removes that resonance in small signal, moved D3's ff 1.4-2 kHz by only
  -0.7 dB (`live_ff.json`).

## What it means

1. **"Reed or path" has two parts.**
   - **(a) What every note shares,** the missing fall above ~1.4 kHz, worth ~5-20 dB. No passive variant
     touches it, the measured path is right up to its edge, and the players agree on it. It points at the
     source.
   - **(b) A note-dependent part on top.** In sound power at 1.4-2 kHz: D3 +15.6, D2 +14.7, G3 +12.8, against
     Bb1 +8.4, F3 +6.8, C2 +4.4.
     - **On D3 it is made in the path** (step 1). D3's mouthpiece is darker than C2's and G3's, while its
       mouthpiece-to-sound-power gain is +23.7 dB, against C2's +12.2 and G3's +17.9. D3's eleven open holes
       are mostly provisional in size, and D3 is one of B1's five stuck fingerings.
     - **D2's is not the lattice** (3 openings). Its mouthpiece (-30.6) is among our brightest, while the
       players' D2 is their darkest (-30.7).
     - **F3 opens 13 holes and has only +6.8,** so the open lattice alone isn't the rule.
     - Nothing measured checks any of it.
2. **The single abeam listener is a fault of every spectral score so far** (the practising player's ear, the
   walk's `ff_miss`, the H0 comparisons of ours). On multi-opening notes it swings the bands by up to ±10 dB.
   Scoring by the sound power (or several directions) is a measuring choice, not an instrument default; it is
   the user's call.
3. **The decisive data:** a human mouthpiece spectrum above 1.4 kHz on Bb1 / F3. Grothe has recorded them. With
   it, ours minus his at the mouthpiece is the source's share, and the rest is the path's. Proposed: add the ask
   to the drafted email to Grothe ([email_grothe.md](../../../../docs/woodwind/expert_emails/email_grothe.md)).

## Files

- `scripts/woodwind/bassoon_fizz_split.py`: now also writes `hb/fizz_<note>_<mode>_<tag>_harm.npz`.
- `scripts/woodwind/bassoon_reed_to_room.py`:
  - `run --notes`: ours only; the default is still Bb1 / F3.
  - `apply`: the variants on the played spectra against the players, to 5 kHz; `DAGA` on Bb1.
  - The output is `reed_to_room/apply_A#1_F3_D3_C2_G3_D2.json`.
- `scripts/woodwind/bassoon_passive_path.py`: `holes`, `openings` (the per-opening split, sound power, incoherent);
  `--hole-scale`, a probe, not run.
- `tests/woodwind/test_bassoon_passive.py`: the note map, the band measure, the sound power's limits, the
  openings' sum against `simulate`.
- Here:
  - `apply.txt`, `openings.txt`, `openings_*.json`, `holes.txt`;
  - `fizz_D2_ff_0_main.json`.
- The split's per-note rows are in `hb/fizz_<note>_<mode>_0.json` (the run logs are git-ignored).
- `*.npz` (the transfers, the harmonics) are not committed; `run` regenerates the transfers in 16 s, and the fizz
  split the harmonics in ~1.5 min a note.
