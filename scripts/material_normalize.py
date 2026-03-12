from __future__ import annotations

from dataclasses import dataclass
import re


URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


@dataclass(frozen=True)
class NormalizedMaterial:
    material_type: str
    source_text: str | None
    source_url: str | None
    title: str | None
    summary: str | None


def normalize_material(raw_text: str) -> NormalizedMaterial:
    text = (raw_text or "").strip()
    urls = URL_RE.findall(text)
    source_url = urls[0] if urls else None
    text_without_urls = text
    for url in urls:
        text_without_urls = text_without_urls.replace(url, "").strip()
    text_without_urls = re.sub(r"[ \t]+\n", "\n", text_without_urls).strip()
    summary = text_without_urls[:80] if text_without_urls else None

    if source_url and text_without_urls:
        return NormalizedMaterial(
            material_type="link",
            source_text=text_without_urls,
            source_url=source_url,
            title=None,
            summary=summary,
        )
    if source_url:
        return NormalizedMaterial(
            material_type="link",
            source_text=None,
            source_url=source_url,
            title=None,
            summary=source_url,
        )
    return NormalizedMaterial(
        material_type="text",
        source_text=text_without_urls or None,
        source_url=None,
        title=None,
        summary=summary,
    )
