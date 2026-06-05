from sqlalchemy.ext.asyncio import AsyncSession

from resume_agent.models import Screening
from resume_agent_api.repositories.base import BaseRepository


class ScreeningRepository(BaseRepository[Screening]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Screening)
