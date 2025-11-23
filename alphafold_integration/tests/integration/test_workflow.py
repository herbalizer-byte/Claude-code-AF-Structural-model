"""Integration tests for the complete AlphaFold workflow."""
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from alphafold_integration.config.schema import AlphaFoldJobConfig
from alphafold_integration.scripts.run_alphafold_job import run_job


def test_complete_workflow_dry_run(temp_dir, mock_fasta_file, mock_alphafold_binary, capsys):
    """Test the complete workflow in dry-run mode."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    # Create a config
    config = AlphaFoldJobConfig(
        job_name="integration_test",
        sequence_fasta=str(mock_fasta_file),
        output_dir=str(temp_dir / "output"),
        model_preset="monomer_ptm",
        use_gpu=True,
        num_recycle=5,
        alphafold_binary=str(mock_alphafold_binary),
        extra_args={"model_random_seed": "42"},
    )

    # Save config to YAML
    config_path = temp_dir / "config.yaml"
    config.to_yaml(config_path)

    # Reload config from YAML
    loaded_config = AlphaFoldJobConfig.from_yaml(config_path)

    # Run in dry-run mode
    run_job(loaded_config, config_path, dry_run=True)

    # Check console output
    captured = capsys.readouterr()
    assert "DRY RUN" in captured.out
    assert "integration_test" in captured.out
    assert "--model_preset=monomer_ptm" in captured.out
    assert "--model_random_seed=42" in captured.out


def test_workflow_creates_output_directory(temp_dir, mock_fasta_file, mock_alphafold_binary):
    """Test that the workflow creates the output directory."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    output_dir = temp_dir / "new_output_dir"
    assert not output_dir.exists()

    config = AlphaFoldJobConfig(
        job_name="test_output_creation",
        sequence_fasta=str(mock_fasta_file),
        output_dir=str(output_dir),
        alphafold_binary=str(mock_alphafold_binary),
    )

    config_path = temp_dir / "config.yaml"
    config.to_yaml(config_path)

    # Run in dry-run mode (which still creates output dir)
    run_job(config, config_path, dry_run=True)

    # Output directory should be created
    assert output_dir.exists()
    assert output_dir.is_dir()


def test_config_yaml_compatibility(temp_dir):
    """Test that configs saved and loaded maintain compatibility."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    # Create sample files
    fasta_path = temp_dir / "test.fasta"
    fasta_path.write_text(">seq1\nMGHHHHHH\n")

    binary_path = temp_dir / "run_alphafold.py"
    binary_path.write_text("#!/usr/bin/env python3\n")

    # Create config with all options
    original_config = AlphaFoldJobConfig(
        job_name="compat_test",
        sequence_fasta=str(fasta_path),
        output_dir=str(temp_dir / "output"),
        model_preset="multimer",
        use_gpu=False,
        num_recycle=7,
        max_template_date="2022-06-15",
        db_preset="full_dbs",
        alphafold_binary=str(binary_path),
        environment_name="custom_env",
        extra_args={
            "param1": "value1",
            "param2": "value2",
        },
    )

    # Save to YAML
    config_path = temp_dir / "compat_config.yaml"
    original_config.to_yaml(config_path)

    # Read the raw YAML content
    yaml_content = config_path.read_text()

    # Verify key fields are in the YAML
    assert "job_name: compat_test" in yaml_content
    assert "model_preset: multimer" in yaml_content
    assert "use_gpu: false" in yaml_content

    # Load from YAML
    loaded_config = AlphaFoldJobConfig.from_yaml(config_path)

    # Verify all fields match
    assert loaded_config.job_name == original_config.job_name
    assert loaded_config.sequence_fasta == original_config.sequence_fasta
    assert loaded_config.output_dir == original_config.output_dir
    assert loaded_config.model_preset == original_config.model_preset
    assert loaded_config.use_gpu == original_config.use_gpu
    assert loaded_config.num_recycle == original_config.num_recycle
    assert loaded_config.max_template_date == original_config.max_template_date
    assert loaded_config.db_preset == original_config.db_preset
    assert loaded_config.alphafold_binary == original_config.alphafold_binary
    assert loaded_config.environment_name == original_config.environment_name
    assert loaded_config.extra_args == original_config.extra_args


def test_multiple_configs_in_sequence(temp_dir):
    """Test running multiple configurations in sequence."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    # Create shared resources
    fasta_path = temp_dir / "sequence.fasta"
    fasta_path.write_text(">test\nMGHHHHHH\n")

    binary_path = temp_dir / "run_alphafold.py"
    binary_path.write_text("#!/usr/bin/env python3\n")

    # Create multiple configs
    configs = []
    for i in range(3):
        config = AlphaFoldJobConfig(
            job_name=f"job_{i}",
            sequence_fasta=str(fasta_path),
            output_dir=str(temp_dir / f"output_{i}"),
            model_preset="monomer",
            alphafold_binary=str(binary_path),
        )
        config_path = temp_dir / f"config_{i}.yaml"
        config.to_yaml(config_path)
        configs.append((config, config_path))

    # Validate all configs
    for config, config_path in configs:
        loaded_config = AlphaFoldJobConfig.from_yaml(config_path)
        loaded_config.validate()
        assert loaded_config.job_name == config.job_name
