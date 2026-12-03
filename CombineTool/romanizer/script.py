"""What a language pack describes about its script.

Vowels are stored as script-neutral codes so rules can be shared:
    ""  inherent / plain a      "aa"  ਾ ा      "i"  ਿ ि      "ii"  ੀ ी
    "u" ੁ ु      "uu" ੂ ू      "e"  ੇ े      "ai" ੈ ै      "o"  ੋ ो
    "au" ੌ ौ     "ri" ृ (Hindi only)
"""
import re
from dataclasses import dataclass, field


@dataclass(eq=False)
class Alphabet:
    letters: str             # regex character-class body for letters + marks
    consonants: dict         # letter -> Roman
    signs: dict              # matra -> vowel code
    independent: dict        # independent vowel letter -> vowel code
    indep_roman: dict        # vowel code -> Roman, for independent letters
    short: dict              # vowel code -> Roman, for matras (default style)
    long: dict               # overrides used when long_vowels=True
    nasals: frozenset
    virama: str
    nukta: str
    nukta_forms: dict        # base letter -> Roman when followed by nukta
    ha: str                  # the letter ਹ / ह
    digits: dict             # str.maketrans table
    visarga: str = ""
    addak: str = ""          # Gurmukhi ੱ; Hindi has none
    no_geminate: frozenset = frozenset()
    ligatures: dict = field(default_factory=dict)   # e.g. ज्ञ -> gy
    word_re: re.Pattern = field(init=False)

    def __post_init__(self):
        self.word_re = re.compile(f"[{self.letters}]+")


# Shared by every script
PUNCT = str.maketrans({"।": ".", "॥": "."})

# Odd whitespace -> normal space; zero-width characters are removed
SPACE_TABLE = str.maketrans({
    " ": " ", " ": " ", " ": " ", " ": " ",
    " ": " ", "　": " ",
    "​": None, "‌": None, "‍": None, "⁠": None,
})
