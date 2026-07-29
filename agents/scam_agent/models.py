"""Strict, evidence-linked contracts for the Scam Agent."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    """One immutable piece of investigation evidence supplied to the model."""

    id: str
    source: str
    field: str
    content: str = Field(min_length=1)


class ScamAgentInput(BaseModel):
    """Only communications and case facts extracted from shared state."""

    evidence: list[EvidenceItem] = Field(default_factory=list)
    case_context: dict[str, Any] = Field(default_factory=dict)


class EvidenceFinding(BaseModel):
    """A conclusion fragment anchored to an exact supplied evidence item."""

    evidence_id: str
    quote: str = Field(min_length=1)
    observation: str = Field(min_length=1)


class ScamAnalysis(BaseModel):
    fraud_type: str
    confidence: float = Field(ge=0, le=1)
    findings: list[EvidenceFinding] = Field(default_factory=list)
    explanation: str


class ScamAgentOutput(BaseModel):
    agent: Literal["scam_agent"] = "scam_agent"
    status: Literal["SUCCESS", "INSUFFICIENT_EVIDENCE", "FAILED"]
    risk: int = Field(ge=0, le=100)
    fraud_type: str
    confidence: float = Field(ge=0, le=1)
    reason: list[str] = Field(default_factory=list)
    evidence: list[EvidenceFinding] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
