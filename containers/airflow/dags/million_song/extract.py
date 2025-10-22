import logging
import tarfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import requests

from enums import ArchiveType
from exceptions import DownloadError, ArchiveExtractionError

logger = logging.getLogger(__name__)


def _extract_tar_gz(file_path: str | Path, destination: str | Path) -> None:
    """
    Extract the tar.gz archive to destination.

    Args:
        file_path: Path to the tar.gz file.
        destination: Directory where files will be extracted.

    Raises:
        tarfile.ReadError: If there's an error reading the tar.gz file.
    """
    with tarfile.open(file_path, "r:gz") as tar:
        tar.extractall(path=destination)


def _extract_zip(file_path: str | Path, destination: str | Path) -> None:
    """
    Extract zip archive to destination.

    Args:
        file_path: Path to the zip file.
        destination: Directory where files will be extracted.

    Raises:
        zipfile.BadZipFile: If there's an error reading the zip file.
    """
    with zipfile.ZipFile(file_path, 'r') as zip_ref:
        zip_ref.extractall(path=destination)


def get_filename_from_url(url: str) -> str:
    """
    Extract the filename from a URL path.

    Extracts the last component of the URL's path. Handles trailing slashes
    appropriately using os.path.basename.

    Args:
        url: The URL string to extract filename from.

    Returns:
        The filename extracted from the URL path, or 'unknown' if an error occurs.
        Returns empty string if path is empty or ends with '/'.

    Example:
        >>> get_filename_from_url('http://example.com/path/to/file.txt')
        'file.txt'
        >>> get_filename_from_url('http://example.com/path/to/')
        ''
    """
    logger.debug(f'Extracting filename from URL: {url}')

    try:
        parsed_url = urlparse(url)
        # Use Path for cleaner path operations
        filename = Path(parsed_url.path).name
        logger.debug(f'Extracted filename: {filename}')
        return filename
    except Exception as e:
        logger.warning(f'An error occurred processing URL: {e}')
        return 'unknown'


def download_dataset(url: str, name: str, path: str | Path) -> None:
    """
    Download a dataset file from a URL to local storage.

    Downloads a dataset file if it doesn't already exist at the destination path.
    Uses streaming to handle large files efficiently.

    Args:
        url: The HTTP/HTTPS URL of the dataset to download.
        name: The name of the dataset for logging purposes.
        path: The local file path where the dataset will be saved.

    Raises:
        requests.exceptions.RequestException: If download fails due to network issues.
        IOError: If file cannot be written to destination.

    Example:
        >>> download_dataset(
        ...     'https://example.com/data.zip',
        ...     'data',
        ...     '/tmp/datasets/data.zip'
        ... )
    """
    logger.debug(f'Starting download file "{name}"...')

    file_path = Path(path)

    # Check if the file already exists
    if file_path.exists():
        logger.info(f'File "{name}" already exists in specified path. Skipping download...')
        return

    logger.info(f'File "{name}" not found in specified path. Starting download...')

    try:
        # Send a GET request to the URL with streaming
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()

        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Open the file in binary write mode and save the content
        with file_path.open('wb') as file:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:  # Filter out keep-alive chunks
                    file.write(chunk)

        logger.info(f'File "{name}" downloaded successfully!')
    except requests.exceptions.RequestException as e:
        raise DownloadError(
            f'Failed to download file "{name}"',
            url=url,
            status_code=getattr(e.response, 'status_code', None)
        ) from e
    except IOError as e:
        raise DownloadError(
            f'Failed to write file "{name}" to {file_path}',
            url=url
        ) from e
    except Exception as e:
        raise DownloadError(f'Unexpected error downloading file "{name}"', url=url) from e


def extract_archive(name: str, folder: str | Path, path: str | Path) -> None:
    """
    Extract a compressed archive file to a destination folder.

    Supports tar.gz and zip file formats. Skips extraction if files already exist
    in the destination folder. Specifically handles Million Song Dataset archives.

    Args:
        name: The filename of the archive (used to determine extraction method).
        folder: The destination directory where files will be extracted.
        path: The full path to the archive file to extract.

    Raises:
        FileNotFoundError: If the archive file doesn't exist.
        tarfile.ReadError: If there's an error reading tar.gz files.
        zipfile.BadZipFile: If there's an error reading zip files.
        ValueError: If archive type is not supported.

    Example:
        >>> extract_archive(
        ...     'millionsongsubset.tar.gz',
        ...     '/tmp/extracted/',
        ...     '/tmp/millionsongsubset.tar.gz'
        ... )
    """
    logger.info(f'Starting extraction of the file "{name}"...')

    folder_path = Path(folder)

    # Check if already extracted
    if len(list(folder_path.iterdir())) > 1:
        logger.warning(f'File "{name}" in directory "{folder}" is already extracted. Skipping extraction...')
        return

    # Determine archive type using enum
    archive_type = ArchiveType.from_filename(name)

    if archive_type is None:
        logger.warning(f'File "{name}" is not a supported archive type. Cannot extract dataset...')
        return

    # Use match/case with enum for type-safe extraction
    match archive_type:
        case ArchiveType.TAR_GZ:
            extractor = _extract_tar_gz
        case ArchiveType.ZIP:
            extractor = _extract_zip
        case _:
            logger.warning(f'Unsupported archive type: {archive_type}')
            return

    try:
        extractor(path, folder)
        logger.info('File extracted successfully!')
    except FileNotFoundError as e:
        raise ArchiveExtractionError(
            f'Archive file "{name}" not found',
            archive_path=str(path),
            archive_type=str(archive_type)
        ) from e
    except (tarfile.ReadError, zipfile.BadZipFile) as e:
        raise ArchiveExtractionError(
            f'Error extracting "{name}": Invalid or corrupted archive',
            archive_path=str(path),
            archive_type=str(archive_type)
        ) from e
    except Exception as e:
        raise ArchiveExtractionError(
            f'Unexpected error during extraction of "{name}"',
            archive_path=str(path),
            archive_type=str(archive_type)
        ) from e


def find_files_to_upload(folder: str | Path) -> dict[str, str]:
    """
    Recursively find all files in a directory and generate S3 object paths.

    Walks through the directory tree and creates a mapping of local file paths
    to their corresponding S3 object keys. The S3 keys flatten the directory
    structure to target_prefix/filename format.

    Args:
        folder: The root directory path to search for files.

    Returns:
        A dictionary mapping local file paths to S3 object keys.
        Example: {'/path/to/file.h5': 'songs/file.h5'}

    Example:
        >>> files = find_files_to_upload('/tmp/songs')
        >>> print(files)
        {'/tmp/songs/subdir/track.h5': 'songs/track.h5'}
    """
    folder_path = Path(folder)
    target_prefix = folder_path.name
    file_paths: dict[str, str] = {}

    # Use pathlib's rglob for recursive file search
    for file_path in folder_path.rglob('*'):
        if file_path.is_file():
            # Flatten structure: target_prefix/filename
            object_path = f"{target_prefix}/{file_path.name}"
            file_paths[str(file_path)] = object_path

    return file_paths
