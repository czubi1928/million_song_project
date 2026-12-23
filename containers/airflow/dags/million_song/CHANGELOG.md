# Changelog

## Unreleased

### Added

- Integration tests against MinIO, DAG validation tests, and a full pipeline run on a sample dataset in CI
- `SONG_DATASET_URL` and `USER_DATASET_URL` to use other sources for the archives

### Fixed

- The DAG never started by itself because it had no start date
- A rerun after an interrupted extract or transform task left data missing
- Upload errors other than a missing object were ignored

### Changed

- Airflow 3.0.6 or newer is required

## 1.0.0 - 2025-10-21

- First version: Airflow DAG, MinIO storage, Parquet conversion, dbt star schema in DuckDB with data tests
