"""
Filesystem operations for pymdbase.

Handles file discovery, path validation, and file operations.
"""

import fnmatch
from pathlib import Path
from typing import Generator, List, Optional, Set

from pymdbase.core.errors import (
    FileNotFoundError_,
    InvalidPathError,
    PathConflictError,
    PathTraversalError,
    PermissionDeniedError,
)


def find_markdown_files(
    root: Path,
    include_patterns: Optional[List[str]] = None,
    exclude_patterns: Optional[List[str]] = None,
) -> Generator[Path, None, None]:
    """
    Find all markdown files in directory tree.

    Args:
        root: Root directory to search
        include_patterns: Glob patterns to include (default: *.md)
        exclude_patterns: Glob patterns to exclude

    Yields:
        Path objects for each markdown file
    """
    if include_patterns is None:
        include_patterns = ["*.md"]

    exclude_patterns = exclude_patterns or []

    for path in root.rglob("*"):
        if not path.is_file():
            continue

        # Check include patterns
        if not any(fnmatch.fnmatch(path.name, p) for p in include_patterns):
            continue

        # Check exclude patterns
        rel_path = path.relative_to(root)
        if any(fnmatch.fnmatch(str(rel_path), p) for p in exclude_patterns):
            continue

        # Skip hidden directories
        if any(part.startswith(".") for part in path.parts):
            continue

        yield path


def validate_path(path: Path, root: Path) -> Path:
    """
    Validate path is within root and well-formed.

    Args:
        path: Path to validate
        root: Root directory that path must be within

    Returns:
        Resolved absolute path

    Raises:
        PathTraversalError: If path escapes root
        InvalidPathError: If path is malformed
    """
    try:
        # Resolve to absolute path
        if path.is_absolute():
            resolved = path.resolve()
        else:
            resolved = (root / path).resolve()

        # Check for path traversal
        try:
            resolved.relative_to(root.resolve())
        except ValueError:
            raise PathTraversalError(
                f"Path escapes collection root: {path}",
                {"path": str(path), "root": str(root)},
            )

        return resolved

    except Exception as e:
        if isinstance(e, (PathTraversalError, InvalidPathError)):
            raise
        raise InvalidPathError(
            f"Invalid path: {path}",
            {"path": str(path), "error": str(e)},
        )


def ensure_parent_dir(path: Path) -> None:
    """Ensure parent directory exists."""
    path.parent.mkdir(parents=True, exist_ok=True)


def safe_delete(path: Path) -> None:
    """
    Safely delete a file.

    Args:
        path: Path to delete

    Raises:
        FileNotFoundError_: If file doesn't exist
        PermissionDeniedError: If permission denied
    """
    if not path.exists():
        raise FileNotFoundError_(
            f"File not found: {path}",
            {"path": str(path)},
        )

    try:
        path.unlink()
    except PermissionError:
        raise PermissionDeniedError(
            f"Permission denied: {path}",
            {"path": str(path), "operation": "delete"},
        )


def safe_rename(old_path: Path, new_path: Path, root: Path) -> None:
    """
    Safely rename a file.

    Args:
        old_path: Current path
        new_path: New path
        root: Collection root

    Raises:
        FileNotFoundError_: If source doesn't exist
        PathConflictError: If destination exists
        PathTraversalError: If destination escapes root
        PermissionDeniedError: If permission denied
    """
    # Validate paths
    old_resolved = validate_path(old_path, root)
    new_resolved = validate_path(new_path, root)

    if not old_resolved.exists():
        raise FileNotFoundError_(
            f"Source file not found: {old_path}",
            {"path": str(old_path)},
        )

    if new_resolved.exists():
        raise PathConflictError(
            f"Destination already exists: {new_path}",
            {"path": str(new_path)},
        )

    # Ensure parent directory exists
    ensure_parent_dir(new_resolved)

    try:
        old_resolved.rename(new_resolved)
    except PermissionError:
        raise PermissionDeniedError(
            f"Permission denied: {old_path}",
            {"path": str(old_path), "operation": "rename"},
        )


def resolve_path(path: Path, root: Path, extensions: Optional[List[str]] = None) -> Path:
    """
    Resolve a path to an actual file.

    Tries to find a file even if extension is missing or path is partial.

    Args:
        path: Path to resolve
        root: Collection root
        extensions: Extensions to try (default: [".md"])

    Returns:
        Resolved absolute path

    Raises:
        FileNotFoundError_: If no matching file found
    """
    if extensions is None:
        extensions = [".md"]

    resolved = validate_path(path, root)

    # If exact path exists, return it
    if resolved.exists():
        return resolved

    # Try adding extensions
    for ext in extensions:
        with_ext = resolved.with_suffix(ext)
        if with_ext.exists():
            return with_ext

    # Try as relative path without extension
    for ext in extensions:
        candidate = (root / path).with_suffix(ext)
        if candidate.exists():
            return candidate.resolve()

    raise FileNotFoundError_(
        f"File not found: {path}",
        {"path": str(path)},
    )


def collect_files(
    root: Path,
    paths: Optional[List[Path]] = None,
    recursive: bool = True,
) -> Set[Path]:
    """
    Collect files from paths or all markdown files.

    Args:
        root: Collection root
        paths: Specific paths to collect (None = all files)
        recursive: Whether to search recursively

    Returns:
        Set of resolved file paths
    """
    if paths:
        return {validate_path(p, root) for p in paths}

    if recursive:
        return set(find_markdown_files(root))
    else:
        return set(root.glob("*.md"))
