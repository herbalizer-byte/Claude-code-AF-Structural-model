# Testing and CI/CD Documentation

## Overview

This document describes the testing infrastructure and CI/CD pipelines for the AlphaFold Integration project.

## Test Structure

Tests are organized into four main categories:

```
alphafold_integration/tests/
├── conftest.py           # Shared fixtures
├── unit/                 # Unit tests (isolated component tests)
│   ├── test_config_schema.py
│   └── test_config_utils.py
├── integration/          # Integration tests (components working together)
│   ├── test_run_alphafold_job.py
│   └── test_workflow.py
├── security/             # Security-focused tests
│   └── test_input_validation.py
└── e2e/                  # End-to-end tests (future)
```

### Test Categories

#### Unit Tests
- Test individual components in isolation
- Fast execution
- High code coverage of core logic
- No external dependencies

**Example tests:**
- Configuration schema validation
- YAML serialization/deserialization
- Utility functions

#### Integration Tests
- Test components working together
- Command construction and execution
- Complete workflow validation
- May use mocks for external services

**Example tests:**
- AlphaFold command construction
- Job runner CLI with different configurations
- End-to-end workflow from config to execution

#### Security Tests
- Input validation and sanitization
- Path traversal prevention
- Command injection prevention
- File path validation

**Example tests:**
- Empty job name rejection
- Path traversal attempts in filenames
- Command injection via extra_args
- Special characters in file paths

## Running Tests Locally

### Install Dependencies

```bash
pip install -r requirements-dev.txt
```

### Run All Tests

```bash
pytest alphafold_integration/tests/
```

### Run Specific Test Categories

```bash
# Unit tests only
pytest alphafold_integration/tests/unit/

# Integration tests
pytest alphafold_integration/tests/integration/

# Security tests
pytest alphafold_integration/tests/security/
```

### Run with Coverage

```bash
# Generate coverage report
pytest alphafold_integration/tests/ --cov=alphafold_integration --cov-report=html

# View HTML report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

### Run Specific Tests

```bash
# Run a specific test file
pytest alphafold_integration/tests/unit/test_config_schema.py

# Run a specific test function
pytest alphafold_integration/tests/unit/test_config_schema.py::test_config_creation

# Run tests matching a pattern
pytest -k "config" -v
```

## Code Quality Tools

### Formatting

```bash
# Check formatting
black --check alphafold_integration/

# Auto-format code
black alphafold_integration/
```

### Linting

```bash
# Run Ruff linter
ruff check alphafold_integration/

# Auto-fix issues where possible
ruff check --fix alphafold_integration/
```

### Type Checking

```bash
# Run mypy type checker
mypy alphafold_integration/
```

## CI/CD Workflows

### Test Workflow (`.github/workflows/test.yml`)

**Triggers:**
- Push to `main`, `develop`, or any `claude/**` branch
- Pull requests to `main` or `develop`

**Jobs:**
1. **Lint**: Code formatting (Black) and linting (Ruff)
2. **Type Check**: Static type analysis with mypy
3. **Test Matrix**: Run tests on Python 3.8, 3.9, 3.10, 3.11
4. **Test All**: Comprehensive test suite with coverage reporting
5. **Verify Examples**: Validate example configuration files

**Coverage Reporting:**
- Coverage reports uploaded to Codecov (Python 3.11 only)
- Coverage summary displayed in GitHub Actions job output
- HTML coverage report available as artifact

**Expected behavior:**
- All checks must pass for PR approval
- Coverage threshold: 75%+
- Test failures block merging

### Staging Deployment Workflow (`.github/workflows/deploy-staging.yml`)

**Triggers:**
- Push to `staging` or `develop` branch

**Jobs:**
1. **Test**: Run full test suite (lint, type check, all tests)
2. **Deploy Staging**: Deploy to staging environment

**Environment:**
- Name: `staging`
- URL: `https://staging.example.com` (configure as needed)

**Deployment Steps:**
1. Run all quality checks
2. Verify package structure
3. Create deployment package
4. Upload artifact
5. Deploy to staging (currently simulated)
6. Post-deployment verification

**Note:** The deployment steps are currently stubbed. Configure actual deployment commands for your infrastructure.

### Production Deployment Workflow (`.github/workflows/deploy-production.yml`)

**Triggers:**
- Push of version tags (e.g., `v1.2.3`)
- Manual workflow dispatch

**Jobs:**
1. **Validate**: Verify tag format
2. **Test**: Full test suite on all Python versions
3. **Security Scan**: Run Bandit and Safety checks
4. **Deploy Production**: Deploy to production (requires manual approval)

**Environment:**
- Name: `production`
- URL: `https://production.example.com` (configure as needed)
- **Requires manual approval** (configure in GitHub repository settings)

**Deployment Steps:**
1. Validate release version
2. Run comprehensive tests
3. Security scanning
4. Coverage threshold check (80%+)
5. Create production package
6. Manual approval gate
7. Deploy to production (currently simulated)
8. Post-deployment verification
9. Deployment summary

**Security Checks:**
- Bandit: Scans for common security issues in Python code
- Safety: Checks dependencies for known vulnerabilities

**Note:** Configure GitHub Environments in repository settings to enable manual approval for production deployments.

## Coverage Goals

- **Overall coverage**: 75%+ (current: 75%)
- **Critical modules**: 85%+
  - `config/schema.py`: 89%
  - `config/utils.py`: 81%
  - `scripts/run_alphafold_job.py`: 67% (room for improvement)

## Configuration Files

### `pyproject.toml`

Main project configuration including:
- Project metadata
- Dependencies
- Pytest configuration
- Coverage settings
- Black formatter settings
- Ruff linter settings
- Mypy type checker settings

### `requirements-dev.txt`

Development dependencies:
- pytest
- pytest-cov
- black
- ruff
- mypy
- types-PyYAML

## Best Practices

### Writing Tests

1. **Use descriptive test names**: `test_config_rejects_empty_job_name`
2. **One assertion per test** (when possible)
3. **Use fixtures** for common setup (defined in `conftest.py`)
4. **Test edge cases** and error conditions
5. **Add docstrings** to explain what's being tested

### Test Fixtures

Common fixtures available in `conftest.py`:
- `temp_dir`: Temporary directory for test files
- `mock_fasta_file`: Mock FASTA file
- `mock_alphafold_binary`: Mock AlphaFold binary
- `sample_job_config_dict`: Sample configuration dictionary

### CI/CD Best Practices

1. **Fast feedback**: Lint and type check before running tests
2. **Parallel execution**: Tests run on multiple Python versions simultaneously
3. **Clear failure messages**: Verbose output for debugging
4. **Artifacts**: Upload coverage reports and deployment packages
5. **Manual approval**: Required for production deployments

## Continuous Improvement

### Current Coverage Gaps

Areas that need more test coverage:
- `scripts/run_alphafold_job.py`: Main execution path (67%)
  - Need more tests for error handling
  - Need tests for subprocess execution paths
  - Need tests for logging functionality

### Future Enhancements

1. **End-to-end tests**: Full AlphaFold job execution (requires test infrastructure)
2. **Performance tests**: Benchmark configuration loading and validation
3. **Integration with actual AlphaFold**: Test with real AlphaFold installation (optional)
4. **Mutation testing**: Use mutmut to ensure test quality
5. **Dependency scanning**: Add automated dependency updates (Dependabot)

## Troubleshooting

### Tests Fail Locally

```bash
# Clear pytest cache
rm -rf .pytest_cache

# Reinstall dependencies
pip install -r requirements-dev.txt --force-reinstall

# Run with verbose output
pytest -vv alphafold_integration/tests/
```

### Coverage Not Generated

```bash
# Ensure pytest-cov is installed
pip install pytest-cov

# Run with explicit coverage options
pytest --cov=alphafold_integration --cov-report=html
```

### CI Workflow Fails

1. Check workflow logs in GitHub Actions
2. Reproduce locally with same Python version
3. Verify all dependencies are in `requirements-dev.txt`
4. Check for environment-specific issues (paths, permissions)

## Contact

For questions about testing or CI/CD:
- Check existing test files for examples
- Review GitHub Actions workflow files
- Consult the main README.md for project setup

## Related Documentation

- [AlphaFold Integration Guide](ALPHAFOLD_INTEGRATION.md)
- [Contributing Guidelines](../CONTRIBUTING.md) (if available)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
