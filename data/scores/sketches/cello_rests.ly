% The violin's two phrases and a rest, an octave lower for the cello: an invented line, not
% repertoire (scripts/strings/composer_check.py: the same code on each bowed string).
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: two phrases and a rest (cello)"
  part vc cello solo
}

vc = {
  \time 4/4 \tempo 4 = 80
  d4\mf( e4) fis4 r4 |
  r4 a4( g4) fis4 |
  e2 r2 |
}
