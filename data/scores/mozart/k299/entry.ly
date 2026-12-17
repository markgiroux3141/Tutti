% Mozart, Concerto for Flute and Harp in C, K. 299, I. Allegro, the harp's
% entry: bars 58-63 and the downbeat of 64, both hands as one part (each onset's
% notes a chord, held to the next). From the Mutopia Project's edition (Breitkopf &
% Haertel's complete works, public domain) by its MIDI
% (scripts/strings/harp_mozart_k299.py); written by
% scripts/scores/mozart_k299_entry.py. Tempo 120 and mf: provisional (that script's).
\tutti {
  format = "tutti-score 1.0"
  title = "K. 299, I, the harp's entry (bars 58-64)"
  part hp harp solo
}

hp = {
  \time 4/4 \tempo 4 = 120
  <c' c''>8\mf <g' d''>16 e''16 <e' f''>16 g''16 <g' a''>16 b''16 <c' c'''>16 b''16 <g' c'''>16 b''16 <e' c'''>16 b''16 <g' a''>16 g''16 |
  <c' c'''>16 c''16 <a' d''>16 e''16 <f' f''>16 g''16 <a' a''>16 b''16 <c' c'''>16 b''16 <a' c'''>16 b''32. d'''64 <f' c'''>8 <a' b''>16 a''16 |
  <c' g''>16 c''16 <g' d''>16 e''16 <e' f''>16 g''16 <g' a''>16 b''16 <c' c'''>16 d'''16 <g' e'''>16 d'''16 <e' c'''>16 b''16 <g' a''>16 g''16 |
  <g g''>8 e'16 f''16 <c' e''>8 e'8 g16 c''16 <c' e''>16 g''32. g''64 <g f''>8 <b e''>16 d''16 |
  <c' c''>16 e''16 g''16 c'''16 <c c' c''>16 c'''16 <b, b b'>16 b''16 <a, a a'>16 c''16 e''16 a''16 <a, a a'>16 a''16 <g, g g'>16 g''16 |
  <f, f f'>16 a'16 c''16 f''16 <f, f f'>16 f''16 <e, e f'>16 e''16 <d, d d'>16 d''16 <c c'>16 c''16 <b, b>16 b'16 <a, a>16 a'16 |
  <g, g>4 |
}
