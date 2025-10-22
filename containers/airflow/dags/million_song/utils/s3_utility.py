# --- Imports ---
import logging
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Generator

import boto3
from botocore.exceptions import ClientError

from exceptions import ConfigurationError, S3OperationError

if TYPE_CHECKING:
    from type_hints import S3Client

# Import configuration from config module
current_dir = Path(__file__).parent.parent
if str(current_dir) not in sys.path:
    sys.path.append(str(current_dir))

from config import MINIO_ENDPOINT, MINIO_LOGIN, MINIO_PASSWORD

logger = logging.getLogger(__name__)


@contextmanager
def s3_client_context() -> Generator['S3Client', None, None]:
    """
    Context manager for S3 client with automatic resource cleanup.
    
    Yields:
        Configured boto3 S3 client instance.
        
    Example:
        >>> with s3_client_context() as client:
        ...     client.list_buckets()
    """
    client = create_client()
    try:
        yield client
    finally:
        # Boto3 clients don't need explicit cleanup, but this pattern
        # allows for future enhancements like connection pooling
        pass


def create_client() -> 'S3Client':
    """
    Initialize and return a boto3 S3 client for MinIO/AWS S3.

    Configures the client using environment variables for endpoint URL,
    access key, and secret key. Compatible with both MinIO and AWS S3.

    Returns:
        Configured boto3 S3 client instance.

    Raises:
        ClientError: If there's an error initializing the client.
        Exception: For any unexpected errors during initialization.

    Example:
        >>> client = create_client()
        >>> response = client.list_buckets()
    """
    try:
        client = boto3.client(
            's3',
            endpoint_url=MINIO_ENDPOINT,
            aws_access_key_id=MINIO_LOGIN,
            aws_secret_access_key=MINIO_PASSWORD,
        )
        return client
    except ClientError as e:
        raise S3OperationError('Error initializing S3 client') from e
    except Exception as e:
        raise ConfigurationError('Failed to create S3 client - check MinIO configuration') from e


def create_bucket(client: 'S3Client', bucket_name: str) -> None:
    """
    Create a new S3 bucket with public-read ACL.

    Creates a bucket in the object storage if it doesn't already exist.
    Silently succeeds if the bucket already exists and is owned by you.

    Args:
        client: The boto3 S3 client instance.
        bucket_name: The name of the bucket to create.

    Raises:
        ClientError: If bucket creation fails for reasons other than
            the bucket already existing.
        Exception: For any unexpected errors during bucket creation.

    Example:
        >>> client = create_client()
        >>> create_bucket(client, 'my-data-bucket')
    """
    try:
        client.create_bucket(
            Bucket=bucket_name,
            ACL='public-read'
        )
        logger.info(f'Bucket "{bucket_name}" created successfully!')
    except ClientError as e:
        if e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
            logger.info(f'Bucket "{bucket_name}" already exists...')
        else:
            raise S3OperationError(
                f'Error creating bucket',
                bucket=bucket_name
            ) from e
    except Exception as e:
        raise S3OperationError(f'Unexpected error creating bucket', bucket=bucket_name) from e


def upload_file_to_bucket(client: 'S3Client', bucket_name: str, file_path: str, object_path: str) -> None:
    """
    Upload a file to an S3 bucket if it doesn't already exist.

    Checks if an object already exists at the specified key before uploading.
    If the object exists, the upload is skipped to avoid overwriting data.

    Args:
        client: The boto3 S3 client instance.
        bucket_name: The name of the target bucket.
        file_path: The local path of the file to upload.
        object_path: The desired S3 object key (path within the bucket).

    Raises:
        ClientError: If upload fails or error checking object existence.
        Exception: For any unexpected errors during the upload process.

    Example:
        >>> client = create_client()
        >>> upload_file_to_bucket(
        ...     client,
        ...     'my-bucket',
        ...     '/tmp/data.csv',
        ...     'data/raw/data.csv'
        ... )
    """
    try:
        # The 'head_object' method raises an exception if the object doesn't exist
        client.head_object(Bucket=bucket_name, Key=object_path)

        logger.debug(f'Object "{object_path}" already exists in "{bucket_name}" bucket. Skipping upload.')
    except ClientError as e:
        # If the error code is 404, the object does not exist, so we can upload it.
        # Otherwise, it's a different error, and we should raise it.
        if e.response['Error']['Code'] == '404':
            try:
                client.upload_file(file_path, bucket_name, object_path)
                logger.debug(f'Successfully uploaded "{file_path}" to "{bucket_name}" bucket!')
            except ClientError as upload_error:
                logger.debug(f'Error while uploading object to "{bucket_name}" bucket: {upload_error}')
                raise
    except Exception as e:
        logger.error(f'An unexpected error occurred: {e}')
        raise


def count_files_in_bucket(client: 'S3Client', bucket_name: str, path: str) -> int:
    """
    Count objects in an S3 bucket under a specified prefix.

    Uses pagination to count all objects matching the prefix, handling
    buckets with any number of objects efficiently.

    Args:
        client: The boto3 S3 client instance.
        bucket_name: The name of the bucket to count objects in.
        path: The prefix (folder path) to count objects under. Automatically
            normalized to end with '/' for proper prefix matching.

    Returns:
        The total count of objects under the specified prefix.

    Raises:
        ClientError: If there's an error listing objects in the bucket.
        Exception: For any unexpected errors during counting.

    Example:
        >>> client = create_client()
        >>> count = count_files_in_bucket(client, 'my-bucket', 'data/raw/')
        >>> print(f'Found {count} files')
    """
    prefix = path or ''

    # Normalize to prefix (keep as-is if user intends exact key)
    if prefix and not prefix.endswith('/'):
        prefix = prefix.rstrip('/') + '/'

    try:
        count = 0
        kwargs = {'Bucket': bucket_name, 'Prefix': prefix}

        while True:
            resp = client.list_objects_v2(**kwargs)
            contents = resp.get('Contents', [])
            count += len(contents)

            if resp.get('IsTruncated'):
                kwargs['ContinuationToken'] = resp.get('NextContinuationToken')
            else:
                break

        return count
    except ClientError as e:
        logger.error(f'Error counting objects in bucket "{bucket_name}" with prefix "{prefix}": {e}')
        raise
    except Exception as e:
        logger.error(f'An unexpected error occurred while counting objects: {e}')
        raise


def find_files_in_bucket(client: 'S3Client', bucket_name: str) -> tuple[list[str], list[str]]:
    """
    Search for all .h5 and .txt files in an S3 bucket.

    Uses pagination to efficiently search through buckets of any size,
    categorizing files by extension into song files (.h5) and user files (.txt).

    Args:
        client: The boto3 S3 client instance.
        bucket_name: The name of the bucket to search.

    Returns:
        A tuple containing two lists:
            - First list: S3 object keys for all .h5 files
            - Second list: S3 object keys for all .txt files

    Raises:
        ClientError: If there's an error listing objects in the bucket.
        Exception: For any unexpected errors during search.

    Example:
        >>> client = create_client()
        >>> h5_files, txt_files = find_files_in_bucket(client, 'my-bucket')
        >>> print(f'Found {len(h5_files)} song files and {len(txt_files)} user files')
    """

    logger.info(f"Searching for files in bucket '{bucket_name}' using boto3 paginator...")

    paginator = client.get_paginator('list_objects_v2')
    song_files = []
    user_files = []

    # Paginate through all objects for songs
    for page in paginator.paginate(Bucket=bucket_name):
        for obj in page.get('Contents', []):
            if obj['Key'].endswith('.h5'):
                song_files.append(obj['Key'])
            elif obj['Key'].endswith('.txt'):
                user_files.append(obj['Key'])

    logger.info(f'Found {len(song_files)} .h5 files and {len(user_files)} .txt files.')
    return song_files, user_files
