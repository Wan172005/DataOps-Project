{{ config(post_hook="create unique nonclustered index ix_gld_product_performance_id on {{ this }} (product_id)") }}
with product_sales as (
    select
        product_id,
        count(distinct sales_order_id) as total_orders,
        sum(cast(order_qty as bigint)) as total_quantity_sold,
        sum(line_total) as total_revenue
    from {{ ref('slvr_sales_orders') }}
    where status = 5
    group by product_id
), metrics as (
    select
        p.product_id,
        p.product_name,
        p.category_name,
        p.subcategory_name,
        p.color,
        p.list_price,
        p.standard_cost,
        coalesce(s.total_orders, 0) as total_orders,
        coalesce(s.total_quantity_sold, 0) as total_quantity_sold,
        coalesce(s.total_revenue, 0) as total_revenue,
        cast(s.total_revenue / nullif(s.total_quantity_sold, 0) as decimal(19,6)) as avg_selling_price,
        coalesce(s.total_revenue, 0) - coalesce(s.total_quantity_sold, 0) * p.standard_cost as estimated_profit
    from {{ ref('slvr_products') }} p
    left join product_sales s on p.product_id = s.product_id
)
select *,
    cast(estimated_profit / nullif(total_revenue, 0) * 100 as decimal(19,4)) as estimated_profit_margin_pct
from metrics
