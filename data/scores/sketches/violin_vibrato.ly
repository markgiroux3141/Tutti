% A note's own vibrato shape: an invented phrase of long notes, not repertoire.
% Bar 1 as the player plays it; bar 2 starts still and swells into the vibrato; bar 3 the
% other way, the vibrato dying to a still note; bar 4 still throughout.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the vibrato's shape"
  part vn violin solo
}

vn = {
  \time 4/4 \tempo 4 = 60
  b'1\mf |
  c''1@{ vib_shape="0.3:0 0.7:1" } |
  d''1@{ vib_shape="0.3:1 0.7:0" } |
  b'1@{ vib_shape="0:0" } |
}
