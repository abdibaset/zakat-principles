#!/usr/bin/env python3
"""Audit Zakat Principles source JSON files for integrity and verification progress."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from build_db import is_valid_email

ROOT = Path(__file__).resolve().parent.parent
TOPICS_PATH = ROOT / "data" / "topics.json"
SOURCES_DIR = ROOT / "data" / "sources"

VALID_TIERS = {"quran", "hadith", "ijma", "classical_fiqh", "contemporary"}
VALID_STATUSES = {"quran", "sahih", "hasan", "ijma", "majority", "ikhtilaf", "unclassified"}


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def audit() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    topics_doc = load_json(TOPICS_PATH)
    topics = topics_doc["topics"] if isinstance(topics_doc, dict) else topics_doc
    valid_topics = {t["slug"] for t in topics}

    seen_source_ids: set[str] = set()
    seen_permalinks: set[str] = set()
    seen_entry_ids: set[str] = set()

    total_entries = 0
    total_verified = 0
    summary_rows: list[tuple[str, int, int]] = []

    for path in sorted(SOURCES_DIR.rglob("*.json")):
        rel = path.relative_to(ROOT)
        try:
            src = load_json(path)
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON ({exc})")
            continue

        for req in ("id", "title_en", "author_en", "tier", "license", "entries"):
            if req not in src:
                errors.append(f"{rel}: missing required top-level key '{req}'")

        source_id = src.get("id", str(rel))
        if source_id in seen_source_ids:
            errors.append(f"{rel}: duplicate source id '{source_id}'")
        seen_source_ids.add(source_id)

        if src.get("tier") not in VALID_TIERS:
            errors.append(f"{rel}: invalid tier '{src.get('tier')}'")

        entries = src.get("entries", [])
        verified_count = 0

        for idx, entry in enumerate(entries, start=1):
            entry_num = str(entry.get("entry_number", f"#{idx}"))
            entry_id = f"{source_id}:{entry_num}"
            if entry_id in seen_entry_ids:
                errors.append(f"{rel}: duplicate entry id '{entry_id}'")
            seen_entry_ids.add(entry_id)

            permalink = entry.get("permalink", "")
            if not permalink.startswith("/"):
                errors.append(f"{rel} [{entry_id}]: permalink must start with '/' (got '{permalink}')")
            elif permalink in seen_permalinks:
                errors.append(f"{rel} [{entry_id}]: duplicate permalink '{permalink}'")
            seen_permalinks.add(permalink)

            if not entry.get("reference_en"):
                errors.append(f"{rel} [{entry_id}]: missing reference_en")

            if not entry.get("english_text") and not entry.get("arabic_text"):
                errors.append(f"{rel} [{entry_id}]: must include english_text or arabic_text")

            status = entry.get("status")
            if status not in VALID_STATUSES:
                errors.append(f"{rel} [{entry_id}]: invalid status '{status}'")

            entry_topics = entry.get("topics") or []
            if not entry_topics:
                warnings.append(f"{rel} [{entry_id}]: no topic tags assigned")
            for slug in entry_topics:
                if slug not in valid_topics:
                    errors.append(f"{rel} [{entry_id}]: unknown topic slug '{slug}'")

            if entry.get("verified") is True:
                verified_count += 1
                vby = entry.get("verified_by") or {}
                v_name = (vby.get("name") or "").strip() if isinstance(vby, dict) else ""
                v_email = (vby.get("email") or "").strip() if isinstance(vby, dict) else ""
                if not v_name or not is_valid_email(v_email):
                    errors.append(
                        f"{rel} [{entry_id}]: marked verified without valid verified_by.name and verified_by.email"
                    )
                if not entry.get("grading_source") and not src.get("edition_info"):
                    warnings.append(
                        f"{rel} [{entry_id}]: marked verified without grading_source or edition_info"
                    )

        total_entries += len(entries)
        total_verified += verified_count
        summary_rows.append((source_id, verified_count, len(entries)))

    print("Zakat Principles — Verification & Integrity Audit")
    print("=" * 56)
    for source_id, verified, count in summary_rows:
        pct = (verified / count * 100) if count else 0.0
        print(f"  {source_id:<32} {verified:>3}/{count:<3} verified ({pct:5.1f}%)")
    print("-" * 56)
    total_pct = (total_verified / total_entries * 100) if total_entries else 0.0
    print(f"  {'TOTAL':<32} {total_verified:>3}/{total_entries:<3} verified ({total_pct:5.1f}%)")
    print()

    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
        print()

    if errors:
        print(f"Errors ({len(errors)}):")
        for e in errors:
            print(f"  ! {e}")
        return 1

    print("Integrity check passed (0 errors).")
    return 0


if __name__ == "__main__":
    sys.exit(audit())
