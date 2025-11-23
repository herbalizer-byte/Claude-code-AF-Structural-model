# AlphaFold Integration

## Overview

This AlphaFold integration provides a thin orchestration layer for managing AlphaFold configurations, jobs, and provenance in a reproducible way.

**Important:** This repository does not ship AlphaFold model weights, databases, or the AlphaFold software itself. It provides:

- Configuration schemas and validation
- Job definition templates
- Wrapper scripts for running AlphaFold or ColabFold
- Provenance tracking through logs
- A modular, version-controlled approach to protein structure prediction workflows

The actual AlphaFold or ColabFold installation must be done separately on a suitable GPU host.

## Prerequisites

### Required

1. **AlphaFold or ColabFold Installation**
   - A GPU-enabled machine with AlphaFold or ColabFold installed
   - Access to the required protein sequence databases
   - See [AlphaFold Installation](https://github.com/deepmind/alphafold) or [ColabFold](https://github.com/sokrypton/ColabFold)

2. **Python Environment**
   - Python 3.8 or later
   - PyYAML for configuration parsing:
     ```bash
     pip install pyyaml
     ```

3. **For Development/Testing**
   - pytest for running tests:
     ```bash
     pip install pytest
     ```

## Directory Layout

```
alphafold_integration/
├── config/              # Configuration schemas and utilities
│   ├── schema.py        # AlphaFoldJobConfig dataclass
│   └── utils.py         # YAML load/save helpers
├── jobs/                # Job configuration files (YAML)
│   └── example_monomer_job.yaml
├── scripts/             # Wrapper scripts and CLI tools
│   ├── __init__.py
│   └── run_alphafold_job.py
├── logs/                # Job execution logs (created at runtime)
└── tests/               # Unit and integration tests
    ├── test_config_schema.py
    └── test_run_alphafold_job.py
```

## Creating a New Job

### Step 1: Define Your Job Configuration

Copy the example job configuration and customize it for your protein:

```bash
cp alphafold_integration/jobs/example_monomer_job.yaml \
   alphafold_integration/jobs/my_protein_job.yaml
```

### Step 2: Edit the Configuration

Edit `my_protein_job.yaml` with your specific parameters:

```yaml
job_name: my_protein_run
sequence_fasta: data/sequences/my_protein.fasta
output_dir: results/alphafold/my_protein_run
model_preset: monomer          # or "monomer_ptm", "multimer"
use_gpu: true
num_recycle: 3
max_template_date: '2023-01-01'
db_preset: reduced_dbs         # or "full_dbs"
alphafold_binary: /opt/alphafold/run_alphafold.py
environment_name: alphafold
extra_args:
  max_template_hits: '20'
  model_random_seed: '42'
```

### Key Configuration Fields

- **job_name**: Unique identifier for this prediction job
- **sequence_fasta**: Path to your input FASTA file
- **output_dir**: Where AlphaFold will write results
- **model_preset**:
  - `monomer` - Single chain proteins
  - `monomer_ptm` - Single chain with predicted TM-score
  - `multimer` - Protein complexes
- **use_gpu**: Enable GPU acceleration (recommended)
- **num_recycle**: Structure refinement iterations (3-5 typical)
- **max_template_date**: Cutoff for template structures (YYYY-MM-DD)
- **db_preset**:
  - `reduced_dbs` - Faster, lower accuracy
  - `full_dbs` - Slower, higher accuracy
- **alphafold_binary**: Path to `run_alphafold.py` or `colabfold_batch`
- **environment_name**: Conda/virtualenv name
- **extra_args**: Additional AlphaFold command-line arguments

## Running a Job

### Dry Run (Recommended First)

Test your configuration and see the exact command that will be executed:

```bash
python -m alphafold_integration.scripts.run_alphafold_job \
    --config alphafold_integration/jobs/my_protein_job.yaml \
    --dry-run
```

This will:
- Validate your configuration
- Show the constructed AlphaFold command
- Print environment activation instructions
- **Not** execute AlphaFold

### Execute the Job

Once you've verified the dry run output:

```bash
python -m alphafold_integration.scripts.run_alphafold_job \
    --config alphafold_integration/jobs/my_protein_job.yaml
```

This will:
- Validate all paths and configuration
- Create the output directory
- Execute AlphaFold with the specified parameters
- Stream output to console and log file
- Save a complete execution log in `alphafold_integration/logs/[job_name].log`

### Monitoring Progress

- **Console**: Real-time output is displayed during execution
- **Log Files**: Complete logs saved in `alphafold_integration/logs/`
- **Results**: PDB files and metrics in your specified `output_dir`

## Environment Management

### Conda Environments

If AlphaFold is installed in a conda environment, you may need to activate it before running jobs:

```bash
conda activate alphafold
python -m alphafold_integration.scripts.run_alphafold_job \
    --config alphafold_integration/jobs/my_protein_job.yaml
```

### Virtual Environments

For virtualenv installations:

```bash
source /path/to/alphafold_env/bin/activate
python -m alphafold_integration.scripts.run_alphafold_job \
    --config alphafold_integration/jobs/my_protein_job.yaml
```

### System-Wide Installations

If AlphaFold is installed system-wide, you can run jobs directly without environment activation.

## Examples

### Monomer Prediction

```yaml
job_name: insulin_monomer
sequence_fasta: data/sequences/insulin.fasta
output_dir: results/alphafold/insulin
model_preset: monomer_ptm
use_gpu: true
num_recycle: 3
max_template_date: '2023-01-01'
```

### Multimer Prediction

```yaml
job_name: antibody_antigen_complex
sequence_fasta: data/sequences/complex.fasta
output_dir: results/alphafold/complex
model_preset: multimer
use_gpu: true
num_recycle: 5
max_template_date: '2023-01-01'
```

### Using ColabFold

```yaml
job_name: colabfold_prediction
sequence_fasta: data/sequences/protein.fasta
output_dir: results/colabfold/protein
alphafold_binary: /usr/local/bin/colabfold_batch
model_preset: monomer
use_gpu: true
```

## Running Tests

To verify the integration is working correctly:

```bash
# Install test dependencies
pip install pytest pyyaml

# Run all tests
pytest alphafold_integration/tests/

# Run specific test file
pytest alphafold_integration/tests/test_config_schema.py

# Run with verbose output
pytest -v alphafold_integration/tests/
```

## Troubleshooting

### Config File Not Found

**Error:** `Config file not found: [path]`

**Solution:** Check the path to your YAML file. Use absolute paths or paths relative to your current directory.

### FASTA File Not Found

**Error:** `Sequence FASTA file not found at: [path]`

**Solution:** Ensure your FASTA file exists at the specified path. Check for typos in the `sequence_fasta` field.

### AlphaFold Binary Not Found

**Error:** `AlphaFold binary not found at: [path]`

**Solution:**
- Verify AlphaFold is installed
- Check the `alphafold_binary` path in your config
- For system installations, try `which run_alphafold.py`

### PyYAML Not Installed

**Error:** `PyYAML is required for AlphaFold config parsing`

**Solution:**
```bash
pip install pyyaml
```

### GPU Not Available

If GPU is not available but `use_gpu: true` is set, AlphaFold may fail or fall back to CPU (very slow).

**Solution:** Either enable GPU support or set `use_gpu: false` in your config (not recommended for production use).

## Best Practices

1. **Version Control**: Commit your job configurations to track prediction parameters
2. **Naming Conventions**: Use descriptive job names that indicate the protein and purpose
3. **Dry Runs**: Always test with `--dry-run` before executing expensive predictions
4. **Log Retention**: Keep log files for reproducibility and debugging
5. **Database Dates**: Set `max_template_date` appropriately for your research context
6. **Resource Planning**: Monitor GPU memory usage and adjust batch sizes accordingly

## Integration with Other Tools

This wrapper can be integrated into larger workflows:

- **Snakemake/Nextflow**: Import job configs in pipeline definitions
- **Job Schedulers**: Wrap with SLURM/PBS scripts for HPC clusters
- **CI/CD**: Automated structure prediction in research pipelines
- **Notebooks**: Load configs in Jupyter for interactive analysis

## Further Reading

- [AlphaFold Documentation](https://github.com/deepmind/alphafold)
- [ColabFold Documentation](https://github.com/sokrypton/ColabFold)
- [AlphaFold Database](https://alphafold.ebi.ac.uk/)
- [Protein Data Bank](https://www.rcsb.org/)
