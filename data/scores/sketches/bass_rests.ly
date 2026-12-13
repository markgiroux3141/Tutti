% The violin's two phrases and a rest, two octaves lower for the double bass (sounding pitch):
% an invented line, not repertoire (scripts/strings/composer_check.py: the same code on each
% bowed string).
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: two phrases and a rest (bass)"
  part kb bass solo
}

kb = {
  \time 4/4 \tempo 4 = 80
  d,4\mf( e,4) fis,4 r4 |
  r4 a,4( g,4) fis,4 |
  e,2 r2 |
}
