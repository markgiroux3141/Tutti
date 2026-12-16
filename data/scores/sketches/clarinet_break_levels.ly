% The clarinet's levels across the break (scripts/woodwind/clarinet_vent_ab.py): invented phrases
% that keep returning to concert A4 and A#4 (written B4 and C5, the first notes on the lower
% register vent), where the level dipped 8-13 dB under its neighbours (reports/rooms/clarinet/).
% Sounding pitch. A tongued scale and the same slurred at mf, a staccato run, a melody at p, an
% arpeggio at f.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the clarinet's levels across the break"
  part cl clarinet solo
}

cl = {
  \time 4/4 \tempo 4 = 88
  e'4\mf f'4 g'4 a'4 | bes'4 c''4 d''4 c''4 | bes'4 a'4 g'4 f'4 | e'2 r2 |
  e'4( f'4 g'4 a'4 | bes'4 c''4 d''4 c''4 | bes'4 a'4 g'4 f'4 | e'2) r2 |
  c'8-. d'8-. e'8-. f'8-. g'8-. a'8-. bes'8-. c''8-. | d''8-. c''8-. bes'8-. a'8-. g'8-. f'8-. e'8-. d'8-. | c'2 r2 |
  f'4\p( a'4 c''4 a'4 | bes'2 g'4 a'4 | f'2) r2 |
  f'4\f a'4 c''4 f''4 | c''4 a'4 f'2 | r1 |
}
