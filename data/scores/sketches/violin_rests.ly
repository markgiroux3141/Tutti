% Two short phrases with a rest between them: an invented line, not repertoire. The composer
% renders it as two pieces (the rest is longer than the cut's 0.5 s); the check holds the
% joined take against one take of the whole line (scripts/strings/composer_check.py).
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: two phrases and a rest"
  part vn violin solo
}

vn = {
  \time 4/4 \tempo 4 = 80
  d'4\mf( e'4) fis'4 r4 |
  r4 a'4( g'4) fis'4 |
  e'2 r2 |
}
