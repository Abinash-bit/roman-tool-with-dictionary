"""Capital letters in the Roman output.

Only three things start with a capital: the word after . ? !, the first letter
inside and after a closed [ ], and the first letter after a dialogue dash.
Everything else stays lowercase.
"""
import re

TAG = r"(?:<[^>]+>|\{[^}]*\})"                      # subtitle tags: <i> </i> {\an8}

# . ? ! (optionally followed by a closing quote/bracket), whitespace, then an
# optional opening quote or bracket:  ho? "main -> ho? "Main
# The first word of the text and of each line is NOT capitalised on its own.
_SENTENCE_START = re.compile(r"""([.?!]+["')\]]*\s+["'(\[]*)([a-z])""")

# Closed square brackets: first letter inside [ ] and first letter after ]
# become capitals. An unclosed "[" is left alone.
_CLOSED_BRACKET = re.compile(rf"""\[([^\[\]]*)\]((?:["')]|{TAG}|[ \t])*)([a-z]?)""")

# Dialogue dash: first letter after a "-" that starts a line or follows a space.
# -ajae pal!  ->  -Ajae pal!      -[shekh] -> -[Shekh]
_DASH_START = re.compile(
    rf"""((?:^|(?<=\s))[-–—](?:{TAG}|["'(\[]|[ \t])*)([a-z])""",
    re.M,
)


def capitalize_sentences(text: str) -> str:
    """Capitalise the first letter of the word that follows . ? or !"""
    return _SENTENCE_START.sub(lambda m: m.group(1) + m.group(2).upper(), text)


def capitalize_brackets(text: str) -> str:
    """[sangeet] main -> [Sangeet] Main"""
    def fix(m):
        inner = re.sub(r"^(\W*)([^\W\d_])",
                       lambda k: k.group(1) + k.group(2).upper(), m.group(1))
        return "[" + inner + "]" + m.group(2) + m.group(3).upper()
    return _CLOSED_BRACKET.sub(fix, text)


def capitalize_dashes(text: str) -> str:
    return _DASH_START.sub(lambda m: m.group(1) + m.group(2).upper(), text)


def capitalize_all(text: str) -> str:
    return capitalize_dashes(capitalize_brackets(capitalize_sentences(text)))
