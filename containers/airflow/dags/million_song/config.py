import os
from pathlib import Path

from enums import DatasetType

# --- Directory Configuration ---
# Determine the base directory where the DAGs folder resides
DAG_FOLDER = Path(__file__).parent.resolve()
DAGS_FOLDER = DAG_FOLDER.parent
ROOT_FOLDER = DAGS_FOLDER.parent
UTILS_FOLDER = DAG_FOLDER / "utils"

# Define data directories relative to the DAGs folder
# Ensure these directories exist or are created by your tasks
DATA_DIR = ROOT_FOLDER / "data"
TEMP_DATA_DIR = DATA_DIR / "temp"

# --- Object Storage Configuration ---
MINIO_LOGIN: str | None = os.getenv("MINIO_LOGIN")
MINIO_PASSWORD: str | None = os.getenv("MINIO_PASSWORD")
MINIO_ENDPOINT: str | None = os.getenv("MINIO_ENDPOINT")

BUCKET_NAME_PREFIX: str = "million-song-bucket"
RAW_BUCKET_NAME: str = f"{BUCKET_NAME_PREFIX}-raw"
STAGING_BUCKET_NAME: str = f"{BUCKET_NAME_PREFIX}-staging"

# --- Database Configuration ---
DATABASE_FILENAME: str = "million_song.db"
DATABASE_PATH: Path = DATA_DIR / DATABASE_FILENAME
LANDING_SCHEMA_NAME: str = "staging"  # Schema for raw loaded data

# --- Dataset Configuration ---
# Datasets to download (name -> URL). The environment variables allow a small sample instead of the full archives
DATASETS_TO_DOWNLOAD: dict[str, str] = {
    DatasetType.SONG.value: os.getenv("SONG_DATASET_URL")
    or "http://labrosa.ee.columbia.edu/~dpwe/tmp/millionsongsubset.tar.gz",
    DatasetType.USER.value: os.getenv("USER_DATASET_URL")
    or "http://labrosa.ee.columbia.edu/~dpwe/tmp/train_triplets.txt.zip",
}

# Specific HDF5 datasets to process from the song archive
# These are the paths *within* the HDF5 files
H5_DATASETS_TO_PROCESS: list[str] = [
    "/analysis/songs",
    "/metadata/songs",
    "/musicbrainz/songs",
]

# User data configuration (for train_triplets.txt)
USER_DATA_TABLE_NAME: str = "metadata_users"
USER_DATA_COLUMNS: list[str] = ["user_id", "song_id", "play_count"]

# --- DBT Configuration ---
DBT_DIR: Path = ROOT_FOLDER / "dbt"
DBT_PROFILE: str = "million_song"
DBT_PART_COMMAND: str = f"--project-dir {DBT_DIR} --profiles-dir {DBT_DIR} --profile {DBT_PROFILE}"

# --- Other Constants ---
DEFAULT_DECODING: str = "utf-8"

# --- Processing Configuration ---
# Chunk size for processing large files (e.g., user data)
# 1M rows balances memory usage and processing efficiency
CHUNK_SIZE: int = 1_000_000
