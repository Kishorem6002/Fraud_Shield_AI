"""
Mail Analysis Agent

Analyzes email communications for phishing, spoofing,
and fraud using a hybrid approach:

1. Email Parser
2. Rule-Based Phishing Detector
3. Gemini LLM
"""

import json
import re

from agents.state import FraudState

from services.gemini_llm_service import GeminiLLMService
from services.gmail_service import GmailService

from .email_parser import EmailParser
from .phishing_detector import PhishingDetector

from .models import (
    MailAnalysis,
    MailAnalysisResult,
    SuspiciousEmail,
)

from .prompt import SYSTEM_PROMPT


class MailAnalysisAgent:

    def __init__(self):

        self.parser = EmailParser()

        self.detector = PhishingDetector()

        self.llm = GeminiLLMService()

        # Authenticate only when the planner actually selects this agent.
        self.gmail = None

    # =====================================================
    # Coordinator Entry Point
    # =====================================================

    def execute(self, state: FraudState):

        print("=" * 60)
        print("Mail Analysis Agent Started")
        print("=" * 60)

        try:

            ##################################################
            # Get Emails
            ##################################################

            hours = self._requested_time_window_hours(state)
            if self.gmail is None:
                self.gmail = GmailService()
            emails = self.gmail.fetch_recent_inbox_and_spam(
                time_window_hours=hours,
            )

            suspicious_details = []

            highest_risk = 0

            highest_confidence = 0.0

            detected_fraud = None

            final_reasons = []

            fraud_types = set()

            common_patterns = set()

            high_risk_phishing_emails = 0

            ##################################################
            # Analyze Every Email
            ##################################################

            for email in emails:

                parsed = self.parser.parse(email)

                rule_result = self.detector.analyze(parsed)

                prompt = self.build_prompt(
                    parsed,
                    rule_result
                )

                response = self.llm.generate(prompt)

                if response.get("status") == "ERROR":
                    raise ValueError(
                        response.get(
                            "message",
                            "Gemini request failed."
                        )
                    )

                analysis = MailAnalysis.model_validate(
                    response
                )

                risk = max(
                    rule_result["rule_score"],
                    analysis.risk
                )

                confidence = max(
                    rule_result["confidence"],
                    analysis.confidence
                )

                fraud_type = (
                    analysis.fraud_type
                    or
                    rule_result["fraud_type"]
                )

                reasons = list(set(

                    rule_result["findings"]

                    +

                    analysis.reason

                ))

                if risk > highest_risk:

                    highest_risk = risk

                    highest_confidence = confidence

                    detected_fraud = fraud_type

                    final_reasons = reasons

                if risk >= 40:

                    if fraud_type:
                        fraud_types.add(fraud_type)
                    common_patterns.update(reasons)
                    if risk >= 80:
                        high_risk_phishing_emails += 1

                    suspicious_details.append(

                        SuspiciousEmail(

                            sender=email.get(
                                "sender",
                                ""
                            ),

                            subject=email.get(
                                "subject",
                                ""
                            ),

                            received_at=email.get(
                                "received_at",
                                ""
                            ),

                            risk_score=risk,

                            fraud_type=fraud_type,

                            reasons=reasons

                        )

                    )

            ##################################################
            # Final Output
            ##################################################

            output = MailAnalysisResult(

                risk=highest_risk,

                confidence=highest_confidence,

                fraud_type=detected_fraud,

                emails_checked=len(emails),

                suspicious_emails=len(
                    suspicious_details
                ),

                suspicious_email_details=suspicious_details,

                reason=final_reasons,

                summary={
                    "highest_risk": highest_risk,
                    "high_risk_phishing_emails": high_risk_phishing_emails,
                    "fraud_types": sorted(fraud_types),
                    "common_patterns": sorted(common_patterns),
                    "investigation_summary": self._investigation_summary(
                        len(emails),
                        len(suspicious_details),
                        high_risk_phishing_emails,
                        sorted(fraud_types),
                    ),
                },

                data={
                    "analysis_engine": "Hybrid Rule + Gemini"
                }

            )

            state["mail_analysis_result"] = (
                output.model_dump()
            )

            print("\nMail Analysis Result\n")

            print(
                json.dumps(
                    state["mail_analysis_result"],
                    indent=4
                )
            )

            print("=" * 60)
            print("Mail Analysis Agent Completed")
            print("=" * 60)

            return state

        except Exception as e:

            state["mail_analysis_result"] = {

                "agent": "mail_analysis_agent",

                "status": "FAILED",

                "error": str(e)

            }

            return state

    @staticmethod
    def _requested_time_window_hours(state: FraudState) -> int:
        plan = state.get("execution_plan") or {}
        hours = plan.get("mail_time_window_hours", 24)
        if not isinstance(hours, int) or hours <= 0:
            return 24
        return hours

    @staticmethod
    def _investigation_summary(
        emails_checked: int,
        suspicious_emails: int,
        high_risk_emails: int,
        fraud_types: list[str],
    ) -> str:
        if not suspicious_emails:
            return f"No suspicious emails were detected among {emails_checked} recent messages."

        categories = ", ".join(fraud_types) if fraud_types else "phishing indicators"
        return (
            f"{suspicious_emails} suspicious email(s), including "
            f"{high_risk_emails} high-risk phishing email(s), were detected "
            f"among {emails_checked} recent messages. Detected categories: {categories}."
        )

    # =====================================================
    # Prompt Builder
    # =====================================================

    def build_prompt(
        self,
        parsed_email: dict,
        rule_result: dict,
    ) -> str:

        return f"""
{SYSTEM_PROMPT}

==================================================
PARSED EMAIL
==================================================

{json.dumps(parsed_email, indent=4)}

==================================================
RULE-BASED ANALYSIS
==================================================

{json.dumps(rule_result, indent=4)}

Analyze the email using BOTH the parsed email
and the rule-based findings.

Return ONLY valid JSON.
"""
        # =====================================================
    # Validate LLM Response
    # =====================================================

    def validate_response(
        self,
        response: dict
    ) -> MailAnalysis:

        """
        Validate the response returned by Gemini.

        Raises:
            ValueError: If the response is invalid.
        """

        if not isinstance(response, dict):
            raise ValueError(
                "Gemini response is not a dictionary."
            )

        if response.get("status") == "ERROR":
            raise ValueError(
                response.get(
                    "message",
                    "Unknown Gemini error."
                )
            )

        return MailAnalysis.model_validate(response)

    # =====================================================
    # Combine Rule Engine + LLM
    # =====================================================

    def merge_results(
        self,
        rule_result: dict,
        llm_result: MailAnalysis
    ) -> dict:

        """
        Merge deterministic rule-based analysis with
        semantic LLM analysis.
        """

        risk = max(
            rule_result["rule_score"],
            llm_result.risk
        )

        confidence = max(
            rule_result["confidence"],
            llm_result.confidence
        )

        fraud_type = (
            llm_result.fraud_type
            if llm_result.fraud_type
            else rule_result["fraud_type"]
        )

        reasons = list(set(
            rule_result["findings"] +
            llm_result.reason
        ))

        return {

            "risk": risk,

            "confidence": confidence,

            "fraud_type": fraud_type,

            "reason": reasons

        }

    # =====================================================
    # Determine Suspicious Email
    # =====================================================

    def is_suspicious(
        self,
        risk: int
    ) -> bool:

        """
        Decide whether an email should be included
        in the suspicious email list.
        """

        return risk >= 40

    # =====================================================
    # Logging Helper
    # =====================================================

    def log(
        self,
        message: str
    ):

        print(f"[MailAnalysisAgent] {message}")
