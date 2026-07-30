# FinGuard AI — Abstract DataProvider

from abc import ABC, abstractmethod

from app.models.app_metadata import AppMetadata
from app.services.adb_service import ADBUnavailableError
from app.services.json_loader_service import AppDataNotFoundError


class DataProvider(ABC):
    """
    Abstract interface that both ADBDataProvider and JSONDataProvider implement.

    RegistrationAgent depends only on this interface.
    Swapping the data source requires zero changes to agent or tool code.
    """

    @abstractmethod
    def get_app_data(self, package_name: str) -> AppMetadata:
        """
        Collect and return application metadata for the given package.

        Args:
            package_name: Android package identifier e.g. com.example.app

        Returns:
            Fully populated AppMetadata model.

        Raises:
            ADBUnavailableError: If ADB fails (ADBDataProvider only).
            AppDataNotFoundError: If no data file exists (JSONDataProvider only).
        """


__all__ = ["DataProvider", "ADBUnavailableError", "AppDataNotFoundError"]
