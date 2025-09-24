# --- Imports ---
import logging
import os

import boto3
from botocore.exceptions import ClientError

# --- Object Storage Configuration ---
MINIO_LOGIN = os.getenv('MINIO_LOGIN')
MINIO_PASSWORD = os.getenv('MINIO_PASSWORD')
MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT')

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
            Bucket=bucket_name
        )
        logger.info(f'Bucket "{bucket_name}" created successfully!')
    except ClientError as e:
        if e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
            logger.info(f'Bucket "{bucket_name}" already exists...')
        else:
            logger.error(f'Error while creating bucket: {e}')
    except Exception as e:
        logger.error(f'An unexpected error occurred: {e}')


def upload_file_to_bucket(self, file_path: str, object_path: str):
    """"""

    try:
        # The 'head_object' method raises an exception if the object doesn't exist
        self.client.head_object(Bucket=self.bucket_name, Key=object_path)
        logger.info(f'{object_path} already exists in bucket {self.bucket_name}. Skipping upload...')
    except ClientError as e:
        # If the error code is 404, the object does not exist, so we can upload it.
        # Otherwise, it's a different error, and we should raise it.
        if e.response['Error']['Code'] == '404':
            try:
                self.client.upload_file(file_path, self.bucket_name, object_path)
                # logger.info(f'Successfully uploaded {file_path} to s3://{self.bucket_name}/{object_path}!')
            except ClientError as upload_error:
                logger.error(f'Error while uploading object to {self.bucket_name} bucket: {upload_error}')
    except Exception as e:
        logger.error(f'An unexpected error occurred: {e}')


def download_file_from_bucket(self, file_path: str, object_path: str):
    """"""

    try:
        self.client.upload_file(file_path, self.bucket_name, object_path)
        logger.info(
            f'Object "{file_path}" uploaded successfully to "{self.bucket_name}" bucket as S3 key "{object_path}"!')
    except ClientError as e:
        logger.error(f'Error while uploading object to {self.bucket_name} bucket: {e}')
    except Exception as e:
        logger.error(f'An unexpected error occurred: {e}')
