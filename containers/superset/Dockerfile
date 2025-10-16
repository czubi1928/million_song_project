FROM apache/superset:latest-dev


USER root

COPY ./superset-init.sh /superset-init.sh

COPY superset_config.py /app/

ENV SUPERSET_CONFIG_PATH=/app/superset_config.py

RUN /app/.venv/bin/python -m ensurepip && \
    /app/.venv/bin/pip3 install --no-cache-dir --upgrade pip && \
    /app/.venv/bin/pip3 install --no-cache-dir duckdb duckdb-engine

RUN /app/.venv/bin/python -c "import duckdb_engine; import duckdb; print('DuckDB OK')"

RUN chown -R 1000:1000 /app/data

RUN usermod -aG root superset


USER superset

ENTRYPOINT [ "/superset-init.sh" ]
