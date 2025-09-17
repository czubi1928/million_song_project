# TODO: Create docstring
import logging
import os

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

# --- Object Storage Configuration ---
MINIO_CONN_LOGIN = os.getenv('MINIO_CONN_LOGIN')
MINIO_CONN_PASSWORD = os.getenv('MINIO_CONN_PASSWORD')
MINIO_ENDPOINT_URL = os.getenv('MINIO_ENDPOINT_URL')

_boto3_s3_client_instance = None


class MinioUtility:
    """"""

    def __init__(self, service_name: str, bucket_name: str):
        """"""

        global _boto3_s3_client_instance

        self.service_name = service_name
        self.bucket_name = bucket_name
        self.client = None

        try:
            _boto3_s3_client_instance = boto3.client(
                self.service_name,
                endpoint_url=MINIO_ENDPOINT_URL,
                aws_access_key_id=MINIO_CONN_LOGIN,
                aws_secret_access_key=MINIO_CONN_PASSWORD,
            )
            self.client = _boto3_s3_client_instance
            logger.info(f'INIT: Initialization for client {self.service_name} completed successfully!')
        except ClientError as e:
            logger.error(f'INIT: Error with init client: {e}')
            raise
        except Exception as e:
            logger.error(f'INIT: An unexpected error occurred: {e}')
            raise

    def create_minio_bucket(self):
        """"""

        try:
            self.client.create_bucket(Bucket=self.bucket_name)
            logger.info(f'CREATE: Bucket "{self.bucket_name}" created successfully!')
        except ClientError as e:
            if e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
                logger.warning(f'CREATE: Bucket "{self.bucket_name}" already exists...')
            else:
                logger.error(f'CREATE: Error while creating bucket: {e}')
        except Exception as e:
            logger.error(f'CREATE: An unexpected error occurred: {e}')

    def upload_to_minio_bucket(self, file_path: str, object_path: str):
        """"""

        try:
            self.client.upload_file(file_path, self.bucket_name, object_path)
            logger.info(
                f'UPLOAD: Object "{file_path}" uploaded successfully to "{self.bucket_name}" bucket as S3 key "{object_path}"!')
        except ClientError as e:
            logger.error(f'UPLOAD: Error while uploading object to {self.bucket_name} bucket: {e}')
        except Exception as e:
            logger.error(f'UPLOAD: An unexpected error occurred: {e}')

    def download_from_minio_bucket(self, file_path: str, object_path: str):
        """"""

        try:
            self.client.upload_file(file_path, self.bucket_name, object_path)
            logger.info(
                f'DOWNLOAD: Object "{file_path}" uploaded successfully to "{self.bucket_name}" bucket as S3 key "{object_path}"!')
        except ClientError as e:
            logger.error(f'DOWNLOAD: Error while uploading object to {self.bucket_name} bucket: {e}')
        except Exception as e:
            logger.error(f'DOWNLOAD: An unexpected error occurred: {e}')
