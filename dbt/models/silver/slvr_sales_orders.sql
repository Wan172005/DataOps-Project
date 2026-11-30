-- Grain: one order line. Keep all statuses; marts explicitly select shipped sales.
select
    h.sales_order_id,
    d.order_detail_id,
    h.order_date,
    h.due_date,
    h.ship_date,
    h.status,
    case when h.online_order_flag = 1 then 'Online' else 'Offline' end as order_channel,
    h.customer_id,
    h.territory_id,
    d.product_id,
    d.order_qty,
    d.unit_price,
    d.unit_price_discount,
    d.line_total,
    cast(d.unit_price * d.order_qty as decimal(19,6)) as gross_amount,
    cast(d.unit_price * d.order_qty - d.line_total as decimal(19,6)) as discount_amount,
    cast(d.line_total / nullif(d.order_qty, 0) as decimal(19,6)) as effective_unit_price,
    case when d.unit_price_discount > 0 then 1 else 0 end as has_discount,
    case when d.last_modified_date > h.last_modified_date then d.last_modified_date
         else h.last_modified_date end as last_modified_date
from {{ ref('brnz_sales_orders') }} h
inner join {{ ref('brnz_sales_order_details') }} d on h.sales_order_id = d.sales_order_id
