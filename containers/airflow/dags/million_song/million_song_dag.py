import logging
import os
import sys

import psycopg2
from airflow.decorators import dag, task
from airflow.models.baseoperator import chain
from airflow.models.param import Param
from airflow.operators.python import get_current_context

logger = logging.getLogger(__name__)

# --- Directory Configuration ---
# Determine the base directory where the DAGs folder resides
DAG_FOLDER = os.path.abspath(os.path.dirname(__file__))
DAGS_FOLDER = os.path.abspath(os.path.join(DAG_FOLDER, '..'))
ROOT_FOLDER = os.path.abspath(os.path.join(DAGS_FOLDER, '..'))
UTILS_FOLDER = os.path.join(DAG_FOLDER, 'utils')

# Define data directories relative to the DAGs folder
# Ensure these directories exist or are created by your tasks
DATA_DIR = os.path.join(ROOT_FOLDER, 'data')
RAW_DATA_DIR = os.path.join(DATA_DIR, 'raw')

# --- Database Configuration ---
DATABASE_FILENAME = 'million_song.db'
DATABASE_PATH = os.path.join(DATA_DIR, DATABASE_FILENAME)
LANDING_SCHEMA_NAME = 'staging'  # Schema for raw loaded data

# --- Object Storage Configuration ---
MINIO_BUCKET_NAME = 'million-song-bucket'

# --- Dataset Configuration ---
# Datasets to download (name -> URL)
DATASETS_TO_DOWNLOAD = {
    'song_dataset': 'http://labrosa.ee.columbia.edu/~dpwe/tmp/millionsongsubset.tar.gz',
    'user_dataset': 'http://labrosa.ee.columbia.edu/~dpwe/tmp/train_triplets.txt.zip',
}

# Specific HDF5 datasets to process from the song archive
# These are the paths *within* the HDF5 files
H5_DATASETS_TO_PROCESS = [
    '/analysis/songs',
    '/metadata/songs',
    '/musicbrainz/songs',
]

# User data configuration (for train_triplets.txt)
USER_DATA_TABLE_NAME = 'metadata_users'
USER_DATA_COLUMNS = ['user_id', 'song_id', 'play_count']

# --- DBT Configuration ---
DBT_DIR = os.path.join(ROOT_FOLDER, 'dbt')
DBT_PROFILE = 'million_song'
DBT_PART_COMMAND = f'--project-dir {DBT_DIR} --profiles-dir {DBT_DIR} --profile {DBT_PROFILE}'
DBT_COMMAND = f'dbt deps {DBT_PART_COMMAND} && dbt run {DBT_PART_COMMAND} && dbt test {DBT_PART_COMMAND}'

# --- Other Constants ---
DEFAULT_DECODING = 'utf-8'
POSTGRES_HOST = os.getenv('POSTGRES_HOST')
GRAFANA_USER = os.getenv('GRAFANA_USER')
GRAFANA_PASSWORD = os.getenv('GRAFANA_PASSWORD')
GRAFANA_DB = os.getenv('GRAFANA_DB')

# # Import specific task logic functions from the tasks package
if DAG_FOLDER not in sys.path:
    sys.path.insert(0, DAG_FOLDER)

from utils.extract import extract
from utils.load import load
from utils.minio_utility import MinioUtility


# --- DAG Definition ---
@dag(
    dag_id='million_song_dag',  # Unique DAG ID for Airflow UI
    schedule='@once',  # Defines how often the DAG runs (e.g., '@daily', None, cron string)
    catchup=False,  # Set to True if you want Airflow to run for past missed schedules
    dagrun_timeout=None,
    tags=['million-song', 'elt', 'data-processing', 'modular', 'minio', 'duckdb'],
    doc_md="""
    ### Million Song Dataset ELT Pipeline (Modular Structure)

    This DAG orchestrates the download, extraction, loading, and transformation
    of the Million Song Dataset using a modular structure with separate files
    for configuration and task logic.

    **Project Structure:**
    - `utils/`: A Python package containing modules for specific ELT steps:
        - `extract.py`: Handles downloading and unarchiving data.
        - `load.py`: Processes HDF5 files, loads data into DuckDB.
        - `transform.py`: Placeholder for post-load transformations.
    - `million_song_dag.py`: Defines the DAG structure, task dependencies, and orchestrates calls to the task logic functions.

    **Pipeline Flow:**
    1.  **Extract:** Downloads raw archives (`.tar.gz`, `.zip`) to the `data/raw` directory.
    2.  **Load:** Processes the downloaded archives, transforms HDF5 datasets into DuckDB tables within the `landing` schema, and loads user triplet data.
    3.  **Transform:** A placeholder task for further data manipulation after loading.
    """
)
def million_song_dag():
    @task(task_id='create_minio_bucket')
    def create_minio_bucket():
        client = MinioUtility('s3', MINIO_BUCKET_NAME)
        client.create_minio_bucket()

    @task(task_id='extract_task')
    def extract_task(raw_data_dir: str, datasets: dict):
        client = MinioUtility('s3', MINIO_BUCKET_NAME)
        extract(client, raw_data_dir, datasets)

    @task(task_id='load_task')
    def load_task(database_path: str, raw_data_dir: str, datasets: list, schema_name: str, decoding: str,
                  user_data_table_name: str, user_data_columns_name: list):
        client = MinioUtility('s3', MINIO_BUCKET_NAME)
        metrics = load(client, database_path, raw_data_dir, datasets, schema_name, decoding, user_data_table_name,
                       user_data_columns_name)

        return metrics

    @task.bash(task_id='transform_task')
    def transform_task(command: str) -> str:
        return f'{command}'

    @task(task_id='log_metrics')
    def log_metrics(metrics_to_log: dict):
        context = get_current_context()
        dag_run_id = context['run_id']

        # We'll use Airflow Connections for this in a real setup
        # For simplicity, we hardcode here.
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            dbname=GRAFANA_DB,
            user=GRAFANA_USER,
            password=GRAFANA_PASSWORD
        )
        cur = conn.cursor()

        for task_id, metrics in metrics_to_log.items():
            for metric_name, metric_value in metrics.items():
                sql = """
                    INSERT INTO pipeline_metrics (dag_run_id, task_id, metric_name, metric_value)
                    VALUES (%s, %s, %s, %s);
                """
                cur.execute(sql, (dag_run_id, task_id, metric_name, str(metric_value)))

        conn.commit()
        cur.close()
        conn.close()

    # chain(
    #     create_minio_bucket(),
    #     extract_task(RAW_DATA_DIR, DATASETS_TO_DOWNLOAD),
    #     # PROBLEM HERE
    #     load_task(DATABASE_PATH, RAW_DATA_DIR, H5_DATASETS_TO_PROCESS, LANDING_SCHEMA_NAME, DEFAULT_DECODING,
    #               USER_DATA_TABLE_NAME, USER_DATA_COLUMNS),
    #     transform_task(DBT_COMMAND),
    # )

    create_bucket_instance = create_minio_bucket()

    extract_task_instance = extract_task(RAW_DATA_DIR, DATASETS_TO_DOWNLOAD)

    # Crucially, capture the output of load_task into a variable.
    # This variable (`load_metrics_result`) is an XComArg, a placeholder for the future result.
    load_metrics_result = load_task(
        DATABASE_PATH, RAW_DATA_DIR, H5_DATASETS_TO_PROCESS, LANDING_SCHEMA_NAME,
        DEFAULT_DECODING, USER_DATA_TABLE_NAME, USER_DATA_COLUMNS
    )

    transform_task_instance = transform_task(DBT_COMMAND)

    # Pass the result from load_task directly into log_metrics.
    # Airflow automatically handles passing the data via XComs.
    # We put it in a dictionary as expected by the log_metrics function.
    log_metrics_instance = log_metrics(
        metrics_to_log={'load_task': load_metrics_result}
    )

    # 2. Define the execution order using the variables.
    #    The bit-shift operators (>>) are a clean way to set dependencies.
    create_bucket_instance >> extract_task_instance >> load_metrics_result

    # After load_task finishes, BOTH log_metrics and transform_task can run.
    # We define this "fan-out" dependency like this:
    load_metrics_result >> [log_metrics_instance, transform_task_instance]


million_song_dag()
