from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClarificationQuestion:
    needs_confirmation: bool
    question: str | None
    candidate_topics: tuple[str, ...]
    action_hint: str


def build_clarification_question(material_summary: str, candidate_topics: list[str]) -> ClarificationQuestion:
    summary = material_summary.strip()[:80]
    if len(candidate_topics) >= 2:
        preview = " / ".join(candidate_topics[:3])
        question = f"这条素材更应该归到哪个主题：{preview}？素材摘要：{summary}"
        return ClarificationQuestion(True, question, tuple(candidate_topics[:3]), "choose_existing_topic")
    if len(candidate_topics) == 1:
        question = f"我目前只匹配到主题 {candidate_topics[0]}，要归到这里吗？素材摘要：{summary}"
        return ClarificationQuestion(True, question, tuple(candidate_topics), "confirm_single_topic")
    question = f"我还不能判断这条素材属于哪个主题。要告诉我目标主题，还是新建主题？素材摘要：{summary}"
    return ClarificationQuestion(True, question, (), "choose_or_create_topic")


@dataclass(frozen=True)
class ClarificationResolution:
    resolved: bool
    resolution_type: str
    topic_name: str | None


def resolve_clarification_reply(reply: str, candidate_topics: list[str]) -> ClarificationResolution:
    normalized = " ".join((reply or "").split()).strip()
    if not normalized:
        return ClarificationResolution(False, "empty_reply", None)

    if normalized.startswith("新建主题"):
        topic_name = normalized.removeprefix("新建主题").strip(" ：:")
        return ClarificationResolution(bool(topic_name), "create_topic", topic_name or None)

    for topic in candidate_topics:
        if topic in normalized:
            return ClarificationResolution(True, "choose_existing_topic", topic)

    return ClarificationResolution(False, "unresolved_reply", None)
