{{ config(post_hook="create unique nonclustered index ix_gld_customer_metrics_id on {{ this }} (customer_id)") }}
with customer_sales as (
    select
        customer_id,
        count(distinct sales_order_id) as total_orders,
        sum(line_total) as total_revenue,
        sum(cast(order_qty as bigint)) as total_items_purchased,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date,
        count(distinct case when has_discount = 1 then sales_order_id end) as orders_with_discount
    from {{ ref('slvr_sales_orders') }}
    where status = 5
    group by customer_id
)
select
    c.customer_id,
    c.full_name,
    c.customer_type,
    c.territory_id,
    coalesce(s.total_orders, 0) as total_orders,
    coalesce(s.total_revenue, 0) as total_revenue,
    cast(coalesce(s.total_revenue / nullif(s.total_orders, 0), 0) as decimal(19,6)) as avg_order_value,
    coalesce(s.total_items_purchased, 0) as total_items_purchased,
    s.first_order_date,
    s.last_order_date,
    coalesce(s.orders_with_discount, 0) as orders_with_discount
from {{ ref('slvr_customers') }} c
left join customer_sales s on c.customer_id = s.customer_id
