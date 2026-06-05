import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from resume_agent.db.base import Base
from resume_agent.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from resume_agent.models.resume import Resume
    from resume_agent.models.screening import Screening


class ScreeningResult(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "screening_results"
    __table_args__ = (
        UniqueConstraint(
            "screening_id",
            "rank",
            name="uq_screening_results_screening_id_rank",
        ),
        Index("ix_screening_results_screening_id", "screening_id"),
    )

    screening_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("screenings.id", ondelete="CASCADE"),
        nullable=False,
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    total_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    recommendation_level: Mapped[str] = mapped_column(String(10), nullable=False)
    recommendation_reason: Mapped[str] = mapped_column(Text, nullable=False)
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    screening: Mapped["Screening"] = relationship(back_populates="results")
    resume: Mapped["Resume"] = relationship(back_populates="screening_result")
