"""Competitor and Solution Intelligence endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.competitor import Competitor, CompetitorObservation
from app.models.problem import Problem
from app.models.user import User
from app.schemas.common import CompetitorCreateRequest
from app.security.deps import get_current_user

router = APIRouter(prefix="/competitors", tags=["Competitors"])


@router.get("")
def list_competitors(db: Session = Depends(get_db)) -> dict:
    comps = db.scalars(select(Competitor).order_by(Competitor.name)).all()
    items = []
    for c in comps:
        obs_list = db.scalars(select(CompetitorObservation).where(CompetitorObservation.competitor_id == c.id)).all()
        items.append(
            {
                "id": c.id,
                "name": c.name,
                "website": c.website,
                "positioning": c.positioning,
                "target_customers": c.target_customers,
                "public_pricing": c.public_pricing,
                "advertised_features": c.advertised_features or [],
                "linked_problems_count": len(obs_list),
                "common_complaints": [o.complaint_summary for o in obs_list if o.complaint_summary][:5],
                "missing_capabilities": sorted({cap for o in obs_list for cap in (o.missing_capabilities or [])})[:10],
            }
        )
    return {"items": items, "total": len(items)}


@router.post("", status_code=status.HTTP_201_CREATED)
def add_competitor(
    payload: CompetitorCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    comp = db.scalar(select(Competitor).where(Competitor.name == payload.name.strip()))
    if comp is None:
        comp = Competitor(
            name=payload.name.strip(),
            website=payload.website,
            positioning=payload.positioning,
            target_customers=payload.target_customers,
            public_pricing=payload.public_pricing,
            advertised_features=payload.advertised_features,
        )
        db.add(comp)
        db.flush()
    else:
        if payload.website:
            comp.website = payload.website
        if payload.public_pricing:
            comp.public_pricing = payload.public_pricing
        if payload.positioning:
            comp.positioning = payload.positioning

    if payload.problem_id:
        problem = db.get(Problem, payload.problem_id)
        if problem is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
        db.add(
            CompetitorObservation(
                competitor_id=comp.id,
                problem_id=problem.id,
                complaint_summary=payload.complaint_summary,
                missing_capabilities=payload.missing_capabilities,
                added_manually=True,
            )
        )
    db.commit()
    db.refresh(comp)
    return {"id": comp.id, "name": comp.name, "public_pricing": comp.public_pricing}
