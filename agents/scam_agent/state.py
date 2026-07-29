from typing import Optional

from pydantic import BaseModel

from .models import (
    ScamAgentInput,
    ScamAnalysis,
    ScamAgentOutput
)


class ScamAgentState(BaseModel):
    """
    Maintains the complete execution state of the Scam Agent.
    """

    # Original Input
    input_data: ScamAgentInput

    # Goal of the Agent
    goal: Optional[str] = None

    # LLM Analysis Result
    analysis: Optional[ScamAnalysis] = None

    # Final Output
    output: Optional[ScamAgentOutput] = None

    # Validation Status
    validated: bool = False

    # Error (if any)
    error: Optional[str] = None