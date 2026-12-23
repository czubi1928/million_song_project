# 🧪 Quick Testing Guide

## Quick Start

### 1. Run All Tests
```bash
pytest tests/ -v
```

### 2. Run Tests with Coverage
```bash
pytest tests/ --cov=containers/airflow/dags/million_song --cov-report=term-missing
```

### 3. Run Specific Test Files
```bash
# Test extraction functions
pytest tests/test_extract.py -v

# Test transformation functions
pytest tests/test_transform.py -v

# Test S3 utilities
pytest tests/test_s3_utility.py -v

# Test DAG validation
pytest tests/test_dag_validation.py -v
```

### 4. Code Quality Checks
```bash
# Run all quality checks at once
flake8 containers/airflow/dags/million_song
mypy containers/airflow/dags/million_song
black containers/airflow/dags/million_song --check
isort containers/airflow/dags/million_song --check-only
```

### 5. Test Complete Pipeline
```bash
# Start all services
docker-compose up -d

# Wait ~30 seconds for services to initialize
Start-Sleep -Seconds 30  # PowerShell
# or
sleep 30  # Bash

# Trigger DAG
docker exec million_song_airflow_webserver airflow dags trigger million_song_dag

# Monitor logs
docker-compose logs -f airflow-worker
```

## Feature Testing

### Test 1: Dataset Download
```python
# Tests: download_dataset function
pytest tests/test_extract.py::test_download_dataset -v
```

### Test 2: Archive Extraction
```python
# Tests: extract_archive for zip and tar.gz files
pytest tests/test_extract.py::test_extract_archive -v
```

### Test 3: S3 Upload
```python
# Tests: S3 file upload operations
pytest tests/test_s3_utility.py::test_upload_file -v
```

### Test 4: HDF5 Processing
```python
# Tests: Process HDF5 song files to Parquet
pytest tests/test_transform.py::test_process_songs_to_parquet -v
```

### Test 5: User Data Processing
```python
# Tests: Chunked processing of user data
pytest tests/test_transform.py::test_process_users_chunked -v
```

### Test 6: DAG Structure
```python
# Tests: Airflow DAG validation
pytest tests/test_dag_validation.py::test_dag_structure -v
```

## Integration Testing

### Test Full ETL Pipeline
```bash
# 1. Start MinIO and check accessibility
docker-compose up -d minio
curl http://localhost:9000/minio/health/live

# 2. Run integration tests (they need the MinIO address and the login from .env)
set -a; source .env; set +a
export MINIO_ENDPOINT=http://localhost:9000
cd containers/airflow/dags/million_song
pytest tests/test_integration.py -v -s

# 3. Verify data in MinIO
# Navigate to http://localhost:9001 (MinIO Console)
# Login with credentials from .env
# Check buckets: million-song-bucket-raw and million-song-bucket-staging
```

## Troubleshooting Tests

### Issue: Import Errors
```bash
# Solution: Add path to PYTHONPATH
$env:PYTHONPATH = "containers/airflow/dags/million_song"  # PowerShell
export PYTHONPATH="containers/airflow/dags/million_song"   # Bash
```

### Issue: S3 Connection Errors
```bash
# Solution: Ensure MinIO is running
docker-compose up -d minio
docker-compose ps  # Check status
```

### Issue: Missing Dependencies
```bash
# Solution: Install all test dependencies
pip install -r requirements-test.txt
pip install -r requirements-dev.txt
```

## Coverage Goals

✅ Target: 90%+ overall coverage
✅ Critical paths: 100% coverage
✅ Error handling: Fully tested
✅ Integration points: Validated

## Quick Health Check

Run this to verify everything is working:

```bash
# Run minimal smoke tests
pytest tests/ -v -k "test_config or test_s3_client" --maxfail=1
```

If this passes, your environment is configured correctly!
