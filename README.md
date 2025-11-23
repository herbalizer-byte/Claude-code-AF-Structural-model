# AlphaFold Integration

[![Test Suite](https://github.com/herbalizer-byte/Claude-code-AF-Structural-model/workflows/Test%20Suite/badge.svg)](https://github.com/herbalizer-byte/Claude-code-AF-Structural-model/actions)
[![Coverage](https://img.shields.io/badge/coverage-75%25-brightgreen)](htmlcov/index.html)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A lightweight orchestration layer for managing AlphaFold configurations, jobs, and provenance in a reproducible way.

## Quick Start

```bash
# Install dependencies
pip install -r requirements-dev.txt

# Run tests
pytest alphafold_integration/tests/

# Check code quality
black --check alphafold_integration/
ruff check alphafold_integration/
mypy alphafold_integration/
```

## Features

- ✅ **Configuration Management**: YAML-based job configurations with validation
- ✅ **Reproducibility**: Version-controlled job definitions and provenance tracking
- ✅ **Flexible Execution**: Support for AlphaFold and ColabFold
- ✅ **Comprehensive Testing**: Unit, integration, and security tests with 75%+ coverage
- ✅ **CI/CD Ready**: GitHub Actions workflows for testing and deployment
- ✅ **Type Safety**: Full type annotations with mypy checking
- ✅ **Code Quality**: Automated formatting (Black) and linting (Ruff)

## Project Structure

```
.
├── alphafold_integration/          # Main package
│   ├── config/                     # Configuration schemas and utilities
│   │   ├── schema.py               # AlphaFoldJobConfig dataclass
│   │   └── utils.py                # YAML helpers
│   ├── scripts/                    # CLI tools and job runners
│   │   └── run_alphafold_job.py    # Main job execution script
│   ├── jobs/                       # Job configuration files
│   │   └── example_monomer_job.yaml
│   └── tests/                      # Test suite
│       ├── unit/                   # Unit tests
│       ├── integration/            # Integration tests
│       ├── security/               # Security tests
│       └── conftest.py             # Shared fixtures
├── docs/                           # Documentation
│   ├── ALPHAFOLD_INTEGRATION.md    # User guide
│   └── TESTING_AND_CI.md           # Testing and CI/CD docs
├── .github/workflows/              # CI/CD pipelines
│   ├── test.yml                    # Test suite workflow
│   ├── deploy-staging.yml          # Staging deployment
│   └── deploy-production.yml       # Production deployment
├── pyproject.toml                  # Project configuration
└── requirements-dev.txt            # Development dependencies
```

## Documentation

- **[AlphaFold Integration Guide](docs/ALPHAFOLD_INTEGRATION.md)**: Complete guide for using the integration
- **[Testing and CI/CD](docs/TESTING_AND_CI.md)**: Testing infrastructure and deployment workflows

## Development

### Setup

```bash
# Clone the repository
git clone https://github.com/herbalizer-byte/Claude-code-AF-Structural-model.git
cd Claude-code-AF-Structural-model

# Install dependencies
pip install -r requirements-dev.txt
```

### Running Tests

```bash
# Run all tests
pytest alphafold_integration/tests/

# Run specific test categories
pytest alphafold_integration/tests/unit/
pytest alphafold_integration/tests/integration/
pytest alphafold_integration/tests/security/

# Run with coverage
pytest --cov=alphafold_integration --cov-report=html
```

### Code Quality

```bash
# Format code
black alphafold_integration/

# Lint code
ruff check alphafold_integration/

# Type check
mypy alphafold_integration/
```

## CI/CD Workflows

### Test Workflow
- **Triggers**: Push to main/develop, pull requests
- **Jobs**: Lint, type check, test matrix (Python 3.8-3.11), coverage
- **Status**: [![Test Suite](https://github.com/herbalizer-byte/Claude-code-AF-Structural-model/workflows/Test%20Suite/badge.svg)](https://github.com/herbalizer-byte/Claude-code-AF-Structural-model/actions)

### Staging Deployment
- **Triggers**: Push to staging/develop branches
- **Requirements**: All tests must pass
- **Environment**: Staging

### Production Deployment
- **Triggers**: Version tags (e.g., v1.2.3) or manual dispatch
- **Requirements**: All tests pass, security scan, manual approval
- **Environment**: Production

## Test Coverage

Current coverage: **75%**

| Module | Coverage | Status |
|--------|----------|--------|
| `config/schema.py` | 89% | ✅ |
| `config/utils.py` | 81% | ✅ |
| `scripts/run_alphafold_job.py` | 67% | 🟡 |

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests and code quality checks
4. Submit a pull request

All pull requests must:
- Pass all tests
- Maintain or improve code coverage (75%+)
- Pass linting and type checking
- Follow code style (Black formatting)

## License

MIT License - see LICENSE file for details

## Important Notes

⚠️ **This repository does not ship AlphaFold model weights, databases, or the AlphaFold software itself.**

It provides:
- Configuration schemas and validation
- Job definition templates
- Wrapper scripts for running AlphaFold or ColabFold
- Provenance tracking through logs
- A modular, version-controlled approach to protein structure prediction workflows

The actual AlphaFold or ColabFold installation must be done separately on a suitable GPU host.

## Resources

- [AlphaFold Documentation](https://github.com/deepmind/alphafold)
- [ColabFold Documentation](https://github.com/sokrypton/ColabFold)
- [AlphaFold Database](https://alphafold.ebi.ac.uk/)
- [Protein Data Bank](https://www.rcsb.org/)

## Support

For issues and questions:
- Check the [documentation](docs/)
- Review existing [GitHub Issues](https://github.com/herbalizer-byte/Claude-code-AF-Structural-model/issues)
- Create a new issue with detailed information
