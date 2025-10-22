"""Type definitions for the Million Song project."""
from typing import Any, Protocol


class S3Client(Protocol):
    """Protocol for boto3 S3 client type hinting."""
    
    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        """Get an object from S3."""
        ...
    
    def put_object(self, **kwargs: Any) -> dict[str, Any]:
        """Put an object to S3."""
        ...
    
    def head_object(self, **kwargs: Any) -> dict[str, Any]:
        """Get object metadata from S3."""
        ...
    
    def create_bucket(self, **kwargs: Any) -> dict[str, Any]:
        """Create a new S3 bucket."""
        ...
    
    def upload_file(self, *args: Any, **kwargs: Any) -> None:
        """Upload a file to S3."""
        ...
    
    def list_objects_v2(self, **kwargs: Any) -> dict[str, Any]:
        """List objects in S3 bucket."""
        ...
    
    def get_paginator(self, operation_name: str) -> Any:
        """Get a paginator for S3 operations."""
        ...
    
    @property
    def exceptions(self) -> Any:
        """S3 client exceptions."""
        ...
