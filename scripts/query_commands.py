from __future__ import annotations

from scripts.index_store import IndexStore


def list_topics(store: IndexStore, *, series_id: int) -> list[str]:
    return [row.name for row in store.list_topics_for_series(series_id)]


def list_materials(store: IndexStore, *, topic_id: int) -> list[str]:
    items = []
    for row in store.list_materials_for_topic(topic_id):
        items.append(row.source_url or row.source_text or "")
    return items


def list_recent_materials(store: IndexStore, *, limit: int = 10) -> list[str]:
    rows = store.conn.execute(
        """
        SELECT source_url, source_text
        FROM materials
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [str(row["source_url"] or row["source_text"] or "") for row in rows]


def move_topic(store: IndexStore, *, topic_id: int, target_series_id: int) -> None:
    store.move_topic(topic_id=topic_id, target_series_id=target_series_id)


def list_pending_materials(store: IndexStore) -> list[str]:
    return [item["question"] for item in store.list_pending_confirmations() if item["status"] == "pending"]
