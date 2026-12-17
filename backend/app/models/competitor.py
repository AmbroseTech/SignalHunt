from typing import Optional

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class Competitor(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "competitors"

    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    positioning: Mapped[str] = mapped_column(Text, default="Not yet verified from public sources", nullable=False)
    target_customers: Mapped[str] = mapped_column(String(255), default="Unavailable", nullable=False)
    public_pricing: Mapped[str] = mapped_column(String(255), default="Unavailable (unverified)", nullable=False)
    advertised_features: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    products: Mapped[list["CompetitorProduct"]] = relationship(
        back_populates="competitor", cascade="all, delete-orphan"
    )


class CompetitorProduct(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "competitor_products"

    competitor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    pricing_summary: Mapped[str] = mapped_column(String(255), default="Unavailable (unverified)", nullable=False)

    competitor: Mapped["Competitor"] = relationship(back_populates="products")


class CompetitorObservation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "competitor_observations"

    competitor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    complaint_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    missing_capabilities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    added_manually: Mapped[bool] = mapped_column(default=False, nullable=False)

    competitor: Mapped["Competitor"] = relationship()
