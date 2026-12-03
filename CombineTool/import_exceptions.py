"""Bring the old "Punjabi to Roman" word list into a language dictionary.

The converter now reads its word overrides from the dictionary, so the old
exceptions.json only needs importing once. Nothing already in the dictionary
is changed: words that are new are added, and every word the script does not
add is listed in a CSV report for you to check by hand.

    python import_exceptions.py                    # dry run: report only
    python import_exceptions.py --apply            # add the new words
    python import_exceptions.py my_words.json --language pa --apply
    python import_exceptions.py hindi_words.json --language hi --apply

Stop the server before running with --apply, so the two do not save at once.
The file may be JSON or a Python dict literal (the same formats the old
converter accepted).
"""
from __future__ import annotations

import argparse
import csv
import sys
import unicodedata
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # Must run before importing storage, which reads the R2 settings.

import storage  # noqa: E402
from romanizer import parse_exceptions  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", default=str(BASE_DIR / "seed" / "exceptions.json"))
    parser.add_argument("--language", default="pa", choices=["pa", "hi"],
                        help="dictionary to import into: pa = Punjabi, hi = Hindi (default: pa)")
    parser.add_argument("--apply", action="store_true", help="save the new words (default is a dry run)")
    parser.add_argument("--report", default=str(BASE_DIR / "import_report.csv"))
    args = parser.parse_args()

    try:
        incoming = parse_exceptions(Path(args.file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"Could not read {args.file}: {err}")
        return 1

    entries, _ = storage.read_dictionary(args.language)
    by_key = {unicodedata.normalize("NFC", e["key"]).strip(): e for e in entries}
    used_roman = {e["value"] for e in entries if e["type"] == "string"}

    added, same, rows = [], 0, []
    for key, roman in incoming.items():
        current = by_key.get(key)
        if current is not None:
            if current["type"] == "string" and current["value"] == roman:
                same += 1
            else:
                rows.append([key, current["value"], roman, "different spelling; dictionary kept"])
            continue
        if roman in used_roman:
            rows.append([key, "", roman, "Roman value already used by another word; not added"])
            continue
        added.append({"key": key, "type": "string", "value": roman})
        used_roman.add(roman)

    with open(args.report, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["native_word", "dictionary_value", "imported_value", "reason"])
        writer.writerows(rows)

    print(f"Dictionary '{args.language}': {len(entries):,} words before import.")
    print(f"  {len(added):,} new words to add")
    print(f"  {same:,} already present with the same spelling")
    print(f"  {len(rows):,} not added; see {args.report}")

    if not args.apply:
        print("\nDry run only. Run again with --apply to save the new words.")
        return 0
    if not added:
        print("\nNothing to save.")
        return 0

    storage.write_dictionary(args.language, entries + added, storage.iso_now(), updated_by=None)
    print(f"\nSaved. The dictionary now has {len(entries) + len(added):,} words.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
