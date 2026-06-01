import json
import sqlite3
from datetime import datetime
from pathlib import Path

DATA_DIR = Path.home() / ".snippetvault"
DB_PATH = DATA_DIR / "snippets.db"


def _get_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """CREATE TABLE IF NOT EXISTS snippets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            language TEXT DEFAULT '',
            content TEXT NOT NULL,
            tags TEXT DEFAULT '[]',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )"""
    )
    return conn


def save_snippet(title: str, content: str, language: str = "", tags: list[str] | None = None) -> dict:
    tags_json = json.dumps(tags or [])
    conn = _get_db()
    conn.execute(
        "INSERT INTO snippets (title, content, language, tags) VALUES (?, ?, ?, ?)",
        (title, content, language, tags_json),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM snippets ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return dict(row)


def update_snippet(snippet_id: int, title: str | None = None, content: str | None = None,
                   language: str | None = None, tags: list[str] | None = None) -> dict | None:
    conn = _get_db()
    row = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    if not row:
        conn.close()
        return None
    d = dict(row)
    new_title = title or d["title"]
    new_content = content or d["content"]
    new_language = language if language is not None else d["language"]
    new_tags = json.dumps(tags) if tags is not None else d["tags"]
    conn.execute(
        "UPDATE snippets SET title=?, content=?, language=?, tags=?, updated_at=? WHERE id=?",
        (new_title, new_content, new_language, new_tags, datetime.now().isoformat(), snippet_id),
    )
    conn.commit()
    row2 = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    conn.close()
    return dict(row2)


def get_snippet(snippet_id: int) -> dict | None:
    conn = _get_db()
    row = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_snippets(tag: str | None = None, language: str | None = None, limit: int = 50) -> list[dict]:
    conn = _get_db()
    query = "SELECT id, title, language, tags, created_at, updated_at FROM snippets WHERE 1=1"
    params: list = []
    if tag:
        query += " AND tags LIKE ?"
        params.append(f'%"{tag}"%')
    if language:
        query += " AND language = ?"
        params.append(language)
    query += " ORDER BY updated_at DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_snippets(keyword: str, limit: int = 30) -> list[dict]:
    conn = _get_db()
    rows = conn.execute(
        """SELECT id, title, language, tags, created_at, updated_at
        FROM snippets WHERE title LIKE ? OR content LIKE ?
        ORDER BY updated_at DESC LIMIT ?""",
        (f"%{keyword}%", f"%{keyword}%", limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_snippet(snippet_id: int) -> bool:
    conn = _get_db()
    cursor = conn.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


def all_languages() -> list[str]:
    conn = _get_db()
    rows = conn.execute(
        "SELECT DISTINCT language FROM snippets WHERE language != '' ORDER BY language"
    ).fetchall()
    conn.close()
    return [r["language"] for r in rows]


def stats() -> dict:
    conn = _get_db()
    total = conn.execute("SELECT COUNT(*) as c FROM snippets").fetchone()["c"]
    langs = conn.execute("SELECT DISTINCT language FROM snippets WHERE language != ''").fetchall()
    tag_rows = conn.execute("SELECT tags FROM snippets").fetchall()
    tag_counts: dict[str, int] = {}
    for row in tag_rows:
        for t in json.loads(row["tags"]):
            tag_counts[t] = tag_counts.get(t, 0) + 1
    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    conn.close()
    return {
        "total_snippets": total,
        "languages": len(langs),
        "top_tags": sorted_tags,
    }