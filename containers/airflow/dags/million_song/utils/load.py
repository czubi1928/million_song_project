import logging
import os
import uuid

import duckdb
import h5py
import numpy as np
import pandas as pd
from duckdb import DuckDBPyConnection

logger = logging.getLogger(__name__)


def _create_connection_with_database(database: str) -> DuckDBPyConnection | None:
    """
    Create a connection to the database.

    :param database: Path to the DuckDB database file. If None, an in-memory database will be created.

    :return: DuckDBPyConnection object if successful, None otherwise.
    """
    try:
        logger.info('Starting connection to the DuckDB database...')

        if database is None:
            # Default to an in-memory database if no path is provided
            database = ":memory:"
            logger.info("Using an in-memory DuckDB database...")
        else:
            logger.info(f'Using DuckDB database file: {database}')

        conn = duckdb.connect(database=database, read_only=False)

        logger.info(f'Connection to the DuckDB database established successfully!')

        return conn
    except Exception as e:
        logger.error(f'An error occurred while connecting to the database: {e}')

        return None


def _execute_sql(conn: DuckDBPyConnection, sql: str) -> None:
    """
    Execute SQL query on the database.

    :param conn: The connection to the database.
    :param sql: The SQL query to execute.

    :return: None.
    """
    try:
        logger.info(f'Executing SQL query: {sql}')

        conn.execute(sql)

        logger.info('SQL query executed successfully!')
    except Exception as e:
        logger.error(f'An error occurred while executing SQL query: {e}')


def _create_database_structure(conn: DuckDBPyConnection, schema_name: str) -> bool:
    """
    Creates the database structure for the "Million Song" dataset.

    :param conn: DuckDBPyConnection object representing the connection to the database.
    :param schema_name: The name of the schema to be created in the database.

    :return: None.
    """
    logger.info(f'Creating database structure with schema "{schema_name}"...')

    # Check if the schema already exists
    check_schema_query = '''
        SELECT schema_name 
        FROM information_schema.schemata 
        WHERE schema_name = ?;
    '''

    schema_exists_result = conn.execute(check_schema_query, [schema_name]).fetchone()

    if schema_exists_result:
        logger.info('Schema already exists. Skipping creation and data loading...')
        return False

    # Create the schema if it does not exist
    schema_structure = f'''
        CREATE SCHEMA {schema_name};

        CREATE TABLE {schema_name}.analysis_songs
        (
            id           VARCHAR,
            track_id     VARCHAR,
            duration     DOUBLE,
            tempo        DOUBLE,
            mode         INTEGER,
            key          INTEGER,
            loudness     DOUBLE,
            danceability DOUBLE
        );
        
        CREATE TABLE {schema_name}.metadata_songs
        (
            id        VARCHAR,
            song_id   VARCHAR,
            title     VARCHAR,
            release   VARCHAR,
            artist_id VARCHAR,
            name      VARCHAR,
            location  VARCHAR,
            longitude DOUBLE,
            latitude  DOUBLE
        );
        
        CREATE TABLE {schema_name}.musicbrainz_songs
        (
            id   VARCHAR,
            year INTEGER
        );
        
        CREATE TABLE {schema_name}.metadata_users
        (
            user_id    VARCHAR,
            song_id    VARCHAR,
            play_count INTEGER
        );
    '''
    _execute_sql(conn, schema_structure)

    logger.info(f'Schema created successfully!')

    return True


def _find_files_to_load(path: str) -> tuple[list, list] | None:
    """
    Searches for all .h5 files in the given directory and its subdirectories.

    :param path: Path to the directory where the search for .h5 and .txt files will be performed.

    :return: List of paths and count to all found .h5 files and .txt.
    """
    if not os.path.exists(path):
        logger.error(f'The specified path does not exist!')

        return None

    # song datasets
    song_files = []
    song_count = 0

    # user datasets
    user_files = []
    user_count = 0

    for root, dirs, files in os.walk(path):
        for file in files:
            if file.endswith(".h5"):
                song_count += 1
                file_path = os.path.join(root, file)
                song_files.append(file_path)
            if file.endswith(".txt"):
                user_count += 1
                file_path = os.path.join(root, file)
                user_files.append(file_path)

    if song_count == 0:
        logger.warning(f'No .h5 files found in the song dataset!')

    if user_count == 0:
        logger.warning(f'No .txt files found in the user dataset!')

    logger.info(f'Found {song_count} .h5 files in the song dataset and {user_count} .h5 files in the user dataset')

    return song_files, user_files


def _transform_song_data(obj: h5py.Dataset, file_id: uuid.UUID, decoding: str) -> (pd.DataFrame, str):
    """
    Transforms the given item into a pandas DataFrame.

    :param obj: The data item to be transformed.
    :param file_id: Unique identifier for the file.
    :param decoding: decoding format for string data.

    :return: Tuple containing the table name and the DataFrame.
    """
    # logger.info(f'Starting transformation of dataset...')

    try:
        # Transform the dataset into a pandas DataFrame
        df = pd.DataFrame(np.array(obj))  # convert the dataset to a

        # Basic changes for every DataFrame
        df.insert(0, "id", str(file_id))  # Insert a unique identifier for the file as the first column
        df.columns = [str(x).lower() for x in df.columns]  # Lowercase for PostgreSQL compatibility

        obj_name = obj.name

        # df changes for specific datasets
        if obj_name == "/analysis/songs":
            df = df[
                [
                    "id",
                    "track_id",
                    "duration",
                    "tempo",
                    "mode",
                    "key",
                    "loudness",
                    "danceability",
                ]
            ]
            df["track_id"] = df["track_id"].apply(lambda x: x.decode(decoding))
        elif obj_name == "/metadata/songs":
            df = df[
                [
                    "id",
                    "song_id",
                    "title",
                    "release",
                    "artist_id",
                    "name",
                    "location",
                    "longitude",
                    "latitude",
                ]
            ]
            df["song_id"] = df["song_id"].apply(lambda x: x.decode(decoding))
            df["title"] = df["title"].apply(lambda x: x.decode(decoding))
            df["release"] = df["release"].apply(lambda x: x.decode(decoding))
            df["artist_id"] = df["artist_id"].apply(lambda x: x.decode(decoding))
            df["name"] = df["name"].apply(
                lambda x: x.decode(decoding)
            )
            df["location"] = df["location"].apply(
                lambda x: x.decode(decoding)
            )
        elif obj_name == "/musicbrainz/songs":
            df = df[["id", "year"]]

        # Create a table name from the dataset name
        table_name = obj_name.lstrip("/").replace("/", "_")  # Delete leading "/" and replace "/" with "_"

        # logger.info(f'Dataset transformed into DataFrame with shape {df.shape} and table name "{table_name}"!')

        return df, table_name
    except Exception as e:
        logger.error(f"Error processing dataset {obj.name}: {e}")

        return None


def _transform_and_load_song_data(conn: DuckDBPyConnection, files: list, datasets: list, schema_name: str,
                                  decoding: str) -> None:
    """
    Processes the given .h5 file, extracts datasets, transforms them into DataFrames,
    and loads them into the PostgreSQL database.

    :param conn: DuckDBPyConnection object representing the connection to the database.
    :param files: List of paths to the .h5 files to be processed.
    :param datasets: List of interesting datasets to be processed.
    :param schema_name: The name of the schema in the database where the data will be loaded.
    :param decoding: The decoding format for string data.

    :return: None
    """
    logger.info('Starting processing of song dataset files...')

    for file in files:
        # logger.info(f'Starting processing dataset file {file}...')

        f_id = uuid.uuid4()  # Generate a unique id for each file

        try:
            with h5py.File(file, "r") as obj:
                stack = [obj]  # Create a stack with the root object

                while stack:
                    current_obj = stack.pop()  # Pop the last object from the stack

                    if isinstance(current_obj, h5py.Dataset):
                        dataset_name = current_obj.name

                        if dataset_name in datasets or not datasets:
                            # Create DataFrame and target table from the dataset
                            df, table_name = _transform_song_data(current_obj, f_id, decoding)

                            # Load DataFrame into database if it is not empty
                            if not df.empty or not table_name:
                                conn.execute(f'INSERT INTO {schema_name}.{table_name} SELECT * FROM df;')

                                # logger.info(f'Successfully loaded data to warehouse!')
                            else:
                                logger.warning(
                                    f'The DataFrame in {file} is empty or the table name is not provided. Skipping loading')
                    else:
                        for _, lower_obj in current_obj.items():
                            stack.append(lower_obj)  # Add the current object to the stack
        except FileNotFoundError:
            logger.error(f'File not found!')
        except Exception as e:
            logger.error(f'An error occurred while processing the dataset file: {e}')

    logger.info('All dataset files have been processed!')


def _transform_and_load_user_data(conn: DuckDBPyConnection, file: list, schema_name: str, table_name: str,
                                  columns_names: list) -> None:
    """
    Imports user data from a specified file into a PostgreSQL table.

    :param conn: DuckDBPyConnection object representing the connection to the database.
    :param file: Path to the file containing user data.
    :param schema_name: The name of the schema in the database where the data will be loaded.
    :param table_name: Name of the table where the data will be imported.
    :param columns_names: List of column names for the DataFrame.

    :return: None.
    """
    logger.info(f'Starting processing of user dataset files...')

    try:
        df = pd.read_csv(file[0], sep="\t", header=None, names=columns_names)

        conn.execute(f'INSERT INTO {schema_name}.{table_name} SELECT * FROM df;')

        logger.info(f'Successfully loaded user data to warehouse!')
    except FileNotFoundError:
        logger.error(f"File {file} not found!")
    except Exception as e:
        logger.error(f'An error occurred while processing the {file} file: {e}')


def load(client, database_path: str, raw_data_dir: str, datasets: list, schema_name: str, decoding: str,
         user_data_table_name: str, user_data_columns_name: list) -> dict[str, int]:
    """
    Load the "Million Song" dataset into the data warehouse.

    :param client:
    :param database_path: The path to the DuckDB database file where the dataset will be loaded.
    :param raw_data_dir: The directory where the raw data files are located.
    :param datasets: A list of dataset names to be processed. If empty, all datasets will be processed.
    :param schema_name: The name of the schema in the database where the data will be loaded.
    :param decoding: The decoding format for string data.
    :param user_data_table_name: The name of the table where user data will be loaded.
    :param user_data_columns_name: A list of column names for the user data DataFrame.

    :return: None.
    """
    logger.info('Starting loading "Million Song" dataset into data warehouse...')

    # Create database connection
    conn = _create_connection_with_database(database_path)

    # Check if connection was established successfully
    if conn is None:
        logger.error('Failed to create a connection to the database. Exiting...')
        return

    # Create database structure
    created = _create_database_structure(conn, schema_name)

    song_files, user_files = [], []

    if created:
        # Find all .h5 and .txt files in the raw data directory
        song_files, user_files = _find_files_to_load(raw_data_dir)

        # Transform and load song data
        _transform_and_load_song_data(conn, song_files, datasets, schema_name, decoding)

        # Transform and load user data
        _transform_and_load_user_data(conn, user_files, schema_name, user_data_table_name, user_data_columns_name)

    # Debug purposes
    # song_files, user_files = _find_files_to_load(raw_data_dir)
    # _transform_and_load_user_data(conn, user_files, schema_name, user_data_table_name, user_data_columns_name)

    logger.info('Loading "Million Song" dataset into data warehouse completed successfully!')

    num_songs_loaded = len(song_files)
    num_users_loaded = len(user_files)

    # Return a dictionary of metrics
    return {
        "songs_loaded": num_songs_loaded,
        "users_loaded": num_users_loaded
    }
