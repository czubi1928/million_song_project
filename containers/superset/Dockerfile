FROM apache/superset:6.1.0-dev

USER root

COPY ./superset-init.sh /superset-init.sh
RUN chmod +x /superset-init.sh

COPY superset_config.py /app/
COPY assets /app/dashboard_assets

ENV SUPERSET_CONFIG_PATH=/app/superset_config.py

RUN /app/.venv/bin/python -m ensurepip && \
    /app/.venv/bin/pip3 install --no-cache-dir --upgrade pip && \
    /app/.venv/bin/pip3 install --no-cache-dir duckdb==1.4.1 duckdb-engine

RUN /app/.venv/bin/python -c "import duckdb_engine; import duckdb; print('DuckDB OK')"

RUN usermod -aG root superset

USER superset

ENTRYPOINT [ "/superset-init.sh" ]