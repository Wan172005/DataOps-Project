{{ config(post_hook="create unique nonclustered index ix_gld_sales_summary_date on {{ this }} (order_date)") }}
select
    order_date,
    count(distinct sales_order_id) as total_orders,
    count(distinct customer_id) as unique_customers,
    sum(cast(order_qty as bigint)) as total_items_sold,
    sum(line_total) as total_revenue,
    cast(sum(line_total) / nullif(count(distinct sales_order_id), 0) as decimal(19,6)) as avg_order_value,
    avg(line_total) as avg_order_line_value,
    count(distinct case when order_channel = 'Online' then sales_order_id end) as online_orders,
    count(distinct case when order_channel = 'Offline' then sales_order_id end) as offline_orders,
    sum(case when has_discount = 1 then line_total else 0 end) as discounted_revenue,
    sum(discount_amount) as total_discount_amount
from {{ ref('slvr_sales_orders') }}
where status = 5
group by order_date
