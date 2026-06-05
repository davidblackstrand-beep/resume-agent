import uuid
from pathlib import Path

from resume_agent.config import settings


class LocalFileStorage:
    """Store uploaded resume files on local filesystem."""

    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = Path(base_dir or settings.upload_dir)

    def save(
        self,
        content: bytes,
        screening_id: uuid.UUID,
        resume_id: uuid.UUID,
        filename: str,
    ) -> str:
        safe_name = Path(filename).name
        directory = self.base_dir / str(screening_id) / str(resume_id)
        directory.mkdir(parents=True, exist_ok=True)
        file_path = directory / safe_name
        file_path.write_bytes(content)
        return str(file_path.relative_to(self.base_dir)).replace("\\", "/")

    def resolve_path(self, storage_key: str) -> Path:
        return self.base_dir / storage_key
