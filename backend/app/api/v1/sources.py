"""Source Registry, Health Monitoring, Manual Collection Trigger, and User-Submitted URLs."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.user_url_adapter import UserURLAdapter
from app.core.database import get_db
from app.intelligence.pipeline import ingest_collected_items
from app.models.growth import AuditLog
from app.models.source import SourceRegistry, SourceRun
from app.models.user import User
from app.schemas.common import SourceCreateRequest, SubmitURLRequest
from app.security.deps import get_current_user, require_roles
from app.security.ssrf import SSRFError, validate_public_url
from app.workers.tasks import execute_source_run

router = APIRouter(prefix="/sources", tags=["Sources"])


def _serialize_source(s: SourceRegistry) -> dict:
    return {
        "id": s.id,
        "name": s.name,
        "description": s.description,
        "source_type": s.source_type,
        "config": {k: v for k, v in (s.config or {}).items() if k != "token"},
        "status": s.status,
        "is_enabled": s.is_enabled,
        "collection_interval_minutes": s.collection_interval_minutes,
        "rate_limit_per_minute": s.rate_limit_per_minute,
        "last_successful_collection": s.last_successful_collection.isoformat() if s.last_successful_collection else None,
        "last_error": s.last_error,
        "records_collected": s.records_collected,
    }


@router.get("")
def list_sources(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(SourceRegistry).order_by(SourceRegistry.name)).all()
    return {"items": [_serialize_source(s) for s in rows]}


@router.get("/health")
def sources_health(db: Session = Depends(get_db)) -> dict:
    sources = db.scalars(select(SourceRegistry)).all()
    recent_runs = db.scalars(select(SourceRun).order_by(SourceRun.started_at.desc()).limit(20)).all()
    return {
        "total_sources": len(sources),
        "active_sources": sum(1 for s in sources if s.is_enabled and s.status == "active"),
        "degraded_or_error": sum(1 for s in sources if s.status in ("degraded", "error")),
        "total_records_collected": sum(s.records_collected for s in sources),
        "recent_runs": [
            {
                "id": r.id,
                "source_id": r.source_id,
                "status": r.status,
                "items_fetched": r.items_fetched,
                "items_stored": r.items_stored,
                "problems_extracted": r.problems_extracted,
                "error_message": r.error_message,
                "started_at": r.started_at.isoformat(),
                "finished_at": r.finished_at.isoformat() if r.finished_at else None,
            }
            for r in recent_runs
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_source(
    payload: SourceCreateRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    if db.scalar(select(SourceRegistry.id).where(SourceRegistry.name == payload.name.strip())) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A source with this name already exists")
    src = SourceRegistry(
        name=payload.name.strip(),
        description=payload.description.strip(),
        source_type=payload.source_type,
        config=payload.config,
        collection_interval_minutes=payload.collection_interval_minutes,
        rate_limit_per_minute=payload.rate_limit_per_minute,
    )
    db.add(src)
    db.flush()
    db.add(AuditLog(actor_user_id=user.id, action="source.create", target_type="source", target_id=src.id))
    db.commit()
    db.refresh(src)
    return _serialize_source(src)


@router.post("/{source_id}/run")
def trigger_source_run(
    source_id: str,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    """Trigger a fault-isolated collection run for a configured source (admin only)."""
    source = db.get(SourceRegistry, source_id)
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    run = execute_source_run(db, source)
    db.add(AuditLog(actor_user_id=user.id, action="source.run", target_type="source", target_id=source.id))
    db.commit()
    return {
        "run_id": run.id,
        "status": run.status,
        "items_fetched": run.items_fetched,
        "items_stored": run.items_stored,
        "problems_extracted": run.problems_extracted,
        "error_message": run.error_message,
    }


@router.post("/submit-url", status_code=status.HTTP_201_CREATED)
def submit_public_url(
    payload: SubmitURLRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Allow authenticated users to submit a public URL for SSRF-safe extraction and problem analysis."""
    try:
        safe_url = validate_public_url(payload.url, resolve_dns=True)
    except SSRFError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    source = db.scalar(select(SourceRegistry).where(SourceRegistry.source_type == "user_url"))
    if source is None:
        source = SourceRegistry(
            name="User-Submitted Public URLs",
            description="User-submitted public URLs",
            source_type="user_url",
            config={},
        )
        db.add(source)
        db.flush()

    adapter = UserURLAdapter()
    result = adapter.collect({"url": safe_url, "respect_robots": True})
    if result.error and not result.items:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=result.error)

    stored, problems_hit = ingest_collected_items(db, source, result.items, is_sample_data=False)
    source.records_collected = (source.records_collected or 0) + stored
    db.commit()
    return {
        "url": safe_url,
        "items_stored": stored,
        "problems_extracted": problems_hit,
    }
