from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NewEntityDecision:
    should_create: bool
    entity_type: str | None
    reason: str
    target_series_name: str | None = None


def decide_new_entity(
    *,
    intent: str,
    explicit_new: bool,
    extracted_series_name: str | None = None,
    extracted_topic_name: str | None = None,
    best_series_score: float = 0.0,
    best_topic_score: float = 0.0,
    target_series_name: str | None = None,
) -> NewEntityDecision:
    if intent == "create_series":
        if explicit_new or best_series_score < 0.75:
            return NewEntityDecision(True, "series", "series_creation_requested", None)
        return NewEntityDecision(False, None, "similar_series_exists", None)

    if intent == "create_topic":
        if not target_series_name and extracted_series_name:
            target_series_name = extracted_series_name
        if explicit_new or best_topic_score < 0.75:
            return NewEntityDecision(True, "topic", "topic_creation_requested", target_series_name)
        return NewEntityDecision(False, None, "similar_topic_exists", target_series_name)

    return NewEntityDecision(False, None, "intent_not_creation", target_series_name)
