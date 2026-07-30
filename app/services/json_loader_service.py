# FinGuard AI — JSON Loader Service
#
# Loads and validates JSON application data files from demo_data/.
# Zero business logic. Only handles file I/O and basic validation.

import json
import logging
from pathlib import Path
from typing import Dict, List

from app.config.config import get_settings

logger = logging.getLogger(__name__)


class AppDataNotFoundError(Exception):
    """Raised when no matching demo data file can be located."""


class JSONLoaderService:
    """
    Reads JSON demo application files from the demo_data directory.

    Provides lookup by filename or by package_name field.
    Raises descriptive exceptions on missing or malformed files.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._data_dir: Path = self._settings.get_demo_data_dir()
        logger.debug(f"JSONLoaderService initialised — data dir: {self._data_dir}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self, filename: str) -> Dict:
        """
        Load a JSON file by filename from the demo_data directory.

        Args:
            filename: Filename with or without .json extension.

        Returns:
            Parsed dictionary.

        Raises:
            AppDataNotFoundError: If the file does not exist.
            ValueError: If the file contains invalid JSON.
        """
        path = self._resolve_path(filename)

        if not path.exists():
            raise AppDataNotFoundError(
                f"Demo data file not found: {path}. "
                f"Available files: {self.list_available()}"
            )

        logger.debug(f"JSONLoaderService.load → {path}")

        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            logger.info(f"Loaded demo data: {path.name}")
            return data
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in {path}: {exc}") from exc

    def find_by_package_name(self, package_name: str) -> Dict:
        """
        Scan all JSON files and return the one matching package_name.

        Args:
            package_name: Android package identifier to search for.

        Returns:
            Parsed dictionary for the matching application.

        Raises:
            AppDataNotFoundError: If no file matches the package name.
        """
        logger.debug(f"JSONLoaderService.find_by_package_name({package_name})")

        for json_file in self._data_dir.glob("*.json"):
            try:
                with open(json_file, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if data.get("package_name") == package_name:
                    logger.info(f"Found package {package_name} in {json_file.name}")
                    return data
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning(f"Skipping malformed file {json_file.name}: {exc}")

        raise AppDataNotFoundError(
            f"No demo data found for package: {package_name}. "
            f"Available files: {self.list_available()}"
        )

    def list_available(self) -> List[str]:
        """
        Return a list of all available demo app filenames.

        Returns:
            Sorted list of .json filenames in demo_data directory.
        """
        if not self._data_dir.exists():
            logger.warning(f"Demo data directory does not exist: {self._data_dir}")
            return []
        return sorted(p.name for p in self._data_dir.glob("*.json"))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _resolve_path(self, filename: str) -> Path:
        """Ensure filename has .json extension and resolve full path."""
        if not filename.endswith(".json"):
            filename = f"{filename}.json"
        return self._data_dir / filename
