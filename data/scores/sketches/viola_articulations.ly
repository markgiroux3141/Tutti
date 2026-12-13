% The articulations the composer lowers, one after another, on the viola: an invented line,
% not repertoire (the violin's sketch a fifth lower). The last bar's notes carry
% shapes of their own: the vibrato's depth and rate, then the bow's place and pressure.
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the viola's articulations"
  part va viola solo
}

va = {
  \time 4/4 \tempo 4 = 72
  g4\mf-. a4-. b4-> c'4-- |
  d'4-^ e'4@{ stroke=spiccato } fis'4@{ stroke=spiccato } g'4 |
  r4 d'4^"pizz." b4 g4 |
  r4 g4^"arco"^"sul pont." a4 b4^"ord." |
  c'2:32 d'2\trill |
  r4 <g e'>4 <c g e' c''>2 |
  r4 d''4\flageolet g2@{ string=C } |
  r4 a4\p\<( b4 c'4 |
  d'1\f\>) |
  g1\p |
  r1 |
  e'2@{ vib_shape="0.3:0 0.7:1" vib_rate_shape="0:0.8 1:1.2" } a2@{ bow_place_shape="0.3:0 1:-1" bow_press_shape="0:0 0.5:-1" } |
}
