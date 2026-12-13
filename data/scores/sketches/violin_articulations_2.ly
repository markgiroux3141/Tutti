% The rest of what the composer lowers: bow directions, the wood (struck and drawn), the thrown
% bow, the other plucks, the bow over the fingerboard, an artificial harmonic, a harmonic
% glissando, a fingered tremolo, the mute over a passage, and the level as a curve of points.
% An invented line, not repertoire. scripts/strings/composer_check.py holds the session's take
% of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the violin's articulations, the rest"
  part vn violin solo
}

vn = {
  \time 4/4 \tempo 4 = 72
  d'4\mf\downbow e'4\upbow fis'4\upbow g'4\downbow |
  a'4^"col legno" a'4 d''4 r4 |
  d'2^"col legno tratto" e'2 |
  r4 a'8^"arco"@{ stroke=ricochet } a'8@{ stroke=ricochet } d'4@{ stroke=snap } a'4@{ stroke=lh_pizz } |
  g'2^"sul tasto" a'2^"flautando" |
  r4 e'''2^"ord."@{ harmonic=artificial } r4 |
  e'''2@{ hgliss="e''''" } d''2@{ ftrem="f''" } |
  r2 a'4^"con sord." b'4 |
  cis''2 d''2 |
  r2 d'2^"senza sord."\p |
}

\edits vn {
  5@0 level=0.3
  5@2 level=0.75
  6@0 level=0.4
}
