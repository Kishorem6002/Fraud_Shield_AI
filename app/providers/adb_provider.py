# FinGuard AI — ADB Data Provider
#
# Implements DataProvider using a live Android device via ADB.
# All ADB communication is delegated to ADBService.
# All parsing of raw ADB output lives here.

import logging
import re
import time
from typing import List, Optional

from app.models.app_metadata import AppMetadata
from app.providers.data_provider import DataProvider
from app.services.adb_service import (
    ADBService,
    ADBUnavailableError,
    ADBPackageNotFoundError,
)

logger = logging.getLogger(__name__)


class ADBDataProvider(DataProvider):
    """
    Collects AppMetadata from a connected Android device via ADB.

    Workflow:
        1. check_adb_available()
        2. check_device_connected()
        3. get_package_details()   -> raw dumpsys output
        4. get_apk_path()          -> raw pm path output
        5. Parse raw output -> AppMetadata

    Raises ADBUnavailableError on any failure so the provider factory
    can transparently fall back to JSONDataProvider.
    """

    def __init__(self, adb_service: ADBService) -> None:
        self._adb = adb_service
        logger.debug("ADBDataProvider initialised")

    # ------------------------------------------------------------------
    # DataProvider interface
    # ------------------------------------------------------------------

    def get_app_data(self, package_name: str) -> AppMetadata:
        """
        Collect AppMetadata from the connected device for the given package.

        Args:
            package_name: Android package identifier e.g. com.phonepe.app

        Returns:
            Fully populated AppMetadata model.

        Raises:
            ADBUnavailableError: If ADB is unavailable or any command fails.
            ADBPackageNotFoundError: If the package is not installed.
        """
        logger.info(f"ADBDataProvider: Collecting metadata for {package_name}")
        start = time.time()

        try:
            # Step 1 — Verify ADB is available
            if not self._adb.check_adb_available():
                raise ADBUnavailableError("adb executable not found")

            # Step 2 — Verify device is connected
            if not self._adb.check_device_connected():
                raise ADBUnavailableError("No authorised Android device connected")

            # Step 3 — Collect raw data
            raw_details = self._adb.get_package_details(package_name)
            raw_apk_path = self._safe_get_apk_path(package_name)

            # Step 4 — Parse into AppMetadata
            metadata = self._parse(package_name, raw_details, raw_apk_path)

            elapsed = time.time() - start
            logger.info(
                f"ADBDataProvider: Metadata collected in {elapsed:.2f}s — "
                f"app={metadata.app_name} version={metadata.version_name}"
            )
            return metadata

        except (ADBUnavailableError, ADBPackageNotFoundError):
            raise
        except Exception as exc:
            raise ADBUnavailableError(
                f"ADBDataProvider: Unexpected failure for {package_name}: {exc}"
            ) from exc

    def list_financial_apps(self) -> List[str]:
        """
        Return a list of installed financial app package names.

        Returns:
            List of package name strings matching financial keywords.

        Raises:
            ADBUnavailableError: If ADB or device is unavailable.
        """
        logger.info("ADBDataProvider: Scanning for financial apps")

        if not self._adb.check_adb_available():
            raise ADBUnavailableError("adb executable not found")

        if not self._adb.check_device_connected():
            raise ADBUnavailableError("No authorised Android device connected")

        apps = self._adb.find_financial_apps()
        logger.info(f"ADBDataProvider: Detected {len(apps)} financial app(s): {apps}")
        return apps

    # ------------------------------------------------------------------
    # Private parsers
    # ------------------------------------------------------------------

    def _parse(
        self,
        package_name: str,
        raw_details: str,
        raw_apk_path: Optional[str],
    ) -> AppMetadata:
        """
        Parse raw `dumpsys package` output into an AppMetadata model.

        Real dumpsys format (verified against Android 16 / API 35):

            versionCode=26071002 minSdk=24 targetSdk=35
            versionName=26.07.10.0
            installerPackageName=com.android.vending
            firstInstallTime=2024-12-20 19:20:30
            lastUpdateTime=2026-07-24 01:07:02
            flags=[ HAS_CODE ALLOW_CLEAR_USER_DATA ]
            apkSigningVersion=3
            requested permissions:
              android.permission.READ_SMS
              android.permission.INTERNET
              ...

        Args:
            package_name: Android package identifier.
            raw_details:  Full output of `adb shell dumpsys package <pkg>`.
            raw_apk_path: Raw output of `adb shell pm path <pkg>` or None.

        Returns:
            Populated AppMetadata model.
        """
        return AppMetadata(
            app_name=self._parse_app_name(raw_details, package_name),
            package_name=package_name,
            version_name=self._extract(raw_details, r"versionName=([^\s\r\n]+)"),
            version_code=self._extract_int(raw_details, r"versionCode=(\d+)"),
            min_sdk=self._extract_int(raw_details, r"\bminSdk=(\d+)"),
            target_sdk=self._extract_int(raw_details, r"\btargetSdk=(\d+)"),
            permissions=self._parse_permissions(raw_details),
            install_source=self._parse_install_source(raw_details),
            apk_path=self._parse_apk_path(raw_apk_path),
            developer_name=self._parse_developer_name(raw_details, package_name),
            # Certificate fields — available only if apksigner output is present;
            # dumpsys does not expose them directly on modern Android.
            certificate_issuer=self._extract(raw_details, r"issuer=([^\r\n]+)"),
            certificate_subject=self._extract(raw_details, r"subject=([^\r\n]+)"),
            certificate_fingerprint=self._extract(
                raw_details, r"SHA-256 certificate digest:\s*([a-fA-F0-9:]+)"
            ),
            certificate_serial=self._extract(raw_details, r"serialNumber=([^\s\r\n]+)"),
            certificate_valid_from=self._extract(raw_details, r"notBefore=([^\r\n]+)"),
            certificate_valid_until=self._extract(raw_details, r"notAfter=([^\r\n]+)"),
            signature_algorithm=self._extract(raw_details, r"signatureAlgorithm=([^\s\r\n]+)"),
            # ADB-sourced device fields
            is_debuggable=self._parse_debuggable(raw_details),
            is_test_only=self._parse_test_only(raw_details),
            first_install_time=self._extract(raw_details, r"firstInstallTime=([^\r\n]+)"),
            last_update_time=self._extract(raw_details, r"lastUpdateTime=([^\r\n]+)"),
            exported_activities=self._parse_exported_components(raw_details, "Activity"),
            exported_services=self._parse_exported_components(raw_details, "Service"),
            broadcast_receivers=self._parse_broadcast_receivers(raw_details),
            content_providers=self._parse_content_providers(raw_details),
            shared_user_id=self._extract(raw_details, r"sharedUserId=([^\s\r\n]+)"),
            apk_signing_version=self._extract_int(raw_details, r"apkSigningVersion=(\d+)"),
        )

    def _parse_app_name(self, raw: str, package_name: str) -> str:
        """
        Extract app label from dumpsys output.

        Real dumpsys does not reliably expose a human-readable label.
        We try nonLocalizedLabel first, then fall back to the package name.
        """
        name = self._extract(raw, r"(?m)^\s*nonLocalizedLabel=(.+?)\s*$")
        if name and name != "null":
            return name
        return package_name

    def _parse_permissions(self, raw: str) -> List[str]:
        """
        Extract all requested permissions from the `requested permissions:`
        block in dumpsys output.

        Real format (Android 13+):
            requested permissions:
              android.permission.READ_SMS
              android.permission.INTERNET
              com.google.android.c2dm.permission.RECEIVE
              ...
            install permissions:        <- signals end of block

        Permission entries can be indented or bare.  The next section header
        (for example, `install permissions:`) terminates the block.
        """
        perms: List[str] = []
        in_block = False

        for line in raw.splitlines():
            stripped = line.strip()
            if not stripped:
                continue

            if re.fullmatch(r"requested\s+permissions:\s*", stripped, re.IGNORECASE):
                in_block = True
                continue

            if in_block:
                # Section headings have a trailing colon.  Permission names do
                # not, even when Android omits their indentation.
                if stripped.endswith(":"):
                    break
                if re.fullmatch(r"[A-Za-z_][\w.]*", stripped):
                    perms.append(stripped)
                    continue
                # New, unknown dumpsys sections must not be mistaken for a
                # permission continuation.
                break

        logger.debug(f"ADBDataProvider: Parsed {len(perms)} permissions")
        return perms

    def _parse_install_source(self, raw: str) -> str:
        """
        Determine install source from installerPackageName field.

        Real format:
            installerPackageName=com.android.vending
        """
        installer = self._extract(raw, r"installerPackageName=([^\s\r\n]+)")
        if not installer or installer.lower() in {"null", "unknown"}:
            return "Unknown"

        installers = {
            "com.android.vending": "Google Play",
            "com.huawei.appmarket": "Huawei AppGallery",
            "com.sec.android.app.samsungapps": "Samsung Galaxy Store",
            "com.android.packageinstaller": "Package Installer",
        }
        return installers.get(installer.lower(), "Unknown")

    def _parse_developer_name(self, raw: str, package_name: str) -> Optional[str]:
        """
        Derive a developer name from the package name's second-level domain
        when no explicit label is available from dumpsys.

        e.g. com.phonepe.app -> PhonePe
             net.one97.paytm -> One97
        """
        parts = package_name.split(".")
        # Skip TLD (com/net/in/org) and use the next segment
        if len(parts) >= 2:
            return parts[1].capitalize()
        return None

    def _parse_debuggable(self, raw: str) -> bool:
        """
        Detect debuggable flag from the flags line.

        Real format:
            flags=[ HAS_CODE ALLOW_CLEAR_USER_DATA ]
        Debuggable apps include DEBUGGABLE in the flags list.
        """
        flags_match = re.search(r"flags=\[([^\]]*)\]", raw)
        if flags_match:
            return "DEBUGGABLE" in flags_match.group(1).upper()
        return False

    def _parse_test_only(self, raw: str) -> bool:
        """Detect TEST_ONLY flag from the privateFlags or flags line."""
        flags_match = re.search(r"privateFlags=\[([^\]]*)\]", raw)
        if flags_match:
            return "TEST_ONLY" in flags_match.group(1).upper()
        return False

    def _parse_exported_components(self, raw: str, component_type: str) -> List[str]:
        """
        Extract exported activity or service class names from the resolver tables.

        The Activity Resolver Table and Service Resolver Table list components
        that have intent filters (i.e. are exported). Format:
            <hex> com.example.app/.ui.SomeActivity filter <hex>

        Args:
            raw:            Full dumpsys output.
            component_type: "Activity" or "Service" — selects the right table header.

        Returns:
            Deduplicated list of fully-qualified component class names.
        """
        components: List[str] = []
        in_table = False
        header_pattern = re.compile(
            rf"^\s*{re.escape(component_type)}\s+Resolver\s+Table:\s*$",
            re.IGNORECASE,
        )
        resolver_header_pattern = re.compile(r"^\s*.+?\s+Resolver\s+Table:\s*$", re.IGNORECASE)
        component_pattern = re.compile(
            r"^\s*[0-9a-fA-F]+\s+([\w.]+/[\w.$/-]+)\s+filter\b",
            re.IGNORECASE,
        )

        for line in raw.splitlines():
            stripped = line.strip()

            if header_pattern.fullmatch(line):
                in_table = True
                continue

            # A following resolver table ends the current table.  Other
            # sections are ignored, so future dumpsys additions are harmless.
            if in_table and resolver_header_pattern.fullmatch(line):
                break

            if in_table:
                match = component_pattern.match(line)
                if match:
                    components.append(match.group(1))

        # Deduplicate while preserving order
        seen = set()
        result = []
        for c in components:
            if c not in seen:
                seen.add(c)
                result.append(c)

        return result

    def _parse_broadcast_receivers(self, raw: str) -> List[str]:
        """
        Extract broadcast receiver class names from the Receiver Resolver Table.

        Returns:
            Deduplicated list of fully-qualified receiver class names.
        """
        return self._parse_exported_components(raw, "Receiver")

    def _parse_content_providers(self, raw: str) -> List[str]:
        """Extract content-provider components when a provider resolver exists."""
        providers = self._parse_exported_components(raw, "Provider")
        return providers or self._parse_exported_components(raw, "Content Provider")

    def _parse_apk_path(self, raw_apk_path: Optional[str]) -> Optional[str]:
        """
        Extract the base APK path from `pm path` output.

        pm path may return multiple lines for split APKs:
            package:/data/app/.../base.apk
            package:/data/app/.../split_config.arm64_v8a.apk
        We return only the base APK (first line).
        """
        if not raw_apk_path:
            return None
        first_line = raw_apk_path.strip().splitlines()[0]
        return first_line.replace("package:", "").strip()

    def _safe_get_apk_path(self, package_name: str) -> Optional[str]:
        """Get APK path without raising — returns None on failure."""
        try:
            return self._adb.get_apk_path(package_name)
        except ADBUnavailableError as exc:
            logger.warning(f"ADBDataProvider: Could not get APK path — {exc}")
            return None

    # ------------------------------------------------------------------
    # Regex helpers
    # ------------------------------------------------------------------

    def _extract(self, text: str, pattern: str) -> Optional[str]:
        """Return first capture group of pattern or None."""
        match = re.search(pattern, text)
        return match.group(1).strip() if match else None

    def _extract_int(self, text: str, pattern: str) -> Optional[int]:
        """Return first capture group as int or None."""
        value = self._extract(text, pattern)
        if value is None:
            return None
        try:
            return int(value)
        except ValueError:
            return None
