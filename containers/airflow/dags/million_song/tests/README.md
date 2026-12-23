# Tests

| File | What it checks | Needs |
|---|---|---|
| `test_enums.py`, `test_exceptions.py`, `test_logging_utils.py`, `test_yaml_config.py` | Helper classes | - |
| `test_dag_validation.py` | The DAG loads, its tasks and their order, the schedule, and every dbt command | Airflow |
| `test_integration.py` | The extract and transform tasks of the DAG, including reruns after a failure | Airflow, MinIO |

There are no separate unit tests for `extract.py`, `transform.py` and `utils/s3_utility.py`. The integration tests cover
them.

`sample_data.py` builds small archives with the same layout as the original downloads. The integration tests and the
full pipeline run in CI use them.

## Running the tests

Run these commands in `containers/airflow/dags/million_song`:

```bash
pip install -r requirements.txt -r requirements-test.txt

# Everything that needs no services
pytest tests/ --ignore=tests/test_integration.py

# Integration tests, with MinIO from docker-compose.yaml
docker compose -f ../../../../docker-compose.yaml up -d --build minio
set -a; source ../../../../.env; set +a
export MINIO_ENDPOINT=http://localhost:9000
pytest tests/test_integration.py
```

## Coverage

With all tests, 43% of the package is covered (December 2026). The files used by the DAG are between 71% and 100%,
apart from `type_hints.py`, which only contains type declarations. The total is low because the helper modules that the
DAG does not use are mostly untested. To measure it again:

```bash
pytest tests/
coverage report --omit='tests/*'
```
