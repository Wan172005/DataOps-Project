FROM apache/airflow:2.10.5-python3.11
USER root
# The official image already registers ODBC Driver 18 for SQL Server.
RUN apt-get update -o Dir::Etc::sourcelist=sources.list.d/debian.sources -o Dir::Etc::sourceparts=- \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
# Isolate dbt's dependencies from the Airflow installation.
COPY --from=dbt_project requirements.txt /tmp/dbt-requirements.txt
RUN python -m venv /opt/dbt-venv \
    && /opt/dbt-venv/bin/pip install --no-cache-dir -r /tmp/dbt-requirements.txt \
    && ln -s /opt/dbt-venv/bin/dbt /usr/local/bin/dbt
# Private writable workspace for dbt packages, artifacts and its log.
RUN install -d -o airflow -g root /opt/airflow/dbt /opt/airflow/dbt/target
COPY --from=dbt_project --chown=airflow:root dbt_project.yml profiles.yml packages.yml package-lock.yml /opt/airflow/dbt/
USER airflow
ENV DBT_PROFILES_DIR=/opt/airflow/dbt
