from __future__ import annotations

import sqlite3

from scripts.index_store import IndexStore


def add_series_alias(store: IndexStore, *, series_id: int, alias: str) -> None:
    _add_alias(store, entity_type="series", entity_id=series_id, alias=alias)


def add_topic_alias(store: IndexStore, *, topic_id: int, alias: str) -> None:
    _add_alias(store, entity_type="topic", entity_id=topic_id, alias=alias)


def list_series_aliases(store: IndexStore, *, series_id: int) -> list[str]:
    return store.list_aliases(entity_type="series", entity_id=series_id)


def list_topic_aliases(store: IndexStore, *, topic_id: int) -> list[str]:
    return store.list_aliases(entity_type="topic", entity_id=topic_id)


def _add_alias(store: IndexStore, *, entity_type: str, entity_id: int, alias: str) -> None:
    try:
        store.add_alias(entity_type=entity_type, entity_id=entity_id, alias=alias)
    except sqlite3.IntegrityError:
        existing = store.conn.execute(
            """
            SELECT entity_id
            FROM aliases
            WHERE entity_type = ? AND alias = ?
            """,
            (entity_type, alias),
        ).fetchone()
        if existing and int(existing["entity_id"]) == entity_id:
            return
        raise
