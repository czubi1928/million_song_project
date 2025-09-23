#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status.
set -e

# Construct the 'extra' JSON payload. Ensure correct escaping.
# This is critical for Minio's specific requirements (endpoint_url, verify)
# The 'verify: false' is common for self-signed certs or plain http
MINIO_CONN_EXTRA='{"endpoint_url": "'"${MINIO_ENDPOINT}"'", "verify": false}'

echo "Attempting to add/update Airflow Connection: ${MINIO_ID}"

# Use the airflow CLI to add the connection
# The 'airflow connections add' command is generally idempotent if conn_id exists,
# meaning it will update the existing connection if the ID is the same.
airflow connections add "${MINIO_CONN_ID}" \
  --conn-type "${MINIO_TYPE}" \
  --conn-host "${MINIO_HOST}" \
  --conn-port "${MINIO_PORT}" \
  --conn-schema "${MINIO_SCHEMA}" \
  --conn-login "${MINIO_LOGIN}" \
  --conn-password "${MINIO_PASSWORD}" \
  --conn-extra "${MINIO_CONN_EXTRA}"

echo "Airflow Connection '${MINIO_ID}' added/updated successfully!"

# --- Execute the original command passed to the script ---
# This line ensures that the container runs its intended process (e.g., airflow webserver, scheduler, worker)
# after the connection is set up.
exec "$@"