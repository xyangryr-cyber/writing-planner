from __future__ import annotations


def score_confidence(
    *,
    explicit_hits: int,
    ambiguous: bool = False,
    has_url: bool = False,
    conflicting_signals: int = 0,
) -> float:
    score = 0.2
    score += min(explicit_hits, 3) * 0.22
    if has_url:
        score += 0.14
    if ambiguous:
        score -= 0.18
    score -= min(conflicting_signals, 3) * 0.12
    return round(min(max(score, 0.0), 1.0), 2)
