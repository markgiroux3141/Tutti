# Danse arabe for violins and cellos: handoff

Tchaikovsky's Danse arabe (The Nutcracker, Op. 71, No. 12b), bars 1-41, arranged for two violins
and two cellos, to be played by our modelled violinists and cellist. The arrangement is written and
checked. Nothing has been rendered with the instruments: render only on an idle machine.

## What exists (2026-12-08)

- **The arrangement:**
  [data/scores/tchaikovsky/nutcracker/danse_arabe_vn_vc.ly](../../data/scores/tchaikovsky/nutcracker/danse_arabe_vn_vc.ly),
  in the same LilyPond subset as the orchestral transcription next to it
  ([danse_arabe.ly](../../data/scores/tchaikovsky/nutcracker/danse_arabe.ly), Jurgenson 1892).
  Its header gives every choice.
- **Checks passed:**
  - `scripts/scores/ly_check.py`: 43 bars in every part, every note in range.
  - Every line against the orchestral parts at sounding pitch, note for note. The drone equals the
    violas' and cellos' notes merged, 246 double stops. The only differences are deliberate: the
    held G3 re-bowed, and bar 39 tied into the ending.
- **A placeholder sketch** (synthetic tones, not our instruments). The WAV is git-ignored, so
  regenerate it:

  ```sh
  PYTHONPATH=. python scripts/scores/ly_audio.py data/scores/tchaikovsky/nutcracker/danse_arabe_vn_vc.ly --out reports/orchestration/danse_arabe_vn_vc/sketch
  ```

## The arrangement

| part | bars 1-4 | 5-13 | 14-32 | 33-41 | 42-43 |
|---|---|---|---|---|---|
| vnI | rest | Cl I's sighs (F4-D4, the Eb-F turn) | violin I's theme | Bn I's sighs | D4 dies away |
| vnII | rest | cor anglais' sighs (C4-D4) | violin II's theme, a third under | cor anglais' | rest |
| vcI | rest | Cl II's sighs (A3-Bb3) | Cl II's held G3, a new bow every 4 bars | Bn II's | Bb3 dies away |
| vcII | drone | drone | drone | drone | drone dies, G2/D3 last |

- **The drone as double stops (the user's idea).** In the orchestra, the violas' octave D3-D4 and
  the cellos' octave G2-G3 rock in parallel. One cello plays both parts as one rocking fifth:
  - G2/D3 on the open G and D strings;
  - G3/D4 on the D and A strings, one finger flat across them in first position
    (`player.chord_places` allows a fifth's two notes on one finger).

  The fallback is Tchaikovsky's own double-stopped cello figure from bars 69-85, the open fifth
  alone: `<g, d>8.-.( <g, d>16-. <g, d>8-.)`.
- **Left out:** the tambourine; Cl I's held D4 in bars 12-32 (the drone sounds D4 every other
  sixteenth).
- **The ending** (42-43, the arranger's): G minor dying away, as the piece's own close.
- **Muted:** all four con sordino from bar 1.

## The user's direction for the violins' sighs

> "The violins that are playing the woodwind parts should come in very gently, almost from
> nothing, and swell and diminish, with a fair bit of vibrato. They should sound kind of sad."

This covers vnI in bars 5-13 and 33-43, and vnII in bars 5-11 and 33-39.

**How the score encodes it:**
- Each sigh starts at `\pppp`, which stands in for niente.
- It swells (`\<`) to the printed level on its resolution, then dies away (`\>`). The printed level
  is p for vnI (as the clarinet) and pp for vnII (as the cor anglais).
- A `\>` with no dynamic after it, before a rest or the next sigh's pppp, dies to nothing by the
  note's end.
- The winds' accents are dropped: they contradict "from nothing".
- Each sigh passage is marked "dolente, molto vibrato".

The theme in bars 14-32 is the violins' own, as printed ("molto espress."). The direction is about
the sighs, not the theme.

## What a session does

Follow CLAUDE.md throughout:
- Every value carries its source.
- Listening files are -20 LUFS.
- Screen renders before the user listens.
- Estimate a run's time from measured rates before calling it quick.

### S0. Put the code in one tree

- The arrangement is on branch `arabian-strings` (from main ff60ca6, worktree `../Tutti-arrange`).
- The score tools (`scripts/scores/`, the `.ly` reader `tutti.performance.score`) are on main.
- The cello is on branch `cello` (worktree `../Tutti-cello`, unmerged, with uncommitted work: leave
  it alone).

If the cello has merged to main by then, rebase `arabian-strings` on main. If not, ask the user:
- wait for the merge, or
- work on a branch from the cello branch's last commit with `arabian-strings` merged in.

### S1. The converter: `.ly` to the strings' `Piece`

`tutti.strings.violin.score.Piece` takes `[(bar, [(pitch, beats, stroke, flags), ...]), ...]`.
Nothing yet turns a `.ly` part into one: today `scripts/strings/violin_ensemble.py` reads MIDI or a
builder. Write the converter on `tutti.performance.score.lilypond_movements(...)[part].unfold()`.

| `.ly` | `Piece` |
|---|---|
| notes, ties merged (`unfold` does it) | `(pitch, beats, stroke, flags)`, beats in the piece's unit |
| a slur | one stroke number shared; unslurred notes alternate strokes |
| an untied repeated note (vcI's G3 every 4 bars) | a new stroke (the re-bow) |
| `-.` / `->` | flags `.` / `>` |
| a chord `<g, d>` | pitch `"G2/D3"` (low to high) |
| `\tuplet 5/4` (the turns) | the scaled lengths (`unfold` gives them) |
| dynamics and hairpins | `Piece.dynamics` breakpoints `(bar, beat, velocity)` |
| "con sord." | the mute (violin `body.with_mute`; the cello's `mute_kg=cello.MUTE_KG`) |
| "dolente, molto vibrato" | the sighs' vibrato (S2) |

**Dynamics:**
- A dynamic is a breakpoint at its note.
- `\<` / `\>` interpolate to the next dynamic.
- A `\>` that ends at a rest, or at a tied note's end, goes to the niente velocity at that note's
  end.
- The dynamic-to-velocity map is not established for the violin. The pieces so far used one
  velocity (Telemann 0.4, Winter 0.3: provisional). Make a provisional ladder pppp ... mf and tag
  it. Its bottom, pppp, comes from S2's probe.

### S2. The sighs' expression

A probe first: an invented phrase that isolates the symptom, not the piece. Two or three sighs, vnI
F4-D4 over vnII C4-D4, muted, at the arrangement's tempo (eighth = 144).

1. **"From nothing."** Find the lowest velocity at which our violin still speaks on D4 / F4 (the D
   string, muted). Step a sigh's start velocity down and screen each with the violin's motion
   classifier. Look for Helmholtz motion versus no motion, whistling or a raucous start.
   Schelleng's minimum bow force is the physics. That velocity is pppp. Check the swell's whole
   note too, not only its start: whole notes are judged, not attacks.
2. **The swell.** The hairpins through each note (`player.perform`'s per-sample `dynamic`). Also
   consider `Piece.swell_vel` / `swell_min_s` for the sine swell on long notes (the resolutions in
   bars 7-8, 11-13, 35-36 and 39-43).
3. **"A fair bit of vibrato."**
   - The candidate with a source is Elman's hand (his 1919 *Méditation*, measured in-repo:
     `player.py` "VIBRATO_ARRIVE" comment, docs/strings/VIOLIN_PLAN.md "Elman's vibrato, as a
     hand"). Its half swing is about 34 c once settled, against the CNSM section default of
     15.7 c (`player.VIBRATO_CENTS`). Pass it as `Piece.vibrato` / `perform(vibrato_notes=)`.
   - `vibrato_rules.plan` has the dynamic as a feature. Check what it gives at pp before
     overriding.
   - The vibrato may follow the swell (less at the niente start, most at the peak). That is
     provisional model knowledge: tag it so.
4. **The ear.** Prepare A/B files at -20 LUFS: today's default vibrato versus Elman's, and the
   niente start versus a plain pp start. The user judges "sad". A version heard as better becomes
   the default, and the worse renders are deleted.

### S3. The drone probe (the cello)

Two bars of vcII alone, about 2.5 s of sound. As `scripts/strings/cello_doublestops.py held`
checks pairs, check that:
- both voices of each double stop are in Helmholtz motion on their own strings;
- the sixteenth-note crossing between the string pairs (G-D and D-A, the finger landing and lifting
  every other sixteenth) speaks cleanly at eighth = 144;
- the stopped fifth G3/D4 is in tune (one finger, two strings).

If it doesn't speak, try the fallback figure and ask the user. Measure the cello's real-time
factor here: it is not yet known for this machine.

### S4. The takes (idle machine only)

- **One shared clock.** Use `violin_ensemble.py`'s timing rules on the composite rhythm. A steady
  pulse suits the drone. Ask the user about a final ritardando into bar 43.
- **One take per part per player**, each with its own seed (`rng(seed, name)`). `violin_ensemble.py`
  plays violins only: add a cello take path (`cello.perform_plan` / `cello.simulate`).
- **Time.** The excerpt is about 54 s. The violin runs at about 13-16x real time, so a violin take
  takes about 12-15 min. Time the cello from S3's probe. Estimate the whole run and tell the user
  before starting it.
- **Start solo** (one player per part, four takes). Sections (for example 4 + 4 violins, 2 + 2
  cellos) only add takes; the drone in a section is double stops by every player.

### S5. Mix and listen

Make a dry mix and the plate mix (`violin_ensemble.py mix` writes both) at -20 LUFS. Screen each
take before the user listens.

## Open questions for the user

1. **Cello I's sighs.** They sit under the violins' sighs in the same chord (bars 5-13 and 33-41).
   They keep the printed accents for now. Should they also come in from nothing?
2. **vnII's peak.** It is pp as printed (the cor anglais'). Should it be p, to match vnI?
3. **Section sizes** after the solo version.
4. **The B section** (bars 42-60): the two bassoon voices would go to the cellos. Arrange it next?

## Prompt for the session

```text
Read CLAUDE.md, then docs/orchestration/DANSE_ARABE_STRINGS_HANDOFF.md. We're rendering the Danse
arabe arrangement for two violins and two cellos
(data/scores/tchaikovsky/nutcracker/danse_arabe_vn_vc.ly, branch arabian-strings). Start with S0
(get the arrangement, the score tools and the cello into one tree; ask me if the cello hasn't
merged), then S1 (the .ly -> Piece converter) and S2's probe of the violins' sighs: from nothing,
swell and die, a fair bit of vibrato, sad. Ask me the handoff's open questions before the takes.
The machine must be idle for S3-S4: estimate each run's time first and check with me before
starting anything longer than a few minutes.
```
