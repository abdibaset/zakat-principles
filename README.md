# Zakat Principles

An open-source, Sunnah.com-inspired central database of **verbatim primary Islamic texts on Zakat**—Quran, Sahih Hadith, documented *Ijma'* (scholarly consensus), and classical Sunni/Salafi fiqh—designed to power transparent, citation-backed Zakat tools.

## Design Goals

1. **Verbatim & Citable:** Every entry preserves the original Arabic text alongside English translation, print edition metadata, and a permanent URL slug (e.g. `quran/2/43`, `bukhari/24/1`, `ijma-ibn-al-mundhir/zakat/1`).
2. **Git-Native Verification:** Source texts live as structured JSON files under `data/`. Corrections, translations, and scholarly reviews happen transparently via Pull Requests.
3. **Bilingual Full-Text Search:** Compiles into a single portable SQLite database (`dist/zakat.db`) with FTS5 search and Arabic diacritic (*tashkeel*) normalization.
4. **Licensing Discipline:** Only public-domain or explicitly open-licensed texts are stored verbatim in `data/`. Copyrighted modern works should be referenced by citation/link unless redistribution permission is documented.

## Data Hierarchy (Sunnah.com Model)

```
Collection (e.g. Sahih al-Bukhari, Al-Ijma' by Ibn al-Mundhir)
 └── Book (e.g. Book 24: Obligatory Charity Tax / Kitab al-Zakah)
      └── Chapter / Bab (e.g. Chapter: The Obligation of Zakat)
           └── Entry (verbatim Arabic + English, grading/status, print reference, topics)
```

## Quick Start

Requires Python 3.10+ (standard library only, no external dependencies).

```bash
# 1. Validate JSON files and compile dist/zakat.db
python3 scripts/build_db.py

# 2. Search in English or Arabic (with or without diacritics)
python3 scripts/search.py "zakat"
python3 scripts/search.py "الزكاة"
python3 scripts/search.py --topic obligation
```

## Project Layout

- `schema/schema.sql` — SQLite + FTS5 database schema
- `schema/entry.schema.json` — JSON Schema for book/entry files
- `data/topics.json` — Controlled vocabulary of Zakat topics (`nisab`, `hawl`, `gold_silver`, etc.)
- `data/collections/` — Verbatim source texts organized by collection and book
- `scripts/build_db.py` — Validates JSON and compiles `dist/zakat.db`
- `scripts/search.py` — CLI tool for testing queries and inspecting citations
- `dist/zakat.db` — Generated SQLite database (git-ignored)
