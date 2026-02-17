"""
Markdown parsing utilities.

Handles body parsing, link extraction, etc.
"""

import re
from typing import List, Tuple

from pymdbase.core.document import Link


# Regex patterns for link extraction
WIKILINK_PATTERN = re.compile(
    r'\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]'
)
MARKDOWN_LINK_PATTERN = re.compile(
    r'\[([^\]]+)\]\(([^)]+)\)'
)


def extract_links(body: str) -> List[Link]:
    """
    Extract all links from markdown body.

    Supports:
    - Wikilinks: [[Target]], [[Target|Display]], [[Target#section]]
    - Markdown links: [Display](target.md)
    - Bare paths: (not extracted - only explicit links)

    Args:
        body: Markdown body content

    Returns:
        List of Link objects
    """
    links = []

    # Extract wikilinks
    for match in WIKILINK_PATTERN.finditer(body):
        target = match.group(1).strip()
        anchor = match.group(2)
        display = match.group(3)

        links.append(Link(
            raw=match.group(0),
            target=target,
            display=display,
            link_type="wikilink",
            anchor=anchor,
        ))

    # Extract markdown links
    for match in MARKDOWN_LINK_PATTERN.finditer(body):
        display = match.group(1)
        target = match.group(2)

        # Skip external URLs
        if target.startswith(("http://", "https://", "#")):
            continue

        links.append(Link(
            raw=match.group(0),
            target=target,
            display=display,
            link_type="markdown",
        ))

    return links


def extract_headings(body: str) -> List[Tuple[int, str]]:
    """
    Extract headings from markdown body.

    Args:
        body: Markdown body content

    Returns:
        List of (level, heading_text) tuples
    """
    headings = []
    pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)

    for match in pattern.finditer(body):
        level = len(match.group(1))
        text = match.group(2).strip()
        headings.append((level, text))

    return headings


def extract_toc(body: str, max_depth: int = 3) -> str:
    """
    Generate table of contents from markdown body.

    Args:
        body: Markdown body content
        max_depth: Maximum heading depth to include

    Returns:
        Table of contents as markdown string
    """
    headings = extract_headings(body)
    lines = []

    for level, text in headings:
        if level > max_depth:
            continue
        indent = "  " * (level - 1)
        # Generate anchor
        anchor = text.lower().replace(" ", "-").replace(r"[^\w-]", "")
        lines.append(f"{indent}- [{text}](#{anchor})")

    return "\n".join(lines)


def word_count(body: str) -> int:
    """
    Count words in markdown body.

    Args:
        body: Markdown body content

    Returns:
        Word count
    """
    # Remove code blocks
    text = re.sub(r"```[\s\S]*?```", "", body)
    # Remove inline code
    text = re.sub(r"`[^`]+`", "", text)
    # Remove links but keep text
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    # Remove wikilinks
    text = re.sub(r"\[\[([^\]|]+\|)?([^\]]+)\]\]", r"\2", text)
    # Remove heading markers
    text = re.sub(r"^#+\s+", "", text, flags=re.MULTILINE)
    # Remove list markers
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.MULTILINE)

    # Split on whitespace
    words = text.split()
    return len(words)


def reading_time(body: str, wpm: int = 200) -> int:
    """
    Estimate reading time in minutes.

    Args:
        body: Markdown body content
        wpm: Words per minute (default 200)

    Returns:
        Estimated reading time in minutes
    """
    count = word_count(body)
    return max(1, count // wpm)
