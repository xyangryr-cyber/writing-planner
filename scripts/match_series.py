from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass(frozen=True)
class SeriesRecord:
    series_id: str
    name: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class MatchCandidate:
    series_id: str
    name: str
    score: float
    matched_by: str


def _normalize(value: str) -> str:
    return "".join((value or "").lower().split())


def match_series(query: str, records: list[SeriesRecord]) -> list[MatchCandidate]:
    normalized_query = _normalize(query)
    if not normalized_query:
        return []

    candidates: list[MatchCandidate] = []
    for record in records:
        normalized_name = _normalize(record.name)
        if normalized_query == normalized_name:
            candidates.append(MatchCandidate(record.series_id, record.name, 1.0, "exact"))
            continue

        alias_hit = next((alias for alias in record.aliases if normalized_query == _normalize(alias)), None)
        if alias_hit:
            candidates.append(MatchCandidate(record.series_id, record.name, 0.97, "alias"))
            continue

        ratio = SequenceMatcher(None, normalized_query, normalized_name).ratio()
        if normalized_query in normalized_name or normalized_name in normalized_query:
            ratio = max(ratio, 0.8)

        for alias in record.aliases:
            alias_ratio = SequenceMatcher(None, normalized_query, _normalize(alias)).ratio()
            ratio = max(ratio, alias_ratio)

        if ratio >= 0.55:
            candidates.append(MatchCandidate(record.series_id, record.name, round(ratio, 2), "fuzzy"))

    return sorted(candidates, key=lambda item: (-item.score, item.name))
