from __future__ import annotations

from dataclasses import dataclass
import re


URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)

SERIES_PATTERNS = (
    re.compile(r"(新(的)?|开一个|创建一个).{0,8}(系列|专栏|栏目)"),
    re.compile(r"(系列|专栏|栏目).{0,12}(叫|名为|名称是)"),
)
TOPIC_PATTERNS = (
    re.compile(r"(加一个|新增|创建).{0,6}(主题|选题|题目)"),
    re.compile(r"(主题|选题|题目).{0,8}(叫|是|为|:|：)"),
    re.compile(r"(这个|该).{0,3}(主题|选题|题目)"),
)
MATERIAL_PATTERNS = (
    re.compile(r"(素材|资料|参考|原文|摘录)"),
    re.compile(r"(这段文字|这段话|这篇文章|这个链接|这条链接)"),
)
COMMAND_PATTERNS = (
    re.compile(r"(帮我|请).{0,8}(列出|查看|整理|查询|移动|移到|放到|调整)"),
    re.compile(r"(有哪些|最近新增|查看|列出|移动|移到|归档)"),
)


@dataclass(frozen=True)
class InputClassification:
    primary_type: str
    detected_types: tuple[str, ...]
    confidence: float
    reasons: tuple[str, ...]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _looks_like_material_body(text: str) -> bool:
    if len(text) < 20:
        return False
    if URL_RE.search(text):
        return True
    if any(token in text for token in ("：", ":")) and len(text) >= 24:
        return True
    return len(text) >= 30


def _match_any(patterns: tuple[re.Pattern[str], ...], text: str) -> bool:
    return any(p.search(text) for p in patterns)


def classify_input(text: str) -> InputClassification:
    normalized = _normalize(text)
    if not normalized:
        return InputClassification(
            primary_type="unknown",
            detected_types=("unknown",),
            confidence=0.0,
            reasons=("empty_input",),
        )

    detected: list[str] = []
    reasons: list[str] = []
    scores = {
        "series": 0.0,
        "topic": 0.0,
        "material": 0.0,
        "command": 0.0,
    }

    if _match_any(SERIES_PATTERNS, normalized):
        detected.append("series")
        reasons.append("series_keyword")
        scores["series"] += 0.9
    if _match_any(TOPIC_PATTERNS, normalized):
        detected.append("topic")
        reasons.append("topic_keyword")
        scores["topic"] += 0.9
    elif any(token in normalized for token in ("主题", "选题", "题目")):
        detected.append("topic")
        reasons.append("topic_token")
        scores["topic"] += 0.5
    if _match_any(MATERIAL_PATTERNS, normalized):
        detected.append("material")
        reasons.append("material_keyword")
        scores["material"] += 0.8
    if URL_RE.search(normalized):
        if "material" not in detected:
            detected.append("material")
        reasons.append("url_detected")
        scores["material"] += 0.7
    if _match_any(COMMAND_PATTERNS, normalized):
        detected.append("command")
        reasons.append("command_keyword")
        scores["command"] += 0.9
    if _looks_like_material_body(normalized):
        if "material" not in detected:
            detected.append("material")
        reasons.append("material_body_shape")
        scores["material"] += 0.4

    if not detected:
        return InputClassification(
            primary_type="unknown",
            detected_types=("unknown",),
            confidence=0.25,
            reasons=("no_strong_signal",),
        )

    if "command" in detected and len(detected) == 1:
        primary = "command"
    elif "material" in detected and any(kind in detected for kind in ("topic", "series")):
        primary = "material"
    else:
        primary = max(scores, key=scores.get)

    return InputClassification(
        primary_type=primary,
        detected_types=tuple(dict.fromkeys(detected)),
        confidence=min(max(scores.get(primary, 0.25), 0.0), 1.0),
        reasons=tuple(dict.fromkeys(reasons)),
    )
