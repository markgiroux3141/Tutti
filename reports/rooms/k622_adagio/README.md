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
| `before_tuning/` | the recording, the comparison and the takes as first heard (the violins and the bass before their tuning, below) |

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

## The strings tuned by the bow (2026-12-16, after the first listen)

The user on the first recording: "the strings sounded a little out of tune". They were: every held
note of the dry takes (a spectral peak per 0.2 s frame, harmonics 1-4, the note's middle; notes
alone in their window) put violin I a median 9.0 c and violin II 11.5 c under equal temperament,
the viola 6.8 c under, the cello 3.5 c over, the bass 7.4 c under: the violins ~13 c under the
cello in every chord (the Serenade's takes the same, so not the dynamic). The violin was the one
bowed string never tuned by the bow; it now is, and the bass's tuning, stale since its C extension
(E +6.6 c), is re-done (docs/strings/VIOLIN_PLAN.md "The bowed pitch"). Only the systematic offset:
each stopped note's own placement error, the vibrato and the wander are a player's as before (the
user: "keep it realistic with what a professional player could achieve").

| Part | before: median, typical | after: median, typical |
|---|---|---|
| violin I (113 notes) | -9.0 c, 10.1 | -1.0 c, 5.1 |
| violin II (136) | -11.5 c, 11.5 | -2.7 c, 5.4 |
| viola (72) | -6.8 c, 8.3 | unchanged (its take is the same, sample for sample) |
| cello (45) | +3.5 c, 8.3 | unchanged (the same) |
| bass (15) | -7.4 c, 8.6 | -5.7 c, 7.4 |

("typical": the median of each note's distance from pitch.) The clarinet's take is the same too.
Left: the viola's short notes (eighths) 8 c under while its long notes are at pitch, and the bass's
stopped notes ~6 c under, both less than the violins were; not chased (the user's call).

The user on the tuned recording (2026-12-16): "that sounds good". On the first one: "not too bad",
the clarinet a little loud, "pretty mechanical sounding as far as dynamics, timing, and articulation
... but that's expected".

## The clarinet's soft end (2026-12-16, soft/, awaits the ear)

`soft/adagio_mid_detailed.wav`: the same recording with the clarinet's soft end
(reports/woodwind/clarinet/soft_end/README.md: start, then settle, `soft_db` 8, frozen into
`player.json` for the run only), the strings' takes copied unchanged, the recording above kept.

- **The level.** The clarinet's sound power at p is 92.9 / 93.2 dB (bars 1-8 / 17-24) against
  95.3 / 95.5: 2.4 dB of the ~8 dB it stood over the strings.
- **The screen.** No note broken, 13 range flags (12).
- **The pitch.** Each clarion note 1-3 c flatter (A5 -14 -> -16 c, written C6 -34 c both).

`python scripts/rooms/k622_adagio.py --tag soft` with `player.json` frozen with the soft player
makes it again.

## With more life (2026-12-16, alive/, awaits the ear)

The user, on the soft end's recording: "try making this sound less mechanical": the clarinet's
phrases fading in and out instead of tongued starts and stops, the strings starting more gently,
swelling and fading with the music, more vibrato on longer held notes, "inject more life into it".
`alive/adagio_mid_detailed.wav`: all six parts played again from `adagio_1-24_alive.ly` and its
generated sidecar (`scripts/rooms/k622_adagio_alive.py`: the rules and every size there, design,
after the Serenade's), the clarinet with the soft end (the rule since 2026-12-16). The recordings
above are kept.

- **The clarinet.**
  - A phrase after a rest starts on the breath, its last note is let go by the breath, and a
    note re-tongued inside a phrase is the legato tongue.
  - The screen: 1 note flagged (the tapers replaced the slurs' dying ends that were read as 12-13
    flags), 21 over 15 c (the clarion's pitch, step 2's).
- **The strings.**
  - Each bow start swells in from 0.55 of its level over 0.45 s (quicker notes quicker). The time
    to 90 % of the held level on notes of 0.8 s or more is now a median 152 / 228 / 232 ms on
    violin I / viola / cello, against 60 / 1 / 12 ms in the heard takes.
  - Two-bar phrases arch about 1 dB each way, held notes bloom and ease, and phrase ends fall to
    0.6 of their level.
  - Notes of a beat or longer start with less vibrato than the player's own and grow past it
    (x 1.45, two beats or longer x 1.7).
  - `takes_screen.py`: every written note sounds.
- **The levels** (`alive/levels.json`): the clarinet 92.6 / 92.9 dB at p, the strings within
  ~1.5 dB of before.

    uv run python scripts/rooms/k622_adagio_alive.py
    uv run python scripts/rooms/k622_adagio.py --score adagio_1-24_alive.ly --tag alive

## With the lip (2026-12-16, lip/; heard: "everything sounds really good", the lip the rule since)

`lip/adagio_mid_detailed.wav`: alive/'s recording with only the clarinet played again, by the
lipped player (`clarinet_player.LIPPED`: the lip as a live control, docs/woodwind/
CLARINET_DEPTH_PLAN.md "The lip", reports/woodwind/clarinet/lip/). The strings' takes are alive/'s,
copied. alive/ stays the A side.

- **The screen:** 0 of 53 notes over 15 c (alive 21), the worst note's median 8.8 c (alive 34.4),
  no fault (alive 1 range flag).
- **The levels:** the clarinet 93.3 / 94.1 dB at p (alive 92.6 / 92.9): the firmer lip is louder in
  the clarion.

    uv run python reports/woodwind/clarinet/lip/after_evening_job.py   # (player.json frozen with PLAIN = LIPPED for the run)
