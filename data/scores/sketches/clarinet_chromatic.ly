% The clarinet's whole chart, one held note a step, as the Iowa clarinettist's chromatic scales
% (concert D3-A#5): what each note's level is at a written dynamic, against his. Sounding pitch.
% The dynamic is set per run (scripts/woodwind/clarinet_evenness.py replaces \mf).
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the clarinet's chromatic scale, held notes"
  part cl clarinet solo
}

cl = {
  \time 4/4 \tempo 4 = 60
  d2\mf r2 | dis2 r2 | e2 r2 | f2 r2 | fis2 r2 | g2 r2 | gis2 r2 | a2 r2 | ais2 r2 | b2 r2 |
  c'2 r2 | cis'2 r2 | d'2 r2 | dis'2 r2 | e'2 r2 | f'2 r2 | fis'2 r2 | g'2 r2 | gis'2 r2 |
  a'2 r2 | ais'2 r2 | b'2 r2 | c''2 r2 | cis''2 r2 | d''2 r2 | dis''2 r2 | e''2 r2 | f''2 r2 |
  fis''2 r2 | g''2 r2 | gis''2 r2 | a''2 r2 | ais''2 r2 |
}
