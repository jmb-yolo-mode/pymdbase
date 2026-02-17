"""
Document model for pymdbase.

Represents parsed markdown documents with YAML frontmatter.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class FileMetadata:
    """
    File metadata for staleness detection.

    Attributes:
        mtime: Last modification time
        size: File size in bytes
    """
    mtime: float
    size: int

    @classmethod
    def from_path(cls, path: Path) -> "FileMetadata":
        """Create metadata from file path."""
        stat = path.stat()
        return cls(mtime=stat.st_mtime, size=stat.st_size)

    def is_fresh(self, path: Path) -> bool:
        """Check if cached metadata matches current file."""
        if not path.exists():
            return False
        stat = path.stat()
        return self.mtime == stat.st_mtime and self.size == stat.st_size


@dataclass
class Link:
    """
    Represents a link found in document body.

    Attributes:
        raw: Raw link text
        target: Link target (file path or URL)
        display: Display text (if different from target)
        link_type: Type of link (wikilink, markdown, bare)
        anchor: Optional anchor/section reference
    """
    raw: str
    target: str
    display: Optional[str] = None
    link_type: str = "wikilink"  # wikilink, markdown, bare
    anchor: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "raw": self.raw,
            "target": self.target,
            "display": self.display,
            "link_type": self.link_type,
            "anchor": self.anchor,
        }


@dataclass
class Document:
    """
    Represents a parsed markdown document with frontmatter.

    Attributes:
        path: Relative path from collection root
        type: Assigned type name (None if no match)
        frontmatter: Parsed YAML frontmatter (dict)
        body: Markdown body content
        links: Extracted links
        metadata: File metadata (mtime, size)
    """
    path: Path
    frontmatter: Dict[str, Any]
    body: str = ""
    type: Optional[str] = None
    links: List[Link] = field(default_factory=list)
    metadata: Optional[FileMetadata] = None

    def get_field(self, name: str, default: Any = None) -> Any:
        """
        Get field value from frontmatter.

        Args:
            name: Field name (supports dot notation for nested fields)
            default: Default value if field not found

        Returns:
            Field value or default
        """
        parts = name.split(".")
        value = self.frontmatter
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return default
        return value

    def set_field(self, name: str, value: Any) -> None:
        """
        Set field value in frontmatter.

        Args:
            name: Field name (supports dot notation for nested fields)
            value: Value to set
        """
        parts = name.split(".")
        if len(parts) == 1:
            self.frontmatter[name] = value
        else:
            current = self.frontmatter
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            current[parts[-1]] = value

    def has_field(self, name: str) -> bool:
        """Check if field exists in frontmatter."""
        return self.get_field(name) is not None

    def to_dict(self, include_body: bool = False) -> Dict[str, Any]:
        """
        Convert document to dictionary.

        Args:
            include_body: Whether to include body content

        Returns:
            Dictionary representation
        """
        result = {
            "path": str(self.path),
            "type": self.type,
            "frontmatter": self.frontmatter,
            "links": [link.to_dict() for link in self.links],
        }
        if include_body:
            result["body"] = self.body
        return result

    @property
    def id(self) -> Optional[str]:
        """Get document ID (path without extension)."""
        return str(self.path.with_suffix(""))

    @property
    def title(self) -> Optional[str]:
        """Get document title from frontmatter or filename."""
        if "title" in self.frontmatter:
            return str(self.frontmatter["title"])
        # Fallback to filename without extension
        return self.path.stem
