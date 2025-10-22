"""Async S3 operations for improved performance (requires aioboto3).

This module provides async versions of S3 operations for concurrent processing.
Install dependencies: pip install aioboto3 aiofiles
"""
import asyncio
import logging
from pathlib import Path
from typing import TYPE_CHECKING

try:
    import aioboto3
    ASYNC_AVAILABLE = True
except ImportError:
    ASYNC_AVAILABLE = False
    aioboto3 = None

from exceptions import S3OperationError, ConfigurationError

if TYPE_CHECKING:
    from typing import List, Tuple

logger = logging.getLogger(__name__)


class AsyncS3Client:
    """
    Async S3 client for concurrent operations.
    
    Provides async versions of common S3 operations for better performance
    when processing multiple files.
    """
    
    def __init__(self, endpoint_url: str, access_key: str, secret_key: str):
        """
        Initialize async S3 client.
        
        Args:
            endpoint_url: MinIO/S3 endpoint URL.
            access_key: Access key ID.
            secret_key: Secret access key.
            
        Raises:
            ConfigurationError: If aioboto3 is not installed.
        """
        if not ASYNC_AVAILABLE:
            raise ConfigurationError(
                "aioboto3 is not installed. Install with: pip install aioboto3"
            )
        
        self.endpoint_url = endpoint_url
        self.access_key = access_key
        self.secret_key = secret_key
        self.session = aioboto3.Session()
    
    async def upload_files_concurrent(
        self,
        files: list[tuple[Path, str]],
        bucket: str,
        max_concurrent: int = 10
    ) -> list[str]:
        """
        Upload multiple files concurrently.
        
        Args:
            files: List of (local_path, s3_key) tuples.
            bucket: Target S3 bucket.
            max_concurrent: Maximum number of concurrent uploads.
            
        Returns:
            List of successfully uploaded S3 keys.
            
        Example:
            >>> client = AsyncS3Client(endpoint, key, secret)
            >>> files = [(Path('/tmp/file1.txt'), 'data/file1.txt')]
            >>> await client.upload_files_concurrent(files, 'my-bucket')
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def upload_one(file_path: Path, s3_key: str) -> str | None:
            async with semaphore:
                try:
                    async with self.session.client(
                        's3',
                        endpoint_url=self.endpoint_url,
                        aws_access_key_id=self.access_key,
                        aws_secret_access_key=self.secret_key
                    ) as client:
                        with file_path.open('rb') as f:
                            await client.put_object(
                                Bucket=bucket,
                                Key=s3_key,
                                Body=f.read()
                            )
                        logger.debug(f"Uploaded {file_path} to s3://{bucket}/{s3_key}")
                        return s3_key
                except Exception as e:
                    logger.error(f"Failed to upload {file_path}: {e}")
                    return None
        
        tasks = [upload_one(path, key) for path, key in files]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None and exceptions
        successful = [r for r in results if isinstance(r, str)]
        return successful
    
    async def download_files_concurrent(
        self,
        s3_keys: list[str],
        bucket: str,
        local_dir: Path,
        max_concurrent: int = 10
    ) -> list[Path]:
        """
        Download multiple files concurrently.
        
        Args:
            s3_keys: List of S3 keys to download.
            bucket: Source S3 bucket.
            local_dir: Local directory for downloaded files.
            max_concurrent: Maximum number of concurrent downloads.
            
        Returns:
            List of successfully downloaded file paths.
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        local_dir.mkdir(parents=True, exist_ok=True)
        
        async def download_one(s3_key: str) -> Path | None:
            async with semaphore:
                try:
                    local_path = local_dir / Path(s3_key).name
                    
                    async with self.session.client(
                        's3',
                        endpoint_url=self.endpoint_url,
                        aws_access_key_id=self.access_key,
                        aws_secret_access_key=self.secret_key
                    ) as client:
                        response = await client.get_object(Bucket=bucket, Key=s3_key)
                        async with response['Body'] as stream:
                            content = await stream.read()
                        
                        with local_path.open('wb') as f:
                            f.write(content)
                        
                        logger.debug(f"Downloaded s3://{bucket}/{s3_key} to {local_path}")
                        return local_path
                except Exception as e:
                    logger.error(f"Failed to download {s3_key}: {e}")
                    return None
        
        tasks = [download_one(key) for key in s3_keys]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None and exceptions
        successful = [r for r in results if isinstance(r, Path)]
        return successful
    
    async def list_objects(self, bucket: str, prefix: str = '') -> list[str]:
        """
        List objects in S3 bucket with prefix.
        
        Args:
            bucket: S3 bucket name.
            prefix: Key prefix to filter by.
            
        Returns:
            List of S3 keys.
        """
        async with self.session.client(
            's3',
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key
        ) as client:
            paginator = client.get_paginator('list_objects_v2')
            keys = []
            
            async for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
                for obj in page.get('Contents', []):
                    keys.append(obj['Key'])
            
            return keys


def upload_files_async(
    files: list[tuple[Path, str]],
    bucket: str,
    endpoint_url: str,
    access_key: str,
    secret_key: str,
    max_concurrent: int = 10
) -> list[str]:
    """
    Synchronous wrapper for async upload.
    
    Args:
        files: List of (local_path, s3_key) tuples.
        bucket: Target S3 bucket.
        endpoint_url: MinIO/S3 endpoint.
        access_key: Access key ID.
        secret_key: Secret access key.
        max_concurrent: Maximum concurrent uploads.
        
    Returns:
        List of successfully uploaded keys.
    """
    client = AsyncS3Client(endpoint_url, access_key, secret_key)
    return asyncio.run(client.upload_files_concurrent(files, bucket, max_concurrent))
