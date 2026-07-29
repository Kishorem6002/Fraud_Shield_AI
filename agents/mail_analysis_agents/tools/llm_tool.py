"""
llm_tool.py

LLM Tool for Mail Analysis Agent.

Responsibilities:
- Build prompt
- Invoke Ollama
- Parse JSON response
- Validate response

Does NOT fetch emails or perform rule-based analysis.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from ..llm_service import llm
from ..models import MailAnalysis
from ..prompt import build_mail_prompt


class LLMTool:

    _LOGGER = logging.getLogger(__name__)

    def __init__(self, llm_client: Any | None = None) -> None:
        """Create the tool with an optional injected LangChain-compatible LLM."""
        self.llm = llm_client or llm

    def analyze(
        self,
        parsed_email: dict,
        rule_result: dict,
    ) -> MailAnalysis:
        """
        Perform semantic analysis using the LLM.
        """

        prompt = build_mail_prompt(
            parsed_email=parsed_email,
            rule_result=rule_result,
        )

        response = self.llm.invoke(prompt)
        data = self._parse_response(getattr(response, "content", response))

        if not isinstance(data, dict):
            raise ValueError("LLM response must be a JSON object.")
        self._LOGGER.debug("Validated Mail Analysis LLM response.")
        return MailAnalysis.model_validate(data)

    @staticmethod
    def _parse_response(content: Any) -> dict[str, Any]:
        """Accept provider text or a parsed mapping, never execute free text."""
        if isinstance(content, dict):
            return content
        if not isinstance(content, str):
            raise ValueError("LLM response content must be JSON text or an object.")

        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$", "", content.strip(),
            flags=re.IGNORECASE,
        ).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as error:
            raise ValueError("LLM returned invalid JSON.") from error
        if not isinstance(data, dict):
            raise ValueError("LLM response must be a JSON object.")
        return data
