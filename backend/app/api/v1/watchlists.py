"""Watchlists and Saved Opportunities endpoints with entitlement checks."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.billing.provider import get_user_entitlements
from app.core.database import get_db
from app.models.opportunity import OpportunityScore
from app.models.problem import Problem
from app.models.user import User
from app.models.workspace import SavedOpportunity, Watchlist, WatchlistItem
from app.schemas.common import (
    SaveOpportunityRequest,
    WatchlistCreateRequest,
    WatchlistItemAddRequest,
    WatchlistUpdateRequest,
)
from app.security.deps import get_current_user

router = APIRouter(tags=["Watchlists"])


def _serialize_watchlist(db: Session, wl: Watchlist) -> dict:
    items_out = []
    for item in wl.items:
        problem = db.get(Problem, item.problem_id)
        if not problem or problem.deleted_at is not None:
            continue
        score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == problem.id))
        items_out.append(
            {
                "id": item.id,
                "problem_id": problem.id,
                "title": problem.title,
                "slug": problem.slug,
                "industry": problem.industry.name if problem.industry else "General",
                "frequency_count": problem.frequency_count,
                "total_score": score.total_score if score else None,
                "notes": item.notes,
            }
        )
    return {
        "id": wl.id,
        "name": wl.name,
        "description": wl.description,
        "followed_industries": wl.followed_industries or [],
        "followed_keywords": wl.followed_keywords or [],
        "items": items_out,
        "created_at": wl.created_at.isoformat(),
    }


@router.get("/watchlists")
def list_watchlists(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Watchlist).where(Watchlist.user_id == user.id).order_by(Watchlist.created_at.desc())).all()
    return {"items": [_serialize_watchlist(db, w) for w in rows]}


@router.post("/watchlists", status_code=status.HTTP_201_CREATED)
def create_watchlist(
    payload: WatchlistCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    entitlements = get_user_entitlements(db, user.id)
    max_wl = int(entitlements.get("max_watchlists", 1))
    current_count = db.scalar(select(func.count(Watchlist.id)).where(Watchlist.user_id == user.id)) or 0
    if user.role.name != "admin" and current_count >= max_wl:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Plan limit reached ({max_wl} watchlist(s)). Upgrade your plan to create more watchlists.",
        )

    wl = Watchlist(
        user_id=user.id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        followed_industries=payload.followed_industries,
        followed_keywords=payload.followed_keywords,
    )
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return _serialize_watchlist(db, wl)


@router.put("/watchlists/{watchlist_id}")
def update_watchlist(
    watchlist_id: str,
    payload: WatchlistUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    wl = db.get(Watchlist, watchlist_id)
    if wl is None or wl.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist not found")
    if payload.name is not None:
        wl.name = payload.name.strip()
    if payload.description is not None:
        wl.description = payload.description.strip()
    if payload.followed_industries is not None:
        wl.followed_industries = payload.followed_industries
    if payload.followed_keywords is not None:
        wl.followed_keywords = payload.followed_keywords
    db.commit()
    db.refresh(wl)
    return _serialize_watchlist(db, wl)


@router.delete("/watchlists/{watchlist_id}")
def delete_watchlist(
    watchlist_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    wl = db.get(Watchlist, watchlist_id)
    if wl is None or wl.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist not found")
    db.delete(wl)
    db.commit()
    return {"status": "deleted"}


@router.post("/watchlists/{watchlist_id}/items", status_code=status.HTTP_201_CREATED)
def add_watchlist_item(
    watchlist_id: str,
    payload: WatchlistItemAddRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    wl = db.get(Watchlist, watchlist_id)
    if wl is None or wl.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist not found")
    problem = db.get(Problem, payload.problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")

    existing = db.scalar(
        select(WatchlistItem).where(WatchlistItem.watchlist_id == wl.id, WatchlistItem.problem_id == problem.id)
    )
    if existing:
        existing.notes = payload.notes
    else:
        db.add(WatchlistItem(watchlist_id=wl.id, problem_id=problem.id, notes=payload.notes))
    db.commit()
    db.refresh(wl)
    return _serialize_watchlist(db, wl)


@router.delete("/watchlists/{watchlist_id}/items/{problem_id}")
def remove_watchlist_item(
    watchlist_id: str,
    problem_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    wl = db.get(Watchlist, watchlist_id)
    if wl is None or wl.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist not found")
    item = db.scalar(
        select(WatchlistItem).where(WatchlistItem.watchlist_id == wl.id, WatchlistItem.problem_id == problem_id)
    )
    if item:
        db.delete(item)
        db.commit()
    return {"status": "removed"}


@router.get("/saved-opportunities")
def list_saved_opportunities(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(
        select(SavedOpportunity).where(SavedOpportunity.user_id == user.id).order_by(SavedOpportunity.created_at.desc())
    ).all()
    items = []
    for row in rows:
        p = db.get(Problem, row.problem_id)
        if not p or p.deleted_at is not None:
            continue
        score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == p.id))
        items.append(
            {
                "id": row.id,
                "problem_id": p.id,
                "slug": p.slug,
                "title": p.title,
                "industry": p.industry.name if p.industry else "General",
                "frequency_count": p.frequency_count,
                "total_score": score.total_score if score else None,
                "notes": row.notes,
                "saved_at": row.created_at.isoformat(),
            }
        )
    return {"items": items}


@router.post("/saved-opportunities", status_code=status.HTTP_201_CREATED)
def save_opportunity(
    payload: SaveOpportunityRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    problem = db.get(Problem, payload.problem_id)
    if problem is None or problem.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found")
    existing = db.scalar(
        select(SavedOpportunity).where(SavedOpportunity.user_id == user.id, SavedOpportunity.problem_id == problem.id)
    )
    if existing:
        existing.notes = payload.notes
        db.commit()
        return {"id": existing.id, "problem_id": problem.id, "status": "already_saved"}
    saved = SavedOpportunity(user_id=user.id, problem_id=problem.id, notes=payload.notes)
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return {"id": saved.id, "problem_id": problem.id, "status": "saved"}


@router.delete("/saved-opportunities/{problem_id}")
def unsave_opportunity(
    problem_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    existing = db.scalar(
        select(SavedOpportunity).where(SavedOpportunity.user_id == user.id, SavedOpportunity.problem_id == problem_id)
    )
    if existing:
        db.delete(existing)
        db.commit()
    return {"status": "unsaved"}
