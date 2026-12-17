from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Industry(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "industries"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)


class Category(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "categories"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)


class ProblemCluster(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "problem_clusters"

    label: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    member_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    similarity_threshold: Mapped[float] = mapped_column(Float, default=0.35, nullable=False)
    reviewed_by_human: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Problem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "problems"

    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    industry_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("industries.id"), nullable=True, index=True
    )
    category_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("categories.id"), nullable=True, index=True
    )
    cluster_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("problem_clusters.id"), nullable=True, index=True
    )
    affected_segment: Mapped[str] = mapped_column(String(255), default="General users", nullable=False)
    main_frustration: Mapped[str] = mapped_column(Text, default="", nullable=False)
    existing_workaround: Mapped[str] = mapped_column(Text, default="", nullable=False)
    mentioned_alternatives: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    geographic_market: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    sentiment: Mapped[str] = mapped_column(String(32), default="negative", nullable=False, index=True)
    severity_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False, index=True)
    frequency_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False, index=True)
    growth_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    evidence_quality: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    willingness_to_pay_signal: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False, index=True)
    competition_level: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False, index=True)
    ai_analysis_status: Mapped[str] = mapped_column(String(32), default="deterministic", nullable=False)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    first_observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    last_observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    industry: Mapped[Optional["Industry"]] = relationship()
    category: Mapped[Optional["Category"]] = relationship()
    cluster: Mapped[Optional["ProblemCluster"]] = relationship()
    evidence_items: Mapped[list["ProblemEvidence"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_problems_industry_category", "industry_id", "category_id"),)


class ProblemEvidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "problem_evidence"

    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    raw_document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(32), default="negative", nullable=False)
    is_feature_request: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_wtp_signal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    problem: Mapped["Problem"] = relationship(back_populates="evidence_items")
