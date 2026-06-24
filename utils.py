"""
utils.py - Utility Functions

Input validation helpers, coloured terminal output wrappers,
and shared formatting utilities used across the application.
"""

from __future__ import annotations

import os
import re
from datetime import date, datetime
from typing import Optional

from colorama import Fore, Style


# ======================================================================
# Coloured output helpers
# ======================================================================

def print_success(message: str) -> None:
    """Print a message in green (success / completed)."""
    print(f"{Fore.GREEN}{message}{Style.RESET_ALL}")


def print_error(message: str) -> None:
    """Print a message in red (error / overdue)."""
    print(f"{Fore.RED}{message}{Style.RESET_ALL}")


def print_warning(message: str) -> None:
    """Print a message in yellow (warning / pending)."""
    print(f"{Fore.YELLOW}{message}{Style.RESET_ALL}")


def print_info(message: str) -> None:
    """Print a message in cyan (informational)."""
    print(f"{Fore.CYAN}{message}{Style.RESET_ALL}")


def print_header(title: str) -> None:
    """Print a bold header with a decorative border."""
    width: int = max(len(title) + 4, 50)
    border: str = "═" * width
    print(f"\n{Fore.CYAN}{Style.BRIGHT}╔{border}╗")
    print(f"║  {title.center(width - 2)}  ║")  # extra 2 for padding
    print(f"╚{border}╝{Style.RESET_ALL}")


def print_divider(char: str = "─", length: int = 54) -> None:
    """Print a thin horizontal divider."""
    print(f"{Fore.CYAN}{char * length}{Style.RESET_ALL}")


# ======================================================================
# Input validation
# ======================================================================

def validate_non_empty(value: str, field_name: str = "Field") -> Optional[str]:
    """Return the stripped value, or None with an error message if empty."""
    stripped: str = value.strip()
    if not stripped:
        print_error(f"  ✗ {field_name} cannot be empty.")
        return None
    return stripped


def validate_date(value: str) -> Optional[str]:
    """Validate and return a date string in YYYY-MM-DD format.

    Returns:
        The valid date string, or None if invalid.
    """
    value = value.strip()
    if not value:
        return None  # optional field left blank

    try:
        date.fromisoformat(value)
        return value
    except ValueError:
        print_error("  ✗ Invalid date format. Please use YYYY-MM-DD.")
        return None


def validate_priority(value: str) -> Optional[str]:
    """Validate priority and return the canonical form.

    Accepts: 'high', 'h', 'medium', 'med', 'm', 'low', 'l' (case-insensitive).
    """
    mapping: dict[str, str] = {
        "high": "High", "h": "High",
        "medium": "Medium", "med": "Medium", "m": "Medium",
        "low": "Low", "l": "Low",
    }
    key: str = value.strip().lower()
    result: Optional[str] = mapping.get(key)
    if result is None:
        print_error("  ✗ Invalid priority. Choose High (H), Medium (M), or Low (L).")
    return result


def validate_menu_choice(value: str, valid_range: range) -> Optional[int]:
    """Parse and validate a numeric menu selection.

    Args:
        value: Raw user input.
        valid_range: Range of acceptable integer values.

    Returns:
        The chosen integer, or None if invalid.
    """
    try:
        choice: int = int(value)
    except ValueError:
        print_error("  ✗ Please enter a valid number.")
        return None

    if choice not in valid_range:
        print_error(f"  ✗ Please choose between {valid_range.start} and {valid_range.stop - 1}.")
        return None
    return choice


def validate_task_id(value: str) -> Optional[int]:
    """Parse a string as a positive task ID."""
    try:
        task_id: int = int(value)
        if task_id <= 0:
            raise ValueError
        return task_id
    except ValueError:
        print_error("  ✗ Please enter a valid task ID (positive integer).")
        return None


# ======================================================================
# Formatting helpers
# ======================================================================

def format_datetime(iso_string: Optional[str]) -> str:
    """Convert an ISO-8601 timestamp to a friendlier display string."""
    if not iso_string:
        return "—"
    try:
        dt: datetime = datetime.fromisoformat(iso_string)
        return dt.strftime("%b %d, %Y  %I:%M %p")
    except ValueError:
        return iso_string


def format_date(date_string: Optional[str]) -> str:
    """Format a YYYY-MM-DD date to a more readable form."""
    if not date_string:
        return "No due date"
    try:
        d: date = date.fromisoformat(date_string)
        return d.strftime("%b %d, %Y")
    except ValueError:
        return date_string


def clear_screen() -> None:
    """Clear the terminal screen (cross-platform)."""
    os.system("cls" if os.name == "nt" else "clear")


def pause() -> None:
    """Wait for the user to press Enter before continuing."""
    input(f"\n{Fore.CYAN}  Press Enter to continue...{Style.RESET_ALL}")
