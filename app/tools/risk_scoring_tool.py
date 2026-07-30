# FinGuard AI — Risk Scoring Tool
#
# Delegates all scoring logic to RiskEngine.
# This tool only orchestrates the call and writes the result to state.

import logging
import time

from app.models.certificate_models import CertificateReport
from app.models.developer_models import DeveloperReport
from app.models.permission_models import PermissionReport
from app.models.reputation_models import ReputationReport
from app.models.risk_models import RiskReport
from app.services.risk_engine import RiskEngine

logger = logging.getLogger(__name__)


class RiskScoringTool:
    """
    Passes all four tool reports to RiskEngine and returns a RiskReport.

    Contains no scoring logic. All weights and thresholds live in RiskEngine.
    """

    def __init__(self, risk_engine: RiskEngine) -> None:
        self._engine = risk_engine
        logger.debug("RiskScoringTool initialised")

    def analyze(
        self,
        permission_report: PermissionReport,
        developer_report: DeveloperReport,
        certificate_report: CertificateReport,
        reputation_report: ReputationReport,
    ) -> RiskReport:
        """
        Calculate the overall risk score by delegating to RiskEngine.

        Args:
            permission_report:   Output of PermissionTool.
            developer_report:    Output of DeveloperTool.
            certificate_report:  Output of CertificateTool.
            reputation_report:   Output of ReputationTool.

        Returns:
            RiskReport with composite score, level, and breakdown.
        """
        logger.info("RiskScoringTool: Delegating to RiskEngine")
        start = time.time()

        try:
            report = self._engine.calculate(
                permission_report=permission_report,
                developer_report=developer_report,
                certificate_report=certificate_report,
                reputation_report=reputation_report,
            )
            elapsed = time.time() - start
            logger.info(
                f"RiskScoringTool: Completed in {elapsed:.3f}s — "
                f"Score={report.overall_risk_score}/100 Level={report.risk_level.value}"
            )
            return report

        except Exception as exc:
            logger.error(f"RiskScoringTool: Failed — {exc}")
            raise
