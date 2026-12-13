#!/usr/bin/env python3
"""Fetch verbatim Quranic Zakat verses (Uthmani Arabic + English) into data/sources/quran.json."""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "sources" / "quran.json"
API_TEMPLATE = "https://api.alquran.cloud/v1/ayah/{ref}/editions/quran-uthmani,en.sahih"

# All 30 explicit Zakat verses in the Quran + 9 foundational Zakat-ruling verses
# (9:34-35 gold/silver, 9:60 recipients, 9:103 taking zakat, 6:141 harvest, 2:267 earnings/crops, 51:19 & 70:24-25)
VERSES: list[tuple[str, list[str], str | None]] = [
    ("2:43", ["kitab-al-zakah"], None),
    ("2:83", ["kitab-al-zakah"], None),
    ("2:110", ["kitab-al-zakah"], None),
    ("2:177", ["kitab-al-zakah", "ahl-al-zakah"], None),
    ("2:267", ["zakat-al-urud", "zakat-al-hubub-wal-thimar"], "Cited in classical fiqh for Zakah on trade earnings and produce of the earth."),
    ("2:277", ["kitab-al-zakah"], None),
    ("4:77", ["kitab-al-zakah"], None),
    ("4:162", ["kitab-al-zakah"], None),
    ("5:12", ["kitab-al-zakah"], None),
    ("5:55", ["kitab-al-zakah"], None),
    ("6:141", ["zakat-al-hubub-wal-thimar"], "Foundational verse for Zakah on agricultural produce at harvest."),
    ("7:156", ["kitab-al-zakah"], None),
    ("9:5", ["kitab-al-zakah"], None),
    ("9:11", ["kitab-al-zakah"], None),
    ("9:18", ["kitab-al-zakah"], None),
    ("9:34", ["zakat-al-naqdayn", "kitab-al-zakah"], "Foundational warning against hoarding gold and silver without paying their due."),
    ("9:35", ["zakat-al-naqdayn", "kitab-al-zakah"], "Continuation of 9:34 regarding hoarding gold and silver."),
    ("9:60", ["ahl-al-zakah"], "Establishes the eight eligible categories of Zakah recipients."),
    ("9:71", ["kitab-al-zakah"], None),
    ("9:103", ["kitab-al-zakah", "ikhraj-al-zakah"], "Command to collect Zakah from wealth as purification."),
    ("19:31", ["kitab-al-zakah"], None),
    ("19:55", ["kitab-al-zakah"], None),
    ("21:73", ["kitab-al-zakah"], None),
    ("22:41", ["kitab-al-zakah"], None),
    ("22:78", ["kitab-al-zakah"], None),
    ("23:4", ["kitab-al-zakah"], None),
    ("24:37", ["kitab-al-zakah"], None),
    ("24:56", ["kitab-al-zakah"], None),
    ("27:3", ["kitab-al-zakah"], None),
    ("30:39", ["kitab-al-zakah"], None),
    ("31:4", ["kitab-al-zakah"], None),
    ("33:33", ["kitab-al-zakah"], None),
    ("41:7", ["kitab-al-zakah"], None),
    ("51:19", ["kitab-al-zakah", "ahl-al-zakah"], None),
    ("58:13", ["kitab-al-zakah"], None),
    ("70:24", ["kitab-al-zakah", "ahl-al-zakah"], None),
    ("70:25", ["kitab-al-zakah", "ahl-al-zakah"], "Continuation of 70:24."),
    ("73:20", ["kitab-al-zakah"], None),
    ("98:5", ["kitab-al-zakah"], None),
]


def fetch_ayah(ref: str) -> tuple[str, str, str, str]:
    url = API_TEMPLATE.format(ref=ref)
    req = urllib.request.Request(url, headers={"User-Agent": "zakat-principles/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("code") != 200 or len(payload.get("data", [])) < 2:
        raise RuntimeError(f"Unexpected API response for {ref}: {payload}")
    ar_data, en_data = payload["data"][0], payload["data"][1]
    surah_en = ar_data["surah"]["englishName"]
    surah_ar = ar_data["surah"]["name"]
    arabic_text = ar_data["text"].strip()
    english_text = en_data["text"].strip()
    return surah_en, surah_ar, arabic_text, english_text


def main() -> None:
    entries = []
    for ref, topics, note in VERSES:
        surah_num, ayah_num = ref.split(":")
        surah_en, surah_ar, arabic_text, english_text = fetch_ayah(ref)
        entries.append(
            {
                "section": f"Surah {surah_en}",
                "entry_number": ref,
                "permalink": f"/quran/{surah_num}/{ayah_num}",
                "reference_en": f"Quran {ref} ({surah_en})",
                "reference_ar": f"{surah_ar}: {ayah_num}",
                "volume": None,
                "page": None,
                "english_text": english_text,
                "arabic_text": arabic_text,
                "translator": "Saheeh International (via AlQuran Cloud API)",
                "status": "quran",
                "grading_source": "Quran (Mutawatir)",
                "verified": False,
                "topics": topics,
                "notes": note,
            }
        )
        time.sleep(0.08)

    doc = {
        "id": "quran",
        "title_en": "The Noble Quran (Zakat Verses)",
        "title_ar": "القرآن الكريم",
        "author_en": "Revelation (Allah)",
        "author_ar": None,
        "author_death_ah": None,
        "tier": "quran",
        "license": "Public Domain (Arabic Uthmani text); Saheeh International English translation via AlQuran Cloud API",
        "edition_info": "Tanzil / Uthmani script (quran-uthmani) & Saheeh International (en.sahih)",
        "source_url": "https://alquran.cloud/api",
        "description_en": "All 30 explicit Zakat verses in the Quran plus 9 foundational Zakat-ruling verses (gold/silver, harvest, trade earnings, collection, and the eight recipients).",
        "entries": entries,
    }

    OUT_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} verses to {OUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
