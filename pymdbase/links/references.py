"""
Reference update utilities for renaming operations.

Handles updating all references when a document is renamed.
"""

from pathlib import Path
from typing import List, Tuple, Optional
import re

from pymdbase.core.document import Document, Link
from pymdbase.links.resolver import LinkResolver


def find_references_to_document(
    target_path: Path,
    documents: List[Document],
    resolver: LinkResolver,
) -> List[Tuple[Document, Link]]:
    """
    Find all references to a specific document.

    Args:
        target_path: Path of document being referenced
        documents: All documents in collection
        resolver: LinkResolver

    Returns:
        List of (source_document, link) tuples
    """
    references = []

    for doc in documents:
        for link in doc.links:
            resolved = resolver.resolve(link, doc)
            if resolved and resolved.path == target_path:
                references.append((doc, link))

    return references


def generate_new_link_target(
    old_link: Link,
    source_doc: Document,
    old_target_path: Path,
    new_target_path: Path,
) -> Optional[str]:
    """
    Generate a new link target for a renamed document.

    Args:
        old_link: The original link
        source_doc: Document containing the link
        old_target_path: Original target path
        new_target_path: New target path

    Returns:
        New target string or None if link shouldn't be updated
    """
    # Calculate relative path from source to new target
    source_dir = source_doc.path.parent

    # For wikilinks, use just the filename (common convention)
    if old_link.link_type == "wikilink":
        # Use the stem (filename without extension) for wikilinks
        return new_target_path.stem

    # For markdown links, calculate relative path
    if old_link.link_type == "markdown":
        try:
            # Calculate relative path from source document to new target
            relative = Path(source_dir).make_relative_to(new_target_path.parent)
            if str(relative) == ".":
                new_target = new_target_path.name
            else:
                new_target = str(Path("..") / new_target_path.relative_to(source_dir.parent)) if source_dir != new_target_path.parent else new_target_path.name

            # Simpler approach: use relative_to with proper handling
            # Get the relative path from source's parent to new target
            rel_path = Path(new_target_path).relative_to(source_dir) if new_target_path.is_relative_to(source_dir) else None

            if rel_path:
                return str(rel_path)
            else:
                # Different directories - compute relative path manually
                source_parts = list(source_dir.parts)
                target_parts = list(new_target_path.parent.parts)

                # Find common prefix
                common_len = 0
                for i, (s, t) in enumerate(zip(source_parts, target_parts)):
                    if s == t:
                        common_len = i + 1
                    else:
                        break

                # Build relative path
                up_levels = len(source_parts) - common_len
                down_parts = target_parts[common_len:] + [new_target_path.name]

                if up_levels == 0:
                    return str(Path(*down_parts))
                else:
                    return str(Path(*([".."] * up_levels + down_parts)))
        except Exception:
            return str(new_target_path)

    return None


def update_link_in_body(
    body: str,
    old_link: Link,
    new_target: str,
) -> str:
    """
    Update a link in the document body.

    Args:
        body: Document body content
        old_link: Original link
        new_target: New target string

    Returns:
        Updated body content
    """
    raw = old_link.raw

    if old_link.link_type == "wikilink":
        # Build new wikilink
        anchor = f"#{old_link.anchor}" if old_link.anchor else ""
        display = f"|{old_link.display}" if old_link.display else ""
        new_link = f"[[{new_target}{anchor}{display}]]"

    elif old_link.link_type == "markdown":
        # Build new markdown link
        display = old_link.display or ""
        new_link = f"[{display}]({new_target})"
    else:
        return body

    # Replace in body
    return body.replace(raw, new_link, 1)


def update_all_references(
    documents: List[Document],
    old_path: Path,
    new_path: Path,
    resolver: LinkResolver,
    read_file_func,
    write_file_func,
) -> List[Tuple[Path, int]]:
    """
    Update all references to a renamed document.

    Args:
        documents: All documents in collection
        old_path: Original document path
        new_path: New document path
        resolver: LinkResolver
        read_file_func: Function to read file content (path) -> (frontmatter, body)
        write_file_func: Function to write file content (path, frontmatter, body)

    Returns:
        List of (updated_file_path, count_of_updates) tuples
    """
    references = find_references_to_document(old_path, documents, resolver)
    updates = []

    # Group references by source document
    by_source: dict = {}
    for doc, link in references:
        if doc.path not in by_source:
            by_source[doc.path] = []
        by_source[doc.path].append(link)

    for source_path, links in by_source.items():
        # Read current content
        frontmatter, body = read_file_func(source_path)

        update_count = 0
        for link in links:
            # Find the source document for context
            source_doc = next((d for d in documents if d.path == source_path), None)
            if not source_doc:
                continue

            new_target = generate_new_link_target(
                link, source_doc, old_path, new_path
            )

            if new_target:
                new_body = update_link_in_body(body, link, new_target)
                if new_body != body:
                    body = new_body
                    update_count += 1

        if update_count > 0:
            write_file_func(source_path, frontmatter, body)
            updates.append((source_path, update_count))

    return updates
