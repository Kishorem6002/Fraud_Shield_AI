# FinGuard AI — App Info Tool

import logging
import time
from typing import List

from app.models.app_metadata import AppMetadata
from app.models.decision_models import AppInfoReport

logger = logging.getLogger(__name__)

# Known legitimate financial brands whose names should match their packages
KNOWN_BRANDS: dict = {
    "phonepe": "com.phonepe.app",
    "paytm": "net.one97.paytm",
    "gpay": "com.google.android.apps.nbu.paisa.user",
    "googlepay": "com.google.android.apps.nbu.paisa.user",
    "bhim": "in.org.npci.upiapp",
    "amazonpay": "in.amazon.mShop.android.shopping",
    "mobikwik": "com.mobikwik_new",
    "freecharge": "com.freecharge.android",
    "sbi": "com.sbi.lotusintouch",
    "hdfc": "com.snapwork.hdfc",
    "icici": "com.csam.icici.bank.imobile",
    "axis": "com.axis.mobile",
    "kotak": "com.msf.kbank.mobile",
}


class AppInfoTool:
    """
    Extracts and validates core application identity fields.

    Flags name-to-package mismatches and suspiciously low version codes
    for apps claiming to be established financial brands.
    """

    def analyze(self, app_metadata: AppMetadata) -> AppInfoReport:
        """
        Analyze application identity and return a structured report.

        Args:
            app_metadata: Raw application metadata from DataProvider.

        Returns:
            AppInfoReport with identity fields and any raised flags.
        """
        logger.info(f"AppInfoTool: Analyzing {app_metadata.package_name}")
        start = time.time()

        try:
            flags: List[str] = []
            name_package_mismatch = self._check_name_package_mismatch(app_metadata, flags)
            suspicious_version = self._check_suspicious_version(app_metadata, flags)

            report = AppInfoReport(
                app_name=app_metadata.app_name,
                package_name=app_metadata.package_name,
                version_name=app_metadata.version_name,
                version_code=app_metadata.version_code,
                min_sdk=app_metadata.min_sdk,
                target_sdk=app_metadata.target_sdk,
                install_source=app_metadata.install_source,
                apk_path=app_metadata.apk_path,
                name_package_mismatch=name_package_mismatch,
                suspicious_version=suspicious_version,
                flags=flags,
            )

            elapsed = time.time() - start
            logger.info(f"AppInfoTool: Completed in {elapsed:.3f}s — flags={len(flags)}")
            return report

        except Exception as exc:
            logger.error(f"AppInfoTool: Analysis failed — {exc}")
            raise

    # ------------------------------------------------------------------
    # Private checks
    # ------------------------------------------------------------------

    def _check_name_package_mismatch(self, meta: AppMetadata, flags: List[str]) -> bool:
        """Detect when app_name claims a known brand but package doesn't match."""
        app_name_lower = meta.app_name.lower()
        package_lower = meta.package_name.lower()

        for brand, expected_package in KNOWN_BRANDS.items():
            if brand in app_name_lower and expected_package not in package_lower:
                flags.append(
                    f"App claims to be '{brand}' but package '{meta.package_name}' "
                    f"does not match expected '{expected_package}'"
                )
                return True
        return False

    def _check_suspicious_version(self, meta: AppMetadata, flags: List[str]) -> bool:
        """Flag very low version codes on apps claiming to be established brands."""
        if meta.version_code is None:
            return False

        app_name_lower = meta.app_name.lower()
        is_known_brand = any(brand in app_name_lower for brand in KNOWN_BRANDS)

        if is_known_brand and meta.version_code < 10:
            flags.append(
                f"Version code {meta.version_code} is suspiciously low for an app "
                f"claiming to be an established financial service"
            )
            return True
        return False
