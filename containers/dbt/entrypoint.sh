#!/bin/bash
set -e

# Generate docs if missing
#if [ ! -f "target/index.html" ]; then
#  echo "Generating dbt docs..."
#  dbt deps
#  dbt docs generate
#fi

# Serve the docs
dbt docs serve --profile million_song --port 8081 --host 0.0.0.0
