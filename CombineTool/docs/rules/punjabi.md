# Punjabi romanization rules

Target style: **casual Roman**, the way Punjabi is typed on WhatsApp
(`ਮੈਂ ਤੈਨੂੰ ਕਿਹਾ ਸੀ` → `main tainu keha si`).

Each word goes through this pipeline:

1. **Exception list.** If the word (or a phrase it belongs to) is in the list, that spelling wins and no rule runs.
2. **Parse.** The word is split into syllables, one per consonant or independent vowel ([syllables.py](../../romanizer/syllables.py)), using the tables in [alphabet.py](../../romanizer/punjabi/alphabet.py).
3. **Rules R1–R4.** They run in the order below ([rules.py](../../romanizer/punjabi/rules.py)).
4. **Emit.** The syllables are joined into Roman text.

Every example on this page is a test in [tests/test_rules_punjabi.py](../../tests/test_rules_punjabi.py).

---

## Base tables (punjabi/alphabet.py)

| Gurmukhi | Roman | Notes |
|---|---|---|
| ਕ ਖ ਗ ਘ | k kh g gh | |
| ਚ ਛ ਜ ਝ | ch chh j jh | |
| ਟ ਠ ਡ ਢ ਣ | t th d dh n | retroflex = dental in casual style |
| ਤ ਥ ਦ ਧ ਨ | t th d dh n | |
| ਪ ਫ ਬ ਭ ਮ | p f b bh m | |
| ਯ ਰ ਲ ਵ ੜ | y r l v d | |
| ਸ ਹ | s h | |
| ਸ਼ ਖ਼ ਗ਼ ਜ਼ ਫ਼ ਲ਼ | sh kh g z f l | nukta forms |
| ਾ ਿ ੀ ੁ ੂ | a i i u u | long style: aa i ee u u |
| ੇ ੈ ੋ ੌ | e ai o au | ੈ also has rule R4b |
| ਅ ਆ ਇ ਈ ਉ ਊ ਏ ਐ ਓ ਔ | a aa i ee u oo e ae o au | independent vowels; R3b shortens them inside words |

**Marks**

| Mark | Effect | Example |
|---|---|---|
| ਂ ੰ (nasal) | `m` before p/b/m, else `n` | ਸੰਬੰਧ → sambandh, ਨਹੀਂ → nahin |
| ੱ (addak) | doubles the next consonant | ਪੱਕਾ → pakka, ਕਿੱਥੇ → kitthe |
| | …except ch, chh, kh, sh | ਸੱਚ → sach, ਇੱਛਾ → ichha, ਦੁੱਖ → dukh |
| ੍ (virama) | consonant has no vowel | ਪ੍ਰੇਮ → prem |
| ੍ਹ | aspirates the consonant before it | ਤੇਰ੍ਹਵੀਂ → terhvin, ਉਨ੍ਹਾਂ → unhan |
| ੦–੯ । ॥ | 0–9 . . | |

---

## R1: How ਹ changes the vowel before it

**R1a. Inherent a + ਹਿ → `eh`**

| | |
|---|---|
| ਕਹਿ → keh | ਪਹਿਲਾਂ → pehlan |
| ਕਹਿੰਦੀ → kehindi (a nasal keeps the `i`) | ਦੁਪਹਿਰ → dupehar |
| ਸ਼ਹਿਰ → shehar, ਬਹਿਸ → behas (one final consonant after it gets its `a` back) | |

**R1b. ਿ before ਹ → `e`; ੁ before ਹ or ਹੋ → `o`**

| | |
|---|---|
| ਇਹ → eh, ਕਿਹਾ → keha | ਮਿਹਨਤ → mehnat |
| ਉਹ → oh, ਉਹੋ → oho | ਸੁਹਣਾ → sohna, ਮੁਹੱਬਤ → mohabbat |
| ਤੁਹਾਡਾ → tuhada (ਹ has ਾ, so no change) | |

R1 runs before schwa deletion so that R2 cannot delete the `a` that R1 needs.

## R2: Schwa (inherent a) deletion (shared with Hindi, common_rules.py)

**R2a. Final:** a word-final inherent `a` is silent. ਘਰ → ghar, ਸਮਝ → samajh.
A one-letter word keeps it: ਨ → na.

**R2b. Medial:** an inherent `a` between two syllables that keep their vowels is
silent, working **right to left**. ਕਰਨਾ → karna, ਚਲਦਾ → chalda, ਸੁਣਨਾ → sunna,
ਸਮਝਦੀ → samajhdi.

The `a` is protected (never deleted) when it carries a nasal or addak (ਪੱਕਾ, ਮੰਗ).

Known weak spot: compound words. ਬੁਰਾਭਲਾ → burabhla, ਸਾਹਮਣੇ → sahamne. Put these in the exception list.

## R3: Vowel sequences

**R3a. ਿ + independent vowel → `ey…`**

| Pattern | Roman | Examples |
|---|---|---|
| ਿਆ at the end, before ਂ, or before another vowel | eya | ਗਿਆ → geya, ਮੁੰਡਿਆਂ → mundeyan, ਦਿਆਂਗੇ → deyange, ਲਿਆਉਂਦਾ → leyaunda |
| final ਿਐ (= ਿਆ ਹੈ) | eya ae | ਮਾਰਿਐ → mareya ae, ਜੰਮਿਐਂ → jammeya aen |
| final ਿਓ / ਿਉ | eyo (one syllable: eo) | ਰੱਖਿਓ → rakheyo, ਪਾਸਿਓਂ → paseyon, ਘਿਓ → gheo |
| ਇਆ after a vowel | ya | ਆਇਆ → aaya, ਸਮਝਾਇਆ → samjhaya |

ਿਆ in the middle of a word without a nasal stays `iya`: ਪਿਆਰ → piyaar (R3b).

**R3b. Independent vowels inside a word** (shared with Hindi, common_rules.py)

| Pattern | Roman | Examples |
|---|---|---|
| ਿ/ੀ + ਆ | iya | ਪਿਆਰ → piyaar, ਕੁੜੀਆਂ → kudiyan |
| a/aa + ਈ | ayi | ਆਈ → aayi, ਕਮਾਈ → kamayi, ਗਈ → gayi |
| any vowel + ਏ | ye | ਗਏ → gaye, ਹੋਏ → hoye, ਲਾਈਏ → layiye |
| short style: final ਆ, any ਈ, ਊ | a, i, u | ਦੀਆਂ → diyan, ਜਾਊਗੀ → jaugi |
| final ਅ after a vowel | silent | ਸ਼ੋਅ → sho |

A word-initial independent vowel keeps its full form: ਆਪ → aap, ਈਦ → eed.

## R4: Word endings

**R4a. Final ੂੰ / ੁੰ drops the nasal:** ਨੂੰ → nu, ਸਾਨੂੰ → sanu, ਤੂੰ → tu.

**R4b. ੈ**

| Position | Roman | Examples |
|---|---|---|
| inside a word, or with a nasal | ai | ਪੈਸਾ → paisa, ਮੈਂ → main, ਤੈਨੂੰ → tainu |
| final, one-syllable word | ae | ਪੈ → pae, ਲੈ → lae |
| final, longer word (contraction of ਹੈ) | a ae | ਜਾਂਦੈ → janda ae, ਜਾਂਦੈਂ → janda aen |

ਹੈ itself is a built-in exception (`hai`).

---

## Exceptions

Exceptions override all rules. They come from two places:

- `BUILTIN` in [punjabi/\_\_init\_\_.py](../../romanizer/punjabi/__init__.py): a handful of very common irregular words.
- [data/exceptions.json](../../data/exceptions.json): the editable list, uploaded through the web app.

Keys can be single words or **phrases** with spaces or hyphens (`ਸੱਚ ਮੁੱਚ`, `ਦਿਨ-ਬ-ਦਿਨ`).
Phrases match whole words only and ignore extra spaces between the words.
When a list is loaded, punctuation at the ends of a key is stripped (`ਰਹੂਗੀ!` → `ਰਹੂਗੀ`).

Use exceptions for:

- names and English loanwords (ਪ੍ਰੈਕਟਿਸ → practice, ਕੈਨੇਡਾ → Canada)
- compounds that break R2b (ਬੁਰਾਭਲਾ → burabhala)
- words where you want a spelling the rules don't give

## Adding or changing a rule

1. Find the pattern: `python tools/check_exceptions.py --show 100` lists exception entries the rules get wrong.
2. Write the rule as a function in `punjabi/rules.py` (or `common_rules.py` if Hindi needs it too) with a docstring and examples, and add it to `RULES` in the right place.
3. Add its examples to `CASES` in `tests/test_rules_punjabi.py` and a section to this file.
4. Run `python -m pytest` and `python tools/check_exceptions.py`. The "rules agree" count should go up, and no existing test should break.
