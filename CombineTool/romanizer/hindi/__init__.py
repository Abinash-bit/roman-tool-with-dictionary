"""Hindi (Devanagari) language pack."""
from .alphabet import ALPHABET
from .rules import RULES

# Built-in overrides, checked before any rule. Very common words whose casual
# spelling the rules can't predict.
BUILTIN = {
    "नहीं": "nahi",
    "वह": "woh",
    "वो": "woh",
    "हाँ": "haan",
    "हां": "haan",
    "हूँ": "hoon",
    "हूं": "hoon",
    "क्यों": "kyun",
    "माँ": "maa",
    "गाँव": "gaon",
    "शहर": "shehar",
    "भाई": "bhai",
    "ज़िंदगी": "zindagi",
    "हम": "hum",
    "दुःख": "dukh",
    "ॐ": "om",
}
