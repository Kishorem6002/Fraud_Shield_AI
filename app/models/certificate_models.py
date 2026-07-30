# FinGuard AI — Certificate Analysis Models

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class CertificateTrustLevel(str, Enum):
    """Certificate trust classification."""
    TRUSTED = "TRUSTED"
    UNKNOWN = "UNKNOWN"
    SUSPICIOUS = "SUSPICIOUS"


class CertificateReport(BaseModel):
    """
    Complete certificate analysis report.

    Produced by CertificateTool and consumed by RiskScoringTool
    and GeminiDecisionTool.
    """

    issuer: Optional[str] = Field(None, description="Certificate issuer Distinguished Name")
    subject: Optional[str] = Field(None, description="Certificate subject Distinguished Name")
    fingerprint: Optional[str] = Field(None, description="SHA-256 certificate fingerprint")
    serial_number: Optional[str] = Field(None, description="Certificate serial number")
    valid_from: Optional[str] = Field(None, description="Validity start date")
    valid_until: Optional[str] = Field(None, description="Validity end date")
    signature_algorithm: Optional[str] = Field(None, description="Signing algorithm")

    is_self_signed: bool = Field(default=False, description="Issuer equals subject")
    is_expired: bool = Field(default=False, description="Certificate is past valid_until date")
    has_weak_algorithm: bool = Field(default=False, description="Uses MD5withRSA or SHA1withRSA")
    has_short_validity: bool = Field(default=False, description="Validity period under 180 days")
    matches_known_publisher: bool = Field(default=False, description="Fingerprint matches a known legitimate publisher")

    trust_level: CertificateTrustLevel = Field(..., description="Overall certificate trust classification")
    certificate_risk_score: int = Field(..., ge=0, le=20, description="Certificate risk score (0-20)")
    risk_flags: List[str] = Field(default_factory=list, description="Specific reasons for each flag raised")
