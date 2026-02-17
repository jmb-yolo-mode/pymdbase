"""
Validate command - Validate documents against type schemas.
"""

from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from pymdbase.core.collection import Collection
from pymdbase.core.errors import MDBaseError
from pymdbase.cli.output import OutputFormatter

console = Console()
formatter = OutputFormatter()


def validate_command(
    paths: Optional[List[Path]] = typer.Argument(
        None,
        help="Specific files to validate (default: all documents)",
    ),
    level: str = typer.Option(
        "error",
        "--level",
        "-l",
        help="Validation level: off, warn, error",
    ),
    format: str = typer.Option(
        "text",
        "--format",
        "-f",
        help="Output format: text, json",
    ),
) -> None:
    """Validate documents against type schemas."""
    try:
        # Find collection
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found. Run 'pymdbase init' first.")
            raise typer.Exit(3)

        # Validate
        if paths:
            results = []
            for path in paths:
                try:
                    errors = collection.validate(path)
                    results.append({
                        "path": str(path),
                        "valid": len(errors) == 0,
                        "errors": [e.to_dict() for e in errors],
                    })
                except MDBaseError as e:
                    results.append({
                        "path": str(path),
                        "valid": False,
                        "errors": [{"code": e.code, "message": e.message}],
                    })

            all_valid = all(r["valid"] for r in results)

            if format == "json":
                import json
                console.print(json.dumps({
                    "valid": all_valid,
                    "results": results,
                }, indent=2))
            else:
                for result in results:
                    if result["valid"]:
                        console.print(f"[green]✓[/green] {result['path']}")
                    else:
                        console.print(f"[red]✗[/red] {result['path']}")
                        for error in result["errors"]:
                            console.print(f"  [red]-[/red] {error['code']}: {error.get('message', '')}")

            if not all_valid:
                raise typer.Exit(2)

        else:
            # Validate all documents
            report = collection.validate_all()

            if format == "json":
                import json
                console.print(json.dumps(report.to_dict(), indent=2))
            else:
                # Summary
                if report.all_valid:
                    console.print(Panel.fit(
                        f"[green]All {report.total} documents valid[/green]",
                        title="Validation Result",
                        border_style="green",
                    ))
                else:
                    console.print(Panel.fit(
                        f"[red]{report.invalid_count} of {report.total} documents invalid[/red]",
                        title="Validation Result",
                        border_style="red",
                    ))

                # Details
                if not report.all_valid:
                    console.print()
                    for path, error in report.get_errors():
                        console.print(f"[red]✗[/red] {path}")
                        console.print(f"  [red]-[/red] {error.code}: {error.message}")
                        if error.context:
                            for key, value in error.context.items():
                                console.print(f"    [dim]{key}:[/dim] {value}")

                if report.invalid_count > 0:
                    raise typer.Exit(2)

    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
