from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from uuid import uuid4

from app.schemas.fake_model_api import (
    ChatChoice,
    ChatChoiceMessage,
    ChatCompletionsRequest,
    ChatCompletionsResponse,
    EmbeddingItem,
    EmbeddingsRequest,
    EmbeddingsResponse,
    ModelCard,
    ModelListResponse,
    RerankDocument,
    RerankRequest,
    RerankResponse,
    RerankResult,
)


TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,8}|[A-Za-z][A-Za-z0-9_-]{2,}")
CONTEXT_HEADER_PATTERN = re.compile(r"^\[\d+\] Document:\s*(.+)$")
PAGE_HEADER_PATTERN = re.compile(r"^\[\d+\] Page:\s*")
SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[。！？!?；;])\s+|\n+")
SUMMARY_QUESTION_PATTERN = re.compile(
    r"(主要讲什么|讲了什么|总结|概述|摘要|介绍一下|内容是什么|说了什么|what is .* about|summarize|summary)",
    re.IGNORECASE,
)
GENERIC_FAKE_TERMS = {"question", "retrieved", "context", "document", "page", "chunk", "score", "answer", "using"}
GENERIC_SUMMARY_TOKENS = {"内容", "文档", "主要", "相关", "问题", "当前", "根据", "检索"}


class FakeModelApiService:
    def list_models(self) -> ModelListResponse:
        return ModelListResponse(
            data=[
                ModelCard(id="fake-llm-v1"),
                ModelCard(id="fake-embedding-v1"),
                ModelCard(id="fake-rerank-v1"),
                ModelCard(id="BAAI/bge-m3"),
                ModelCard(id="Qwen/Qwen3-Reranker-8B"),
            ]
        )

    def embeddings(self, payload: EmbeddingsRequest) -> EmbeddingsResponse:
        texts = [payload.input] if isinstance(payload.input, str) else payload.input
        items = [EmbeddingItem(index=index, embedding=self._embed(text)) for index, text in enumerate(texts)]
        token_count = sum(len(self._tokenize(text)) for text in texts)
        return EmbeddingsResponse(
            data=items,
            model=payload.model,
            usage={"prompt_tokens": token_count, "total_tokens": token_count},
        )

    def rerank(self, payload: RerankRequest) -> RerankResponse:
        normalized_documents = [
            document if isinstance(document, RerankDocument) else RerankDocument(text=document)
            for document in payload.documents
        ]
        scored = [
            RerankResult(
                index=index,
                relevance_score=round(self._score(payload.query, document.text), 6),
                document=document,
            )
            for index, document in enumerate(normalized_documents)
        ]
        scored.sort(key=lambda item: item.relevance_score, reverse=True)
        top_n = payload.top_n or len(scored)
        return RerankResponse(
            id=f"rerank-{uuid4().hex[:12]}",
            model=payload.model,
            results=scored[:top_n],
        )

    def chat_completions(self, payload: ChatCompletionsRequest) -> ChatCompletionsResponse:
        user_messages = [
            self._stringify_content(message.content)
            for message in payload.messages
            if message.role == "user"
        ]
        latest_question = user_messages[-1] if user_messages else "Please describe the request."
        rag_prompt = self._parse_rag_prompt(latest_question)
        if rag_prompt:
            answer = self._answer_rag_prompt(rag_prompt["question"], rag_prompt["contexts"])
        else:
            answer = "\n".join(
                [
                    "Fake model response",
                    f"model: {payload.model}",
                    f"last_user_message: {latest_question}",
                    "This endpoint is a local stub for frontend and backend integration.",
                ]
            )
        prompt_tokens = len(self._tokenize(latest_question))
        completion_tokens = len(self._tokenize(answer))
        return ChatCompletionsResponse(
            id=f"chatcmpl-{uuid4().hex[:12]}",
            model=payload.model,
            choices=[ChatChoice(message=ChatChoiceMessage(content=answer))],
            usage={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        )

    def _embed(self, text: str, dimensions: int = 16) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        for index in range(dimensions):
            offset = (index * 2) % len(digest)
            raw = int.from_bytes(digest[offset : offset + 2], "big", signed=False)
            normalized = (raw / 65535.0) * 2 - 1
            values.append(round(normalized, 6))
        return values

    def _score(self, query: str, document: str) -> float:
        query_terms = {token.lower() for token in self._tokenize(query)}
        document_terms = {token.lower() for token in self._tokenize(document)}
        if not query_terms:
            return 0.0
        overlap = len(query_terms & document_terms) / len(query_terms)
        dense_bonus = self._cosine_similarity(self._embed(query), self._embed(document))
        return (overlap * 0.8) + (dense_bonus * 0.2)

    def _cosine_similarity(self, left: list[float], right: list[float]) -> float:
        numerator = sum(a * b for a, b in zip(left, right))
        left_norm = math.sqrt(sum(a * a for a in left))
        right_norm = math.sqrt(sum(b * b for b in right))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return max(0.0, numerator / (left_norm * right_norm))

    def _tokenize(self, text: str) -> list[str]:
        return TOKEN_PATTERN.findall(text or "")

    def _stringify_content(self, content: object) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return " ".join(str(item) for item in content)
        return str(content)

    def _parse_rag_prompt(self, prompt: str) -> dict[str, object] | None:
        if "Question:" not in prompt or "Retrieved context:" not in prompt:
            return None

        before_context, _, after_context = prompt.partition("Retrieved context:")
        question = before_context.replace("Question:", "", 1).strip()
        if not question or not after_context.strip():
            return None

        contexts: list[str] = []
        current_lines: list[str] = []

        for raw_line in after_context.splitlines():
            line = raw_line.strip()
            if not line:
                if current_lines:
                    contexts.append(" ".join(current_lines).strip())
                    current_lines = []
                continue
            if line == "Instructions:":
                break
            if CONTEXT_HEADER_PATTERN.match(line):
                if current_lines:
                    contexts.append(" ".join(current_lines).strip())
                    current_lines = []
                continue
            if PAGE_HEADER_PATTERN.match(line):
                continue
            if line.startswith(("1. ", "2. ", "3. ")):
                break
            current_lines.append(line)

        if current_lines:
            contexts.append(" ".join(current_lines).strip())

        cleaned_contexts = [item for item in contexts if item]
        if not cleaned_contexts:
            return None
        return {"question": question, "contexts": cleaned_contexts}

    def _answer_rag_prompt(self, question: str, contexts: list[str]) -> str:
        sentences = self._collect_sentences(contexts)
        if not sentences:
            return "根据当前检索到的内容，暂时没有足够的信息生成回答。"

        if SUMMARY_QUESTION_PATTERN.search(question):
            return self._summarize_contexts(contexts, sentences)

        ranked_sentences = sorted(
            ((self._sentence_score(question, sentence), sentence) for sentence in sentences),
            key=lambda item: item[0],
            reverse=True,
        )
        top_sentences = [sentence for score, sentence in ranked_sentences if score > 0][:3]
        if not top_sentences:
            return self._summarize_contexts(contexts, sentences)

        merged = self._merge_sentences(top_sentences)
        return f"根据检索到的内容，{merged}"

    def _collect_sentences(self, contexts: list[str]) -> list[str]:
        sentences: list[str] = []
        for context in contexts:
            for raw_sentence in SENTENCE_SPLIT_PATTERN.split(context):
                sentence = raw_sentence.strip()
                if len(sentence) < 8:
                    continue
                if sentence not in sentences:
                    sentences.append(sentence)
        return sentences

    def _sentence_score(self, question: str, sentence: str) -> float:
        question_terms = {token.lower() for token in self._tokenize(question)}
        sentence_terms = {token.lower() for token in self._tokenize(sentence)}
        overlap_score = 0.0
        if question_terms:
            overlap_score = len(question_terms & sentence_terms) / len(question_terms)
        dense_score = self._cosine_similarity(self._embed(question), self._embed(sentence))
        return (overlap_score * 0.75) + (dense_score * 0.25)

    def _summarize_contexts(self, contexts: list[str], sentences: list[str]) -> str:
        keyword_text = self._top_keywords(contexts)
        highlight_sentences = self._merge_sentences(sentences[:2])
        if keyword_text:
            return f"根据检索到的内容，文档主要围绕{keyword_text}展开。{highlight_sentences}"
        return f"根据检索到的内容，{highlight_sentences}"

    def _top_keywords(self, contexts: list[str]) -> str:
        counts: Counter[str] = Counter()
        for context in contexts:
            for token in self._tokenize(context):
                normalized = token.lower()
                if normalized in GENERIC_FAKE_TERMS or token in GENERIC_SUMMARY_TOKENS:
                    continue
                counts[token] += 1
        terms = [token for token, _ in counts.most_common(4)]
        if not terms:
            return ""
        if len(terms) == 1:
            return terms[0]
        if len(terms) == 2:
            return f"{terms[0]}和{terms[1]}"
        return "、".join(terms[:-1]) + f"以及{terms[-1]}"

    def _merge_sentences(self, sentences: list[str]) -> str:
        merged: list[str] = []
        for sentence in sentences:
            cleaned = sentence.strip()
            if not cleaned:
                continue
            if cleaned not in merged:
                merged.append(cleaned.rstrip())
        answer = " ".join(merged[:2]).strip()
        if answer and answer[-1] not in "。！？!?":
            answer += "。"
        return answer or "暂时无法从检索内容中整理出稳定结论。"
