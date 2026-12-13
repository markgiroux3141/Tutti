% The violin's two phrases and a rest, a fifth lower for the viola: an invented line, not
% repertoire (scripts/strings/composer_check.py: the same code on each bowed string).
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: two phrases and a rest (viola)"
  part va viola solo
}

va = {
  \time 4/4 \tempo 4 = 80
  g4\mf( a4) b4 r4 |
  r4 d'4( c'4) b4 |
  a2 r2 |
}
