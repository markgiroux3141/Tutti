# The composer for every instrument: scope

Brainstormed 2026-12-08 with the user, after the violin composer (VIOLIN_COMPOSER.md, its four
mockups). The question: what would the same tool be for the other orchestral instruments? Scope
only: no mockups yet, nothing built.

**Status (2026-12-08): scoped.** Which family goes next is the user's call.

## One framework, a different "place" per family

The violin tool's five questions carry over to every instrument; what changes is what a note's
"place" is and what limits the player.

| Question | Violin | Woodwinds | Brass | Harp |
|---|---|---|---|---|
| Where is it played? | string, finger, position | fingering (standard, alternate, trill), register | valve combination or slide position, partial | string, pedal setting (enharmonics) |
| What sounds with it? | double stops, chords | (multiphonics) | (multiphonics, sung) | chords within each hand's reach |
| How to the next note? | stay, cross, shift, slide | which fingers move, a register break, slurred leaps | lip slur, valve change, slide distance | a pedal change (which foot, how long), the hand's move |
| The budget | the bow | breath (the oboe's stale air too) | breath and the lip's endurance | feet, hands, ringing strings |
| Tutti today | `fingering.plan` | clarinet, oboe, flute (`fingers.py`, key maps), the bassoon's fitted fingerings | trumpet (third slide), tuba | harp; its player parked |

The violin's four views each have a counterpart:

- **The fingerboard explorer** becomes the instrument's panel: a key diagram (woodwinds), a ladder of
  partials per valve combination or slide position (brass), a pedal diagram with the strings (harp).
- **String lanes** become the family's lanes: keys moving, valves and partials, the slide's
  position, pedals and hands.
- **The note card** is the same card, filled per instrument.
- **The playable grid** carries over unchanged: only the transition's cost and "does this note
  speak at this dynamic" change per instrument. It is the cheapest view to make universal.

## By family

### The other bowed strings (viola, cello, double bass)

The violin's model with other open strings and another hand frame: the cello's hand spans a minor
third in the lower positions, then extensions and the thumb position; the bass fingers 1-2-4 (a
semitone a finger) in the lower positions and may have a C extension. Clef changes (alto, tenor,
treble). Planned in BOWED_STRINGS_PLAN.md; the cello's branch exists, unmerged.

**Scope: smallest.** The four views carry over; the instruments must exist first.

### Woodwinds (flute, oboe, clarinet, bassoon; piccolo, cor anglais, bass clarinet, contrabassoon)

- **The place is the fingering:** standard, alternates for tuning or colour, trill fingerings; the
  register (the clarinet's chalumeau, throat, clarion, altissimo).
- **Transitions are judged by which fingers move** (ORCHESTRATION_PLAN.md's "fingering path", the
  woodwinds' founding idea): the clarinet's break, forked fingerings, the bassoon's flick keys, the
  oboe's half-hole; slurred leaps, downward ones the harder.
- **Trills and tremolos** the keywork can't make, or makes awkwardly: a chart per instrument.
- **Notes that don't speak at a dynamic** matter more than on strings: the low notes at pp, the top
  of the range at pp (the technique chart, OR5).
- **Breath:** where to breathe, how long a phrase can be, the oboe's stale air (ORCHESTRATION_PLAN.md's
  breath budget).
- **Techniques:** single, double, triple tonguing; flutter; harmonics; whistle tones; key clicks;
  bends; glissando (clarinet); timbral trills; multiphonics; vibrato or none.

**Scope: medium, the most data.** Most fingering data exists in the repo (key maps, the bassoon's
fingering sources), but per instrument; trill charts per instrument.

### Brass (trumpet, horn, trombone, tuba)

- **The place is a valve combination or slide position plus a partial** of its harmonic series, with
  alternates: the trumpet's 3 for 1-2, the trombone's sharp 4th position for 1st, the horn's F or B♭
  side.
- **Transitions:** a lip slur within one series is easy; a slide from 1st to 7th position at tempo is
  not; the trombone's legato needs natural slurs or a soft tongue; the horn's high partials sit close
  together (easy to miss).
- **Endurance is the defining budget:** time spent high, rests to recover.
- **Techniques:** mutes (straight, cup, harmon, plunger), the horn's stopped notes (which change the
  fingering), lip trills, shakes, rips, falls, doits, half-valve, pedal tones.

**Scope: medium.** Valves and partials are simple to model; the trombone's slide and the horn's
hand are new mechanisms (TROMBONE_HORN_PLAN.md).

### Harp

- **Pedals:** seven, three settings each; the left foot works D, C, B, the right E, F, G, A. A
  change needs time and a free foot.
- **Enharmonics:** B♯ and C are the same pitch on two strings, which makes glissandi on chords and
  repeated notes on two strings possible. The tool shows a glissando's sounding result.
- **Hands:** four fingers each (no little finger), a chord's reach about a tenth.
- **Strings ring on:** damping is a decision.
- **Techniques:** harmonics, près de la table, étouffé, xylophonic, bisbigliando, glissandi.

**Scope: medium, the richest constraints.** It overlaps the harp's parked player
(HARP_PLAYER_PLAN.md: fingers and hands, hand damping, pedal changes).

### Outside Tutti's plans

Timpani (which pitches each drum holds, how long a retune takes: the harp's pedal problem in
another form), the rest of percussion, celesta. Voice is parked (VOICE_PLAN.md).

## The score-wide checks

Checks that belong to no single instrument:

- **Transposition:** a concert or a written view (B♭ / A clarinet, horn in F, cor anglais, piccolo,
  the bass).
- **Changes that need rest time:** piccolo and flute, A and B♭ clarinet, mutes on and off (brass,
  strings' con sordino).
- **Divisi and section size** (the ensemble plan).
- **Balance:** a flute's low register under the brass.

**Scope: small, but it touches every instrument.**

## Order of size

1. Viola, cello, bass: the violin's core reused, once the instruments exist.
2. Brass: partials and valves are simple; endurance is new.
3. Harp: pedals and hands, on its player plan.
4. Woodwinds: fingering tables and trill charts per instrument.
5. The score-wide checks.

## What every family needs first

- **The player answers, not the UI.** Each instrument's player answers the queries (places,
  partners, reach, the plan and its reasons): the capability manifest, ORCHESTRATION_PLAN.md's OR0.
- **Measured limits.** Shift, crossing, slide and pedal times, the notes that speak per dynamic,
  stroke and tonguing speeds come from the instruments' renders: the technique chart, OR5. Without
  it the views show guesses.
