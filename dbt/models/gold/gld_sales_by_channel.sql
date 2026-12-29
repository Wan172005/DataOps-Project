{{ config(post_hook="create unique nonclustered index ix_gld_sales_by_channel on {{ this }} (order_channel)") }}
select
    order_channel,
    count(distinct sales_order_id) as total_orders,
    count(distinct customer_id) as unique_customers,
    sum(cast(order_qty as bigint)) as total_items_sold,
    sum(line_total) as total_revenue,
    cast(sum(line_total) / nullif(count(distinct sales_order_id), 0) as decimal(19,6)) as avg_order_value
from {{ ref('slvr_sales_orders') }}
where status = 5
group by order_channel
