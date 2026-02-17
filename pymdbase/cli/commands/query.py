"""
Query command - Query documents using expressions.
"""

from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.table import Table

from pymdbase.core.collection import Collection
from pymdbase.core.errors import MDBaseError, InvalidExpressionError
from pymdbase.cli.output import OutputFormatter

console = Console()
formatter = OutputFormatter()


def query_command(
    expression: Optional[str] = typer.Argument(
        None,
        help="Filter expression (e.g., 'status = published AND priority > 3')",
    ),
    types: Optional[str] = typer.Option(
        None,
        "--types",
        "-t",
        help="Filter by type names (comma-separated)",
    ),
    folder: Optional[str] = typer.Option(
        None,
        "--folder",
        "-f",
        help="Restrict to folder",
    ),
    order_by: Optional[str] = typer.Option(
        None,
        "--order-by",
        "--sort",
        help="Sort specs (comma-separated, - prefix for desc)",
    ),
    limit: Optional[int] = typer.Option(
        None,
        "--limit",
        "-l",
        help="Limit results",
    ),
    offset: int = typer.Option(
        0,
        "--offset",
        help="Skip results",
    ),
    fields: Optional[str] = typer.Option(
        None,
        "--fields",
        help="Fields to include (comma-separated)",
    ),
    count: bool = typer.Option(
        False,
        "--count",
        help="Only show result count",
    ),
    format: str = typer.Option(
        "table",
        "--format",
        "-o",
        help="Output format: table, json, yaml, csv, paths, jsonl",
    ),
) -> None:
    """
    Query documents using expressions.

    Expression syntax:
      field = value              # Equality
      field != value             # Inequality
      field > value              # Greater than
      field >= value             # Greater than or equal
      field < value              # Less than
      field <= value             # Less than or equal
      field ~ "pattern"          # Regex match
      field !~ "pattern"         # Regex not match
      field IN [val1, val2]      # In list
      field NOT IN [val1, val2]  # Not in list
      expr1 AND expr2            # Logical AND
      expr1 OR expr2             # Logical OR
      NOT expr                   # Logical NOT

    Examples:
      pymdbase query 'status = "published"'
      pymdbase query 'priority > 3 AND status != "draft"'
      pymdbase query 'tags IN ["python", "cli"]'
      pymdbase query 'title ~ ".*test.*"' --types note
    """
    try:
        collection = Collection.find()
        if collection is None:
            console.print("[red]Error:[/red] No collection found.")
            raise typer.Exit(3)

        # Parse types
        type_list = None
        if types:
            type_list = [t.strip() for t in types.split(",")]

        # Parse order_by
        order_list = None
        if order_by:
            order_list = [o.strip() for o in order_by.split(",")]

        # Parse fields
        field_list = None
        if fields:
            field_list = [f.strip() for f in fields.split(",")]

        # Execute query
        documents = collection.query(
            expression=expression,
            types=type_list,
            folder=folder,
            order_by=order_list,
            limit=limit,
            offset=offset,
        )

        # Count only
        if count:
            if format == "json":
                import json
                console.print(json.dumps({"count": len(documents)}))
            else:
                console.print(f"Count: {len(documents)}")
            return

        # Format output
        results = []
        for doc in documents:
            row = {"path": str(doc.path)}
            if doc.type:
                row["type"] = doc.type

            # Add requested fields or all frontmatter
            if field_list:
                for f in field_list:
                    if f not in row:
                        row[f] = doc.get_field(f)
            else:
                for key, value in doc.frontmatter.items():
                    if key not in row:
                        row[key] = value

            results.append(row)

        if format == "table":
            if not results:
                console.print("[dim]No documents found[/dim]")
                return

            table = Table(title="Query Results")
            columns = field_list or list(results[0].keys())
            for col in columns:
                table.add_column(col, style="cyan")

            for row in results:
                table.add_row(*[str(row.get(c, "")) for c in columns])

            console.print(table)
            console.print(f"\n[dim]{len(results)} document(s)[/dim]")

        elif format == "json":
            import json
            console.print(json.dumps(results, indent=2, default=str))

        elif format == "yaml":
            from ruamel.yaml import YAML
            yaml = YAML()
            yaml.dump(results, console.file)

        elif format == "csv":
            import csv
            import sys
            columns = field_list or list(results[0].keys())
            writer = csv.DictWriter(sys.stdout, fieldnames=columns)
            writer.writeheader()
            for row in results:
                writer.writerow({k: row.get(k, "") for k in columns})

        elif format == "paths":
            for doc in documents:
                console.print(str(doc.path))

        elif format == "jsonl":
            import json
            for row in results:
                console.print(json.dumps(row, default=str))

    except InvalidExpressionError as e:
        console.print(f"[red]Error: Invalid expression[/red]")
        console.print(f"  {e.message}")
        if e.context.get("expression"):
            console.print(f"  Expression: {e.context['expression']}")
        raise typer.Exit(1)
    except MDBaseError as e:
        console.print(f"[red]Error ({e.code}):[/red] {e.message}")
        raise typer.Exit(e.exit_code)
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


# Register with app
from pymdbase.cli.app import app
app.command(name="query")(query_command)
