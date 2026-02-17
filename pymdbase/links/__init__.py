"""Links module exports."""

from pymdbase.links.resolver import LinkResolver
from pymdbase.links.traversal import (
    find_backlinks,
    find_orphans,
    find_broken_links,
    build_link_graph,
)
from pymdbase.links.references import (
    find_references_to_document,
    generate_new_link_target,
    update_link_in_body,
    update_all_references,
)

__all__ = [
    "LinkResolver",
    "find_backlinks",
    "find_orphans",
    "find_broken_links",
    "build_link_graph",
    "find_references_to_document",
    "generate_new_link_target",
    "update_link_in_body",
    "update_all_references",
]
