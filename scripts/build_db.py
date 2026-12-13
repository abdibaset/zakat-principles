#!/usr/bin/env python3
"""Compile JSON source files under data/sources/ into a searchable SQLite FTS5 database."""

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
SOURCES_DIR = DATA_DIR / "sources"
DIST_DIR = ROOT / "dist"
DB_PATH = DIST_DIR / "zakat.db"

# Arabic diacritics (tashkeel), tatweel, and Quranic annotation marks
ARABIC_DIACRITICS_RE = re.compile(
    r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED\u0640]"
)

EMAIL_RE = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9._%+-]{0,62}[A-Za-z0-9])?@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"
    r"\.[A-Za-z]{2,}$"
)


def is_valid_email(email: str) -> bool:
    """Validate email format (syntax, no consecutive dots, valid domain and TLD)."""
    if not email or len(email) > 254 or ".." in email:
        return False
    return bool(EMAIL_RE.match(email))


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
    topics_doc = load_json(TOPICS_PATH)
    topics = topics_doc["topics"] if isinstance(topics_doc, dict) else topics_doc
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

    counts = {"sources": 0, "entries": 0}

    # 2. Recursively load all source JSON files under data/sources/
    for source_path in sorted(SOURCES_DIR.rglob("*.json")):
        src = load_json(source_path)
        source_id = src["id"]

        conn.execute(
            """
            INSERT INTO sources (
                id, title_en, title_ar, author_en, author_ar, author_death_ah,
                tier, license, edition_info, source_url, description_en
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_id,
                src["title_en"],
                src.get("title_ar"),
                src["author_en"],
                src.get("author_ar"),
                src.get("author_death_ah"),
                src["tier"],
                src["license"],
                src.get("edition_info"),
                src.get("source_url"),
                src.get("description_en"),
            ),
        )
        counts["sources"] += 1

        for entry in src.get("entries", []):
            entry_num = str(entry["entry_number"])
            entry_id = f"{source_id}:{entry_num}"
            arabic_text = entry.get("arabic_text") or None
            arabic_norm = normalize_arabic(arabic_text or "")
            english_text = entry.get("english_text") or None

            if not english_text and not arabic_text:
                raise SystemExit(
                    f"Entry {entry_id} in {source_path} must have english_text or arabic_text"
                )

            section = entry.get("section")
            is_verified = bool(entry.get("verified"))
            verified_by = entry.get("verified_by") or {}
            verifier_name = (verified_by.get("name") or "").strip() or None
            verifier_email = (verified_by.get("email") or "").strip() or None
            verified_at = (verified_by.get("verified_at") or "").strip() or None

            if is_verified and (not verifier_name or not verifier_email or not is_valid_email(verifier_email)):
                raise SystemExit(
                    f"Verified entry {entry_id} in {source_path} must include "
                    f"verified_by.name and a valid verified_by.email"
                )

            conn.execute(
                """
                INSERT INTO entries (
                    id, permalink, source_id, section, entry_number,
                    reference_en, reference_ar, volume, page,
                    english_text, arabic_text, arabic_normalized, translator,
                    status, grading_source, verified,
                    verified_by_name, verified_by_email, verified_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry_id,
                    entry["permalink"],
                    source_id,
                    section,
                    entry_num,
                    entry["reference_en"],
                    entry.get("reference_ar"),
                    entry.get("volume"),
                    entry.get("page"),
                    english_text,
                    arabic_text,
                    arabic_norm,
                    entry.get("translator"),
                    entry["status"],
                    entry.get("grading_source"),
                    1 if is_verified else 0,
                    verifier_name,
                    verifier_email,
                    verified_at,
                    entry.get("notes"),
                ),
            )

            conn.execute(
                """
                INSERT INTO entries_fts (entry_id, reference_en, section, english_text, arabic_normalized)
                VALUES (?, ?, ?, ?, ?)
                """,
                (entry_id, entry["reference_en"], section or "", english_text or "", arabic_norm),
            )

            for topic_slug in entry.get("topics", []):
                if topic_slug not in valid_topic_slugs:
                    raise SystemExit(
                        f"Unknown topic '{topic_slug}' in {entry_id} ({source_path}). "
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
        f"{counts['sources']} sources, "
        f"{counts['entries']} entries, "
        f"{len(valid_topic_slugs)} topics."
    )


if __name__ == "__main__":
    try:
        build()
    except sqlite3.Error as err:
        print(f"SQLite error: {err}", file=sys.stderr)
        sys.exit(1)
