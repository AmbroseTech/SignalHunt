"""Fault-isolated background tasks for source collection, intelligence refresh, and cleanup."""
import logging
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.collectors.registry import get_adapter
from app.core.database import SessionLocal
from app.intelligence.pipeline import ingest_collected_items, refresh_problem_intelligence
from app.models.problem import Problem
from app.models.source import SourceRegistry, SourceRun
from app.models.user import RefreshToken
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def execute_source_run(db: Session, source: SourceRegistry) -> SourceRun:
    """Execute one source adapter synchronously inside a fault-isolated run record."""
    run = SourceRun(
        source_id=source.id,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        adapter = get_adapter(source.source_type)
        result = adapter.collect(source.config or {})
        run.items_fetched = len(result.items)
        stored, problems_hit = ingest_collected_items(db, source, result.items, is_sample_data=False)
        run.items_stored = stored
        run.problems_extracted = problems_hit
        run.finished_at = datetime.now(timezone.utc)
        if result.error and stored == 0:
            run.status = "failed"
            run.error_message = result.error
            source.status = "degraded"
            source.last_error = result.error
        else:
            run.status = "completed_with_warnings" if result.error else "completed"
            run.error_message = result.error
            source.status = "active"
            source.last_successful_collection = datetime.now(timezone.utc)
            source.last_error = result.error
            source.records_collected = (source.records_collected or 0) + stored
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        logger.exception("Source run failed for %s", source.name)
        run.status = "failed"
        run.error_message = str(exc)
        run.finished_at = datetime.now(timezone.utc)
        source.status = "error"
        source.last_error = str(exc)
        db.commit()
        db.refresh(run)
        return run


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30)
def run_source_collection(self, source_id: str) -> dict:
    db = SessionLocal()
    try:
        source = db.get(SourceRegistry, source_id)
        if not source or not source.is_enabled:
            return {"status": "skipped", "source_id": source_id}
        run = execute_source_run(db, source)
        return {
            "run_id": run.id,
            "status": run.status,
            "items_fetched": run.items_fetched,
            "items_stored": run.items_stored,
            "problems_extracted": run.problems_extracted,
        }
    except Exception as exc:
        raise self.retry(exc=exc, countdown=min(300, 30 * (2**self.request.retries)))
    finally:
        db.close()


@celery_app.task
def run_all_enabled_sources() -> dict:
    db = SessionLocal()
    try:
        sources = db.scalars(select(SourceRegistry).where(SourceRegistry.is_enabled.is_(True))).all()
        dispatched = []
        for src in sources:
            run_source_collection.delay(src.id)
            dispatched.append(src.id)
        return {"dispatched": dispatched}
    finally:
        db.close()


@celery_app.task
def refresh_all_intelligence() -> dict:
    db = SessionLocal()
    try:
        problems = db.scalars(select(Problem).where(Problem.deleted_at.is_(None))).all()
        for problem in problems:
            refresh_problem_intelligence(db, problem, run_analysis=False)
        db.commit()
        return {"refreshed": len(problems)}
    finally:
        db.close()


@celery_app.task
def cleanup_expired_tokens() -> dict:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        res = db.execute(delete(RefreshToken).where(RefreshToken.expires_at < now))
        db.commit()
        return {"deleted_tokens": res.rowcount}
    finally:
        db.close()
