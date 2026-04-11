from __future__ import annotations

import json
import re
from collections import Counter, defaultdict, deque

from sqlalchemy.orm import Session

from app.repositories.kg_repository import KgRepository
from app.schemas.graph import GraphEdge, GraphNode, GraphResponse, GraphSearchItem, GraphSearchResponse
from app.services.settings_service import SettingsService


PROTAGONIST_QUESTION_PATTERN = re.compile(r"(主人公|主角|男主|女主|核心人物|主要人物)")


def _score_text(query: str, text: str) -> float:
    query_terms = {term.lower() for term in re.findall(r"[\u4e00-\u9fff]{1,8}|[A-Za-z0-9_-]+", query) if term.strip()}
    if not query_terms:
        return 0.0
    haystack = text.lower()
    hits = sum(1 for term in query_terms if term in haystack)
    return hits / len(query_terms)


class KgService:
    def __init__(self, db: Session) -> None:
        self.repository = KgRepository(db)
        self.settings_service = SettingsService(db)

    def search(self, query: str, document_id: str | None = None, limit: int | None = None) -> GraphSearchResponse:
        settings = self.settings_service.get()
        resolved_document_id = self._resolve_document_id(document_id=document_id)
        if not resolved_document_id:
            return GraphSearchResponse(document_id=document_id)

        items: list[GraphSearchItem] = []
        for entity in self.repository.list_entities(document_id=resolved_document_id):
            aliases = self._parse_aliases(entity.aliases_json)
            search_text = " ".join(filter(None, [entity.name, entity.description or "", entity.entity_type, *aliases]))
            score = _score_text(query, search_text)
            if query and score <= 0:
                continue
            items.append(
                GraphSearchItem(
                    id=entity.id,
                    name=entity.name,
                    type=entity.entity_type,
                    relation="focus" if entity.is_primary else "related",
                    score=round(score or entity.score, 3),
                    document_id=entity.document_id,
                    is_primary=entity.is_primary,
                    mention_count=entity.mention_count,
                    aliases=aliases,
                )
            )
        items.sort(key=lambda item: (not item.is_primary, -item.score, -item.mention_count, item.name))
        return GraphSearchResponse(
            items=items[: max(limit or settings.graph_node_limit, 1)],
            document_id=resolved_document_id,
        )

    def graph(
        self,
        *,
        document_id: str | None = None,
        focus_entity_id: str | None = None,
        hops: int | None = None,
        limit: int | None = None,
    ) -> GraphResponse:
        settings = self.settings_service.get()
        graph_depth = hops or settings.graph_focus_depth
        node_limit = limit or settings.graph_node_limit
        resolved_document_id = self._resolve_document_id(document_id=document_id, focus_entity_id=focus_entity_id)
        if not resolved_document_id:
            return GraphResponse(graph_depth=graph_depth, node_limit=node_limit)

        entities = self.repository.list_entities(document_id=resolved_document_id)
        if not entities:
            return GraphResponse(document_id=resolved_document_id, graph_depth=graph_depth, node_limit=node_limit)

        entity_map = {entity.id: entity for entity in entities}
        focus_entity = entity_map.get(focus_entity_id) if focus_entity_id else None
        if not focus_entity:
            focus_entity = self._default_focus_entity(entities)

        relations = self.repository.list_relations(document_id=resolved_document_id)
        node_ids = self._select_subgraph_entity_ids(
            focus_entity_id=focus_entity.id if focus_entity else None,
            entity_map=entity_map,
            relations=relations,
            hops=graph_depth,
            limit=node_limit,
        )
        selected_entities = [entity_map[entity_id] for entity_id in node_ids if entity_id in entity_map]
        node_set = {entity.id for entity in selected_entities}
        selected_relations = [
            relation
            for relation in relations
            if relation.source_entity_id in node_set and relation.target_entity_id in node_set
        ]
        selected_relations.sort(key=lambda relation: (relation.source_entity_id != (focus_entity.id if focus_entity else ""), -relation.score))

        focus_label = focus_entity.name if focus_entity else None
        return GraphResponse(
            nodes=[
                self._serialize_node(entity, is_focus=focus_entity is not None and entity.id == focus_entity.id)
                for entity in selected_entities
            ],
            edges=[self._serialize_edge(relation) for relation in selected_relations],
            document_id=resolved_document_id,
            focus_entity_id=focus_entity.id if focus_entity else None,
            focus_entity_label=focus_label,
            graph_depth=graph_depth,
            node_limit=node_limit,
        )

    def graph_for_entity_ids(
        self,
        entity_ids: list[str],
        *,
        document_id: str | None = None,
        focus_entity_id: str | None = None,
        hops: int | None = None,
        limit: int | None = None,
    ) -> GraphResponse:
        entities = self.repository.list_entities(entity_ids=entity_ids)
        if not entities:
            return self.graph(document_id=document_id, focus_entity_id=focus_entity_id, hops=hops, limit=limit)

        resolved_document_id = document_id or self._dominant_document_id(entities)
        resolved_focus_entity_id = focus_entity_id
        if not resolved_focus_entity_id:
            focus_entity = self._default_focus_entity(
                [entity for entity in entities if entity.document_id == resolved_document_id]
            )
            resolved_focus_entity_id = focus_entity.id if focus_entity else None
        return self.graph(
            document_id=resolved_document_id,
            focus_entity_id=resolved_focus_entity_id,
            hops=hops,
            limit=limit,
        )

    def identify_focus_entity(
        self,
        *,
        document_id: str | None,
        question: str,
        answer: str | None = None,
        chunk_ids: list[str] | None = None,
    ):
        resolved_document_id = self._resolve_document_id(document_id=document_id)
        if not resolved_document_id:
            return None

        all_entities = self.repository.list_entities(document_id=resolved_document_id)
        if not all_entities:
            return None

        if PROTAGONIST_QUESTION_PATTERN.search(question):
            return self._default_focus_entity(all_entities)

        explicit_question_match = self._find_explicit_question_entity(
            question=question,
            entities=all_entities,
        )
        if explicit_question_match:
            return explicit_question_match

        candidates = self.repository.list_entities_by_chunk_ids(chunk_ids or [])
        candidates = [entity for entity in candidates if entity.document_id == resolved_document_id]
        if not candidates:
            candidates = all_entities

        deduped = list({entity.id: entity for entity in candidates}.values())

        best_entity = None
        best_score = -1.0
        for entity in deduped:
            aliases = self._entity_aliases(entity)
            question_score = 0.0
            answer_score = 0.0
            for alias in aliases:
                if not alias:
                    continue
                if self._find_substring_position(question, alias) >= 0:
                    question_score += 4.0 + min(len(alias), 12) * 0.15
                if answer and self._find_substring_position(answer, alias) >= 0:
                    answer_score += 1.5 + min(len(alias), 12) * 0.05
            match_score = question_score + answer_score
            if entity.is_primary:
                match_score += 1.5
            match_score += entity.score * 0.05
            if match_score > best_score:
                best_score = match_score
                best_entity = entity

        if best_entity and best_score > 0:
            return best_entity
        return self._default_focus_entity(deduped)

    def _find_explicit_question_entity(self, *, question: str, entities: list[object]):
        normalized_question = str(question or "").strip()
        if not normalized_question or not entities:
            return None

        matches: list[tuple[int, int, bool, float, int, str, object]] = []
        for entity in entities:
            for alias in self._entity_aliases(entity):
                position = self._find_substring_position(normalized_question, alias)
                if position < 0:
                    continue
                matches.append(
                    (
                        position,
                        -len(alias),
                        not entity.is_primary,
                        -entity.score,
                        -entity.mention_count,
                        entity.name,
                        entity,
                    )
                )

        if not matches:
            return None
        matches.sort()
        return matches[0][-1]

    def _resolve_document_id(self, *, document_id: str | None = None, focus_entity_id: str | None = None) -> str | None:
        if focus_entity_id:
            entity = self.repository.get_entity(focus_entity_id)
            if entity:
                return entity.document_id
        if document_id:
            return document_id
        return self.repository.latest_document_id()

    def _dominant_document_id(self, entities: list[object]) -> str | None:
        if not entities:
            return None
        document_counts = Counter(entity.document_id for entity in entities if getattr(entity, "document_id", None))
        if not document_counts:
            return None
        return document_counts.most_common(1)[0][0]

    def _default_focus_entity(self, entities: list[object]):
        if not entities:
            return None
        return sorted(
            entities,
            key=lambda entity: (
                not entity.is_primary,
                -entity.score,
                -entity.mention_count,
                -entity.chunk_count,
                entity.name,
            ),
        )[0]

    def _select_subgraph_entity_ids(
        self,
        *,
        focus_entity_id: str | None,
        entity_map: dict[str, object],
        relations: list[object],
        hops: int,
        limit: int,
    ) -> list[str]:
        if not entity_map:
            return []

        prioritized_entities = sorted(
            entity_map.values(),
            key=lambda entity: (
                not entity.is_primary,
                -entity.score,
                -entity.mention_count,
                -entity.chunk_count,
                entity.name,
            ),
        )
        if not focus_entity_id or focus_entity_id not in entity_map:
            return [entity.id for entity in prioritized_entities[:limit]]

        adjacency: dict[str, list[tuple[str, float]]] = defaultdict(list)
        for relation in relations:
            adjacency[relation.source_entity_id].append((relation.target_entity_id, relation.score))
            adjacency[relation.target_entity_id].append((relation.source_entity_id, relation.score))

        selected_ids: list[str] = [focus_entity_id]
        distances = {focus_entity_id: 0}
        queue = deque([focus_entity_id])
        while queue:
            current = queue.popleft()
            current_distance = distances[current]
            if current_distance >= hops:
                continue
            neighbors = sorted(
                adjacency.get(current, []),
                key=lambda item: (
                    not entity_map.get(item[0]).is_primary if entity_map.get(item[0]) else True,
                    -item[1],
                    -(entity_map.get(item[0]).mention_count if entity_map.get(item[0]) else 0),
                    entity_map.get(item[0]).name if entity_map.get(item[0]) else item[0],
                ),
            )
            for neighbor_id, _ in neighbors:
                if neighbor_id not in entity_map or neighbor_id in distances:
                    continue
                distances[neighbor_id] = current_distance + 1
                queue.append(neighbor_id)

        ordered_by_distance = sorted(
            distances.items(),
            key=lambda item: (
                item[1],
                not entity_map[item[0]].is_primary,
                -entity_map[item[0]].score,
                -entity_map[item[0]].mention_count,
                entity_map[item[0]].name,
            ),
        )
        selected_ids = [entity_id for entity_id, _ in ordered_by_distance[:limit]]
        if len(selected_ids) < limit:
            for entity in prioritized_entities:
                if entity.id in selected_ids:
                    continue
                selected_ids.append(entity.id)
                if len(selected_ids) >= limit:
                    break
        return selected_ids

    def _serialize_node(self, entity, *, is_focus: bool) -> GraphNode:
        return GraphNode(
            id=entity.id,
            label=entity.name,
            type=entity.entity_type.lower(),
            document_id=entity.document_id,
            description=entity.description,
            aliases=self._parse_aliases(entity.aliases_json),
            mention_count=entity.mention_count,
            chunk_count=entity.chunk_count,
            chapter_coverage=round(entity.chapter_coverage, 3),
            score=round(entity.score, 3),
            is_primary=entity.is_primary,
            is_focus=is_focus,
        )

    def _serialize_edge(self, relation) -> GraphEdge:
        return GraphEdge(
            source=relation.source_entity_id,
            target=relation.target_entity_id,
            label=relation.relation_type,
            score=round(relation.score, 3),
            description=relation.description,
            evidence=relation.evidence_text,
            evidence_count=relation.evidence_count,
        )

    def _entity_aliases(self, entity) -> list[str]:
        aliases = [entity.name, *self._parse_aliases(entity.aliases_json)]
        deduped: list[str] = []
        seen: set[str] = set()
        for alias in aliases:
            normalized = str(alias or "").strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(normalized)
        return deduped

    def _find_substring_position(self, text: str | None, target: str | None) -> int:
        haystack = str(text or "").casefold()
        needle = str(target or "").strip().casefold()
        if not haystack or not needle:
            return -1
        return haystack.find(needle)

    def _parse_aliases(self, aliases_json: str | None) -> list[str]:
        if not aliases_json:
            return []
        try:
            parsed = json.loads(aliases_json)
        except json.JSONDecodeError:
            return []
        return [str(item).strip() for item in parsed if str(item).strip()] if isinstance(parsed, list) else []
