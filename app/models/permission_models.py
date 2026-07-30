# FinGuard AI — Permission Analysis Models
#
# Pydantic models for permission analysis results.
# Used by PermissionTool to report findings.

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class PermissionCategory(str, Enum):
    """Permission classification categories."""
    NORMAL = "NORMAL"
    SENSITIVE = "SENSITIVE"
    DANGEROUS = "DANGEROUS"


class RiskLevel(str, Enum):
    """Risk levels for individual permissions and overall report."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class PermissionDetail(BaseModel):
    """Details about a single permission."""
    name: str
    category: PermissionCategory
    description: Optional[str] = None
    risk_flag: bool = False
    risk_reason: Optional[str] = None


class PermissionReport(BaseModel):
    """Complete permission analysis report."""
    total_permissions: int = Field(..., description="Total number of declared permissions")
    normal_count: int = Field(default=0, description="Count of normal permissions")
    sensitive_count: int = Field(default=0, description="Count of sensitive permissions")
    dangerous_count: int = Field(default=0, description="Count of dangerous permissions")
    dangerous_permissions: List[str] = Field(default_factory=list, description="List of dangerous permission names")
    high_risk_combinations: List[str] = Field(default_factory=list, description="Detected high-risk permission combinations")
    permission_risk_score: int = Field(..., ge=0, le=40, description="Permission risk score (0-40)")
    risk_level: RiskLevel = Field(..., description="Overall permission risk level")
    risk_flags: List[str] = Field(default_factory=list, description="Specific reasons for risk assessment")
    permission_details: List[PermissionDetail] = Field(default_factory=list, description="Detailed analysis of each permission")
