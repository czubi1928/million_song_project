"""Enumerations for the Million Song project."""
from enum import Enum, auto


class DatasetType(str, Enum):
    """Enumeration for dataset types."""
    
    SONG = "song_dataset"
    USER = "user_dataset"
    
    def __str__(self) -> str:
        return self.value


class ArchiveType(str, Enum):
    """Enumeration for archive file types."""
    
    TAR_GZ = "tar.gz"
    ZIP = "zip"
    
    @property
    def extension(self) -> str:
        """Get the file extension for this archive type."""
        return f".{self.value}"
    
    @classmethod
    def from_filename(cls, filename: str) -> 'ArchiveType | None':
        """
        Determine archive type from filename.
        
        Args:
            filename: The filename to check.
            
        Returns:
            ArchiveType if recognized, None otherwise.
            
        Example:
            >>> ArchiveType.from_filename('data.tar.gz')
            <ArchiveType.TAR_GZ: 'tar.gz'>
        """
        if filename.endswith('.tar.gz'):
            return cls.TAR_GZ
        elif filename.endswith('.zip'):
            return cls.ZIP
        return None


class S3BucketType(str, Enum):
    """Enumeration for S3 bucket types."""
    
    RAW = "raw"
    STAGING = "staging"
    
    def __str__(self) -> str:
        return self.value


class FileExtension(str, Enum):
    """Enumeration for file extensions used in the project."""
    
    H5 = ".h5"
    HDF5 = ".hdf5"
    TXT = ".txt"
    PARQUET = ".parquet"
    CSV = ".csv"
    
    def __str__(self) -> str:
        return self.value
