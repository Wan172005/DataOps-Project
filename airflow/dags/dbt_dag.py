from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.bash import BashOperator


with DAG(
    dag_id="dbt_transform",
    description="Build AdventureWorks layers and verify the resulting data",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    schedule="0 0 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "airflow",
        "retries": 1,
        "retry_delay": timedelta(minutes=1),
        "execution_timeout": timedelta(minutes=30),
        "email": ["dataops@lab.test"],
        "email_on_retry": False,
        "email_on_failure": True,
    },
    params={
        "demo_quality_failure": Param(
            False, type="boolean", description="Run the Part 2 invalid-row fixture"
        )
    },
    doc_md="""
### AdventureWorks2014
Daily at 00:00 UTC. The scheduler installs dbt packages, builds Bronze, Silver
and Gold in order, runs all data tests, then refreshes dbt docs/lineage artifacts.
Open a task's Log to see the dbt summary. After a final failure, inspect the local
Mailpit inbox on port 8025. Monitor runs in Grafana (port 3000) and inspect
interactive lineage on port 8082. Enable demo_quality_failure on a manual run to
exercise the isolated QA fixture.
""",
    tags=["dbt", "sqlserver"],
) as dag:

    def dbt_task(task_id, command):
        return BashOperator(
            task_id=task_id,
            cwd="/opt/airflow/dbt",
            bash_command=command,
            do_xcom_push=False,
        )

    deps = dbt_task("dbt_deps", "dbt deps")
    bronze = dbt_task("run_bronze", "dbt run --select path:models/bronze")
    silver = dbt_task("run_silver", "dbt run --select path:models/silver")
    gold = dbt_task(
        "run_gold",
        """set -e
dbt run --select path:models/gold
cp target/run_results.json target/model_results.json""",
    )
    quality = dbt_task(
        "dbt_test",
        """set -e
dbt test
cp target/run_results.json target/test_results.json
{% if params.demo_quality_failure %}
dbt build --select qa_part2_invalid_rows --vars '{enable_part2_test_lab: true}'
{% endif %}""",
    )
    docs = dbt_task("generate_docs", "dbt docs generate")

    deps >> bronze >> silver >> gold >> quality >> docs
