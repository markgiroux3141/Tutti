% The rest of what the composer lowers, on the cello: bow directions, the wood (struck and
% drawn), the thrown bow, the other plucks, the bow over the fingerboard, an artificial harmonic,
% a harmonic glissando, a fingered tremolo, the mute over a passage, and the level as a curve of
% points. An invented line, not repertoire (the violin's sketch a twelfth lower; the cello has no snap pizzicato, so that note is plucked).
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the cello's articulations, the rest"
  part vc cello solo
}

vc = {
  \time 4/4 \tempo 4 = 72
  g,4\mf\downbow a,4\upbow b,4\upbow c4\downbow |
  d4^"col legno" d4 g4 r4 |
  g,2^"col legno tratto" a,2 |
  r4 d8^"arco"@{ stroke=ricochet } d8@{ stroke=ricochet } g,4@{ stroke=pizz } d4@{ stroke=lh_pizz } |
  c2^"sul tasto" d2^"flautando" |
  r4 a'2^"ord."@{ harmonic=artificial } r4 |
  a'2@{ hgliss="a''" } g2@{ ftrem="bes" } |
  r2 d4^"con sord." e4 |
  fis2 g2 |
  r2 g,2^"senza sord."\p |
}

\edits vc {
  5@0 level=0.3
  5@2 level=0.75
  6@0 level=0.4
}
