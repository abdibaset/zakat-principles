# Zakat Principles

An open-source database of verbatim primary Islamic texts on Zakat—the Quran, authentic Hadith, documented scholarly consensus (*Ijma'*), and classical fiqh—built to power transparent, citation-backed Zakat tools.

## Principles

- **Verbatim & Citable:** Entries include exact source references (book, chapter, volume, page, or narration number) and permanent URL slugs (e.g. `/quran/2/43`, `/bukhari/24/1`, `/ijma-ibn-al-mundhir/zakat/1`). Arabic text is included where necessary alongside English.
- **Open Verification:** Texts are stored as structured JSON under `data/`, making corrections and reviews easy to track via Pull Requests.
- **Fast Search:** Compiles into a single portable SQLite database (`dist/zakat.db`) with full-text search across English and Arabic.
- **Clean Licensing:** Only public-domain or openly licensed texts are stored verbatim. Copyrighted works are referenced by citation only unless redistribution is permitted.

## AI Usage & Disclaimer

Parts of the code, tooling, and data structuring in this repository are created with the assistance of AI. Because religious texts require precision, entries are marked with a `verified` flag (`true`/`false`) and should be cross-checked against original print editions and qualified scholars. Corrections via Pull Requests or Issues are always welcome.

## Data Hierarchy

```text
Collection (e.g. Sahih al-Bukhari, Al-Ijma' by Ibn al-Mundhir)
 └── Book (e.g. Book of Zakat)
      └── Chapter (e.g. Obligation of Zakat)
           └── Entry (verbatim text, reference, status, topics)
```

## Quick Start

Requires Python 3.10+ (standard library only).

```bash
# Validate JSON and build dist/zakat.db
python3 scripts/build_db.py

# Search entries
python3 scripts/search.py "zakah"
python3 scripts/search.py "الزكاة"
python3 scripts/search.py --topic obligation
```

## Project Layout

- `schema/` — SQLite FTS5 schema (`schema.sql`) and JSON schema (`entry.schema.json`)
- `data/topics.json` — Zakat topic tags (`nisab`, `hawl`, `gold_silver`, `debts`, etc.)
- `data/collections/` — Source texts organized by collection and book
- `scripts/build_db.py` — Validates JSON and compiles `dist/zakat.db`
- `scripts/search.py` — CLI for searching and inspecting citations
