% Each wind's two-octave scale at ff, up and down: what its sound power is measured on for the
% room (scripts/rooms/wind_levels.py, tutti/rooms/levels.py), as the strings' in
% level_scales.ly. Sounding pitch. The clarinet: written G3 to G5 on the B-flat clarinet
% (concert F3 to F5), the chalumeau, the throat and the clarion, the break crossed both ways.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the winds' two-octave scales at ff"
  part clarinet clarinet solo
}

clarinet = {
  \time 4/4 \tempo 4 = 120
  f4\ff g4 a4 bes4 | c'4 d'4 e'4 f'4 | g'4 a'4 bes'4 c''4 | d''4 e''4 f''4 e''4 |
  d''4 c''4 bes'4 a'4 | g'4 f'4 e'4 d'4 | c'4 bes4 a4 g4 | f1 |
}
