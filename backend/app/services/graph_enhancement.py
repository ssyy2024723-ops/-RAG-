from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.schemas.graph import GraphEdge, GraphResponse

logger = logging.getLogger(__name__)

RUNTIME_GRAPH_RELATION_CANDIDATE_LIMIT = 12

GRAPH_RELATION_DISPLAY_LABELS = {
    "related": "关联",
    "relation": "关系",
    "relationship": "关系",
    "connected": "连接",
    "connected_to": "连接",
    "associated_with": "相关",
    "match": "匹配",
    "focus": "焦点",
    "located_in": "位于",
    "location_of": "位置",
    "part_of": "属于",
    "belongs_to": "属于",
    "contains": "包含",
    "member_of": "成员",
    "works_for": "任职于",
    "friend_of": "朋友",
    "friendship": "朋友",
    "friend": "朋友",
    "family": "家人",
    "parent_of": "父母",
    "child_of": "子女",
    "spouse": "爱人/伴侣",
    "spouse_of": "爱人/伴侣",
    "partner": "爱人/伴侣",
    "partner_of": "爱人/伴侣",
    "romantic_partner": "爱人/伴侣",
    "lover": "爱人/伴侣",
    "husband": "爱人/伴侣",
    "wife": "爱人/伴侣",
    "boyfriend": "爱人/伴侣",
    "girlfriend": "爱人/伴侣",
    "colleague_of": "同事/同学",
    "colleague": "同事/同学",
    "classmate": "同事/同学",
    "conflict_with": "冲突",
    "conflict": "冲突",
    "accusation": "指责",
    "acceptance": "接纳",
    "admiration": "仰慕",
    "affection": "感情",
    "care": "照料",
    "closeness": "亲近",
    "concern": "关心",
    "communication": "交流",
    "assistance": "帮助",
    "advice": "劝导",
    "business": "生意往来",
    "association": "关联",
    "author": "作者",
    "authorship": "作者",
    "hosting": "发布/托管",
    "employer_employee": "雇佣",
    "employer_employee_relation": "雇佣",
    "family_integration": "家人接纳",
    "initial_contact": "初识",
    "character": "角色",
    "literary_context": "作品背景",
    "adaptation": "改编",
    "mentions": "提及",
    "appears_in": "出现于",
    "happens_at": "发生于",
}
GENERIC_GRAPH_RELATION_KEYS = {
    "related",
    "relation",
    "relationship",
    "connected",
    "connected_to",
    "associated_with",
    "admiration",
    "affection",
    "care",
    "closeness",
    "concern",
    "communication",
    "assistance",
    "advice",
    "business",
    "association",
}
GRAPH_RELATION_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("父女", (r"\bfather and daughter\b", "父女")),
    ("父子", (r"\bfather and son\b", "父子")),
    ("母女", (r"\bmother and daughter\b", "母女")),
    ("母子", (r"\bmother and son\b", "母子")),
    ("兄弟姐妹", (r"\bsiblings\b", "兄弟", "姐妹", "姐弟", "兄妹")),
    ("爱人/伴侣", (
        r"\bromantic\b",
        r"\blove\b",
        r"\blover\b",
        r"\bpartner\b",
        r"\bspouse\b",
        r"\bhusband\b",
        r"\bwife\b",
        r"\bboyfriend\b",
        r"\bgirlfriend\b",
        r"\bcommitted romantic relationship\b",
        r"\bliving together\b",
        r"\bsame-sex\b",
        "爱人",
        "恋人",
        "情侣",
        "伴侣",
        "配偶",
        "丈夫",
        "妻子",
        "老公",
        "老婆",
        "相爱",
        "恋爱",
        "同性恋",
        "共同生活",
        "同居",
        "一起生活",
    )),
    ("师生", (r"\bteacher\b", r"\bstudent\b", "老师", "学生", "师生")),
    ("雇佣", (r"\bemployer\b", r"\bemployee\b", "老板", "店员", "伙计", "雇员", "雇佣", "员工")),
    ("同事/同学", (r"\bclassmate\b", r"\bcolleague\b", r"\bcoworker\b", r"\bco-worker\b", "同学", "同事", "同桌", "室友")),
    ("朋友", (r"\bfriend\w*\b", "朋友", "友谊", "好友")),
    ("家人", (r"\bfamily\b", r"\bparent and child\b", "家人", "父亲", "母亲", "儿子", "女儿", "哥哥", "姐姐", "弟弟", "妹妹")),
    ("冲突", (r"\bconflict\b", r"\baccus\w*\b", r"\bblackmail\b", r"\bextortion\b", r"\bthreat\w*\b", r"\brival\w*\b", r"\btension\b", "冲突", "争执", "争吵", "威胁", "勒索", "对立", "敌对", "矛盾")),
    ("照料", (r"\bcare\b", r"\bcaregiving\b", r"\bcaretaking\b", "照料", "照顾", "照看", "照护")),
    ("帮助", (r"\bassistance\b", r"\bhelp\w*\b", r"\bsupport\w*\b", "帮助", "支持", "援助")),
    ("劝导", (r"\badvice\b", r"\bencourage\w*\b", "劝导", "建议", "鼓励")),
    ("作者", (r"\bauthor\b", "作者")),
    ("发布/托管", (r"\bhost\w*\b", r"\bpublish\w*\b", "发布", "托管")),
    ("位于", (r"\blocated in\b", r"\blocation\b", "位于")),
)


def enhance_runtime_graph(
    *,
    graph: GraphResponse,
    question: str,
    answer: str,
    model_name: str,
    llm_service: Any,
    llm_api_base: str | None = None,
    llm_api_key: str | None = None,
    focus_entity_label: str | None,
) -> GraphResponse:
    if not graph.edges:
        return graph

    node_labels = {node.id: node.label for node in graph.nodes}
    node_types = {node.id: (node.type or "").strip().lower() for node in graph.nodes}
    enhanced_edges: list[GraphEdge] = []
    llm_candidates: list[dict[str, object]] = []

    for index, edge in enumerate(graph.edges):
        source_label = node_labels.get(edge.source, edge.source)
        target_label = node_labels.get(edge.target, edge.target)
        source_type = node_types.get(edge.source, "")
        target_type = node_types.get(edge.target, "")
        display_label, confidence, display_source = _heuristic_relation_label(
            edge=edge,
            source_label=source_label,
            target_label=target_label,
            source_type=source_type,
            target_type=target_type,
        )
        enhanced_edge = edge.model_copy(
            update={
                "display_label": display_label,
                "display_confidence": confidence,
                "display_source": display_source,
            }
        )
        enhanced_edges.append(enhanced_edge)
        if _should_request_relation_enhancement(edge=edge, display_label=display_label, confidence=confidence):
            llm_candidates.append(
                {
                    "edge_index": index,
                    "source": source_label,
                    "source_type": source_type,
                    "target": target_label,
                    "target_type": target_type,
                    "label": edge.label,
                    "display_label": display_label,
                    "description": edge.description or "",
                    "evidence": edge.evidence or "",
                    "score": edge.score,
                }
            )

    if llm_candidates:
        llm_results = _llm_relation_enhancements(
            question=question,
            focus_entity_label=focus_entity_label,
            model_name=model_name,
            llm_service=llm_service,
            llm_api_base=llm_api_base,
            llm_api_key=llm_api_key,
            candidates=llm_candidates[:RUNTIME_GRAPH_RELATION_CANDIDATE_LIMIT],
        )
        for result in llm_results:
            edge_index = result.get("edge_index")
            display_label = str(result.get("display_label") or "").strip()
            confidence = _normalize_confidence(result.get("confidence"))
            if not isinstance(edge_index, int) or edge_index < 0 or edge_index >= len(enhanced_edges):
                continue
            if not display_label:
                continue
            current_edge = enhanced_edges[edge_index]
            current_confidence = _normalize_confidence(current_edge.display_confidence)
            if current_edge.display_source != "heuristic" and confidence + 0.05 < current_confidence:
                continue
            if current_edge.display_source == "heuristic" and confidence < 0.55:
                continue
            enhanced_edges[edge_index] = current_edge.model_copy(
                update={
                    "display_label": display_label[:16],
                    "display_confidence": confidence,
                    "display_source": "llm",
                }
            )

    return graph.model_copy(update={"edges": enhanced_edges})


def _heuristic_relation_label(
    *,
    edge: GraphEdge,
    source_label: str,
    target_label: str,
    source_type: str,
    target_type: str,
) -> tuple[str | None, float, str | None]:
    normalized = _normalize_relation_key(edge.label)
    mapped = GRAPH_RELATION_DISPLAY_LABELS.get(normalized)
    if mapped:
        confidence = 0.76 if normalized in GENERIC_GRAPH_RELATION_KEYS else 0.84
        return mapped, confidence, "heuristic"

    combined_text = "\n".join(
        filter(
            None,
            [
                str(edge.label or "").strip(),
                str(edge.description or "").strip(),
                str(edge.evidence or "").strip(),
                source_label,
                target_label,
            ],
        )
    ).lower()

    for display_label, patterns in GRAPH_RELATION_RULES:
        if _matches_relation_patterns(combined_text, patterns):
            confidence = 0.74
            if display_label in {"父女", "父子", "母女", "母子", "兄弟姐妹", "爱人/伴侣", "师生", "雇佣"}:
                confidence = 0.82
            if source_type != "person" or target_type != "person":
                confidence = min(confidence, 0.68)
            return display_label, confidence, "heuristic"

    raw_label = str(edge.label or "").strip()
    if raw_label and re.search(r"[\u4e00-\u9fff]", raw_label):
        return raw_label[:16], 0.72, "heuristic"
    return None, 0.0, None


def _should_request_relation_enhancement(
    *,
    edge: GraphEdge,
    display_label: str | None,
    confidence: float,
) -> bool:
    if confidence >= 0.9:
        return False
    normalized = _normalize_relation_key(edge.label)
    if normalized in GENERIC_GRAPH_RELATION_KEYS:
        return True
    if not display_label:
        return True
    return bool(edge.description or edge.evidence)


def _llm_relation_enhancements(
    *,
    question: str,
    focus_entity_label: str | None,
    model_name: str,
    llm_service: Any,
    llm_api_base: str | None,
    llm_api_key: str | None,
    candidates: list[dict[str, object]],
) -> list[dict[str, object]]:
    if not candidates:
        return []

    lines = [
        "User question (focus hint only):",
        question.strip(),
        "",
        f"Focus entity: {(focus_entity_label or '').strip() or 'unknown'}",
        "",
        "Edges:",
    ]
    for item in candidates:
        lines.extend(
            [
                f"[{item['edge_index']}] {item['source']} -> {item['target']}",
                f"[{item['edge_index']}] node_types: {item['source_type'] or '-'} -> {item['target_type'] or '-'}",
                f"[{item['edge_index']}] current_label: {item['label']}",
                f"[{item['edge_index']}] current_display: {item['display_label'] or '-'}",
                f"[{item['edge_index']}] description: {_truncate(str(item['description'] or ''), 280)}",
                f"[{item['edge_index']}] evidence: {_truncate(str(item['evidence'] or ''), 180)}",
                "",
            ]
        )
    lines.extend(
        [
            "Return strict JSON only in this format:",
            '{"relations":[{"edge_index":0,"display_label":"爱人/伴侣","confidence":0.93}]}',
            "Rules:",
            "1. display_label must be a short Chinese relation label, ideally 2-8 characters.",
            "2. Prefer concrete relations such as 爱人/伴侣, 单恋/好感, 父女, 母子, 兄弟姐妹, 师生, 同事/同学, 雇佣, 家人接纳, 朋友, 冲突, 指责, 照料, 角色, 作者, 地点关联, 生意往来.",
            "3. Judge each edge independently using its own label, description, evidence, and node names.",
            "4. If one endpoint is not a person, avoid kinship or romantic labels unless the edge evidence makes that unmistakable.",
            "5. Do not reuse one relation across unrelated edges just because the overall answer mentions it.",
            "6. If uncertain, keep the label broad but still in Chinese.",
            "7. Do not explain your reasoning.",
        ]
    )
    messages = [
        {
            "role": "system",
            "content": (
                "You improve knowledge graph relation labels for UI display. "
                "Always return strict JSON and never include markdown."
            ),
        },
        {
            "role": "user",
            "content": "\n".join(lines),
        },
    ]
    try:
        raw = llm_service.complete(
            messages=messages,
            model_name=model_name,
            temperature=0.0,
            max_tokens=700,
            api_base=llm_api_base,
            api_key=llm_api_key,
        )
    except Exception as exc:
        logger.warning("Runtime graph relation enhancement request failed: %s", exc)
        return []

    payload = _parse_json_payload(raw)
    relations = payload.get("relations") if isinstance(payload, dict) else None
    if not isinstance(relations, list):
        return []
    normalized: list[dict[str, object]] = []
    for item in relations:
        if not isinstance(item, dict):
            continue
        edge_index = item.get("edge_index")
        try:
            edge_index = int(edge_index)
        except (TypeError, ValueError):
            continue
        display_label = str(item.get("display_label") or "").strip()
        if not display_label:
            continue
        normalized.append(
            {
                "edge_index": edge_index,
                "display_label": display_label[:16],
                "confidence": _normalize_confidence(item.get("confidence")),
            }
        )
    return normalized


def _parse_json_payload(value: str) -> dict[str, object] | list[object] | None:
    text = str(value or "").strip()
    if not text:
        return None
    candidates = [text]
    fenced_match = re.search(r"```(?:json)?\s*(.+?)\s*```", text, re.IGNORECASE | re.DOTALL)
    if fenced_match:
        candidates.insert(0, fenced_match.group(1).strip())
    object_match = re.search(r"(\{.*\})", text, re.DOTALL)
    if object_match:
        candidates.append(object_match.group(1).strip())
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, (dict, list)):
            return parsed
    return None


def _normalize_relation_key(value: str | None) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "_", str(value or "").strip().lower()).strip("_")


def _matches_relation_patterns(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def _normalize_confidence(value: object) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(numeric, 1.0))


def _truncate(value: str, limit: int) -> str:
    clean = " ".join(value.split())
    return clean if len(clean) <= limit else f"{clean[:limit].rstrip()}..."
