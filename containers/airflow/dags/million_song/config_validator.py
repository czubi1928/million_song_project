"""Configuration validation and management."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from exceptions import ConfigurationError


@dataclass
class MinIOConfig:
    """MinIO/S3 configuration with validation."""
    
    login: str
    password: str
    endpoint: str
    
    def __post_init__(self):
        """Validate MinIO configuration."""
        if not self.login:
            raise ConfigurationError("MINIO_LOGIN environment variable is not set")
        if not self.password:
            raise ConfigurationError("MINIO_PASSWORD environment variable is not set")
        if not self.endpoint:
            raise ConfigurationError("MINIO_ENDPOINT environment variable is not set")
        
        # Validate endpoint format
        if not (self.endpoint.startswith('http://') or self.endpoint.startswith('https://')):
            raise ConfigurationError(f"Invalid MinIO endpoint format: {self.endpoint}. Must start with http:// or https://")
    
    @classmethod
    def from_env(cls) -> 'MinIOConfig':
        """
        Create MinIOConfig from environment variables.
        
        Returns:
            MinIOConfig instance.
            
        Raises:
            ConfigurationError: If required environment variables are missing.
        """
        return cls(
            login=os.getenv('MINIO_LOGIN', ''),
            password=os.getenv('MINIO_PASSWORD', ''),
            endpoint=os.getenv('MINIO_ENDPOINT', '')
        )


@dataclass
class PathConfig:
    """Path configuration with validation."""
    
    dag_folder: Path
    dags_folder: Path
    root_folder: Path
    utils_folder: Path
    data_dir: Path
    temp_data_dir: Path
    dbt_dir: Path
    
    def __post_init__(self):
        """Validate path configuration."""
        # Ensure critical directories exist or can be created
        for dir_name, dir_path in [
            ('DAG_FOLDER', self.dag_folder),
            ('ROOT_FOLDER', self.root_folder),
        ]:
            if not dir_path.exists():
                raise ConfigurationError(f"{dir_name} does not exist: {dir_path}")
    
    def ensure_writable_dirs(self) -> None:
        """
        Ensure writable directories exist.
        
        Creates data_dir and temp_data_dir if they don't exist.
        
        Raises:
            ConfigurationError: If directories cannot be created.
        """
        for dir_name, dir_path in [
            ('data_dir', self.data_dir),
            ('temp_data_dir', self.temp_data_dir),
        ]:
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
            except PermissionError as e:
                raise ConfigurationError(f"Cannot create {dir_name}: {dir_path}. Permission denied.") from e
            except Exception as e:
                raise ConfigurationError(f"Cannot create {dir_name}: {dir_path}. {str(e)}") from e


@dataclass
class AppConfig:
    """
    Application configuration with validation.
    
    This is a centralized configuration object that validates all settings
    at startup and provides a single source of truth for configuration.
    """
    
    # MinIO Configuration
    minio: MinIOConfig
    
    # Path Configuration
    paths: PathConfig
    
    # Bucket Configuration
    bucket_prefix: str = 'million-song-bucket'
    raw_bucket_name: str = field(init=False)
    staging_bucket_name: str = field(init=False)
    
    # Database Configuration
    database_filename: str = 'million_song.db'
    database_path: Path = field(init=False)
    landing_schema_name: str = 'staging'
    
    # DBT Configuration
    dbt_profile: str = 'million_song'
    dbt_part_command: str = field(init=False)
    
    # Processing Configuration
    chunk_size: int = 1_000_000
    default_decoding: str = 'utf-8'
    
    # Dataset URLs
    datasets_to_download: dict[str, str] = field(default_factory=dict)
    h5_datasets_to_process: list[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Initialize derived configuration values."""
        # Set bucket names
        self.raw_bucket_name = f'{self.bucket_prefix}-raw'
        self.staging_bucket_name = f'{self.bucket_prefix}-staging'
        
        # Set database path
        self.database_path = self.paths.data_dir / self.database_filename
        
        # Set DBT command
        self.dbt_part_command = (
            f'--project-dir {self.paths.dbt_dir} '
            f'--profiles-dir {self.paths.dbt_dir} '
            f'--profile {self.dbt_profile}'
        )
        
        # Validate chunk size
        if self.chunk_size <= 0:
            raise ConfigurationError(f"chunk_size must be positive, got: {self.chunk_size}")
        
        # Validate datasets
        if not self.datasets_to_download:
            raise ConfigurationError("datasets_to_download cannot be empty")
    
    def validate_all(self) -> None:
        """
        Run all validation checks.
        
        Raises:
            ConfigurationError: If any validation fails.
        """
        # MinIO config is validated in __post_init__
        # Path config is validated in __post_init__
        
        # Ensure writable directories
        self.paths.ensure_writable_dirs()
        
        # Validate DBT directory exists
        if not self.paths.dbt_dir.exists():
            raise ConfigurationError(f"DBT directory does not exist: {self.paths.dbt_dir}")
    
    @classmethod
    def load(cls, validate: bool = True) -> 'AppConfig':
        """
        Load and validate application configuration.
        
        Args:
            validate: Whether to run validation checks.
            
        Returns:
            AppConfig instance.
            
        Raises:
            ConfigurationError: If configuration is invalid.
        """
        from enums import DatasetType
        
        # Get current file location
        current_file = Path(__file__).parent.resolve()
        
        # Create path config
        paths = PathConfig(
            dag_folder=current_file,
            dags_folder=current_file.parent,
            root_folder=current_file.parent.parent,
            utils_folder=current_file / 'utils',
            data_dir=current_file.parent.parent / 'data',
            temp_data_dir=current_file.parent.parent / 'data' / 'temp',
            dbt_dir=current_file.parent.parent / 'dbt'
        )
        
        # Create MinIO config
        minio = MinIOConfig.from_env()
        
        # Create app config
        config = cls(
            minio=minio,
            paths=paths,
            datasets_to_download={
                DatasetType.SONG.value: 'http://labrosa.ee.columbia.edu/~dpwe/tmp/millionsongsubset.tar.gz',
                DatasetType.USER.value: 'http://labrosa.ee.columbia.edu/~dpwe/tmp/train_triplets.txt.zip',
            },
            h5_datasets_to_process=[
                '/analysis/songs',
                '/metadata/songs',
                '/musicbrainz/songs',
            ]
        )
        
        if validate:
            config.validate_all()
        
        return config


# Singleton instance (loaded lazily)
_app_config: AppConfig | None = None


def get_config(reload: bool = False, validate: bool = True) -> AppConfig:
    """
    Get the application configuration singleton.
    
    Args:
        reload: Force reload configuration.
        validate: Whether to run validation checks.
        
    Returns:
        AppConfig instance.
        
    Raises:
        ConfigurationError: If configuration is invalid.
    """
    global _app_config
    
    if _app_config is None or reload:
        _app_config = AppConfig.load(validate=validate)
    
    return _app_config
