"""One block of examples per rule in romanizer/punjabi/rules.py (docs/rules/punjabi.md).

Run:  python -m pytest
Exceptions are switched off ({}) except for the built-ins, so these test the
rules themselves.
"""
import pytest

from romanizer import convert, convert_word
from romanizer.punjabi import ALPHABET
from romanizer.syllables import emit, parse


def word(w, **kw):
    return convert_word(w, exceptions={}, **kw)


CASES = {
    # Base: consonants, matras, nasals, addak, subjoined letters
    "base": {
        "ਘਰ": "ghar", "ਪਾਣੀ": "pani", "ਠੀਕ": "thik", "ਦਿਲ": "dil",
        "ਪੱਕਾ": "pakka", "ਮਿੱਟੀ": "mitti", "ਕਿੱਥੇ": "kitthe",
        "ਸੱਚ": "sach", "ਇੱਛਾ": "ichha", "ਦੁੱਖ": "dukh",          # no doubling
        "ਪ੍ਰੇਮ": "prem", "ਨਹੀਂ": "nahin", "ਖ਼ਬਰ": "khabar",
        "ਤੇਰ੍ਹਵੀਂ": "terhvin", "ਉਨ੍ਹਾਂ": "unhan",                  # ੍ਹ
        "ਸੰਬੰਧ": "sambandh",                                   # nasal before b -> m
    },
    "R1a ha_with_sihari": {
        "ਕਹਿ": "keh", "ਰਹਿ": "reh", "ਪਹਿਲਾਂ": "pehlan", "ਕਹਿੰਦੀ": "kehindi",
        "ਸ਼ਹਿਰ": "shehar", "ਬਹਿਸ": "behas", "ਦੁਪਹਿਰ": "dupehar",
    },
    "R1b vowel_before_ha": {
        "ਇਹ": "eh", "ਕਿਹਾ": "keha", "ਮਿਹਨਤ": "mehnat", "ਇਹਨੂੰ": "ehnu",
        "ਉਹ": "oh", "ਉਹੋ": "oho", "ਸੁਹਣਾ": "sohna", "ਮੁਹੱਬਤ": "mohabbat",
        "ਤੁਹਾਡਾ": "tuhada",
    },
    "R2a final_schwa": {"ਕਮ": "kam", "ਸਮਝ": "samajh", "ਨ": "na"},
    "R2b medial_schwa": {
        "ਕਰਨਾ": "karna", "ਚਲਦਾ": "chalda", "ਸੁਣਨਾ": "sunna",
        "ਸਮਝਦੀ": "samajhdi", "ਕਮਲ": "kamal", "ਜਵਾਨ": "javan",
    },
    "R3a sihari_glide": {
        "ਗਿਆ": "geya", "ਲਿਆ": "leya", "ਮੁੰਡਿਆਂ": "mundeyan", "ਪੈਸਿਆਂ": "paiseyan",
        "ਦਿਆਂਗੇ": "deyange", "ਲਿਆਉਂਦਾ": "leyaunda",
        "ਮਾਰਿਐ": "mareya ae", "ਜੰਮਿਐਂ": "jammeya aen",
        "ਰੱਖਿਓ": "rakheyo", "ਪਾਸਿਓਂ": "paseyon", "ਘਿਓ": "gheo", "ਦਿਉ": "deo",
        "ਆਇਆ": "aaya", "ਸਮਝਾਇਆ": "samjhaya",
    },
    "R3b vowel_glides": {
        "ਪਿਆਰ": "piyaar", "ਖ਼ਿਆਲ": "khiyaal", "ਕੁੜੀਆਂ": "kudiyan", "ਦੀਆਂ": "diyan",
        "ਆਈ": "aayi", "ਕਮਾਈ": "kamayi", "ਗਈ": "gayi", "ਕੋਈ": "koi",
        "ਗਏ": "gaye", "ਹੋਏ": "hoye", "ਲਾਈਏ": "layiye", "ਆਏਗੀ": "aayegi",
        "ਜਾਊਗੀ": "jaugi", "ਜਿਊਂਦੀ": "jiundi", "ਸ਼ੋਅ": "sho", "ਲਗਾਓ": "lagao",
    },
    "R4a final_nasal_u": {"ਨੂੰ": "nu", "ਸਾਨੂੰ": "sanu", "ਤੈਨੂੰ": "tainu", "ਤੂੰ": "tu"},
    "R4b ai_sign": {
        "ਪੈਸਾ": "paisa", "ਮੈਂ": "main", "ਹੈਂ": "hain", "ਪੈ": "pae", "ਲੈ": "lae",
        "ਜਾਂਦੈ": "janda ae", "ਜਾਂਦੈਂ": "janda aen", "ਲੱਗਦੈ": "laggda ae",
        "ਐਵੇਂ": "aeven",
    },
}


@pytest.mark.parametrize(
    "rule,src,want",
    [(rule, src, want) for rule, cases in CASES.items() for src, want in cases.items()],
)
def test_rule(rule, src, want):
    assert word(src) == want, f"[{rule}] {src}"


def test_long_vowels():
    assert word("ਪੱਕਾ", long_vowels=True) == "pakkaa"
    assert word("ਠੀਕ", long_vowels=True) == "theek"
    assert word("ਕੁੜੀਆਂ", long_vowels=True) == "kudeeyaan"


def test_parse_then_emit_without_rules():
    # without rules every inherent 'a' is spoken
    assert emit(parse("ਕਰਨਾ", ALPHABET)) == "karana"


def test_phrase_exceptions():
    table = {"ਸੱਚ ਮੁੱਚ": "sach much", "ਦਿਨ-ਬ-ਦਿਨ": "din-b-din"}
    assert convert("ਹਾਂ ਸੱਚ  ਮੁੱਚ!", exceptions=table) == "han sach much!"
    assert convert("ਦਿਨ-ਬ-ਦਿਨ ਵਧਦਾ", exceptions=table) == "din-b-din vadhda"
    # a phrase must match whole words only
    assert convert("ਸੱਚ ਮੁੱਚਾ", exceptions=table) == "sach mucha"
