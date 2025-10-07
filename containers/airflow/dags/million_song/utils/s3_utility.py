# --- Imports ---
import logging
import os

import boto3
from botocore.exceptions import ClientError

# --- Object Storage Configuration ---
MINIO_LOGIN = os.getenv('MINIO_LOGIN')
MINIO_PASSWORD = os.getenv('MINIO_PASSWORD')
MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT')
# MINIO_LOGIN = 'minio'
# MINIO_PASSWORD = 'trN3FZfytfpMe4YJ'
# MINIO_ENDPOINT = 'http://localhost:9000'

logger = logging.getLogger(__name__)


def create_client() -> boto3.client:
    """
    Initializes and returns a boto3 S3 client configured.
    :return: Configured boto3 S3 client.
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
        logger.error(f'Error initializing client: {e}')
        raise
    except Exception as e:
        logger.error(f'An unexpected error occurred: {e}')
        raise


def create_bucket(client: boto3.client, bucket_name: str) -> None:
    """
    Create a bucket in the object storage.
    :param client: The boto3 S3 client.
    :param bucket_name: The name of the bucket to create.
    :return: None.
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
            logger.error(f'Error while creating bucket: {e}')
            raise
    except Exception as e:
        logger.error(f'An unexpected error occurred: {e}')
        raise


def upload_file_to_bucket(client: boto3.client, bucket_name: str, file_path, object_path: str) -> None:
    """
    Upload a file to the specified bucket in the object storage.
    If the object already exists, the upload is skipped.
    :param client: The boto3 S3 client.
    :param bucket_name: The name of the bucket to upload the file to.
    :param file_path: The local path of the file to upload.
    :param object_path: The desired S3 object key (path in the bucket).
    :return: None.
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


def count_files_in_bucket(client: boto3.client, bucket_name: str, path: str) -> int:
    """
    Count objects in `bucket_name` under the given `file_path` prefix.
    :param client: The boto3 S3 client.
    :param bucket_name: The name of the bucket to count objects in.
    :param path: The prefix (folder path) to count objects under.
    :return: The count of objects under the specified prefix.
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


def find_files_in_bucket(client: boto3.client, bucket_name: str) -> tuple[list, list]:
    """
    Searches for all .h5 and .txt files in the given S3 bucket using boto3.
    :param client: The boto3 S3 client.
    :param bucket_name: The name of the bucket to search files in.
    :return: A tuple containing two lists: one with .h5 file keys and another with .txt file keys.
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


