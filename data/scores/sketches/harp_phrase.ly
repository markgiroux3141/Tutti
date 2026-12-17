% The harp in the composer's session (docs/strings/HARP_RUST_PLAN.md HR4): an invented phrase
% with single notes, chords played together and rolled, the three dynamics and an accent, in
% C major (every pedal natural). Sounding pitch.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the harp, a phrase with chords"
  part hp harp solo
}

hp = {
  \time 3/4 \tempo 4 = 92
  c'4\mf e'4 g'4 | c''4 g'4 e'4 | <c e g c'>2.\arpeggio |
  g'8 a'8 b'8 c''8 d''8 e''8 | f''4\f d''4 b'4-> | <g, d g b>2. |
  e''4\p( d''4 c''4 | b'4 a'4 g'4) | <c, g, c e g c'>2.\arpeggio | r2. |
}
