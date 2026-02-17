"""
Configuration handling for pymdbase.

Manages mdbase.yaml configuration files.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from ruamel.yaml import YAML

from pymdbase.core.errors import (
    InvalidConfigError,
    MissingConfigError,
    UnsupportedVersionError,
)


SUPPORTED_SPEC_VERSIONS = ["0.2.0", "0.2.1"]


@dataclass
class Config:
    """
    Collection configuration from mdbase.yaml.

    Attributes:
        root: Collection root directory
        name: Collection name
        description: Collection description
        spec_version: MDBase spec version
        types_folder: Directory containing type definitions
        strictness: Default strictness level
        id_field: Field to use as document ID
        extra: Additional configuration options
    """
    root: Path
    name: str = "Untitled Collection"
    description: str = ""
    spec_version: str = "0.2.0"
    types_folder: str = "_types"
    strictness: str = "permissive"  # permissive, warn, strict
    id_field: str = "id"
    extra: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def find_root(cls, start: Path) -> Optional[Path]:
        """
        Find collection root by looking for mdbase.yaml.

        Args:
            start: Starting directory

        Returns:
            Collection root path or None if not found
        """
        current = start.resolve()
        while current != current.parent:
            config_path = current / "mdbase.yaml"
            if config_path.exists():
                return current
            current = current.parent
        return None

    @classmethod
    def load(cls, root: Path) -> "Config":
        """
        Load configuration from mdbase.yaml.

        Args:
            root: Collection root directory

        Returns:
            Config instance

        Raises:
            MissingConfigError: If mdbase.yaml not found
            InvalidConfigError: If configuration is invalid
            UnsupportedVersionError: If spec version not supported
        """
        config_path = root / "mdbase.yaml"
        if not config_path.exists():
            raise MissingConfigError(
                f"No mdbase.yaml found in {root}",
                {"root": str(root)},
            )

        yaml = YAML()
        try:
            with open(config_path, "r") as f:
                data = yaml.load(f) or {}
        except Exception as e:
            raise InvalidConfigError(
                f"Failed to parse mdbase.yaml: {e}",
                {"config_file": str(config_path), "error": str(e)},
            )

        # Validate spec version
        spec_version = data.get("spec_version", "0.2.0")
        if spec_version not in SUPPORTED_SPEC_VERSIONS:
            raise UnsupportedVersionError(
                f"Unsupported spec version: {spec_version}",
                {"spec_version": spec_version, "supported": SUPPORTED_SPEC_VERSIONS},
            )

        return cls(
            root=root,
            name=data.get("name", "Untitled Collection"),
            description=data.get("description", ""),
            spec_version=spec_version,
            types_folder=data.get("types_folder", "_types"),
            strictness=data.get("strictness", "permissive"),
            id_field=data.get("id_field", "id"),
            extra={k: v for k, v in data.items()
                   if k not in ["name", "description", "spec_version",
                               "types_folder", "strictness", "id_field"]},
        )

    def save(self) -> None:
        """Save configuration to mdbase.yaml."""
        config_path = self.root / "mdbase.yaml"
        yaml = YAML()
        yaml.preserve_quotes = True
        yaml.default_flow_style = False

        data = {
            "name": self.name,
            "spec_version": self.spec_version,
            "types_folder": self.types_folder,
        }
        if self.description:
            data["description"] = self.description
        if self.strictness != "permissive":
            data["strictness"] = self.strictness
        if self.id_field != "id":
            data["id_field"] = self.id_field
        data.update(self.extra)

        with open(config_path, "w") as f:
            yaml.dump(data, f)

    @classmethod
    def create(
        cls,
        root: Path,
        name: str = "Untitled Collection",
        description: str = "",
        spec_version: str = "0.2.0",
        types_folder: str = "_types",
    ) -> "Config":
        """
        Create a new configuration.

        Args:
            root: Collection root directory
            name: Collection name
            description: Collection description
            spec_version: MDBase spec version
            types_folder: Directory for type definitions

        Returns:
            New Config instance
        """
        config = cls(
            root=root,
            name=name,
            description=description,
            spec_version=spec_version,
            types_folder=types_folder,
        )
        return config

    @property
    def types_path(self) -> Path:
        """Path to types directory."""
        return self.root / self.types_folder

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "name": self.name,
            "spec_version": self.spec_version,
            "types_folder": self.types_folder,
        }
        if self.description:
            result["description"] = self.description
        if self.strictness != "permissive":
            result["strictness"] = self.strictness
        if self.id_field != "id":
            result["id_field"] = self.id_field
        result.update(self.extra)
        return result
