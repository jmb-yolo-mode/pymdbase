"""
Path utilities for pymdbase.
"""

import re
from pathlib import Path
from typing import Optional


# Pattern for valid filenames
VALID_FILENAME_PATTERN = re.compile(r"^[a-zA-Z0-9_\-.,\s]+$")


def normalize_path(path: Path) -> Path:
    """
    Normalize a path for consistent comparison.

    Args:
        path: Path to normalize

    Returns:
        Normalized path
    """
    return Path(str(path).replace("\\", "/"))


def path_to_id(path: Path) -> str:
    """
    Convert a path to an ID (path without extension).

    Args:
        path: Path to convert

    Returns:
        ID string
    """
    return str(normalize_path(path).with_suffix(""))


def id_to_path(id: str, extension: str = ".md") -> Path:
    """
    Convert an ID back to a path.

    Args:
        id: ID string
        extension: File extension to add

    Returns:
        Path object
    """
    return normalize_path(Path(id).with_suffix(extension))


def is_valid_filename(name: str) -> bool:
    """
    Check if a filename is valid.

    Args:
        name: Filename to check

    Returns:
        True if valid
    """
    if not name:
        return False
    if name.startswith(".") and not name.startswith(".."):
        return False
    # Check for invalid characters
    invalid_chars = '<>:"/\\|?*'
    if any(c in name for c in invalid_chars):
        return False
    return True


def sanitize_filename(name: str, replacement: str = "_") -> str:
    """
    Sanitize a filename by replacing invalid characters.

    Args:
        name: Filename to sanitize
        replacement: Character to replace invalid chars with

    Returns:
        Sanitized filename
    """
    invalid_chars = '<>:"/\\|?*'
    result = name
    for char in invalid_chars:
        result = result.replace(char, replacement)
    # Collapse multiple replacements
    result = re.sub(rf"{re.escape(replacement)}+", replacement, result)
    return result.strip()


def relative_path(path: Path, root: Path) -> Path:
    """
    Get relative path from root.

    Args:
        path: Absolute path
        root: Root directory

    Returns:
        Relative path
    """
    try:
        return path.relative_to(root)
    except ValueError:
        return path


def ensure_extension(path: Path, extension: str = ".md") -> Path:
    """
    Ensure path has the given extension.

    Args:
        path: Path to check
        extension: Extension to ensure

    Returns:
        Path with extension
    """
    if path.suffix.lower() != extension.lower():
        return path.with_suffix(extension)
    return path
