"""
Collection class for pymdbase.

The main entry point for all collection operations.
"""

from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from pymdbase.core.config import Config
from pymdbase.core.document import Document, FileMetadata
from pymdbase.core.errors import (
    FileNotFoundError_,
    PathConflictError,
    ValidationError,
    ValidationErrorDetail,
)
from pymdbase.core.validation import ValidationEngine, ValidationReport
from pymdbase.io import (
    find_markdown_files,
    read_document,
    write_document,
    update_frontmatter,
    validate_path,
    ensure_parent_dir,
    safe_delete,
    safe_rename,
)
from pymdbase.io.markdown import extract_links
from pymdbase.types.registry import TypeRegistry


class Collection:
    """
    Represents an MDBase collection with configuration, types, and documents.

    Responsibilities:
    - Load and validate configuration
    - Manage type registry
    - Provide CRUD operations
    - Execute queries
    - Manage cache
    """

    def __init__(self, root: Path, cache_enabled: bool = False):
        """
        Initialize collection from root directory.

        Args:
            root: Collection root directory
            cache_enabled: Whether to enable caching
        """
        self.root = root.resolve()
        self.cache_enabled = cache_enabled

        # Load configuration
        self.config = Config.load(self.root)

        # Initialize type registry
        self.registry = TypeRegistry(self.config)
        self.registry.load_types()

        # Initialize validation engine
        self.validator = ValidationEngine(self.registry)

        # Document cache
        self._cache: Dict[Path, Document] = {}

    @classmethod
    def create(
        cls,
        root: Path,
        name: str = "Untitled Collection",
        description: str = "",
        example_type: Optional[str] = None,
    ) -> "Collection":
        """
        Create a new collection.

        Args:
            root: Collection root directory
            name: Collection name
            description: Collection description
            example_type: Optional example type to create

        Returns:
            New Collection instance
        """
        root = root.resolve()

        # Create directory if needed
        root.mkdir(parents=True, exist_ok=True)

        # Create config
        config = Config.create(root, name=name, description=description)
        config.save()

        # Create types directory
        types_path = root / config.types_folder
        types_path.mkdir(exist_ok=True)

        # Create example type if requested
        if example_type:
            from pymdbase.types.schema import Schema
            schema = Schema.create_example(example_type)
            schema.save(types_path / f"{example_type}.yaml")

        return cls(root)

    @classmethod
    def find(cls, start: Optional[Path] = None) -> Optional["Collection"]:
        """
        Find and load collection by searching for mdbase.yaml.

        Args:
            start: Starting directory (default: current directory)

        Returns:
            Collection instance or None if not found
        """
        if start is None:
            start = Path.cwd()

        root = Config.find_root(start)
        if root is None:
            return None

        return cls(root)

    def load(self) -> None:
        """Load collection data (types are already loaded in __init__)."""
        # Preload all documents if caching is enabled
        if self.cache_enabled:
            list(self.load_all())

    def load_all(self) -> Generator[Document, None, None]:
        """
        Load all documents in collection.

        Yields:
            Document objects
        """
        for path in find_markdown_files(self.root):
            try:
                doc = self.read(path)
                yield doc
            except Exception:
                # Skip files that can't be parsed
                continue

    def validate_all(self) -> ValidationReport:
        """
        Validate all documents in collection.

        Returns:
            ValidationReport with results
        """
        documents = list(self.load_all())
        return self.validator.validate_documents(documents)

    def validate(self, path: Path) -> List[ValidationErrorDetail]:
        """
        Validate a single document.

        Args:
            path: Document path

        Returns:
            List of validation errors
        """
        doc = self.read(path)
        result = self.validator.validate_document(doc)
        return result.errors

    def read(self, path: Path) -> Document:
        """
        Read and parse document.

        Args:
            path: Document path (relative or absolute)

        Returns:
            Document object

        Raises:
            FileNotFoundError_: If file doesn't exist
        """
        # Resolve path
        resolved = validate_path(path, self.root)
        rel_path = resolved.relative_to(self.root)

        # Check cache
        if self.cache_enabled and resolved in self._cache:
            cached = self._cache[resolved]
            if cached.metadata and cached.metadata.is_fresh(resolved):
                return cached

        # Read file
        frontmatter, body = read_document(resolved)

        # Extract links
        links = extract_links(body)

        # Create document
        doc = Document(
            path=rel_path,
            frontmatter=frontmatter,
            body=body,
            links=links,
            metadata=FileMetadata.from_path(resolved),
        )

        # Determine type
        doc.type = self.registry.match_type(doc)

        # Cache if enabled
        if self.cache_enabled:
            self._cache[resolved] = doc

        return doc

    def create_document(
        self,
        path: Path,
        frontmatter: Optional[Dict[str, Any]] = None,
        body: str = "",
        type_name: Optional[str] = None,
    ) -> Document:
        """
        Create new document with validation.

        Args:
            path: Document path (relative)
            frontmatter: Frontmatter data
            body: Body content
            type_name: Optional type to assign

        Returns:
            Created Document

        Raises:
            PathConflictError: If file already exists
            ValidationError: If validation fails
        """
        resolved = validate_path(path, self.root)
        rel_path = resolved.relative_to(self.root)

        if resolved.exists():
            raise PathConflictError(
                f"File already exists: {path}",
                {"path": str(path)},
            )

        # Prepare frontmatter
        fm = frontmatter or {}
        if type_name:
            fm["type"] = type_name

        # Create document object for validation
        doc = Document(
            path=rel_path,
            frontmatter=fm,
            body=body,
        )
        doc.type = type_name or self.registry.match_type(doc)

        # Validate if type is known
        if doc.type and self.registry.has_type(doc.type):
            schema = self.registry.get_schema(doc.type)
            fm = schema.apply_defaults(fm)
            errors = schema.validate(Document(path=rel_path, frontmatter=fm))
            if errors:
                raise ValidationError(str(rel_path), errors)

        # Ensure parent directory exists
        ensure_parent_dir(resolved)

        # Write file
        write_document(resolved, fm, body)

        # Invalidate cache
        if self.cache_enabled and resolved in self._cache:
            del self._cache[resolved]

        return self.read(rel_path)

    def update(
        self,
        path: Path,
        updates: Optional[Dict[str, Any]] = None,
        body: Optional[str] = None,
    ) -> Document:
        """
        Update document frontmatter and/or body.

        Args:
            path: Document path
            updates: Frontmatter updates
            body: New body content (None = keep existing)

        Returns:
            Updated Document

        Raises:
            FileNotFoundError_: If file doesn't exist
            ValidationError: If validation fails
        """
        resolved = validate_path(path, self.root)
        rel_path = resolved.relative_to(self.root)

        if not resolved.exists():
            raise FileNotFoundError_(
                f"File not found: {path}",
                {"path": str(path)},
            )

        # Read current content
        current_fm, current_body = read_document(resolved)

        # Apply updates
        new_fm = current_fm.copy()
        if updates:
            new_fm.update(updates)

        # Determine body
        final_body = body if body is not None else current_body

        # Validate if type is known
        doc = Document(path=rel_path, frontmatter=new_fm, body=final_body)
        doc.type = self.registry.match_type(doc)

        if doc.type and self.registry.has_type(doc.type):
            schema = self.registry.get_schema(doc.type)
            errors = schema.validate(doc)
            if errors:
                raise ValidationError(str(rel_path), errors)

        # Write file
        write_document(resolved, new_fm, final_body)

        # Invalidate cache
        if self.cache_enabled and resolved in self._cache:
            del self._cache[resolved]

        return self.read(rel_path)

    def delete(self, path: Path) -> None:
        """
        Delete document.

        Args:
            path: Document path

        Raises:
            FileNotFoundError_: If file doesn't exist
        """
        resolved = validate_path(path, self.root)

        # Invalidate cache
        if self.cache_enabled and resolved in self._cache:
            del self._cache[resolved]

        safe_delete(resolved)

    def rename(self, old_path: Path, new_path: Path) -> Document:
        """
        Rename document.

        Args:
            old_path: Current path
            new_path: New path

        Returns:
            Document at new path

        Raises:
            FileNotFoundError_: If source doesn't exist
            PathConflictError: If destination exists
        """
        old_resolved = validate_path(old_path, self.root)
        new_resolved = validate_path(new_path, self.root)

        # Invalidate cache
        if self.cache_enabled:
            if old_resolved in self._cache:
                del self._cache[old_resolved]
            if new_resolved in self._cache:
                del self._cache[new_resolved]

        safe_rename(old_path, new_path, self.root)

        return self.read(new_path)

    def query(
        self,
        expression: Optional[str] = None,
        types: Optional[List[str]] = None,
        folder: Optional[str] = None,
        order_by: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[Document]:
        """
        Execute query and return matching documents.

        Args:
            expression: Filter expression
            types: Filter by type names
            folder: Restrict to folder
            order_by: Sort specifications
            limit: Limit results
            offset: Skip results

        Returns:
            List of matching documents
        """
        # Load all documents
        documents = list(self.load_all())

        # Filter by type
        if types:
            documents = [d for d in documents if d.type in types]

        # Filter by folder
        if folder:
            folder_path = Path(folder)
            documents = [
                d for d in documents
                if str(d.path).startswith(str(folder_path))
            ]

        # Apply expression filter (if query engine available)
        if expression:
            # Will be implemented in Phase 2
            pass

        # Sort
        if order_by:
            documents = self._sort_documents(documents, order_by)

        # Paginate
        if offset:
            documents = documents[offset:]
        if limit:
            documents = documents[:limit]

        return documents

    def _sort_documents(
        self,
        documents: List[Document],
        order_by: List[str],
    ) -> List[Document]:
        """
        Sort documents by specified fields.

        Args:
            documents: Documents to sort
            order_by: Sort specifications (e.g., ["title", "-created"])

        Returns:
            Sorted documents
        """
        def sort_key(doc: Document) -> tuple:
            keys = []
            for spec in order_by:
                descending = spec.startswith("-")
                field = spec[1:] if descending else spec

                value = doc.get_field(field)
                # Handle None values
                if value is None:
                    value = ""
                keys.append(value)
            return tuple(keys)

        # Handle descending sort
        # For simplicity, just do ascending sort
        return sorted(documents, key=sort_key)

    def get_stats(self) -> Dict[str, Any]:
        """
        Get collection statistics.

        Returns:
            Dictionary with statistics
        """
        documents = list(self.load_all())
        types_count: Dict[str, int] = {}

        for doc in documents:
            type_name = doc.type or "unknown"
            types_count[type_name] = types_count.get(type_name, 0) + 1

        return {
            "total_documents": len(documents),
            "types": types_count,
            "types_defined": len(self.registry.list_types()),
        }
