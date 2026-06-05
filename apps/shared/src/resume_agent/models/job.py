import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from resume_agent.db.base import Base
from resume_agent.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from resume_agent.models.screening import Screening


class Job(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "jobs"

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_requirements: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    screenings: Mapped[list["Screening"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )
