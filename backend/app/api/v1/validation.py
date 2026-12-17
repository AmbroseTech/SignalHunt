"""Opportunity Validation Lab: separates AI/deterministic hypotheses from real-world customer evidence."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.opportunity import OpportunityAnalysis
from app.models.problem import Problem
from app.models.user import User
from app.models.workspace import ValidationInterview, ValidationProject, ValidationResponse
from app.schemas.common import (
    ValidationInterviewCreateRequest,
    ValidationProjectCreateRequest,
    ValidationProjectUpdateRequest,
    ValidationResponseCreateRequest,
)
from app.security.deps import get_current_user

router = APIRouter(prefix="/validation", tags=["Validation Lab"])


def _serialize_project(p: ValidationProject) -> dict:
    positive_interviews = sum(1 for i in p.interviews if i.outcome == "positive")
    negative_interviews = sum(1 for i in p.interviews if i.outcome == "negative")
    return {
        "id": p.id,
        "problem_id": p.problem_id,
        "title": p.title,
        "status": p.status,
        "hypotheses": {
            "notice": "Generated suggestions — NOT verified market demand until confirmed by real customer evidence.",
            "interview_questions": p.interview_questions or [],
            "survey_questions": p.survey_questions or [],
            "landing_page_concept": p.landing_page_concept or {},
            "positioning": p.positioning,
            "value_proposition": p.value_proposition,
            "mvp_features": p.mvp_features or [],
            "pricing_hypotheses": p.pricing_hypotheses or [],
            "milestones": p.milestones or [],
            "evidence_checklist": p.evidence_checklist or [],
        },
        "observed_outcomes": {
            "interviews_total": len(p.interviews),
            "positive_interviews": positive_interviews,
            "negative_interviews": negative_interviews,
            "responses_total": len(p.responses),
            "signups_count": p.signups_count,
            "waitlist_count": p.waitlist_count,
            "preorders_count": p.preorders_count,
        },
        "interviews": [
            {
                "id": i.id,
                "interviewee_role": i.interviewee_role,
                "outcome": i.outcome,
                "willing_to_pay": i.willing_to_pay,
                "notes": i.notes,
                "conducted_at": i.conducted_at.isoformat(),
            }
            for i in p.interviews
        ],
        "responses": [
            {
                "id": r.id,
                "channel": r.channel,
                "sentiment": r.sentiment,
                "feedback": r.feedback,
                "converted_to_signup": r.converted_to_signup,
                "created_at": r.created_at.isoformat(),
            }
            for r in p.responses
        ],
        "created_at": p.created_at.isoformat(),
    }


@router.get("/projects")
def list_validation_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(
        select(ValidationProject).where(ValidationProject.user_id == user.id).order_by(ValidationProject.created_at.desc())
    ).all()
    return {"items": [_serialize_project(p) for p in rows]}


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_validation_project(
    payload: ValidationProjectCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    problem = db.get(Problem, payload.problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")

    analysis = db.scalar(select(OpportunityAnalysis).where(OpportunityAnalysis.problem_id == problem.id))
    title = (payload.title or f"Validation: {problem.title}")[:200]

    project = ValidationProject(
        user_id=user.id,
        problem_id=problem.id,
        title=title,
        status="planning",
        interview_questions=[
            f"Walk me through the last time you encountered: {problem.title[:100]}?",
            f"What tools or workarounds (e.g., {problem.existing_workaround[:80]}) do you use today?",
            "How much time or money does this issue cost your team each month?",
            "Have you tried paying for any existing solution? Why did it fall short?",
            "What would a minimum useful solution need to do on day one?",
        ],
        survey_questions=[
            f"How frequently do you experience '{problem.title[:90]}'? (Daily / Weekly / Monthly / Rarely)",
            "How painful is this workflow on a 1-5 scale?",
            "What existing tools do you currently use to handle this?",
            "Would your team have budget for a dedicated solution if it eliminated this manual work?",
        ],
        landing_page_concept={
            "headline": f"Eliminate {problem.title[:70]}",
            "subheadline": f"Built for {problem.affected_segment} tired of manual workarounds.",
            "cta": "Request Early Access",
        },
        positioning=analysis.differentiation if analysis else f"Focused solution for {problem.affected_segment}",
        value_proposition=analysis.smallest_viable_solution if analysis else problem.main_frustration,
        mvp_features=[
            "Direct import/integration with the top mentioned existing workflow tool",
            "Automated resolution of the primary observed bottleneck",
            "Audit trail and exportable results",
        ],
        pricing_hypotheses=(
            analysis.monetization_hypotheses
            if analysis and analysis.monetization_hypotheses
            else ["Starter $19/mo (unvalidated hypothesis)", "Team $79/mo (unvalidated hypothesis)"]
        ),
        milestones=[
            {"step": "Conduct 10 discovery interviews", "done": False},
            {"step": "Confirm at least 5 interviewees actively seek a better tool", "done": False},
            {"step": "Capture 25 qualified waitlist signups from landing page", "done": False},
            {"step": "Deliver prototype to 3 design partners", "done": False},
        ],
        evidence_checklist=[
            "Linked public problem evidence reviewed",
            "Current workaround cost quantified in real interviews",
            "Decision-maker and budget owner confirmed",
        ],
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _serialize_project(project)


@router.get("/projects/{project_id}")
def get_validation_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = db.get(ValidationProject, project_id)
    if project is None or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Validation project not found")
    return _serialize_project(project)


@router.put("/projects/{project_id}")
def update_validation_project(
    project_id: str,
    payload: ValidationProjectUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = db.get(ValidationProject, project_id)
    if project is None or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Validation project not found")
    if payload.status is not None:
        project.status = payload.status
    if payload.signups_count is not None:
        project.signups_count = payload.signups_count
    if payload.waitlist_count is not None:
        project.waitlist_count = payload.waitlist_count
    if payload.preorders_count is not None:
        project.preorders_count = payload.preorders_count
    db.commit()
    db.refresh(project)
    return _serialize_project(project)


@router.post("/projects/{project_id}/interviews", status_code=status.HTTP_201_CREATED)
def add_validation_interview(
    project_id: str,
    payload: ValidationInterviewCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = db.get(ValidationProject, project_id)
    if project is None or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Validation project not found")
    interview = ValidationInterview(
        project_id=project.id,
        interviewee_role=payload.interviewee_role.strip(),
        outcome=payload.outcome,
        willing_to_pay=payload.willing_to_pay,
        notes=payload.notes.strip(),
        conducted_at=datetime.now(timezone.utc),
    )
    db.add(interview)
    if project.status == "planning":
        project.status = "interviewing"
    db.commit()
    db.refresh(project)
    return _serialize_project(project)


@router.post("/projects/{project_id}/responses", status_code=status.HTTP_201_CREATED)
def add_validation_response(
    project_id: str,
    payload: ValidationResponseCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = db.get(ValidationProject, project_id)
    if project is None or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Validation project not found")
    resp = ValidationResponse(
        project_id=project.id,
        channel=payload.channel.strip(),
        sentiment=payload.sentiment,
        feedback=payload.feedback.strip(),
        converted_to_signup=payload.converted_to_signup,
    )
    db.add(resp)
    if payload.converted_to_signup:
        project.signups_count += 1
    db.commit()
    db.refresh(project)
    return _serialize_project(project)
