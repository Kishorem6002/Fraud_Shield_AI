"""
Pydantic models for the Mail Analysis Agent.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class SuspiciousEmail(BaseModel):
    """
    Represents a single suspicious email detected during analysis.
    """

    sender: str = Field(..., description="Sender email address")
    subject: str = Field(..., description="Email subject")
    received_at: str = Field(..., description="Timestamp of the email")
    risk_score: int = Field(..., ge=0, le=100)
    fraud_type: Optional[str] = None
    reasons: List[str] = Field(default_factory=list)


class MailAnalysisResult(BaseModel):
    """
    Final output produced by the Mail Analysis Agent.
    """

    agent: str = "mail_analysis_agent"
    status: str = "SUCCESS"

    risk: int = Field(
        ...,
        ge=0,
        le=100,
        description="Overall email fraud risk score"
    )

    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence of the analysis"
    )

    fraud_type: Optional[str] = Field(
        default=None,
        description="Detected fraud category"
    )

    emails_checked: int = Field(
        default=0,
        description="Number of emails analyzed"
    )

    suspicious_emails: int = Field(
        default=0,
        description="Number of suspicious emails detected"
    )

    suspicious_email_details: List[SuspiciousEmail] = Field(
        default_factory=list
    )

    reason: List[str] = Field(
        default_factory=list,
        description="Summary of why the emails are considered suspicious"
    )