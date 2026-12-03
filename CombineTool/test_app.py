"""API tests. Run with:  pytest test_app.py   (uses a throw-away data folder)"""
import os
import tempfile

os.environ.update(DATA_DIR=tempfile.mkdtemp(), DISABLE_R2="1", DISABLE_LEGACY_MIGRATION="1")

from fastapi.testclient import TestClient  # noqa: E402

import app as app_module  # noqa: E402

SRT = "1\n00:00:01,000 --> 00:00:02,000\nਘਰ ਆਓ।\n"


def _client():
    client = TestClient(app_module.app)
    client.__enter__()
    client.delete("/api/dictionary")
    client.delete("/api/dictionary?lang=hi")
    return client


def test_page_and_health():
    client = _client()
    assert client.get("/").status_code == 200
    assert client.get("/api/health").json()["status"] == "ok"


def test_dictionary_round_trip():
    client = _client()
    saved = client.put("/api/dictionary", json={"entries": [{"key": "ਘਰ", "type": "string", "value": "ghar-ji"}]})
    assert saved.status_code == 200
    data = client.get("/api/dictionary").json()
    assert data["entries"] == [{"key": "ਘਰ", "type": "string", "value": "ghar-ji"}]
    stale = client.put("/api/dictionary", json={"entries": [], "baseSavedAt": "old"})
    assert stale.status_code == 409


def test_converter_uses_dictionary():
    client = _client()
    assert client.post("/api/convert", json={"text": "ਘਰ"}).json()["roman"] == "ghar"
    client.put("/api/dictionary", json={"entries": [{"key": "ਘਰ", "type": "string", "value": "ghar-ji"}]})
    reply = client.post("/api/convert", json={"text": "ਘਰ"}).json()
    assert reply["roman"] == "ghar-ji" and reply["overrides"] == 1
    client.delete("/api/dictionary")
    assert client.post("/api/convert", json={"text": "ਘਰ"}).json()["roman"] == "ghar"


def test_convert_srt_keeps_timestamps():
    client = _client()
    out = client.post("/api/convert/srt", json={"content": SRT}).json()["srt"]
    assert "00:00:01,000 --> 00:00:02,000" in out and "ghar" in out
    assert client.post("/api/convert", json={"text": SRT}).json()["srt"] is True


def test_mapper():
    client = _client()
    native = ("n.srt", "1\n00:00:01,000 --> 00:00:02,000\nਘਰ ਆਓ\n".encode(), "text/plain")
    roman = ("r.srt", b"1\n00:00:01,000 --> 00:00:02,000\nghar aao\n", "text/plain")
    data = client.post("/api/map", files={"native_file": native, "roman_file": roman}).json()
    assert data["mapping"] == {"ਘਰ": "ghar", "ਆਓ": "aao"}


def test_cross_origin_write_blocked():
    client = _client()
    blocked = client.put("/api/dictionary", json={"entries": []}, headers={"Origin": "https://evil.example"})
    assert blocked.status_code == 403


def test_dictionaries_are_separate_per_language():
    client = _client()
    client.put("/api/dictionary?lang=hi", json={"entries": [{"key": "घर", "type": "string", "value": "ghar-hi"}]})
    assert client.get("/api/dictionary").json()["entries"] == []
    data = client.get("/api/dictionary?lang=hi").json()
    assert data["language"] == "hi" and data["entries"][0]["key"] == "घर"
    assert client.get("/api/dictionary?lang=xx").status_code == 422


def test_converter_hindi_and_mixed():
    client = _client()
    reply = client.post("/api/convert", json={"text": "मुझे नहीं पता कि वह कहाँ रहता है।", "capitalize": False}).json()
    assert reply["roman"] == "mujhe nahi pata ki woh kahan rehta hai."
    mixed = client.post("/api/convert", json={"text": "ਘਰ घर"}).json()["roman"]
    assert mixed == "ghar ghar"
    only_pa = client.post("/api/convert", json={"text": "ਘਰ घर", "lang": "pa"}).json()["roman"]
    assert only_pa == "ghar घर"


def test_converter_uses_hindi_dictionary():
    client = _client()
    client.put("/api/dictionary?lang=hi", json={"entries": [{"key": "घर", "type": "string", "value": "ghar-hi"}]})
    assert client.post("/api/convert", json={"text": "घर ਘਰ"}).json()["roman"] == "ghar-hi ghar"
    assert client.post("/api/convert", json={"text": "घर", "lang": "hi"}).json()["overrides"] == 1
    srt = "1\n00:00:01,000 --> 00:00:02,000\nघर आओ।\n"
    out = client.post("/api/convert/srt", json={"content": srt, "lang": "hi"}).json()["srt"]
    assert "ghar-hi" in out and "00:00:01,000 --> 00:00:02,000" in out


def test_mapper_keeps_devanagari_vowel_signs():
    client = _client()
    native = ("n.srt", "1\n00:00:01,000 --> 00:00:02,000\nमुझे नहीं पता\n".encode(), "text/plain")
    roman = ("r.srt", b"1\n00:00:01,000 --> 00:00:02,000\nmujhe nahi pata\n", "text/plain")
    data = client.post("/api/map", files={"native_file": native, "roman_file": roman}).json()
    assert data["mapping"] == {"मुझे": "mujhe", "नहीं": "nahi", "पता": "pata"}


def test_review_words_lists_each_word_once_in_order():
    client = _client()
    client.put("/api/dictionary", json={"entries": [{"key": "ਘਰ", "type": "string", "value": "ghar-ji"}]})
    srt = "1\n00:00:01,000 --> 00:00:02,000\nਘਰ ਆਓ।\n\n2\n00:00:03,000 --> 00:00:04,000\nघर ਘਰ ਪੰਜਾਬ\n"
    words = client.post("/api/convert/words", json={"content": srt}).json()["words"]
    assert [w["word"] for w in words] == ["ਘਰ", "ਆਓ", "घर", "ਪੰਜਾਬ"]
    by_word = {w["word"]: w for w in words}
    assert by_word["ਘਰ"] == {"word": "ਘਰ", "lang": "pa", "roman": "ghar-ji", "source": "dictionary", "count": 2}
    assert by_word["घर"]["lang"] == "hi" and by_word["घर"]["source"] == "rules"
    assert by_word["ਪੰਜਾਬ"]["source"] == "built-in"
    only_hi = client.post("/api/convert/words", json={"content": srt, "lang": "hi"}).json()["words"]
    assert [w["word"] for w in only_hi] == ["घर"]


def test_add_words_follows_dictionary_rules():
    client = _client()
    client.put("/api/dictionary", json={"entries": [{"key": "ਘਰ", "type": "string", "value": "ghar"}]})
    reply = client.post("/api/dictionary/add", json={"entries": [
        {"key": "ਆਓ", "value": "  aao  "},     # new: added, spaces tidied
        {"key": "ਘਰ", "value": "ghar-new"},    # key exists: never overwritten
        {"key": "ਘਰੋਂ", "value": "ghar"},       # Roman spelling already used
        {"key": "घर", "value": "ghar-hi"},     # Hindi word: wrong dictionary
        {"key": "ਜੀ", "value": " "},           # no spelling
    ]}).json()
    assert reply["added"] == 1 and reply["count"] == 2
    assert [s["why"] for s in reply["skipped"]] == [
        "already in the dictionary", 'Roman word already used by "ਘਰ"',
        "not written in Gurmukhi", "no Roman spelling"]
    entries = client.get("/api/dictionary").json()["entries"]
    assert entries[-1] == {"key": "ਆਓ", "type": "string", "value": "aao"}
    assert client.post("/api/convert", json={"text": "ਆਓ"}).json()["roman"] == "aao"   # used at once
    hi = client.post("/api/dictionary/add?lang=hi", json={"entries": [{"key": "घर", "value": "ghar-hi"}]}).json()
    assert hi["added"] == 1
    blocked = client.post("/api/dictionary/add", json={"entries": []}, headers={"Origin": "https://evil.example"})
    assert blocked.status_code == 403
