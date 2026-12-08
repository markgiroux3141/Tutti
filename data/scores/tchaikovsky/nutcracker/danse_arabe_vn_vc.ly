% Tchaikovsky, The Nutcracker, Op. 71, No. 12b "Le café" (Danse arabe): bars 1-41 arranged for two
% violins and two cellos (2026-12-08), with a two-bar ending of the arranger's (42-43).
%
% Every note is the orchestra's, from this folder's transcription of the first edition
% (danse_arabe.ly, Jurgenson 1892): only who plays it changes, and sounding pitch is kept (the
% clarinets and the cor anglais transposed to concert pitch). Bars 1-41 are the drone alone (1-4),
% the winds' sighs (5-13), the muted violins' theme in thirds (14-32) and the sighs again on the
% bassoons (33-41); the B section (42-60) is not arranged.
%
% Who plays what (design: arranged):
% - vcII, the drone. The violas' octave D3-D4 and the cellos' octave G2-G3 rock in parallel
%   (va d16( d') d'-. d-. d( d'), vc g,16( g) g-. g,-. g,( g)), so together they are one moving
%   fifth: G2/D3 (the open G and D strings) and G3/D4 (the D and A strings, one finger flat across
%   them, first position) in the cellos' bowing. One cello plays both parts as double stops.
%   Fallback if the rocking fifths don't speak cleanly: Tchaikovsky's own double-stopped figure
%   for the cellos at bars 69-85, the open fifth alone: <g, d>8.-.( <g, d>16-. <g, d>8-.).
% - vnI: the top voice of the sighs (Cl I, 5-13; Bn I, 33-41: F4-D4 with the Eb-F turn, on the
%   D string) and violin I's theme (14-32).
% - vnII: the middle voice of the sighs (cor anglais, C4-D4) and violin II's theme a third under.
% - vcI: the bottom voice of the sighs (Cl II, 5-13; Bn II, 33-41: A3-Bb3), and Cl II's held G3
%   under the theme (15-32), re-bowed every four bars (a cello can't hold 22 s in one bow; the
%   clarinet held it unbroken). Cl I's held D4 (12-32) is left out: the drone sounds D4 every
%   other sixteenth.
% Left out: the tambourine (bars 20-21, 31-32, 40-41).
% Ending (42-43, design: arranged): the drone dies away and stops with the sighs' last chord,
% G minor (vcII G2/D3, vcI Bb3, vnI D4), as the piece's own close (bar 102: G, ppppp).
%
% The violins' sighs (the user, 2026-12-08): "very gently, almost from nothing, swell and
% diminish, with a fair bit of vibrato; kind of sad". So each sigh starts at pppp (niente's stand-in),
% swells (\<) to the printed level on its resolution (violin I p, as the clarinet; violin II pp, as the
% cor anglais: the orchestra's balance) and dies away (\>). A \> with no dynamic after it before a rest
% or the next sigh's pppp dies to nothing by the note's end. The winds' accents (->) are dropped:
% they contradict "from nothing". "dolente, molto vibrato" asks the player for the vibrato
% (docs/orchestration/DANSE_ARABE_STRINGS_HANDOFF.md). Cello I's sighs keep the printed accents for
% now (the user asked this of the violins; the handoff asks whether cello I should follow).
%
% All four con sordino from bar 1. The violins need their mutes before the sighs because violin I
% plays straight from bar 13's sigh into bar 14's theme (in the orchestra the violins mute in
% bar 13's rest).
%
% The same LilyPond subset as danse_arabe.ly (tutti.performance.score; scripts/scores/ly_check.py
% and ly_audio.py read it): absolute pitches, the key's flats written into the pitches, a bar
% check at every barline.

vnI = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.^"con sord." | R4.*3 |                                       % 1-4
  f'4\pppp\<^"dolente, molto vibrato"( d'8\p\>) | f'4\pppp\<( d'8\p\>) |  % 5-6: Cl I
  f'8\pppp\<( \tuplet 5/4 { ees'32 f' ees' f' ees' } d'8\p\> ~ | d'4.) |   % 7-8
  f'4\pppp\<( d'8\p\>) | f'4\pppp\<( d'8\p\>) |                            % 9-10
  f'8\pppp\<( \tuplet 5/4 { ees'32 f' ees' f' ees' } d'8\p\> ~ | d'4. ~ | d'4.) |  % 11-13
  bes'4\p^"molto espress."( c''8 |                                 % 14: violin I's theme
  d''8) d''4( | d''8. c''16 d''8 | c''8) bes'4->_"più f" | c''4( d''8 |
  bes'8( \tuplet 5/4 { a'32 bes' a' bes' a' } g'8 ~ | g'4. ~ | g'8)\p r8 r8 |
  bes'4\pp( c''8 | d''8) d''4_"cresc."( | d''8. c''16 d''8 | c''8) bes'4-> |
  c''4\mp\<( d''8 | ees''8\!) \tuplet 5/4 { ees''32( f'' ees'' f'' ees'' } d''8 |
  d''8) c''16( d'') c''-. bes'-. | c''8\>( bes'4 ~ |
  bes'8 a'32 bes' a' bes' \tuplet 5/4 { a'32 bes' a' bes' a' } |  % 30
  g'4.\!\p ~ | g'8) r8 r8 |                                        % 31-32
  f'4\pppp\<^"dolente, molto vibrato"( d'8\p\>) | f'4\pppp\<( d'8\p\>) |  % 33-34: Bn I
  f'8\pppp\<( \tuplet 5/4 { ees'32 f' ees' f' ees' } d'8\p\> ~ | d'4.) |   % 35-36
  f'4\pppp\<( d'8\p\>) | f'4\pppp\<( d'8\p\>) |                            % 37-38
  f'8\pppp\<( \tuplet 5/4 { ees'32 f' ees' f' ees' } d'8\p\> ~ | d'4. ~ |  % 39-40
  d'4. ~ | d'4. ~ | d'8)\ppppp r8 r8 |                                     % 41-43
}

vnII = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.^"con sord." | R4.*3 |                                       % 1-4
  c'4\pppp\<^"dolente, molto vibrato"( d'8\pp\>) |                 % 5: cor anglais
  c'4\pppp\<( d'8\pp\>) | c'4\pppp\<( d'8\pp\>) | R4. |            % 6-8
  c'4\pppp\<( d'8\pp\>) | c'4\pppp\<( d'8\pp\>) |                  % 9-10
  c'4\pppp\<( d'8\pp\>) | R4.*2 |                                  % 11-13
  g'4\p^"molto espress."( a'8 |                                    % 14: violin II's theme
  bes'8) bes'4( | bes'8. a'16 bes'8 | a'8) g'4->_"più f" | a'4( bes'8 |
  g'8( \tuplet 5/4 { fis'32 g' fis' g' fis' } g'8 ~ | g'8) r8 r8 | R4. |
  g'4\pp( a'8 | bes'8) bes'4_"cresc."( | bes'8. a'16 bes'8 | a'8) g'4-> |
  a'4\mp\<( bes'8 | c''8\!) \tuplet 5/4 { c''32( d'' c'' d'' c'' } bes'8 |
  bes'8) a'16( bes') a'-. g'-. | a'8\>( g'4 ~ |
  g'8 fis'32 g' fis' g' \tuplet 5/4 { fis'32 g' fis' g' fis' } |  % 30
  g'8)\!\p r8 r8 | R4. |                                           % 31-32
  c'4\pppp\<^"dolente, molto vibrato"( d'8\pp\>) |                 % 33: cor anglais
  c'4\pppp\<( d'8\pp\>) | c'4\pppp\<( d'8\pp\>) | R4. |            % 34-36
  c'4\pppp\<( d'8\pp\>) | c'4\pppp\<( d'8\pp\>) |                  % 37-38
  c'4\pppp\<( d'8\pp\>) |                                          % 39
  R4.*4 |                                                          % 40-43
}

vcI = {
  \clef bass \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.^"con sord." | R4.*3 |                                       % 1-4
  a4->\p( bes8) | a4->( bes8) | a4->( bes8 ~ | bes4.) |            % 5-8: Cl II
  a4->( bes8) | a4->( bes8) | a4->( bes8 ~ | bes4. ~ | bes4.) |    % 9-13
  bes4\p( a8 | g4.) ~ | g4. ~ | g4. ~ | g4. |                     % 14-18: Cl II's held G3
  g4. ~ | g4.\< ~ | g4.\> ~ | g4.\!\p |                            % 19-22 (a new bow every 4 bars)
  g4. ~ | g4. ~ | g4. ~ | g4. |                                    % 23-26
  g4. ~ | g4. ~ | g4. ~ | g4. |                                    % 27-30
  g4. ~ | g4. |                                                    % 31-32
  a4->\p( bes8) | a4->( bes8) | a4->( bes8 ~ | bes4.) |            % 33-36: Bn II
  a4->( bes8) | a4->( bes8) | a4( bes8 ~ | bes4. ~ |               % 37-40
  bes4. ~ | bes4.\> ~ | bes8)\!\ppppp r8 r8 |                      % 41-43
}

vcII = {
  \clef bass \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  <g, d>16\p_"con sord."( <g d'>) <g d'>-. <g, d>-. <g, d>( <g d'>) |   % 1: va + vc as one
  \repeat unfold 40 { <g, d>16( <g d'>) <g d'>-. <g, d>-. <g, d>( <g d'>) | }  % 2-41
  <g, d>16\>_"morendo"( <g d'>) <g d'>-. <g, d>-. <g, d>( <g d'>) |   % 42
  <g, d>8\!\ppppp r8 r8 |                                          % 43
}
