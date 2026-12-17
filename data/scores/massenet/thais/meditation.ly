% Massenet, Thaïs, the Méditation (Andante religioso), bars 1-21: the solo violin, the harp and
% the strings, one player a part (the score's winds left out).
%
% Source: Gianni Fazzi's typeset of the original orchestration (IMSLP #97008, CC BY 3.0;
% cache/scores/sources/massenet_thais/), read 2026-12-16 with scripts/scores/finale_glyphs.py
% (the PDF's Maestro glyphs, each head's staff step and accidental) and the page images by eye.
% Not proofread against Heugel's first edition.
%
% Readings and choices:
% - The solo violin's slurs are Marsick's arrangement for violin and piano (as transcribed in
%   scripts/strings/violin_meditation.py, its strokes); the bowings printed in the orchestral
%   score (down-bow at bars 3 and 10, up-bow at 10) and its marks ("A string" at bar 11, "G
%   string" at bar 17, espress. at 18, the tenutos) are Fazzi's. "A string" is held over bars
%   11-12, "G string" over 17-21 (the notes after them in reach of that string).
% - Bar 10's violin note is F natural (Fazzi prints E#: the same string and pitch).
% - "più f" at bar 14 is written mf (a step past the hairpin from bar 13), f at bar 15.
% - The harp is one part, both hands: each eighth's notes a chord (the strings ring; the
%   printed pedal marks are not written: the session plans the harp's pedals).
% - Divisi in the violas and cellos are double stops for one player where one can play them.
%   At bars 15 and 21 both of the violas' notes lie under the G string (one string for two
%   notes), so the one viola plays D#3 at bar 15 (the leading tone into E) and F#3 at bar 21
%   (the chord's only third). The double bass at written pitch (\transposition c: it sounds an octave lower).
% - The rall. of bars 10 and 20 is in meditation.edits.ly (`rall=`), the printed tempi here.
\tutti {
  format = "tutti-score 1.0"
  title = "Massenet: Thaïs, Méditation, bars 1-21"
  part sv violin solo
  part hp harp solo
  part vn1 violin solo
  part vn2 violin solo
  part va viola solo
  part vc cello solo
  part cb bass solo
}

sv = {
  \clef treble \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  R1 | R1 |                                                                  % 1-2
  fis''2 \downbow \p ~ ( fis''8 d''8 ) \tuplet 3/2 { a'8 ( d''8 fis''8 ) } |  % 3
  b''2 cis'''4 ( d'''4 ) |                                                   % 4
  d''4. ( e''8 ) \tuplet 5/4 { fis''16 ( g''16 fis''16 e''16 fis''16 } a''8 a'8 ) |  % 5
  b'2. cis''8 ( d''8 ) |                                                     % 6
  fis''8 e''8 ( g''2 -- ) dis''8 -- \< ( e''8 -- ) |                         % 7
  fis''8 -- g''8 -- a''8 -- b''8 -- b''4 -- ( b'4 \! ) |                     % 8
  cis''2 \p d''4 e''16 ( d''16 cis''16 d''16 ) |                             % 9
  e''2 \downbow \< f''2 \upbow \f |                                          % 10
  \tempo "A tempo" 4 = 58
  @span{ string=A } {
    fis''2 \p ~ ( fis''8 d''8 ) \tuplet 3/2 { a'8 ( d''8 fis''8 ) } |        % 11
    b''2 cis'''4 ( d'''4 ) |                                                 % 12
  }
  fis''2 ~ ( fis''8. d''16 ) a'16 \< ( d''16 fis''16 a''16 ) |               % 13
  c'''2 \mf d'''4 -- ( e'''4 -- ) |                                          % 14
  fis'''2 \f ~ ( fis'''8 dis'''8 ) \tuplet 3/2 { b''8 ( fis''8 dis''8 ) } |  % 15
  \tuplet 3/2 { a''4 g''8 ( } \tuplet 3/2 { e''8 b'8 g'8 ) }
    \tuplet 3/2 { fis''4 e''8 ( } \tuplet 3/2 { b'8 g'8 e'8 ) } |           % 16
  @span{ string=G } {
    \tuplet 3/2 { d''4 \p a'8 ( } \tuplet 3/2 { fis'8 d'8 a8 ) } b4 \< ( cis'8 d'8 ) |  % 17
    e'2 \f ^"espress." fis'4 -- ( g'4 -- ) |                                 % 18
    e'4 -- ( fis'4 -- ) b4 -- ( e'4 -- ) |                                   % 19
    d'2 -- \> cis'2 -- |                                                     % 20
    \tempo 4 = 54
    d'1 -- \p |                                                              % 21
  }
}

hp = {
  \clef treble \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  d,8 \p <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |  % 1
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |     % 2
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |     % 3
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |     % 4
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |     % 5
  g,8 <d b>8 <g d'>8 <b g'>8 <d' b'>8 <g' d''>8 <b' g''>8 b''8 |             % 6
  e,8 <b, g>8 <e b>8 <g e'>8 <b fis'>8 <e' g'>8 <g' b'>8 e''8 |              % 7
  e,8 <b, g>8 <e b>8 <g e'>8 <b g'>8 <e' b'>8 <g' e''>8 g''8 |               % 8
  a,8 <g e'>8 <e g'>8 b'8 <b, d'>8 <g g'>8 <d d''>8 r8 |                     % 9
  cis8 \< <a g'>8 <g b'>8 e''8 <des f'>8 \f <bes bes'>8 <f f''>8 r8 |        % 10
  \tempo "A tempo" 4 = 58
  d,8 \p <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |  % 11
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |     % 12
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 fis''8 |     % 13
  e,8 \< <g, e>8 <c g>8 <e c'>8 <g e'>8 <c' g'>8 <e' c''>8 e''8 |            % 14
  b,,8 \f <b, fis>8 <dis b>8 <fis dis'>8 <b fis'>8 <dis' b'>8 <fis' dis''>8 fis''8 |  % 15
  e,8 \> <b, g>8 <e b>8 <g e'>8 <b g'>8 <e' b'>8 <g' e''>8 g''8 |            % 16
  a,,8 \p <a, fis>8 a8 d'8 a,,8 <a, d>8 g8 b8 |                              % 17
  a,,8 <a, b>8 <e g>8 <a, b>8 g8 <e b>8 <a, e'>8 <e b>8 |                    % 18
  a,8 <e g>8 b8 g8 a,8 <e g>8 e'8 cis'8 |                                    % 19
  a,,8 <a, g>8 b8 g8 a,8 <e b>8 a8 g8 |                                      % 20
  \tempo 4 = 54
  d,8 <a, fis>8 <d a>8 <fis d'>8 <a fis'>8 <d' a'>8 <fis' d''>8 a'8 |        % 21
}

vn1 = {
  \clef treble \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  fis'1 \pppp \upbow ~ | fis'1 ~ | fis'1 ~ | fis'1 ~ | fis'1 |               % 1-5
  g'1 | g'1 ~ | g'1 |                                                        % 6-8
  g'1 ~ | g'2 \< f'2 \f |                                                    % 9-10
  \tempo "A tempo" 4 = 58
  fis'1 \pppp ~ | fis'1 ~ | fis'1 |                                          % 11-13
  e'1 \< | <dis' fis'>1 \f | e'1 \> |                                        % 14-16
  d'2 \ppp b2 | b1 ~ | b1 ~ | b2 g2 \upbow \> |                              % 17-20
  \tempo 4 = 54
  d'1 \pppp \downbow |                                                       % 21
}

vn2 = {
  \clef treble \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  d'1 \pppp \upbow ~ | d'1 ~ | d'1 ~ | d'1 ~ | d'1 |                         % 1-5
  d'1 | e'1 ~ | e'1 |                                                        % 6-8
  cis'2 ( d'2 ) | e'2 \< des'2 \f |                                          % 9-10
  \tempo "A tempo" 4 = 58
  d'1 \pppp ~ | d'1 ~ | d'1 |                                                % 11-13
  c'1 \< | b1 \f | b1 \> |                                                   % 14-16
  a2 \ppp b2 | g1 ~ | g1 ~ | g2 g2 \> |                                      % 17-20
  \tempo 4 = 54
  a1 \pppp \downbow |                                                        % 21
}

va = {
  \clef alto \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  <fis a>1 \pppp \upbow ~ | <fis a>1 ~ | <fis a>1 ~ | <fis a>1 ~ | <fis a>1 |  % 1-5
  <g b>1 | <g b>1 ~ | <g b>1 |                                               % 6-8
  <e g>2 <d g>2 | <g a>2 \< <f bes>2 \f |                                    % 9-10
  \tempo "A tempo" 4 = 58
  <fis a>1 \pppp ~ | <fis a>1 ~ | <fis a>1 |                                 % 11-13
  <e g>1 \< | dis1 \f | <e g>1 \> |                                          % 14-16
  <d g>2 \ppp <d g>2 | e1 ~ | e1 ~ | e2 e2 \> |                              % 17-20
  \tempo 4 = 54
  fis1 \pppp \downbow |                                                       % 21
}

vc = {
  \clef bass \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  <d, a,>1 \pppp \upbow ~ | <d, a,>1 ~ | <d, a,>1 ~ | <d, a,>1 ~ | <d, a,>1 |  % 1-5
  <g, d>1 | <e, b,>1 ~ | <e, b,>1 |                                          % 6-8
  a,2 b,2 | cis2 \< des2 \f |                                                % 9-10
  \tempo "A tempo" 4 = 58
  d1 \pppp ~ | d1 | <d, d>1 |                                                % 11-13
  <e, c>1 \< | <fis, b,>1 \f | <e, b,>1 \> |                                 % 14-16
  a,1 \ppp | a,1 ~ | a,1 ~ | a,2 a,2 \> |                                    % 17-20
  \tempo 4 = 54
  <d, a,>1 \pppp \downbow |                                                  % 21
}

cb = {
  \clef bass \key d \major \time 4/4 \tempo "Andante religioso" 4 = 58
  \transposition c
  d1 \pppp \upbow ~ | d1 ~ | d1 ~ | d1 ~ | d1 |                              % 1-5
  g,1 | e,1 ~ | e,1 |                                                        % 6-8
  a,2 b,2 | cis2 \< des2 \f |                                                % 9-10
  \tempo "A tempo" 4 = 58
  d1 \pppp ~ | d1 ~ | d1 |                                                   % 11-13
  e1 \< | b,1 \f | e1 \> |                                                   % 14-16
  a,1 \ppp | a,1 ~ | a,1 ~ | a,1 \> |                                        % 17-20
  \tempo 4 = 54
  d1 \pppp \downbow |                                                        % 21
}
