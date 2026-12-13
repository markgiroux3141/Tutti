% The articulations the composer lowers, one after another: an invented line, not repertoire.
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the violin's articulations"
  part vn violin solo
}

vn = {
  \time 4/4 \tempo 4 = 72
  d'4\mf-. e'4-. fis'4-> g'4-- |
  a'4-^ b'4@{ stroke=spiccato } cis''4@{ stroke=spiccato } d''4 |
  r4 a'4^"pizz." fis'4 d'4 |
  r4 d'4^"arco"^"sul pont." e'4 fis'4^"ord." |
  g'2:32 a'2\trill |
  r4 <d' b'>4 <g d' b' g''>2 |
  r4 a''4\flageolet d'2@{ string=G } |
  r4 e'4\p\<( fis'4 g'4 |
  a'1\f\>) |
  d'1\p |
}
