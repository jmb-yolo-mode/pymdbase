"""
Init command - Initialize a new MDBase collection.
"""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from pymdbase.core.collection import Collection
from pymdbase.cli.output import OutputFormatter

console = Console()
formatter = OutputFormatter()


def init_command(
    directory: Optional[Path] = typer.Argument(
        None,
        help="Target directory (default: current directory)",
    ),
    name: str = typer.Option(
        "Untitled Collection",
        "--name",
        "-n",
        help="Collection name",
    ),
    description: str = typer.Option(
        "",
        "--description",
        "-d",
        help="Collection description",
    ),
    spec_version: str = typer.Option(
        "0.2.0",
        "--spec-version",
        help="MDBase spec version",
    ),
    types_folder: str = typer.Option(
        "_types",
        "--types-folder",
        help="Types directory name",
    ),
    example_type: Optional[str] = typer.Option(
        None,
        "--example-type",
        help="Generate example type definition",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """Initialize a new MDBase collection."""
    # Determine target directory
    target = (directory or Path.cwd()).resolve()

    # Check if already a collection
    config_path = target / "mdbase.yaml"
    if config_path.exists():
        console.print(f"[red]Error:[/red] Collection already exists at {target}")
        console.print("Use 'pymdbase validate' to check an existing collection.")
        raise typer.Exit(1)

    try:
        # Create collection
        collection = Collection.create(
            root=target,
            name=name,
            description=description,
            example_type=example_type,
        )

        # Output result
        if format == "json":
            import json
            result = {
                "success": True,
                "path": str(target),
                "name": name,
                "types_folder": types_folder,
            }
            console.print(json.dumps(result, indent=2))
        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            result = {
                "success": True,
                "path": str(target),
                "name": name,
                "types_folder": types_folder,
            }
            yaml.dump(result, console.file)
        else:
            console.print(Panel.fit(
                f"[green]Created collection:[/green] {name}\n"
                f"[blue]Path:[/blue] {target}\n"
                f"[blue]Types:[/blue] {target / types_folder}",
                title="pymdbase init",
                border_style="green",
            ))

            if example_type:
                console.print(f"\n[dim]Example type '{example_type}' created in {types_folder}/[/dim]")

            console.print(f"\n[dim]Next steps:[/dim]")
            console.print(f"  1. Create types in {types_folder}/")
            console.print(f"  2. Add markdown documents")
            console.print(f"  3. Run 'pymdbase validate' to check")

    except Exception as e:
        console.print(f"[red]Error creating collection:[/red] {e}")
        raise typer.Exit(1)
