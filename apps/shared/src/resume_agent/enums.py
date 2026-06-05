import enum


class ScreeningStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ResumeStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PARSING = "parsing"
    SCORED = "scored"
    FAILED = "failed"


class RecommendationLevel(str, enum.Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
