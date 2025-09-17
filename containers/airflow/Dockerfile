FROM apache/airflow:latest


# Copy requirements file
COPY requirements.txt /requirements.txt

# Install dependencies
RUN pip install --no-cache-dir -r /requirements.txt


## Copy the entrypoint script
#COPY entrypoint.sh /usr/local/bin/entrypoint.sh
#
## Make the script executable
#RUN #chmod +x /usr/local/bin/entrypoint.sh
#
## Set the entrypoint to run your script
#ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
