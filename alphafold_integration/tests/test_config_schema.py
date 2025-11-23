"""Tests for AlphaFold job configuration schema."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from alphafold_integration.config.schema import AlphaFoldJobConfig


def test_config_creation():
    """Test creating a basic AlphaFoldJobConfig instance."""
    config = AlphaFoldJobConfig(
        job_name="test_job",
        sequence_fasta="test.fasta",
        output_dir="output",
        model_preset="monomer",
    )

    assert config.job_name == "test_job"
    assert config.sequence_fasta == "test.fasta"
    assert config.output_dir == "output"
    assert config.model_preset == "monomer"
    assert config.use_gpu is True  # default
    assert config.num_recycle == 3  # default
    assert config.extra_args == {}  # default


def test_config_with_extra_args():
    """Test creating a config with extra arguments."""
    config = AlphaFoldJobConfig(
        job_name="test_job",
        sequence_fasta="test.fasta",
        output_dir="output",
        extra_args={"model_random_seed": "42", "max_template_hits": "20"}
    )

    assert config.extra_args["model_random_seed"] == "42"
    assert config.extra_args["max_template_hits"] == "20"


def test_config_yaml_roundtrip():
    """Test saving and loading a config to/from YAML."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = Path(tmpdir) / "test_config.yaml"

        # Create original config
        original_config = AlphaFoldJobConfig(
            job_name="roundtrip_test",
            sequence_fasta="input.fasta",
            output_dir="output",
            model_preset="monomer_ptm",
            use_gpu=False,
            num_recycle=5,
            max_template_date="2022-12-31",
            db_preset="full_dbs",
            alphafold_binary="/usr/local/bin/run_alphafold.py",
            environment_name="af_env",
            extra_args={"custom_param": "value"}
        )

        # Save to YAML
        original_config.to_yaml(config_path)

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


def test_config_from_yaml_missing_file():
    """Test loading from a non-existent YAML file."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with pytest.raises(FileNotFoundError):
        AlphaFoldJobConfig.from_yaml(Path("nonexistent.yaml"))


def test_config_validation_missing_fields():
    """Test validation catches missing required fields."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create dummy files for validation
        fasta_path = Path(tmpdir) / "test.fasta"
        fasta_path.write_text(">seq1\nMGHHHHHH\n")

        binary_path = Path(tmpdir) / "run_alphafold.py"
        binary_path.write_text("#!/usr/bin/env python3\n")

        # Valid config
        config = AlphaFoldJobConfig(
            job_name="test",
            sequence_fasta=str(fasta_path),
            output_dir=str(tmpdir),
            alphafold_binary=str(binary_path),
        )
        config.validate()  # Should not raise

        # Missing job_name
        config_no_name = AlphaFoldJobConfig(
            job_name="",
            sequence_fasta=str(fasta_path),
            output_dir=str(tmpdir),
            alphafold_binary=str(binary_path),
        )
        with pytest.raises(ValueError, match="job_name"):
            config_no_name.validate()


def test_config_validation_missing_files():
    """Test validation catches missing files."""
    # Missing FASTA file
    with tempfile.TemporaryDirectory() as tmpdir:
        binary_path = Path(tmpdir) / "run_alphafold.py"
        binary_path.write_text("#!/usr/bin/env python3\n")

        config = AlphaFoldJobConfig(
            job_name="test",
            sequence_fasta="nonexistent.fasta",
            output_dir=str(tmpdir),
            alphafold_binary=str(binary_path),
        )
        with pytest.raises(FileNotFoundError, match="FASTA"):
            config.validate()

    # Missing binary file
    with tempfile.TemporaryDirectory() as tmpdir:
        fasta_path = Path(tmpdir) / "test.fasta"
        fasta_path.write_text(">seq1\nMGHHHHHH\n")

        config = AlphaFoldJobConfig(
            job_name="test",
            sequence_fasta=str(fasta_path),
            output_dir=str(tmpdir),
            alphafold_binary="/nonexistent/binary.py",
        )
        with pytest.raises(FileNotFoundError, match="binary"):
            config.validate()


def test_load_example_job():
    """Test loading the example monomer job configuration."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    # Get path to example job
    repo_root = Path(__file__).parent.parent.parent
    example_path = repo_root / "alphafold_integration" / "jobs" / "example_monomer_job.yaml"

    if not example_path.exists():
        pytest.skip("Example job file not found")

    # Load the example config
    config = AlphaFoldJobConfig.from_yaml(example_path)

    # Verify key fields
    assert config.job_name == "example_monomer_run"
    assert config.model_preset == "monomer"
    assert config.use_gpu is True
    assert config.num_recycle == 3
