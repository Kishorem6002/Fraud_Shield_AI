# FinGuard AI — Risk Engine Service
#
# Combines all tool reports into a single composite risk score.
# All scoring weights and thresholds live here.

import logging
from typing import List

from app.config.config import get_settings
from app.models.permission_models import PermissionReport
from app.models.developer_models import DeveloperReport
from app.models.certificate_models import CertificateReport
from app.models.reputation_models import ReputationReport
from app.models.risk_models import OverallRiskLevel, RiskReport, ScoreBreakdown

logger = logging.getLogger(__name__)


class RiskEngine:
    """
    Combines individual tool risk scores into one overall RiskReport.

    Scoring contract:
        Permission   0–40
        Developer    0–20
        Certificate  0–20
        Reputation   0–20
        ─────────────────
        Total        0–100

    Risk levels:
        0–20   SAFE
        21–40  LOW
        41–60  MEDIUM
        61–80  HIGH
        81–100 CRITICAL
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        logger.debug("RiskEngine initialised")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def calculate(
        self,
        permission_report: PermissionReport,
        developer_report: DeveloperReport,
        certificate_report: CertificateReport,
        reputation_report: ReputationReport,
    ) -> RiskReport:
        """
        Calculate the composite risk score from all four tool reports.

        Args:
            permission_report:   Output of PermissionTool.
            developer_report:    Output of DeveloperTool.
            certificate_report:  Output of CertificateTool.
            reputation_report:   Output of ReputationTool.

        Returns:
            RiskReport with overall score, level, breakdown, and summary.
        """
        logger.info("RiskEngine: Calculating composite risk score")

        perm_score = permission_report.permission_risk_score
        dev_score = developer_report.developer_risk_score
        cert_score = certificate_report.certificate_risk_score
        rep_score = reputation_report.reputation_risk_score

        # Trust is affirmative evidence.  Apply bounded credits so a trusted
        # publisher and established distribution can offset benign permission
        # context, but never erase concrete exploit or signature findings.
        trust_credit = 0
        if developer_report.trust_level.value == "TRUSTED":
            trust_credit += 8
        if certificate_report.trust_level.value == "TRUSTED":
            trust_credit += 4
        if reputation_report.reputation_level.value == "ESTABLISHED":
            trust_credit += 8
        trust_credit = min(trust_credit, 20)

        raw_total = perm_score + dev_score + cert_score + rep_score
        total = raw_total - trust_credit
        # An unverifiable publisher plus an untrusted install path is a
        # materially different situation from either signal alone.  Preserve a
        # HIGH floor even when the APK has not requested permissions yet.
        is_untrusted_sideload = (
            developer_report.trust_level.value != "TRUSTED"
            and any("sideloaded or untrusted source" in flag.lower() for flag in reputation_report.risk_flags)
        )
        if is_untrusted_sideload:
            total = max(total, self._settings.risk_threshold_medium + 1)
        total = max(0, min(100, total))

        risk_level = self._classify(total)

        risk_summary = self._aggregate_flags(
            permission_report, developer_report, certificate_report, reputation_report
        )
        if trust_credit:
            risk_summary.insert(0, f"[TRUST] Verified publisher/reputation evidence reduced risk by {trust_credit} points")
        if is_untrusted_sideload:
            risk_summary.append("[RISK ENGINE] Unverified developer combined with sideloaded distribution requires HIGH risk review")

        report = RiskReport(
            overall_risk_score=total,
            risk_level=risk_level,
            score_breakdown=ScoreBreakdown(
                permission_score=perm_score,
                developer_score=dev_score,
                certificate_score=cert_score,
                reputation_score=rep_score,
            ),
            risk_summary=risk_summary,
        )

        logger.info(
            f"RiskEngine: Score={total}/100 (raw={raw_total}, trust_credit={trust_credit}) | Level={risk_level.value} | "
            f"Breakdown: perm={perm_score} dev={dev_score} cert={cert_score} rep={rep_score}"
        )
        return report

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _classify(self, score: int) -> OverallRiskLevel:
        """Map numeric score to OverallRiskLevel."""
        if score <= self._settings.risk_threshold_safe:
            return OverallRiskLevel.SAFE
        if score <= self._settings.risk_threshold_low:
            return OverallRiskLevel.LOW
        if score <= self._settings.risk_threshold_medium:
            return OverallRiskLevel.MEDIUM
        if score <= self._settings.risk_threshold_high:
            return OverallRiskLevel.HIGH
        return OverallRiskLevel.CRITICAL

    def _aggregate_flags(
        self,
        permission_report: PermissionReport,
        developer_report: DeveloperReport,
        certificate_report: CertificateReport,
        reputation_report: ReputationReport,
    ) -> List[str]:
        """Collect all risk flags from every tool report."""
        flags: List[str] = []
        flags.extend([f"[PERMISSION] {f}" for f in permission_report.risk_flags])
        flags.extend([f"[DEVELOPER]  {f}" for f in developer_report.risk_flags])
        flags.extend([f"[CERTIFICATE] {f}" for f in certificate_report.risk_flags])
        flags.extend([f"[REPUTATION] {f}" for f in reputation_report.risk_flags])
        return flags
