"""Idempotently add Part 2 declarations, preserving model/column descriptions."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
additions = {}

def add(model, column, *tests):
    additions.setdefault(model, {}).setdefault(column, []).extend(tests)

def relationship(model, column, parent, field):
    add(model, column, {'relationships': {'to': f"ref('{parent}')", 'field': field}})

def values(model, column, allowed, quote=True):
    add(model, column, {'accepted_values': {'values': allowed, 'quote': quote}})

def numeric(model, column, lower=0, upper=None, inclusive=True, allow_null=False):
    bounds = {'min_value': lower, 'min_inclusive': inclusive, 'allow_null': allow_null}
    if upper is not None:
        bounds['max_value'] = upper
    add(model, column, {'numeric_range': bounds})

for model, column, parent, field in [
    ('brnz_customers','person_id','brnz_persons','person_id'),
    ('brnz_products','subcategory_id','brnz_product_subcategories','subcategory_id'),
    ('brnz_product_subcategories','category_id','brnz_product_categories','category_id'),
    ('brnz_sales_orders','customer_id','brnz_customers','customer_id'),
    ('brnz_sales_order_details','sales_order_id','brnz_sales_orders','sales_order_id'),
    ('brnz_sales_order_details','product_id','brnz_products','product_id'),
    ('slvr_customers','customer_id','brnz_customers','customer_id'),
    ('slvr_products','product_id','brnz_products','product_id'),
    ('slvr_products','subcategory_id','brnz_product_subcategories','subcategory_id'),
    ('slvr_products','category_id','brnz_product_categories','category_id'),
    ('gld_customer_metrics','customer_id','slvr_customers','customer_id'),
    ('gld_product_performance','product_id','slvr_products','product_id'),
]:
    relationship(model, column, parent, field)

for model in ('brnz_products','slvr_products'):
    add(model, 'product_number', 'not_null', 'unique', 'not_blank')
    add(model, 'product_name', 'not_blank')
    numeric(model, 'standard_cost')
    numeric(model, 'list_price')
    add(model, 'sell_end_date', {'date_not_before': {'reference_column':'sell_start_date','allow_null':True}})
add('brnz_customers', 'account_number', 'not_null', 'unique', 'not_blank')
for model in ('brnz_product_categories','brnz_product_subcategories'):
    add(model, 'category_name' if model.endswith('categories') and not model.endswith('subcategories') else 'subcategory_name', 'not_blank')
values('brnz_persons','email_promotion',[0,1,2],False)
values('slvr_customers','email_promotion',[0,1,2],False)
values('brnz_sales_orders','status',[1,2,3,4,5,6],False)
values('brnz_sales_orders','online_order_flag',[0,1],False)
values('slvr_products','is_discontinued',[0,1],False)
values('slvr_sales_orders','has_discount',[0,1],False)
values('slvr_sales_orders','order_channel',['Online','Offline'])
values('slvr_customers','customer_type',['Store','Individual'])
for model in ('slvr_customers','gld_customer_metrics'):
    add(model, 'full_name', 'not_blank')

for model in ('brnz_sales_orders','slvr_sales_orders'):
    add(model,'order_date',{'date_range':{'min_date':'2000-01-01'}})
    add(model,'due_date',{'date_not_before':{'reference_column':'order_date'}})
    add(model,'ship_date',{'date_not_before':{'reference_column':'order_date','allow_null':True}})
numeric('brnz_sales_orders','subtotal')
for model in ('brnz_sales_order_details','slvr_sales_orders'):
    numeric(model,'order_qty',inclusive=False)
    numeric(model,'unit_price')
    numeric(model,'unit_price_discount',upper=1)
    numeric(model,'line_total')
for column in ('gross_amount','discount_amount','effective_unit_price'):
    numeric('slvr_sales_orders',column)

for model, columns in {
    'gld_sales_summary':['total_orders','unique_customers','total_items_sold','total_revenue','avg_order_value','avg_order_line_value','online_orders','offline_orders','discounted_revenue','total_discount_amount'],
    'gld_customer_metrics':['total_orders','total_revenue','avg_order_value','total_items_purchased','orders_with_discount'],
    'gld_product_performance':['list_price','standard_cost','total_orders','total_quantity_sold','total_revenue'],
}.items():
    for column in columns:
        numeric(model,column)
numeric('gld_product_performance','avg_selling_price',allow_null=True)
# Negative estimated profit is meaningful and must not be rejected as dirty data.
add('gld_sales_summary','order_date',{'date_range':{'min_date':'2000-01-01'}})
add('gld_customer_metrics','last_order_date',{'date_not_before':{'reference_column':'first_order_date','allow_null':True}})

for layer in ('bronze','silver','gold'):
    path = ROOT / 'models' / layer / 'schema.yml'
    document = yaml.safe_load(path.read_text(encoding='utf-8'))
    for model in document['models']:
        for column in model['columns']:
            existing = column.setdefault('data_tests', [])
            for test in additions.get(model['name'], {}).get(column['name'], []):
                kind = test if isinstance(test, str) else next(iter(test))
                kinds = [entry if isinstance(entry, str) else next(iter(entry)) for entry in existing]
                if kind not in kinds:
                    existing.append(test)
            if not existing:
                column.pop('data_tests')
    path.write_text(yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=110), encoding='utf-8', newline='\n')
print('Updated Bronze/Silver/Gold schema.yml test declarations.')

source_path = ROOT / 'models/bronze/src_adventureworks.yml'
sources = yaml.safe_load(source_path.read_text(encoding='utf-8'))
for source in sources['sources']:
    for table in source['tables']:
        table['meta'] = {
            'expected_refresh': 'daily (assumed SLA for a live source)',
            'expected_latency_hours': 24,
            'historical_snapshot': True,
            'timestamp_semantics': 'ModifiedDate is a business modification timestamp, not ingestion time.',
        }
source_path.write_text(yaml.safe_dump(sources, sort_keys=False, allow_unicode=True, width=110), encoding='utf-8', newline='\n')
print('Documented daily-source SLA and historical snapshot semantics on all 7 source tables.')
