% Each bowed string's two-octave scale at ff, up and down: what its sound power is measured
% on for the room (scripts/rooms/strings_levels.py, tutti/rooms/levels.py). Sounding pitch.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: two-octave scales at ff"
  part violin violin solo
  part viola viola solo
  part cello cello solo
  part bass bass solo
}

violin = {
  \time 4/4 \tempo 4 = 120
  g4\ff a4 b4 c'4 | d'4 e'4 fis'4 g'4 | a'4 b'4 c''4 d''4 | e''4 fis''4 g''4 fis''4 |
  e''4 d''4 c''4 b'4 | a'4 g'4 fis'4 e'4 | d'4 c'4 b4 a4 | g1 |
}

viola = {
  \time 4/4 \tempo 4 = 120
  c4\ff d4 e4 f4 | g4 a4 b4 c'4 | d'4 e'4 f'4 g'4 | a'4 b'4 c''4 b'4 |
  a'4 g'4 f'4 e'4 | d'4 c'4 b4 a4 | g4 f4 e4 d4 | c1 |
}

cello = {
  \time 4/4 \tempo 4 = 120
  c,4\ff d,4 e,4 f,4 | g,4 a,4 b,4 c4 | d4 e4 f4 g4 | a4 b4 c'4 b4 |
  a4 g4 f4 e4 | d4 c4 b,4 a,4 | g,4 f,4 e,4 d,4 | c,1 |
}

bass = {
  \time 4/4 \tempo 4 = 120
  e,,4\ff fis,,4 gis,,4 a,,4 | b,,4 cis,4 dis,4 e,4 | fis,4 gis,4 a,4 b,4 | cis4 dis4 e4 dis4 |
  cis4 b,4 a,4 gis,4 | fis,4 e,4 dis,4 cis,4 | b,,4 a,,4 gis,,4 fis,,4 | e,,1 |
}
