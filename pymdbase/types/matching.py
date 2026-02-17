"""
Type matching for pymdbase.

Handles matching documents to types using path patterns and field presence.
"""

import fnmatch
from pathlib import Path
from typing import Any, Dict, List, Optional


class TypeMatcher:
    """
    Matches documents to types.

    Supports:
    - Path pattern matching (glob patterns)
    - Field presence detection
    - Explicit type declaration
    """

    def match_path(
        self,
        doc_path: Path,
        patterns: List[str],
    ) -> bool:
        """
        Match document path against patterns.

        Args:
            doc_path: Document path (relative to collection root)
            patterns: Glob patterns to match

        Returns:
            True if path matches any pattern
        """
        if not patterns:
            return False

        path_str = str(doc_path).replace("\\", "/")

        for pattern in patterns:
            # Normalize pattern
            pattern = pattern.replace("\\", "/")

            # Handle ** patterns
            if "**" in pattern:
                if self._match_glob_recursive(path_str, pattern):
                    return True
            else:
                if fnmatch.fnmatch(path_str, pattern):
                    return True

        return False

    def _match_glob_recursive(self, path: str, pattern: str) -> bool:
        """
        Match path against pattern with ** support.

        Args:
            path: Path to match
            pattern: Glob pattern

        Returns:
            True if matches
        """
        import re

        # Convert glob pattern to regex
        parts = pattern.split("**")
        regex_parts = []

        for i, part in enumerate(parts):
            # Escape special regex characters except * and ?
            escaped = re.escape(part)
            # Convert glob wildcards to regex
            escaped = escaped.replace(r"\*", "[^/]*")
            escaped = escaped.replace(r"\?", "[^/]")

            if i < len(parts) - 1:
                # ** matches any number of directories
                regex_parts.append(escaped + ".*")
            else:
                regex_parts.append(escaped)

        regex = "^" + "".join(regex_parts) + "$"

        try:
            return bool(re.match(regex, path))
        except re.error:
            return False

    def match_fields(
        self,
        frontmatter: Dict[str, Any],
        required_fields: List[str],
    ) -> bool:
        """
        Match document by field presence.

        Args:
            frontmatter: Document frontmatter
            required_fields: Fields that must be present

        Returns:
            True if all required fields are present
        """
        if not required_fields:
            return False

        for field_name in required_fields:
            if field_name not in frontmatter:
                return False

        return True

    def match_type_declaration(
        self,
        frontmatter: Dict[str, Any],
        type_field: str = "type",
    ) -> Optional[str]:
        """
        Get explicit type declaration from frontmatter.

        Args:
            frontmatter: Document frontmatter
            type_field: Field name for type declaration

        Returns:
            Declared type name or None
        """
        return frontmatter.get(type_field)


def match_document_type(
    doc_path: Path,
    frontmatter: Dict[str, Any],
    schemas: Dict[str, "Schema"],
) -> Optional[str]:
    """
    Determine the type for a document.

    Checks in order:
    1. Explicit type declaration in frontmatter
    2. Path pattern matching
    3. Field presence matching

    Args:
        doc_path: Document path
        frontmatter: Document frontmatter
        schemas: Available schemas

    Returns:
        Matched type name or None
    """
    matcher = TypeMatcher()

    # Check explicit declaration
    explicit = matcher.match_type_declaration(frontmatter)
    if explicit and explicit in schemas:
        return explicit

    # Check path patterns
    for type_name, schema in schemas.items():
        if matcher.match_path(doc_path, schema.path_patterns):
            return type_name

    # Check field presence
    for type_name, schema in schemas.items():
        if matcher.match_fields(frontmatter, schema.field_presence):
            return type_name

    return None
