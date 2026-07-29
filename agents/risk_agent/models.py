from typing import List, Dict, Any, Literal
from pydantic import BaseModel, Field


# ==========================================================
# INPUT MODEL
# ==========================================================

class RiskAgentInput(BaseModel):
    """
    Inputs received from all analysis agents.
    """

    transaction_result: Dict[str, Any]

    device_result: Dict[str, Any]

    graph_result: Dict[str, Any]

    scam_result: Dict[str, Any]

    mail_analysis_result: Dict[str, Any] = Field(default_factory=dict)


# ==========================================================
# ANALYSIS MODEL
# ==========================================================

class RiskAnalysis(BaseModel):
    """
    LLM output before validation.
    """

    overall_risk: int = Field(ge=0, le=100)

    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]

    decision: Literal["ALLOW", "REVIEW", "BLOCK"]

    confidence: float = Field(
        ge=0,
        le=1
    )

    reason: List[str]

    recommendation: str


# ==========================================================
# OUTPUT MODEL
# ==========================================================

class RiskAgentOutput(BaseModel):

    agent: str = "risk_agent"

    status: str

    overall_risk: int = Field(
        ge=0,
        le=100
    )

    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]

    decision: Literal["ALLOW", "REVIEW", "BLOCK"]

    confidence: float = Field(
        ge=0,
        le=1
    )

    reason: List[str]

    recommendation: str
