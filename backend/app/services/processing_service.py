from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.errors import ServiceError
from app.models.document import Document, DocumentChunk
from app.models.job import ProcessingJob
from app.models.kg import KgEntity, KgRelation
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import (
    DocumentProcessResponse,
    ProcessingJobSummary,
    normalize_job_progress_percent,
    resolve_job_progress_message,
)
from app.schemas.settings import RuntimeSettingsSnapshot, redact_sensitive_settings
from app.services.embedding_service import EmbeddingService, merge_embedding_into_metadata
from app.services.lightrag_service import LightRagProgressUpdate, LightRagService
from app.services.parser_service import ParsedPage, ParserService
from app.services.settings_service import SettingsService


TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,8}|[A-Za-z][A-Za-z0-9_-]{2,}")
STOPWORDS = {"backend", "frontend", "document", "documents", "knowledge", "graph"}
SUPPORTED_INDEXING_TYPES = {"rag", "lightrag"}
COMMON_SURNAMES = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦许何吕张孔曹严华金魏陶姜谢邹喻柏窦章云苏潘葛范彭郎鲁韦马苗凤花方俞任袁柳鲍史唐费廉岑薛雷贺倪汤滕殷罗毕郝安常乐于傅皮卞齐康伍余元卜顾孟平黄和穆萧尹姚邵湛汪祁毛禹狄米贝明臧计成戴宋庞熊舒屈项祝董梁杜阮蓝闵席季麻强贾路娄危江童颜郭梅盛林刁钟徐邱骆高夏蔡田樊胡凌霍虞万支柯管卢莫经房裘缪干解应宗丁宣贲邓郁单杭洪包诸左石崔吉龚程邢裴陆荣翁荀羊甄曲家封储靳焦牧山"
COMPOUND_SURNAMES = ("欧阳", "司马", "诸葛", "上官", "夏侯", "东方", "尉迟", "端木", "公孙", "慕容")
GRAPH_SEGMENT_SPLIT_PATTERN = re.compile(r"[。！？!?；;\n]+")
PERSON_TITLE_PREFIXES = ("老", "小", "阿")
PERSON_TITLE_SUFFIXES = (
    "老师",
    "主任",
    "医生",
    "经理",
    "先生",
    "女士",
    "太太",
    "夫人",
    "同学",
    "师傅",
    "老板",
    "队长",
    "叔叔",
    "阿姨",
    "叔",
    "姨",
    "姐",
    "哥",
    "爷",
    "奶",
    "伯",
)
PERSON_TOKEN_PATTERN_TEXT = (
    r"(?:老|小|阿)[\u4e00-\u9fff]{1,2}"
    r"|[\u4e00-\u9fff]{1,2}(?:老师|主任|医生|经理|先生|女士|太太|夫人|同学|师傅|老板|队长|叔叔|阿姨|叔|姨|姐|哥|爷|奶|伯)"
    rf"|(?:{'|'.join(COMPOUND_SURNAMES)}|[{COMMON_SURNAMES}])[\u4e00-\u9fff]{{1,2}}"
)
PERSON_CANDIDATE_PATTERN = re.compile(PERSON_TOKEN_PATTERN_TEXT)
PERSON_CONTEXTUAL_PATTERNS = (
    re.compile(
        rf"(?P<name>{PERSON_TOKEN_PATTERN_TEXT})"
        r"(?=(?:看着|望着|告诉|说|问|答|道|喊|叫|跟|和|对|向|在|去|来|找|到|发生|质问|一起|陪着|又|也|还|便|就|正))"
    ),
    re.compile(
        rf"(?:对|向|跟|和|与|找|告诉|看着|望着|陪着)(?P<name>{PERSON_TOKEN_PATTERN_TEXT})"
    ),
    re.compile(
        rf"(?P<name>{PERSON_TOKEN_PATTERN_TEXT})(?=[，,、。！？!?；;：“”\"'\s]|$)"
    ),
)
PERSON_CONTEXT_KEYWORDS = (
    "说",
    "问",
    "答",
    "道",
    "喊",
    "叫",
    "看着",
    "望着",
    "告诉",
    "觉得",
    "心想",
    "看见",
    "听见",
    "遇到",
    "陪着",
    "跟",
    "和",
    "对",
    "向",
    "在",
    "去",
    "来",
    "找",
    "到",
)
PERSON_LEFT_CONTEXT_HINTS = ("对", "向", "和", "跟", "与", "找", "让", "叫", "问", "告诉", "看着", "望着", "陪着")
PERSON_RIGHT_CONTEXT_HINTS = ("说", "问", "答", "道", "喊", "叫", "看", "看着", "望", "望着", "告诉", "跟", "和", "对", "向", "在", "去", "来", "找", "到", "又", "也", "还", "便", "就", "正", "把", "被", "发生", "质问", "一起", "陪着", "等")
PERSON_FUNCTION_CHARS = {"了", "着", "过", "的", "得", "地", "和", "与", "跟", "在", "把", "被", "是", "来", "去", "们"}
PERSON_NOISE_TERMS = {
    "哈哈",
    "呵呵",
    "起来",
    "对了",
    "自己",
    "我们",
    "他们",
    "她们",
    "你们",
    "大家",
    "东西",
    "时候",
    "一个",
    "什么",
    "这样",
    "那里",
    "这里",
    "男人",
    "女人",
    "孩子",
    "青年",
    "少女",
    "老人",
    "同学",
    "老师",
    "哥哥",
    "姐姐",
    "弟弟",
    "妹妹",
    "父亲",
    "母亲",
    "爸爸",
    "妈妈",
    "叔叔",
    "阿姨",
    "妻子",
    "丈夫",
    "儿子",
    "女儿",
}
PERSON_NOISE_SUBSTRINGS = (
    "说道",
    "笑道",
    "问道",
    "喊道",
    "点了点头",
    "看着",
    "看向",
    "望着",
    "想着",
    "觉得",
    "起来",
    "过去",
    "回来",
    "然后",
    "于是",
    "一下",
    "一眼",
    "什么",
)
FAMILY_KEYWORDS = ("父亲", "母亲", "爸爸", "妈妈", "哥哥", "姐姐", "弟弟", "妹妹", "叔叔", "阿姨", "妻子", "丈夫", "儿子", "女儿", "叔", "姨")
COLLEAGUE_KEYWORDS = ("同学", "同事", "老师", "主任", "经理", "公司", "学校", "班长", "同桌", "队长", "室友", "同伴")
CONFLICT_KEYWORDS = ("冲突", "敌", "仇", "骂", "吵", "打", "恨", "质问", "冷笑", "威胁", "争执", "对抗", "不满")
RELATION_SCORES = {
    "共同出现": 1.2,
    "对话": 2.4,
    "同学/同事": 2.8,
    "亲属": 3.4,
    "冲突": 3.2,
}


@dataclass
class GraphSegment:
    chunk: DocumentChunk
    text: str
    raw_names: list[str]
    is_dialogue: bool


@dataclass(frozen=True)
class JobProgressState:
    percent: int
    message: str


class JobCancelledError(Exception):
    pass


class JobTimedOutError(Exception):
    pass


QUEUED_PROGRESS = JobProgressState(percent=0, message="Waiting in processing queue.")
STARTING_PROGRESS = JobProgressState(percent=5, message="Preparing document processing.")
RAG_PROGRESS_STATES = (
    JobProgressState(percent=18, message="Document parsed."),
    JobProgressState(percent=34, message="Document chunks prepared."),
    JobProgressState(percent=72, message="Embeddings generated."),
    JobProgressState(percent=88, message="Chunks stored."),
    JobProgressState(percent=96, message="Index finalization in progress."),
)
LEGACY_LIGHTRAG_PROGRESS_STATES = (
    JobProgressState(percent=18, message="Document parsed."),
    JobProgressState(percent=34, message="Document chunks prepared."),
    JobProgressState(percent=68, message="Embeddings generated."),
    JobProgressState(percent=84, message="Chunks stored."),
    JobProgressState(percent=95, message="Knowledge graph generated."),
)
REAL_LIGHTRAG_PROGRESS_STATES = (
    JobProgressState(percent=18, message="Document parsed."),
    JobProgressState(percent=32, message="LightRAG indexing started."),
    JobProgressState(percent=94, message="LightRAG indexing finished."),
    JobProgressState(percent=97, message="LightRAG chunks stored."),
    JobProgressState(percent=99, message="LightRAG graph stored."),
)
READY_PROGRESS = JobProgressState(percent=100, message="Processing complete.")


class ProcessingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = DocumentRepository(db)
        self.parser = ParserService()
        self.settings = get_settings()
        self.settings_service = SettingsService(db)
        self.embedding_service = EmbeddingService()
        self.lightrag_service = LightRagService()

    def submit_document(self, document: Document, indexing_type: str) -> DocumentProcessResponse:
        normalized_indexing_type = self._normalize_indexing_type(indexing_type)
        active_job = self.repository.get_active_job_for_document(document.id)
        if active_job:
            raise ServiceError(
                status_code=409,
                code="DOCUMENT_JOB_ALREADY_ACTIVE",
                message="This document already has an active processing job.",
            )

        applied_settings = self._build_applied_settings(document, normalized_indexing_type)
        latest_job = self.repository.get_latest_job_for_document(document.id)
        attempt_count = (latest_job.attempt_count + 1) if latest_job else 1
        job = self.repository.create_job(
            ProcessingJob(
                id=f"job-{uuid4().hex[:12]}",
                document_id=document.id,
                job_type=normalized_indexing_type,
                status="queued",
                progress_percent=QUEUED_PROGRESS.percent,
                progress_message=QUEUED_PROGRESS.message,
                cancel_requested=False,
                delete_requested=False,
                attempt_count=attempt_count,
                config_json=json.dumps(applied_settings, ensure_ascii=False),
            )
        )

        document.status = "queued"
        document.current_indexing_type = normalized_indexing_type
        self.repository.save_document(document)

        return DocumentProcessResponse(
            document_id=document.id,
            job_id=job.id,
            status=job.status,
            progress_percent=self._job_progress_percent(job),
            progress_message=self._job_progress_message(job),
            indexing_type=normalized_indexing_type,
            detail="Processing job queued successfully.",
            applied_settings=redact_sensitive_settings(applied_settings),
        )

    def list_jobs(self, document_id: str) -> list[ProcessingJobSummary]:
        document = self._get_document(document_id)
        del document
        return [self._serialize_job(job) for job in self.repository.list_jobs_for_document(document_id)]

    def get_job_status(self, job_id: str) -> ProcessingJobSummary:
        job = self._get_job(job_id)
        document = self._get_document(job.document_id)
        try:
            self._expire_if_timed_out(job, document)
        except JobTimedOutError:
            self._reload(job, document)
        return self._serialize_job(job)

    def retry_job(self, document_id: str, job_id: str) -> DocumentProcessResponse:
        document = self._get_document(document_id)
        job = self._get_job(job_id)
        if job.document_id != document.id:
            raise ServiceError(
                status_code=404,
                code="DOCUMENT_JOB_NOT_FOUND",
                message="Processing job not found for this document.",
            )
        if job.status not in {"failed", "cancelled"}:
            raise ServiceError(
                status_code=409,
                code="DOCUMENT_JOB_RETRY_NOT_ALLOWED",
                message="Only failed or cancelled jobs can be retried.",
            )
        return self.submit_document(document, job.job_type)

    def cancel_job(self, job_id: str) -> ProcessingJobSummary:
        job = self._get_job(job_id)
        document = self._get_document(job.document_id)

        if job.status == "queued":
            self._mark_job_cancelled(job, document, "Processing job cancelled before start.")
            return self._serialize_job(job)

        if job.status == "processing":
            job.cancel_requested = True
            job.error_message = "Cancellation requested by administrator."
            job.progress_message = (
                "Delete requested. Waiting for the current step to stop."
                if job.delete_requested
                else "Cancellation requested. Waiting for the current step to stop."
            )
            self.repository.save_job(job)
            return self._serialize_job(job)

        raise ServiceError(
            status_code=409,
            code="DOCUMENT_JOB_CANCEL_NOT_ALLOWED",
            message="Only queued or processing jobs can be cancelled.",
        )

    def mark_worker_error(self, job_id: str, message: str) -> None:
        job = self.repository.get_job(job_id)
        if not job or job.status in {"ready", "failed", "cancelled"}:
            return

        document = self.repository.get_document(job.document_id)
        if not document:
            return

        self._mark_job_failed(job, document, message)

    def run_job(self, job_id: str) -> None:
        job = self._get_job(job_id)
        document = self._get_document(job.document_id)

        if job.status == "cancelled":
            return
        if job.cancel_requested and job.status == "queued":
            self._mark_job_cancelled(job, document, "Processing job cancelled before execution.")
            return

        try:
            self._expire_if_timed_out(job, document)
        except JobTimedOutError:
            return
        self._mark_job_processing(job, document)

        try:
            applied_settings = self._deserialize_config(job.config_json)
            parsed = self.parser.parse(Path(document.storage_path), document.parser)
            use_real_lightrag = (
                job.job_type == "lightrag"
                and self.lightrag_service.can_use_real_lightrag(
                    RuntimeSettingsSnapshot.model_validate(applied_settings)
                )
            )
            progress_states = self._progress_states(job.job_type, use_real_lightrag)
            self._checkpoint(job, document, progress_states[0])

            if job.job_type == "lightrag":
                if use_real_lightrag:
                    self._set_job_progress(job, progress_states[1])
                    indexed = self.lightrag_service.index_document(
                        document=document,
                        content=parsed.text,
                        effective_settings=RuntimeSettingsSnapshot.model_validate(applied_settings),
                        progress_callback=lambda update: self._update_lightrag_progress(
                            job_id=job.id,
                            document_id=document.id,
                            update=update,
                        ),
                    )
                    self._checkpoint(job, document, progress_states[2])
                    self.repository.replace_chunks(document.id, indexed.chunks)
                    self._checkpoint(job, document, progress_states[3])
                    self.repository.replace_graph(document.id, indexed.entities, indexed.relations)
                    self._checkpoint(job, document, progress_states[4])
                else:
                    chunks = self._build_chunks(document, parsed.pages, job.job_type, applied_settings)
                    self._checkpoint(job, document, progress_states[1])
                    self._attach_embeddings(
                        chunks,
                        str(applied_settings["embedding_model"]),
                        applied_settings.get("embedding_dimension", "auto"),
                        applied_settings.get("embedding_batch_size"),
                        applied_settings,
                    )
                    self._checkpoint(job, document, progress_states[2])
                    self.repository.replace_chunks(document.id, chunks)
                    self._checkpoint(job, document, progress_states[3])
                    entities, relations = self._extract_graph(document, chunks)
                    self.repository.replace_graph(document.id, entities, relations)
                    self._checkpoint(job, document, progress_states[4])
            else:
                self.lightrag_service.clear_document_workspace(document.id)
                chunks = self._build_chunks(document, parsed.pages, job.job_type, applied_settings)
                self._checkpoint(job, document, progress_states[1])

                self._attach_embeddings(
                    chunks,
                    str(applied_settings["embedding_model"]),
                    applied_settings.get("embedding_dimension", "auto"),
                    applied_settings.get("embedding_batch_size"),
                    applied_settings,
                )
                self._checkpoint(job, document, progress_states[2])

                self.repository.replace_chunks(document.id, chunks)
                self._checkpoint(job, document, progress_states[3])
                self.repository.replace_graph(document.id, [], [])
                self._checkpoint(job, document, progress_states[4])

            self._mark_job_ready(job, document)
            self._delete_document_if_requested(job, document)
        except JobCancelledError:
            self._reload(job, document)
            self._mark_job_cancelled(job, document, "Processing job cancelled.")
            self._delete_document_if_requested(job, document)
        except JobTimedOutError:
            self._reload(job, document)
            if job.status != "failed":
                self._mark_job_failed(
                    job,
                    document,
                    f"Processing timed out after {self._processing_timeout_seconds(job)} seconds.",
                )
            self._delete_document_if_requested(job, document)
        except Exception as exc:
            self._reload(job, document)
            self._mark_job_failed(job, document, str(exc))
            self._delete_document_if_requested(job, document)

    def recover_pending_jobs(self) -> list[str]:
        queued_job_ids: list[str] = []
        for job in self.repository.list_incomplete_jobs():
            document = self.repository.get_document(job.document_id)
            if not document:
                continue
            if job.cancel_requested:
                self._mark_job_cancelled(job, document, "Processing job cancelled during restart recovery.")
                self._delete_document_if_requested(job, document)
                continue
            if self._has_timed_out(job):
                self._mark_job_failed(
                    job,
                    document,
                    f"Processing timed out after {self._processing_timeout_seconds(job)} seconds.",
                )
                self._delete_document_if_requested(job, document)
                continue

            job.status = "queued"
            job.progress_percent = QUEUED_PROGRESS.percent
            job.progress_message = QUEUED_PROGRESS.message
            job.started_at = None
            job.finished_at = None
            document.status = "queued"
            document.current_indexing_type = job.job_type
            self.repository.save_job(job)
            self.repository.save_document(document)
            queued_job_ids.append(job.id)
        return queued_job_ids

    def _build_applied_settings(self, document: Document, indexing_type: str) -> dict[str, object]:
        settings = self.settings_service.get()
        return {
            "indexing_type": indexing_type,
            "parser": document.parser or settings.parser,
            "embedding_model": settings.embedding_model,
            "embedding_api_base": settings.embedding_api_base,
            "embedding_api_key": settings.embedding_api_key,
            "rerank_model": settings.rerank_model,
            "rerank_api_base": settings.rerank_api_base,
            "rerank_api_key": settings.rerank_api_key,
            "llm_model": settings.llm_model,
            "llm_api_base": settings.llm_api_base,
            "llm_api_key": settings.llm_api_key,
            "retrieval_document_count": settings.retrieval_document_count,
            "top_k_chunks": settings.top_k_chunks,
            "rerank_top_n": settings.rerank_top_n,
            "use_rerank": settings.use_rerank,
            "include_sources": settings.include_sources,
            "retrieval_mode": settings.retrieval_mode,
            "lightrag_query_mode": settings.lightrag_query_mode,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "chunk_unit": settings.chunk_unit,
            "embedding_dimension": settings.embedding_dimension,
            "processing_timeout_seconds": settings.processing_timeout_seconds,
            "lightrag_llm_max_async": settings.lightrag_llm_max_async,
            "lightrag_embedding_batch_num": settings.lightrag_embedding_batch_num,
            "embedding_batch_size": settings.embedding_batch_size,
            "graph_node_limit": settings.graph_node_limit,
            "graph_focus_depth": settings.graph_focus_depth,
        }

    def _normalize_indexing_type(self, indexing_type: str) -> str:
        normalized = (indexing_type or "").strip().lower() or "rag"
        if normalized not in SUPPORTED_INDEXING_TYPES:
            raise ServiceError(
                status_code=400,
                code="DOCUMENT_INDEXING_TYPE_INVALID",
                message=f"Unsupported indexing type: {indexing_type}",
            )
        return normalized

    def _deserialize_config(self, config_json: str | None) -> dict[str, object]:
        if not config_json:
            raise ServiceError(
                status_code=500,
                code="DOCUMENT_JOB_CONFIG_MISSING",
                message="Processing job settings are missing.",
            )
        data = json.loads(config_json)
        if not isinstance(data, dict):
            raise ServiceError(
                status_code=500,
                code="DOCUMENT_JOB_CONFIG_INVALID",
                message="Processing job settings are invalid.",
            )
        return data

    def _mark_job_processing(self, job: ProcessingJob, document: Document) -> None:
        now = datetime.now(timezone.utc)
        job.status = "processing"
        job.progress_percent = STARTING_PROGRESS.percent
        job.progress_message = STARTING_PROGRESS.message
        job.started_at = now
        job.finished_at = None
        job.error_message = None
        document.status = "processing"
        document.current_indexing_type = job.job_type
        self.repository.save_job(job)
        self.repository.save_document(document)

    def _mark_job_ready(self, job: ProcessingJob, document: Document) -> None:
        now = datetime.now(timezone.utc)
        job.status = "ready"
        job.progress_percent = READY_PROGRESS.percent
        job.progress_message = READY_PROGRESS.message
        job.cancel_requested = False
        job.error_message = None
        job.finished_at = now
        document.status = "ready"
        document.current_indexing_type = job.job_type
        self.repository.save_job(job)
        self.repository.save_document(document)

    def _mark_job_failed(self, job: ProcessingJob, document: Document, message: str) -> None:
        now = datetime.now(timezone.utc)
        job.status = "failed"
        job.progress_message = "Processing failed."
        job.error_message = message
        job.finished_at = now
        document.status = "failed"
        document.current_indexing_type = job.job_type
        self.repository.save_job(job)
        self.repository.save_document(document)

    def _mark_job_cancelled(self, job: ProcessingJob, document: Document, message: str) -> None:
        now = datetime.now(timezone.utc)
        job.status = "cancelled"
        job.progress_message = "Processing cancelled."
        job.cancel_requested = True
        job.error_message = message
        job.finished_at = now
        document.status = "cancelled"
        document.current_indexing_type = job.job_type
        self.repository.save_job(job)
        self.repository.save_document(document)

    def _reload(self, job: ProcessingJob, document: Document) -> None:
        self.db.refresh(job)
        self.db.refresh(document)

    def _expire_if_timed_out(self, job: ProcessingJob, document: Document) -> None:
        if not self._has_timed_out(job):
            return
        self._mark_job_failed(
            job,
            document,
            f"Processing timed out after {self._processing_timeout_seconds(job)} seconds.",
        )
        raise JobTimedOutError

    def _checkpoint(
        self,
        job: ProcessingJob,
        document: Document,
        progress: JobProgressState | None = None,
    ) -> None:
        self._reload(job, document)
        if job.cancel_requested:
            raise JobCancelledError
        if self._has_timed_out(job):
            raise JobTimedOutError
        if progress is not None:
            self._set_job_progress(job, progress)

    def _has_timed_out(self, job: ProcessingJob) -> bool:
        reference = self._coerce_utc(job.started_at or job.created_at)
        elapsed_seconds = (datetime.now(timezone.utc) - reference).total_seconds()
        return elapsed_seconds > self._processing_timeout_seconds(job)

    def _processing_timeout_seconds(self, job: ProcessingJob) -> int:
        config = self._safe_parse_json(job.config_json)
        configured = config.get("processing_timeout_seconds") if config else None
        try:
            if configured is not None:
                return max(60, int(configured))
        except (TypeError, ValueError):
            pass
        return self.settings.processing_job_timeout_seconds

    def _coerce_utc(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def _get_document(self, document_id: str) -> Document:
        try:
            return self.repository.get_document_or_raise(document_id)
        except ValueError as exc:
            raise ServiceError(
                status_code=404,
                code="DOCUMENT_NOT_FOUND",
                message=str(exc),
            ) from exc

    def _get_job(self, job_id: str) -> ProcessingJob:
        try:
            return self.repository.get_job_or_raise(job_id)
        except ValueError as exc:
            raise ServiceError(
                status_code=404,
                code="DOCUMENT_JOB_NOT_FOUND",
                message=str(exc),
            ) from exc

    def _serialize_job(self, job: ProcessingJob) -> ProcessingJobSummary:
        return ProcessingJobSummary(
            id=job.id,
            document_id=job.document_id,
            job_type=job.job_type,
            status=job.status,
            progress_percent=self._job_progress_percent(job),
            progress_message=self._job_progress_message(job),
            attempt_count=job.attempt_count,
            cancel_requested=job.cancel_requested,
            delete_requested=job.delete_requested,
            error_message=job.error_message,
            started_at=job.started_at,
            finished_at=job.finished_at,
            created_at=job.created_at,
            applied_settings=self._safe_parse_json(job.config_json),
        )

    def _delete_document_if_requested(self, job: ProcessingJob, document: Document) -> None:
        if not job.delete_requested:
            return
        self.lightrag_service.clear_document_workspace(document.id)
        file_path = Path(document.storage_path)
        self.repository.soft_delete_document(document)
        if file_path.exists():
            file_path.unlink()

    def _progress_states(self, job_type: str, use_real_lightrag: bool) -> tuple[JobProgressState, ...]:
        if job_type == "lightrag":
            return REAL_LIGHTRAG_PROGRESS_STATES if use_real_lightrag else LEGACY_LIGHTRAG_PROGRESS_STATES
        return RAG_PROGRESS_STATES

    def _set_job_progress(self, job: ProcessingJob, progress: JobProgressState, *, force: bool = False) -> None:
        target_percent = max(0, min(100, int(progress.percent)))
        if force:
            job.progress_percent = target_percent
        else:
            job.progress_percent = max(int(job.progress_percent or 0), target_percent)
        job.progress_message = progress.message
        self.repository.save_job(job)

    def _update_lightrag_progress(
        self,
        *,
        job_id: str,
        document_id: str,
        update: LightRagProgressUpdate,
    ) -> None:
        progress = self._build_lightrag_progress(update=update)
        with SessionLocal() as db:
            repository = DocumentRepository(db)
            job = repository.get_job(job_id)
            document = repository.get_document(document_id)
            if not job or not document:
                return
            if job.status != "processing" or document.status != "processing" or job.cancel_requested:
                return

            current_percent = int(job.progress_percent or 0)
            next_percent = max(current_percent, progress.percent)
            if current_percent == next_percent and job.progress_message == progress.message:
                return

            job.progress_percent = next_percent
            job.progress_message = progress.message
            repository.save_job(job)

    def _build_lightrag_progress(self, *, update: LightRagProgressUpdate) -> JobProgressState:
        if update.stage == "chunk":
            return self._build_lightrag_chunk_progress(
                current=update.current or 0,
                total=update.total or 0,
            )
        if update.stage == "merge":
            current = max(int(update.current or 0), 0)
            total = max(int(update.total or 0), 0)
            message = "图谱合并准备中"
            if total > 0:
                message = f"图谱合并准备中 {current}/{total}"
            return JobProgressState(percent=79, message=message)
        if update.stage == "entity_merge":
            count = max(int(update.count or 0), 0)
            return JobProgressState(percent=82, message=f"实体合并中 {count} 项")
        if update.stage == "relation_merge":
            count = max(int(update.count or 0), 0)
            return JobProgressState(percent=88, message=f"关系合并中 {count} 项")
        if update.stage == "graph_write":
            return JobProgressState(percent=92, message="图谱写入中")
        return JobProgressState(percent=REAL_LIGHTRAG_PROGRESS_STATES[1].percent, message="LightRAG indexing started.")

    def _build_lightrag_chunk_progress(self, *, current: int, total: int) -> JobProgressState:
        safe_total = max(int(total or 0), 1)
        safe_current = max(0, min(int(current or 0), safe_total))
        start_percent = REAL_LIGHTRAG_PROGRESS_STATES[1].percent
        finish_percent = 77
        span = max(finish_percent - start_percent, 0)
        percent = start_percent + round((safe_current / safe_total) * span)
        percent = max(start_percent, min(finish_percent, percent))
        return JobProgressState(
            percent=percent,
            message=f"切成了 {safe_total} 个 chunk。现在处理到 {safe_current}/{safe_total}",
        )

    def _job_progress_percent(self, job: ProcessingJob) -> int:
        return normalize_job_progress_percent(job.status, job.progress_percent)

    def _job_progress_message(self, job: ProcessingJob) -> str | None:
        return resolve_job_progress_message(job.status, job.progress_message)

    def _safe_parse_json(self, value: str | None) -> dict[str, object] | None:
        if not value:
            return None
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return None
        return redact_sensitive_settings(parsed if isinstance(parsed, dict) else None)

    def _build_chunks(
        self,
        document: Document,
        pages: list[ParsedPage],
        indexing_type: str,
        applied_settings: dict[str, object],
    ) -> list[DocumentChunk]:
        chunk_size = int(applied_settings.get("chunk_size") or 500)
        overlap = int(applied_settings.get("chunk_overlap") or 80)
        chunk_unit = str(applied_settings.get("chunk_unit") or "characters").strip().lower()
        chunks: list[DocumentChunk] = []
        chunk_index = 0

        for page in pages:
            text = re.sub(r"\s+", " ", page.text or "").strip()
            if not text:
                continue
            start = 0
            while start < len(text):
                end = min(len(text), start + chunk_size)
                chunk_text = text[start:end].strip()
                if chunk_text:
                    chunks.append(
                        DocumentChunk(
                            id=f"chunk-{uuid4().hex[:12]}",
                            document_id=document.id,
                            chunk_index=chunk_index,
                            content=chunk_text,
                            token_count=len(self._tokenize(chunk_text)),
                            page_no=page.page_no,
                            indexing_type=indexing_type,
                            metadata_json=json.dumps(
                                {
                                    "page_no": page.page_no,
                                    "start": start,
                                    "end": end,
                                    "parser": applied_settings["parser"],
                                    "embedding_model": applied_settings["embedding_model"],
                                    "rerank_model": applied_settings["rerank_model"],
                                    "retrieval_mode": applied_settings["retrieval_mode"],
                                    "chunk_size": chunk_size,
                                    "chunk_overlap": overlap,
                                    "chunk_unit": chunk_unit,
                                    "embedding_dimension": applied_settings["embedding_dimension"],
                                },
                                ensure_ascii=False,
                            ),
                            vector_id=f"vec-{uuid4().hex[:12]}",
                        )
                    )
                    chunk_index += 1
                if end >= len(text):
                    break
                start = max(0, end - overlap)

        if chunks:
            return chunks

        return [
            DocumentChunk(
                id=f"chunk-{uuid4().hex[:12]}",
                document_id=document.id,
                chunk_index=0,
                content="",
                token_count=0,
                page_no=1,
                indexing_type=indexing_type,
                metadata_json=json.dumps(
                    {
                        "page_no": 1,
                        "parser": applied_settings["parser"],
                        "embedding_model": applied_settings["embedding_model"],
                        "rerank_model": applied_settings["rerank_model"],
                        "retrieval_mode": applied_settings["retrieval_mode"],
                        "chunk_size": chunk_size,
                        "chunk_overlap": overlap,
                        "chunk_unit": chunk_unit,
                        "embedding_dimension": applied_settings["embedding_dimension"],
                    },
                    ensure_ascii=False,
                ),
                vector_id=f"vec-{uuid4().hex[:12]}",
            )
        ]

    def _attach_embeddings(
        self,
        chunks: list[DocumentChunk],
        model_name: str,
        embedding_dimension: object = "auto",
        embedding_batch_size: object | None = None,
        applied_settings: dict[str, object] | None = None,
    ) -> None:
        non_empty_chunks = [chunk for chunk in chunks if chunk.content.strip()]
        if not non_empty_chunks:
            return

        vectors = self.embedding_service.embed_texts(
            [chunk.content for chunk in non_empty_chunks],
            model_name,
            batch_size_override=int(embedding_batch_size) if embedding_batch_size is not None else None,
            api_base=(applied_settings or {}).get("embedding_api_base"),
            api_key=(applied_settings or {}).get("embedding_api_key"),
        )
        configured_dimension = self._configured_embedding_dimension(embedding_dimension)
        if configured_dimension is not None:
            produced_dimensions = {len(vector) for vector in vectors}
            if any(dimension != configured_dimension for dimension in produced_dimensions):
                actual_dimensions = ", ".join(f"{dimension}d" for dimension in sorted(produced_dimensions))
                raise ServiceError(
                    status_code=409,
                    code="EMBEDDING_DIMENSION_MISMATCH",
                    message=(
                        f"Embedding model '{model_name}' returned {actual_dimensions}, "
                        f"but the configured embedding_dimension is {configured_dimension}d. "
                        "Please switch embedding_dimension back to 'auto' or choose a compatible model."
                    ),
                )
        provider_name = self.embedding_service.resolve_provider_name(
            api_base=str((applied_settings or {}).get("embedding_api_base") or ""),
            api_key=str((applied_settings or {}).get("embedding_api_key") or ""),
        )
        for chunk, vector in zip(non_empty_chunks, vectors):
            chunk.metadata_json = merge_embedding_into_metadata(chunk.metadata_json, vector, provider_name)

    def _extract_graph(self, document: Document, chunks: list[DocumentChunk]) -> tuple[list[KgEntity], list[KgRelation]]:
        segments = self._collect_graph_segments(chunks)
        if not segments:
            return [], []

        raw_counts: Counter[str] = Counter()
        raw_examples: dict[str, str] = {}
        for segment in segments:
            for name in segment.raw_names:
                raw_counts[name] += 1
                raw_examples.setdefault(name, segment.text)

        raw_to_canonical, canonical_aliases = self._build_alias_map(raw_counts)
        entity_stats: dict[str, dict[str, object]] = defaultdict(
            lambda: {
                "mention_count": 0,
                "chunk_ids": set(),
                "dialogue_mentions": 0,
                "aliases": Counter(),
                "source_chunk_id": None,
                "evidence": "",
                "relation_score": 0.0,
            }
        )
        relation_stats: dict[tuple[str, str], dict[str, object]] = {}

        for segment in segments:
            canonical_names = []
            for raw_name in segment.raw_names:
                canonical_name = raw_to_canonical.get(raw_name, raw_name)
                canonical_names.append(canonical_name)
                stats = entity_stats[canonical_name]
                stats["mention_count"] = int(stats["mention_count"]) + 1
                stats["chunk_ids"].add(segment.chunk.id)
                stats["aliases"][raw_name] += 1
                if segment.is_dialogue:
                    stats["dialogue_mentions"] = int(stats["dialogue_mentions"]) + 1
                if not stats["source_chunk_id"]:
                    stats["source_chunk_id"] = segment.chunk.id
                if not stats["evidence"]:
                    stats["evidence"] = segment.text

            canonical_names = list(dict.fromkeys(canonical_names))
            if len(canonical_names) < 2:
                continue
            relation_tags = self._relation_tags(segment.text, segment.is_dialogue)
            for left_name, right_name in combinations(canonical_names, 2):
                if left_name == right_name:
                    continue
                pair = tuple(sorted((left_name, right_name)))
                stats = relation_stats.setdefault(
                    pair,
                    {
                        "chunk_id": segment.chunk.id,
                        "type_scores": Counter(),
                        "score": 0.0,
                        "evidence_count": 0,
                        "evidences": [],
                    },
                )
                stats["score"] = float(stats["score"]) + max(RELATION_SCORES[tag] for tag in relation_tags)
                stats["evidence_count"] = int(stats["evidence_count"]) + 1
                for tag in relation_tags:
                    stats["type_scores"][tag] += RELATION_SCORES[tag]
                if segment.text not in stats["evidences"]:
                    stats["evidences"].append(segment.text)

        for (left_name, right_name), stats in relation_stats.items():
            entity_stats[left_name]["relation_score"] = float(entity_stats[left_name]["relation_score"]) + float(stats["score"])
            entity_stats[right_name]["relation_score"] = float(entity_stats[right_name]["relation_score"]) + float(stats["score"])

        non_empty_chunks = [chunk for chunk in chunks if chunk.content.strip()]
        total_chunk_count = max(len(non_empty_chunks), 1)
        ranked_entity_names = sorted(
            entity_stats.keys(),
            key=lambda name: (
                -self._entity_importance_score(entity_stats[name]),
                -int(entity_stats[name]["mention_count"]),
                name,
            ),
        )[:30]

        if not ranked_entity_names:
            return [], []

        primary_name = max(
            ranked_entity_names,
            key=lambda name: (
                self._entity_importance_score(entity_stats[name]),
                int(entity_stats[name]["dialogue_mentions"]),
                int(entity_stats[name]["mention_count"]),
            ),
        )

        entity_map: dict[str, KgEntity] = {}
        entities: list[KgEntity] = []
        for name in ranked_entity_names:
            stats = entity_stats[name]
            aliases = sorted(
                canonical_aliases.get(name, []),
                key=lambda alias: (-raw_counts[alias], -len(alias), alias),
            )
            mention_count = int(stats["mention_count"])
            chunk_count = len(stats["chunk_ids"])
            chapter_coverage = chunk_count / total_chunk_count
            top_neighbors = self._top_relation_partners(name, relation_stats)
            relation_summary = f"主要关联人物：{'、'.join(top_neighbors)}。" if top_neighbors else "当前只记录到少量人物互动。"
            description = (
                f"{name} 在文本中出现 {mention_count} 次，覆盖 {chunk_count} 个片段。"
                f"{relation_summary}"
            )
            entity = KgEntity(
                id=f"entity-{uuid4().hex[:12]}",
                document_id=document.id,
                name=name,
                entity_type="character",
                description=description,
                aliases_json=json.dumps([alias for alias in aliases if alias != name], ensure_ascii=False),
                mention_count=mention_count,
                chunk_count=chunk_count,
                chapter_coverage=chapter_coverage,
                is_primary=name == primary_name,
                source_chunk_id=str(stats["source_chunk_id"]) if stats["source_chunk_id"] else None,
                score=self._entity_importance_score(stats),
            )
            entity_map[name] = entity
            entities.append(entity)

        kept_names = set(entity_map)
        relations: list[KgRelation] = []
        for (left_name, right_name), stats in sorted(
            relation_stats.items(),
            key=lambda item: (-float(item[1]["score"]), -int(item[1]["evidence_count"]), item[0]),
        ):
            if left_name not in kept_names or right_name not in kept_names:
                continue
            relation_type = self._select_relation_type(stats["type_scores"])
            evidence = str(stats["evidences"][0]) if stats["evidences"] else ""
            relations.append(
                KgRelation(
                    id=f"rel-{uuid4().hex[:12]}",
                    document_id=document.id,
                    source_entity_id=entity_map[left_name].id,
                    target_entity_id=entity_map[right_name].id,
                    relation_type=relation_type,
                    description=f"{left_name} 与 {right_name} 的关系更接近“{relation_type}”。",
                    evidence_text=evidence,
                    evidence_count=int(stats["evidence_count"]),
                    source_chunk_id=str(stats["chunk_id"]) if stats["chunk_id"] else None,
                    score=float(stats["score"]),
                )
            )
            if len(relations) >= 80:
                break

        return entities, relations

    def _collect_graph_segments(self, chunks: list[DocumentChunk]) -> list[GraphSegment]:
        segments: list[GraphSegment] = []
        for chunk in chunks:
            content = re.sub(r"\s+", " ", chunk.content or "").strip()
            if not content:
                continue
            for segment_text in self._split_graph_segments(content):
                raw_names = self._extract_person_candidates(segment_text)
                if not raw_names:
                    continue
                segments.append(
                    GraphSegment(
                        chunk=chunk,
                        text=segment_text,
                        raw_names=raw_names,
                        is_dialogue=("“" in segment_text and "”" in segment_text) or "说道" in segment_text or "问道" in segment_text,
                    )
                )
        return segments

    def _split_graph_segments(self, text: str) -> list[str]:
        normalized = re.sub(r"\s+", " ", text or "").strip()
        if not normalized:
            return []

        parts = [
            segment.strip(" ，,、；;。！？!?：“”\"'()（）[]【】")
            for segment in GRAPH_SEGMENT_SPLIT_PATTERN.split(normalized)
        ]
        segments = [segment for segment in parts if len(segment) >= 6]
        if segments:
            return segments
        fallback = normalized.strip(" ，,、；;。！？!?：“”\"'()（）[]【】")
        return [fallback] if fallback else []

    def _extract_person_candidates(self, segment: str) -> list[str]:
        accepted: list[tuple[int, str, float]] = []
        seen_matches: set[tuple[int, int, str]] = set()
        for pattern in PERSON_CONTEXTUAL_PATTERNS:
            for match in pattern.finditer(segment):
                candidate = match.group("name").strip()
                key = (match.start("name"), match.end("name"), candidate)
                if key in seen_matches:
                    continue
                seen_matches.add(key)
                score = self._person_candidate_score(candidate, segment, match.start("name"), match.end("name"))
                if score < 1.35:
                    continue
                accepted.append((match.start("name"), candidate, score))

        if not accepted:
            return []

        accepted.sort(key=lambda item: (item[0], -item[2], item[1]))
        names: list[str] = []
        seen: set[str] = set()
        for _, candidate, _ in accepted:
            if candidate in seen:
                continue
            seen.add(candidate)
            names.append(candidate)
        return names[:6]

    def _person_candidate_score(self, candidate: str, segment: str, start: int, end: int) -> float:
        raw = (candidate or "").strip()
        if not raw:
            return 0.0

        stripped = self._strip_person_title(raw)
        has_title = raw != stripped or raw.startswith(PERSON_TITLE_PREFIXES) or raw.endswith(PERSON_TITLE_SUFFIXES)
        has_surname = raw[0] in COMMON_SURNAMES or any(raw.startswith(surname) for surname in COMPOUND_SURNAMES)
        if len(stripped) < 2 or len(stripped) > 3:
            return 0.0
        if not has_title and not has_surname:
            return 0.0
        if raw in PERSON_NOISE_TERMS or stripped in PERSON_NOISE_TERMS:
            return 0.0
        if any(fragment in raw for fragment in PERSON_NOISE_SUBSTRINGS):
            return 0.0
        if any(char in PERSON_FUNCTION_CHARS for char in stripped):
            return 0.0
        if len(set(stripped)) == 1:
            return 0.0

        context_start = max(0, start - 6)
        context_end = min(len(segment), end + 6)
        context = segment[context_start:context_end]
        left_context = segment[max(0, start - 4) : start]
        right_context = segment[end : min(len(segment), end + 4)]

        if start > 0 and re.match(r"[\u4e00-\u9fff]", segment[start - 1]):
            if not any(left_context.endswith(hint) for hint in PERSON_LEFT_CONTEXT_HINTS):
                return 0.0
        if end < len(segment) and re.match(r"[\u4e00-\u9fff]", segment[end]):
            if not any(right_context.startswith(hint) for hint in PERSON_RIGHT_CONTEXT_HINTS):
                return 0.0

        score = 0.8
        if 2 <= len(stripped) <= 3:
            score += 0.6
        if raw != stripped:
            score += 0.45
        if segment.count(raw) > 1 or (raw != stripped and segment.count(stripped) > 0):
            score += 0.35
        if any(keyword in context for keyword in PERSON_CONTEXT_KEYWORDS):
            score += 0.7
        if "“" in segment and "”" in segment:
            score += 0.25
        if re.search(rf"(?:对|向){re.escape(raw)}(?:说|问|喊|道)", segment):
            score += 0.45
        if re.search(rf"{re.escape(raw)}(?:说|问|答|道|看着|望着|告诉)", segment):
            score += 0.55
        return score

    def _strip_person_title(self, name: str) -> str:
        normalized = (name or "").strip()
        if not normalized:
            return ""

        stripped = normalized
        for prefix in PERSON_TITLE_PREFIXES:
            if stripped.startswith(prefix) and len(stripped) - len(prefix) >= 2:
                stripped = stripped[len(prefix) :]
                break
        for suffix in PERSON_TITLE_SUFFIXES:
            if stripped.endswith(suffix) and len(stripped) - len(suffix) >= 2:
                stripped = stripped[: -len(suffix)]
                break
        return stripped or normalized

    def _alias_key(self, name: str) -> str:
        normalized = self._strip_person_title(name)
        if len(normalized) < 2:
            return (name or "").strip()
        return normalized

    def _choose_canonical_name(self, names: list[str], raw_counts: Counter[str]) -> str:
        candidate_scores: Counter[str] = Counter()
        for raw_name in names:
            normalized = raw_name.strip()
            if not normalized:
                continue
            stripped = self._strip_person_title(normalized)
            weight = raw_counts[normalized] or 1
            candidate_scores[normalized] += weight
            if len(stripped) >= 2:
                candidate_scores[stripped] += weight

        if not candidate_scores:
            return ""

        def sort_key(item: tuple[str, int]) -> tuple[int, int, int, int, str]:
            name, score = item
            clean_name = self._strip_person_title(name)
            return (
                1 if name == clean_name else 0,
                1 if 2 <= len(name) <= 3 else 0,
                score,
                -len(name),
                name,
            )

        return max(candidate_scores.items(), key=sort_key)[0]

    def _build_alias_map(self, raw_counts: Counter[str]) -> tuple[dict[str, str], dict[str, list[str]]]:
        groups: dict[str, list[str]] = defaultdict(list)
        for raw_name in raw_counts:
            groups[self._alias_key(raw_name)].append(raw_name)

        raw_to_canonical: dict[str, str] = {}
        canonical_aliases: dict[str, list[str]] = {}
        for group_names in groups.values():
            canonical = self._choose_canonical_name(group_names, raw_counts)
            if not canonical:
                continue
            aliases = sorted(
                {canonical, *group_names},
                key=lambda alias: (-raw_counts[alias], -len(alias), alias),
            )
            canonical_aliases[canonical] = aliases
            for raw_name in group_names:
                raw_to_canonical[raw_name] = canonical
            raw_to_canonical[canonical] = canonical
        return raw_to_canonical, canonical_aliases

    def _relation_tags(self, text: str, is_dialogue: bool) -> list[str]:
        tags = ["共同出现"]
        if is_dialogue or any(keyword in text for keyword in ("说道", "问道", "回答", "开口", "对话")):
            tags.append("对话")
        if any(keyword in text for keyword in FAMILY_KEYWORDS):
            tags.append("亲属")
        if any(keyword in text for keyword in COLLEAGUE_KEYWORDS):
            tags.append("同学/同事")
        if any(keyword in text for keyword in CONFLICT_KEYWORDS):
            tags.append("冲突")
        return list(dict.fromkeys(tags))

    def _entity_importance_score(self, stats: dict[str, object]) -> float:
        mention_count = int(stats.get("mention_count", 0) or 0)
        chunk_count = len(stats.get("chunk_ids", set()) or [])
        dialogue_mentions = int(stats.get("dialogue_mentions", 0) or 0)
        relation_score = float(stats.get("relation_score", 0.0) or 0.0)
        return (
            mention_count * 1.8
            + chunk_count * 1.25
            + dialogue_mentions * 0.9
            + relation_score * 0.18
        )

    def _top_relation_partners(
        self,
        name: str,
        relation_stats: dict[tuple[str, str], dict[str, object]],
    ) -> list[str]:
        partners: list[tuple[str, float, int]] = []
        for (left_name, right_name), stats in relation_stats.items():
            if name not in {left_name, right_name}:
                continue
            partner = right_name if left_name == name else left_name
            partners.append(
                (
                    partner,
                    float(stats.get("score", 0.0) or 0.0),
                    int(stats.get("evidence_count", 0) or 0),
                )
            )
        partners.sort(key=lambda item: (-item[1], -item[2], item[0]))
        return [partner for partner, _, _ in partners[:3]]

    def _select_relation_type(self, type_scores: Counter[str]) -> str:
        if not type_scores:
            return "共同出现"
        return max(
            type_scores.items(),
            key=lambda item: (item[1], RELATION_SCORES.get(item[0], 0.0), item[0]),
        )[0]

    def _tokenize(self, value: str) -> list[str]:
        return TOKEN_PATTERN.findall(value or "")

    def _configured_embedding_dimension(self, value: object) -> int | None:
        normalized = str(value or "").strip().lower()
        if not normalized or normalized == "auto":
            return None
        return int(normalized)
