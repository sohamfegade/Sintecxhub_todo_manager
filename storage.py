"""
storage.py - Persistent Storage Manager

Handles all file I/O: loading tasks from JSON, saving tasks to JSON,
automatic backup before writes, and graceful handling of corrupt files.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
from datetime import datetime
from typing import Any

from task import Task

logger = logging.getLogger(__name__)

# Default paths (relative to project root)
DEFAULT_DATA_FILE: str = "tasks.json"
DEFAULT_BACKUP_DIR: str = "backups"


class StorageManager:
    """Manages JSON-based task persistence with automatic backups.

    Attributes:
        data_file: Path to the primary JSON data file.
        backup_dir: Directory where backup copies are stored.
    """

    def __init__(
        self,
        data_file: str = DEFAULT_DATA_FILE,
        backup_dir: str = DEFAULT_BACKUP_DIR,
    ) -> None:
        self.data_file: str = data_file
        self.backup_dir: str = backup_dir

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load_tasks(self) -> list[Task]:
        """Load tasks from the JSON file.

        Returns:
            A list of Task objects. Returns an empty list if the file
            does not exist or contains invalid JSON.
        """
        if not os.path.exists(self.data_file):
            logger.info("Data file '%s' not found — starting fresh.", self.data_file)
            return []

        try:
            with open(self.data_file, "r", encoding="utf-8") as fh:
                raw: Any = json.load(fh)
        except json.JSONDecodeError as exc:
            logger.error("Corrupt JSON in '%s': %s", self.data_file, exc)
            self._quarantine_corrupt_file()
            return []
        except OSError as exc:
            logger.error("Cannot read '%s': %s", self.data_file, exc)
            return []

        if not isinstance(raw, list):
            logger.warning("Expected a JSON array in '%s'; got %s.", self.data_file, type(raw).__name__)
            return []

        tasks: list[Task] = []
        for idx, entry in enumerate(raw):
            try:
                tasks.append(Task.from_dict(entry))
            except (KeyError, TypeError, ValueError) as exc:
                logger.warning("Skipping malformed task at index %d: %s", idx, exc)
        return tasks

    def save_tasks(self, tasks: list[Task]) -> bool:
        """Persist tasks to the JSON file with an automatic backup.

        Args:
            tasks: List of Task objects to save.

        Returns:
            True on success, False on failure.
        """
        # Backup the current file before overwriting
        self._create_backup()

        serialized: list[dict[str, Any]] = [t.to_dict() for t in tasks]

        # Write to a temp file first, then atomically replace to prevent corruption
        tmp_file: str = self.data_file + ".tmp"
        try:
            with open(tmp_file, "w", encoding="utf-8") as fh:
                json.dump(serialized, fh, indent=4, ensure_ascii=False)
            # Atomic-ish replace (works on Windows too via shutil)
            shutil.move(tmp_file, self.data_file)
            logger.info("Saved %d task(s) to '%s'.", len(tasks), self.data_file)
            return True
        except OSError as exc:
            logger.error("Failed to save tasks: %s", exc)
            # Clean up orphaned temp file
            if os.path.exists(tmp_file):
                try:
                    os.remove(tmp_file)
                except OSError:
                    pass
            return False

    # ------------------------------------------------------------------
    # Backup helpers
    # ------------------------------------------------------------------

    def _create_backup(self) -> None:
        """Copy the current data file into the backup directory."""
        if not os.path.exists(self.data_file):
            return

        os.makedirs(self.backup_dir, exist_ok=True)
        timestamp: str = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path: str = os.path.join(self.backup_dir, f"tasks_backup_{timestamp}.json")

        try:
            shutil.copy2(self.data_file, backup_path)
            logger.info("Backup created: '%s'.", backup_path)
        except OSError as exc:
            logger.warning("Backup failed: %s", exc)

        # Also maintain a "latest" backup for quick recovery
        latest_path: str = os.path.join(self.backup_dir, "tasks_backup.json")
        try:
            shutil.copy2(self.data_file, latest_path)
        except OSError:
            pass

    def _quarantine_corrupt_file(self) -> None:
        """Rename a corrupt data file so the app can start fresh."""
        corrupt_name: str = self.data_file + ".corrupt"
        try:
            shutil.move(self.data_file, corrupt_name)
            logger.info("Corrupt file moved to '%s'.", corrupt_name)
        except OSError as exc:
            logger.warning("Could not quarantine corrupt file: %s", exc)
