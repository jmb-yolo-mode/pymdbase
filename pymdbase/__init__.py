"""
pymdbase - Python implementation of MDBase CLI

A command-line tool for managing markdown-based databases with YAML frontmatter,
schema validation, and querying capabilities.
"""

__version__ = "0.1.0"

from pymdbase.core.document import Document, FileMetadata
from pymdbase.core.collection import Collection
from pymdbase.core.errors import MDBaseError, ValidationError
from pymdbase.core.config import Config

__all__ = [
    "__version__",
    "Document",
    "FileMetadata",
    "Collection",
    "Config",
    "MDBaseError",
    "ValidationError",
]
