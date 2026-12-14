# Handoff: the bowed strings heard from every side (after DM0-DM4, DM6, the Rust port)

Written 2026-12-14. The first session built DM0-DM2 for the violin. The second built:

- DM3 (takes keep their directions);
- DM4 (four violins);
- the viola, the cello and the bass (DM6);
- the Rust port.

Read first:

- docs/strings/VIOLIN_DIRECTIVITY_PLAN.md "Status";
- reports/strings/violin/directivity/README.md (the violin: the fit, the checks, DM3, DM4);
- reports/strings/directivity/README.md (the other three and the Rust port).

## Where it stands

- On main since 2026-12-14 (branch `directivity`, its worktree removed). The listening WAVs
  kept in main's folder: per instrument 01 top, 02 front, 07 back, 08 walk, 09 / 10 the pair
  (`<instrument>/directivity/listen/`), and DM4's `violin/directivity/section/`; the rest
  (the other directions, the DM4 takes, the DM3 helper's demos) re-render from their scripts.
- The user's ear: "directional pair sounds good" (DM2, the violin); DM4's section and the three
  instruments' sets (reports/strings/<viola|cello|bass>/directivity/listen/), 2026-12-14: "pretty
  good, I think even subtle difference will be useful to give the instruments a unique sound when
  put in a room". **Their call: nothing becomes a default until the room engine arrives.**
- Built this session:
  - `tutti/strings/directivity_kinds.py`: each instrument's modes, body builder, output stage,
    mute, hold and length;
  - `directivity.py` generalized (`law(instrument)`, `build=`, `load_take`, `take_channels`);
  - the take writer saves `bridge_n` per layer (`violin_meditation.py`);
  - `violin_ensemble.py --unit --bars --tag`;
  - `scripts/strings/violin_directivity_section.py`;
  - `scripts/strings/strings_directivity.py` and `scripts/strings/strings_directivity_listen.py`;
  - `config/strings/{viola,cello,bass}/directivity.json`;
  - Rust: `modal::BodySpec::leans`, `body::Channels`, `Outputs::channels`, `Take::directions`;
  - `spec.simulate / play / model(directions=)`;
  - the frozen specs re-frozen with the leans;
  - 19 tests in `tests/strings/test_violin_directivity.py`.

## The room arrived (2026-12-14, the branch `room`; docs/rooms/ROOM_PLAN.md)

The user, then: "it's now time to default our strings directivity to on"; and the same day,
after the first recording: **on for a room's render, off while composing** ("switched on
during the room render ... While you're actually composing in the app, I think directivity
should be off just to save compute"; the instruments' directions to be set in the app's room
window when there is one). So: `tutti_strings::take::play` gives the sound toward the top
alone and `play_toward(.., directions)` the channels with it; the session's
`render::render(.., directions)` is false from the composer app and true from `tutti render
--channels WXYZ.wav` (48 kHz, Pa at 1 m). The sound toward the top is the same to the bit
either way (`tutti-session`'s tests), so a piece keeps one cache key and a piece composed
without its channels is played once more, with them, when a room asks. A room seats an instrument with `tutti.rooms.scene.seated(channels,
facing(azimuth, kind.hold()))`: the channels are a first-order source, an omni and a dipole
along each of the room's axes. The Python route's `directions=False` is unchanged (it would
move every stored Python reference: the user's call, ROOM_PLAN.md "Open calls"). Step 2
below is done for the Rust route (the composer app composes without the channels); steps 3-4
are the room's now.

## What to do next (the user's calls)

1. **Wait for the room engine** (the user, 2026-12-14). The ear passed the sets; the defaults
   below are made when the room arrives.
2. **Make it a default with the room.** The candidates:
   - takes save their channels (the take writer, or `directions=True` on the Rust route);
   - the composer app asks for them (`take::play`);
   - the instruments' own `simulate` passes `directions` through.

   The mono sound stays the reference direction, so no render or fit changes.
3. **Second order**, judged with the room on a section (the user, 2026-12-14): if the section
   sounds too smooth or too alike in the treble. First order swings about half as far as a real
   instrument, partial to partial (every instrument's screen). Nine channels; it needs the full
   measured patterns (TU Berlin's spherical data or Weinreich's), not only D.
4. **The room** (DM5, with the room engine's port, ORCHESTRA_REPO_PLAN.md OS3-OS4): the four
   channels are a first-order source. A direction is W + u . (X, Y, Z), with u in the
   instrument's frame (`directivity_kinds.Kind.hold` turns a room direction into it).
5. Gaps, sourced or provisional, in reports/strings/directivity/README.md "Gaps":
   - the bodies' lengths;
   - the bass's hold;
   - D short where beta is at its bound;
   - TU Berlin's D includes its player;
   - Meyer 1972 not fetched (a walled source goes to the user).

## Gotchas met

- In a worktree, pytest must run from the worktree (`cd` first), or it imports main's `tutti`.
- A Rust edit needs `uv sync --extra digitize` before Python sees it. Never edit
  `crates/` while a Rust batch runs (StaleBuild).
- Adding a key to the instrument spec (`spec._build`) makes the frozen specs stale: re-freeze
  with `python -m tutti.strings.spec --freeze violin viola cello bass`. The kernel tables are
  reused while their keys hold, so it takes about a minute.
- The viola's output stage (`CANCEL_HZ`) goes on every channel. Forget it and its reference
  direction misses its sound by 17 %.
- TU Berlin's documented cello and bass holds are not square (159 deg, 138 deg). The bass's own
  data contradicts its stated hold (`strings_directivity.py holds`).
- The bass's D at 250 Hz (4.3) is past a first-order source's sqrt 7 limit on the rms ratio, and
  the fit clamps it. Its low modes stay all-round, so its whole level hardly changes with
  direction.
- Wavs are git-ignored. Each listening set re-renders in 0.5-2.5 min from its cached take.
