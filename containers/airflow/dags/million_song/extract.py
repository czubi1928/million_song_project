import logging
import os
import tarfile
import zipfile
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)


def get_filename_from_url(url: str) -> str:
    """
    Extracts the last part of the URL's path component. For example:
    "http://example.com/path/to/file.txt" -> "file.txt".
    "http://example.com/path/to/" -> "" (or potentially 'to' depending on trailing slash handling, basename handles this well).
    "http://example.com/" -> "".
    :param url: The URL string.
    :return: The last part of the URL's path, or an empty string if the path is empty or ends in '/'.
    """
    logger.debug(f'Extracting filename from URL: {url}')

    try:
        # Parse the URL to get its components
        parsed_url = urlparse(url)

        # Get the path component (e.g., "/path/to/file.txt")
        url_path = parsed_url.path

        # Use os.path.basename to get the last component of the path
        # This handles trailing slashes correctly (e.g., "/dir/" -> "")
        filename = os.path.basename(url_path)

        logger.debug(f'Extracted filename: {filename}')
        return filename
    except Exception as e:
        logger.warning(f'An error occurred processing URL: {e}')
        return 'unknown'  # Return 'unknown' string in case of error


def download_dataset(url: str, name: str, path: str) -> None:
    """
    Download a particular dataset.
    :param url: The URL from which the dataset will be downloaded.
    :param name: The name of the dataset to be downloaded.
    :param path: The path to the file where the dataset will be saved.
    :return: None.
    """
    logger.debug(f'Starting download file "{name}"...')

    # Check if the file already exists
    if os.path.exists(path):
        # File already exists - skip the download
        logger.info(f'File "{name}" already exists in specified path. Skipping download...')
        return

    logger.info(f'File "{name}" not found in specified path. Starting download...')

    try:
        # Send a GET request to the URL
        response = requests.get(url, stream=True)
        response.raise_for_status()  # Raise an exception for bad status codes (4__ or 5__)

        # Open the file in binary write mode and save the content
        with open(path, 'wb') as file:
            for chunk in response.iter_content(chunk_size=10 * 1024):
                file.write(chunk)

        logger.info(f'File "{name}" downloaded successfully!')
    except Exception as e:
        logger.error(f'An unexpected error occurred while downloading file: {e}')
        raise


def extract_archive(name: str, folder: str, path: str) -> None:
    """
    archi
    Extract a file from the downloaded dataset.
    :param name: The name of the file to be extracted.
    :param folder: The folder where the file is located and where it will be extracted.
    :param path: The path to the file to be extracted.
    :return: None.
    """
    logger.info(f'Starting extraction of the file "{name}"...')

    try:
        # Check if in the folder there are more than one file
        # If yes, it means that the file was already extracted and skip the extraction
        if len(os.listdir(folder)) > 1:
            logger.warning(f'File "{name}" in directory "{folder}" is already extracted. Skipping extraction...')
            return

        if name == 'millionsongsubset.tar.gz':
            try:
                # Open the tar.gz file for reading with gzip compression...
                with tarfile.open(path, "r:gz") as tar:
                    # ... and extract all its contents to the specified folder
                    tar.extractall(path=folder)

                logger.info('File extracted successfully!')
            except FileNotFoundError:
                logger.error(f'Archive file "{name}" not found!')
                raise
            except tarfile.ReadError as e:
                logger.error(f'Error while reading tar.gz file: {e}')
                raise
            except Exception as e:
                logger.error(f'An unexpected error occurred during extraction: {e}')
                raise
        elif name == 'train_triplets.txt.zip':
            try:
                # Open the zip file for reading ...
                with zipfile.ZipFile(path, 'r') as zip_ref:
                    # ... and extract all its contents to the specified folder
                    zip_ref.extractall(path=folder)

                logger.info('File extracted successfully!')
            except FileNotFoundError:
                logger.error(f'Archive file not found!')
                raise
            except zipfile.BadZipFile as e:
                logger.error(f'Error reading zip file: {e}')
                raise
            except Exception as e:
                logger.error(f'An unexpected error occurred during extraction: {e}')
                raise
        else:
            logger.warning(f'File "{name}" is not specified in logic. Cannot extract dataset...')
            return
    except Exception as e:
        logger.error(f'An unexpected error occurred while extracting file: {e}')
        raise


def find_files_to_upload(folder: str) -> dict:
    file_paths = {}

    target_prefix = os.path.basename(folder)

    for root, _, files in os.walk(folder):
        for file in files:
            if file:
                # 1. Local path remains the full absolute path
                file_path = os.path.join(root, file)

                # 2. Calculate the S3 object key:
                # This explicitly flattens the structure: target_prefix/filename
                # Example: "songs/aaa.h5"
                object_path = os.path.join(target_prefix, file)

                # Note: If uploading to S3, you might want to force forward slashes:
                # object_path = f"{target_prefix}/{file}"

                file_paths.update({file_path: object_path})

    return file_paths
