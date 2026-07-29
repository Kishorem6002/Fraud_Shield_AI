from typing import Any, Dict, Optional

from pydantic import BaseModel


class EvidenceResult(BaseModel):
    agent: str = "evidence_agent"
    status: str = "SUCCESS"

    incident_id: Optional[str] = None
    risk_level: Optional[str] = None

    evidence: Dict[str, Any]