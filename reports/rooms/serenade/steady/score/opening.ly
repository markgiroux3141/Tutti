% Tchaikovsky, Serenade for Strings in C major, Op. 48: I. Pezzo in forma di sonatina, the
% introduction's first 15 bars (Andante non troppo), all five parts.
%
% Source: Brandon Amaro's 2024 typeset of the full score (IMSLP #957332, dedicated to the public
% domain), page 4, read 2026-12-14 with the tools in scripts/scores/ (zoomed crops; every head's
% staff step counted by noteheads.py; the harmony checked part against part). Not proofread
% against Jurgenson's first edition. data/scores/README.md has the rest.
%
% Written as printed: divisi as chords, the double bass at written pitch (\transposition c: it
% sounds an octave lower). With one player a part every divisi here is a double stop that
% player can reach (the last bar's chords are three and four strings).
%
% Three readings of the print:
% - The typeset prints the cellos' and basses' bars 8 and 11 in 2/4 under the others' 6/8 (eight
%   sixteenths; a dotted quarter and an eighth). Here they are duplets in 6/8, the same times:
%   the score's own duplets in bars 5 and 13 are printed with a "2".
% - Bar 6's ff is printed under the tied sixteenth: it is on the next note, where the bow starts.
% - Bar 8's cellos have an accent on each sixteenth, the first tied from bar 7: seven accents.
%   The basses have none printed.
% The metronome mark (eighth = 126) is the typeset's.
\tutti {
  format = "tutti-score 1.0"
  title = "Tchaikovsky: Serenade for Strings, Op. 48, I, bars 1-15"
  part vn1 violin solo
  part vn2 violin solo
  part va viola solo
  part vc cello solo
  part cb bass solo
}

vn1 = {
  \clef treble \key c \major \time 6/8 \tempo "Andante non troppo" 8 = 126
  c'''4.\f-> <c'' b''>4.-> |                                          % 1
  <c'' a''>4.-> <c'' g''>8^"sempre marcatissimo" <c'' a''>8 c'''8 |   % 2
  <g' g''>4. ~ <g' g''>4 f''8 |                                       % 3
  <b' e''>4. <c'' e''>8 <b' e''>8 <a' a''>8 |                         % 4
  <c'' g''>4.\< \tuplet 2/3 { <c'' f''>8 <c'' e''>8 } |               % 5
  <d' d''>4. ~ <d' d''>4 ~ <d' d''>16 <c'' e''>16\ff |                % 6
  <c'' e''>4.\sf <c'' e''>4.\sf ~ |                                   % 7
  <c'' e''>8 r8 r8 r4. |                                              % 8
  <e' c''>2.\ff | c''4. c''4. | c''4. b'4. | c''2. |                  % 9-12
  c''4. \tuplet 2/3 { a'8 g'8 } | g'4. g'4. |                         % 13-14
  g'4. <c' g' e'' c'''>8\fff r8 r8 |                                  % 15
}

vn2 = {
  \clef treble \key c \major \time 6/8 \tempo "Andante non troppo" 8 = 126
  <c'' e''>4.\f-> <c'' e''>4.-> |                                     % 1
  <a' f''>4.-> <g g'>8^"sempre marcatissimo" a'8 <c'' g''>8 |         % 2
  <c'' d''>4. <b' d''>4 f'8 |                                         % 3
  <e' d''>4. <c' c''>8 <c' c''>8 <c' c''>8 |                          % 4
  <c' c''>4.\< \tuplet 2/3 { f'8 g'8 } |                              % 5
  <a' c''>4. <g' b'>4 ~ <g' b'>16 <c' g'>16\ff |                      % 6
  <c' g'>4.\sf <c' g'>4.\sf ~ |                                       % 7
  <c' g'>8 r8 r8 r4. |                                                % 8
  g'2.\ff | f'4. e'4. | g'2. | g'4. ~ g'4 f'8 |                       % 9-12
  e'4. \tuplet 2/3 { f'8 c'8 } | c'4. b4. |                           % 13-14
  c'4. <e' c'' g''>8\fff r8 r8 |                                      % 15
}

va = {
  \clef alto \key c \major \time 6/8 \tempo "Andante non troppo" 8 = 126
  <c' e'>4.\f-> <c' e'>4.-> |                                         % 1
  <c' f'>4.-> c'8^"sempre marcatissimo" c'8 <g g'>8 |                 % 2
  <g d'>4. <b d'>4. |                                                 % 3
  <b d'>4. <c' e'>8 <b e'>8 <c' a'>8 |                                % 4
  <g g'>4.\< \tuplet 2/3 { <f c'>8 <g e'>8 } |                        % 5
  <c' d'>4.( <b d'>4) ~ <b d'>16 <g e'>16\ff |                        % 6
  <g e'>4.\sf <g e'>4.\sf ~ |                                         % 7
  <g e'>8 r8 r8 r4. |                                                 % 8
  c'2.\ff | c'4. c'4. | d'2. | c'2. |                                 % 9-12
  c'4. \tuplet 2/3 { c'8 c'8 } | f'4. f'4. |                          % 13-14
  e'4. <c g e' c''>8\fff r8 r8 |                                      % 15
}

vc = {
  \clef bass \key c \major \time 6/8 \tempo "Andante non troppo" 8 = 126
  a4.\f-> g4.-> |                                                     % 1
  <f a>4.-> e8^"sempre marcatissimo" <f a>8 <e c'>8 |                 % 2
  <d c'>4. g4. |                                                      % 3
  gis4. a8 g8 <f a>8 |                                                % 4
  <e c'>4.\< \tuplet 2/3 { <d c'>8 <e c'>8 } |                        % 5
  <f a>4.( g4) ~ g16 c16\ff |                                         % 6
  c4.\sf c4.\sf ~ |                                                   % 7
  \tuplet 2/3 { c16 c16-> d16-> e16-> f16-> g16-> a16-> b16-> } |     % 8
  c'4.\ff b4. | a4. g8 a8 c'8 |                                       % 9-10
  g4. ~ \tuplet 2/3 { g8 f8 } | e4. e8 e8 a8 |                        % 11-12
  g4. \tuplet 2/3 { f8 e8 } | d4. g4 ~ g16 c16 |                      % 13-14
  c4. <c, g, e c'>8\fff r8 r8 |                                       % 15
}

cb = {
  \clef bass \key c \major \time 6/8 \tempo "Andante non troppo" 8 = 126 \transposition c
  a4.\f-> g4.-> |                                                     % 1
  f4.-> e8^"sempre marcatissimo" f8 e8 |                              % 2
  d4. g4. |                                                           % 3
  gis4. a8 g8 f8 |                                                    % 4
  e4.\< \tuplet 2/3 { d8 e8 } |                                       % 5
  f4.( g4) ~ g16 c16\ff |                                             % 6
  c4.\sf c4.\sf ~ |                                                   % 7
  \tuplet 2/3 { c16 c16 d16 e16 f16 g16 a16 b16 } |                   % 8
  c'4.\ff b4. | a4. g8 a8 c'8 |                                       % 9-10
  g4. ~ \tuplet 2/3 { g8 f8 } | e4. e8 e8 a8 |                        % 11-12
  g4. \tuplet 2/3 { f8 e8 } | d4. g4 ~ g16 c16 |                      % 13-14
  c4. c'8\fff r8 r8 |                                                 % 15
}
