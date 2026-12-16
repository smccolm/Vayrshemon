\version "2.25.12"
#(set-global-staff-size 16.6)
\paper {
  #(set-paper-size "letter")
  top-margin = 14\mm
  bottom-margin = 14\mm
  left-margin = 13\mm
  right-margin = 13\mm
  indent = 19\mm
  short-indent = 12\mm
  ragged-last-bottom = ##f
  
  system-system-spacing.basic-distance = #14
  system-system-spacing.stretchability = #9
  score-system-spacing.basic-distance = #14
  markup-system-spacing.padding = #3
  print-page-number = ##t
  print-first-page-number = ##t
  oddHeaderMarkup = \markup \unless \on-first-page \fill-line {
     \small \bold "PALILA  FĀWE     /     TAKE II" \small \italic "Vocal score" }
  evenHeaderMarkup = \oddHeaderMarkup
  oddFooterMarkup = \markup \fill-line {
     \small "SONG ENGINE     /     PALILA  FĀWE     II"
     \small \bold \fromproperty #'page:page-number-string }
  evenFooterMarkup = \oddFooterMarkup
}
\header {
  title = \markup \fontsize #2.5 "Palila fāwe"
  subtitle = "TAKE  II     ·     VOCAL SCORE"
  subsubtitle = "Vayrshemon   /   4:33.48   /   155 bars"
  composer = "Naraphim  ·  Suno"
  poet = "Transcribed from the recording"
  tagline = ##f
}
\score {
<<
\new ChordNames \chordmode { \set chordChanges = ##t f2:5 f2:5 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 ees2 ees2 f2:5 f2:5 f2:5 f2 f2 f2 f2 f2 f2 f2 bes2 bes2 bes2 ees2 ees2 ees2 bes2 ees2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 bes2 g2:m ees2 ees2 bes2 bes2 f2 f2 ees2 bes2 bes2 bes2 f2:5 f2 f2 f2 f2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 ees2 ees2 f2 f2 f2 c2:m bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 g2:m ees2 bes2 f2 g2:m ees2 bes2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 g2:m g2:m bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 f2 f2 f2 f2 bes2 bes2 ees2 ees2 f2 f2 f2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 ees2 ees2 f2 f2 f2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 g2:m g2:m ees2 ees2 bes2 bes2 bes2 bes2 g2:m g2:m ees2 ees2 bes2 bes2 bes2 bes2 f2 f2 f2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 bes2 bes2 ees2 f2 bes2 bes2 ees2 f2 bes2 bes2 ees2 f2 f2 f2 f2 f2 f2 f2 f2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 ees2 ees2 f2 f2 f2 f2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 ees2 ees2 f2 f2 f2 f2 f2 f2 f2 f2 ees2 ees2 ees2 ees2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 bes2 ees2 ees2 bes2 bes2 ees2 ees2 ees2 ees2 }
\new StaffGroup <<
\new Staff \with { instrumentName = "Lead" shortInstrumentName = "Ld." } \absolute {
\clef "treble"
\key bes \major
  \time 4/4 \mark \markup \box \pad-markup #0.45 \small \bold "A   Opening" \tempo 4 = 124 R1 |
  \tempo 4 = 134 R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. r8 r16 bes'16~\mf |
  \mark \markup \box \pad-markup #0.45 \small \bold "B   The first call" bes'2.~ bes'8 bes'8 |
  c''8\ff d''8~ d''16 c''8. d''16 ees''8.~ ees''4 |
  d''8 ees''4 d''8 c''8 d''8 d''8 c''8 |
  bes'8 d''8 d''8 c''8 bes'16 c''16 d''8 d''16 c''16 bes'8 |
  bes'16 c''16 bes'8 d''16 c''16 bes'8 bes'16 c''16 d''8 d''16 c''16 bes'8 |
  R1 |
  R1 |
  R1 |
  \tempo 4 = 135 R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "C   Under the net" f'8 f'8 f'8 f'8 f'16 f'16 f'4~ f'16 r16 |
  g'8 f'8 g'8 g'8 g'8 bes'8 bes'4 |
  bes'4 a'8 g'8 c''16 bes'16 f'8 f'8 ees'8 |
  d'4~ d'16 r16 r8 r2 |
  c'16 d'8. d'4 d'8 ees'8 f'8 g'8 |
  g'4. f'8 bes'2 |
  bes'8 c''4 a'8 a'4 f'4~ |
  f'4.~ f'16 r16 r2 |
  c'16 d'16 d'8 f'4 f'8 f'8 f'8 f'16 r16 |
  g'8 g'8 g'16 g'16 g'8 g'8 g'16 g'16 g'8 g'16 r16 |
  f'4 f'4 bes'2 |
  g'16 ees'8. g'8 bes'8~ bes'16 g'8. g'16 bes'8. |
  bes'8\f f'8 f'8 f'8 f'8 bes'8 bes'8 d''8 |
  c''2~ c''8 c''8 bes'8 c''8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "D   Two eyes" ees''8 ees''8 d''8 c''8 bes'4 bes'8 c''16 c''16~ |
  c''16 ees''8.~ ees''8 d''8 c''8 bes'8 bes'8. r16 |
  bes'8 c''4 d''8 ees''2~ |
  ees''8 ees''4. d''8 ees''8~ ees''16 d''16 c''8 |
  bes'8 c''8 bes'8 c''8 bes'8 c''8 bes'8 c''8 |
  bes'16 bes'16 bes'16 bes'16 bes'8 f'8 bes'8 bes'8 bes'4 |
  \mark \markup \box \pad-markup #0.45 \small \bold "E   Give her a sister" bes'16 bes'16 bes'16 r16 bes'4 bes'8 r8 f'4 |
  ees'8 g'8 g'8 f'8 f'4 r4 |
  bes'16 bes'16 bes'16 r16 bes'8 bes'8 r4 ees'16 f'8. |
  ees'8 g'8 g'8 f'8 f'8 bes'8 bes'4 |
  bes'4 bes'4 bes'8 bes'16 bes'16~ bes'8 bes'16 bes'16~ |
  bes'16 bes'16 c''8 c''16 c''16 bes'8~ bes'16 d''8. c''8 bes'8 |
  bes'16 c''8.~ c''2~ c''16 c''16 c''16 c''16 |
  ees''8 ees'8~ ees'16 r16 c'8 c'8 bes8 bes'4 |
  bes'16 bes'16 bes'16 r16 bes'8. bes'16~ bes'16 r16 r4. |
  R1 |
  bes'16 bes'16 bes'8 bes'8 bes'8 r2 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. r8 r16 c'16 |
  \mark \markup \box \pad-markup #0.45 \small \bold "F   The chart ends" d'8\ff f'8 f'8 f'8 f'8 f'8 f'8 ees'8 |
  f'16 g'8. g'8 g'8 g'8 g'8 g'8 g'8 |
  f'8 f'8 f'8 bes'8~ bes'8 f'16 f'16 f'8 f'8 |
  ees'16 ees'8. ees'8 d'8 d'4 d'16 c'16 bes'8 |
  bes8 bes'8 bes'8 bes'8 bes'4 bes'8 bes'8 |
  bes'8 bes'8 bes'4 bes'8. bes'16~ bes'8 bes'8 |
  \tempo 4 = 136 bes'4 bes'4~ bes'8 bes'16 bes'16 bes'8 bes'8 |
  bes'8 c''8 ees''8 d''8~ d''8 c''8 c''8 bes'8 |
  bes'4. c''8 c''4 c''16 c''16 bes'8 |
  c''8 ees''4 d''8 d''8 c''8 d''8 ees'8 |
  f'8 ees'8 ees'8 d''8 c''8 bes'8 c''8 g'8 |
  bes'1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "G   I see both" bes'8 c''4~ c''16 bes'16~ bes'8 c''16 d''16 ees''4 |
  ees''8. ees''16~ ees''8 d''8~ d''16 ees''8. d''8 d''16 ees''16 |
  d''16 c''16 bes'4. c''8. c''16~ c''8 bes'8 |
  c''8 d''8 c''8 c''16 bes'16 c''8 d''8 c''8 bes'8 |
  c''8\f ees''8 c''16 d''16 ees''8 c''16 d''16 ees''8~ ees''16 d''16 ees''16 ees''16 |
  bes'8 bes'8 bes'8 bes'8 bes'8 bes'8 bes'8 bes'8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "H   The returning call" bes'16 bes'16 bes'8 bes'4 bes'8 f'4. |
  g'4 g'8 f'8 f'4~ f'16 r16 r8 |
  bes'16 bes'16 bes'8 bes'8 bes'8~ bes'16 r16 f'4. |
  \tempo 4 = 137 g'4 g'8 f'8 f'4 bes'4 |
  bes'4 bes'4 bes'8 bes'8 bes'16 bes'16 bes'16 bes'16 |
  bes'8 c''8 d''16 c''16 bes'8 bes'8 d''8 c''16 c''16 bes'8 |
  bes'8 c''4.~ c''4~ c''16 c''8 c''16 |
  ees''8 ees''8 d''8 d''8 bes'8 bes'8 bes'8 bes'8 |
  R1 |
  R1 |
  R1 |
  R1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "I   The islands turn" g'8 g'8 g'16 r16 g'8~ g'4 f'8. r16 |
  g'8 bes'4 bes'8~ bes'4 f'8 bes'8 |
  bes'8\ff bes'16 bes'16~ bes'8 f''8 f''8 ees''16 ees''16 ees''8 d''8 |
  d''8 c''8 c''8 bes'8 bes'4 g'8 f'8 |
  bes'4 bes'8 bes'8~ bes'4 f'8 bes'8~ |
  bes'2 bes'4 bes'8 des''8 |
  bes'4 bes'8 bes'8~ bes'8 d''8 ees''8 ees''8 |
  ees''2 d''2 |
  c''4.~ c''16 r16 r2 |
  r2 r8 c''8 c''8 ees''8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "J   The other boat" c''8 bes'8 bes'8 bes'16 bes'16 bes'8 bes'8 bes'8 bes'8 |
  c''8 bes'8 bes'8 bes'8~ bes'16 bes'16 bes'8 bes'4 |
  bes'8 ees'8 d''4 c''4 c''8 bes'8 |
  bes'2.~ bes'8. r16 |
  R1 |
  r2. r8 d'8 |
  bes'4 bes'8 bes'8 bes'8 c''8 d''4 |
  c''8 ees''8 ees''8 d''8 c''8 bes'16 bes'16 bes'4 |
  bes'4\f bes'4 bes'4 bes'8 bes'8 |
  bes'8 bes'8 bes'4 bes'8 c''4. |
  \tempo 4 = 136 bes'8 bes'8 bes'4 bes'8 bes'8 bes'4~ |
  bes'8 bes'8 bes'4 bes'8 c''4. |
  \mark \markup \box \pad-markup #0.45 \small \bold "K   One night in two skies" bes'8. bes'16~ bes'8 c''16 d''16~ d''8 d''4 d''8 |
  d''8. c''16~ c''16 bes'8. bes'4 a'8 bes'8~ |
  bes'4.~ bes'16 r16 r2 |
  R1 |
  r2. r8 bes'16 bes'16 |
  f''8 bes'8 bes'8 bes'8 bes'8 bes'16 bes'16~ bes'8 bes'8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "L   The last refrain" bes'8 bes'8 bes'4 bes'8 ees'8 f'4 |
  \tempo 4 = 137 ees'8 g'8 g'8 f'8 f'4~ f'16 r16 r8 |
  bes'16 bes'16 bes'16 r16 bes'8 bes'8~ bes'8 f'4. |
  g'8 c''8 g'8 f'8 f'8 c''8 bes'4 |
  bes'4 bes'4 bes'16 bes'16 bes'8 bes'8 bes'8 |
  bes'16 bes'16 c''8 c''8 bes'8 bes'8 c''8 c''16 bes'8.~ |
  bes'16 c''16\ff c''4.~ c''16 d''8 ees''16~ ees''8 ees''8 |
  ees''8 ees''8 ees''16 ees''16 d''8 ees''8 d''8 ees''8 bes'8~ |
  bes'8 bes'16 bes'16 bes'16 bes'16 bes'8 bes'4 bes'4 |
  bes'8 c''8 c''8 d''8 d''8 ees''8 d''8 bes'8~ |
  bes'8 bes'16 r16 r4 r8 c''8 d''8 d''8 |
  ees''8 d''8 ees''8 d''8 d''16 ees''16 c''8 bes'4~ |
  \mark \markup \box \pad-markup #0.45 \small \bold "M   The high voice" bes'8. r16 r2. |
  R1 |
  bes'8 c''8 d''8 bes'8~ bes'8 c''8 d''8 bes'8~ |
  bes'8 c''8 d''8 ees''8 ees''2~ |
  ees''1 |
  r2. r8 r16 ees'16~ |
  \mark \markup \box \pad-markup #0.45 \small \bold "N   The broken refrain" ees'8 ees'8 ees'8 ees'8 ees'8 ees'8 ees'8 ees'8 |
  \tempo 4 = 138 ees'8 ees'8 ees'8 ees'8 ees'8 ees'8 ees'16 ees'16 ees'8 |
  ees'8 ees'8 ees'8 ees'8 ees'8 ees'8 ees'8 r8 |
  R1 |
  R1 |
  r2. r8 a'8\f |
  \mark \markup \box \pad-markup #0.45 \small \bold "O   The guiding hand" g'8 bes'4.~ bes'2~ |
  bes'8 c''8 bes'8 c''8 bes'8 c''8 bes'4 |
  ees''4 d''8 bes'8~ bes'4. bes'8~ |
  bes'8 c''8 ees''2~ ees''8 d''8 |
  c''8 bes'8 bes'8 bes'8 bes'16 bes'8. bes'16 bes'16 bes'8 |
  bes'4 ees''4 d''4 d''8 bes'8 |
  bes'4 bes'8 bes'8 bes'8 bes'8 bes'8 bes'8 |
  bes'8 bes'8 d''16 ees''8. d''8 d''4 c''8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "P   Daughter" c''8 ees''8 d''8 ees''8 d''8 ees''8 d''8 bes'8 |
  c''8 ees''8 d''8 ees''8 d''8 ees''8 d''8 ees''8 |
  d''8 ees''8 d''8 ees''8 d''8. r16 d''8 ees''8 |
  bes'4 bes'8. f'16 ees'8. bes'16~ bes'8 r8 |
  R1 |
  R1 |
  R1 |
  bes'4\mf bes'8 bes'8~ bes'4 bes'8 r8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "Q   Cut-off" \tempo 4 = 126 R1 |
\bar "|."
}
\new Lyrics \lyricmode {
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 16 "Fa"16
  \skip 2. \skip 8 "ai"8
  \skip 8 "ai"8 \skip 16 "aa"8. \skip 16 \skip 8. \skip 4
  \skip 8 "Ai"4 "ai"8 "la"8 \skip 8 "Ai"8 \skip 8
  "me"8 -- "la"8 "ai"8 \skip 8 "me"16 -- "la."16 \skip 8 "Pa"16 -- "li"16 -- \skip 8
  "na"16 \skip 16 \skip 8 "Pa"16 -- "li"16 -- \skip 8 "na"16 \skip 16 \skip 8 "Pa"16 -- "li"16 -- "na"8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  "Kã"8 -- "nib"8 "thi"8 -- "ril"8 "thi"16 -- "rav"16 "swif"4 \skip 16 \skip 16
  "tar"8 -- \skip 8 "now"8 -- \skip 8 "ya"8 \skip 8 "rô’trem"4 --
  "bār"4 \skip 8 "ni"8 \skip 16 "za’trem"16 -- \skip 8 \skip 8 "bār."8
  \skip 4 \skip 16 \skip 16 \skip 8 \skip 2
  "Gren"16 \skip 8. "rô’me"4 -- "la’i"8 \skip 8 \skip 8 "trem"8 --
  "bār"4. -- "jel"8 "dri"2 --
  "gôl’i"8 \skip 4 "vesh"8 -- \skip 4 "zar."4
  \skip 4. \skip 16 \skip 16 \skip 2
  "Trem"16 -- "bār"16 -- \skip 8 "jel"4 "ouv"8 -- "lem"8 -- "vã"8 -- "he,"16 \skip 16
  "thi"8 -- "ril"8 "thi"16 -- "rav’i"16 "o"8 -- "mi"8 "se"16 -- "zi"16 -- "fã"8 -- "jzhe."16 \skip 16
  "Kin"4 "nek"4 -- "sus."2
  "Ki"16 -- "nos"8. "nek"8 -- "sus."8 \skip 16 \skip 8. "Et"16 -- "ni"8.
  \skip 8 "thā"8 -- "tus"8 "zü"8 -- "re"8 -- "lun,"8 "o"8 -- \skip 8
  "mi."2 \skip 8 "Thi"8 -- "ril"8 \skip 8
  "thi"8 -- "rav’i"8 "o"8 -- \skip 8 "mi."4 "Na"8 -- "bū"16 -- \skip 16
  \skip 16 "or’i"8. \skip 8 "o"8 -- \skip 8 "mi."8 \skip 8. \skip 16
  "Aa"8 \skip 4 \skip 8 \skip 2
  \skip 8 "ai"4. \skip 8 \skip 8 \skip 16 \skip 16 "ai"8
  \skip 8 "ai"8 \skip 8 \skip 8 "Ha"8 "ha"8 "ai"8 \skip 8
  "Bū"16 -- "o"16 -- "rin"16 "che"16 -- "tib"8 "vel"8 -- "jzhė"8 -- "row"8 -- "ya"4
  "Pa"16 -- "li"16 -- "la"16 \skip 16 "fā"4 -- "we."8 \skip 8 "Ai,"4
  \skip 8 \skip 8 "pa"8 -- "li"8 -- "la."4 \skip 4
  "Pa"16 -- "li"16 -- "la"16 \skip 16 "fā"8 -- "we."8 \skip 4 "Ai,"16 \skip 8.
  \skip 8 \skip 8 "pa"8 -- "li"8 -- "la."8 \skip 8 "Kin"4
  "nek"4 -- "sus,"4 "ki"8 -- "nos"16 "nek"16 -- \skip 8 "sus."16 "Ni"16
  \skip 16 "e"16 -- "len"8 "o"16 -- "mi,"16 "nek"8 -- \skip 16 "sus"8. "bū"8 -- \skip 8
  "o"16 -- "rin."8. \skip 2 \skip 16 "Bū"16 -- "o"16 -- "rin"16
  "che"8 -- "tib"8 \skip 16 \skip 16 "vel"8 -- "jzhė"8 -- "row"8 -- "ya"4
  "Pa"16 -- "li"16 -- "la"16 \skip 16 "fā"8. -- "we."16 \skip 16 \skip 16 \skip 4.
  \skip 1
  "Pa"16 -- "li"16 -- "la"8 "fā"8 -- "we."8 \skip 2
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 16 "Na"16 --
  "tha"8 -- \skip 8 "vim"8 "jong"8 -- "ha"8 -- "ren,"8 \skip 8 "jong"8 --
  "lō"16 -- "nil"8. "gren"8 "rô’mar"8 -- "grel."8 \skip 8 "Lym’jong"8 -- "lō"8 --
  \skip 8 "nil"8 \skip 8 "kin"8 \skip 8 "hü"16 -- "ŧhow"16 -- "ya."8 "Kin"8
  \skip 16 "lym’mar"8. -- "jong"8 \skip 8 "pô"4 -- "ow"16 -- "ya."16 "Nek"8 --
  "sus"8 \skip 8 "o"8 -- "mi"8 "brae."4 "Thā"8 -- "tus"8
  "je"8 -- "lun"8 "na"4 "yem"8. -- "sē."16 \skip 8 "Za’trem"8 --
  "bār"4 -- "jel"4 \skip 8 "et"16 -- "ni"16 "thā"8 -- "tus"8
  "bū"8 -- \skip 8 "o"8 -- "ri"8 -- \skip 8 \skip 8 "nun."8 \skip 8
  "Hwers"4. "ki"8 -- "nem"4 "et"16 -- "ni"16 "bū"8 --
  "o"8 -- \skip 4 "ri"8 -- "nun"8 \skip 8 "e"8 -- "ni"8 --
  \skip 8 "fe"8 -- \skip 8 "le"8 -- "now"8 -- \skip 8 "ya"8 \skip 8
  "lym."1
  "Me"8 -- "la,"4 \skip 16 "rô"16 \skip 8 \skip 16 \skip 16 \skip 4
  "thā"8. -- "tu"16 -- \skip 8 "sol"8 \skip 16 "oj"8. -- \skip 8 "zhow"16 -- "ya."16
  \skip 16 \skip 16 \skip 4. \skip 8. "Aa"16 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 16 \skip 16 "aa"8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 16 \skip 16 "aa"8 \skip 16 \skip 16 \skip 8 \skip 16 \skip 16 "Bū"16 -- "o"16 --
  "rin"8 "che"8 -- "tib"8 "vel"8 -- "jzhė"8 -- "row"8 -- "ya"8 \skip 8
  "Pa"16 -- "li"16 -- "la"8 "fā"4 -- "we."8 "Ai,"4.
  \skip 4 "pa"8 -- "ni"8 -- "la."4 \skip 16 \skip 16 \skip 8
  "Pa"16 -- "li"16 -- "la"8 "fā"8 -- "we."8 \skip 16 \skip 16 "Ai,"4.
  \skip 4 "pa"8 -- "ni"8 -- "la."4 "Kin"4
  "nek"4 -- "sus,"4 "ki"8 -- "nos"8 "nek"16 -- "sus."16 "Ni"16 "e"16 --
  "len"8 "o"8 -- "mi,"16 \skip 16 "nek"8 -- "sus"8 "bū"8 -- \skip 16 \skip 16 \skip 8
  "o"8 -- "rin."4. \skip 4 \skip 16 "Bū"8 -- "o"16 --
  "rin"8 "che"8 -- "tib"8 \skip 8 "vel"8 -- "jzhė"8 -- "row"8 -- "ya"8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  "Nek"8 -- "sus"8 \skip 16 \skip 16 "mer"8 -- \skip 4 "jong."8. \skip 16
  "Nek"8 -- "sus"4 "mer"8 -- \skip 4 "jong."8 \skip 8
  "Mer"8 -- "jon"16 -- "gun"16 \skip 8 "ū"8 -- "lē"8 -- "o"16 -- "nun"16 \skip 8 \skip 8
  "oi"8 -- \skip 8 "lum’en"8 \skip 8 "jzha"4 -- "he."8 "Thā"8 --
  "tus"4 "mer"8 -- \skip 8 \skip 4 "jon"8 -- "gun."8
  \skip 2 "Et"4 -- "ni"8 "thā"8 --
  "tus"4 \skip 8 "mer"8 -- \skip 8 \skip 8 \skip 8 \skip 8
  "jon"2 -- "gun…"2
  \skip 4. \skip 16 \skip 16 \skip 2
  \skip 2 \skip 8 "Ni"8 "rô’o"8 -- \skip 8
  "mi"8 \skip 8 \skip 8 "za’vi"16 -- "min"16 -- "me"8 -- "ran."8 "Ni"8 \skip 8
  "za’o"8 -- "mi"8 "lym’yül"8 -- "ye"8 -- \skip 16 \skip 16 \skip 8 "mar."4
  "Gren"8 \skip 8 "za’trem"4 -- \skip 4 "bār"8 -- \skip 8
  "jel…"2. \skip 8. \skip 16
  \skip 1
  \skip 2. \skip 8 "Tē"8
  \skip 4 "ves"8 -- "na"8 -- "pô"8 -- "sō"8 -- "lum"4
  "bū"8 -- "o"8 -- "rin"8 \skip 8 "je"8 -- "moi"16 -- "e."16 \skip 4
  "Bū"4 -- "o"4 -- "rim"4 "Za’jel"8 "Lym’mar"8 --
  \skip 8 \skip 8 \skip 4 "jong."8 \skip 4.
  \skip 8 "I"8 -- "jel"4 "lym’mar"8 -- \skip 8 "jong."4
  \skip 8 "Lym’mar"8 -- \skip 4 "jong."8 \skip 4.
  "Nek"8. -- "sus"16 \skip 8 \skip 16 "āng"16 -- \skip 8 "gif"4 "ni"8
  "thā"8. -- "tus"16 \skip 16 "na"8. -- "bū"4 -- "o"8 -- "run."8
  \skip 4. \skip 16 \skip 16 \skip 2
  \skip 1
  \skip 2. \skip 8 "Bū"16 -- "o"16 --
  "rin"8 "che"8 -- "tib"8 "vel"8 -- "jzhė"8 -- "row"16 -- "ya"16 \skip 8 "Pa"8 --
  "li"8 -- "la"8 "fā"4 -- "we."8 "Ai,"8 \skip 4
  \skip 8 "pa"8 -- \skip 8 "li"8 -- "la."4 \skip 16 \skip 16 \skip 8
  "Pa"16 -- "li"16 -- "la"16 \skip 16 "fā"8 -- "we."8 \skip 8 "Ai,"4.
  \skip 8 \skip 8 "pa"8 -- "ni"8 -- "la."8 \skip 8 "Kin"4
  "nek"4 -- "sus,"4 "ki"16 -- "nos"16 "nek"8 -- "sus."8 "Ni"8
  "e"16 -- "len"16 "o"8 -- "mi,"8 "nek"8 -- "sus"8 "bū"8 -- \skip 16 \skip 8.
  \skip 16 "o"16 -- \skip 4. \skip 16 "rin."8 \skip 16 \skip 8 "Bū"8 --
  "o"8 -- "rin"8 "che"16 -- "tib"16 "vel"8 -- "jzhė"8 -- \skip 8 "row"8 -- "ya"8
  \skip 8 "Pa"16 -- "li"16 -- "la"16 "fā"16 -- "we."8 "Vers"4 \skip 4
  "ki"8 -- "nem"8 \skip 8 "et"8 -- "ni"8 "bū"8 -- "o"8 -- "ri"8 --
  \skip 8 "nun"16 \skip 16 \skip 4 \skip 8 "e"8 -- "ni"8 -- "fe"8 --
  \skip 8 "le"8 -- "now"8 -- "ya"8 \skip 16 \skip 16 "lym."8 \skip 4
  \skip 8. \skip 16 \skip 2.
  \skip 1
  "Aa"8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 "ai"8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 "aa"2
  \skip 1
  \skip 2. \skip 8 \skip 16 "Pa"16 --
  \skip 8 "lya"8 "Pa"8 -- "lya"8 "Pa"8 -- "lya"8 "Pa"8 -- "lya"8
  "Pa"8 -- "lya"8 "Pa"8 -- "lya"8 "Pa"8 -- "lya"8 "Pa"16 -- "lya"16 "Pa"8 --
  "lya"8 \skip 8 "Pa"8 -- "lya"8 "Pa"8 -- "lya"8 "Pal…"8 \skip 8
  \skip 1
  \skip 1
  \skip 2. \skip 8 "Me"8 --
  \skip 8 \skip 4. \skip 2
  \skip 8 "la,"8 \skip 8 \skip 8 \skip 8 \skip 8 "rô"4
  "thā"4 -- "tu"8 -- "sol"8 \skip 4. "oj"8 --
  \skip 8 \skip 8 "zhow"2 -- \skip 8 "ya."8
  \skip 8 "Rô"8 \skip 8 \skip 8 "La…"16 "rô"8. "thā"16 -- "tu"16 -- "sol"8
  "oj"4 -- "zhow"4 -- "ya."4 "Rô’trem"8 -- \skip 8
  \skip 4 "bār"8 \skip 8 \skip 8 "rô"8 "tar"8 -- "jzhė"8 --
  \skip 8 "row"8 -- "ya."16 \skip 8. \skip 8 "Pe"4 -- "le"8 --
  \skip 8 \skip 8 "na,"8 \skip 8 \skip 8 "ai"8 \skip 8 \skip 8
  "pe"8 -- \skip 8 \skip 8 \skip 8 "le"8 -- \skip 8 \skip 8 \skip 8
  \skip 8 "na."8 \skip 8 \skip 8 \skip 8. \skip 16 "Ki"8 -- \skip 8
  "no"4 "nek"8. -- "sus."16 \skip 8. \skip 16 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  "Ki"4 -- "no"8 "nek"8 -- \skip 4 "sus."8 \skip 8
  \skip 1
}
\new Staff \with { instrumentName = "Choir" shortInstrumentName = "Ch." } \absolute {
\clef "treble"
\key bes \major
  \time 4/4 R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. f'8\p r8 |
  r2 <bes f'>8 bes'8 <bes f' a'>8 r8 |
  r8 d''8 <bes f' a'>8 f'8 r8 bes'8 <bes a'>8 r8 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  bes4\mp <f bes>4 <d f bes>8 <ees c'>8 <f d'>8 <g bes ees'>8 |
  <bes ees' bes'>4. <g bes>8 <ees ees' g'>4 <ees bes g'>8 <g bes ees'>8 |
  <g bes g'>8 <f c' a'>4 <f c' ees'>8 r4 <f d' bes'>4~ |
  <f d' bes'>8 <d d' bes'>8 <f d' bes'>8 r8 r2 |
  r2. r8 bes8 |
  <ees bes ees'>8 <ees g bes>8 <ees bes ees'>8 <ees bes ees'>8 c'8 r8 ees'8 r8 |
  R1 |
  <ees g bes>8 g'8 <ees' bes'>8 r8 <g bes ees'>4 r4 |
  r2. <d' f' d''>8 <d' f' bes'>8 |
  <c' f' a'>2. <c' f'>8 r8 |
  r2. bes8 r8 |
  <aes aes'>4. <aes d' aes'>8 <aes c'>8 <g bes>8 g8 r8 |
  R1 |
  R1 |
  R1 |
  bes8\f r4. bes8 bes8 bes8 r8 |
  f8\mp f'8 <bes d' f'>4 r4 <bes d'>4 |
  <ees bes>8 ees'8 r4 <bes d'>4 r4 |
  d'8 r8 <bes d' f'>4 r2 |
  r2. <bes d' f'>4 |
  r4 <bes ees' g'>8 g'8 <bes ees' g'>8 r4. |
  <aes ees'>8 <aes c' ees''>8 <c' ees''>8 <g bes ees'>8 r4 <c' ees' ees''>8 <g bes d''>8 |
  <f c' f'>8 <f c' a'>4.~ <f c' a'>8 <c' f' a'>8 r4 |
  <c' ees'>8 r4. r4 bes4 |
  r4 <bes f'>8 r8 r2 |
  R1 |
  <bes d' f'>8 <d' f'>8 <d' f'>8 r8 r2 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. r8 bes8\ff |
  r4 <bes d' f'>8\mp d'8 <bes d' f'>8 d'8 r4 |
  <bes ees' g'>8 <ees bes ees'>8 <ees ees' g'>8 <ees' g'>8 <bes ees' g'>8 <ees' g'>8 r4 |
  R1 |
  <ees' g'>8 <f bes bes'>8 <c' ees' g'>8 <bes d' f'>8 <bes c' ees'>8 <a c' a'>8 <c' a'>8 r8 |
  R1 |
  <ees g'>8 <ees' g'>4 <d' bes'>8 <d' bes'>8 c'8 d'8 r8 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. a'8 r8 |
  <bes f'>8 <bes f'>8 <bes f'>8 <bes f'>8 <bes f'>8 <bes f'>8 <bes f'>8 bes8 |
  <d' f'>8 d'8 <bes d' f'>4 f'8 <bes d'>4. |
  ees'4 <bes ees'>8 <bes d'>8 <bes d'>4 d'8 r8 |
  <bes d' f'>8 r8 <d' f'>4 r8 <bes c' d'>8 <bes d'>4 |
  <c' ees'>8 r8 <c' ees'>8 <f bes d'>8 d'8 r8 <bes d' f'>8 bes8 |
  r4 <g bes ees'>8 r8 <bes ees'>8 r8 r8 <bes ees'>8 |
  <bes ees'>8 r8 r8 <bes d'>8 r4. bes8 |
  f'8\p <c' f' a'>4.~ <c' f' a'>4. r8 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r4 bes8 <bes ees' bes'>8~ <bes ees' bes'>8 <ees' bes'>8 <f a c'>8 r8 |
  <bes ees'>8 ees'8 r8 <bes ees' g'>8~ <bes ees' g'>8 r8 <f a>8 r8 |
  R1 |
  R1 |
  <g bes>8 g8 r8 <g bes g'>8 <bes d' g'>4 <a c'>8 r8 |
  <g ees' g'>4 <g bes ees'>8 <g ees'>8 ees'4 ees'8 r8 |
  <d' d''>4 <bes d' d''>8 <bes d''>8 <bes f' d''>8 <bes d' f'>8 <c' ees' f'>8 <c' ees'>8 |
  <ees' f' c''>8 <c' ees' f'>4 <ees' f' c''>8 <d' c''>4. r8 |
  R1 |
  r2 r8 c'8 <c' ees'>8 ees'8 |
  <c' d'>8\mf bes8 bes8 bes8 bes8 bes8 bes8 bes8 |
  c'8 <bes f'>8 bes8 <bes f'>8~ <bes f'>8 bes8 bes4 |
  bes8 r8 d'4 c'4 c'8 bes8 |
  <bes f'>2.~ <bes f'>8 r8 |
  R1 |
  R1 |
  r4. bes8 bes8 c'8 d'8 <d' c''>8 |
  c'8 ees'8 d'8 <f bes d'>8 c'8 bes8 <f bes>4 |
  R1 |
  r4 <bes ees' g'>8 r8 <bes f'>8 c'4. |
  R1 |
  r4 <ees bes g'>8 r8 <c' f'>4. r8 |
  R1 |
  R1 |
  ees'2 bes'8 ees''4.~ |
  ees''2. ees''4 |
  ees''8 d''8 ees''4 f''8 ees''8 f''8 ees''8 |
  bes'8 ees''8~ ees''16 r16 ees''8 r8 <ees ees''>8 r4 |
  r4 bes4 bes8 r4. |
  <ees g>8 r4. r2 |
  <g bes>8\p r8 <g bes f'>8 r8 r2 |
  ees'8 r8 ees'8 r8 r4 <g bes d'>4 |
  r4 <bes d' g'>8 r8 <bes d'>8 r4. |
  g'8 c'8 <c' g'>8 <bes d'>8 r8 c'8 <c' g'>8 r8 |
  r8 <c' f' a'>4.\mf r16 c''8. ees''4 |
  R1 |
  r2 ees'8 r4. |
  R1 |
  bes'16 bes'16 a'8 bes'4~ bes'8 bes'16 r16 r4 |
  R1 |
  <bes d' f'>8 r16 bes'16~ bes'2. |
  bes'8 c''8 d''8 ees''8 ees''8 d''8 c''8 bes'8 |
  d''8. r16 r2. |
  r8 d'4 ees'8~ ees'2~ |
  ees'4. ees'8 ees''4. d''8 |
  ees''16 f''8.~ f''16 bes'16 f'8~ f'4.~ f'16 r16 |
  r2 bes'8\p r8 bes'8 r8 |
  r2 bes'8 bes'8 bes'8 bes'8 |
  bes'8 bes'8 bes'8 r8 bes'8 r8 bes'8 r8 |
  R1 |
  R1 |
  R1 |
  r2. r8 ees'8 |
  r2 r8 f'8 r4 |
  ees'4 bes'8 r8 r2 |
  g8 r4. r2 |
  r4 <f' d''>8 <f' d''>8 <d' f'>8 r8 r8 <d' f' d''>8 |
  <d' f' d''>8 r8 ees'4 <d' f' bes'>4. <d' f' d''>8 |
  <d' f'>8 r8 <bes d' f'>8 <bes d' f'>8 <bes f' d''>8 <d' f' d''>8 r8 <bes d' f'>8 |
  <bes ees'>8 <bes f' d''>8 <ees' f' bes'>4 <d' f' bes'>4. <c' f'>8 |
  <ees' bes'>4 bes'2~ bes'8 r8 |
  <ees' bes'>8 r4. r2 |
  R1 |
  d'4 <d' f'>8 d'8 r2 |
  R1 |
  R1 |
  R1 |
  ees'4 <bes ees' g'>8 r8 r2 |
  R1 |
\bar "|."
}
\new Lyrics \lyricmode {
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 8
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 4 \skip 4 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 4. \skip 8 \skip 4 \skip 8 \skip 8
  \skip 8 \skip 4 \skip 8 \skip 4 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 2. \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 4
  \skip 2. \skip 8 \skip 8
  \skip 2. \skip 8 \skip 8
  \skip 2. \skip 8 \skip 8
  \skip 4. \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 8 \skip 4. \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 4 \skip 4
  \skip 8 \skip 8 \skip 4 \skip 4 \skip 4
  \skip 8 \skip 8 \skip 4 \skip 2
  \skip 2. \skip 4
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 4.
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 8 \skip 4. \skip 8 \skip 8 \skip 4
  \skip 8 \skip 4. \skip 4 \skip 4
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 8 \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 8 \skip 4.
  \skip 4 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4. \skip 8
  \skip 8 \skip 4. \skip 4. \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 4 \skip 8 \skip 4. \skip 8
  \skip 1
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 4 \skip 4 \skip 8 \skip 8
  \skip 2. \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 4. \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 4.
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 4. \skip 8
  \skip 1
  \skip 1
  \skip 2 "Aa"8 \skip 4.
  \skip 2. "aa"4
  \skip 8 \skip 8 \skip 4 "ai"8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 16 \skip 16 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 4 \skip 4 \skip 8 \skip 4.
  \skip 8 \skip 4. \skip 2
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 4
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 4.
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 4. \skip 16 "Ai"8. \skip 4
  \skip 1
  \skip 2 \skip 8 \skip 4.
  \skip 1
  "Pa"16 -- "li"16 -- "la"8 "fā"4 -- \skip 8 "we."16 \skip 16 \skip 4
  \skip 1
  \skip 8 \skip 16 "Aa"16 \skip 2.
  "aa"8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 "ai"8 \skip 8
  \skip 8. \skip 16 \skip 2.
  \skip 8 \skip 4 \skip 8 \skip 2
  \skip 4. \skip 8 "Aa"4. \skip 8
  \skip 16 \skip 8. \skip 16 \skip 16 "aa"8 \skip 4. \skip 16 \skip 16
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 8
  \skip 2 \skip 8 \skip 8 \skip 4
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 8 \skip 4. \skip 2
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 4. \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 4. \skip 8
  \skip 4 \skip 2 \skip 8 \skip 8
  \skip 8 \skip 4. \skip 2
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 1
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 1
}
>>
>>
\layout {
  \context { \Score
    \override BarNumber.break-visibility = ##(#f #f #t)
    \override SpacingSpanner.base-shortest-duration = #(ly:make-moment 1/16)
    \override RehearsalMark.self-alignment-X = #LEFT
    \override RehearsalMark.padding = #1.5
    \override MetronomeMark.padding = #1.5
  }
  \context { \StaffGroup
    \override StaffGrouper.staff-staff-spacing.basic-distance = #13
    \override StaffGrouper.staff-staff-spacing.stretchability = #14
  }
  \context { \Lyrics
    \override LyricText.font-size = #0
    \override LyricHyphen.minimum-distance = #0.5
  }
}
}
