# Punjabi Studio

Punjabi (Gurmukhi) and Hindi (Devanagari) in one simple tool, with no login:

- **Dictionary**: native word → Roman word pairs, subtitle word mapping, import and export. There is one dictionary per language; switch between **Punjabi** and **Hindi** at the top of the tab. A word in the wrong script (for example Gurmukhi in the Hindi dictionary) is refused.
- **Roman Converter**: Punjabi and/or Hindi text or `.srt` files → casual Roman. After an `.srt` file is converted (or with **Review words** for pasted text), a table lists every word with its Roman spelling: fix spellings, tick words, and add them to the dictionary in one go. With **Auto** each word is handled by the language of its script, so mixed text works; you can also pick Punjabi only or Hindi only.

One page, two tabs in the top menu. The converter uses each language's dictionary as its word list: every word in the dictionary is spelled the dictionary's way, and other words follow that language's built-in rules (`romanizer/`, taken from Roman-Tool). Fix a spelling in the Dictionary tab and the converter uses it straight away.

## Run it (Windows PowerShell)

First time:

```powershell
cd D:\Shivam\PunjabiStudio
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python import_exceptions.py --apply
python -m uvicorn app:app --reload
```

Open <http://127.0.0.1:8000>. Stop the server with **Ctrl + C**.

After that, only:

```powershell
cd D:\Shivam\PunjabiStudio
.\.venv\Scripts\Activate.ps1
python -m uvicorn app:app --reload
```

If PowerShell says running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## The old converter word list

The converter used to keep its own `exceptions.json` (now in `seed/`). `import_exceptions.py` adds its words to the dictionary once. Stop the server first. Run it without `--apply` to see what would change. Nothing already in the dictionary is changed; words with a different spelling in the two lists are listed in `import_report.csv` for you to fix by hand.

## Where the dictionary is saved

Punjabi in `data/dictionaries/pa.json`, Hindi in `data/dictionaries/hi.json`. On first start the old `dictionary.json` is copied there. To use Cloudflare R2 instead, copy `.env.example` to `.env` and fill in the R2 settings.

## No login

Anyone who can open the page can change the dictionary. That is fine on your own computer (the server only listens on 127.0.0.1 by default). Do not put it on the internet without adding a password.

## Project layout

```
PunjabiStudio/
├── app.py               FastAPI app: page, dictionary, mapper and converter API
├── romanizer/           Punjabi + Hindi -> Roman rules (engine, punjabi/, hindi/, srt, casing)
├── docs/rules/          punjabi.md, hindi.md: every rule, with examples
├── mapper.py            SRT word pairing
├── storage.py           Dictionary on disk or Cloudflare R2
├── import_exceptions.py One-time import of the old converter word list
├── seed/exceptions.json The old converter word list
├── dictionary.json      Old dictionary, copied into data/ on first start
├── test_app.py, test_mapper.py, test_romanizer.py, test_rules_punjabi.py, test_rules_hindi.py
├── check_r2.py          Manual check of the R2 connection
└── static/
    ├── index.html       The one page with both tabs
    ├── main.js          Tabs and subtitle mapper
    ├── dictionary.js    Dictionary editor, autosave, import
    ├── export.js        JSON/Excel/Word/CSV/TSV/TXT/MD/HTML/XML export
    ├── convert.js       Roman converter tab
    ├── review.js        Converter word review: edit spellings, add to the dictionary
    ├── api.js, ui.js    Small helpers
    └── style.css
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` / `PUT` / `DELETE` | `/api/dictionary?lang=pa` | Read, save or clear one dictionary (`lang`: `pa` = Punjabi, default; `hi` = Hindi). |
| `POST` | `/api/dictionary/add?lang=pa` | `{entries: [{key, value}]}` → `{added, skipped, count}`. Adds new words only; existing keys and already-used Roman spellings are skipped with a reason. |
| `POST` | `/api/map` | Two `.srt` uploads (`native_file`, `roman_file`) → `{count, mapping}`. |
| `POST` | `/api/convert` | `{text, longVowels, capitalize, lang}` → `{roman, srt, overrides}`. `lang`: `auto` (default), `pa` or `hi`. |
| `POST` | `/api/convert/srt` | `{content, longVowels, capitalize, lang}` → `{srt}`. |
| `POST` | `/api/convert/words` | `{content, longVowels, lang}` → `{words: [{word, lang, roman, source, count}]}`: every distinct word, for the review table. |

## Tests

```powershell
pip install pytest httpx
pytest
```
