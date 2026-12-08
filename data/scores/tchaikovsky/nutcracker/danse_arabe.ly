% Tchaikovsky, The Nutcracker, Op. 71, Act II No. 12b "Le café" (Danse arabe), Commodo, 102 bars.
%
% Transcribed 2026-12-08 from the first edition's full score: Moscow, P. Jurgenson, n.d. [1892],
% plate 17668, pp. 331-336 (IMSLP #03570, this folder's
% Nutcracker_Op.71_No.12_Divertissement_Jurgenson1892.pdf, PDF pages 10-15), with the tools in
% scripts/scores/ (docs/orchestration/SCORE_DIGITIZING.md): pages rendered at 400 dpi, staves and
% bars found by staff_layout.py, noteheads placed by noteheads.py, rhythms, accidentals and marks
% read from the crops, checked by ly_check.py and by ear (ly_audio.py).
%
% A LilyPond subset that tutti.performance.score reads: one variable per part, absolute pitches,
% every part written as printed (transposing parts carry \transposition, so the reader gives
% sounding pitch), key signatures' flats written into the pitches (G minor: bes, ees), a bar
% check | at every barline. Rehearsal letters as printed: A bar 22, B 42, C 61, D 78.
% Part names: fl ob ca cl bcl fg tamb vn va vc cb (ly_check.py's ranges and ly_audio.py's
% timbres go by these prefixes).
%
% Reading notes (what the eye or the tools were unsure of) are marked "% ?" where they occur.

% Bars 76-77: a falling sigh handed down the winds, every voice from a chord of G, C, A to
% G minor (sounding: Fl G6-D6, C6-Bb5, A5-G5; Ob G5-D5, A4-G4; CA C5-Bb4; Cl G4-D4, C4-Bb3;
% B.Cl A3-G3). Ledger-line heads that high were counted by eye: noteheads.py reads them a step low.

flI = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*39 |                                                         % 30-68
  R4.*7 |                                                          % 69-75
  g'''8\mp( d''') r8 | R4.*7 |                                     % 76-83
  R4.*19 |                                                         % 84-102
}

flII = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*39 |                                                         % 30-68
  R4.*7 |                                                          % 69-75
  c'''8\mp( bes'') r8 | R4.*7 |                                    % 76-83
  R4.*19 |                                                         % 84-102
}

flIII = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*39 |                                                         % 30-68
  R4.*7 |                                                          % 69-75
  a''8\mp( g'') r8 | R4.*7 |                                       % 76-83
  g''8\p( d'') r8 | R4.*18 |                                      % 84-102
}

obI = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*39 |                                                         % 30-68
  g''4.\mf^"solo" ~ | g''4.\< ~ |                                  % 69-70
  g''4 fis''32\!\f( g'' fis'' d'') | f''4. ~ |                     % 71-72 % ? a dot after 71's G
  f''4 ees''32( f'' ees'' bes') | d''4.\> ~ | d''8\!\p r8 r8 |     % 73-75
  r8 r8 g''8\mp( | d''8) r8 r8 | R4.*6 |                           % 76-83
  a'8\p( g') r8 | R4.*18 |                                        % 84-102
}

obII = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*39 |                                                         % 30-68
  R4.*7 |                                                          % 69-75
  r8 r8 a'8\mp( | g'8) r8 r8 | R4.*6 |                             % 76-83
  R4.*19 |                                                         % 84-102
}

ca = {
  \clef treble \key d \minor \time 3/8 \tempo "Commodo" 8 = 144 \transposition f
  R4.*4 |
  g'4->\pp( a'8) | g'4->( a'8) |
  g'4->( a'8) | R4. | g'4->( a'8) | g'4->( a'8) |
  g'4->( a'8) | R4.*3 |
  R4.*15 |
  R4.*3 | g'4->\pp( a'8) | g'4->( a'8) | g'4->( a'8) | R4. |      % 30-36
  g'4->( a'8) | g'4->( a'8) | g'4->( a'8) | R4.*21 |               % 37-60
  g'4->\pp( a'8) | g'4->( a'8) | g'4->( a'8) | R4. |               % 61-64 (C)
  g'4->( a'8) | g'4->( a'8) | g'4->( a'8) | R4. |                  % 65-68
  R4.*7 |                                                          % 69-75
  r8 r8 g''8\mp( | f''8) r8 r8 |                                   % 76-77
  d''4.\mf^"solo"\< ~ | d''4 cis''32\!\f( d'' cis'' a') |          % 78-79 (D): Ob I's solo, an octave down
  c''4. ~ | c''4 bes'32( c'' bes' f') | a'4.\> ~ | a'8\!\p r8 r8 |  % 80-83
  g''8\p( f'') r8 | R4.*18 |                                      % 84-102
}

clI = {
  \clef treble \key a \minor \time 3/8 \tempo "Commodo" 8 = 144 \transposition bes
  R4.*4 |
  g'4->\p( e'8) | g'4->( e'8) |
  g'8->( \tuplet 5/4 { f'32 g' f' g' f' } e'8 ~ | e'4.) | g'4->( e'8) | g'4->( e'8) |
  g'8( \tuplet 5/4 { f'32 g' f' g' f' } e'8 ~ | e'4. ~ | e'4.) |
  e'4.\p ~ | e'4. ~ | e'4. ~ | e'4. ~ | e'4. ~ | e'4.\< ~ | e'4.\> ~ | e'4. ~ |
  e'4.\!\p ~ | e'4. ~ | e'4. ~ | e'4. ~ | e'4. ~ | e'4. ~ | e'4. ~ | e'4. ~ |
  e'4. ~ | e'4. ~ | e'4. ~ | e'8 r8 r8 | R4.*27 |                  % 30-60
  g'4\p( e'8) | g'4->( e'8) |                                      % 61-62 (C)
  g'8->( \tuplet 5/4 { f'32 g' f' g' f' } e'8 ~ | e'4.) |
  g'4->( e'8) | g'4->( e'8) |
  g'8->( \tuplet 5/4 { f'32 g' f' g' f' } e'8 ~ | e'4. ~ |         % 67-68
  e'4.)\> | R4.*6 | R4. |                                          % 69-76
  r8 a'8\!\mp( e'8) | R4.*6 |                                      % 77-83
  r8 r8 a'8\p( | e'8) r8 r8 |                                     % 84-85
  g4->\p\<( e8\! | g8\>( \tuplet 5/4 { f32 g f g f } e8\!) | R4.*2 |  % 86-89
  g4->\<( e8\! | g8\>( \tuplet 5/4 { f32 g f g f } e8\!) | R4.*2 |  % 90-93
  g8->\pp( \tuplet 5/4 { f32 g f g f } e8) | R4. |               % 94-95
  g8->( \tuplet 5/4 { f32 g f g f } e8) | R4.*6 |                  % 96-102
}

clII = {
  \clef treble \key a \minor \time 3/8 \tempo "Commodo" 8 = 144 \transposition bes
  R4.*4 |
  b4->\p( c'8) | b4->( c'8) |
  b4->( c'8 ~ | c'4.) | b4->( c'8) | b4->( c'8) |
  b4->( c'8 ~ | c'4. ~ | c'4.) |
  c'4\p( b8 | a4.) ~ | a4. ~ | a4. ~ | a4. ~ | a4. ~ | a4.\< ~ | a4.\> ~ |
  a4.\!\p ~ | a4. ~ | a4. ~ | a4. ~ | a4. ~ | a4. ~ | a4. ~ | a4. ~ |
  a4. ~ | a4. ~ | a4. ~ | a8 r8 r8 | R4.*27 |                      % 30-60
  b4->\p( c'8) | b4->( c'8) | b4->( c'8 ~ | c'4.) |                % 61-64 (C)
  b4->( c'8) | b4->( c'8) | b4( c'8 ~ | c'4. ~ |                   % 65-68
  c'4.)\> | R4.*6 | R4. |                                          % 69-76
  r8 d'8\!\mp( c'8) | R4.*6 |                                      % 77-83
  r8 r8 d'8\p ~ | d'8 r8 r8 | R4.*17 |                           % 84-102 % ? D-D: the eye and the tool disagree (C-D)
}

bcl = {
  \clef treble \key a \minor \time 3/8 \tempo "Commodo" 8 = 144 \transposition bes,
  R4.*29 |
  R4.*39 |                                                         % 30-68
  R4.*8 |                                                          % 69-76
  r8 b'8\mp( a'8) | R4.*6 |                                        % 77-83
  r8 r8 b'8\p( | a'8) d'( c') | R4.*17 |                         % 84-102
}

fgI = {
  \clef bass \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*3 | \clef tenor                                              % 30-32
  f'4->\p( d'8) | f'4->( d'8) |                                    % 33-34
  f'8->( \tuplet 5/4 { ees'32 f' ees' f' ees' } d'8 ~ | d'4.) |    % 35-36
  f'4->( d'8) | f'4->( d'8) |                                      % 37-38
  f'8->( \tuplet 5/4 { ees'32 f' ees' f' ees' } d'8 ~ | d'4. ~ | d'4.) |
  d'4\p\<( c'8 | b4.)\!_"cresc." ~ | b4. ~ |                        % 42-44 (B)
  b8 c'4 ~ | c'8\mf b( c') | des'8-- c'4-> ~ | c'8_"dim." des'( c') |  % 45-48
  g'4.\> | bes4\!\p( a8) | g4.\< ~ | g4.\! |                       % 49-52
  a8--\mf bes4 ~ | bes8_"dim." a( bes) |                           % 53-54
  cis'8-- c'4 ~ | c'8 cis'( c') |                                  % 55-56
  d'4.\p ~ | d'4.\> ~ | d'4.\!\pp ~ | d'4. | \clef bass            % 57-60
  R4.*8 |                                                          % 61-68
  R4.*15 |                                                         % 69-83
  R4. | r8 g8\p( d8) | R4.*2 |                                    % 84-87
  \clef tenor ais'4->\p( b'8 ~ | b'4.) | R4.*2 |                   % 88-91: A#-B, G major
  ais'4->\p( b'8 ~ | b'4.) | R4. | b'4.\pp | R4. |                % 92-96
  b'4.\pp ~ | b'4._"morendo" ~ | b'4. ~ | b'4. ~ | b'4. ~ | b'8\ppppp r8 r8 |  % 97-102
}

fgII = {
  \clef bass \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*29 |
  R4.*3 |                                                          % 30-32
  a4->\p( bes8) | a4->( bes8) | a4->( bes8 ~ | bes4.) |            % 33-36
  a4->( bes8) | a4->( bes8) | a4( bes8 ~ | bes4. ~ | bes4.) |      % 37-41
  bes4\p( a8 | g4.) ~ | g4. ~ |                                     % 42-44 (B)
  g8 a4 ~ | a8\mf g( a) | b8-- g'4-> ~ | g'8_"dim." b( g') |       % 45-48
  ees'4.\> | d'4\!\p( cis'8) | bes4.\< ~ | bes4.\! |               % 49-52
  fis8--\mf g4 ~ | g8_"dim." fis( g) |                             % 53-54
  a8-- \clef tenor ees'4 ~ | ees'8 a( ees') |                      % 55-56
  d'4.\p ~ | d'4.\> ~ | d'4.\!\pp ~ | d'4. | \clef bass            % 57-60
  R4.*8 |                                                          % 61-68
  R4.*15 |                                                         % 69-83
  R4. | r8 a,8\p( g,8) | R4.*2 |                                  % 84-87
  \clef tenor ais4->\p( b8 ~ | b4.) | R4.*2 |                     % 88-91
  ais4->\p( b8 ~ | b4.) | R4. | b4.\pp | R4. |                    % 92-96
  b4.\pp ~ | b4._"morendo" ~ | b4. ~ | b4. ~ | b4. ~ | b8\ppppp r8 r8 |  % 97-102
}

tamb = {
  \clef percussion \time 3/8 \tempo "Commodo" 8 = 144
  R4.*13 |
  R4.*6 |
  r8^"Mit dem Daumen" c''32\pp c'' c'' c'' c''8 | r8 c''32 c'' c'' c'' c''8 |
  R4.*8 |
  R4. | r8 c''32\pp c'' c'' c'' c''8 | r8 c''32 c'' c'' c'' c''8 |  % 30-32
  R4.*7 | r8 c''32\pp c'' c'' c'' c''8 | r8 c''32 c'' c'' c'' c''8 |  % 33-41
  R4.*17 | r8 c''32\pp c'' c'' c'' c''8 | r8 c''32 c'' c'' c'' c''8 |  % 42-60
  R4.*3 | r8 c''32\pp c'' c'' c'' c''8 |                           % 61-64 (C)
  R4.*3 | r8 c''32\pp c'' c'' c'' c''8 |                           % 65-68
  R4.*15 |                                                         % 69-83
  R4.*5 | c''8\pp c''32 c'' c'' c'' c''8 | R4.*3 |                % 84-92
  c''8\pp c''32 c'' c'' c'' c''8 | R4. |                           % 93-94
  c''8\pp c''32 c'' c'' c'' c''8 | R4. |                           % 95-96
  c''8\pp c''32 c'' c'' c'' c''8 | r8 c''32\pp c'' c'' c'' c''8 |  % 97-98
  r8\> \tuplet 3/2 { c''16 c'' c'' } r8\! |                        % 99 % ? the figure's number
  c''8 r8 c''8 | r8 c''8\pppp r8 | R4. |                          % 100-102
}

vnI = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*6 |
  R4.*6 | R4.^"con sord." | bes'4\p^"molto espress."( c''8 |
  d''8) d''4( | d''8. c''16 d''8 | c''8) bes'4->_"più f" | c''4( d''8 |
  bes'8( \tuplet 5/4 { a'32 bes' a' bes' a' } g'8 ~ | g'4. ~ | g'8)\p r8 r8 |
  bes'4\pp( c''8 | d''8) d''4_"cresc."( | d''8. c''16 d''8 | c''8) bes'4-> |
  c''4\mp\<( d''8 | ees''8\!) \tuplet 5/4 { ees''32( f'' ees'' f'' ees'' } d''8 |
  d''8) c''16( d'') c''-. bes'-. | c''8\>( bes'4 ~ |
  bes'8 a'32 bes' a' bes' \tuplet 5/4 { a'32 bes' a' bes' a' } |  % 30
  g'4.\!\p ~ | g'8) r8 r8 | R4.*9 |                                 % 31-41
  d''4\pp\<( ees''8 | f''8)\! f''4->_"poco cresc." | f''8.( g''16 aes''8) |  % 42-44 (B)
  \tuplet 5/4 { g''32\mf( aes'' g'' aes'' g'' } fis''4 ~ | fis''8) g''( fis'') |  % 45-46
  \tuplet 5/4 { f''32( g'' f'' g'' f'' } e''4 ~ | e''8)_"dim." f''( ees'') |  % 47-48
  d''4.\> | bes'4\!\p( cis''8 | d''8) d''4->_"poco cresc." | d''8.( ees''16 f''8) |  % 49-52
  \tuplet 5/4 { ees''32\mf( f'' ees'' f'' ees'' } d''4 ~ | d''8)_"dim." ees''( d'') |  % 53-54
  \tuplet 5/4 { cis''32( d'' cis'' d'' cis'' } c''4 ~ | c''8) cis''( c'') |  % 55-56
  b'4.\p ~ | b'4\> b'16( bes'16) ~ | bes'4.\!\pp ~ | bes'4. |    % 57-60 % ? 58's 16ths
  R4.*8 |                                                          % 61-68
  R4. | bes4\p( c'8 | d'8) d'4-> | d'8.\mf( c'16 d'8 |             % 69-72: the theme, an octave down
  c'8) bes4\p | c'4( d'8 | bes8\mf( \tuplet 5/4 { a32 bes a bes a } g8 ~ |  % 73-75
  g4.\> ~ | g4.) |                                                 % 76-77
  bes4\!\pp( c'8 | d'8) d'4-> | d'8.( c'16 d'8 |                   % 78-80 (D)
  c'8) bes4->\pp | c'4\<( d'8\> | bes8\!\mp( \tuplet 5/4 { a32 bes a bes a } g8 ~ |  % 81-83
  g4.\> ~ | g4.)\! | R4.*2 |                                      % 84-87
  g'4.\p ~ | g'4. | R4.*2 | g'4.\p ~ | g'4. | R4. | g'4.\pp | R4. |  % 88-96
  g'4.\pp ~ | g'4._"morendo" ~ | g'4. ~ | g'4. ~ | g'4. ~ | g'8\ppppp r8 r8 |  % 97-102
}

vnII = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*6 |
  R4.*6 | R4.^"con sord." | g'4\p^"molto espress."( a'8 |
  bes'8) bes'4( | bes'8. a'16 bes'8 | a'8) g'4->_"più f" | a'4( bes'8 |
  g'8( \tuplet 5/4 { fis'32 g' fis' g' fis' } g'8 ~ | g'8) r8 r8 | R4. |
  g'4\pp( a'8 | bes'8) bes'4_"cresc."( | bes'8. a'16 bes'8 | a'8) g'4-> |
  a'4\mp\<( bes'8 | c''8\!) \tuplet 5/4 { c''32( d'' c'' d'' c'' } bes'8 |
  bes'8) a'16( bes') a'-. g'-. | a'8\>( g'4 ~ |
  g'8 fis'32 g' fis' g' \tuplet 5/4 { fis'32 g' fis' g' fis' } |  % 30
  g'8)\!\p r8 r8 | R4.*10 |                                        % 31-41
  bes'4\pp\<( c''8 | d''8)\! d''4->_"poco cresc." | d''8.( ees''16 f''8) |  % 42-44 (B)
  \tuplet 5/4 { d''32\mf( ees'' d'' ees'' d'' } d''4 ~ | d''8) ees''( d'') |  % 45-46
  \tuplet 5/4 { des''32( ees'' des'' ees'' des'' } c''4 ~ | c''8)_"dim." des''( c'') |  % 47-48
  bes'4.\> | g'4\!\p( a'8 | bes'8) bes'4->_"poco cresc." | bes'8.( c''16 d''8) |  % 49-52
  \tuplet 5/4 { c''32\mf( d'' c'' d'' c'' } bes'4 ~ | bes'8)_"dim." c''( bes') |  % 53-54
  \tuplet 5/4 { a'32( bes' a' bes' a' } aes'4 ~ | aes'8) a'( aes') |  % 55-56
  g'4.\p ~ | g'4.\> ~ | g'4.\!\pp ~ | g'4. |                       % 57-60
  r16 <g d'>16-.\pp( <g d'>8.-. <g d'>16-.) |                      % 61 (C)
  \repeat unfold 7 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | }    % 62-68
  \repeat unfold 15 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | }   % 69-83
  \repeat unfold 2 { r16 <g d'>16-.( <g d'>8.-. <g d'>16-.) | } R4.*2 |  % 84-87
  d'4.\p ~ | d'4. | R4.*2 | d'4.\p ~ | d'4. | R4. | d'4.\pp | R4. |  % 88-96
  d'4.\pp ~ | d'4._"morendo" ~ | d'4. ~ | d'4. ~ | d'4. ~ | d'8\ppppp r8 r8 |  % 97-102
}

va = {
  \clef alto \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  d16\p_"con sord."( d') d'-. d-. d( d') |
  \repeat unfold 59 { d16( d') d'-. d-. d( d') | }                % 2-60
  R4.*8 |                                                          % 61-68
  R4. | g4\p( a8 | bes8) bes4-> | bes8.\mf( a16 bes8 |             % 69-72: the theme a third under Vn I
  a8) g4\p | a4( bes8 | g8\mf( \tuplet 5/4 { fis32 g fis g fis } g8 ~ |  % 73-75
  g4.\> ~ | g4.) |                                                 % 76-77
  g4\!\pp( a8 | bes8) bes4-> | bes8.( a16 bes8 |                   % 78-80 (D)
  a8) g4->\pp | a4\<( bes8\> | g8\!\mp( \tuplet 5/4 { fis32 g fis g fis } g8 ~ |  % 81-83
  g4.\> ~ | g4.)\! |                                              % 84-85
  d16-.\pp d-. d-. d-. d-. d-. | c16-. c-. c-. c-. d-. d-. |      % 86-87: D pedal, C neighbour
  \repeat unfold 3 { d16-. d-. d-. d-. d-. d-. | }                 % 88-90
  c16-. c-. c-. c-. d-. d-. |                                       % 91
  \repeat unfold 2 { d16-. d-. d-. d-. d-. d-. | }                 % 92-93
  c16-. c-. c-. c-. d-. d-. | d16-. d-. d-. d-. d-. d-. |          % 94-95
  c16-. c-. c-. c-. d-. d-. |                                       % 96
  d16-. d-. d-. d-. d-. d-. | d16-._"morendo" d-. d-. d-. d-. d-. |  % 97-98
  \repeat unfold 3 { d16-. d-. d-. d-. d-. d-. | }                 % 99-101 % ? 99-101 all D
  d8\ppppp r8 r8 |                                                 % 102
}

vc = {
  \clef bass \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  g,16\p_"con sord."( g) g-. g,-. g,( g) |
  \repeat unfold 59 { g,16( g) g-. g,-. g,( g) | }                % 2-60
  \clef tenor <d a>8.-.\pp( <d a>16-. <d a>8-.) |                  % 61 (C)
  \repeat unfold 7 { <d a>8.-.( <d a>16-. <d a>8-.) | }            % 62-68
  \clef bass                                                       % 69: bass clef, the open fifth G-D
  \repeat unfold 15 { <g, d>8.-.( <g, d>16-. <g, d>8-.) | }        % 69-83
  \repeat unfold 2 { <g, d>8.-.( <g, d>16-. <g, d>8-.) | }         % 84-85
  g,16-.\pp g-. g-. g,-. g,-. g-. |                                % 86: the opening figure, detached
  \repeat unfold 15 { g,16-. g-. g-. g,-. g,-. g-. | }             % 87-101 (morendo at 98)
  g,8\ppppp r8 r8 |                                                % 102
}

cb = {
  \clef bass \key g \minor \time 3/8 \tempo "Commodo" 8 = 144 \transposition c
  R4.*29 |
  R4.*31 |                                                         % 30-60
  <g, d>4.\pp^"div. con sord." ~ | <g, d>4. ~ | <g, d>4. ~ | <g, d>4. ~ |  % 61-64 (C)
  <g, d>4. ~ | <g, d>4. ~ | <g, d>4. ~ | <g, d>4. ~ |             % 65-68
  \repeat unfold 15 { <g, d>4. ~ | }                               % 69-83, tied on into 84
  <g, d>4. ~ | <g, d>4. ~ | <g, d>4. |                             % 84-86 (pp printed at 86)
  <g, c>4 <g, d>8 |                                                 % 87: the low G is held through
  <g, d>4. ~ | <g, d>4. ~ | <g, d>4. | <g, c>4 <g, d>8 |            % 88-91
  <g, d>4. ~ | <g, d>4. | <g, c>4 <g, d>8 | <g, d>4. | <g, c>4 <g, d>8 |  % 92-96
  <g, d>4. ~ | <g, d>4._"morendo" ~ | <g, d>4. ~ | <g, d>4. ~ | <g, d>4. ~ |  % 97-101
  <g, d>8\ppppp r8 r8 |                                            % 102 (a fermata over the last barline)
}
