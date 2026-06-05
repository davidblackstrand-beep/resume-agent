from sqlalchemy.ext.asyncio import AsyncSession

from resume_agent.models import Resume
from resume_agent_api.repositories.base import BaseRepository


class ResumeRepository(BaseRepository[Resume]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Resume)
