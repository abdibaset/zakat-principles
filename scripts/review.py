#!/usr/bin/env python3
"""Local Sunnah.com-style web workbench for reviewing and verifying Zakat Principles entries."""

from __future__ import annotations

import argparse
import json
import re
import sys
import webbrowser
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from build_db import ROOT, SOURCES_DIR, TOPICS_PATH, build as rebuild_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Zakat Principles — Review &amp; Verification Workbench</title>
  <style>
    :root {
      --bg-light: #f6f7f5;
      --bg-dark: #111312;
      --surface-light: #ffffff;
      --surface-dark: #1a1e1c;
      --border-light: #dfe4df;
      --border-dark: #2c332f;
      --text-light: #18201b;
      --text-dark: #edf2ee;
      --muted-light: #56635b;
      --muted-dark: #9ba8a0;
      --brand-light: #166534;
      --brand-dark: #4ade80;
      --brand-fg-light: #ffffff;
      --brand-fg-dark: #072211;
      --warn-bg-light: #fef3c7;
      --warn-bg-dark: #3b2d0a;
      --warn-fg-light: #92400e;
      --warn-fg-dark: #fcd34d;
      --ok-bg-light: #dcfce7;
      --ok-bg-dark: #0f3320;
      --ok-fg-light: #166534;
      --ok-fg-dark: #86efac;

      --bg: var(--bg-light);
      --surface: var(--surface-light);
      --border: var(--border-light);
      --text: var(--text-light);
      --muted: var(--muted-light);
      --brand: var(--brand-light);
      --brand-fg: var(--brand-fg-light);
      --warn-bg: var(--warn-bg-light);
      --warn-fg: var(--warn-fg-light);
      --ok-bg: var(--ok-bg-light);
      --ok-fg: var(--ok-fg-light);

      color-scheme: light dark;
      accent-color: var(--brand);
    }

    @media (prefers-color-scheme: dark) {
      :root {
        --bg: var(--bg-dark);
        --surface: var(--surface-dark);
        --border: var(--border-dark);
        --text: var(--text-dark);
        --muted: var(--muted-dark);
        --brand: var(--brand-dark);
        --brand-fg: var(--brand-fg-dark);
        --warn-bg: var(--warn-bg-dark);
        --warn-fg: var(--warn-fg-dark);
        --ok-bg: var(--ok-bg-dark);
        --ok-fg: var(--ok-fg-dark);
      }
    }

    @supports (color: light-dark(white, black)) {
      :root {
        --bg: light-dark(var(--bg-light), var(--bg-dark));
        --surface: light-dark(var(--surface-light), var(--surface-dark));
        --border: light-dark(var(--border-light), var(--border-dark));
        --text: light-dark(var(--text-light), var(--text-dark));
        --muted: light-dark(var(--muted-light), var(--muted-dark));
        --brand: light-dark(var(--brand-light), var(--brand-dark));
        --brand-fg: light-dark(var(--brand-fg-light), var(--brand-fg-dark));
        --warn-bg: light-dark(var(--warn-bg-light), var(--warn-bg-dark));
        --warn-fg: light-dark(var(--warn-fg-light), var(--warn-fg-dark));
        --ok-bg: light-dark(var(--ok-bg-light), var(--ok-bg-dark));
        --ok-fg: light-dark(var(--ok-fg-light), var(--ok-fg-dark));
      }
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }

    header {
      position: sticky;
      top: 0;
      z-index: 10;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 1rem 1.25rem;
    }

    .wrap {
      max-width: 1040px;
      margin: 0 auto;
    }

    .top-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
    }

    h1 {
      margin: 0;
      font-size: 1.15rem;
      font-weight: 700;
    }

    .progress-wrap {
      display: flex;
      align-items: center;
      gap: 0.6rem;
      font-size: 0.9rem;
      color: var(--muted);
    }

    progress {
      width: 140px;
      height: 10px;
    }

    .controls {
      margin-top: 0.85rem;
      display: flex;
      flex-wrap: wrap;
      gap: 0.6rem;
    }

    select, input[type="search"], input[type="text"], input[type="email"] {
      background: var(--bg);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.45rem 0.65rem;
      font-size: 0.9rem;
    }

    .reviewer-bar {
      margin-top: 0.75rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.55rem;
      padding: 0.55rem 0.75rem;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.85rem;
    }

    .reviewer-bar strong {
      color: var(--muted);
      font-weight: 600;
    }

    .reviewer-bar input {
      flex: 1 1 180px;
    }

    .reviewer-bar input.invalid {
      border-color: #dc2626;
      outline: 1px solid #dc2626;
    }

    .verified-meta {
      font-size: 0.8rem;
      color: var(--ok-fg);
      margin-top: 0.25rem;
    }

    input[type="search"] {
      flex: 1 1 220px;
    }

    main {
      padding: 1.25rem;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.15rem 1.25rem;
      margin-bottom: 1rem;
    }

    .card-head {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      padding-bottom: 0.75rem;
      border-bottom: 1px solid var(--border);
      font-size: 0.88rem;
    }

    .ref-title {
      font-weight: 700;
      font-size: 1rem;
    }

    .meta {
      color: var(--muted);
      font-size: 0.84rem;
    }

    .badges {
      display: flex;
      align-items: center;
      gap: 0.45rem;
      flex-wrap: wrap;
    }

    .badge {
      display: inline-block;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }

    .badge-ok { background: var(--ok-bg); color: var(--ok-fg); }
    .badge-warn { background: var(--warn-bg); color: var(--warn-fg); }
    .badge-neutral { border: 1px solid var(--border); color: var(--muted); }

    .ext-link {
      color: var(--brand);
      text-decoration: none;
      font-weight: 600;
      font-size: 0.84rem;
    }
    .ext-link:hover { text-decoration: underline; }

    .bilingual {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 1.25rem;
      padding: 1rem 0;
    }

    .bilingual.single {
      grid-template-columns: 1fr;
    }

    @media (max-width: 760px) {
      .bilingual { grid-template-columns: 1fr; }
    }

    .en-text {
      font-size: 0.98rem;
    }

    .ar-text {
      direction: rtl;
      text-align: right;
      font-family: "Amiri", "Scheherazade New", "Traditional Arabic", "Geeza Pro", serif;
      font-size: 1.45rem;
      line-height: 2;
    }

    .review-panel {
      border-top: 1px solid var(--border);
      padding-top: 0.85rem;
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
    }

    .topics-grid {
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem 0.9rem;
      font-size: 0.84rem;
    }

    .topics-grid label {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      cursor: pointer;
    }

    .actions-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.6rem;
    }

    .actions-row input[type="text"] {
      flex: 1 1 280px;
    }

    button {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 0.45rem 0.85rem;
      border-radius: 6px;
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
    }

    button.primary {
      background: var(--brand);
      color: var(--brand-fg);
      border-color: var(--brand);
    }

    button:disabled {
      opacity: 0.6;
      cursor: wait;
    }

    .toast {
      font-size: 0.82rem;
      color: var(--brand);
      min-width: 60px;
    }

    .empty {
      text-align: center;
      padding: 2.5rem 1rem;
      color: var(--muted);
    }
  </style>
</head>
<body>
  <header>
    <div class="wrap">
      <div class="top-row">
        <h1>Zakat Principles — Review &amp; Verification Workbench</h1>
        <div class="progress-wrap">
          <span id="progress-label">Loading...</span>
          <progress id="progress-bar" max="100" value="0"></progress>
        </div>
      </div>
      <div class="reviewer-bar">
        <strong>Verifier (required to verify):</strong>
        <input id="verifier-name" type="text" placeholder="Your full name *" autocomplete="name" aria-label="Verifier full name" required>
        <input id="verifier-email" type="email" placeholder="Your contact email *" autocomplete="email" aria-label="Verifier contact email" required>
      </div>
      <div class="controls">
        <select id="source-filter" aria-label="Filter by source"></select>
        <select id="status-filter" aria-label="Filter by verification status">
          <option value="all">All entries</option>
          <option value="unverified" selected>Unverified only</option>
          <option value="verified">Verified only</option>
        </select>
        <select id="topic-filter" aria-label="Filter by topic"></select>
        <input id="search-input" type="search" placeholder="Filter by reference, English, or Arabic..." aria-label="Search entries">
      </div>
    </div>
  </header>

  <main class="wrap" id="cards"></main>

  <script>
    let state = { topics: [], sources: [] };

    async function loadData() {
      const res = await fetch('/api/data');
      state = await res.json();
      populateFilters();
      render();
    }

    function populateFilters() {
      const srcSel = document.getElementById('source-filter');
      const curSrc = srcSel.value || 'all';
      srcSel.innerHTML = '<option value="all">All sources</option>' +
        state.sources.map(s => `<option value="${escapeHtml(s.id)}">${escapeHtml(s.title_en)} (${s.entries.length})</option>`).join('');
      srcSel.value = curSrc;

      const topSel = document.getElementById('topic-filter');
      const curTop = topSel.value || 'all';
      topSel.innerHTML = '<option value="all">All topics</option>' +
        state.topics.map(t => `<option value="${escapeHtml(t.slug)}">${escapeHtml(t.name_en)}</option>`).join('');
      topSel.value = curTop;
    }

    function escapeHtml(str) {
      return String(str ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function updateProgress() {
      let total = 0, verified = 0;
      for (const s of state.sources) {
        total += s.entries.length;
        verified += s.entries.filter(e => e.verified).length;
      }
      const pct = total ? Math.round((verified / total) * 100) : 0;
      document.getElementById('progress-label').textContent = `${verified} / ${total} verified (${pct}%)`;
      const bar = document.getElementById('progress-bar');
      bar.max = total || 1;
      bar.value = verified;
    }

    function render() {
      updateProgress();
      const sourceFilter = document.getElementById('source-filter').value;
      const statusFilter = document.getElementById('status-filter').value;
      const topicFilter = document.getElementById('topic-filter').value;
      const q = document.getElementById('search-input').value.trim().toLowerCase();

      const rows = [];
      for (const src of state.sources) {
        if (sourceFilter !== 'all' && src.id !== sourceFilter) continue;
        for (const entry of src.entries) {
          if (statusFilter === 'verified' && !entry.verified) continue;
          if (statusFilter === 'unverified' && entry.verified) continue;
          if (topicFilter !== 'all' && !(entry.topics || []).includes(topicFilter)) continue;
          if (q) {
            const hay = `${entry.reference_en} ${entry.section || ''} ${entry.english_text || ''} ${entry.arabic_text || ''} ${entry.notes || ''}`.toLowerCase();
            if (!hay.includes(q)) continue;
          }
          rows.push({ src, entry });
        }
      }

      const container = document.getElementById('cards');
      if (!rows.length) {
        container.innerHTML = '<div class="empty">No entries match the current filters.</div>';
        return;
      }

      container.innerHTML = rows.map(({ src, entry }) => {
        const key = `${src.id}::${entry.entry_number}`;
        const hasBoth = Boolean(entry.english_text && entry.arabic_text);
        const topicBoxes = state.topics.map(t => {
          const checked = (entry.topics || []).includes(t.slug) ? 'checked' : '';
          return `<label><input type="checkbox" value="${escapeHtml(t.slug)}" ${checked}><span>${escapeHtml(t.name_en)}</span></label>`;
        }).join('');

        const verifyLink = entry.external_url
          ? `<a class="ext-link" href="${escapeHtml(entry.external_url)}" target="_blank" rel="noopener noreferrer">Check original &#8599;</a>`
          : '';

        const vby = entry.verified_by;
        const verifiedLine = entry.verified && vby && vby.name
          ? `<div class="verified-meta">Verified by ${escapeHtml(vby.name)} (${escapeHtml(vby.email || '')})${vby.verified_at ? ' · ' + escapeHtml(vby.verified_at.slice(0, 10)) : ''}</div>`
          : '';

        return `
          <article class="card" data-source="${escapeHtml(src.id)}" data-entry="${escapeHtml(entry.entry_number)}">
            <div class="card-head">
              <div>
                <div class="ref-title">${escapeHtml(entry.reference_en)}</div>
                <div class="meta">${escapeHtml(src.title_en)}${entry.section ? ' · ' + escapeHtml(entry.section) : ''} · <code>${escapeHtml(entry.permalink)}</code></div>
                ${verifiedLine}
              </div>
              <div class="badges">
                ${verifyLink}
                <span class="badge badge-neutral">${escapeHtml(entry.status)}</span>
                <span class="badge ${entry.verified ? 'badge-ok' : 'badge-warn'}">${entry.verified ? 'Verified' : 'Unverified'}</span>
              </div>
            </div>

            <div class="bilingual ${hasBoth ? '' : 'single'}">
              ${entry.english_text ? `<div class="en-text">${escapeHtml(entry.english_text)}</div>` : ''}
              ${entry.arabic_text ? `<div class="ar-text" lang="ar">${escapeHtml(entry.arabic_text)}</div>` : ''}
            </div>

            <div class="review-panel">
              <div class="topics-grid" aria-label="Topics for ${escapeHtml(entry.reference_en)}">
                ${topicBoxes}
              </div>
              <div class="actions-row">
                <input type="text" class="notes-input" placeholder="Reviewer notes (optional)" value="${escapeHtml(entry.notes || '')}" aria-label="Reviewer notes">
                <button type="button" class="save-btn">Save</button>
                <button type="button" class="primary toggle-btn">${entry.verified ? 'Mark Unverified' : 'Mark Verified'}</button>
                <span class="toast" aria-live="polite"></span>
              </div>
            </div>
          </article>
        `;
      }).join('');

      container.querySelectorAll('.card').forEach(card => {
        const sourceId = card.dataset.source;
        const entryNum = card.dataset.entry;
        const src = state.sources.find(s => s.id === sourceId);
        const entry = src.entries.find(e => String(e.entry_number) === entryNum);

        card.querySelector('.save-btn').addEventListener('click', () => saveCard(card, entry, entry.verified));
        card.querySelector('.toggle-btn').addEventListener('click', () => saveCard(card, entry, !entry.verified));
      });
    }

    async function saveCard(card, entry, verifiedValue) {
      const toast = card.querySelector('.toast');
      const nameInput = document.getElementById('verifier-name');
      const emailInput = document.getElementById('verifier-email');
      const verifierName = nameInput.value.trim();
      const verifierEmail = emailInput.value.trim();

      nameInput.classList.remove('invalid');
      emailInput.classList.remove('invalid');

      if (verifiedValue) {
        let missing = false;
        if (!verifierName) { nameInput.classList.add('invalid'); missing = true; }
        if (!verifierEmail || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(verifierEmail)) {
          emailInput.classList.add('invalid');
          missing = true;
        }
        if (missing) {
          toast.textContent = 'Enter your name & valid email above to verify.';
          (!verifierName ? nameInput : emailInput).focus();
          return;
        }
      }

      const buttons = card.querySelectorAll('button');
      buttons.forEach(b => b.disabled = true);
      toast.textContent = 'Saving...';

      const topics = Array.from(card.querySelectorAll('.topics-grid input:checked')).map(i => i.value);
      const notes = card.querySelector('.notes-input').value.trim() || null;

      try {
        const res = await fetch('/api/entry', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            source_id: card.dataset.source,
            entry_number: card.dataset.entry,
            verified: verifiedValue,
            verifier_name: verifierName,
            verifier_email: verifierEmail,
            topics,
            notes,
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Save failed');

        entry.verified = verifiedValue;
        entry.verified_by = data.verified_by || null;
        entry.topics = topics;
        entry.notes = notes;
        toast.textContent = 'Saved!';
        setTimeout(() => render(), 250);
      } catch (err) {
        toast.textContent = err.message;
        buttons.forEach(b => b.disabled = false);
      }
    }

    // Persist verifier identity locally across page refreshes
    const nameEl = document.getElementById('verifier-name');
    const emailEl = document.getElementById('verifier-email');
    nameEl.value = localStorage.getItem('zp_verifier_name') || '';
    emailEl.value = localStorage.getItem('zp_verifier_email') || '';
    nameEl.addEventListener('input', () => localStorage.setItem('zp_verifier_name', nameEl.value));
    emailEl.addEventListener('input', () => localStorage.setItem('zp_verifier_email', emailEl.value));

    ['source-filter', 'status-filter', 'topic-filter'].forEach(id => {
      document.getElementById(id).addEventListener('change', render);
    });
    document.getElementById('search-input').addEventListener('input', render);

    loadData();
  </script>
</body>
</html>
"""


def external_url_for(src: dict, entry: dict) -> str | None:
    """Build a direct verification link to a trusted upstream reference when possible."""
    source_id = src.get("id", "")
    entry_num = str(entry.get("entry_number", ""))
    permalink = str(entry.get("permalink", ""))
    if source_id == "quran" and ":" in entry_num:
        surah, ayah = entry_num.split(":", 1)
        return f"https://quran.com/{surah}/{ayah}"
    if source_id == "sahih-bukhari":
        base_num = entry_num.split("-", 1)[0]
        if base_num.isdigit():
            return f"https://sunnah.com/bukhari:{base_num}"
    if source_id == "sahih-muslim" and permalink.startswith("/muslim/"):
        return f"https://sunnah.com{permalink}"
    return src.get("source_url")


def load_all_data() -> dict:
    topics_doc = json.loads(TOPICS_PATH.read_text(encoding="utf-8"))
    topics = topics_doc["topics"] if isinstance(topics_doc, dict) else topics_doc

    sources = []
    for path in sorted(SOURCES_DIR.rglob("*.json")):
        src = json.loads(path.read_text(encoding="utf-8"))
        enriched_entries = []
        for entry in src.get("entries", []):
            item = dict(entry)
            item["external_url"] = external_url_for(src, entry)
            enriched_entries.append(item)
        sources.append(
            {
                "id": src["id"],
                "title_en": src["title_en"],
                "author_en": src["author_en"],
                "tier": src["tier"],
                "file": str(path.relative_to(ROOT)),
                "entries": enriched_entries,
            }
        )
    return {"topics": topics, "sources": sources}


def update_entry(
    source_id: str,
    entry_number: str,
    verified: bool,
    topics: list[str],
    notes: str | None,
    verifier_name: str | None = None,
    verifier_email: str | None = None,
) -> dict | None:
    topics_doc = json.loads(TOPICS_PATH.read_text(encoding="utf-8"))
    valid_topics = {t["slug"] for t in (topics_doc["topics"] if isinstance(topics_doc, dict) else topics_doc)}
    unknown = [t for t in topics if t not in valid_topics]
    if unknown:
        raise ValueError(f"Unknown topic slug(s): {', '.join(unknown)}")

    clean_name = (verifier_name or "").strip()
    clean_email = (verifier_email or "").strip()
    if verified:
        if not clean_name:
            raise ValueError("Verifier name is required to mark an entry verified.")
        if not clean_email or not EMAIL_RE.match(clean_email):
            raise ValueError("A valid verifier email is required to mark an entry verified.")

    for path in sorted(SOURCES_DIR.rglob("*.json")):
        src = json.loads(path.read_text(encoding="utf-8"))
        if src.get("id") != source_id:
            continue
        for entry in src.get("entries", []):
            if str(entry.get("entry_number")) == str(entry_number):
                entry["verified"] = bool(verified)
                if verified:
                    existing = entry.get("verified_by") or {}
                    entry["verified_by"] = {
                        "name": clean_name,
                        "email": clean_email,
                        "verified_at": existing.get("verified_at")
                        if existing.get("name") == clean_name and existing.get("email") == clean_email
                        else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }
                else:
                    entry["verified_by"] = None
                entry["topics"] = topics
                entry["notes"] = notes
                path.write_text(json.dumps(src, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                rebuild_db()
                return entry["verified_by"]
        raise KeyError(f"Entry '{entry_number}' not found in '{source_id}'")
    raise KeyError(f"Source '{source_id}' not found")


class ReviewHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/api/data":
            self._send_json(load_all_data())
            return
        self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path != "/api/entry":
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            body = json.loads(raw.decode("utf-8"))
            verified_by = update_entry(
                source_id=body["source_id"],
                entry_number=str(body["entry_number"]),
                verified=bool(body["verified"]),
                topics=list(body.get("topics") or []),
                notes=body.get("notes"),
                verifier_name=body.get("verifier_name"),
                verifier_email=body.get("verifier_email"),
            )
            self._send_json({"ok": True, "verified_by": verified_by})
        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def log_message(self, format: str, *args: object) -> None:
        # Keep terminal output clean; only log errors
        if args and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local Zakat Principles review workbench.")
    parser.add_argument("--port", type=int, default=8765, help="Local port (default: 8765)")
    parser.add_argument("--no-open", action="store_true", help="Do not automatically open browser")
    args = parser.parse_args()

    url = f"http://127.0.0.1:{args.port}"
    server = ThreadingHTTPServer(("127.0.0.1", args.port), ReviewHandler)
    print(f"Review workbench running at {url} (Ctrl+C to stop)")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
