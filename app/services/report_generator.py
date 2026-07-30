# FinGuard AI — Report Generator Service
#
# Assembles the final DecisionReport from all collected state data.
# Saves a JSON copy to the reports/ directory.

import json
import logging
import time
from pathlib import Path

from app.config.config import get_settings
from app.models.agent_state import LLMDecision
from app.models.decision_models import AppInfoReport, DecisionReport, Verdict
from app.models.risk_models import OverallRiskLevel

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Assembles and persists the final DecisionReport.

    Reads all tool outputs from agent state and combines them into
    a single DecisionReport. Saves a timestamped JSON file to reports/.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        logger.debug("ReportGenerator initialised")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self, state: dict) -> DecisionReport:
        """
        Build a DecisionReport from the completed agent state.

        Args:
            state: Completed AgentState dictionary containing all reports.
                   state["decision_report"] must be an LLMDecision instance.

        Returns:
            Fully assembled DecisionReport.
        """
        logger.info("ReportGenerator: Assembling final DecisionReport")
        start = time.time()

        llm_decision: LLMDecision = state["decision_report"]
        risk_report = state["risk_report"]
        verdict = self._determine_verdict(risk_report.risk_level)

        report = DecisionReport(
            app_info=state["app_info"],
            permission_report=state["permission_report"],
            developer_report=state["developer_report"],
            certificate_report=state["certificate_report"],
            reputation_report=state["reputation_report"],
            risk_report=risk_report,
            threat_summary=llm_decision.threat_summary,
            reasoning=llm_decision.reasoning,
            evidence=llm_decision.evidence,
            recommendation=llm_decision.recommendation,
            verdict=verdict,
            confidence=llm_decision.confidence,
            is_gemini_analysis=llm_decision.is_llm_analysis,
        )

        self._save(report)

        elapsed = time.time() - start
        logger.info(f"ReportGenerator: Report assembled in {elapsed:.3f}s — Verdict: {verdict.value}")
        return report

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _determine_verdict(self, risk_level: OverallRiskLevel) -> Verdict:
        """Map OverallRiskLevel to final Verdict."""
        if risk_level in (OverallRiskLevel.SAFE, OverallRiskLevel.LOW):
            return Verdict.SAFE
        if risk_level == OverallRiskLevel.MEDIUM:
            return Verdict.SUSPICIOUS
        return Verdict.HIGH_RISK

    def _save(self, report: DecisionReport) -> None:
        """Persist the report as a timestamped JSON file."""
        reports_dir = self._settings.get_reports_dir()
        reports_dir.mkdir(parents=True, exist_ok=True)

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"report_{report.app_info.package_name}_{timestamp}.json"
        path = reports_dir / filename

        try:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(report.model_dump(), fh, indent=2, default=str)
            logger.info(f"ReportGenerator: Report saved → {path}")
        except OSError as exc:
            logger.error(f"ReportGenerator: Failed to save report — {exc}")
