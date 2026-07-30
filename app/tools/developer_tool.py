# FinGuard AI — Developer Analysis Tool

import logging
import re
import time
from typing import List, Set

from app.models.app_metadata import AppMetadata
from app.models.developer_models import DeveloperReport, DeveloperTrustLevel

logger = logging.getLogger(__name__)

FREE_EMAIL_DOMAINS: Set[str] = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
    "live.com", "rediffmail.com", "ymail.com", "protonmail.com",
}

KNOWN_TRUSTED_VENDORS: Set[str] = {
    "phonepe private limited", "phonepe pvt ltd", "phonepe pvt. ltd.",
    "one97 communications", "one97 communications limited",
    "google llc", "amazon", "npci", "mobikwik",
    "freecharge", "state bank of india", "hdfc bank",
    "icici bank", "axis bank", "kotak mahindra bank",
    "paytm", "razorpay", "microsoft", "microsoft corporation",
    "meta", "meta platforms", "meta platforms, inc.", "samsung",
    "samsung electronics", "samsung electronics co., ltd.",
}

# Package evidence is deliberately exact rather than namespace-wide: a fake APK
# can use a look-alike prefix such as ``com.phonepe.fake``.
TRUSTED_PACKAGES = {
    "com.android.chrome", "com.phonepe.app", "net.one97.paytm",
    "com.google.android.apps.nbu.paisa.user", "com.whatsapp",
}

GENERIC_NAME_PATTERNS: List[str] = [
    r"^(app|mobile|android|user|admin|test|dev|developer)\d*$",
    r"^[a-z]{1,4}\d{4,}$",   # e.g. "app12345"
    r"^[a-zA-Z0-9]{32,}$",   # random hash-like string
]


class DeveloperTool:
    """
    Analyzes developer identity for signs of a fraudulent or disposable account.

    Assigns a trust level and a risk score (0-20).
    """

    def analyze(self, app_metadata: AppMetadata) -> DeveloperReport:
        """
        Analyze developer identity fields and return a DeveloperReport.

        Args:
            app_metadata: Application metadata from DataProvider.

        Returns:
            DeveloperReport with trust level, score, and risk flags.
        """
        logger.info(f"DeveloperTool: Analyzing developer for {app_metadata.package_name}")
        start = time.time()

        try:
            flags: List[str] = []
            score = 0

            name = (app_metadata.developer_name or "").strip()
            email = (app_metadata.developer_email or "").strip().lower()
            website = (app_metadata.developer_website or "").strip()

            is_known = self._is_known_vendor(name) or self._is_trusted_package(app_metadata.package_name)
            uses_free_email = self._uses_free_email(email, flags)
            has_website = bool(website)
            name_is_generic = self._name_is_generic(name, flags)

            if not has_website:
                flags.append("Developer has no declared website")
                score += 5

            if uses_free_email:
                score += 5

            if name_is_generic:
                score += 5

            if not name:
                flags.append("Developer name is missing")
                score += 5

            if is_known:
                score = 0
                flags.clear()

            score = min(score, 20)
            trust_level = self._classify(score, is_known)

            report = DeveloperReport(
                developer_name=name or None,
                developer_email=email or None,
                developer_website=website or None,
                uses_free_email_domain=uses_free_email,
                has_website=has_website,
                name_is_generic=name_is_generic,
                is_known_vendor=is_known,
                trust_level=trust_level,
                developer_risk_score=score,
                risk_flags=flags,
            )

            elapsed = time.time() - start
            logger.info(f"DeveloperTool: Completed in {elapsed:.3f}s — Score={score}/20 Trust={trust_level.value}")
            return report

        except Exception as exc:
            logger.error(f"DeveloperTool: Analysis failed — {exc}")
            raise

    # ------------------------------------------------------------------
    # Private checks
    # ------------------------------------------------------------------

    def _is_known_vendor(self, name: str) -> bool:
        """Check if developer name matches a known legitimate vendor."""
        normalized = re.sub(r"\s+", " ", name.lower()).strip()
        return normalized in KNOWN_TRUSTED_VENDORS

    def _is_trusted_package(self, package_name: str) -> bool:
        """Use stable official package namespaces when publisher metadata is absent."""
        package = (package_name or "").lower()
        return package in TRUSTED_PACKAGES

    def _uses_free_email(self, email: str, flags: List[str]) -> bool:
        """Check if email uses a free consumer domain."""
        if not email or "@" not in email:
            return False
        domain = email.split("@")[-1]
        if domain in FREE_EMAIL_DOMAINS:
            flags.append(f"Developer uses free email domain: {domain}")
            return True
        return False

    def _name_is_generic(self, name: str, flags: List[str]) -> bool:
        """Check if publisher name looks auto-generated or generic."""
        if not name:
            return False
        for pattern in GENERIC_NAME_PATTERNS:
            if re.match(pattern, name.lower()):
                flags.append(f"Developer name '{name}' appears generic or auto-generated")
                return True
        return False

    def _classify(self, score: int, is_known: bool) -> DeveloperTrustLevel:
        """Map score to DeveloperTrustLevel."""
        if is_known:
            return DeveloperTrustLevel.TRUSTED
        if score >= 10:
            return DeveloperTrustLevel.SUSPICIOUS
        return DeveloperTrustLevel.UNKNOWN
