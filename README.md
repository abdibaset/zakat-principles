# Zakat Principles

An open-source database of verbatim primary Islamic texts on Zakat—the Quran, authentic Hadith, documented scholarly consensus (*Ijma'*), and classical fiqh—built to power transparent, citation-backed Zakat tools.

## Principles

- **Verbatim & Citable:** Entries include exact source references (surah/verse, hadith number, or volume/page) and permanent URL paths (e.g. `/quran/2/43`, `/bukhari/24/1`, `/ibn-al-mundhir/kitab-al-ijma/1`). Arabic text is included where necessary alongside English.
- **Open Verification:** Each source lives as a structured JSON file under `data/sources/`, making corrections and reviews easy to track via Pull Requests.
- **Fast Search:** Compiles into a single portable SQLite database (`dist/zakat.db`) with full-text search across English and Arabic.
- **Clean Licensing:** Only public-domain or openly licensed texts are stored verbatim. Copyrighted works are referenced by citation only unless redistribution is permitted.

## AI Usage & Disclaimer

Parts of the code, tooling, and data structuring in this repository are created with the assistance of AI. Because religious texts require precision, entries are marked with a `verified` flag (`true`/`false`) and should be cross-checked against original print editions and qualified scholars. Corrections via Pull Requests or Issues are always welcome.

## Data Layout

```text
data/
├── topics.json
└── sources/
    ├── quran.json
    ├── hadith/
    │   └── <collection>.json          (e.g. sahih-bukhari.json)
    └── scholars/
        └── <scholar>/
            └── <book>.json            (e.g. ibn-al-mundhir/kitab-al-ijma.json)
```

## Quick Start

Requires Python 3.10+ (standard library only).

```bash
# Validate JSON and build dist/zakat.db
python3 scripts/build_db.py

# Search entries
python3 scripts/search.py "zakah"
python3 scripts/search.py "الزكاة"
python3 scripts/search.py --topic kitab-al-zakah

# Audit verification progress and data integrity
python3 scripts/audit.py

# Launch local review & verification workbench (http://127.0.0.1:8765)
python3 scripts/review.py
```

## Project Layout

- `schema/` — SQLite FTS5 schema (`schema.sql`) and JSON schema (`source.schema.json`)
- `data/topics.json` — Chapter taxonomy grounded in *Zad al-Mustaqni'* (*Kitab al-Zakah*)
- `data/sources/` — Verbatim source files organized by Quran, Hadith, and scholar/book
- `scripts/build_db.py` — Validates JSON and compiles `dist/zakat.db`
- `scripts/search.py` — CLI for searching and inspecting citations
- `scripts/audit.py` — Checks data integrity and prints verification progress per source
- `scripts/review.py` — Local web workbench for reviewing, verifying, and tagging entries
