import io
import logging
from typing import TYPE_CHECKING

import h5py
import numpy as np
import pandas as pd

from exceptions import DataTransformationError, S3OperationError

if TYPE_CHECKING:
    from type_hints import S3Client

logger = logging.getLogger(__name__)


def _check_file_exists(client: 'S3Client', bucket: str, key: str) -> bool:
    """
    Check if a file exists in S3 bucket.
    
    Args:
        client: Boto3 S3 client instance.
        bucket: Name of the S3 bucket.
        key: Object key to check.
        
    Returns:
        True if file exists, False otherwise.
    """
    try:
        client.head_object(Bucket=bucket, Key=key)
        logger.debug(f"File {key} exists in bucket {bucket}.")
        return True
    except client.exceptions.ClientError as e:
        if e.response['Error']['Code'] == '404':
            logger.debug(f"File {key} does not exist in bucket {bucket}.")
            return False
        raise S3OperationError(
            f"Error checking file existence",
            bucket=bucket,
            key=key
        ) from e


def _read_h5_from_s3(client: 'S3Client', bucket: str, key: str) -> io.BytesIO:
    """
    Read HDF5 file from S3 into memory buffer.
    
    Args:
        client: Boto3 S3 client instance.
        bucket: Name of the S3 bucket.
        key: Object key to read.
        
    Returns:
        In-memory buffer containing the HDF5 file.
    """
    s3_object = client.get_object(Bucket=bucket, Key=key)
    h5_body = s3_object['Body']
    return io.BytesIO(h5_body.read())


def _write_parquet_to_s3(
    client: 'S3Client',
    df: pd.DataFrame,
    bucket: str,
    key: str
) -> None:
    """
    Write DataFrame as Parquet to S3.
    
    Args:
        client: Boto3 S3 client instance.
        df: DataFrame to write.
        bucket: Name of the S3 bucket.
        key: Object key for the output file.
    """
    buffer = io.BytesIO()
    df.to_parquet(buffer, engine='pyarrow', index=False)
    client.put_object(Bucket=bucket, Key=key, Body=buffer.getvalue())


def _extract_single_dataset(obj: h5py.Dataset, decoding: str, table_name: str) -> pd.DataFrame | None:
    """
    Extract a single HDF5 dataset and convert it to a DataFrame.

    Reads an HDF5 dataset object, converts it to a pandas DataFrame, and
    standardizes column names. Performs specific transformations for metadata_songs.

    Args:
        obj: The HDF5 Dataset object to extract.
        decoding: The character encoding to use (e.g., 'utf-8').
        table_name: The name identifying the dataset type (e.g., 'metadata_songs').

    Returns:
        A pandas DataFrame with the extracted and processed data, or None if
        an error occurs during processing.

    Example:
        >>> with h5py.File('song.h5', 'r') as f:
        ...     df = _extract_single_dataset(f['/metadata/songs'], 'utf-8', 'metadata_songs')
    """
    try:
        # Use numpy array for better performance
        data = np.array(obj)
        df = pd.DataFrame(data)
        
        # Vectorized column name transformation
        df.columns = df.columns.str.lower()

        if table_name == "metadata_songs":
            # Use rename with dict for clarity and performance
            column_mapping = {
                "artist_name": "name",
                "artist_location": "location",
                "artist_longitude": "longitude",
                "artist_latitude": "latitude"
            }
            df = df.rename(columns=column_mapping)

        return df

    except Exception as e:
        raise DataTransformationError(
            f"Error processing dataset",
            dataset_name=table_name
        ) from e


def _extract_and_merge_song_file(h5_file: h5py.File, datasets: list[str], decoding: str) -> pd.DataFrame | None:
    """
    Extract and merge multiple datasets from a single HDF5 file.

    Extracts analysis, metadata, and musicbrainz datasets from an HDF5 file
    and merges them into a single wide DataFrame using pandas concat.

    Args:
        h5_file: An open HDF5 File object containing the datasets.
        datasets: List of dataset paths within the HDF5 file to extract.
        decoding: The character encoding to use for string data.

    Returns:
        A merged pandas DataFrame containing all datasets, or None if
        core datasets are missing or extraction fails.

    Example:
        >>> with h5py.File('song.h5', 'r') as f:
        ...     df = _extract_and_merge_song_file(
        ...         f,
        ...         ['/analysis/songs', '/metadata/songs'],
        ...         'utf-8'
        ...     )
    """
    # Pre-allocate dict for better performance
    dataframes = {}

    # Extract all components
    for path in datasets:
        if path not in h5_file:
            continue
            
        table_name = path.lstrip("/").replace("/", "_")
        df = _extract_single_dataset(h5_file[path], decoding, table_name)
        
        if df is not None:
            dataframes[table_name] = df

    # Check for required datasets
    if "analysis_songs" not in dataframes or "metadata_songs" not in dataframes:
        logger.warning(f"Skipping file {h5_file}: Missing core datasets.")
        return None

    # Concat all dataframes at once (more efficient than multiple merges)
    merged_df = pd.concat(dataframes.values(), axis=1)

    logger.debug(f"Merged DataFrame shape: {merged_df.shape}")
    return merged_df


def process_songs_to_parquet(
    client: 'S3Client',
    raw_bucket: str,
    song_keys: list[str],
    staging_bucket: str,
    datasets_to_extract: list[str],
    decoding: str
) -> None:
    """
    Process HDF5 song files from S3 and convert them to Parquet format.

    Reads HDF5 files from S3, extracts and merges multiple datasets into wide
    DataFrames, and writes the results as Parquet files to a staging bucket.
    Preserves the key structure from raw to staging.

    Args:
        client: Boto3 S3 client for AWS/MinIO operations.
        raw_bucket: Name of the S3 bucket containing raw HDF5 files.
        song_keys: List of S3 object keys for HDF5 files to process.
        staging_bucket: Name of the S3 bucket for output Parquet files.
        datasets_to_extract: List of HDF5 dataset paths to extract from each file.
        decoding: Character encoding for string data (e.g., 'utf-8').

    Raises:
        Exception: If file processing fails for any song file.

    Example:
        >>> process_songs_to_parquet(
        ...     s3_client,
        ...     'raw-bucket',
        ...     ['songs/A/B/C/track.h5'],
        ...     'staging-bucket',
        ...     ['/analysis/songs', '/metadata/songs'],
        ...     'utf-8'
        ... )
    """
    logger.info('Starting processing of song dataset files (Merged Output)...')

    for raw_key in song_keys:
        # Determine the base output path for this file
        output_key = raw_key.rsplit('.', 1)[0] + '.parquet'

        # Check if output already exists
        if _check_file_exists(client, staging_bucket, output_key):
            continue

        try:
            # Read H5 file from S3
            in_memory_buffer = _read_h5_from_s3(client, raw_bucket, raw_key)

            with h5py.File(in_memory_buffer, 'r') as h5_file:
                # Extract and merge datasets
                final_df = _extract_and_merge_song_file(h5_file, datasets_to_extract, decoding)

                if final_df is None or final_df.empty:
                    logger.warning(f"Final merged data for {raw_key} was empty. Skipping write.")
                    continue

                # Write to S3
                _write_parquet_to_s3(client, final_df, staging_bucket, output_key)
                logger.debug(f"Wrote merged song data for {raw_key} to s3://{staging_bucket}/{output_key}")
                
        except DataTransformationError:
            # Re-raise our custom exceptions
            raise
        except Exception as e:
            raise DataTransformationError(
                f'Failed to process file',
                dataset_name=raw_key
            ) from e

    logger.info("Song dataset processing complete.")


def process_users_to_parquet_chunked(
    client: 'S3Client',
    raw_bucket: str,
    user_keys: list[str],
    staging_bucket: str
) -> None:
    """
    Process large user text files from S3 and convert them to Parquet format.

    Reads large user interaction .txt files in chunks to prevent out-of-memory
    errors. Each chunk is transformed and written as a separate Parquet file
    to the staging bucket.

    Args:
        client: Boto3 S3 client for AWS/MinIO operations.
        raw_bucket: Name of the S3 bucket containing raw user data files.
        user_keys: List of S3 object keys for user .txt files to process.
        staging_bucket: Name of the S3 bucket for output Parquet files.

    Raises:
        Exception: If file processing fails for any user file.

    Note:
        Uses a chunk size of 1,000,000 rows to balance memory usage and
        processing efficiency. Each chunk is saved as a separate file
        with naming pattern: {base_name}_chunk_{N}.parquet

    Example:
        >>> process_users_to_parquet_chunked(
        ...     s3_client,
        ...     'raw-bucket',
        ...     ['users/train_triplets.txt'],
        ...     'staging-bucket'
        ... )
    """
    logger.info('Starting processing of user dataset files via chunking...')

    # Import chunk size from config
    from config import CHUNK_SIZE

    for raw_key in user_keys:
        try:
            s3_object = client.get_object(Bucket=raw_bucket, Key=raw_key)
            body_stream = s3_object['Body']

            # Use read_csv with optimized parameters
            csv_iterator = pd.read_csv(
                body_stream,
                sep="\t",
                encoding='utf-8',
                header=None,
                names=["user_id", "song_id", "play_count"],
                chunksize=CHUNK_SIZE,
                engine='c',  # Use faster C engine
                dtype={'user_id': 'str', 'song_id': 'str', 'play_count': 'int32'}  # Explicit dtypes for performance
            )

            base_output_name = raw_key.rsplit('.', 1)[0]

            for chunk_index, df_chunk in enumerate(csv_iterator):
                if df_chunk.empty:
                    continue

                output_key = f"{base_output_name}_chunk_{chunk_index}.parquet"

                # Check if chunk already exists
                if _check_file_exists(client, staging_bucket, output_key):
                    continue

                # Write chunk to S3
                _write_parquet_to_s3(client, df_chunk, staging_bucket, output_key)
                logger.info(f"Wrote chunk {chunk_index} of {raw_key} to s3://{staging_bucket}/{output_key}")

        except DataTransformationError:
            # Re-raise our custom exceptions
            raise
        except Exception as e:
            raise DataTransformationError(
                f"Failed to process user file",
                dataset_name=raw_key
            ) from e

    logger.info("User dataset processing complete.")
