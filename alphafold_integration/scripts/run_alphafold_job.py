"""CLI wrapper for running AlphaFold jobs from configuration files."""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import List

# Add parent directory to path to allow imports from alphafold_integration
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from alphafold_integration.config.schema import AlphaFoldJobConfig


def construct_command(config: AlphaFoldJobConfig) -> List[str]:
    """
    Construct the AlphaFold command from a job configuration.

    Args:
        config: AlphaFold job configuration.

    Returns:
        List of command arguments suitable for subprocess.run.
    """
    cmd = [
        config.alphafold_binary,
        f"--fasta_paths={config.sequence_fasta}",
        f"--output_dir={config.output_dir}",
        f"--model_preset={config.model_preset}",
        f"--max_template_date={config.max_template_date}",
        f"--db_preset={config.db_preset}",
    ]

    # Add GPU flag
    if config.use_gpu:
        cmd.append("--use_gpu_relax=true")
    else:
        cmd.append("--use_gpu_relax=false")

    # Add recycling iterations
    if config.num_recycle is not None:
        cmd.append(f"--num_multimer_predictions_per_model={config.num_recycle}")

    # Add extra arguments
    for key, value in config.extra_args.items():
        cmd.append(f"--{key}={value}")

    return cmd


def write_log_header(log_file: Path, config_path: Path, command: List[str]) -> None:
    """
    Write header information to the log file.

    Args:
        log_file: Path to the log file.
        config_path: Path to the config file used.
        command: The command that will be/was executed.
    """
    with open(log_file, 'a') as f:
        f.write("=" * 80 + "\n")
        f.write(f"AlphaFold Job Execution Log\n")
        f.write(f"Timestamp: {datetime.now().isoformat()}\n")
        f.write(f"Config: {config_path}\n")
        f.write(f"Command: {' '.join(command)}\n")
        f.write("=" * 80 + "\n\n")


def run_job(config: AlphaFoldJobConfig, config_path: Path, dry_run: bool = False) -> None:
    """
    Execute an AlphaFold job based on the provided configuration.

    Args:
        config: AlphaFold job configuration.
        config_path: Path to the config file (for logging).
        dry_run: If True, only print the command without executing.

    Raises:
        subprocess.CalledProcessError: If the AlphaFold command fails.
    """
    # Validate configuration
    config.validate()

    # Ensure output directory exists
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Ensure logs directory exists
    logs_dir = Path(__file__).parent.parent / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    # Create log file
    log_file = logs_dir / f"{config.job_name}.log"

    # Construct command
    command = construct_command(config)

    # Write log header
    write_log_header(log_file, config_path, command)

    # Print command
    print(f"Job: {config.job_name}")
    print(f"Config: {config_path}")
    print(f"Log: {log_file}")
    print(f"\nCommand:\n{' '.join(command)}\n")

    if dry_run:
        print("DRY RUN - Command not executed")
        print(f"\nNote: On some systems, you may need to activate the '{config.environment_name}' environment before running:")
        print(f"  conda activate {config.environment_name}")
        print(f"  # or")
        print(f"  source {config.environment_name}/bin/activate")
        return

    # Execute the command
    print("Executing AlphaFold job...")
    print("=" * 80)

    try:
        # Run with real-time output streaming
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        # Stream output to both console and log file
        with open(log_file, 'a') as log:
            for line in process.stdout:
                print(line, end='')
                log.write(line)

        # Wait for completion
        process.wait()

        if process.returncode != 0:
            raise subprocess.CalledProcessError(process.returncode, command)

        print("=" * 80)
        print(f"\nJob completed successfully!")
        print(f"Results: {output_dir}")
        print(f"Log: {log_file}")

    except subprocess.CalledProcessError as e:
        print(f"\nERROR: AlphaFold job failed with exit code {e.returncode}", file=sys.stderr)
        print(f"See log for details: {log_file}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nJob interrupted by user", file=sys.stderr)
        if process:
            process.terminate()
        sys.exit(1)


def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Run AlphaFold jobs from YAML configuration files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run to see the command without executing
  python -m alphafold_integration.scripts.run_alphafold_job \\
      --config alphafold_integration/jobs/example_monomer_job.yaml \\
      --dry-run

  # Run the job
  python -m alphafold_integration.scripts.run_alphafold_job \\
      --config alphafold_integration/jobs/example_monomer_job.yaml
        """
    )

    parser.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to YAML job configuration file"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the command without executing it"
    )

    args = parser.parse_args()

    # Check that config file exists
    if not args.config.exists():
        print(f"ERROR: Config file not found: {args.config}", file=sys.stderr)
        sys.exit(1)

    # Load configuration
    try:
        config = AlphaFoldJobConfig.from_yaml(args.config)
    except Exception as e:
        print(f"ERROR: Failed to load config: {e}", file=sys.stderr)
        sys.exit(1)

    # Run the job
    try:
        run_job(config, args.config, dry_run=args.dry_run)
    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        print("\nPlease check that all required files and paths exist.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
