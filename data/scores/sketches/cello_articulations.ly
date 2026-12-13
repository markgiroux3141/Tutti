% The articulations the composer lowers, one after another, on the cello: an invented line,
% not repertoire (the violin's sketch a twelfth lower; the cello has no snap pizzicato, so that note is plucked). The last bar's notes carry
% shapes of their own: the vibrato's depth and rate, then the bow's place and pressure.
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the cello's articulations"
  part vc cello solo
}

vc = {
  \time 4/4 \tempo 4 = 72
  g,4\mf-. a,4-. b,4-> c4-- |
  d4-^ e4@{ stroke=spiccato } fis4@{ stroke=spiccato } g4 |
  r4 d4^"pizz." b,4 g,4 |
  r4 g,4^"arco"^"sul pont." a,4 b,4^"ord." |
  c2:32 d2\trill |
  r4 <g, e>4 <c, g, e c'>2 |
  r4 d'4\flageolet g,2@{ string=C } |
  r4 a,4\p\<( b,4 c4 |
  d1\f\>) |
  g,1\p |
  r1 |
  e2@{ vib_shape="0.3:0 0.7:1" vib_rate_shape="0:0.8 1:1.2" } a,2@{ bow_place_shape="0.3:0 1:-1" bow_press_shape="0:0 0.5:-1" } |
}
