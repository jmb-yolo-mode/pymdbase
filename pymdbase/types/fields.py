"""
Field type implementations for pymdbase.

Implements all 12 field types from the MDBase specification.
"""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Any, Dict, List, Optional, Pattern, Tuple, Type, Union

from pymdbase.core.errors import ValidationErrorDetail
from pymdbase.utils.date_time import parse_date, parse_datetime, parse_time


@dataclass
class FieldConstraints:
    """Common constraints for fields."""
    required: bool = False
    default: Any = None
    description: Optional[str] = None
    deprecated: bool = False
    replacement: Optional[str] = None  # For deprecated fields


class Field(ABC):
    """
    Base class for field types.

    All field types must implement validate() and parse() methods.
    """

    type_name: str = "field"
    python_type: Type = object

    def __init__(
        self,
        name: str,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        self.name = name
        self.constraints = constraints or FieldConstraints()
        self.extra = kwargs

    @abstractmethod
    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        """
        Validate a value against this field type.

        Args:
            value: Value to validate

        Returns:
            List of validation errors (empty if valid)
        """
        pass

    @abstractmethod
    def parse(self, value: Any) -> Any:
        """
        Parse and coerce value to correct type.

        Args:
            value: Value to parse

        Returns:
            Parsed value
        """
        pass

    def is_missing(self, value: Any) -> bool:
        """Check if value is missing (None or absent)."""
        return value is None

    def to_dict(self) -> Dict[str, Any]:
        """Convert field definition to dictionary."""
        result = {
            "name": self.name,
            "type": self.type_name,
            "required": self.constraints.required,
        }
        if self.constraints.default is not None:
            result["default"] = self.constraints.default
        if self.constraints.description:
            result["description"] = self.constraints.description
        if self.constraints.deprecated:
            result["deprecated"] = True
            if self.constraints.replacement:
                result["replacement"] = self.constraints.replacement
        result.update(self.extra)
        return result


class StringField(Field):
    """String field type."""

    type_name = "string"
    python_type = str

    def __init__(
        self,
        name: str,
        min_length: Optional[int] = None,
        max_length: Optional[int] = None,
        pattern: Optional[str] = None,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.min_length = min_length
        self.max_length = max_length
        self.pattern: Optional[Pattern] = re.compile(pattern) if pattern else None
        self.pattern_str = pattern

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, str):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected string, got {type(value).__name__}",
                context={"expected": "string", "actual": type(value).__name__},
            ))
            return errors

        if self.min_length is not None and len(value) < self.min_length:
            errors.append(ValidationErrorDetail(
                code="string_too_short",
                field=self.name,
                message=f"String length {len(value)} is less than minimum {self.min_length}",
                context={"min_length": self.min_length, "actual": len(value)},
            ))

        if self.max_length is not None and len(value) > self.max_length:
            errors.append(ValidationErrorDetail(
                code="string_too_long",
                field=self.name,
                message=f"String length {len(value)} exceeds maximum {self.max_length}",
                context={"max_length": self.max_length, "actual": len(value)},
            ))

        if self.pattern and not self.pattern.match(value):
            errors.append(ValidationErrorDetail(
                code="pattern_mismatch",
                field=self.name,
                message=f"Value does not match pattern '{self.pattern_str}'",
                context={"pattern": self.pattern_str, "value": value},
            ))

        return errors

    def parse(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value)

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.min_length is not None:
            result["min_length"] = self.min_length
        if self.max_length is not None:
            result["max_length"] = self.max_length
        if self.pattern_str:
            result["pattern"] = self.pattern_str
        return result


class IntegerField(Field):
    """Integer field type."""

    type_name = "integer"
    python_type = int

    def __init__(
        self,
        name: str,
        min_value: Optional[int] = None,
        max_value: Optional[int] = None,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.min_value = min_value
        self.max_value = max_value

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if isinstance(value, bool):  # bool is subclass of int
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message="Expected integer, got boolean",
                context={"expected": "integer", "actual": "boolean"},
            ))
            return errors

        if isinstance(value, float) and not value.is_integer():
            errors.append(ValidationErrorDetail(
                code="not_integer",
                field=self.name,
                message=f"Expected integer, got float {value}",
                context={"expected": "integer", "actual": value},
            ))
            return errors

        if not isinstance(value, (int, float)):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected integer, got {type(value).__name__}",
                context={"expected": "integer", "actual": type(value).__name__},
            ))
            return errors

        int_value = int(value)

        if self.min_value is not None and int_value < self.min_value:
            errors.append(ValidationErrorDetail(
                code="number_too_small",
                field=self.name,
                message=f"Value {int_value} is less than minimum {self.min_value}",
                context={"min": self.min_value, "actual": int_value},
            ))

        if self.max_value is not None and int_value > self.max_value:
            errors.append(ValidationErrorDetail(
                code="number_too_large",
                field=self.name,
                message=f"Value {int_value} exceeds maximum {self.max_value}",
                context={"max": self.max_value, "actual": int_value},
            ))

        return errors

    def parse(self, value: Any) -> Optional[int]:
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.min_value is not None:
            result["min"] = self.min_value
        if self.max_value is not None:
            result["max"] = self.max_value
        return result


class NumberField(Field):
    """Number (float) field type."""

    type_name = "number"
    python_type = float

    def __init__(
        self,
        name: str,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.min_value = min_value
        self.max_value = max_value

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, (int, float)):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected number, got {type(value).__name__}",
                context={"expected": "number", "actual": type(value).__name__},
            ))
            return errors

        num_value = float(value)

        if self.min_value is not None and num_value < self.min_value:
            errors.append(ValidationErrorDetail(
                code="number_too_small",
                field=self.name,
                message=f"Value {num_value} is less than minimum {self.min_value}",
                context={"min": self.min_value, "actual": num_value},
            ))

        if self.max_value is not None and num_value > self.max_value:
            errors.append(ValidationErrorDetail(
                code="number_too_large",
                field=self.name,
                message=f"Value {num_value} exceeds maximum {self.max_value}",
                context={"max": self.max_value, "actual": num_value},
            ))

        return errors

    def parse(self, value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.min_value is not None:
            result["min"] = self.min_value
        if self.max_value is not None:
            result["max"] = self.max_value
        return result


class BooleanField(Field):
    """Boolean field type."""

    type_name = "boolean"
    python_type = bool

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, bool):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected boolean, got {type(value).__name__}",
                context={"expected": "boolean", "actual": type(value).__name__},
            ))

        return errors

    def parse(self, value: Any) -> Optional[bool]:
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            if value.lower() in ("true", "yes", "1"):
                return True
            if value.lower() in ("false", "no", "0"):
                return False
        if isinstance(value, (int, float)):
            return bool(value)
        return None


class DateField(Field):
    """Date field type."""

    type_name = "date"
    python_type = date

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, (date, str)):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected date, got {type(value).__name__}",
                context={"expected": "date", "actual": type(value).__name__},
            ))
            return errors

        if isinstance(value, str):
            try:
                parse_date(value)
            except Exception:
                errors.append(ValidationErrorDetail(
                    code="invalid_date",
                    field=self.name,
                    message=f"Cannot parse '{value}' as date",
                    context={"value": value},
                ))

        return errors

    def parse(self, value: Any) -> Optional[date]:
        if value is None:
            return None
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if isinstance(value, datetime):
            return value.date()
        try:
            return parse_date(value)
        except Exception:
            return None


class DateTimeField(Field):
    """DateTime field type."""

    type_name = "datetime"
    python_type = datetime

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, (datetime, date, str)):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected datetime, got {type(value).__name__}",
                context={"expected": "datetime", "actual": type(value).__name__},
            ))
            return errors

        if isinstance(value, str):
            try:
                parse_datetime(value)
            except Exception:
                errors.append(ValidationErrorDetail(
                    code="invalid_datetime",
                    field=self.name,
                    message=f"Cannot parse '{value}' as datetime",
                    context={"value": value},
                ))

        return errors

    def parse(self, value: Any) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, date):
            return datetime.combine(value, time(0, 0, 0))
        try:
            return parse_datetime(value)
        except Exception:
            return None


class TimeField(Field):
    """Time field type."""

    type_name = "time"
    python_type = time

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, (time, str)):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected time, got {type(value).__name__}",
                context={"expected": "time", "actual": type(value).__name__},
            ))
            return errors

        if isinstance(value, str):
            try:
                parse_time(value)
            except Exception:
                errors.append(ValidationErrorDetail(
                    code="invalid_time",
                    field=self.name,
                    message=f"Cannot parse '{value}' as time",
                    context={"value": value},
                ))

        return errors

    def parse(self, value: Any) -> Optional[time]:
        if value is None:
            return None
        if isinstance(value, time):
            return value
        try:
            return parse_time(value)
        except Exception:
            return None


class EnumField(Field):
    """Enum field type."""

    type_name = "enum"
    python_type = str

    def __init__(
        self,
        name: str,
        options: List[str],
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.options = options

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        str_value = str(value) if not isinstance(value, str) else value

        if str_value not in self.options:
            errors.append(ValidationErrorDetail(
                code="invalid_enum",
                field=self.name,
                message=f"Value '{str_value}' not in allowed options",
                context={"allowed": self.options, "actual": str_value},
            ))

        return errors

    def parse(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value)

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        result["options"] = self.options
        return result


class ListField(Field):
    """List field type."""

    type_name = "list"
    python_type = list

    def __init__(
        self,
        name: str,
        item_type: Optional[str] = None,
        min_items: Optional[int] = None,
        max_items: Optional[int] = None,
        unique: bool = False,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.item_type = item_type
        self.min_items = min_items
        self.max_items = max_items
        self.unique = unique

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, list):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected list, got {type(value).__name__}",
                context={"expected": "list", "actual": type(value).__name__},
            ))
            return errors

        if self.min_items is not None and len(value) < self.min_items:
            errors.append(ValidationErrorDetail(
                code="list_too_short",
                field=self.name,
                message=f"List has {len(value)} items, minimum is {self.min_items}",
                context={"min_items": self.min_items, "actual": len(value)},
            ))

        if self.max_items is not None and len(value) > self.max_items:
            errors.append(ValidationErrorDetail(
                code="list_too_long",
                field=self.name,
                message=f"List has {len(value)} items, maximum is {self.max_items}",
                context={"max_items": self.max_items, "actual": len(value)},
            ))

        if self.unique:
            seen = []
            duplicates = []
            for item in value:
                if item in seen and item not in duplicates:
                    duplicates.append(item)
                seen.append(item)
            if duplicates:
                errors.append(ValidationErrorDetail(
                    code="list_duplicate",
                    field=self.name,
                    message=f"List contains duplicate values: {duplicates}",
                    context={"duplicates": duplicates},
                ))

        return errors

    def parse(self, value: Any) -> Optional[List[Any]]:
        if value is None:
            return None
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            # Try to parse as JSON-like array
            if value.startswith("[") and value.endswith("]"):
                import json
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    pass
            # Fall back to comma-separated
            return [item.strip() for item in value.split(",")]
        return [value]

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.item_type:
            result["item_type"] = self.item_type
        if self.min_items is not None:
            result["min_items"] = self.min_items
        if self.max_items is not None:
            result["max_items"] = self.max_items
        if self.unique:
            result["unique"] = True
        return result


class ObjectField(Field):
    """Object (dict) field type."""

    type_name = "object"
    python_type = dict

    def __init__(
        self,
        name: str,
        properties: Optional[Dict[str, "Field"]] = None,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.properties = properties or {}

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, dict):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected object, got {type(value).__name__}",
                context={"expected": "object", "actual": type(value).__name__},
            ))
            return errors

        # Validate nested properties
        for prop_name, prop_field in self.properties.items():
            prop_value = value.get(prop_name)
            prop_errors = prop_field.validate(prop_value)
            for err in prop_errors:
                err.field = f"{self.name}.{err.field}"
                errors.append(err)

        return errors

    def parse(self, value: Any) -> Optional[Dict[str, Any]]:
        if value is None:
            return None
        if isinstance(value, dict):
            return value
        return None

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.properties:
            result["properties"] = {
                k: v.to_dict() for k, v in self.properties.items()
            }
        return result


class LinkField(Field):
    """Link field type."""

    type_name = "link"
    python_type = str

    def __init__(
        self,
        name: str,
        target_type: Optional[str] = None,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.target_type = target_type

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, str):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected link string, got {type(value).__name__}",
                context={"expected": "link", "actual": type(value).__name__},
            ))

        # Note: Link resolution validation happens at collection level
        # because it requires access to the full collection

        return errors

    def parse(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        return str(value)

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.target_type:
            result["target_type"] = self.target_type
        return result


class TagsField(Field):
    """Tags field type (alias for list of strings)."""

    type_name = "tags"
    python_type = list

    def __init__(
        self,
        name: str,
        min_items: Optional[int] = None,
        max_items: Optional[int] = None,
        constraints: Optional[FieldConstraints] = None,
        **kwargs,
    ):
        super().__init__(name, constraints, **kwargs)
        self.min_items = min_items
        self.max_items = max_items

    def validate(self, value: Any) -> List[ValidationErrorDetail]:
        errors = []

        if self.is_missing(value):
            if self.constraints.required:
                errors.append(ValidationErrorDetail(
                    code="missing_required",
                    field=self.name,
                    message=f"Field '{self.name}' is required",
                ))
            return errors

        if not isinstance(value, list):
            errors.append(ValidationErrorDetail(
                code="type_mismatch",
                field=self.name,
                message=f"Expected tags (list), got {type(value).__name__}",
                context={"expected": "list", "actual": type(value).__name__},
            ))
            return errors

        # Validate all items are strings
        for i, item in enumerate(value):
            if not isinstance(item, str):
                errors.append(ValidationErrorDetail(
                    code="list_item_invalid",
                    field=self.name,
                    message=f"Tag at index {i} is not a string",
                    context={"index": i, "expected": "string", "actual": type(item).__name__},
                ))

        if self.min_items is not None and len(value) < self.min_items:
            errors.append(ValidationErrorDetail(
                code="list_too_short",
                field=self.name,
                message=f"Tags list has {len(value)} items, minimum is {self.min_items}",
                context={"min_items": self.min_items, "actual": len(value)},
            ))

        if self.max_items is not None and len(value) > self.max_items:
            errors.append(ValidationErrorDetail(
                code="list_too_long",
                field=self.name,
                message=f"Tags list has {len(value)} items, maximum is {self.max_items}",
                context={"max_items": self.max_items, "actual": len(value)},
            ))

        return errors

    def parse(self, value: Any) -> Optional[List[str]]:
        if value is None:
            return None
        if isinstance(value, list):
            return [str(item) for item in value]
        if isinstance(value, str):
            if value.startswith("[") and value.endswith("]"):
                import json
                try:
                    return [str(item) for item in json.loads(value)]
                except json.JSONDecodeError:
                    pass
            return [item.strip() for item in value.split(",")]
        return [str(value)]

    def to_dict(self) -> Dict[str, Any]:
        result = super().to_dict()
        if self.min_items is not None:
            result["min_items"] = self.min_items
        if self.max_items is not None:
            result["max_items"] = self.max_items
        return result


# Mapping from type names to field classes
FIELD_TYPES: Dict[str, Type[Field]] = {
    "string": StringField,
    "integer": IntegerField,
    "number": NumberField,
    "boolean": BooleanField,
    "date": DateField,
    "datetime": DateTimeField,
    "time": TimeField,
    "enum": EnumField,
    "list": ListField,
    "object": ObjectField,
    "link": LinkField,
    "tags": TagsField,
}


def create_field(name: str, type_name: str, **kwargs) -> Field:
    """
    Factory function to create a field by type name.

    Args:
        name: Field name
        type_name: Type name (string, integer, etc.)
        **kwargs: Additional field options

    Returns:
        Field instance

    Raises:
        ValueError: If type name is unknown
    """
    if type_name not in FIELD_TYPES:
        raise ValueError(f"Unknown field type: {type_name}")

    field_class = FIELD_TYPES[type_name]
    return field_class(name, **kwargs)
