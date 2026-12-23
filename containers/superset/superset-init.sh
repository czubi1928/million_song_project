#!/bin/bash
set -e

# Create or upgrade the Superset metadata database
superset db upgrade

# Create the admin user (does nothing if it already exists)
superset fab create-admin --username "$ADMIN_USERNAME" --firstname Superset --lastname Admin --email "$ADMIN_EMAIL" --password "$ADMIN_PASSWORD"

# Set up roles and permissions
superset init

# Import the project dashboard once, so later changes made in the UI are kept
IMPORT_MARKER="$SUPERSET_HOME/.dashboard_imported"
if [ ! -f "$IMPORT_MARKER" ]; then
  python -c "import shutil; shutil.make_archive('/tmp/dashboard', 'zip', '/app', 'dashboard_assets')"
  superset import-dashboards --path /tmp/dashboard.zip --username "$ADMIN_USERNAME"
  touch "$IMPORT_MARKER"
fi

# Start the server
exec /usr/bin/run-server.sh
