% What a note shapes inside itself beside its vibrato's depth: invented long notes, not
% repertoire. Bar 1 as the player plays it. Bar 2 the vibrato quickening; bar 3 slowing.
% Bar 4 the bow drawn to the bridge, bar 5 to the fingerboard. Bar 6 lightening to flautando,
% bar 7 pressing. Bar 8 a tremolo quickening, bar 9 slowing.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the shapes inside a note"
  part vn violin solo
}

vn = {
  \time 4/4 \tempo 4 = 60
  c''2.\mf r4 |
  c''2.@{ vib_rate_shape="0:0.75 1:1.35" } r4 |
  c''2.@{ vib_rate_shape="0:1.35 1:0.75" } r4 |
  c''2.@{ bow_place_shape="0.2:0 0.9:-1" } r4 |
  c''2.@{ bow_place_shape="0.2:0 0.9:1" } r4 |
  c''2.@{ bow_press_shape="0.2:0 0.9:-1" } r4 |
  c''2.@{ bow_press_shape="0.2:0 0.9:1" } r4 |
  c''2.@{ trem=unmeasured trem_rate_shape="0:0.4 1:1.1" } r4 |
  c''2.@{ trem=unmeasured trem_rate_shape="0:1.1 1:0.4" } r4 |
}
