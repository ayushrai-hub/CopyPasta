"""SQLite persistence via stdlib sqlite3. Single-user local app."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data")
DB_PATH = os.getenv("DB_PATH", os.path.join(DATA_DIR, "app.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS transformations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  original TEXT NOT NULL,
  transformed TEXT NOT NULL,
  mode TEXT NOT NULL,
  model TEXT NOT NULL,
  word_count INTEGER NOT NULL,
  quality_json TEXT NOT NULL,
  pipeline_version TEXT NOT NULL,
  prompt_version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS style_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE,
  features_json TEXT NOT NULL,
  summary TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS style_samples (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  profile_id INTEGER NOT NULL REFERENCES style_profiles(id) ON DELETE CASCADE,
  body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def save_transformation(original, transformed, mode, model, quality, pipeline_version, prompt_version) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO transformations (created_at, original, transformed, mode, model,"
            " word_count, quality_json, pipeline_version, prompt_version)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (
                datetime.now(timezone.utc).isoformat(),
                original,
                transformed,
                mode,
                model,
                len(transformed.split()),
                json.dumps(quality),
                pipeline_version,
                prompt_version,
            ),
        )
        assert cur.lastrowid is not None
        return cur.lastrowid


def history_enabled() -> bool:
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key='history_enabled'").fetchone()
        return row["value"] != "false" if row else True


def set_history_enabled(enabled: bool) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO settings (key,value) VALUES ('history_enabled',?)"
            " ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            ("true" if enabled else "false",),
        )


def list_history(limit: int = 100) -> list[dict]:
    if not history_enabled():
        return []
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, created_at, mode, model, word_count, quality_json, original"
            " FROM transformations ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "created_at": r["created_at"],
            "mode": r["mode"],
            "model": r["model"],
            "word_count": r["word_count"],
            "warning_count": len(json.loads(r["quality_json"])["warnings"]),
            "preview": r["original"][:120],
        }
        for r in rows
    ]


def get_transformation(tid: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM transformations WHERE id=?", (tid,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["quality"] = json.loads(d.pop("quality_json"))
    return d


def delete_transformation(tid: int) -> bool:
    with connect() as conn:
        cur = conn.execute("DELETE FROM transformations WHERE id=?", (tid,))
        return cur.rowcount > 0


def clear_history() -> None:
    with connect() as conn:
        conn.execute("DELETE FROM transformations")


def create_profile(name: str, samples: list[str], features: dict, summary: str) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO style_profiles (name, features_json, summary, created_at) VALUES (?,?,?,?)",
            (name, json.dumps(features), summary, datetime.now(timezone.utc).isoformat()),
        )
        assert cur.lastrowid is not None
        pid: int = cur.lastrowid
        conn.executemany(
            "INSERT INTO style_samples (profile_id, body) VALUES (?,?)",
            [(pid, s) for s in samples],
        )
        return pid


def get_profile(pid: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM style_profiles WHERE id=?", (pid,)).fetchone()
        if not row:
            return None
        count = conn.execute(
            "SELECT COUNT(*) c FROM style_samples WHERE profile_id=?", (pid,)
        ).fetchone()["c"]
    return {
        "id": row["id"],
        "name": row["name"],
        "sample_count": count,
        "features": json.loads(row["features_json"]),
        "summary": row["summary"],
    }


def list_profiles() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT p.id, p.name, p.features_json, p.summary, COUNT(s.id) c"
            " FROM style_profiles p LEFT JOIN style_samples s ON s.profile_id=p.id"
            " GROUP BY p.id ORDER BY p.id DESC"
        ).fetchall()
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "sample_count": r["c"],
            "features": json.loads(r["features_json"]),
            "summary": r["summary"],
        }
        for r in rows
    ]


def delete_profile(pid: int) -> bool:
    with connect() as conn:
        cur = conn.execute("DELETE FROM style_profiles WHERE id=?", (pid,))
        return cur.rowcount > 0


def profile_samples(pid: int) -> list[str]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT body FROM style_samples WHERE profile_id=?", (pid,)
        ).fetchall()
    return [r["body"] for r in rows]
