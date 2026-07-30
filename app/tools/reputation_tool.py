# FinGuard AI — Reputation Analysis Tool

import logging
import re
import time
from typing import Dict, List, Set

from app.models.app_metadata import AppMetadata
from app.models.reputation_models import ReputationLevel, ReputationReport

logger = logging.getLogger(__name__)

# Known legitimate package names for major Indian financial apps
KNOWN_LEGITIMATE_PACKAGES: Dict[str, str] = {
    "com.android.chrome": "Google Chrome",
    "com.phonepe.app": "PhonePe",
    "net.one97.paytm": "Paytm",
    "com.google.android.apps.nbu.paisa.user": "Google Pay",
    "in.org.npci.upiapp": "BHIM",
    "in.amazon.mShop.android.shopping": "Amazon Pay",
    "com.mobikwik_new": "MobiKwik",
    "com.freecharge.android": "FreeCharge",
    "com.sbi.lotusintouch": "SBI YONO",
    "com.snapwork.hdfc": "HDFC MobileBanking",
    "com.csam.icici.bank.imobile": "iMobile Pay",
    "com.axis.mobile": "Axis Mobile",
    "com.msf.kbank.mobile": "Kotak Mobile Banking",
    "com.razorpay.payments.app": "Razorpay",
    "com.whatsapp": "WhatsApp",
}

# Brand keywords that fraudulent packages commonly impersonate
IMPERSONATION_KEYWORDS: List[str] = [
    "phonepe", "paytm", "gpay", "googlepay", "bhim", "amazonpay",
    "mobikwik", "freecharge", "sbi", "hdfc", "icici", "axis", "kotak",
    "razorpay", "upi", "bank", "wallet", "pay", "money",
]

# Regex patterns for known scam package naming conventions
SCAM_PATTERNS: List[str] = [
    r"\.fake\.",
    r"\.clone\.",
    r"\.hack\.",
    r"\.mod\.",
    r"\.cracked\.",
    r"\.unofficial\.",
    r"\d{6,}",          # long numeric suffix
    r"[a-z]{1,3}\.[a-z]{1,3}\.[a-z]{1,3}\.[a-z]{1,3}",  # 4-segment very short package
]


class ReputationTool:
    """
    Evaluates application reputation using Play Store signals and
    package name analysis.

    Assigns a reputation level and risk score (0-20).
    """

    def analyze(self, app_metadata: AppMetadata) -> ReputationReport:
        """
        Analyze reputation signals and return a ReputationReport.

        Args:
            app_metadata: Application metadata from DataProvider.

        Returns:
            ReputationReport with reputation level, score, and risk flags.
        """
        logger.info(f"ReputationTool: Analyzing {app_metadata.package_name}")
        start = time.time()

        try:
            flags: List[str] = []
            score = 0

            package = app_metadata.package_name.lower()
            is_known = package in KNOWN_LEGITIMATE_PACKAGES
            is_play_store = self._is_play_store(app_metadata.install_source)
            is_established_play_app = self._is_established_play_app(app_metadata, is_play_store)

            impersonating, target = self._check_impersonation(package, is_known, flags)
            matches_scam = self._check_scam_patterns(package, flags)
            has_suspicious_rating = self._check_suspicious_rating(app_metadata, flags)
            has_low_installs = self._check_low_installs(app_metadata, is_known, flags)

            if impersonating:
                score += 10
            if matches_scam:
                score += 5
            if has_suspicious_rating:
                score += 3
            if has_low_installs:
                score += 2

            if self._is_sideloaded(app_metadata.install_source):
                score += 8
                flags.append("App was installed from a sideloaded or untrusted source")

            if is_known or is_established_play_app:
                score = 0
                flags.clear()

            score = min(score, 20)
            reputation_level = self._classify(score, is_known or is_established_play_app)

            report = ReputationReport(
                package_name=app_metadata.package_name,
                play_store_rating=app_metadata.play_store_rating,
                play_store_reviews=app_metadata.play_store_reviews,
                play_store_installs=app_metadata.play_store_installs,
                play_store_last_updated=app_metadata.play_store_last_updated,
                is_known_vendor=is_known,
                is_impersonating=impersonating,
                impersonation_target=target,
                has_suspicious_rating=has_suspicious_rating,
                has_low_installs=has_low_installs,
                matches_scam_pattern=matches_scam,
                reputation_level=reputation_level,
                reputation_risk_score=score,
                risk_flags=flags,
            )

            elapsed = time.time() - start
            logger.info(f"ReputationTool: Completed in {elapsed:.3f}s — Score={score}/20 Level={reputation_level.value}")
            return report

        except Exception as exc:
            logger.error(f"ReputationTool: Analysis failed — {exc}")
            raise

    # ------------------------------------------------------------------
    # Private checks
    # ------------------------------------------------------------------

    def _check_impersonation(
        self, package: str, is_known: bool, flags: List[str]
    ) -> tuple[bool, str | None]:
        """Detect package name impersonation of known legitimate apps."""
        if is_known:
            return False, None

        for keyword in IMPERSONATION_KEYWORDS:
            if keyword in package:
                # Check it's not the real package
                for real_pkg, brand in KNOWN_LEGITIMATE_PACKAGES.items():
                    if keyword in real_pkg and package != real_pkg:
                        flags.append(
                            f"Package '{package}' appears to impersonate '{brand}' ({real_pkg})"
                        )
                        return True, brand
        return False, None

    def _is_play_store(self, source: str | None) -> bool:
        return (source or "").strip().lower() in {"play_store", "google play", "google_play", "com.android.vending"}

    def _is_sideloaded(self, source: str | None) -> bool:
        return (source or "").strip().lower() in {"sideload", "unknown", "adb", "package installer"}

    def _is_established_play_app(self, meta: AppMetadata, is_play_store: bool) -> bool:
        """Established Play distribution is positive evidence, not a risk signal."""
        if not is_play_store or meta.play_store_rating is None or meta.play_store_reviews is None:
            return False
        return meta.play_store_rating >= 3.5 and meta.play_store_reviews >= 1_000

    def _check_scam_patterns(self, package: str, flags: List[str]) -> bool:
        """Check package name against known scam naming patterns."""
        for pattern in SCAM_PATTERNS:
            if re.search(pattern, package):
                flags.append(f"Package name matches scam pattern: '{pattern}'")
                return True
        return False

    def _check_suspicious_rating(self, meta: AppMetadata, flags: List[str]) -> bool:
        """Flag suspiciously high rating with very few reviews."""
        if meta.play_store_rating is None or meta.play_store_reviews is None:
            return False
        if meta.play_store_rating >= 4.8 and meta.play_store_reviews < 50:
            flags.append(
                f"Suspiciously high rating ({meta.play_store_rating}) "
                f"with only {meta.play_store_reviews} reviews"
            )
            return True
        return False

    def _check_low_installs(self, meta: AppMetadata, is_known: bool, flags: List[str]) -> bool:
        """Flag near-zero installs for apps claiming to be established services."""
        if is_known or not meta.play_store_installs:
            return False
        low_bands = {"1+", "5+", "10+", "50+", "100+"}
        if meta.play_store_installs in low_bands:
            flags.append(
                f"Very low install count '{meta.play_store_installs}' "
                f"for an app claiming to be a financial service"
            )
            return True
        return False

    def _classify(self, score: int, is_known: bool) -> ReputationLevel:
        """Map score to ReputationLevel."""
        if is_known:
            return ReputationLevel.ESTABLISHED
        if score >= 8:
            return ReputationLevel.SUSPICIOUS
        return ReputationLevel.UNKNOWN
