"""Prometheus exporter and JSON summary API for the DataOps pipeline.

Collects live observability metrics from three sources:
1. SQL Server (AdventureWorks2014): medallion row counts, Gold business KPIs,
   and source table freshness age.
2. dbt artifacts (manifest.json / run_results.json): model counts, model execution
   durations, and data test pass/fail/warn/error/skip metrics.
3. Airflow PostgreSQL metadata DB: DAG run counts, success rates, durations, and
   task failure totals.
"""

from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time

from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Gauge, generate_latest
import psycopg2
import pyodbc

PORT = int(os.getenv("EXPORTER_PORT", "9108"))
SCRAPE_INTERVAL_SECONDS = int(os.getenv("SCRAPE_INTERVAL_SECONDS", "15"))

ARTIFACT_SEARCH_DIRS = [
    Path(p.strip())
    for p in os.getenv(
        "DBT_ARTIFACT_DIRS",
        "/artifacts/airflow-target,/artifacts/dbt-target,/artifacts/dbt-saved,/artifacts/part4-dev",
    ).split(",")
    if p.strip()
]

MEDALLION_MODELS = [
    ("bronze", "bronze", "brnz_customers"),
    ("bronze", "bronze", "brnz_persons"),
    ("bronze", "bronze", "brnz_products"),
    ("bronze", "bronze", "brnz_product_categories"),
    ("bronze", "bronze", "brnz_product_subcategories"),
    ("bronze", "bronze", "brnz_sales_orders"),
    ("bronze", "bronze", "brnz_sales_order_details"),
    ("silver", "silver", "slvr_customers"),
    ("silver", "silver", "slvr_products"),
    ("silver", "silver", "slvr_sales_orders"),
    ("gold", "gold", "gld_sales_summary"),
    ("gold", "gold", "gld_customer_metrics"),
    ("gold", "gold", "gld_product_performance"),
]

SOURCE_TABLES = [
    ("Sales", "Customer"),
    ("Sales", "SalesOrderHeader"),
    ("Sales", "SalesOrderDetail"),
    ("Person", "Person"),
    ("Production", "Product"),
    ("Production", "ProductSubcategory"),
    ("Production", "ProductCategory"),
]


class PipelineMetricsState:
    """Thread-safe container holding the latest Prometheus registry and JSON summary."""

    def __init__(self):
        self.lock = threading.Lock()
        self.registry = CollectorRegistry()
        self.summary = {
            "updated_at_utc": None,
            "sqlserver_up": False,
            "airflow_postgres_up": False,
            "model_row_counts": {},
            "gold_kpis": {},
            "source_freshness_hours": {},
            "dbt": {},
            "airflow": {},
        }
        self._init_metrics()

    def _init_metrics(self):
        self.sqlserver_up = Gauge(
            "dataops_sqlserver_up",
            "1 if SQL Server AdventureWorks2014 is reachable, 0 otherwise",
            registry=self.registry,
        )
        self.sqlserver_query_seconds = Gauge(
            "dataops_sqlserver_query_duration_seconds",
            "Total seconds spent querying SQL Server warehouse metrics",
            registry=self.registry,
        )
        self.model_row_count = Gauge(
            "dataops_model_row_count",
            "Current row count for each Bronze, Silver, and Gold model",
            ["layer", "schema", "model"],
            registry=self.registry,
        )
        self.gold_kpi = Gauge(
            "dataops_gold_kpi",
            "Business KPIs from Gold marts",
            ["metric"],
            registry=self.registry,
        )
        self.source_freshness_age_hours = Gauge(
            "dataops_source_freshness_age_hours",
            "Hours since MAX(ModifiedDate) for each AdventureWorks source table",
            ["source_schema", "source_table"],
            registry=self.registry,
        )
        self.dbt_models_total = Gauge(
            "dataops_dbt_models_total",
            "Enabled dbt models by Medallion layer",
            ["layer"],
            registry=self.registry,
        )
        self.dbt_tests_status_total = Gauge(
            "dataops_dbt_tests_status_total",
            "Latest dbt data test outcomes by status",
            ["status"],
            registry=self.registry,
        )
        self.dbt_test_pass_rate = Gauge(
            "dataops_dbt_test_pass_rate",
            "Percentage (0-100) of dbt data tests passing in the latest run",
            registry=self.registry,
        )
        self.dbt_last_run_duration_seconds = Gauge(
            "dataops_dbt_last_run_duration_seconds",
            "Elapsed duration in seconds of the latest dbt invocation",
            ["command"],
            registry=self.registry,
        )
        self.dbt_last_run_timestamp_seconds = Gauge(
            "dataops_dbt_last_run_timestamp_seconds",
            "Unix timestamp of the latest dbt run_results.json artifact",
            registry=self.registry,
        )
        self.dbt_model_execution_seconds = Gauge(
            "dataops_dbt_model_execution_seconds",
            "Execution time in seconds per dbt model in the latest run",
            ["layer", "model"],
            registry=self.registry,
        )
        self.airflow_postgres_up = Gauge(
            "dataops_airflow_postgres_up",
            "1 if Airflow PostgreSQL metadata DB is reachable, 0 otherwise",
            registry=self.registry,
        )
        self.airflow_dag_runs_total = Gauge(
            "dataops_airflow_dag_runs_total",
            "Count of Airflow DAG runs by dag_id and state",
            ["dag_id", "state"],
            registry=self.registry,
        )
        self.airflow_dag_success_rate = Gauge(
            "dataops_airflow_dag_success_rate",
            "Completed Airflow DAG run success rate percentage (0-100)",
            ["dag_id"],
            registry=self.registry,
        )
        self.airflow_last_run_duration_seconds = Gauge(
            "dataops_airflow_last_run_duration_seconds",
            "Duration in seconds of the latest finished Airflow DAG run",
            ["dag_id"],
            registry=self.registry,
        )
        self.airflow_task_failures_total = Gauge(
            "dataops_airflow_task_failures_total",
            "Total failed task instances per dag_id and task_id",
            ["dag_id", "task_id"],
            registry=self.registry,
        )
        self.airflow_task_avg_duration_seconds = Gauge(
            "dataops_airflow_task_avg_duration_seconds",
            "Average successful execution duration in seconds per Airflow task",
            ["dag_id", "task_id"],
            registry=self.registry,
        )


def _sqlserver_connection_string():
    settings = {
        "DRIVER": os.getenv("DBT_SQLSERVER_DRIVER", "ODBC Driver 18 for SQL Server"),
        "SERVER": os.getenv("DBT_SQLSERVER_HOST", "sqlserver"),
        "DATABASE": os.getenv("DBT_SQLSERVER_DATABASE", "AdventureWorks2014"),
        "UID": os.getenv("DBT_SQLSERVER_USER", "imrandbtnew"),
        "PWD": os.getenv("DBT_SQLSERVER_PASSWORD", "Imran@12345"),
        "Encrypt": "yes",
        "TrustServerCertificate": "yes",
    }
    return ";".join(f"{k}={{{v.replace('}', '}}')}}}" for k, v in settings.items())


def _find_latest_file(filename):
    candidates = []
    for base_dir in ARTIFACT_SEARCH_DIRS:
        candidate = base_dir / filename
        if candidate.is_file():
            candidates.append(candidate)
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def _find_latest_run_results_for(kind):
    """Find newest run_results JSON matching 'test' (test/build) or 'model' (run/build)."""
    candidates = []
    for base_dir in ARTIFACT_SEARCH_DIRS:
        for name in (
            "test_results.json",
            "model_results.json",
            "run_results.json",
            "part2-build-results.json",
            "test-results.json",
            "model-results.json",
        ):
            path = base_dir / name
            if path.is_file():
                candidates.append(path)
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for path in candidates:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        which = str(payload.get("args", {}).get("which", "")).lower()
        results = payload.get("results", [])
        if not results:
            continue
        has_tests = any(r.get("unique_id", "").startswith("test.") for r in results)
        has_models = any(r.get("unique_id", "").startswith("model.") for r in results)
        if kind == "test" and has_tests and which in ("test", "build"):
            return path, payload
        if kind == "model" and has_models and which in ("run", "build"):
            return path, payload
    return None, None


def _layer_from_name(model_name):
    if model_name.startswith("brnz_"):
        return "bronze"
    if model_name.startswith("slvr_"):
        return "silver"
    if model_name.startswith("gld_"):
        return "gold"
    return "other"


def collect_sqlserver_metrics(state):
    start = time.monotonic()
    row_counts = {}
    gold_kpis = {}
    freshness_hours = {}
    try:
        with pyodbc.connect(_sqlserver_connection_string(), timeout=5) as conn:
            cursor = conn.cursor()
            now_utc = datetime.now(timezone.utc)

            for layer, schema, model in MEDALLION_MODELS:
                try:
                    val = cursor.execute(
                        f"SELECT COUNT_BIG(*) FROM [{schema}].[{model}]"
                    ).fetchval()
                    count = int(val or 0)
                    row_counts[model] = count
                    state.model_row_count.labels(layer=layer, schema=schema, model=model).set(count)
                except Exception:
                    continue

            try:
                sales_row = cursor.execute(
                    """
                    SELECT
                        COALESCE(SUM(total_orders), 0),
                        COALESCE(SUM(total_revenue), 0),
                        COALESCE(SUM(total_items_sold), 0),
                        COALESCE(SUM(online_orders), 0),
                        COALESCE(SUM(offline_orders), 0),
                        COUNT_BIG(*)
                    FROM [gold].[gld_sales_summary]
                    """
                ).fetchone()
                if sales_row:
                    kpis = {
                        "total_shipped_orders": float(sales_row[0] or 0),
                        "total_net_revenue": float(sales_row[1] or 0),
                        "total_units_sold": float(sales_row[2] or 0),
                        "online_shipped_orders": float(sales_row[3] or 0),
                        "offline_shipped_orders": float(sales_row[4] or 0),
                        "active_sales_days": float(sales_row[5] or 0),
                    }
                    if kpis["total_shipped_orders"] > 0:
                        kpis["overall_avg_order_value"] = (
                            kpis["total_net_revenue"] / kpis["total_shipped_orders"]
                        )
                    gold_kpis.update(kpis)
            except Exception:
                pass

            try:
                cust_row = cursor.execute(
                    """
                    SELECT
                        COUNT_BIG(*),
                        SUM(CASE WHEN total_orders > 0 THEN 1 ELSE 0 END)
                    FROM [gold].[gld_customer_metrics]
                    """
                ).fetchone()
                if cust_row:
                    gold_kpis["total_customers"] = float(cust_row[0] or 0)
                    gold_kpis["buying_customers"] = float(cust_row[1] or 0)
            except Exception:
                pass

            try:
                prod_row = cursor.execute(
                    """
                    SELECT
                        COUNT_BIG(*),
                        SUM(CASE WHEN total_quantity_sold > 0 THEN 1 ELSE 0 END),
                        COALESCE(SUM(estimated_profit), 0)
                    FROM [gold].[gld_product_performance]
                    """
                ).fetchone()
                if prod_row:
                    gold_kpis["total_products"] = float(prod_row[0] or 0)
                    gold_kpis["sold_products"] = float(prod_row[1] or 0)
                    gold_kpis["total_estimated_profit"] = float(prod_row[2] or 0)
            except Exception:
                pass

            for metric_name, metric_val in gold_kpis.items():
                state.gold_kpi.labels(metric=metric_name).set(metric_val)

            for src_schema, src_table in SOURCE_TABLES:
                try:
                    max_mod = cursor.execute(
                        f"SELECT MAX(ModifiedDate) FROM [{src_schema}].[{src_table}]"
                    ).fetchval()
                    if max_mod is not None:
                        if max_mod.tzinfo is None:
                            max_mod = max_mod.replace(tzinfo=timezone.utc)
                        age_h = max(0.0, (now_utc - max_mod).total_seconds() / 3600.0)
                        freshness_hours[f"{src_schema}.{src_table}"] = round(age_h, 2)
                        state.source_freshness_age_hours.labels(
                            source_schema=src_schema, source_table=src_table
                        ).set(age_h)
                except Exception:
                    continue

        elapsed = time.monotonic() - start
        state.sqlserver_up.set(1)
        state.sqlserver_query_seconds.set(elapsed)
        return True, row_counts, gold_kpis, freshness_hours
    except Exception:
        elapsed = time.monotonic() - start
        state.sqlserver_up.set(0)
        state.sqlserver_query_seconds.set(elapsed)
        return False, row_counts, gold_kpis, freshness_hours


def collect_dbt_metrics(state):
    dbt_summary = {
        "manifest_source": None,
        "models_by_layer": {"bronze": 0, "silver": 0, "gold": 0},
        "test_counts": {"pass": 0, "fail": 0, "warn": 0, "error": 0, "skip": 0},
        "test_pass_rate": 0.0,
        "last_test_artifact": None,
        "last_model_artifact": None,
    }

    manifest_path = _find_latest_file("manifest.json")
    if manifest_path:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            counts = {"bronze": 0, "silver": 0, "gold": 0}
            for node in manifest.get("nodes", {}).values():
                if node.get("resource_type") == "model" and node.get("config", {}).get(
                    "enabled", True
                ):
                    layer = _layer_from_name(node.get("name", ""))
                    if layer in counts:
                        counts[layer] += 1
            for layer, cnt in counts.items():
                state.dbt_models_total.labels(layer=layer).set(cnt)
            dbt_summary["manifest_source"] = str(manifest_path)
            dbt_summary["models_by_layer"] = counts
        except Exception:
            pass

    test_path, test_payload = _find_latest_run_results_for("test")
    if test_path and test_payload:
        statuses = {"pass": 0, "fail": 0, "warn": 0, "error": 0, "skip": 0}
        for row in test_payload.get("results", []):
            if not row.get("unique_id", "").startswith("test."):
                continue
            status = str(row.get("status", "error")).lower()
            if status in statuses:
                statuses[status] += 1
            else:
                statuses["error"] += 1
        total_tests = sum(statuses.values())
        pass_rate = (statuses["pass"] / total_tests * 100.0) if total_tests else 0.0
        for status_key, cnt in statuses.items():
            state.dbt_tests_status_total.labels(status=status_key).set(cnt)
        state.dbt_test_pass_rate.set(pass_rate)
        cmd = test_payload.get("args", {}).get("which", "test")
        state.dbt_last_run_duration_seconds.labels(command=cmd).set(
            float(test_payload.get("elapsed_time") or 0.0)
        )
        state.dbt_last_run_timestamp_seconds.set(test_path.stat().st_mtime)
        dbt_summary["test_counts"] = statuses
        dbt_summary["test_pass_rate"] = round(pass_rate, 2)
        dbt_summary["last_test_artifact"] = str(test_path)

    model_path, model_payload = _find_latest_run_results_for("model")
    if model_path and model_payload:
        cmd = model_payload.get("args", {}).get("which", "run")
        state.dbt_last_run_duration_seconds.labels(command=cmd).set(
            float(model_payload.get("elapsed_time") or 0.0)
        )
        for row in model_payload.get("results", []):
            uid = row.get("unique_id", "")
            if not uid.startswith("model."):
                continue
            model_name = uid.split(".")[-1]
            layer = _layer_from_name(model_name)
            state.dbt_model_execution_seconds.labels(layer=layer, model=model_name).set(
                float(row.get("execution_time") or 0.0)
            )
        dbt_summary["last_model_artifact"] = str(model_path)

    return dbt_summary


def collect_airflow_metrics(state):
    airflow_summary = {"dags": {}}
    try:
        conn = psycopg2.connect(
            host=os.getenv("AIRFLOW_PG_HOST", "postgres"),
            port=int(os.getenv("AIRFLOW_PG_PORT", "5432")),
            dbname=os.getenv("AIRFLOW_PG_DB", "airflow"),
            user=os.getenv("AIRFLOW_PG_USER", "airflow"),
            password=os.getenv("AIRFLOW_PG_PASSWORD", "airflow"),
            connect_timeout=5,
        )
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT dag_id, state, COUNT(*)
                    FROM dag_run
                    GROUP BY dag_id, state
                    """
                )
                dag_states = {}
                for dag_id, run_state, count in cur.fetchall():
                    state_label = str(run_state or "unknown")
                    state.airflow_dag_runs_total.labels(dag_id=dag_id, state=state_label).set(count)
                    dag_states.setdefault(dag_id, {})[state_label] = int(count)

                for dag_id, counts in dag_states.items():
                    succ = counts.get("success", 0)
                    fail = counts.get("failed", 0)
                    total_completed = succ + fail
                    rate = (succ / total_completed * 100.0) if total_completed > 0 else 0.0
                    state.airflow_dag_success_rate.labels(dag_id=dag_id).set(rate)
                    airflow_summary["dags"][dag_id] = {
                        "states": counts,
                        "success_rate": round(rate, 2),
                    }

                cur.execute(
                    """
                    SELECT DISTINCT ON (dag_id)
                        dag_id,
                        EXTRACT(EPOCH FROM (end_date - start_date)) AS duration_sec
                    FROM dag_run
                    WHERE start_date IS NOT NULL AND end_date IS NOT NULL
                    ORDER BY dag_id, start_date DESC
                    """
                )
                for dag_id, duration_sec in cur.fetchall():
                    if duration_sec is not None:
                        state.airflow_last_run_duration_seconds.labels(dag_id=dag_id).set(
                            max(0.0, float(duration_sec))
                        )

                cur.execute(
                    """
                    SELECT
                        dag_id,
                        task_id,
                        SUM(CASE WHEN state = 'failed' THEN 1 ELSE 0 END) AS failed_cnt,
                        AVG(CASE WHEN state = 'success' THEN duration END) AS avg_sec
                    FROM task_instance
                    GROUP BY dag_id, task_id
                    """
                )
                for dag_id, task_id, failed_cnt, avg_sec in cur.fetchall():
                    state.airflow_task_failures_total.labels(dag_id=dag_id, task_id=task_id).set(
                        int(failed_cnt or 0)
                    )
                    if avg_sec is not None:
                        state.airflow_task_avg_duration_seconds.labels(
                            dag_id=dag_id, task_id=task_id
                        ).set(max(0.0, float(avg_sec)))

        conn.close()
        state.airflow_postgres_up.set(1)
        return True, airflow_summary
    except Exception:
        state.airflow_postgres_up.set(0)
        return False, airflow_summary


def refresh_loop(state):
    while True:
        try:
            sql_up, row_counts, gold_kpis, freshness_hours = collect_sqlserver_metrics(state)
            dbt_summary = collect_dbt_metrics(state)
            pg_up, airflow_summary = collect_airflow_metrics(state)
            with state.lock:
                state.summary = {
                    "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                    "sqlserver_up": sql_up,
                    "airflow_postgres_up": pg_up,
                    "model_row_counts": row_counts,
                    "gold_kpis": gold_kpis,
                    "source_freshness_hours": freshness_hours,
                    "dbt": dbt_summary,
                    "airflow": airflow_summary,
                }
        except Exception as exc:
            print(f"[exporter] refresh error: {exc}")
        time.sleep(SCRAPE_INTERVAL_SECONDS)


def make_handler(state):
    class MetricsHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/metrics":
                payload = generate_latest(state.registry)
                self.send_response(200)
                self.send_header("Content-Type", CONTENT_TYPE_LATEST)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            elif self.path == "/api/summary":
                with state.lock:
                    body = json.dumps(state.summary, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/health":
                body = b'{"status":"ok"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            return

    return MetricsHandler


def main():
    state = PipelineMetricsState()
    worker = threading.Thread(target=refresh_loop, args=(state,), daemon=True)
    worker.start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), make_handler(state))
    print(f"[exporter] Listening on 0.0.0.0:{PORT} (/metrics, /api/summary, /health)")
    server.serve_forever()


if __name__ == "__main__":
    main()
