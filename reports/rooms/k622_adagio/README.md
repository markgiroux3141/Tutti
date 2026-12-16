# Mozart, K. 622, II. Adagio, bars 1-24, in the scoring stage (2026-12-16)

The solo clarinet with the strings, one player a part, in the detailed room at the mid pair (the
user's defaults from the Serenade). `scripts/rooms/k622_adagio.py`; the score
`data/scores/mozart/k622/adagio_1-24.ly` and its playing `adagio_1-24.edits.ly`, written by
`scripts/scores/mozart_k622_adagio.py` (the strings from Mutopia's edition of the orchestral
parts, the clarinet typed from the solo part; data/scores/README.md).

| File | What |
|---|---|
| `adagio_mid_detailed.wav` | the recording, every player at its own level (-20 LUFS, 91 s) |
| `adagio_mid_detailed_cl-8db.wav` | the same with the clarinet 8 dB down in the mix: a comparison, see "The balance" |
| `adagio_cl_dry.wav` | the clarinet's take dry, as the session writes it |
| `takes/` | the parts' takes (`<part>.wav` dry at -20 LUFS, `<part>_wxyz.wav` the channels, `starts.json`) |
| `render.json`, `render_cl-8db.json` | the seats, each microphone's and source's level |
| `screen.json` | the clarinet note by note (`tutti.woodwind.audit`) |
| `levels.json` | each player's sound power in each section |

**What is played.** Bars 1-8 the clarinet's theme over the strings; bars 9-16 the orchestra's
tutti, the strings and the bass only (Mozart's flutes, bassoons and horns there are left out:
they double the violins' theme and hold the harmony); bars 17-24 the clarinet's answer, ending on
bar 24's downbeat (the rest of that bar, the seconds' and violas' run into the next tutti, is left
out). A semitone above Mozart's pitch (Eb major): the Bb clarinet plays the A part as written, and
the strings go up with it. Quarter = 50, easing into the half cadences (bars 7-8, 16) and the end
(23-24) (design). The clarinet's breath follows the K. 622 script's phrase arcs (the edits); the
strings play as printed (p, the tutti f). The player's evening is on (since 2026-12-16).

**Seats.** The strings where the Serenade's sit; the soloist standing in front, on the
conductor's left (the listener's left), facing the pair, the bore's middle at 1.3 m.

## Found on the way: a tempo mark on a rest was lost

The session timed every gap between two notes at the earlier note's tempo, so a `\tempo` on a
rest did nothing: the clarinet, resting through the tutti, came back 1.7 s late at bar 17 (bars
9-16 timed at bar 8's 47 instead of 50), and the bass entered 0.4 s early. Fixed in
`crates/tutti-plan/src/service.rs` `nominal_times` (every mark between two notes counts, where the
written positions run on as the played ones; across a repeat's jump as before), with
`lower::tests::a_tempo_mark_on_a_rest_times_the_rest`. Takes without a tempo mark on a rest are
unchanged.

## The clarinet's screen

53 notes, none broken, no regime fault, wobble 0.4 c. The 12 "range" flags are each on a slur's
last note read while it dies into a re-attack or a rest (as in WR5's set). **The intonation is the
fault to hear for:** at this soft dynamic the clarion's pitch follows the breath, and no player
lips it up. Bb5 (written C6) sits 33-34 c flat (bars 3-6 and the held one in bar 21), Ab5 21-23 c
flat, F5 12-14 c sharp, G5 13-15 c flat; the chalumeau and throat within 13 c. The loudness
table has Bb5 -34 c at pp to +2 c at ff, F5 +10 to +27 c; the evening, playing the loud Bb5 softer,
takes it 8-10 c flatter than its written p would.

## The balance

Each player's sound power (dB re 1 pW, with its gain), `levels.json`:

| | cl | vn1 | vn2 | va | vc | cb |
|---|---|---|---|---|---|---|
| solo, bars 1-8 (p) | 95.3 | 74.6 | 78.2 | 76.0 | 78.9 | |
| tutti, bars 9-16 (f) | | 85.7 | 83.2 | 84.5 | 88.1 | 94.8 |
| solo, bars 17-24 (p) | 95.5 | 76.5 | 76.6 | 78.3 | 78.4 | |

Weinzierl et al. 2018's players, p taken a fifth of the way from their pp to their ff: the
clarinet ~75.6, a violinist ~63, so a clarinettist's p is ~13 dB over one violinist's. Ours is
17-21 dB over: the clarinet is ~8 dB too loud against the strings (each instrument is anchored at
its ff, and the clarinet's soft end is 20 dB over the players', the violins' about the same at pp
but less at p). `adagio_mid_detailed_cl-8db.wav` moves the clarinet down by that in the mix to
hear what the soft end would change; it is not a fix (the fix is the clarinet's range). At the
pair: the clarinet's holes 74.8 dB SPL, its bell 62, each string 61-64, the bass 70-73. In the
tutti the bass stands 7 dB over the cello (our bass's f is near its ff: its range is 15 dB against
the players' 26).

**Awaits the ear.**

Cost: the takes 19 min with 2 cores free (a 14-worker batch shared the machine; the cello alone
16 min), the room 4 min (its responses cached after).
