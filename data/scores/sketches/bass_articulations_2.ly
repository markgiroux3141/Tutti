% The rest of what the composer lowers, on the bass: bow directions, the wood (struck and
% drawn), the thrown bow, the other plucks, the bow over the fingerboard, an artificial harmonic,
% a harmonic glissando, a fingered tremolo, the mute over a passage, and the level as a curve of
% points. An invented line, not repertoire (written for its own strings, in fourths: double stops for the chords).
% scripts/strings/composer_check.py holds the session's take of it against the Python path.
\tutti {
  format = "tutti-score 1.0"
  title = "Sketch: the bass's articulations, the rest"
  part kb bass solo
}

kb = {
  \time 4/4 \tempo 4 = 72
  a,,4\mf\downbow b,,4\upbow cis,4\upbow d,4\downbow |
  e,4^"col legno" e,4 a,4 r4 |
  a,,2^"col legno tratto" b,,2 |
  r4 e,8^"arco"@{ stroke=ricochet } e,8@{ stroke=ricochet } a,,4@{ stroke=snap } e,4@{ stroke=lh_pizz } |
  d,2^"sul tasto" e,2^"flautando" |
  r4 b2^"ord."@{ harmonic=artificial } r4 |
  g2@{ hgliss="g'" } d,2@{ ftrem="f," } |
  r2 e,4^"con sord." fis,4 |
  gis,2 a,2 |
  r2 a,,2^"senza sord."\p |
}

\edits kb {
  5@0 level=0.3
  5@2 level=0.75
  6@0 level=0.4
}
