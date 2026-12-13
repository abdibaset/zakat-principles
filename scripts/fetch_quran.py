#!/usr/bin/env python3
"""Fetch focused Quranic evidence for Zakat obligations & rulings into data/sources/quran.json."""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "sources" / "quran.json"
API_TEMPLATE = "https://api.alquran.cloud/v1/ayah/{ref}/editions/quran-uthmani,en.sahih"

# Focused legal/obligation evidence from the Quran for Zakat:
# (entry_number, [api_refs], [topic_slugs], note)
VERSES: list[tuple[str, list[str], list[str], str]] = [
    (
        "2:43",
        ["2:43"],
        ["kitab-al-zakah"],
        "Direct command establishing the obligation of Zakah alongside prayer.",
    ),
    (
        "2:110",
        ["2:110"],
        ["kitab-al-zakah"],
        "Direct command to establish prayer and give Zakah.",
    ),
    (
        "2:267",
        ["2:267"],
        ["zakat-al-urud", "zakat-al-hubub-wal-thimar"],
        "Evidence cited by scholars for Zakah on earned wealth/trade goods and produce of the earth.",
    ),
    (
        "2:271",
        ["2:271"],
        ["ikhraj-al-zakah"],
        "Evidence cited in Bab Ikhraj al-Zakah regarding giving openly vs. privately.",
    ),
    (
        "6:141",
        ["6:141"],
        ["zakat-al-hubub-wal-thimar"],
        "Direct command establishing Zakah on agricultural produce on the day of harvest.",
    ),
    (
        "9:5",
        ["9:5"],
        ["kitab-al-zakah"],
        "Establishes giving Zakah alongside prayer as a foundational obligation of Islam.",
    ),
    (
        "9:11",
        ["9:11"],
        ["kitab-al-zakah"],
        "Establishes giving Zakah alongside prayer as a condition of brotherhood in the religion.",
    ),
    (
        "9:34-35",
        ["9:34", "9:35"],
        ["zakat-al-naqdayn", "kitab-al-zakah"],
        "Severe warning against hoarding gold and silver without paying their obligatory due (Zakah).",
    ),
    (
        "9:60",
        ["9:60"],
        ["ahl-al-zakah"],
        "Definitive verse specifying the eight eligible categories of Zakah recipients (asnaf).",
    ),
    (
        "9:103",
        ["9:103"],
        ["kitab-al-zakah", "ikhraj-al-zakah"],
        "Direct command to collect Zakah from wealth as purification.",
    ),
    (
        "22:78",
        ["22:78"],
        ["kitab-al-zakah"],
        "Direct command to establish prayer and give Zakah.",
    ),
    (
        "24:56",
        ["24:56"],
        ["kitab-al-zakah"],
        "Direct command to establish prayer, give Zakah, and obey the Messenger.",
    ),
    (
        "41:7",
        ["41:7"],
        ["kitab-al-zakah"],
        "Warning against those who withhold Zakah.",
    ),
    (
        "73:20",
        ["73:20"],
        ["kitab-al-zakah"],
        "Direct command to establish prayer and give Zakah.",
    ),
    (
        "98:5",
        ["98:5"],
        ["kitab-al-zakah"],
        "Core command summarizing the pillars of worship, including giving Zakah.",
    ),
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
    for entry_num, api_refs, topics, note in VERSES:
        surah_num, ayah_part = entry_num.split(":", 1)
        ar_parts: list[str] = []
        en_parts: list[str] = []
        surah_en = ""
        surah_ar = ""

        for ref in api_refs:
            surah_en, surah_ar, ar_text, en_text = fetch_ayah(ref)
            ar_parts.append(ar_text)
            en_parts.append(en_text)
            time.sleep(0.08)

        entries.append(
            {
                "section": f"Surah {surah_en}",
                "entry_number": entry_num,
                "permalink": f"/quran/{surah_num}/{ayah_part}",
                "reference_en": f"Quran {entry_num} ({surah_en})",
                "reference_ar": f"{surah_ar}: {ayah_part}",
                "volume": None,
                "page": None,
                "english_text": " ".join(en_parts),
                "arabic_text": " ".join(ar_parts),
                "translator": "Saheeh International (via AlQuran Cloud API)",
                "status": "quran",
                "grading_source": "Quran (Mutawatir)",
                "verified": False,
                "topics": topics,
                "notes": note,
            }
        )

    doc = {
        "id": "quran",
        "title_en": "The Noble Quran (Zakat Obligations & Rulings)",
        "title_ar": "القرآن الكريم",
        "author_en": "Revelation (Allah)",
        "author_ar": None,
        "author_death_ah": None,
        "tier": "quran",
        "license": "Public Domain (Arabic Uthmani text); Saheeh International English translation via AlQuran Cloud API",
        "edition_info": "Tanzil / Uthmani script (quran-uthmani) & Saheeh International (en.sahih)",
        "source_url": "https://alquran.cloud/api",
        "description_en": "Focused Quranic evidence establishing Zakat obligations, zakatable wealth, warnings against withholding Zakat, and the eight eligible recipients.",
        "entries": entries,
    }

    OUT_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} focused Zakat entries to {OUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
