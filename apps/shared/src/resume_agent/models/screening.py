import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from resume_agent.db.base import Base
from resume_agent.enums import ScreeningStatus
from resume_agent.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from resume_agent.models.job import Job
    from resume_agent.models.resume import Resume
    from resume_agent.models.screening_result import ScreeningResult


class Screening(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "screenings"
    __table_args__ = (
        Index("ix_screenings_job_id", "job_id"),
        Index("ix_screenings_status_created_at", "status", "created_at"),
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ScreeningStatus.PENDING.value,
        server_default=ScreeningStatus.PENDING.value,
    )
    resume_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    job: Mapped["Job"] = relationship(back_populates="screenings")
    resumes: Mapped[list["Resume"]] = relationship(
        back_populates="screening",
        cascade="all, delete-orphan",
    )
    results: Mapped[list["ScreeningResult"]] = relationship(
        back_populates="screening",
        cascade="all, delete-orphan",
    )
