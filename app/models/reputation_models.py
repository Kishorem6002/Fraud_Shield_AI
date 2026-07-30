# FinGuard AI — Reputation Analysis Models

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ReputationLevel(str, Enum):
    """Application reputation classification."""
    ESTABLISHED = "ESTABLISHED"
    UNKNOWN = "UNKNOWN"
    SUSPICIOUS = "SUSPICIOUS"


class ReputationReport(BaseModel):
    """
    Complete reputation analysis report.

    Produced by ReputationTool and consumed by RiskScoringTool
    and GeminiDecisionTool.
    """

    package_name: str = Field(..., description="Package name that was evaluated")
    play_store_rating: Optional[float] = Field(None, description="Play Store rating 0.0–5.0")
    play_store_reviews: Optional[int] = Field(None, description="Number of reviews")
    play_store_installs: Optional[str] = Field(None, description="Install count band")
    play_store_last_updated: Optional[str] = Field(None, description="Last update date")

    is_known_vendor: bool = Field(default=False, description="Package belongs to a known legitimate vendor")
    is_impersonating: bool = Field(default=False, description="Package name impersonates a known legitimate app")
    impersonation_target: Optional[str] = Field(None, description="Name of the app being impersonated")
    has_suspicious_rating: bool = Field(default=False, description="Suspiciously high rating with very few reviews")
    has_low_installs: bool = Field(default=False, description="Near-zero installs for a claimed established service")
    matches_scam_pattern: bool = Field(default=False, description="Package name matches known scam patterns")

    reputation_level: ReputationLevel = Field(..., description="Overall reputation classification")
    reputation_risk_score: int = Field(..., ge=0, le=20, description="Reputation risk score (0-20)")
    risk_flags: List[str] = Field(default_factory=list, description="Specific reasons for each flag raised")
