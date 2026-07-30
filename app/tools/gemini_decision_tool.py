# FinGuard AI — LLM Decision Tool
#
# Sends all investigation evidence to the LLM (Groq primary, Gemini fallback)
# and returns a typed LLMDecision model.
# Falls back to deterministic rule-based scoring if all LLMs are unavailable.

import json
import logging
import time

from app.models.app_metadata import AppMetadata
from app.models.agent_state import LLMDecision
from app.models.certificate_models import CertificateReport
from app.models.developer_models import DeveloperReport
from app.models.permission_models import PermissionReport
from app.models.reputation_models import ReputationReport
from app.models.risk_models import OverallRiskLevel, RiskReport
from app.prompts.gemini_prompt import build_investigation_prompt
from app.services.gemini_service import LLMService, LLMUnavailableError

logger = logging.getLogger(__name__)


class GeminiDecisionTool:
    """
    Sends all investigation evidence to the LLM and returns a typed LLMDecision.

    Uses LLMService which tries Groq first, then Gemini as fallback.
    Falls back to a deterministic rule-based decision if all LLMs fail.

    Retained name GeminiDecisionTool for backward compatibility with
    RegistrationAgent constructor injection.
    """

    def __init__(self, gemini_service: LLMService) -> None:
        self._llm = gemini_service
        logger.debug("LLMDecisionTool initialised")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(
        self,
        app_metadata: AppMetadata,
        permission_report: PermissionReport,
        developer_report: DeveloperReport,
        certificate_report: CertificateReport,
        reputation_report: ReputationReport,
        risk_report: RiskReport,
    ) -> LLMDecision:
        """
        Build prompt, call LLM, parse response, return typed LLMDecision.

        Falls back to rule-based decision if all LLMs are unavailable.

        Args:
            app_metadata:       Raw application metadata.
            permission_report:  PermissionTool output.
            developer_report:   DeveloperTool output.
            certificate_report: CertificateTool output.
            reputation_report:  ReputationTool output.
            risk_report:        RiskScoringTool output.

        Returns:
            LLMDecision with threat summary, reasoning, evidence,
            recommendation, verdict, confidence, and is_llm_analysis flag.
        """
        logger.info(f"LLMDecisionTool: Analyzing {app_metadata.package_name}")
        start = time.time()

        try:
            prompt = build_investigation_prompt(
                app_metadata=app_metadata,
                permission_report=permission_report,
                developer_report=developer_report,
                certificate_report=certificate_report,
                reputation_report=reputation_report,
                risk_report=risk_report,
            )

            raw_response = self._llm.generate(prompt)
            decision = self._parse_response(raw_response)

            elapsed = time.time() - start
            logger.info(
                f"LLMDecisionTool: Analysis completed in {elapsed:.2f}s — "
                f"Verdict={decision.verdict} Confidence={decision.confidence:.0%}"
            )
            return decision

        except LLMUnavailableError as exc:
            logger.warning(f"LLMDecisionTool: LLM unavailable — using rule-based fallback. Reason: {exc}")
            return self._rule_based_fallback(risk_report)

        except Exception as exc:
            logger.error(f"LLMDecisionTool: Unexpected error — {exc}. Using fallback.")
            return self._rule_based_fallback(risk_report)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _parse_response(self, raw: str) -> LLMDecision:
        """
        Parse the LLM JSON response into a typed LLMDecision model.

        Strips markdown code fences if present before parsing.

        Args:
            raw: Raw text response from the LLM.

        Returns:
            Validated LLMDecision model.

        Raises:
            ValueError: If the response cannot be parsed as valid JSON
                        or is missing required keys.
        """
        cleaned = raw.strip()

        # Strip markdown code fences (```json ... ```)
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            cleaned = "\n".join(
                line for line in lines
                if not line.strip().startswith("```")
            ).strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"LLM returned invalid JSON: {exc}\nRaw (first 300 chars): {raw[:300]}"
            ) from exc

        required_keys = {"threat_summary", "reasoning", "evidence", "recommendation", "verdict", "confidence"}
        missing = required_keys - data.keys()
        if missing:
            raise ValueError(f"LLM response missing required keys: {missing}")

        return LLMDecision(
            threat_summary=data["threat_summary"],
            reasoning=data["reasoning"],
            evidence=data.get("evidence", []),
            recommendation=data["recommendation"],
            verdict=data["verdict"],
            confidence=float(data["confidence"]),
            is_llm_analysis=True,
        )

    def _rule_based_fallback(self, risk_report: RiskReport) -> LLMDecision:
        """
        Produce a deterministic LLMDecision based solely on the risk score.

        Used when all LLM providers are unavailable.

        Args:
            risk_report: Completed RiskReport from RiskEngine.

        Returns:
            LLMDecision with is_llm_analysis=False.
        """
        score = risk_report.overall_risk_score
        level = risk_report.risk_level

        if level in (OverallRiskLevel.SAFE, OverallRiskLevel.LOW):
            verdict = "SAFE"
            confidence = 0.75
            summary = "Rule-based analysis found no critical risk indicators."
            recommendation = (
                "The application appears safe based on automated analysis. "
                "Proceed with caution and verify the app on the official Play Store."
            )
        elif level == OverallRiskLevel.MEDIUM:
            verdict = "SUSPICIOUS"
            confidence = 0.70
            summary = "Rule-based analysis detected moderate risk indicators."
            recommendation = (
                "Exercise caution. Do not enter sensitive financial credentials "
                "such as UPI PIN, OTP, or banking passwords."
            )
        else:
            verdict = "HIGH_RISK"
            confidence = 0.85
            summary = "Rule-based analysis detected high or critical risk indicators."
            recommendation = (
                "Do NOT use this application. Uninstall immediately and "
                "report to your bank and cybercrime helpline (1930)."
            )

        flags_preview = "; ".join(risk_report.risk_summary[:5]) or "None"

        return LLMDecision(
            threat_summary=summary,
            reasoning=(
                f"LLM analysis was unavailable. Deterministic rule-based decision applied. "
                f"Overall risk score: {score}/100. Risk level: {level.value}. "
                f"Top flags: {flags_preview}"
            ),
            evidence=risk_report.risk_summary[:10],
            recommendation=recommendation,
            verdict=verdict,
            confidence=confidence,
            is_llm_analysis=False,
        )
