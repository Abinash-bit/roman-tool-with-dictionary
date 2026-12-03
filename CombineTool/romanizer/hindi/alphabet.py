"""Devanagari character tables for Hindi. Edit these to change the base style.

These are the *default* sounds only. Context-dependent changes live in
hindi/rules.py and common_rules.py.
"""
from ..script import Alphabet

ALPHABET = Alphabet(
    # Devanagari letters and marks, without danda (U+0964-0965) and digits
    letters=r"ऀ-ॣ॰-ॿ",
    consonants={
        "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
        "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
        "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
        "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
        "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
        "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v",
        "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    },
    signs={
        "ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "ृ": "ri",
        "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
        "ॅ": "e", "ॆ": "e", "ॉ": "o", "ॊ": "o",
    },
    independent={
        "अ": "", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu",
        "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
        "ऍ": "e", "ऎ": "e", "ऑ": "o", "ऒ": "o",
    },
    indep_roman={
        "": "a", "aa": "aa", "i": "i", "ii": "ee", "u": "u", "uu": "oo",
        "ri": "ri", "e": "e", "ai": "ai", "o": "o", "au": "au",
    },
    # Short style is the default casual style
    short={
        "": "a", "aa": "a", "i": "i", "ii": "i", "u": "u", "uu": "u",
        "ri": "ri", "e": "e", "ai": "ai", "o": "o", "au": "au",
    },
    long={"aa": "aa", "ii": "ee", "uu": "oo"},
    nasals=frozenset({"ं", "ँ"}),            # anusvara, chandrabindu
    virama="्",
    nukta="़",
    # After NFC normalisation क़ ख़ ग़ ज़ ड़ ढ़ फ़ are base + nukta.
    nukta_forms={"क": "k", "ख": "kh", "ग": "g", "ज": "z", "ड": "d", "ढ": "dh", "फ": "f"},
    ha="ह",
    visarga="ः",
    ligatures={"ज्ञ": "gy"},                  # ज्ञान -> gyan
    digits=str.maketrans("०१२३४५६७८९", "0123456789"),
)
