"""Punjabi romanization rules, applied in order (see RULES at the bottom).

Rule ids match docs/rules/punjabi.md; tests/test_rules_punjabi.py checks each.
Vowels are compared by code (see script.py): "i" = ਿ, "aa" = ਾ, ...
"""
from ..common_rules import final_schwa, is_last, medial_schwa, vowel_glides


# --------------------------------------------------------------------------
# R1  ਹ colouring
# --------------------------------------------------------------------------
def ha_with_sihari(sylls, long_vowels):
    """R1a. Inherent 'a' + ਹਿ  ->  'eh'.

    ਕਹਿ -> keh, ਪਹਿਲਾਂ -> pehlan, ਕਹਿੰਦੀ -> kehindi (nasal keeps the i),
    ਸ਼ਹਿਰ -> shehar, ਬਹਿਸ -> behas (one final consonant gets an 'a' back).
    """
    for i in range(1, len(sylls)):
        h, p = sylls[i], sylls[i - 1]
        if not (h.base == "h" and h.sign == "i" and not h.indep and not p.sign
                and p.vowel == "a" and not p.nasal):
            continue
        p.vowel, p.kind = "e", "exp"
        rest = sylls[i + 1:]
        if h.nasal:
            h.vowel = "i"
        elif len(rest) == 1 and rest[0].inherent and not rest[0].nasal:
            h.vowel = "a"
        else:
            h.vowel = ""
        h.kind = "exp"


def vowel_before_ha(sylls, long_vowels):
    """R1b. ਿ before ਹ -> 'e';  ੁ before ਹ or ਹੋ -> 'o'.

    ਇਹ -> eh, ਕਿਹਾ -> keha, ਮਿਹਨਤ -> mehnat,
    ਉਹ -> oh, ਸੁਹਣਾ -> sohna, ਮੁਹੱਬਤ -> mohabbat  (but ਤੁਹਾਡਾ -> tuhada).
    """
    for i in range(len(sylls) - 1):
        p, h = sylls[i], sylls[i + 1]
        if h.base != "h" or p.nasal:
            continue
        if p.sign == "i":
            p.vowel = "e"
        elif p.sign == "u" and h.sign in ("", "o"):
            p.vowel = "o"                        # ਉਹ -> oh, ਉਹੋ -> oho


# --------------------------------------------------------------------------
# R3a  ਿ + vowel
# --------------------------------------------------------------------------
def sihari_glide(sylls, long_vowels):
    """R3a. ਿ followed by an independent vowel turns into 'ey'.

    ਿਆ at the end, before ਂ or before another vowel -> 'eya':
        ਗਿਆ -> geya, ਮੁੰਡਿਆਂ -> mundeyan, ਦਿਆਂਗੇ -> deyange,
        ਲਿਆਉਂਦਾ -> leyaunda          (but ਪਿਆਰ -> piyaar, see R3b)
    final ਿਐ is the contraction of ਿਆ ਹੈ -> 'eya ae':  ਮਾਰਿਐ -> mareya ae
    final ਿਓ / ਿਉ -> 'eyo', or 'eo' in a one-syllable word:
        ਰੱਖਿਓ -> rakheyo, ਪਾਸਿਓਂ -> paseyon, ਘਿਓ -> gheo
    After a vowel ਇ is dropped instead:  ਆਇਆ -> aaya, ਸਮਝਾਇਆ -> samjhaya
    """
    for i in range(1, len(sylls)):
        s, p = sylls[i], sylls[i - 1]
        if not (s.indep and not s.onset and p.sign == "i" and not p.nasal):
            continue
        final = is_last(sylls, i)
        nxt = sylls[i + 1] if not final else None
        one_syllable = not any(x.vowel for x in sylls[:i - 1])
        if s.sign == "aa" and (final or s.nasal or nxt.indep):
            s.vowel = "aa" if long_vowels and not final else "a"
            glide = "y"
        elif s.sign == "ai" and final:
            s.vowel = "a ae"
            glide = "y"
        elif s.sign in ("o", "u") and final:
            s.vowel = "o"
            glide = "" if one_syllable else "y"
        else:
            continue
        if p.indep:
            if i >= 2 and sylls[i - 2].vowel:
                p.vowel = ""                     # ਆਇਆ -> aa + ya
        else:
            p.vowel = "e"
        s.onset = glide


# --------------------------------------------------------------------------
# R4  Word endings
# --------------------------------------------------------------------------
def final_nasal_u(sylls, long_vowels):
    """R4a. A nasal after a word-final ੁ/ੂ is not written:
    ਨੂੰ -> nu, ਸਾਨੂੰ -> sanu, ਤੈਨੂੰ -> tainu."""
    last = sylls[-1] if sylls else None
    if last and not last.indep and last.sign in ("u", "uu") and last.nasal:
        last.nasal = False


def ai_sign(sylls, long_vowels):
    """R4b. The ੈ sign.

    * Inside a word, and with a nasal:   'ai'   ਪੈਸਾ -> paisa, ਮੈਂ -> main
    * Final, in a one-syllable word:     'ae'   ਪੈ -> pae, ਲੈ -> lae
    * Final, in a longer word it is the contraction of ਹੈ:
        ਜਾਂਦੈ -> janda ae, ਜਾਂਦੈਂ -> janda aen
    """
    if not sylls:
        return
    i = len(sylls) - 1
    s = sylls[i]
    if s.sign != "ai" or s.indep:
        return
    if any(x.vowel for x in sylls[:i]):
        s.vowel = "a ae"
    elif not s.nasal:
        s.vowel = "ae"


# The order in which the rules run.
RULES = [
    ha_with_sihari,    # R1a
    vowel_before_ha,   # R1b
    final_schwa,       # R2a  (common)
    medial_schwa,      # R2b  (common)
    sihari_glide,      # R3a
    vowel_glides,      # R3b  (common)
    final_nasal_u,     # R4a
    ai_sign,           # R4b
]
