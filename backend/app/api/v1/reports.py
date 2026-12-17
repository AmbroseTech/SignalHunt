"""Public and Private Opportunity Reports, Weekly Digest, and Embeddable Widgets."""
import html
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.intelligence.normalizer import slugify
from app.models.growth import PublicReport, ReportView
from app.models.opportunity import OpportunityAnalysis, OpportunityScore
from app.models.problem import Problem, ProblemEvidence
from app.models.user import User
from app.schemas.common import PublicReportCreateRequest, PublicReportUpdateRequest
from app.security.deps import get_current_user

router = APIRouter(prefix="/reports", tags=["Public Reports"])


def _unique_report_slug(db: Session, title: str) -> str:
    base = slugify(title, max_length=140)
    candidate = base
    suffix = 2
    while db.scalar(select(PublicReport.id).where(PublicReport.slug == candidate)) is not None:
        candidate = f"{base[:130]}-{suffix}"
        suffix += 1
    return candidate


def _serialize_report_summary(db: Session, r: PublicReport) -> dict:
    problem = db.get(Problem, r.problem_id)
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == r.problem_id))
    author = db.get(User, r.author_id)
    return {
        "id": r.id,
        "slug": r.slug,
        "title": r.title,
        "summary": r.summary,
        "is_public": r.is_public,
        "collection_slug": r.collection_slug,
        "published_at": r.published_at.isoformat() if r.published_at else None,
        "updated_at": r.updated_at.isoformat(),
        "view_count": r.view_count,
        "author_name": author.full_name or "SignalHunt Researcher" if author else "SignalHunt Researcher",
        "problem_id": r.problem_id,
        "industry": problem.industry.name if problem and problem.industry else "General",
        "evidence_count": problem.frequency_count if problem else 0,
        "total_score": score.total_score if score else None,
    }


@router.get("")
def list_my_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(
        select(PublicReport).where(PublicReport.author_id == user.id).order_by(PublicReport.created_at.desc())
    ).all()
    return {"items": [_serialize_report_summary(db, r) for r in rows]}


@router.get("/public")
def list_public_reports(collection: Optional[str] = None, db: Session = Depends(get_db)) -> dict:
    stmt = select(PublicReport).where(PublicReport.is_public.is_(True))
    if collection:
        stmt = stmt.where(PublicReport.collection_slug == collection)
    rows = db.scalars(stmt.order_by(PublicReport.published_at.desc()).limit(50)).all()
    return {"items": [_serialize_report_summary(db, r) for r in rows]}


@router.get("/public/weekly-digest")
def weekly_digest(db: Session = Depends(get_db)) -> dict:
    """Public weekly opportunity digest (Module 5D)."""
    since = datetime.now(timezone.utc) - timedelta(days=7)
    rows = db.execute(
        select(Problem, OpportunityScore)
        .outerjoin(OpportunityScore, OpportunityScore.problem_id == Problem.id)
        .where(Problem.deleted_at.is_(None), Problem.last_observed_at >= since)
        .order_by(OpportunityScore.total_score.desc().nulls_last(), Problem.frequency_count.desc())
        .limit(10)
    ).all()
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window": "7d",
        "items": [
            {
                "problem_id": p.id,
                "slug": p.slug,
                "title": p.title,
                "industry": p.industry.name if p.industry else "General",
                "evidence_count": p.frequency_count,
                "total_score": s.total_score if s else None,
                "is_sample_data": p.is_sample_data,
            }
            for p, s in rows
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: PublicReportCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    problem = db.get(Problem, payload.problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")

    title = (payload.title or problem.title)[:250]
    report = PublicReport(
        author_id=user.id,
        problem_id=problem.id,
        slug=_unique_report_slug(db, title),
        title=title,
        summary=(payload.summary or problem.main_frustration or problem.description[:400])[:2000],
        is_public=payload.is_public,
        published_at=datetime.now(timezone.utc) if payload.is_public else None,
        collection_slug=slugify(payload.collection_slug) if payload.collection_slug else None,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return _serialize_report_summary(db, report)


@router.get("/public/{slug}")
def get_public_report(slug: str, request: Request, db: Session = Depends(get_db)) -> dict:
    """Publicly accessible SEO opportunity report (no authentication required, no private user notes exposed)."""
    report = db.scalar(select(PublicReport).where(PublicReport.slug == slug, PublicReport.is_public.is_(True)))
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Public report not found")

    report.view_count += 1
    db.add(ReportView(report_id=report.id, referrer=(request.headers.get("referer") or "")[:500] or None))
    db.commit()

    problem = db.get(Problem, report.problem_id)
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == report.problem_id))
    analysis = db.scalar(select(OpportunityAnalysis).where(OpportunityAnalysis.problem_id == report.problem_id))
    evidence = db.scalars(
        select(ProblemEvidence).where(ProblemEvidence.problem_id == report.problem_id).order_by(ProblemEvidence.observed_at.desc()).limit(25)
    ).all()
    author = db.get(User, report.author_id)

    return {
        "id": report.id,
        "slug": report.slug,
        "title": report.title,
        "summary": report.summary,
        "published_at": report.published_at.isoformat() if report.published_at else None,
        "updated_at": report.updated_at.isoformat(),
        "view_count": report.view_count,
        "author_name": author.full_name or "SignalHunt Researcher" if author else "SignalHunt Researcher",
        "cta": "Discover your next opportunity with SignalHunt.",
        "problem": {
            "id": problem.id,
            "title": problem.title,
            "description": problem.description,
            "industry": problem.industry.name if problem.industry else "General",
            "category": problem.category.name if problem.category else "General",
            "affected_segment": problem.affected_segment,
            "frequency_count": problem.frequency_count,
            "growth_rate": problem.growth_rate,
            "is_sample_data": problem.is_sample_data,
        }
        if problem
        else None,
        "score": {
            "status": score.status,
            "total_score": score.total_score,
            "dimensions": score.dimensions,
            "explanation": score.explanation,
            "insufficient_data_reason": score.insufficient_data_reason,
        }
        if score
        else None,
        "analysis": {
            "executive_summary": analysis.executive_summary,
            "why_it_matters": analysis.why_it_matters,
            "who_experiences_it": analysis.who_experiences_it,
            "potential_products": analysis.potential_products,
            "smallest_viable_solution": analysis.smallest_viable_solution,
            "validation_strategy": analysis.validation_strategy,
            "risks": analysis.risks,
            "epistemic_notice": analysis.epistemic_notice,
        }
        if analysis
        else None,
        "evidence": [
            {
                "source_name": ev.source_name,
                "source_url": ev.source_url,
                "excerpt": ev.excerpt[:260],
                "observed_at": ev.observed_at.isoformat(),
            }
            for ev in evidence
        ],
    }


@router.get("/public/{slug}/widget")
def get_embeddable_widget(slug: str, db: Session = Depends(get_db)) -> Response:
    """Embeddable HTML opportunity widget with subtle SignalHunt attribution (Module 5C)."""
    report = db.scalar(select(PublicReport).where(PublicReport.slug == slug, PublicReport.is_public.is_(True)))
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Public report not found")
    problem = db.get(Problem, report.problem_id)
    score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == report.problem_id))
    settings = get_settings()

    title = html.escape(report.title)
    industry = html.escape(problem.industry.name if problem and problem.industry else "Market Intelligence")
    score_str = f"{score.total_score:.0f}/100" if score and score.total_score is not None else "Needs data"
    ev_count = problem.frequency_count if problem else 0
    link = html.escape(f"{settings.app_public_url}/opportunities/{report.slug}")

    widget_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><style>
body{{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#0f172a;color:#f8fafc;padding:16px;}}
.card{{border:1px solid #334155;border-radius:12px;padding:16px;background:#111827;}}
.tag{{font-size:11px;color:#38bdf8;text-transform:uppercase;letter-spacing:0.06em;font-weight:600;}}
h3{{margin:8px 0 12px;font-size:16px;line-height:1.35;}}
.meta{{display:flex;gap:16px;font-size:13px;color:#cbd5e1;margin-bottom:12px;}}
a{{color:#38bdf8;text-decoration:none;font-size:12px;font-weight:600;}}
</style></head><body>
<div class="card">
  <div class="tag">{industry}</div>
  <h3>{title}</h3>
  <div class="meta"><span>Score: <strong>{score_str}</strong></span><span>Evidence: <strong>{ev_count} records</strong></span></div>
  <a href="{link}" target="_blank" rel="noopener noreferrer">View verified evidence on SignalHunt &rarr;</a>
</div></body></html>"""
    return Response(content=widget_html, media_type="text/html; charset=utf-8")


@router.put("/{report_id}")
def update_report(
    report_id: str,
    payload: PublicReportUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    report = db.get(PublicReport, report_id)
    if report is None or report.author_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    if payload.title is not None:
        report.title = payload.title.strip()
    if payload.summary is not None:
        report.summary = payload.summary.strip()
    if payload.is_public is not None:
        report.is_public = payload.is_public
        if payload.is_public and report.published_at is None:
            report.published_at = datetime.now(timezone.utc)
    if payload.collection_slug is not None:
        report.collection_slug = slugify(payload.collection_slug) or None
    db.commit()
    db.refresh(report)
    return _serialize_report_summary(db, report)


@router.delete("/{report_id}")
def delete_report(
    report_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    report = db.get(PublicReport, report_id)
    if report is None or report.author_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    db.delete(report)
    db.commit()
    return {"status": "deleted"}
