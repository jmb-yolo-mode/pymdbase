"""
Link resolver for resolving link targets to documents.

Handles:
- Wikilink resolution (with and without extensions)
- Markdown link resolution (relative paths)
- Path normalization
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from pymdbase.core.document import Document, Link


class LinkResolver:
    """
    Resolves link targets to actual documents.

    Supports:
    - Wikilinks: [[Target]], [[folder/Target]], [[Target.md]]
    - Markdown links: [text](path.md), [text](../folder/file.md)
    - Both relative and absolute (within collection) paths
    """

    def __init__(self, documents: List[Document], root: Path):
        """
        Initialize resolver with documents.

        Args:
            documents: List of documents in collection
            root: Collection root path
        """
        self.root = root
        self.documents = documents

        # Build lookup indices
        self._by_path: Dict[Path, Document] = {}
        self._by_name: Dict[str, List[Document]] = {}

        for doc in documents:
            # Index by full path
            self._by_path[doc.path] = doc

            # Index by filename (for wikilinks)
            name = doc.path.stem
            if name not in self._by_name:
                self._by_name[name] = []
            self._by_name[name].append(doc)

    def resolve(self, link: Link, source_doc: Document) -> Optional[Document]:
        """
        Resolve a link to a target document.

        Args:
            link: Link to resolve
            source_doc: Document containing the link

        Returns:
            Target document or None if not found
        """
        target = link.target

        if link.link_type == "wikilink":
            return self._resolve_wikilink(target, source_doc)
        elif link.link_type == "markdown":
            return self._resolve_markdown_link(target, source_doc)
        else:
            return None

    def _resolve_wikilink(self, target: str, source_doc: Document) -> Optional[Document]:
        """Resolve wikilink target."""
        # Clean up target
        target = target.strip()

        # Try as exact path first
        target_path = Path(target)

        # Add .md extension if missing
        if not target_path.suffix:
            target_path = target_path.with_suffix(".md")

        # Try relative to source document
        if not target_path.is_absolute():
            source_dir = source_doc.path.parent
            relative_path = (source_dir / target_path).resolve()
            try:
                # Make relative to root
                relative_path = relative_path.relative_to(self.root)
            except ValueError:
                pass

            if relative_path in self._by_path:
                return self._by_path[relative_path]

        # Try as absolute path within collection
        if target_path in self._by_path:
            return self._by_path[target_path]

        # Try by filename (common wikilink pattern)
        stem = Path(target).stem
        if stem in self._by_name:
            candidates = self._by_name[stem]
            if len(candidates) == 1:
                return candidates[0]
            # Multiple matches - prefer same folder as source
            source_dir = source_doc.path.parent
            for doc in candidates:
                if doc.path.parent == source_dir:
                    return doc
            # Return first match if no better option
            return candidates[0]

        return None

    def _resolve_markdown_link(self, target: str, source_doc: Document) -> Optional[Document]:
        """Resolve markdown link target."""
        target = target.strip()

        # Skip external URLs
        if target.startswith(("http://", "https://", "#", "mailto:")):
            return None

        # Remove anchor if present
        if "#" in target:
            target = target.split("#")[0]

        if not target:
            return None

        target_path = Path(target)

        # Resolve relative to source document
        if not target_path.is_absolute():
            source_dir = source_doc.path.parent
            resolved = (source_dir / target_path).resolve()
            try:
                resolved = resolved.relative_to(self.root)
            except ValueError:
                pass
        else:
            resolved = target_path

        if resolved in self._by_path:
            return self._by_path[resolved]

        return None

    def is_broken(self, link: Link, source_doc: Document) -> bool:
        """
        Check if a link is broken (target not found).

        Args:
            link: Link to check
            source_doc: Document containing the link

        Returns:
            True if link is broken
        """
        # External links are never "broken" in our sense
        if link.link_type == "markdown" and link.target.startswith(("http://", "https://")):
            return False

        return self.resolve(link, source_doc) is None

    def get_all_links_from(self, doc: Document) -> List[Tuple[Link, Optional[Document]]]:
        """
        Get all links from a document with their resolved targets.

        Args:
            doc: Source document

        Returns:
            List of (link, target_document or None) tuples
        """
        results = []
        for link in doc.links:
            target = self.resolve(link, doc)
            results.append((link, target))
        return results
