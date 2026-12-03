"""Hindi romanization rules, applied in order (see RULES at the bottom).

Rule ids match docs/rules/hindi.md; tests/test_rules_hindi.py checks each.
Vowels are compared by code (see script.py): "e" = े, "aa" = ा, ...
"""
from ..common_rules import final_schwa, medial_schwa, vowel_glides


def double_ch(sylls, long_vowels):
    """H1. च्च / च्छ -> 'cch':  बच्चा -> baccha, अच्छा -> accha."""
    for i in range(1, len(sylls)):
        p, s = sylls[i - 1], sylls[i]
        if p.kind == "none" and p.onset == "ch" and s.onset in ("ch", "chh"):
            p.onset, s.onset = "c", "ch"


def final_schwa_after_cluster(sylls, long_vowels):
    """H2a. Final 'a' is silent (as in Punjabi), except after a cluster that
    ends in य, र or व, where it is spoken:
    घर -> ghar, धर्म -> dharm, but मित्र -> mitra, वाक्य -> vakya."""
    if (len(sylls) > 1 and sylls[-1].inherent and sylls[-2].kind == "none"
            and sylls[-1].base in ("y", "r", "v")):
        sylls[-1].kind = "exp"
        return
    final_schwa(sylls, long_vowels)


def ha_after_a(sylls, long_vowels):
    """H3. 'a' before a ह that lost its own vowel -> 'eh':
    कहना -> kehna, रहता -> rehta, पहले -> pehle, यह -> yeh.
    A ह that keeps its vowel is left alone: कहा -> kaha, बहुत -> bahut,
    महल -> mahal."""
    for i in range(1, len(sylls)):
        h, p = sylls[i], sylls[i - 1]
        if (h.base == "h" and h.kind == "dead" and not p.sign
                and p.vowel == "a" and not p.nasal):
            p.vowel = "e"


def final_e_nasal(sylls, long_vowels):
    """H5. Word-final ें / एँ -> 'ein':
    में -> mein, करें -> karein, बातें -> batein, जाएँ -> jayein."""
    last = sylls[-1] if sylls else None
    if last and last.sign == "e" and last.nasal:
        last.vowel = "ei"


# The order in which the rules run.
RULES = [
    double_ch,                   # H1
    final_schwa_after_cluster,   # H2a
    medial_schwa,                # H2b (common)
    ha_after_a,                  # H3
    vowel_glides,                # H4  (common)
    final_e_nasal,               # H5
]
