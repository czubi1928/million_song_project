"""Custom exceptions for the Million Song project."""


class MillionSongException(Exception):
    """Base exception for all Million Song project errors."""
    
    def __init__(self, message: str, *args, **kwargs):
        self.message = message
        super().__init__(message, *args, **kwargs)


class ConfigurationError(MillionSongException):
    """Raised when configuration is invalid or missing."""
    pass


class S3OperationError(MillionSongException):
    """Raised when S3/MinIO operations fail."""
    
    def __init__(self, message: str, bucket: str | None = None, key: str | None = None, *args, **kwargs):
        self.bucket = bucket
        self.key = key
        super().__init__(message, *args, **kwargs)
    
    def __str__(self) -> str:
        base_msg = self.message
        if self.bucket:
            base_msg += f" [bucket: {self.bucket}]"
        if self.key:
            base_msg += f" [key: {self.key}]"
        return base_msg


class DataExtractionError(MillionSongException):
    """Raised when data extraction fails."""
    
    def __init__(self, message: str, file_path: str | None = None, *args, **kwargs):
        self.file_path = file_path
        super().__init__(message, *args, **kwargs)
    
    def __str__(self) -> str:
        base_msg = self.message
        if self.file_path:
            base_msg += f" [file: {self.file_path}]"
        return base_msg


class DataTransformationError(MillionSongException):
    """Raised when data transformation fails."""
    
    def __init__(self, message: str, dataset_name: str | None = None, *args, **kwargs):
        self.dataset_name = dataset_name
        super().__init__(message, *args, **kwargs)
    
    def __str__(self) -> str:
        base_msg = self.message
        if self.dataset_name:
            base_msg += f" [dataset: {self.dataset_name}]"
        return base_msg


class ArchiveExtractionError(MillionSongException):
    """Raised when archive extraction fails."""
    
    def __init__(self, message: str, archive_path: str | None = None, archive_type: str | None = None, *args, **kwargs):
        self.archive_path = archive_path
        self.archive_type = archive_type
        super().__init__(message, *args, **kwargs)
    
    def __str__(self) -> str:
        base_msg = self.message
        if self.archive_path:
            base_msg += f" [archive: {self.archive_path}]"
        if self.archive_type:
            base_msg += f" [type: {self.archive_type}]"
        return base_msg


class DownloadError(MillionSongException):
    """Raised when file download fails."""
    
    def __init__(self, message: str, url: str | None = None, status_code: int | None = None, *args, **kwargs):
        self.url = url
        self.status_code = status_code
        super().__init__(message, *args, **kwargs)
    
    def __str__(self) -> str:
        base_msg = self.message
        if self.url:
            base_msg += f" [url: {self.url}]"
        if self.status_code:
            base_msg += f" [status: {self.status_code}]"
        return base_msg


class ValidationError(MillionSongException):
    """Raised when data validation fails."""
    
    def __init__(self, message: str, field: str | None = None, value: str | None = None, *args, **kwargs):
        self.field = field
        self.value = value
        super().__init__(message, *args, **kwargs)
    
    def __str__(self) -> str:
        base_msg = self.message
        if self.field:
            base_msg += f" [field: {self.field}]"
        if self.value:
            base_msg += f" [value: {self.value}]"
        return base_msg
