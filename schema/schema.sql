-- Zakat Principles: Clean Relational SQLite + FTS5 Schema
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,              -- e.g. 'quran', 'sahih-bukhari', 'ibn-al-mundhir/al-ijma'
    title_en TEXT NOT NULL,
    title_ar TEXT,
    author_en TEXT NOT NULL,
    author_ar TEXT,
    author_death_ah INTEGER,          -- NULL for Quran
    tier TEXT NOT NULL CHECK (
        tier IN ('quran', 'hadith', 'ijma', 'classical_fiqh', 'contemporary')
    ),
    license TEXT NOT NULL,            -- e.g. 'Public Domain', 'CC-BY-4.0'
    edition_info TEXT,                -- Print edition used for verification
    source_url TEXT,                  -- Upstream open dataset URL
    description_en TEXT
);

CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY,              -- Stable canonical ID, e.g. 'quran:2:43'
    permalink TEXT NOT NULL UNIQUE,   -- Clean URL path, e.g. '/quran/2/43'
    source_id TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    section TEXT,                     -- Flexible grouping (e.g. 'Surah Al-Baqarah', 'Book of Zakat')
    entry_number TEXT NOT NULL,       -- Verse #, Hadith #, or Masala #
    reference_en TEXT NOT NULL,       -- Human-readable citation, e.g. 'Quran 2:43'
    reference_ar TEXT,
    volume TEXT,                      -- Print volume (for multi-volume fiqh books)
    page TEXT,                        -- Print page
    english_text TEXT,                -- English text / translation
    arabic_text TEXT,                 -- Optional verbatim Arabic (included where necessary)
    arabic_normalized TEXT NOT NULL DEFAULT '',
    translator TEXT,
    status TEXT NOT NULL DEFAULT 'unclassified' CHECK (
        status IN ('quran', 'sahih', 'hasan', 'ijma', 'majority', 'ikhtilaf', 'unclassified')
    ),
    grading_source TEXT,
    verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
    verified_by_name TEXT,
    verified_by_email TEXT,
    verified_at TEXT,
    notes TEXT,
    CHECK (english_text IS NOT NULL OR arabic_text IS NOT NULL),
    CHECK (verified = 0 OR (verified_by_name IS NOT NULL AND verified_by_email IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS topics (
    slug TEXT PRIMARY KEY,            -- e.g. 'nisab', 'gold_silver', 'hawl'
    name_en TEXT NOT NULL,
    name_ar TEXT,
    description_en TEXT
);

CREATE TABLE IF NOT EXISTS entry_topics (
    entry_id TEXT NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    topic_slug TEXT NOT NULL REFERENCES topics(slug) ON DELETE CASCADE,
    PRIMARY KEY (entry_id, topic_slug)
);

-- Indexes for fast browsing by source, section, status, and topic
CREATE INDEX IF NOT EXISTS idx_entries_source ON entries(source_id);
CREATE INDEX IF NOT EXISTS idx_entries_section ON entries(source_id, section);
CREATE INDEX IF NOT EXISTS idx_entries_status ON entries(status);
CREATE INDEX IF NOT EXISTS idx_entry_topics_topic ON entry_topics(topic_slug);

-- FTS5 full-text search across English + diacritic-normalized Arabic
CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
    entry_id UNINDEXED,
    reference_en,
    section,
    english_text,
    arabic_normalized,
    tokenize = 'unicode61 remove_diacritics 2'
);
