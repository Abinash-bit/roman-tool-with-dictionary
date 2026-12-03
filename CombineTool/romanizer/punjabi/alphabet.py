"""Gurmukhi character tables. Edit these to change the base Punjabi style.

These are the *default* sounds only. Context-dependent changes live in
punjabi/rules.py and common_rules.py.
"""
from ..script import Alphabet

ALPHABET = Alphabet(
    # Gurmukhi letters and marks, but not Gurmukhi digits (U+0A66-0A6F)
    letters=r"ਁ-੥ੰ-੿",
    consonants={
        "ਕ": "k", "ਖ": "kh", "ਗ": "g", "ਘ": "gh", "ਙ": "",
        "ਚ": "ch", "ਛ": "chh", "ਜ": "j", "ਝ": "jh", "ਞ": "",
        "ਟ": "t", "ਠ": "th", "ਡ": "d", "ਢ": "dh", "ਣ": "n",
        "ਤ": "t", "ਥ": "th", "ਦ": "d", "ਧ": "dh", "ਨ": "n",
        "ਪ": "p", "ਫ": "f", "ਬ": "b", "ਭ": "bh", "ਮ": "m",
        "ਯ": "y", "ਰ": "r", "ਲ": "l", "ਵ": "v", "ੜ": "d",
        "ਸ": "s", "ਹ": "h",
    },
    signs={
        "ਾ": "aa", "ਿ": "i", "ੀ": "ii", "ੁ": "u", "ੂ": "uu",
        "ੇ": "e", "ੈ": "ai", "ੋ": "o", "ੌ": "au",
    },
    independent={
        "ਅ": "", "ਆ": "aa", "ਇ": "i", "ਈ": "ii", "ਉ": "u", "ਊ": "uu",
        "ਏ": "e", "ਐ": "ai", "ਓ": "o", "ਔ": "au",
        "ੳ": "u", "ੲ": "i",                      # bare vowel carriers
    },
    indep_roman={
        "": "a", "aa": "aa", "i": "i", "ii": "ee", "u": "u", "uu": "oo",
        "e": "e", "ai": "ae", "o": "o", "au": "au",
    },
    # Short style is the default casual style
    short={
        "": "a", "aa": "a", "i": "i", "ii": "i", "u": "u", "uu": "u",
        "e": "e", "ai": "ai", "o": "o", "au": "au",
    },
    long={"aa": "aa", "ii": "ee"},
    nasals=frozenset({"ਂ", "ੰ", "ਁ"}),       # bindi, tippi, adak bindi
    virama="੍",
    nukta="਼",
    # After NFC normalisation ਸ਼ ਖ਼ ਗ਼ ਜ਼ ਫ਼ ਲ਼ are base + nukta.
    nukta_forms={"ਸ": "sh", "ਖ": "kh", "ਗ": "g", "ਜ": "z", "ਫ": "f", "ਲ": "l"},
    ha="ਹ",
    visarga="ਃ",
    addak="ੱ",
    # Not doubled by addak, because the doubled spelling looks wrong in casual
    # Roman:  ਸੱਚ -> sach, ਇੱਛਾ -> ichha, ਦੁੱਖ -> dukh
    no_geminate=frozenset({"ch", "chh", "kh", "sh"}),
    digits=str.maketrans("੦੧੨੩੪੫੬੭੮੯", "0123456789"),
)
