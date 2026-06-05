import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from resume_agent.db.base import Base
from resume_agent.enums import ResumeStatus
from resume_agent.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from resume_agent.models.resume_parse import ResumeParse
    from resume_agent.models.screening import Screening
    from resume_agent.models.screening_result import ScreeningResult


class Resume(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resumes"
    __table_args__ = (
        Index("ix_resumes_screening_id", "screening_id"),
        Index("ix_resumes_screening_id_status", "screening_id", "status"),
    )

    screening_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("screenings.id", ondelete="CASCADE"),
        nullable=False,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ResumeStatus.UPLOADED.value,
        server_default=ResumeStatus.UPLOADED.value,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    screening: Mapped["Screening"] = relationship(back_populates="resumes")
    parse: Mapped["ResumeParse | None"] = relationship(
        back_populates="resume",
        uselist=False,
        cascade="all, delete-orphan",
    )
    screening_result: Mapped["ScreeningResult | None"] = relationship(
        back_populates="resume",
        uselist=False,
        cascade="all, delete-orphan",
    )
