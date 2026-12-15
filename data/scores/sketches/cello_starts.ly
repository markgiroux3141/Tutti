% Notes from rest on the cello's two low strings, each 0.9 s with 0.3 s of rest: an invented
% line, not repertoire. It isolates the starts a rehearsal cleans up (`tutti rehearse`;
% scripts/strings/bow_listen.py START_PHRASES "long_mf"; docs/strings/BOWING_RANGE_PLAN.md
% "The rehearsal").
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: starts from rest (cello)"
  part vc cello solo
}

vc = {
  \time 4/4 \tempo 4 = 100
  c,4.\mf r8 e,4. r8 |
  g,4. r8 a,4. r8 |
  d,4. r8 f,4. r8 |
  b,4. r8 c4. r8 |
}
