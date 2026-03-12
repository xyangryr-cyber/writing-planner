from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass(frozen=True)
class TopicRecord:
    topic_id: str
    series_id: str
    name: str
    aliases: tuple[str, ...] = ()
    last_used_at: int = 0


@dataclass(frozen=True)
class TopicCandidate:
    topic_id: str
    series_id: str
    name: str
    score: float
    matched_by: str


def _normalize(value: str) -> str:
    return "".join((value or "").lower().split())


def match_topic(query: str, records: list[TopicRecord], series_id: str | None = None) -> list[TopicCandidate]:
    normalized_query = _normalize(query)
    if not normalized_query:
        return []

    filtered = [record for record in records if series_id is None or record.series_id == series_id]
    candidates: list[TopicCandidate] = []
    for record in filtered:
        normalized_name = _normalize(record.name)
        score = 0.0
        matched_by = "fuzzy"
        if normalized_query == normalized_name:
            score = 1.0
            matched_by = "exact"
        else:
            alias_hit = next((alias for alias in record.aliases if normalized_query == _normalize(alias)), None)
            if alias_hit:
                score = 0.97
                matched_by = "alias"
            else:
                score = SequenceMatcher(None, normalized_query, normalized_name).ratio()
                if normalized_query in normalized_name or normalized_name in normalized_query:
                    score = max(score, 0.82)
                for alias in record.aliases:
                    score = max(score, SequenceMatcher(None, normalized_query, _normalize(alias)).ratio())
                if score < 0.55:
                    continue

        if record.last_used_at > 0 and matched_by == "fuzzy":
            score = min(score + 0.05, 0.96)

        candidates.append(
            TopicCandidate(record.topic_id, record.series_id, record.name, round(score, 2), matched_by)
        )

    return sorted(candidates, key=lambda item: (-item.score, -next(r.last_used_at for r in filtered if r.topic_id == item.topic_id), item.name))
