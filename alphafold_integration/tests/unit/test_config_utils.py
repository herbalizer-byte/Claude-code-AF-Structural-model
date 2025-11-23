"""Tests for configuration utility functions."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from alphafold_integration.config.utils import load_yaml, save_yaml


def test_save_and_load_yaml():
    """Test saving and loading YAML files."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        yaml_path = Path(tmpdir) / "test.yaml"

        # Test data
        data = {
            "key1": "value1",
            "key2": 42,
            "key3": ["item1", "item2"],
            "key4": {"nested": "value"}
        }

        # Save YAML
        save_yaml(data, yaml_path)

        # Verify file exists
        assert yaml_path.exists()

        # Load YAML
        loaded_data = load_yaml(yaml_path)

        # Verify data matches
        assert loaded_data == data


def test_load_yaml_missing_file():
    """Test loading a non-existent YAML file raises FileNotFoundError."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with pytest.raises(FileNotFoundError):
        load_yaml(Path("nonexistent_file.yaml"))


def test_save_yaml_creates_directory():
    """Test that save_yaml creates parent directories if needed."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        yaml_path = Path(tmpdir) / "subdir" / "nested" / "test.yaml"

        data = {"test": "data"}
        save_yaml(data, yaml_path)

        assert yaml_path.exists()
        loaded_data = load_yaml(yaml_path)
        assert loaded_data == data


def test_yaml_with_special_characters():
    """Test YAML handling of special characters and unicode."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        yaml_path = Path(tmpdir) / "special.yaml"

        data = {
            "unicode": "Protein α-helix β-sheet",
            "quotes": 'String with "quotes"',
            "newlines": "Line1\nLine2\nLine3",
            "symbols": "!@#$%^&*()",
        }

        save_yaml(data, yaml_path)
        loaded_data = load_yaml(yaml_path)

        assert loaded_data == data
