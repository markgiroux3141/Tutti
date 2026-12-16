% The clarinet alone in the room (scripts/rooms/clarinet_room.py, WR5): an invented phrase, not
% repertoire. Sounding pitch (the B-flat clarinet, concert D3-A#5). A slurred line rising across
% the break with a swell and falling back; a staccato run; a loud short note and a bar of silence
% (the room's tail); the chalumeau tongued; a slurred leap down across the break; a soft held
% ending from a breath start on the throat's G4 (written A4), up across the break and down,
% tapered. (The first version began it on concert A4, written B4: the clarion's slow start
% kept it breath for 2.5 s; reports/rooms/clarinet/README.md.)
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the clarinet alone in a room"
  part cl clarinet solo
}

cl = {
  \time 4/4 \tempo 4 = 72
  f'4\p\<( g'4 a'4 bes'4 | c''2\mf d''4 c''4 | bes'2\>( g'4 e'4) | f'2.\p r4 |
  c'8\mf-. d'8-. e'8-. f'8-. g'8-. a'8-. bes'8-. c''8-. | d''4-. r4 r2 |
  f''4\f-> r4 r2 | r1 |
  d4\mf e4 f4 g4 | a4( c'4 f'4 a'4) | c''2( f'2) | r1 |
  g'1\pp@{ tongue=breath }\< | a'2\mp\>( g'2) | f'1\pp@{ release=taper } |
}
