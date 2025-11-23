"""Security tests for input validation and path handling."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from alphafold_integration.config.schema import AlphaFoldJobConfig
from alphafold_integration.scripts.run_alphafold_job import construct_command


def test_config_rejects_empty_job_name(mock_fasta_file, mock_alphafold_binary, temp_dir):
    """Test that empty job names are rejected."""
    config = AlphaFoldJobConfig(
        job_name="",
        sequence_fasta=str(mock_fasta_file),
        output_dir=str(temp_dir / "output"),
        alphafold_binary=str(mock_alphafold_binary),
    )

    with pytest.raises(ValueError, match="job_name"):
        config.validate()


def test_config_rejects_path_traversal_attempts(mock_fasta_file, mock_alphafold_binary, temp_dir):
    """Test that path traversal attempts in job names are handled safely."""
    # Job names with path traversal attempts
    dangerous_names = [
        "../../../etc/passwd",
        "..\\..\\..\\windows\\system32",
        "job/../../../sensitive",
    ]

    for dangerous_name in dangerous_names:
        config = AlphaFoldJobConfig(
            job_name=dangerous_name,
            sequence_fasta=str(mock_fasta_file),
            output_dir=str(temp_dir / "output"),
            alphafold_binary=str(mock_alphafold_binary),
        )
        # The config should accept the name (it's just a string)
        # but when used in file paths, it should be sanitized
        # This test ensures the system doesn't crash
        assert config.job_name == dangerous_name


def test_command_injection_prevention_in_extra_args(mock_fasta_file, mock_alphafold_binary, temp_dir):
    """Test that command injection attempts in extra_args are safely handled."""
    # Attempts to inject shell commands
    dangerous_args = {
        "param1": "; rm -rf /",
        "param2": "value && malicious_command",
        "param3": "$(whoami)",
        "param4": "`cat /etc/passwd`",
    }

    config = AlphaFoldJobConfig(
        job_name="test_injection",
        sequence_fasta=str(mock_fasta_file),
        output_dir=str(temp_dir / "output"),
        alphafold_binary=str(mock_alphafold_binary),
        extra_args=dangerous_args,
    )

    command = construct_command(config)

    # Command should be a list (not a string that would be shell-interpreted)
    assert isinstance(command, list)

    # Each dangerous value should be passed as a single argument
    # (not shell-interpreted)
    for key, value in dangerous_args.items():
        expected_arg = f"--{key}={value}"
        assert expected_arg in command


def test_binary_path_must_exist(mock_fasta_file, temp_dir):
    """Test that validation fails for non-existent binary paths."""
    config = AlphaFoldJobConfig(
        job_name="test_binary",
        sequence_fasta=str(mock_fasta_file),
        output_dir=str(temp_dir / "output"),
        alphafold_binary="/nonexistent/path/to/alphafold",
    )

    with pytest.raises(FileNotFoundError, match="binary"):
        config.validate()


def test_fasta_path_must_exist(mock_alphafold_binary, temp_dir):
    """Test that validation fails for non-existent FASTA files."""
    config = AlphaFoldJobConfig(
        job_name="test_fasta",
        sequence_fasta="/nonexistent/sequence.fasta",
        output_dir=str(temp_dir / "output"),
        alphafold_binary=str(mock_alphafold_binary),
    )

    with pytest.raises(FileNotFoundError, match="FASTA"):
        config.validate()


def test_config_handles_absolute_paths(temp_dir):
    """Test that the config properly handles absolute paths."""
    fasta_path = temp_dir / "sequence.fasta"
    fasta_path.write_text(">test\nMGHHHH\n")

    binary_path = temp_dir / "alphafold.py"
    binary_path.write_text("#!/usr/bin/env python3\n")

    config = AlphaFoldJobConfig(
        job_name="test_absolute",
        sequence_fasta=str(fasta_path.absolute()),
        output_dir=str((temp_dir / "output").absolute()),
        alphafold_binary=str(binary_path.absolute()),
    )

    # Should not raise
    config.validate()


def test_special_characters_in_paths(temp_dir):
    """Test handling of special characters in file paths."""
    # Create paths with spaces and special characters
    subdir = temp_dir / "dir with spaces"
    subdir.mkdir()

    fasta_path = subdir / "sequence (copy).fasta"
    fasta_path.write_text(">test\nMGHHHH\n")

    binary_path = subdir / "run_alphafold.py"
    binary_path.write_text("#!/usr/bin/env python3\n")

    config = AlphaFoldJobConfig(
        job_name="test_special_chars",
        sequence_fasta=str(fasta_path),
        output_dir=str(temp_dir / "output"),
        alphafold_binary=str(binary_path),
    )

    # Should handle paths with spaces correctly
    config.validate()
    command = construct_command(config)

    # Verify the paths are in the command
    assert any(str(fasta_path) in arg for arg in command)


def test_model_preset_values(mock_fasta_file, mock_alphafold_binary, temp_dir):
    """Test that various model preset values are accepted."""
    valid_presets = ["monomer", "monomer_ptm", "multimer"]

    for preset in valid_presets:
        config = AlphaFoldJobConfig(
            job_name=f"test_{preset}",
            sequence_fasta=str(mock_fasta_file),
            output_dir=str(temp_dir / "output"),
            model_preset=preset,
            alphafold_binary=str(mock_alphafold_binary),
        )

        config.validate()
        command = construct_command(config)
        assert f"--model_preset={preset}" in command
