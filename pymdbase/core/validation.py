"""
Validation engine for pymdbase.

Validates documents against type schemas.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pymdbase.core.config import Config
from pymdbase.core.document import Document
from pymdbase.core.errors import ValidationErrorDetail
from pymdbase.types.registry import TypeRegistry
from pymdbase.types.schema import Schema


@dataclass
class ValidationResult:
    """
    Result of validating a single document.

    Attributes:
        path: Document path
        valid: Whether document is valid
        errors: List of validation errors
        warnings: List of validation warnings
    """
    path: Path
    valid: bool = True
    errors: List[ValidationErrorDetail] = field(default_factory=list)
    warnings: List[ValidationErrorDetail] = field(default_factory=list)

    def add_error(self, error: ValidationErrorDetail) -> None:
        """Add a validation error."""
        self.errors.append(error)
        self.valid = False

    def add_warning(self, warning: ValidationErrorDetail) -> None:
        """Add a validation warning."""
        self.warnings.append(warning)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "path": str(self.path),
            "valid": self.valid,
            "errors": [e.to_dict() for e in self.errors],
            "warnings": [w.to_dict() for w in self.warnings],
        }


@dataclass
class ValidationReport:
    """
    Report from validating multiple documents.

    Attributes:
        results: List of validation results
        total: Total documents validated
        valid_count: Number of valid documents
        invalid_count: Number of invalid documents
    """
    results: List[ValidationResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def valid_count(self) -> int:
        return sum(1 for r in self.results if r.valid)

    @property
    def invalid_count(self) -> int:
        return sum(1 for r in self.results if not r.valid)

    @property
    def all_valid(self) -> bool:
        return all(r.valid for r in self.results)

    def add_result(self, result: ValidationResult) -> None:
        """Add a validation result."""
        self.results.append(result)

    def get_errors(self) -> List[Tuple[Path, ValidationErrorDetail]]:
        """Get all errors as (path, error) tuples."""
        errors = []
        for result in self.results:
            for error in result.errors:
                errors.append((result.path, error))
        return errors

    def get_warnings(self) -> List[Tuple[Path, ValidationErrorDetail]]:
        """Get all warnings as (path, warning) tuples."""
        warnings = []
        for result in self.results:
            for warning in result.warnings:
                warnings.append((result.path, warning))
        return warnings

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total": self.total,
            "valid": self.valid_count,
            "invalid": self.invalid_count,
            "all_valid": self.all_valid,
            "results": [r.to_dict() for r in self.results],
        }


class ValidationEngine:
    """
    Validates documents against type schemas.

    Supports different strictness levels:
    - off: No validation
    - warn: Validation warnings only
    - error: Validation errors (strict)
    """

    def __init__(
        self,
        registry: TypeRegistry,
        strictness: str = "error",
    ):
        """
        Initialize validation engine.

        Args:
            registry: Type registry
            strictness: Validation strictness level
        """
        self.registry = registry
        self.strictness = strictness

    def validate_document(
        self,
        doc: Document,
        schema: Optional[Schema] = None,
    ) -> ValidationResult:
        """
        Validate a single document.

        Args:
            doc: Document to validate
            schema: Schema to validate against (auto-detected if None)

        Returns:
            ValidationResult
        """
        result = ValidationResult(path=doc.path)

        # Get schema
        if schema is None:
            type_name = self.registry.match_type(doc)
            if type_name is None:
                # No matching type, no validation
                return result

            try:
                schema = self.registry.get_schema(type_name)
            except Exception:
                # Unknown type, no validation
                return result

        # Validate against schema
        errors = schema.validate(doc)

        for error in errors:
            if error.code == "unknown_field":
                # Handle unknown fields based on strictness
                effective_strictness = schema.strictness
                if effective_strictness == "warn":
                    result.add_warning(error)
                elif effective_strictness == "strict":
                    result.add_error(error)
            else:
                result.add_error(error)

        return result

    def validate_documents(
        self,
        documents: List[Document],
    ) -> ValidationReport:
        """
        Validate multiple documents.

        Args:
            documents: Documents to validate

        Returns:
            ValidationReport
        """
        report = ValidationReport()

        for doc in documents:
            result = self.validate_document(doc)
            report.add_result(result)

        return report

    def validate_collection(
        self,
        collection: "Collection",
        paths: Optional[List[Path]] = None,
    ) -> ValidationReport:
        """
        Validate all or selected documents in a collection.

        Args:
            collection: Collection to validate
            paths: Optional specific paths to validate

        Returns:
            ValidationReport
        """
        if paths:
            documents = [collection.read(p) for p in paths]
        else:
            documents = collection.load_all()

        return self.validate_documents(documents)


# Note: Collection is imported at runtime to avoid circular imports
