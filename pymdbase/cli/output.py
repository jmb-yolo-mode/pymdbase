"""
Output formatting utilities for CLI.
"""

import json
import re
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
from rich.syntax import Syntax

console = Console()


class OutputFormatter:
    """Format command output for different modes."""

    @staticmethod
    def table(
        data: List[Dict[str, Any]],
        columns: Optional[List[str]] = None,
        title: Optional[str] = None,
    ) -> Table:
        """
        Format data as ASCII table using rich.

        Args:
            data: List of dictionaries
            columns: Columns to include (default: all)
            title: Table title

        Returns:
            Rich Table object
        """
        if not data:
            return Table(title=title or "Results")

        # Determine columns
        if columns is None:
            columns = list(data[0].keys())

        table = Table(title=title)

        # Add columns
        for col in columns:
            table.add_column(col, style="cyan")

        # Add rows
        for row in data:
            table.add_row(*[str(row.get(col, "")) for col in columns])

        return table

    @staticmethod
    def json_output(data: Any, pretty: bool = True) -> str:
        """
        Format as JSON.

        Args:
            data: Data to format
            pretty: Whether to pretty-print

        Returns:
            JSON string
        """
        if pretty:
            return json.dumps(data, indent=2, default=str)
        return json.dumps(data, default=str)

    @staticmethod
    def yaml_output(data: Any) -> str:
        """
        Format as YAML.

        Args:
            data: Data to format

        Returns:
            YAML string
        """
        from ruamel.yaml import YAML
        from io import StringIO

        yaml = YAML()
        yaml.preserve_quotes = True
        yaml.default_flow_style = False

        stream = StringIO()
        yaml.dump(data, stream)
        return stream.getvalue()

    @staticmethod
    def validation_errors(
        errors: List[Dict[str, Any]],
        path: Optional[str] = None,
    ) -> str:
        """
        Format validation errors with colors.

        Args:
            errors: List of error dictionaries
            path: Optional file path

        Returns:
            Formatted error string
        """
        lines = []

        if path:
            lines.append(f"[red]Validation failed for {path}[/red]")

        for error in errors:
            code = error.get("code", "unknown")
            message = error.get("message", str(error))
            field = error.get("field")

            if field:
                lines.append(f"  [red]-[/red] {code}: {field} - {message}")
            else:
                lines.append(f"  [red]-[/red] {code}: {message}")

        return "\n".join(lines)


def parse_field_value(value: str) -> Any:
    """
    Parse a field value from CLI argument.

    Auto-detects type:
    1. Boolean: true, false
    2. Null: null
    3. Integer: digits only
    4. Float: digits with decimal
    5. Array: [...]
    6. String: everything else

    Args:
        value: String value

    Returns:
        Parsed value
    """
    # Boolean
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False

    # Null
    if value.lower() == "null":
        return None

    # Array
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        # Try JSON parse
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            # Fall back to comma-separated
            return [parse_field_value(v.strip()) for v in inner.split(",")]

    # Integer
    if re.match(r"^-?\d+$", value):
        return int(value)

    # Float
    if re.match(r"^-?\d+\.\d+$", value):
        return float(value)

    # String (default)
    return value


def format_output(
    data: Any,
    format: str = "text",
    fields: Optional[List[str]] = None,
) -> str:
    """
    Format data for output.

    Args:
        data: Data to format
        format: Output format (text, json, yaml, table, csv, paths)
        fields: Fields to include (for table format)

    Returns:
        Formatted string
    """
    if format == "json":
        return OutputFormatter.json_output(data)
    elif format == "yaml":
        return OutputFormatter.yaml_output(data)
    elif format == "table":
        if isinstance(data, list) and data and isinstance(data[0], dict):
            table = OutputFormatter.table(data, fields)
            console = Console()
            console.print(table)
            return ""
        return str(data)
    elif format == "csv":
        if isinstance(data, list) and data and isinstance(data[0], dict):
            import csv
            from io import StringIO

            output = StringIO()
            if fields:
                writer = csv.DictWriter(output, fieldnames=fields)
                writer.writeheader()
                for row in data:
                    writer.writerow({k: row.get(k, "") for k in fields})
            else:
                writer = csv.DictWriter(output, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)

            return output.getvalue()
        return str(data)
    elif format == "paths":
        if isinstance(data, list):
            return "\n".join(
                d.get("path", str(d)) if isinstance(d, dict) else str(d)
                for d in data
            )
        return str(data)
    else:
        # text format
        return str(data)
