"""
CRUD commands - Create, Read, Update, Delete, Rename documents.
"""

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from pymdbase.core.collection import Collection
from pymdbase.core.errors import MDBaseError
from pymdbase.cli.output import OutputFormatter, parse_field_value

console = Console()
formatter = OutputFormatter()


def create_command(
    path: Path = typer.Argument(
        ...,
        help="Document path to create",
    ),
    type: Optional[str] = typer.Option(
        None,
        "--type",
        "-t",
        help="Document type",
    ),
    field: List[str] = typer.Option(
        [],
        "--field",
        "-f",
        help="Frontmatter field (key=value, repeatable)",
    ),
    body: Optional[str] = typer.Option(
        None,
        "--body",
        "-b",
        help="Body content",
    ),
    body_stdin: bool = typer.Option(
        False,
        "--body-stdin",
        help="Read body from stdin",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-o",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """Create a new document with frontmatter."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Parse fields
        frontmatter: Dict[str, Any] = {}
        for f in field:
            if "=" in f:
                key, value = f.split("=", 1)
                frontmatter[key.strip()] = parse_field_value(value.strip())

        # Get body
        body_content = body or ""
        if body_stdin:
            body_content = sys.stdin.read()

        # Create document
        doc = collection.create_document(
            path=path,
            frontmatter=frontmatter,
            body=body_content,
            type_name=type,
        )

        if format == "json":
            import json
            console.print(json.dumps(doc.to_dict(include_body=bool(body_content)), indent=2))
        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            yaml.dump(doc.to_dict(include_body=bool(body_content)), console.file)
        else:
            console.print(f"[green]Created:[/green] {doc.path}")
            if doc.type:
                console.print(f"[blue]Type:[/blue] {doc.type}")
            console.print(f"[blue]Fields:[/blue] {', '.join(frontmatter.keys()) or 'none'}")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def read_command(
    path: Path = typer.Argument(
        ...,
        help="Document path to read",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json, yaml",
    ),
    body: bool = typer.Option(
        False,
        "--body",
        help="Include body content",
    ),
    raw: bool = typer.Option(
        False,
        "--raw",
        help="Show raw frontmatter",
    ),
) -> None:
    """Read and display a document."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        doc = collection.read(path)

        if format == "json":
            import json
            console.print(json.dumps(doc.to_dict(include_body=body), indent=2))
        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            yaml.dump(doc.to_dict(include_body=body), console.file)
        else:
            # Text output
            console.print(f"\n[bold]{doc.path}[/bold]")
            if doc.type:
                console.print(f"[blue]Type:[/blue] {doc.type}")
            console.print()

            # Frontmatter
            console.print("[bold]Frontmatter:[/bold]")
            for key, value in doc.frontmatter.items():
                console.print(f"  [cyan]{key}:[/cyan] {value}")

            # Body
            if body and doc.body:
                console.print("\n[bold]Body:[/bold]")
                syntax = Syntax(doc.body, "markdown", theme="monokai")
                console.print(syntax)

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def update_command(
    path: Path = typer.Argument(
        ...,
        help="Document path to update",
    ),
    field: List[str] = typer.Option(
        [],
        "--field",
        "-f",
        help="Update field (key=value, repeatable)",
    ),
    body: Optional[str] = typer.Option(
        None,
        "--body",
        "-b",
        help="Replace body content",
    ),
    body_stdin: bool = typer.Option(
        False,
        "--body-stdin",
        help="Read body from stdin",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-o",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """Update document frontmatter or body."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Parse field updates
        updates: Dict[str, Any] = {}
        for f in field:
            if "=" in f:
                key, value = f.split("=", 1)
                updates[key.strip()] = parse_field_value(value.strip())
            else:
                # Remove field if no value
                updates[f.strip()] = None

        # Get body
        body_content = None
        if body_stdin:
            body_content = sys.stdin.read()
        elif body is not None:
            body_content = body

        # Update document
        doc = collection.update(
            path=path,
            updates=updates,
            body=body_content,
        )

        if format == "json":
            import json
            console.print(json.dumps(doc.to_dict(), indent=2))
        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            yaml.dump(doc.to_dict(), console.file)
        else:
            console.print(f"[green]Updated:[/green] {doc.path}")
            if updates:
                console.print(f"[blue]Fields changed:[/blue] {', '.join(updates.keys())}")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def delete_command(
    path: Path = typer.Argument(
        ...,
        help="Document path to delete",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="Skip confirmation",
    ),
    no_check_backlinks: bool = typer.Option(
        False,
        "--no-check-backlinks",
        help="Don't check for broken links",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """Delete a document."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Confirm deletion
        if not force:
            confirm = typer.confirm(f"Delete {path}?")
            if not confirm:
                console.print("Cancelled.")
                raise typer.Exit(0)

        collection.delete(path)

        if format == "json":
            import json
            console.print(json.dumps({"deleted": str(path)}))
        else:
            console.print(f"[green]Deleted:[/green] {path}")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def rename_command(
    old_path: Path = typer.Argument(
        ...,
        help="Current document path",
    ),
    new_path: Path = typer.Argument(
        ...,
        help="New document path",
    ),
    no_refs: bool = typer.Option(
        False,
        "--no-refs",
        help="Skip reference updates",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """Rename a document and update references."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # For now, just rename (reference updates will be in Phase 3)
        doc = collection.rename(old_path, new_path)

        if format == "json":
            import json
            console.print(json.dumps({
                "renamed": str(old_path),
                "to": str(new_path),
            }))
        else:
            console.print(f"[green]Renamed:[/green] {old_path} -> {new_path}")
            if not no_refs:
                console.print("[dim]Note: Reference updates not yet implemented[/dim]")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
