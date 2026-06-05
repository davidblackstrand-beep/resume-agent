from sqlalchemy.ext.asyncio import AsyncSession

from resume_agent.models import Job
from resume_agent_api.repositories.base import BaseRepository


class JobRepository(BaseRepository[Job]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Job)
