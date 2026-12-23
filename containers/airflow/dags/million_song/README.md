# million_song - Airflow DAG

Python code of the Million Song pipeline. The [main README](../../../../README.md) describes the whole project, its
architecture and how to start it with Docker Compose.

## Pipeline

`million_song_dag.py` defines one linear DAG that runs once and starts by itself:

1. `create_buckets` - creates the raw and staging buckets in MinIO
2. `extract_datasets` - downloads the two archives, unpacks them and uploads the files to the raw bucket
3. `transform_raw_files_to_parquet` - converts the HDF5 and text files to Parquet in the staging bucket
4. `prepare_dbt_environment` - runs `dbt deps`
5. `create_dim_artists_table`, `create_dim_songs_table`, `create_dim_users_table`, `create_fact_plays_table` - build the
   star schema in DuckDB with dbt
6. `test_data_quality` - runs the dbt tests
7. `create_dbt_docs` - generates the dbt documentation

The tasks can be run again. Files that already exist in the buckets are skipped, and an upload that was interrupted is
completed by the next run.

## Files

Used by the DAG:

| File | Purpose |
|---|---|
| `million_song_dag.py` | DAG definition |
| `config.py` | Paths, bucket names, dataset URLs and the MinIO connection from environment variables |
| `extract.py` | Download and unpacking |
| `transform.py` | HDF5 and text to Parquet |
| `utils/s3_utility.py` | MinIO operations |
| `enums.py`, `exceptions.py`, `type_hints.py` | Shared types and exceptions |

Separate helper modules that the DAG does not use. Only `logging_utils.py` and `yaml_config.py` have tests:

| File | Purpose |
|---|---|
| `api.py` | FastAPI endpoints that query the DuckDB file |
| `async_s3.py` | Concurrent uploads and downloads with `aioboto3` |
| `config_validator.py` | Validated configuration objects |
| `data_validation.py` | Great Expectations checks |
| `logging_utils.py` | Structured logging with correlation IDs |
| `monitoring.py`, `profiling.py` | Metrics and profiling helpers |
| `yaml_config.py`, `config.yaml` | Configuration from a YAML file |

## Configuration

| Variable | Purpose |
|---|---|
| `MINIO_ENDPOINT`, `MINIO_LOGIN`, `MINIO_PASSWORD` | MinIO connection (required) |
| `SONG_DATASET_URL`, `USER_DATASET_URL` | Other sources for the two archives (optional) |

## Development

Requires Python 3.10 or newer. Airflow does not run on Windows, so use Linux, macOS or WSL there.

```bash
pip install -r requirements-dev.txt
make format   # black and isort
make check    # formatting, Flake8, mypy and the tests that need no services
```

See [tests/README.md](tests/README.md) for the tests.
