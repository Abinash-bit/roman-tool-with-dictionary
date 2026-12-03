"""Dictionary storage: a local JSON file or Cloudflare R2.

* Local (default): ``data/dictionaries/pa.json``
* Cloudflare R2:   ``dictionaries/pa.json`` (prefix configurable in .env)

The first time the app starts, an older ``dictionary.json`` next to app.py is
copied into the new location. The old file is left in place.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
DICTIONARY_DIR = Path(os.getenv("DICTIONARY_DIR", DATA_DIR / "dictionaries"))

R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID")
R2_BUCKET = os.getenv("R2_BUCKET_NAME")
R2_PREFIX = os.getenv("R2_OBJECT_PREFIX", "dictionaries/").lstrip("/")
if R2_PREFIX and not R2_PREFIX.endswith("/"):
    R2_PREFIX += "/"
R2_LEGACY_KEY = os.getenv("R2_LEGACY_OBJECT_KEY", os.getenv("R2_OBJECT_KEY", "dictionary.json"))

_DISABLE_R2 = os.getenv("DISABLE_R2", "0").lower() in {"1", "true", "yes", "on"}
_DISABLE_LEGACY_MIGRATION = os.getenv("DISABLE_LEGACY_MIGRATION", "0").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
USE_R2 = bool(not _DISABLE_R2 and R2_ACCOUNT_ID and R2_BUCKET)

s3 = None
if USE_R2:
    s3 = boto3.client(
        service_name="s3",
        endpoint_url=f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
        aws_access_key_id=os.getenv("R2_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("R2_SECRET_ACCESS_KEY"),
        region_name="auto",
    )

VALID_TYPES = {"string", "number", "boolean", "null", "json"}


def iso_now() -> str:
    """Current UTC time as an ISO-8601 string, used as the dictionary's savedAt."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def storage_description() -> str:
    return f"R2 ({R2_BUCKET}/{R2_PREFIX})" if USE_R2 else f"local ({DICTIONARY_DIR})"


def _object_key(language: str) -> str:
    return f"{R2_PREFIX}{language}.json"


def _local_path(language: str) -> Path:
    return DICTIONARY_DIR / f"{language}.json"


def _read_r2(key: str) -> bytes | None:
    assert s3 is not None
    try:
        response = s3.get_object(Bucket=R2_BUCKET, Key=key)
        return response["Body"].read()
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in {"NoSuchKey", "404", "NotFound"}:
            return None
        raise


def _write_r2(key: str, body: bytes) -> None:
    assert s3 is not None
    s3.put_object(
        Bucket=R2_BUCKET,
        Key=key,
        Body=body,
        ContentType="application/json",
        CacheControl="no-store",
    )


def _read_raw(language: str) -> bytes | None:
    if USE_R2:
        return _read_r2(_object_key(language))
    try:
        return _local_path(language).read_bytes()
    except (FileNotFoundError, OSError):
        return None


def _write_raw(language: str, body: bytes) -> None:
    if USE_R2:
        _write_r2(_object_key(language), body)
        return
    DICTIONARY_DIR.mkdir(parents=True, exist_ok=True)
    target = _local_path(language)
    tmp = target.with_suffix(".tmp")
    tmp.write_bytes(body)
    os.replace(tmp, target)


def dictionary_exists(language: str) -> bool:
    return _read_raw(language) is not None


def _clean_entries(raw_entries: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_entries, list):
        return []
    clean: list[dict[str, Any]] = []
    for item in raw_entries:
        if not isinstance(item, dict):
            continue
        key = item.get("key")
        kind = item.get("type")
        if not isinstance(key, str) or not key.strip():
            continue
        if kind not in VALID_TYPES or "value" not in item:
            continue
        clean.append({"key": key, "type": kind, "value": item["value"]})
    return clean


def read_dictionary(language: str) -> tuple[list[dict[str, Any]], str | None]:
    """Return ``(entries, savedAt)`` for one language.

    A missing, empty or malformed document is treated as an empty dictionary,
    never as a reason to fall back to another language.
    """
    raw = _read_raw(language)
    if raw is None:
        return [], None
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return [], None
    if not isinstance(payload, dict):
        return [], None
    saved_at = payload.get("savedAt")
    return (
        _clean_entries(payload.get("entries")),
        saved_at if isinstance(saved_at, str) else None,
    )


def write_dictionary(
    language: str,
    entries: list[dict[str, Any]],
    saved_at: str,
    updated_by: int | None,
) -> None:
    payload = {
        "version": 2,
        "language": language,
        "savedAt": saved_at,
        "updatedBy": updated_by,
        "entries": entries,
    }
    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    _write_raw(language, body)


def delete_dictionary(language: str) -> None:
    if USE_R2:
        assert s3 is not None
        try:
            s3.delete_object(Bucket=R2_BUCKET, Key=_object_key(language))
        except ClientError:
            pass
        return
    try:
        _local_path(language).unlink(missing_ok=True)
    except OSError:
        pass


def _legacy_payload() -> dict[str, Any] | None:
    raw: bytes | None = None
    if USE_R2:
        try:
            raw = _read_r2(R2_LEGACY_KEY)
        except ClientError:
            raw = None
    if raw is None:
        try:
            raw = (BASE_DIR / "dictionary.json").read_bytes()
        except (FileNotFoundError, OSError):
            return None
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def migrate_legacy_dictionary(target_language: str = "pa") -> bool:
    """Copy the old single ``dictionary.json`` into the Punjabi dictionary once.

    Existing per-language data always wins. The legacy object/file is left in
    place so a deployment can roll back safely.
    """
    if _DISABLE_LEGACY_MIGRATION:
        return False
    if dictionary_exists(target_language):
        return False
    legacy = _legacy_payload()
    if not legacy:
        return False
    entries = _clean_entries(legacy.get("entries"))
    if not entries:
        return False
    saved_at = legacy.get("savedAt")
    if not isinstance(saved_at, str) or not saved_at:
        saved_at = iso_now()
    write_dictionary(target_language, entries, saved_at, updated_by=None)
    return True
