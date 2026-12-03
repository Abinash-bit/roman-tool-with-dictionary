"""Rules shared by Punjabi and Hindi.

Each rule takes the syllable list (see syllables.py) and the long_vowels flag
and edits the list in place. Vowels are compared by code (see script.py).
"""


def is_last(sylls, i):
    return i == len(sylls) - 1


def final_schwa(sylls, long_vowels):
    """A word-final inherent 'a' is silent: ਘਰ / घर -> ghar.
    A one-letter word keeps it: ਨ / न -> na."""
    if len(sylls) > 1 and sylls[-1].inherent:
        sylls[-1].vowel, sylls[-1].kind = "", "dead"


def medial_schwa(sylls, long_vowels):
    """An inherent 'a' between two syllables that keep their vowels is
    silent, working right to left:
    ਕਰਨਾ / करना -> karna, ਸਮਝਦੀ -> samajhdi  (but ਸਮਝ / समझ -> samajh)."""
    for i in range(len(sylls) - 2, 0, -1):
        s = sylls[i]
        if s.inherent and sylls[i - 1].vowel and sylls[i + 1].vowel:
            s.vowel, s.kind = "", "dead"


def vowel_glides(sylls, long_vowels):
    """Independent vowels inside a word.

    * A 'y' glide joins two vowels:
        i/ii + ਆ/आ  -> 'iya'   ਪਿਆਰ -> piyaar, ਕੁੜੀਆਂ -> kudiyan
        a/aa + ਈ/ई  -> 'ayi'   ਆਈ / आई -> aayi, ਗਈ / गई -> gayi
        vowel + ਏ/ए -> 'ye'    ਗਏ / गए -> gaye, ਹੋਏ / होए -> hoye
    * Short style shortens long independent vowels after the first syllable:
        final ਆ(ਂ) -> 'a(n)', ਈ -> 'i', ਊ -> 'u'   ਜਾਊਗੀ -> jaugi, हुआ -> hua
    * A word-final ਅ/अ after a vowel is silent: ਸ਼ੋਅ -> sho
    """
    for i in range(1, len(sylls)):
        s, p = sylls[i], sylls[i - 1]
        if not s.indep or s.onset:
            continue
        if not s.sign and is_last(sylls, i) and p.vowel:
            s.vowel = ""                                   # ਸ਼ੋਅ
            continue
        if not long_vowels:
            if s.sign == "aa" and is_last(sylls, i):
                s.vowel = "a"
            elif s.sign == "ii":
                s.vowel = "i"
            elif s.sign == "uu":
                s.vowel = "u"
        if p.nasal or not p.vowel:
            continue
        if s.sign == "aa" and p.sign in ("i", "ii"):
            s.onset = "y"
        elif s.sign == "ii" and p.sign in ("", "aa") and p.vowel.endswith("a"):
            s.onset = "y"
        elif s.sign == "e" and not p.vowel.endswith("e"):
            s.onset = "y"


def apply_rules(rules, sylls: list, long_vowels: bool = False) -> list:
    for rule in rules:
        rule(sylls, long_vowels)
    return sylls
