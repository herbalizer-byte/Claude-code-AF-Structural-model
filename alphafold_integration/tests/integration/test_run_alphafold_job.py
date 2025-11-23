"""Tests for the AlphaFold job runner CLI."""
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from alphafold_integration.config.schema import AlphaFoldJobConfig
from alphafold_integration.scripts.run_alphafold_job import (
    construct_command,
    run_job,
    write_log_header,
)


def test_construct_command_basic():
    """Test command construction with basic configuration."""
    config = AlphaFoldJobConfig(
        job_name="test_job",
        sequence_fasta="input.fasta",
        output_dir="output",
        model_preset="monomer",
        alphafold_binary="/path/to/run_alphafold.py",
    )

    command = construct_command(config)

    assert "/path/to/run_alphafold.py" in command
    assert "--fasta_paths=input.fasta" in command
    assert "--output_dir=output" in command
    assert "--model_preset=monomer" in command
    assert "--use_gpu_relax=true" in command


def test_construct_command_with_gpu_disabled():
    """Test command construction with GPU disabled."""
    config = AlphaFoldJobConfig(
        job_name="test_job",
        sequence_fasta="input.fasta",
        output_dir="output",
        use_gpu=False,
        alphafold_binary="/path/to/run_alphafold.py",
    )

    command = construct_command(config)
    assert "--use_gpu_relax=false" in command


def test_construct_command_with_extra_args():
    """Test command construction with extra arguments."""
    config = AlphaFoldJobConfig(
        job_name="test_job",
        sequence_fasta="input.fasta",
        output_dir="output",
        alphafold_binary="/path/to/run_alphafold.py",
        extra_args={
            "model_random_seed": "42",
            "max_template_hits": "20",
        }
    )

    command = construct_command(config)
    assert "--model_random_seed=42" in command
    assert "--max_template_hits=20" in command


def test_write_log_header():
    """Test writing log header information."""
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        config_path = Path("test_config.yaml")
        command = ["/path/to/run_alphafold.py", "--fasta_paths=input.fasta"]

        write_log_header(log_file, config_path, command)

        # Read and verify log content
        content = log_file.read_text()
        assert "AlphaFold Job Execution Log" in content
        assert "test_config.yaml" in content
        assert "/path/to/run_alphafold.py" in content


def test_run_job_dry_run(capsys):
    """Test running a job in dry-run mode."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create dummy FASTA file
        fasta_path = Path(tmpdir) / "test.fasta"
        fasta_path.write_text(">seq1\nMGHHHHHH\n")

        # Create dummy binary
        binary_path = Path(tmpdir) / "run_alphafold.py"
        binary_path.write_text("#!/usr/bin/env python3\n")

        # Create config
        config = AlphaFoldJobConfig(
            job_name="test_dry_run",
            sequence_fasta=str(fasta_path),
            output_dir=str(Path(tmpdir) / "output"),
            alphafold_binary=str(binary_path),
        )

        # Create config YAML
        config_path = Path(tmpdir) / "config.yaml"
        config.to_yaml(config_path)

        # Run in dry-run mode
        run_job(config, config_path, dry_run=True)

        # Check output
        captured = capsys.readouterr()
        assert "DRY RUN" in captured.out
        assert "test_dry_run" in captured.out
        assert str(binary_path) in captured.out


def test_run_job_with_subprocess_mock(monkeypatch):
    """Test running a job with mocked subprocess execution."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create dummy FASTA file
        fasta_path = Path(tmpdir) / "test.fasta"
        fasta_path.write_text(">seq1\nMGHHHHHH\n")

        # Create dummy binary
        binary_path = Path(tmpdir) / "run_alphafold.py"
        binary_path.write_text("#!/usr/bin/env python3\n")

        # Setup logs directory in the test environment
        logs_dir = Path(tmpdir) / "logs"
        logs_dir.mkdir()

        # Create config
        config = AlphaFoldJobConfig(
            job_name="test_subprocess",
            sequence_fasta=str(fasta_path),
            output_dir=str(Path(tmpdir) / "output"),
            alphafold_binary=str(binary_path),
        )

        # Create config YAML
        config_path = Path(tmpdir) / "config.yaml"
        config.to_yaml(config_path)

        # Mock subprocess.Popen
        mock_process = MagicMock()
        mock_process.stdout = ["Output line 1\n", "Output line 2\n"]
        mock_process.returncode = 0
        mock_process.wait.return_value = None

        # Patch the logs directory path in the run_job function
        original_file = Path(__file__).parent.parent / "scripts" / "run_alphafold_job.py"

        with patch('subprocess.Popen', return_value=mock_process):
            with patch('alphafold_integration.scripts.run_alphafold_job.Path') as mock_path:
                # Make Path work normally except for the logs directory
                mock_path.side_effect = lambda x: Path(x) if x != logs_dir else logs_dir

                # Mock the __file__ path to point to our temp logs dir
                with patch('alphafold_integration.scripts.run_alphafold_job.__file__', str(Path(tmpdir) / "scripts" / "run_alphafold_job.py")):
                    # Create the mocked script path structure
                    (Path(tmpdir) / "scripts").mkdir(exist_ok=True)

                    # Run the job (not dry-run)
                    run_job(config, config_path, dry_run=False)

        # Verify subprocess.Popen was called
        mock_process.wait.assert_called_once()


def test_run_job_validation_error():
    """Test that run_job fails when validation fails."""
    pytest.importorskip("yaml")  # Skip if PyYAML not installed

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create config with missing FASTA file
        config = AlphaFoldJobConfig(
            job_name="test_validation",
            sequence_fasta="nonexistent.fasta",
            output_dir=str(Path(tmpdir) / "output"),
            alphafold_binary="/fake/binary.py",
        )

        config_path = Path(tmpdir) / "config.yaml"

        # Expect FileNotFoundError during validation
        with pytest.raises(FileNotFoundError):
            run_job(config, config_path, dry_run=False)


def test_construct_command_multimer_preset():
    """Test command construction for multimer preset."""
    config = AlphaFoldJobConfig(
        job_name="test_multimer",
        sequence_fasta="input.fasta",
        output_dir="output",
        model_preset="multimer",
        num_recycle=5,
        alphafold_binary="/path/to/run_alphafold.py",
    )

    command = construct_command(config)
    assert "--model_preset=multimer" in command
    assert "--num_multimer_predictions_per_model=5" in command
