"""Registry of language packs.

A language pack = an Alphabet (its letters), an ordered rule list and a few
built-in exceptions. Each pack only touches words written in its own script,
so mixed Punjabi/Hindi text works with lang="auto".
"""
from dataclasses import dataclass

from . import hindi, punjabi
from .script import Alphabet


@dataclass(eq=False)
class Language:
    code: str
    name: str
    alphabet: Alphabet
    rules: list
    builtin: dict


LANGUAGES = {
    "pa": Language("pa", "Punjabi", punjabi.ALPHABET, punjabi.RULES, punjabi.BUILTIN),
    "hi": Language("hi", "Hindi", hindi.ALPHABET, hindi.RULES, hindi.BUILTIN),
}

# Letters of every supported script (for phrase boundaries in lexicon.py)
ALL_LETTERS = "".join(lang.alphabet.letters for lang in LANGUAGES.values())


def select(lang: str = "auto") -> list:
    """'auto' -> every language; 'pa' / 'hi' -> just that one."""
    if lang == "auto":
        return list(LANGUAGES.values())
    try:
        return [LANGUAGES[lang]]
    except KeyError:
        raise ValueError(f"Unknown language {lang!r}; use 'auto' or one of {sorted(LANGUAGES)}")


def detect(word: str):
    """The language whose script the word is written in, or None."""
    for lang in LANGUAGES.values():
        if lang.alphabet.word_re.search(word):
            return lang
    return None
