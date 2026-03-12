from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
from typing import Any


@dataclass(frozen=True)
class SeriesRow:
    id: int
    name: str
    feishu_heading_key: str | None


@dataclass(frozen=True)
class TopicRow:
    id: int
    series_id: int
    name: str
    feishu_heading_key: str | None
    status: str


@dataclass(frozen=True)
class MaterialRow:
    id: int
    topic_id: int
    type: str
    source_text: str | None
    source_url: str | None
    title: str | None
    summary: str | None
    content_hash: str
    created_at: str


class IndexStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self) -> None:
        self.conn.close()

    def init_schema(self) -> None:
        self.conn.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS series (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                feishu_heading_key TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                series_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                feishu_heading_key TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(series_id, name),
                FOREIGN KEY(series_id) REFERENCES series(id)
            );

            CREATE TABLE IF NOT EXISTS materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                source_text TEXT,
                source_url TEXT,
                title TEXT,
                summary TEXT,
                content_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(topic_id, content_hash),
                FOREIGN KEY(topic_id) REFERENCES topics(id)
            );

            CREATE TABLE IF NOT EXISTS aliases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_type TEXT NOT NULL,
                entity_id INTEGER NOT NULL,
                alias TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(entity_type, alias)
            );

            CREATE TABLE IF NOT EXISTS pending_confirmations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                material_summary TEXT NOT NULL,
                candidate_topics_json TEXT NOT NULL,
                question TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self.conn.commit()

    def upsert_series(self, name: str, feishu_heading_key: str | None = None) -> SeriesRow:
        self.conn.execute(
            """
            INSERT INTO series(name, feishu_heading_key)
            VALUES(?, ?)
            ON CONFLICT(name) DO UPDATE SET
                feishu_heading_key = COALESCE(excluded.feishu_heading_key, series.feishu_heading_key)
            """,
            (name, feishu_heading_key),
        )
        self.conn.commit()
        row = self.conn.execute(
            "SELECT id, name, feishu_heading_key FROM series WHERE name = ?",
            (name,),
        ).fetchone()
        return SeriesRow(int(row["id"]), str(row["name"]), row["feishu_heading_key"])

    def get_series_by_name(self, name: str) -> SeriesRow | None:
        row = self.conn.execute(
            "SELECT id, name, feishu_heading_key FROM series WHERE name = ?",
            (name,),
        ).fetchone()
        if not row:
            return None
        return SeriesRow(int(row["id"]), str(row["name"]), row["feishu_heading_key"])

    def get_series_by_id(self, series_id: int) -> SeriesRow | None:
        row = self.conn.execute(
            "SELECT id, name, feishu_heading_key FROM series WHERE id = ?",
            (series_id,),
        ).fetchone()
        if not row:
            return None
        return SeriesRow(int(row["id"]), str(row["name"]), row["feishu_heading_key"])

    def upsert_topic(
        self,
        *,
        series_id: int,
        name: str,
        feishu_heading_key: str | None = None,
        status: str = "active",
    ) -> TopicRow:
        self.conn.execute(
            """
            INSERT INTO topics(series_id, name, feishu_heading_key, status)
            VALUES(?, ?, ?, ?)
            ON CONFLICT(series_id, name) DO UPDATE SET
                feishu_heading_key = COALESCE(excluded.feishu_heading_key, topics.feishu_heading_key),
                status = excluded.status
            """,
            (series_id, name, feishu_heading_key, status),
        )
        self.conn.commit()
        row = self.conn.execute(
            """
            SELECT id, series_id, name, feishu_heading_key, status
            FROM topics
            WHERE series_id = ? AND name = ?
            """,
            (series_id, name),
        ).fetchone()
        return TopicRow(
            int(row["id"]),
            int(row["series_id"]),
            str(row["name"]),
            row["feishu_heading_key"],
            str(row["status"]),
        )

    def get_topic_by_name(self, *, series_id: int, name: str) -> TopicRow | None:
        row = self.conn.execute(
            """
            SELECT id, series_id, name, feishu_heading_key, status
            FROM topics
            WHERE series_id = ? AND name = ?
            """,
            (series_id, name),
        ).fetchone()
        if not row:
            return None
        return TopicRow(
            int(row["id"]),
            int(row["series_id"]),
            str(row["name"]),
            row["feishu_heading_key"],
            str(row["status"]),
        )

    def get_topic_by_id(self, topic_id: int) -> TopicRow | None:
        row = self.conn.execute(
            """
            SELECT id, series_id, name, feishu_heading_key, status
            FROM topics
            WHERE id = ?
            """,
            (topic_id,),
        ).fetchone()
        if not row:
            return None
        return TopicRow(
            int(row["id"]),
            int(row["series_id"]),
            str(row["name"]),
            row["feishu_heading_key"],
            str(row["status"]),
        )

    def add_material(
        self,
        *,
        topic_id: int,
        material_type: str,
        source_text: str | None,
        source_url: str | None,
        title: str | None,
        summary: str | None,
        content_hash: str,
    ) -> MaterialRow:
        self.conn.execute(
            """
            INSERT INTO materials(topic_id, type, source_text, source_url, title, summary, content_hash)
            VALUES(?, ?, ?, ?, ?, ?, ?)
            """,
            (topic_id, material_type, source_text, source_url, title, summary, content_hash),
        )
        self.conn.commit()
        row = self.conn.execute(
            """
            SELECT id, topic_id, type, source_text, source_url, title, summary, content_hash, created_at
            FROM materials
            WHERE topic_id = ? AND content_hash = ?
            """,
            (topic_id, content_hash),
        ).fetchone()
        return self._material_from_row(row)

    def get_material_by_hash(self, *, topic_id: int, content_hash: str) -> MaterialRow | None:
        row = self.conn.execute(
            """
            SELECT id, topic_id, type, source_text, source_url, title, summary, content_hash, created_at
            FROM materials
            WHERE topic_id = ? AND content_hash = ?
            """,
            (topic_id, content_hash),
        ).fetchone()
        return self._material_from_row(row) if row else None

    def list_materials_for_topic(self, topic_id: int) -> list[MaterialRow]:
        rows = self.conn.execute(
            """
            SELECT id, topic_id, type, source_text, source_url, title, summary, content_hash, created_at
            FROM materials
            WHERE topic_id = ?
            ORDER BY id
            """,
            (topic_id,),
        ).fetchall()
        return [self._material_from_row(row) for row in rows]

    def add_alias(self, *, entity_type: str, entity_id: int, alias: str) -> None:
        self.conn.execute(
            """
            INSERT INTO aliases(entity_type, entity_id, alias)
            VALUES(?, ?, ?)
            """,
            (entity_type, entity_id, alias),
        )
        self.conn.commit()

    def list_aliases(self, *, entity_type: str, entity_id: int) -> list[str]:
        rows = self.conn.execute(
            """
            SELECT alias
            FROM aliases
            WHERE entity_type = ? AND entity_id = ?
            ORDER BY id
            """,
            (entity_type, entity_id),
        ).fetchall()
        return [str(row["alias"]) for row in rows]

    def save_pending_confirmation(self, *, material_summary: str, candidate_topics_json: str, question: str) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO pending_confirmations(material_summary, candidate_topics_json, question)
            VALUES(?, ?, ?)
            """,
            (material_summary, candidate_topics_json, question),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def list_pending_confirmations(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT id, material_summary, candidate_topics_json, question, status, created_at
            FROM pending_confirmations
            ORDER BY id
            """
        ).fetchall()
        return [dict(row) for row in rows]

    def move_topic(self, *, topic_id: int, target_series_id: int) -> None:
        self.conn.execute(
            "UPDATE topics SET series_id = ? WHERE id = ?",
            (target_series_id, topic_id),
        )
        self.conn.commit()

    def list_topics_for_series(self, series_id: int) -> list[TopicRow]:
        rows = self.conn.execute(
            """
            SELECT id, series_id, name, feishu_heading_key, status
            FROM topics
            WHERE series_id = ?
            ORDER BY id
            """,
            (series_id,),
        ).fetchall()
        return [
            TopicRow(
                int(row["id"]),
                int(row["series_id"]),
                str(row["name"]),
                row["feishu_heading_key"],
                str(row["status"]),
            )
            for row in rows
        ]

    @staticmethod
    def _material_from_row(row: sqlite3.Row) -> MaterialRow:
        return MaterialRow(
            int(row["id"]),
            int(row["topic_id"]),
            str(row["type"]),
            row["source_text"],
            row["source_url"],
            row["title"],
            row["summary"],
            str(row["content_hash"]),
            str(row["created_at"]),
        )
