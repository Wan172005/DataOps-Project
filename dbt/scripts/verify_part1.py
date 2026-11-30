"""Verify Part 1 against the live database and dbt-generated catalog."""
import json
import os
from decimal import Decimal
from pathlib import Path

import pyodbc

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / 'target/manifest.json').read_text())
catalog = json.loads((ROOT / 'target/catalog.json').read_text())
nodes = {key: node for key, node in manifest['nodes'].items()
         if node['resource_type'] == 'model' and node['package_name'] == 'dbt_sqlserver_project'}
assert len(nodes) == 13, f'Expected 13 models, got {len(nodes)}'
coverage = {}
for key, node in nodes.items():
    actual = {col.lower() for col in catalog['nodes'][key]['columns']}
    documented = {name.lower() for name, col in node['columns'].items() if col.get('description')}
    assert actual == documented, f"Column documentation mismatch: {node['name']}: {actual ^ documented}"
    assert node.get('description'), f"Missing model description: {node['name']}"
    coverage[node['name']] = len(actual)

def odbc_value(value):
    return '{' + value.replace('}', '}}') + '}'

settings = {
    'DRIVER': os.getenv('DBT_SQLSERVER_DRIVER', 'ODBC Driver 18 for SQL Server'),
    'SERVER': os.getenv('DBT_SQLSERVER_HOST', 'sqlserver'),
    'DATABASE': 'AdventureWorks2014',
    'UID': os.getenv('DBT_SQLSERVER_USER', 'imrandbtnew'),
    'PWD': os.getenv('DBT_SQLSERVER_PASSWORD', 'Imran@12345'),
    'Encrypt': 'yes', 'TrustServerCertificate': 'yes',
}
conn = pyodbc.connect(';'.join(k + '=' + odbc_value(v) for k, v in settings.items()))
cursor = conn.cursor()

def rows(sql):
    cursor.execute(sql)
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

counts = {}
for key, node in nodes.items():
    schema = node['schema'].replace(']', ']]')
    alias = node['alias'].replace(']', ']]')
    counts[node['name']] = rows(f'SELECT COUNT_BIG(*) AS row_count FROM [{schema}].[{alias}]')[0]['row_count']
    assert counts[node['name']] > 0, f"Empty model: {node['name']}"

source_grains = {
    'brnz_customers': 'Sales.Customer', 'brnz_persons': 'Person.Person',
    'brnz_products': 'Production.Product',
    'brnz_product_subcategories': 'Production.ProductSubcategory',
    'brnz_product_categories': 'Production.ProductCategory',
    'brnz_sales_orders': 'Sales.SalesOrderHeader',
    'brnz_sales_order_details': 'Sales.SalesOrderDetail',
    'slvr_customers': 'Sales.Customer', 'slvr_products': 'Production.Product',
    'slvr_sales_orders': 'Sales.SalesOrderDetail',
    'gld_customer_metrics': 'Sales.Customer', 'gld_product_performance': 'Production.Product',
}
for model, source in source_grains.items():
    source_count = rows(f'SELECT COUNT_BIG(*) AS row_count FROM {source}')[0]['row_count']
    assert counts[model] == source_count, f'Lost or duplicated rows in {model}: {counts[model]} vs {source_count}'

expected = rows('''
    SELECT COUNT(DISTINCT h.SalesOrderID) AS orders,
           COUNT(DISTINCT CASE WHEN h.OnlineOrderFlag=1 THEN h.SalesOrderID END) AS online_orders,
           COUNT(DISTINCT CASE WHEN h.OnlineOrderFlag=0 THEN h.SalesOrderID END) AS offline_orders,
           SUM(CAST(d.OrderQty AS bigint)) AS units,
           SUM(CAST(d.LineTotal AS decimal(19,6))) AS revenue
    FROM Sales.SalesOrderHeader h
    JOIN Sales.SalesOrderDetail d ON h.SalesOrderID=d.SalesOrderID
    WHERE h.Status=5
''')[0]
actual = rows('''
    SELECT SUM(total_orders) AS orders, SUM(total_items_sold) AS units,
           SUM(online_orders) AS online_orders, SUM(offline_orders) AS offline_orders,
           SUM(total_revenue) AS revenue FROM gold.gld_sales_summary
''')[0]
assert expected['orders'] == actual['orders'], (expected, actual)
assert expected['units'] == actual['units'], (expected, actual)
assert expected['online_orders'] == actual['online_orders'], (expected, actual)
assert expected['offline_orders'] == actual['offline_orders'], (expected, actual)
assert abs(expected['revenue'] - actual['revenue']) <= Decimal('0.01'), (expected, actual)
indexes = rows('''
    SELECT t.name AS model, i.name AS index_name, i.is_unique
    FROM sys.indexes i JOIN sys.tables t ON i.object_id=t.object_id
    JOIN sys.schemas s ON t.schema_id=s.schema_id
    WHERE s.name='gold' AND i.name LIKE 'ix_gld_%' AND i.is_unique=1
''')
assert len(indexes) == 3, f'Expected 3 unique Gold indexes: {indexes}'
source_dates = rows('''
    SELECT 'Sales.SalesOrderHeader' AS source, MIN(OrderDate) AS first_order,
           MAX(OrderDate) AS last_order, MAX(ModifiedDate) AS last_modified
    FROM Sales.SalesOrderHeader
''')
report = {'status':'pass','model_count':len(nodes),'documented_columns':coverage,
          'row_counts':counts,'source_metrics':expected,'gold_daily_metrics':actual,
          'gold_indexes':indexes,'source_dates':source_dates}
output = ROOT / 'artifacts/part1_validation.json'
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(report, indent=2, default=str) + '\n')
print(json.dumps(report, indent=2, default=str))
conn.close()
