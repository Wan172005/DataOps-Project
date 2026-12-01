"""Read-only SQL/artifact inspection for the requirement-by-requirement guides."""
import json
import os
from pathlib import Path
import sys

import pyodbc

ROOT = Path(__file__).resolve().parents[1]

def artifact(name):
    return json.loads((ROOT / 'artifacts' / name).read_text(encoding='utf-8'))

checks = {
    'P1-B1': '''SELECT 'Sales.Customer' AS source, (SELECT COUNT(*) FROM Sales.Customer) AS source_rows, (SELECT COUNT(*) FROM bronze.brnz_customers) AS bronze_rows
UNION ALL SELECT 'Person.Person', (SELECT COUNT(*) FROM Person.Person), (SELECT COUNT(*) FROM bronze.brnz_persons)
UNION ALL SELECT 'Production.Product', (SELECT COUNT(*) FROM Production.Product), (SELECT COUNT(*) FROM bronze.brnz_products)
UNION ALL SELECT 'Production.ProductSubcategory', (SELECT COUNT(*) FROM Production.ProductSubcategory), (SELECT COUNT(*) FROM bronze.brnz_product_subcategories)
UNION ALL SELECT 'Production.ProductCategory', (SELECT COUNT(*) FROM Production.ProductCategory), (SELECT COUNT(*) FROM bronze.brnz_product_categories)
UNION ALL SELECT 'Sales.SalesOrderHeader', (SELECT COUNT(*) FROM Sales.SalesOrderHeader), (SELECT COUNT(*) FROM bronze.brnz_sales_orders)
UNION ALL SELECT 'Sales.SalesOrderDetail', (SELECT COUNT(*) FROM Sales.SalesOrderDetail), (SELECT COUNT(*) FROM bronze.brnz_sales_order_details)''',
    'P1-B2': '''SELECT COUNT(*) AS dirty_nonnull_product_names FROM bronze.brnz_products
WHERE product_name IS NOT NULL AND (DATALENGTH(product_name) <> DATALENGTH(LTRIM(RTRIM(product_name))) OR LEN(product_name)=0)''',
    'P1-S1': "SELECT name AS silver_model FROM sys.tables WHERE schema_id=SCHEMA_ID('silver') ORDER BY name",
    'P1-S2': '''SELECT TOP (5) order_detail_id, order_qty, unit_price, unit_price_discount, line_total,
gross_amount, discount_amount, effective_unit_price, order_channel, has_discount
FROM silver.slvr_sales_orders WHERE has_discount=1 ORDER BY order_detail_id''',
    'P1-S3': '''SELECT (SELECT COUNT(*) FROM Sales.SalesOrderDetail) AS source_lines,
(SELECT COUNT(*) FROM bronze.brnz_sales_orders h JOIN bronze.brnz_sales_order_details d ON h.sales_order_id=d.sales_order_id) AS bronze_join_lines,
(SELECT COUNT(*) FROM silver.slvr_sales_orders) AS silver_lines''',
    'P1-G1': "SELECT name AS gold_mart FROM sys.tables WHERE schema_id=SCHEMA_ID('gold') ORDER BY name",
    'P1-G2': '''SELECT SUM(total_orders) AS total_orders, SUM(total_items_sold) AS units, SUM(total_revenue) AS revenue,
SUM(online_orders) AS online_orders, SUM(offline_orders) AS offline_orders FROM gold.gld_sales_summary''',
    'P1-G3': '''SELECT t.name AS mart, i.name AS index_name, i.is_unique FROM sys.indexes i
JOIN sys.tables t ON t.object_id=i.object_id JOIN sys.schemas s ON s.schema_id=t.schema_id
WHERE s.name='gold' AND i.name LIKE 'ix_gld_%' ORDER BY t.name''',
    'P1-G4': '''SELECT 'customer' AS mart, COUNT(*) AS rows_without_sales,
SUM(CASE WHEN total_revenue=0 AND total_items_purchased=0 AND avg_order_value=0 AND first_order_date IS NULL AND last_order_date IS NULL THEN 0 ELSE 1 END) AS invalid_rows
FROM gold.gld_customer_metrics WHERE total_orders=0
UNION ALL SELECT 'product', COUNT(*), SUM(CASE WHEN total_revenue=0 AND avg_selling_price IS NULL AND estimated_profit_margin_pct IS NULL THEN 0 ELSE 1 END)
FROM gold.gld_product_performance WHERE total_quantity_sold=0''',
}

if len(sys.argv) != 2:
    raise SystemExit('Usage: python scripts/inspect_requirement.py P1-B1 (or another ID from the guides)')
requirement = sys.argv[1]
if requirement in checks:
    settings = {
        'DRIVER':os.getenv('DBT_SQLSERVER_DRIVER','ODBC Driver 18 for SQL Server'),
        'SERVER':os.getenv('DBT_SQLSERVER_HOST','sqlserver'), 'DATABASE':'AdventureWorks2014',
        'UID':os.getenv('DBT_SQLSERVER_USER','imrandbtnew'), 'PWD':os.getenv('DBT_SQLSERVER_PASSWORD','Imran@12345'),
        'Encrypt':'yes', 'TrustServerCertificate':'yes',
    }
    connection_string = ';'.join(k+'={'+v.replace('}','}}')+'}' for k,v in settings.items())
    with pyodbc.connect(connection_string) as connection:
        cursor = connection.cursor()
        cursor.execute(checks[requirement])
        columns = [column[0] for column in cursor.description]
        output = [dict(zip(columns,row)) for row in cursor.fetchall()]
    print('SQL (read-only):\n' + checks[requirement])
elif requirement == 'P1-B4':
    report = artifact('part1_validation.json')
    output = {'model_count':report['model_count'], 'documented_columns':sum(report['documented_columns'].values()),
              'by_model':report['documented_columns']}
elif requirement in ('P1-B3','P2-F1','P2-F2','P2-F3'):
    report = artifact('part2_validation.json')
    output = {'command':report['freshness_command'], 'freshness':report['freshness']}
    if requirement == 'P2-F3':
        manifest = json.loads((ROOT / 'target/manifest.json').read_text(encoding='utf-8'))
        output['latency_metadata'] = {name:node['meta'] for name,node in manifest['sources'].items()}
elif requirement == 'P1-S4':
    report = artifact('part2_validation.json')
    output = {name:value for name,value in report['coverage']['models'].items() if name.startswith('slvr_')}
elif requirement in ('P2-S1','P2-S2','P2-S3','P2-S4'):
    name = {'P2-S1':'not_null','P2-S2':'unique','P2-S3':'relationships','P2-S4':'accepted_values'}[requirement]
    report = artifact('part2_validation.json')
    output = {'test_type':name, 'result':report['requirement_commands'][name],
              'primary_key_coverage':report['coverage']['models'] if requirement=='P2-S1' else None}
elif requirement in ('P2-C1','P2-C3'):
    report = artifact('part2_validation.json')
    output = {name:report['requirement_commands'][name] for name in ('numeric_range','date_range','date_not_before','not_blank')}
elif requirement == 'P2-C2':
    report = artifact('part2_validation.json')
    output = report['requirement_commands']['business_rules']
else:
    raise SystemExit(f'Unknown requirement ID: {requirement}')
print(json.dumps(output, indent=2, ensure_ascii=False, default=str))
