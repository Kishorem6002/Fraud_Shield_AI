# FinGuard AI — Risk Scoring Models

from enum import Enum
from typing import Dict, List
from pydantic import BaseModel, Field


class OverallRiskLevel(str, Enum):
    """Overall application risk classification."""
    SAFE = "SAFE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ScoreBreakdown(BaseModel):
    """Individual score contribution from each analysis tool."""
    permission_score: int = Field(..., ge=0, le=40, description="Score from PermissionTool (0-40)")
    developer_score: int = Field(..., ge=0, le=20, description="Score from DeveloperTool (0-20)")
    certificate_score: int = Field(..., ge=0, le=20, description="Score from CertificateTool (0-20)")
    reputation_score: int = Field(..., ge=0, le=20, description="Score from ReputationTool (0-20)")


class RiskReport(BaseModel):
    """
    Overall risk assessment combining all tool reports.

    Produced by RiskScoringTool via RiskEngine and consumed by
    GeminiDecisionTool and ReportGenerator.
    """

    overall_risk_score: int = Field(..., ge=0, le=100, description="Composite risk score (0-100)")
    risk_level: OverallRiskLevel = Field(..., description="Risk classification based on score")
    score_breakdown: ScoreBreakdown = Field(..., description="Per-tool score contributions")
    risk_summary: List[str] = Field(default_factory=list, description="Aggregated risk flags from all tools")
