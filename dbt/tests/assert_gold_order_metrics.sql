select cast(order_date as varchar(30)) as entity_id, 'daily' as mart
from {{ ref('gld_sales_summary') }}
where online_orders + offline_orders <> total_orders
   or abs(avg_order_value * total_orders - total_revenue) > 0.10
union all
select cast(customer_id as varchar(30)), 'customer'
from {{ ref('gld_customer_metrics') }}
where orders_with_discount > total_orders
   or abs(avg_order_value * total_orders - total_revenue) > 0.10
