"""Tests for validation."""

import pytest
from pathlib import Path

from pymdbase.core.collection import Collection
from pymdbase.core.errors import ValidationError, ValidationErrorDetail
from pymdbase.types.schema import Schema
from pymdbase.types.fields import FieldConstraints, create_field


class TestValidation:
    """Tests for validation."""

    def test_validate_required_field(self, tmp_path):
        """Test validation of required fields."""
        collection = Collection.create(
            root=tmp_path,
            name="Test",
            example_type="note",
        )

        # Update schema to require title
        schema = collection.registry.get_schema("note")
        schema.fields["title"].constraints.required = True

        # Create valid document
        doc = collection.create_document(
            path=Path("valid.md"),
            frontmatter={"title": "Test"},
            type_name="note",
        )

        errors = collection.validate(Path("valid.md"))
        assert len(errors) == 0

    def test_validate_missing_required(self, tmp_path):
        """Test validation catches missing required field during create."""
        collection = Collection.create(
            root=tmp_path,
            name="Test",
            example_type="note",
        )

        # Update schema to require title
        schema = collection.registry.get_schema("note")
        schema.fields["title"].constraints.required = True

        # Attempt to create document without title should raise ValidationError
        with pytest.raises(ValidationError) as exc_info:
            collection.create_document(
                path=Path("invalid.md"),
                frontmatter={},
                type_name="note",
            )

        assert exc_info.value.errors[0].code == "missing_required"

    def test_validate_type_mismatch(self, tmp_path):
        """Test validation catches type mismatch during create."""
        collection = Collection.create(
            root=tmp_path,
            name="Test",
        )

        # Create type with integer field
        schema = Schema(
            name="counter",
            fields={
                "count": create_field("count", "integer"),
            },
        )
        collection.registry.register_type(schema)
        schema.save(tmp_path / "_types" / "counter.yaml")

        # Attempt to create document with string instead of integer should raise ValidationError
        with pytest.raises(ValidationError) as exc_info:
            collection.create_document(
                path=Path("counter.md"),
                frontmatter={"count": "not a number"},
                type_name="counter",
            )

        assert exc_info.value.errors[0].code == "type_mismatch"

    def test_validate_all(self, tmp_path):
        """Test validating all documents."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(path=Path("doc1.md"))
        collection.create_document(path=Path("doc2.md"))

        report = collection.validate_all()

        assert report.total == 2

    def test_validate_untyped_document(self, tmp_path):
        """Test validating document without type."""
        collection = Collection.create(root=tmp_path, name="Test")

        # Create document without type - should work fine
        collection.create_document(
            path=Path("untyped.md"),
            frontmatter={"title": "No Type"},
        )

        errors = collection.validate(Path("untyped.md"))
        # No errors because no type to validate against
        assert len(errors) == 0
