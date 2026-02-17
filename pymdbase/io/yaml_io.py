"""
YAML frontmatter parsing and writing.

Handles parsing markdown files with YAML frontmatter.
"""

import re
from pathlib import Path
from typing import Any, Dict, Tuple

from ruamel.yaml import YAML

from pymdbase.core.errors import InvalidFrontmatterError


def parse_frontmatter(content: str) -> Tuple[Dict[str, Any], str]:
    """
    Parse markdown with YAML frontmatter.

    Args:
        content: Raw file content

    Returns:
        Tuple of (frontmatter_dict, body_content)

    Raises:
        InvalidFrontmatterError: If frontmatter cannot be parsed
    """
    # Match frontmatter pattern: ---\n...\n---
    pattern = r"^---\s*\n(.*?)\n?---\s*\n?(.*)$"
    match = re.match(pattern, content, re.DOTALL)

    if not match:
        # No frontmatter found, return empty dict and full content
        return {}, content

    yaml_content = match.group(1)
    body = match.group(2)

    yaml = YAML(typ='safe', pure=True)

    try:
        frontmatter = yaml.load(yaml_content)
        if frontmatter is None:
            frontmatter = {}
        if not isinstance(frontmatter, dict):
            raise InvalidFrontmatterError(
                "Frontmatter must be a YAML mapping",
                {"frontmatter_type": type(frontmatter).__name__},
            )
    except Exception as e:
        raise InvalidFrontmatterError(
            f"Failed to parse YAML frontmatter: {e}",
            {"yaml_error": str(e)},
        )

    return frontmatter, body


def serialize_frontmatter(frontmatter: Dict[str, Any]) -> str:
    """
    Serialize frontmatter dict to YAML string.

    Args:
        frontmatter: Frontmatter dictionary

    Returns:
        YAML string (without --- delimiters)
    """
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.default_flow_style = False
    yaml.indent(mapping=2, sequence=4, offset=2)

    from io import StringIO
    stream = StringIO()
    yaml.dump(frontmatter, stream)
    return stream.getvalue().rstrip("\n")


def assemble_document(frontmatter: Dict[str, Any], body: str = "") -> str:
    """
    Assemble a complete markdown document from frontmatter and body.

    Args:
        frontmatter: Frontmatter dictionary
        body: Body content

    Returns:
        Complete markdown document string
    """
    yaml_str = serialize_frontmatter(frontmatter)
    if body:
        return f"---\n{yaml_str}\n---\n{body}"
    return f"---\n{yaml_str}\n---\n"


def read_document(path: Path) -> Tuple[Dict[str, Any], str]:
    """
    Read and parse a markdown file.

    Args:
        path: Path to markdown file

    Returns:
        Tuple of (frontmatter_dict, body_content)

    Raises:
        FileNotFoundError: If file doesn't exist
        InvalidFrontmatterError: If frontmatter cannot be parsed
    """
    content = path.read_text(encoding="utf-8")
    return parse_frontmatter(content)


def write_document(
    path: Path,
    frontmatter: Dict[str, Any],
    body: str = "",
) -> None:
    """
    Write a markdown file with frontmatter.

    Args:
        path: Path to write to
        frontmatter: Frontmatter dictionary
        body: Body content
    """
    content = assemble_document(frontmatter, body)
    path.write_text(content, encoding="utf-8")


def update_frontmatter(
    path: Path,
    updates: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Update frontmatter in a file, preserving body.

    Args:
        path: Path to markdown file
        updates: Dictionary of field updates

    Returns:
        Updated frontmatter dict

    Raises:
        FileNotFoundError: If file doesn't exist
        InvalidFrontmatterError: If frontmatter cannot be parsed
    """
    frontmatter, body = read_document(path)
    frontmatter.update(updates)
    write_document(path, frontmatter, body)
    return frontmatter
