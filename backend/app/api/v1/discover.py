"""Discovery Engine and Problem endpoints with combined multi-facet filtering and pagination."""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.intelligence.pipeline import refresh_problem_intelligence
from app.models.opportunity import OpportunityScore
from app.models.problem import Category, Industry, Problem, ProblemEvidence
from app.models.user import User
from app.schemas.common import MergeProblemRequest
from app.security.deps import get_current_user

router = APIRouter(tags=["Discovery"])


def serialize_problem(problem: Problem, score: Optional[OpportunityScore] = None) -> dict:
    return {
        "id": problem.id,
        "slug": problem.slug,
        "title": problem.title,
        "description": problem.description,
        "industry": {"id": problem.industry.id, "slug": problem.industry.slug, "name": problem.industry.name}
        if problem.industry
        else None,
        "category": {"id": problem.category.id, "slug": problem.category.slug, "name": problem.category.name}
        if problem.category
        else None,
        "cluster_id": problem.cluster_id,
        "affected_segment": problem.affected_segment,
        "main_frustration": problem.main_frustration,
        "existing_workaround": problem.existing_workaround,
        "mentioned_alternatives": problem.mentioned_alternatives or [],
        "geographic_market": problem.geographic_market,
        "sentiment": problem.sentiment,
        "severity_score": problem.severity_score,
        "frequency_count": problem.frequency_count,
        "growth_rate": problem.growth_rate,
        "evidence_quality": problem.evidence_quality,
        "confidence_score": problem.confidence_score,
        "willingness_to_pay_signal": problem.willingness_to_pay_signal,
        "competition_level": problem.competition_level,
        "ai_analysis_status": problem.ai_analysis_status,
        "is_sample_data": problem.is_sample_data,
        "first_observed_at": problem.first_observed_at.isoformat(),
        "last_observed_at": problem.last_observed_at.isoformat(),
        "opportunity_score": {
            "status": score.status,
            "total_score": score.total_score,
            "explanation": score.explanation,
            "insufficient_data_reason": score.insufficient_data_reason,
            "dimensions": score.dimensions,
            "weights": score.weights,
        }
        if score
        else None,
    }


def _query_problems(
    db: Session,
    q: Optional[str],
    industry: Optional[str],
    category: Optional[str],
    source: Optional[str],
    sentiment: Optional[str],
    geographic_market: Optional[str],
    wtp: Optional[str],
    competition: Optional[str],
    min_severity: Optional[float],
    min_frequency: Optional[int],
    min_growth: Optional[float],
    min_score: Optional[float],
    discovered_after: Optional[datetime],
    include_sample: bool,
    sort_by: str,
    page: int,
    page_size: int,
) -> dict:
    stmt = (
        select(Problem, OpportunityScore)
        .outerjoin(OpportunityScore, OpportunityScore.problem_id == Problem.id)
        .where(Problem.deleted_at.is_(None))
    )

    if not include_sample:
        stmt = stmt.where(Problem.is_sample_data.is_(False))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Problem.title.ilike(like),
                Problem.description.ilike(like),
                Problem.main_frustration.ilike(like),
                Problem.affected_segment.ilike(like),
            )
        )
    if industry:
        ind = db.scalar(select(Industry).where(Industry.slug == industry))
        if ind:
            stmt = stmt.where(Problem.industry_id == ind.id)
        else:
            return {"items": [], "total": 0, "page": page, "page_size": page_size}
    if category:
        cat = db.scalar(select(Category).where(Category.slug == category))
        if cat:
            stmt = stmt.where(Problem.category_id == cat.id)
        else:
            return {"items": [], "total": 0, "page": page, "page_size": page_size}
    if source:
        ev_problem_ids = select(ProblemEvidence.problem_id).where(ProblemEvidence.source_name.ilike(f"%{source}%"))
        stmt = stmt.where(Problem.id.in_(ev_problem_ids))
    if sentiment:
        stmt = stmt.where(Problem.sentiment == sentiment)
    if geographic_market:
        stmt = stmt.where(Problem.geographic_market.ilike(f"%{geographic_market}%"))
    if wtp:
        stmt = stmt.where(Problem.willingness_to_pay_signal == wtp)
    if competition:
        stmt = stmt.where(Problem.competition_level == competition)
    if min_severity is not None:
        stmt = stmt.where(Problem.severity_score >= min_severity)
    if min_frequency is not None:
        stmt = stmt.where(Problem.frequency_count >= min_frequency)
    if min_growth is not None:
        stmt = stmt.where(Problem.growth_rate >= min_growth)
    if min_score is not None:
        stmt = stmt.where(OpportunityScore.total_score >= min_score)
    if discovered_after is not None:
        stmt = stmt.where(Problem.first_observed_at >= discovered_after)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    sort_map = {
        "score": OpportunityScore.total_score.desc().nulls_last(),
        "frequency": Problem.frequency_count.desc(),
        "severity": Problem.severity_score.desc(),
        "growth": Problem.growth_rate.desc(),
        "recent": Problem.last_observed_at.desc(),
    }
    order_clause = sort_map.get(sort_by, OpportunityScore.total_score.desc().nulls_last())
    rows = db.execute(stmt.order_by(order_clause, Problem.last_observed_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()

    return {
        "items": [serialize_problem(p, s) for p, s in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/discover")
def discover(
    q: Optional[str] = None,
    industry: Optional[str] = None,
    category: Optional[str] = None,
    source: Optional[str] = None,
    sentiment: Optional[str] = None,
    geographic_market: Optional[str] = None,
    wtp: Optional[str] = None,
    competition: Optional[str] = None,
    min_severity: Optional[float] = Query(default=None, ge=0, le=100),
    min_frequency: Optional[int] = Query(default=None, ge=1),
    min_growth: Optional[float] = None,
    min_score: Optional[float] = Query(default=None, ge=0, le=100),
    discovered_after: Optional[datetime] = None,
    include_sample: bool = True,
    sort_by: str = Query(default="score", pattern="^(score|frequency|severity|growth|recent)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    return _query_problems(
        db, q, industry, category, source, sentiment, geographic_market, wtp, competition,
        min_severity, min_frequency, min_growth, min_score, discovered_after, include_sample,
        sort_by, page, page_size,
    )


@router.get("/problems")
def list_problems(
    q: Optional[str] = None,
    industry: Optional[str] = None,
    category: Optional[str] = None,
    include_sample: bool = True,
    sort_by: str = Query(default="recent", pattern="^(score|frequency|severity|growth|recent)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    return _query_problems(
        db, q, industry, category, None, None, None, None, None,
        None, None, None, None, None, include_sample, sort_by, page, page_size,
    )


@router.get("/problems/{problem_id}")
def get_problem(problem_id: str, db: Session = Depends(get_db)) -> dict:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == problem.id))
    return serialize_problem(problem, score)


@router.get("/problems/{problem_id}/evidence")
def get_problem_evidence(problem_id: str, db: Session = Depends(get_db)) -> dict:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
    rows = db.scalars(
        select(ProblemEvidence).where(ProblemEvidence.problem_id == problem_id).order_by(ProblemEvidence.observed_at.desc())
    ).all()
    return {
        "problem_id": problem_id,
        "count": len(rows),
        "items": [
            {
                "id": ev.id,
                "source_name": ev.source_name,
                "source_url": ev.source_url,
                "excerpt": ev.excerpt,
                "sentiment": ev.sentiment,
                "is_feature_request": ev.is_feature_request,
                "has_wtp_signal": ev.has_wtp_signal,
                "observed_at": ev.observed_at.isoformat(),
            }
            for ev in rows
        ],
    }


@router.post("/problems/{problem_id}/merge")
def merge_problem(
    problem_id: str,
    payload: MergeProblemRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Allow users to review and correct problem groupings by merging duplicate problems."""
    src = db.get(Problem, problem_id)
    tgt = db.get(Problem, payload.target_problem_id)
    if not src or not tgt or src.id == tgt.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid source or target problem")

    evidence_rows = db.scalars(select(ProblemEvidence).where(ProblemEvidence.problem_id == src.id)).all()
    for ev in evidence_rows:
        ev.problem_id = tgt.id
    tgt.frequency_count += src.frequency_count
    tgt.mentioned_alternatives = sorted(set(tgt.mentioned_alternatives or []) | set(src.mentioned_alternatives or []))
    src.deleted_at = datetime.now()
    db.flush()
    refresh_problem_intelligence(db, tgt, run_analysis=True)
    db.commit()
    return {"status": "merged", "target_problem_id": tgt.id, "evidence_moved": len(evidence_rows)}


@router.get("/industries")
def list_industries(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(Industry).order_by(Industry.name)).all()
    return [{"id": i.id, "slug": i.slug, "name": i.name} for i in rows]


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(Category).order_by(Category.name)).all()
    return [{"id": c.id, "slug": c.slug, "name": c.name} for c in rows]
