from __future__ import annotations

import logging
from queue import Empty, Queue
from threading import Event, Lock, Thread

from app.core.database import SessionLocal
from app.services.processing_service import ProcessingService


logger = logging.getLogger(__name__)


class ProcessingWorker:
    def __init__(self) -> None:
        self._queue: Queue[str | None] = Queue()
        self._stop_event = Event()
        self._thread: Thread | None = None
        self._enqueued: set[str] = set()
        self._lock = Lock()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = Thread(target=self._run, name="processing-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if not self._thread:
            return
        self._stop_event.set()
        self._queue.put(None)
        self._thread.join(timeout=2)
        self._thread = None
        self._queue = Queue()
        with self._lock:
            self._enqueued.clear()

    def enqueue(self, job_id: str) -> None:
        with self._lock:
            if job_id in self._enqueued:
                return
            self._enqueued.add(job_id)
        self._queue.put(job_id)

    def resume_pending_jobs(self) -> None:
        with SessionLocal() as db:
            pending_job_ids = ProcessingService(db).recover_pending_jobs()
        for job_id in pending_job_ids:
            self.enqueue(job_id)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                job_id = self._queue.get(timeout=0.5)
            except Empty:
                continue
            try:
                if not job_id:
                    continue
                with SessionLocal() as db:
                    try:
                        ProcessingService(db).run_job(job_id)
                    except Exception as exc:
                        db.rollback()
                        logger.exception("Processing worker crashed while running job %s.", job_id)
                        with SessionLocal() as recovery_db:
                            try:
                                ProcessingService(recovery_db).mark_worker_error(
                                    job_id,
                                    f"Unexpected worker error: {exc}",
                                )
                            except Exception as recovery_error:
                                logger.critical(
                                    "CRITICAL: Failed to mark job %s as failed. "
                                    "Job may be stuck in processing state. "
                                    "Original error: %s, Recovery error: %s",
                                    job_id,
                                    exc,
                                    recovery_error,
                                )
                                # 最后的兜底：至少记录到文件或发送告警
            finally:
                if job_id:
                    with self._lock:
                        self._enqueued.discard(job_id)
                self._queue.task_done()


_worker = ProcessingWorker()


def get_processing_worker() -> ProcessingWorker:
    return _worker
