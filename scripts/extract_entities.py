from __future__ import annotations

from dataclasses import dataclass
import re


URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


@dataclass(frozen=True)
class ExtractedEntities:
    series_name: str | None
    topic_name: str | None
    target_series_name: str | None
    material_text: str | None
    material_urls: tuple[str, ...]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _clean_name(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = re.sub(r"^[\"'“”‘’]+|[\"'“”‘’]+$", "", value.strip())
    cleaned = re.sub(r"[。；，,]+$", "", cleaned).strip()
    cleaned = re.sub(r"[ ]*(下面|移到系列.*|放到系列.*)$", "", cleaned).strip()
    return cleaned or None


def _extract_series_name(text: str) -> str | None:
    patterns = (
        re.compile(r"(?:系列|专栏|栏目)[，,:： ]*(?:叫|名为|名称是)?[ ]*([^\n，。]+)"),
        re.compile(r"在[ ]*([^\n，。]+?)[ ]*下面加一个(?:主题|选题|题目)"),
        re.compile(r"(?:系列|专栏)[ ]+([^\s，。]+)"),
    )
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return _clean_name(match.group(1))
    return None


def _extract_topic_name(text: str) -> str | None:
    patterns = (
        re.compile(r"放到主题[ ]*([^\n：:]+?)[ ]*下面"),
        re.compile(r"把主题[ ]*([^\n：:]+?)[ ]*(?:移到|放到)系列"),
        re.compile(r"(?:主题|选题|题目)[，,:： ]*(?:叫|是|为)?[ ]*([^\n：:]+)"),
    )
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            candidate = _clean_name(match.group(1))
            if candidate:
                return candidate
    return None


def _extract_target_series_name(text: str) -> str | None:
    patterns = (
        re.compile(r"(?:移到|放到)系列[ ]*([^\n，。]+)"),
        re.compile(r"归到系列[ ]*([^\n，。]+)"),
    )
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return _clean_name(match.group(1))
    return None


def _extract_material_text(text: str, urls: tuple[str, ...]) -> str | None:
    without_urls = text
    for url in urls:
        without_urls = without_urls.replace(url, "").strip()
    for splitter in ("：", ":"):
        if splitter in without_urls:
            head, tail = without_urls.split(splitter, 1)
            if any(token in head for token in ("素材", "文字", "原文", "链接", "下面")):
                material = _clean_name(tail)
                if material:
                    return material
    if any(token in without_urls for token in ("素材", "文字", "原文")) and len(without_urls) > 20:
        return _clean_name(without_urls)
    return None


def extract_entities(text: str) -> ExtractedEntities:
    normalized = _normalize(text)
    urls = tuple(URL_RE.findall(normalized))
    return ExtractedEntities(
        series_name=_extract_series_name(normalized),
        topic_name=_extract_topic_name(normalized),
        target_series_name=_extract_target_series_name(normalized),
        material_text=_extract_material_text(normalized, urls),
        material_urls=urls,
    )
