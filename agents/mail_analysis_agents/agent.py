"""Orchestration for the Mail Analysis Agent pipeline."""

from __future__ import annotations

import logging
from typing import Any

from agents.state import FraudState

from .models import MailAnalysisResult, SuspiciousEmail
from .tools.email_parser_tool import EmailParserTool
from .tools.gmail_tool import GmailTool
from .tools.llm_tool import LLMTool
from .tools.merge_tool import MergeTool
from .tools.phishing_tool import PhishingTool


class MailAnalysisAgent:
    """Coordinate Gmail retrieval and independent email analysis tools."""

    _LOGGER = logging.getLogger(__name__)

    def __init__(
        self,
        gmail_tool: GmailTool | None = None,
        parser_tool: EmailParserTool | None = None,
        phishing_tool: PhishingTool | None = None,
        llm_tool: LLMTool | None = None,
        merge_tool: MergeTool | None = None,
    ) -> None:
        """Initialize the pipeline tools, allowing dependency injection."""
        self.gmail_tool = gmail_tool or GmailTool()
        self.parser_tool = parser_tool or EmailParserTool()
        self.phishing_tool = phishing_tool or PhishingTool()
        self.llm_tool = llm_tool or LLMTool()
        self.merge_tool = merge_tool or MergeTool()

    def execute(self, state: FraudState) -> FraudState:
        """Fetch and analyze every recent email, then update shared state."""
        print("=" * 60)
        print("Mail Analysis Agent Started")
        print("=" * 60)

        try:
            hours = self._requested_time_window_hours(state)
            emails = self.gmail_tool.fetch_recent_emails(hours)

            suspicious_details: list[SuspiciousEmail] = []
            email_results: list[dict[str, Any]] = []
            highest_risk = 0
            highest_confidence = 0.0
            detected_fraud: str | None = None
            final_reasons: list[str] = []
            fraud_types: set[str] = set()
            common_patterns: set[str] = set()
            high_risk_phishing_emails = 0

            failed_messages: list[dict[str, str]] = []
            for index, email in enumerate(emails):
                try:
                    parsed = self.parser_tool.parse(email)
                    rule_result = self.phishing_tool.analyze(parsed)
                    llm_result = self.llm_tool.analyze(
                        parsed_email=parsed,
                        rule_result=rule_result,
                    )
                    merged = self.merge_tool.merge(rule_result, llm_result)
                except Exception as error:
                    message_id = ""
                    if isinstance(email, dict):
                        message_id = str(email.get("id", ""))
                    failed_messages.append(
                        {"message_id": message_id, "error": str(error)}
                    )
                    self._LOGGER.warning(
                        "Mail analysis failed for message %s: %s",
                        message_id or index,
                        error,
                    )
                    continue

                risk = int(merged["risk"])
                confidence = float(merged["confidence"])
                fraud_type = str(merged["fraud_type"])
                reasons = list(merged["reason"])
                suspicious = self.merge_tool.is_suspicious(risk)

                email_results.append(
                    {
                        "sender": parsed.get("sender", ""),
                        "subject": parsed.get("subject", ""),
                        "received_at": parsed.get("date", ""),
                        "classification": (
                            "Suspicious" if suspicious else "Legitimate"
                        ),
                        "risk_score": risk,
                        "fraud_type": fraud_type,
                        "reasons": reasons,
                    }
                )

                if risk > highest_risk:
                    highest_risk = risk
                    highest_confidence = confidence
                    detected_fraud = fraud_type
                    final_reasons = reasons

                if suspicious:
                    fraud_types.add(fraud_type)
                    common_patterns.update(reasons)
                    if risk >= 80:
                        high_risk_phishing_emails += 1

                    suspicious_details.append(
                        SuspiciousEmail(
                            sender=parsed.get("sender", ""),
                            subject=parsed.get("subject", ""),
                            received_at=parsed.get("date", ""),
                            risk_score=risk,
                            fraud_type=fraud_type,
                            reasons=reasons,
                        )
                    )

            fraud_type_list = sorted(fraud_types)
            output = MailAnalysisResult(
                risk=highest_risk,
                confidence=highest_confidence,
                fraud_type=detected_fraud,
                emails_checked=len(emails),
                suspicious_emails=len(suspicious_details),
                suspicious_email_details=suspicious_details,
                reason=final_reasons,
                summary={
                    "highest_risk": highest_risk,
                    "high_risk_phishing_emails": high_risk_phishing_emails,
                    "fraud_types": fraud_type_list,
                    "common_patterns": sorted(common_patterns),
                    "investigation_summary": self._investigation_summary(
                        len(emails),
                        len(suspicious_details),
                        high_risk_phishing_emails,
                        fraud_type_list,
                    ),
                },
                data={
                    "analysis_engine": "Hybrid Rule + Ollama",
                    "email_results": email_results,
                    "failed_messages": failed_messages,
                },
            )

            state["mail_analysis_result"] = output.model_dump()
            self._LOGGER.info(
                "Mail analysis completed: checked=%s suspicious=%s failed=%s",
                len(emails),
                len(suspicious_details),
                len(failed_messages),
            )
            print("=" * 60)
            print("Mail Analysis Agent Completed")
            print("=" * 60)
            return state

        except Exception as error:
            self._LOGGER.exception("Mail Analysis Agent failed before completion.")
            state["mail_analysis_result"] = {
                "agent": "mail_analysis_agent",
                "status": "FAILED",
                "error": str(error),
            }
            return state

    @staticmethod
    def _requested_time_window_hours(state: FraudState) -> int:
        """Return the configured window, capped at the required two hours."""
        plan = state.get("execution_plan") or {}
        hours = plan.get("mail_time_window_hours", 2)
        if not isinstance(hours, int) or hours <= 0:
            return 2
        return min(hours, 2)

    @staticmethod
    def _investigation_summary(
        emails_checked: int,
        suspicious_emails: int,
        high_risk_emails: int,
        fraud_types: list[str],
    ) -> str:
        """Create a concise summary from already-merged email results."""
        if not suspicious_emails:
            return (
                f"No suspicious emails were detected among "
                f"{emails_checked} recent messages."
            )

        categories = ", ".join(fraud_types) or "phishing indicators"
        return (
            f"{suspicious_emails} suspicious email(s), including "
            f"{high_risk_emails} high-risk phishing email(s), were detected "
            f"among {emails_checked} recent messages. Detected categories: "
            f"{categories}."
        )
