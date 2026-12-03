"""One block of examples per rule in romanizer/hindi/rules.py (docs/rules/hindi.md).

Run:  python -m pytest
"""
import pytest

from romanizer import convert, convert_word


def word(w, **kw):
    return convert_word(w, exceptions={}, lang="hi", **kw)


CASES = {
    # Base: consonants, matras, nasals, nukta, conjuncts
    "base": {
        "घर": "ghar", "पानी": "pani", "ठीक": "thik", "दिल": "dil",
        "मैं": "main", "हैं": "hain", "कैसे": "kaise", "और": "aur",
        "क्या": "kya", "प्यार": "pyar", "पक्का": "pakka", "तुम्हारा": "tumhara",
        "ज़रूर": "zarur", "फ़िल्म": "film", "क़रीब": "karib", "लड़का": "ladka",
        "पढ़ना": "padhna", "कृपा": "kripa", "ज्ञान": "gyan",
        "संबंध": "sambandh", "हिंदी": "hindi", "गंगा": "ganga",
    },
    "H1 double_ch": {"अच्छा": "accha", "बच्चा": "baccha", "सच्ची": "sacchi"},
    "H2a final_schwa_after_cluster": {
        "मित्र": "mitra", "पत्र": "patra", "वाक्य": "vakya",
        "धर्म": "dharm", "शब्द": "shabd", "न": "na",
    },
    "H2b medial_schwa": {
        "करना": "karna", "समझना": "samajhna", "कमरा": "kamra", "अपना": "apna",
        "लड़कियाँ": "ladkiyan", "पत्रकार": "patrakar", "अंदर": "andar",
    },
    "H3 ha_after_a": {
        "कहना": "kehna", "रहता": "rehta", "पहले": "pehle", "यह": "yeh",
        "मेहनत": "mehnat", "कहा": "kaha", "बहुत": "bahut", "महल": "mahal",
        "बहन": "bahan",
    },
    "H4 vowel_glides": {
        "हुआ": "hua", "हुई": "hui", "गई": "gayi", "गए": "gaye", "नई": "nayi",
        "आइए": "aaiye", "जाएगा": "jayega",
    },
    "H5 final_e_nasal": {
        "में": "mein", "करें": "karein", "बातें": "batein", "जाएँ": "jayein",
        "उन्हें": "unhein",
    },
    "built-ins": {"नहीं": "nahi", "हूँ": "hoon", "वह": "woh", "क्यों": "kyun", "हम": "hum"},
}


@pytest.mark.parametrize(
    "rule,src,want",
    [(rule, src, want) for rule, cases in CASES.items() for src, want in cases.items()],
)
def test_rule(rule, src, want):
    assert word(src) == want, f"[{rule}] {src}"


def test_long_vowels():
    assert word("पानी", long_vowels=True) == "paanee"
    assert word("दूर", long_vowels=True) == "door"


def test_sentence():
    assert convert("मैं ठीक हूँ, आप कैसे हैं? मुझे नहीं पता।", capitalize=True) == \
        "main thik hoon, aap kaise hain? Mujhe nahi pata."
    assert convert("२०२६ में") == "2026 mein"


def test_mixed_scripts_and_lang_switch():
    text = "ਮੈਂ ਠੀਕ ਹਾਂ और मैं भी ठीक हूँ"
    assert convert(text) == "main thik han aur main bhi thik hoon"
    assert convert(text, lang="hi") == "ਮੈਂ ਠੀਕ ਹਾਂ aur main bhi thik hoon"
    assert convert(text, lang="pa") == "main thik han और मैं भी ठीक हूँ"
    with pytest.raises(ValueError):
        convert(text, lang="xx")


def test_hindi_exceptions_and_phrases():
    table = {"राहुल": "Rahul", "बहुत बहुत": "bahut-bahut"}
    assert convert("राहुल को बहुत  बहुत धन्यवाद", exceptions=table) == "Rahul ko bahut-bahut dhanyavad"
