"""Author's vowel and phrasing decisions. Preserve the original spelling in every cue."""
from copy import deepcopy
import re

REVISION = "joined-clitics.1"
JOINERS = "’'ʼ"
_APOSTROPHES = str.maketrans({c:"’" for c in JOINERS})
SPOKEN_WORD = re.compile(r"""[^\s,;:!?.…—–\-’'ʼ"«»()]+""")


def canonical_joins(text):
    """Normalize for pronunciation lookup only. These substitutions preserve scalar count."""
    return text.translate(_APOSTROPHES)


# Ordinals identify letters in the Thimfora chart, in both cases.
VOWELS = {
    5:  {"letter":"ā", "like":["ace","aim"], "ipa":"eɪ"},
    44: {"letter":"ū", "like":["pew"], "ipa":"juː"},
    25: {"letter":"ē", "like":["glee"], "ipa":"iː"},
    35: {"letter":"ī", "like":["sky"], "ipa":"aɪ"},
    37: {"letter":"ō", "like":["go"], "ipa":"oʊ"},
}


def vowel(ordinal, stressed=False):
    sound = VOWELS[ordinal]["ipa"]
    if not stressed:
        return sound
    # The glide of ū precedes the model's stressed vowel nucleus.
    return sound[:1]+"ˈ"+sound[1:] if ordinal == 44 else "ˈ" + sound


def decisions():
    return dict(revision=REVISION, authority="author", date="2026-12-14",
                clitics=dict(pauseMs=0,example="āel’mū",
                             rule="Speak host and clitic in one continuous movement. Keep the written join."),
                vowels=[dict(ordinal=i, **deepcopy(row)) for i,row in VOWELS.items()])
