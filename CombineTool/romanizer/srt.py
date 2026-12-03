"""Subtitle (.srt) files.

Cue numbers, timestamps and blank lines are never touched. The case rule
compares each text line with the PREVIOUS TEXT LINE, even across cues:
  previous text line ended with . ? ! (or a closed [ ])  -> capital
  otherwise                                              -> lowercase
Capitals inside a line follow the same rules as plain text.
"""
import re

from .casing import TAG, capitalize_brackets, capitalize_dashes
from .engine import convert_line, prepare
from .languages import select
from .lexicon import merge

_TIMESTAMP = re.compile(
    r"^\s*\d{1,2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{1,2}:\d{2}:\d{2}[,.]\d{3}"
)
_LEAD = re.compile(rf"""^(\s*(?:{TAG}|["'(\[])*)([^\W\d_])""")
_END_PUNCT = re.compile(rf"""[.?!](?:["')\]]|{TAG})*\s*$""")
_MID_LINE = re.compile(rf"""([.?!]+(?:["')\]]|{TAG})*[ \t]+(?:{TAG}|["'(\[])*)([a-z])""")
_BRACKET_END = re.compile(rf"""\[[^\[\]]*\](?:["')]|{TAG})*\s*$""")   # "[Music]"


def looks_like_srt(text: str) -> bool:
    """True if the text contains at least one subtitle timestamp line."""
    return any(_TIMESTAMP.match(line) for line in text.splitlines())


def _skip(lines: list, i: int) -> bool:
    """True for blank lines, cue numbers and timestamp lines."""
    body = lines[i].rstrip("\r\n")
    stripped = body.strip()
    if not stripped or _TIMESTAMP.match(body):
        return True
    return stripped.isdigit() and i + 1 < len(lines) and bool(_TIMESTAMP.match(lines[i + 1]))


def _map_text_lines(text: str, fn) -> str:
    lines = text.splitlines(keepends=True)
    out = []
    for i, raw in enumerate(lines):
        if _skip(lines, i):
            out.append(raw)
            continue
        body = raw.rstrip("\r\n")
        out.append(fn(body) + raw[len(body):])
    return "".join(out)


def fix_srt_case(text: str) -> str:
    """Apply the capital-letter rule to the text lines of an .srt file."""
    prev_ended = None            # None until the first text line has been seen

    def fix(body):
        nonlocal prev_ended
        if prev_ended is not None:
            m = _LEAD.match(body)
            if m:
                ch = m.group(2).upper() if prev_ended else m.group(2).lower()
                body = m.group(1) + ch + body[m.end():]
        body = _MID_LINE.sub(lambda m: m.group(1) + m.group(2).upper(), body)
        body = capitalize_dashes(capitalize_brackets(body))
        prev_ended = bool(_END_PUNCT.search(body) or _BRACKET_END.search(body))
        return body

    return _map_text_lines(text, fix)


def convert_srt(text: str, long_vowels: bool = False, exceptions: dict = None,
                capitalize: bool = True, lang: str = "auto") -> str:
    """Convert the text lines of a Punjabi / Hindi .srt file to casual Roman."""
    langs = select(lang)
    table = merge(exceptions, langs)
    text = prepare(text.lstrip("﻿"))
    result = _map_text_lines(text, lambda body: convert_line(body, long_vowels, table, langs))
    return fix_srt_case(result) if capitalize else result
