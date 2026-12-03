"""Exception lists: whole words or phrases whose Roman spelling is fixed.

An exception always wins over the rules. Use it for names, English loanwords
and words the rules get wrong. Keys may be single words (ਪੰਜਾਬ, नहीं) or
phrases with spaces or hyphens (ਸੱਚ ਮੁੱਚ, ਦਿਨ-ਬ-ਦਿਨ). One list can hold both
Punjabi and Hindi keys; each language also has a few built-ins.
"""
import ast
import json
import re
import unicodedata
from functools import lru_cache

from .languages import ALL_LETTERS as LETTERS

MAX_BYTES = 1_000_000
MAX_ENTRIES = 50_000

_EDGE_JUNK = re.compile(f"^[^{LETTERS}]+|[^{LETTERS}]+$")
_NOT_LETTER = re.compile(f"[^{LETTERS}]")


def normalize_key(key: str) -> str:
    """NFC, single spaces, and no punctuation at the ends ("ਰਹੂਗੀ!" -> "ਰਹੂਗੀ")."""
    key = unicodedata.normalize("NFC", key)
    key = " ".join(key.split())
    return _EDGE_JUNK.sub("", key)


def normalize_table(data: dict) -> dict:
    clean = {}
    for key, value in data.items():
        key = normalize_key(key)
        if key:
            clean[key] = " ".join(value.split())
    return clean


def merge(extra: dict = None, langs: list = ()) -> dict:
    """Built-in exceptions of the given languages, overridden by `extra`."""
    table = {}
    for lang in langs:
        table.update(lang.builtin)
    if extra:
        table.update(extra)
    return table


@lru_cache(maxsize=8)
def _phrase_regex(keys: tuple):
    if not keys:
        return None
    parts = [r"\s+".join(map(re.escape, k.split(" "))) for k in keys]
    return re.compile(f"(?<![{LETTERS}])(?:{'|'.join(parts)})(?![{LETTERS}])")


def replace_phrases(text: str, table: dict) -> str:
    """Replace multi-word / hyphenated exception keys found in the text."""
    keys = tuple(sorted((k for k in table if _NOT_LETTER.search(k)), key=len, reverse=True))
    rx = _phrase_regex(keys)
    if rx is None:
        return text
    return rx.sub(lambda m: table[" ".join(m.group().split())], text)


# --------------------------------------------------------------------------
# Loading exception lists from uploaded files
# --------------------------------------------------------------------------
def _literal_dict(raw: str) -> dict:
    """Find the first dict literal in Python source, without running the code."""
    try:
        tree = ast.parse(raw)
    except (SyntaxError, RecursionError, MemoryError, ValueError) as err:
        line = getattr(err, "lineno", None)
        where = f" (problem near line {line})" if line else ""
        raise ValueError(f"Could not read the file as JSON or as a Python dictionary{where}.")
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.Expr)) and isinstance(node.value, ast.Dict):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, TypeError, RecursionError):
                raise ValueError("The dictionary may only contain plain text, with no variables or function calls.")
    raise ValueError("No dictionary found in the file.")


def parse_exceptions(raw: str) -> dict:
    """Parse an exceptions file: a JSON object or a Python dict literal.

    Python files are read with ast.literal_eval, so no uploaded code is ever executed.
    Both of these work:
        {"ਪੰਜਾਬ": "punjab"}
        EXCEPTIONS = {"ਪੰਜਾਬ": "punjab"}
    """
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise ValueError("The file is too large (limit 1 MB).")
    raw = raw.lstrip("﻿").strip()          # drop BOM from Windows editors
    if not raw:
        raise ValueError("The file is empty.")
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, RecursionError):
        data = _literal_dict(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected a dictionary of word: Roman spelling pairs.")
    if len(data) > MAX_ENTRIES:
        raise ValueError(f"Too many entries (limit {MAX_ENTRIES}).")
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError(f"Entry {key!r}: the word and its Roman spelling must both be text.")
    return normalize_table(data)
