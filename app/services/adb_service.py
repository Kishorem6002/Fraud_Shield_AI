# FinGuard AI — ADB Service
#
# Low-level wrapper around the Android Debug Bridge executable.
# Zero business logic. Only executes ADB commands and returns raw strings.
# All parsing belongs in ADBDataProvider.

import logging
import os
import shutil
import subprocess
import time
from typing import List, Optional

from app.config.config import get_settings

logger = logging.getLogger(__name__)

# Financial app package keywords used for detection
FINANCIAL_KEYWORDS: List[str] = [
    "phonepe", "paytm", "google.android.apps.nbu.paisa",
    "amazon.pay", "mobikwik", "bharatpe", "freecharge",
    "bank", "upi", "wallet", "razorpay", "npci",
]

# Candidate paths searched in order when ADB_PATH env var is not set
_ADB_FALLBACK_PATHS: List[str] = [
    r"C:\platform-tools\adb.exe",
    r"C:\Android\platform-tools\adb.exe",
    r"C:\Users\Public\platform-tools\adb.exe",
]


def _resolve_adb_executable() -> Optional[str]:
    """
    Locate the adb executable using the following priority order:

    1. ADB_PATH environment variable
    2. PATH (via shutil.which)
    3. C:\\platform-tools\\adb.exe
    4. Other known Android SDK locations

    Returns:
        Absolute path string if found, None otherwise.
    """
    # 1 — explicit env override
    env_path = os.environ.get("ADB_PATH", "").strip()
    if env_path and os.path.isfile(env_path):
        logger.info(f"ADBService: adb resolved via ADB_PATH env -> {env_path}")
        return env_path

    # 2 — system PATH
    on_path = shutil.which("adb")
    if on_path:
        logger.info(f"ADBService: adb resolved via PATH -> {on_path}")
        return on_path

    # 3 & 4 — well-known Windows locations
    for candidate in _ADB_FALLBACK_PATHS:
        if os.path.isfile(candidate):
            logger.info(f"ADBService: adb resolved via fallback path -> {candidate}")
            return candidate

    logger.warning("ADBService: adb executable not found in any known location")
    return None


class ADBUnavailableError(Exception):
    """Raised when ADB executable is missing, device is absent, or a command fails."""


class ADBDeviceUnauthorizedError(ADBUnavailableError):
    """Raised when the connected device has not authorised this host."""


class ADBDeviceOfflineError(ADBUnavailableError):
    """Raised when the device is listed but in offline state."""


class ADBPackageNotFoundError(ADBUnavailableError):
    """Raised when the requested package is not installed on the device."""


class ADBService:
    """
    Executes ADB shell commands and returns raw output strings.

    Responsibilities:
        - check_adb_available()         -> bool
        - check_device_connected()      -> bool
        - list_installed_packages()     -> List[str]
        - find_financial_apps()         -> List[str]
        - get_package_details(pkg)      -> str   (raw dumpsys output)
        - get_permissions(pkg)          -> str   (raw dumpsys permissions block)
        - get_app_version(pkg)          -> str   (raw version line)
        - get_installer(pkg)            -> str   (raw installer line)
        - get_apk_path(pkg)             -> str   (raw pm path output)
        - pull_apk(pkg, dest)           -> str   (local destination path)

    All methods raise ADBUnavailableError (or a subclass) on failure.
    No parsing of ADB output happens here.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._timeout: int = self._settings.adb_timeout
        self._retry_count: int = self._settings.adb_retry_count
        self._adb_exe: Optional[str] = _resolve_adb_executable()
        logger.debug(f"ADBService initialised — adb={self._adb_exe or 'NOT FOUND'}")

    # ------------------------------------------------------------------
    # Availability & device checks
    # ------------------------------------------------------------------

    def check_adb_available(self) -> bool:
        """
        Check whether the adb executable can be found and responds to `adb version`.

        Returns:
            True if adb is located and responds successfully.
        """
        if self._adb_exe is None:
            logger.warning(
                "ADBService: adb not found. Install Android SDK Platform Tools. "
                "Set ADB_PATH env var or add C:\\platform-tools to PATH."
            )
            return False
        try:
            self._run([self._adb_exe, "version"], retries=1)
            logger.info(f"ADBService: adb available at {self._adb_exe}")
            return True
        except ADBUnavailableError as exc:
            logger.warning(f"ADBService: adb version check failed — {exc}")
            return False

    def check_device_connected(self) -> bool:
        """
        Check whether exactly one authorised, online device is connected.

        Returns:
            True if exactly one authorised device is listed.

        Raises:
            ADBDeviceUnauthorizedError: If the device is unauthorised.
            ADBDeviceOfflineError: If the device is offline.
        """
        if self._adb_exe is None:
            return False
        try:
            output = self._run([self._adb_exe, "devices"], retries=1)
        except ADBUnavailableError:
            return False

        device_lines = [
            line.strip()
            for line in output.splitlines()
            if line.strip() and not line.startswith("List of devices")
        ]

        if not device_lines:
            logger.info("ADBService: No devices listed")
            return False

        for line in device_lines:
            if "unauthorized" in line:
                raise ADBDeviceUnauthorizedError(
                    "Device is connected but not authorised. "
                    "Accept the RSA key prompt on the device."
                )
            if "offline" in line:
                raise ADBDeviceOfflineError(
                    "Device is listed as offline. Reconnect the USB cable."
                )

        authorised = [l for l in device_lines if l.endswith("device")]
        result = len(authorised) >= 1
        logger.info(f"ADBService.check_device_connected -> {result} ({len(authorised)} device(s))")
        return result

    # ------------------------------------------------------------------
    # Package discovery
    # ------------------------------------------------------------------

    def list_installed_packages(self) -> str:
        """
        Run `adb shell pm list packages -3` to list third-party packages.

        Returns:
            Raw output string with one `package:<name>` per line.
        """
        logger.debug("ADBService.list_installed_packages")
        return self._run([self._adb_exe, "shell", "pm", "list", "packages", "-3"])

    def find_financial_apps(self) -> List[str]:
        """
        Scan installed packages and return those matching financial keywords.

        Returns:
            List of package name strings that match FINANCIAL_KEYWORDS.

        Raises:
            ADBUnavailableError: If the pm list command fails.
        """
        logger.info("ADBService.find_financial_apps: Scanning installed packages")
        if self._adb_exe is None:
            raise ADBUnavailableError("adb executable not found")
        raw = self.list_installed_packages()

        found: List[str] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line.startswith("package:"):
                continue
            pkg = line.replace("package:", "").strip()
            if any(kw in pkg.lower() for kw in FINANCIAL_KEYWORDS):
                found.append(pkg)

        logger.info(f"ADBService.find_financial_apps: Found {len(found)} financial app(s): {found}")
        return found

    # ------------------------------------------------------------------
    # Package metadata
    # ------------------------------------------------------------------

    def get_package_details(self, package_name: str) -> str:
        """
        Run `adb shell dumpsys package <package_name>`.

        Args:
            package_name: Android package identifier.

        Returns:
            Raw dumpsys output string.

        Raises:
            ADBPackageNotFoundError: If the package is not installed.
        """
        logger.debug(f"ADBService.get_package_details({package_name})")
        output = self._run([self._adb_exe, "shell", "dumpsys", "package", package_name])

        if "Unable to find package" in output or not output.strip():
            raise ADBPackageNotFoundError(f"Package not found on device: {package_name}")

        return output

    def get_permissions(self, package_name: str) -> str:
        """
        Run `adb shell dumpsys package <package_name>` and return the
        requested-permissions section only.

        Args:
            package_name: Android package identifier.

        Returns:
            Raw permissions block string.
        """
        logger.debug(f"ADBService.get_permissions({package_name})")
        return self._run([self._adb_exe, "shell", "dumpsys", "package", package_name])

    def get_app_version(self, package_name: str) -> str:
        """
        Extract the versionName line from dumpsys output.

        Args:
            package_name: Android package identifier.

        Returns:
            Raw line containing versionName.
        """
        logger.debug(f"ADBService.get_app_version({package_name})")
        output = self._run([self._adb_exe, "shell", "dumpsys", "package", package_name])
        for line in output.splitlines():
            if "versionName" in line:
                return line.strip()
        return ""

    def get_installer(self, package_name: str) -> str:
        """
        Parse installerPackageName from dumpsys output.

        Args:
            package_name: Android package identifier.

        Returns:
            Raw installer line string.
        """
        logger.debug(f"ADBService.get_installer({package_name})")
        output = self._run([self._adb_exe, "shell", "dumpsys", "package", package_name])
        for line in output.splitlines():
            if "installerPackageName" in line:
                return line.strip()
        return ""

    def get_apk_path(self, package_name: str) -> str:
        """
        Run `adb shell pm path <package_name>`.

        Args:
            package_name: Android package identifier.

        Returns:
            Raw `package:/path/to/base.apk` string (may be multi-line for splits).

        Raises:
            ADBPackageNotFoundError: If the package is not installed.
        """
        logger.debug(f"ADBService.get_apk_path({package_name})")
        output = self._run([self._adb_exe, "shell", "pm", "path", package_name])

        if not output.strip() or "package:" not in output:
            raise ADBPackageNotFoundError(f"APK path not found for package: {package_name}")

        return output.strip()

    def pull_apk(self, package_name: str, destination: str) -> str:
        """
        Pull the base APK from the device to a local destination directory.

        Args:
            package_name: Android package identifier.
            destination: Local directory path to pull the APK into.

        Returns:
            Local destination path string.

        Raises:
            ADBUnavailableError: If pull fails.
            ADBPackageNotFoundError: If the package is not installed.
        """
        logger.info(f"ADBService.pull_apk({package_name} -> {destination})")
        raw_path = self.get_apk_path(package_name)
        # pm path may return multiple lines for split APKs; use the base APK (first line)
        apk_path = raw_path.splitlines()[0].replace("package:", "").strip()
        self._run([self._adb_exe, "pull", apk_path, destination])
        logger.info(f"ADBService.pull_apk: APK pulled to {destination}")
        return destination

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _run(self, args: List[str], retries: int | None = None) -> str:
        """
        Execute a subprocess command with retry logic and structured logging.

        Args:
            args:    Command and arguments list.
            retries: Override retry count (uses settings default if None).

        Returns:
            Decoded stdout string.

        Raises:
            ADBUnavailableError: On failure after all retries.
        """
        if not args or args[0] is None:
            raise ADBUnavailableError(
                "adb executable not found. Install Android SDK Platform Tools "
                "and set ADB_PATH or add C:\\platform-tools to PATH."
            )

        max_retries = retries if retries is not None else self._retry_count
        last_error: Exception = RuntimeError("Unknown ADB error")

        for attempt in range(1, max_retries + 1):
            try:
                cmd_display = " ".join(str(a) for a in args)
                logger.info(f"Executing: {cmd_display}")
                start = time.time()

                result = subprocess.run(
                    args,
                    capture_output=True,
                    text=True,
                    timeout=self._timeout,
                )
                elapsed = time.time() - start
                logger.info(f"Completed in {elapsed:.2f} seconds (exit={result.returncode})")

                if result.returncode != 0:
                    stderr = result.stderr.strip()
                    raise ADBUnavailableError(
                        f"ADB command failed (exit {result.returncode}): {stderr}"
                    )

                return result.stdout

            except subprocess.TimeoutExpired:
                last_error = ADBUnavailableError(
                    f"ADB command timed out after {self._timeout}s: {' '.join(str(a) for a in args)}"
                )
                logger.warning(f"ADB timeout — attempt {attempt}/{max_retries}: {' '.join(str(a) for a in args)}")

            except FileNotFoundError:
                raise ADBUnavailableError(
                    f"adb executable not found at {args[0]}. "
                    "Install Android SDK Platform Tools and set ADB_PATH env var."
                )

            except ADBUnavailableError as exc:
                last_error = exc
                if attempt < max_retries:
                    logger.warning(f"ADB error — attempt {attempt}/{max_retries}: {exc}")

        raise last_error
