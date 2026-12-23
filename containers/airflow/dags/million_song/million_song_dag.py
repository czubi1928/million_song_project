import logging
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from airflow.sdk import chain, dag, task

if TYPE_CHECKING:
    from type_hints import S3Client

current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.append(str(current_dir))

# The project modules are importable only after the sys.path change above
import config  # noqa: E402
from extract import (  # noqa: E402
    download_dataset,
    extract_archive,
    find_files_to_upload,
    get_filename_from_url,
)
from transform import process_songs_to_parquet, process_users_to_parquet_chunked  # noqa: E402
from utils.s3_utility import (  # noqa: E402
    count_files_in_bucket,
    create_bucket,
    create_client,
    find_files_in_bucket,
    upload_file_to_bucket,
)

# --- Declarations ---
raw_bucket_name = config.RAW_BUCKET_NAME
staging_bucket_name = config.STAGING_BUCKET_NAME
datasets = config.DATASETS_TO_DOWNLOAD
temp_data_dir = config.TEMP_DATA_DIR
database_path = config.DATABASE_PATH
datasets_to_extract = config.H5_DATASETS_TO_PROCESS
dbt_part_command = config.DBT_PART_COMMAND
incomplete_uploads_folder = "_incomplete_uploads"  # Folder in the raw bucket, see extract_datasets_task

logger = logging.getLogger(__name__)


# --- Helper Functions ---
def _ensure_temp_directory(temp_dir: Path | str) -> None:
    """
    Ensure the temporary directory exists.

    Args:
        temp_dir: Path to the temporary directory.

    Raises:
        PermissionError: If unable to create the directory.
    """
    temp_path = Path(temp_dir)
    temp_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Ensured temporary directory exists: {temp_path}")


def _should_skip_processing(client: "S3Client", bucket_name: str, dataset_name: str, operation: str) -> bool:
    """
    Check if processing should be skipped based on existing files in bucket.

    Args:
        client: S3 client instance.
        bucket_name: Name of the bucket to check.
        dataset_name: Name of the dataset being processed.
        operation: Description of the operation (for logging).

    Returns:
        True if files already exist and processing should be skipped, False otherwise.
    """
    file_count = count_files_in_bucket(client, bucket_name, dataset_name)
    if file_count > 0:
        logger.info(
            f'Found {file_count} files for "{dataset_name}" in "{bucket_name}" bucket. ' f"Skipping {operation}."
        )
        return True
    return False


def _cleanup_temp_directory(temp_dir: Path | str) -> None:
    """
    Clean up the temporary directory.

    Args:
        temp_dir: Path to the temporary directory to remove.

    Raises:
        OSError: If unable to remove the directory.
    """
    temp_path = Path(temp_dir)
    if temp_path.exists():
        try:
            shutil.rmtree(temp_path)
            logger.info(f"Cleaned up temporary directory: {temp_path}")
        except OSError as e:
            logger.warning(f"Error cleaning up temporary directory {temp_path}: {e}")


# --- DAG: million_song_dag ---
@dag(
    dag_id="million_song_dag",  # Unique DAG ID for Airflow UI
    schedule="@once",  # Static demo data - no recurring schedule needed
    # NOTE: '@once' is appropriate here because the Million Song Dataset and Taste Profile
    # data are static historical snapshots. No new data arrives, so scheduled runs would
    # reprocess identical data without benefit. Production pipelines with live data would
    # use '@daily' or '@hourly' with incremental loading logic to process only new records.
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),  # Without it Airflow never schedules an "@once" DAG
    catchup=False,  # Prevents backfilling of historical runs
    dagrun_timeout=None,
    tags=["million-song", "lakehouse", "elt", "minio", "duckdb", "dbt", "parquet"],
    is_paused_upon_creation=False,  # Automatically unpause DAG on startup
    doc_md="""
    ### Million Song Dataset - Lakehouse ELT Pipeline

    This DAG implements a modern lakehouse architecture for processing the Million Song Dataset,
    orchestrating data extraction, transformation to Parquet format, storage in MinIO (S3-compatible),
    and analytical table creation using dbt and DuckDB.

    **Architecture Pattern:**
    - **Data Lake:** MinIO object storage with raw and staging buckets
    - **File Format:** Parquet for efficient columnar storage
    - **Transformation Engine:** dbt (Data Build Tool) for SQL-based transformations
    - **Analytics Database:** DuckDB querying Parquet files directly from MinIO
    - **Schema Design:** Star schema with fact and dimension tables

    **Project Structure:**
    - `config.py`: Configuration settings (bucket names, paths, datasets URLs)
    - `extract.py`: Dataset download, extraction, and upload to MinIO raw bucket
    - `transform.py`: Raw file processing (HDF5 → Parquet, TXT → Parquet)
    - `utils/s3_utility.py`: MinIO/S3 client operations (bucket creation, file upload/download)
    - `million_song_dag.py`: DAG definition and task orchestration
    - `dbt/models/`: dbt models for dimensional modeling (dim_artists, dim_songs, dim_users, fact_plays)

    **Data Sources:**
    - **Million Song Dataset Subset:** 10,000 songs in HDF5 format with metadata
      (artist, title, year, tempo, key, mode, etc.)
    - **Taste Profile Subset:** User listening history with play counts (user_id, song_id, play_count triplets)

    **Pipeline Flow:**
    1. **Create Buckets:** Initialize MinIO buckets (`raw` and `staging`) for data lake storage
    2. **Extract Datasets:** Download archives from URLs, extract files, upload to `raw` bucket
    3. **Transform to Parquet:**
       - Process HDF5 files → extract song/artist attributes → convert to Parquet → upload to `staging` bucket
       - Process TXT files → parse user listening data → convert to Parquet → upload to `staging` bucket
    4. **Prepare dbt Environment:** Install dbt dependencies and configure DuckDB connection with MinIO
    5. **Create Dimension Tables:** Run dbt models to build `dim_artists`, `dim_songs`, `dim_users` from staging
       Parquet files
    6. **Create Fact Table:** Run dbt model to build `fact_plays` (user-song plays with play counts)
    7. **Test Data Quality:** Execute dbt tests (uniqueness, referential integrity, accepted values)
    8. **Generate Documentation:** Create dbt docs with data lineage and catalog

    **Output Schema (Star Schema):**
    - `dim_artists` - Artist dimension (artist_sk, artist_id, name, location, latitude, longitude)
    - `dim_songs` - Song dimension (song_sk, song_id, title, release, year, duration, tempo, key, mode, loudness)
    - `dim_users` - User dimension (user_sk, user_id)
    - `fact_plays` - Fact table (play_sk, artist_sk, song_sk, user_sk, play_count)

    **Key Features:**
    - Idempotent execution: Skips download/extraction if data already exists in buckets
    - Chunked processing: Handles large user data files with memory-efficient streaming
    - Data quality testing: 24 dbt tests validate schema, relationships, and business rules
    - Auto-generated documentation: dbt docs provide searchable data catalog with lineage
    """,
)
def million_song_dag():
    @task(task_id="create_buckets")
    def create_buckets_task():
        """
        Create raw and staging buckets in MinIO object storage.

        Initializes the S3 client and creates both raw and staging buckets
        required for the lakehouse architecture. Idempotent - silently succeeds
        if buckets already exist.

        Raises:
            ClientError: If bucket creation fails for reasons other than
                the bucket already existing.

        Note:
            Creates buckets defined in config.RAW_BUCKET_NAME and
            config.STAGING_BUCKET_NAME.
        """

        logger.info("Starting task for creating buckets...")

        client = create_client()

        for bucket_name in [raw_bucket_name, staging_bucket_name]:
            create_bucket(client, bucket_name)

        logger.info("Task for creating buckets completed!")

    @task(task_id="extract_datasets")
    def extract_datasets_task():
        """
        Download, extract, and upload Million Song datasets to raw bucket.

        Orchestrates the complete extraction pipeline:
        1. Downloads dataset archives from configured URLs
        2. Extracts compressed files (tar.gz, zip)
        3. Uploads extracted files to MinIO raw bucket
        4. Cleans up temporary files

        The task is idempotent - skips a dataset that is already in the raw
        bucket. While files are uploaded, a marker object exists in the raw
        bucket. If a run stops halfway, the marker stays and the next run
        processes the dataset again. Processes both song dataset (HDF5 files)
        and user dataset (text files).

        Raises:
            PermissionError: If unable to create temporary directories.
            OSError: If file operations fail during extraction or cleanup.

        Note:
            Downloads datasets from URLs defined in config.DATASETS_TO_DOWNLOAD.
            Uses temporary directory defined in config.TEMP_DATA_DIR.
        """

        logger.info("Starting task for extracting datasets...")

        client = create_client()

        # Ensure the base temporary directory exists
        _ensure_temp_directory(temp_data_dir)

        for dataset_name, dataset_url in datasets.items():
            logger.info(f'Downloading, extracting and uploading "{dataset_name}" dataset...')

            # Files in the bucket are complete only if no earlier upload was interrupted
            marker_folder = f"{incomplete_uploads_folder}/{dataset_name}"
            marker_key = f"{marker_folder}/marker"
            if count_files_in_bucket(client, raw_bucket_name, marker_folder) > 0:
                logger.warning(f'An earlier upload of "{dataset_name}" was interrupted. Processing it again.')
            elif _should_skip_processing(client, raw_bucket_name, dataset_name, "download and extraction"):
                continue

            filename = get_filename_from_url(dataset_url)

            # Define paths using pathlib
            file_folder = Path(temp_data_dir) / dataset_name
            file_path = file_folder / filename

            # Start from an empty directory, an interrupted run may have left partial files
            _cleanup_temp_directory(file_folder)
            file_folder.mkdir(parents=True, exist_ok=True)

            # Download dataset
            download_dataset(dataset_url, filename, file_path)

            # Extract dataset
            extract_archive(filename, file_folder, file_path)

            # Delete archive file
            if file_path.exists():
                try:
                    file_path.unlink()
                except OSError as e:
                    logger.warning(f"Error deleting archive {file_path}: {e}")

            # Find extracted files and upload to "s3" bucket
            files_to_upload = find_files_to_upload(file_folder)

            client.put_object(Bucket=raw_bucket_name, Key=marker_key, Body=b"")
            for file_path, object_path in files_to_upload.items():
                upload_file_to_bucket(client, raw_bucket_name, file_path, object_path)
            client.delete_object(Bucket=raw_bucket_name, Key=marker_key)

        # Clean up temporary directory
        _cleanup_temp_directory(temp_data_dir)

        logger.info("Task for extracting datasets completed!")

    @task(task_id="transform_raw_files_to_parquet")
    def transform_raw_files_to_parquet_task():
        """
        Transform raw HDF5 and text files to Parquet format in staging bucket.

        Processes files from the raw bucket and converts them to efficient
        Parquet format for analytical queries:
        - HDF5 song files: Extracts and merges datasets, converts to Parquet
        - Text user files: Parses tab-separated data in chunks, converts to Parquet

        The task is idempotent - every Parquet file that already exists in the
        staging bucket is skipped, so a rerun after a partial failure only adds
        the missing files. Uses chunked processing for large files
        to prevent memory issues.

        Raises:
            PermissionError: If unable to create temporary directories.
            Exception: If file processing fails during transformation.

        Note:
            Transforms files from config.RAW_BUCKET_NAME to config.STAGING_BUCKET_NAME.
            Uses datasets defined in config.H5_DATASETS_TO_PROCESS.
        """

        logger.info("Starting task for transforming files to Parquet...")

        client = create_client()

        # Ensure the base temporary directory exists
        _ensure_temp_directory(temp_data_dir)

        song_keys, user_keys = find_files_in_bucket(client, raw_bucket_name)

        # Process the song (.h5) files
        if song_keys:
            process_songs_to_parquet(
                client=client,
                raw_bucket=raw_bucket_name,
                song_keys=song_keys,
                staging_bucket=staging_bucket_name,
                datasets_to_extract=datasets_to_extract,
                decoding="utf-8",
            )
        else:
            logger.warning("No song files found to process.")

        # Process the user (.txt) files
        if user_keys:
            process_users_to_parquet_chunked(
                client=client, raw_bucket=raw_bucket_name, user_keys=user_keys, staging_bucket=staging_bucket_name
            )
        else:
            logger.warning("No user files found to process.")

        # Clean up temporary directory
        _cleanup_temp_directory(temp_data_dir)

        logger.info("Task for transforming files to Parquet completed!")

    @task.bash(task_id="prepare_dbt_environment")
    def prepare_dbt_environment_task() -> str:
        """
        Install dbt dependencies from packages.yml.

        Prepares the dbt environment by installing required packages and
        dependencies defined in the dbt project's packages.yml file.

        Returns:
            Bash command string to install dbt dependencies.

        Note:
            Uses dbt project directory and profile from config.DBT_PART_COMMAND.
        """
        return f"dbt deps {dbt_part_command}"

    @task.bash(task_id="create_dim_artists_table", retries=3, retry_delay=timedelta(minutes=1))
    def create_dim_artists_table_task() -> str:
        """
        Create dim_artists dimension table using dbt.

        Runs the dbt model to build the artists dimension table with attributes
        including artist_sk, artist_id, name, location, latitude, and longitude.
        Reads from staging Parquet files in MinIO.

        Returns:
            Bash command string to run the dim_artists dbt model.

        Note:
            Retries up to 3 times with 1-minute delay on failure.
            Uses DuckDB to query Parquet files directly from MinIO.
        """
        return f"dbt run --select dim_artists {dbt_part_command}"

    @task.bash(task_id="create_dim_songs_table", retries=3, retry_delay=timedelta(minutes=1))
    def create_dim_songs_table_task() -> str:
        """
        Create dim_songs dimension table using dbt.

        Runs the dbt model to build the songs dimension table with attributes
        including song_sk, song_id, title, release, year, duration, tempo,
        key, mode, and loudness. Reads from staging Parquet files in MinIO.

        Returns:
            Bash command string to run the dim_songs dbt model.

        Note:
            Retries up to 3 times with 1-minute delay on failure.
            Uses DuckDB to query Parquet files directly from MinIO.
        """
        return f"dbt run --select dim_songs {dbt_part_command}"

    @task.bash(task_id="create_dim_users_table", retries=3, retry_delay=timedelta(minutes=1))
    def create_dim_users_table_task() -> str:
        """
        Create dim_users dimension table using dbt.

        Runs the dbt model to build the users dimension table with attributes
        including user_sk and user_id. Extracts unique users from staging
        Parquet files in MinIO.

        Returns:
            Bash command string to run the dim_users dbt model.

        Note:
            Retries up to 3 times with 1-minute delay on failure.
            Uses DuckDB to query Parquet files directly from MinIO.
        """
        return f"dbt run --select dim_users {dbt_part_command}"

    @task.bash(task_id="create_fact_plays_table", retries=3, retry_delay=timedelta(minutes=1))
    def create_fact_plays_table_task() -> str:
        """
        Create fact_plays fact table using dbt.

        Runs the dbt model to build the plays fact table, joining dimension
        tables to create a star schema. Includes play_sk, artist_sk, song_sk,
        user_sk, and play_count. Reads from staging Parquet files and dimension
        tables in MinIO.

        Returns:
            Bash command string to run the fact_plays dbt model.

        Note:
            Retries up to 3 times with 1-minute delay on failure.
            Uses DuckDB to query Parquet files directly from MinIO.
            Depends on dimension tables being created first.
        """
        return f"dbt run --select fact_plays {dbt_part_command}"

    @task.bash(task_id="test_data_quality", retries=3, retry_delay=timedelta(minutes=1))
    def test_data_quality_task() -> str:
        """
        Run dbt data quality tests on all models.

        Executes all dbt tests defined in the project, validating:
        - Uniqueness constraints (primary keys)
        - Referential integrity (foreign keys)
        - Not-null constraints
        - Accepted values for categorical fields
        - Custom business rule tests

        Returns:
            Bash command string to run all dbt tests.

        Raises:
            Exception: If any data quality tests fail after 3 retries.

        Note:
            Retries up to 3 times with 1-minute delay on failure.
            Tests are defined in dbt schema.yml files.
        """
        return f"dbt test {dbt_part_command}"

    @task.bash(task_id="create_dbt_docs", retries=3, retry_delay=timedelta(minutes=1))
    def create_dbt_docs_task() -> str:
        """
        Generate dbt documentation with data lineage and catalog.

        Creates comprehensive project documentation including:
        - Model descriptions and column definitions
        - Data lineage DAGs showing dependencies
        - Test results and coverage
        - Source and model relationships
        - Searchable data catalog

        Returns:
            Bash command string to generate dbt documentation.

        Note:
            Retries up to 3 times with 1-minute delay on failure.
            Documentation can be viewed by running 'dbt docs serve'.
            Outputs to target/ directory in dbt project.
        """
        return f"dbt docs generate {dbt_part_command}"

    chain(
        create_buckets_task(),
        extract_datasets_task(),
        transform_raw_files_to_parquet_task(),
        prepare_dbt_environment_task(),
        create_dim_artists_table_task(),
        create_dim_songs_table_task(),
        create_dim_users_table_task(),
        create_fact_plays_table_task(),
        test_data_quality_task(),
        create_dbt_docs_task(),
    )


million_song_dag()
