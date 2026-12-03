"""Rule-based Punjabi / Hindi -> casual Roman transliteration.

Casual style means the way people type on WhatsApp:
    ਪੰਜਾਬੀ -> punjabi, ਮੈਂ -> main, मैं ठीक हूँ -> main thik hoon

Pipeline for each word:
    exception list? -> parse into syllables -> apply the language's RULES -> emit
Phrase exceptions (keys with spaces or hyphens) are replaced first.
With lang="auto" every word is handled by the language of its script.
"""
import unicodedata

from .casing import capitalize_all
from .common_rules import apply_rules
from .languages import Language, detect, select
from .lexicon import merge, replace_phrases
from .script import PUNCT, SPACE_TABLE
from .syllables import emit, parse


def _word(word: str, lang: Language, long_vowels: bool, table: dict) -> str:
    word = unicodedata.normalize("NFC", word)
    if word in table:
        return table[word]
    sylls = parse(word, lang.alphabet, long_vowels)
    return emit(apply_rules(lang.rules, sylls, long_vowels))


def convert_word(word: str, long_vowels: bool = False, exceptions: dict = None,
                 lang: str = "auto") -> str:
    """Romanize one word. Text in no supported script is returned unchanged."""
    langs = select(lang)
    found = detect(word)
    if found is None or found not in langs:
        return word
    return _word(word, found, long_vowels, merge(exceptions, [found]))


def convert_line(text: str, long_vowels: bool, table: dict, langs: list) -> str:
    """Romanize already-normalised text with a ready table (no casing)."""
    text = replace_phrases(text, table)
    for lang in langs:
        ab = lang.alphabet
        text = ab.word_re.sub(lambda m: _word(m.group(), lang, long_vowels, table), text)
        text = text.translate(ab.digits)
    return text.translate(PUNCT)


def prepare(text: str) -> str:
    return unicodedata.normalize("NFC", text).translate(SPACE_TABLE)


def convert(text: str, long_vowels: bool = False, exceptions: dict = None,
            capitalize: bool = False, lang: str = "auto") -> str:
    """Convert Punjabi and/or Hindi text to casual Roman. Other text passes through.

    long_vowels: write long vowels doubled ('aa' 'ee') instead of 'a' 'i'.
    exceptions:  optional {word: roman} dict that overrides the built-ins.
    capitalize:  capital letter after . ? ! , inside/after [ ] and after a
                 dialogue dash; everything else stays lowercase.
    lang:        "auto" (by script), "pa" (Punjabi only) or "hi" (Hindi only).
    """
    langs = select(lang)
    text = convert_line(prepare(text), long_vowels, merge(exceptions, langs), langs)
    return capitalize_all(text) if capitalize else text
