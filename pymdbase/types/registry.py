"""
Type registry for pymdbase.

Manages all type definitions in a collection.
"""

import fnmatch
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from pymdbase.core.config import Config
from pymdbase.core.document import Document
from pymdbase.core.errors import (
    CircularInheritanceError,
    MissingParentTypeError,
    UnknownTypeError,
)
from pymdbase.types.schema import Schema
from pymdbase.types.matching import TypeMatcher


class TypeRegistry:
    """
    Manages all type definitions in collection.

    Responsibilities:
    - Load type definitions from _types/
    - Match documents to types
    - Provide type schemas
    - Handle inheritance
    """

    def __init__(self, config: Config):
        """
        Initialize registry.

        Args:
            config: Collection configuration
        """
        self.config = config
        self._types: Dict[str, Schema] = {}
        self._matcher = TypeMatcher()
        self._inheritance_cache: Dict[str, Set[str]] = {}

    def load_types(self) -> None:
        """Load all type definitions from types folder."""
        types_path = self.config.types_path

        if not types_path.exists():
            return

        # Load all .yaml and .md files from types folder
        for path in types_path.glob("*.yaml"):
            try:
                schema = Schema.load(path)
                self._types[schema.name] = schema
            except Exception:
                # Log warning but continue
                pass

        for path in types_path.glob("*.yml"):
            try:
                schema = Schema.load(path)
                self._types[schema.name] = schema
            except Exception:
                pass

        # Process inheritance
        self._process_inheritance()

    def _process_inheritance(self) -> None:
        """Process type inheritance after all types are loaded."""
        for type_name, schema in self._types.items():
            if schema.extends:
                self._resolve_inheritance(type_name)

    def _resolve_inheritance(self, type_name: str, visited: Optional[Set[str]] = None) -> None:
        """
        Resolve inheritance for a type.

        Args:
            type_name: Type to resolve
            visited: Set of visited types (for cycle detection)

        Raises:
            CircularInheritanceError: If circular inheritance detected
            MissingParentTypeError: If parent type not found
        """
        if visited is None:
            visited = set()

        if type_name in visited:
            raise CircularInheritanceError(
                f"Circular inheritance detected for type '{type_name}'",
                {"cycle": list(visited) + [type_name]},
            )

        schema = self._types.get(type_name)
        if not schema or not schema.extends:
            return

        visited.add(type_name)
        parent_name = schema.extends

        if parent_name not in self._types:
            raise MissingParentTypeError(
                f"Parent type '{parent_name}' not found for type '{type_name}'",
                {"type": type_name, "parent": parent_name},
            )

        # Recursively resolve parent
        self._resolve_inheritance(parent_name, visited)

        # Merge parent fields into child
        parent = self._types[parent_name]
        merged_fields = dict(parent.fields)
        merged_fields.update(schema.fields)
        schema.fields = merged_fields

        # Inherit other properties if not set
        if not schema.description and parent.description:
            schema.description = parent.description
        if not schema.path_patterns and parent.path_patterns:
            schema.path_patterns = parent.path_patterns
        if not schema.field_presence and parent.field_presence:
            schema.field_presence = parent.field_presence

    def get_schema(self, type_name: str) -> Schema:
        """
        Get schema for a type.

        Args:
            type_name: Type name

        Returns:
            Schema instance

        Raises:
            UnknownTypeError: If type not found
        """
        if type_name not in self._types:
            raise UnknownTypeError(
                f"Unknown type: {type_name}",
                {"type": type_name},
            )
        return self._types[type_name]

    def has_type(self, type_name: str) -> bool:
        """Check if type exists."""
        return type_name in self._types

    def list_types(self) -> List[str]:
        """Get list of all type names."""
        return list(self._types.keys())

    def match_type(self, doc: Document) -> Optional[str]:
        """
        Determine type for a document.

        Uses path patterns and field presence matching.

        Args:
            doc: Document to match

        Returns:
            Matched type name or None
        """
        # First check explicit type declaration
        explicit_type = doc.frontmatter.get("type")
        if explicit_type and self.has_type(explicit_type):
            return explicit_type

        # Try path pattern matching
        for type_name, schema in self._types.items():
            if self._matcher.match_path(doc.path, schema.path_patterns):
                return type_name

        # Try field presence matching
        for type_name, schema in self._types.items():
            if self._matcher.match_fields(doc.frontmatter, schema.field_presence):
                return type_name

        return None

    def register_type(self, schema: Schema) -> None:
        """
        Register a new type.

        Args:
            schema: Schema to register
        """
        self._types[schema.name] = schema
        # Clear inheritance cache
        self._inheritance_cache.clear()

    def unregister_type(self, type_name: str) -> bool:
        """
        Unregister a type.

        Args:
            type_name: Type name to unregister

        Returns:
            True if type was removed
        """
        if type_name in self._types:
            del self._types[type_name]
            self._inheritance_cache.clear()
            return True
        return False

    def get_inheritance_chain(self, type_name: str) -> List[str]:
        """
        Get inheritance chain for a type.

        Args:
            type_name: Type name

        Returns:
            List of type names from root to type
        """
        chain = [type_name]
        schema = self._types.get(type_name)

        while schema and schema.extends:
            chain.append(schema.extends)
            schema = self._types.get(schema.extends)

        return list(reversed(chain))

    def to_dict(self) -> Dict[str, Any]:
        """Convert registry to dictionary."""
        return {
            name: schema.to_dict()
            for name, schema in self._types.items()
        }
