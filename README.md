# pymdbase

Python implementation of MDBase CLI - a command-line tool for managing markdown-based databases with YAML frontmatter, schema validation, and querying capabilities.

## Installation

```bash
pip install pymdbase
```

## Quick Start

```bash
# Initialize a new collection
pymdbase init ./my-notes --name "My Notes"

# Create a type definition
pymdbase types create note --field "title:string" --field "tags:tags"

# Create a document
pymdbase create notes/example.md --type note -f title="Example" -f tags=[python,cli]

# Validate all documents
pymdbase validate

# Query documents
pymdbase query --types note --format table
```

## Features

- YAML frontmatter parsing and validation
- Type system with 12 field types
- Schema validation with strict/permissive modes
- CRUD operations for documents
- Query filtering and sorting
- Link parsing and backlinks

## License

MIT
