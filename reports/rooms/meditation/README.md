# Massenet, Thaïs, the Méditation, bars 1-21, in the scoring stage

The solo violin, the harp and the strings, one player a part, recorded at the mid pair in the
detailed room (the user's defaults from the Serenade), -20 LUFS. The user's ask (2026-12-16):
the harp "the normal version we had before" with a violin in the room, at a slower piece than
K. 299's entry; one instrument a section.

    uv run python scripts/rooms/meditation.py            # takes (kept), recording
    uv run python scripts/rooms/meditation.py --fresh    # play the parts again

## The files

- `meditation_mid_detailed.wav`: the recording (97 s). **Heard** (the user, 2026-12-17: "this
  all sounds good to me"): keep it.
- `meditation_sv_dry.wav`, `meditation_hp_dry.wav`: the solo violin's and the harp's takes as
  the session writes them (dry, -20 LUFS each).
- `takes/`: each part's take (`<part>.wav`, its nine channels `<part>_wxyz.wav`), `starts.json`.
- `render.json`: the seats, the room's mix.

## The score

`data/scores/massenet/thais/meditation.ly` (its rall. in `meditation.edits.ly`), read from
Gianni Fazzi's typeset of the original orchestration (IMSLP #97008, CC BY 3.0) with
`scripts/scores/finale_glyphs.py` and the page images; the readings and choices are in the
file's head. The winds are left out. The solo violin's slurs are Marsick's arrangement's (as
`scripts/strings/violin_meditation.py` has them). Andante religioso at quarter = 58, the rall.
of bars 10 and 20 (to 0.8 of the tempo, provisional, the earlier violin script's), quarter =
54 at bar 21.

One change for one player: the violas' divisi at bars 15 and 21 (D#3 + F#3, D3 + F#3) can't
be a double stop (both notes under the G string): the one viola plays D#3 and F#3. Every
other written note sounds (`scripts/rooms/takes_screen.py`; the harp's notes are not in its
reach yet: no harp note is reported unplayed by the session).

## The harp

As it was heard in K. 299's entry: the player at its own drift (degree 1), one part for both
hands, each eighth's notes together. **Its pedals change in the piece** (the new pedal changes,
reports/strings/harp/pedals/): the lowering keeps C# / D / E / F# / G / A / B and moves 8
pedals over the 21 bars: F natural and B flat for bar 10's second half and back to F# for bar
11, C natural at bar 14, B natural and D# at bar 15, D natural at bar 17, C# at bar 19's last
eighth.

The harp's take cost 3091 s for its 94 s (33 x real time, beside the strings' takes, two at a
time); the plan's ~10 x was on a short sketch. Not looked into yet.

## The seats (design)

- The strings where the Serenade's and K. 622's sit (the quartet's arc, the bass behind the
  cello).
- The soloist standing in front on the listener's left, facing the pair (as K. 622's
  clarinet), the violin 1.45 m up (provisional: a standing player's shoulder).
- The harp behind the first violins on the listener's left, turned toward the pair, the box's
  middle 0.70 m up.

## The levels

Each player's sound power (dB re 1 pW, at the instrument's gain from
config/rooms/source_levels.json: nothing balanced by hand), over the score's nominal times:

| | solo vn | harp | vn1 | vn2 | va | vc | cb |
|---|---|---|---|---|---|---|---|
| bars 3-8 (solo p, harp p, strings pppp) | 78.0 | 80.6 | 58.8 | 60.9 | 64.8 | 64.5 | 69.1 |
| bar 15 (all f) | 85.3 | 94.1 | 87.0 | 80.1 | 85.9 | 87.3 | 93.8 |
| bars 18-19 (solo f, harp p, strings ppp) | 85.5 | 85.4 | 62.5 | 66.5 | 67.4 | 63.7 | 66.5 |

What to listen for: the harp at p sits 2.6 dB over the soloist at p in the theme (a harpist
accompanying would play under the soloist); at bar 15's f the harp and the bass are 8-9 dB
over the soloist; the strings' pppp is 10-20 dB under the soloist, the bass the loudest of
them.
