"""
Link traversal utilities.

Provides functions for:
- Finding backlinks
- Finding orphan documents
- Finding broken links
- Building link graphs
"""

from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from pymdbase.core.document import Document, Link
from pymdbase.links.resolver import LinkResolver


def find_backlinks(
    target_doc: Document,
    documents: List[Document],
    resolver: Optional[LinkResolver] = None,
) -> List[Document]:
    """
    Find all documents that link to the target document.

    Args:
        target_doc: Document to find backlinks for
        documents: All documents in collection
        resolver: Optional LinkResolver (will be created if not provided)

    Returns:
        List of documents that link to target_doc
    """
    root = target_doc.path.parent
    while root.parent != root:
        root = root.parent

    if resolver is None:
        resolver = LinkResolver(documents, root)

    backlinks = []
    for doc in documents:
        if doc.path == target_doc.path:
            continue

        for link in doc.links:
            resolved = resolver.resolve(link, doc)
            if resolved and resolved.path == target_doc.path:
                backlinks.append(doc)
                break

    return backlinks


def find_orphans(
    documents: List[Document],
    resolver: Optional[LinkResolver] = None,
) -> List[Document]:
    """
    Find documents that have no incoming links (orphans).

    Args:
        documents: All documents in collection
        resolver: Optional LinkResolver

    Returns:
        List of orphan documents
    """
    if not documents:
        return []

    root = documents[0].path.parent
    while root.parent != root:
        root = root.parent

    if resolver is None:
        resolver = LinkResolver(documents, root)

    # Build set of all linked documents
    linked_paths: Set[Path] = set()

    for doc in documents:
        for link in doc.links:
            resolved = resolver.resolve(link, doc)
            if resolved:
                linked_paths.add(resolved.path)

    # Find documents not in linked set
    orphans = []
    for doc in documents:
        if doc.path not in linked_paths:
            orphans.append(doc)

    return orphans


def find_broken_links(
    documents: List[Document],
    resolver: Optional[LinkResolver] = None,
) -> List[Tuple[Document, Link]]:
    """
    Find all broken links in documents.

    Args:
        documents: All documents in collection
        resolver: Optional LinkResolver

    Returns:
        List of (source_document, broken_link) tuples
    """
    if not documents:
        return []

    root = documents[0].path.parent
    while root.parent != root:
        root = root.parent

    if resolver is None:
        resolver = LinkResolver(documents, root)

    broken = []
    for doc in documents:
        for link in doc.links:
            if resolver.is_broken(link, doc):
                broken.append((doc, link))

    return broken


def build_link_graph(
    documents: List[Document],
    resolver: Optional[LinkResolver] = None,
) -> Dict[Path, List[Path]]:
    """
    Build a graph of document links.

    Args:
        documents: All documents in collection
        resolver: Optional LinkResolver

    Returns:
        Dict mapping document paths to list of linked document paths
    """
    if not documents:
        return {}

    root = documents[0].path.parent
    while root.parent != root:
        root = root.parent

    if resolver is None:
        resolver = LinkResolver(documents, root)

    graph: Dict[Path, List[Path]] = {}

    for doc in documents:
        links = []
        for link in doc.links:
            resolved = resolver.resolve(link, doc)
            if resolved:
                links.append(resolved.path)
        graph[doc.path] = links

    return graph


def get_outgoing_links(
    doc: Document,
    resolver: LinkResolver,
) -> List[Tuple[Link, Optional[Document]]]:
    """
    Get all outgoing links from a document.

    Args:
        doc: Source document
        resolver: LinkResolver

    Returns:
        List of (link, target_document or None) tuples
    """
    return resolver.get_all_links_from(doc)


def get_incoming_links(
    doc: Document,
    documents: List[Document],
    resolver: LinkResolver,
) -> List[Tuple[Document, Link]]:
    """
    Get all incoming links to a document (backlinks with link details).

    Args:
        doc: Target document
        documents: All documents in collection
        resolver: LinkResolver

    Returns:
        List of (source_document, link) tuples
    """
    incoming = []

    for source_doc in documents:
        if source_doc.path == doc.path:
            continue

        for link in source_doc.links:
            resolved = resolver.resolve(link, source_doc)
            if resolved and resolved.path == doc.path:
                incoming.append((source_doc, link))

    return incoming
