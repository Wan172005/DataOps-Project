"""Verify test results and query the deployed Gold tables on SQL Server."""

import json
import os
from pathlib import Path
import sys

import pyodbc


def read_artifact(directory, name):
    return json.loads((directory / name).read_text(encoding="utf-8"))


def quote_identifier(name):
    return "[" + name.replace("]", "]]") + "]"


def main():
    directory = Path(sys.argv[1])
    target = sys.argv[2]
    expected_schema = {"dev": "gold", "prod": "prod_gold"}[target]
    manifest = read_artifact(directory, "manifest.json")
    tests = read_artifact(directory, "run_results.json")["results"]
    expected_tests = {
        node_id
        for node_id, node in manifest["nodes"].items()
        if node["resource_type"] == "test" and node["config"]["enabled"]
    }
    passed_tests = {row["unique_id"] for row in tests if row["status"] == "pass"}
    if not expected_tests or passed_tests != expected_tests:
        raise SystemExit("Health check: one or more enabled data tests did not pass")

    settings = {
        "DRIVER": os.getenv("DBT_SQLSERVER_DRIVER", "ODBC Driver 18 for SQL Server"),
        "SERVER": os.getenv("DBT_SQLSERVER_HOST", "sqlserver"),
        "DATABASE": "AdventureWorks2014",
        "UID": os.getenv("DBT_SQLSERVER_USER", "imrandbtnew"),
        "PWD": os.getenv("DBT_SQLSERVER_PASSWORD", "Imran@12345"),
        "Encrypt": "yes",
        "TrustServerCertificate": "yes",
    }
    connection_string = ";".join(
        f"{key}={{{value.replace('}', '}}')}}}" for key, value in settings.items()
    )
    marts = ("gld_sales_summary", "gld_customer_metrics", "gld_product_performance")
    with pyodbc.connect(connection_string) as connection:
        cursor = connection.cursor()
        for name in marts:
            node = manifest["nodes"][f"model.dbt_sqlserver_project.{name}"]
            if node["schema"] != expected_schema:
                raise SystemExit(f"Health check: {name} has unexpected schema {node['schema']}")
            relation = ".".join(quote_identifier(part) for part in (node["schema"], node["alias"]))
            row_count = cursor.execute(f"SELECT COUNT_BIG(*) FROM {relation}").fetchval()
            if not row_count:
                raise SystemExit(f"Health check: {relation} is empty")
            print(f"{relation}: {row_count} rows")
    print(f"Health check passed for {target}: {len(passed_tests)} tests and 3 Gold marts")


if __name__ == "__main__":
    main()
