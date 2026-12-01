select customer_id
from {{ ref('gld_customer_metrics') }}
where orders_with_discount > total_orders
   or (total_orders = 0 and (first_order_date is not null or last_order_date is not null
       or total_revenue <> 0 or total_items_purchased <> 0 or avg_order_value <> 0))
   or (total_orders > 0 and (first_order_date is null or last_order_date is null
       or first_order_date > last_order_date))
