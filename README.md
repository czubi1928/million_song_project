# 🎵 Million Song Data Engineering Pipeline

![dashboard_preview](/assets/images/dashboard_preview.jpg)

A data engineering project that builds an end-to-end analytics pipeline for music streaming data. This
project demonstrates modern data engineering practices by orchestrating ELT workflows with Apache Airflow, transforming
data with dbt, storing artifacts in MinIO (S3-compatible storage), and visualizing insights through Apache Superset.
Transformed data from the bucket is loaded into DuckDB, where dimensional and fact tables are created for analytical
queries. Built as a comprehensive portfolio piece showcasing real-world data platform architecture.

---

## 📋 Table of Contents

![dbt_docs_preview](/assets/images/dbt_docs_preview.png)

- [Project Overview](#-project-overview)
- [Technology Stack](#-technology-stack)
- [Key Learnings](#-key-learnings)
- [Architecture](#-architecture)
- [Data Warehouse Design](#-data-warehouse-design)
- [Setup Instructions](#-setup-instructions)
- [Testing and CI](#-testing-and-ci)
- [Troubleshooting](#-troubleshooting)
- [Analytical Use Cases](#-analytical-use-cases)
- [Challenges & Solutions](#-challenges--solutions)
- [Key Learnings for Future Projects](#-key-learnings-for-future-projects)
- [Future Enhancements](#-future-enhancements)

---

## 🎯 Project Overview

This project builds a scalable data warehouse that processes and analyzes
the [Million Song Dataset](http://millionsongdataset.com/), transforming raw HDF5 files and user listening history into
a star schema optimized for analytical queries. The pipeline handles data extraction, transformation, quality testing,
and visualization, demonstrating enterprise-level data engineering patterns.

**Business Goal:** Enable analysts to efficiently query music streaming data for insights on artist popularity, user
behavior, song trends, and listening patterns across millions of records.

**Data Sources:**

- [Million Song Dataset subset](http://labrosa.ee.columbia.edu/~dpwe/tmp/millionsongsubset.tar.gz) - 10,000 song
  metadata files in HDF5 format
- [Taste Profile subset](http://labrosa.ee.columbia.edu/~dpwe/tmp/train_triplets.txt.zip) - User listening history with
  play counts

---

## 🛠 Technology Stack

### Orchestration & Workflow Management

- **Apache Airflow** - Workflow orchestration with CeleryExecutor for distributed task execution
- **Redis** - Message broker for Celery task queue
- **Docker & Docker Compose** - Containerized microservices architecture

### Data Storage & Processing

- **DuckDB** - Analytical data warehouse for staging and analytical schemas (columnar storage optimized for OLAP
  queries)
- **PostgreSQL 15.14** - Metadata database for Apache Airflow orchestration
- **MinIO** - S3-compatible object storage for Parquet files and data lake functionality
- **dbt (Data Build Tool)** - SQL-based transformations with version control and testing

### Data Visualization & Documentation

- **Apache Superset** - Business intelligence and data visualization platform
- **dbt Docs** - Auto-generated data catalog with interactive lineage graphs, table/column descriptions, and test
  documentation. Provides searchable documentation of all models, sources, and transformations with full DAG
  visualization.

### Data Engineering

- **Python** - ETL scripting with libraries:
    - `h5py` - HDF5 file parsing
    - `pandas` - Data manipulation
    - `psycopg2` - PostgreSQL database adapter
    - `boto3` - S3/MinIO interactions

### Development & Operations

- **Git** - Version control
- **Docker volumes** - Persistent data storage
- **Environment variables** - Configuration management

---

## 💡 Key Learnings

### Data Engineering Fundamentals

Through this project, I gained hands-on experience with production data engineering concepts and developed expertise in
several critical areas.

**Data Modeling & Warehousing:** I designed a dimensional model following Kimball's star schema methodology, creating
fact and dimension tables optimized for analytical queries. This involved understanding grain statements (one row per
user-song combination), implementing surrogate key management using dbt's `generate_surrogate_key` function, and
handling data quality issues like duplicate artist names and missing location data. Working with DuckDB taught me the
power of columnar storage for analytical workloads and how to leverage its vectorized execution engine for fast OLAP
queries.

The project reinforced the practical application of dimensional modeling principles. I learned to properly identify fact
vs dimension entities, design appropriate table grains, manage slowly changing dimensions (Type 1 implementation for
artist attributes), and implement referential integrity through dbt tests. Understanding the trade-offs between
normalization and denormalization helped me make informed design decisions - choosing a fully denormalized star schema
for query performance over a more normalized approach. This hands-on experience solidified my understanding that
effective data modeling requires both technical SQL expertise and strong business context understanding to define
meaningful dimensions and metrics.

**ETL/ELT Pipeline Development:** I built a modern ELT (Extract-Load-Transform) pipeline where raw data is first loaded
to MinIO as Parquet files, then transformed using dbt. Learning to parse HDF5 scientific data format with Python's h5py
library expanded my capability beyond typical CSV/JSON data sources. I implemented data validation, type conversion
(e.g., converting numeric mode values to "Major"/"Minor" text), and null handling using SQL CASE statements and dbt's
accepted_values tests. The pipeline processes 10,000+ HDF5 files and millions of user listening records efficiently
through chunked processing.

**Workflow Orchestration:** Configuring Apache Airflow with CeleryExecutor taught me distributed task execution,
dependency management, and retry logic. I learned to define DAGs programmatically using the TaskFlow API with `@dag`
and `@task` decorators, manage task dependencies with the `chain()` function, and monitor pipeline execution through
Airflow's UI. Understanding the separation between scheduler, worker, dag-processor, api-server, and triggerer
components deepened my knowledge of scalable architecture. The docker-compose configuration uses extension fields
(`x-airflow-common`) to efficiently share configuration across multiple Airflow services.

**Modern Data Stack:** Integrating dbt transformed my approach to data transformation by introducing software
engineering practices like version control for SQL, automated testing with relationships and accepted_values tests, and
automatic documentation generation. Working with MinIO gave me experience with S3-compatible object storage and Parquet
file format for efficient columnar data storage. Combining DuckDB with dbt allowed me to leverage in-process analytical
queries directly on Parquet files stored in MinIO using `read_parquet('s3://...')` syntax, demonstrating the modern
lakehouse architecture pattern where compute and storage are separated.

**Containerization & DevOps:** Writing Docker Compose configurations with multiple interdependent services taught me
service orchestration, networking, volume management, and health checks. I learned to manage environment variables
securely through `.env` files and configure cross-container communication using Docker networks. The project includes
containerized services - postgres, redis, minio, dbt docs server, superset, airflow-init, airflow-apiserver,
airflow-scheduler, airflow-dag-processor, airflow-worker, and airflow-triggerer - working together seamlessly.

**Data Quality & Testing:** Implementing dbt tests for data quality checks showed me how to build reliable pipelines. I
wrote tests that verify uniqueness and non-null constraints on surrogate keys, referential integrity between fact and
dimension tables, and business rule validations (e.g., mode must be "Major" or "Minor", key must be one of the 12
musical notes). The schema.yml file defines 24 data quality tests. The DAG runs them after it has built the tables.

### Technical Skills Developed

- **SQL Expertise:** Joins, CTEs, CASE statements for data transformation, aggregations with
  MIN/MAX/NULLIF for handling data quality issues
- **Python Programming:** Object-oriented design, file I/O with h5py for HDF5 parsing, S3/MinIO client operations with
  boto3, error handling, and structured logging
- **Data Transformation:** Column type casting, NULLIF for empty string handling, CASE statements for code-to-text
  conversion, and data deduplication strategies using GROUP BY with aggregations
- **System Design:** Architecture with eleven services, service dependencies managed through
  docker-compose health checks and `depends_on` clauses
- **OLAP Databases:** Understanding columnar storage, vectorized execution, and direct Parquet file querying with
  DuckDB's `read_parquet()` function
- **Problem Solving:** Handling data inconsistencies (multiple artist names per ID), data type conversion challenges (
  HDF5 to Parquet), and schema design decisions

---

## 🏗 Architecture

The project implements a modern lakehouse architecture with separate layers for ingestion, storage, transformation, and
presentation.

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│  Raw Data       │         │   Apache Airflow │         │      MinIO      │
│  (HDF5 Files)   │────────▶│   ETL Pipeline   │────────▶│  Parquet Files  │
│  (TXT Files)    │         │  (CeleryExecutor)│         │  (Data Lake)    │
└─────────────────┘         └──────────────────┘         └─────────────────┘
                                     │                             │
                                     │                             ▼
                                     │                    ┌─────────────────┐
                                     │                    │      dbt        │
                                     │                    │  Transformations│
                                     │                    │   & Testing     │
                                     │                    └─────────────────┘
                                     │                             │
                                     ▼                             ▼
                            ┌──────────────────┐         ┌─────────────────┐
                            │   PostgreSQL     │         │     DuckDB      │
                            │  (Airflow        │         │  Data Warehouse │
                            │   Metadata)      │         │  (Star Schema)  │
                            └──────────────────┘         └─────────────────┘
                                                                   │
                                                                   ▼
                                                  ┌────────────────────────────┐
                                                  │  Apache Superset + dbt Docs│
                                                  │  Visualization & Catalog   │
                                                  └────────────────────────────┘
```

**Component Responsibilities:**

- **Airflow:** Orchestrates data extraction from HDF5 files, converts to Parquet format, uploads to MinIO, triggers dbt
  transformations (uses PostgreSQL for metadata and Redis for Celery message brokering)
- **MinIO:** Serves as data lake for Parquet files in two buckets (raw and staging), enabling scalable object storage
  with S3-compatible API
- **dbt:** Transforms Parquet files from MinIO into analytics-ready dimensional tables (fact_plays, dim_songs,
  dim_artists, dim_users) with automated testing
- **DuckDB:** Analytical data warehouse that reads directly from Parquet files in MinIO using `read_parquet('s3://...')`
  and materializes transformed tables. Database persists to `/opt/airflow/data/million_song.db` file inside containers,
  mounted to `./data/` directory on host via Docker volume. This provides:
  - Durable storage of dimension and fact tables across container restarts
  - Fast analytical queries via columnar storage format
  - Separation of storage (MinIO) and compute (DuckDB) in a lakehouse pattern
  - Local disk persistence while maintaining ability to query remote Parquet files
- **Superset:** Provides self-service analytics and dashboard creation for business users
- **Redis + Celery:** Enables distributed task execution across multiple Airflow workers
- **PostgreSQL:** Stores Airflow's metadata including DAG definitions, task states, and execution history


**Data Persistence Strategy:**

| Layer | Storage Location | Persistence Method | Purpose |
|-------|-----------------|-------------------|---------|
| Raw Data | MinIO (`million-song-bucket-raw`) | Object storage persisted to Docker volume `minio-volume` | Immutable source data archive |
| Staging Data | MinIO (`million-song-bucket-staging`) | Object storage persisted to Docker volume `minio-volume` | Transformed Parquet files |
| Analytical Tables | DuckDB `/opt/airflow/data/million_song.db` | File-based database on Docker volume | Materialized star schema tables |
| Airflow Metadata | PostgreSQL database | Docker volume `postgres-volume` | DAG runs, task states, logs |
| Redis Queue | In-memory | Docker volume `redis-volume` (RDB snapshots) | Celery task queue |


**Backup Strategy:**

- MinIO buckets backed by Docker volumes (persistent across restarts)
- DuckDB database file can be backed up via simple file copy
- All volumes defined in docker-compose.yaml for data durability

### Scheduling Decision Matrix

| Scenario                       | Schedule                  | Rationale                                       |
|--------------------------------|---------------------------|-------------------------------------------------|
| **Static demo data** (current) | `@once`                   | No new data arrives; single load sufficient     |
| Daily data updates             | `@daily` or `0 2 * * *`   | Process yesterday's data each morning           |
| Streaming data                 | `@hourly` or `*/15 * * *` | Near-real-time processing of recent events      |
| Weekly reports                 | `0 0 * * 0`               | Aggregate data every Sunday midnight            |
| Event-driven                   | External trigger via API  | Process when upstream system signals completion |

**Current Choice:** `@once` - Appropriate for portfolio demonstration with static datasets.
Production systems with dynamic data would implement scheduled execution with incremental
loading patterns.

---

## 🗄 Data Warehouse Design

Star schema centered on song play events with dimensions for songs, artists, and users.

![data_warehouse_design](/assets/images/data_warehouse_design.png)

### Fact Table

**`fact_plays`** - Grain: One row per user-song-artist combination with cumulative play count

- `play_sk` (PK) - Surrogate key generated from user_sk, song_sk, and artist_sk
- `artist_sk` (FK) - Reference to dim_artists
- `song_sk` (FK) - Reference to dim_songs
- `user_sk` (FK) - Reference to dim_users
- `play_count` - Number of times user played this song (additive measure)

### Dimension Tables

**`dim_songs`** - Song attributes

- `song_sk` (PK), `song_id` (NK), `title`, `release`, `year`, `duration`, `tempo`, `key`, `mode`, `loudness`

**`dim_artists`** - Artist information

- `artist_sk` (PK), `artist_id` (NK), `name`, `location`, `latitude`, `longitude`

**`dim_users`** - User profiles

- `user_sk` (PK), `user_id` (NK)

---

## 🚀 Setup Instructions

### Quick Start

1. **Clone and prepare environment**
   ```bash
   git clone <repository-url>
   cd million_song_project
   ```

2. **Create your `.env` file** and replace the placeholder values in it (the comments in the file show how to generate
   the keys)
   ```bash
   cp .env.example .env
   ```

3. **Start all services**
   ```bash
   docker-compose up -d --build
   ```

4. **Access web interfaces** (all credentials are set in the `.env` file)
    - **Airflow UI**: http://localhost:8080 (default: airflow/airflow)
    - **MinIO Console**: http://localhost:9001
    - **Superset**: http://localhost:8088 - the "Music Insights Dashboard" is imported on the first start and shows data
      after the pipeline has finished
    - **dbt Docs**: http://localhost:8081 - Auto-generated data catalog with table descriptions, column lineage, and
      data quality test results

5. **Trigger the pipeline**
   The `million_song_dag` DAG starts by itself. It downloads 2.5 GB of data on the first run. To run it again, trigger it
   in the Airflow UI

### Trying it with a small sample

Set `SONG_DATASET_URL` and `USER_DATASET_URL` before `docker-compose up` to use other archives with the same layout.
`python containers/airflow/dags/million_song/tests/sample_data.py <folder>` creates two small ones (it needs `h5py` and
`numpy`). The "Full Pipeline from a Fresh Clone" job in `.github/workflows/ci.yml` shows how to serve them.

### MinIO version

MinIO no longer publishes free container images, and its repository is archived. This project therefore builds
its own image from the last community release with downloads on GitHub, `RELEASE.2025-09-07T16-13-09Z`. The build checks
the SHA-256 checksum and MinIO's signature (see `containers/minio/Dockerfile`).

This version is pinned and gets no further updates or security fixes. That is acceptable for a local demo, but a real
deployment would need a maintained S3-compatible storage.

---

## 🧪 Testing and CI

GitHub Actions runs `.github/workflows/ci.yml` on pushes to `master` that change code or configuration, and on pull
requests:

- **Code quality:** Flake8, black, isort and mypy
- **Python tests:** unit tests on Python 3.10-3.12, DAG validation, and integration tests against MinIO
- **dbt:** connection check, compile and parse
- **Full pipeline from a fresh clone:** starts all services with `.env.example`, waits until the DAG has finished on a
  small sample dataset, and checks the warehouse tables, the Superset charts and the dbt docs
- **Security:** gitleaks scan of the whole Git history for secrets, and a Trivy scan of the pipeline code

To also stop secrets before a commit, run `pip install pre-commit` and `pre-commit install` once after cloning.

The [test documentation](containers/airflow/dags/million_song/tests/README.md) explains how to run the tests and gives
the measured coverage.

---

## 🔧 Troubleshooting

### Issue 1: Permissions Denied

**Error Message:**

```
IO Error: Cannot open file "/opt/airflow/data/million_song.db": Permission denied
Permission denied: '/opt/airflow/dbt/target/index.html'
```

**Root Cause:** DuckDB database file permissions are determined by the user/process that creates the file. When running
in Docker containers with different user IDs, permission conflicts can occur between Airflow workers and dbt processes
trying to access the same database file. The same situation applies to the dbt target directory where documentation
files are generated.

**Solution:**

```bash
# Change permissions to allow read/write access
chmod 777 million_song.db
chmod -R 777 /opt/airflow/dbt/target/
```

**Alternative Solution (Recommended for Production):**
Ensure consistent user/group ownership across all containers that access the DuckDB file by setting appropriate
`AIRFLOW_UID` and `AIRFLOW_GID` in your `.env` file and mounting volumes with correct permissions.

### Issue 2: HTTP Connection Errors During dbt Table Creation

**Error Message:**

```
IO Error: Could not establish connection error for HTTP GET to [MinIO S3 endpoint]
```

**Root Cause:** This error typically occurs when:

- Network connectivity issues between dbt container and MinIO
- Temporary S3 endpoint unavailability during concurrent operations

**Solution:**
Manually trigger downstream dbt tasks from the Airflow UI:

1. Navigate to **Airflow UI** (http://localhost:8080)
2. Open the `million_song_dag` DAG
3. Click on **Graph** view to see all tasks
4. Locate the failed task(s) - typically dimension table creation tasks (`create_dim_artists_table`,
   `create_dim_songs_table`, `create_dim_users_table`)
5. Click on the failed task(s) and select **Clear** → **Clear task instance**
6. The task will automatically retry and downstream tasks (fact table creation, tests) will execute

---

## 🔍 Analytical Use Cases

The data warehouse enables analysts to answer complex business questions:

1. **Popularity Analysis:** Which songs and artists have the highest play counts globally?
2. **User Behavior:** Identify power users vs casual listeners based on play frequency
3. **Release Years:** Compare play counts of songs by the year they were released
4. **Musical Characteristics:** Correlate song attributes (tempo, key, loudness) with popularity
5. **Geographic Insights:** Analyze artist distribution and popularity by location
6. **Song Discovery:** Find users who explore diverse music vs repeat the same tracks
7. **Duration Patterns:** Relationship between song length and play counts
8. **Musical Style by Place:** Common musical keys/modes for artists from specific cities

The source data has play counts but no play dates, so questions about changes over time cannot be answered with it.

---

## ⚡ Challenges & Solutions

### Challenge 1: HDF5 File Format Complexity

**Problem:** The Million Song Dataset uses HDF5, a hierarchical scientific data format not natively supported by most
ETL tools. Each file contains nested groups and datasets requiring specialized parsing.

**Solution:** Implemented Python scripts using the `h5py` library to read the song datasets from each HDF5 file, extract
relevant attributes, and convert to tabular format (Pandas DataFrames) before loading to MinIO (S3) bucket. Created
reusable
parsing functions to handle the 10,000 files efficiently.

### Challenge 2: Data Inconsistency in Artist Records

**Problem:** Single artist_id values mapped to multiple artist names, and location data frequently missing:

| artist_id          | name                                                | location        | longitude  | latitude |
|--------------------|-----------------------------------------------------|-----------------|------------|----------|
| AR82DJK1187B991107 | The Pharcyde                                        | Los Angeles, CA | -118.24532 | 34.05349 |
| AR82DJK1187B991107 | The Pharcyde                                        | Los Angeles, CA | null       | null     |
| AR82DJK1187B991107 | The Pharcyde / Big Boy / Schmooche Cat / Randy Mack | Los Angeles, CA | -118.24532 | 34.05349 |

**Solution:** During dimension table population, used SQL aggregation with `MIN()` and `MAX()` to select canonical
values, prioritizing non-null location data and shortest artist names to handle variants.

### Challenge 3: Docker Resource Constraints

**Problem:** Docker containers for Airflow workers, PostgreSQL, and DuckDB were experiencing performance degradation,
out-of-memory errors, and slow query execution. Initial Docker Desktop default settings (2GB RAM, 2 CPU cores) were
insufficient for running multiple data-intensive services concurrently.

**Solution:** Increased Docker Desktop resource allocation to 8GB RAM and 4+ CPU cores through Docker Desktop settings.
Added health checks to docker-compose.yaml, so that services start only when the ones they depend on are ready.

### Challenge 4: Airflow Configuration Complexity

**Problem:** Setting up Airflow with CeleryExecutor, custom Python paths, and MinIO connectivity required extensive
configuration management across multiple containers.

**Solution:** Leveraged Docker Compose extension fields (`x-airflow-common`) to share configuration, used environment
variables for secrets, and created initialization scripts to set up required directories and permissions.

### Challenge 5: Choosing the Right Data Warehouse

**Problem:** Initially considered traditional RDBMS (PostgreSQL) for the data warehouse, but analytical query
performance was suboptimal for large-scale aggregations and OLAP workloads.

**Solution:** Migrated to DuckDB, an embedded analytical database optimized for OLAP queries with columnar storage and
vectorized execution, which suits these queries better while keeping SQL
compatibility. DuckDB's ability to query Parquet files directly in MinIO enabled a lakehouse architecture pattern
without data duplication.

### Challenge 6: DuckDB Driver Version Compatibility

**Problem:** Encountered significant integration issues between dbt and DuckDB due to driver version incompatibility.
Initially using DuckDB driver version 1.3.1 caused persistent connection errors and unexpected behavior that consumed
hours of debugging time.

**Solution:** After extensive troubleshooting, upgraded to DuckDB driver version 1.4.1 which resolved all
compatibility issues. This experience highlighted the importance of version pinning in requirements files and checking
compatibility matrices between tools, especially in rapidly evolving ecosystems like the modern data stack.

### Challenge 7: Superset virtualenv / pip mismatch

**Problem:** While setting up the application dependencies inside a Docker container, I used the default pip install
command to
manage dependencies. As a result, the installed packages were not correctly linked to the virtual environment used by
the application, which caused connection issues with the database. The application failed to initialize due to missing
or improperly configured dependencies.

**Solution:** Using the `pip` executable from the project’s virtual environment — `/app/.venv/bin/pip3` — resolved the
library-related issues and allowed the application to successfully connect to DuckDB.

---

## 🎓 Key Learnings for Future Projects

Building this project from the ground up provided invaluable lessons that will shape my approach to future data
engineering work. Here are the most important insights I gained:

### 1. Better Planning of Every Step

**What I Learned:** Jumping straight into implementation without detailed architectural planning led to significant
rework and debugging time. I initially started building the pipeline without fully mapping out the data flow,
technology dependencies, and integration points between services. This resulted in discovering compatibility issues
mid-development (like the DuckDB driver version incompatibility) and having to redesign components that didn't
communicate properly.

**For Future Projects:** Before writing a single line of code, I will:

- **Create a detailed technical design document** outlining the entire data flow from source to destination, including
  data formats at each stage, transformation logic, and technology choices with version specifications
- **Map service dependencies explicitly** using architecture diagrams that show not just what services exist, but how
  they communicate (protocols, ports, authentication methods, data formats)
- **Define clear milestones and validation checkpoints** for each pipeline stage, allowing me to test components in
  isolation before integrating them
- **Research tool compatibility matrices upfront** to avoid mid-project surprises with version mismatches or missing
  features
- **Document expected data volumes and performance requirements** early to make informed decisions about resource
  allocation and technology selection
- **Plan for error scenarios** by identifying potential failure points and designing retry logic, fallback mechanisms,
  and monitoring from the start rather than as an afterthought

**Example:** If I had researched DuckDB's S3 access patterns and MinIO health check requirements before implementation,
I could have designed proper service initialization ordering and health checks into the docker-compose configuration
from day one, avoiding the HTTP connection errors that required manual task re-triggering.

### 2. Importance of Incremental Development and Testing

**What I Learned:** Attempting to build the entire pipeline end-to-end before testing any individual components led to
complex debugging sessions where errors could originate from multiple sources. When dimension table creation failed, I
had to trace back through Airflow task execution, dbt configuration, DuckDB connections, MinIO accessibility, and file
permissions to identify the root cause. Testing each layer independently would have isolated issues much faster.

**For Future Projects:** I will adopt an incremental, test-driven approach:

- **Build and validate one layer at a time** - First ensure raw data extraction works, then transformation, then
  loading, rather than building everything simultaneously
- **Create unit tests for Python functions** before integrating them into Airflow DAGs, allowing me to catch bugs in
  isolation
- **Test data transformations with sample data** before running on full datasets to verify logic correctness and
  performance characteristics
- **Validate service connectivity independently** (e.g., manually test MinIO S3 access from containers before building
  automated workflows)
- **Implement logging and observability from the beginning** so that when issues occur, I have diagnostic information
  immediately available
- **Use feature flags or configuration toggles** to enable/disable pipeline components during development, allowing
  gradual integration

**Example:** I could have created a simple Python script to test HDF5 parsing and Parquet conversion with 10 files
before building the entire Airflow orchestration layer, catching data type conversion issues early without the overhead
of debugging through Airflow's execution context.

### 3. Documentation is Development, Not an Afterthought

**What I Learned:** Writing comprehensive documentation after completing the project forced me to revisit and
re-understand many implementation decisions. This process revealed gaps in my own understanding and inconsistencies in
the architecture. Starting documentation earlier would have helped solidify design decisions and made the codebase more
maintainable during development.

**For Future Projects:**

- **Document architecture decisions as they're made** using Architecture Decision Records (ADRs) to capture why specific
  technologies or patterns were chosen
- **Write README sections incrementally** as each component is implemented, ensuring documentation stays synchronized
  with code
- **Create setup instructions that I personally test** on a clean environment to verify they're accurate and complete
- **Maintain a troubleshooting log during development** capturing every error encountered and its solution, which
  becomes valuable documentation for users facing similar issues
- **Use self-documenting code practices** with clear variable names, docstrings, and type hints that make the codebase
  understandable without extensive comments

---

## 📝 Future Enhancements

**Monitoring & Observability:**

- Integrate Grafana for real-time pipeline monitoring with custom dashboards (exploring options to extract metrics from
  Airflow metadata database)
- Implement comprehensive logging in Airflow tasks (e.g., track number of files processed, skipped, failed during each
  DAG run)
- Implement data quality metrics tracking over time
- Add alerting for pipeline failures and data anomalies
- Monitor resource utilization (CPU, memory, disk I/O) across Docker containers

**Advanced Analytics:**

- Implement incremental loading patterns for streaming data

**Performance Tuning:**

- Optimize DuckDB query plans for complex analytical queries
- Experiment with different Parquet compression algorithms
- Implement materialized views for frequently accessed aggregations

---

## 🙌 Acknowledgements

This project structure and approach were inspired by
the [Udacity Data Engineering Projects repository](https://github.com/san089/Udacity-Data-Engineering-Projects/tree/master/Data_Modeling_with_Postgres)
and refined through practical experience building production data pipelines.

---

## 📄 License

This project is available for portfolio and educational purposes.

---

**Built by:** Patryk Czubiński  
**Contact:** [LinkedIn](https://www.linkedin.com/in/patryk-czubinski-1928-sql)
**Portfolio:** [GitHub](https://github.com/czubi1928)
