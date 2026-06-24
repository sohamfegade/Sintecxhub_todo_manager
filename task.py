"""
task.py - Task Model

Defines the Task data model with all required attributes,
serialization/deserialization, and display formatting.
"""

from __future__ import annotations

import json
from datetime import datetime, date
from typing import Any, Optional


class Task:
    """Represents a single to-do task with rich metadata.

    Attributes:
        id: Unique integer identifier.
        title: Short task title.
        description: Detailed task description.
        priority: One of 'High', 'Medium', or 'Low'.
        category: Freeform category label.
        due_date: Target completion date (YYYY-MM-DD).
        created_at: ISO-8601 timestamp of creation.
        completed: Whether the task is done.
        completed_at: ISO-8601 timestamp of completion, or None.
    """

    VALID_PRIORITIES: list[str] = ["High", "Medium", "Low"]

    def __init__(
        self,
        task_id: int,
        title: str,
        description: str = "",
        priority: str = "Medium",
        category: str = "General",
        due_date: Optional[str] = None,
        created_at: Optional[str] = None,
        completed: bool = False,
        completed_at: Optional[str] = None,
    ) -> None:
        self.id: int = task_id
        self.title: str = title
        self.description: str = description
        self.priority: str = priority if priority in self.VALID_PRIORITIES else "Medium"
        self.category: str = category
        self.due_date: Optional[str] = due_date
        self.created_at: str = created_at or datetime.now().isoformat()
        self.completed: bool = completed
        self.completed_at: Optional[str] = completed_at

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialize the task to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "category": self.category,
            "due_date": self.due_date,
            "created_at": self.created_at,
            "completed": self.completed,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Deserialize a task from a dictionary.

        Args:
            data: Dictionary with task fields.

        Returns:
            A new Task instance.

        Raises:
            KeyError: If required fields are missing.
            TypeError: If field types are wrong.
        """
        return cls(
            task_id=int(data["id"]),
            title=str(data["title"]),
            description=str(data.get("description", "")),
            priority=str(data.get("priority", "Medium")),
            category=str(data.get("category", "General")),
            due_date=data.get("due_date"),
            created_at=data.get("created_at"),
            completed=bool(data.get("completed", False)),
            completed_at=data.get("completed_at"),
        )

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------

    def mark_complete(self) -> None:
        """Mark this task as completed and record the timestamp."""
        self.completed = True
        self.completed_at = datetime.now().isoformat()

    def mark_pending(self) -> None:
        """Revert this task to pending status."""
        self.completed = False
        self.completed_at = None

    def is_overdue(self) -> bool:
        """Return True if the task is past its due date and still pending."""
        if self.completed or not self.due_date:
            return False
        try:
            return date.fromisoformat(self.due_date) < date.today()
        except ValueError:
            return False

    def is_due_today(self) -> bool:
        """Return True if the task is due today and still pending."""
        if self.completed or not self.due_date:
            return False
        try:
            return date.fromisoformat(self.due_date) == date.today()
        except ValueError:
            return False

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    @property
    def status_label(self) -> str:
        """Human-readable status string."""
        if self.completed:
            return "Completed"
        if self.is_overdue():
            return "Overdue"
        return "Pending"

    def __repr__(self) -> str:
        return (
            f"Task(id={self.id}, title={self.title!r}, "
            f"priority={self.priority}, status={self.status_label})"
        )

    def __str__(self) -> str:
        return f"[{self.id}] {self.title} ({self.priority}) - {self.status_label}"
