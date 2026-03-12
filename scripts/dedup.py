from __future__ import annotations

import hashlib

from scripts.index_store import IndexStore, MaterialRow


def compute_material_hash(*, source_text: str | None, source_url: str | None) -> str:
    text = (source_text or "").strip()
    url = (source_url or "").strip().lower()
    normalized = f"text={text}|url={url}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def detect_duplicate(
    store: IndexStore,
    *,
    topic_id: int,
    source_text: str | None,
    source_url: str | None,
) -> MaterialRow | None:
    content_hash = compute_material_hash(source_text=source_text, source_url=source_url)
    return store.get_material_by_hash(topic_id=topic_id, content_hash=content_hash)
