"""Opportunity intelligence, scoring, report generation, PDF/Markdown export, and shareable cards."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.discover import serialize_problem
from app.core.config import get_settings
from app.core.database import get_db
from app.intelligence.pipeline import refresh_problem_intelligence
from app.models.competitor import CompetitorObservation
from app.models.opportunity import OpportunityAnalysis, OpportunityScore
from app.models.problem import Problem, ProblemEvidence
from app.models.user import User
from app.schemas.common import AnalyzeRequest
from app.security.deps import get_current_user
from app.services.report_export import (
    render_markdown_report,
    render_opportunity_card_svg,
    render_pdf_report,
)

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])


def _serialize_analysis(analysis: Optional[OpportunityAnalysis]) -> Optional[dict]:
    if analysis is None:
        return None
    return {
        "executive_summary": analysis.executive_summary,
        "why_it_matters": analysis.why_it_matters,
        "who_experiences_it": analysis.who_experiences_it,
        "inadequacy_of_existing": analysis.inadequacy_of_existing,
        "current_workarounds": analysis.current_workarounds,
        "potential_products": analysis.potential_products or [],
        "smallest_viable_solution": analysis.smallest_viable_solution,
        "differentiation": analysis.differentiation,
        "monetization_hypotheses": analysis.monetization_hypotheses or [],
        "validation_strategy": analysis.validation_strategy or [],
        "risks": analysis.risks or [],
        "generation_method": analysis.generation_method,
        "model_name": analysis.model_name,
        "epistemic_notice": analysis.epistemic_notice,
        "updated_at": analysis.updated_at.isoformat(),
    }


@router.get("")
def list_opportunities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    include_sample: bool = True,
    db: Session = Depends(get_db),
) -> dict:
    stmt = (
        select(Problem, OpportunityScore)
        .outerjoin(OpportunityScore, OpportunityScore.problem_id == Problem.id)
        .where(Problem.deleted_at.is_(None))
    )
    if not include_sample:
        stmt = stmt.where(Problem.is_sample_data.is_(False))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(OpportunityScore.total_score.desc().nulls_last(), Problem.frequency_count.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [serialize_problem(p, s) for p, s in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{problem_id}")
def get_opportunity(problem_id: str, db: Session = Depends(get_db)) -> dict:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == problem.id))
    analysis = db.scalar(select(OpportunityAnalysis).where(OpportunityAnalysis.problem_id == problem.id))
    evidence = db.scalars(
        select(ProblemEvidence).where(ProblemEvidence.problem_id == problem.id).order_by(ProblemEvidence.observed_at.desc())
    ).all()
    comp_obs = db.scalars(
        select(CompetitorObservation).where(CompetitorObservation.problem_id == problem.id)
    ).all()

    return {
        "problem": serialize_problem(problem, score),
        "analysis": _serialize_analysis(analysis),
        "evidence": [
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
            for ev in evidence
        ],
        "competitors": [
            {
                "id": obs.competitor.id,
                "name": obs.competitor.name,
                "website": obs.competitor.website,
                "positioning": obs.competitor.positioning,
                "public_pricing": obs.competitor.public_pricing,
                "complaint_summary": obs.complaint_summary,
                "missing_capabilities": obs.missing_capabilities or [],
                "source_url": obs.source_url,
            }
            for obs in comp_obs
            if obs.competitor
        ],
    }


@router.post("/{problem_id}/analyze")
def analyze_opportunity(
    problem_id: str,
    payload: Optional[AnalyzeRequest] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    custom_weights = payload.weights if payload else None
    score, analysis = refresh_problem_intelligence(db, problem, run_analysis=True, custom_weights=custom_weights)
    db.commit()
    return {
        "problem": serialize_problem(problem, score),
        "analysis": _serialize_analysis(analysis),
    }


@router.get("/{problem_id}/report")
def get_opportunity_report(
    problem_id: str,
    format: str = Query(default="json", pattern="^(json|markdown|pdf)$"),
    db: Session = Depends(get_db),
):
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == problem.id))
    analysis = db.scalar(select(OpportunityAnalysis).where(OpportunityAnalysis.problem_id == problem.id))
    evidence = db.scalars(
        select(ProblemEvidence).where(ProblemEvidence.problem_id == problem.id).order_by(ProblemEvidence.observed_at.desc())
    ).all()

    if format == "markdown":
        md = render_markdown_report(problem, score, analysis, evidence)
        return Response(
            content=md,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{problem.slug}.md"'},
        )
    if format == "pdf":
        pdf_bytes = render_pdf_report(problem, score, analysis, evidence)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{problem.slug}.pdf"'},
        )
    return {
        "problem": serialize_problem(problem, score),
        "analysis": _serialize_analysis(analysis),
        "evidence_count": len(evidence),
        "markdown": render_markdown_report(problem, score, analysis, evidence),
    }


@router.get("/{problem_id}/card.svg")
def get_opportunity_card_svg(problem_id: str, db: Session = Depends(get_db)) -> Response:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found")
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == problem.id))
    evidence_count = db.scalar(select(func.count(ProblemEvidence.id)).where(ProblemEvidence.problem_id == problem.id)) or 0
    settings = get_settings()
    svg = render_opportunity_card_svg(
        problem, score, evidence_count, f"{settings.app_public_url}/opportunities/{problem.slug}"
    )
    return Response(content=svg, media_type="image/svg+xml")
