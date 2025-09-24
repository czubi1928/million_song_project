FROM apache/airflow:3.0.6

# Copy requirements file
COPY requirements.txt /requirements.txt

# Install dependencies
RUN pip install --no-cache-dir -r /requirements.txt

# Change ownership of the dbt directory to the airflow user
RUN chown -R airflow: /opt/airflow/dbt

USER airflow

# Switch to the dbt project directory
WORKDIR /opt/airflow/dbt

# Install the dbt packages
# This layer is only rebuilt if packages.yml changes
RUN dbt deps
