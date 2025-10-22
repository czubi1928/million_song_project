# Contributing to Million Song Project

Thank you for considering contributing to the Million Song project! This document provides guidelines for contributing.

## Code of Conduct

Be respectful and inclusive. We value all contributions.

## How to Contribute

### Reporting Bugs

1. Check if the bug already exists in Issues
2. Include:
   - Python version
   - Steps to reproduce
   - Expected vs actual behavior
   - Error messages/logs

### Suggesting Features

1. Check if feature already requested
2. Describe the feature and its use case
3. Consider implementation approach

### Pull Requests

1. **Fork** the repository
2. **Create branch** from `develop`:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make changes**:
   - Follow code style (PEP 8)
   - Add/update tests
   - Add/update docstrings
   - Update README if needed

4. **Test** your changes:
   ```bash
   make test
   make lint
   make typecheck
   ```

5. **Commit** with clear messages:
   ```bash
   git commit -m "Add feature: description"
   ```

6. **Push** and create Pull Request:
   ```bash
   git push origin feature/your-feature-name
   ```

## Development Setup

```bash
# Clone repository
git clone <repo-url>
cd million_song_project/containers/airflow/dags/million_song

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install development dependencies
make install-dev

# Install pre-commit hooks
make pre-commit-install

# Run tests
make test
```

## Code Style

- **PEP 8** compliant
- **Type hints** for all functions
- **Docstrings** (Google style) for all public functions
- **Line length**: 120 characters
- Use **black** and **isort** for formatting

### Example Function

```python
def process_data(data: pd.DataFrame, threshold: float = 0.5) -> pd.DataFrame:
    """
    Process input data by applying threshold filter.
    
    Args:
        data: Input DataFrame to process.
        threshold: Minimum value threshold (default: 0.5).
        
    Returns:
        Filtered DataFrame.
        
    Raises:
        ValueError: If threshold is negative.
        
    Example:
        >>> df = pd.DataFrame({'value': [0.3, 0.7, 0.9]})
        >>> result = process_data(df, threshold=0.6)
        >>> len(result)
        2
    """
    if threshold < 0:
        raise ValueError("Threshold must be non-negative")
    
    return data[data['value'] >= threshold]
```

## Testing Guidelines

- Write tests for new features
- Maintain >80% code coverage
- Use pytest fixtures for common setup
- Name tests descriptively: `test_function_name_condition_expected`

```python
def test_process_data_with_high_threshold_filters_correctly():
    """Test that high threshold filters data correctly."""
    df = pd.DataFrame({'value': [0.3, 0.7, 0.9]})
    result = process_data(df, threshold=0.8)
    assert len(result) == 1
    assert result.iloc[0]['value'] == 0.9
```

## Documentation

- Update README.md for significant changes
- Add docstrings to all public functions
- Update CHANGELOG.md
- Consider adding examples

## Release Process

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Create release tag
4. GitHub Actions will handle the rest

## Questions?

- Open an issue for questions
- Tag with `question` label
- We'll respond within 48 hours

Thank you for contributing! 🎉
