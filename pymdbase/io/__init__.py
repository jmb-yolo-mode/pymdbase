"""I/O module exports."""

from pymdbase.io.yaml_io import (
    parse_frontmatter,
    serialize_frontmatter,
    assemble_document,
    read_document,
    write_document,
    update_frontmatter,
)
from pymdbase.io.markdown import (
    extract_links,
    extract_headings,
    extract_toc,
    word_count,
    reading_time,
)
from pymdbase.io.filesystem import (
    find_markdown_files,
    validate_path,
    ensure_parent_dir,
    safe_delete,
    safe_rename,
    resolve_path,
    collect_files,
)

__all__ = [
    "parse_frontmatter",
    "serialize_frontmatter",
    "assemble_document",
    "read_document",
    "write_document",
    "update_frontmatter",
    "extract_links",
    "extract_headings",
    "extract_toc",
    "word_count",
    "reading_time",
    "find_markdown_files",
    "validate_path",
    "ensure_parent_dir",
    "safe_delete",
    "safe_rename",
    "resolve_path",
    "collect_files",
]
