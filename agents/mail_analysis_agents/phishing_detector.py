"""Backward-compatible facade for the canonical phishing rule engine."""

from __future__ import annotations

from typing import Any

from .tools.phishing_tool import PhishingTool


class PhishingDetector(PhishingTool):
    """Preserve the historical detector API without maintaining duplicate rules."""

    def analyze(self, parsed_email: dict[str, Any]) -> dict[str, Any]:
        result = super().analyze(self._canonical_input(parsed_email))
        score = result["rule_score"]
        result["risk_level"] = (
            "HIGH" if score >= 80 else "MEDIUM" if score >= 50 else "LOW"
        )
        return result

    @staticmethod
    def _canonical_input(parsed_email: dict[str, Any]) -> dict[str, Any]:
        """Accept both historical parser output and canonical parser output."""
        data = dict(parsed_email)
        data.setdefault("otps", data.get("otp_codes", []))
        data.setdefault("attachments", [])
        return data
