"""Pure merge operations for Mail Analysis Agent results."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..models import MailAnalysis


class MergeTool:
    """Combine rule-engine evidence with validated LLM analysis."""

    SUSPICIOUS_THRESHOLD: int = 40

    def merge(
        self,
        rule_result: Mapping[str, Any],
        llm_result: MailAnalysis,
    ) -> dict[str, Any]:
        """Merge two analysis results without external side effects.

        Args:
            rule_result: Mapping returned by the phishing rule engine.
            llm_result: Validated semantic analysis from the LLM.

        Returns:
            A dictionary containing the highest risk, highest confidence,
            selected fraud type, and ordered unique reasons.

        Raises:
            TypeError: If either input has an incompatible type.
            ValueError: If required numeric values are invalid.
        """
        if not isinstance(rule_result, Mapping):
            raise TypeError("rule_result must be a mapping.")
        if not isinstance(llm_result, MailAnalysis):
            raise TypeError("llm_result must be a MailAnalysis instance.")

        rule_risk = self._score(rule_result.get("rule_score", 0), "rule_score")
        llm_risk = self._score(llm_result.risk, "risk")
        rule_confidence = self._confidence(
            rule_result.get("confidence", 0.0),
            "confidence",
        )
        llm_confidence = self._confidence(llm_result.confidence, "confidence")

        rule_fraud_type = rule_result.get("fraud_type")
        fraud_type = (
            llm_result.fraud_type
            if isinstance(llm_result.fraud_type, str)
            and llm_result.fraud_type.strip()
            else rule_fraud_type or "Unknown"
        )

        return {
            "risk": max(rule_risk, llm_risk),
            "confidence": max(rule_confidence, llm_confidence),
            "fraud_type": str(fraud_type),
            "reason": self._unique_reasons(
                rule_result.get("findings", []),
                llm_result.reason,
            ),
        }

    @staticmethod
    def _number(value: Any, field_name: str) -> int | float:
        """Validate a numeric merge input while preserving its value type."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field_name} must be numeric.")
        return value

    @classmethod
    def _score(cls, value: Any, field_name: str) -> int:
        number = cls._number(value, field_name)
        if not 0 <= number <= 100:
            raise ValueError(f"{field_name} must be between 0 and 100.")
        return int(number)

    @classmethod
    def _confidence(cls, value: Any, field_name: str) -> float:
        number = cls._number(value, field_name)
        if not 0 <= number <= 1:
            raise ValueError(f"{field_name} must be between 0 and 1.")
        return float(number)

    @staticmethod
    def _unique_reasons(
        findings: Any,
        reasons: Any,
    ) -> list[str]:
        """Return ordered, duplicate-free textual findings and reasons."""
        merged: list[str] = []
        seen: set[str] = set()

        for collection in (findings, reasons):
            if isinstance(collection, str) or not isinstance(collection, Sequence):
                raise TypeError("findings and reason must be sequences of strings.")

            for item in collection:
                if not isinstance(item, str):
                    raise TypeError("Every finding and reason must be a string.")
                if item not in seen:
                    seen.add(item)
                    merged.append(item)

        return merged

    @classmethod
    def is_suspicious(cls, risk: int) -> bool:
        """Return whether ``risk`` meets the suspicious threshold."""
        if isinstance(risk, bool) or not isinstance(risk, int):
            raise TypeError("risk must be an integer.")
        return risk >= cls.SUSPICIOUS_THRESHOLD
