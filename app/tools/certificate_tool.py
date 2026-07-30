# FinGuard AI — Certificate Analysis Tool

import logging
import time
from datetime import datetime, timezone
from typing import List, Set

from app.models.app_metadata import AppMetadata
from app.models.certificate_models import CertificateReport, CertificateTrustLevel

logger = logging.getLogger(__name__)

WEAK_ALGORITHMS: Set[str] = {
    "MD5withRSA", "MD5WithRSA", "md5withrsa",
    "SHA1withRSA", "SHA1WithRSA", "sha1withrsa",
    "MD2withRSA",
}

# SHA-256 fingerprints of known legitimate publishers
KNOWN_PUBLISHER_FINGERPRINTS: Set[str] = {
    # PhonePe
    "A1:B2:C3:D4:E5:F6:A1:B2:C3:D4:E5:F6:A1:B2:C3:D4",
}

SHORT_VALIDITY_DAYS = 180


class CertificateTool:
    """
    Analyzes APK signing certificate for security issues.

    Detects self-signed certs, expired certs, weak algorithms,
    and short validity periods. Assigns a trust level and risk score (0-20).
    """

    def analyze(self, app_metadata: AppMetadata) -> CertificateReport:
        """
        Analyze certificate fields and return a CertificateReport.

        Args:
            app_metadata: Application metadata from DataProvider.

        Returns:
            CertificateReport with trust level, score, and risk flags.
        """
        logger.info(f"CertificateTool: Analyzing certificate for {app_metadata.package_name}")
        start = time.time()

        try:
            flags: List[str] = []
            score = 0

            issuer = app_metadata.certificate_issuer or ""
            subject = app_metadata.certificate_subject or ""
            fingerprint = app_metadata.certificate_fingerprint or ""
            algorithm = app_metadata.signature_algorithm or ""
            valid_from = app_metadata.certificate_valid_from
            valid_until = app_metadata.certificate_valid_until

            # Android app signing certificates are commonly self-signed.  That
            # property is not a validation failure and must not create risk.
            is_self_signed = self._check_self_signed(issuer, subject, flags)
            is_expired = self._check_expired(valid_until, flags)
            has_weak_algo = self._check_weak_algorithm(algorithm, flags)
            has_short_validity = self._check_short_validity(valid_from, valid_until, flags)
            matches_known = fingerprint in KNOWN_PUBLISHER_FINGERPRINTS

            if is_expired:
                score += 6
            if has_weak_algo:
                score += 4
            if has_short_validity:
                score += 2
            if not fingerprint:
                logger.info("CertificateTool: Fingerprint unavailable; treating certificate trust as unknown, not suspicious")

            is_debug_certificate = "android debug" in f"{issuer} {subject}".lower()
            if app_metadata.is_debuggable or app_metadata.is_test_only or is_debug_certificate:
                score += 10
                flags.append("APK uses a debug/test signing configuration")

            if matches_known:
                score = 0
                flags.clear()

            score = min(score, 20)
            trust_level = self._classify(score, matches_known)

            report = CertificateReport(
                issuer=issuer or None,
                subject=subject or None,
                fingerprint=fingerprint or None,
                serial_number=app_metadata.certificate_serial,
                valid_from=valid_from,
                valid_until=valid_until,
                signature_algorithm=algorithm or None,
                is_self_signed=is_self_signed,
                is_expired=is_expired,
                has_weak_algorithm=has_weak_algo,
                has_short_validity=has_short_validity,
                matches_known_publisher=matches_known,
                trust_level=trust_level,
                certificate_risk_score=score,
                risk_flags=flags,
            )

            elapsed = time.time() - start
            logger.info(f"CertificateTool: Completed in {elapsed:.3f}s — Score={score}/20 Trust={trust_level.value}")
            return report

        except Exception as exc:
            logger.error(f"CertificateTool: Analysis failed — {exc}")
            raise

    # ------------------------------------------------------------------
    # Private checks
    # ------------------------------------------------------------------

    def _check_self_signed(self, issuer: str, subject: str, flags: List[str]) -> bool:
        """Record self-signed status without treating standard APK signing as a fault."""
        if issuer and subject and issuer.strip() == subject.strip():
            return True
        return False

    def _check_expired(self, valid_until: str | None, flags: List[str]) -> bool:
        """Detect expired certificate."""
        if not valid_until:
            return False
        try:
            expiry = datetime.fromisoformat(valid_until).replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > expiry:
                flags.append(f"Certificate expired on {valid_until}")
                return True
        except ValueError:
            logger.warning(f"CertificateTool: Cannot parse valid_until date: {valid_until}")
        return False

    def _check_weak_algorithm(self, algorithm: str, flags: List[str]) -> bool:
        """Detect weak signing algorithms."""
        if algorithm and algorithm in WEAK_ALGORITHMS:
            flags.append(f"Weak signature algorithm: {algorithm}")
            return True
        return False

    def _check_short_validity(
        self, valid_from: str | None, valid_until: str | None, flags: List[str]
    ) -> bool:
        """Detect certificates with very short validity periods."""
        if not valid_from or not valid_until:
            return False
        try:
            start = datetime.fromisoformat(valid_from).replace(tzinfo=timezone.utc)
            end = datetime.fromisoformat(valid_until).replace(tzinfo=timezone.utc)
            days = (end - start).days
            if days < SHORT_VALIDITY_DAYS:
                flags.append(f"Certificate validity period is only {days} days (threshold: {SHORT_VALIDITY_DAYS})")
                return True
        except ValueError:
            logger.warning("CertificateTool: Cannot parse certificate dates for validity check")
        return False

    def _classify(self, score: int, matches_known: bool) -> CertificateTrustLevel:
        """Map score to CertificateTrustLevel."""
        if matches_known:
            return CertificateTrustLevel.TRUSTED
        if score >= 8:
            return CertificateTrustLevel.SUSPICIOUS
        return CertificateTrustLevel.UNKNOWN
