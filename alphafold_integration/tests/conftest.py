"""Shared test fixtures for AlphaFold integration tests."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Generator

import pytest


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """
    Create a temporary directory for test files.

    Yields:
        Path to a temporary directory that will be cleaned up after the test.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_fasta_file(temp_dir: Path) -> Path:
    """
    Create a mock FASTA file for testing.

    Args:
        temp_dir: Temporary directory fixture.

    Returns:
        Path to the created FASTA file.
    """
    fasta_path = temp_dir / "test_sequence.fasta"
    fasta_path.write_text(
        ">test_protein\n"
        "MGHHHHHHMGHHHHHHMGHHHHHHMGHHHHHH\n"
    )
    return fasta_path


@pytest.fixture
def mock_alphafold_binary(temp_dir: Path) -> Path:
    """
    Create a mock AlphaFold binary for testing.

    Args:
        temp_dir: Temporary directory fixture.

    Returns:
        Path to the created binary file.
    """
    binary_path = temp_dir / "run_alphafold.py"
    binary_path.write_text(
        "#!/usr/bin/env python3\n"
        "# Mock AlphaFold binary for testing\n"
    )
    binary_path.chmod(0o755)
    return binary_path


@pytest.fixture
def sample_job_config_dict(temp_dir: Path, mock_fasta_file: Path, mock_alphafold_binary: Path) -> dict:
    """
    Create a sample job configuration dictionary.

    Args:
        temp_dir: Temporary directory fixture.
        mock_fasta_file: Mock FASTA file fixture.
        mock_alphafold_binary: Mock binary fixture.

    Returns:
        Dictionary with sample configuration values.
    """
    return {
        "job_name": "test_job",
        "sequence_fasta": str(mock_fasta_file),
        "output_dir": str(temp_dir / "output"),
        "model_preset": "monomer",
        "use_gpu": True,
        "num_recycle": 3,
        "max_template_date": "2023-01-01",
        "db_preset": "reduced_dbs",
        "alphafold_binary": str(mock_alphafold_binary),
        "environment_name": "alphafold",
        "extra_args": {},
    }
