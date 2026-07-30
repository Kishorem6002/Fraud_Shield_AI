# FinGuard AI — Agent State Model
#
# Typed container for all intermediate pipeline results.
# Replaces the raw dict passed between RegistrationAgent and ReportGenerator.
# Every field is Optional to allow incremental population during the pipeline.

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.models.app_metadata import AppMetadata
from app.models.decision_models import AppInfoReport
from app.models.permission_models import PermissionReport
from app.models.developer_models import DeveloperReport
from app.models.certificate_models import CertificateReport
from app.models.reputation_models import ReputationReport
from app.models.risk_models import RiskReport


class LLMDecision(BaseModel):
    """
    Structured output from the LLM decision step.

    Replaces the raw dict returned by GeminiDecisionTool / LLMDecisionTool.
    """

    threat_summary: str = Field(..., description="1-2 sentence threat summary")
    reasoning: str = Field(..., description="Step-by-step reasoning from the LLM")
    evidence: List[str] = Field(default_factory=list, description="Evidence points cited")
    recommendation: str = Field(..., description="Action recommendation for the user")
    verdict: str = Field(..., description="SAFE | SUSPICIOUS | HIGH_RISK")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0.0–1.0")
    is_llm_analysis: bool = Field(
        default=True,
        description="True if LLM produced the analysis; False if rule-based fallback was used"
    )


class AgentState(BaseModel):
    """
    Typed pipeline state container for RegistrationAgent.

    Populated incrementally as each tool completes.
    Passed to ReportGenerator to assemble the final DecisionReport.
    All fields are Optional — the agent populates them in sequence.
    """

    # Step 1 — Raw metadata from DataProvider
    app_metadata: Optional[AppMetadata] = Field(None, description="Raw application metadata")

    # Step 2 — App identity analysis
    app_info: Optional[AppInfoReport] = Field(None, description="AppInfoTool output")

    # Step 3 — Permission analysis
    permission_report: Optional[PermissionReport] = Field(None, description="PermissionTool output")

    # Step 4 — Developer analysis
    developer_report: Optional[DeveloperReport] = Field(None, description="DeveloperTool output")

    # Step 5 — Certificate analysis
    certificate_report: Optional[CertificateReport] = Field(None, description="CertificateTool output")

    # Step 6 — Reputation analysis
    reputation_report: Optional[ReputationReport] = Field(None, description="ReputationTool output")

    # Step 7 — Risk scoring
    risk_report: Optional[RiskReport] = Field(None, description="RiskScoringTool output")

    # Step 8 — LLM decision
    llm_decision: Optional[LLMDecision] = Field(None, description="LLMDecisionTool output")

    def is_complete(self) -> bool:
        """Return True if all pipeline steps have been populated."""
        return all([
            self.app_metadata is not None,
            self.app_info is not None,
            self.permission_report is not None,
            self.developer_report is not None,
            self.certificate_report is not None,
            self.reputation_report is not None,
            self.risk_report is not None,
            self.llm_decision is not None,
        ])

    def missing_steps(self) -> List[str]:
        """Return names of pipeline steps not yet populated."""
        steps = {
            "app_metadata": self.app_metadata,
            "app_info": self.app_info,
            "permission_report": self.permission_report,
            "developer_report": self.developer_report,
            "certificate_report": self.certificate_report,
            "reputation_report": self.reputation_report,
            "risk_report": self.risk_report,
            "llm_decision": self.llm_decision,
        }
        return [name for name, value in steps.items() if value is None]
