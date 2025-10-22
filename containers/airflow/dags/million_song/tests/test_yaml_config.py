"""Tests for YAML configuration loader."""
import pytest
import os

from yaml_config import YAMLConfig, load_yaml_config
from exceptions import ConfigurationError


class TestYAMLConfig:
    """Test YAMLConfig class."""
    
    def test_load_config(self, mock_yaml_config_file):
        """Test loading configuration from YAML file."""
        config = YAMLConfig(mock_yaml_config_file)
        assert config.get('app.name') == 'test_app'
        assert config.get('app.version') == '1.0.0'
    
    def test_get_with_default(self, mock_yaml_config_file):
        """Test getting config with default value."""
        config = YAMLConfig(mock_yaml_config_file)
        assert config.get('nonexistent.key', default='default_value') == 'default_value'
    
    def test_get_required_key_not_found(self, mock_yaml_config_file):
        """Test getting required key that doesn't exist."""
        config = YAMLConfig(mock_yaml_config_file)
        with pytest.raises(ConfigurationError):
            config.get('nonexistent.key', required=True)
    
    def test_get_int(self, mock_yaml_config_file):
        """Test getting integer value."""
        config = YAMLConfig(mock_yaml_config_file)
        assert config.get_int('processing.chunk_size') == 1000
        assert isinstance(config.get_int('processing.chunk_size'), int)
    
    def test_get_nested_key(self, mock_yaml_config_file):
        """Test getting nested configuration value."""
        config = YAMLConfig(mock_yaml_config_file)
        assert config.get('processing.chunk_size') == 1000
        assert config.get('processing.default_encoding') == 'utf-8'
    
    def test_environment_variable_override(self, mock_yaml_config_file):
        """Test environment variable override."""
        os.environ['MILLION_SONG_APP_NAME'] = 'overridden_name'
        config = YAMLConfig(mock_yaml_config_file)
        assert config.get('app.name') == 'overridden_name'
        del os.environ['MILLION_SONG_APP_NAME']
    
    def test_to_dict(self, mock_yaml_config_file):
        """Test converting config to dictionary."""
        config = YAMLConfig(mock_yaml_config_file)
        config_dict = config.to_dict()
        assert isinstance(config_dict, dict)
        assert 'app' in config_dict
    
    def test_config_file_not_found(self):
        """Test loading non-existent config file."""
        with pytest.raises(ConfigurationError, match="Configuration file not found"):
            YAMLConfig('/nonexistent/config.yaml')


class TestLoadYAMLConfig:
    """Test load_yaml_config function."""
    
    def test_singleton_pattern(self, mock_yaml_config_file):
        """Test that load_yaml_config returns singleton."""
        config1 = load_yaml_config(mock_yaml_config_file)
        config2 = load_yaml_config(mock_yaml_config_file)
        assert config1 is config2
    
    def test_reload(self, mock_yaml_config_file):
        """Test reloading configuration."""
        config1 = load_yaml_config(mock_yaml_config_file)
        config2 = load_yaml_config(mock_yaml_config_file, reload=True)
        # After reload, should be a new instance
        assert config1 is not config2
