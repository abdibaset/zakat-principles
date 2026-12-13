#!/usr/bin/env python3
"""Fetch exhaustive Book of Zakat hadiths from Sahih al-Bukhari and Sahih Muslim via open hadith-api."""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HADITH_DIR = ROOT / "data" / "sources" / "hadith"
BASE_URL = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions"


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "zakat-principles/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def infer_topics(english_text: str) -> list[str]:
    """Assign initial Zad al-Mustaqni' chapter tags for human review (verified=False)."""
    t = english_text.lower()
    topics: list[str] = []

    if re.search(r"\b(fitr|ramadan|sa'|saa|barley|dates|cheese|raisins)\b", t) and re.search(
        r"\b(fitr|eid|'id|fasting|ramadan)\b", t
    ):
        topics.append("zakat-al-fitr")
    if re.search(r"\b(camel|camels|sheep|goat|goats|cattle|cow|cows|livestock|flocks|she-camel|herd)\b", t):
        topics.append("zakat-al-anam")
    if re.search(r"\b(grain|grains|wheat|barley|dates|raisin|raisins|fruits|harvest|rain|irrigat|wasq|awsuq|tenth|crops|land|rikaz|treasure)\b", t):
        topics.append("zakat-al-hubub-wal-thimar")
    if re.search(r"\b(gold|silver|uqiyya|awaq|dirham|dinar|hoard|treasure|jewelry|jewellery|bracelet|ring)\b", t):
        topics.append("zakat-al-naqdayn")
    if re.search(r"\b(trade|merchandise|business|selling|market|commerce)\b", t):
        topics.append("zakat-al-urud")
    if re.search(r"\b(beg|begging|poor|needy|miskin|fuqara|hashim|family of muhammad|relatives|debtor|wayfarer|traveler|collect|collector|recipient)\b", t):
        topics.append("ahl-al-zakah")
    if re.search(r"\b(secret|conceal|openly|right hand|left hand|hasten|delay|before|advance|distribute|give it)\b", t):
        topics.append("ikhraj-al-zakah")

    if not topics:
        topics.append("kitab-al-zakah")
    return topics


def ingest_collection(
    *,
    source_id: str,
    filename: str,
    title_en: str,
    title_ar: str,
    author_en: str,
    author_death_ah: int,
    en_edition: str,
    ar_edition: str,
    section_num: int,
    book_label: str,
    short_name: str,
    permalink_prefix: str,
) -> int:
    en_data = fetch_json(f"{BASE_URL}/{en_edition}/sections/{section_num}.json")
    ar_data = fetch_json(f"{BASE_URL}/{ar_edition}/sections/{section_num}.json")

    en_hadiths = en_data.get("hadiths", [])
    ar_hadiths = ar_data.get("hadiths", [])

    # Index Arabic by (hadithnumber, in-book hadith number) for exact alignment
    ar_by_ref: dict[tuple[str, str], str] = {}
    for h in ar_hadiths:
        ref = h.get("reference") or {}
        key = (str(h.get("hadithnumber", "")), str(ref.get("hadith", "")))
        ar_by_ref[key] = (h.get("text") or "").strip()

    entries = []
    seen_nums: set[str] = set()

    for idx, h in enumerate(en_hadiths, start=1):
        ref = h.get("reference") or {}
        in_book = str(ref.get("hadith") or idx)
        global_num = str(h.get("hadithnumber") or in_book)
        ar_num = str(h.get("arabicnumber") or global_num)

        # Ensure unique entry_number even if sub-narrations share a global number
        entry_num = global_num
        if entry_num in seen_nums:
            entry_num = f"{global_num}-{in_book}"
        seen_nums.add(entry_num)

        en_text = (h.get("text") or "").strip()
        ar_text = ar_by_ref.get((str(h.get("hadithnumber", "")), str(ref.get("hadith", ""))))
        if not ar_text and idx - 1 < len(ar_hadiths):
            ar_text = (ar_hadiths[idx - 1].get("text") or "").strip() or None

        if not en_text and not ar_text:
            continue

        # Reference string matching Sunnah.com conventions
        ref_en = f"{short_name} {global_num} (Book {section_num}, Hadith {in_book})"
        if source_id == "sahih-muslim":
            ref_en = f"{short_name} {ar_num} (Book {section_num}, Hadith {in_book})"

        entries.append(
            {
                "section": book_label,
                "entry_number": entry_num,
                "permalink": f"{permalink_prefix}/{section_num}/{in_book}",
                "reference_en": ref_en,
                "reference_ar": None,
                "volume": None,
                "page": None,
                "english_text": en_text or None,
                "arabic_text": ar_text or None,
                "translator": "Open Hadith API (fawazahmed0/hadith-api)",
                "status": "sahih",
                "grading_source": short_name,
                "verified": False,
                "topics": infer_topics(en_text),
                "notes": None,
            }
        )

    doc = {
        "id": source_id,
        "title_en": title_en,
        "title_ar": title_ar,
        "author_en": author_en,
        "author_ar": None,
        "author_death_ah": author_death_ah,
        "tier": "hadith",
        "license": "Public Domain (Classical Hadith text); English translation via open fawazahmed0/hadith-api",
        "edition_info": f"{book_label} (Book {section_num})",
        "source_url": f"https://github.com/fawazahmed0/hadith-api",
        "description_en": f"Complete {book_label} from {short_name} ({len(entries)} narrations).",
        "entries": entries,
    }

    HADITH_DIR.mkdir(parents=True, exist_ok=True)
    out_path = HADITH_DIR / filename
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} entries to {out_path.relative_to(ROOT)}")
    return len(entries)


def main() -> None:
    ingest_collection(
        source_id="sahih-bukhari",
        filename="sahih-bukhari.json",
        title_en="Sahih al-Bukhari — Book of Zakat",
        title_ar="صحيح البخاري — كتاب الزكاة",
        author_en="Imam Muhammad ibn Isma'il al-Bukhari",
        author_death_ah=256,
        en_edition="eng-bukhari",
        ar_edition="ara-bukhari",
        section_num=24,
        book_label="Book 24: Obligatory Charity Tax (Zakat)",
        short_name="Sahih al-Bukhari",
        permalink_prefix="/bukhari",
    )
    ingest_collection(
        source_id="sahih-muslim",
        filename="sahih-muslim.json",
        title_en="Sahih Muslim — Book of Zakat",
        title_ar="صحيح مسلم — كتاب الزكاة",
        author_en="Imam Muslim ibn al-Hajjaj",
        author_death_ah=261,
        en_edition="eng-muslim",
        ar_edition="ara-muslim",
        section_num=12,
        book_label="Book 12: The Book of Zakat",
        short_name="Sahih Muslim",
        permalink_prefix="/muslim",
    )


if __name__ == "__main__":
    main()
