-- Report invalid input instead of hiding it in a WHERE clause.
select order_detail_id
from {{ ref('slvr_sales_orders') }}
where order_qty <= 0 or unit_price < 0
   or unit_price_discount < 0 or unit_price_discount > 1
   or abs(line_total - unit_price * order_qty * (1 - unit_price_discount)) > 0.01
   or due_date < order_date or ship_date < order_date
