"""
Main CLI application for pymdbase.
"""

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from pymdbase import __version__

app = typer.Typer(
    name="pymdbase",
    help="MDBase collection manager - manage markdown databases with YAML frontmatter",
    add_completion=True,
)

console = Console()


def version_callback(value: bool) -> None:
    """Show version and exit."""
    if value:
        console.print(f"pymdbase version {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        "-v",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
) -> None:
    """pymdbase - Python MDBase CLI."""
    pass


# Import and register command groups
from pymdbase.cli.commands import init, validate, crud, types, query, graph

app.command(name="init")(init.init_command)
app.command(name="validate")(validate.validate_command)
app.command(name="create")(crud.create_command)
app.command(name="read")(crud.read_command)
app.command(name="update")(crud.update_command)
app.command(name="delete")(crud.delete_command)
app.command(name="rename")(crud.rename_command)
app.command(name="query")(query.query_command)

# Types command group
app.add_typer(types.types_app, name="types")

# Graph command group is registered in graph.py via app.add_typer


def run() -> None:
    """Run the CLI application."""
    app()


if __name__ == "__main__":
    run()
