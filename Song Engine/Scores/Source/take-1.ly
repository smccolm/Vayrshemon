\version "2.25.12"
#(set-global-staff-size 15.6)
\paper {
  #(set-paper-size "a3")
  top-margin = 14\mm
  bottom-margin = 14\mm
  left-margin = 16\mm
  right-margin = 16\mm
  indent = 19\mm
  short-indent = 12\mm
  ragged-last-bottom = ##f
  systems-per-page = 2
  system-system-spacing.basic-distance = #24
  system-system-spacing.stretchability = #9
  score-system-spacing.basic-distance = #24
  markup-system-spacing.padding = #3
  print-page-number = ##t
  print-first-page-number = ##t
  oddHeaderMarkup = \markup \unless \on-first-page \fill-line {
     \small \bold "PALILA  FĀWE     /     TAKE I" \small \italic "Full score" }
  evenHeaderMarkup = \oddHeaderMarkup
  oddFooterMarkup = \markup \fill-line {
     \small "SONG ENGINE     /     PALILA  FĀWE     I"
     \small \bold \fromproperty #'page:page-number-string }
  evenFooterMarkup = \oddFooterMarkup
}
\header {
  title = \markup \fontsize #2.5 "Palila fāwe"
  subtitle = "TAKE  I     ·     ENSEMBLE SCORE"
  subsubtitle = "Vayrshemon   /   5:32.80   /   189 bars"
  composer = "Naraphim  ·  Suno"
  poet = "Transcribed from the recording"
  tagline = ##f
}
\score {
<<
\new ChordNames \chordmode { \set chordChanges = ##t d2:5 d2:5 d2:5 d2:5 d2:m d2:m d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 c2 c2 g2 g2 g2 g2 f2 f2 c2 c2 g2 g2 g2 g2 f2 f2 c2 c2 g2 g2 g2 g2 f2 f2 c2 c2 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 d2:5 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 f2 f2 f2 f2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 d2 d2 d2 d2 c2 c2 c2 c2 c2 c2 c2 c2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 f2 f2 f2 f2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 c2 c2 c2 c2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 f2 f2 f2 f2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 f2 f2 f2 f2 g2 g2 g2 g2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 g2 g2 g2 g2 f2 f2 f2 f2 c2 c2 c2 c2 g2 g2 g2 g2 }
\new StaffGroup <<
\new Staff \with { instrumentName = "Lead" shortInstrumentName = "Ld." } \absolute {
\clef "treble"
\key c \major
  \time 2/4 \mark \markup \box \pad-markup #0.45 \small \bold "A   Opening" \tempo 4 = 136 R2 |
  \time 4/4 R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. r8 b'8~\f |
  \mark \markup \box \pad-markup #0.45 \small \bold "B   The first call" b'2~ b'16 c''16 b'16 a'16 b'8 d''8~ |
  d''4 b'16 c''16 b'16 a'16 b'8 c''16 d''16 b'8 a'8 |
  b'16 c''16 b'16 d''16 b'8 b'16 c''16~ c''16 b'16 c''16 b'16 a'16 g'8 a'16~ |
  a'16 b'16 a'16 g'16 a'8 b'16 a'16 g'16 g'16 b'8 g'8. r16 |
  R1 |
  R1 |
  R1 |
  \tempo 4 = 134 R1 |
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
  r2. r8 r16 c''16~ |
  \mark \markup \box \pad-markup #0.45 \small \bold "C   Under the net" c''8 d''4 d''8 d''8 d''8 d''8 d''8 |
  d''4\ff c''8 b'8 b'8 a'8 a'4 |
  a'8 c''8 a'8 g'8 g'8 g'8 a'16 b'16 b'8 |
  g'8 e'4 d'8 d'4~ d'16 r16 r8 |
  d'4 d'8 g'8 g'8 a'8 a'8 g'16 e'16 |
  g'4 a'8 b'8 b'4 a'8 g'8 |
  f'8 a'4. f'4 g'4~ |
  g'4~ g'16 g'8.~ g'8 g'8 g'8 g'8 |
  g'16 b'8. g'8 g'8 g'8 g'8 f'16 d'16 g'8 |
  g'8 g'16 g'16 g'8 g'8 r8 d'8 d'8 d'8 |
  b'16 c''8.~ c''4 a'8 g'8 a'8. r16 |
  c''8 c''8 c''8 r8 c''8. c''16~ c''8 b'8 |
  b'8 d''8 b'4 a'8 g'8 b'8 d''8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "D   Two eyes" g'8 r4. g'4 a'8 g'8 |
  f'4 a'4 f'8 f'8 f'8 f'8~ |
  \tempo 4 = 135 f'16 g'8.~ g'4~ g'16 g'8. g'8 g'8~ |
  g'8 a'4. g'8 a'8 b'8 c''8 |
  a'8\f b'4~ b'16 a'16 b'8 c''8 b'8 g'8 |
  b'16 c''8. b'4 a'8 g'4~ g'16 r16 |
  b'16 c''8. b'8 a'8 g'8 g'4. |
  \mark \markup \box \pad-markup #0.45 \small \bold "E   Give her a sister" r8 b'8 b'8 b'16 r16 b'8. b'16~ b'16 r16 d''8~ |
  d''4 b'16 a'16 g'8 b'16 b'16 a'16 g'16 f'8. r16 |
  r8 c''8 c''8 c''8 c''4 c''8. b'16 |
  c''8 e''8 b'16 a'16 g'8 g'8 f'8 a'16 b'8. |
  b'4 g'4 c''8 c''8 c''8 b'8 |
  b'4 g'16 b'8.~ b'16 r16 g'8 g'8 g'8 |
  a'8 b'16 a'16 g'8 f'8~ f'16 a'8.~ a'8 g'8 |
  a'8 b'8 g'8 g'8 a'8 b'8 g'4 |
  b'16 c''8. b'4 a'8 g'8 r4 |
  b'16 c''8. b'8. a'16 g'8 g'8 g'8 g'8 |
  g'16 r16 g'8 b'8 b'8 b'8. r16 r4 |
  R1 |
  R1 |
  R1 |
  R1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "F   The high voice" R1 |
  r2. r8 r16 b'16~ |
  b'16 c''8. b'8. b'16~ b'2~ |
  b'16 c''16 b'16 a'16 b'16 c''16 b'16 a'16 b'16 c''16 b'16 a'16 r4 |
  R1 |
  \tempo 4 = 136 R1 |
  r2. r8 c'8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "G   The chart ends" c'8 d'8 e'8 b'8 b'8 b'8 b'4 |
  d'16 d'8. b'8 b'8 b'8 b'8 b'4 |
  b'8 c''8 b'8 a'8 a'8 g'8 g'8. a'16~ |
  a'16 g'8.~\ff g'16 g'8 g'16~ g'8 g'8 a'8 g'8 |
  a'16 a'16 g'8 g'4~ g'8. a'16~ a'16 b'8 a'16~ |
  a'16 b'16 a'8~ a'16 b'16 a'8 b'8 b'8 c''8 b'8 |
  c''8 d''4 d''8~ d''8 d''16 c''16 b'4 |
  b'8 b'8 b'8 b'16 b'16~ b'16 b'8. b'8 b'8 |
  b'16 g'16 f'16 a'16~ a'4~ a'8 b'8~ b'16 b'16 b'8 |
  b'8 a'8 a'8 a'8~ a'8 g'8 g'8 g'8~ |
  g'8 b'8 c''8 c''8~ c''8 b'8 c''8 b'8 |
  c''8 b'4 c''8~ c''8 b'8 c''8 b'8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "H   I see both" b'8 d''4. d''8 g'4 e''8 |
  d''8 d''8 d''8 c''8 c''8 b'8~ b'16 b'8.~ |
  b'16 c''8 a'16 b'16 c''8 b'16~ b'16 b'8 a'16 g'8 a'16 b'16 |
  g'16 f'8 a'16 f'8. g'16 f'16 d'16 e'8 r4 |
  c''8 c''8 b'8. r16 a'8 g'4~ g'16 r16 |
  b'16 c''8. b'8 a'8 g'8 g'4. |
  \mark \markup \box \pad-markup #0.45 \small \bold "I   The returning call" r8 g'16 b'16 b'8. r16 b'8 b'8~ b'16 r16 d''8 |
  d''4 b'16 a'16 g'8 b'8 a'16 g'16 f'8 r8 |
  r8 c''16 c''16~ c''16 c''8. c''4. b'8 |
  c''4 b'16 a'16 g'8 g'8 f'8 a'8 b'8 |
  b'2~ b'8 c''8 c''8 b'8 |
  \tempo 4 = 137 b'8 g'8 g'16 r16 r8 r8 g'8 g'8. a'16~ |
  a'8 b'8 g'8 g'8~ g'4 g'8 g'8 |
  a'8 b'8 g'4 a'8 b'8 g'4 |
  b'16 c''8. b'4 a'8 g'8 r4 |
  b'16\f c''8. b'8 a'8 g'8 g'4.~ |
  g'16 r16 r4. r2 |
  r2. r8 c''8~ |
  \mark \markup \box \pad-markup #0.45 \small \bold "J   The islands turn" c''4 g'8 f'8 f'8 c'8 d'8 e'8~ |
  e'4 d'4 c'8 b8 d'8 e'8 |
  f'4 e'8 f'8 f'8 e'8 f'8 g'8 |
  f'8 g'8 f'8 e'8 f'8 e'8 d'4 |
  f'8. f'16~ f'16 r16 r8 f'4 d'4 |
  b'4~ b'16 c''8 b'16 c''8 r8 c''8 b'8 |
  c''4 d''8. e''16 f''4 e''4 |
  d''4 d''8 d''8 c''8 b'8 b'4~ |
  b'1~ |
  b'2.~ b'16 b'16 f'8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "K   The other boat" f'8 g'8 f'8 f'8 f'8 g'8~ g'16 g'8. |
  f'8 f'8 g'8 f'8~ f'16 g'8. g'8. g'16 |
  f'4 g'4 f'4 g'4 |
  c''4 b'2~ b'16 c''8. |
  b'4~ b'16 c''8.~ c''4.~ c''16 r16 |
  R1 |
  r4 b'8 r8 b'8. r16 g'8. r16 |
  g'8\ff g'8 g'8 g'8 e'8 e'8 d'4 |
  a'16 c''8. a'4 f'8 c'8 c'4 |
  f'8 g'8 a'4 a'8 b'8 b'8. c''16 |
  \mark \markup \box \pad-markup #0.45 \small \bold "L   Her finger, our passage" b'4 g'4 c''8 b'8 g'4~ |
  g'8 b'8 b'8 g'8 c''8 b'8~ b'16 r16 r8 |
  \tempo 4 = 138 r2 b'8 a'8 g'4 |
  b'16 c''16 b'8 b'8 g'8 c''8 e'8 e'8. f'16 |
  \mark \markup \box \pad-markup #0.45 \small \bold "M   Voices across the water" g'16 c''16 d''4.~ d''16 e''16 d''8 c''8 d''8 |
  d''4 d''4 e''16 d''16 e''16 d''16 c''8 b'8 |
  c''8 d''8 d''4 e''8 d''8 c''8 d''8 |
  d''4 d''4 e''8 f''8 e''8 f''8 |
  e''8 g''16 f''16 e''8 g''16 f''16 e''8 g''16 f''16 e''8 g''16 f''16 |
  e''8 g''16 f''16 e''8 f''8 e''8 d''16 c''16 b'8 c''8 |
  d'4. d'8 b'2~ |
  b'16 r16 g'4 g'16 g'16~ g'8 g'8 g'8 g'8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "N   One night in two skies" r4. b'8 d''8 b'8 c''4 |
  c''8.\f r16 b'8 b'8 c''8 b'8 c''8 b'8 |
  b'8 c''4~ c''16 c''16 b'8 c''16 b'16 g'8 c''8 |
  c''8 g'8 b'8 c''8 b'8 c''8 b'8 c''8 |
  c''8 d''8 b'16 b'16 c''8 g'8 g'8 r4 |
  b'16 c''8. b'8. a'16 g'2~ |
  g'16 b'16 b'8 r2. |
  R1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "O   The last refrain" r8 b'8 b'16 b'8. b'8 b'8~ b'16 r16 d''8~ |
  d''8. c''16 b'16 a'16 g'8 b'8 a'16 g'16 f'8. r16 |
  r8 c''8 c''16 c''8. c''4 b'8 c''8 |
  c''8 d''8 b'16 a'16 g'8 b'8. r16 c''8 c''8 |
  b'4 g'4 c''8 c''8 c''8 b'8 |
  b'4 g'8 e'8 r8 g'8~ g'16 g'8 a'16~ |
  a'8 b'8 g'4 a'8. g'16~ g'8 g'8 |
  a'8 b'8 g'4 b'8 b'4 c''8 |
  c''4 c''4 c''4 c''4 |
  \mark \markup \box \pad-markup #0.45 \small \bold "P   Between the stars" c''16\ff c''16 c''16 c''16 b'16 c''8. g'4 d''4~ |
  d''1~ |
  d''4.~ d''16 d''16~ d''4 d''8 e''8 |
  d''8 e''8 d''8 c''8 b'8 g'4.~ |
  g'8 b'8 a'8 g'8 b'8 c''16 b'16 g'8 e'8 |
  c'8 r8 c'8 b8 c'8 c'8 c'8 c'8 |
  c'8 c'8 b'8 b'8 g'4. r8 |
  r8 c''8 b'8 c''8 b'4 c''8 c''8 |
  d''8 c''4 b'8 c''8 b'8 g'8 r8 |
  R1 |
  R1 |
  R1 |
  r2. r8 f''8 |
  e''16 c''8.~ c''2. |
  b'8 a'16 g'16 b'8 c''8 b'8 c''8 b'8 c''8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "Q   The mother’s answer" b'8 c''8~ c''16 r16 c''8~ c''8 c''8 a'16 f'8 r16 |
  f'8.\f r16 r8 c''8~ c''4 c''8 g'8~ |
  g'8 r8 g'8 g'8~ g'16 g'8. g'16 b'8. |
  b'4~ b'16 b'8.~ b'4~ b'16 c''16 b'16 a'16 |
  f'8 c'8 c'8 c'8~ c'16 c'8. g'4 |
  f''4 f''8 e''8 d''8 c''8 b'8 c''8 |
  d''8. r16 b'8 g'8~ g'16 g'8. g'8. r16 |
  r16 d''8. f''8 e''8 d''8 c''8 b'8 c''8~ |
  c''16 d''8 r16 r2 g'4 |
  a'8. f'16 b'8 a'8 g'8 g'4. |
  R1 |
  R1 |
  R1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "R   Daughter" \tempo 4 = 135 b'16 b'16 c''8 b'8. a'16 b'8 c''8 b'8. a'16 |
  c''8 r4. f'4 c''4 |
  c''8 r8 r8 c''8 b'16 b'16 c''8 b'4~ |
  b'8 c''16 b'16~ b'16 c''8 e''16~ e''4. r8 |
  \mark \markup \box \pad-markup #0.45 \small \bold "S   Here and there" \tempo 4 = 132 r8 c''4~\mf c''16 r16 c''4 c''4 |
  b'4 r2. |
  c''8 b'8 b'4 b'4 b'4~ |
  b'4 r2. |
  R1 |
  \mark \markup \box \pad-markup #0.45 \small \bold "T   Last answer" \tempo 4 = 105 R1 |
  \tempo 4 = 115 c''8 c''4.~ c''16 c''8.~ c''4 |
  \tempo 4 = 136 b'1~ |
  b'2~ b'8 r4. |
\bar "|."
}
\new Lyrics \lyricmode {
  \skip 2
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 "Aa"8
  \skip 2 \skip 16 \skip 16 \skip 16 \skip 16 \skip 8 "Ai"8
  \skip 4 "ai"16 \skip 16 \skip 16 \skip 16 \skip 8 "ai"16 \skip 16 \skip 8 \skip 8
  "Me"16 -- "la"16 \skip 16 "ai"16 \skip 8 "la…"16 \skip 16 \skip 16 "La"16 \skip 16 \skip 16 "la"16 "la"8 \skip 16
  \skip 16 "la"16 \skip 16 "La"16 \skip 8 "la"16 \skip 16 "la"16 "la"16 "la"8 \skip 8. \skip 16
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
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 16 "Kã"16 --
  \skip 8 "nib"4 \skip 8 "thi"8 -- "ril"8 "thi"8 -- "rav"8
  "swif"4 "tar"8 -- \skip 8 "now"8 -- \skip 8 "ya"4
  "rô’trem"8 -- \skip 8 \skip 8 "bār"8 \skip 8 \skip 8 "ni"16 \skip 16 "za’trem"8 --
  \skip 8 \skip 4 "bār."8 \skip 4 \skip 16 \skip 16 \skip 8
  "Gren"4 "rô’me"8 -- \skip 8 "la’i"8 \skip 8 "trem"8 -- "bār"16 -- \skip 16
  \skip 4 \skip 8 "jel"8 \skip 4 "dri"8 -- \skip 8
  \skip 8 "gôl’i"4. "vesh"4 -- "zar."4
  \skip 4 \skip 16 "Trem"8. -- \skip 8 "bār"8 -- "jel"8 "ouv"8 --
  "lem"16 -- "vã"8. -- "he,"8 \skip 8 "thi"8 -- "ril"8 "thi"16 -- "rav’i"16 "o"8 --
  "mi"8 "se"16 -- "zi"16 -- "fã"8 -- "jzhe."8 \skip 8 "Kin"8 "nek"8 -- \skip 8
  "sus."16 \skip 8. \skip 4 \skip 8 "Ki"8 -- "nos"8. \skip 16
  "nek"8 -- "sus."8 \skip 8 \skip 8 "Et"8. -- "ni"16 \skip 8 "thā"8 --
  "tus"8 "zü"8 -- "re"4 -- "lun,"8 \skip 8 "o"8 -- "mi."8
  \skip 8 \skip 4. "O"4 "oo"8 "Thi"8 --
  \skip 4 "ril"4 "thi"8 -- "rav’i"8 \skip 8 "o"8 --
  \skip 16 "mi."8. \skip 4 \skip 16 "Na"8. -- "bū"8 -- "o…"8
  \skip 8 "Aa"4. \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 4 \skip 16 \skip 16 \skip 8 "ai"8 \skip 8 \skip 8
  "Bū"16 -- "o"8. -- "rin"4 "che"8 -- "tib"4 \skip 16 \skip 16
  "vel"16 -- \skip 8. "jzhė"8 -- \skip 8 "row"8 -- "ya"4.
  \skip 8 "Pa"8 -- "li"8 -- "la"16 \skip 16 "fā"8. -- "we."16 \skip 16 \skip 16 "Ai,"8
  \skip 4 "pa"16 -- \skip 16 \skip 8 "li"16 -- "la."16 \skip 16 \skip 16 \skip 8. \skip 16
  \skip 8 "Pa"8 -- "li"8 -- "la"8 "fā"4 -- "we."8. \skip 16
  "Ai,"8 \skip 8 "pa"16 -- "la"16 -- \skip 8 "li"8 -- "la."8 "Kin"16 \skip 8.
  "nek"4 -- "sus,"4 \skip 8 \skip 8 "ki"8 -- "nos"8
  "nek"4 -- "sus."16 \skip 8. \skip 16 \skip 16 "Ni"8 "e"8 -- "len"8
  "o"8 -- "mi,"16 \skip 16 \skip 8 "nek"8 -- \skip 16 "sus"8. \skip 8 "bū"8 --
  "o"8 -- "rin."8 \skip 8 "Bū"8 -- "o"8 -- \skip 8 "rin"4
  "Bū"16 -- "o"8. -- "rin"4 "che"8 -- "tib"8 \skip 4
  "vel"16 -- "jzhė"8. -- "row"8. -- "ya"16 \skip 8 \skip 8 "Pa"8 -- "li"8 --
  "la"16 \skip 16 "fā"8 -- \skip 8 "we."8 \skip 8. \skip 16 \skip 4
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 16 "Aa"16
  \skip 16 \skip 8. \skip 8. "aa"16 \skip 2
  \skip 16 \skip 16 \skip 16 "aa"16 \skip 16 \skip 16 \skip 16 \skip 16 \skip 16 \skip 16 \skip 16 \skip 16 \skip 4
  \skip 1
  \skip 1
  \skip 2. \skip 8 "Na"8 --
  "tha"8 -- \skip 8 "vim"8 \skip 8 "jong"8 -- "ha"8 -- "ren,"4
  "jong"16 -- "lō"8. -- "nil"8 "gren"8 "rô’mar"8 -- \skip 8 "grel."4
  "Lym’jong"8 -- "lō"8 -- "nil"8 \skip 8 "kin"8 \skip 8 "hü"8. -- "ŧhow"16 --
  \skip 16 "ya."8. \skip 16 "Kin"8 "lym’mar"16 -- \skip 8 "jong"8 \skip 8 \skip 8
  "pô"16 -- "ow"16 -- "ya."8 "Aa"4 \skip 8. \skip 16 \skip 16 \skip 8 "Nek"16 --
  \skip 16 "sus"16 \skip 8 \skip 16 "o"16 -- "mi"8 "brae."8 \skip 8 \skip 8 \skip 8
  \skip 8 "Za’trem"4 -- "bār"8 -- \skip 8 "jel"16 "et"16 -- "ni"4
  "thā"8 -- "tus"8 "bū"8 -- "o"16 -- "ri"16 -- \skip 16 "nun."8. "Hwers"8 \skip 8
  \skip 16 \skip 16 "ki"16 -- "nem"16 \skip 4 \skip 8 "et"8 -- \skip 16 "ni"16 "bū"8 --
  "o"8 -- \skip 8 "ri"8 -- "nun"8 \skip 8 "e"8 -- \skip 8 "ni"8 --
  \skip 8 "fe"8 -- "le"8 -- \skip 8 \skip 8 "now"8 -- "ya"8 \skip 8
  "lym."8 \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  "Me"8 -- "la,"4. "rô"8 \skip 4 "thā"8 --
  "tu"8 -- "sol"8 \skip 8 "oj"8 -- "zhow"8 -- "ya."8 \skip 16 "Aa"8.
  \skip 16 \skip 8 \skip 16 \skip 16 \skip 8 \skip 16 \skip 16 \skip 8 \skip 16 \skip 8 \skip 16 "aa"16
  \skip 16 \skip 8 \skip 16 \skip 8. \skip 16 \skip 16 \skip 16 \skip 8 \skip 4
  "Bū"8 -- "o"8 -- "rin"8. \skip 16 "che"8 -- "tib"4 \skip 16 \skip 16
  "vel"16 -- \skip 8. "jzhė"8 -- \skip 8 "row"8 -- "ya"4.
  \skip 8 "Pa"16 -- "li"16 -- "la"8. \skip 16 "fā"8 -- "we."8 \skip 16 \skip 16 "Ai,"8
  \skip 4 "pa"16 -- "ni"16 -- \skip 8 \skip 8 "la."16 \skip 16 \skip 8 \skip 8
  \skip 8 "Pa"16 -- "li"16 -- \skip 16 "la"8. "fā"4. -- "we."8
  "Ai,"4 "pa"16 -- "la"16 -- \skip 8 "li"8 -- "la."8 "Kin"8 \skip 8
  "nek"2 -- \skip 8 "sus,"8 "ki"8 -- "nos"8
  \skip 8 "nek"8 -- "sus."16 \skip 16 \skip 8 \skip 8 "Ni"8 "e"8. -- "len"16
  \skip 8 "o"8 -- "mi,"8 "nek"8 -- \skip 4 "sus"8 "bū"8 --
  "o"8 -- "rin."8 "Bū"4 -- "o"8 -- "rin"8 "Bū"4 --
  "o"16 -- "rin"8. "che"4 -- "tib"8 \skip 8 \skip 4
  "vel"16 -- \skip 8. "jzhė"8 -- \skip 8 "row"8 -- "ya"4.
  \skip 16 \skip 16 \skip 4. \skip 2
  \skip 2. \skip 8 "Nek"8 --
  \skip 4 "sus"8 "mer"8 -- \skip 8 "jong."8 \skip 8 "Nek"8 --
  \skip 4 "sus"4 "mer"8 -- "jong."8 \skip 8 "Mer"8 --
  "jon"4 -- "gun"8 "ū"8 -- "lē"8 -- "o"8 -- "nun"8 \skip 8
  "oi"8 -- \skip 8 "lum’en"8 \skip 8 "jzha"8 -- \skip 8 "he."4
  "Thā"8. -- "tus"16 \skip 16 \skip 16 \skip 8 "mer"4 -- "jon"4 --
  \skip 4 \skip 16 "gun."8 \skip 16 \skip 8 \skip 8 "Et"8 -- "ni"8
  "thā"4 -- \skip 8. "tus"16 \skip 4 \skip 4
  \skip 4 "mer"8 -- \skip 8 \skip 8 "jon"8 -- "gun…"4
  \skip 1
  \skip 2. \skip 16 "Ni"16 \skip 8
  "rô’o"8 -- "mi"8 \skip 8 "za’vi"8 -- "min"8 -- "me"8 -- \skip 16 "ran."8.
  "Ni"8 "za’o"8 -- "mi"8 \skip 8 \skip 16 "lym’yül"8. -- "ye"8. -- "mar."16
  "Gren"4 "za’trem"4 -- \skip 4 \skip 4
  "bār"4 -- \skip 2 \skip 16 \skip 8.
  "jel…"4 \skip 16 \skip 8. \skip 4. \skip 16 \skip 16
  \skip 1
  \skip 4 "Tē"8 \skip 8 "Tē"8. \skip 16 "Tē"8. \skip 16
  "ves"8 -- "na"8 -- "pô"8 -- "sō"8 -- "lum"8 "bū"8 -- "o"4 --
  "rin"16 \skip 8. "Bū"4 -- "o"8 -- "rin"8 "je"4 --
  "moi"8 -- \skip 8 "e."4 \skip 8 "Tē"8 "lym."8. \skip 16
  "Za’jel,"4 \skip 4 \skip 8 "Za’jel,"8 \skip 4
  \skip 8 "lym’mar"8 -- \skip 8 "jong."8 \skip 8 \skip 8 \skip 16 \skip 16 \skip 8
  \skip 2 "Lym’mar"8 -- \skip 8 "jong."4
  \skip 16 "Lym’mar…"16 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8. "Oo"16
  \skip 16 \skip 16 \skip 4. \skip 16 "oo"16 \skip 8 \skip 8 \skip 8
  \skip 4 \skip 4 "oo"16 \skip 16 \skip 16 \skip 16 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 8 "Oo"8 \skip 8 \skip 8
  "oo"4 "oo"4 \skip 8 \skip 8 \skip 8 "aa"8
  \skip 8 \skip 16 \skip 16 \skip 8 \skip 16 \skip 16 \skip 8 \skip 16 \skip 16 \skip 8 \skip 16 \skip 16
  \skip 8 \skip 16 \skip 16 \skip 8 \skip 8 \skip 8 \skip 16 \skip 16 "Aa"8 \skip 8
  \skip 4. "ē"8 \skip 2
  \skip 16 \skip 16 "Ha"4 "ha"16 "ha"16 \skip 8 "ha"8 "ha"8 "Ne…"8
  \skip 4. "Nek"8 -- "sus"8 \skip 8 "āng"4 --
  "gif"8. \skip 16 "ni"8 \skip 8 "thā"8 -- "tus"8 "na"8 -- \skip 8
  "bū"8 -- \skip 4 \skip 16 "o"16 -- \skip 8 "run."16 \skip 16 \skip 8 \skip 8
  \skip 8 "Aa"8 \skip 8 "ai"8 \skip 8 \skip 8 "ai"8 \skip 8
  \skip 8 "Bū"8 -- "o"16 -- "rin"16 \skip 8 "che"8 -- "tib"8 \skip 4
  "vel"16 -- \skip 8. "jzhė"8. -- "row"16 -- \skip 2
  \skip 16 "ya"16 \skip 8 \skip 2.
  \skip 1
  \skip 8 "Pa"8 -- "li"16 -- "la"8. "fā"8 -- "we."8 \skip 16 \skip 16 "Ai,"8
  \skip 8. \skip 16 \skip 16 "pa"16 -- \skip 8 "li"8 -- "la."16 \skip 16 \skip 8. \skip 16
  \skip 8 "Pa"8 -- "li"16 -- "la"8. "fā"4 -- "we."8 \skip 8
  "Ai,"8 \skip 8 \skip 16 "pa"16 -- "li"8 -- "la."8. \skip 16 "Kin"8 \skip 8
  "nek"4 -- "sus,"4 \skip 8 \skip 8 "ki"8 -- "nos"8
  "nek"4 -- "sus."8 \skip 8 \skip 8 "Ni"8 \skip 16 "e"8 -- "len"16
  \skip 8 "o"8 -- "mi,"4 "nek"8. -- "sus"16 \skip 8 "bū"8 --
  "o"8 -- "rin."8 "Bū"4 -- "o"8 -- "rin"4 "Bū"8 --
  "o"4 -- "rin"4 "che"4 -- "tib"4
  "vel"16 -- "jzhė"16 -- "row"16 -- "ya"16 "Aa"16 \skip 8. \skip 4 \skip 4
  \skip 1
  \skip 4. \skip 16 "wa"16 \skip 4 "aa"8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4.
  \skip 8 \skip 8 "ē"8 \skip 8 \skip 8 \skip 16 \skip 16 \skip 8 "Vers"8
  \skip 8 \skip 8 "ki"8 -- \skip 8 "nem"8 \skip 8 "et"8 -- "ni"8
  \skip 8 "bū"8 -- "o"8 -- "ri"8 -- "nun"4. \skip 8
  \skip 8 "e"8 -- \skip 8 "ni"8 -- "fe"4 -- "le"8 -- \skip 8
  "now"8 -- "ya"4 \skip 8 "lym."8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 "Aa"8
  \skip 16 \skip 8. \skip 2.
  \skip 8 \skip 16 \skip 16 \skip 8 \skip 8 "aa"8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 16 \skip 16 "Ha"8 \skip 8 "ha"8 \skip 16 \skip 8 \skip 16
  "ha"8. \skip 16 \skip 8 "ha"8 \skip 4 "ha"8 "ha"8
  \skip 8 \skip 8 "Me"8 -- "la"8 \skip 16 "ai"8. "ma…"16 \skip 8.
  "Ai"4 \skip 16 "la"8. \skip 4 \skip 16 \skip 16 \skip 16 \skip 16
  \skip 8 \skip 8 "Me"8 -- "la"8 \skip 16 "ai"8. "ma…"4
  "Thā"4 -- "tu"8 -- "sol"8 "o…"8 \skip 8 \skip 8 \skip 8
  \skip 8. \skip 16 "Me"8 -- "la"8 \skip 16 "ai"8. "ma…"8. \skip 16
  \skip 16 "Rô’tem"8. -- \skip 8 \skip 8 \skip 8 "bā…"8 \skip 8 \skip 8
  \skip 16 \skip 8 \skip 16 \skip 2 "Rô"4
  "tar"8. -- "zhe"16 -- \skip 8 \skip 8 "ow"8 -- "ya"4.
  \skip 1
  \skip 1
  \skip 1
  "Pe"16 -- "le"16 -- "na,"8 "ai"8. "pe"16 -- \skip 8 "le"8 -- \skip 8. "na."16
  \skip 8 \skip 4. "Pe"4 -- "le"4 --
  "na."8 \skip 8 \skip 8 "Pe"8 -- \skip 16 \skip 16 \skip 8 "le"4 --
  \skip 8 \skip 16 \skip 16 \skip 16 "na."8 \skip 16 \skip 4. \skip 8
  \skip 8 "Kin"4 \skip 16 \skip 16 "nek"4 -- "sus."4
  \skip 4 \skip 2.
  "Ki"8 -- \skip 8 "nos"4 "nek"4 -- "sus."4
  \skip 4 \skip 2.
  \skip 1
  \skip 1
  "Ki"8 -- "nos"4. \skip 16 "nek"8. -- \skip 4
  "sus."1
  \skip 2 \skip 8 \skip 4.
}
\new Staff \with { instrumentName = "Choir" shortInstrumentName = "Ch." } \absolute {
\clef "treble"
\key c \major
  \time 2/4 R2 |
  \time 4/4 R1 |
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
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  <a c'>8\mf <a c' f'>4. r4 <g c' e'>4~ |
  <g c' e'>2 c'8 r4. |
  R1 |
  r8 <d b d'>8 <d g b>8 r8 r8 <d g b>8 <d g b>8 r8 |
  R1 |
  <g c' e'>8 e'8 <c' e'>8 r8 r2 |
  R1 |
  <g b d'>8 r4. <g b d'>4 <a c'>8 <g b d'>8 |
  <f a c'>8 <f c' a'>8 f'8 r8 <f c' a'>8 <f c' a'>8 <f c' a'>4 |
  c'8 <c' e' c''>4.~ <c' e' c''>4 <c' e'>8 r8 |
  R1 |
  R1 |
  r4 <g b g'>8\p r8 r8 b8 r4 |
  <c' g'>8 r8 <g b g'>8 <a c'>8 <g b>8 <g c'>4 c'8 |
  r8 <b d' g'>8 d'8 r8 <b d' g'>4 r4 |
  R1 |
  r8 <c' f' a'>8 <f' a'>8 c'8 <c' f' a'>4 f'8 r8 |
  r2. <f c' d'>8 <f b d'>8 |
  r2 r8 <c' e'>8 r8 <g b d'>8 |
  r2. r8 a'8 |
  R1 |
  r2 <a c' c''>8 <g b d'>8 r4 |
  r8 c'8 <g b>4 r8 g8 r4 |
  <g c' f'>4 <g b>8 c'8 <g c'>8 <g b d'>4 <g b>8 |
  r8 <g b>8 b8 r8 <g b g'>8 <g b>8 r4 |
  R1 |
  R1 |
  R1 |
  R1 |
  r8 r16 d'16~\mp d'8 g'16 d''16~ d''4. d''8 |
  e''2 d''2~ |
  d''16 r16 g4.~\f g2 |
  r4 r16 c''8 a'16~ a'8. a'16 b'16 c''16 b'16 a'16~ |
  a'16 c''8.~ c''8. b'16~ b'16 g'16 f'8 e'8 e'16 d'16 |
  e'8 d''8 b'4~ b'16 r16 r4. |
  R1 |
  R1 |
  R1 |
  R1 |
  r4. <c' e' a'>8\mp r8 <c' e' b'>8 <f a c'>8 r8 |
  <c' e' g'>8 <g e'>8 <c' e'>8 r8 r2 |
  r2 g'8 r4. |
  d''8 r4. r2 |
  r8 b8 <b d' g'>8 <b g'>8 r4 b8 r8 |
  <g b>8 <f c'>8 f8 <f c' e'>8 r2 |
  R1 |
  r8 b8 r8 <c' e'>8 c'8 b8 r8 b8 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  g'4 b8 r8 r2 |
  r8 c'8 <g b d'>8 <a c' e'>8 a8 <g b d'>4 <g d'>8 |
  r8 <g b d'>8 <b d' g'>8 r8 <b d' g'>8 <g b g'>8 r4 |
  R1 |
  r8 <c' f' a'>4 r8 <c' f' a'>8 r4. |
  r8 e'8 r2 c'8 b8 |
  r2 fis8 c'8 c'8 b8 |
  R1 |
  r2. r8 <g c'>8 |
  <a c'>8 b8 <g c'>4 <a c'>8 <g b>8 g4 |
  c'4 <d g b>8 r8 r2 |
  r4 <g b>8 a8 g2 |
  R1 |
  R1 |
  r2 <a c'>8 r4. |
  R1 |
  <f a c'>8 <a c'>8 <g a c'>8 <a c'>8 <f a c'>8 <a c'>8 <a c'>8 <a c'>8 |
  <a c'>8 e'8 <a c'>8 c'8 <f a c'>8 <a c'>8 r4 |
  r2 <f a c'>8 r8 g8 r8 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2 b'8.\mf e''16~ e''4 |
  c''1 |
  r4 <c' g'>8 r8 <g b g'>8 r8 <g b d'>4 |
  <g b d'>8 <g b d'>8 <g b d'>8 <b d'>8 <e c' g'>4 <g b g'>8 g'8 |
  <f c' f'>4 c'8 r8 <f c' a'>8 <f a g'>8 <a g' a'>4 |
  <a g' a'>8 <g b d'>8 c'8 r8 r8 <b g'>8 g'8 r8 |
  g'8 r8 b'8 r8 r2 |
  r4. b'8~ b'8 g'8 g'8 g'8 |
  c''8 b'8 c''4~ c''8 r4. |
  r2 <c' f'>8 c'4 r8 |
  r8 g'4.~ g'4 <c' g'>8 g'8 |
  r4 c''4\p c'4 <c g'>8 c8 |
  <d g>4 <d' g'>4 c'2 |
  <d' f' a'>4 a'4 <c' e'>8 c'8 <c' g'>4 |
  <c' c''>8 c'8 <c' c''>8 c'8~ c'2~ |
  c'4. c'8~ c'4 b8 r8 |
  R1 |
  R1 |
  r2 r8 b8 c'4 |
  c'8 r4. c'8 r8 c'8 b8 |
  r8 c'4. r8 b8 c'8 r8 |
  <c' f'>8 g8 r8 c'8 r2 |
  c'8 r4. r2 |
  b8\mf r8 b8 r8 r8 g8 r8 g8 |
  a'8 b'4.~ b'8 c''8 b'8 c''8 |
  b'8. d''16 c''8 d''8~ d''8. e''16~ e''16 r16 r8 |
  r8 <g b d'>4 r8 <b d' g'>4 r4 |
  R1 |
  r8 <c' f' a'>4 <c e>8 <c' f' a'>8 a'8 r8 d''8~ |
  d''8 e'8 r2 <g c'>4 |
  r2 r8 c'8 c'8 b8 |
  r2 r8 <g c'>4 r8 |
  <a c'>8 b8 <g c'>4 b8 r8 g4 |
  <a c' e'>8 b8 <g c'>8 g8 <b f' a'>8 <b f'>8 <c' e' g'>8 <c' e'>8 |
  c'8 r8 b8 r8 r8 g'8 r4 |
  <b f'>8\p r8 <g b>8 <a c'>8 <g c''>4 <g d'>8 g8 |
  R1 |
  r2 r8 <a' e''>8 r4 |
  r2 g'8 r4. |
  R1 |
  R1 |
  r4 b8\f b8 g8 r4. |
  R1 |
  r2. r8 g'8 |
  c''8. d''16~ d''2.~ |
  d''16 d''8.~ d''8 c''8 d''8. e''16~ e''8 f''16 e''16 |
  d''8. e''16 d''16 c''16 d''8~ d''8 e''16 d''16 c''8 d''8~ |
  d''8 e''16 d''16 c''4~ c''16 d''8 e''16~ e''8 f'8 |
  e'4 r8 <g c' e'>8~ <g c' e'>8 <c' e' g'>8 <g c' e'>8 <c' e' g'>8 |
  R1 |
  r4. <g c'>8 r4 <a c'>8 r8 |
  <g c' c''>8\mp r8 r8 <c' f' a'>8 r8 <c' f' g'>8 r8 c'8 |
  r4 b8 <g b d'>8~ <g b d'>8 r8 <g c' a'>8 r8 |
  a'8 r4. r2 |
  r4 <d' f' g'>4~ <d' f' g'>8 r8 <b f'>8 r8 |
  <f' a'>8 r8 <c' f' a'>8 r8 <d' a'>8 e'8 <c' g'>8 c'8 |
  r4 <c' e' g'>8 <c' e'>8~ <c' e'>8 r8 <c' e'>8 r8 |
  r4 f'8 e'8 r8 c'8 r8 c''8 |
  d''4. g'8~ g'8. r16 <c' f'>8 r8 |
  f'8 r8 <b f' g'>8 <a f'>8 r2 |
  R1 |
  R1 |
  R1 |
  r2. r8 r16 f'16~ |
  f'8 c''4.~ c''8 <f c''>8 <c' f'>4~ |
  <c' f'>8 r8 r8 <c' f'>8 r4. e'8~ |
  e'4 r4 <e' g'>4 g'8 r8 |
  r8 c'4 r8 c'4 c'8 r8 |
  R1 |
  r8 <g b>8 <g b d'>8 r8 <g b d'>8 r8 <g b d'>8 r8 |
  R1 |
  R1 |
  R1 |
  r8 <c' g'>8 r4 <c' e' g'>8 r4. |
  <b d' g'>1 |
  <b d' g'>2~\mf <b d' g'>8 r4. |
\bar "|."
}
\new Lyrics \lyricmode {
  \skip 2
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
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 8 \skip 4. \skip 4 \skip 4
  \skip 2 \skip 8 \skip 4.
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 8 \skip 4. \skip 4 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 4. \skip 4 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 4
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 2. \skip 8 \skip 8
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 2. \skip 8 \skip 8
  \skip 1
  \skip 2 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 4 \skip 8 \skip 8 \skip 4
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 8 \skip 16 "Oo"16 \skip 8 \skip 16 \skip 16 \skip 4. "Aa"8
  \skip 2 \skip 2
  \skip 16 \skip 16 \skip 4. \skip 2
  \skip 4 \skip 16 "Aa"8 \skip 16 \skip 8. \skip 16 \skip 16 \skip 16 \skip 16 \skip 16
  \skip 16 \skip 8. \skip 8. \skip 16 \skip 16 \skip 16 "ē"8 \skip 8 \skip 16 \skip 16
  \skip 8 "u"8 \skip 4 \skip 16 \skip 16 \skip 4.
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 4. \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 2 \skip 8 \skip 4.
  \skip 8 \skip 4. \skip 2
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 1
  \skip 8 \skip 4 \skip 8 \skip 8 \skip 4.
  \skip 8 \skip 8 \skip 2 \skip 8 \skip 8
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 2. \skip 8 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 8 \skip 8 \skip 4
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 4 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 1
  \skip 2 \skip 8 \skip 4.
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 1
  \skip 2 "Aa"8. \skip 16 \skip 4
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 4. "Za’jel,"8 \skip 8 \skip 8 \skip 8 "lym’mar"8 --
  \skip 8 \skip 8 "jong."4 \skip 8 \skip 4.
  \skip 2 \skip 8 \skip 4 \skip 8
  \skip 8 \skip 4. \skip 4 \skip 8 \skip 8
  \skip 4 \skip 4 \skip 4 \skip 8 \skip 8
  \skip 4 \skip 4 \skip 2
  \skip 4 \skip 4 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 4. \skip 8 \skip 4 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 2 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 4. \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 4. \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 8 \skip 4. \skip 2
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 "Aa"8
  \skip 8 \skip 4. \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8. \skip 16 \skip 8 "ai"8 \skip 8. \skip 16 \skip 16 \skip 16 \skip 8
  \skip 8 \skip 4 \skip 8 \skip 4 \skip 4
  \skip 1
  \skip 8 \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 2 \skip 4
  \skip 2 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 2 \skip 8 \skip 4 \skip 8
  \skip 8 \skip 8 \skip 4 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 1
  \skip 2 \skip 8 \skip 8 \skip 4
  \skip 2 \skip 8 \skip 4.
  \skip 1
  \skip 1
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 4.
  \skip 1
  \skip 2. \skip 8 "O"8
  \skip 8. \skip 16 \skip 2.
  \skip 16 "oo"8. \skip 8 \skip 8 \skip 8. \skip 16 \skip 8 \skip 16 \skip 16
  \skip 8. \skip 16 \skip 16 \skip 16 \skip 8 \skip 8 \skip 16 \skip 16 \skip 8 "oo"8
  \skip 8 \skip 16 \skip 16 \skip 4 \skip 16 \skip 8 \skip 16 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 4. \skip 8 \skip 4 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 4. \skip 2
  \skip 4 \skip 4 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 4 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 "Ai"8
  \skip 4. \skip 8 \skip 8. \skip 16 \skip 8 \skip 8
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 2
  \skip 1
  \skip 1
  \skip 1
  \skip 2. \skip 8 \skip 16 "Mm"16
  \skip 8 \skip 4. \skip 8 \skip 8 \skip 4
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 4. \skip 8
  \skip 4 \skip 4 \skip 4 \skip 8 \skip 8
  \skip 8 \skip 4 \skip 8 \skip 4 \skip 8 \skip 8
  \skip 1
  \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8 \skip 8
  \skip 1
  \skip 1
  \skip 1
  \skip 8 \skip 8 \skip 4 \skip 8 \skip 4.
  \skip 1
  \skip 2 \skip 8 \skip 4.
}
>>
\new StaffGroup <<
\new Staff \with { instrumentName = "Descant" shortInstrumentName = "Dsc." } \absolute {
\clef "treble"
\key c \major
  \time 2/4 R2 |
  \time 4/4 R1 |
  r2. f''4~\ff |
  f''8 g''8 r2 b''16 r16 r8 |
  r8 e''8 r4 r8 g''16 g''16 a''8 g''8 |
  b''16 a''16 g''16 g''16 a''16 b''16 g''16 g''16 a''16 b''16 g''16 g''16 <a'' b''>16 a''16 g''8 |
  <g'' b''>8 e''8 g''4 r2 |
  R1 |
  R1 |
  R1 |
  R1 |
  r8 r16 a16\mf f'8 b'16 <a a'>16 g'8 b'16 a16 <a a'>16 g'16 g'8 |
  b'8 b'16 <a a'>16 <f' a'>8 b'16 <a a'>16 g'8 b'16 <c' c''>16 f'16 d'16 <c' c''>16 <a a'>16 |
  g'8 b'16 a'16 f'8 b'16 <a a'>16 g'16 a'16 b'16 <c' c''>16 c''16 b'16 a'8 |
  b'16 c''16 b'16 c''16 <d' d''>16 <c' c''>16 b'16 a'16 b'16 a'16 g'16 a'16 f'16 g'16 c''16 d''16 |
  g'16 g'16 <g' b'>16 a'16 b'16 c''16 <g' b'>16 a'16 b'16 c''16 <g' b'>16 a'16 b'16 c''16 b'16 a'16 |
  b'16\ff c''16 b'16 <a' a''>16 <b' g''>16 c''16 <b' b''>16 <a' a''>16 <b' b''>16 c''16 d'''16 c''16 <b' b''>16 <d'' d'''>16 <c'' c'''>16 b'16 |
  <c'' c'''>16 <d'' d'''>16 e''16 <d'' d'''>16 <e'' e'''>16 b'16 <c'' c'''>16 <b' b''>16 <c'' c'''>16 b'16 <a' a''>16 g''16 g''16 g''16 <a' a''>16 b'16~ |
  b'16 <c'' c'''>16 c''16 d''16 e''16 <d'' d'''>16 c''16 b'16 c''16 b'16 f''16 <f' f''>16 <e'' e'''>16 c''16 a'8 |
  g'8 r4. r2 |
  r2 r8 f''8 e''8 f''8 |
  b'8 r4. b16 r16 r8 b'16 r16 r16 b'16 |
  b'16 c''16 <b b'>16 a'16 b'16 c'16 <b b'>16 a'16 <b b'>16 b'16 c''16 d''16 e''16 d''16 c''16 a'16 |
  <g' b'>8 b'8 c''8 b'8 a'16 g'16 r8 <f' f''>16 g'16 b'8 |
  <d' d''>16 g'16 b'16 g'16 f''16 b'16 b'16 b'16 d''16 g'16 g''16 f''16 <e' e''>16 d''16 c''16 g'16 |
  d'8 g'16 g'16 <f' g'>16 g'16 g'16 g'16 a'16 g'16 g'16 <g g'>16 f'16 g'16 b'16 g'16 |
  <d' d''>16 g'16 g'16 g'16 f'16 <b' g''>16 b'16 g''16 a''16 <g' g''>16 g''16 f''16 e''16 d''16 c''16 <g g'>16 |
  b'8. r16 r2. |
  r4 d''2.\p |
  R1 |
  R1 |
  R1 |
  r4. d'16 r16 r2 |
  r4. g'8 r8 c'16 r16 r4 |
  r2 c''8 c''8 c''8 c''8 |
  r8 b'8 r2. |
  g'8 r8 r8 g'8 g'8 r4. |
  r4. c''8 c''8 <a' c''>8 a'4 |
  R1 |
  g'8 r8 r8 b'8 b'8 r4. |
  g'8 r4. r2 |
  c''4 a'8 r8 r2 |
  c''4 <g' e''>8 <e' g'>8 r2 |
  d''4 g'8 a'8~ a'8 g''4 g'8 |
  r8 a''4 b'8 a'4 r4 |
  r8 r16 c''16~ c''4 r16 a'16 r8 r8 g'8~ |
  g'8 r4. <a' c''>4 r4 |
  b'8 r4. r2 |
  r2. g'8\mp r8 |
  a'8 r4. r4. c''16 r16 |
  R1 |
  c'8 r8 g'8 r8 <c' e'>8 r4. |
  r2. r8 g'8 |
  r8 a'16 r16 r4 c'8 r8 <f' a'>8 r8 |
  R1 |
  d''8 f''8 c''4 c'8. g'16~ g'8 c''16 c''16 |
  <f' a'>8\f r8 r8 g'8 b'8 a'16 b'16 r4 |
  <g d'>8 b'8 g'8 r8 r4 <b' b''>8 g''16 b'16 |
  d''8 <g' g''>16 g'16 f''16 <g' g''>16 g''8 g''16 <g' g''>16 g''16 f''16 e''16 d''16 c''16 a'16 |
  <b' b''>8 a''8 b''8 g'16 g''16 a''16 b''16 g'16 g'16 b''8 g''16 <g' g''>16 |
  b''16 <a' a''>16 <g' g''>8 b''8 g''16 g'16 g''16 g''16 <g' g''>16 f''16 e''16 d''16 c''16 a'16 |
  <b' b''>16 <d'' d'''>16 <b' d''>16 <g' b'>16 <b' d'''>16 d''16 <c'' c'''>16 b''16 b''16 b'16 <b' b''>16 <b' d''>16 <b' b''>16 b'16 c'''16 d'''16 |
  <b' b''>16 d''16 b'16 b'16 <b' b''>16 b'16 <c'' c'''>16 d'''16 <b' b''>8 <b' b''>16 b'16 <c'' d''>16 d''16 c''16 b'16 |
  <e' a'>8 b'16 d''16 <c'' e''>8 g'16 <c'' e''>16 d''8 c''16 b'16 b'8 <b' d''>16 d''16 |
  a'8 d''8 b'8 b'16 b'16 b'16 b'16 c''16 b'16 b'16 c''16 b'16 b'16 |
  b'8 b'16 <a' b'>16 b'8 g'8 b'16 r16 r8 b'8 b'8 |
  <g' b'>8 d''16 b'16 a'8 b'8 a'16 r16 r8 <d' g'>8 r8 |
  g'8 b'16 <g' b'>16 f'8 g'16 d'16 <f' g'>8 b'16 <g' d''>16 f''16 g'16 <g' g''>16 <g' g''>16 |
  <d' d''>16 g''16 <g' g''>16 g'16 <f' f''>16 g'16 g''16 g'16 a''16 <g' g''>16 a''16 b'16 c'''16 b''16 a'16 g'16~ |
  g'16 g'16 r4. r2 |
  R1 |
  c''4 c''8 r8 r2 |
  R1 |
  <g' c''>8\mf r4. c''8 c''8 e''4~ |
  e''4. r8 r4 d''8 c''8 |
  g'8 r8 b'8 b'8 c''8 d''8 b'8 r8 |
  d''16 r16 r8 d''8 d''16 r16 r8 d''8 a'8 b'8 |
  r4 f'8 r8 r8 a'8 a'8 c''8 |
  <a' c''>8 c''8 c''8 r8 d''8 <a' c''>4 c''8 |
  c''8 c''8 c''8 r8 r8 c''8 r8 c''8 |
  r8 c''8 c''8 b'8~ b'8 c''8 b'8 c''8 |
  d'8 <d' a'>16 a'16 a'8 a'8 <a' d''>8 d''8 <a' d''>8 d''8 |
  a'8 a'16 a'16 fis'8 a'8 r8 a'8 <a' d''>8 d''8 |
  <g' c''>8. g'16 r8 c''8 g'4 e''4 |
  c''8 r8 <g' a'>8 a'8 c''8 <c'' c'''>16 c''16 c'''4 |
  c''4 c''8 g''8 g'8 r8 a'4 |
  g'16 <e' a'>16 r8 g'8 r8 a'8 r8 r8 e''16 b16 |
  d''4 c''4 r8 d'8 d'16 r16 r8 |
  b'16\p r16 r16 b'16 r8 d''8 g'8 b'16 r16 r8 r16 g'16 |
  c'8 r4. r4 <c' f'>8 r8 |
  r8 r16 a'16 f'8 a16 r16 r2 |
  c''2 c''16 r16 r4. |
  r8 c''8 g'16 r16 r8 r4. g'8 |
  c''8 <a' c''>16 r16 r4 r8 c''16 c''16 f'8 r8 |
  r4 a'8. c''16 r8 r16 c''16 r8 c''8 |
  f'16 r16 r8 c''8. c''16 r8 r16 c''16 r4 |
  a'16\mf a'16 r4. c''8 c''16 c''16 r8 c''8 |
  b'4 b'16 b'16 r8 b8 g'8 b'8 g''8 |
  g''4 <b g'>16 g16 <c' g'>16 g16 g'16 g16 <c' c''>16 g'16 b'8 c'8 |
  b'8 b'16 r16 r2 b16 r16 r8 |
  b'8 r8 <g g'>8 g'16 r16 r4 g'8 r8 |
  a'8 a'16 a'16 r8 a'16 a'16~ a'16 r16 r8 a'8 a'8 |
  a'8 r8 a'8 r8 r8 a'8 e'8 e'8 |
  g'8. g'16 g'8 g'8 g'8 r8 g'8 g'8 |
  <c' g'>8 c''8 g'8 <g' c''>8 g'8 c''8 <g' c''>8 g'8 |
  c''8 c''16 c''16 c''8 c''8 <a' c''>8 c''8 <a' c''>8 c''8 |
  <f' a'>8 c''8 f'8 c''16 c''16 d''8 <c'' d''>8 d''8 g'8 |
  <d' g'>8 r4. r4 g'8 g'16 r16 |
  r2 g'8 r4. |
  c''8 c''8 c''8 c''8 c''8 c''16 c''16 f'8 c''8 |
  <g' c''>4 c''8 c''8 c''8 c''8 c''8 g'16 c''16 |
  c''8. c''16 f'8 c''16 c''16 c''8 g'16 c''16 <f' c''>8 c''16 c''16 |
  <g' c''>8 <g' c''>16 c''16 c''8 c''16 c''16 c''8 c''16 c''16 c''16 g'16 c''8 |
  <f' g'>8 c''8 b'8 b'16 c''16 e''8 f''16 g'16 e''8 c''16 g'16 |
  d'''8 c''16 c''16 <b' b''>8 <c'' c'''>16 g'16 <b' b''>16 f'16 c''16 <e' g'>16 b''8 <g' c''>8 |
  <b' d''>8. <g' b'>16 g'8 b'16 g'16 g'8 b'8 g'8 b'8 |
  d''8 g'16 g'16 b'8 g'16 g'16 <g' b'>8 g'8 b'16 g'16 g'16 g'16 |
  c''8 f'16 g'16 g'16 a'16 g'16 g'16 a'8 r8 c''8 g'16 g'16 |
  g'8 g'16 g'16 <g' c''>8 g'16 g'16 <g' c''>8 g'16 g'16 <a' c''>8 g'16 g'16 |
  c''8 g'16 g'16 g'16 <c' g'>16 <g' c''>16 g'16 g'16 g'16 g'16 g'16 c''8 c''16 g'16 |
  c''16 g'16 <g' c''>16 c''16 g'16 g'16 c''16 g'16 g'16 g'16 g'16 g'16 g8 <g' c''>16 g'16 |
  g'16 g'16 g'16 g'16 b'16 g'16 b'16 b'16 g'16 g'16 <g' b'>8 b'16 b'8 g'16 |
  d'16 g'16 g'16 g'16 g'16 g'16 b'16 d''16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 |
  g'16 g'16 g'16 g'16 g'16 g'16 c''8 g'8 b'16 g'16 g'16 g'8 <g' c''>16 |
  g'16 g'8 g'16 g'16 g'16 g'16 g'16~ g'16 g'16 g'8 b'16 g'16 d''16 g'16 |
  a'8 c''16 a'16 <c'' g''>16 a'16 a'8 d''8 a'8 a'8 c''8 |
  <a' c''>8 c''16 c''16 <a' c''>8 c''8 d''4 <g' c''>8 d'8 |
  g'16 g'16 c''16 g'16 c''16 g'16 c'16 c'16 c''8 g''16 g'16 c''8 g'8 |
  e''8. g'16 g''8 c''16 g'16 <c'' e''>16 g'8 g'16 r8 c''16 g'16 |
  <b' d''>16 g'16 g16 g'16 g'16 g'16 g'16 g'16 <g' d''>16 g'16 <d' g'>16 g'16 g'16 g'16 g'16 <d' g'>16 |
  g'16 g'16 g'16 g'16 g'16 g'16 <g' b'>16 <b d'>16 <g' b'>16 <d' g'>16 <g' b'>16 g'16 d'16 <d' g'>16 b'16 <d' g'>16 |
  g'16 g'16 <d' g'>16 g'16 g'16 g'16 <d' g'>16 g'16 b'16 g'16 g'16 g'16 g'16 g'8 g'16 |
  g'16\f g'16 g'16 <d' g'>16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 |
  <g' c''>16 a'16 a'16 <c' a'>16 <f' c''>16 a'16 a'16 <f' a'>16 <f' a'>16 <f' a'>16 a'16 <g' a'>16 <a' c''>16 <a' c''>8 d'16 |
  g'16 <f' a'>16 <a' c''>16 a'16 <f' c''>16 a'16 a'16 a'16 c''16 a'8 a'16 a'16 a'16 <d' g'>16 g'16 |
  g'16 c''16 g'16 c'16 <g' c''>16 c''16 c''16 <g' c''>16 g'16 <g' c''>16 c''16 c''16 c''16 <g' c''>16 c''16 <e' g'>16 |
  g'16 g'16 g'16 g'16 <g' c''>16 c''16 <e' c''>16 c''16 c''16 <e' c''>16 c''8 c''16 g8 c''16 |
  <g g'>16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 g'16 |
  g'16 g'8 g'16~ g'16 g'16 <g' d''>16 g'16 <g' e''>16 g'16 <g' f''>16 g'16 g'16 r16 r16 g'16 |
  g'16 r16 r8 r16 d'8 d'16~ d'16 d'8 d'16 b'8 g'16 g'16 |
  b'8 r8 g'8 b'8 g'8 b'8 <g' b'>8 g'8 |
  <f' c''>16 a'16 r8 <a' c''>8 <a' c''>16 a'16 g'8 c''8 g'8 <a' c''>16 a'16 |
  a'16 f'16 <a' c''>16 <g' a'>16 d''16 f'16 c''16 c''16 <g' c''>16 a'16 c''16 a'16 a'16 e'16 <a' c''>16 c'16 |
  g'16 g'16 c''16 g'16 r8 c''8 c''16 c''16 c''16 r16 r8 c''16 r16 |
  r16 g'16\mp g'16 c''16 c''8 c''8 c''16 g'8 c''16 c''16 c''16 c''8 |
  c''16 g'16 c''16 c''16~ c''16 c''8 c''16~ c''16 c''16 <g' c''>8 c''16 r16 r16 c''16 |
  c''8 c''16 a'16 c''8 a'8 g''8 c''8 a'8 r8 |
  g'8 r8 a'16 r16 r8 r4 a'16 r16 r8 |
  g''8 r8 a'8 a''8 <g' a'>8 g'16 g'16 a'8 r8 |
  b'4 b'16 g'16 b'8 b'8 b'8 b'8 b'8 |
  b'8 b'8 b'8 b'8 b'8 b'8 b'8 b'8 |
  a'8 r8 a'8 d'8~ d'16 r16 r4. |
  a'16 r16 r8 r8 c''8 a'16 r16 r8 c''8 <g' c''>8 |
  c''8 c''16 r16 r16 g'16 r8 r16 g'16 r4. |
  r2 r8 c''16 r16 r8 c''8 |
  a'16 r16 r16 g'16 r2. |
  a'16 a'16 r8 a'16 a'16 c''16 r16 r8 c''8 c''16 c''16 r8 |
  d''8 b'16 a'16 a'16 g'16 r8 b'16 g'16 a'16 a'16 <a' c''>16 g'16 <a' b'>16 r16 |
  r8 b'16 r16 r8 d''8 b'16 r16 r4. |
  c''8 a'16 r16 r8 a'16 r16 r8 d''4 c''16 r16 |
  r4. r16 g'16 a'8 <d' g'>8 g'16 c''16 g'8 |
  c''8 c''8 c''16 r16 r16 c''16 r8 r16 <g' c''>16 g'16 g'16 <g' c''>8 |
  g'8 g'16 c''16 g'8 g'16 g'16~ g'16 g'16 g'8 c''16 g'16 r8 |
  c''16 a'16 a'16 c'16 a'16 a'16 a'16 a'16 c''16 a'16 c''16 a'16 <a' c''>16 a'16 <a' c''>16 a'16 |
  a'16\mf a'16 c''16 a'16 a'16 <a' c''>16 a'16 a'16 c''16 a'16 a'16 a'16 c''16 a'16 a'16 a'16~ |
  a'16 c''8 g'16 b'8 <d' g'>16 d'16 r8 r16 a'16~ a'16 d'16 a'16 a'16~ |
  a'16 a'16 r8 b'8 r8 r16 g'16 r4. |
  <a' c''>16 a'16 a'16 a'16 <f' a'>16 a'16 f'16 r16 r8 c''16 c''16 c''8 c''8 |
  c''16 c''8 c''16 c''8 c''16 c''16 c''16 c''16 r8 c''16 r16 r8 |
  c''16 r16 r8 c''16 r16 r8 r8 c''16 r16 r16 c''8 c''16 |
  r4 c''16 c''16 g'16 r16 r2 |
  c''16 a'16 c''8 d''8. r16 r2 |
  R1 |
  g'16 r16 r8 f''16 r16 r8 d''8 r8 f''16 r16 r8 |
  r4 f''8 g''8 g''16 r16 r8 e'16 r16 r8 |
  r8 g''8 <f' f''>16 r16 r8 r4 <f' f''>8 d''16 r16 |
  r8 d''8 f'8 d''16 r16 r4 f'8 c'8 |
  R1 |
  R1 |
  R1 |
  R1 |
  b'1~ |
  b'2 g'8 r8 r8 g'8 |
  b'1~ |
  b'2. d''16\mp d'16 r8 |
  <g' c''>1~ |
  <g' c''>4. r8 r2 |
  b'1~ |
  b'8 r4. r2 |
\bar "|."
}
\new Staff \with { instrumentName = "Guitar" shortInstrumentName = "Gtr." } \absolute {
\clef "treble_8"
\key c \major
  \time 2/4 r4 d'8\f a'16 d'16 |
  \time 4/4 d'8 a'16 d'16 d'8 a'16 d'16 d'8 a'16 d'16 d'8 a'16 d'16 |
  d'8 a'16 d'16 d'8 a'16 d'16 d'8 a'16 d''16 <d a'>8 a'16 d'16 |
  d'8 <d a'>8 <d d' a'>8 a'8 d'8 <d a'>16 d'16 <d' d''>16 d'16 <d d' a'>8 |
  <d d' a'>8 <d' g' a'>8 <a d' g' a'>8 d'8 <a a'>8 <a g'>8 <a d' a'>8 <d' g' a'>8 |
  <d a d' a'>8 <a d' a'>8 <d a d' a'>8 <d d' g' a'>8 <d a d' a'>8 <a d' g' a'>8 <a d' a'>8 <a d' g' a'>8 |
  <a d' g' a'>8 <a d' g' a'>8 <a d' g' a'>8 d'8 <a d' g' a'>8 <a d' g' a'>8 <d a d' g'>8 <d a d' a'>8 |
  <a d' g' a'>8 <d a d' a'>8 <d a d' g'>8 <d a d' a'>8 <d a d' g'>8 <a d' g' a'>8 <d a d' g'>8 <d a d' a'>8 |
  <d a d' g'>8\mp <d a d' g'>8 <d a d' g'>8 <d d' g' a'>8 <d' a'>8 r8 d'8 r8 |
  r2. r16 <g, b>8.~ |
  <g, b>2~ <g, b>8 g'4~ g'16 r16 |
  <g, d g b>8 <g b>8 <g, d g b>8 <g, d g b>8 <g, d g d'>8 <g, d g b>8 <g, d g>8 <g, d g b>8 |
  <g, d g b>8 <g, g b>8 <g, d g>8 <g, g>8 <g, d g>8 <g, d g b>8 <g, d f g>8 <g, a>8 |
  <g, d g b>8 <g, g b>8 <g, d g>8 <g, g b>8 <g, d g>8 <g, d b>8 <g, d g>8 <g, d g>8 |
  <g, d g b>8 <g, g b g'>8 <g, d>8 <g, g b>16 a16 <g, g>8 g8 <g, f g>8 <g, d a c'>16 d16 |
  <g, d g b>8 <g, d g b>8 <g, g b>8 <g b>16 a16 <g, d g b>16 c'16 <g b>16 a16 <g, g b g'>8 <g, g b d'>16 a16 |
  <g, d g>8 <g b d'>16 a16 <d g d'>8 <g b d'>16 d'16 <d g d' g'>16 c'16 <g d'>8 <d g b g'>8 <g, d g a>8 |
  <g, f g c'>8 g8 <g, f g g'>8 <g, g g'>8 <g, g c' g'>8 <g, g g'>8 <g, g>8 <g, g a g'>8 |
  <g, f g g'>8 <g, g g'>8 <g, g g'>8 <g, g g'>16 <b g'>16 <g c' g'>16 b16 <g, g f' g'>8 <g e' g'>8 g8 |
  <g b d' b'>8 <g' b'>16 <g' b'>16 g'8 <g' b'>16 <g' b'>16 g'8 <g' b'>16 <g' b'>16 g'8 <g' b'>16 <g' b'>16 |
  g'8 <g' b'>16 <g' b'>16 g'16 g'16 <g' b'>16 <g' b'>16 g'16 g'16 <c' f' a'>16 f'16 <e' g' a'>8 <g c' f' g'>16 g'16 |
  <d g b d'>8 <g d' g' b'>16 <g g' b'>16 <g d' g' b'>16 g'16 <g d' g' b'>16 <g b g' b'>16 <g g' b'>16 g'16 <b g' b'>16 <g b g' b'>16 <g g'>16 g'16 <g b g' b'>16 <g g'>16 |
  <g, g d' g'>8 <g g'>16 d'16 <g g'>8 <g d' g'>16 d'16 <g g'>16 <g g'>16 <g g'>8 <g, e g>8 g8 |
  <d g b d'>16 g'16 <d g b d'>16 <g d' g'>16 <g g'>16 g'16 <g b d' g'>16 <d g d' g'>16 <g d' g'>16 <g b'>16 <g b g' b'>16 <d g g' b'>16 <f g'>8 <g b d' g'>16 <g d' g' b'>16 |
  <g g' b'>8 <g b g'>16 <g d' b'>16 <f g>16 g'16 <g b d' g'>16 <g d' g'>16 <g d'>16 g16 <g d'>16 <g d' g'>16 e8 <d g g'>16 <g d'>16 |
  <g g'>16 <g g'>16 <d g>16 g16 f16 g16 <g d'>16 <g d'>16 a8 g16 g16 f8 <g d'>16 g16 |
  g8 <g d'>16 <g d'>16 f8 <g d'>16 g16 <g d'>8 <g d'>16 <d' g'>16 <e g g'>8 g8 |
  g16 r16 r4. r8 r16 d16 r4 |
  r4 g8\p r8 r2 |
  <f c' f'>1 |
  <g c'>8 g16 g16 r8 <g c' g'>16 g16 r8 g16 <g g'>16 r8 r16 g'16 |
  <g, g d'>4. d'16 r16 r8 d'16 g16 r8 d'16 <g d'>16 |
  r8 <d g d'>16 <d g d'>16 r8 g16 <d g d'>16 r8 <d' g'>16 d16~ d8 <g d'>8 |
  <f, c f c'>8 <c f>16 <c f>16~ <c f>8 f16 <c f>16 <c f c' f'>8 <c f'>16 <c f c'>16 <c e g e'>8 e'8 |
  c'8 e'8 c'8 <c' e'>8 c'8 c'16 c16 <c c'>8 <c' e'>16 c16 |
  <d g b d'>8 <d g d' g'>16 <d g>16 r8 <d g d' g'>16 d16 r8 <d g d' g'>16 d16 <d g>8 <d g d' g'>16 d16 |
  <d g>8\mf d16 <d g>16 <d g d'>8 <d g d'>16 <d g>16 <d g d'>8 <d g d' g'>16 <d g>16 <d f>8 <d g d' g'>16 <d g d'>16 |
  <c f a c'>8 <c f c' f'>16 <c f c'>16 <f f'>8 <c f c' f'>16 <c c'>16 <f c' f'>8 <c c' f'>16 <f c' f'>16 <f f'>8 <c f c' f'>16 <c c'>16 |
  <c g c' e'>8 g16 <c' e' g'>16 g8 <g c' e' g'>8 <g c' e' g'>8 <g c' e' g'>8 <g c' e' g'>8 <g c' e' g'>16 c'16 |
  <d g b d'>8 <d g b d'>16 <d g d'>16 <d g d'>8 <d b d' g'>16 <d g>16 <d g b d'>8 <d g b d'>16 g16 <d g b d'>8 <g b d'>16 <d g>16 |
  <g b d'>8 <d g b d'>16 <d d'>16 <d g d' g'>8 <d g b d'>16 <b d' g'>16 <g b d' g'>8 <g b d'>16 <d g b d'>16 <d g>8 <d g b d'>16 d'16 |
  <f, f c' f'>8 c16 <c f>16 <c f c' f'>8 <c a c' f'>16 c16 <f c'>8 <c f a c'>8 c'8 <c f a>8 |
  <c e g c'>4 <c g c' e'>8 <g c'>8 <g c' e'>8 <c g c'>8 r8 <c c'>8 |
  <d a c' e'>4 d'16 r16 r8 r2 |
  R1 |
  R1 |
  r2 d4\p r4 |
  <g, d g b>8. d16 g'8 <d g'>16 <d g b g'>16 r8 <g g'>16 <g g'>16 g8 <d g d' g'>16 <d g g'>16 |
  d'8 <d g d' g'>16 <d g d' g'>16 <g d' g'>8 <d g d'>16 d'16 r8 <d g b d'>16 <d d'>16 d'8 <d d'>16 <d g b d'>16 |
  <c f a c'>8. <c f>16 r8 r16 f16 r8 c16 c16 r8 <c f c' f'>16 <f c'>16 |
  r8 <c' g'>16 <c' f'>16 c'8 <a c' f' a'>16 <f c'>16 c'8 <g c'>8 c'8 <f c' f'>16 <f c' f'>16 |
  r8 <g c' e' g'>16 <g c' e'>16 c'8 <g c' e' g'>16 <g c' e'>16 r8 <g c'>16 g16 <g c' e' g'>8 <g c' e' g'>16 g16 |
  r8 <g c' e' g'>16\mf <g c'>16 <g c' e'>8 <g c' e' g'>16 <g c' e'>16 <c' e' g'>8 <g c' e'>16 <g c'>16 c'8 <g c' e'>16 <g c' e'>16 |
  <a c'>8 <f a c' f'>16 <f c' f'>16 r8 <f a c' a'>16 <f c'>16 f'8 <f a c' f'>16 <f a c'>16 r8 <f a c' a'>16 <f a c' f'>16 |
  r8 <f a c' f'>16 <f c'>16 r8 <f a c' f'>16 <f a c'>16 r8 <f c' f' a'>16 <f a c'>16 c'8 <f a c' f'>16 <f a c'>16 |
  <f a c'>8 <f a c' a'>16 <f a c' f'>16 r8 <f a c' f'>16 <f a c' f'>16 r8 <f c' f' a'>16 <f a c' f'>16 <f a f' a'>8 <f c' f' a'>16 <f c' f' a'>16 |
  <f g c'>8 <c f a f'>16 <c f f' a'>16 c'8 <c f c' f'>16 <c f c'>16 r8 <c f g f'>16 <c f a f'>16 r8 <c f c' f'>16 <c f>16 |
  r8 <g, g b d'>16 g,16 <g d'>8 <g, g d' g'>16 <g b d' g'>16 d'8 <g, g b g'>16 <g d' g'>16 r8 <g b d'>16 <g b d' g'>16 |
  <g g'>8 <g d'>16 <g d' g'>16 <g d'>8 <g a d'>16 <g d' g'>16 <g d'>8 <g d'>16 <g d' g'>16 <g c'>8 <g d' g'>16 <a d' g'>16 |
  <g b d' g'>8 <g b d' g'>16 <g d' g'>16 <g b d'>8 <g d' b'>16 <g d'>16 <g d' g'>8 <g d'>16 <g d'>16 <g d' g'>8 <g d'>16 <g d'>16 |
  <g d' g'>8 <g b d'>16 <g d' g'>16 <g d'>8 <g d' b'>16 <g d'>16 g8 <g d'>16 g16 <g d'>16 g'16 <g c' g'>16 <g g'>16 |
  g8 <g d' g'>8 <g d' g'>8 <g d' g'>16 <g d' g'>16 <d g d' g'>8 <d g d' g'>16 g'16 <g d' g'>8 <d g g'>16 <d g d' g'>16 |
  <g g'>8 <d g g'>16 <g d' g'>16 <d g d' g'>8 <d g d'>16 <g d' g'>16 <d g d'>8 <d g b g'>16 <d d' g'>16 <d g d' g'>8 <d g a g'>16 <d g d' g'>16 |
  <d g d' g'>8 <d g d' g'>16 <g d' g'>16 <d g g' a'>8 <d g d' d''>16 <g, g g'>16 <g b d' g'>8 <d g d' g'>16 <d g g' a'>16 <d b d' g'>16 g'16 <d g b d'>16 <g d' g' b'>16 |
  <d g d' g'>8 <d g b d'>16 <g d' g' b'>16 <d g g'>8 <g b d' a'>16 <d g d' g'>16 <g, d g d'>8 <d g d' a'>16 <d g d' g'>16 <d g d' g'>8 <g, d g d'>16 <d g d' g'>16 |
  <d g b g'>8 <g, d g b>16 <d g d' g'>16 <d b>8 <d g b d'>16 <d g d' g'>16 <g b d' g'>8 <d g d' g'>16 <d g b g'>16 <d g d' g'>8 <d g b g'>16 <d d' g' b'>16 |
  <d g b d'>8 <d g b g'>16 <g b d' g'>16 <g d' f'>8 <d g b g'>16 <d g g' b'>16 <d d' f' a'>8 <d g b g'>16 <d g d' a'>16 <d g>8 <d g g' a'>16 <d g g'>16 |
  <g d'>8 <d g b d'>16 <d g b g'>16 r8 <d g b>16 <d g g'>16 r8 <g b d' g'>16 <d g d'>16 r8 <d g d' b'>16 g16 |
  <g b'>8 <g d' b'>16 <d g d' b'>16 r8 <d g d' b'>16 <g d'>16 g8 <d g d' g'>16 <g d' g'>16 <d' g'>8 <d g d' g'>16 g16 |
  <d g b d'>8 g16 <g d' g'>16 r8 <g d' g'>8~ <g d' g'>8 <g d' g'>4 <g d' g'>16 d'16 |
  r8 <g d'>16 g16 r8 <g d' g'>8~ <g d' g'>8 <g d' g'>8 r8 <g d' g'>8 |
  <f a c' f'>8 <f c' f'>16 <f, f f'>16 <f f'>8 <f a c' f'>16 <f c' f'>16 f8 <f a c' f'>8 <f c' f'>8 <f c' f'>8 |
  <f c' f'>8\f <f c' f' a'>8 f8 <f c' f'>16 f,16 <f c' f' a'>8 <f a c' f'>8 <f f'>8 <f a c' a'>8 |
  <c e g c'>8 <c g c' e'>16 <c c'>16 <g c'>8 <c e c' e'>8 <g c' e' g'>8 <c c' e' g'>16 <c c' e'>16 <g c' e' g'>8 <c g c' e'>16 <c g c' e'>16 |
  <g c' e' g'>8 <c g c' e'>16 <c c' e' g'>16 <g c' e' g'>8 <c g c' e'>16 <c g c' g'>16 <g c' e' g'>8 <c g e' g'>16 <c g c' e'>16 <g d' e' g'>8 <c g c' e'>16 c16 |
  <d g b d'>8 <d b d' g'>16 <g b d' g'>16 <d b d' g'>8 <g b d' g'>16 <g d' g' b'>16 <d g d' g'>8 <d g d' g'>8 <g b d' g'>8 <g b d' g'>16 <g, g d' g'>16 |
  <d g d' g'>16 d'16 <g b d' g'>16 <g d' g'>16 <g d'>8 <g b d' g'>16 <g g'>16 <g b d' g'>8 <g b d' g'>16 <g b d' g'>16 <d g d' g'>8 <g b d' g'>16 <g d' g'>16 |
  <f c'>8 f16 f16 <f a c'>8 <f a c' f'>16 <c' a'>16 <f c' f'>8 <f a c' f'>8 <f a c' f'>8 <f a c' f'>16 f16 |
  <f a c' f'>8 <f a c' f'>8 <f c' f'>8 <f a c' f'>8 <f c' f'>8 <f a c' f'>16 f16 c'8 <f a c' f'>8 |
  <g c' e' g'>8 <c g c' e'>16 c16 <c g c' g'>8 <c g e' g'>16 g'16 <c g c'>8 <c g c' g'>8 <c g'>8 <c g c' g'>16 c16 |
  <c g c' e'>8 <c g c' e'>16 g'16 <c g c' g'>8 <c g c' g'>8 <c g g'>8 <c b e' g'>8 <c g e' g'>8 <c g e' g'>8 |
  <c d g a>8 <d a fis'>8 <d a d' fis'>8 <d a d' fis'>8 <d a d' fis'>8 <d a d' a'>8 <d a d' fis'>8 <d a d' fis'>8 |
  <d a d' fis'>8 <d a d' fis'>16 <d d' fis'>16 <d a d'>8 <d a d' fis'>8 <d a d' fis'>8 <d a d' fis'>8 <d a d' fis'>8 <a d' fis' a'>8 |
  <c g c' e'>8 <c g c'>16 c'16 <c g c' e'>8 <c g c' e'>8 <c g c' e'>8 <c c' e'>8 <c g c' e'>8 <g c' e'>16 a16 |
  <c g c' e'>8\mp a16 <c g c' e'>16 <c g a c''>8 <c g c' e'>16 a16 <c g a c'>8 <c g c'>8 <c g c' e'>8 <c g c'>16 c'16 |
  <c g c' e'>8 g8 <c g a g'>8 c'16 g16 <c g c' e'>8 <c c'>16 <g c'>16 <c g c'>8 <g c'>8 |
  <g, c g c'>8 <g, g>16 c'16 <c g c'>8 <c c'>8 <c g c' e'>8 <c c'>16 c'16 <g c'>8 <c c'>16 <g, g>16 |
  <g, g b d'>8 <d g b>16 <d g d'>16 d8 <g b>16 <d g d'>16 r8 <d g>16 <d g>16 d8 <d g>16 <d g d'>16 |
  r8 <d g b>16 <d g>16 r8 <d d'>16 d16 r8 d'16 <d g d' g'>16 r8 <d g d'>16 <d g>16 |
  c8 <c f>16 <c f>16 <c c'>8 <c c' f' a'>16 <c a'>16 r8 <c c'>16 <c f f'>16 c8 <c c' f'>16 <c f>16 |
  <c f c'>8 <c c' f'>16 c16 c'8 <c f c' f'>16 f'16 r8 <c f>16 <f' a'>16 r8 f'16 f16 |
  g8 <g c' e' c''>16 <c' c''>16 r8 <g c' e' g'>16 <g c'>16 <g c' e'>8 <g c' e'>16 c'16 r8 <g c'>16 <g c'>16 |
  r8 <g c' e' g'>16 g16 <g c' g'>8 <g c' e' g'>16 <g c' g'>16 <g c' g'>8 <g c' e'>16 c'16 r8 <g c' e' g'>16 <g c'>16 |
  <f c'>8 <c' f' a'>16 <c' a'>16 r8 <c' f' a'>16 <c' f' a'>16 r8 <f c' f' a'>16 <f c' f'>16 r8 <c' f' a'>16 <c' f'>16 |
  r8 <c' f' a' c''>16 <c' f'>16 <f c'>8 <c' f' a' c''>16 <c' f' a'>16 c'8 f'16 <c' f'>16 r8 <c' f' a'>16 <f c' f' c''>16 |
  r8 <f f'>16 <f c' f'>16 <f c'>8 <c' f' a'>16 <c' f' a'>16 r8 <c' f'>16 <c' f' a'>16 c'8 <f c' f' a'>16 <f c' f' a'>16 |
  r8 <c f f'>16 <f c' f' a'>16 c'8 <f f'>16 f'16~ f'16 a'16 <c' f' a'>16 <f c' f'>16 r8 <c' f' a'>16 <f a'>16 |
  <g, g b d'>16 g8 g16 <b g'>16 <g b g'>8 <g b>16 g'16 g'8 <g b>16 <b g'>16 g'16 <g b d'>16 g16 |
  <g b d'>8 g16 <g b>16 d'16 r16 r16 <b g'>16 b8 g'8 <d' g'>16 g16 g16 g16 |
  <g b d'>8 <d b g'>16 <d b>16 d'8 <b g'>16 r16 r8 <b g'>16 r16 r8 <d b>16 <d b>16 |
  <g b d' g'>8\f b8 r8 <d g b d'>16 <b g'>16 <g d' g'>8 <g b d' g'>16 <d b g'>16 <g b>8 <g b d' g'>16 <g g'>16 |
  <a c' f'>8 <f g a c'>16 <f a c' f'>16 a8 <f a c' f'>16 <a c' f'>16 r8 <g a c' f'>8 <a c' e'>8 <a c' f'>8 |
  <a c' f'>8 <a c' e' a'>16 <a c'>16 <f a c' f'>8 <f g c' f'>16 <f a>16 <a c' f' a'>8 <f g a c'>16 <f a>16 <f a c' f'>8 <f a c' f'>16 <f a f' a'>16 |
  <g c' e'>8 <g c' e' g'>16 <g c' e'>16 <g c' e'>8 <g c' e'>16 <g c' e' g'>16 <g c' e'>8 <g c' e' g'>16 <g c' e' g'>16 <g c' e'>8 <g c' e'>16 <g c' e' g'>16 |
  <g c' e'>8 <g c' e' g'>16 <g c' e' g'>16 <g c' e' g'>8 <g c' e'>16 <g c' e' g'>16 <g c' e' g'>8 <g c' e' g'>16 <g c' e' g'>16 <g c' e'>8 <g c' e'>16 <g c' e' g'>16 |
  <f a c' f'>8 <f a c' f'>16 <f a c' f'>16 <f c' f'>8 <f a c' f'>16 <f a c' f'>16 <f a c' f'>8 <f c' f'>16 <f c' f'>16 <f a c' f'>8 <f a c' f'>16 <f c' f'>16 |
  <f a c'>8 <f a c' f'>16 <f c' f' c''>16 f8 <f a c' f'>16 <f c' f'>16 <f a c' f'>8 <f a c' f'>16 <f f'>16 <f c' f' a'>8 <f a c' f'>16 <f f'>16 |
  <d g b>8 <d g d' g'>16 <d g d' g'>16 <d g d'>8 <d g d' g'>16 <d g d' g'>16 <d g d' g'>8 <d g d' g'>16 <d g d'>16 <d g d'>8 <d g d' g'>16 <d g d' g'>16 |
  <d g b d'>8 <d g d'>16 <d g d' g'>16 <d g d'>8 <d g d' g'>16 <d g>16 <d g b d'>8 <d g d'>16 <d g d' g'>16 <d g d' g'>8 <d g d' g'>16 <d g g'>16 |
  <f a c' f'>8 <c f c' f'>16 <c f c' f'>16 <f a c' f'>8 <f a c' f'>16 <c f c' f'>16 <f a c' f'>8 <c f c' f'>16 <c f c' f'>16 <f a c'>8 <c f c' f'>16 <c f c' f'>16 |
  <f a c' f'>8 <c f a c'>16 <f c' f'>16 <f a c' f'>8 <f a c' f'>16 <f c' f'>16 <f c' f'>8 <f a c' f'>16 <f c' f'>16 <f a c' f'>8 <f c' f' c''>16 <f c' f'>16 |
  <c g c' e'>8 <g c' g' c''>16 <g c' g'>16 <g c'>8 <g c' e'>16 <g c'>16 <g c' e' g'>8 <g c' e'>16 <g c' g'>16 <g c'>8 <g c' e' g'>16 <g c'>16 |
  <g c' e'>8 <g c' e' g'>16 <g c'>16 <g c' e'>8 <g c' e' g'>16 <g c' g'>16 <g c' e' g'>8 <g c' e' g'>16 <g c' g'>16 <g c'>8 <g c' e' g'>16 <g c' e'>16 |
  c8 <g c' e' g'>16 <c' g'>16 <g c' e' g'>8 <g c' e' g'>16 <c' g'>16 c'8 <g c' e' g'>16 c'16 c'8 <g c' e' g'>16 <g c'>16 |
  g8 <g c' e' g'>8 r8 <g c' e' g'>16 <c' e'>16 r8 <g c' e' g'>16 c'16 r8 <g c' e'>16 c'16 |
  <g, g b d'>4 g8 <g b d'>8 <g b d'>8 <g b d' g'>16 g'16 <g d'>8 <g b d'>8 |
  <g b d'>8\mf d'16 d'16 <g b d'>8 <b d'>8 <b d' b'>8 <b d'>8 <g b d'>8 <b d'>8 |
  <c f a c'>8 c'8 c'8 c'8 <c' f'>8 <c' f'>8 <c' f'>8 <c' f'>8 |
  <c' f'>8 c'8 <c' f'>8 <c' f'>16 f'16 <c' f'>8 <c' f'>16 <c' f'>16 <c' f'>8 <c' f'>16 <c' f'>16 |
  <c g c' e'>8 <c' e'>16 c'16 <c' e'>8 <c' e'>16 <c' e'>16 <c' e' c''>16 c'16 <c' e' c''>16 c'16 <c' e'>16 c'16 <c' e'>16 <c' e'>16 |
  <c' e' g'>8 <c' e'>16 <c' e' g'>16 <c' e' c''>16 c'16 <c' e'>16 <c' e'>16 <g c'>16 c'16 <c' e'>16 <e' c''>16 <c' e' g' c''>16 <c' g'>16 <c' e' g'>16 c'16 |
  <g b d'>8 <g d'>16 <g b d'>16 <g b d' g'>8 <g b d' g'>16 <g d' g'>16 <g b d'>16 <g d'>16 <g b d'>16 <g d' g'>16 <g b d' g'>16 g'16 <g b d' g'>16 <g d' g'>16 |
  <g b>16 g16 <g b d'>16 d'16 <g b d'>8 <b d'>16 <b g'>16 <g b d'>16 g16 <g b d'>16 <g c' d'>16 <b d'>16 <g d'>16 <b d'>16 <g b d' g'>16 |
  <g b d'>16 g16 <g b d' g'>16 <g b d'>16 <g b d'>16 d'16 <g b d' g'>16 <g b d' g'>16 <g b d'>8 <g b d' g'>16 <g b d' g'>16 <g b d'>16 d'16 <g b d' g'>16 <g d' g'>16 |
  <g b d'>8 <g b d' g'>16 g16 <g b d'>8 <g b d' g'>16 <g b d'>16 <g b d' g'>8 <g b d' g'>16 <g d' g'>16 <g b d' g'>8 <g b d' g'>16 <g d'>16 |
  <f a c' f'>8 <f a c' f'>16 <f c' f'>16 <f a c' f'>8 <f a c' f'>16 <f c' f'>16 <f a c' f'>8 <f a c' f'>16 <f c' f'>16 <f a c' f'>16 f'16 <f a c' f'>16 <f c' f'>16 |
  <f a c' f'>8 <f a c' f'>16 <f c' f'>16 <f a c' f'>16 c'16 <f a c' f'>16 <f c'>16 <f a c' f'>8 <f c' f'>16 <f c' f' a'>16 <f a c' f'>8 <f c' f'>16 <f c' f'>16 |
  <c g c' e'>8 <g c' e' g'>16 c'16 <g c' e' g'>8 <e' g'>16 <c g'>16 <g c' e' g'>16 <c' e' g'>16 <c c' e' g'>16 c'16 <g c' e' g'>16 <c' g'>16 <g c' e' g'>16 <c' g'>16 |
  <g c' e' g'>16 g'16 <g c' e' g'>16 <c' e'>16 <g c' e' g'>16 g'16 <g c' e' g'>16 <c' e'>16 <g c' e' g'>16 <c' g'>16 <g c' e' g'>16 <g c' e' g'>16 <g c' e' g'>16 <g c' g'>16 <g c' e' g'>16 <g c' e'>16 |
  <g b d' g'>8 <b d' g'>16 <b d'>16 <g b d'>16 b16 <g b d'>16 <g b d'>16 <g b d'>16 d'16 <g b d'>16 b16 <g b d'>16 d'16 <g b d'>16 <g b d'>16 |
  <g b d'>16 b16 <g b d'>16 <g d'>16 <g b d'>16 b16 <g b d' g'>16 b16 <g b d'>16 b16 <g b d' g'>16 <g b d'>16 <g b>16 b16 <g b d' g'>16 b16 |
  <g b d'>16 d'16 <g b d'>16 <g b>16 <g b d'>16 b16 <g b>16 <g b>16 <g b d' g'>8 <g b d'>16 <g b>16 <g b d' g'>8 <g b d' g'>16 <g b>16 |
  <g b d'>16 d'16 <g b d'>16 <g b>16 <g b d' g'>8 <g b g'>16 g16 <g b d'>8 <g b d'>16 <g b>16 <g b d'>8 <g b d' g'>16 <g b d'>16 |
  <f a c' d'>16 f'16 <f a c' f'>16 <f c' f'>16 <f a f' a'>8 <f c' d' f'>16 <f c'>16 <g a c' f'>16 f'16 <f c' d' f'>16 <f c' d' f'>16 <a c' d' f'>8 <a c' d' a'>16 <f c' f' a'>16 |
  <c' d' f' a'>8 <f c' d' f'>16 <f c' f'>16 <f c' f' a'>16 f'16 <f a c' f'>16 <f c' d' f'>16 <a c' f' a'>16 f'16 <a c' f' a'>16 <f c' f'>16 <f a c' f'>16 f'16 <f c' f' a'>16 <f c' f'>16 |
  <g c' e'>16 <g c' e'>16 <g c' e'>16 <g c'>16 <g c'>16 <g e'>16 <g c' e' g'>16 <g c' e'>16 <g c' e'>16 c'16 <g c' e'>16 <g c' e'>16 <g c' e'>16 <c' e'>16 <g c' e'>16 <g c'>16 |
  <g c' e'>16 <c' e'>16 <g c' e'>16 <g c'>16 <g c' e'>16 g16 <g c' e'>16 <g c' e'>16 <g c' e'>8 <g c' e' g'>16 <g c' e'>16 <g c' e'>8 <g c' e'>16 <g c' e'>16 |
  r8 <g b d' g'>16 <g b d'>16 <g b d'>16 d'16 <g b d' g'>16 <g b d'>16 <g b d'>16 d'16 <g b d' g'>16 <g d'>16 <g b d'>8 <g b d' g'>16 <g b d' g'>16 |
  <g b d' g'>16 d'16 <g b d' g'>16 <g b>16 <g b d' g'>8 <g b d'>16 <g b d'>16 <d g b d'>16 b16 <g b d'>16 <g b d' g'>16 <d g b d'>16 <g d' g'>16 <g b d' g'>16 <g b d' g'>16 |
  <g b d'>16 <g g'>16 <g b d' g'>16 <g b g'>16 <g b d' g'>16 <g g'>16 <g b d' g'>16 <g g'>16 <g d' g'>16 <g b d' g'>16 <g b d' g'>16 <g b d' g'>16 <d g d' g'>16 <g g'>16 <g b d' g'>16 <g b d' g'>16 |
  <g b d' g'>16\f <g g'>16 <g b d' g'>16 <g b d' g'>16 <g b d' g'>16 <g d' g'>16 <g b d' g'>16 <g b d' g'>16 <g b d' g'>16 <g g'>16 <g b d' g'>16 <g b d' g'>16 <g b d'>16 g'16 <g b d'>16 <g b d' g'>16 |
  <f a c' g'>16 <f' a'>16 <f' a'>16 <f c' f' a'>16 <c' f' g' a'>16 f'16 <f a c' f'>16 <f c' f'>16 <f a c' f'>16 f'16 <f a c' g'>16 <f c' f' a'>16 <f a c' f'>8 <f a c' g'>16 <f c' f' g'>16 |
  <f a c' f'>16 c'16 <f c' f' a'>16 <f c' f'>16 <f a c' f'>8 <f c' f' a'>16 <c' f' a'>16 <f a c' f'>8 <f c' f' a'>16 <f c' f'>16 <f a c' f'>16 <c' f' a'>16 <f c' f' a'>16 <f c' f' g'>16 |
  <g c' e' g'>8 <g c' e' g'>16 <g c' e' g'>16 <g c' e' g'>16 <c' e' g' c''>16 <g c' e' g'>16 <c' e' g' c''>16 <g c' e' g'>16 <g c' e' g'>16 <g c' e' g'>16 <g c' e' g'>16 <g c' e' g'>16 <c' e' g' c''>16 <g c' e' g'>16 <c' e' g' c''>16 |
  <g c' e' g'>16 <g c' e' c''>16 <c' e' g' c''>16 <g c' e' g'>16 <g c' e' g'>16 <c' e' g' c''>16 <g c' e' g'>16 <c' e' g' c''>16 <c' e' g' c''>16 <c' e' g' c''>16 <c' e' g' c''>16 <c' e' c''>16 <g c' e' g'>16 <c' c''>16 <g c' e' g'>16 <g c' e' c''>16 |
  <f a c' f'>8 <a c' f' g'>16 <f c' f' a'>16 <f a c' f'>8 <f a c' f'>16 <c' f'>16 <f c' f' g'>16 <c' f'>16 <f a c' f'>16 <c' f' c''>16 <f a c' f'>16 f'16 <f c' f' a'>16 <f c' f' a'>16 |
  <f c' f' g'>16 c'16 <f a c' f'>16 <f c' f' c''>16 <f g c' f'>8 <f a c' f'>16 <f c' f'>16 <f c' f' g'>8 <f a c' g'>16 <f f' g'>16 <a c' f' g'>8 <f a c' f'>16 <f f' g' a'>16 |
  <g a f' g'>8 <f a c' a'>16 <f c' f' g'>16 <g a c' a'>16 a'16 <f a c' f'>16 <f f' a'>16 <g a f' g'>8 <a c' g' a'>16 <f c' f'>16 <a c' f' g'>16 a'16 <f a c' g'>16 <f f' g' a'>16 |
  <f c' g' a'>8 <f a c' a'>16 <f a c' f'>16 <f g a c'>8 <f c' g' a'>16 <a a'>16 <g a c' f'>8 <f g a c'>16 <f g' a'>16 <f a c' f'>8 <f c' g' a'>16 <f f' a'>16 |
  <d g b d'>8 <d g b d'>16 <g g'>16 <d g b g'>16 <g g'>16 <g b d' g'>16 <g g'>16 <g b d' g'>8 <g b d' g'>16 <g g'>16 <d g d' g'>8 <g b d' g'>16 <d g g'>16 |
  <d b d' g'>16 d'16 <g b d' g'>16 <g d' g'>16 <d g b d'>8 <g b d' g'>16 <g d' g'>16 <g b d' g'>8 <g b d' g'>16 d'16 <g b d' g'>16 g'16 <g b d' g'>16 <g b d' g'>16 |
  <c f a c'>8 <a c' f' a'>16 <f c' f' a'>16 <c a c' f'>16 a'16 <a c' f' a'>16 <f c' f'>16 <f a c' f'>16 a'16 <a c' d' f'>16 <f c' f' a'>16 <f a c' a'>8 <f a c' f'>16 <f c' f' a'>16 |
  <c a c' f'>8 <a c' f' a'>16 <f c' f' a'>16 <f a c' f'>16 f'16 <f a c' f'>16 <f c'>16 <c a c' f'>16 <c' f'>16 <f a c' f'>16 <f c' f' a'>16 <f c' f' a'>16 <c' f' a'>16 <f a c' f'>16 <c f c' f'>16 |
  <c c' e' g'>8 <g c' e' g'>16 <c' e' g'>16 <g c' e' g'>16 <e' g'>16 <g c' e' g'>16 <c' e' g'>16 <g c' e' g'>16 <c' e' g'>16 <g c' e' g'>16 <c' e' g'>16 <g c' e' g'>16 <c' e' g'>16 <g c' e' g'>16 <c' e' g'>16 |
  <g c' e' g'>16 <e' g'>16 <g c' e' g'>16 <c' e' g' c''>16 <g c' e' g'>16 <c' g' c''>16 <c' e' g' c''>16 <c' e' g' c''>16 <c' e' g' c''>16 <c' e' c''>16 <c' e' g' c''>16 <c' e' g' c''>16 <c' e' g' c''>16 <e' g' c''>16 <g e' g' c''>16 <c' e' g' c''>16 |
  <f a c' f'>16 <c' f' a'>16 <c' f' g' a'>16 <f c' f'>16 <f c' f' g'>16 <c' f' a'>16 <f a c' g'>16 <f c' f' g'>16 <f c' f' g'>16 <c' f' a'>16 <f c' f' g'>16 <f c' f' g'>16 <f c' f' g'>16 <c' f' a'>16 <f a f' g'>16 <f c' f' g'>16 |
  <f a c' f'>8 <f a f' a'>16 <c' f' g' a'>16 <f c' f' g'>16 f'16 <f a c' g'>16 <f c' f' g'>16 <f c' f' g'>16 <c' f' a'>16 <f a f' g'>16 <f c' f' g'>16 <f a c' f'>16 f'16 <f a c' f'>16 <f c' f' c''>16 |
  <d g d' g'>16 g'16 <d g d' g'>16 <g g'>16 <g b d' g'>8 <g b d' g'>16 <g b d' g'>16 <g b d' g'>8 <g b d' g'>16 <g b d' g'>16 <g b d' g'>16 g'16 <g b d' g'>16 <g b d' g'>16 |
  <g b d' g'>16 g'16 <g b d' g'>16 <g b g'>16 <g b d' g'>16 g'16 <g b d' g'>16 <g d' g' b'>16 <d g d' g'>8 <g b d' g'>16 <g b d' g'>16 <g d' g' b'>8 <g b d' g'>16 <g g'>16 |
  <f a c' f'>8 <c a c' f'>16 <f f'>16 <c f a f'>8 <c a c' f'>16 <c c' f'>16 <c a c' f'>8 <a c' d' f'>8 <c a c' f'>8 <c a c' f'>16 <c a c' f'>16 |
  <c a c' f'>8 <a c' d' f'>16 <a c' f'>16 <c a c' f'>8 <f a c' f'>16 f'16 <f a c' f'>16 f'16 <c f c' f'>16 f'16 <f a c' f'>16 f'16 <c a c' f'>16 <a c' f' g'>16 |
  <c g c' g'>8 <c g c' g'>16 <c' e' g'>16 <g c' e' g'>8 <g c' e' g'>16 <c' g'>16 <g c' e' g'>8 <g c' e' g'>16 <g c' e' g'>16 <c g c' e'>16 g'16 <g c' e' g'>16 <c' e' g'>16 |
  <c g c' g'>16 <c' g'>16 <g c' e' g'>16 <c' e' g'>16 <c g c' g'>16 c'16 <g c' e' g'>16 <c' e' g'>16 <g c' e' g'>16 e'16 <g c' e'>16 <c' e' g'>16 <c c' e' g'>16 c'16 <g c' e' g'>16 <c' e' g' c''>16 |
  <f a c' f'>8 <f a c' f'>16 <a f'>16 <c a c' f'>16 <c' f'>16 <f a c' f'>16 f'16 <a c' f' g'>16 c'16 <c a c' f'>16 <a c' f'>16 <c a c' f'>16 f'16 <c f a c'>16 <c' f'>16 |
  <a c' f' g'>8 <c f c' f'>16 f'16 <a c' f' g'>16 f'16 <c f a f'>16 <c' f'>16 <a c' f' g'>16 f'16 <c f a c'>16 <c' f'>16 <a c' f' g'>16 <c' f'>16 <c a c' f'>16 f'16 |
  <d g b d'>8 <g b d' g'>16 <g d'>16 <d g b d'>8 <d g b d'>16 g16 <g b d' g'>8 <g b d' g'>16 <g d'>16 <d g d' g'>8 <d g b d'>16 <g d' g'>16 |
  <d b d' g'>8 <g b d' g'>16 <g d' g'>16 <g b d' g'>8 <g b d' g'>16 <g g'>16 <g b d' g'>8 <g b d' g'>16 <g g'>16 <g b d' g'>8 <g b d' g'>16 g'16 |
  <c f a c'>8 <f a c' f'>16 <a c' f'>16 <c f a c'>8 <a c' f' a'>16 <f' a' c''>16 <a c' f' a'>16 <f' a'>16 <a c' f' a'>16 <c' f' a'>16 <a c' f' a'>16 a'16 <a c' f' a'>16 <c' f' a'>16 |
  <a c' g' a'>16 a'16 <f a c' a'>16 <c' g' a'>16 <a c' g' a'>16 a'16 <a c' g' a'>16 <c' a'>16 <a c' f' a'>16 <f' a' c''>16 <a c' f' a'>16 <f' a'>16 <a c' f' a'>16 <f' a'>16 <a c' f' a'>16 <c' f' a'>16 |
  <c g c' e'>8 <g c' e' g'>16 <g g'>16 <g c' e' g'>8 <g c' e' g'>8 <g c' e' g'>8 <g c' e' g'>16 <c' g'>16 <g e' g' c''>16 <e' g' c''>16 <g c' e' g'>16 <c' e' g' c''>16 |
  <g c' e' g'>16 g'16 <g c' g' c''>16 <c' e' g' c''>16 <g c' e' g'>16 <e' g'>16 <c' e' g' c''>16 <g' c''>16 <g c' e' c''>16 c''16 <g c' e' g'>16 <c' e' g'>16 <g c' g' c''>16 <c' e' g' c''>16 <g c' e' g'>16 <e' g'>16 |
  <a c' f' a'>8 <f a c' f'>16 <c' f' a' c''>16 <a c' f' a'>8 <a f' a' c''>16 <f' a' c''>16 <a c' a' c''>16 <c' f' a'>16 <a c' f' a'>16 <c' f' a' c''>16 <c' f' a' c''>8 <a c' f' c''>16 <a c' f' a'>16 |
  <a c' f' g'>8\mf <a c' f' c''>16 <c' f' g' c''>16 <c' f' g' c''>8 <a c' f' g'>16 <c' f' g' c''>16 <a c' f' c''>16 <f' a' c''>16 <a c' f' a'>16 <f' a' c''>16 <a c' f' c''>16 <c' f' a' c''>16 <a c' f' c''>16 <f' c''>16 |
  <d g d' b'>8 <d' g'>16 <d' g'>16 <d' g'>16 g'16 <d' g' b'>16 g'16 <g d' g'>16 g'16 <g d' g'>16 <d' g'>16 <d' g'>16 g'16 <g d' g' b'>16 g'16 |
  <g d' g'>16 g'16 <d' g' b'>16 <d' g'>16 <d' g'>16 g'16 <d' g' b' d''>16 g'16 <g d' g'>16 g'16 <d' g' d''>16 g'16 g'16 g'16 <d g d' g'>16 g'16 |
  <d g d' g'>16 g'16 <d' g'>16 g'16 <d' g'>16 g'16 <d' g' b' d''>16 g'16 <d' g'>16 g'16 <d' g' b'>16 g'16 <d' g'>16 g'16 <d' g' b'>16 g'16 |
  <d' g'>16 g'16 <d' f' g' b'>16 g'16 <d' g'>16 g'16 <d' g'>16 g'16 <d' g'>16 g'16 <f' g' b' d''>16 g'16 <d' g'>8 <g f' g'>8 |
  f1~ |
  f2.~ f8 r8 |
  <c g c'>1~ |
  <c g c'>4 c'4 r2 |
  <g b d'>8 b'8 f'8 b'8 g4 f'8 b'8 |
  <g g'>4 f'8 b'8 <g d'>4 <f' g'>8 <g g'>8 |
  <f g d'>8 g'16 g'16 f'8 b'16 b'16 <g g'>8. g'16 <d' f'>8 b'8 |
  <g g'>8 g'16 g'16 <d' f' f''>8 b'8 <g g'>8 <g g'>16 g'16 <f' f''>16 d''16 <c' c''>8 |
  <c g c'>8 g'16 <f' f''>16~ <f' f''>16 <c' g' b'>16 g16 g'16 g'8 <c' f' g' f''>8 <c' g'>16 g'16 <g g'>8 |
  <g c' g'>2~ <g c' g'>16 <c' g'>8.~ <c' g'>4 |
  <g b d' g'>1~ |
  <g b d' g'>8. r16 r2. |
\bar "|."
}
\new Staff \with { instrumentName = "Strings" shortInstrumentName = "Str." } \absolute {
\clef "treble"
\key c \major
  \time 2/4 R2 |
  \time 4/4 R1 |
  r2. <f'' a''>4~\ff |
  <f'' a''>8 r8 a''4~ a''8 r4. |
  r4 g''4~ g''8 r4. |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. b4~\p |
  b2.~ b8 r8 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  <g b d'>1~ |
  <g b d'>2. <d g>8 d8 |
  <d g b>1~ |
  <d g b>1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r4 d''2. |
  <f c'>1 |
  <g c'>1 |
  <d' g'>1 |
  R1 |
  <a c' f'>2.\mp <g c' e'>4~ |
  <g c' e'>2. <g e'>8 e8 |
  d'1 |
  R1 |
  <a c' f'>1 |
  <c' e' g'>1 |
  <b e'>1 |
  R1 |
  <c' f' a'>1 |
  c'4 <c' e'>2. |
  <d a c'>1 |
  <d a e'>2. <d a d''>4~ |
  <d a d''>2.~ <d a d''>8 <a d'>8 |
  d'2 r2 |
  g1~ |
  g1 |
  <a c' f'>1\mf |
  c'2. r4 |
  <e' g'>1 |
  R1 |
  <f' a'>1 |
  <a f'>1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2 d''2 |
  R1 |
  r2 d''2~ |
  d''2 r2 |
  R1 |
  R1 |
  R1 |
  R1 |
  <g b d'>1~\mp |
  <g b d'>1 |
  <c' a'>1~ |
  <c' a'>2.~ <c' a'>8 <a c'>8 |
  r2. e''4~ |
  e''4. r8 r2 |
  R1 |
  R1 |
  c'2 r2 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  c''1 |
  r2 <c'' g''>2\p |
  r4. g''8~ g''2~ |
  g''2 r2 |
  <b d' g'>1 |
  <d' g'>2. <g' d''>8 d''8 |
  f1 |
  R1 |
  <g c' e'>1~ |
  <g c' e'>1 |
  <c' f' a'>1~ |
  <c' f' a'>2.~ <c' f' a'>8 <c' a'>8 |
  r4 c''2. |
  c'8 r4. r2 |
  <b d' g'>2.~ <b d' g'>8 <d' g' b'>8 |
  <b d'' g''>2. <b d' g''>4 |
  <d' b'>2. d'4 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  b1~\mf |
  b1 |
  f2 r2 |
  R1 |
  R1 |
  R1 |
  R1 |
  g1 |
  <g b d'>1~ |
  <g b d'>1 |
  <f c' g'>1~ |
  <f c' g'>2.~ <f c' g'>8 <c' f' a'>8 |
  <g c''>1~ |
  <g c''>1 |
  R1 |
  R1 |
  R1 |
  R1 |
  a''1\p |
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
  r8 b4.~ b2~ |
  b8 r4. r2 |
  d''1 |
  R1 |
  R1 |
  R1 |
  <g c' e'>1\mf |
  g1 |
  <f' a'>1 |
  r2 g''2~ |
  g''2 r2 |
  r4. a''8~\p a''4 r4 |
  <g' b'>1~ |
  <g' b'>8 b'4.~ b'4. r8 |
  c''1 |
  R1 |
  <c' e'>1\mf |
  c'1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2 r8 g'4. |
  R1 |
  R1 |
  c''1 |
  R1 |
  r4 b'2 r4 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  <d a d''>2\p d2~ |
  d2.~ d8 g8 |
  <d g>1~ |
  <d g>2. d4 |
  <f d' g'>1~ |
  <f d' g'>2.~ <f d' g'>8 g8 |
  <c' e' g'>1~ |
  <c' e' g'>2.~ <c' e' g'>8 r8 |
  <g d' b'>1~\f |
  <g d' b'>1 |
  <f g b'>1~ |
  <f g b'>2.~ <f g b'>8 <g d' b'>8 |
  <g c'>1 |
  <c' g'>2 <g c'>4 <c' g'>4 |
  <b d' g'>1~ |
  <b d' g'>8 <d' g'>8 r2. |
\bar "|."
}
\new Staff \with { instrumentName = "Bass" shortInstrumentName = "Bs." } \absolute {
\clef "bass_8"
\key c \major
  \time 2/4 R2 |
  \time 4/4 R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  R1 |
  r2. r8 d,8\p |
  g,,4 r4 g,,8 r8 r8 g,,8 |
  g,,4 r2 r8 r16 d,16 |
  g,,4 r2 r8 g,,8 |
  g,,4 r4 g,,4 g,,8. d,16 |
  g,,4 g,,8 r8 g,,8 r4. |
  g,,8\mf g,8 g,8 g,8 g,8 g,8 g,8 g,8 |
  g,,8 g,8 r2. |
  r2 g,8 r8 g,8 g,8 |
  R1 |
  r2. r8 g,8\p |
  g,,8 g,,8 g,8. g,16 g,16 r16 r4. |
  r8 g,8 g,8 g,16 r16 r4. g,,16 g,,16 |
  g,,16 g,16 g,,16 g,,16 g,8 g,,16 g,,16 g,,8 g,,16 g,,16 r8 g,,16 g,,16 |
  g,8\mf g,,16 g,,16 g,,8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 |
  g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 r8 g,,16 g,,16 g,,8 g,,16 g,,16 |
  g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 |
  g,,8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  f,,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  c,8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  g,,8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,16 g,,16 |
  r8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 f,8 f,,16 f,,16 c,8 c,16 c,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  g,,8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  r8 c,16 c,16 c,8 c,16 c,16 c8 c,16 c,16 c,8 c,16 c,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  d8\f g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  c,8 c,16 c,16 r8 c,16 c,16 c8 c,16 c,16 r8 c,16 c,16 |
  d,,8 d,,8 d16 r16 r8 r2 |
  R1 |
  R1 |
  r2. d,,8 g,,8 |
  g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 |
  g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 |
  f,,8. f,,16 f,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 |
  f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 c,16 c,16 f,,8 f,,16 c16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  f,,8 f,,16 f,,16 r8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 |
  f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 r8 f,,16 f,,16 |
  g,,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 |
  g,8\mf g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,,8. g,,16 r2. |
  r8 g,,8 r2. |
  f,8 f,8 f,8. f,16 f,8 r8 f,,8 r8 |
  f,,8. f,16 f,,8 f,8 f,,8 f,8 f,8 f,8 |
  c,8 r8 c,8 r8 c,8 r8 c,8 r8 |
  c,8 r8 c,8 r8 c,8 r4. |
  g,,8 g,16 g,16 g,8 g,16 g,16 g,8 g,16 g,16 g,8 g,8 |
  g,,8 g,16 g,16 g,8 g,16 g,16 g,8 g,16 g,16 g,8 g,16 g,16 |
  f,16 f,16 f,16 f,16 f,8 f,8 f,8 f,16 f,16 f,8 f,8 |
  f,8 f,8 f,8 f,8 f,8 f,8 f,8 f,8 |
  c,8 r8 c,16 r16 r8 c,16 r16 r8 c,16 r16 r8 |
  c,16 r16 r8 c,16 r16 r8 c,16 r16 r4. |
  d,8 d,8 d,8 d,8 d,8 d,8 d,8 r8 |
  d,8 r8 d,8 d,8 d,8 d,8 d,8 d,8 |
  c,4 c,8 r8 c,8 c,8 c,8 c,8 |
  c,8 c,8 c,8 c,8 c,8 r8 c,8 r8 |
  c,8 c,8 c,8 r8 c,8 r8 c,8 r8 |
  c,8 c,8 c,8 c16 r16 r4. c,8 |
  r8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8\ff g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  c,8 c,16 c,16 r8 c,16 c,16 c,8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  f,,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 f8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16~ |
  f,,16 g,16 g,16 g,16 g,16 g,16 g,8 g,16 g,16 g,8 g,16 g16 g,16 g,16 |
  g,,16 g,16 g,16 g,16 g,8 g,,16 g,16 g,8 g,,16 g,16 g,,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 r8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,,8 f,,16 f,,16 f,8 f,,16 f,,16 r8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  c,8 c,16 c,16 c8 c,16 c,16 c8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 c8 c,16 c,16 c8 c,16 c,16 |
  f,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  f,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  g,,8. g,,16 g,,16 r16 r8 r4. g,,8 |
  g,,1\f |
  f,,8 f,,4.~ f,,2~ |
  f,,1 |
  c,1~ |
  c,2.~ c,8 r8 |
  g,,1~ |
  g,,1 |
  r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  g,,8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 g,,16\ff g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 r8 g,,16 g,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  c,8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  r8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  c,8 c,16 c,16 c8 c,16 c,16 c8 c,16 c,16 r8 c,16 c,16 |
  c8 c,16 c,16 r8 c,16 c,16 c8 c,16 c,16 r8 c,16 c,16 |
  f,,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 f,8 f,,16 f,,16 |
  r8 f,,16\f f,,16 r8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,,8 f,,16 f,,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  r8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 |
  g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,,8 f,,16 f,,16 f,8 f,,16 f,,16 f,16 f,16 f,,16 f,,16 |
  c,8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 c8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 c,8 c,16 c,16 c,8 c,16 c,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,16 f,16 f,,16 f,,16 |
  g,,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 g,8 g,,16 g,,16 |
  f,,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 f,8 f,,16 f,,16 |
  c,8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 r8 c,16 c,16 |
  f,8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 r8 f,,16 f,,16 |
  g,,1~ |
  g,,2.~ g,,8 g,,8 |
  g,,1~ |
  g,,1 |
  f,,1~\mf |
  f,,1 |
  c,1~ |
  c,2.~ c,8 r8 |
  g,,1~\ff |
  g,,2.~ g,,8 r8 |
  f,,1~ |
  f,,2.~ f,,8 r8 |
  c,1~ |
  c,2.~ c,8 r8 |
  g,,1~ |
  g,,8 r4. r2 |
\bar "|."
}
\new DrumStaff \with { instrumentName = "Drums" shortInstrumentName = "Dr." } \drummode {
\clef "percussion"
  \time 2/4 R2 |
  \time 4/4 R1 |
  r2. hh4\mf |
  r2. r8 hh8 |
  hh8 hh8 hh4 r2 |
  r4 hh8 hh8 r4. hh8 |
  hh4 r2. |
  R1 |
  R1 |
  R1 |
  R1 |
  <bd hh>4 hh4 hh4 hh8 <bd sn hh>8 |
  <bd sn hh>4 hh4 hh4 hh8 hho8 |
  <bd sn hh>4 hh4 r8 hh8 hh8 <bd hh>8 |
  <bd hh>8 hh8 hh8 hh8 hh8 hh8 <bd hh>8 hh8 |
  <bd sn hh>8. hh16 hh8 hh8 hh8 hh8 hh8 hho8 |
  hho8 hh8 <bd hh>8 hho8 hh8. hh16 hh8 hho8 |
  <sn hho>8 hh16 hh16 hh8 hho8 hh8 hh16 hh16 hh8 hh16 hh16 |
  hh8 hh8 r8 hh8 <bd hh>4 hh4 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hh8 hh8 hh8 hh8 hh8 |
  <bd hh>8\f hh8 <sn hh>8 hh16 hh16 <sn hh>8 hh8 hh8 <bd hh>16 hh16 |
  <bd sn hh>8 hh8 <sn hh>8 hh16 hh16 <sn hh>8 hh8 hh8 hh8 |
  <sn hh>8 hh16 hh16 hh16 hh16 hh16 hh16 hh8 hh8 hho8 hho16 hh16 |
  <bd sn hho>4 <bd hh>8 hho8 <bd hh>8 hh8 <bd hh>8 hho16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hh16 <bd sn hh>8 hho16 hh16 <bd hh>8 hho16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd hh>8 hho16 hh16 <bd sn hh>16 hh16 hh16 hh16 |
  <bd hh>8 hh16 hh16 <bd sn hh>8 hho16 hh16 <bd hh>16 hh16 hho16 hh16 <bd sn hh>16 hh16 hho8 |
  <bd sn hh>8 hh8 <bd hh>8. hh16 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd sn hh>4 <bd hh>4 <bd hh>4 <bd hh>8 hh8 |
  <bd hh>4 <bd hh>8 hh8 <bd hh>8 hh8 <bd hh>4 |
  <bd hh>8 hh8 <bd hh>8 hh8 <bd hh>8 hh8 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>8 hh8 <bd hh>4 |
  <bd hh>8 hh8 <bd hh>4 <bd hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hh>8\ff hh8 <bd hh>8 hh8 bd4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 bd4 bd4 |
  <bd hh>4 r2. |
  R1 |
  r2. r8 hh8 |
  R1 |
  <bd sn hh>4 <bd hh>8 hho8 <bd sn hh>8 hh8 <bd hh>4 |
  <bd sn hh>8 hh8 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hho>4 <bd hh>8 hh8 <bd hh>4 <bd hh>4 |
  <bd sn hh>8. hh16 <bd hh>8 hh16 hh16 <bd sn hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hh>8 hh8 <bd hh>8 hh16 hho16 <bd sn hho>8 hh8 <bd hh>8 hho8 |
  <bd hh>8 hh8 <bd sn hh>8 hh8 <bd sn hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hh>8 hh8 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd hh>8 hh8 |
  <bd hh>8 hh8 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd hh>8. hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hh>8. hh16 <bd hh>4 <bd sn hh>8 hh16 hh16 |
  <bd hh>8.\f hh16 <bd sn hh>8 hh8 <bd hh>8 hh8 <bd sn hho>8 hho8 |
  <bd sn hh>8 hh8 <bd sn hh>8 hh8 <bd hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>16 hh16 hh16 hh16 <bd hh>16 hh16 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd hh>16 hh16 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd hh>16 hh16 hh16 hh16 <bd sn hho>8 hho16 hh16 <bd hh>8 hh16 hh16 <bd sn hho>8 hho8 |
  <bd hho>8 hho16 hh16 <bd sn hh>16 hh16 hho16 hh16 <bd hh>16 hh16 hho16 hh16 <bd sn hho>16 hh16 hho16 hh16 |
  <bd sn hh>16 hh16 hho16 hh16 <bd sn hho>8 hho16 hh16 <bd sn hho>16 hh16 hho16 hh16 <bd hho>8 hho16 hh16 |
  <bd sn hh>8 hho16 hh16 <bd hho>8 hho16 hh16 <bd sn hho>8 hho8 <bd hh>8 hho8 |
  <bd sn hh>8 hho8 <bd hho>8 hho16 hh16 <bd sn hho>8 hho16 hh16 <bd hho>8 hho8 |
  <bd sn hho>8. hh16 <bd hho>8 hh16 hh16 <bd sn hho>8 hh8 <bd sn hho>8 hh8 |
  <bd sn hh>8 hh8 <bd sn hho>8 hh8 <bd hh>8 hh8 <bd sn hho>8 hh16 hh16 |
  <bd hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hh>8 hho16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hho16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>8 hh8 |
  <bd hh>4\ff <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd sn hh>4 <bd hh>8 hh8 <bd hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hh>4 <bd sn hh>4 <bd sn hh>4 <bd sn hh>8 hh8 |
  <bd hh>4 <bd sn hh>8 hh8 <bd sn hh>4 <bd hh>4 |
  <bd hh>8 hh8 <bd hh>4 <bd hh>8 hh8 <bd hh>4 |
  <bd sn hh>4 <bd sn hh>8 <sn hho>8 <bd sn hho>16 hh8. <bd hh>4 |
  <bd sn hho>4 <bd hho>4 <bd hh>4 <bd sn hho>4 |
  <bd sn hh>8. hho16 <bd hh>8 hh8 <bd hh>8 hho8 <bd hh>16 hh16 hh8 |
  <bd hh>8. hh16 <bd sn hh>8 hho8 <bd hh>8 hho8 <bd hh>4 |
  <bd sn hh>4 <bd hh>8 hho8 <bd hh>4 <bd hh>4 |
  <bd hh>8 hh16 hho16 <bd hh>4 <bd hh>8 hho8 <bd hho>4 |
  <bd hho>4 <bd hh>8 hh8 <bd hho>8 hh8 <bd hh>8 hho8 |
  <bd hh>8. hh16 <bd hho>4 <bd hh>4 <bd hh>8 hho8 |
  <bd sn hh>8. hh16 <bd hh>8 hho8 <bd hh>4 <bd sn hh>4 |
  <bd hh>8 hh8 <bd sn hh>4 <bd hh>4 <bd sn hh>4 |
  <bd hh>4 <bd sn hh>8 hh8 <bd hh>4 <bd sn hh>4 |
  <bd hh>4 <bd sn hh>4 <bd hh>4 <bd sn hh>4 |
  <bd hh>8 <sn hho>8 <bd hh>8 hho8 <bd sn hh>8 hh8 <bd hh>8 hh8 |
  <bd hh>8\f hho16 hh16 <bd sn hh>8 hho16 hh16 <bd sn hh>8 hh8 <bd sn hh>8 hh8 |
  <bd sn hh>4 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd sn hh>4 |
  <bd hh>4 <bd sn hh>4 <bd hh>4 <bd sn hh>4 |
  <bd hh>4 <bd sn hh>4 <bd hh>8 hho8 <bd sn hh>8 hh8 |
  <bd hh>4 <bd hh>4 <bd sn hh>8 hho8 <bd hh>8 hho8 |
  <bd sn hh>4 <bd hh>8 <sn hh>8 <bd sn hh>8 hh8 <sn hh>8 <bd sn hh>8 |
  <bd hh>4 hh8 hh8 <sn hh>8 <sn hh>8 <bd sn hh>8 <sn hh>8 |
  <bd hh>4 <bd sn hh>8 hh8 <bd sn hh>4 <bd sn hh>8 hh8 |
  <bd sn hh>4 <bd hh>4 <bd sn hh>4 <bd hh>4 |
  <bd sn hho>4 <bd sn hh>8 hh8 <bd sn hh>4 <bd hh>8 hh8 |
  <bd hh>4 <bd hh>8 hh8 <bd hh>4 <bd hh>4 |
  <bd hh>4 <bd hh>4 <bd hh>4 <bd hh>4 |
  <bd sn hh>4 <bd hh>8 hh8 <bd hh>4 <bd hh>4 |
  <bd sn hho>4 <bd hh>8 hh8 <bd hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hh>4 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd hh>4 |
  <bd sn hho>4 <bd hh>8 hh8 <bd sn hh>4 <bd hh>8 hho8 |
  <bd sn hh>8 hh8 <bd sn hh>8 hh8 <bd sn hh>4 <bd sn hh>8 hh8 |
  <bd hh>4 <bd sn hh>8 hh8 <bd sn hho>16 hh8. <bd sn hh>4 |
  <bd sn hh>4 <bd sn hh>8 hh8 <bd hh>8 hh8 <bd sn hh>8 hh8 |
  <bd hh>4 <bd sn hh>8 hh8 <bd hh>8 hho8 <bd sn hh>4 |
  <bd sn hh>8 hh8 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd hh>8 hh8 |
  <bd sn hh>4 <bd hh>8 hho8 <bd sn hh>4 <bd hh>4 |
  <bd sn hh>4 <bd hh>4 <bd sn hh>8 hh8 <bd cymc>4 |
  <bd sn hh>4 <bd hh>8 <bd hh>8 <bd hho>8 hh8 hho8 <bd sn hh>8 |
  <bd sn hh>4 <bd hh>8 hh8 <bd hh>4 hho8 hh8 |
  <bd sn hh>8. hh16 r8 hh16 hh16 hh8 hh8 <sn hh>8 hh8 |
  sn8 hh8 hho8 hh16 hh16 hh4 hh8 <sn hh>8 |
  <bd sn hh>8. hh16 <sn hh>8 hh8 hh8 hh16 hh16 <sn hh>8 hh16 hh16 |
  hh8 hh16 hh16 hho8 hh8 hho4 hho4 |
  <bd sn hho>8 hh8 hh8 hho8 hh8 hh8 <sn hh>8 hho8 |
  <sn hh>4 <sn hh>8 hh16 hho16 hh8 hh8 hho4 |
  <bd sn hho>4 <bd sn hh>8 hho8 <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd hh>8 hh16 hho16 <bd sn hh>8 hh8 <bd hh>8 hho16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hho16 hh16 <bd sn hh>8 hh8 <bd sn hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd hh>8 hho16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hho16 |
  <bd sn hh>16 hh16 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hh>16 hh16 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hho16 hho16 <bd sn hh>8 hho16 hho16 |
  <bd sn cymc>4 <bd sn hh>8 hho8 <bd sn hh>8 hh8 <bd sn hho>8 hho16 hh16 |
  <bd sn hh>16 hh8. <bd sn hh>8 hho16 hh16 <bd sn hh>8 hh8 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hho16 hh16 <bd sn hh>8 hho8 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hho16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd hho>8 hho16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hho16 hh16 |
  <bd sn hh>8 hho16 hh16 <bd hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hh16 hh16 |
  <bd hh>8 hh16 hh16 <bd sn hh>8 hho16 hho16 <bd sn hh>8 hho16 hh16 <bd sn hho>8 hho8 |
  <bd hh>4 <bd hh>8 hho16 hh16 <bd sn hh>8 hho16 hh16 <bd sn hh>8 hho8 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hho16 <bd sn hh>8 hho16 hh16 <bd sn hho>8 hho8 |
  <bd hho>8 hh8 <bd sn hh>8 hh8 <bd hh>8 hh16 hh16 <bd sn hh>8 hho16 hh16 |
  <bd hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hh16 <bd sn hh>8 <sn hh>8 |
  <bd sn hh>8 hh8 <bd sn hh>8 hh8 <bd sn hh>8 hh16 hh16 <bd sn hh>8. hh16 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd hh>8 <sn hh>8 |
  <bd sn hh>8 hh8 <bd sn hh>4 <bd sn hh>8 hh8 <bd sn hh>8 hh8 |
  <bd sn hh>8 hh8 <bd sn hh>8 hh8 <bd sn hho>8 hh8 <bd sn hh>8 hho8 |
  <bd sn hh>8 hho8 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hh8 <bd hh>8 hh16 hh16 <bd sn hh>8 hh8 <bd hh>8 hho16 hh16 |
  <bd sn hh>8 hho8 <bd sn hh>8 hh8 <bd sn hh>8 hho16 hh16 <bd sn hho>8 hh8 |
  <bd hh>8 hho8 <bd sn hh>8 hho16 hho16 <bd sn hho>8 hho8 <bd sn hh>8 hho8 |
  <bd hho>8 hho16 hh16 <bd sn hho>8 hho16 hh16 <bd sn hho>8 <sn hh>16 hh16 <bd sn hho>8 <sn hh>16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh8 <bd hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 <sn hh>16 hh16 |
  <bd hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>16 hh16 hho8 |
  <bd hho>8 hh8 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hho16 hh16 <bd sn hho>8 hho16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hho>8 hho16 hh16 <bd hho>8 hh16 hh16 <bd sn hho>8 <sn hh>16 hh16 |
  <bd hho>8 hho16 hh16 <bd sn hho>8 hho16 hh16 <bd hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hho>8 hho16 hh16 <bd hho>8 hho16 hh16 <bd sn hho>8 hh16 hh16 <bd hho>8 hho16 hh16 |
  <bd sn hh>8 hho16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hho16 hh16 |
  <bd sn hh>8 hho16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hh16 hh16 |
  <bd sn hho>16 hh16 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh16 hh16 <bd hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd hho>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>8 <sn hh>8 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hh>8 hho16 hh16 <bd sn hh>8 hh8 <bd sn hh>8 hho8 |
  <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh8 <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hho>8 hh16 hh16 |
  <bd sn hho>8 hh16 hh16 <bd sn hh>8 hho16 hh16 <bd sn hho>8 hh16 hh16 <bd sn cymc>8 <sn hh>8 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh8 <bd sn hh>8 hh8 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>8 hh16 hh16 <bd sn hh>8 hho8 <bd sn hh>8. hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hho>16 hh16 hh16 hh16 <bd sn cymc>8 hh16 hh16 <bd sn hh>8 hh8 |
  <bd sn cymc>8 hh16 hh16 <bd sn cymc>8 hh8 <bd sn hh>8 hh8 <bd sn hh>8 hh16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd sn hh>8 hh8 <bd sn hh>8 hh8 <bd sn hh>8 hho8 |
  <bd sn hh>8. hh16 <bd hh>8 hh8 <bd sn hh>8 hh8 <bd sn hh>8 hh8 |
  <bd sn hh>8 hh16 hh16 <sn hh>8 hh16 hh16 <sn hh>8 hh16 hh16 <sn hh>16 hh16 <bd sn hh>16 hh16 |
  <bd sn hh>8 hh16 hh16 <bd hh>8 hh16 hh16 <bd sn hh>8 <bd hh>16 hh16 <bd sn hh>8 hh16 hh16 |
  <sn hh>8 hh16 hh16 <sn hh>8 hh16 hh16 <sn hh>8 hh8 <sn hh>8 <bd sn hh>8 |
  <bd sn cymc>4 r2. |
  R1 |
  R1 |
  hh4 hh8 hh8 hh4 r4 |
  <bd hh>4 hh8 hh8 <bd hh>4 <sn hh>4 |
  hh8 hh8 hh4 hh4 r4 |
  bd8 hh8 hh8 hh8 <bd hh>4 <bd hh>8 hh8 |
  <sn hh>8 hh8 <bd sn hh>8 hh8 hh8 hh8 hh16 hh16 hh8 |
  <bd hh>8 hh16 hh16 r16 <bd sn hh>8 hh16 hh16 hh16 hh8 hh16 hh16 hh8 |
  hh4 r2. |
  <bd hh>4 r2. |
  R1 |
\bar "|."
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
