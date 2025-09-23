import logging
import os
import tarfile
import zipfile
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)


def _get_filename_from_url(url: str) -> str:
    """
    Extracts the last part of the URL's path component. For example:
    "http://example.com/path/to/file.txt" -> "file.txt".
    "http://example.com/path/to/" -> "" (or potentially 'to' depending on trailing slash handling, basename handles this well).
    "http://example.com/" -> "".

    :param url: The URL string.

    :return: The last part of the URL's path, or an empty string if the path is empty or ends in '/'.
    """
    logger.info(f'Extracting filename from URL: {url}')

    try:
        # Parse the URL to get its components
        parsed_url = urlparse(url)

        # Get the path component (e.g., "/path/to/file.txt")
        url_path = parsed_url.path

        # Use os.path.basename to get the last component of the path
        # This handles trailing slashes correctly (e.g., "/dir/" -> "")
        filename = os.path.basename(url_path)

        logger.info(f'Extracted filename: {filename}')

        return filename
    except Exception as e:
        logger.warning(f'An error occurred processing URL: {e}')

        return 'unknown'  # Return empty string in case of error


def _download_dataset(url: str, name: str, path: str) -> None:
    """
    Download a particular dataset.

    :param url: The URL from which the dataset will be downloaded.
    :param name: The name of the dataset to be downloaded.
    :param path: The path to the file where the dataset will be saved.

    :return: None.
    """
    logger.info(f'Starting download file "{name}"...')

    # Download the dataset
    try:
        # Check if the file already exists
        if os.path.exists(path):
            # File already exists - skip the download
            logger.info(f'File "{name}" already exists in specified path. Skipping download...')
        else:
            logger.info(
                f'File "{name}" not found in specified path. Starting download...')

            # Send a GET request to the URL
            response = requests.get(url, stream=True)
            response.raise_for_status()  # Raise an exception for bad status codes (4__ or 5__)

            # Open the file in binary write mode and save the content
            with open(path, 'wb') as file:
                for chunk in response.iter_content(chunk_size=10 * 1024):
                    file.write(chunk)

            logger.info('File downloaded successfully!')
    except Exception as e:
        logger.error(f'An unexpected error occurred while downloading file: {e}')


def _extract_dataset(name: str, folder: str, path: str) -> None:
    """
    Extract file from the downloaded dataset.

    :param name: The name of the file to be extracted.
    :param folder: The folder where the file is located and where it will be extracted.
    :param path: The path to the file to be extracted.

    :return: None.
    """
    logger.info(f'Starting extraction of the file "{name}"...')

    try:
        # Check if in folder there are more than one file
        # If yes, it's means that the file was already extracted and skip the extraction
        if len(os.listdir(folder)) > 1:
            logger.warning(f'File "{name}" in directory "{folder}" is already extracted. Skipping extraction...')
        else:
            if name == 'millionsongsubset.tar.gz':
                try:
                    # Open the tar.gz file for reading with gzip compression...
                    with tarfile.open(path, "r:gz") as tar:
                        # ... and extract all its contents to the specified folder
                        tar.extractall(path=folder)

                    logger.info('File extracted successfully!')
                except FileNotFoundError:
                    logger.error(f'Archive file "{name}" not found!')
                except tarfile.ReadError as e:
                    logger.error(f'Error while reading tar.gz file: {e}')
                except Exception as e:
                    logger.error(f'An unexpected error occurred during extraction: {e}')
            elif name == 'train_triplets.txt.zip':
                try:
                    # Open the zip file for reading ...
                    with zipfile.ZipFile(path, 'r') as zip_ref:
                        # ... and extract all its contents to the specified folder
                        zip_ref.extractall(path=folder)

                    logger.info('File extracted successfully!')
                except FileNotFoundError:
                    logger.error(f'Archive file not found!')
                except zipfile.BadZipFile as e:
                    logger.error(f'Error reading zip file: {e}')
                except Exception as e:
                    logger.error(f'An unexpected error occurred during extraction: {e}')
            else:
                logger.warning(f'File "{name}" is not specified in logic. Cannot extract dataset...')
    except Exception as e:
        logger.error(f'An unexpected error occurred while extracting file: {e}')


def _upload_dataset(client, folder: str):
    base_local_path_to_strip = os.path.dirname(folder)

    if not base_local_path_to_strip.endswith(os.sep):
        base_local_path_to_strip += os.sep

    for root, _, files in os.walk(folder):
        for file in files:
            if file:
                file_path = os.path.join(root, file)
                # Example file_path: "/opt/airflow/data/raw/song_dataset/part1/file.csv"

                # Calculate the S3 object key by making the file_path relative
                # to the base_local_path_to_strip.
                # os.path.relpath("/opt/airflow/data/raw/song_dataset/part1/file.csv", "/opt/airflow/data/raw/")
                # will result in "song_dataset/part1/file.csv"
                s3_object_name = os.path.relpath(file_path, base_local_path_to_strip)

                # Pass both the local file path and the desired S3 object name
                # to your upload method.
                client.upload_to_minio_bucket(file_path, s3_object_name)


def _download_extract_and_upload_dataset(client, raw_data_dir: str, name: str, url: str) -> None:
    """
    Download and extract dataset from the given URL.

    :param raw_data_dir: The directory where the raw data will be stored.
    :param name: The name of the dataset to be downloaded and extracted.
    :param url: The URL from which the dataset will be downloaded.

    :return: None.
    """
    # Get the filename from the URL
    file_name = _get_filename_from_url(url)
    file_folder = os.path.join(raw_data_dir, name)
    file_path = os.path.join(file_folder, file_name)

    logger.info(f'{file_name}, {file_folder}, {file_path}')

    # Ensure the directory exists
    os.makedirs(file_folder, exist_ok=True)

    # Download dataset
    _download_dataset(url, file_name, file_path)

    # Extract dataset
    _extract_dataset(file_name, file_folder, file_path)

    # Upload to "s3" bucket
    _upload_dataset(client, file_folder)


def extract(client, raw_data_dir: str, datasets: dict) -> None:
    """
    Extracts the "Million Song" dataset from the specified URLs.

    :param client:
    :param raw_data_dir: The directory where the raw data will be stored.
    :param datasets: A dictionary containing dataset names as keys and their corresponding URLs as values.

    :return: None.
    """

    logger.info('Starting extraction "Million Song" dataset...')

    # Ensure the base temporary directory exists
    os.makedirs(raw_data_dir, exist_ok=True)

    # Download and extract datasets
    for dataset_name, dataset_url in datasets.items():
        logger.debug(f'--- Processing "{dataset_name}" dataset...')
        _download_extract_and_upload_dataset(client, raw_data_dir, dataset_name, dataset_url)

    logger.info('Extraction "Million Song" dataset completed successfully!')
