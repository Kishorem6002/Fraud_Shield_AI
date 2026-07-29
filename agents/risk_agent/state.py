from typing import Optional

from pydantic import BaseModel

from .models import (
    RiskAgentInput,
    RiskAnalysis,
    RiskAgentOutput
)


class RiskAgentState(BaseModel):
    """
    Maintains the complete execution state of the Risk Agent.
    """

    # Input from previous agents
    input_data: RiskAgentInput

    # Goal
    goal: Optional[str] = None

    # LLM Analysis
    analysis: Optional[RiskAnalysis] = None

    # Final Output
    output: Optional[RiskAgentOutput] = None

    # Validation Status
    validated: bool = False

    # Error
    error: Optional[str] = None