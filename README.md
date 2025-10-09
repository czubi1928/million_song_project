# TODO: If extracting, find first if s3 is empty, then extract (download)
# TODO: Extract from S3 (MinIO). Read about Data Lakehouse, Apache Iceberg etc.
# TODO: Use DuckDB to ETL data
# TODO: Better logging in Airflow (i.e. how much files were skipped durning uploading for bucket)
# TODO: DBT via Docker - https://docs.getdbt.com/docs/core/docker-install
# TODO: Tests DBT
# TODO: Generate DBT docs and paste into project (docs folder)
# TODO: Develop NGINX for DBT docs
# TODO: Create separate requirements.txt for Airflow container
# TODO: Grafana integration
# TODO: Take metrics for Grafana from Airflow DB?
# TODO: Update README.md, how to convince everybody that my setup tools are enough/good fitting, create project schema (flow with icons of tools etc.)
# TODO: Update .\assets\images\data_warehouse_design.png
# TODO: Grafana still need Postgres env.?

# TODO: How to speed transofrming? Write this in readme section somewhere
# TODO: Data Modeling:
  *   Kimball (star schema, snowflake schema) i Inmon – klasyczne podejścia do hurtowni danych.
  *   Data Vault 2.0 – coraz częściej spotykane w dużych projektach.
  *   Dobre rozumienie normalizacji / denormalizacji i projektowania wydajnych struktur danych.

Wnioski:
More knowledge about modeling data (facts, dims)
More knowledge about business requirements
Problem with duckdb driver - i struggling a lot of time with wrong version (1.3.1). i switch to 1.1.1 and everything works fine!
write about struggling with resources (memory, cpu) - docker desktop settings

REMEMBER to change line separator to LF

# 🎵 Music Data Warehouse & Analytics Project

Build a robust data warehouse using a star schema to analyze song playback data from
the [Million Song Dataset](http://millionsongdataset.com/). This project demonstrates data engineering skills: data
modeling, ETL/ELT pipeline creation, and analytical querying.

---

## 🚀 Project Goal

Model is a data warehouse that transforms raw song and user data into a clean, query-friendly star schema. Enable analysts
to efficiently query the data for insights on music trends, user behavior, and artist popularity.

---

## 📦 Data Sources

- [Million Song Dataset subset](http://labrosa.ee.columbia.edu/~dpwe/tmp/millionsongsubset.tar.gz)
- [Taste Profile subset](http://labrosa.ee.columbia.edu/~dpwe/tmp/train_triplets.txt.zip)

---

## 🛠️ How to Run This Project

### Prerequisites

- Downloaded and extracted raw data files into `data/` directory from _Data Sources_ above
- Docker Desktop installed or PostgreSQL server running

### Steps

> [!TIP]
> You can change lines with comments "# Change to DEBUG for more verbose logging" in `logger.py` for more verbose
> logging

1. **Install required libraries**
   Install libraries and dependencies:
   ```bash
    pip install -r requirements.txt
    ```

2. **Database Setup**
   Run Docker Desktop on your computer using command:
   ```bash
    docker-compose up
    ```
   You can also set up an another PostgreSQL instance manually changing credentials in `.env` file.

3. **Load Staging Data and Build the Data Warehouse**  
   Run the provided `main.py` Python scripts to parse H5 files and the user triplets file. Load the extracted data into
   the staging schema. This script also:
    - Creates the warehouse schema
    - Builds dimension and fact tables
    - Runs transformation logic to clean and load data from staging to star schema

4. **Launch tests**
   Run a set of tests to verify the correct execution of the process:
   ```bash
   pytest
   ```

5. **Play with the results**
   Run analytical queries from `sql/analysis.sql` to answer business questions about music trends, user behavior, etc.

---

## 🧑‍💻 Key Learnings

- **Data Validation & Transformation**  
  Convert columns to correct types, handle invalid/null values using SQL functions (`CASE`, `NULLIF`, type casting).

- **Data Modeling**  
  Design a star schema with fact/dimension tables, surrogate keys, foreign keys, and indexes.

- **Complex Analytical Queries**  
  Use `GROUP BY`, CTEs, and window functions (`RANK()`, `ROW_NUMBER()`) for business questions.

- **ETL/ELT Scripting & Idempotency**  
  Write robust SQL scripts using `ON CONFLICT` and `NOT EXISTS` to avoid duplicates.

---

## ⚡ Challenges Encountered

### HDF5 File Handling

The Million Song Dataset uses HDF5 format, not natively supported by most ETL tools. Used Python (`h5py`) to navigate
the file structure and convert data to tabular format.

### Data Inconsistency

A single `artist_id` may have multiple `name` entries and missing location data.

| artist_id          | name                                                | location        | longitude  | latitude |
|--------------------|-----------------------------------------------------|-----------------|------------|----------|
| AR82DJK1187B991107 | The Pharcyde                                        | Los Angeles, CA | -118.24532 | 34.05349 |
| AR82DJK1187B991107 | The Pharcyde                                        | Los Angeles, CA | null       | null     |
| AR82DJK1187B991107 | The Pharcyde / Big Boy / Schmooche Cat / Randy Mack | Los Angeles, CA | -118.24532 | 34.05349 |

**Solution:**  
During ELT, use aggregation (`MIN`, `MAX`) to select a canonical name/location for each `artist_id` in `dim_artists`.

---

## 🏗️ Data Warehouse Design

Star schema centered on song play events.

![data_warehouse_design](/assets/images/data_warehouse_design.png)

---

## 📈 Business Process & Grain

- **Business Process:**  
  User playback of individual songs.

- **Grain Statement:**  
  *One row in `fact_plays` represents the cumulative number of times a single user has played a single song.*

---

## 🔍 Analytical Questions

1. Which songs and artists are the most-played overall?
2. How many times did each user play a given song?
3. What were the top 10 songs in each calendar year?
4. What is the distribution of play counts by song tempo?
5. Are certain keys, modes, or loudness levels correlated with higher play counts?
6. Which users are heavy repeat listeners versus explorers?
7. Has an artist’s popularity grown or declined over the past N years?
8. Which artists have the most diverse appeal (most distinct songs played by users)?
9. What is the relationship between a song's duration and its popularity?
10. What is the typical "sound" (e.g., most common musical key) of artists from a specific city?

---

## 🔄 ETL/ELT Load Strategy

1. **Stage Raw Data:**  
   Load source tables into staging schema with decoded values.

2. **Transform Dimensions First:**  
   Populate dimension tables in dependency order (`dim_artists` → `dim_songs` → `dim_users`). Use SERIAL sequences for
   surrogate keys.

3. **Transform Fact Table:**  
   For each user play, look up surrogate keys from dimensions. Use a default 'Unknown' key (e.g., 0) for missing
   lookups.

4. **Handle Late-Arriving Facts:**  
   If a play event references a missing song, load with `song_sk = 0` (Unknown). Update later when the song is
   available.

---

## 🙌 Acknowledgements

The structure and approach for this project were inspired by the work found in
the [Udacity Data Engineering Projects repository](https://github.com/san089/Udacity-Data-Engineering-Projects/tree/master/Data_Modeling_with_Postgres).