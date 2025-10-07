import os

# --- Directory Configuration ---
# Determine the base directory where the DAGs folder resides
DAG_FOLDER = os.path.abspath(os.path.dirname(__file__))
DAGS_FOLDER = os.path.abspath(os.path.join(DAG_FOLDER, '..'))
ROOT_FOLDER = os.path.abspath(os.path.join(DAGS_FOLDER, '..'))
UTILS_FOLDER = os.path.join(DAG_FOLDER, 'utils')

# Define data directories relative to the DAGs folder
# Ensure these directories exist or are created by your tasks
DATA_DIR = os.path.join(ROOT_FOLDER, 'data')
TEMP_DATA_DIR = os.path.join(DATA_DIR, 'temp')

# --- Object Storage Configuration ---
MINIO_LOGIN = os.getenv('MINIO_LOGIN')
MINIO_PASSWORD = os.getenv('MINIO_PASSWORD')
MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT')

BUCKET_NAME_PREFIX = 'million-song-bucket'
RAW_BUCKET_NAME = f'{BUCKET_NAME_PREFIX}-raw'
STAGING_BUCKET_NAME = f'{BUCKET_NAME_PREFIX}-staging'

# --- Database Configuration ---
DATABASE_FILENAME = 'million_song.db'
DATABASE_PATH = os.path.join(DATA_DIR, DATABASE_FILENAME)
LANDING_SCHEMA_NAME = 'staging'  # Schema for raw loaded data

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
DBT_DEPS_COMMAND = f'dbt deps {DBT_PART_COMMAND}'
DBT_RUN_COMMAND = f'dbt run {DBT_PART_COMMAND}'
DBT_TEST_COMMAND = f'dbt test {DBT_PART_COMMAND}'

# --- Other Constants ---
DEFAULT_DECODING = 'utf-8'