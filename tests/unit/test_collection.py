"""Tests for collection management."""

import pytest
from pathlib import Path

from pymdbase.core.collection import Collection
from pymdbase.core.config import Config


class TestCollection:
    """Tests for Collection class."""

    def test_create_collection(self, tmp_path):
        """Test creating a new collection."""
        collection = Collection.create(
            root=tmp_path,
            name="Test Collection",
            description="Test description",
        )

        assert collection.config.name == "Test Collection"
        assert (tmp_path / "mdbase.yaml").exists()
        assert (tmp_path / "_types").exists()

    def test_create_collection_with_example_type(self, tmp_path):
        """Test creating collection with example type."""
        collection = Collection.create(
            root=tmp_path,
            name="Test",
            example_type="note",
        )

        assert (tmp_path / "_types" / "note.yaml").exists()

    def test_load_collection(self, tmp_path):
        """Test loading existing collection."""
        # Create first
        Collection.create(root=tmp_path, name="Test")

        # Load again
        collection = Collection(tmp_path)

        assert collection.config.name == "Test"

    def test_find_collection(self, tmp_path):
        """Test finding collection."""
        # Create collection
        Collection.create(root=tmp_path, name="Test")

        # Find from subdirectory
        subdir = tmp_path / "notes" / "deep"
        subdir.mkdir(parents=True)

        found = Collection.find(subdir)
        assert found is not None
        assert found.root == tmp_path

    def test_create_document(self, tmp_path):
        """Test creating a document."""
        collection = Collection.create(root=tmp_path, name="Test")

        doc = collection.create_document(
            path=Path("test.md"),
            frontmatter={"title": "Test Doc"},
            body="Content",
        )

        assert doc.path == Path("test.md")
        assert doc.frontmatter["title"] == "Test Doc"
        assert (tmp_path / "test.md").exists()

    def test_read_document(self, tmp_path):
        """Test reading a document."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(
            path=Path("test.md"),
            frontmatter={"title": "Test"},
            body="Content",
        )

        doc = collection.read(Path("test.md"))

        assert doc.frontmatter["title"] == "Test"
        assert doc.body == "Content"

    def test_update_document(self, tmp_path):
        """Test updating a document."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(
            path=Path("test.md"),
            frontmatter={"title": "Original"},
            body="Original body",
        )

        doc = collection.update(
            path=Path("test.md"),
            updates={"title": "Updated"},
        )

        assert doc.frontmatter["title"] == "Updated"

    def test_update_body(self, tmp_path):
        """Test updating document body."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(
            path=Path("test.md"),
            frontmatter={},
            body="Original",
        )

        doc = collection.update(
            path=Path("test.md"),
            body="New body",
        )

        assert doc.body == "New body"

    def test_delete_document(self, tmp_path):
        """Test deleting a document."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(path=Path("test.md"))

        collection.delete(Path("test.md"))

        assert not (tmp_path / "test.md").exists()

    def test_rename_document(self, tmp_path):
        """Test renaming a document."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(
            path=Path("old.md"),
            frontmatter={"title": "Test"},
        )

        doc = collection.rename(Path("old.md"), Path("new.md"))

        assert doc.path == Path("new.md")
        assert not (tmp_path / "old.md").exists()
        assert (tmp_path / "new.md").exists()

    def test_load_all(self, tmp_path):
        """Test loading all documents."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(path=Path("doc1.md"))
        collection.create_document(path=Path("doc2.md"))

        docs = list(collection.load_all())

        assert len(docs) == 2

    def test_query_basic(self, tmp_path):
        """Test basic query."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(path=Path("doc1.md"), frontmatter={"status": "draft"})
        collection.create_document(path=Path("doc2.md"), frontmatter={"status": "published"})

        docs = collection.query()

        assert len(docs) == 2

    def test_query_with_limit(self, tmp_path):
        """Test query with limit."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(path=Path("doc1.md"))
        collection.create_document(path=Path("doc2.md"))
        collection.create_document(path=Path("doc3.md"))

        docs = collection.query(limit=2)

        assert len(docs) == 2

    def test_get_stats(self, tmp_path):
        """Test getting collection stats."""
        collection = Collection.create(root=tmp_path, name="Test")
        collection.create_document(path=Path("doc1.md"))
        collection.create_document(path=Path("doc2.md"))

        stats = collection.get_stats()

        assert stats["total_documents"] == 2
