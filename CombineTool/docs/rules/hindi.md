# Hindi romanization rules

Target style: **casual Roman (Hinglish)**, the way Hindi is typed on WhatsApp
(`मुझे नहीं पता कि वह कहाँ रहता है` → `mujhe nahi pata ki woh kahan rehta hai`).

Hindi uses the same engine as Punjabi ([punjabi.md](punjabi.md)):
exception list → parse into syllables → rules in order → emit. Only the letter
table, the rule list and the built-ins are different.

| | File |
|---|---|
| Letter table | [hindi/alphabet.py](../../romanizer/hindi/alphabet.py) |
| Rules H1–H5 | [hindi/rules.py](../../romanizer/hindi/rules.py) |
| Rules shared with Punjabi | [common_rules.py](../../romanizer/common_rules.py) |
| Built-in exceptions | [hindi/\_\_init\_\_.py](../../romanizer/hindi/__init__.py) |
| Tests (every example here) | [tests/test_rules_hindi.py](../../tests/test_rules_hindi.py) |

---

## Base tables (hindi/alphabet.py)

| Devanagari | Roman | Notes |
|---|---|---|
| क ख ग घ ङ | k kh g gh n | |
| च छ ज झ ञ | ch chh j jh n | |
| ट ठ ड ढ ण | t th d dh n | |
| त थ द ध न | t th d dh n | |
| प फ ब भ म | p ph b bh m | फ is `ph` (फल → phal); फ़ is `f` |
| य र ल व | y r l v | |
| श ष स ह | sh sh s h | |
| क़ ख़ ग़ ज़ फ़ ड़ ढ़ | k kh g z f d dh | nukta forms |
| ज्ञ | gy | ज्ञान → gyan |
| ा ि ी ु ू | a i i u u | long style: aa i ee u oo |
| े ै ो ौ ृ ॉ | e ai o au ri o | कृपा → kripa, डॉक्टर → doktar |
| अ आ इ ई उ ऊ ए ऐ ओ औ ऋ | a aa i ee u oo e ai o au ri | independent vowels; H4 shortens them inside words |

Differences from Punjabi: Hindi has no addak, so doubled consonants come from
conjuncts (पक्का → pakka). ऐ / ै are always `ai` (ऐसा → aisa, है → hai). There
is no ਹੈ-contraction rule.

**Marks**

| Mark | Effect | Example |
|---|---|---|
| ं ँ (nasal) | `m` before p/b/m, else `n` | संबंध → sambandh, हिंदी → hindi |
| ् (virama) | consonant has no vowel | प्यार → pyar, क्या → kya |
| ्ह | aspirates the consonant before it | तुम्हारा → tumhara |
| ० – ९ । ॥ | 0–9 . . | |

---

## H1. च्च / च्छ → `cch`

बच्चा → baccha, अच्छा → accha, सच्ची → sacchi.

## H2. Schwa (inherent a) deletion

**H2a. Final.** A word-final `a` is silent (घर → ghar, धर्म → dharm, शब्द → shabd).
The exception is a cluster ending in **य, र or व**, where it is spoken:
मित्र → mitra, पत्र → patra, वाक्य → vakya.

**H2b. Medial.** This is the same rule as Punjabi R2b: an `a` between two syllables that keep their vowels is
silent, working right to left. करना → karna, समझना → samajhna, कमरा → kamra,
लड़कियाँ → ladkiyan, पत्रकार → patrakar.

Known weak spot: compounds, and words like ज़िंदगी (rules give `zindgi`). Use
exceptions for these.

## H3. `a` + ह that lost its vowel → `eh`

| Changes | Stays |
|---|---|
| कहना → kehna | कहा → kaha (ह keeps ा) |
| रहता → rehta | बहुत → bahut (ह keeps ु) |
| पहले → pehle | महल → mahal (ह keeps its a) |
| यह → yeh, सुबह → subeh | बहन → bahan |

H3 runs after schwa deletion because it depends on whether ह lost its vowel.
That's why शहर (`shahar` by rule) is a built-in exception (`shehar`).

## H4. Vowel glides (shared with Punjabi R3b)

| Pattern | Roman | Examples |
|---|---|---|
| a/aa + ई | ayi | गई → gayi, नई → nayi |
| vowel + ए | ye | गए → gaye, आइए → aaiye, जाएगा → jayega |
| short style: final आ, any ई, ऊ | a, i, u | हुआ → hua, हुई → hui |

## H5. Final ें / एँ → `ein`

में → mein, करें → karein, बातें → batein, जाएँ → jayein, उन्हें → unhein.

---

## Built-in exceptions

These very common words are spelled one fixed way in Hinglish, and no rule produces that spelling:

नहीं → nahi · हूँ → hoon · हाँ → haan · वह / वो → woh · क्यों → kyun · हम → hum ·
माँ → maa · गाँव → gaon · शहर → shehar · भाई → bhai · ज़िंदगी → zindagi · दुःख → dukh · ॐ → om

Your own Hindi words go in the same [data/exceptions.json](../../data/exceptions.json)
as the Punjabi ones. One list can hold both scripts, and phrases work the same way
(`"बहुत बहुत": "bahut-bahut"`).

## Open style choices

These are one-line changes in `hindi/alphabet.py` or `common_rules.py`:

- **व**: `v` (vahan) or `w` (wahan)
- **फ**: `ph` (phir) or `f` (fir)
- **ा + ई**: `ayi` (padhayi, kamayi) or `ai` (padhai, kamai)
- **ं at the end of ी**: `in` (kahin), with नहीं → nahi as an exception
