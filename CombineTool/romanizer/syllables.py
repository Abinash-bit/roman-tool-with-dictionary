"""Word -> syllables (parse) and syllables -> Roman text (emit).

The parser works for any script described by an Alphabet (script.py). A word
becomes a list of Syl objects, one per consonant or independent vowel. A
language's rules then edit that list before it is emitted.
"""
from dataclasses import dataclass

from .script import Alphabet


@dataclass
class Syl:
    onset: str = ""      # Roman consonant(s), e.g. "kh", "tt"
    vowel: str = ""      # Roman vowel, e.g. "a", "ee", "" (none)
    kind: str = "inh"    # inh  = inherent 'a', may be deleted by schwa rules
                         # exp  = fixed vowel (matra, nasal or addak protects it)
                         # none = consonant written with virama (cluster)
                         # dead = inherent 'a' deleted by a rule
    nasal: bool = False
    coda: str = ""       # visarga 'h'
    base: str = ""       # Roman of the consonant letter itself ("h" for ਹ/ह)
    sign: str = ""       # vowel code (see script.py), "" = plain/inherent 'a'
    indep: bool = False  # vowel written as an independent letter (ਆ ई ...)

    @property
    def inherent(self) -> bool:
        """True while the syllable still carries an unwritten 'a'."""
        return self.kind == "inh"


def parse(word: str, ab: Alphabet, long_vowels: bool = False) -> list:
    vowels = {**ab.short, **ab.long} if long_vowels else ab.short
    sylls: list = []
    geminate = False      # addak seen: double the next consonant
    join_ha = False       # virama + ਹ: aspirate the previous consonant
    i, n = 0, len(word)
    while i < n:
        last = sylls[-1] if sylls else None
        lig = next((k for k in ab.ligatures if word.startswith(k, i)), None)
        if lig:
            rom = ab.ligatures[lig]
            sylls.append(Syl(onset=rom, vowel="a", kind="inh", base=rom))
            i += len(lig)
            continue
        ch = word[i]
        if ch in ab.consonants:
            rom = ab.consonants[ch]
            if i + 1 < n and word[i + 1] == ab.nukta:
                rom = ab.nukta_forms.get(ch, rom)
                i += 1
            if join_ha and ch == ab.ha and last:
                # Subjoined ਹ (੍ਹ) aspirates the consonant before it:
                # ਤੇਰ੍ਹਵੀਂ -> terhvin, ਉਨ੍ਹਾਂ -> unhan
                last.onset += "h"
                last.vowel, last.kind = "a", "inh"
                join_ha = False
                i += 1
                continue
            join_ha = False
            base = rom
            if geminate:
                if rom not in ab.no_geminate:
                    rom = rom[:1] + rom
                geminate = False
            sylls.append(Syl(onset=rom, vowel="a", kind="inh", base=base))
        elif ch in ab.independent:
            code = ab.independent[ch]
            sylls.append(Syl(vowel=ab.indep_roman[code], kind="exp", sign=code, indep=True))
        elif ch in ab.signs:
            if last:
                code = ab.signs[ch]
                # carrier + matra (ੲ + ੀ) is spelled like the independent vowel
                last.vowel = ab.indep_roman.get(code, vowels[code]) if last.indep else vowels[code]
                last.sign, last.kind = code, "exp"
        elif ch in ab.nasals:
            if last:
                last.nasal = True
                if last.kind == "inh":
                    last.kind = "exp"
        elif ab.addak and ch == ab.addak:
            if last and last.kind == "inh":
                last.kind = "exp"
            geminate = True
        elif ch == ab.virama:
            if last:
                last.vowel, last.kind = "", "none"
                join_ha = i + 1 < n and word[i + 1] == ab.ha
        elif ab.visarga and ch == ab.visarga:
            if last:
                last.coda = "h"
        # other marks (stray nukta, yakash, udaat, avagraha) are ignored
        i += 1
    return sylls


def emit(sylls: list) -> str:
    out = []
    for idx, s in enumerate(sylls):
        text = s.onset + s.vowel
        if s.nasal:
            nxt = sylls[idx + 1] if idx + 1 < len(sylls) else None
            first = (nxt.onset or nxt.vowel)[:1] if nxt else ""
            text += "m" if first in ("p", "b", "m") else "n"
        out.append(text + s.coda)
    return "".join(out)
