% A clarinet with the string quartet in a room (scripts/rooms/clarinet_room.py, WR5): the quartet
% sketch (quartet_room.ly, its strings' notes unchanged) with the clarinet added: an invented
% piece, not repertoire. Sounding pitch. Each player alone in turn with the same phrase (the
% clarinet's crosses the break), a chorale with the clarinet's descant over it (the blend), two
% short chords with a bar of silence after each (the room's tail), the strings' plucked notes
% walking across the players and back (the image), a soft last chord.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: a clarinet quintet in a room"
  part vn1 violin solo
  part vn2 violin solo
  part va viola solo
  part vc cello solo
  part cl clarinet solo
}

vn1 = {
  \time 4/4 \tempo 4 = 72
  a'4\mf( b'4) cis''4( d''4) | e''2( d''4) r4 |
  r1 | r1 |
  r1 | r1 |
  r1 | r1 |
  r1 | r1 |
  fis''2\mp( e''2) | d''2( b'2) | cis''2( d''2) | b'2( cis''2) | d''2\<( e''2) | e''2\f\>( d''2)\mp |
  fis''4\f-> r4 r2 | r1 |
  e''4-> r4 r2 | r1 |
  r2 r4 d''4^"pizz." | d''4 r4 r2 |
  fis''1^"arco"\p |
}

vn2 = {
  \time 4/4 \tempo 4 = 72
  r1 | r1 |
  d'4\mf( e'4) fis'4( g'4) | a'2( g'4) r4 |
  r1 | r1 |
  r1 | r1 |
  r1 | r1 |
  a'2\mp a'2 | fis'2( g'2) | e'2( fis'2) | g'2( e'2) | fis'2\<( g'2) | g'2\f\>( fis'2)\mp |
  a'4\f-> r4 r2 | r1 |
  cis''4-> r4 r2 | r1 |
  r2 fis'4^"pizz." r4 | r4 a'4 r2 |
  a'1^"arco"\p |
}

va = {
  \time 4/4 \tempo 4 = 72
  r1 | r1 |
  r1 | r1 |
  g4\mf( a4) b4( c'4) | d'2( c'4) r4 |
  r1 | r1 |
  r1 | r1 |
  d'2\mp( cis'2) | b2( d'2) | a2 a2 | b2( a2) | b2\< b2 | cis'2\f\>( a2)\mp |
  d'4\f-> r4 r2 | r1 |
  a4-> r4 r2 | r1 |
  r4 a4^"pizz." r2 | r2 d'4 r4 |
  d'1^"arco"\p |
}

vc = {
  \time 4/4 \tempo 4 = 72
  r1 | r1 |
  r1 | r1 |
  r1 | r1 |
  d4\mf( e4) fis4( g4) | a2( g4) r4 |
  r1 | r1 |
  d2\mp( a,2) | b,2( g,2) | a,2( d2) | g,2( a,2) | b,2\<( e2) | a,2\f\>( d2)\mp |
  d4\f-> r4 r2 | r1 |
  a,4-> r4 r2 | r1 |
  d4^"pizz." r4 r2 | r2 r4 d4 |
  d1^"arco"\p |
}

cl = {
  \time 4/4 \tempo 4 = 72
  r1 | r1 |
  r1 | r1 |
  r1 | r1 |
  r1 | r1 |
  e'4\mf( fis'4) g'4( a'4) | b'2( a'4) r4 |
  d''2\mp( cis''2) | b'2( d''2) | e''2( fis''2) | g''2( e''2) | fis''2\<( g''2) | a''2\f\>( fis''2)\mp |
  d''4\f-> r4 r2 | r1 |
  a'4-> r4 r2 | r1 |
  r1 | r1 |
  d''1\p@{ release=taper } |
}
