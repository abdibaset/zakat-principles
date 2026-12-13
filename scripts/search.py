#!/usr/bin/env python3
"""Quick CLI to search and inspect entries in dist/zakat.db."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from build_db import DB_PATH, normalize_arabic


def search(
    query: str | None,
    topic: str | None,
    collection: str | None,
    status: str | None,
    verified_only: bool,
    limit: int,
) -> None:
    if not DB_PATH.exists():
        sys.exit(f"Database not found at {DB_PATH}. Run: python3 scripts/build_db.py")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    joins: list[str] = []
    where: list[str] = []
    params: list[object] = []

    if query:
        normalized_query = normalize_arabic(query)
        joins.append("JOIN entries_fts fts ON fts.entry_id = e.id")
        where.append("entries_fts MATCH ?")
        params.append(normalized_query)

    if topic:
        joins.append("JOIN entry_topics et ON et.entry_id = e.id")
        where.append("et.topic_slug = ?")
        params.append(topic)

    if collection:
        where.append("e.collection_id = ?")
        params.append(collection)

    if status:
        where.append("e.status = ?")
        params.append(status)

    if verified_only:
        where.append("e.verified = 1")

    sql = f"""
        SELECT
            e.id, e.permalink, e.reference_en, e.reference_ar,
            e.arabic_text, e.english_text, e.status, e.grading_source, e.verified,
            c.title_en AS collection_title
        FROM entries e
        JOIN collections c ON c.id = e.collection_id
        {' '.join(joins)}
        {'WHERE ' + ' AND '.join(where) if where else ''}
        ORDER BY e.id
        LIMIT ?
    """
    params.append(limit)

    rows = conn.execute(sql, params).fetchall()
    conn.close()

    if not rows:
        print("No matching entries found.")
        return

    for idx, row in enumerate(rows, start=1):
        badge = "VERIFIED" if row["verified"] else "UNVERIFIED"
        print(f"[{idx}] {row['reference_en']}  ({row['permalink']})")
        print(f"    Collection : {row['collection_title']}")
        print(f"    Status     : {row['status']} | {row['grading_source'] or '-'} | {badge}")
        if row["arabic_text"]:
            print(f"    Arabic     : {row['arabic_text']}")
        if row["english_text"]:
            print(f"    English    : {row['english_text']}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Search the Zakat Principles SQLite database.")
    parser.add_argument("query", nargs="?", help="English or Arabic search text (diacritics optional)")
    parser.add_argument("--topic", help="Filter by topic slug (e.g. obligation, nisab, hawl)")
    parser.add_argument("--collection", help="Filter by collection ID (e.g. quran, ijma-ibn-al-mundhir)")
    parser.add_argument("--status", help="Filter by status (quran, sahih, ijma, ikhtilaf, ...)")
    parser.add_argument("--verified-only", action="store_true", help="Only return verified entries")
    parser.add_argument("--limit", type=int, default=20, help="Maximum results to show")
    args = parser.parse_args()

    search(
        query=args.query,
        topic=args.topic,
        collection=args.collection,
        status=args.status,
        verified_only=args.verified_only,
        limit=args.limit,
    )


if __name__ == "__main__":
    main()
