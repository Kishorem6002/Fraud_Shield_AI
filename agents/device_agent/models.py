from typing import List, Literal

from pydantic import BaseModel, Field, field_validator


class DeviceResult(BaseModel):
    """
    Structured output returned by the Device Agent.
    """

    summary: str = Field(
        description="A short summary of the device security analysis."
    )

    suspicious: bool = Field(
        description="Whether the device appears suspicious."
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score as a decimal between 0.0 and 1.0. Example: 0.92"
    )

    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = Field(
        description="Overall device risk level. One of LOW, MEDIUM, HIGH or CRITICAL."
    )

    indicators: List[str] = Field(
        description="List of important indicators that influenced the decision."
    )

    reasoning: str = Field(
        description="Detailed explanation of why the device received this risk assessment."
    )

    recommendation: str = Field(
        description="Recommendation for the downstream Risk Agent."
    )

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, value):
        """
        Convert percentage values (e.g. 85) into decimal values (0.85).
        """

        if isinstance(value, str):
            value = value.replace("%", "").strip()

            try:
                value = float(value)
            except ValueError:
                return value

        if isinstance(value, (int, float)):
            if value > 1:
                return round(value / 100, 2)

        return value
