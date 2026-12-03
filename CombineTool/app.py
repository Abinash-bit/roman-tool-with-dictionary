"""Punjabi Studio: Punjabi / Hindi dictionary editor + casual Roman converter.

Run from this folder:
    python -m uvicorn app:app --reload
Then open http://127.0.0.1:8000

One page, two tabs in the top menu:

* Dictionary       - edit native word -> Roman word pairs, map words from
                     subtitle files, import and export. One dictionary per
                     language: Punjabi (pa, Gurmukhi) and Hindi (hi, Devanagari).
* Roman Converter  - convert Gurmukhi and/or Devanagari text or .srt files to
                     casual Roman (romanizer/ package). Words in a language's
                     dictionary override that language's built-in rules.

There is no login: this is meant to run on your own computer. Anyone who can
open the page can edit the dictionary, so do not put it on the internet as is.
"""
from __future__ import annotations

import os
import threading
import time
import unicodedata
from contextlib import asynccontextmanager
from typing import Any, Literal

from dotenv import load_dotenv

load_dotenv()  # Must run before importing storage, which reads the R2 settings.

import storage  # noqa: E402
from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from mapper import decode_srt, map_words  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402
from romanizer import convert, convert_srt, convert_word, looks_like_srt  # noqa: E402
from romanizer.engine import prepare  # noqa: E402
from romanizer.languages import LANGUAGES as SCRIPTS  # noqa: E402
from romanizer.languages import detect, select  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

# One dictionary per language. "pa" = Punjabi (Gurmukhi), "hi" = Hindi (Devanagari).
Language = Literal["pa", "hi"]
LANGUAGES: tuple[str, ...] = ("pa", "hi")
DEFAULT_LANGUAGE = "pa"
# The converter can also pick the language of each word from its script.
ConvertLanguage = Literal["auto", "pa", "hi"]

MAX_FILE_BYTES = 10 * 1024 * 1024      # 10 MB per subtitle file (mapper)
MAX_MAP_BYTES = 25 * 1024 * 1024       # two uploads plus multipart overhead
MAX_ENTRIES = 200_000                  # dictionary entries
MAX_STORE_BYTES = 50 * 1024 * 1024     # dictionary save request
MAX_CONVERT_CHARS = 2_000_000          # text or .srt content sent to the converter
MAX_CONVERT_BYTES = 10 * 1024 * 1024   # converter request (Gurmukhi is 3 bytes/char)

# Converter word overrides are cached for this long. Saves made through this
# server clear the cache at once; the timeout only matters if the dictionary
# is changed some other way (another server, a script, R2 directly).
OVERRIDES_TTL_SECONDS = 30

_dictionary_lock = threading.Lock()
_overrides_lock = threading.Lock()
_overrides_cache: dict[str, tuple[float, dict[str, str]]] = {}   # language -> (time, table)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        if storage.migrate_legacy_dictionary(DEFAULT_LANGUAGE):
            print("Copied dictionary.json into data/dictionaries/pa.json.", flush=True)
    except Exception as exc:  # pragma: no cover - start-up diagnostics only
        print(f"Warning: could not migrate the legacy dictionary: {exc}", flush=True)
    print(f"Punjabi Studio dictionary storage: {storage.storage_description()}", flush=True)
    yield


app = FastAPI(title="Punjabi Studio", version="4.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# --------------------------------------------------------------------------
# Request guards / security headers
# --------------------------------------------------------------------------
def _origin_allowed(request: Request) -> bool:
    """Block write requests sent by other websites open in the same browser."""
    origin = request.headers.get("origin")
    if not origin:
        return True
    host = request.headers.get("host", "")
    return bool(host) and origin.rstrip("/") == f"{request.url.scheme}://{host}"


def _body_limit(path: str, method: str) -> int | None:
    if method == "PUT" and path == "/api/dictionary":
        return MAX_STORE_BYTES
    if method == "POST" and path == "/api/map":
        return MAX_MAP_BYTES
    if method == "POST" and path == "/api/dictionary/add":
        return MAX_CONVERT_BYTES
    if method == "POST" and path.startswith("/api/convert"):
        return MAX_CONVERT_BYTES
    return None


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    path = request.url.path

    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and path.startswith("/api/"):
        if not _origin_allowed(request):
            return JSONResponse(status_code=403, content={"detail": "Cross-origin request blocked."})

    length = request.headers.get("content-length")
    limit = _body_limit(path, request.method)
    if limit and length and length.isdigit() and int(length) > limit:
        return JSONResponse(status_code=413, content={"detail": "Request body is too large."})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )
    if path.startswith("/api/") or path == "/":
        response.headers["Cache-Control"] = "no-store"
    return response


# --------------------------------------------------------------------------
# Page
# --------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"), media_type="text/html")


@app.get("/api/health")
def health():
    return {"status": "ok", "app": app.title, "version": app.version}


# --------------------------------------------------------------------------
# Dictionary
# --------------------------------------------------------------------------
class Entry(BaseModel):
    key: str = Field(min_length=1, max_length=5000)
    type: Literal["string", "number", "boolean", "null", "json"]
    value: Any


class DictionaryPayload(BaseModel):
    entries: list[Entry] = Field(default_factory=list)
    baseSavedAt: str | None = None


def _value_problem(kind: str, value: Any) -> str | None:
    if kind == "string" and not isinstance(value, str):
        return "must be text"
    if kind == "number" and (isinstance(value, bool) or not isinstance(value, (int, float))):
        return "must be a number"
    if kind == "boolean" and not isinstance(value, bool):
        return "must be true or false"
    if kind == "null" and value is not None:
        return "must be null"
    if kind == "json" and not isinstance(value, (dict, list)):
        return "must be a JSON object or array"
    return None


def _validate_entries(payload: DictionaryPayload) -> list[dict[str, Any]]:
    if len(payload.entries) > MAX_ENTRIES:
        raise HTTPException(413, f"The dictionary can hold at most {MAX_ENTRIES:,} entries.")
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in payload.entries:
        key = unicodedata.normalize("NFC", item.key).strip()
        if not key:
            raise HTTPException(422, "Every entry needs a non-empty key.")
        problem = _value_problem(item.type, item.value)
        if problem:
            raise HTTPException(422, f'The value for "{key}" {problem}.')
        if key in seen:
            raise HTTPException(422, f'Duplicate key "{key}".')
        seen.add(key)
        entries.append({"key": key, "type": item.type, "value": item.value})
    return entries


LangParam = Query(DEFAULT_LANGUAGE, description="Dictionary language: pa (Punjabi) or hi (Hindi)")


@app.get("/api/dictionary")
def get_dictionary(lang: Language = LangParam):
    entries, saved_at = storage.read_dictionary(lang)
    return {"entries": entries, "savedAt": saved_at, "canEdit": True, "language": lang}


@app.put("/api/dictionary")
def put_dictionary(payload: DictionaryPayload, lang: Language = LangParam):
    entries = _validate_entries(payload)
    with _dictionary_lock:
        _, current_saved_at = storage.read_dictionary(lang)
        if payload.baseSavedAt is not None and payload.baseSavedAt != current_saved_at:
            raise HTTPException(
                status_code=409,
                detail="The dictionary was changed in another browser tab. Reload before saving.",
            )
        saved_at = storage.iso_now()
        storage.write_dictionary(lang, entries, saved_at, updated_by=None)
    _forget_overrides(lang)
    return {"count": len(entries), "savedAt": saved_at}


@app.delete("/api/dictionary")
def clear_dictionary(lang: Language = LangParam):
    with _dictionary_lock:
        storage.delete_dictionary(lang)
    _forget_overrides(lang)
    return {"count": 0, "savedAt": None}


class NewWord(BaseModel):
    key: str = Field(min_length=1, max_length=5000)
    value: str = Field(max_length=5000)


class AddWordsPayload(BaseModel):
    entries: list[NewWord] = Field(max_length=MAX_ENTRIES)


SCRIPT_NAMES = {"pa": "Gurmukhi", "hi": "Devanagari"}
_INVISIBLE = dict.fromkeys(map(ord, "​‌‍﻿"))


def _compare_key(key: str) -> str:
    """Keys that look identical count as the same key (as in the editor)."""
    return unicodedata.normalize("NFC", key).translate(_INVISIBLE).strip()


@app.post("/api/dictionary/add")
def add_to_dictionary(payload: AddWordsPayload, lang: Language = LangParam):
    """Add new word pairs to one dictionary, e.g. from the converter's word review.

    The same rules as the dictionary editor apply: a key that is already in the
    dictionary, a Roman spelling another word already uses, or a word in the
    other language's script is skipped (with the reason), never overwritten.
    """
    language = SCRIPTS[lang]
    with _dictionary_lock:
        entries, _ = storage.read_dictionary(lang)
        keys = {_compare_key(entry["key"]) for entry in entries}
        values = {entry["value"]: entry["key"] for entry in entries if entry["type"] == "string"}
        added: list[dict[str, Any]] = []
        skipped: list[dict[str, str]] = []
        for item in payload.entries:
            key = unicodedata.normalize("NFC", item.key).strip()
            value = " ".join(item.value.split())
            if not value:
                why = "no Roman spelling"
            elif detect(key) is not language:
                why = f"not written in {SCRIPT_NAMES[lang]}"
            elif _compare_key(key) in keys:
                why = "already in the dictionary"
            elif value in values:
                why = f'Roman word already used by "{values[value]}"'
            else:
                added.append({"key": key, "type": "string", "value": value})
                keys.add(_compare_key(key))
                values[value] = key
                continue
            skipped.append({"key": key, "value": value, "why": why})
        total = len(entries) + len(added)
        if total > MAX_ENTRIES:
            raise HTTPException(413, f"The dictionary can hold at most {MAX_ENTRIES:,} entries.")
        saved_at = None
        if added:
            saved_at = storage.iso_now()
            storage.write_dictionary(lang, entries + added, saved_at, updated_by=None)
    if added:
        _forget_overrides(lang)
    return {"added": len(added), "skipped": skipped, "count": total, "savedAt": saved_at}


# --------------------------------------------------------------------------
# Subtitle word mapper
# --------------------------------------------------------------------------
async def _read_srt(upload: UploadFile, label: str) -> str:
    if not (upload.filename or "").lower().endswith(".srt"):
        raise HTTPException(400, f"{label} must be a .srt file.")
    raw = await upload.read()
    if len(raw) > MAX_FILE_BYTES:
        raise HTTPException(413, f"{label} is larger than 10 MB.")
    return decode_srt(raw)


@app.post("/api/map")
async def create_mapping(native_file: UploadFile = File(...), roman_file: UploadFile = File(...)):
    """Pair native-script (Gurmukhi or Devanagari) and Roman subtitle words into a {native: roman} mapping."""
    native_text = await _read_srt(native_file, "Native-script file")
    roman_text = await _read_srt(roman_file, "Roman file")
    mapping = map_words(roman_text, native_text)
    return {"count": len(mapping), "mapping": mapping}


# --------------------------------------------------------------------------
# Roman converter (uses the dictionary as word overrides)
# --------------------------------------------------------------------------
class ConvertPayload(BaseModel):
    text: str = Field(max_length=MAX_CONVERT_CHARS)
    longVowels: bool = False
    capitalize: bool = True
    lang: ConvertLanguage = "auto"


class SrtPayload(BaseModel):
    content: str = Field(max_length=MAX_CONVERT_CHARS)
    longVowels: bool = False
    capitalize: bool = True
    lang: ConvertLanguage = "auto"


def _forget_overrides(lang: str) -> None:
    with _overrides_lock:
        _overrides_cache.pop(lang, None)


def _dictionary_table(lang: str) -> dict[str, str]:
    """{native word: Roman spelling} from one language's text entries (cached)."""
    now = time.monotonic()
    with _overrides_lock:
        cached = _overrides_cache.get(lang)
        if cached and now - cached[0] < OVERRIDES_TTL_SECONDS:
            return cached[1]
    entries, _ = storage.read_dictionary(lang)
    table = {
        unicodedata.normalize("NFC", entry["key"]).strip(): entry["value"].strip()
        for entry in entries
        if entry["type"] == "string" and isinstance(entry["value"], str) and entry["value"].strip()
    }
    with _overrides_lock:
        _overrides_cache[lang] = (now, table)
    return table


def _overrides(lang: str) -> dict[str, str]:
    """Word overrides for the converter: one dictionary, or both for "auto".

    Punjabi keys are Gurmukhi and Hindi keys are Devanagari, so the two tables
    never compete for the same word.
    """
    langs = LANGUAGES if lang == "auto" else (lang,)
    table: dict[str, str] = {}
    for code in langs:
        table.update(_dictionary_table(code))
    return table


@app.post("/api/convert")
def convert_text(payload: ConvertPayload):
    """Convert Gurmukhi / Devanagari text to Roman. Pasted subtitle text keeps its timestamps."""
    table = _overrides(payload.lang)
    options = dict(long_vowels=payload.longVowels, exceptions=table,
                   capitalize=payload.capitalize, lang=payload.lang)
    if looks_like_srt(payload.text):
        return {"roman": convert_srt(payload.text, **options), "srt": True, "overrides": len(table)}
    return {"roman": convert(payload.text, **options), "srt": False, "overrides": len(table)}


@app.post("/api/convert/srt")
def convert_srt_file(payload: SrtPayload):
    """Convert the text lines of a Gurmukhi / Devanagari .srt file; cue numbers and timestamps are kept."""
    result = convert_srt(
        payload.content,
        long_vowels=payload.longVowels,
        exceptions=_overrides(payload.lang),
        capitalize=payload.capitalize,
        lang=payload.lang,
    )
    return {"srt": result}


class WordsPayload(BaseModel):
    content: str = Field(max_length=MAX_CONVERT_CHARS)
    longVowels: bool = False
    lang: ConvertLanguage = "auto"


MAX_REVIEW_WORDS = 20_000


@app.post("/api/convert/words")
def convert_words(payload: WordsPayload):
    """Every distinct native word in a text or .srt file, with the Roman spelling
    the converter gives it, so the spellings can be checked and added to the
    dictionary. Words are listed in the order they first appear.

    source: "dictionary" (spelled by the user's dictionary), "built-in" (the
    language pack's own word list) or "rules" (worked out by the rules).
    """
    text = prepare(payload.content.lstrip("\ufeff"))
    found: dict[str, dict[str, Any]] = {}
    truncated = False
    for language in select(payload.lang):
        table = _dictionary_table(language.code)
        for match in language.alphabet.word_re.finditer(text):
            word = match.group()
            item = found.get(word)
            if item:
                item["count"] += 1
                continue
            if len(found) >= MAX_REVIEW_WORDS:
                truncated = True
                continue
            if word in table:
                source = "dictionary"
            elif word in language.builtin:
                source = "built-in"
            else:
                source = "rules"
            found[word] = {
                "word": word,
                "lang": language.code,
                "roman": convert_word(word, long_vowels=payload.longVowels,
                                      exceptions=table, lang=language.code),
                "source": source,
                "count": 1,
                "at": match.start(),
            }
    words = sorted(found.values(), key=lambda item: item["at"])
    for item in words:
        del item["at"]
    return {"words": words, "truncated": truncated}
