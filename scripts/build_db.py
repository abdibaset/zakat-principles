#!/usr/bin/env python3
"""Compile JSON source files under data/ into a searchable SQLite FTS5 database."""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "schema.sql"
DATA_DIR = ROOT / "data"
TOPICS_PATH = DATA_DIR / "topics.json"
COLLECTIONS_DIR = DATA_DIR / "collections"
DIST_DIR = ROOT / "dist"
DB_PATH = DIST_DIR / "zakat.db"

# Arabic diacritics (tashkeel), tatweel, and Quranic annotation marks
ARABIC_DIACRITICS_RE = re.compile(
    r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED\u0640]"
)


def normalize_arabic(text: str) -> str:
    """Strip diacritics and normalize common Arabic letter variants for search."""
    if not text:
        return ""
    cleaned = ARABIC_DIACRITICS_RE.sub("", text)
    replacements = {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ة": "ه",
        "ؤ": "و",
        "ئ": "ي",
    }
    for src, dst in replacements.items():
        cleaned = cleaned.replace(src, dst)
    return re.sub(r"\s+", " ", cleaned).strip()


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc


def build() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    # 1. Load topics
    topics = load_json(TOPICS_PATH)
    valid_topic_slugs: set[str] = set()
    for topic in topics:
        conn.execute(
            """
            INSERT INTO topics (slug, name_en, name_ar, description_en)
            VALUES (?, ?, ?, ?)
            """,
            (
                topic["slug"],
                topic["name_en"],
                topic.get("name_ar"),
                topic.get("description_en"),
            ),
        )
        valid_topic_slugs.add(topic["slug"])

    counts = {"collections": 0, "books": 0, "chapters": 0, "entries": 0}

    # 2. Load collections, books, chapters, and entries
    for collection_dir in sorted(p for p in COLLECTIONS_DIR.iterdir() if p.is_dir()):
        meta_path = collection_dir / "collection.json"
        if not meta_path.exists():
            raise SystemExit(f"Missing collection.json in {collection_dir}")

        col = load_json(meta_path)
        col_id = col["id"]
        conn.execute(
            """
            INSERT INTO collections (
                id, title_en, title_ar, author_en, author_ar, author_death_ah,
                source_tier, license, edition_info, source_url, description_en
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                col_id,
                col["title_en"],
                col.get("title_ar"),
                col["author_en"],
                col.get("author_ar"),
                col.get("author_death_ah"),
                col["source_tier"],
                col["license"],
                col.get("edition_info"),
                col.get("source_url"),
                col.get("description_en"),
            ),
        )
        counts["collections"] += 1

        books_dir = collection_dir / "books"
        if not books_dir.exists():
            continue

        for book_path in sorted(books_dir.glob("*.json")):
            book = load_json(book_path)
            if book["collection_id"] != col_id:
                raise SystemExit(
                    f"collection_id mismatch in {book_path}: "
                    f"expected '{col_id}', got '{book['collection_id']}'"
                )

            book_id = f"{col_id}:{book['slug']}"
            conn.execute(
                """
                INSERT INTO books (id, collection_id, book_number, slug, title_en, title_ar)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    book_id,
                    col_id,
                    book.get("book_number"),
                    book["slug"],
                    book["title_en"],
                    book.get("title_ar"),
                ),
            )
            counts["books"] += 1

            chapter_map: dict[int, str] = {}
            for ch in book.get("chapters", []):
                ch_num = ch["chapter_number"]
                ch_id = f"{book_id}:{ch_num}"
                conn.execute(
                    """
                    INSERT INTO chapters (id, book_id, chapter_number, title_en, title_ar)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (ch_id, book_id, ch_num, ch["title_en"], ch.get("title_ar")),
                )
                chapter_map[ch_num] = ch_id
                counts["chapters"] += 1

            for entry in book.get("entries", []):
                entry_num = str(entry["entry_number"])
                entry_id = f"{book_id}:{entry_num}"
                ch_num = entry.get("chapter_number")
                ch_id = chapter_map.get(ch_num) if ch_num is not None else None
                if ch_num is not None and ch_id is None:
                    raise SystemExit(
                        f"Unknown chapter_number {ch_num} for entry {entry_id} in {book_path}"
                    )

                arabic_text = entry.get("arabic_text") or None
                arabic_norm = normalize_arabic(arabic_text or "")
                english_text = entry.get("english_text") or None
                if not arabic_text and not english_text:
                    raise SystemExit(
                        f"Entry {entry_id} in {book_path} must have arabic_text or english_text"
                    )

                conn.execute(
                    """
                    INSERT INTO entries (
                        id, permalink, collection_id, book_id, chapter_id,
                        entry_number, reference_en, reference_ar, volume, page,
                        arabic_text, arabic_normalized, english_text, translator,
                        status, grading_source, verified, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        entry_id,
                        entry["permalink"],
                        col_id,
                        book_id,
                        ch_id,
                        entry_num,
                        entry["reference_en"],
                        entry.get("reference_ar"),
                        entry.get("volume"),
                        entry.get("page"),
                        arabic_text,
                        arabic_norm,
                        english_text,
                        entry.get("translator"),
                        entry["status"],
                        entry.get("grading_source"),
                        1 if entry.get("verified") else 0,
                        entry.get("notes"),
                    ),
                )

                conn.execute(
                    """
                    INSERT INTO entries_fts (entry_id, reference_en, arabic_normalized, english_text)
                    VALUES (?, ?, ?, ?)
                    """,
                    (entry_id, entry["reference_en"], arabic_norm, english_text or ""),
                )

                for topic_slug in entry.get("topics", []):
                    if topic_slug not in valid_topic_slugs:
                        raise SystemExit(
                            f"Unknown topic '{topic_slug}' in {entry_id} ({book_path}). "
                            f"Add it to data/topics.json first."
                        )
                    conn.execute(
                        "INSERT INTO entry_topics (entry_id, topic_slug) VALUES (?, ?)",
                        (entry_id, topic_slug),
                    )

                counts["entries"] += 1

    conn.commit()
    conn.close()

    print(
        f"Built {DB_PATH.relative_to(ROOT)} successfully: "
        f"{counts['collections']} collections, "
        f"{counts['books']} books, "
        f"{counts['chapters']} chapters, "
        f"{counts['entries']} entries, "
        f"{len(valid_topic_slugs)} topics."
    )


if __name__ == "__main__":
    try:
        build()
    except sqlite3.Error as err:
        print(f"SQLite error: {err}", file=sys.stderr)
        sys.exit(1)
