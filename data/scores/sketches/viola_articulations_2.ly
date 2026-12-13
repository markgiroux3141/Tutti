% The rest of what the composer lowers, on the viola: bow directions, the wood (struck and
% drawn), the thrown bow, the other plucks, the bow over the fingerboard, an artificial harmonic,
% a harmonic glissando, a fingered tremolo, the mute over a passage, and the level as a curve of
% points. An invented line, not repertoire (the violin's sketch a fifth lower).
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the viola's articulations, the rest"
  part va viola solo
}

va = {
  \time 4/4 \tempo 4 = 72
  g4\mf\downbow a4\upbow b4\upbow c'4\downbow |
  d'4^"col legno" d'4 g'4 r4 |
  g2^"col legno tratto" a2 |
  r4 d'8^"arco"@{ stroke=ricochet } d'8@{ stroke=ricochet } g4@{ stroke=snap } d'4@{ stroke=lh_pizz } |
  c'2^"sul tasto" d'2^"flautando" |
  r4 a''2^"ord."@{ harmonic=artificial } r4 |
  a''2@{ hgliss="a'''" } g'2@{ ftrem="bes'" } |
  r2 d'4^"con sord." e'4 |
  fis'2 g'2 |
  r2 g2^"senza sord."\p |
}

\edits va {
  5@0 level=0.3
  5@2 level=0.75
  6@0 level=0.4
}
