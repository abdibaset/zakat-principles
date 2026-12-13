-- Zakat Principles: Sunnah.com-inspired SQLite + FTS5 Schema
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS collections (
    id TEXT PRIMARY KEY,              -- e.g. 'quran', 'bukhari', 'ijma-ibn-al-mundhir'
    title_en TEXT NOT NULL,
    title_ar TEXT,
    author_en TEXT NOT NULL,
    author_ar TEXT,
    author_death_ah INTEGER,          -- NULL for Quran
    source_tier TEXT NOT NULL CHECK (
        source_tier IN ('quran', 'hadith', 'ijma', 'classical_fiqh', 'contemporary')
    ),
    license TEXT NOT NULL,            -- e.g. 'Public Domain', 'CC-BY-4.0'
    edition_info TEXT,                -- Publisher / print edition used for verification
    source_url TEXT,                  -- Upstream open dataset URL (e.g. Tanzil, OpenITI)
    description_en TEXT
);

CREATE TABLE IF NOT EXISTS books (
    id TEXT PRIMARY KEY,              -- e.g. 'bukhari:24', 'ijma-ibn-al-mundhir:zakat'
    collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    book_number INTEGER,
    slug TEXT NOT NULL,               -- URL segment, e.g. '24' or 'zakat'
    title_en TEXT NOT NULL,
    title_ar TEXT,
    UNIQUE(collection_id, slug)
);

CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY,              -- e.g. 'bukhari:24:1'
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_number INTEGER,
    title_en TEXT NOT NULL,
    title_ar TEXT
);

CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY,              -- Stable canonical ID, e.g. 'quran:2:43'
    permalink TEXT NOT NULL UNIQUE,   -- Sunnah.com-style path, e.g. '/quran/2/43'
    collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_id TEXT REFERENCES chapters(id) ON DELETE SET NULL,
    entry_number TEXT NOT NULL,       -- Verse #, Hadith #, or Masala #
    reference_en TEXT NOT NULL,       -- Human-readable citation, e.g. 'Quran 2:43'
    reference_ar TEXT,                -- Arabic citation, e.g. 'سورة البقرة: ٤٣'
    volume TEXT,                      -- Print volume (for fiqh books)
    page TEXT,                        -- Print page (for fiqh books)
    arabic_text TEXT,                 -- Optional verbatim Arabic (include where necessary)
    arabic_normalized TEXT NOT NULL DEFAULT '',
    english_text TEXT,                -- English text / translation
    translator TEXT,                  -- Translator or edition credit
    status TEXT NOT NULL DEFAULT 'unclassified' CHECK (
        status IN ('quran', 'sahih', 'hasan', 'ijma', 'majority', 'ikhtilaf', 'unclassified')
    ),
    grading_source TEXT,              -- e.g. 'Agreed Upon (Bukhari & Muslim)', 'Ibn al-Mundhir'
    verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
    notes TEXT,
    CHECK (arabic_text IS NOT NULL OR english_text IS NOT NULL)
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

-- Indexes for fast navigation (Sunnah.com-style browsing)
CREATE INDEX IF NOT EXISTS idx_books_collection ON books(collection_id);
CREATE INDEX IF NOT EXISTS idx_chapters_book ON chapters(book_id);
CREATE INDEX IF NOT EXISTS idx_entries_collection ON entries(collection_id);
CREATE INDEX IF NOT EXISTS idx_entries_book ON entries(book_id);
CREATE INDEX IF NOT EXISTS idx_entries_chapter ON entries(chapter_id);
CREATE INDEX IF NOT EXISTS idx_entries_status ON entries(status);
CREATE INDEX IF NOT EXISTS idx_entry_topics_topic ON entry_topics(topic_slug);

-- FTS5 full-text search across English + diacritic-normalized Arabic
CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
    entry_id UNINDEXED,
    reference_en,
    arabic_normalized,
    english_text,
    tokenize = 'unicode61 remove_diacritics 2'
);
