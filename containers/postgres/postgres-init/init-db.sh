#!/bin/bash

set -e

# This script will be executed by the POSTGRES_USER (the admin).
# We use the psql command-line tool to run SQL commands.
# The -v ON_ERROR_STOP=1 option ensures that the script will exit immediately if any command fails.
psql -v ON_ERROR_STOP=1 --dbname="$POSTGRES_DB" --username="$POSTGRES_USER" <<-EOSQL
    -- Create the dedicated user for Airflow, if it doesn't already exist.
    -- The script will fail if the user already exists, which is fine.
    CREATE USER $AIRFLOW_USER WITH PASSWORD '$AIRFLOW_PASSWORD';

    -- Create the dedicated database for Airflow
    CREATE DATABASE $AIRFLOW_DB;

    -- Grant all privileges on the new database to the new user.
    GRANT ALL PRIVILEGES ON DATABASE $AIRFLOW_DB TO $AIRFLOW_USER;


    -- Create the dedicated user for Grafana, if it doesn't already exist.
    -- The script will fail if the user already exists, which is fine.
    -- TODO: Find script at Grafana to create user for reading data
    CREATE USER $GRAFANA_USER WITH PASSWORD '$GRAFANA_PASSWORD';

    -- Create the dedicated database for Grafana
    CREATE DATABASE $GRAFANA_DB;

    -- Grant all privileges on the new database to the new user.
    GRANT ALL PRIVILEGES ON DATABASE $GRAFANA_DB TO $GRAFANA_USER;
EOSQL

# --- IMPORTANT ADDITION FOR AIRFLOW ---
# Now, connect to the newly created Airflow database ($AIRFLOW_DB) as the superuser
# and grant CREATE privileges on the 'public' schema to the $AIRFLOW_USER.
# This allows Airflow to create its metadata tables.
psql -v ON_ERROR_STOP=1 --dbname="$AIRFLOW_DB" --username="$POSTGRES_USER" <<-EOSQL
    GRANT ALL ON SCHEMA public TO $AIRFLOW_USER;

    -- Also, set default privileges for any future tables/sequences/functions
    -- that the airflow user might create in this schema.
    ALTER DEFAULT PRIVILEGES FOR ROLE $AIRFLOW_USER IN SCHEMA public GRANT ALL ON TABLES TO $AIRFLOW_USER;
    ALTER DEFAULT PRIVILEGES FOR ROLE $AIRFLOW_USER IN SCHEMA public GRANT ALL ON SEQUENCES TO $AIRFLOW_USER;
    ALTER DEFAULT PRIVILEGES FOR ROLE $AIRFLOW_USER IN SCHEMA public GRANT ALL ON FUNCTIONS TO $AIRFLOW_USER;
EOSQL

# --- IMPORTANT ADDITION FOR GRAFANA ---
# Connect to the newly created Grafana database ($GRAFANA_DB) as the superuser
# and grant usage privileges on the 'public' schema to the $GRAFANA_USER.
# Grafana typically only needs to read, not create, tables in a schema where it connects to existing data.
# If Grafana also needs to create tables (e.g., for its own internal metadata), you'd grant CREATE like above.
psql -v ON_ERROR_STOP=1 --dbname="$GRAFANA_DB" --username="$POSTGRES_USER" <<-EOSQL
    GRANT USAGE ON SCHEMA public TO $GRAFANA_USER;

    -- If Grafana needs to create its own tables, add:
    GRANT CREATE ON SCHEMA public TO $GRAFANA_USER;

    -- Create a table for pipeline metrics
    CREATE TABLE public.pipeline_metrics (
        id           SERIAL PRIMARY KEY,
        dag_run_id   VARCHAR(255) NOT NULL,
        task_id      VARCHAR(255) NOT NULL,
        metric_name  VARCHAR(255) NOT NULL,
        metric_value FLOAT        NOT NULL,
        created_at   timestamptz DEFAULT NOW()
    );

    -- Grant all privileges on the new table to the grafana user
    ALTER TABLE public.pipeline_metrics
        OWNER TO $GRAFANA_USER;
EOSQL
