"""
Graph command - Analyze document link graph.
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from pymdbase.core.collection import Collection
from pymdbase.core.errors import MDBaseError
from pymdbase.links import (
    LinkResolver,
    find_backlinks,
    find_orphans,
    find_broken_links,
    build_link_graph,
)

console = Console()


def graph_backlinks(
    document: str = typer.Argument(
        ...,
        help="Document path to find backlinks for",
    ),
    format: str = typer.Option(
        "table",
        "--format",
        "-o",
        help="Output format: table, json, paths",
    ),
) -> None:
    """
    Find all documents that link to a document.

    Examples:
      pymdbase graph backlinks notes/example.md
      pymdbase graph backlinks notes/example.md --format json
    """
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Load all documents
        documents = list(collection.load_all())

        # Find target document
        doc_path = Path(document)
        target_doc = None
        for doc in documents:
            if doc.path == doc_path or str(doc.path) == document:
                target_doc = doc
                break

        if target_doc is None:
            console.print(f"[red]Error:[/red] Document not found: {document}")
            raise typer.Exit(1)

        # Find backlinks
        resolver = LinkResolver(documents, collection.root)
        backlinks = find_backlinks(target_doc, documents, resolver)

        if format == "paths":
            for doc in backlinks:
                console.print(str(doc.path))
        elif format == "json":
            import json
            results = [{"path": str(doc.path), "title": doc.title} for doc in backlinks]
            console.print(json.dumps(results, indent=2))
        else:
            if not backlinks:
                console.print(f"[dim]No backlinks found for {document}[/dim]")
                return

            table = Table(title=f"Backlinks to {document}")
            table.add_column("Path", style="cyan")
            table.add_column("Title", style="green")

            for doc in backlinks:
                table.add_row(str(doc.path), doc.title or "")

            console.print(table)
            console.print(f"\n[dim]{len(backlinks)} document(s) link to this[/dim]")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def graph_orphans(
    format: str = typer.Option(
        "table",
        "--format",
        "-o",
        help="Output format: table, json, paths",
    ),
) -> None:
    """
    Find documents with no incoming links (orphans).

    Examples:
      pymdbase graph orphans
      pymdbase graph orphans --format paths
    """
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Load all documents
        documents = list(collection.load_all())

        # Find orphans
        resolver = LinkResolver(documents, collection.root)
        orphans = find_orphans(documents, resolver)

        if format == "paths":
            for doc in orphans:
                console.print(str(doc.path))
        elif format == "json":
            import json
            results = [{"path": str(doc.path), "title": doc.title} for doc in orphans]
            console.print(json.dumps(results, indent=2))
        else:
            if not orphans:
                console.print("[dim]No orphan documents found[/dim]")
                return

            table = Table(title="Orphan Documents")
            table.add_column("Path", style="cyan")
            table.add_column("Title", style="green")

            for doc in orphans:
                table.add_row(str(doc.path), doc.title or "")

            console.print(table)
            console.print(f"\n[dim]{len(orphans)} orphan document(s)[/dim]")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


def graph_broken(
    format: str = typer.Option(
        "table",
        "--format",
        "-o",
        help="Output format: table, json, paths",
    ),
) -> None:
    """
    Find all broken links in the collection.

    Examples:
      pymdbase graph broken
      pymdbase graph broken --format json
    """
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Load all documents
        documents = list(collection.load_all())

        # Find broken links
        resolver = LinkResolver(documents, collection.root)
        broken = find_broken_links(documents, resolver)

        if format == "paths":
            for doc, link in broken:
                console.print(f"{doc.path}: {link.target}")
        elif format == "json":
            import json
            results = [
                {"source": str(doc.path), "target": link.target, "link_type": link.link_type}
                for doc, link in broken
            ]
            console.print(json.dumps(results, indent=2))
        else:
            if not broken:
                console.print("[dim]No broken links found[/dim]")
                return

            table = Table(title="Broken Links")
            table.add_column("Source", style="cyan")
            table.add_column("Target", style="red")
            table.add_column("Type", style="yellow")

            for doc, link in broken:
                table.add_row(str(doc.path), link.target, link.link_type)

            console.print(table)
            console.print(f"\n[dim]{len(broken)} broken link(s)[/dim]")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# Create graph subcommand app
from pymdbase.cli.app import app

graph_app = typer.Typer(help="Document link graph commands")
app.add_typer(graph_app, name="graph")

graph_app.command(name="backlinks")(graph_backlinks)
graph_app.command(name="orphans")(graph_orphans)
graph_app.command(name="broken")(graph_broken)
