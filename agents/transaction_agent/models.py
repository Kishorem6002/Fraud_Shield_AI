from typing import List, Literal

from pydantic import BaseModel, Field


class TransactionResult(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    suspicious: bool
    reasons: List[str]
