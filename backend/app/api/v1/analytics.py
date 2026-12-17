"""Dashboard and Customer Voice Analytics computed strictly from stored database records."""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.opportunity import OpportunityScore
from app.models.problem import Industry, Problem, ProblemEvidence
from app.models.source import SourceRegistry
from app.models.user import User
from app.models.workspace import SavedOpportunity
from app.security.deps import get_optional_user

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard")
def get_dashboard_analytics(
    include_sample: bool = True,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    base_filter = [Problem.deleted_at.is_(None)]
    if not include_sample:
        base_filter.append(Problem.is_sample_data.is_(False))

    total_problems = db.scalar(select(func.count(Problem.id)).where(*base_filter)) or 0
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    new_this_week = db.scalar(
        select(func.count(Problem.id)).where(*base_filter, Problem.first_observed_at >= week_ago)
    ) or 0
    sample_count = db.scalar(
        select(func.count(Problem.id)).where(Problem.deleted_at.is_(None), Problem.is_sample_data.is_(True))
    ) or 0

    emerging_count = db.scalar(
        select(func.count(Problem.id)).where(*base_filter, Problem.growth_rate >= 25.0)
    ) or 0

    # Trending industries by problem count
    ind_rows = db.execute(
        select(Industry.name, Industry.slug, func.count(Problem.id).label("cnt"))
        .join(Problem, Problem.industry_id == Industry.id)
        .where(*base_filter)
        .group_by(Industry.id)
        .order_by(func.count(Problem.id).desc())
        .limit(8)
    ).all()

    top_opps = db.execute(
        select(Problem, OpportunityScore)
        .outerjoin(OpportunityScore, OpportunityScore.problem_id == Problem.id)
        .where(*base_filter)
        .order_by(OpportunityScore.total_score.desc().nulls_last(), Problem.frequency_count.desc())
        .limit(6)
    ).all()

    recent_opps = db.scalars(
        select(Problem).where(*base_filter).order_by(Problem.last_observed_at.desc()).limit(6)
    ).all()

    saved_count = 0
    if user:
        saved_count = db.scalar(select(func.count(SavedOpportunity.id)).where(SavedOpportunity.user_id == user.id)) or 0

    sources = db.scalars(select(SourceRegistry)).all()

    return {
        "total_problems": total_problems,
        "new_problems_this_week": new_this_week,
        "emerging_opportunities": emerging_count,
        "saved_opportunities_count": saved_count,
        "sample_records_included": sample_count if include_sample else 0,
        "trending_industries": [{"name": r[0], "slug": r[1], "count": r[2]} for r in ind_rows],
        "most_common_frustrations": [
            {
                "problem_id": p.id,
                "title": p.title,
                "frustration": p.main_frustration,
                "frequency_count": p.frequency_count,
            }
            for p, _ in top_opps
        ],
        "top_opportunities": [
            {
                "id": p.id,
                "slug": p.slug,
                "title": p.title,
                "industry": p.industry.name if p.industry else "General",
                "frequency_count": p.frequency_count,
                "total_score": s.total_score if s else None,
                "score_status": s.status if s else "unscored",
                "is_sample_data": p.is_sample_data,
            }
            for p, s in top_opps
        ],
        "recently_updated": [
            {
                "id": p.id,
                "slug": p.slug,
                "title": p.title,
                "last_observed_at": p.last_observed_at.isoformat(),
                "frequency_count": p.frequency_count,
            }
            for p in recent_opps
        ],
        "source_health": {
            "total": len(sources),
            "active": sum(1 for s in sources if s.is_enabled and s.status == "active"),
            "degraded": sum(1 for s in sources if s.status in ("degraded", "error")),
            "records_collected": sum(s.records_collected for s in sources),
        },
    }


@router.get("/customer-voice")
def customer_voice_analytics(
    industry: Optional[str] = None,
    source: Optional[str] = None,
    product: Optional[str] = None,
    include_sample: bool = True,
    db: Session = Depends(get_db),
) -> dict:
    """Customer Voice Analytics — every insight is traceable to ProblemEvidence records."""
    stmt = select(ProblemEvidence, Problem).join(Problem, Problem.id == ProblemEvidence.problem_id).where(Problem.deleted_at.is_(None))
    if not include_sample:
        stmt = stmt.where(Problem.is_sample_data.is_(False))
    if industry:
        ind = db.scalar(select(Industry).where(Industry.slug == industry))
        if ind:
            stmt = stmt.where(Problem.industry_id == ind.id)
    if source:
        stmt = stmt.where(ProblemEvidence.source_name.ilike(f"%{source}%"))

    rows = db.execute(stmt.order_by(ProblemEvidence.observed_at.desc()).limit(250)).all()
    if product:
        p_low = product.lower()
        rows = [
            (ev, prob)
            for ev, prob in rows
            if any(p_low in alt.lower() for alt in (prob.mentioned_alternatives or []))
            or p_low in ev.excerpt.lower()
        ]

    sentiment_counts = {"negative": 0, "mixed": 0, "positive": 0}
    feature_requests = []
    wtp_signals = []
    workarounds = []
    complaints = []

    seen_workarounds: set[str] = set()
    for ev, prob in rows:
        sentiment_counts[ev.sentiment] = sentiment_counts.get(ev.sentiment, 0) + 1
        record = {
            "evidence_id": ev.id,
            "problem_id": prob.id,
            "problem_title": prob.title,
            "source_name": ev.source_name,
            "source_url": ev.source_url,
            "excerpt": ev.excerpt[:260],
            "observed_at": ev.observed_at.isoformat(),
        }
        if ev.is_feature_request and len(feature_requests) < 15:
            feature_requests.append(record)
        if ev.has_wtp_signal and len(wtp_signals) < 15:
            wtp_signals.append(record)
        if ev.sentiment == "negative" and len(complaints) < 15:
            complaints.append(record)
        if prob.existing_workaround and "No explicit workaround" not in prob.existing_workaround:
            if prob.id not in seen_workarounds and len(workarounds) < 15:
                seen_workarounds.add(prob.id)
                workarounds.append(
                    {
                        "problem_id": prob.id,
                        "problem_title": prob.title,
                        "workaround": prob.existing_workaround,
                        "source_url": ev.source_url,
                    }
                )

    return {
        "total_evidence_records": len(rows),
        "sentiment_breakdown": sentiment_counts,
        "repeated_complaints": complaints,
        "requested_features": feature_requests,
        "purchasing_motivations_and_wtp": wtp_signals,
        "existing_workarounds": workarounds,
    }
