# FinGuard AI — Decision & Final Report Models

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field

from app.models.app_metadata import AppMetadata
from app.models.permission_models import PermissionReport
from app.models.developer_models import DeveloperReport
from app.models.certificate_models import CertificateReport
from app.models.reputation_models import ReputationReport
from app.models.risk_models import RiskReport, OverallRiskLevel


class Verdict(str, Enum):
    """Final safety verdict for the application."""
    SAFE = "SAFE"
    SUSPICIOUS = "SUSPICIOUS"
    HIGH_RISK = "HIGH_RISK"


class AppInfoReport(BaseModel):
    """Structured application identity summary produced by AppInfoTool."""
    app_name: str
    package_name: str
    version_name: Optional[str] = None
    version_code: Optional[int] = None
    min_sdk: Optional[int] = None
    target_sdk: Optional[int] = None
    install_source: Optional[str] = None
    apk_path: Optional[str] = None
    name_package_mismatch: bool = False
    suspicious_version: bool = False
    flags: List[str] = Field(default_factory=list)


class DecisionReport(BaseModel):
    """
    Final trust report returned by RegistrationAgent.

    Aggregates all tool reports, the risk score, Gemini's explanation,
    and the final verdict into a single deliverable.
    """

    # Application identity
    app_info: AppInfoReport = Field(..., description="Core application identity summary")

    # Individual tool reports
    permission_report: PermissionReport = Field(..., description="Permission analysis results")
    developer_report: DeveloperReport = Field(..., description="Developer identity analysis results")
    certificate_report: CertificateReport = Field(..., description="Certificate analysis results")
    reputation_report: ReputationReport = Field(..., description="Reputation analysis results")

    # Risk scoring
    risk_report: RiskReport = Field(..., description="Composite risk score and breakdown")

    # Gemini analysis
    threat_summary: str = Field(..., description="Gemini threat summary paragraph")
    reasoning: str = Field(..., description="Gemini step-by-step reasoning")
    evidence: List[str] = Field(default_factory=list, description="Evidence points cited by Gemini")
    recommendation: str = Field(..., description="Gemini final recommendation to the user")

    # Final decision
    verdict: Verdict = Field(..., description="Final safety verdict")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0.0–1.0")
    is_gemini_analysis: bool = Field(
        default=True,
        description="True if Gemini produced the analysis; False if rule-based fallback was used"
    )
