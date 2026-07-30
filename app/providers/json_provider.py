# FinGuard AI — JSON Data Provider
#
# Implements DataProvider using pre-built JSON files from demo_data/.

import logging
import time

from app.models.app_metadata import AppMetadata
from app.providers.data_provider import DataProvider
from app.services.json_loader_service import AppDataNotFoundError, JSONLoaderService

logger = logging.getLogger(__name__)


class JSONDataProvider(DataProvider):
    """
    Loads application metadata from JSON demo files.

    Used automatically when ADB is unavailable and directly in all tests.
    Returns data in exactly the same format as ADBDataProvider.
    """

    def __init__(self, loader: JSONLoaderService) -> None:
        self._loader = loader
        logger.debug("JSONDataProvider initialised")

    # ------------------------------------------------------------------
    # DataProvider interface
    # ------------------------------------------------------------------

    def get_app_data(self, package_name: str) -> AppMetadata:
        """
        Load AppMetadata from a JSON demo file matching the package name.

        Args:
            package_name: Android package identifier.

        Returns:
            Populated AppMetadata model.

        Raises:
            AppDataNotFoundError: If no matching JSON file exists.
        """
        logger.info(f"JSONDataProvider: Loading data for {package_name}")
        start = time.time()

        raw = self._loader.find_by_package_name(package_name)
        metadata = AppMetadata(**raw)

        elapsed = time.time() - start
        logger.info(f"JSONDataProvider: Loaded metadata in {elapsed:.3f}s")
        return metadata
