# FinGuard AI — Registration Agent
#
# Orchestrates the full investigation workflow.
# Contains zero business logic — only sequencing.

import logging
import time
from typing import Any, Dict

from app.models.app_metadata import AppMetadata
from app.models.decision_models import DecisionReport
from app.providers.data_provider import DataProvider
from app.services.report_generator import ReportGenerator
from app.tools.app_info_tool import AppInfoTool
from app.tools.certificate_tool import CertificateTool
from app.tools.developer_tool import DeveloperTool
from app.tools.gemini_decision_tool import GeminiDecisionTool
from app.tools.permission_tool import PermissionTool
from app.tools.reputation_tool import ReputationTool
from app.tools.risk_scoring_tool import RiskScoringTool

logger = logging.getLogger(__name__)


class RegistrationAgent:
    """
    Orchestrates the FinGuard AI investigation pipeline.

    Accepts a DataProvider and all tool instances via constructor injection.
    Executes each tool in sequence, accumulates state, and returns
    the final DecisionReport.

    The agent never knows whether data came from ADB or JSON.
    The agent contains no scoring, parsing, or analysis logic.
    """

    def __init__(
        self,
        provider: DataProvider,
        app_info_tool: AppInfoTool,
        permission_tool: PermissionTool,
        developer_tool: DeveloperTool,
        certificate_tool: CertificateTool,
        reputation_tool: ReputationTool,
        risk_scoring_tool: RiskScoringTool,
        gemini_decision_tool: GeminiDecisionTool,
        report_generator: ReportGenerator,
    ) -> None:
        self._provider = provider
        self._app_info_tool = app_info_tool
        self._permission_tool = permission_tool
        self._developer_tool = developer_tool
        self._certificate_tool = certificate_tool
        self._reputation_tool = reputation_tool
        self._risk_scoring_tool = risk_scoring_tool
        self._gemini_decision_tool = gemini_decision_tool
        self._report_generator = report_generator
        logger.debug("RegistrationAgent initialised")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def investigate(self, package_name: str) -> DecisionReport:
        """
        Run the full security investigation for the given package.

        Steps:
            1. Collect AppMetadata from DataProvider
            2. AppInfoTool       → state["app_info"]
            3. PermissionTool    → state["permission_report"]
            4. DeveloperTool     → state["developer_report"]
            5. CertificateTool   → state["certificate_report"]
            6. ReputationTool    → state["reputation_report"]
            7. RiskScoringTool   → state["risk_report"]
            8. GeminiDecisionTool→ state["decision_report"]
            9. ReportGenerator   → DecisionReport

        Args:
            package_name: Android package identifier to investigate.

        Returns:
            Fully assembled DecisionReport.
        """
        logger.info(f"RegistrationAgent: Starting investigation for {package_name}")
        overall_start = time.time()

        state: Dict[str, Any] = {}

        # Step 1 — Collect metadata
        state["app_metadata"] = self._collect_metadata(package_name)

        # Step 2 — App identity
        state["app_info"] = self._app_info_tool.analyze(state["app_metadata"])

        # Step 3 — Permissions
        state["permission_report"] = self._permission_tool.analyze(state["app_metadata"])

        # Step 4 — Developer
        state["developer_report"] = self._developer_tool.analyze(state["app_metadata"])

        # Step 5 — Certificate
        state["certificate_report"] = self._certificate_tool.analyze(state["app_metadata"])

        # Step 6 — Reputation
        state["reputation_report"] = self._reputation_tool.analyze(state["app_metadata"])

        # Step 7 — Risk scoring
        state["risk_report"] = self._risk_scoring_tool.analyze(
            permission_report=state["permission_report"],
            developer_report=state["developer_report"],
            certificate_report=state["certificate_report"],
            reputation_report=state["reputation_report"],
        )

        # Step 8 — Gemini decision
        state["decision_report"] = self._gemini_decision_tool.analyze(
            app_metadata=state["app_metadata"],
            permission_report=state["permission_report"],
            developer_report=state["developer_report"],
            certificate_report=state["certificate_report"],
            reputation_report=state["reputation_report"],
            risk_report=state["risk_report"],
        )

        # Step 9 — Assemble final report
        final_report = self._report_generator.generate(state)

        elapsed = time.time() - overall_start
        logger.info(
            f"RegistrationAgent: Investigation complete in {elapsed:.2f}s — "
            f"Verdict={final_report.verdict.value} Score={final_report.risk_report.overall_risk_score}/100"
        )
        return final_report

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _collect_metadata(self, package_name: str) -> AppMetadata:
        """Fetch AppMetadata from the configured DataProvider."""
        logger.info(f"RegistrationAgent: Collecting metadata via {type(self._provider).__name__}")
        return self._provider.get_app_data(package_name)
