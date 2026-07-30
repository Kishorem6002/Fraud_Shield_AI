# FinGuard AI — Developer Analysis Models

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class DeveloperTrustLevel(str, Enum):
    """Developer identity trust classification."""
    TRUSTED = "TRUSTED"
    UNKNOWN = "UNKNOWN"
    SUSPICIOUS = "SUSPICIOUS"


class DeveloperReport(BaseModel):
    """
    Complete developer identity analysis report.

    Produced by DeveloperTool and consumed by RiskScoringTool
    and GeminiDecisionTool.
    """

    developer_name: Optional[str] = Field(None, description="Publisher name extracted from metadata")
    developer_email: Optional[str] = Field(None, description="Developer contact email")
    developer_website: Optional[str] = Field(None, description="Developer website URL")

    uses_free_email_domain: bool = Field(default=False, description="Email is from gmail/yahoo/hotmail etc.")
    has_website: bool = Field(default=False, description="Developer has a declared website")
    name_is_generic: bool = Field(default=False, description="Publisher name looks auto-generated or generic")
    is_known_vendor: bool = Field(default=False, description="Matches a known legitimate financial vendor")

    trust_level: DeveloperTrustLevel = Field(..., description="Overall developer trust classification")
    developer_risk_score: int = Field(..., ge=0, le=20, description="Developer risk score (0-20)")
    risk_flags: List[str] = Field(default_factory=list, description="Specific reasons for trust flags")
