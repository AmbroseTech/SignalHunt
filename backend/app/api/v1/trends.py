"""Trend Radar endpoints built strictly from stored observation records."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.intelligence.trends import compute_trend_metrics
from app.models.opportunity import TrendSnapshot
from app.models.problem import Problem, ProblemEvidence

router = APIRouter(prefix="/trends", tags=["Trends"])


@router.get("")
def list_trends(
    window: str = Query(default="30d", pattern="^(24h|7d|30d|90d|all)$"),
    include_sample: bool = True,
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(Problem).where(Problem.deleted_at.is_(None))
    if not include_sample:
        stmt = stmt.where(Problem.is_sample_data.is_(False))
    problems = db.scalars(stmt).all()

    items = []
    for p in problems:
        dates = db.scalars(select(ProblemEvidence.observed_at).where(ProblemEvidence.problem_id == p.id)).all()
        metrics = compute_trend_metrics(list(dates), window_label=window)
        items.append(
            {
                "problem_id": p.id,
                "slug": p.slug,
                "title": p.title,
                "industry": p.industry.name if p.industry else "General",
                "window": metrics.window_label,
                "mention_count": metrics.mention_count,
                "previous_mention_count": metrics.previous_mention_count,
                "growth_pct": metrics.growth_pct,
                "trend_status": metrics.trend_status,
                "has_sufficient_history": metrics.has_sufficient_history,
                "is_sample_data": p.is_sample_data,
            }
        )

    items.sort(key=lambda x: (x["has_sufficient_history"], x["growth_pct"] or -999, x["mention_count"]), reverse=True)
    return {"window": window, "items": items}


@router.get("/emerging")
def emerging_trends(
    window: str = Query(default="30d", pattern="^(24h|7d|30d|90d|all)$"),
    include_sample: bool = True,
    db: Session = Depends(get_db),
) -> dict:
    data = list_trends(window=window, include_sample=include_sample, db=db)
    emerging = [
        item
        for item in data["items"]
        if item["has_sufficient_history"] and item["trend_status"] in ("emerging", "rising")
    ]
    return {"window": window, "items": emerging}


@router.get("/{problem_id}/history")
def trend_history(problem_id: str, db: Session = Depends(get_db)) -> dict:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")

    evidence = db.scalars(
        select(ProblemEvidence).where(ProblemEvidence.problem_id == problem_id).order_by(ProblemEvidence.observed_at.asc())
    ).all()
    buckets: dict[str, int] = {}
    for ev in evidence:
        day = ev.observed_at.date().isoformat()
        buckets[day] = buckets.get(day, 0) + 1

    snapshots = db.scalars(
        select(TrendSnapshot)
        .where(TrendSnapshot.problem_id == problem_id)
        .order_by(TrendSnapshot.snapshot_at.asc())
        .limit(60)
    ).all()

    return {
        "problem_id": problem_id,
        "daily_observations": [{"date": k, "mentions": v} for k, v in sorted(buckets.items())],
        "snapshots": [
            {
                "window_label": s.window_label,
                "snapshot_at": s.snapshot_at.isoformat(),
                "mention_count": s.mention_count,
                "growth_pct": s.growth_pct,
                "trend_status": s.trend_status,
                "has_sufficient_history": s.has_sufficient_history,
            }
            for s in snapshots
        ],
    }
