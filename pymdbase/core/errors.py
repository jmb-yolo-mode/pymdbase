"""
Error classes for pymdbase.

Implements all standardized error codes from ERROR_CODES.md.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class MDBaseError(Exception):
    """Base exception with error code."""

    code: str = "unknown_error"
    exit_code: int = 1

    def __init__(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.context = context or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for JSON output."""
        return {
            "error": True,
            "code": self.code,
            "message": self.message,
            "context": self.context,
        }

    def __str__(self) -> str:
        if self.context:
            ctx_str = ", ".join(f"{k}={v!r}" for k, v in self.context.items())
            return f"{self.code}: {self.message} ({ctx_str})"
        return f"{self.code}: {self.message}"


# ============================================================================
# Validation Errors (Field-Level) - Category 1
# ============================================================================

@dataclass
class ValidationErrorDetail:
    """A single validation error for a field."""
    code: str
    field: str
    message: str
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "field": self.field,
            "message": self.message,
            "context": self.context,
        }


class ValidationError(MDBaseError):
    """Document validation failed."""

    code = "validation_failed"
    exit_code = 2

    def __init__(
        self,
        path: str,
        errors: List[ValidationErrorDetail],
    ):
        self.path = path
        self.errors = errors
        message = f"Validation failed for {path} with {len(errors)} error(s)"
        super().__init__(message, {"path": path, "errors": [e.to_dict() for e in errors]})


class MissingRequiredError(MDBaseError):
    """Required field is absent or explicitly null."""
    code = "missing_required"
    exit_code = 2


class TypeMismatchError(MDBaseError):
    """Value doesn't match declared field type."""
    code = "type_mismatch"
    exit_code = 2


class ConstraintViolationError(MDBaseError):
    """Value violates field constraints."""
    code = "constraint_violation"
    exit_code = 2


class InvalidEnumError(MDBaseError):
    """Value not in enum's allowed options."""
    code = "invalid_enum"
    exit_code = 2


class UnknownFieldError(MDBaseError):
    """Field not in schema (strict mode only)."""
    code = "unknown_field"
    exit_code = 2


class DeprecatedFieldError(MDBaseError):
    """Field marked as deprecated in schema."""
    code = "deprecated_field"
    exit_code = 2


class DuplicateIdError(MDBaseError):
    """id_field value is not unique across collection."""
    code = "duplicate_id"
    exit_code = 2


class DuplicateValueError(MDBaseError):
    """Field violates cross-file unique constraint."""
    code = "duplicate_value"
    exit_code = 2


# ============================================================================
# List Field Errors - Category 2
# ============================================================================

class ListTooShortError(MDBaseError):
    """List has fewer items than min_items."""
    code = "list_too_short"
    exit_code = 2


class ListTooLongError(MDBaseError):
    """List has more items than max_items."""
    code = "list_too_long"
    exit_code = 2


class ListDuplicateError(MDBaseError):
    """List contains duplicates when unique=true."""
    code = "list_duplicate"
    exit_code = 2


class ListItemInvalidError(MDBaseError):
    """List item fails item schema validation."""
    code = "list_item_invalid"
    exit_code = 2


# ============================================================================
# String Field Errors - Category 3
# ============================================================================

class StringTooShortError(MDBaseError):
    """String shorter than min_length."""
    code = "string_too_short"
    exit_code = 2


class StringTooLongError(MDBaseError):
    """String longer than max_length."""
    code = "string_too_long"
    exit_code = 2


class PatternMismatchError(MDBaseError):
    """String doesn't match regex pattern."""
    code = "pattern_mismatch"
    exit_code = 2


# ============================================================================
# Number Field Errors - Category 4
# ============================================================================

class NumberTooSmallError(MDBaseError):
    """Number below minimum constraint."""
    code = "number_too_small"
    exit_code = 2


class NumberTooLargeError(MDBaseError):
    """Number above maximum constraint."""
    code = "number_too_large"
    exit_code = 2


class NotIntegerError(MDBaseError):
    """Float provided for integer field."""
    code = "not_integer"
    exit_code = 2


# ============================================================================
# Link Field Errors - Category 5
# ============================================================================

class InvalidLinkError(MDBaseError):
    """Link syntax cannot be parsed."""
    code = "invalid_link"
    exit_code = 2


class LinkNotFoundError(MDBaseError):
    """Link target doesn't exist in collection."""
    code = "link_not_found"
    exit_code = 2


class LinkWrongTypeError(MDBaseError):
    """Link target has wrong type."""
    code = "link_wrong_type"
    exit_code = 2


class AmbiguousLinkError(MDBaseError):
    """Simple-name link matches multiple files."""
    code = "ambiguous_link"
    exit_code = 2


# ============================================================================
# Date/Time Field Errors - Category 6
# ============================================================================

class InvalidDateError(MDBaseError):
    """Cannot parse value as date."""
    code = "invalid_date"
    exit_code = 2


class InvalidDatetimeError(MDBaseError):
    """Cannot parse value as datetime."""
    code = "invalid_datetime"
    exit_code = 2


class InvalidTimeError(MDBaseError):
    """Cannot parse value as time."""
    code = "invalid_time"
    exit_code = 2


# ============================================================================
# Type System Errors - Category 7
# ============================================================================

class UnknownTypeError(MDBaseError):
    """Referenced type name not defined."""
    code = "unknown_type"
    exit_code = 1


class CircularInheritanceError(MDBaseError):
    """Type inheritance forms a cycle."""
    code = "circular_inheritance"
    exit_code = 1


class MissingParentTypeError(MDBaseError):
    """Parent type in extends doesn't exist."""
    code = "missing_parent_type"
    exit_code = 1


class TypeConflictError(MDBaseError):
    """Multi-type document has incompatible field definitions."""
    code = "type_conflict"
    exit_code = 1


class InvalidTypeDefinitionError(MDBaseError):
    """Type definition file has invalid schema."""
    code = "invalid_type_definition"
    exit_code = 1


class CircularComputedError(MDBaseError):
    """Computed fields have circular dependency."""
    code = "circular_computed"
    exit_code = 1


# ============================================================================
# Operation Errors - Category 8
# ============================================================================

class FileNotFoundError_(MDBaseError):
    """Specified file doesn't exist."""
    code = "file_not_found"
    exit_code = 4


class PathConflictError(MDBaseError):
    """File already exists at target path."""
    code = "path_conflict"
    exit_code = 1


class PathRequiredError(MDBaseError):
    """Cannot determine file path for operation."""
    code = "path_required"
    exit_code = 1


class InvalidPathError(MDBaseError):
    """Path is malformed or invalid."""
    code = "invalid_path"
    exit_code = 1


class InvalidFrontmatterError(MDBaseError):
    """YAML frontmatter cannot be parsed."""
    code = "invalid_frontmatter"
    exit_code = 1


class InvalidRequestError(MDBaseError):
    """Operation missing required parameters."""
    code = "invalid_request"
    exit_code = 1


class InvalidMigrationError(MDBaseError):
    """Migration manifest malformed."""
    code = "invalid_migration"
    exit_code = 1


class MigrationFailedError(MDBaseError):
    """Migration step fails during execution."""
    code = "migration_failed"
    exit_code = 1


class PermissionDeniedError(MDBaseError):
    """Filesystem permission error."""
    code = "permission_denied"
    exit_code = 5


class ConcurrentModificationError(MDBaseError):
    """File modified by another process during operation."""
    code = "concurrent_modification"
    exit_code = 1


class PathTraversalError(MDBaseError):
    """Path resolution would escape collection root."""
    code = "path_traversal"
    exit_code = 1


class MatchFailedError(MDBaseError):
    """Created document doesn't match its type rules."""
    code = "match_failed"
    exit_code = 1


class RenameRefUpdateFailedError(MDBaseError):
    """Reference update fails during rename."""
    code = "rename_ref_update_failed"
    exit_code = 1


# ============================================================================
# Configuration Errors - Category 9
# ============================================================================

class InvalidConfigError(MDBaseError):
    """mdbase.yaml file is malformed."""
    code = "invalid_config"
    exit_code = 3


class MissingConfigError(MDBaseError):
    """No mdbase.yaml found in collection root."""
    code = "missing_config"
    exit_code = 3


class UnsupportedVersionError(MDBaseError):
    """spec_version not supported by this implementation."""
    code = "unsupported_version"
    exit_code = 3


class CollectionNotFoundError(MDBaseError):
    """Collection not found or invalid."""
    code = "collection_not_found"
    exit_code = 3


# ============================================================================
# Expression Errors - Category 10
# ============================================================================

class InvalidExpressionError(MDBaseError):
    """Query expression has syntax error."""
    code = "invalid_expression"
    exit_code = 1


class UnknownFunctionError(MDBaseError):
    """Function doesn't exist in expression."""
    code = "unknown_function"
    exit_code = 1


class WrongArgumentCountError(MDBaseError):
    """Function called with wrong number of arguments."""
    code = "wrong_argument_count"
    exit_code = 1


class ExpressionTypeError(MDBaseError):
    """Type error during expression evaluation."""
    code = "type_error"
    exit_code = 1


class ExpressionDepthExceededError(MDBaseError):
    """Expression nesting exceeds maximum depth."""
    code = "expression_depth_exceeded"
    exit_code = 1


# ============================================================================
# Formula Errors - Category 11
# ============================================================================

class CircularFormulaError(MDBaseError):
    """Formula references form a cycle."""
    code = "circular_formula"
    exit_code = 1


class InvalidFormulaError(MDBaseError):
    """Formula expression is syntactically invalid."""
    code = "invalid_formula"
    exit_code = 1


class FormulaEvaluationError(MDBaseError):
    """Runtime error while evaluating formula."""
    code = "formula_evaluation_error"
    exit_code = 1
