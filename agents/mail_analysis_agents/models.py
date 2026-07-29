"""
Pydantic models for the Mail Analysis Agent.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


# ==========================================================
# Individual Suspicious Email
# ==========================================================

class SuspiciousEmail(BaseModel):
    """
    Represents a suspicious email detected during analysis.
    """

    sender: str = Field(..., description="Sender email address")

    subject: str = Field(..., description="Email subject")

    received_at: str = Field(
        ...,
        description="Email received timestamp"
    )

    risk_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Risk score for this email"
    )

    fraud_type: Optional[str] = Field(
        default=None,
        description="Detected fraud category"
    )

    reasons: List[str] = Field(
        default_factory=list,
        description="Reasons why this email is suspicious"
    )


# ==========================================================
# Raw LLM Analysis
# ==========================================================

class MailAnalysis(BaseModel):
    """
    Parsed response returned by the LLM.
    """

    risk: int = Field(
        ...,
        ge=0,
        le=100
    )

    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0
    )

    fraud_type: str = Field(
        ...,
        description="Detected fraud category"
    )

    reason: List[str] = Field(
        default_factory=list
    )


# ==========================================================
# Final Agent Output
# ==========================================================

class MailAnalysisResult(BaseModel):
    """
    Final output returned by the Mail Analysis Agent.
    """

    agent: str = "mail_analysis_agent"

    status: str = "SUCCESS"

    risk: int = Field(
        ...,
        ge=0,
        le=100,
        description="Overall fraud risk"
    )

    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score"
    )

    fraud_type: Optional[str] = Field(
        default=None,
        description="Detected fraud category"
    )

    emails_checked: int = Field(
        default=0
    )

    suspicious_emails: int = Field(
        default=0
    )

    suspicious_email_details: List[SuspiciousEmail] = Field(
        default_factory=list
    )

    summary: dict = Field(
        default_factory=dict,
        description="Concise investigation summary for downstream agents"
    )

    reason: List[str] = Field(
        default_factory=list,
        description="Reasons supporting the analysis"
    )

    data: dict = Field(
        default_factory=dict,
        description="Additional metadata returned by the agent"
    )
