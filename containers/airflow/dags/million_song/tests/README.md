# Testing Guide

## Overview

This directory contains unit tests for the Million Song project using pytest.

## Setup

1. Install test dependencies:
```bash
pip install -r requirements-test.txt
```

2. Ensure PyYAML is installed (required for YAML config):
```bash
pip install PyYAML
```

## Running Tests

### Run all tests:
```bash
pytest
```

### Run with coverage:
```bash
pytest --cov=. --cov-report=html
```

### Run specific test files:
```bash
pytest tests/test_enums.py
pytest tests/test_exceptions.py
```

### Run tests by marker:
```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip slow tests
pytest -m "not slow"
```

## Test Structure

```
tests/
├── __init__.py              # Package marker
├── conftest.py              # Shared fixtures
├── test_enums.py            # Tests for enumerations
├── test_exceptions.py       # Tests for custom exceptions
├── test_yaml_config.py      # Tests for YAML configuration
└── test_logging_utils.py    # Tests for logging utilities
```

## Writing Tests

### Example Test:
```python
import pytest
from exceptions import ConfigurationError

def test_configuration_error():
    """Test ConfigurationError exception."""
    with pytest.raises(ConfigurationError):
        raise ConfigurationError("Missing config")
```

### Using Fixtures:
```python
def test_with_mock_s3(mock_s3_client):
    """Test using mock S3 client."""
    result = mock_s3_client.list_buckets()
    assert result is not None
```

## Coverage Reports

After running tests with coverage, view the HTML report:
```bash
open htmlcov/index.html  # macOS/Linux
start htmlcov/index.html  # Windows
```

## Continuous Integration

Tests are designed to run in CI/CD pipelines. Example GitHub Actions workflow:

```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - run: pip install -r requirements-test.txt
      - run: pytest
```

## Test Markers

- `@pytest.mark.unit` - Unit tests (fast, no external dependencies)
- `@pytest.mark.integration` - Integration tests (may require services)
- `@pytest.mark.slow` - Slow tests (can be skipped for quick runs)
- `@pytest.mark.s3` - Tests requiring S3/MinIO
- `@pytest.mark.db` - Tests requiring database

## Best Practices

1. **Isolation**: Each test should be independent
2. **Mocking**: Use mocks for external services (S3, databases)
3. **Fixtures**: Use pytest fixtures for common setup
4. **Naming**: Test names should describe what they test
5. **Assertions**: Use clear assertion messages
6. **Coverage**: Aim for >80% code coverage
