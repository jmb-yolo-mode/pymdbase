"""
Date and time utilities for pymdbase.

Handles parsing and formatting dates, times, and datetimes.
"""

import re
from datetime import date, datetime, time
from typing import Optional, Union

from dateutil import parser as date_parser

from pymdbase.core.errors import (
    InvalidDateError,
    InvalidDatetimeError,
    InvalidTimeError,
)


# Common date formats
DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%m/%d/%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
]

# Common time formats
TIME_FORMATS = [
    "%H:%M",
    "%H:%M:%S",
    "%H:%M:%S.%f",
    "%I:%M %p",
    "%I:%M:%S %p",
    "%I:%M:%S.%f %p",
]

# Common datetime formats
DATETIME_FORMATS = [
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S.%f%z",
]


def parse_date(value: Union[str, date, datetime, None]) -> Optional[date]:
    """
    Parse a value as a date.

    Args:
        value: Value to parse

    Returns:
        date object or None

    Raises:
        InvalidDateError: If value cannot be parsed as date
    """
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()

    if not isinstance(value, str):
        raise InvalidDateError(
            f"Cannot parse {type(value).__name__} as date",
            {"value": str(value)},
        )

    # Try known formats first
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    # Fall back to dateutil
    try:
        return date_parser.parse(value).date()
    except Exception:
        raise InvalidDateError(
            f"Cannot parse '{value}' as date",
            {"value": value},
        )


def parse_datetime(value: Union[str, datetime, date, None]) -> Optional[datetime]:
    """
    Parse a value as a datetime.

    Args:
        value: Value to parse

    Returns:
        datetime object or None

    Raises:
        InvalidDatetimeError: If value cannot be parsed as datetime
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, time(0, 0, 0))

    if not isinstance(value, str):
        raise InvalidDatetimeError(
            f"Cannot parse {type(value).__name__} as datetime",
            {"value": str(value)},
        )

    # Try known formats first
    for fmt in DATETIME_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    # Fall back to dateutil
    try:
        return date_parser.parse(value)
    except Exception:
        raise InvalidDatetimeError(
            f"Cannot parse '{value}' as datetime",
            {"value": value},
        )


def parse_time(value: Union[str, time, None]) -> Optional[time]:
    """
    Parse a value as a time.

    Args:
        value: Value to parse

    Returns:
        time object or None

    Raises:
        InvalidTimeError: If value cannot be parsed as time
    """
    if value is None:
        return None
    if isinstance(value, time):
        return value

    if not isinstance(value, str):
        raise InvalidTimeError(
            f"Cannot parse {type(value).__name__} as time",
            {"value": str(value)},
        )

    # Try known formats first
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(value, fmt).time()
        except ValueError:
            continue

    # Fall back to dateutil
    try:
        parsed = date_parser.parse(value)
        return parsed.time()
    except Exception:
        raise InvalidTimeError(
            f"Cannot parse '{value}' as time",
            {"value": value},
        )


def format_date(value: Optional[date], fmt: str = "%Y-%m-%d") -> str:
    """
    Format a date as string.

    Args:
        value: Date to format
        fmt: Format string

    Returns:
        Formatted date string
    """
    if value is None:
        return ""
    return value.strftime(fmt)


def format_datetime(
    value: Optional[datetime],
    fmt: str = "%Y-%m-%dT%H:%M:%S",
) -> str:
    """
    Format a datetime as string.

    Args:
        value: Datetime to format
        fmt: Format string

    Returns:
        Formatted datetime string
    """
    if value is None:
        return ""
    return value.strftime(fmt)


def format_time(value: Optional[time], fmt: str = "%H:%M:%S") -> str:
    """
    Format a time as string.

    Args:
        value: Time to format
        fmt: Format string

    Returns:
        Formatted time string
    """
    if value is None:
        return ""
    return value.strftime(fmt)


def is_iso_date(value: str) -> bool:
    """Check if string is ISO date format (YYYY-MM-DD)."""
    return bool(re.match(r"^\d{4}-\d{2}-\d{2}$", value))


def is_iso_datetime(value: str) -> bool:
    """Check if string is ISO datetime format."""
    return bool(re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", value))


def is_iso_time(value: str) -> bool:
    """Check if string is ISO time format (HH:MM or HH:MM:SS)."""
    return bool(re.match(r"^\d{2}:\d{2}(:\d{2})?$", value))
