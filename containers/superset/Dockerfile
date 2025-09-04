FROM apache/superset:latest


USER root

COPY ./superset-init.sh /superset-init.sh

COPY superset_config.py /app/

ENV SUPERSET_CONFIG_PATH=/app/superset_config.py

RUN usermod -aG root superset


USER superset

ENTRYPOINT [ "/superset-init.sh" ]

RUN pip install --upgrade duckdb-engine duckdb
