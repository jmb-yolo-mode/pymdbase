"""Tests for document model."""

import pytest
from datetime import date, datetime
from pathlib import Path

from pymdbase.core.document import Document, FileMetadata, Link


class TestFileMetadata:
    """Tests for FileMetadata."""

    def test_from_path(self, tmp_path):
        """Test creating metadata from path."""
        test_file = tmp_path / "test.md"
        test_file.write_text("content")

        metadata = FileMetadata.from_path(test_file)

        assert metadata.size == 7
        assert metadata.mtime > 0

    def test_is_fresh(self, tmp_path):
        """Test freshness check."""
        test_file = tmp_path / "test.md"
        test_file.write_text("content")

        metadata = FileMetadata.from_path(test_file)
        assert metadata.is_fresh(test_file) is True

        # Modify file
        test_file.write_text("new content")
        assert metadata.is_fresh(test_file) is False


class TestLink:
    """Tests for Link."""

    def test_wikilink(self):
        """Test wikilink creation."""
        link = Link(
            raw="[[Target]]",
            target="Target",
            link_type="wikilink",
        )
        assert link.target == "Target"
        assert link.display is None

    def test_wikilink_with_display(self):
        """Test wikilink with display text."""
        link = Link(
            raw="[[Target|Display]]",
            target="Target",
            display="Display",
            link_type="wikilink",
        )
        assert link.display == "Display"

    def test_to_dict(self):
        """Test conversion to dict."""
        link = Link(
            raw="[[Target]]",
            target="Target",
            link_type="wikilink",
        )
        d = link.to_dict()
        assert d["target"] == "Target"
        assert d["link_type"] == "wikilink"


class TestDocument:
    """Tests for Document."""

    def test_basic_document(self):
        """Test basic document creation."""
        doc = Document(
            path=Path("notes/test.md"),
            frontmatter={"title": "Test"},
            body="Content",
        )
        assert doc.path == Path("notes/test.md")
        assert doc.frontmatter["title"] == "Test"
        assert doc.body == "Content"

    def test_get_field(self):
        """Test field access."""
        doc = Document(
            path=Path("test.md"),
            frontmatter={"title": "Test", "nested": {"key": "value"}},
        )
        assert doc.get_field("title") == "Test"
        assert doc.get_field("nested.key") == "value"
        assert doc.get_field("missing", "default") == "default"

    def test_set_field(self):
        """Test setting fields."""
        doc = Document(
            path=Path("test.md"),
            frontmatter={},
        )
        doc.set_field("title", "New")
        assert doc.frontmatter["title"] == "New"

    def test_set_nested_field(self):
        """Test setting nested fields."""
        doc = Document(
            path=Path("test.md"),
            frontmatter={},
        )
        doc.set_field("nested.key", "value")
        assert doc.frontmatter["nested"]["key"] == "value"

    def test_has_field(self):
        """Test field presence check."""
        doc = Document(
            path=Path("test.md"),
            frontmatter={"title": "Test"},
        )
        assert doc.has_field("title") is True
        assert doc.has_field("missing") is False

    def test_to_dict(self):
        """Test conversion to dict."""
        doc = Document(
            path=Path("test.md"),
            frontmatter={"title": "Test"},
            body="Content",
            type="note",
        )
        d = doc.to_dict()
        assert d["path"] == "test.md"
        assert d["type"] == "note"
        assert "body" not in d

        d = doc.to_dict(include_body=True)
        assert d["body"] == "Content"

    def test_title_property(self):
        """Test title property."""
        doc = Document(
            path=Path("notes/my-test.md"),
            frontmatter={"title": "My Test"},
        )
        assert doc.title == "My Test"

        doc2 = Document(
            path=Path("notes/no-title.md"),
            frontmatter={},
        )
        assert doc2.title == "no-title"
