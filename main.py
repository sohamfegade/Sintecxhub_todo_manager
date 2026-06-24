"""
main.py - CLI Entry Point

Menu-driven command-line interface for the Smart To-Do List Manager.
All user interaction happens here; business logic is delegated to
TaskManager and formatting to utils.
"""

from __future__ import annotations

import logging
import os
import sys
import time
from typing import Optional

from colorama import Fore, Style, init as colorama_init
from tqdm import tqdm

from task import Task
from task_manager import TaskManager
from storage import StorageManager
from utils import (
    clear_screen,
    format_date,
    format_datetime,
    pause,
    print_divider,
    print_error,
    print_header,
    print_info,
    print_success,
    print_warning,
    validate_date,
    validate_menu_choice,
    validate_non_empty,
    validate_priority,
    validate_task_id,
)


# ======================================================================
# Logging configuration
# ======================================================================

def _setup_logging() -> None:
    """Configure file + console logging."""
    log_dir: str = "logs"
    os.makedirs(log_dir, exist_ok=True)

    file_handler = logging.FileHandler(
        os.path.join(log_dir, "app.log"), encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(
        logging.Formatter("%(levelname)s: %(message)s"),
    )

    logging.basicConfig(level=logging.DEBUG, handlers=[file_handler, console_handler])


# ======================================================================
# Display helpers (CLI-specific)
# ======================================================================

def _loading_animation(description: str = "Loading", total: int = 30) -> None:
    """Show a quick tqdm progress bar for visual polish."""
    for _ in tqdm(range(total), desc=f"  {description}", ncols=60,
                  bar_format="  {desc}: {bar} {percentage:0.0f}%",
                  colour="cyan"):
        time.sleep(0.01)


def _display_task_row(task: Task) -> None:
    """Print a single task as a formatted card."""
    # Pick colour based on status
    if task.completed:
        colour = Fore.GREEN
        status_icon = "✔"
    elif task.is_overdue():
        colour = Fore.RED
        status_icon = "⚠"
    else:
        colour = Fore.YELLOW
        status_icon = "○"

    priority_colours: dict[str, str] = {
        "High": Fore.RED,
        "Medium": Fore.YELLOW,
        "Low": Fore.GREEN,
    }
    pri_col: str = priority_colours.get(task.priority, "")

    print(f"  {colour}{status_icon}{Style.RESET_ALL}  "
          f"{Fore.WHITE}{Style.BRIGHT}[{task.id}]{Style.RESET_ALL}  "
          f"{task.title}")
    print(f"       Priority: {pri_col}{task.priority}{Style.RESET_ALL}  │  "
          f"Category: {Fore.CYAN}{task.category}{Style.RESET_ALL}  │  "
          f"Due: {format_date(task.due_date)}")
    if task.description:
        print(f"       {Fore.WHITE}{task.description}{Style.RESET_ALL}")
    if task.completed and task.completed_at:
        print(f"       {Fore.GREEN}Completed: {format_datetime(task.completed_at)}{Style.RESET_ALL}")
    print_divider("─", 64)


def _display_task_table(tasks: list[Task], heading: str = "Tasks") -> None:
    """Display a list of tasks with a heading."""
    print_header(heading)
    if not tasks:
        print_info("  No tasks to display.\n")
        return
    print()
    for task in tasks:
        _display_task_row(task)
    print_info(f"  Showing {len(tasks)} task(s).\n")


# ======================================================================
# Menu printers
# ======================================================================

def _print_main_menu() -> None:
    """Display the main menu."""
    print_header("Smart To-Do List Manager")
    options: list[str] = [
        "Add Task",
        "View All Tasks",
        "Edit Task",
        "Delete Task",
        "Mark Task Complete",
        "Mark Task Pending",
        "Bulk Delete Completed",
        "Search & Filter",
        "Sort Tasks",
        "Dashboard",
        "Exit",
    ]
    for idx, label in enumerate(options, start=1):
        num_colour = Fore.CYAN if idx < len(options) else Fore.RED
        print(f"  {num_colour}{idx:>2}.{Style.RESET_ALL} {label}")
    print()


def _print_search_menu() -> None:
    """Display the search & filter sub-menu."""
    print_header("Search & Filter")
    options: list[str] = [
        "Search by Title",
        "Search by Keyword",
        "Filter by Priority",
        "Filter by Category",
        "Filter by Due Date",
        "Show Completed Tasks",
        "Show Pending Tasks",
        "Show Overdue Tasks",
        "Back to Main Menu",
    ]
    for idx, label in enumerate(options, start=1):
        print(f"  {Fore.CYAN}{idx:>2}.{Style.RESET_ALL} {label}")
    print()


def _print_sort_menu() -> None:
    """Display the sort sub-menu."""
    print_header("Sort Tasks")
    options: list[str] = [
        "Sort by Due Date",
        "Sort by Priority",
        "Sort by Creation Date",
        "Sort by Completion Status",
        "Back to Main Menu",
    ]
    for idx, label in enumerate(options, start=1):
        print(f"  {Fore.CYAN}{idx:>2}.{Style.RESET_ALL} {label}")
    print()


# ======================================================================
# Action handlers
# ======================================================================

def _handle_add_task(manager: TaskManager) -> None:
    """Prompt the user for task details and create the task."""
    print_header("Add New Task")

    title: Optional[str] = None
    while title is None:
        title = validate_non_empty(input("  Title: "), "Title")

    description: str = input("  Description (optional): ").strip()

    priority: Optional[str] = None
    while priority is None:
        raw: str = input("  Priority (High/Medium/Low) [Medium]: ").strip()
        priority = validate_priority(raw) if raw else "Medium"

    category: str = input("  Category [General]: ").strip() or "General"

    due_date: Optional[str] = None
    while True:
        raw_date: str = input("  Due Date (YYYY-MM-DD, blank to skip): ").strip()
        if not raw_date:
            break
        due_date = validate_date(raw_date)
        if due_date is not None:
            break

    _loading_animation("Creating task")
    task: Task = manager.add_task(
        title=title,
        description=description,
        priority=priority,
        category=category,
        due_date=due_date,
    )
    print_success(f"\n  ✔ Task [{task.id}] '{task.title}' created successfully!")


def _handle_view_tasks(manager: TaskManager) -> None:
    """Display all tasks."""
    _display_task_table(manager.tasks, "All Tasks")


def _handle_edit_task(manager: TaskManager) -> None:
    """Edit an existing task's fields."""
    print_header("Edit Task")
    if not manager.tasks:
        print_info("  No tasks to edit.")
        return

    raw_id: str = input("  Enter Task ID to edit: ")
    task_id: Optional[int] = validate_task_id(raw_id)
    if task_id is None:
        return

    task: Optional[Task] = manager.get_task_by_id(task_id)
    if task is None:
        print_error(f"  ✗ Task [{task_id}] not found.")
        return

    print_info(f"  Editing task [{task.id}] '{task.title}'")
    print_info("  (Leave blank to keep current value)\n")

    new_title: str = input(f"  Title [{task.title}]: ").strip() or task.title
    new_desc: str = input(f"  Description [{task.description}]: ").strip()
    new_desc = new_desc if new_desc else task.description

    new_priority: Optional[str] = None
    raw_pri: str = input(f"  Priority [{task.priority}]: ").strip()
    if raw_pri:
        new_priority = validate_priority(raw_pri)
        if new_priority is None:
            new_priority = task.priority
    else:
        new_priority = task.priority

    new_category: str = input(f"  Category [{task.category}]: ").strip() or task.category

    new_due: Optional[str] = task.due_date
    raw_due: str = input(f"  Due Date [{task.due_date or 'None'}]: ").strip()
    if raw_due:
        validated: Optional[str] = validate_date(raw_due)
        if validated is not None:
            new_due = validated

    _loading_animation("Updating task")
    manager.edit_task(
        task_id=task_id,
        title=new_title,
        description=new_desc,
        priority=new_priority,
        category=new_category,
        due_date=new_due,
    )
    print_success(f"\n  ✔ Task [{task_id}] updated successfully!")


def _handle_delete_task(manager: TaskManager) -> None:
    """Delete a task by ID with confirmation."""
    print_header("Delete Task")
    if not manager.tasks:
        print_info("  No tasks to delete.")
        return

    raw_id: str = input("  Enter Task ID to delete: ")
    task_id: Optional[int] = validate_task_id(raw_id)
    if task_id is None:
        return

    task: Optional[Task] = manager.get_task_by_id(task_id)
    if task is None:
        print_error(f"  ✗ Task [{task_id}] not found.")
        return

    confirm: str = input(
        f"  Are you sure you want to delete [{task.id}] '{task.title}'? (y/N): "
    ).strip().lower()

    if confirm in ("y", "yes"):
        _loading_animation("Deleting task")
        manager.delete_task(task_id)
        print_success(f"\n  ✔ Task [{task_id}] deleted.")
    else:
        print_info("  Deletion cancelled.")


def _handle_mark_complete(manager: TaskManager) -> None:
    """Mark a task as completed."""
    print_header("Mark Task Complete")
    pending: list[Task] = manager.filter_pending()
    if not pending:
        print_info("  No pending tasks.")
        return
    _display_task_table(pending, "Pending Tasks")

    raw_id: str = input("  Enter Task ID to complete: ")
    task_id: Optional[int] = validate_task_id(raw_id)
    if task_id is None:
        return

    result: Optional[Task] = manager.mark_complete(task_id)
    if result:
        print_success(f"\n  ✔ Task [{task_id}] marked as completed!")
    else:
        print_error(f"  ✗ Task [{task_id}] not found.")


def _handle_mark_pending(manager: TaskManager) -> None:
    """Revert a task to pending status."""
    print_header("Mark Task Pending")
    completed: list[Task] = manager.filter_completed()
    if not completed:
        print_info("  No completed tasks.")
        return
    _display_task_table(completed, "Completed Tasks")

    raw_id: str = input("  Enter Task ID to revert: ")
    task_id: Optional[int] = validate_task_id(raw_id)
    if task_id is None:
        return

    result: Optional[Task] = manager.mark_pending(task_id)
    if result:
        print_success(f"\n  ✔ Task [{task_id}] reverted to pending.")
    else:
        print_error(f"  ✗ Task [{task_id}] not found.")


def _handle_bulk_delete(manager: TaskManager) -> None:
    """Bulk-delete all completed tasks."""
    print_header("Bulk Delete Completed Tasks")
    completed_count: int = len(manager.filter_completed())
    if completed_count == 0:
        print_info("  No completed tasks to delete.")
        return

    print_warning(f"  {completed_count} completed task(s) will be removed.")
    confirm: str = input("  Proceed? (y/N): ").strip().lower()
    if confirm in ("y", "yes"):
        _loading_animation("Deleting completed tasks")
        removed: int = manager.bulk_delete_completed()
        print_success(f"\n  ✔ {removed} completed task(s) deleted.")
    else:
        print_info("  Operation cancelled.")


# ======================================================================
# Search & Filter sub-menu
# ======================================================================

def _handle_search_filter(manager: TaskManager) -> None:
    """Search & filter sub-menu loop."""
    while True:
        _print_search_menu()
        choice: Optional[int] = validate_menu_choice(input("  Select option: "), range(1, 10))
        if choice is None:
            continue

        if choice == 1:  # Search by title
            query: str = input("  Search title: ").strip()
            _display_task_table(manager.search_by_title(query), f"Title matches: '{query}'")
        elif choice == 2:  # Search by keyword
            kw: str = input("  Search keyword: ").strip()
            _display_task_table(manager.search_by_keyword(kw), f"Keyword matches: '{kw}'")
        elif choice == 3:  # Filter by priority
            pri: Optional[str] = validate_priority(input("  Priority (High/Medium/Low): "))
            if pri:
                _display_task_table(manager.filter_by_priority(pri), f"Priority: {pri}")
        elif choice == 4:  # Filter by category
            cats: list[str] = manager.get_categories()
            if cats:
                print_info(f"  Available categories: {', '.join(cats)}")
            cat: str = input("  Category: ").strip()
            _display_task_table(manager.filter_by_category(cat), f"Category: {cat}")
        elif choice == 5:  # Filter by due date
            raw_date: str = input("  Due date (YYYY-MM-DD): ").strip()
            valid_date: Optional[str] = validate_date(raw_date)
            if valid_date:
                _display_task_table(manager.filter_by_due_date(valid_date), f"Due: {valid_date}")
        elif choice == 6:  # Show completed
            _display_task_table(manager.filter_completed(), "Completed Tasks")
        elif choice == 7:  # Show pending
            _display_task_table(manager.filter_pending(), "Pending Tasks")
        elif choice == 8:  # Show overdue
            _display_task_table(manager.filter_overdue(), "Overdue Tasks")
        elif choice == 9:  # Back
            break

        pause()


# ======================================================================
# Sort sub-menu
# ======================================================================

def _handle_sort(manager: TaskManager) -> None:
    """Sort sub-menu loop."""
    while True:
        _print_sort_menu()
        choice: Optional[int] = validate_menu_choice(input("  Select option: "), range(1, 6))
        if choice is None:
            continue

        if choice == 1:
            _display_task_table(manager.sorted_by_due_date(), "Sorted by Due Date")
        elif choice == 2:
            _display_task_table(manager.sorted_by_priority(), "Sorted by Priority")
        elif choice == 3:
            _display_task_table(manager.sorted_by_creation_date(), "Sorted by Creation Date")
        elif choice == 4:
            _display_task_table(manager.sorted_by_completion_status(), "Sorted by Status")
        elif choice == 5:
            break

        pause()


# ======================================================================
# Dashboard
# ======================================================================

def _handle_dashboard(manager: TaskManager) -> None:
    """Display a summary dashboard with key statistics."""
    stats: dict = manager.get_statistics()
    print_header("Dashboard")

    # Progress bar
    total: int = stats["total"]
    completed: int = stats["completed"]
    pct: float = stats["completion_pct"]

    bar_width: int = 30
    filled: int = int(bar_width * pct / 100) if total > 0 else 0
    bar: str = "█" * filled + "░" * (bar_width - filled)

    print(f"\n  {Fore.CYAN}Progress:{Style.RESET_ALL}  [{Fore.GREEN}{bar}{Style.RESET_ALL}]  {pct}%\n")

    # Stat rows
    rows: list[tuple[str, object, str]] = [
        ("Total Tasks", stats["total"], Fore.CYAN),
        ("Completed", stats["completed"], Fore.GREEN),
        ("Pending", stats["pending"], Fore.YELLOW),
        ("Overdue", stats["overdue"], Fore.RED),
        ("Due Today", stats["due_today"], Fore.MAGENTA),
        ("High Priority (Pending)", stats["high_priority_pending"], Fore.RED),
    ]

    for label, value, colour in rows:
        print(f"  {label:<28} {colour}{Style.BRIGHT}{value}{Style.RESET_ALL}")

    print()
    print_divider("═", 54)


# ======================================================================
# Main loop
# ======================================================================

def main() -> None:
    """Application entry point — runs the main menu loop."""
    colorama_init(autoreset=False)
    _setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("Application started.")

    clear_screen()
    _loading_animation("Initializing Smart To-Do Manager", total=40)
    manager = TaskManager()

    print_success("\n  ✔ Loaded %d task(s) from storage.\n" % len(manager.tasks))

    while True:
        try:
            _print_main_menu()
            choice: Optional[int] = validate_menu_choice(input("  Select option: "), range(1, 12))
            if choice is None:
                continue

            if choice == 1:
                _handle_add_task(manager)
            elif choice == 2:
                _handle_view_tasks(manager)
            elif choice == 3:
                _handle_edit_task(manager)
            elif choice == 4:
                _handle_delete_task(manager)
            elif choice == 5:
                _handle_mark_complete(manager)
            elif choice == 6:
                _handle_mark_pending(manager)
            elif choice == 7:
                _handle_bulk_delete(manager)
            elif choice == 8:
                _handle_search_filter(manager)
            elif choice == 9:
                _handle_sort(manager)
            elif choice == 10:
                _handle_dashboard(manager)
            elif choice == 11:
                print_info("\n  Saving & exiting...")
                manager.save()
                _loading_animation("Shutting down")
                print_success("  Goodbye! ✨\n")
                logger.info("Application exited gracefully.")
                sys.exit(0)

            pause()

        except KeyboardInterrupt:
            print_warning("\n\n  Interrupted — saving tasks before exit...")
            manager.save()
            logger.info("Application interrupted by user (Ctrl+C).")
            sys.exit(0)
        except Exception as exc:
            logger.exception("Unexpected error in main loop: %s", exc)
            print_error(f"\n  ✗ An unexpected error occurred: {exc}")
            print_info("  The error has been logged. You can continue using the app.")
            pause()


if __name__ == "__main__":
    main()
