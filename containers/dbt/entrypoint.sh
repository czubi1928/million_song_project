#!/bin/bash
set -e

# The last task of the DAG generates the docs
until [ -f target/index.html ] && [ -f target/catalog.json ]; do
  echo "Waiting for the million_song_dag DAG to generate the dbt docs..."
  sleep 10
done

# Serve the docs
dbt docs serve --profile million_song --port 8081 --host 0.0.0.0
