"""
State model for Mail Analysis Agent.
"""

from typing import Optional

from pydantic import BaseModel

from .models import MailAnalysisResult


class MailAnalysisState(BaseModel):
    """
    Internal execution state for Mail Analysis Agent.
    """

    input_data: dict

    goal: str = ""

    parsed_email: Optional[dict] = None

    rule_result: Optional[dict] = None

    output: Optional[MailAnalysisResult] = None

    validated: bool = False

    error: Optional[str] = None