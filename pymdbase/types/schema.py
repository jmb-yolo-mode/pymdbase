"""
Schema definition and loading for pymdbase.

A Schema represents a type definition with field definitions.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from ruamel.yaml import YAML

from pymdbase.core.config import Config
from pymdbase.core.document import Document
from pymdbase.core.errors import (
    InvalidTypeDefinitionError,
    ValidationErrorDetail,
)
from pymdbase.types.fields import (
    Field,
    FieldConstraints,
    create_field,
    FIELD_TYPES,
)


@dataclass
class Schema:
    """
    Represents a type schema with field definitions.

    Attributes:
        name: Type name
        fields: Field definitions
        strictness: Validation strictness level (permissive, warn, strict)
        extends: Parent type name for inheritance
        description: Type description
        path_patterns: Glob patterns for path matching
        field_presence: Fields to detect for type matching
        computed: Computed field definitions
        id_field: Field to use as document ID
    """
    name: str
    fields: Dict[str, Field] = field(default_factory=dict)
    strictness: str = "permissive"
    extends: Optional[str] = None
    description: str = ""
    path_patterns: List[str] = field(default_factory=list)
    field_presence: List[str] = field(default_factory=list)
    computed: Dict[str, str] = field(default_factory=dict)
    id_field: Optional[str] = None

    def validate(self, doc: Document) -> List[ValidationErrorDetail]:
        """
        Validate a document against this schema.

        Args:
            doc: Document to validate

        Returns:
            List of validation errors
        """
        errors = []
        frontmatter = doc.frontmatter

        # Track which fields are present
        present_fields = set(frontmatter.keys())

        # Validate each field
        for field_name, field_def in self.fields.items():
            value = frontmatter.get(field_name)
            field_errors = field_def.validate(value)
            errors.extend(field_errors)

            if value is not None:
                present_fields.discard(field_name)

        # Check for unknown fields in strict mode
        if self.strictness == "strict":
            for unknown_field in present_fields:
                if unknown_field.startswith("_"):
                    continue  # Allow private fields
                errors.append(ValidationErrorDetail(
                    code="unknown_field",
                    field=unknown_field,
                    message=f"Unknown field '{unknown_field}' in strict mode",
                    context={"strictness": "strict"},
                ))

        return errors

    def apply_defaults(self, frontmatter: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply default values to frontmatter.

        Args:
            frontmatter: Original frontmatter

        Returns:
            Frontmatter with defaults applied
        """
        result = frontmatter.copy()
        for field_name, field_def in self.fields.items():
            if field_name not in result and field_def.constraints.default is not None:
                result[field_name] = field_def.constraints.default
        return result

    def get_field(self, name: str) -> Optional[Field]:
        """Get a field by name."""
        return self.fields.get(name)

    def get_required_fields(self) -> List[str]:
        """Get list of required field names."""
        return [
            name for name, field_def in self.fields.items()
            if field_def.constraints.required
        ]

    def get_optional_fields(self) -> List[str]:
        """Get list of optional field names."""
        return [
            name for name, field_def in self.fields.items()
            if not field_def.constraints.required
        ]

    def to_dict(self) -> Dict[str, Any]:
        """Convert schema to dictionary."""
        result: Dict[str, Any] = {}

        # Add fields
        result["fields"] = {}
        for name, field_def in self.fields.items():
            field_dict = {"type": field_def.type_name}
            if field_def.constraints.required:
                field_dict["required"] = True
            if field_def.constraints.default is not None:
                field_dict["default"] = field_def.constraints.default
            if field_def.constraints.description:
                field_dict["description"] = field_def.constraints.description
            # Add type-specific constraints
            field_dict.update(field_def.to_dict())
            # Remove name key if present (we use the key in fields dict)
            field_dict.pop("name", None)
            result["fields"][name] = field_dict

        if self.extends:
            result["extends"] = self.extends
        if self.strictness != "permissive":
            result["strictness"] = self.strictness
        if self.description:
            result["description"] = self.description
        if self.path_patterns:
            result["pathPatterns"] = self.path_patterns
        if self.field_presence:
            result["fieldPresence"] = self.field_presence
        if self.computed:
            result["computed"] = self.computed
        if self.id_field:
            result["idField"] = self.id_field

        return result

    def save(self, path: Path) -> None:
        """Save schema to YAML file."""
        yaml = YAML()
        yaml.preserve_quotes = True
        yaml.default_flow_style = False
        yaml.indent(mapping=2, sequence=4, offset=2)

        with open(path, "w") as f:
            yaml.dump(self.to_dict(), f)

    @classmethod
    def load(cls, path: Path, name: Optional[str] = None) -> "Schema":
        """
        Load schema from YAML file.

        Args:
            path: Path to schema file
            name: Type name (defaults to filename without extension)

        Returns:
            Schema instance

        Raises:
            InvalidTypeDefinitionError: If schema is invalid
        """
        if name is None:
            name = path.stem

        yaml = YAML()
        try:
            with open(path, "r") as f:
                data = yaml.load(f) or {}
        except Exception as e:
            raise InvalidTypeDefinitionError(
                f"Failed to parse type file: {e}",
                {"type_file": str(path), "error": str(e)},
            )

        return cls.from_dict(name, data, path)

    @classmethod
    def from_dict(
        cls,
        name: str,
        data: Dict[str, Any],
        path: Optional[Path] = None,
    ) -> "Schema":
        """
        Create schema from dictionary.

        Args:
            name: Type name
            data: Schema data
            path: Optional source path

        Returns:
            Schema instance

        Raises:
            InvalidTypeDefinitionError: If schema is invalid
        """
        fields = {}
        fields_data = data.get("fields", {})

        if not isinstance(fields_data, dict):
            raise InvalidTypeDefinitionError(
                "Fields must be a mapping",
                {"type": name, "fields_type": type(fields_data).__name__},
            )

        for field_name, field_spec in fields_data.items():
            if isinstance(field_spec, str):
                # Simple format: "fieldname: type"
                field_type = field_spec
                field_kwargs = {}
            elif isinstance(field_spec, dict):
                # Detailed format
                field_type = field_spec.get("type", "string")
                field_kwargs = field_spec.copy()
                field_kwargs.pop("type", None)
                field_kwargs.pop("name", None)  # Remove name if present
            else:
                raise InvalidTypeDefinitionError(
                    f"Invalid field specification for '{field_name}'",
                    {"type": name, "field": field_name},
                )

            # Extract constraints
            constraints = FieldConstraints(
                required=field_kwargs.pop("required", False),
                default=field_kwargs.pop("default", None),
                description=field_kwargs.pop("description", None),
                deprecated=field_kwargs.pop("deprecated", False),
                replacement=field_kwargs.pop("replacement", None),
            )

            try:
                field_obj = create_field(
                    field_name,
                    field_type,
                    constraints=constraints,
                    **field_kwargs,
                )
                fields[field_name] = field_obj
            except ValueError as e:
                raise InvalidTypeDefinitionError(
                    f"Invalid field type for '{field_name}': {e}",
                    {"type": name, "field": field_name, "error": str(e)},
                )

        return cls(
            name=name,
            fields=fields,
            strictness=data.get("strictness", "permissive"),
            extends=data.get("extends"),
            description=data.get("description", ""),
            path_patterns=data.get("pathPatterns", data.get("path_patterns", [])),
            field_presence=data.get("fieldPresence", data.get("field_presence", [])),
            computed=data.get("computed", {}),
            id_field=data.get("idField", data.get("id_field")),
        )

    @classmethod
    def create_example(cls, name: str = "note") -> "Schema":
        """
        Create an example type definition.

        Args:
            name: Type name

        Returns:
            Example schema
        """
        return cls(
            name=name,
            description=f"Example {name} type",
            fields={
                "title": create_field("title", "string", constraints=FieldConstraints(required=True)),
                "created": create_field("created", "datetime"),
                "tags": create_field("tags", "tags"),
                "status": create_field("status", "enum", options=["draft", "published"]),
            },
            path_patterns=[f"{name}s/**/*.md"],
        )
