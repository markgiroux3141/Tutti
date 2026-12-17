% The harp's single notes at ff, C and G across its range (C1 to G7), one every 2 s: what its
% sound power is measured on for the room (scripts/rooms/harp_levels.py; Weinzierl et al. 2018
% give the harp's loudest ff note and softest pp note, single notes). Sounding pitch.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the harp's single notes at ff"
  part harp harp solo
}

harp = {
  \time 2/4 \tempo 4 = 60
  c,,4\ff r4 | g,,4 r4 | c,4 r4 | g,4 r4 | c4 r4 | g4 r4 | c'4 r4 |
  g'4 r4 | c''4 r4 | g''4 r4 | c'''4 r4 | g'''4 r4 | c''''4 r4 | g''''4 r4 |
}
