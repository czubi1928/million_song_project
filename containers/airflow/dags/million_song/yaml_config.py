"""YAML configuration loader with environment override support."""
import os
from pathlib import Path
from typing import Any

import yaml

from exceptions import ConfigurationError


class YAMLConfig:
    """
    YAML configuration loader with environment variable override support.
    
    Supports loading configuration from YAML files with environment-specific
    overrides and environment variable interpolation.
    """
    
    def __init__(self, config_path: str | Path):
        """
        Initialize YAML configuration loader.
        
        Args:
            config_path: Path to the YAML configuration file.
            
        Raises:
            ConfigurationError: If config file doesn't exist or is invalid.
        """
        self.config_path = Path(config_path)
        
        if not self.config_path.exists():
            raise ConfigurationError(f"Configuration file not found: {config_path}")
        
        self._config: dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self) -> None:
        """
        Load configuration from YAML file.
        
        Raises:
            ConfigurationError: If YAML is invalid.
        """
        try:
            with self.config_path.open('r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML in config file: {e}") from e
        except Exception as e:
            raise ConfigurationError(f"Failed to load config file: {e}") from e
    
    def get(self, key: str, default: Any = None, required: bool = False) -> Any:
        """
        Get configuration value with dot notation support.
        
        Args:
            key: Configuration key (supports dot notation, e.g., 'app.name').
            default: Default value if key not found.
            required: If True, raises error if key not found.
            
        Returns:
            Configuration value.
            
        Raises:
            ConfigurationError: If required key is not found.
            
        Example:
            >>> config = YAMLConfig('config.yaml')
            >>> config.get('app.name')
            'million_song'
            >>> config.get('processing.chunk_size', default=1000000)
            1000000
        """
        # Split key by dots for nested access
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
        except (KeyError, TypeError):
            if required:
                raise ConfigurationError(f"Required configuration key not found: {key}")
            return default
        
        # Check for environment variable override
        env_key = f"MILLION_SONG_{key.upper().replace('.', '_')}"
        env_value = os.getenv(env_key)
        
        if env_value is not None:
            # Try to convert to the same type as the config value
            if isinstance(value, bool):
                return env_value.lower() in ('true', '1', 'yes', 'on')
            elif isinstance(value, int):
                return int(env_value)
            elif isinstance(value, float):
                return float(env_value)
            else:
                return env_value
        
        return value
    
    def get_int(self, key: str, default: int | None = None) -> int:
        """Get integer configuration value."""
        value = self.get(key, default=default)
        if value is None:
            raise ConfigurationError(f"Configuration key not found: {key}")
        return int(value)
    
    def get_float(self, key: str, default: float | None = None) -> float:
        """Get float configuration value."""
        value = self.get(key, default=default)
        if value is None:
            raise ConfigurationError(f"Configuration key not found: {key}")
        return float(value)
    
    def get_bool(self, key: str, default: bool | None = None) -> bool:
        """Get boolean configuration value."""
        value = self.get(key, default=default)
        if value is None:
            raise ConfigurationError(f"Configuration key not found: {key}")
        return bool(value)
    
    def get_list(self, key: str, default: list | None = None) -> list:
        """Get list configuration value."""
        value = self.get(key, default=default)
        if value is None:
            raise ConfigurationError(f"Configuration key not found: {key}")
        if not isinstance(value, list):
            raise ConfigurationError(f"Configuration key '{key}' is not a list")
        return value
    
    def get_dict(self, key: str, default: dict | None = None) -> dict:
        """Get dictionary configuration value."""
        value = self.get(key, default=default)
        if value is None:
            raise ConfigurationError(f"Configuration key not found: {key}")
        if not isinstance(value, dict):
            raise ConfigurationError(f"Configuration key '{key}' is not a dictionary")
        return value
    
    def reload(self) -> None:
        """Reload configuration from file."""
        self._load_config()
    
    def to_dict(self) -> dict[str, Any]:
        """Return full configuration as dictionary."""
        return self._config.copy()
    
    def __repr__(self) -> str:
        return f"YAMLConfig(config_path='{self.config_path}')"


# Singleton instance
_yaml_config: YAMLConfig | None = None


def load_yaml_config(config_path: str | Path | None = None, reload: bool = False) -> YAMLConfig:
    """
    Load YAML configuration (singleton pattern).
    
    Args:
        config_path: Path to config file. If None, uses default path.
        reload: Force reload configuration.
        
    Returns:
        YAMLConfig instance.
        
    Raises:
        ConfigurationError: If config file is invalid.
    """
    global _yaml_config
    
    if _yaml_config is None or reload:
        if config_path is None:
            # Default to config.yaml in the same directory as this file
            config_path = Path(__file__).parent / 'config.yaml'
        
        _yaml_config = YAMLConfig(config_path)
    
    return _yaml_config
