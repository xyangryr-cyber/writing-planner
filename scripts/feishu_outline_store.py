from __future__ import annotations

from dataclasses import dataclass
import json
import subprocess
from typing import Protocol

from scripts.dedup import compute_material_hash, detect_duplicate
from scripts.index_store import IndexStore, MaterialRow, SeriesRow, TopicRow
from scripts.material_normalize import NormalizedMaterial


class FeishuDocClient(Protocol):
    def create_document(self, title: str) -> str: ...
    def append_blocks(self, *, document_id: str, parent_block_id: str, children: list[dict]) -> list[str]: ...


def _run_curl_json(*, method: str, url: str, headers: dict[str, str], body: dict | None = None) -> dict:
    cmd = ["curl", "-sS", "-X", method, url]
    for key, value in headers.items():
        cmd.extend(["-H", f"{key}: {value}"])
    if body is not None:
        cmd.extend(["-H", "Content-Type: application/json", "-d", json.dumps(body, ensure_ascii=False)])
    output = subprocess.check_output(cmd, text=True)
    return json.loads(output)


class CurlFeishuDocClient:
    def __init__(self, *, app_id: str, app_secret: str) -> None:
        self.app_id = app_id
        self.app_secret = app_secret
        self._tenant_token: str | None = None

    def _get_tenant_token(self) -> str:
        if self._tenant_token:
            return self._tenant_token
        data = _run_curl_json(
            method="POST",
            url="https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
            headers={},
            body={"app_id": self.app_id, "app_secret": self.app_secret},
        )
        if int(data.get("code", -1)) != 0:
            raise RuntimeError(f"feishu_token_failed: {data}")
        token = str(data.get("tenant_access_token") or "").strip()
        if not token:
            raise RuntimeError("feishu_token_missing")
        self._tenant_token = token
        return token

    def create_document(self, title: str) -> str:
        token = self._get_tenant_token()
        data = _run_curl_json(
            method="POST",
            url="https://open.feishu.cn/open-apis/docx/v1/documents",
            headers={"Authorization": f"Bearer {token}"},
            body={"title": title},
        )
        if int(data.get("code", -1)) != 0:
            raise RuntimeError(f"feishu_create_document_failed: {data}")
        payload = data.get("data") or {}
        doc = payload.get("document") or {}
        doc_id = str(doc.get("document_id") or payload.get("document_id") or "").strip()
        if not doc_id:
            raise RuntimeError(f"feishu_document_id_missing: {data}")
        return doc_id

    def append_blocks(self, *, document_id: str, parent_block_id: str, children: list[dict]) -> list[str]:
        token = self._get_tenant_token()
        data = _run_curl_json(
            method="POST",
            url=f"https://open.feishu.cn/open-apis/docx/v1/documents/{document_id}/blocks/{parent_block_id}/children",
            headers={"Authorization": f"Bearer {token}"},
            body={"children": children, "index": -1},
        )
        if int(data.get("code", -1)) != 0:
            raise RuntimeError(f"feishu_append_blocks_failed: {data}")
        payload = data.get("data") or {}
        block_ids: list[str] = []
        for child in payload.get("children", []) or []:
            if isinstance(child, dict):
                block_id = str(child.get("block_id") or child.get("blockId") or "").strip()
                if block_id:
                    block_ids.append(block_id)
        return block_ids


@dataclass(frozen=True)
class ArchiveResult:
    series: SeriesRow
    topic: TopicRow
    material: MaterialRow
    duplicate: bool


def _heading1_block(text: str) -> dict:
    return {
        "block_type": 3,
        "heading1": {"elements": [{"text_run": {"content": text[:2000]}}]},
    }


def _heading2_block(text: str) -> dict:
    return {
        "block_type": 4,
        "heading2": {"elements": [{"text_run": {"content": text[:2000]}}]},
    }


def _text_block(text: str) -> dict:
    return {
        "block_type": 2,
        "text": {"elements": [{"text_run": {"content": text[:2000]}}]},
    }


def ensure_series_heading(
    *,
    store: IndexStore,
    client: FeishuDocClient,
    document_id: str,
    series_name: str,
) -> SeriesRow:
    existing = store.get_series_by_name(series_name)
    if existing and existing.feishu_heading_key:
        return existing
    block_ids = client.append_blocks(
        document_id=document_id,
        parent_block_id=document_id,
        children=[_heading1_block(series_name)],
    )
    feishu_heading_key = block_ids[0] if block_ids else f"series:{series_name}"
    return store.upsert_series(series_name, feishu_heading_key=feishu_heading_key)


def ensure_topic_heading(
    *,
    store: IndexStore,
    client: FeishuDocClient,
    document_id: str,
    series_id: int,
    topic_name: str,
) -> TopicRow:
    existing = store.get_topic_by_name(series_id=series_id, name=topic_name)
    if existing and existing.feishu_heading_key:
        return existing
    parent_series = store.get_series_by_id(series_id)
    parent_block_id = parent_series.feishu_heading_key if parent_series and parent_series.feishu_heading_key else document_id
    block_ids = client.append_blocks(
        document_id=document_id,
        parent_block_id=parent_block_id,
        children=[_heading2_block(topic_name)],
    )
    feishu_heading_key = block_ids[0] if block_ids else f"topic:{series_id}:{topic_name}"
    return store.upsert_topic(series_id=series_id, name=topic_name, feishu_heading_key=feishu_heading_key)


def append_material_to_topic(
    *,
    store: IndexStore,
    client: FeishuDocClient,
    document_id: str,
    topic_id: int,
    material: NormalizedMaterial,
) -> MaterialRow:
    topic = store.get_topic_by_id(topic_id)
    if not topic or not topic.feishu_heading_key:
        raise RuntimeError("topic_heading_missing")
    content_hash = compute_material_hash(source_text=material.source_text, source_url=material.source_url)
    duplicate = store.get_material_by_hash(topic_id=topic_id, content_hash=content_hash)
    if duplicate:
        return duplicate

    lines: list[str] = []
    if material.source_url:
        lines.append(f"来源链接：{material.source_url}")
    if material.source_text:
        for chunk in material.source_text.splitlines():
            if chunk.strip():
                lines.append(chunk.strip())
    if not lines:
        lines.append("(空素材)")

    client.append_blocks(
        document_id=document_id,
        parent_block_id=topic.feishu_heading_key,
        children=[_text_block(line) for line in lines],
    )
    return store.add_material(
        topic_id=topic_id,
        material_type=material.material_type,
        source_text=material.source_text,
        source_url=material.source_url,
        title=material.title,
        summary=material.summary,
        content_hash=content_hash,
    )


def archive_material(
    *,
    store: IndexStore,
    client: FeishuDocClient,
    document_id: str,
    series_name: str,
    topic_name: str,
    material: NormalizedMaterial,
) -> ArchiveResult:
    series = ensure_series_heading(store=store, client=client, document_id=document_id, series_name=series_name)
    topic = ensure_topic_heading(
        store=store,
        client=client,
        document_id=document_id,
        series_id=series.id,
        topic_name=topic_name,
    )
    duplicate = detect_duplicate(
        store,
        topic_id=topic.id,
        source_text=material.source_text,
        source_url=material.source_url,
    )
    if duplicate:
        return ArchiveResult(series=series, topic=topic, material=duplicate, duplicate=True)
    material_row = append_material_to_topic(
        store=store,
        client=client,
        document_id=document_id,
        topic_id=topic.id,
        material=material,
    )
    return ArchiveResult(series=series, topic=topic, material=material_row, duplicate=False)
