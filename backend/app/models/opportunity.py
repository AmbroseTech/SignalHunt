from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class OpportunityAnalysis(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "opportunity_analyses"

    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    executive_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, default="", nullable=False)
    who_experiences_it: Mapped[str] = mapped_column(Text, default="", nullable=False)
    inadequacy_of_existing: Mapped[str] = mapped_column(Text, default="", nullable=False)
    current_workarounds: Mapped[str] = mapped_column(Text, default="", nullable=False)
    potential_products: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    smallest_viable_solution: Mapped[str] = mapped_column(Text, default="", nullable=False)
    differentiation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    monetization_hypotheses: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    validation_strategy: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    generation_method: Mapped[str] = mapped_column(String(40), default="deterministic", nullable=False)
    model_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    epistemic_notice: Mapped[str] = mapped_column(
        Text,
        default="Observed evidence comes from linked source records. Product, monetization, and validation sections are structured hypotheses, not verified market demand.",
        nullable=False,
    )

    problem = relationship("Problem")


class OpportunityScore(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "opportunity_scores"

    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    total_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="scored", nullable=False)
    dimensions: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    weights: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    insufficient_data_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class TrendSnapshot(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "trend_snapshots"

    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    window_label: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    mention_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    previous_mention_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    growth_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    trend_status: Mapped[str] = mapped_column(String(32), default="insufficient_history", nullable=False)
    has_sufficient_history: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
