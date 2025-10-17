import logging
import os
import shutil
import sys
from datetime import timedelta

from airflow.decorators import dag, task
from airflow.models.baseoperator import chain

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

import config
from extract import get_filename_from_url, download_dataset, extract_archive, find_files_to_upload
from transform import process_songs_to_parquet, process_users_to_parquet_chunked
from utils.s3_utility import create_client, create_bucket, upload_file_to_bucket, count_files_in_bucket, \
    find_files_in_bucket

# --- Declarations ---
raw_bucket_name = config.RAW_BUCKET_NAME
staging_bucket_name = config.STAGING_BUCKET_NAME
datasets = config.DATASETS_TO_DOWNLOAD
temp_data_dir = config.TEMP_DATA_DIR
database_path = config.DATABASE_PATH
datasets_to_extract = config.H5_DATASETS_TO_PROCESS
dbt_part_command = config.DBT_PART_COMMAND

# --- Define the necessary environment variables here ---
DBT_MINIO_ENV = {
    # 1. Standard AWS Variables (CRITICAL for DuckDB persistence)
    'AWS_ENDPOINT_URL': 'http://localhost:9000',
    'AWS_ACCESS_KEY_ID': 'minio',
    'AWS_SECRET_ACCESS_KEY': 'trN3FZfytfpMe4YJ',
    'AWS_ALLOW_HTTP': 'true',
}

logger = logging.getLogger(__name__)


# --- DAG Definition ---
@dag(
    dag_id='million_song_dag',  # Unique DAG ID for Airflow UI
    schedule='@once',  # Runs once on Airflow startup when the DAG is unpaused
    catchup=False,  # Prevents backfilling of historical runs
    dagrun_timeout=None,
    tags=['million-song', 'lakehouse', 'elt', 'minio', 'duckdb', 'dbt', 'parquet'],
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
    - **Million Song Dataset Subset:** 10,000 songs in HDF5 format with metadata (artist, title, year, tempo, key, mode, etc.)
    - **Taste Profile Subset:** User listening history with play counts (user_id, song_id, play_count triplets)

    **Pipeline Flow:**
    1. **Create Buckets:** Initialize MinIO buckets (`raw` and `staging`) for data lake storage
    2. **Extract Datasets:** Download archives from URLs, extract files, upload to `raw` bucket
    3. **Transform to Parquet:** 
       - Process HDF5 files → extract song/artist attributes → convert to Parquet → upload to `staging` bucket
       - Process TXT files → parse user listening data → convert to Parquet → upload to `staging` bucket
    4. **Prepare dbt Environment:** Install dbt dependencies and configure DuckDB connection with MinIO
    5. **Create Dimension Tables:** Run dbt models to build `dim_artists`, `dim_songs`, `dim_users` from staging Parquet files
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
    - Data quality testing: 27+ dbt tests validate schema, relationships, and business rules
    - Auto-generated documentation: dbt docs provide searchable data catalog with lineage
    """
)
def million_song_dag():
    @task(task_id='create_buckets')
    def create_buckets_task():
        """Create buckets in the S3 object storage."""

        logger.info('Starting task for creating buckets...')

        client = create_client()

        for bucket_name in [raw_bucket_name, staging_bucket_name]:
            create_bucket(client, bucket_name)

        logger.info('Task for creating buckets completed!')

    @task(task_id='extract_datasets')
    def extract_datasets_task():
        """Extracts the "Million Song" dataset from the specified URLs and uploads to S3."""

        logger.info('Starting task for extracting datasets...')

        client = create_client()

        # Ensure the base temporary directory exists
        try:
            os.makedirs(temp_data_dir, exist_ok=True)
            logger.debug(f'Temporary directory ensured at {temp_data_dir}.')
        except PermissionError:
            logger.error(f'Permission denied: Unable to create directory {temp_data_dir}.')
            raise

        for dataset_name, dataset_url in datasets.items():
            logger.info(f'Downloading, extracting and uploading "{dataset_name}" dataset...')

            # Check if something already exists in the bucket
            # If yes, skip the download and extraction
            file_count = count_files_in_bucket(client, raw_bucket_name, dataset_name)
            if file_count > 0:
                logger.warning(
                    f'Bucket "{raw_bucket_name}" already contains {file_count} files for dataset "{dataset_name}". '
                    f'Skipping download and extraction...')
                continue

            # Get the filename from the URL
            filename = get_filename_from_url(dataset_url)

            # Define paths
            file_folder = str(os.path.join(temp_data_dir, dataset_name))
            file_path = str(os.path.join(file_folder, filename))

            # Ensure the directory exists
            os.makedirs(file_folder, exist_ok=True)

            # Download dataset
            download_dataset(dataset_url, filename, file_path)

            # Extract dataset
            extract_archive(filename, file_folder, file_path)

            # Delete archive file
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except OSError as e:
                    # This catches potential issues like permission errors even if the file exists
                    logger.warning(f'Error deleting archive {file_path}: {e}')

            # Find extracted files and upload to "s3" bucket
            files_to_upload = find_files_to_upload(file_folder)

            for file_path, object_path in files_to_upload.items():
                upload_file_to_bucket(client, raw_bucket_name, file_path, object_path)

        # Clean up temporary directory
        if os.path.exists(temp_data_dir):
            shutil.rmtree(temp_data_dir)

        logger.info('Task for extracting datasets completed!')

    @task(task_id='transform_raw_files_to_parquet')
    def transform_raw_files_to_parquet_task():
        """Transform files in the raw bucket to Parquet format and upload to staging bucket."""

        logger.info('Starting task for transforming files to Parquet...')

        client = create_client()

        # Ensure the base temporary directory exists
        try:
            os.makedirs(temp_data_dir, exist_ok=True)
            logger.debug(f'Temporary directory ensured at {temp_data_dir}.')
        except PermissionError:
            logger.error(f'Permission denied: Unable to create directory {temp_data_dir}.')
            raise

        # for dataset_name, dataset_url in datasets.items():
        dataset_name = 'song_dataset'
        logger.info(f'Downloading, extracting and uploading "{dataset_name}" dataset...')

        # Check if something already exists in the bucket
        # If yes, skip the download and extraction
        file_count = count_files_in_bucket(client, staging_bucket_name, dataset_name)
        if file_count > 0:
            logger.warning(
                f'Bucket "{staging_bucket_name}" already contains {file_count} files for dataset "{dataset_name}". '
                f'Skipping transforming...')
            return

        song_keys, user_keys = find_files_in_bucket(client, raw_bucket_name)

        # Process the song (.h5) files
        if song_keys:
            process_songs_to_parquet(
                client=client,
                raw_bucket=raw_bucket_name,
                song_keys=song_keys,
                staging_bucket=staging_bucket_name,
                datasets_to_extract=datasets_to_extract,
                decoding='utf-8'
            )
        else:
            logger.warning("No song files found to process.")

        # Process the user (.txt) files
        if user_keys:
            process_users_to_parquet_chunked(
                client=client,
                raw_bucket=raw_bucket_name,
                user_keys=user_keys,
                staging_bucket=staging_bucket_name
            )
        else:
            logger.warning("No user files found to process.")

        # Clean up temporary directory
        if os.path.exists(temp_data_dir):
            shutil.rmtree(temp_data_dir)

        logger.info('Task for transforming files to Parquet completed!')

    # @task(task_id='create_database')
    # def create_database_task():
    #     """Create the DuckDB database file if it doesn't exist."""
    #
    #     try:
    #         conn = duckdb.connect(database=database_path, read_only=False)
    #         logger.info(f'Connection to the DuckDB database established successfully!')
    #         conn.close()
    #     except IOError:
    #         logger.info(f'IOError: Unable to access or create the database file at {database_path}.')
    #     except Exception as e:
    #         logger.error(f'An error occurred while connecting to the database: {e}')
    #         raise

    @task.bash(task_id='prepare_dbt_environment')
    def prepare_dbt_environment_task() -> str:
        """Prepare the DBT environment by installing dependencies."""
        return f'dbt deps {dbt_part_command}'

    @task.bash(task_id='create_dim_artists_table', retries=3, retry_delay=timedelta(minutes=1))
    def create_dim_artists_table_task() -> str:
        """Load fact and dimension tables into the DuckDB database using DBT."""
        return f'dbt run --select dim_artists {dbt_part_command}'

    @task.bash(task_id='create_dim_songs_table', retries=3, retry_delay=timedelta(minutes=1))
    def create_dim_songs_table_task() -> str:
        """Load fact and dimension tables into the DuckDB database using DBT."""
        return f'dbt run --select dim_songs {dbt_part_command}'

    @task.bash(task_id='create_dim_users_table', retries=3, retry_delay=timedelta(minutes=1))
    def create_dim_users_table_task() -> str:
        """Load fact and dimension tables into the DuckDB database using DBT."""
        return f'dbt run --select dim_users {dbt_part_command}'

    @task.bash(task_id='create_fact_plays_table', retries=3, retry_delay=timedelta(minutes=1))
    def create_fact_plays_table_task() -> str:
        """Load fact and dimension tables into the DuckDB database using DBT."""
        return f'dbt run --select fact_plays {dbt_part_command}'

    @task.bash(task_id='test_data_quality', retries=3, retry_delay=timedelta(minutes=1))
    def test_data_quality_task() -> str:
        """Run data quality tests using DBT."""
        return f'dbt test {dbt_part_command}'

    @task.bash(task_id='create_dbt_docs', retries=3, retry_delay=timedelta(minutes=1))
    def create_dbt_docs_task() -> str:
        """Run data quality tests using DBT."""
        return f'dbt docs generate {dbt_part_command}'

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

    # @task(task_id='load_data_to_database')
    # def load_data_to_database_task():
    #     """Load data from S3 to DuckDB database."""
    #
    #     logger.info('Starting task for loading data into the database...')
    #
    #     client = create_client()
    #
    #     # Create a database connection
    #     # conn = create_connection_with_database(database_path)
    #
    #     # Check if the connection was established successfully
    #     if conn is None:
    #         logger.error('Failed to create a connection to the database. Exiting...')
    #         return
    #
    #     # Placeholder for actual load logic
    #     # This would typically involve calling functions from load.py
    #     # to process files from the raw bucket and load them into DuckDB.
    #
    #     logger.info('Task for loading data into the database completed!')

    # @task.bash(task_id='transform_task')
    # def transform_task(command: str) -> str:
    #     return f'{command}'
    #
    # @task(task_id='log_metrics')
    # def log_metrics(metrics_to_log: dict):
    #     context = get_current_context()
    #     dag_run_id = context['run_id']
    #
    #     # We'll use Airflow Connections for this in a real setup
    #     # For simplicity, we hardcode here.
    #     conn = psycopg2.connect(
    #         host=POSTGRES_HOST,
    #         dbname=GRAFANA_DB,
    #         user=GRAFANA_USER,
    #         password=GRAFANA_PASSWORD
    #     )
    #     cur = conn.cursor()
    #
    #     for task_id, metrics in metrics_to_log.items():
    #         for metric_name, metric_value in metrics.items():
    #             sql = """
    #                 INSERT INTO pipeline_metrics (dag_run_id, task_id, metric_name, metric_value)
    #                 VALUES (%s, %s, %s, %s);
    #             """
    #             cur.execute(sql, (dag_run_id, task_id, metric_name, str(metric_value)))
    #
    #     conn.commit()
    #     cur.close()
    #     conn.close()

    #
    # create_bucket_instance = create_buckets()
    #
    # extract_task_instance = extract_task(RAW_DATA_DIR, DATASETS_TO_DOWNLOAD)
    #
    # # Crucially, capture the output of load_task into a variable.
    # # This variable (`load_metrics_result`) is an XComArg, a placeholder for the future result.
    # load_metrics_result = load_task(
    #     DATABASE_PATH, RAW_DATA_DIR, H5_DATASETS_TO_PROCESS, LANDING_SCHEMA_NAME,
    #     DEFAULT_DECODING, USER_DATA_TABLE_NAME, USER_DATA_COLUMNS
    # )
    #
    # transform_task_instance = transform_task(DBT_COMMAND)
    #
    # # Pass the result from load_task directly into log_metrics.
    # # Airflow automatically handles passing the data via XComs.
    # # We put it in a dictionary as expected by the log_metrics function.
    # log_metrics_instance = log_metrics(
    #     metrics_to_log={'load_task': load_metrics_result}
    # )
    #
    # # 2. Define the execution order using the variables.
    # #    The bit-shift operators (>>) are a clean way to set dependencies.
    # create_bucket_instance >> extract_task_instance >> load_metrics_result
    #
    # # After load_task finishes, BOTH log_metrics and transform_task can run.
    # # We define this "fan-out" dependency like this:
    # load_metrics_result >> [log_metrics_instance, transform_task_instance]


million_song_dag()
