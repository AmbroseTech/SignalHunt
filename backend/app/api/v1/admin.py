"""Protected Administrative Dashboard and Audited Operations."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_health, get_db
from app.core.redis_client import check_redis_health
from app.models.billing import Subscription
from app.models.growth import AuditLog
from app.models.problem import Problem
from app.models.source import RawDocument, SourceRegistry, SourceRun
from app.models.user import User
from app.security.deps import require_roles
from app.services.seed import seed_sample_dataset

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/overview")
def admin_overview(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    db_ok, db_msg = check_database_health()
    redis_ok, redis_msg = check_redis_health()

    total_users = db.scalar(select(func.count(User.id)).where(User.deleted_at.is_(None))) or 0
    active_subs = db.scalar(select(func.count(Subscription.id)).where(Subscription.status == "active")) or 0
    total_raw_docs = db.scalar(select(func.count(RawDocument.id))) or 0
    total_problems = db.scalar(select(func.count(Problem.id)).where(Problem.deleted_at.is_(None))) or 0
    failed_runs = db.scalar(select(func.count(SourceRun.id)).where(SourceRun.status == "failed")) or 0
    sources = db.scalars(select(SourceRegistry)).all()

    return {
        "total_users": total_users,
        "active_subscriptions": active_subs,
        "total_raw_documents": total_raw_docs,
        "total_problems": total_problems,
        "failed_collection_runs": failed_runs,
        "sources_total": len(sources),
        "sources_enabled": sum(1 for s in sources if s.is_enabled),
        "system_health": {
            "database": {"ok": db_ok, "detail": db_msg},
            "redis": {"ok": redis_ok, "detail": redis_msg},
        },
    }


@router.get("/users")
def admin_list_users(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    users = db.scalars(select(User).order_by(User.created_at.desc()).limit(100)).all()
    return {
        "items": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role.name if u.role else "free",
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.post("/users/{user_id}/toggle-active")
def admin_toggle_user(
    user_id: str,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot suspend your own admin account")
    target.is_active = not target.is_active
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="admin.user_toggle_active",
            target_type="user",
            target_id=target.id,
            details={"is_active": target.is_active},
        )
    )
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


@router.post("/sources/{source_id}/toggle")
def admin_toggle_source(
    source_id: str,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    src = db.get(SourceRegistry, source_id)
    if src is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    src.is_enabled = not src.is_enabled
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="admin.source_toggle",
            target_type="source",
            target_id=src.id,
            details={"is_enabled": src.is_enabled},
        )
    )
    db.commit()
    return {"id": src.id, "is_enabled": src.is_enabled}


@router.get("/audit-logs")
def admin_audit_logs(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    logs = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)).all()
    return {
        "items": [
            {
                "id": log.id,
                "actor_user_id": log.actor_user_id,
                "action": log.action,
                "target_type": log.target_type,
                "target_id": log.target_id,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
    }


@router.post("/seed-sample")
def admin_seed_sample_data(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    if not settings.allow_sample_data_seed or settings.app_env == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sample data seeding is disabled in this environment",
        )
    result = seed_sample_dataset(db)
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="admin.seed_sample",
            target_type="system",
            details=result,
        )
    )
    db.commit()
    return result
