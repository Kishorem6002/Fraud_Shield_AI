"""
Graph Agent Models

Defines the response model returned by GraphAgent.
"""

from typing import List
from pydantic import BaseModel, Field, field_validator


class GraphResult(BaseModel):
    """
    Final response returned by the Graph Agent.
    """

    summary: str = Field(
        description="Short summary of graph analysis."
    )

    suspicious: bool = Field(
        description="Whether suspicious graph patterns were found."
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1."
    )

    risk_level: str = Field(
        description="LOW, MEDIUM, HIGH, or CRITICAL."
    )

    indicators: List[str] = Field(
        default_factory=list,
        description="Detected fraud indicators."
    )

    reasoning: str = Field(
        description="Detailed explanation of the graph analysis."
    )

    recommendation: str = Field(
        description="Recommended next action."
    )

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, value):
        """
        Accepts:
            0.91
            91
            "91"
        Converts everything to 0-1.
        """

        value = float(value)

        if value > 1:
            value /= 100

        return round(value, 2)