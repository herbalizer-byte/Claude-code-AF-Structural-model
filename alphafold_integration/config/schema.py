"""Schema definitions for AlphaFold job configurations."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict

from .utils import load_yaml, save_yaml


@dataclass
class AlphaFoldJobConfig:
    """
    Configuration for an AlphaFold prediction job.

    Attributes:
        job_name: Unique identifier for this job.
        sequence_fasta: Path to input FASTA file containing protein sequence(s).
        output_dir: Directory where AlphaFold will write results.
        model_preset: AlphaFold model type (e.g., "monomer", "monomer_ptm", "multimer").
        use_gpu: Whether to use GPU acceleration.
        num_recycle: Number of recycling iterations for structure refinement.
        max_template_date: Maximum template release date in YYYY-MM-DD format.
        db_preset: Database preset to use (e.g., "full_dbs", "reduced_dbs").
        alphafold_binary: Path to run_alphafold.py or colabfold_batch executable.
        environment_name: Conda environment or virtualenv name for AlphaFold.
        extra_args: Additional command-line arguments as key-value pairs.
    """

    job_name: str
    sequence_fasta: str
    output_dir: str
    model_preset: str = "monomer"
    use_gpu: bool = True
    num_recycle: int = 3
    max_template_date: str = "2023-01-01"
    db_preset: str = "reduced_dbs"
    alphafold_binary: str = "/opt/alphafold/run_alphafold.py"
    environment_name: str = "alphafold"
    extra_args: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: Path) -> AlphaFoldJobConfig:
        """
        Load a job configuration from a YAML file.

        Args:
            path: Path to the YAML config file.

        Returns:
            AlphaFoldJobConfig instance populated with data from the file.

        Raises:
            FileNotFoundError: If the config file does not exist.
            RuntimeError: If PyYAML is not installed.
        """
        if isinstance(path, str):
            path = Path(path)

        data = load_yaml(path)
        return cls(**data)

    def to_yaml(self, path: Path) -> None:
        """
        Save this job configuration to a YAML file.

        Args:
            path: Path where the YAML file should be written.

        Raises:
            RuntimeError: If PyYAML is not installed.
        """
        if isinstance(path, str):
            path = Path(path)

        data = asdict(self)
        save_yaml(data, path)

    def validate(self) -> None:
        """
        Validate the configuration.

        Raises:
            ValueError: If any required field is missing or invalid.
            FileNotFoundError: If critical paths do not exist.
        """
        if not self.job_name:
            raise ValueError("job_name is required")

        if not self.sequence_fasta:
            raise ValueError("sequence_fasta is required")

        if not self.output_dir:
            raise ValueError("output_dir is required")

        if not self.alphafold_binary:
            raise ValueError("alphafold_binary is required")

        # Check that the binary exists
        binary_path = Path(self.alphafold_binary)
        if not binary_path.exists():
            raise FileNotFoundError(
                f"AlphaFold binary not found at: {self.alphafold_binary}"
            )

        # Check that the FASTA file exists
        fasta_path = Path(self.sequence_fasta)
        if not fasta_path.exists():
            raise FileNotFoundError(
                f"Sequence FASTA file not found at: {self.sequence_fasta}"
            )
