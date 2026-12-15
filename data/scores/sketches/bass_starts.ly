% Notes from rest on the double bass's two low strings (sounding pitch), each 1 s with a
% third of a second of rest: an invented line, not repertoire. It isolates the starts a
% rehearsal cleans up (`tutti rehearse`; scripts/strings/bow_listen.py START_PHRASES
% "long_mf"; docs/strings/BOWING_RANGE_PLAN.md "The rehearsal").
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: starts from rest (bass)"
  part kb bass solo
}

kb = {
  \time 4/4 \tempo 4 = 90
  e,,4.\mf r8 g,,4. r8 |
  a,,4. r8 b,,4. r8 |
  f,,4. r8 c,4. r8 |
  d,4. r8 e,4. r8 |
}
