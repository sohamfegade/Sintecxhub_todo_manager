"""
task_manager.py - Business Logic Layer

Provides CRUD operations, search, filtering, sorting, and dashboard
statistics over a collection of Task objects. All I/O goes through
StorageManager so this layer stays testable and side-effect-free.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Callable, Optional

from task import Task
from storage import StorageManager

logger = logging.getLogger(__name__)


class TaskManager:
    """Orchestrates all task-related business logic.

    Attributes:
        tasks: The in-memory list of Task objects.
        storage: The StorageManager used for persistence.
    """

    def __init__(self, storage: Optional[StorageManager] = None) -> None:
        self.storage: StorageManager = storage or StorageManager()
        self.tasks: list[Task] = self.storage.load_tasks()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self) -> bool:
        """Persist the current task list to disk."""
        return self.storage.save_tasks(self.tasks)

    # ------------------------------------------------------------------
    # ID generation
    # ------------------------------------------------------------------

    def _next_id(self) -> int:
        """Return the next available unique task ID."""
        if not self.tasks:
            return 1
        return max(t.id for t in self.tasks) + 1

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def add_task(
        self,
        title: str,
        description: str = "",
        priority: str = "Medium",
        category: str = "General",
        due_date: Optional[str] = None,
    ) -> Task:
        """Create a new task, add it to the list, and persist.

        Returns:
            The newly created Task.
        """
        task = Task(
            task_id=self._next_id(),
            title=title,
            description=description,
            priority=priority,
            category=category,
            due_date=due_date,
        )
        self.tasks.append(task)
        self.save()
        logger.info("Task created: [%d] %s", task.id, task.title)
        return task

    def get_task_by_id(self, task_id: int) -> Optional[Task]:
        """Look up a task by its unique ID."""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def edit_task(
        self,
        task_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        due_date: Optional[str] = None,
    ) -> Optional[Task]:
        """Update fields of an existing task.

        Only non-None arguments overwrite the current value.

        Returns:
            The updated Task, or None if not found.
        """
        task: Optional[Task] = self.get_task_by_id(task_id)
        if task is None:
            return None

        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if priority is not None and priority in Task.VALID_PRIORITIES:
            task.priority = priority
        if category is not None:
            task.category = category
        if due_date is not None:
            task.due_date = due_date

        self.save()
        logger.info("Task updated: [%d] %s", task.id, task.title)
        return task

    def delete_task(self, task_id: int) -> bool:
        """Remove a task by ID.

        Returns:
            True if the task was found and deleted.
        """
        task: Optional[Task] = self.get_task_by_id(task_id)
        if task is None:
            return False
        self.tasks.remove(task)
        self.save()
        logger.info("Task deleted: [%d] %s", task.id, task.title)
        return True

    def mark_complete(self, task_id: int) -> Optional[Task]:
        """Mark a task as completed."""
        task: Optional[Task] = self.get_task_by_id(task_id)
        if task is None:
            return None
        task.mark_complete()
        self.save()
        logger.info("Task completed: [%d] %s", task.id, task.title)
        return task

    def mark_pending(self, task_id: int) -> Optional[Task]:
        """Revert a task to pending status."""
        task: Optional[Task] = self.get_task_by_id(task_id)
        if task is None:
            return None
        task.mark_pending()
        self.save()
        logger.info("Task reverted to pending: [%d] %s", task.id, task.title)
        return task

    def bulk_delete_completed(self) -> int:
        """Delete all completed tasks.

        Returns:
            The number of tasks removed.
        """
        original_count: int = len(self.tasks)
        self.tasks = [t for t in self.tasks if not t.completed]
        removed: int = original_count - len(self.tasks)
        if removed > 0:
            self.save()
            logger.info("Bulk deleted %d completed task(s).", removed)
        return removed

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search_by_title(self, query: str) -> list[Task]:
        """Return tasks whose title contains the query (case-insensitive)."""
        q: str = query.lower()
        return [t for t in self.tasks if q in t.title.lower()]

    def search_by_keyword(self, keyword: str) -> list[Task]:
        """Search title and description for a keyword (case-insensitive)."""
        kw: str = keyword.lower()
        return [
            t for t in self.tasks
            if kw in t.title.lower() or kw in t.description.lower()
        ]

    # ------------------------------------------------------------------
    # Filters
    # ------------------------------------------------------------------

    def filter_by_priority(self, priority: str) -> list[Task]:
        """Return tasks matching the given priority level."""
        return [t for t in self.tasks if t.priority == priority]

    def filter_by_category(self, category: str) -> list[Task]:
        """Return tasks matching the given category (case-insensitive)."""
        cat: str = category.lower()
        return [t for t in self.tasks if t.category.lower() == cat]

    def filter_by_due_date(self, target_date: str) -> list[Task]:
        """Return tasks due on a specific date (YYYY-MM-DD)."""
        return [t for t in self.tasks if t.due_date == target_date]

    def filter_completed(self) -> list[Task]:
        """Return only completed tasks."""
        return [t for t in self.tasks if t.completed]

    def filter_pending(self) -> list[Task]:
        """Return only pending (incomplete) tasks."""
        return [t for t in self.tasks if not t.completed]

    def filter_overdue(self) -> list[Task]:
        """Return only overdue tasks."""
        return [t for t in self.tasks if t.is_overdue()]

    def filter_due_today(self) -> list[Task]:
        """Return tasks due today that are still pending."""
        return [t for t in self.tasks if t.is_due_today()]

    # ------------------------------------------------------------------
    # Sorting
    # ------------------------------------------------------------------

    def sorted_by_due_date(self, ascending: bool = True) -> list[Task]:
        """Sort tasks by due date (tasks without a date go last)."""
        return sorted(
            self.tasks,
            key=lambda t: t.due_date or "9999-12-31",
            reverse=not ascending,
        )

    def sorted_by_priority(self) -> list[Task]:
        """Sort tasks by priority: High → Medium → Low."""
        order: dict[str, int] = {"High": 0, "Medium": 1, "Low": 2}
        return sorted(self.tasks, key=lambda t: order.get(t.priority, 3))

    def sorted_by_creation_date(self, ascending: bool = True) -> list[Task]:
        """Sort tasks by creation timestamp."""
        return sorted(
            self.tasks,
            key=lambda t: t.created_at,
            reverse=not ascending,
        )

    def sorted_by_completion_status(self) -> list[Task]:
        """Sort tasks: pending first, then completed."""
        return sorted(self.tasks, key=lambda t: t.completed)

    # ------------------------------------------------------------------
    # Dashboard statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> dict[str, object]:
        """Compute summary statistics for the dashboard.

        Returns:
            A dictionary with counts and derived metrics.
        """
        total: int = len(self.tasks)
        completed: int = sum(1 for t in self.tasks if t.completed)
        pending: int = total - completed
        overdue: int = sum(1 for t in self.tasks if t.is_overdue())
        due_today: int = sum(1 for t in self.tasks if t.is_due_today())
        high_priority_pending: int = sum(
            1 for t in self.tasks if t.priority == "High" and not t.completed
        )
        completion_pct: float = (completed / total * 100) if total > 0 else 0.0

        return {
            "total": total,
            "completed": completed,
            "pending": pending,
            "completion_pct": round(completion_pct, 1),
            "high_priority_pending": high_priority_pending,
            "due_today": due_today,
            "overdue": overdue,
        }

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def get_categories(self) -> list[str]:
        """Return a sorted list of unique categories currently in use."""
        return sorted({t.category for t in self.tasks})
