"""
Types commands - Manage type definitions.
"""

from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from pymdbase.core.collection import Collection
from pymdbase.core.errors import MDBaseError, UnknownTypeError
from pymdbase.types.schema import Schema
from pymdbase.types.fields import FieldConstraints, create_field

console = Console()

types_app = typer.Typer(
    name="types",
    help="Manage type definitions",
)


@types_app.command("list")
def list_command(
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """List all type definitions."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        type_names = collection.registry.list_types()

        if format == "json":
            import json
            console.print(json.dumps({"types": type_names}, indent=2))
        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            yaml.dump({"types": type_names}, console.file)
        else:
            if not type_names:
                console.print("[dim]No types defined[/dim]")
                return

            table = Table(title="Type Definitions")
            table.add_column("Name", style="cyan")
            table.add_column("Fields", style="green")
            table.add_column("Extends", style="yellow")

            for name in sorted(type_names):
                schema = collection.registry.get_schema(name)
                field_count = len(schema.fields)
                extends = schema.extends or "-"
                table.add_row(name, str(field_count), extends)

            console.print(table)

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)


@types_app.command("show")
def show_command(
    type_name: str = typer.Argument(
        ...,
        help="Type name to show",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json, yaml",
    ),
) -> None:
    """Show details of a type definition."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        schema = collection.registry.get_schema(type_name)

        if format == "json":
            import json
            console.print(json.dumps(schema.to_dict(), indent=2))
        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            yaml.dump(schema.to_dict(), console.file)
        else:
            console.print(Panel.fit(
                f"[bold cyan]{schema.name}[/bold cyan]",
                title="Type Definition",
            ))

            if schema.description:
                console.print(f"\n[italic]{schema.description}[/italic]")

            if schema.extends:
                console.print(f"\n[blue]Extends:[/blue] {schema.extends}")

            if schema.path_patterns:
                console.print(f"\n[blue]Path patterns:[/blue]")
                for pattern in schema.path_patterns:
                    console.print(f"  - {pattern}")

            console.print(f"\n[bold]Fields:[/bold]")
            if schema.fields:
                for field_name, field_def in schema.fields.items():
                    required = " [red]*[/red]" if field_def.constraints.required else ""
                    console.print(f"  [cyan]{field_name}[/cyan]{required}: {field_def.type_name}")
                    if field_def.constraints.description:
                        console.print(f"    [dim]{field_def.constraints.description}[/dim]")
            else:
                console.print("  [dim]No fields defined[/dim]")

    except UnknownTypeError:
        console.print(f"[red]Error:[/red] Unknown type: {type_name}")
        raise typer.Exit(1)
    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)


@types_app.command("create")
def create_command(
    type_name: str = typer.Argument(
        ...,
        help="Type name to create",
    ),
    extends: Optional[str] = typer.Option(
        None,
        "--extends",
        "-e",
        help="Inherit from parent type",
    ),
    strict: Optional[str] = typer.Option(
        None,
        "--strict",
        help="Strictness: true, false, warn",
    ),
    description: Optional[str] = typer.Option(
        None,
        "--description",
        "-d",
        help="Type description",
    ),
    field: List[str] = typer.Option(
        [],
        "--field",
        "-f",
        help="Define field (name:type, repeatable)",
    ),
    path_pattern: List[str] = typer.Option(
        [],
        "--path-pattern",
        "-p",
        help="File path glob pattern (repeatable)",
    ),
) -> None:
    """Create a new type definition."""
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Check if type already exists
        if collection.registry.has_type(type_name):
            console.print(f"[red]Error:[/red] Type already exists: {type_name}")
            raise typer.Exit(1)

        # Parse fields
        fields = {}
        for f in field:
            if ":" in f:
                parts = f.split(":", 2)
                name = parts[0].strip()
                type_str = parts[1].strip() if len(parts) > 1 else "string"
                # Parse constraints if present
                constraints = {}
                if len(parts) > 2:
                    for constraint in parts[2].split(","):
                        if "=" in constraint:
                            ck, cv = constraint.split("=", 1)
                            constraints[ck.strip()] = cv.strip()

                field_constraints = FieldConstraints(
                    required=constraints.get("required", "false").lower() == "true",
                )
                fields[name] = create_field(name, type_str, constraints=field_constraints)
            else:
                fields[f.strip()] = create_field(f.strip(), "string")

        # Determine strictness
        strictness = "permissive"
        if strict:
            if strict.lower() in ("true", "yes", "1"):
                strictness = "strict"
            elif strict.lower() == "warn":
                strictness = "warn"

        # Create schema
        schema = Schema(
            name=type_name,
            fields=fields,
            strictness=strictness,
            extends=extends,
            description=description or "",
            path_patterns=path_pattern,
        )

        # Save to types folder
        types_path = collection.config.types_path
        types_path.mkdir(exist_ok=True)
        schema.save(types_path / f"{type_name}.yaml")

        # Register in memory
        collection.registry.register_type(schema)

        console.print(f"[green]Created type:[/green] {type_name}")
        console.print(f"[blue]File:[/blue] {types_path / type_name}.yaml")

        if fields:
            console.print(f"[blue]Fields:[/blue] {', '.join(fields.keys())}")
        if path_pattern:
            console.print(f"[blue]Patterns:[/blue] {', '.join(path_pattern)}")

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
