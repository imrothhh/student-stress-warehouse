# The existing publication protocol uses ClickHouse Local, not a concurrent server.
FROM clickhouse/clickhouse-server:26.12.6.9 AS clickhouse
FROM apache/airflow:3.4.1-python3.12
USER root
RUN apt-get update && apt-get install -y --no-install-recommends fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
COPY --from=clickhouse /usr/bin/clickhouse /usr/bin/clickhouse
RUN python -m venv /opt/project-python
COPY database/requirements.txt /tmp/database-requirements.txt
COPY analytics/requirements.txt /tmp/analytics-requirements.txt
COPY app/requirements.txt /tmp/app-requirements.txt
RUN /opt/project-python/bin/pip install --no-cache-dir \
    -r /tmp/database-requirements.txt -r /tmp/analytics-requirements.txt -r /tmp/app-requirements.txt
WORKDIR /opt/project
COPY --chown=airflow:root . /opt/project
RUN mkdir -p .runtime/phase5 analytics/results etl/reports reports/phase7 \
    && chown -R airflow:root /opt/project
USER airflow
RUN pip install --no-cache-dir "apache-airflow==3.4.1" "psycopg2-binary==2.9.11"
ENV PATH="/opt/project-python/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    CLICKHOUSE_BINARY=/usr/bin/clickhouse \
    STRESS_PROJECT_ROOT=/opt/project STRESS_PYTHON=/opt/project-python/bin/python
ENTRYPOINT []
CMD ["python", "docker/manage.py", "refresh"]
