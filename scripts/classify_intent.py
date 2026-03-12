from __future__ import annotations

from dataclasses import dataclass
import re

from scripts.classify_input import classify_input
from scripts.extract_entities import extract_entities


@dataclass(frozen=True)
class IntentClassification:
    intent: str
    confidence: float
    reasons: tuple[str, ...]


def classify_intent(text: str) -> IntentClassification:
    normalized = re.sub(r"\s+", " ", (text or "")).strip()
    if not normalized:
        return IntentClassification("unknown", 0.0, ("empty_input",))

    input_result = classify_input(normalized)
    entity_result = extract_entities(normalized)
    reasons: list[str] = []

    if re.search(r"^(选|就选|归到|放到)(这个|第[一二两三四五六七八九十]个)?", normalized) or normalized.startswith(
        "就放到"
    ):
        reasons.append("confirmation_reply")
        return IntentClassification("confirm_pending_material", 0.95, tuple(reasons))

    if entity_result.topic_name and entity_result.target_series_name and any(
        token in normalized for token in ("移到", "放到")
    ):
        reasons.append("move_topic_flow")
        return IntentClassification("move_topic", 0.95, tuple(reasons))

    if any(token in normalized for token in ("查看", "列出")) and "素材" in normalized:
        reasons.append("list_materials_flow")
        return IntentClassification("list_materials", 0.92, tuple(reasons))

    if any(token in normalized for token in ("列出", "有哪些")) and "主题" in normalized:
        reasons.append("list_topics_flow")
        return IntentClassification("list_topics", 0.92, tuple(reasons))

    if ("新建" in normalized and "系列" in normalized) or input_result.primary_type == "series":
        reasons.append("series_creation_flow")
        return IntentClassification("create_series", 0.9, tuple(reasons))

    if entity_result.topic_name and any(token in normalized for token in ("加一个主题", "新增主题", "新主题", "主题")):
        if any(token in normalized for token in ("素材", "这段文字", "这个链接", "原文", "摘录")):
            reasons.append("topic_material_flow")
            return IntentClassification("add_material", 0.9, tuple(reasons))
        reasons.append("topic_creation_flow")
        return IntentClassification("create_topic", 0.88, tuple(reasons))

    if input_result.primary_type == "material":
        reasons.append("material_flow")
        return IntentClassification("add_material", 0.86, tuple(reasons))

    return IntentClassification("unknown", 0.25, ("no_intent_signal",))
