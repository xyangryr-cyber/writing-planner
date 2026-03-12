from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.classify_intent import classify_intent
from scripts.clarify import build_clarification_question
from scripts.decide_new_entity import decide_new_entity
from scripts.extract_entities import extract_entities
from scripts.feishu_outline_store import CurlFeishuDocClient, archive_material, ensure_series_heading, ensure_topic_heading
from scripts.index_store import IndexStore
from scripts.match_series import SeriesRecord, match_series
from scripts.match_topic import TopicRecord, match_topic
from scripts.material_normalize import normalize_material
from scripts.query_commands import list_materials, list_pending_materials, list_recent_materials, list_topics, move_topic


def _series_records(store: IndexStore) -> list[SeriesRecord]:
    rows = store.conn.execute("SELECT id, name FROM series ORDER BY id").fetchall()
    records: list[SeriesRecord] = []
    for row in rows:
        aliases = store.list_aliases(entity_type="series", entity_id=int(row["id"]))
        records.append(SeriesRecord(series_id=str(row["id"]), name=str(row["name"]), aliases=tuple(aliases)))
    return records


def _topic_records(store: IndexStore) -> list[TopicRecord]:
    rows = store.conn.execute(
        """
        SELECT t.id, t.series_id, t.name, COALESCE(MAX(m.id), 0) AS last_used_at
        FROM topics t
        LEFT JOIN materials m ON m.topic_id = t.id
        GROUP BY t.id, t.series_id, t.name
        ORDER BY t.id
        """
    ).fetchall()
    records: list[TopicRecord] = []
    for row in rows:
        aliases = store.list_aliases(entity_type="topic", entity_id=int(row["id"]))
        records.append(
            TopicRecord(
                topic_id=str(row["id"]),
                series_id=str(row["series_id"]),
                name=str(row["name"]),
                aliases=tuple(aliases),
                last_used_at=int(row["last_used_at"]),
            )
        )
    return records


def process_input(*, store: IndexStore, document_id: str, raw_input: str, client: CurlFeishuDocClient | None = None) -> dict:
    intent = classify_intent(raw_input)
    entities = extract_entities(raw_input)

    if intent.intent == "create_series":
        if not entities.series_name:
            return {"ok": False, "reason": "series_name_missing"}
        if not client:
            return {"ok": True, "intent": intent.intent, "series_name": entities.series_name}
        series = ensure_series_heading(store=store, client=client, document_id=document_id, series_name=entities.series_name)
        return {"ok": True, "intent": intent.intent, "series_id": series.id, "series_name": series.name}

    if intent.intent == "create_topic":
        if not entities.topic_name:
            return {"ok": False, "reason": "topic_name_missing"}
        target_series_name = entities.series_name or entities.target_series_name
        if not target_series_name:
            return {"ok": False, "reason": "target_series_missing"}
        matches = match_series(target_series_name, _series_records(store))
        decision = decide_new_entity(
            intent="create_topic",
            explicit_new="新" in raw_input,
            extracted_series_name=target_series_name,
            extracted_topic_name=entities.topic_name,
            best_topic_score=0.0,
            best_series_score=matches[0].score if matches else 0.0,
        )
        if not client:
            return {"ok": True, "intent": intent.intent, "decision": decision.reason}
        series = ensure_series_heading(store=store, client=client, document_id=document_id, series_name=target_series_name)
        topic = ensure_topic_heading(
            store=store,
            client=client,
            document_id=document_id,
            series_id=series.id,
            topic_name=entities.topic_name,
        )
        return {"ok": True, "intent": intent.intent, "topic_id": topic.id, "topic_name": topic.name}

    if intent.intent == "add_material":
        material = normalize_material(raw_input)
        candidate_topic_name = entities.topic_name
        candidate_series_name = entities.series_name or entities.target_series_name
        if candidate_topic_name and client:
            if candidate_series_name:
                series = ensure_series_heading(
                    store=store, client=client, document_id=document_id, series_name=candidate_series_name
                )
                result = archive_material(
                    store=store,
                    client=client,
                    document_id=document_id,
                    series_name=series.name,
                    topic_name=candidate_topic_name,
                    material=material,
                )
                return {"ok": True, "intent": intent.intent, "duplicate": result.duplicate}

            topic_matches = match_topic(candidate_topic_name, _topic_records(store))
            if len(topic_matches) == 1:
                series = store.get_series_by_id(int(topic_matches[0].series_id))
                result = archive_material(
                    store=store,
                    client=client,
                    document_id=document_id,
                    series_name=series.name,
                    topic_name=candidate_topic_name,
                    material=material,
                )
                return {"ok": True, "intent": intent.intent, "duplicate": result.duplicate}

        candidate_topics = [item.name for item in match_topic(candidate_topic_name or "", _topic_records(store))] if candidate_topic_name else []
        question = build_clarification_question(material.summary or raw_input[:50], candidate_topics)
        pending_id = store.save_pending_confirmation(
            material_summary=material.summary or raw_input[:80],
            candidate_topics_json=json.dumps(candidate_topics, ensure_ascii=False),
            question=question.question or "",
        )
        return {"ok": False, "intent": intent.intent, "pending_confirmation_id": pending_id, "question": question.question}

    if intent.intent == "list_topics":
        if not entities.series_name:
            return {"ok": False, "reason": "series_name_missing"}
        series = store.get_series_by_name(entities.series_name)
        if not series:
            return {"ok": True, "topics": []}
        return {"ok": True, "topics": list_topics(store, series_id=series.id)}

    if intent.intent == "list_materials":
        topics = _topic_records(store)
        matches = match_topic(entities.topic_name or "", topics, None)
        if not matches:
            return {"ok": True, "materials": []}
        return {"ok": True, "materials": list_materials(store, topic_id=int(matches[0].topic_id))}

    if intent.intent == "move_topic":
        target_series = store.get_series_by_name(entities.target_series_name or "")
        source_topic = None
        if entities.topic_name and target_series:
            rows = match_topic(entities.topic_name, _topic_records(store))
            source_topic = rows[0] if rows else None
        if not source_topic or not target_series:
            return {"ok": False, "reason": "move_target_missing"}
        move_topic(store, topic_id=int(source_topic.topic_id), target_series_id=target_series.id)
        return {"ok": True, "moved_topic_id": int(source_topic.topic_id), "target_series_id": target_series.id}

    if intent.intent == "confirm_pending_material":
        return {"ok": True, "intent": intent.intent}

    return {"ok": True, "intent": intent.intent, "recent_materials": list_recent_materials(store), "pending": list_pending_materials(store)}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    init_doc = sub.add_parser("init-doc")
    init_doc.add_argument("--db-path", required=True)
    init_doc.add_argument("--doc-title", required=True)
    init_doc.add_argument("--app-id", required=True)
    init_doc.add_argument("--app-secret", required=True)

    process = sub.add_parser("process-input")
    process.add_argument("--db-path", required=True)
    process.add_argument("--document-id", required=True)
    process.add_argument("--input", required=True)
    process.add_argument("--app-id")
    process.add_argument("--app-secret")

    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    if args.command == "init-doc":
        Path(args.db_path).parent.mkdir(parents=True, exist_ok=True)
        store = IndexStore(args.db_path)
        store.init_schema()
        client = CurlFeishuDocClient(app_id=args.app_id, app_secret=args.app_secret)
        doc_id = client.create_document(args.doc_title)
        print(json.dumps({"ok": True, "document_id": doc_id}, ensure_ascii=False))
        store.close()
        return

    if args.command == "process-input":
        Path(args.db_path).parent.mkdir(parents=True, exist_ok=True)
        store = IndexStore(args.db_path)
        store.init_schema()
        client = None
        if args.app_id and args.app_secret:
            client = CurlFeishuDocClient(app_id=args.app_id, app_secret=args.app_secret)
        result = process_input(store=store, document_id=args.document_id, raw_input=args.input, client=client)
        print(json.dumps(result, ensure_ascii=False))
        store.close()


if __name__ == "__main__":
    main()
