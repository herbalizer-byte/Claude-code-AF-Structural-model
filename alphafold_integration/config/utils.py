"""Utility functions for config file handling."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict


def load_yaml(path: Path) -> Dict[str, Any]:
    """
    Load a YAML file and return its contents as a dictionary.

    Args:
        path: Path to the YAML file to load.

    Returns:
        Dictionary containing the parsed YAML data.

    Raises:
        RuntimeError: If PyYAML is not installed.
        FileNotFoundError: If the file does not exist.
    """
    try:
        import yaml
    except ImportError:
        raise RuntimeError(
            "PyYAML is required for AlphaFold config parsing. "
            "Install it with: pip install pyyaml"
        )

    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, 'r') as f:
        data = yaml.safe_load(f)

    return data if data is not None else {}


def save_yaml(data: Dict[str, Any], path: Path) -> None:
    """
    Save a dictionary to a YAML file.

    Args:
        data: Dictionary to save as YAML.
        path: Path where the YAML file should be written.

    Raises:
        RuntimeError: If PyYAML is not installed.
    """
    try:
        import yaml
    except ImportError:
        raise RuntimeError(
            "PyYAML is required for AlphaFold config parsing. "
            "Install it with: pip install pyyaml"
        )

    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, 'w') as f:
        yaml.safe_dump(data, f, default_flow_style=False, sort_keys=False)
