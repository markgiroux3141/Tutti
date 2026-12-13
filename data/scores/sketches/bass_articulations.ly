% The articulations the composer lowers, one after another, on the bass: an invented line,
% not repertoire (written for its own strings, in fourths: double stops for the chords). The last bar's notes carry
% shapes of their own: the vibrato's depth and rate, then the bow's place and pressure.
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the bass's articulations"
  part kb bass solo
}

kb = {
  \time 4/4 \tempo 4 = 72
  a,,4\mf-. b,,4-. cis,4-> d,4-- |
  e,4-^ fis,4@{ stroke=spiccato } gis,4@{ stroke=spiccato } a,4 |
  r4 e,4^"pizz." cis,4 a,,4 |
  r4 a,,4^"arco"^"sul pont." b,,4 cis,4^"ord." |
  d,2:32 e,2\trill |
  r4 <a,, fis,>4 <d, a,>2 |
  r4 g4\flageolet a,,2@{ string=E } |
  r4 b,,4\p\<( cis,4 d,4 |
  e,1\f\>) |
  a,,1\p |
  r1 |
  fis,2@{ vib_shape="0.3:0 0.7:1" vib_rate_shape="0:0.8 1:1.2" } b,,2@{ bow_place_shape="0.3:0 1:-1" bow_press_shape="0:0 0.5:-1" } |
}
