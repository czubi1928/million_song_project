"""Pytest configuration and fixtures."""
from pathlib import Path
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_s3_client():
    """Mock S3 client for testing."""
    client = MagicMock()
    
    # Mock common S3 operations
    client.get_object.return_value = {'Body': MagicMock()}
    client.put_object.return_value = {'ETag': 'mock-etag'}
    client.head_object.return_value = {'ContentLength': 1024}
    client.list_objects_v2.return_value = {'Contents': []}
    
    # Mock exceptions
    client.exceptions.ClientError = Exception
    
    return client


@pytest.fixture
def temp_directory(tmp_path):
    """Create a temporary directory for testing."""
    test_dir = tmp_path / "test_data"
    test_dir.mkdir()
    return test_dir


@pytest.fixture
def sample_config():
    """Sample configuration for testing."""
    return {
        'app': {
            'name': 'test_app',
            'version': '1.0.0',
            'environment': 'testing'
        },
        'processing': {
            'chunk_size': 1000,
            'default_encoding': 'utf-8'
        },
        'minio': {
            'bucket_prefix': 'test-bucket'
        }
    }


@pytest.fixture
def mock_yaml_config_file(tmp_path, sample_config):
    """Create a mock YAML config file."""
    import yaml
    
    config_file = tmp_path / "test_config.yaml"
    with config_file.open('w') as f:
        yaml.dump(sample_config, f)
    
    return config_file
