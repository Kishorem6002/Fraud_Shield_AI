# FinGuard AI — Provider Factory
#
# Automatically selects ADBDataProvider or JSONDataProvider.
# RegistrationAgent calls get_provider() and never imports either directly.

import logging

from app.providers.data_provider import DataProvider
from app.providers.adb_provider import ADBDataProvider
from app.providers.json_provider import JSONDataProvider
from app.services.adb_service import ADBService, ADBUnavailableError
from app.services.json_loader_service import JSONLoaderService

logger = logging.getLogger(__name__)


def get_provider() -> DataProvider:
    """
    Resolve the appropriate DataProvider automatically.

    Attempts ADB first. Falls back to JSONDataProvider silently
    if ADB is unavailable or no device is connected.

    Returns:
        DataProvider instance ready for use.
    """
    adb_service = ADBService()

    try:
        if adb_service.check_adb_available() and adb_service.check_device_connected():
            logger.info("Provider factory: ADB device detected → using ADBDataProvider")
            return ADBDataProvider(adb_service=adb_service)
    except ADBUnavailableError as exc:
        logger.warning(f"Provider factory: ADB check failed ({exc}) → falling back to JSON")

    logger.info("Provider factory: No ADB device → using JSONDataProvider")
    return JSONDataProvider(loader=JSONLoaderService())


__all__ = ["DataProvider", "ADBDataProvider", "JSONDataProvider", "get_provider"]
