from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Watchlist(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "watchlists"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    followed_industries: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    followed_keywords: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    items: Mapped[list["WatchlistItem"]] = relationship(back_populates="watchlist", cascade="all, delete-orphan")


class WatchlistItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "watchlist_items"

    watchlist_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False, index=True
    )
    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    watchlist: Mapped["Watchlist"] = relationship(back_populates="items")
    __table_args__ = (UniqueConstraint("watchlist_id", "problem_id", name="uq_watchlist_problem"),)


class SavedOpportunity(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "saved_opportunities"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    __table_args__ = (UniqueConstraint("user_id", "problem_id", name="uq_saved_user_problem"),)


class ValidationProject(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "validation_projects"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planning", nullable=False, index=True)
    # AI/deterministic suggested hypotheses (explicitly separated from observed validation outcomes)
    interview_questions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    survey_questions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    landing_page_concept: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    positioning: Mapped[str] = mapped_column(Text, default="", nullable=False)
    value_proposition: Mapped[str] = mapped_column(Text, default="", nullable=False)
    mvp_features: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    pricing_hypotheses: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    milestones: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    evidence_checklist: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # Real-world recorded outcomes
    signups_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    waitlist_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    preorders_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    interviews: Mapped[list["ValidationInterview"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    responses: Mapped[list["ValidationResponse"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ValidationInterview(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "validation_interviews"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("validation_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    interviewee_role: Mapped[str] = mapped_column(String(150), nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), default="neutral", nullable=False)
    willing_to_pay: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    conducted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    project: Mapped["ValidationProject"] = relationship(back_populates="interviews")


class ValidationResponse(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "validation_responses"

    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("validation_projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(String(64), default="survey", nullable=False)
    sentiment: Mapped[str] = mapped_column(String(32), default="neutral", nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
    converted_to_signup: Mapped[bool] = mapped_column(default=False, nullable=False)

    project: Mapped["ValidationProject"] = relationship(back_populates="responses")
